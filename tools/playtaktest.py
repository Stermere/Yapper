"""
playtaktest.py - checks tools/playtakbot.py against a local stand-in for PlayTak's server.

    python tools/playtaktest.py                   # every local scenario, a few minutes
    python tools/playtaktest.py drop reject       # the scenarios whose names hold these words
    python tools/playtaktest.py --live            # then one game on playtak.com, as YapperEngine
    python tools/playtaktest.py --live live       # only that game
    python tools/playtaktest.py --serve 10000     # only the stand-in, to try the bot by hand

The stand-in is written from the server's source, USTakAssociation/playtak-api's server/: its
command patterns in its order, a move answered OK or NOK and Error:, Timems before the move is
passed on, a clock that runs while its player is away, the reconnection window and the rejoin that
replays the moves, the login that throws out an earlier one, the double black stack opening, and
the draw after 50 plies with no placement. Legality and results come from takref. On 2026-12-03
every scenario then written also passed against the real server built from that source. Where the
two differ, the real one is right.

The bot runs as its own process, engine and all, through a proxy that logs every line, cuts the
connection and refuses moves when a scenario says. Its opponent, in this process, plays random
legal moves and drops, comes back, offers, stalls. The stand-in's accounts, YapperTest (a bot) and
Rival, take the password "password".

--live plays one private, unrated game on playtak.com between the account (YapperEngine unless
named) and a guest run here, and cuts the bot's connection once mid-game. It runs only after every
local scenario passes. The password comes from PLAYTAK_PASSWORD or is asked for. The account must
hold "bot" or "yapper", or tools/playtak.py would count the game as one between people.

Stdlib only.
"""

from __future__ import annotations

import argparse
import getpass
import os
import random
import re
import shutil
import signal
import socket
import string
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import gamestats
import playtak
import playtakbot
import ptnlink
import takref

ROOT = Path(__file__).resolve().parent.parent
PASSWORD = "password"
BOT, RIVAL = "YapperTest", "Rival"
LIVE = ("playtak.com", 10000)
LIVE_ACCOUNT = "YapperEngine"
ACCOUNTS = {BOT: True, RIVAL: False}  # name -> is a bot
STALE_SECONDS = 60.0  # Client.java drops a connection silent this long

# Client.java's patterns. Java's find() with ^ is re.search here.
CLIENT = re.compile(r"^Client ([A-Za-z-.0-9]{1,60})")
PROTOCOL = re.compile(r"^Protocol ([0-9]{1,8})")
LOGIN = re.compile(r"^Login ([a-zA-Z][a-zA-Z0-9_]{3,15}) ([^\n\r\s]{6,50})")
LOGIN_GUEST = re.compile(r"^Login Guest ?(([a-z]{20})?)")
PING = re.compile(r"^PING$")
PLACE = re.compile(r"^Game#(\d+) P ([A-Z])(\d)( C)?( W)?")
MOVE = re.compile(r"^Game#(\d+) M ([A-Z])(\d) ([A-Z])(\d)(( \d)+)")
UNDO = re.compile(r"^Game#(\d+) RequestUndo")
REMOVE_UNDO = re.compile(r"^Game#(\d+) RemoveUndo")
DRAW = re.compile(r"^Game#(\d+) OfferDraw")
REMOVE_DRAW = re.compile(r"^Game#(\d+) RemoveDraw")
RESIGN = re.compile(r"^Game#(\d+) Resign")
SEEK4 = re.compile(r"^Seek (\d) (\d+) (\d+) (0|1) ([WBA]) (\d+) (\d+) (\d+) (0|1) (0|1) (\d+) "
                   r"(\d+) (0|1) ([A-Za-z0-9_]*)")
SEEK3 = re.compile(r"^Seek (\d) (\d+) (\d+) ([WBA]) (\d+) (\d+) (\d+) (0|1) (0|1) (\d+) (\d+) "
                   r"([A-Za-z0-9_]*)")
SEEK2 = re.compile(r"^Seek (\d) (\d+) (\d+) ([WBA]) (\d+) (\d+) (\d+) (0|1) (0|1) "
                   r"([A-Za-z0-9_]*)")
SEEK1 = re.compile(r"^Seek (\d) (\d+) (\d+)( [WB])?")
ACCEPT = re.compile(r"^Accept (\d+)")
LIST = re.compile(r"^List")
GAMELIST = re.compile(r"^GameList")
TELL = re.compile(r"^Tell ([a-zA-Z][a-zA-Z0-9_]{3,15}) ([^\n\r]{1,256})")
V1_PIECES = {3: (10, 0), 4: (15, 0), 5: (21, 1), 6: (30, 1), 7: (40, 2), 8: (50, 2)}


class Failure(Exception):
    pass


def expect(condition: bool, message: str) -> None:
    if not condition:
        raise Failure(message)


def close_socket(sock: socket.socket) -> None:
    for step in (lambda: sock.shutdown(socket.SHUT_RDWR), sock.close):
        try:
            step()
        except OSError:
            pass


@dataclass
class Record:
    """A finished game as the server keeps it, whichever server."""
    number: int
    white: str
    black: str
    size: int
    time: int
    inc: int
    komi: int
    pieces: int
    caps: int
    unrated: int
    scales: bool
    opening: int
    moves: list[str]  # the server's notation
    result: str


# ------------------------------------------------------------------ the stand-in --

class Conn:
    def __init__(self, sock: socket.socket, number: int):
        self.sock, self.number = sock, number
        self.protocol = 0
        self.player: Player | None = None
        self.activity = time.monotonic()
        self.write = threading.Lock()

    def send(self, line: str) -> None:
        with self.write:
            try:
                self.sock.sendall((line + "\n").encode())
            except OSError:
                pass


@dataclass(eq=False)
class Player:
    name: str
    password: str = ""
    bot: bool = False
    conn: Conn | None = None
    game: Game | None = None

    def send(self, line: str) -> None:
        if self.conn:
            self.conn.send(line)


@dataclass(eq=False)
class Seek:
    number: int
    owner: Player
    size: int
    time: int
    inc: int
    color: str
    komi: int
    pieces: int
    caps: int
    unrated: int
    tournament: int
    trigger: int
    amount: int
    scales: bool
    opening: int
    opponent: str

    def text(self, protocol: int) -> str:
        """Seek.buildSeekStringArray: v1 for protocol 1 and under, v2 to 3, v4 from 4."""
        head = [self.number, self.owner.name, self.size, self.time, self.inc]
        rest = [self.komi, self.pieces, self.caps, self.unrated, self.tournament, self.trigger,
                self.amount]
        if protocol <= 1:
            fields = head + [self.color] + rest + [self.opponent]
        elif protocol <= 3:
            fields = head + [self.color] + rest + [self.opponent or "0", int(self.owner.bot)]
        else:
            fields = head + [int(self.scales), self.color] + rest + \
                [self.opponent or "0", int(self.owner.bot), self.opening]
        return " ".join(map(str, fields))


@dataclass(eq=False)
class Game:
    number: int
    white: Player
    black: Player
    seek: Seek
    board: takref.Game
    clocks: list[float]  # milliseconds
    moves: list[str] = field(default_factory=list)
    last: float = 0.0
    started: bool = False
    counts: list[int] = field(default_factory=lambda: [0, 0])
    reset: int = 0  # the ply of the last placement or flattening, for the 50-ply draw
    undo_by: Player | None = None
    draw_by: Player | None = None
    away: dict = field(default_factory=dict)  # player -> when they left
    result: str = ""

    def other(self, p: Player) -> Player:
        return self.black if p is self.white else self.white

    def color(self, p: Player) -> int:
        return takref.WHITE if p is self.white else takref.BLACK

    def start_text(self, p: Player, protocol: int, bot: bool) -> str:
        """Client.createGameStartString, and Game.playerRejoin, which differ in the bot flag."""
        s, colour = self.seek, "white" if p is self.white else "black"
        if protocol < 2:
            return (f"Game Start {self.number} {s.size} {self.white.name} vs {self.black.name} "
                    f"{colour} {s.time} {s.komi} {s.pieces} {s.caps} {s.trigger} {s.amount}")
        fields = [s.size, s.time, s.inc] + ([int(s.scales)] if protocol >= 4 else []) + \
            [s.komi, s.pieces, s.caps, s.unrated, s.tournament, s.trigger, s.amount, int(bot)] + \
            ([s.opening] if protocol >= 4 else [])
        return f"Game Start {self.number} {self.white.name} vs {self.black.name} {colour} " + \
            " ".join(map(str, fields))

    def list_text(self, v4: bool) -> str:
        s = self.seek
        fields = [self.number, self.white.name, self.black.name, s.size, s.time, s.inc] + \
            ([int(s.scales)] if v4 else []) + \
            [s.komi, s.pieces, s.caps, s.unrated, s.tournament, s.trigger, s.amount] + \
            ([s.opening] if v4 else [])
        return " ".join(map(str, fields))

    def time_text(self, protocol: int) -> str:
        white, black = (max(int(c), 0) for c in self.clocks)
        if protocol >= 1:
            return f"Game#{self.number} Timems {white} {black}"
        return f"Game#{self.number} Time {white // 1000} {black // 1000}"

    def charge(self) -> None:
        """Game.justUpdateTime: the side to move pays for the time since the last update."""
        if self.board.ply == 0 or self.result:
            return
        now = time.monotonic()
        self.clocks[self.board.to_move] -= (now - self.last) * 1000
        self.last = now

    def record(self) -> Record:
        s = self.seek
        return Record(self.number, self.white.name, self.black.name, s.size, s.time, s.inc,
                      s.komi, s.pieces, s.caps, s.unrated, s.scales, s.opening, list(self.moves),
                      self.result)


class Stand:
    """The server, enough of it for a client: lobby, games, clocks, reconnection."""

    def __init__(self, port: int = 0, reconnect: float = 120.0):
        self.lock = threading.RLock()
        self.players = {name: Player(name, PASSWORD, bot) for name, bot in ACCOUNTS.items()}
        self.guests: dict[str, Player] = {}
        self.conns: set[Conn] = set()
        self.seeks: dict[int, Seek] = {}
        self.games: dict[int, Game] = {}
        self.finished: list[Game] = []
        self.reconnect = reconnect
        self.seek_no, self.game_no, self.guest_no, self.conn_no = 0, 700000, 0, 0
        self.listener = socket.create_server(("127.0.0.1", port))
        self.port = self.listener.getsockname()[1]
        self.running = True
        threading.Thread(target=self._accept, daemon=True).start()
        threading.Thread(target=self._tick, daemon=True).start()

    def records(self) -> list[Record]:
        with self.lock:
            return [game.record() for game in self.finished]

    def close(self) -> None:
        self.running = False
        close_socket(self.listener)
        with self.lock:
            conns = list(self.conns)
        for conn in conns:
            close_socket(conn.sock)

    # Connections.

    def _accept(self) -> None:
        while self.running:
            try:
                sock, _ = self.listener.accept()
            except OSError:
                return
            with self.lock:
                self.conn_no += 1
                conn = Conn(sock, self.conn_no)
                self.conns.add(conn)
            threading.Thread(target=self._serve, args=(conn,), daemon=True).start()

    def _serve(self, conn: Conn) -> None:
        conn.send("Welcome!")
        conn.send("Login or Register")
        pending = b""
        try:
            while data := conn.sock.recv(65536):
                *lines, pending = (pending + data).split(b"\n")
                for raw in lines:
                    line = raw.decode("utf-8", "replace").rstrip("\r")
                    if line == "quit":
                        raise EOFError
                    with self.lock:
                        self.command(conn, line)
        except (OSError, EOFError):
            pass
        with self.lock:
            self.gone(conn)
        close_socket(conn.sock)

    def gone(self, conn: Conn) -> None:
        """Client.clientQuit: a game waits out the reconnection window, seeks go."""
        if conn not in self.conns:
            return
        self.conns.discard(conn)
        p = conn.player
        if p is None or p.conn is not conn:
            return
        if p.game:
            p.game.other(p).send(f"Message {p.name} has disconnected. They have "
                                 f"{int(self.reconnect)} seconds to reconnect")
            p.game.away[p] = time.monotonic()
        self.remove_seeks(p)
        p.conn = None
        self.online()

    def online(self) -> None:
        names = ", ".join(f'"{c.player.name}"' for c in self.conns if c.player)
        for c in list(self.conns):
            if c.player:
                c.send(f"Online {len(self.conns)}")
                c.send(f"OnlinePlayers [{names}]")

    def _tick(self) -> None:
        while self.running:
            time.sleep(0.02)
            with self.lock:
                now = time.monotonic()
                for game in list(self.games.values()):
                    if game.started and not game.result:
                        side = game.board.to_move
                        if game.clocks[side] - (now - game.last) * 1000 <= 0:
                            game.clocks[side], game.last = 0.0, now
                            for p in (game.white, game.black):
                                if p.conn:
                                    p.send(game.time_text(p.conn.protocol))
                            self.end(game, "0-1" if side == takref.WHITE else "1-0")
                            continue
                    for p, since in list(game.away.items()):
                        if p.conn is None and now - since > self.reconnect:
                            self.end(game, "0-1" if p is game.white else "1-0", quitter=p)
                            break
                stale = [c for c in self.conns if now - c.activity > STALE_SECONDS]
            for conn in stale:
                close_socket(conn.sock)

    # Commands, in Client.java's order.

    def command(self, conn: Conn, line: str) -> None:
        conn.activity = time.monotonic()
        if PING.search(line):
            conn.send("OK")
            return
        p = conn.player
        if p is None:
            if CLIENT.search(line):
                conn.send("OK")
            elif m := PROTOCOL.search(line):
                conn.protocol = int(m.group(1))
                conn.send("OK")
            elif m := LOGIN_GUEST.search(line):
                self.login_guest(conn, m.group(1))
            elif m := LOGIN.search(line):
                self.login(conn, m.group(1).strip(), m.group(2).strip())
            else:
                conn.send("NOK")
            return
        game = p.game

        def mine(m: re.Match | None) -> bool:
            return bool(m) and game is not None and int(m.group(1)) == game.number

        if LIST.search(line):
            for seek in self.seeks.values():
                conn.send("Seek new " + seek.text(conn.protocol))
        elif game is None and (m := SEEK4.search(line)):
            self.seek(conn, m, 4)
        elif game is None and (m := SEEK3.search(line)):
            self.seek(conn, m, 3)
        elif game is None and (m := SEEK2.search(line)):
            self.seek(conn, m, 2)
        elif game is None and (m := SEEK1.search(line)):
            self.seek(conn, m, 1)
        elif game is None and (m := ACCEPT.search(line)):
            self.accept(conn, int(m.group(1)))
        elif mine(m := PLACE.search(line)):
            g = m.groups()
            self.move(conn, game, f"P {g[1]}{g[2]}" + (" C" if g[3] else "") +
                      (" W" if g[4] else ""))
        elif mine(m := MOVE.search(line)):
            self.move(conn, game, f"M {m.group(2)}{m.group(3)} {m.group(4)}{m.group(5)} " +
                      " ".join(m.group(6).split()))
        elif mine(UNDO.search(line)):
            self.undo(conn, game)
        elif mine(REMOVE_UNDO.search(line)):
            if game.undo_by is p:
                game.undo_by = None
                game.other(p).send(f"Game#{game.number} RemoveUndo")
            conn.send("OK")
        elif mine(DRAW.search(line)):
            if game.draw_by is None:
                game.draw_by = p
                game.other(p).send(f"Game#{game.number} OfferDraw")
            elif game.draw_by is not p:
                self.end(game, "1/2-1/2")
            conn.send("OK")
        elif mine(REMOVE_DRAW.search(line)):
            if game.draw_by is p:
                game.draw_by = None
                game.other(p).send(f"Game#{game.number} RemoveDraw")
            conn.send("OK")
        elif mine(RESIGN.search(line)):
            self.end(game, "0-1" if p is game.white else "1-0")
            conn.send("OK")
        elif GAMELIST.search(line):
            for g in self.games.values():
                conn.send("GameList Add " + g.list_text(conn.protocol >= 4))
        elif m := TELL.search(line):
            conn.send(f"Told <{m.group(1)}> {m.group(2)}")
        else:
            conn.send("NOK")

    def login(self, conn: Conn, name: str, password: str) -> None:
        p = self.players.get(name)
        if p is None or p.password != password:
            conn.send("Authentication failure")
            return
        self.enter(conn, p)

    def login_guest(self, conn: Conn, token: str) -> None:
        p = self.guests.get(token) if token else None
        if p is None:
            self.guest_no += 1
            p = Player(f"Guest{self.guest_no}")
            self.players[p.name] = p
            if token:
                self.guests[token] = p
        self.enter(conn, p)

    def enter(self, conn: Conn, p: Player) -> None:
        if p.conn:
            # The server waits for the old connection to finish before the new one goes on.
            old = p.conn
            old.send("Message You've logged in from another window. Disconnecting")
            self.gone(old)
            close_socket(old.sock)
        conn.player, p.conn = p, conn
        conn.send(f"Welcome {p.name}!")
        if p.game:
            self.rejoin(p.game, p)
        for seek in self.seeks.values():
            conn.send("Seek new " + seek.text(conn.protocol))
        for game in self.games.values():
            conn.send("GameList Add " + game.list_text(conn.protocol >= 4))
        self.online()

    def rejoin(self, game: Game, p: Player) -> None:
        """Game.playerRejoin: the start line, every move, the clocks, then the word."""
        p.send(game.start_text(p, p.conn.protocol, game.white.bot or game.black.bot))
        for move in game.moves:
            p.send(f"Game#{game.number} {move}")
        game.charge()
        p.send(game.time_text(p.conn.protocol))
        p.send("Message Your game is resumed")
        game.other(p).send(f"Message {p.name} has reconnected.")
        game.away.pop(p, None)

    # The lobby.

    def remove_seeks(self, p: Player) -> None:
        for number, seek in list(self.seeks.items()):
            if seek.owner is p:
                del self.seeks[number]
                self.tell_seek("remove", seek)

    def tell_seek(self, kind: str, seek: Seek) -> None:
        for c in list(self.conns):
            if c.player:
                c.send(f"Seek {kind} " + seek.text(c.protocol))

    def seek(self, conn: Conn, m: re.Match, version: int) -> None:
        p = conn.player
        self.remove_seeks(p)
        g = m.group
        size, base, inc = int(g(1)), int(g(2)), int(g(3))
        if size == 0:
            return
        scales, opening, trigger, amount = False, 0, 0, 0
        if version == 4:
            scales, color = g(4) == "1", g(5)
            komi, pieces, caps, unrated, tournament = (int(g(i)) for i in range(6, 11))
            trigger, amount, opening, opponent = int(g(11)), int(g(12)), int(g(13)), g(14)
        elif version in (2, 3):
            color = g(4)
            komi, pieces, caps, unrated, tournament = (int(g(i)) for i in range(5, 10))
            if version == 3:
                trigger, amount, opponent = int(g(10)), int(g(11)), g(12)
            else:
                opponent = g(10)
        else:
            color = (g(4) or " A").strip()
            komi, unrated, tournament, opponent = 0, 0, 0, ""
            pieces, caps = V1_PIECES.get(size, (0, 0))
        if not 3 <= size <= 8:
            size = 5  # Game.DEFAULT_SIZE
        self.seek_no += 1
        seek = Seek(self.seek_no, p, size, base, inc, color, min(komi, 8),
                    max(min(pieces, 80), 10), min(caps, 5), unrated, tournament, trigger, amount,
                    scales, opening, opponent)
        self.seeks[seek.number] = seek
        self.tell_seek("new", seek)

    def accept(self, conn: Conn, number: int) -> None:
        p, seek = conn.player, self.seeks.get(number)
        if not (seek and seek.owner.game is None and seek.owner is not p and
                seek.opponent.lower() in ("", p.name.lower())):
            conn.send("NOK")
            return
        self.remove_seeks(p)
        self.remove_seeks(seek.owner)
        if seek.color == "A":
            white, black = random.sample([p, seek.owner], 2)
        else:
            white, black = (seek.owner, p) if seek.color == "W" else (p, seek.owner)
        self.game_no += 1
        game = Game(self.game_no, white, black, seek, takref.Game(seek.size, seek.komi),
                    [seek.time * 1000.0] * 2)
        self.games[game.number] = game
        p.game = seek.owner.game = game
        for c in list(self.conns):
            if c.player:
                c.send("GameList Add " + game.list_text(c.protocol >= 4))
        conn.send(game.start_text(p, conn.protocol, seek.owner.bot))
        seek.owner.send(game.start_text(seek.owner, seek.owner.conn.protocol, seek.owner.bot))

    # Games.

    def move(self, conn: Conn, game: Game, text: str) -> None:
        p = conn.player
        mover = game.color(p)
        if game.board.to_move != mover:
            conn.send("NOK")
            conn.send("Error:Not your turn")
            return
        ptn = playtak.move_ptn(text)
        if ptn is None or takref.canonical(ptn) not in game.board.legal_moves():
            conn.send("NOK")
            conn.send("Error:Invalid move")
            return

        def walls() -> int:
            return sum(s.kind == takref.WALL for rank in game.board.board for stack in rank
                       for s in stack)

        # Game.updateTimeTurnChange: the mover gets the increment, then pays for the move.
        now, before = time.monotonic(), walls()
        game.counts[mover] += 1
        if not game.started:
            game.started, game.last = True, now
        s = game.seek
        game.clocks[mover] += s.inc * 1000 * (game.counts[mover] if s.scales else 1)
        if game.counts[mover] == s.trigger:
            game.clocks[mover] += s.amount * 1000
            game.counts[mover] += 1
        if game.board.ply > 0:
            game.clocks[mover] -= (now - game.last) * 1000
        game.last = now
        for q in (game.white, game.black):
            if q.conn:
                q.send(game.time_text(q.conn.protocol))
        self.play(game, text)
        if text.startswith("P") or walls() < before:
            game.reset = game.board.ply
        game.undo_by = None
        game.other(p).send(f"Game#{game.number} {text}")
        result = game.board.result()
        if result is None and text.startswith("M") and game.reset + 50 <= game.board.ply:
            result = "1/2-1/2"
        if result:
            self.end(game, result)
        conn.send("OK")

    @staticmethod
    def play(game: Game, text: str) -> None:
        """A move in the server's notation. Under the double black stack opening (code 1),
        White's first placement adds a second black flat to that square from Black's reserve:
        Game.placeMove's own words. Written here apart from the client's, so neither checks
        itself."""
        board = game.board
        board.play(takref.canonical(playtak.move_ptn(text)))
        game.moves.append(text)
        if game.seek.opening == 1 and board.ply == 1:
            square = text.split()[1]
            stack = board.board[int(square[1]) - 1][ord(square[0]) - ord("A")]
            stack.append(takref.Stone(takref.BLACK, takref.FLAT))
            board.stones[takref.BLACK] -= 1

    def undo(self, conn: Conn, game: Game) -> None:
        p = conn.player
        if game.board.ply <= 0:
            conn.send("NOK")
            return
        if game.undo_by is None:
            game.undo_by = p
            game.other(p).send(f"Game#{game.number} RequestUndo")
        elif game.undo_by is not p:
            game.undo_by = None
            moves = game.moves[:-1]
            game.moves, game.board = [], takref.Game(game.seek.size, game.seek.komi)
            for move in moves:
                self.play(game, move)
            for q in (game.white, game.black):
                q.send(f"Game#{game.number} Undo")
        conn.send("OK")

    def end(self, game: Game, result: str, quitter: Player | None = None) -> None:
        """Game.whenGameEnd: Over to both, or Abandoned to the one who stayed."""
        if game.result:
            return
        game.result = result
        if quitter:
            game.other(quitter).send(f"Game#{game.number} Abandoned. {quitter.name} quit")
        else:
            for p in (game.white, game.black):
                p.send(f"Game#{game.number} Over {result}")
        for p in (game.white, game.black):
            if p.game is game:
                p.game = None
        self.games.pop(game.number, None)
        for c in list(self.conns):
            if c.player:
                c.send("GameList Remove " + game.list_text(c.protocol >= 4))
        self.finished.append(game)


# ---------------------------------------------------------------------- the proxy --

class Link:
    def __init__(self, number: int, client: socket.socket, server: socket.socket):
        self.number, self.client, self.server = number, client, server
        self.name = ""
        self.write = threading.Lock()

    def to_client(self, data: bytes) -> None:
        with self.write:
            self.client.sendall(data)


class Proxy:
    """Between the bot and the server: logs every line, cuts a connection, refuses moves."""

    def __init__(self, upstream: tuple[str, int]):
        self.upstream = upstream
        self.listener = socket.create_server(("127.0.0.1", 0))
        self.port = self.listener.getsockname()[1]
        self.lock = threading.Lock()
        self.links: list[Link] = []
        self.log: list[tuple[float, str, str, str]] = []  # (when, who, > to server or <, line)
        self.refuse_once: set[str] = set()  # names whose next move is refused here
        self.refuse = None  # or refuse(name) -> bool, asked of every move
        threading.Thread(target=self._accept, daemon=True).start()

    def _accept(self) -> None:
        while True:
            try:
                client, _ = self.listener.accept()
            except OSError:
                return
            try:
                server = socket.create_connection(self.upstream, timeout=30)
                server.settimeout(None)
            except OSError:
                close_socket(client)
                continue
            with self.lock:
                link = Link(len(self.links) + 1, client, server)
                self.links.append(link)
            threading.Thread(target=self._pump, args=(link, ">"), daemon=True).start()
            threading.Thread(target=self._pump, args=(link, "<"), daemon=True).start()

    def _refused(self, name: str) -> bool:
        with self.lock:
            if name in self.refuse_once:
                self.refuse_once.discard(name)
                return True
        return bool(self.refuse and self.refuse(name))

    def _pump(self, link: Link, way: str) -> None:
        source = link.client if way == ">" else link.server
        pending = b""
        try:
            while data := source.recv(65536):
                *lines, pending = (pending + data).split(b"\n")
                for raw in lines:
                    line = raw.decode("utf-8", "replace").rstrip("\r")
                    if way == "<" and not link.name and (m := playtakbot.WELCOME.match(line)):
                        link.name = m.group(1)
                    who = link.name or f"#{link.number}"
                    self.log.append((time.monotonic(), who, way, line))
                    if way == ">" and (PLACE.search(line) or MOVE.search(line)) and \
                            self._refused(who):
                        for answer in ("NOK", "Error:Not your turn"):
                            self.log.append((time.monotonic(), who, "<", answer))
                        link.to_client(b"NOK\nError:Not your turn\n")
                        continue
                    if way == ">":
                        link.server.sendall(raw + b"\n")
                    else:
                        link.to_client(raw + b"\n")
        except OSError:
            pass
        close_socket(link.client)
        close_socket(link.server)

    def drop(self, name: str) -> None:
        """Cuts the player's connection both ways, as a network would."""
        with self.lock:
            links = [link for link in self.links if link.name == name]
        for link in links:
            close_socket(link.client)
            close_socket(link.server)

    def sent_to(self, name: str) -> list[str]:
        return [line for _, who, way, line in self.log if who == name and way == "<"]

    def read_from(self, name: str) -> list[str]:
        return [line for _, who, way, line in self.log if who == name and way == ">"]

    def close(self) -> None:
        close_socket(self.listener)
        with self.lock:
            links = list(self.links)
        for link in links:
            close_socket(link.client)
            close_socket(link.server)


# ------------------------------------------------------------------- the opponent --

class Opponent:
    """A client that plays random legal moves. `actions` maps a ply to what to do when that ply
    is this side's to play: draw, undo, stall, resign, drop (for good), or away:N (back after N
    seconds). `when` runs a scenario's own step at a turn of either side."""

    def __init__(self, server: tuple[str, int], account: str = "", accept_from: str = "",
                 delay: float = 0.05, seed: int = 1, actions: dict | None = None):
        self.server, self.account, self.accept_from = server, account, accept_from
        self.delay = delay
        self.rng = random.Random(seed)
        self.actions = dict(actions or {})
        self.token = "".join(self.rng.choice(string.ascii_lowercase) for _ in range(20))
        self.lock = threading.RLock()
        self.name = ""
        self.game: dict | None = None
        self.rejoining = False
        self.stalled = False
        self.finished: list[Record] = []  # its own record of each game, the server's moves
        self.lines: list[str] = []
        self.hooks: list[list] = []  # [whose, ply, action, done]
        self.sock: socket.socket | None = None
        self.connect()
        threading.Thread(target=self._ping, daemon=True).start()

    def connect(self) -> None:
        sock = socket.create_connection(self.server, timeout=30)
        sock.settimeout(None)
        with self.lock:
            self.sock = sock
        threading.Thread(target=self._read, args=(sock,), daemon=True).start()
        self.send("Protocol 4")
        self.send("Client playtaktest")
        self.send(f"Login {self.account} {PASSWORD}" if self.account else
                  f"Login Guest {self.token}")

    def disconnect(self) -> None:
        with self.lock:
            sock, self.sock = self.sock, None
        if sock:
            close_socket(sock)

    def away(self, seconds: float) -> None:
        self.disconnect()
        with self.lock:
            self.rejoining = True

        def back() -> None:
            time.sleep(seconds)
            self.connect()

        threading.Thread(target=back, daemon=True).start()

    def send(self, line: str) -> None:
        with self.lock:
            sock = self.sock
        if sock:
            try:
                sock.sendall((line + "\n").encode())
            except OSError:
                pass

    def ply(self) -> int:
        with self.lock:
            return self.game["board"].ply if self.game else 0

    def when(self, whose: str, ply: int, action) -> None:
        """Runs `action` once, on its own thread, the first time it is `whose` turn ("bot" or
        "me") at `ply` or later."""
        with self.lock:
            self.hooks.append([whose, ply, action, False])

    def _hooks(self) -> None:
        g = self.game
        if g is None or g["board"].result():
            return
        mine = g["board"].to_move == g["color"]
        for hook in self.hooks:
            whose, ply, action, done = hook
            if not done and g["board"].ply >= ply and (whose == "me") == mine:
                hook[3] = True
                threading.Thread(target=action, daemon=True).start()

    def _ping(self) -> None:
        while True:
            time.sleep(20)
            self.send("PING")

    def _read(self, sock: socket.socket) -> None:
        pending = b""
        try:
            while data := sock.recv(65536):
                *lines, pending = (pending + data).split(b"\n")
                for raw in lines:
                    with self.lock:
                        if sock is self.sock:
                            self.on_line(raw.decode("utf-8", "replace").rstrip("\r"))
        except OSError:
            pass

    def on_line(self, line: str) -> None:
        self.lines.append(line)
        words = line.split()
        if m := playtakbot.WELCOME.match(line):
            self.name = m.group(1)
        elif line.startswith("Seek new ") and self.accept_from:
            seek = playtakbot.Seek.parse(words[2:])
            if seek and seek.name == self.accept_from and self.game is None and \
                    seek.opponent in ("", self.name):
                self.send(f"Accept {seek.number}")
        elif line.startswith("Game Start "):
            start = playtakbot.Start.parse(words[2:])
            self.game = {"number": start.number, "color": start.color, "pending": None,
                         "board": takref.Game(start.size, start.halfkomi), "start": start,
                         "moves": []}
        elif line.startswith("Game#") and self.game:
            number, _, rest = line[5:].partition(" ")
            if number != self.game["number"]:
                return
            word = rest.split(" ", 1)[0]
            if word in ("P", "M"):
                playtakbot.play_move(self.game["board"], playtak.move_ptn(rest),
                                     self.game["start"].opening)
                self.game["moves"].append(rest)
                if not self.rejoining:
                    self._hooks()
            elif word == "Over" or word.startswith("Abandoned"):
                s = self.game["start"]
                result = rest.split()[1] if word == "Over" else \
                    ("1-0" if s.color == takref.WHITE else "0-1")
                self.finished.append(Record(int(s.number), s.white, s.black, s.size, s.base, s.inc,
                                            s.halfkomi, s.stones, s.caps, -1, s.scales, s.opening,
                                            list(self.game["moves"]), result))
                self.game = None
        elif line.startswith("Message Your game is resumed"):
            self.rejoining = False
        self.maybe_move()

    def maybe_move(self) -> None:
        g = self.game
        if (g is None or self.rejoining or self.stalled or g["pending"] is not None
                or g["board"].result() or g["board"].to_move != g["color"]):
            return
        ply = g["board"].ply
        action = self.actions.pop(ply, "")
        if action == "stall":
            self.stalled = True
            return
        if action == "drop":
            self.disconnect()
            return
        if action.startswith("away:"):
            self.away(float(action[5:]))
            return
        if action == "resign":
            self.send(f"Game#{g['number']} Resign")
            return
        if action == "draw":
            self.send(f"Game#{g['number']} OfferDraw")
        if action == "undo":
            self.send(f"Game#{g['number']} RequestUndo")
        g["pending"] = ply
        timer = threading.Timer(self.delay, self._move, args=(g, ply))
        timer.daemon = True
        timer.start()

    def _move(self, g: dict, ply: int) -> None:
        with self.lock:
            g["pending"] = None
            board = g["board"]
            if self.game is not g or board.ply != ply or self.rejoining:
                return
            move = self.rng.choice(board.legal_moves())
            text = playtakbot.server_move(takref.canonical(move))
            self.send(f"Game#{g['number']} {text}")
            playtakbot.play_move(board, move, g["start"].opening)
            g["moves"].append(text)
            self._hooks()

    def wait_for(self, pattern: str, timeout: float) -> str:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            with self.lock:
                for line in self.lines:
                    if re.search(pattern, line):
                        return line
            time.sleep(0.05)
        raise Failure(f"the opponent never saw {pattern!r}")


# ------------------------------------------------------------------------ the bot --

class BotProcess:
    """tools/playtakbot.py as its own process, as it runs on PlayTak, through the proxy."""

    def __init__(self, ctx: Context, args: list[str], guest: bool = False, account: str = BOT,
                 password: str = PASSWORD, tag: str = "bot"):
        ctx.count += 1
        self.path = ctx.folder / f"{ctx.name}-{tag}-{ctx.count}.log"
        self.ptn = ctx.folder / f"{ctx.name}.ptn"
        command = [sys.executable, str(ROOT / "tools" / "playtakbot.py"), "--host", "127.0.0.1",
                   "--port", str(ctx.proxy.port), "--ptn", str(self.ptn), "--engine", ctx.engine,
                   "--hash", "16"] + (["--guest"] if guest else ["--user", account]) + args
        env = dict(os.environ, PLAYTAK_PASSWORD=password, PYTHONUNBUFFERED="1")
        self.out = self.path.open("w", encoding="utf-8")
        kwargs = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else \
            {"start_new_session": True}
        self.process = subprocess.Popen(command, stdout=self.out, stderr=subprocess.STDOUT,
                                        stdin=subprocess.DEVNULL, env=env, cwd=ROOT, **kwargs)
        ctx.processes.append(self)

    def text(self) -> str:
        return self.path.read_text(encoding="utf-8", errors="replace")

    def wait_for(self, pattern: str, timeout: float) -> re.Match:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            found = re.search(pattern, self.text())
            if found:
                return found
            if self.process.poll() is not None:
                found = re.search(pattern, self.text())
                if found:
                    return found
                raise Failure(f"the bot exited ({self.process.returncode}) before "
                              f"{pattern!r}; see {self.path}")
            time.sleep(0.1)
        raise Failure(f"the bot never printed {pattern!r} in {timeout:g}s; see {self.path}")

    def wait(self, timeout: float) -> int:
        try:
            return self.process.wait(timeout)
        except subprocess.TimeoutExpired:
            raise Failure(f"the bot was still running after {timeout:g}s; see {self.path}")

    def finish(self, timeout: float = 240) -> None:
        code = self.wait(timeout)
        expect(code == 0, f"the bot exited {code}; see {self.path}")

    def kill(self) -> None:
        """The bot and its engine: killing the Python alone leaves the engine running."""
        if self.process.poll() is None:
            if os.name == "nt":
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(self.process.pid)],
                               capture_output=True)
            else:
                os.killpg(self.process.pid, signal.SIGKILL)
            self.process.wait(10)
        self.out.close()


@dataclass
class Context:
    name: str
    folder: Path
    engine: str
    live: tuple[str, str] | None = None  # (account, password) for playtak.com
    count: int = 0
    server: Stand | None = None
    upstream: tuple[str, int] = ("127.0.0.1", 0)
    proxy: Proxy | None = None
    processes: list = field(default_factory=list)
    opponents: list = field(default_factory=list)

    def start(self, reconnect: float = 120.0) -> None:
        self.server = Stand(reconnect=reconnect)
        self.upstream = ("127.0.0.1", self.server.port)
        self.proxy = Proxy(self.upstream)

    def start_live(self) -> None:
        self.upstream = LIVE
        self.proxy = Proxy(self.upstream)

    def opponent(self, **kwargs) -> Opponent:
        opponent = Opponent(self.upstream, **kwargs)
        self.opponents.append(opponent)
        return opponent

    def bot(self, args: list[str], **kwargs) -> BotProcess:
        return BotProcess(self, args, **kwargs)

    def records(self) -> list[Record]:
        return self.server.records()

    def one_game(self) -> Record:
        records = self.records()
        expect(len(records) == 1, f"{len(records)} games finished, not 1")
        return records[0]

    def close(self) -> None:
        for process in self.processes:
            process.kill()
        for opponent in self.opponents:
            opponent.disconnect()
        if self.proxy:
            self.proxy.close()
        if self.server:
            self.server.close()


# --------------------------------------------------------------------- the checks --

def ptn_games(path: Path) -> dict[int, tuple[dict, list[str]]]:
    """Round -> (tags, moves) for each game in a PTN file."""
    games = {}
    if not path.exists():
        return games
    for text in ptnlink.split_games(path.read_text(encoding="utf-8")):
        tags = dict(re.findall(r'^\[(\w+) "([^"]*)"\]', text, re.M))
        body = re.sub(r"^\[.*\]$", "", text, flags=re.M)
        games[int(tags["Round"])] = (tags, [m for m, _ in gamestats.parse_moves(body)])
    return games


def check_game(bot: BotProcess, game: Record, name: str = BOT) -> None:
    """The bot's record of a game is the server's, and its verdict is the server's result."""
    expect(bool(game.result), f"game {game.number} has no result")
    record = ptn_games(bot.ptn).get(game.number)
    expect(record is not None, f"game {game.number} is not in {bot.ptn}")
    tags, moves = record
    served = [takref.canonical(playtak.move_ptn(m)) for m in game.moves]
    expect([takref.canonical(m) for m in moves] == served,
           f"game {game.number}: the PTN's moves are not the server's\n  ptn    {moves}\n"
           f"  server {served}")
    expect(tags["Result"] == game.result,
           f"game {game.number}: the PTN says {tags['Result']}, the server {game.result}")
    opening = tags.get("Opening", "swap")
    expect(opening == playtakbot.OPENINGS[game.opening],
           f"game {game.number}: the PTN's opening is {opening!r}, the server's {game.opening}")
    score = {"R-0": 1.0, "F-0": 1.0, "1-0": 1.0, "0-R": 0.0, "0-F": 0.0, "0-1": 0.0}.get(
        game.result, 0.5)
    verdict = {1.0: "won", 0.5: "drawn", 0.0: "lost"}[score if game.white == name else 1 - score]
    expect(re.search(rf"game {game.number} {verdict}: {re.escape(game.result)}", bot.text()),
           f"game {game.number}: the bot did not report it {verdict}, {game.result}")


def clean_lines(proxy: Proxy, name: str = BOT) -> None:
    """Nothing the bot sent was turned down."""
    refused = [line for line in proxy.sent_to(name) if line == "NOK" or line.startswith("Error")]
    expect(not refused, f"the server turned down {len(refused)} of the bot's lines: {refused}")


def bot_won(game: Record, name: str = BOT) -> bool:
    return game.result == ("1-0" if game.white == name else "0-1")


def bot_lost(game: Record, name: str = BOT) -> bool:
    return game.result == ("0-1" if game.white == name else "1-0")


# ---------------------------------------------------------------------- scenarios --

def s_notation(ctx: Context) -> None:
    """Every legal move, written for the server and read back, is the same move."""
    rng = random.Random(7)
    checked = 0
    for size in range(3, 9):
        for _ in range(12):
            game = takref.Game(size, 0)
            while game.result() is None and game.ply < 60:
                for move in game.legal_moves():
                    text = playtakbot.server_move(takref.canonical(move))
                    back = playtak.move_ptn(text)
                    expect(back is not None and takref.canonical(back) == takref.canonical(move),
                           f"{move} -> {text!r} -> {back!r}")
                    expect(bool(PLACE.search("Game#1 " + text) or MOVE.search("Game#1 " + text)),
                           f"the server's patterns do not read {text!r}")
                    checked += 1
                game.play(rng.choice(game.legal_moves()))
    expect(checked > 20000, f"only {checked} moves checked")


def s_parse(ctx: Context) -> None:
    """The bot reads the protocol 4 lines the live server sent on 2026-12-03."""
    seek = playtakbot.Seek.parse("2305 BeginnerBot6 6 600 1 1 A 0 30 1 0 0 0 0 0 1 1".split())
    expect(seek.scales and seek.opening == 1 and seek.opponent == "" and seek.unrated is False,
           f"read as {seek}")
    seek = playtakbot.Seek.parse("12 Someone 5 300 5 0 W 4 21 1 1 0 0 0 Friend 0 0".split())
    expect(seek.color == "W" and seek.halfkomi == 4 and seek.opponent == "Friend" and
           seek.unrated, f"read as {seek}")
    start = playtakbot.Start.parse("700001 Alice vs Bob black 6 600 20 0 4 30 1 1 0 0 0 1 0"
                                   .split())
    expect(start.color == takref.BLACK and start.inc == 20 and start.halfkomi == 4 and
           start.opening == 0 and start.white == "Alice", f"read as {start}")
    expect(playtakbot.Start.parse("700001 6 Alice vs Bob black 600 4 30 1 0 0".split()) is None,
           "a protocol 1 start line was read as protocol 4's")


def s_dbs_position(ctx: Context) -> None:
    """The engine is given the double black stack's first ply as TPS, and reads it back as such:
    the stack, the reserves, Black's swap placement still to come."""
    position = playtakbot.engine_position(6, 0, playtakbot.DOUBLE_BLACK_STACK, ["a1", "f6", "e5"])
    expect(position == "position tps x6/x6/x6/x6/x6/22,x5 2 1 moves f6 e5",
           f"sent {position!r}")
    expect(playtakbot.engine_position(6, 0, playtakbot.SWAP, ["a1"]) ==
           "position startpos moves a1", "a swap game is not sent from the start")
    expect(playtakbot.engine_position(6, 0, playtakbot.DOUBLE_BLACK_STACK, []) ==
           "position startpos", "an empty double black stack game is not sent from the start")
    game = playtakbot.new_game(6, 0, playtakbot.DOUBLE_BLACK_STACK, ["a1", "f6"])
    expect(game.stones == [29, 28], f"reserves {game.stones}, not 29 and 28")
    engine = subprocess.run([ctx.engine], input="tei\nteinewgame 6\n"
                            "position tps x6/x6/x6/x6/x6/22,x5 2 1\nprint\nmoves\nquit\n",
                            capture_output=True, text=True, timeout=60).stdout
    expect("tps x6/x6/x6/x6/x6/22,x5 2 1" in engine, "the engine read another position")
    placements = re.search(r"^moves (.*)$", engine, re.M).group(1).split()
    expect(len(placements) == 35 and all(re.fullmatch(r"[a-f][1-6]", m) for m in placements),
           f"Black's first move is not 35 flat placements: {placements[:8]}")


def s_seek_white(ctx: Context) -> None:
    """A seek for white, 6x6 with komi 2, played to the end; the server reads every field."""
    ctx.start()
    ctx.opponent(accept_from=BOT)
    bot = ctx.bot(["--color", "W", "--games", "1", "--tc", "20+1"])
    bot.finish()
    game = ctx.one_game()
    expect(game.white == BOT, "the bot was not white")
    expect((game.size, game.time, game.inc, game.komi, game.pieces, game.caps, game.unrated,
            game.scales, game.opening) == (6, 20, 1, 4, 30, 1, 1, False, 0),
           f"the server read the seek as {game}")
    check_game(bot, game)
    clean_lines(ctx.proxy)


def s_seek_black(ctx: Context) -> None:
    """A seek for black, 5x5 with no komi."""
    ctx.start()
    ctx.opponent(accept_from=BOT, seed=2)
    bot = ctx.bot(["--color", "B", "--games", "1", "--tc", "15+1", "--size", "5",
                   "--halfkomi", "0"])
    bot.finish()
    game = ctx.one_game()
    expect(game.black == BOT and (game.size, game.komi, game.pieces, game.caps) == (5, 0, 21, 1),
           f"wrong game: {game}")
    check_game(bot, game)
    clean_lines(ctx.proxy)


def s_small_board(ctx: Context) -> None:
    """Two 3x3 games back to back: the second seek comes after the first game."""
    ctx.start()
    ctx.opponent(accept_from=BOT, seed=3)
    bot = ctx.bot(["--games", "2", "--tc", "10+1", "--size", "3", "--halfkomi", "0"])
    bot.finish()
    records = ctx.records()
    expect(len(records) == 2, f"{len(records)} games, not 2")
    for game in records:
        check_game(bot, game)
    clean_lines(ctx.proxy)
    seeks = [line for line in ctx.proxy.read_from(BOT) if line.startswith("Seek ")]
    expect(len(seeks) == 2, f"{len(seeks)} seeks, not 2")


def s_big_board(ctx: Context) -> None:
    """8x8 with two capstones a side, where spreads run long."""
    ctx.start()
    ctx.opponent(accept_from=BOT, seed=16)
    bot = ctx.bot(["--games", "1", "--tc", "15+1", "--size", "8", "--halfkomi", "4"])
    bot.finish()
    game = ctx.one_game()
    expect((game.size, game.pieces, game.caps) == (8, 50, 2), f"wrong game: {game}")
    check_game(bot, game)
    clean_lines(ctx.proxy)


def s_accept_filter(ctx: Context) -> None:
    """--accept turns down every seek it cannot play, then takes one like BeginnerBot6's: scaled
    increment and double black stack."""
    ctx.start()
    rival = ctx.opponent(account=RIVAL, seed=4)
    rival.wait_for(rf"^Welcome {RIVAL}!", 10)
    rival.send("Seek 7 60 1 0 A 0 40 2 1 0 0 0 0 ")  # posted before the bot logs in
    bot = ctx.bot(["--accept", RIVAL, "--games", "1"])
    bot.wait_for(rf"not taking {RIVAL}'s seek \d+: 7x7", 30)
    bad = [("Seek 6 60 1 0 A 0 30 1 0 0 0 0 0 ", "rated"),
           ("Seek 5 60 1 0 A 0 21 1 1 0 0 0 0 ", "5x5"),
           ("Seek 6 60 1 0 A 0 25 1 1 0 0 0 0 ", "25 stones"),
           ("Seek 6 60 1 0 A 0 30 1 1 0 0 0 0 Someone", "only for Someone"),
           ("Seek 6 60 1 0 A 0 30 1 1 1 0 0 0 ", "tournament")]
    for line, why in bad:
        rival.send(line)
        bot.wait_for(rf"not taking {RIVAL}'s seek \d+: [^\n]*{re.escape(why)}", 10)
    rival.send("Seek 6 30 1 1 A 0 30 1 1 0 0 0 1 ")  # scaled and double black stack
    bot.finish()
    game = ctx.one_game()
    expect(game.scales and game.opening == 1, f"took the wrong seek: {game}")
    accepts = [line for line in ctx.proxy.read_from(BOT) if line.startswith("Accept")]
    expect(len(accepts) == 1, f"the bot sent {accepts}")
    check_game(bot, game)
    clean_lines(ctx.proxy)


def s_dbs_white(ctx: Context) -> None:
    """A double black stack game as White: the bot's first placement lays two black flats, and
    every move after it is one the server takes."""
    ctx.start()
    ctx.opponent(accept_from=BOT, seed=18)
    bot = ctx.bot(["--color", "W", "--opening", "dbs", "--games", "1", "--tc", "20+1"])
    bot.finish()
    game = ctx.one_game()
    expect(game.white == BOT and game.opening == 1, f"wrong game: {game}")
    check_game(bot, game)
    clean_lines(ctx.proxy)


def s_dbs_black(ctx: Context) -> None:
    """A double black stack game as Black on 5x5, its connection cut mid-game: the replay of the
    moves has to double the first one again."""
    ctx.start()
    opponent = ctx.opponent(accept_from=BOT, seed=19, delay=0.2)
    bot = ctx.bot(["--color", "B", "--opening", "dbs", "--games", "1", "--tc", "20+1",
                   "--size", "5", "--halfkomi", "0"])
    opponent.when("bot", 5, lambda: (time.sleep(0.3), ctx.proxy.drop(BOT)))
    bot.finish()
    game = ctx.one_game()
    expect(game.black == BOT and game.opening == 1 and game.size == 5, f"wrong game: {game}")
    check_game(bot, game)
    clean_lines(ctx.proxy)
    expect("resumed at move" in bot.text(), "the bot did not resume its game")


def s_drop(ctx: Context) -> None:
    """The bot's connection is cut on its own turn, then on the other side's, which moves while
    the bot is away; both times it logs in again and finishes the game from the replay."""
    ctx.start()
    opponent = ctx.opponent(accept_from=BOT, delay=0.3, seed=5)
    bot = ctx.bot(["--games", "1", "--tc", "30+1"])
    opponent.when("bot", 4, lambda: (time.sleep(0.3), ctx.proxy.drop(BOT)))
    opponent.when("me", 7, lambda: ctx.proxy.drop(BOT))
    bot.finish()
    game = ctx.one_game()
    check_game(bot, game)
    clean_lines(ctx.proxy)
    text = bot.text()
    expect(text.count("the connection dropped") == 2, "not two drops")
    expect(len(re.findall(r"game \d+ resumed at move", text)) == 2, "not two resumes")


def s_restart(ctx: Context) -> None:
    """The bot is killed in the middle of a game; a new one logs in and plays it to the end."""
    ctx.start()
    opponent = ctx.opponent(accept_from=BOT, delay=0.2, seed=6)
    first = ctx.bot(["--games", "1", "--tc", "30+1"], tag="first")
    second: list[BotProcess] = []

    def restart() -> None:
        time.sleep(0.3)
        first.kill()
        second.append(ctx.bot(["--games", "1", "--tc", "30+1"], tag="second"))

    opponent.when("bot", 5, restart)
    first.wait_for(r"game \d+:", 60)
    deadline = time.monotonic() + 60
    while not second and time.monotonic() < deadline:
        time.sleep(0.1)
    expect(bool(second), "the game never reached the restart")
    second[0].finish()
    game = ctx.one_game()
    check_game(second[0], game)
    clean_lines(ctx.proxy)
    expect("resumed" in second[0].text(), "the second bot did not resume the game")


def s_reject(ctx: Context) -> None:
    """One of the bot's moves is refused; the bot logs in again for the true position."""
    ctx.start()
    opponent = ctx.opponent(accept_from=BOT, seed=8)
    bot = ctx.bot(["--games", "1", "--tc", "30+1"])
    opponent.when("bot", 4, lambda: ctx.proxy.refuse_once.add(BOT))
    bot.finish()
    game = ctx.one_game()
    check_game(bot, game)
    expect("the server rejected a move" in bot.text(), "the bot never saw the rejection")
    expect("resumed at move" in bot.text(), "the bot did not resync")


def s_reject_always(ctx: Context) -> None:
    """Every move refused is a rules disagreement: two resyncs, then resign."""
    ctx.start()
    opponent = ctx.opponent(accept_from=BOT, seed=9)
    bot = ctx.bot(["--games", "1", "--tc", "30+1"])
    ctx.proxy.refuse = lambda name: name == BOT and opponent.ply() >= 4
    bot.finish()
    game = ctx.one_game()
    expect(bot_lost(game), f"the bot did not resign: {game.result}")
    expect("after 2 resyncs; resigning" in bot.text(), "not two resyncs before resigning")
    check_game(bot, game)


def s_abandon(ctx: Context) -> None:
    """The other side leaves for good: the bot wins when the window closes and seeks again."""
    ctx.start(reconnect=3)
    ctx.opponent(accept_from=BOT, seed=10, actions={3: "drop", 2: "drop"})
    bot = ctx.bot(["--games", "2", "--tc", "60+1"])
    bot.wait_for(r"the other side quit", 60)
    game = ctx.one_game()
    expect(bot_won(game), f"the bot did not win: {game.result}")
    check_game(bot, game)
    deadline = time.monotonic() + 10
    while len([line for line in ctx.proxy.read_from(BOT) if line.startswith("Seek ")]) < 2:
        expect(time.monotonic() < deadline, "the bot did not seek again")
        time.sleep(0.1)
    clean_lines(ctx.proxy)


def s_opponent_returns(ctx: Context) -> None:
    """The other side drops and comes back inside the window; the game goes on."""
    ctx.start()
    ctx.opponent(accept_from=BOT, seed=11, actions={3: "away:2", 2: "away:2"})
    bot = ctx.bot(["--games", "1", "--tc", "30+1"])
    bot.finish()
    game = ctx.one_game()
    expect("the other side quit" not in bot.text(), "the game was abandoned")
    check_game(bot, game)
    clean_lines(ctx.proxy)
    expect("has disconnected" in bot.text() and "has reconnected" in bot.text(),
           "the bot was not told of the other side leaving and coming back")


def s_draw_undo(ctx: Context) -> None:
    """A draw offer and an undo request are declined by ignoring them."""
    ctx.start()
    actions = {1: "draw", 2: "draw", 3: "undo", 4: "undo"}
    ctx.opponent(accept_from=BOT, seed=12, actions=actions)
    bot = ctx.bot(["--games", "1", "--tc", "20+1"])
    bot.finish()
    game = ctx.one_game()
    check_game(bot, game)
    clean_lines(ctx.proxy)
    expect(game.result != "1/2-1/2", "the game was drawn")
    expect(not any(line.endswith(" Undo") for line in ctx.proxy.sent_to(BOT)),
           "a move was undone")
    expect("draw is offered" in bot.text() and "undo is asked" in bot.text(),
           "the bot did not see the offer and the request")


def s_flag(ctx: Context) -> None:
    """The other side stops moving and loses on time."""
    ctx.start()
    ctx.opponent(accept_from=BOT, seed=13, actions={3: "stall", 2: "stall"})
    bot = ctx.bot(["--games", "1", "--tc", "8+0"])
    bot.finish(120)
    game = ctx.one_game()
    expect(bot_won(game), f"not a win on time: {game.result}")
    check_game(bot, game)
    clean_lines(ctx.proxy)


def s_blitz(ctx: Context) -> None:
    """Five seconds a side against an instant opponent: the bot keeps its clock."""
    ctx.start()
    ctx.opponent(accept_from=BOT, delay=0.0, seed=14)
    bot = ctx.bot(["--games", "1", "--tc", "5+0"])
    bot.finish(120)
    game = ctx.one_game()
    expect(not bot_lost(game), f"the bot lost on time; see {bot.path}")
    check_game(bot, game)
    clean_lines(ctx.proxy)


def s_depth(ctx: Context) -> None:
    """--depth 3 on a long clock: no search goes deeper, and the clock does not take over."""
    ctx.start()
    ctx.opponent(accept_from=BOT, seed=20)
    bot = ctx.bot(["--games", "1", "--tc", "60+1", "--depth", "3"])
    bot.finish()
    game = ctx.one_game()
    check_game(bot, game)
    depths = [int(d) for d in re.findall(rf"{BOT} [+-]\d+\.\d+/(\d+) ", bot.text())]
    expect(depths and max(depths) == 3, f"the bot searched to depths {sorted(set(depths))}")
    clean_lines(ctx.proxy)


def s_kicked(ctx: Context) -> None:
    """Logging in to the account elsewhere ends the session, without a fight for it."""
    ctx.start()
    bot = ctx.bot(["--tc", "60+1"])
    bot.wait_for(r"seeking", 30)
    ctx.opponent(account=BOT)
    expect(bot.wait(30) == 1, f"the bot exited {bot.process.returncode}, not 1")
    expect("logged in somewhere else" in bot.text(), "the bot did not say why it stopped")
    time.sleep(3)
    logins = [line for _, _, way, line in ctx.proxy.log
              if way == ">" and line.startswith(f"Login {BOT} ")]
    expect(len(logins) == 1, f"the bot logged in {len(logins)} times: it came back")


def s_bad_password(ctx: Context) -> None:
    """A wrong password stops the bot with a message, rather than retrying."""
    ctx.start()
    bot = ctx.bot(["--tc", "60+1"], password="wrongpass")
    expect(bot.wait(30) == 1, f"the bot exited {bot.process.returncode}, not 1")
    expect("refused the login" in bot.text(), "the bot did not say the login was refused")


def s_guest_drop(ctx: Context) -> None:
    """A guest's connection is cut mid-game; its token brings back the same guest and game."""
    ctx.start()
    bot = ctx.bot(["--games", "1", "--tc", "30+1"], guest=True)
    guest = bot.wait_for(r"logged in as (Guest\d+)", 30).group(1)
    opponent = ctx.opponent(account=RIVAL, accept_from=guest, seed=15)
    opponent.when("bot", 4, lambda: (time.sleep(0.3), ctx.proxy.drop(guest)))
    bot.finish()
    game = ctx.one_game()
    check_game(bot, game, name=guest)
    clean_lines(ctx.proxy, guest)
    expect("resumed at move" in bot.text(), "the guest did not resume its game")


def s_live(ctx: Context) -> None:
    """On playtak.com: a private, unrated game against a guest run here, with the bot's connection
    cut once on its own turn. Only with --live."""
    assert ctx.live is not None, "only with --live"
    account, password = ctx.live
    ctx.start_live()
    opponent = ctx.opponent(accept_from=account, delay=0.5, seed=17)
    opponent.wait_for(r"^Welcome \S+!$", 30)
    bot = ctx.bot(["--opponent", opponent.name, "--games", "1", "--tc", "60+1"],
                  account=account, password=password)
    # A road takes at least six stones, so the game is still on at ply 6.
    opponent.when("bot", 6, lambda: (time.sleep(0.5), ctx.proxy.drop(account)))
    bot.finish(900)
    expect(len(opponent.finished) == 1, f"the guest saw {len(opponent.finished)} games end")
    game = opponent.finished[0]
    check_game(bot, game, name=account)
    clean_lines(ctx.proxy, account)
    expect("resumed at move" in bot.text(), "the bot did not resume its game")


SCENARIOS = {name[2:].replace("_", "-"): f for name, f in list(globals().items())
             if name.startswith("s_")}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("only", nargs="*", help="run the scenarios whose names hold these")
    parser.add_argument("--engine", default=str(ROOT / ("yapper.exe" if os.name == "nt"
                                                        else "yapper")))
    parser.add_argument("--live", nargs="?", const=LIVE_ACCOUNT, metavar="ACCOUNT",
                        help=f"then a game on playtak.com, as {LIVE_ACCOUNT} unless named")
    parser.add_argument("--serve", type=int, metavar="PORT",
                        help="run the stand-in alone, with the accounts YapperTest and Rival")
    parser.add_argument("--keep", action="store_true", help="keep the logs and PTN files")
    args = parser.parse_args()

    if args.serve:
        stand = Stand(args.serve)
        print(f"stand-in on 127.0.0.1:{stand.port}; {BOT} and {RIVAL} log in with {PASSWORD}; "
              "Ctrl+C stops")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            stand.close()
        return 0

    chosen = {n: f for n, f in SCENARIOS.items() if not args.only or any(w in n for w in args.only)}
    live = None
    if args.live:
        if not playtak.ENGINES.search(args.live):
            parser.error(f"{args.live} holds neither 'bot' nor 'yapper', so tools/playtak.py "
                         "would count its games as games between people")
        live = (args.live, os.environ.get("PLAYTAK_PASSWORD") or
                getpass.getpass(f"PlayTak password for {args.live}: "))
    else:
        chosen.pop("live", None)
    folder = Path(tempfile.mkdtemp(prefix="playtaktest-"))
    failed = 0
    for name, scenario in chosen.items():
        if name == "live" and failed:
            print("live               skipped: a local scenario failed", flush=True)
            continue
        ctx = Context(name, folder, args.engine, live)
        started = time.monotonic()
        try:
            scenario(ctx)
            verdict = "ok"
        except Failure as error:
            verdict, failed = f"FAILED: {error}", failed + 1
        except Exception as error:  # a broken scenario is a failure too, not a crash
            verdict, failed = f"FAILED: {type(error).__name__}: {error}", failed + 1
        finally:
            ctx.close()
        print(f"{name:<18} {time.monotonic() - started:6.1f}s  {verdict}", flush=True)
    kept = failed or args.keep
    print(f"{len(chosen) - failed} of {len(chosen)} passed" + (f"; logs in {folder}" if kept
                                                               else ""))
    if not kept:
        shutil.rmtree(folder, ignore_errors=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
