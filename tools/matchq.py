"""
matchq.py - a queue of matches, played one at a time by priority, each paused and resumed so that
no game is lost, and giving the machine up to anything else that needs it.

    python tools/matchq.py run               # the runner: leave it going in a terminal of its own
    python tools/matchq.py add --label "E176 LMR" -- --base external/baselines/base.exe \
        --sprt --tc ltc --book tests/books/6s_4ply.txt
    python tools/matchq.py list
    python tools/matchq.py priority 3 2      # higher plays first
    python tools/matchq.py pause 3           # hold it; if it is playing it stops now, games kept
    python tools/matchq.py resume 3
    python tools/matchq.py pause             # the whole queue; `resume` the same way
    python tools/matchq.py uncap 3           # a capped SPRT that stopped short, on to a verdict
    python tools/matchq.py remove 3          # off the queue; its games, PTN and status stay
    python tools/matchq.py stop              # stop what is playing and end the runner

Everything after `--` is tools/match.py's command line. `add` copies the two binaries, apart from
the rivals in external/engines/, so a queued test plays the build it was queued with whatever is
built after it. A match saves itself after every pair, so the runner can stop one at any moment and
carry it on later, losing only the pairs being played: when a job of higher priority is waiting
(the pairs being played end first), when it is paused, and when the machine is taken.

The machine is taken while something else runs that needs it, or that a match beside it would
spoil: another tools/match.py, tools/tune.py, datagen.py, perftdiff.py or speedcmp.py, racetrack,
an engine fitting, generating or running selftest, or anything external/games/matchq/yield.txt
names. The queue plays again once the machine has been free for --idle seconds, three minutes by
default, so a chain of runs keeps the machine between its steps. A light job, limited by nodes or
depth on half the processors or fewer, plays on through yield.txt's `user` lines, since load cannot
change its result:

    # beside the repository's own jobs, one a line: job or user, then an image or a script
    user overwatch
    job  nnue_lab.py

The runner starts each match as `matchq.py play <id>`, not as tools/match.py, so that scripts
waiting for a free machine do not wait on the queue: it gives way to them instead.

tools/progress.py shows the queue, and its page has the same controls. The state is in
external/games/matchq/: jobs.json, runner.json and bin/, and each job's log beside its PTN.

Stdlib only.
"""

from __future__ import annotations

import argparse
import contextlib
import ctypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import match

ROOT = Path(__file__).resolve().parent.parent
QDIR = ROOT / "external" / "games" / "matchq"
JOBS = QDIR / "jobs.json"
RUNNER = QDIR / "runner.json"
YIELD = QDIR / "yield.txt"
BIN = QDIR / "bin"
LOCK = QDIR / "lock"
ENGINES = ROOT / "external" / "engines"

TICK = 2.0
CONFIRM = 5.0  # seen this long before the queue gives way to it: a --report is not a run
IDLE = 180.0
STOP_WAIT = 60.0  # a match asked to stop now that has not after this long is killed

JOB_SCRIPTS = {"match.py", "tune.py", "datagen.py", "perftdiff.py", "speedcmp.py"}
JOB_COMMANDS = {"nntrain", "policyfit", "datagen", "selftest"}
JOB_IMAGES = ("racetrack",)


# -- the queue's file

@contextlib.contextmanager
def locked():
    """Every change to jobs.json goes through here: the runner, the command line and the page."""
    QDIR.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + 15.0
    while True:
        try:
            os.close(os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            break
        except (FileExistsError, PermissionError):
            try:
                # Every holder lets go within milliseconds, so an old lock is a dead holder's.
                if time.time() - LOCK.stat().st_mtime > 10.0:
                    LOCK.unlink(missing_ok=True)
                    continue
            except OSError:
                pass
            if time.monotonic() > deadline:
                raise TimeoutError(f"{LOCK} stays held") from None
            time.sleep(0.02)
    try:
        yield
    finally:
        LOCK.unlink(missing_ok=True)


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    text = json.dumps(data, indent=1)
    for attempt in range(50):
        try:
            temp.write_text(text, encoding="utf-8")
            os.replace(temp, path)
            return
        except PermissionError:
            # Windows refuses the swap while a reader holds the file for a moment.
            if attempt == 49:
                raise
            time.sleep(0.05)


def load() -> dict:
    """The queue as it stands. Safe without the lock, since every write swaps the whole file."""
    for attempt in range(20):
        try:
            return json.loads(JOBS.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {"paused": False, "stop": False, "next": 1, "jobs": []}
        except (PermissionError, ValueError):
            time.sleep(0.05)
    return json.loads(JOBS.read_text(encoding="utf-8"))


def update(change):
    with locked():
        q = load()
        result = change(q)
        write_json(JOBS, q)
        return result


def find(q: dict, job_id: int | None) -> dict | None:
    return next((j for j in q["jobs"] if j["id"] == job_id), None)


def runnable(job: dict) -> bool:
    return job["state"] == "queued" and not job.get("hold") and not job.get("removed")


def best(q: dict) -> dict | None:
    """The job to play next: highest priority, then the one queued first."""
    ready = [j for j in q["jobs"] if runnable(j)]
    return min(ready, key=lambda j: (-j["priority"], j["id"])) if ready else None


def order(jobs: list[dict]) -> list[dict]:
    """The order they will play in, for showing: what plays, what waits, what is held, the rest."""
    def rank(j: dict) -> tuple:
        place = {"running": 0, "queued": 1, "error": 3, "done": 4}.get(j["state"], 5)
        if place == 1 and j.get("hold"):
            place = 2
        return place, -j["priority"], j["id"]
    return sorted(jobs, key=rank)


def read_runner() -> dict | None:
    """The runner's heartbeat, or None when no runner is going."""
    r = match.read_saved(RUNNER)
    return r if r and match.alive(r.get("pid"), r.get("updated")) else None


# -- what the user does: the command line and tools/progress.py's page

def act(op: str, job_id: int | None = None, value: int | None = None) -> str:
    """One change to the queue, and what it did, in words; ValueError for one that cannot be."""
    def change(q: dict) -> str:
        if job_id is None:
            if op in ("pause", "resume"):
                q["paused"] = op == "pause"
                return ("the queue is paused: what plays stops now, its games kept" if q["paused"]
                        else "the queue plays again")
            raise ValueError(f"{op} needs a job")
        job = find(q, job_id)
        if job is None:
            raise ValueError(f"no job #{job_id}")
        if op == "pause":
            job["hold"] = True
            return (f"#{job_id} stops now, its games kept" if job["state"] == "running"
                    else f"#{job_id} is held")
        if op == "resume":
            job["hold"] = False
            if job["state"] == "error":
                job["state"], job["note"] = "queued", ""
            return f"#{job_id} is queued"
        if op in ("priority", "up", "down"):
            job["priority"] = int(value) if op == "priority" else \
                job["priority"] + (1 if op == "up" else -1)
            return f"#{job_id} has priority {job['priority']}"
        if op == "uncap":
            if not job.get("sprt"):
                raise ValueError(f"#{job_id} is not an SPRT")
            job["argv"] = with_flag(job["argv"], "--games", "0")
            job["cap"], job["verdict"] = None, None
            if job["state"] in ("done", "error"):
                job["state"], job["note"] = "queued", ""
            return f"#{job_id} plays on to a verdict"
        if op == "remove":
            if job["state"] == "running":
                job["removed"] = True
                return f"#{job_id} stops now and leaves the queue; its games and status stay"
            q["jobs"].remove(job)
            return f"#{job_id} has left the queue; its games and status stay"
        raise ValueError(f"no such change: {op}")
    return update(change)


def with_flag(argv: list[str], flag: str, value: str | None) -> list[str]:
    """argv with every `flag value` and `flag=value` taken out, then `flag value` at the end."""
    out, skip = [], False
    for i, a in enumerate(argv):
        if skip:
            skip = False
        elif a == flag:
            skip = True
        elif not a.startswith(flag + "="):
            out.append(a)
    return out + ([flag, value] if value is not None else [])


def private_copy(path: str) -> str:
    """The binary under external/games/matchq/bin, named by its content."""
    source = Path(path).resolve()
    data = source.read_bytes()
    BIN.mkdir(parents=True, exist_ok=True)
    copy = BIN / f"{hashlib.sha256(data).hexdigest()[:16]}{source.suffix}"
    if not copy.exists():
        shutil.copy2(source, copy)
    return str(copy.relative_to(ROOT) if ROOT in copy.parents else copy).replace("\\", "/")


def add(argv: list[str], label: str | None, priority: int, keep_paths: bool) -> dict:
    if Path.cwd().resolve() != ROOT:
        raise ValueError(f"run from the repository's root, {ROOT}: the runner reads every path "
                         f"from there")
    args = match.make_parser().parse_args(argv)
    if args.resume:
        raise ValueError("the queue resumes its matches itself: leave --resume out")
    if not args.base:
        raise ValueError("--base is required")
    for what, path in (("dev", args.dev), ("base", args.base), ("book", args.book)):
        if path and not Path(path).is_file():
            raise ValueError(f"no {what} at {path}")
    argv = list(argv)
    if not keep_paths:
        for flag, path in (("--dev", args.dev), ("--base", args.base)):
            if ENGINES not in Path(path).resolve().parents:
                argv = with_flag(argv, flag, private_copy(path))
    fixed = all(n or d or s for n, d, s in (
        (args.dev_nodes, args.dev_depth, args.dev_softnodes),
        (args.base_nodes, args.base_depth, args.base_softnodes)))
    rung = args.tc.lower() if args.tc.lower() in match.LADDER and not fixed else None
    tc = match.limit_text(args.tc, args.dev_nodes, args.dev_depth, args.dev_softnodes) if fixed \
        else match.LADDER[rung][0] if rung else args.tc
    label = label or args.label or f"{Path(args.dev).stem} vs {Path(args.base).stem}"
    argv = with_flag(argv, "--label", label)

    def change(q: dict) -> dict:
        number = q["next"]
        while (match.LIVE / f"q{number}.json").exists() or (QDIR / f"q{number}.ptn").exists():
            number += 1  # a status left from a queue that was cleared must not be taken for this
        q["next"] = number + 1
        job_argv = argv
        if not args.ptn:
            job_argv = with_flag(job_argv, "--ptn", f"external/games/matchq/q{number}.ptn")
        if not args.status:
            job_argv = with_flag(job_argv, "--status", f"external/games/live/q{number}.json")
        parsed = match.make_parser().parse_args(job_argv)
        job = {"id": number, "label": label, "priority": priority, "hold": False,
               "state": "queued", "argv": job_argv, "added": time.time(),
               "status": os.path.relpath(match.status_path_of(parsed).resolve(), ROOT),
               "log": str(Path(parsed.ptn).with_suffix(".log")),
               "sprt": [args.elo0, args.elo1] if args.sprt else None,
               "tc": tc, "rung": rung,
               "cap": args.games or (None if args.sprt else 100), "fixed": fixed,
               "light": fixed and args.concurrency <= (os.cpu_count() or 2) // 2,
               "pid": None, "note": ""}
        q["jobs"].append(job)
        return job
    return update(change)


# -- the machine

class _Text(ctypes.Structure):
    _fields_ = [("length", ctypes.c_ushort), ("most", ctypes.c_ushort), ("buffer", ctypes.c_void_p)]


def processes() -> list[tuple[int, str]]:
    """Every process this user can see, with its command line."""
    if os.name != "nt":
        try:
            out = subprocess.run(["ps", "-axww", "-o", "pid=,args="], capture_output=True,
                                 text=True, timeout=10).stdout
        except (OSError, subprocess.SubprocessError):
            return []
        found = []
        for line in out.splitlines():
            pid, _, command = line.strip().partition(" ")
            if pid.isdigit():
                found.append((int(pid), command.strip()))
        return found
    from ctypes import wintypes as W
    kernel, ntdll = ctypes.WinDLL("kernel32"), ctypes.WinDLL("ntdll")
    kernel.OpenProcess.restype = W.HANDLE
    kernel.OpenProcess.argtypes = (W.DWORD, W.BOOL, W.DWORD)
    kernel.CloseHandle.argtypes = (W.HANDLE,)
    kernel.K32EnumProcesses.argtypes = (ctypes.c_void_p, W.DWORD, ctypes.POINTER(W.DWORD))
    ntdll.NtQueryInformationProcess.argtypes = (W.HANDLE, ctypes.c_int, ctypes.c_void_p, W.ULONG,
                                                ctypes.c_void_p)
    pids, used = (W.DWORD * 8192)(), W.DWORD()
    kernel.K32EnumProcesses(pids, ctypes.sizeof(pids), ctypes.byref(used))
    buffer = ctypes.create_string_buffer(65536)
    found = []
    for pid in pids[:used.value // 4]:
        handle = kernel.OpenProcess(0x1000, False, pid) if pid else None  # query limited
        if not handle:
            continue
        # ProcessCommandLineInformation: the text, behind a counted string.
        if ntdll.NtQueryInformationProcess(handle, 60, buffer, len(buffer), None) == 0:
            text = _Text.from_buffer(buffer)
            if text.length and text.buffer:
                found.append((pid, ctypes.wstring_at(text.buffer, text.length // 2)))
        kernel.CloseHandle(handle)
    return found


def yield_list() -> list[tuple[str, str]]:
    try:
        lines = YIELD.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    found = []
    for line in lines:
        words = line.split("#")[0].split()
        if len(words) == 2 and words[0] in ("job", "user"):
            found.append((words[0], words[1].lower()))
    return found


def kind_of(command: str, extra: list[tuple[str, str]]) -> str | None:
    """`job` for a run that needs the machine or would be spoiled, `user` for the user's own
    programs, which a light match plays through, None for anything else."""
    tokens = [a or b for a, b in re.findall(r'"([^"]*)"|(\S+)', command)]
    if not tokens:
        return None
    image = os.path.basename(tokens[0].replace("\\", "/")).lower()
    # Any word, not only the first script: a wrapper such as a guard names the run it wraps.
    names = {os.path.basename(t.replace("\\", "/")).lower() for t in tokens[1:]}
    for kind, pattern in extra:
        if (pattern in names) if pattern.endswith(".py") else image.startswith(pattern):
            return kind
    if image.startswith("python") or image in ("py", "py.exe"):
        return "job" if names & JOB_SCRIPTS else None
    if image.startswith(JOB_IMAGES):
        return "job"
    return "job" if len(tokens) > 1 and tokens[1].lower() in JOB_COMMANDS else None


class Machine:
    """What else runs, as seen for long enough to count."""

    def __init__(self):
        self.seen: dict[int, float] = {}
        self.busy: dict[str, tuple[float, str]] = {}  # kind: when last seen, and what

    def look(self, own: set[int]) -> None:
        now, extra = time.time(), yield_list()
        present = {}
        for pid, command in processes():
            if pid in own:
                continue
            kind = kind_of(command, extra)
            if kind:
                present[pid] = (kind, command)
        self.seen = {pid: self.seen.get(pid, now) for pid in present}
        for pid, (kind, command) in present.items():
            if now - self.seen[pid] >= CONFIRM:
                self.busy[kind] = (now, f"{command[:120]} (pid {pid})")

    def blocker(self, job: dict, within: float) -> str | None:
        """What has kept the machine from this job in the last `within` seconds."""
        now = time.time()
        for kind in ("job",) if job.get("light") else ("job", "user"):
            when, what = self.busy.get(kind, (0.0, ""))
            if now - when <= within:
                return what
        return None

    def free_for(self, job: dict) -> float:
        kinds = ("job",) if job.get("light") else ("job", "user")
        return time.time() - max([self.busy.get(k, (0.0, ""))[0] for k in kinds] + [0.0])


def kill(pid: int) -> None:
    if os.name != "nt":
        with contextlib.suppress(OSError):
            os.kill(pid, 9)
        return
    kernel = ctypes.WinDLL("kernel32")
    kernel.OpenProcess.restype = ctypes.c_void_p
    kernel.TerminateProcess.argtypes = (ctypes.c_void_p, ctypes.c_uint)
    kernel.CloseHandle.argtypes = (ctypes.c_void_p,)
    handle = kernel.OpenProcess(0x0001, False, pid)  # PROCESS_TERMINATE
    if handle:
        kernel.TerminateProcess(handle, 1)
        kernel.CloseHandle(handle)


# -- the runner

class Playing:
    """The match the runner has going: its own child, or one adopted from a runner before it,
    whose exit code it cannot know."""

    def __init__(self, job: dict, pid: int, popen: subprocess.Popen | None = None):
        self.id, self.pid, self.popen = job["id"], pid, popen
        self.status = ROOT / job["status"]
        self.asked: tuple[str, str] | None = None  # how it was asked to stop, and why
        self.asked_at = 0.0

    def exited(self) -> tuple[bool, int | None]:
        if self.popen:
            code = self.popen.poll()
            return code is not None, code
        return not match.alive(self.pid), None

    def ask(self, how: str, why: str) -> None:
        if self.asked is None or (how == "now" and self.asked[0] == "drain"):
            self.asked, self.asked_at = (how, why), time.time()
            say(f"#{self.id} {'stops now' if how == 'now' else 'stops after its pairs in flight'}: "
                f"{why}")
        # Asked again every tick: a match just starting clears a request it has not yet read.
        with contextlib.suppress(OSError):
            self.status.with_suffix(".pause").write_text(self.asked[0], encoding="utf-8")
        if self.asked[0] == "now" and time.time() - self.asked_at > STOP_WAIT:
            say(f"#{self.id} did not stop in {STOP_WAIT:.0f}s: killed; its saved pairs stand")
            kill(self.pid)


def say(text: str) -> None:
    print(f"{time.strftime('%H:%M:%S')} {text}", flush=True)


def start(job: dict) -> Playing:
    status = match.read_saved(ROOT / job["status"])
    resume = bool(status and status.get("resume"))
    log_path = ROOT / job["log"]
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as log:
        log.write(f"== matchq {'resumes' if resume else 'starts'} #{job['id']} at "
                  f"{time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        log.flush()
        # A group of its own, so Ctrl+C in the runner's window reaches the runner alone, which
        # then stops the match the way it stops any.
        flags = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" \
            else {"start_new_session": True}
        popen = subprocess.Popen(
            [sys.executable, str(Path(__file__).resolve()), "play",
             *job["argv"], *(["--resume"] if resume else [])],
            cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, **flags)

    def change(q: dict) -> None:
        j = find(q, job["id"])
        if j:
            j.update(state="running", pid=popen.pid, note="")
    update(change)
    say(f"#{job['id']} {'resumes' if resume else 'starts'}: {job['label']} (pid {popen.pid})")
    return Playing(job, popen.pid, popen)


def settle(playing: Playing, code: int | None) -> None:
    """Where a job stands once its match has exited."""
    def change(q: dict) -> str:
        job = find(q, playing.id)
        if job is None:
            return "gone"
        status = match.read_saved(ROOT / job["status"]) or {}
        job["pid"] = None
        if status.get("finished"):
            job["state"], job["verdict"] = "done", status.get("verdict")
            job["note"] = f"{status.get('games', 0)} games"
        elif playing.asked or code == match.PAUSED or playing.popen is None:
            # An adopted match that ended without a verdict was stopped from outside; it is saved.
            job["state"] = "queued"
            job["note"] = f"paused at {status.get('games', 0)} games"
        else:
            job["state"] = "error"
            job["note"] = f"exited with {code} before a verdict: see {job['log']}"
        if job.get("removed"):
            q["jobs"].remove(job)
            return "removed"
        return job["state"]
    outcome = update(change)
    say(f"#{playing.id} {outcome}")


def adopt() -> Playing | None:
    """A match a runner before this one left playing. Anything else marked as playing is not,
    and is queued again."""
    found = None
    def change(q: dict) -> None:
        nonlocal found
        for job in q["jobs"]:
            if job["state"] != "running":
                continue
            status = match.read_saved(ROOT / job["status"]) or {}
            if found is None and match.alive(job.get("pid"), status.get("updated")):
                found = Playing(job, job["pid"])
            else:
                job.update(state="queued", pid=None, note="stopped with a runner before; saved")
    update(change)
    if found:
        say(f"#{found.id} is still playing (pid {found.pid}): carried on from here")
    return found


def run(idle: float) -> int:
    QDIR.mkdir(parents=True, exist_ok=True)
    other = read_runner()
    if other:
        print(f"a runner is going already, pid {other['pid']}", file=sys.stderr)
        return 1
    update(lambda q: q.update(stop=False))
    machine = Machine()
    started = time.time()
    say(f"runner {os.getpid()}: plays once the machine has been free for {idle:.0f}s")
    playing = adopt()
    waiting = ""
    try:
        while True:
            machine.look({os.getpid()} | ({playing.pid} if playing else set()))
            q = load()
            if playing:
                gone, code = playing.exited()
                if gone:
                    settle(playing, code)
                    playing = None
                    continue
                job = find(q, playing.id)
                top = best(q)
                if job is None or job.get("removed"):
                    want = ("now", "removed")
                elif q.get("stop"):
                    want = ("now", "the runner stops")
                elif q.get("paused") or job.get("hold"):
                    want = ("now", "paused")
                elif (what := machine.blocker(job, TICK * 2)):
                    want = ("now", f"the machine is taken: {what}")
                elif top and top["id"] != job["id"] and top["priority"] > job["priority"]:
                    want = ("drain", f"#{top['id']} has priority {top['priority']}")
                else:
                    want = None
                if want:
                    playing.ask(*want)
                waiting = f"playing #{playing.id}" + (f", stopping: {playing.asked[1]}"
                                                       if playing.asked else "")
            elif q.get("stop"):
                break
            elif q.get("paused"):
                waiting = "the queue is paused"
            elif not (top := best(q)):
                waiting = "nothing to play"
            elif (what := machine.blocker(top, idle)):
                waiting = (f"the machine is taken, free for {machine.free_for(top):.0f}s of "
                           f"{idle:.0f}: {what}")
            else:
                status = match.read_saved(ROOT / top["status"]) or {}
                if status.get("verdict") in ("PASSED", "FAILED"):
                    settle(Playing(top, 0), None)
                    continue
                playing = start(top)
                continue
            write_json(RUNNER, {"pid": os.getpid(), "started": started, "updated": time.time(),
                                "idle": idle, "job": playing.id if playing else None,
                                "waiting": waiting})
            time.sleep(TICK)
    except KeyboardInterrupt:
        say("stopping")
    if playing:
        playing.ask("now", "the runner stops")
        deadline = time.time() + STOP_WAIT + 5.0
        while not playing.exited()[0] and time.time() < deadline:
            time.sleep(0.5)
        if not playing.exited()[0]:
            kill(playing.pid)
            time.sleep(1.0)
        settle(playing, playing.exited()[1])
    update(lambda q: q.update(stop=False))
    RUNNER.unlink(missing_ok=True)
    say("runner ends")
    return 0


# -- showing it

def describe(job: dict) -> str:
    s = match.read_saved(ROOT / job["status"]) or {}
    parts = [f"{s.get('games', 0)} games" if s else ""]
    if s.get("games"):
        parts.append(f"Elo {s['elo']:+.1f} +- {s['err']:.1f}")
    if s.get("llr") is not None:
        parts.append(f"LLR {s['llr']:+.2f} [{s['lower']:+.2f}, {s['upper']:+.2f}]")
    if job.get("verdict"):
        parts.append(job["verdict"])
    return "  ".join(p for p in parts if p)


def show() -> None:
    q, runner = load(), read_runner()
    if runner:
        print(f"runner {runner['pid']}: {runner['waiting']}")
    else:
        print("no runner: start one with `python tools/matchq.py run`")
    if q.get("paused"):
        print("the queue is paused")
    for job in order(q["jobs"]):
        state = "held" if job["state"] == "queued" and job.get("hold") else job["state"]
        what = job["rung"] or job["tc"]
        print(f"  #{job['id']:<4} p{job['priority']:<3} {state:<8} {job['label'][:44]:<44} "
              f"{what:<8} {describe(job)}")
        if job.get("note"):
            print(f"        {job['note']}")


def main() -> int:
    if sys.argv[1:2] == ["play"]:
        # The runner's child: tools/match.py itself, under a name of the queue's own.
        return match.main(sys.argv[2:])
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0].strip())
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("run", help="play the queue; leave it going")
    p.add_argument("--idle", type=float, default=IDLE,
                   help="seconds the machine must be free before a match starts or carries on")
    p = sub.add_parser("add", help="queue a match: options, then -- and match.py's command line")
    p.add_argument("--label")
    p.add_argument("--priority", type=int, default=0)
    p.add_argument("--keep-paths", action="store_true",
                   help="play the binaries where they are rather than copies of them as they are")
    p.add_argument("argv", nargs=argparse.REMAINDER)
    sub.add_parser("list", help="the queue, in the order it plays")
    for name in ("pause", "resume"):
        p = sub.add_parser(name, help=f"{name} a job, or with no number the whole queue")
        p.add_argument("id", type=int, nargs="?")
    p = sub.add_parser("priority", help="set a job's priority: higher plays first")
    p.add_argument("id", type=int)
    p.add_argument("value", type=int)
    for name, text in (("remove", "take a job off the queue; its games and status stay"),
                       ("uncap", "carry a capped SPRT on to a verdict")):
        p = sub.add_parser(name, help=text)
        p.add_argument("id", type=int)
    sub.add_parser("stop", help="stop what is playing, its games kept, and end the runner")
    args = parser.parse_args()

    try:
        if args.command == "run":
            return run(args.idle)
        if args.command == "list":
            show()
            return 0
        if args.command == "add":
            argv = args.argv[1:] if args.argv[:1] == ["--"] else args.argv
            job = add(argv, args.label, args.priority, args.keep_paths)
            if job["sprt"] and job["cap"]:
                print(f"warning: a capped SPRT can stop short of a verdict, which is no result; "
                      f"`uncap {job['id']}` carries it on", file=sys.stderr)
            if job["sprt"] and job["rung"] == "vstc":
                print("warning: VSTC decides nothing (docs/TESTING.md)", file=sys.stderr)
            place = [j["id"] for j in order(load()["jobs"])].index(job["id"]) + 1
            print(f"#{job['id']} queued, {place} in line: {job['label']}")
            if not read_runner():
                print("no runner is going: start one with `python tools/matchq.py run`")
            return 0
        if args.command == "stop":
            if not read_runner():
                print("no runner is going")
                return 0
            update(lambda q: q.update(stop=True))
            print("the runner stops what is playing, keeping its games, and ends")
            return 0
        value = getattr(args, "value", None)
        print(act(args.command, getattr(args, "id", None), value))
        return 0
    except (ValueError, TimeoutError) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
