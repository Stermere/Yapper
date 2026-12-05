"""
match.py - play two TEI engines against each other, and decide when to stop.

    python tools/match.py --dev ./yapper.exe --base external/baselines/old.exe --sprt
    python tools/match.py --dev ./yapper.exe --base external/engines/opponent.exe \
        --tc 60+0.6 --games 200 --ptn external/games/gauntlet.ptn

Each opening is played as a pair with colours reversed, so the book's own bias cancels and
the pair is the unit of evidence. A pentanomial SPRT reads pairs, which is why it needs far
fewer games than counting wins would. Every move is refereed by tools/takref.py rather than
trusted, and an illegal move or a crash loses the game on the spot.

Games are written as PTN: open the file in https://ptn.ninja, or use tools/ptnlink.py.
Progress goes to external/games/live/<name>.json as well, named after the PTN, which
tools/progress.py shows live however the match was started.

An SPRT plays until it reaches a bound, however long that takes: there is no cap unless --games
sets one. The status file holds everything needed to carry on, saved after every pair, so any stop
(a pause, Ctrl+C, a kill, a reboot) loses only the pairs being played, and --resume with the same
--ptn or --status carries on. A file <name>.pause beside the status asks a running match to stop:
`now` at once, anything else once the pairs being played end. tools/matchq.py queues matches and
does all of this for them.

Read docs/TESTING.md before trusting a result. One change per test, and do not read the
number early: stopping when it looks good is what the SPRT exists to replace.

Stdlib only.
"""

from __future__ import annotations

import argparse
import ctypes
import datetime
import hashlib
import itertools
import json
import math
import multiprocessing
import os
import queue
import random
import subprocess
import sys
import threading
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import takref

# racetrack's limit, and well past anything a sane game reaches.
MAX_PLIES = 1000

# How long past its clock an engine is given before it is presumed hung.
HANG_SECONDS = 5.0

LIVE = Path(__file__).resolve().parent.parent / "external" / "games" / "live"
COLLAPSE = 0.0125  # a clock under this share of its base has collapsed

# The rungs of docs/TESTING.md, each about four times the last, with the table each side gets
# there unless its options name one: a longer search fills a bigger one.
LADDER = {"vstc": ("2+0.02", 64), "stc": ("8+0.08", 64), "ltc": ("30+0.3", 128),
          "vltc": ("120+1.2", 256)}

PAUSED = 3  # the exit code of a match that stopped on request, with its state saved


def rung_hash(tc: str) -> int:
    """The table a rung plays with, or 0 for a clock given in seconds."""
    return LADDER.get(tc.lower(), ("", 0))[1]


class _FileTime(ctypes.Structure):
    _fields_ = [("low", ctypes.c_ulong), ("high", ctypes.c_ulong)]


def alive(pid: int | None, touched: float | None = None) -> bool:
    """Whether the process that wrote a status still runs. Windows hands a dead process's number
    to new ones within seconds, so with `touched`, the status's last update, a process created
    after it is another one: the run's own was there to write it. Without the check, a killed run
    showed as stalled whenever something short-lived took its number."""
    if not pid:
        return False
    if os.name != "nt":
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        return True
    # Never os.kill on Windows: there it terminates the process whatever the signal.
    kernel = ctypes.WinDLL("kernel32")
    kernel.OpenProcess.restype = ctypes.c_void_p
    kernel.GetExitCodeProcess.argtypes = (ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong))
    kernel.GetProcessTimes.argtypes = (ctypes.c_void_p,) + (ctypes.POINTER(_FileTime),) * 4
    kernel.CloseHandle.argtypes = (ctypes.c_void_p,)
    handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return False
    code = ctypes.c_ulong()
    times = [_FileTime() for _ in range(4)]
    ok = kernel.GetExitCodeProcess(handle, ctypes.byref(code)) and code.value == 259  # STILL_ACTIVE
    if ok and touched is not None:
        ok = kernel.GetProcessTimes(handle, *(ctypes.byref(t) for t in times))
        # 100 ns since 1601 to seconds since 1970; a twentieth of a second for rounding.
        created = ((times[0].high << 32) | times[0].low) / 1e7 - 11644473600.0
        ok = bool(ok) and created <= touched + 0.05
    kernel.CloseHandle(handle)
    return bool(ok)


def score_of_elo(elo: float) -> float:
    return 1.0 / (1.0 + 10.0 ** (-elo / 400.0))


def elo_of_score(score: float) -> float:
    score = min(max(score, 1e-6), 1.0 - 1e-6)
    return -400.0 * math.log10(1.0 / score - 1.0)


def constrained_pdf(pdf: list[tuple[float, float]], mean: float) -> list[float]:
    """The maximum-likelihood distribution with this expected score.

    pdf is (score, probability). The solution is p / (1 + t * (score - mean)) for the one t
    that gives the required mean, and the mean is monotonic in t, so bisection finds it.
    """
    def excess(t: float) -> float:
        return sum(p * (a - mean) / (1.0 + t * (a - mean)) for a, p in pdf)

    low = -1.0 / (max(a for a, _ in pdf) - mean) + 1e-12
    high = 1.0 / (mean - min(a for a, _ in pdf)) - 1e-12
    for _ in range(200):
        t = (low + high) / 2.0
        if excess(t) > 0.0:
            low = t
        else:
            high = t
    return [p / (1.0 + t * (a - mean)) for a, p in pdf]


def pentanomial_llr(pairs: list[int], elo0: float, elo1: float) -> float:
    """Log-likelihood ratio of a GSPRT on [LL, LD, LW+DD, WD, WW] pair counts."""
    total = sum(pairs)
    if total == 0:
        return 0.0
    # A category never seen must not read as impossible.
    counts = [max(c, 1e-3) for c in pairs]
    n = sum(counts)
    scores = (0.0, 0.25, 0.5, 0.75, 1.0)
    pdf = [(a, c / n) for a, c in zip(scores, counts)]
    h0 = constrained_pdf(pdf, score_of_elo(elo0))
    h1 = constrained_pdf(pdf, score_of_elo(elo1))
    return sum(c * math.log(p1 / p0) for c, p0, p1 in zip(pairs, h0, h1))


def pair_elo(pairs: list[int]) -> tuple[float, float]:
    """Elo and its 95% half-width, from the variance of the pairs themselves."""
    n = sum(pairs)
    if n == 0:
        return 0.0, 0.0
    scores = (0.0, 0.25, 0.5, 0.75, 1.0)
    mean = sum(a * c for a, c in zip(scores, pairs)) / n
    variance = sum(c * (a - mean) ** 2 for a, c in zip(scores, pairs)) / n
    error = 1.96 * math.sqrt(variance / n)
    return (elo_of_score(mean),
            (elo_of_score(mean + error) - elo_of_score(mean - error)) / 2.0)


class EngineError(Exception):
    pass


class Engine:
    """One TEI process. Reads on its own thread so a hung engine can be timed out."""

    def __init__(self, command: list[str], options: dict[str, str],
                 soft: dict[str, str] | None = None):
        """`soft` options are sent only to an engine that declares them, and give way to
        `options`: a rung's table size, which a rival may call something else or not have."""
        self.command = command
        self.options = options
        self.soft = soft or {}
        self.name = Path(command[0]).stem
        self.process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.DEVNULL, text=True, bufsize=1)
        self.lines: queue.Queue[str | None] = queue.Queue()
        threading.Thread(target=self._reader, daemon=True).start()
        self.send("tei")
        declared = set()
        while True:
            line = self.read(10.0)
            if line.startswith("id name "):
                self.name = line[8:].strip()
            elif line.startswith("option name "):
                declared.add(line.split()[2])
            elif line.strip() == "teiok":
                break
        for name, value in options.items():
            if name == "HalfKomi" and "HalfKomi" not in declared:
                if value != "0":
                    raise EngineError(f"{self.name} has no HalfKomi option")
                continue
            self.send(f"setoption name {name} value {value}")
        for name, value in self.soft.items():
            if name in declared and name not in options:
                self.send(f"setoption name {name} value {value}")

    def _reader(self) -> None:
        for line in self.process.stdout:
            self.lines.put(line)
        self.lines.put(None)

    def send(self, line: str) -> None:
        try:
            self.process.stdin.write(line + "\n")
            self.process.stdin.flush()
        except OSError as error:
            raise EngineError(f"{self.name} stopped listening") from error

    def read(self, timeout: float) -> str:
        try:
            line = self.lines.get(timeout=max(timeout, 0.001))
        except queue.Empty:
            raise EngineError(f"{self.name} hung") from None
        if line is None:
            raise EngineError(f"{self.name} exited")
        return line

    def wait_ready(self) -> None:
        self.send("isready")
        deadline = time.monotonic() + 30.0
        while self.read(deadline - time.monotonic()).strip() != "readyok":
            pass

    def close(self) -> None:
        try:
            self.send("quit")
            self.process.wait(timeout=2)
        except (EngineError, subprocess.TimeoutExpired):
            self.process.kill()


@dataclass
class Limits:
    base: float = 0.0
    inc: float = 0.0
    nodes: int = 0
    depth: int = 0
    soft_nodes: int = 0  # datagen's budget: the engine cuts off at 4 times it

    def go(self, clocks: list[float]) -> str:
        if self.soft_nodes:
            return f"go softnodes {self.soft_nodes}" + (f" nodes {self.nodes}" if self.nodes else "")
        if self.nodes:
            return f"go nodes {self.nodes}"
        if self.depth:
            return f"go depth {self.depth}"
        return (f"go wtime {int(clocks[0] * 1000)} btime {int(clocks[1] * 1000)} "
                f"winc {int(self.inc * 1000)} binc {int(self.inc * 1000)}")


@dataclass
class GameResult:
    ptn_result: str          # R-0, 0-R, F-0, 0-F, 1/2-1/2, 1-0, 0-1
    termination: str
    moves: list[str] = field(default_factory=list)
    comments: list[str] = field(default_factory=list)
    opening_length: int = 0
    low: tuple[float, float] = (1.0, 1.0)  # each colour's lowest clock, a share of its base

    def score_for_white(self) -> float:
        if self.ptn_result in ("R-0", "F-0", "1-0"):
            return 1.0
        if self.ptn_result in ("0-R", "0-F", "0-1"):
            return 0.0
        return 0.5


def play_game(white: Engine, black: Engine, opening: list[str], size: int, halfkomi: int,
              limits: tuple[Limits, Limits]) -> GameResult:
    """`limits` is by colour: an unequal match is how the harness itself gets tested."""
    game = takref.Game(size, halfkomi)
    played: list[str] = []
    comments: list[str] = []
    seen: dict[str, int] = {game.key(): 1}

    for engine in (white, black) if white is not black else (white,):
        engine.send(f"teinewgame {size}")
        engine.wait_ready()

    for move in opening:
        game.play(move)
        played.append(takref.canonical(move))
        comments.append("book")
        seen[game.key()] = seen.get(game.key(), 0) + 1

    clocks = [limits[takref.WHITE].base, limits[takref.BLACK].base]
    low = [1.0, 1.0]

    def finish(result: str, reason: str = "") -> GameResult:
        return GameResult(result, reason, played, comments, len(opening), (low[0], low[1]))

    while True:
        result = game.result()
        if result is not None:
            return finish(result)
        if seen[game.key()] >= 3:
            return finish("1/2-1/2", "threefold repetition")
        if len(played) >= MAX_PLIES:
            return finish("1/2-1/2", f"reached {MAX_PLIES} plies")

        color = game.to_move
        engine = white if color == takref.WHITE else black
        forfeit = "0-1" if color == takref.WHITE else "1-0"
        side = "white" if color == takref.WHITE else "black"
        mine = limits[color]
        timed = not (mine.nodes or mine.depth or mine.soft_nodes)

        position = "position startpos" + (" moves " + " ".join(played) if played else "")
        started = time.monotonic()
        try:
            engine.send(position)
            engine.send(mine.go(clocks))
            deadline = started + (clocks[color] if timed else 3600.0) + HANG_SECONDS
            move, comment = None, ""
            while move is None:
                line = engine.read(deadline - time.monotonic())
                if line.startswith("bestmove"):
                    parts = line.split()
                    move = parts[1] if len(parts) > 1 else ""
                elif line.startswith("info") and " score " in line:
                    words = line.split()
                    depth = words[words.index("depth") + 1] if "depth" in words else "?"
                    if "cp" in words:
                        cp = int(words[words.index("cp") + 1])
                        # PTN comments read from white's side, as racetrack writes them.
                        cp = cp if color == takref.WHITE else -cp
                        comment = f"{cp / 100:+.2f}/{depth}"
                    elif "mate" in words:
                        # In plies, as the engine counts them. Written as text, so a proved
                        # result does not leave the last cp score standing in the game.
                        plies = int(words[words.index("mate") + 1])
                        plies = plies if color == takref.WHITE else -plies
                        comment = f"M{plies:+d}/{depth}"
        except EngineError as error:
            engine.process.kill()
            return finish(forfeit, f"{side}: {error}")

        elapsed = time.monotonic() - started
        try:
            move = takref.canonical(move)
        except ValueError:
            return finish(forfeit, f"{side} sent a malformed move: {move!r}")
        if move not in game.legal_moves():
            return finish(forfeit, f"{side} made an illegal move: {move}")

        if timed:
            if elapsed > clocks[color]:
                return finish(forfeit, f"{side} lost on time")
            if mine.base > 0:
                low[color] = min(low[color], (clocks[color] - elapsed) / mine.base)
            clocks[color] += mine.inc - elapsed

        game.play(move)
        played.append(move)
        comments.append(f"{comment} {elapsed:.2f}s".strip())
        seen[game.key()] = seen.get(game.key(), 0) + 1


def write_ptn(path: Path, result: GameResult, white: str, black: str, size: int, halfkomi: int,
              clock: str, round_number: int, site: str = "Yapper match", opening: str = "") -> None:
    today = datetime.date.today()
    tags = [("Site", site),("Date", f"{today.year}.{today.month:02}.{today.day:02}"),
            ("Round", str(round_number)), ("Player1", white), ("Player2", black),
            ("Size", str(size)), ("Clock", clock), ("Result", result.ptn_result)]
    if halfkomi:
        tags.append(("Komi", f"{halfkomi / 2:g}"))
    if opening:
        tags.append(("Opening", opening))  # PTN Ninja's: "double black stack" doubles the first ply

    # PTN Ninja refuses a file with a tag it does not know, so a game's ending goes in a
    # comment rather than racetrack's Termination tag.
    comments = list(result.comments)
    if result.termination and comments:
        comments[-1] = f"{comments[-1]} {result.termination}".strip()

    lines = [f'[{name} "{value}"]' for name, value in tags] + [""]
    plies = list(zip(result.moves, comments))
    for number, start in enumerate(range(0, len(plies), 2), 1):
        chunk = plies[start:start + 2]
        text = " ".join(f"{move} {{{comment}}}" if comment else move for move, comment in chunk)
        lines.append(f"{number}. {text}")
    lines[-1] += f" {result.ptn_result}"
    with path.open("a", encoding="utf-8", newline="\n") as out:
        out.write("\n".join(lines) + "\n\n")


def write_status(path: Path, status: dict, tally: Tally, llr: float | None) -> bool:
    """For tools/progress.py. A reader holding the file must never cost the match a game, so a
    write that fails is skipped and the next pair writes again."""
    elo, error = pair_elo(tally.pairs)
    status.update(updated=time.time(), games=tally.games, w=tally.wins, l=tally.losses,
                  d=tally.draws, pairs=tally.pairs, elo=elo, err=error, llr=llr,
                  endings=tally.endings)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(status), encoding="utf-8")
        os.replace(temp, path)
        return True
    except OSError:
        return False


class Tally:
    def __init__(self):
        self.wins = self.losses = self.draws = 0
        self.pairs = [0, 0, 0, 0, 0]  # dev's score in the pair: 0, .5, 1, 1.5, 2
        self.games = 0
        self.endings: dict[str, int] = {}

    def add_pair(self, first: float, second: float) -> None:
        for score in (first, second):
            self.wins += score == 1.0
            self.losses += score == 0.0
            self.draws += score == 0.5
        self.games += 2
        self.pairs[int((first + second) * 2)] += 1

    def line(self) -> str:
        elo, error = pair_elo(self.pairs)
        return (f"{self.games:6} games  +{self.wins} -{self.losses} ={self.draws}  "
                f"Elo {elo:+7.1f} +/- {error:5.1f}  pairs {self.pairs}")


def limit_text(tc: str, nodes: int, depth: int, soft_nodes: int = 0,
               rung: str | None = None) -> str:
    if soft_nodes:
        return f"{soft_nodes} soft nodes a move"
    if nodes:
        return f"{nodes} nodes a move"
    if depth:
        return f"depth {depth}"
    return f"{rung} {tc}s, Hash {rung_hash(rung)} unless set" if rung else f"{tc}s"


def summary(args: argparse.Namespace, names: tuple[str, str], tally: Tally, llr: float | None,
            bounds: tuple[float, float], verdict: str | None, seconds: float) -> list[str]:
    """The result in one block, for a reader rather than tools/progress.py: every line is
    labelled so none can be taken for the running tally the tools parse."""
    elo, error = pair_elo(tally.pairs)
    elo += 0.0  # an even score is -0.0
    score = (tally.wins + tally.draws / 2) / tally.games if tally.games else 0.0
    dev_limit = limit_text(args.tc, args.dev_nodes, args.dev_depth, args.dev_softnodes, args.rung)
    base_limit = limit_text(args.tc, args.base_nodes, args.base_depth, args.base_softnodes,
                            args.rung)
    limits = dev_limit if dev_limit == base_limit else f"{dev_limit} against {base_limit}"
    book = f"{Path(args.book).name}, seed {args.seed}" if args.book else f"no book, seed {args.seed}"
    lines = [
        f"Dev   | {names[0]} ({Path(args.dev).name})",
        f"Base  | {names[1]} ({Path(args.base).name})",
        f"Elo   | {elo:+.1f} +- {error:.1f} (95%), score {100 * score:.1f}%",
        f"Match | {limits}, {args.size}x{args.size}, half komi {args.halfkomi}, {book}, "
        f"{args.concurrency} at once, {seconds:.0f}s",
    ]
    if args.dev_options or args.base_options:
        lines.append(f"Opts  | dev {args.dev_options or 'none'}; base {args.base_options or 'none'}")
    if args.sprt:
        # Only a bound is a result. A capped test that stops short of one is unfinished.
        unfinished = ("PAUSED, not a result: --resume carries it on" if verdict == "PAUSED" else
                      "INCONCLUSIVE at the cap, not a result: --resume --games 0 carries it on")
        lines.append(f"LLR   | {llr or 0.0:.2f} ({bounds[0]:.2f}, {bounds[1]:.2f}) "
                     f"[{args.elo0:.2f}, {args.elo1:.2f}] "
                     f"{verdict if verdict in ('PASSED', 'FAILED') else unfinished}")
    elif verdict == "PAUSED":
        lines.append("State | paused, not a result: --resume carries it on")
    lines += [f"Games | N: {tally.games} W: {tally.wins} L: {tally.losses} D: {tally.draws}",
              f"Penta | {tally.pairs}"]
    if tally.endings:
        lines.append("Ends  | " + ", ".join(f"{k} {v}" for k, v in sorted(tally.endings.items())))
    return lines


def read_book(path: str | None, size: int) -> list[list[str]]:
    if path:
        book = []
        for line in Path(path).read_text().splitlines():
            line = line.split("#")[0].strip()
            if line:
                book.append(line.split())
        return book
    # Without a book, the first two stones are all that varies.
    squares = [takref.square_name(r, f) for r in range(size) for f in range(size)]
    return [[a, b] for a in squares for b in squares if a != b]


def parse_tc(text: str) -> tuple[float, float]:
    """base+increment in seconds, or a rung of LADDER by name."""
    base, _, inc = LADDER.get(text.lower(), (text,))[0].partition("+")
    return float(base), float(inc or 0.0)


def split_options(text: str | None) -> dict[str, str]:
    options = {}
    for item in (text or "").split(","):
        if item:
            name, _, value = item.partition("=")
            options[name] = value
    return options


@dataclass
class Config:
    dev_command: list[str]
    base_command: list[str]
    dev_options: dict[str, str]
    base_options: dict[str, str]
    dev_limits: Limits
    base_limits: Limits
    book: list[list[str]]
    size: int
    halfkomi: int
    soft: dict[str, str] = field(default_factory=dict)


# Each worker is a process, not a thread. The referee is slow Python, and on a thread it
# would hold the GIL while another game's clock ran, flagging engines for the runner's own
# delay.
WORKER: dict = {}


def worker_start(config: Config) -> None:
    WORKER["config"] = config
    WORKER["dev"] = Engine(config.dev_command, config.dev_options, config.soft)
    WORKER["base"] = Engine(config.base_command, config.base_options, config.soft)
    threading.Thread(target=die_with_parent, daemon=True).start()


def die_with_parent() -> None:
    """Windows leaves a pool's workers playing when the match is killed, and their games would
    steal the clock from the run that resumes it."""
    multiprocessing.parent_process().join()
    for side in ("dev", "base"):
        WORKER[side].process.kill()
    os._exit(1)


def revived(engine: Engine) -> Engine:
    """A crash costs one game, not every game after it."""
    if engine.process.poll() is None:
        return engine
    return Engine(engine.command, engine.options, engine.soft)


def run_pair(index: int) -> tuple[int, list[tuple[GameResult, str, str, bool]]]:
    config: Config = WORKER["config"]
    opening = config.book[index % len(config.book)]
    games = []
    for dev_is_white in (True, False):
        dev = WORKER["dev"] = revived(WORKER["dev"])
        base = WORKER["base"] = revived(WORKER["base"])
        white, black = (dev, base) if dev_is_white else (base, dev)
        limits = ((config.dev_limits, config.base_limits) if dev_is_white
                  else (config.base_limits, config.dev_limits))
        result = play_game(white, black, opening, config.size, config.halfkomi, limits)
        games.append((result, white.name, black.name, dev_is_white))
    return index, games


def make_parser() -> argparse.ArgumentParser:
    default_engine = "./yapper.exe" if os.name == "nt" else "./yapper"
    parser = argparse.ArgumentParser(description="Play two TEI engines against each other.")
    parser.add_argument("--dev", default=default_engine)
    parser.add_argument("--base", help="required, except by --resume, which has it saved")
    parser.add_argument("--dev-arg", help="an argument for the dev binary, such as tei")
    parser.add_argument("--base-arg")
    parser.add_argument("--dev-options", help="NAME=VALUE,NAME=VALUE")
    parser.add_argument("--base-options")
    parser.add_argument("--size", type=int, default=6)
    parser.add_argument("--halfkomi", type=int, default=4,
                        help="default 4: two komi on 6x6 is where top engines are compared")
    parser.add_argument("--tc", default="stc",
                        help="base+increment in seconds, or a rung of docs/TESTING.md: vstc "
                             "2+0.02, stc 8+0.08 (the default), ltc 30+0.3, vltc 120+1.2")
    parser.add_argument("--dev-nodes", type=int, default=0, help="a fixed nodes limit, per move")
    parser.add_argument("--base-nodes", type=int, default=0)
    parser.add_argument("--dev-depth", type=int, default=0, help="a fixed depth limit, per move")
    parser.add_argument("--base-depth", type=int, default=0)
    parser.add_argument("--dev-softnodes", type=int, default=0,
                        help="datagen's budget, per move: no iteration begun past it, cut at 4x")
    parser.add_argument("--base-softnodes", type=int, default=0)
    parser.add_argument("--book", help="one opening per line, as PTN moves")
    parser.add_argument("--games", type=int, default=0,
                        help="stop here; 0 means 100, and under --sprt no cap: a verdict")
    parser.add_argument("--concurrency", type=int, default=max(1, (os.cpu_count() or 2) // 2))
    parser.add_argument("--sprt", action="store_true")
    parser.add_argument("--elo0", type=float, default=0.0)
    parser.add_argument("--elo1", type=float, default=5.0)
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument("--beta", type=float, default=0.05)
    parser.add_argument("--ptn", help="append every game here, in PTN")
    parser.add_argument("--label", help="what tools/progress.py calls it; default dev vs base")
    parser.add_argument("--status", help="progress as JSON; default external/games/live/<name>.json")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--resume", action="store_true",
                        help="carry on the run saved under this --ptn or --status; alone, with "
                             "the command line it was started with")
    return parser


def status_path_of(args: argparse.Namespace) -> Path:
    if args.status:
        return Path(args.status)
    return LIVE / f"{Path(args.ptn).stem if args.ptn else f'match-{os.getpid()}'}.json"


def read_saved(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def digest(path: str) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def to_ranges(indices: set[int]) -> list[list[int]]:
    """Pairs played, as [first, last] runs: a few numbers however long the match."""
    runs: list[list[int]] = []
    for i in sorted(indices):
        if runs and runs[-1][1] == i - 1:
            runs[-1][1] = i
        else:
            runs.append([i, i])
    return runs


def from_ranges(runs: list[list[int]]) -> set[int]:
    return {i for first, last in runs for i in range(first, last + 1)}


def pause_request(path: Path) -> str | None:
    """None, `now`, or `drain`: let the pairs being played end first."""
    try:
        text = path.read_text(encoding="utf-8").strip().lower()
    except OSError:
        return None
    return "now" if text == "now" else "drain"


def has_flag(argv: list[str], flag: str) -> bool:
    return any(a == flag or a.startswith(flag + "=") for a in argv)


def main(argv: list[str] | None = None) -> int:
    parser = make_parser()
    given = sys.argv[1:] if argv is None else list(argv)
    args = parser.parse_args(given)
    if args.resume and not (args.ptn or args.status):
        parser.error("--resume needs the --ptn or --status the run was saved under")
    status_path = status_path_of(args)
    saved = read_saved(status_path)
    effective = [a for a in given if a != "--resume"]

    if saved and not saved.get("finished") and alive(saved.get("pid"), saved.get("updated")):
        print(f"{status_path} belongs to a match still playing, pid {saved['pid']}",
              file=sys.stderr)
        return 2
    if args.resume:
        if not saved or "resume" not in saved:
            print(f"nothing to resume at {status_path}", file=sys.stderr)
            return 2
        if saved.get("verdict") in ("PASSED", "FAILED"):
            print(f"{status_path.stem} is decided already: {saved['verdict']}")
            return 0
        if args.base is None:
            old = saved["resume"]["argv"]
            if not has_flag(old, "--tc"):
                old = ["--tc", "ltc"] + old  # saved while ltc was the default
            effective = old + effective
            args = parser.parse_args(effective)
            args.resume = True
    elif saved and saved.get("resume") and not saved.get("finished"):
        print(f"an unfinished match is saved at {status_path}: --resume carries it on, or delete "
              f"the file to start again", file=sys.stderr)
        return 2
    if args.base is None:
        parser.error("--base is required")
    if not has_flag(effective, "--tc"):
        # Saved with its clock, so a resume never leans on a default that may change.
        effective += ["--tc", args.tc]

    args.rung = args.tc.lower() if args.tc.lower() in LADDER else None
    if args.rung:
        args.tc = LADDER[args.rung][0]

    book = read_book(args.book, args.size)
    random.Random(args.seed).shuffle(book)
    fixed = all((nodes or depth or soft) for nodes, depth, soft in
                ((args.dev_nodes, args.dev_depth, args.dev_softnodes),
                 (args.base_nodes, args.base_depth, args.base_softnodes)))
    games = args.games or (None if args.sprt else 100)
    if fixed:
        # At fixed nodes or depth both engines repeat themselves, so a pair from an opening
        # already played is the same two games again, and counts twice: E144's regime test.
        if games is None:
            games = 2 * len(book)
        elif (games + 1) // 2 > len(book):
            print(f"{games} games at fixed nodes or depth need {(games + 1) // 2} openings and the "
                  f"book has {len(book)}: the rest would repeat games move for move",
                  file=sys.stderr)
            return 2
    pair_count = None if games is None else (games + 1) // 2

    base_time, inc = parse_tc(args.tc)
    # Windows will not start a relative path written with forward slashes.
    dev_path, base_path = str(Path(args.dev).resolve()), str(Path(args.base).resolve())
    config = Config(
        dev_command=[dev_path] + ([args.dev_arg] if args.dev_arg else []),
        base_command=[base_path] + ([args.base_arg] if args.base_arg else []),
        dev_options={**split_options(args.dev_options), "HalfKomi": str(args.halfkomi)},
        base_options={**split_options(args.base_options), "HalfKomi": str(args.halfkomi)},
        dev_limits=Limits(base_time, inc, args.dev_nodes, args.dev_depth, args.dev_softnodes),
        base_limits=Limits(base_time, inc, args.base_nodes, args.base_depth, args.base_softnodes),
        book=book, size=args.size, halfkomi=args.halfkomi,
        soft={"Hash": str(LADDER[args.rung][1])} if args.rung else {})

    # A bad path or option must fail here: an initializer that raises makes a pool respawn
    # its workers forever.
    names = []
    for command, options in ((config.dev_command, config.dev_options),
                             (config.base_command, config.base_options)):
        try:
            engine = Engine(command, options, config.soft)
            names.append(engine.name)
            engine.close()
        except (OSError, EngineError) as error:
            print(f"cannot start {command[0]}: {error}", file=sys.stderr)
            return 2

    # Everything that decides which games are played. A resumed run must match it exactly, the
    # binaries to the byte: a rebuild between two sessions would make one test of two builds.
    identity = json.loads(json.dumps({
        "dev": config.dev_command, "base": config.base_command,
        "dev_sha": digest(dev_path), "base_sha": digest(base_path),
        "dev_options": config.dev_options, "base_options": config.base_options,
        "soft": config.soft, "limits": [asdict(config.dev_limits), asdict(config.base_limits)],
        "book": str(Path(args.book).resolve()) if args.book else None,
        "book_sha": digest(args.book) if args.book else None, "size": args.size,
        "halfkomi": args.halfkomi, "seed": args.seed,
        "sprt": [args.elo0, args.elo1, args.alpha, args.beta] if args.sprt else None}))

    ptn_path = Path(args.ptn) if args.ptn else None
    if ptn_path:
        ptn_path.parent.mkdir(parents=True, exist_ok=True)

    tally = Tally()
    collapses = {"dev": [0, 0.0], "base": [0, 0.0]}  # games, dev's points in them
    done: set[int] = set()
    active_before, started_at = 0.0, time.time()
    if args.resume:
        state = saved["resume"]
        if state["identity"] != identity:
            changed = sorted(k for k in identity.keys() | state["identity"].keys()
                             if identity.get(k) != state["identity"].get(k))
            print(f"the match saved at {status_path} differs in {', '.join(changed)}: carrying "
                  f"it on would make one test of two", file=sys.stderr)
            return 2
        tally.wins, tally.losses, tally.draws = saved["w"], saved["l"], saved["d"]
        tally.pairs, tally.games = saved["pairs"], saved["games"]
        tally.endings = saved.get("endings") or {}
        collapses = state["collapses"]
        done = from_ranges(state["done"])
        active_before, started_at = saved.get("active", 0.0), saved["started"]
        print(f"resuming at {tally.games} games", flush=True)

    upper = math.log((1.0 - args.beta) / args.alpha)
    lower = math.log(args.beta / (1.0 - args.alpha))
    llr = pentanomial_llr(tally.pairs, args.elo0, args.elo1) if args.sprt and tally.games else None
    verdict = None
    started = time.monotonic()

    status = {"label": args.label or f"{Path(args.dev).stem} vs {Path(args.base).stem}",
              "pid": os.getpid(), "dev": args.dev, "base": args.base,
              # What limits a move, so tools/progress.py takes its pace only from its like.
              "tc": limit_text(args.tc, args.dev_nodes, args.dev_depth, args.dev_softnodes)
              if fixed else args.tc,
              "rung": args.rung, "ptn": str(ptn_path.resolve()) if ptn_path else None,
              "cap": games, "sprt": [args.elo0, args.elo1] if args.sprt else None,
              "lower": lower if args.sprt else None, "upper": upper if args.sprt else None,
              "started": started_at, "finished": False, "verdict": None}

    def save() -> bool:
        status["active"] = active_before + time.monotonic() - started
        status["resume"] = {"argv": effective, "identity": identity, "done": to_ranges(done),
                            "collapses": collapses}
        return write_status(status_path, status, tally, llr)

    save()
    pause_path = status_path.with_suffix(".pause")
    pause_path.unlink(missing_ok=True)  # one asked for while nothing played has happened
    stop = None
    draining = False
    results: queue.Queue = queue.Queue()
    pending: set[int] = set()
    todo = (i for i in (range(pair_count) if pair_count is not None else itertools.count())
            if i not in done)

    try:
        with multiprocessing.Pool(args.concurrency, worker_start, (config,)) as pool:
            # Leaving this block kills the workers, and an engine exits when its stdin closes.
            # A pair killed in flight is played again when the match carries on.
            while True:
                request = pause_request(pause_path)
                if request == "now":
                    stop = "paused"
                    break
                if request == "drain" and not draining:
                    draining = True
                    if pending:
                        print(f"pausing once the {len(pending)} pairs being played end",
                              flush=True)
                while not draining and len(pending) < args.concurrency:
                    index = next(todo, None)
                    if index is None:
                        break
                    pending.add(index)
                    pool.apply_async(run_pair, (index,), callback=results.put,
                                     error_callback=results.put)
                if not pending:
                    stop = "paused" if draining else None
                    break
                # A timeout, so a pause is seen while every worker is mid-game.
                try:
                    item = results.get(timeout=1.0)
                except queue.Empty:
                    continue
                if isinstance(item, BaseException):
                    raise item
                index, played = item
                pending.discard(index)

                scores = []
                for number, (result, white, black, dev_is_white) in enumerate(played):
                    score = result.score_for_white()
                    scores.append(score if dev_is_white else 1.0 - score)
                    if ptn_path:
                        write_ptn(ptn_path, result, white, black, args.size, args.halfkomi,
                                  args.tc, index * 2 + number + 1)
                    if result.termination:
                        reason = result.termination
                        for colour, is_dev in (("white", dev_is_white),
                                               ("black", not dev_is_white)):
                            if reason.startswith(colour):
                                reason = ("dev" if is_dev else "base") + reason[len(colour):]
                        key = reason.split(":")[0]
                        tally.endings[key] = tally.endings.get(key, 0) + 1
                    dev_low = result.low[0] if dev_is_white else result.low[1]
                    base_low = result.low[1] if dev_is_white else result.low[0]
                    for who, share in (("dev", dev_low), ("base", base_low)):
                        if share < COLLAPSE:
                            collapses[who][0] += 1
                            collapses[who][1] += scores[-1]
                tally.add_pair(scores[0], scores[1])
                done.add(index)

                line = tally.line()
                if args.sprt:
                    llr = pentanomial_llr(tally.pairs, args.elo0, args.elo1)
                    line += f"  LLR {llr:+.2f} [{lower:+.2f}, {upper:+.2f}]"
                    if llr >= upper or llr <= lower:
                        verdict = "PASSED" if llr >= upper else "FAILED"
                print(line, flush=True)
                save()
                if verdict:
                    break
    except KeyboardInterrupt:
        stop = "stopped"

    seconds = active_before + time.monotonic() - started
    if stop:
        # No verdict line and no time line: tools/progress.py reads either as a finished log.
        pause_path.unlink(missing_ok=True)
        for _ in range(20):
            if save():
                break
            time.sleep(0.1)
        print(f"\n{tally.line()}")
        print(f"{stop} at {tally.games} games; the state is saved, and --resume carries on")
        print()
        for line in summary(args, (names[0], names[1]), tally, llr, (lower, upper), "PAUSED",
                            seconds):
            print(line)
        return PAUSED if stop == "paused" else 130

    print(f"\n{tally.line()}")
    print(f"{seconds:.0f}s, {args.concurrency} concurrent")
    if tally.endings:
        print(f"endings: {tally.endings}")
    if args.sprt:
        print(f"SPRT [{args.elo0}, {args.elo1}]: {verdict or 'INCONCLUSIVE'}")
    print()
    for line in summary(args, (names[0], names[1]), tally, llr, (lower, upper), verdict, seconds):
        print(line)
    if not any(limits.nodes or limits.depth or limits.soft_nodes for limits in
               (config.dev_limits, config.base_limits)):
        # Games where a clock ran nearly out are not won on judgement: against syntaks, 48 of
        # Yapper's 50 wins came after its clock collapsed (review of 2026-11-29).
        print("Clock | " + ", ".join(
            f"{who} under {COLLAPSE:.2%} of its base in {n} games (dev scored {points:g})"
            for who, (n, points) in collapses.items()))
    status.update(finished=True, verdict=verdict or ("INCONCLUSIVE" if args.sprt else None))
    for _ in range(20):
        if save():
            break
        time.sleep(0.1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
