"""
playtakbot.py - the engine plays on PlayTak, https://playtak.com.

    python tools/playtakbot.py --user YapperBot                # 6x6, 600+20, komi 2, unrated
    python tools/playtakbot.py --user YapperBot --size 5 --tc 300+5 --halfkomi 0 --games 10
    python tools/playtakbot.py --user YapperBot --accept BeginnerBot6 --rated
    python tools/playtakbot.py --user YapperBot --opening dbs  # double black stack games
    python tools/playtakbot.py --guest --opponent Guest123     # no account: a test game
    python tools/playtakbot.py --user YapperBot --depth 4      # weaker: four plies a move

It posts a seek, plays whoever takes it, and seeks again. With --accept it takes that player's
seeks instead of posting its own. --depth stops each search at that depth, or sooner when the
clock says so, for an opponent who wants a weaker engine. The password comes from PLAYTAK_PASSWORD
or is asked for, never from the command line, where the shell's history and the process list would
keep it.

PlayTak's admins mark the accounts programs play from as bots. Until this one is, it plays
unrated games only: --rated is for after.

Ctrl+C once stops seeking and lets a game in progress finish; twice quits at once, which loses
that game when the server's reconnection window runs out. A dropped connection is retried at
once and then less often, and the server hands back the game in progress. Every finished game is
appended to external/games/playtak.ptn, with a link to replay it.

The protocol is the server's own (USTakAssociation/playtak-api, server/), version 4. Older
versions hide a seek's opening and increment scaling, and a double black stack game read as an
ordinary one goes wrong on its first move. In that opening White's first placement lays two of
Black's flats, the second from Black's reserve. The engine knows only the swap, so it is given the
position after that ply as TPS, the way PTN Ninja does it. tools/playtaktest.py checks this client
against a stand-in for the server.

Stdlib only.
"""

from __future__ import annotations

import argparse
import getpass
import os
import queue
import re
import secrets
import signal
import socket
import string
import sys
import threading
import time
import urllib.parse
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import match
import playtak
import ptnlink
import takref

HOST, PORT = "playtak.com", 10000
PROTOCOL = 4

# The server drops a client it has not heard from for 60 seconds; its documentation asks for a
# PING every 30.
PING_SECONDS = 30.0
# The game clock runs while the connection is down, so the first retry is at once.
RETRY_SECONDS = (1, 2, 5, 10, 20, 30)
# The login burst ends with "Online"; this is the fallback if a server stops sending it.
LOGIN_SECONDS = 10.0
# A rejected move is resynced by logging in again, which replays the server's moves. A move the
# server keeps rejecting after that is a disagreement on the rules, and resigning ends it.
RESYNCS = 2

PTN = Path(__file__).resolve().parent.parent / "external" / "games" / "playtak.ptn"

WELCOME = re.compile(r"Welcome (\S+)!$")
# The server's login pattern: a password with a space, or under 6 characters, is a NOK.
ACCOUNT = re.compile(r"[a-zA-Z][a-zA-Z0-9_]{3,15}$")
PASSWORD = re.compile(r"[^\n\r\s]{6,50}$")
# The server's opening codes, and their names in PTN Ninja's Opening tag.
SWAP, DOUBLE_BLACK_STACK = 0, 1
OPENINGS = {SWAP: "swap", DOUBLE_BLACK_STACK: "double black stack"}


LOG: list = []  # the --log file, when there is one


def say(text: str) -> None:
    line = f"{time.strftime('%H:%M:%S')} {text}"
    print(line, flush=True)
    for out in LOG:
        out.write(line + "\n")
        out.flush()


def server_move(move: str) -> str:
    """A canonical PTN move in the server's notation: `P A1 W`, or `M A1 C1 1 2`."""
    count, kind, file, rank, arrow, drops = takref.MOVE_RE.match(move).groups()
    start = file.upper() + rank
    if not arrow:
        return f"P {start}" + {"": "", "S": " W", "C": " C"}[kind]
    hops = [int(d) for d in drops] or [int(count or 1)]
    rank_step, file_step = takref.STEPS[arrow]
    end = "ABCDEFGH"[ord(file) - ord("a") + file_step * len(hops)] + \
        str(int(rank) + rank_step * len(hops))
    return f"M {start} {end} " + " ".join(map(str, hops))


def play_move(game: takref.Game, move: str, opening: int) -> None:
    """Plays a legal move on takref's game. In a double black stack game, White's first
    placement lays a second of Black's flats on the first, from Black's reserve (the server's
    Game.placeMove), which leaves White 29 to Black's 28 on 6x6 after the first two plies."""
    game.play(move)
    if opening == DOUBLE_BLACK_STACK and game.ply == 1:
        _, _, file, rank, _, _ = takref.MOVE_RE.match(takref.canonical(move)).groups()
        game.board[int(rank) - 1]["abcdefgh".index(file)].append(
            takref.Stone(takref.BLACK, takref.FLAT))
        game.stones[takref.BLACK] -= 1


def new_game(size: int, halfkomi: int, opening: int, moves: list[str]) -> takref.Game:
    game = takref.Game(size, halfkomi)
    for move in moves:
        play_move(game, move, opening)
    return game


def engine_position(size: int, halfkomi: int, opening: int, moves: list[str]) -> str:
    """The TEI position command. The engine knows only the swap, so a double black stack game
    starts from the position after the doubled ply, as TPS."""
    if opening == DOUBLE_BLACK_STACK and moves:
        position = f"position tps {new_game(size, halfkomi, opening, moves[:1]).tps()}"
        moves = moves[1:]
    else:
        position = "position startpos"
    return position + (" moves " + " ".join(moves) if moves else "")


def score_comment(line: str, color: int) -> str:
    words = line.split()
    if "cp" not in words:
        return ""
    cp = int(words[words.index("cp") + 1])
    depth = words[words.index("depth") + 1] if "depth" in words else "?"
    # PTN comments read from white's side, as racetrack writes them.
    return f"{(cp if color == takref.WHITE else -cp) / 100:+.2f}/{depth}"


@dataclass
class Seek:
    """`Seek new` in protocol 4: no name size time incr scales color komi pieces caps unrated
    tournament trigger extra opponent bot opening. An open seek's opponent is "0", which no
    account name can be."""
    number: str
    name: str
    size: int
    base: int
    inc: int
    scales: bool
    color: str
    halfkomi: int
    stones: int
    caps: int
    unrated: bool
    tournament: bool
    opponent: str
    opening: int

    @classmethod
    def parse(cls, words: list[str]) -> Seek | None:
        if len(words) < 17:
            return None
        try:
            n = [int(words[i]) for i in (2, 3, 4, 5, 7, 8, 9, 10, 11, 16)]
        except ValueError:
            return None
        return cls(words[0], words[1], n[0], n[1], n[2], n[3] == 1, words[6], n[4], n[5], n[6],
                   n[7] == 1, n[8] == 1, "" if words[14] == "0" else words[14], n[9])

    def standard(self) -> bool:
        return self.size in takref.PIECES and (self.stones, self.caps) == takref.PIECES[self.size]


@dataclass
class Start:
    """`Game Start` in protocol 4: no white vs black colour size time incr scales komi pieces
    caps unrated tournament trigger extra bot opening. A rejoin sends the same line."""
    number: str
    white: str
    black: str
    color: int
    size: int
    base: int
    inc: int
    scales: bool
    halfkomi: int
    stones: int
    caps: int
    opening: int

    @classmethod
    def parse(cls, words: list[str]) -> Start | None:
        if len(words) < 18 or words[2] != "vs" or words[4] not in ("white", "black"):
            return None
        try:
            n = [int(words[i]) for i in (5, 6, 7, 8, 9, 10, 11, 17)]
        except ValueError:
            return None
        return cls(words[0], words[1], words[3],
                   takref.WHITE if words[4] == "white" else takref.BLACK,
                   n[0], n[1], n[2], n[3] == 1, n[4], n[5], n[6], n[7])


class Server:
    """The server's line protocol over TCP. Lines are read on their own thread and queued as
    ("server", self, line), then ("closed", self) once the connection ends, so a stale
    connection's lines are told apart from the live one's."""

    def __init__(self, events: queue.Queue, host: str, port: int, verbose: bool):
        self.verbose = verbose
        self.sock = socket.create_connection((host, port), timeout=30)
        self.sock.settimeout(None)
        self.sent = time.monotonic()
        threading.Thread(target=self._reader, args=(events,), daemon=True).start()

    def _reader(self, events: queue.Queue) -> None:
        pending = b""
        try:
            while data := self.sock.recv(65536):
                *lines, pending = (pending + data).split(b"\n")
                for line in lines:
                    events.put(("server", self, line.decode("utf-8", "replace").rstrip("\r")))
        except OSError:
            pass
        events.put(("closed", self))

    def send(self, line: str) -> None:
        if self.verbose:
            say("> " + (line.rsplit(" ", 1)[0] + " ****" if line.startswith("Login ") else line))
        try:
            self.sock.sendall((line + "\n").encode())
        except OSError:
            pass  # the reader sees the connection end and says so
        self.sent = time.monotonic()

    def close(self) -> None:
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            self.sock.close()
        except OSError:
            pass


@dataclass
class Live:
    """The game being played, as the server has told it."""
    number: str
    size: int
    halfkomi: int
    color: int
    white: str
    black: str
    base: int
    increment: int
    scales: bool
    opening: int
    game: takref.Game
    clocks: list[float]  # milliseconds, white's then black's
    moves: list[str] = field(default_factory=list)
    comments: list[str] = field(default_factory=list)
    # From before a dropped connection, for the moves the server replays.
    earlier: list[str] = field(default_factory=list)
    # A rejoin replays the moves before "Your game is resumed": no thinking until then.
    replaying: bool = False
    started: float = field(default_factory=time.monotonic)
    resyncs: int = 0
    over: bool = False


class Bot:
    def __init__(self, args: argparse.Namespace, password: str):
        self.args = args
        self.password = password
        self.events: queue.Queue = queue.Queue()
        self.server: Server | None = None
        self.engine = self.new_engine()
        self.name = ""
        self.welcomed = 0.0
        self.logged_in = False
        self.live: Live | None = None
        self.resume: Live | None = None
        self.seeks: dict[str, Seek] = {}
        self.thinker: threading.Thread | None = None
        self.searches = 0
        self.thinking: int | None = None
        self.failures = 0
        self.played = 0
        self.interrupts = 0
        self.noticed = 0
        self.ending = ""  # why the session must end now: "resync" or "replaced"
        # A guest who logs in again with the same token is the same guest, game and all.
        self.token = "".join(secrets.choice(string.ascii_lowercase) for _ in range(20))

    # The engine.

    def new_engine(self) -> match.Engine:
        return match.Engine([self.args.engine], {"Hash": str(self.args.hash)})

    def restart_engine(self) -> None:
        self.engine.process.kill()
        self.engine = self.new_engine()
        if self.live:
            self.engine_game(self.live)

    def engine_game(self, live: Live) -> None:
        self.engine.send(f"setoption name HalfKomi value {live.halfkomi}")
        self.engine.send(f"teinewgame {live.size}")
        self.engine.wait_ready()

    def think(self, live: Live) -> None:
        self.searches += 1
        search, moves, color = self.searches, list(live.moves), live.color
        clocks = list(live.clocks)
        clocks[color] = max(clocks[color] - self.args.margin, 50.0)
        # With scaling the increment after a player's nth move is n times the base one.
        inc = live.increment * 1000 * (live.game.ply // 2 + 1 if live.scales else 1)
        go = f"go wtime {int(clocks[0])} btime {int(clocks[1])} winc {inc} binc {inc}"
        if self.args.depth:
            go += f" depth {self.args.depth}"
        budget = clocks[color] / 1000

        position = engine_position(live.size, live.halfkomi, live.opening, moves)

        def work() -> None:
            started = time.monotonic()
            comment = ""
            try:
                self.engine.send(position)
                self.engine.send(go)
                deadline = started + budget + match.HANG_SECONDS
                while True:
                    line = self.engine.read(deadline - time.monotonic())
                    if line.startswith("bestmove"):
                        words = line.split()
                        self.events.put(("bestmove", search, words[1] if len(words) > 1 else "",
                                         comment, time.monotonic() - started))
                        return
                    if line.startswith("info") and " score " in line:
                        comment = score_comment(line, color) or comment
            except match.EngineError as error:
                self.events.put(("engine", search, str(error)))

        self.thinking = search
        self.thinker = threading.Thread(target=work, daemon=True)
        self.thinker.start()

    def cancel(self) -> None:
        """Stops a search and waits for it, so that nothing else is reading the engine."""
        self.thinking = None
        if self.thinker and self.thinker.is_alive():
            try:
                self.engine.send("stop")
            except match.EngineError:
                pass
            self.thinker.join(5.0)
            if self.thinker.is_alive():
                say("the engine did not stop; restarting it")
                self.restart_engine()
        self.thinker = None

    def maybe_think(self) -> None:
        live = self.live
        if live is None or live.over or self.thinking is not None or self.ending:
            return
        if live.replaying:
            if time.monotonic() - live.started < LOGIN_SECONDS:
                return
            say("no word that the game is resumed; playing on")
            live.replaying = False
        if live.game.to_move == live.color:
            self.think(live)

    def on_bestmove(self, search: int, move: str, comment: str, elapsed: float) -> None:
        if search != self.thinking or self.live is None:
            return
        live = self.live
        self.cancel()
        self.failures = 0
        try:
            move = takref.canonical(move)
        except ValueError:
            pass
        if move not in live.game.legal_moves():
            say(f"the engine sent an illegal move, {move!r}; resigning")
            self.resign()
            return
        self.server.send(f"Game#{live.number} {server_move(move)}")
        self.play(move, f"{comment} {elapsed:.1f}s".strip())

    def on_engine_error(self, search: int, error: str) -> None:
        if search != self.thinking or self.live is None:
            return
        self.thinking = None
        self.failures += 1
        say(f"engine: {error}")
        if self.failures >= 3:
            say("the engine keeps failing; resigning and stopping")
            self.interrupts = max(self.interrupts, 1)
            self.resign()
            return
        self.restart_engine()

    # The game.

    def play(self, move: str, comment: str) -> None:
        live = self.live
        number = live.game.ply // 2 + 1
        mover = live.white if live.game.to_move == takref.WHITE else live.black
        play_move(live.game, move, live.opening)
        live.moves.append(move)
        live.comments.append(comment)
        live.over = live.game.result() is not None
        dots = "." if live.game.to_move == takref.BLACK else "..."
        say(f"{number}{dots} {move:<8} {mover} {comment}")

    def start(self, found: Start) -> None:
        self.cancel()
        resume, self.resume = self.resume, None
        if resume and resume.number != found.number:
            resume = None
        live = Live(found.number, found.size, found.halfkomi, found.color, found.white,
                    found.black, found.base, found.inc, found.scales, found.opening,
                    takref.Game(found.size, found.halfkomi), [found.base * 1000.0] * 2,
                    earlier=resume.comments if resume else [],
                    # Before the login burst ends, a Game Start is the server handing back a game
                    # in progress, whether or not this process played its first moves.
                    replaying=not self.logged_in, resyncs=resume.resyncs if resume else 0)
        self.live = live
        say(f"game {live.number}: {live.white} vs {live.black}, {live.size}x{live.size}, "
            f"{live.base}+{live.increment}{' scaled' if live.scales else ''}, "
            f"komi {live.halfkomi / 2:g}" +
            (f", {OPENINGS[live.opening]}" if live.opening in OPENINGS and live.opening != SWAP
             else "") + (", resumed" if live.replaying else ""))
        # PlayTak has no link to one game: its client reads nothing from the URL.
        say(f"watch at https://playtak.com, game {live.number} in the games in progress")
        if found.size not in takref.PIECES or \
                (found.stones, found.caps) != takref.PIECES[found.size]:
            say(f"{found.stones} stones and {found.caps} capstones are not the usual reserve; "
                "resigning")
            self.resign()
            return
        if found.opening not in OPENINGS:
            say(f"opening {found.opening} is one this client does not know; resigning")
            self.resign()
            return
        try:
            self.engine_game(live)
        except match.EngineError as error:
            say(f"engine: {error}; restarting it")
            self.restart_engine()

    def on_game(self, rest: str) -> None:
        live = self.live
        word = rest.split(" ", 1)[0]
        if word in ("P", "M"):
            self.cancel()
            move = playtak.move_ptn(rest)
            if move is None or takref.canonical(move) not in live.game.legal_moves():
                say(f"takref refuses the server's move {rest!r}; resigning")
                self.resign()
                return
            index = len(live.moves)
            self.play(takref.canonical(move),
                      live.earlier[index] if index < len(live.earlier) else "")
        elif word == "Time":
            live.clocks = [float(t) * 1000 for t in rest.split()[1:3]]
        elif word == "Timems":
            live.clocks = [float(t) for t in rest.split()[1:3]]
        elif word == "Over":
            self.finish(rest.split()[1])
        elif word.startswith("Abandoned"):
            self.finish("1-0" if live.color == takref.WHITE else "0-1", "the other side quit")
        elif word == "Undo":
            # Only both players asking undoes a move, and this one never asks; but if the
            # server says so, its position is the one that counts.
            self.cancel()
            live.moves, live.comments = live.moves[:-1], live.comments[:-1]
            live.game = new_game(live.size, live.halfkomi, live.opening, live.moves)
            live.over = False
            say("the server undid the last move")
        elif word == "OfferDraw":
            say("a draw is offered, and declined by ignoring it")
        elif word == "RequestUndo":
            say("an undo is asked for, and declined by ignoring it")

    def resign(self) -> None:
        live = self.live
        self.server.send(f"Game#{live.number} Resign")
        self.finish("0-1" if live.color == takref.WHITE else "1-0", "resigned")

    def finish(self, result: str, reason: str = "") -> None:
        live = self.live
        self.cancel()
        self.live = None
        self.played += 1
        if result == "0-0":
            say(f"game {live.number} aborted")
        else:
            white_score = match.GameResult(result, "").score_for_white()
            mine = white_score if live.color == takref.WHITE else 1.0 - white_score
            verdict = {1.0: "won", 0.5: "drawn", 0.0: "lost"}[mine]
            say(f"game {live.number} {verdict}: {result}" + (f", {reason}" if reason else ""))
            if live.moves:
                self.save(live, result, reason)
        if not self.stopping():
            self.offer()

    def save(self, live: Live, result: str, reason: str) -> None:
        path = Path(self.args.ptn)
        path.parent.mkdir(parents=True, exist_ok=True)
        finished = match.GameResult(result, reason, live.moves, live.comments)
        # The round is the server's game number, which finds the game in its history.
        match.write_ptn(path, finished, live.white, live.black, live.size, live.halfkomi,
                        f"{live.base}+{live.increment}", int(live.number), site="PlayTak",
                        opening="" if live.opening == SWAP else OPENINGS[live.opening])
        last = ptnlink.split_games(path.read_text(encoding="utf-8"))[-1]
        say("https://ptn.ninja/" + urllib.parse.quote(last, safe=""))

    def resync(self, why: str) -> None:
        live = self.live
        if live.resyncs >= RESYNCS:
            say(f"the server rejected a move ({why}) after {RESYNCS} resyncs; resigning")
            if live.moves and live.game.to_move != live.color:
                # The move it rejected was never played, so the record leaves it out.
                live.moves, live.comments = live.moves[:-1], live.comments[:-1]
                live.game = new_game(live.size, live.halfkomi, live.opening, live.moves)
            self.resign()
            return
        live.resyncs += 1
        say(f"the server rejected a move ({why}); logging in again for its moves")
        self.cancel()
        self.ending = "resync"

    # The lobby.

    def refusal(self, seek: Seek) -> str:
        """Why --accept does not take this seek of the named player's, or "" if it does."""
        a = self.args
        if seek.size != a.size:
            return f"{seek.size}x{seek.size}, not {a.size}x{a.size}"
        if not seek.standard():
            return f"{seek.stones} stones and {seek.caps} capstones"
        if seek.opening not in OPENINGS:
            return f"opening {seek.opening}, which this client does not know"
        if not (a.rated or seek.unrated):
            return "rated, and --rated was not given"
        if seek.tournament:
            return "a tournament game"
        if seek.opponent.lower() not in ("", self.name.lower()):
            return f"only for {seek.opponent}"
        return ""

    def wanted(self, seek: Seek) -> bool:
        return seek.name.lower() == self.args.accept.lower() and seek.name != self.name

    def offer(self) -> None:
        a = self.args
        if not self.logged_in or self.live is not None:
            return
        if a.accept:
            for seek in list(self.seeks.values()):
                if self.wanted(seek) and not self.refusal(seek):
                    self.take(seek)
                    return
            for seek in self.seeks.values():
                if self.wanted(seek):
                    say(f"not taking {seek.name}'s seek {seek.number}: {self.refusal(seek)}")
            say(f"waiting for a seek from {a.accept}")
            return
        stones, caps = takref.PIECES[a.size]
        # Protocol 4's seek: size time incr scales colour komi pieces caps unrated tournament
        # trigger extra opening opponent. The space before the opponent must be sent even when it
        # is empty: without it the line reads as the first version's, which drops komi.
        self.server.send(f"Seek {a.size} {a.base} {a.inc} 0 {a.color} {a.halfkomi} {stones} "
                         f"{caps} {0 if a.rated else 1} 0 0 0 {a.opening} {a.opponent}")
        say(f"seeking {a.size}x{a.size}, {a.base}+{a.inc}, komi {a.halfkomi / 2:g}, "
            f"{'rated' if a.rated else 'unrated'}" +
            (f", {OPENINGS[a.opening]}" if a.opening != SWAP else "") +
            (f", for {a.opponent}" if a.opponent else ""))

    def take(self, seek: Seek) -> None:
        del self.seeks[seek.number]
        self.server.send(f"Accept {seek.number}")
        say(f"accepting {seek.name}'s seek {seek.number}")

    def login_done(self) -> None:
        """The server has sent everything a login sends: a game to rejoin comes before this."""
        if self.logged_in:
            return
        self.logged_in = True
        if self.resume and self.live is None:
            say(f"game {self.resume.number} ended while the connection was down; its result is "
                "in PlayTak's history")
            self.resume = None
            self.played += 1
        if not self.stopping():
            self.offer()

    def on_line(self, line: str) -> None:
        if self.args.verbose and line != "OK":
            say("< " + line)
        if line.startswith("Game#"):
            number, _, rest = line[5:].partition(" ")
            if self.live and number == self.live.number:
                self.on_game(rest)
        elif line.startswith("Game Start "):
            found = Start.parse(line.split()[2:])
            if found:
                self.start(found)
            else:
                say(f"cannot read {line!r}")
        elif line.startswith("Seek new "):
            seek = Seek.parse(line.split()[2:])
            if seek:
                self.seeks[seek.number] = seek
                if self.args.accept and self.logged_in and self.live is None and \
                        not self.stopping() and self.wanted(seek):
                    why = self.refusal(seek)
                    if why:
                        say(f"not taking {seek.name}'s seek {seek.number}: {why}")
                    else:
                        self.take(seek)
        elif line.startswith("Seek remove "):
            self.seeks.pop(line.split()[2], None)
        elif line.startswith("Error:"):
            # Only the move handlers answer with "Error:", so it is this client's last move.
            if self.live:
                self.resync(line[6:])
            else:
                say(line)
        elif line.startswith("Message You've logged in from another window"):
            say("this account logged in somewhere else, which ends this session")
            self.ending = "replaced"
        elif line.startswith("Message Your game is resumed"):
            if self.live:
                self.live.replaying = False
                say(f"game {self.live.number} resumed at move {self.live.game.ply // 2 + 1}")
        elif line.startswith("Online ") and self.name:
            self.login_done()
        elif line == "NOK" and not self.name:
            say("the server did not take the login line: an account is 4 to 16 letters, digits "
                "or _, starting with a letter, and a password 6 to 50 characters with no spaces")
            self.ending = "refused"
        elif line.startswith(("Tell ", "Message ", "Error", "NOK")) and not self.args.verbose:
            say(line)
        elif WELCOME.match(line) and not self.name:
            self.name = WELCOME.match(line).group(1)
            self.welcomed = time.monotonic()
            say(f"logged in as {self.name}")

    # The connection.

    def stopping(self) -> bool:
        return self.interrupts > 0 or 0 < self.args.games <= self.played

    def session(self) -> str:
        """Plays until done, the connection drops, or the login is refused."""
        server = self.server
        self.name, self.welcomed, self.logged_in, self.ending = "", 0.0, False, ""
        self.seeks.clear()
        server.send(f"Protocol {PROTOCOL}")
        server.send("Client Yapper")
        server.send(f"Login Guest {self.token}" if self.args.guest else
                    f"Login {self.args.user} {self.password}")
        heard = time.monotonic()
        while True:
            if self.interrupts != self.noticed:
                self.noticed = self.interrupts
                if self.interrupts == 1 and self.live:
                    say("finishing this game; Ctrl+C again quits now and abandons it")
            if self.interrupts > 1 or (self.stopping() and self.live is None):
                return "done"
            if self.ending:
                return self.ending
            now = time.monotonic()
            if self.name and not self.logged_in and now - self.welcomed > LOGIN_SECONDS:
                self.login_done()
            if now - server.sent > PING_SECONDS:
                server.send("PING")
            if now - heard > 3 * PING_SECONDS:
                return "dropped"
            try:
                event = self.events.get(timeout=0.5)
            except queue.Empty:
                self.maybe_think()
                continue
            if event[0] == "server" and event[1] is server:
                heard = now
                if event[2] == "Authentication failure":
                    say("PlayTak refused the login")
                    return "refused"
                self.on_line(event[2])
            elif event[0] == "closed" and event[1] is server:
                return "dropped"
            elif event[0] == "bestmove":
                self.on_bestmove(*event[1:])
            elif event[0] == "engine":
                self.on_engine_error(*event[1:])
            self.maybe_think()

    def interrupt(self, signum, frame) -> None:
        # Only counted here: the loop acts on it, between events rather than inside one.
        self.interrupts += 1

    def run(self) -> int:
        signal.signal(signal.SIGINT, self.interrupt)
        outcome, tries = "dropped", 0
        while True:
            try:
                self.server = Server(self.events, self.args.host, self.args.port,
                                     self.args.verbose)
            except OSError as error:
                say(f"cannot reach {self.args.host}:{self.args.port}: {error}")
                outcome = "dropped"
            else:
                outcome = self.session()
                if outcome in ("done", "refused", "replaced"):
                    break
                if self.logged_in:
                    tries = 0
                self.server.close()
                if outcome == "dropped":
                    say("the connection dropped")
            self.cancel()
            self.resume, self.live = self.live or self.resume, None
            if self.interrupts:
                break
            wait = 0 if outcome == "resync" else RETRY_SECONDS[min(tries, len(RETRY_SECONDS) - 1)]
            tries += 1
            if wait:
                say(f"trying again in {wait} seconds")
            deadline = time.monotonic() + wait
            while time.monotonic() < deadline and not self.interrupts:
                time.sleep(0.2)
        if self.server:
            self.server.send("quit")
            self.server.close()
        self.cancel()
        self.engine.close()
        say(f"{self.played} games played")
        return 1 if outcome in ("refused", "replaced") else 0


def main() -> int:
    default_engine = "./yapper.exe" if os.name == "nt" else "./yapper"
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    who = parser.add_mutually_exclusive_group(required=True)
    who.add_argument("--user", help="the account; its password is PLAYTAK_PASSWORD, or asked for")
    who.add_argument("--guest", action="store_true", help="play as a guest, for testing")
    parser.add_argument("--engine", default=default_engine)
    parser.add_argument("--hash", type=int, default=256, help="megabytes")
    parser.add_argument("--size", type=int, default=6, choices=range(3, 9))
    parser.add_argument("--tc", default="600+20", help="seconds+increment, whole seconds")
    parser.add_argument("--halfkomi", type=int, default=4, choices=range(0, 9),
                        help="komi in half flats, for black; PlayTak's usual 6x6 game has 4")
    parser.add_argument("--color", choices=["A", "W", "B"], default="A", help="A is either")
    parser.add_argument("--opening", choices=["swap", "dbs"], default="swap",
                        help="the seek's opening; dbs is double black stack. --accept takes either")
    parser.add_argument("--rated", action="store_true",
                        help="rated games, once PlayTak has marked the account as a bot")
    parser.add_argument("--opponent", default="", help="only this player may take the seek")
    parser.add_argument("--accept", default="", help="take this player's seeks instead")
    parser.add_argument("--games", type=int, default=0, help="stop after this many; 0 never")
    parser.add_argument("--depth", type=int, default=0,
                        help="stop each search at this depth, the clock still applying; 0 is none")
    parser.add_argument("--margin", type=int, default=1000,
                        help="milliseconds kept off the engine's own clock, for the network")
    parser.add_argument("--host", default=HOST, help="another server, such as a local test one")
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--ptn", default=str(PTN), help="where finished games are appended")
    parser.add_argument("--log", help="also append what it prints to this file, in UTF-8")
    parser.add_argument("--verbose", action="store_true", help="print everything sent and read")
    args = parser.parse_args()

    base, inc = match.parse_tc(args.tc)
    if base != int(base) or inc != int(inc):
        parser.error("the server takes whole seconds")
    args.base, args.inc = int(base), int(inc)
    args.opening = DOUBLE_BLACK_STACK if args.opening == "dbs" else SWAP
    if args.depth < 0:
        parser.error("--depth is a number of plies, or 0 for no limit")
    if args.opponent and args.accept:
        parser.error("--opponent is for a seek of our own, --accept for someone else's")
    if args.opponent and not ACCOUNT.match(args.opponent):
        parser.error(f"{args.opponent!r} is not a name the server allows")
    if args.user and not ACCOUNT.match(args.user):
        parser.error(f"{args.user!r} is not a name the server allows")
    if not Path(args.engine).exists() and not Path(args.engine + ".exe").exists():
        parser.error(f"no engine at {args.engine}: run make first")

    password = ""
    if args.user:
        password = os.environ.get("PLAYTAK_PASSWORD") or getpass.getpass(
            f"PlayTak password for {args.user}: ")
        if not PASSWORD.match(password):
            parser.error("the server takes a password of 6 to 50 characters with no spaces")
    if args.log:
        Path(args.log).parent.mkdir(parents=True, exist_ok=True)
        LOG.append(open(args.log, "a", encoding="utf-8"))
    return Bot(args, password).run()


if __name__ == "__main__":
    sys.exit(main())
