"""
progress.py - a live view of every long run, matches, fits and datagen: where each stands, and
when the queue should end.

    python tools/progress.py                  # redrawn in the terminal every 5 seconds
    python tools/progress.py --serve 8765     # the same as a page, http://localhost:8765
    python tools/progress.py --once           # print it once

What it reads, all under external/games/:

- matchq/, tools/matchq.py's queue of matches: group by group, each job in the order it will
  play, where it stands, and what its runner is doing. The page has the queue's controls: a job's
  or a group's priority up and down, either paused and resumed, a capped SPRT carried on to a
  verdict, off the queue; and the whole queue paused. Only the page itself can use them, not
  another site open in the same browser.
- live/*.json, which tools/match.py writes after every pair, however it was started. Whether its
  process still runs tells a match that is playing from one that was killed: the process that
  wrote it, since Windows gives a dead one's number out again within seconds. A match or a
  tools/tune.py run that stopped short of its end is paused, since --resume carries it on, and
  stays listed however long it waits; tune.py's shows the parameters that have moved furthest.
  `yapper nntrain` writes one for every fit run from the repository's root, and tools/datagen.py
  one a run, which is paused in the same way when it stopped short.
- queue.txt, if there is one: the runs planned, in the order they play, so it can say when each
  should start and end. One run a line, then a label:

      # Review of E52, 2026-11-06
      games   600    external/games/tak/e52-k4.log   E52 vs syntaks at 1/4
      sprt    2000   external/games/pol2/r1.log      r1 flat win on the spot, vs E52
      fit     16     external/build/e120/s0          6x6 alone, seed 0
      datagen 27000  external/data/gen13/6s/gen13    gen 13 self-play

  `sprt` may stop before its cap and `games` plays them all. The path names the run: the match.py
  run whose PTN has that directory and name, or else a log, racetrack's or match.py's printout; a
  fit's folder, with the epochs; datagen's --out, with the games. A fit not yet started is
  expected to take as long as the fits before it. The first comment is the title.
- Any other log written in the last ten minutes, such as racetrack's, which keeps no status of
  its own. How long such a run will be is unknown.

A run is stalled when it has been quiet for ten games' time and at least three minutes, as when
racetrack hangs between two idle engines. An SPRT is expected to end where its LLR is heading at
the rate it plays; one not yet started gets the median length of the finished SPRTs beside it, or
failing that the average length of a test of its bounds, and the rate of the last run of its time
control. "At the latest" plays every SPRT to its cap, and an SPRT without one has no latest.
Finished runs outside the queue stay listed for a day.

Stdlib only.
"""

from __future__ import annotations

import argparse
import datetime
import http.server
import json
import math
import os
import re
import shutil
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import matchq
from match import alive, score_of_elo

ROOT = Path(__file__).resolve().parent.parent
GAMES = ROOT / "external" / "games"
LIVE = GAMES / "live"
QUEUE = GAMES / "queue.txt"

MATCH_RE = re.compile(
    r"^\s*(\d+) games\s+\+(\d+) -(\d+) =(\d+)\s+Elo\s+([+-]?[\d.]+) \+/-\s+([\d.]+)\s+"
    r"pairs \[([\d, ]+)\](?:\s+LLR ([+-]?[\d.]+) \[([+-]?[\d.]+), ([+-]?[\d.]+)\])?",
    re.M,
)
VERDICT_RE = re.compile(r"^SPRT \[[^\]]*\]: (\w+)", re.M)
FINISHED_RE = re.compile(r"^\d+s, \d+ concurrent", re.M)
RACE_RE = re.compile(r": \+(\d+)-(\d+)=(\d+), ([+-]?\d+) elo \[([+-]?\d+), ([+-]?\d+)\]")
START_RE = re.compile(r"\Astart \S+ (\d\d):(\d\d):(\d\d)")

STALL_GAMES = 10
STALL_FLOOR = 180.0
EARLY_GAMES = 200  # before this, an SPRT's LLR says little about where it is heading
DISCOVER = 600.0
RECENT = 86400.0
# A pair's variance of score in self-play: 0.050 at 8+0.08 (E162's pairs), 0.043 at 30+0.3 (E174's).
PAIR_VARIANCE = 0.046
FIT_QUIET = 600.0  # a fit scoring millions of held-out positions writes nothing for a while
FIT_TAIL = 30.0  # the least a fit takes after its last step: scoring, writing, checking
ENDED = ("done", "stopped", "paused")
LIVELY = ("running", "stalled")
OWN_STATUS = ("fit", "datagen")  # kinds known only from a status file, never from a log

_logs: dict[Path, tuple[tuple[int, int], dict]] = {}
_statuses: dict[Path, tuple[tuple[int, int], dict]] = {}


def folder(path: Path | str) -> str:
    return os.path.normcase(str(Path(path).resolve()))


def started_at(text: str, born: float, touched: float) -> float:
    """sprts.sh opens each log with the clock time, which outlives a file reused by name."""
    m = START_RE.match(text)
    if not m:
        return born
    t = datetime.datetime.fromtimestamp(touched).replace(
        hour=int(m[1]), minute=int(m[2]), second=int(m[3]), microsecond=0
    )
    if t.timestamp() > touched + 1:
        t -= datetime.timedelta(days=1)
    return t.timestamp()


def read_log(path: Path) -> dict | None:
    try:
        st = path.stat()
    except OSError:
        return None
    key = (st.st_mtime_ns, st.st_size)
    hit = _logs.get(path)
    if hit and hit[0] == key:
        return hit[1]
    text = path.read_text(encoding="utf-8", errors="replace")
    born = getattr(st, "st_birthtime", st.st_ctime)
    info: dict = {"source": "log", "start": started_at(text, born, st.st_mtime),
                  "touched": st.st_mtime, "games": 0}
    for m in MATCH_RE.finditer(text):
        games, w, l, d, elo, err, pairs, llr, lower, upper = m.groups()
        info.update(games=int(games), w=int(w), l=int(l), d=int(d), elo=float(elo),
                    err=float(err), pairs=[int(x) for x in pairs.split(",")])
        if llr:
            info.update(llr=float(llr), lower=float(lower), upper=float(upper))
    races = RACE_RE.findall(text)
    if races:
        w, l, d, elo, lo, hi = (int(x) for x in races[-1])
        info.update(games=w + l + d, w=w, l=l, d=d, elo=float(elo), lo=lo, hi=hi)
    verdict = VERDICT_RE.search(text)
    info["verdict"] = verdict[1] if verdict else None
    info["finished"] = bool(verdict or FINISHED_RE.search(text))
    _logs[path] = (key, info)
    return info


def moved(spsa: list, count: int = 6) -> str:
    """A tools/tune.py run's parameters that have travelled furthest for their range."""
    far = sorted(spsa, key=lambda p: -abs(p[2] - p[1]) / max(1, p[4] - p[3]))[:count]
    return "  ".join(f"{name} {start:g}>{now:.1f}" for name, start, now, _, _ in far)


def short(path: str) -> str:
    """A fit or a datagen run by the last two parts of its path, as a label."""
    parts = Path(path).parts
    return "/".join(parts[-2:])


def read_job(s: dict) -> dict:
    """A fit's status, from `yapper nntrain`, or a datagen run's, from tools/datagen.py. Their
    paths are the fit's output folder and the --out prefix, by which queue.txt names them."""
    out = ROOT / s["out"]
    code = s.get("code")
    run = {"source": "status", "kind": s["kind"], "pid": s.get("pid"), "ptn": str(out),
           "start": s["started"], "touched": s["updated"], "finished": bool(s.get("finished")),
           "code": code, "verdict": "FAILED" if code else None, "w": None}
    if s["kind"] == "fit":
        run.update(label=f"fit {short(s['out'])}", cap=None, games=0, phase=s.get("phase", ""),
                   step=s.get("step", 0), steps=s.get("steps", 0), epoch=s.get("epoch", 0),
                   epochs=s.get("epochs", 0), files=s.get("files", [0, 0]),
                   positions=s.get("positions", 0), losses=s.get("losses", []),
                   averaged=s.get("averaged"), device=s.get("device", ""),
                   read_at=s.get("read_at") or 0.0, train_at=s.get("train_at") or 0.0,
                   resumable=bool(s.get("resumable")))
    else:
        run.update(label=s.get("label") or f"datagen {short(s['out'])}", cap=s["cap"],
                   games=s["games"], positions=s.get("positions", 0), nodes=s.get("nodes"),
                   resumable=bool(s.get("resumable")))
    return run


def read_status(path: Path) -> dict | None:
    hit = _statuses.get(path)
    try:
        st = path.stat()
        key = (st.st_mtime_ns, st.st_size)
        if hit and hit[0] == key:
            return hit[1]
        s = json.loads(path.read_text(encoding="utf-8"))
        if s.get("kind") in OWN_STATUS:
            run = read_job(s)
            run["dir"] = folder(Path(run["ptn"]).parent)
            _statuses[path] = (key, run)
            return run
        run = {"source": "status", "label": s.get("label") or path.stem, "pid": s.get("pid"),
               "kind": "sprt" if s.get("sprt") else "games", "cap": s.get("cap"),
               "tc": s.get("tc"), "ptn": s.get("ptn"), "start": s["started"],
               "touched": s["updated"], "games": s["games"], "w": s["w"], "l": s["l"],
               "d": s["d"], "pairs": s["pairs"], "elo": s["elo"], "err": s["err"],
               "verdict": s.get("verdict"), "finished": bool(s.get("finished")),
               "active": s.get("active"), "rung": s.get("rung"), "sprt": s.get("sprt"),
               "resumable": bool(s.get("resume")) and not s.get("finished")}
    except (OSError, ValueError, KeyError, TypeError):
        return hit[1] if hit else None  # caught mid-write: the last good read stands
    if s.get("llr") is not None:
        run.update(llr=s["llr"], lower=s["lower"], upper=s["upper"])
    if s.get("spsa"):
        run["moved"] = moved(s["spsa"])
        run["spsa"] = s["spsa"]
        run["resumable"] = True
    run["dir"] = folder(Path(run["ptn"]).parent) if run["ptn"] else ""
    _statuses[path] = (key, run)
    return run


def load_queue(path: Path) -> tuple[str, list[dict]]:
    title, runs = "", []
    if not path.exists():
        return title, runs
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("#"):
            title = title or line.lstrip("#").strip()
        elif line:
            kind, cap, log, *label = line.split(maxsplit=3)
            runs.append({"kind": kind, "cap": int(cap), "log": log,
                         "label": label[0] if label else Path(log).stem})
    return title, runs


def own_rate(run: dict) -> float | None:
    # The time it has played: a match carried on after a pause starts its clock where it left off.
    span = run.get("active") or (run["touched"] - run["start"])
    return run["games"] / span if run.get("games") and span > 0 else None


def settle(run: dict, later: bool, now: float) -> str:
    if "source" not in run:
        return "queued"
    if run.get("finished") or (run.get("cap") and run["games"] >= run["cap"]):
        return "done"
    if run["source"] == "status":
        if not alive(run["pid"], run["touched"]):
            return "paused" if run.get("resumable") else "stopped"
    elif later:
        return "stopped"
    rate = own_rate(run)
    limit = FIT_QUIET if run["kind"] == "fit" else \
        max(STALL_GAMES / rate if rate else 600.0, STALL_FLOOR)
    return "stalled" if now - run["touched"] > limit else "running"


def fit_typical(statuses: list[dict], now: float) -> float | None:
    """How long the day's finished fits took, for one not yet started."""
    spans = [s["touched"] - s["start"] for s in statuses
             if s["kind"] == "fit" and s["finished"] and not s.get("code")
             and now - s["touched"] < RECENT]
    return statistics.median(spans) if spans else None


def fit_left(run: dict, statuses: list[dict], now: float) -> float | None:
    """Seconds to a fit's end: its steps at the pace of those done, then scoring the held-out
    games again, which takes about as long as a warm fit's first scoring did."""
    typical = fit_typical(statuses, now)
    if "source" not in run:
        return typical
    tail = max(FIT_TAIL, run["train_at"] - run["read_at"]) if run["read_at"] else FIT_TAIL
    if run["phase"] == "training" and run["step"] and run["train_at"]:
        pace = (run["touched"] - run["train_at"]) / run["step"]
        return max(0.0, (run["steps"] - run["step"]) * pace + tail - (now - run["touched"]))
    if run["steps"] and run["step"] >= run["steps"]:
        return max(0.0, tail - (now - run["touched"]))
    return max(FIT_TAIL, typical - (now - run["start"])) if typical else None


def median_sprt(directory: str, statuses: list[dict]) -> float | None:
    lengths = {p.stem: i["games"] for p in Path(directory).glob("*.log")
               if (i := read_log(p)) and i["verdict"]}
    done = [s for s in statuses if s["kind"] == "sprt" and s["finished"]]
    lengths.update({Path(s["ptn"]).stem: s["games"] for s in done if s["dir"] == directory})
    if not lengths:
        lengths = {str(i): s["games"] for i, s in enumerate(done)}
    return statistics.median(lengths.values()) if lengths else None


def sprt_length(bounds: list[float], upper: float | None) -> float:
    """The games an SPRT takes on average when the truth sits on one of its bounds. Between them
    it takes up to half as long again; far outside, much less."""
    gap = score_of_elo(bounds[1]) - score_of_elo(bounds[0])
    return 4.0 * (upper or math.log(19.0)) * PAIR_VARIANCE / (gap * gap)


def expected_left(run: dict, statuses: list[dict]) -> float | None:
    """Games still to play, or None when nothing says."""
    games = run.get("games", 0)
    left = run["cap"] - games if run.get("cap") else math.inf
    if run["kind"] != "sprt":
        return left if run.get("cap") else None
    llr = run.get("llr")
    if llr and games >= EARLY_GAMES:
        drift = llr / games
        need = (run["upper"] - llr) / drift if drift > 0 else (llr - run["lower"]) / -drift
        return min(left, max(0.0, need))
    # A queued job's folder holds every kind of test, so their median says nothing here.
    median = (median_sprt(run["dir"], statuses)
              if run.get("dir") and "job" not in run else None)
    if median:
        return min(left, max(0.0, median - games))
    if run.get("sprt"):
        return min(left, max(0.0, sprt_length(run["sprt"], run.get("upper")) - games))
    return left if run.get("cap") else None


def queue_runs(statuses: dict[Path, dict], used: set, now: float) -> list[dict]:
    """tools/matchq.py's jobs in the order they will play, each with its match's status."""
    by_path = {folder(p): p for p in statuses}
    runs = []
    q = matchq.load()
    for job in matchq.order(q):
        run = {"kind": "sprt" if job["sprt"] else "games", "cap": job["cap"], "planned": True,
               "sprt": job["sprt"], "tc": job["tc"]}
        found = by_path.get(folder(ROOT / job["status"]))
        if found:
            used.add(found)
            run.update(statuses[found])
        run["label"] = job["label"]
        run["job"] = {k: job.get(k) for k in ("id", "priority", "hold", "state", "note", "rung",
                                              "tc", "verdict", "light", "group", "verify")}
        group = matchq.group_of(q, job)
        run["group"] = {"name": job["group"], "priority": group["priority"],
                        "hold": group["hold"]}
        if job["state"] == "running":
            run["status"] = settle(run, False, now) if "source" in run else "running"
        elif job["state"] in ("done", "error"):
            run["status"] = job["state"]
        else:
            run["status"] = "held" if job.get("hold") or group["hold"] else "queued"
        runs.append(run)
    return runs


def build(queue: Path) -> dict:
    now = time.time()
    title, entries = load_queue(queue)
    statuses = {p: s for p in LIVE.glob("*.json") if (s := read_status(p))}
    by_ptn = {(s["dir"], Path(s["ptn"]).stem): p for p, s in statuses.items() if s["ptn"]}
    used, listed, plan = set(), set(), []
    for e in entries:
        target = ROOT / e["log"]
        listed.add(folder(target))
        run = {"kind": e["kind"], "cap": e["cap"], "dir": folder(target.parent), "planned": True}
        found = by_ptn.get((run["dir"], target.stem))
        if found:
            used.add(found)
            run.update(statuses[found])
        elif e["kind"] not in OWN_STATUS and (info := read_log(target)):
            run.update(info)
        run["label"] = e["label"]
        plan.append(run)
    for i, run in enumerate(plan):
        run["status"] = settle(run, any("source" in r for r in plan[i + 1:]), now)
    jobs = queue_runs(statuses, used, now)

    others = []
    for p, s in statuses.items():
        run: dict = dict(s, planned=False)
        run["status"] = settle(run, False, now)
        if p not in used and (run["status"] in (*LIVELY, "paused")
                              or now - run["touched"] < RECENT):
            others.append(run)
    covered = {(s["dir"], Path(s["ptn"]).stem) for s in statuses.values() if s["ptn"]}
    for p in [*GAMES.glob("*.log"), *GAMES.glob("*/*.log")]:
        try:
            fresh = now - p.stat().st_mtime < DISCOVER
        except OSError:
            continue
        if not fresh or folder(p) in listed or (folder(p.parent), p.stem) in covered:
            continue
        info = read_log(p)
        if info and info["games"]:
            run = dict(info, label=p.stem, planned=False, dir=folder(p.parent),
                       kind="sprt" if "llr" in info else "games", cap=None)
            run["status"] = settle(run, False, now)
            others.append(run)

    all_statuses = list(statuses.values())
    fallback = {(s["kind"], s["cap"]): r for s in all_statuses if (r := own_rate(s))}
    rates: dict[tuple, float] = {}
    cursor = latest = now
    known = True
    for run in plan:
        if run["kind"] == "fit":
            run["rate"] = None
            if run["status"] in ENDED:
                continue
            left = fit_left(run, all_statuses, now) if known else None
            if left is None:
                known = False
                continue
            run["starts"] = cursor
            run["eta"], run["worst"] = cursor + left, latest + left
            cursor, latest = run["eta"], run["worst"]
            continue
        group = (run["kind"], run["cap"], run["dir"])
        if (rate := own_rate(run) if "source" in run else None):
            rates[group] = rate
        run["rate"] = rates.get(group) or fallback.get((run["kind"], run["cap"]))
        if run["status"] in ENDED:
            continue
        if not run["rate"] or not known:
            known = False
            continue
        run["starts"] = cursor
        run["eta"] = cursor + expected_left(run, all_statuses) / run["rate"]
        run["worst"] = latest + (run["cap"] - run.get("games", 0)) / run["rate"]
        cursor, latest = run["eta"], run["worst"]
    for run in others:
        if run["kind"] == "fit":
            run["rate"] = None
            if run["status"] in LIVELY and (left := fit_left(run, all_statuses, now)) is not None:
                run["eta"] = run["worst"] = now + left
            continue
        run["rate"] = own_rate(run)
        if run["status"] in LIVELY and run["rate"] and \
                (left := expected_left(run, all_statuses)) is not None:
            run["eta"] = now + left / run["rate"]
            run["worst"] = now + (run["cap"] - run["games"]) / run["rate"] if run.get("cap") \
                else None
    others.sort(key=lambda r: r["touched"])

    # The queue plays one job at a time, in its own order, at the pace each time control has
    # played at lately.
    by_tc: dict[str, float] = {}
    for s in sorted(all_statuses, key=lambda s: s["touched"]):
        if s.get("tc") and (r := own_rate(s)):
            by_tc[s["tc"]] = r
    q_cursor, q_known = now, True
    for run in jobs:
        run["rate"] = (own_rate(run) if "source" in run else None) or by_tc.get(run["tc"])
        if run["status"] not in ("running", "stalled", "queued"):
            continue
        left = expected_left(run, all_statuses)
        if not q_known or not run["rate"] or left is None:
            q_known = False
            continue
        run["starts"] = q_cursor
        run["eta"] = q_cursor + left / run["rate"]
        run["worst"] = (q_cursor + (run["cap"] - run.get("games", 0)) / run["rate"]
                        if run.get("cap") else None)
        q_cursor = run["eta"]

    def clean(r: dict) -> dict:
        return {k: (None if isinstance(v, float) and not math.isfinite(v) else v)
                for k, v in r.items()}
    pending = any(r["status"] not in ENDED for r in plan)
    q = matchq.load()
    return {"now": now, "title": title, "runs": [clean(r) for r in plan + others],
            "end": cursor if known and pending else None,
            "latest": latest if known and pending else None,
            "queue": [clean(r) for r in jobs], "runner": matchq.read_runner(),
            "queue_paused": bool(q.get("paused")),
            "queue_end": q_cursor if q_known and any(r.get("eta") for r in jobs) else None}


def clock(t: float | None) -> str:
    if not t:
        return "?"
    when = time.localtime(t)
    if time.strftime("%Y%m%d", when) == time.strftime("%Y%m%d"):
        return time.strftime("%H:%M", when)
    # A queue of long-control tests ends days away, and a bare time would read as today.
    return time.strftime("%a %H:%M" if abs(t - time.time()) < 6 * 86400 else "%b %d %H:%M", when)


def duration(seconds: float) -> str:
    seconds = max(0, int(seconds))
    if seconds < 60:
        return f"{seconds}s"
    m = seconds // 60
    return f"{m // 60}h {m % 60:02d}m" if m >= 60 else f"{m}m"


def score(run: dict, short: bool = False) -> str:
    if run.get("w") is None:
        return ""
    if "lo" in run:
        return f"+{run['w']} -{run['l']} ={run['d']}  {run['elo']:+.0f} [{run['lo']:+d}, {run['hi']:+d}]"
    elo = f"Elo {run['elo'] or 0:+.1f} ±{run['err'] or 0:.1f}"
    return elo if short else f"+{run['w']} -{run['l']} ={run['d']}  {elo}"


def job_score(run: dict) -> str:
    """What a finished fit or datagen run shows in place of a match's score."""
    if run["kind"] == "fit" and run.get("averaged"):
        return f"held out {run['averaged'][0]:.4f}, results {run['averaged'][1]:.4f}"
    if run["kind"] == "datagen":
        return f"{run['positions']:,} positions"
    return ""


def job_progress(run: dict) -> tuple[float, str]:
    """A fit's place: its steps once training, else the files it has read."""
    if run["steps"]:
        return run["step"] / run["steps"], \
            f"step {run['step']}/{run['steps']}, epoch {run['epoch']}/{run['epochs']}"
    read, files = run["files"]
    return (read / files if files else 0.0), f"read {read}/{files} files"


def bar(fraction: float, width: int = 30) -> str:
    filled = round(width * max(0.0, min(1.0, fraction)))
    return "█" * filled + "░" * (width - filled)


def gauge(llr: float, lower: float, upper: float, width: int = 31) -> str:
    cells = ["─"] * width
    cells[round(-lower / (upper - lower) * (width - 1))] = "┼"
    cells[max(0, min(width - 1, round((llr - lower) / (upper - lower) * (width - 1))))] = "●"
    return f"{lower:+.2f} ├{''.join(cells)}┤ {upper:+.2f}"


def summary(model: dict) -> str:
    now, runs = model["now"], model["runs"]
    plan = [r for r in runs if r["planned"]]
    ended = sum(r["status"] in ENDED for r in plan)
    busy = sum(r["status"] in LIVELY for r in runs if not r["planned"])
    parts = []
    if plan:
        parts.append(f"all {len(plan)} queued runs done" if ended == len(plan)
                     else f"{ended} of {len(plan)} queued runs done")
    if model["end"]:
        parts.append(f"the queue ends ~{clock(model['end'])}, {duration(model['end'] - now)} "
                     f"from now, {clock(model['latest'])} at the latest")
    if busy:
        parts.append(f"{busy} other run{'s' if busy > 1 else ''} going")
    queue = model.get("queue") or []
    if queue:
        waiting = sum(r["status"] in ("queued", *LIVELY) for r in queue)
        text = f"match queue: {waiting} to play"
        if model.get("queue_paused"):
            text += ", paused"
        elif waiting and not model.get("runner"):
            text += ", no runner going"
        if model.get("queue_end"):
            text += f", ends ~{clock(model['queue_end'])}"
        parts.append(text)
    return ". ".join(p[:1].upper() + p[1:] for p in parts) if parts else "Nothing running"


def queue_line(run: dict, width: int) -> str:
    """One job of the match queue, for the terminal."""
    j = run["job"]
    detail = []
    if run.get("games"):
        detail.append(f"{run['games']}" + (f"/{run['cap']}" if run.get("cap") else "") + " games")
        detail.append(score(run, True))
    if run.get("llr") is not None:
        detail.append(f"LLR {run['llr']:+.2f}")
    if run.get("eta"):
        detail.append(f"starts ~{clock(run['starts'])}, ends ~{clock(run['eta'])}"
                      if run["status"] == "queued" else f"ends ~{clock(run['eta'])}")
    what = f"{j['rung'] or j['tc']}" + (f" [{run['sprt'][0]:g}, {run['sprt'][1]:g}]"
                                        if run.get("sprt") else "")
    if j.get("verify"):
        what += f" > {j['verify']['rung']}"
    tag = j.get("verdict") or run["status"]
    return (f"    #{j['id']:<3} p{j['priority']:<2} {tag:<12} {run['label'][:width].ljust(width)}  "
            f"{what:<16} {'  '.join(detail)}")


def render_text(model: dict, colour: bool) -> str:
    def paint(code: str, s: str) -> str:
        return f"\x1b[{code}m{s}\x1b[0m" if colour else s

    now, runs, queue = model["now"], model["runs"], model.get("queue") or []
    out = [paint("1", model["title"] or "Runs") + "   " + time.strftime("%H:%M:%S"),
           summary(model), ""]
    if not runs and not queue:
        return "\n".join(out)
    cols = shutil.get_terminal_size((110, 40)).columns
    width = max(16, min(max(len(r["label"]) for r in runs + queue), cols - 64))
    ended = sorted((r for r in runs if r["status"] in ENDED), key=lambda r: -r["touched"])
    for run in ended:
        label = run["label"][:width].ljust(width)
        if run.get("verdict"):
            tag = paint({"PASSED": "32", "FAILED": "31"}.get(run["verdict"], "33"),
                        f"{run['verdict']:<12}")
        else:
            tag = paint("33", f"{run['status']:<12}") if run["status"] != "done"                 else "done        "
        if run["kind"] == "fit":
            count = f"{run['epochs']} ep"
        else:
            count = str(run["games"]) if run["status"] == "done" or not run["cap"] \
                else f"{run['games']}/{run['cap']}"
        result = job_score(run) if run["kind"] in OWN_STATUS else score(run, True)
        out.append(f"  {label}  {tag} {count:>8}  {result:<30} "
                   f"{duration(run['touched'] - run['start']):>7}")
    for run in (r for r in runs + queue if r["status"] in LIVELY):
        hue = "36" if run["status"] == "running" else "1;33"
        games, cap = run["games"], run["cap"]
        where = f"  (queue #{run['job']['id']})" if run.get("job") else \
            "" if run["planned"] else "  (not queued)"
        out += ["", f"  {paint('1', run['label'])}  {paint(hue, run['status'].upper())}"
                + paint("2", where)]
        if run["kind"] == "fit":
            fraction, where = job_progress(run)
            out.append(f"    {paint(hue, bar(fraction))} {where}  {run['phase']}  "
                       f"started {clock(run['start'])}")
            if run["positions"]:
                out.append(f"    {run['positions']:,} positions"
                           + (f" on {run['device']}" if run["device"] else ""))
            for i, (_, held, results) in enumerate(run["losses"], 1):
                out.append(f"    epoch {i}: held out {held:.6f}, against results {results:.6f}")
            if run.get("averaged"):
                out.append(f"    averaged: held out {run['averaged'][0]:.6f}, "
                           f"against results {run['averaged'][1]:.6f}")
        else:
            rate = f"  {run['rate'] * 60:.0f}/min" if run["rate"] else ""
            progress = f"{paint(hue, bar(games / cap))} {games}/{cap}" if cap else f"{games}"
            out.append(f"    {progress} games{rate}  started {clock(run['start'])}")
        if run["kind"] == "datagen" and run["positions"]:
            out.append(f"    {run['positions']:,} positions")
        if run.get("w") is not None:
            out.append(f"    {score(run)}" + (f"  pairs {run['pairs']}" if run.get("pairs") else ""))
        if run.get("llr") is not None:
            out.append(f"    LLR {gauge(run['llr'], run['lower'], run['upper'])}  {run['llr']:+.2f}")
        if run.get("moved"):
            out.append(f"    moved {run['moved'][:cols - 12]}")
        if run["status"] == "stalled":
            out.append(paint("1;33", f"    no game for {duration(now - run['touched'])}: hung?"))
        elif run.get("eta"):
            line = f"    ends ~{clock(run['eta'])}, {duration(run['eta'] - now)} left"
            if run.get("worst") and run["worst"] - run["eta"] > 60:
                line += f", {clock(run['worst'])} at the cap"
            out.append(line)
    queued = [r for r in runs if r["status"] == "queued"]
    if queued:
        out.append("")
    for run in queued:
        label = run["label"][:width].ljust(width)
        when = f"starts ~{clock(run['starts'])}, ends ~{clock(run['eta'])}" if run.get("eta") else ""
        out.append(paint("2", f"  {label}  queued       {when}"))
    if queue or model.get("runner"):
        runner = model.get("runner")
        head = (f"runner {runner['pid']}: {runner['waiting']}" if runner
                else "no runner: start one with `python tools/matchq.py run`")
        out += ["", paint("1", "Match queue") + ("  paused" if model.get("queue_paused") else "")
                + "  " + paint("2", head)]
        group = None
        for run in queue:
            if run["group"]["name"] != group:
                group = run["group"]["name"]
                out.append(f"  {paint('1', group)}  p{run['group']['priority']}"
                           + (paint("2", "  held") if run["group"]["hold"] else ""))
            out.append(queue_line(run, width))
    return "\n".join(out)


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Run Queue</title>
<style>
:root { --bg:#f6f6f3; --card:#fff; --ink:#1c1c1a; --mute:#6c6b66; --line:#e2e1dc; --track:#ebeae5;
  --run:#2b6cd4; --ok:#1d8048; --bad:#c0362d; --warn:#a86f12; }
@media (prefers-color-scheme: dark) { :root { --bg:#141413; --card:#1d1d1b; --ink:#ecebe6;
  --mute:#9b9a93; --line:#2d2c29; --track:#2a2926; --run:#6fa2ff; --ok:#4fc27f; --bad:#ff6e64;
  --warn:#e2b04c; } }
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--ink);
  font:15px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif; }
main { max-width:880px; margin:0 auto; padding:22px 16px 48px; }
h1 { font-size:20px; margin:0; }
.sub { color:var(--mute); margin:2px 0 18px; }
.num { font-variant-numeric:tabular-nums; }
.card { background:var(--card); border:1px solid var(--line); border-radius:10px;
  padding:14px 16px; margin-bottom:12px; }
.head { display:flex; gap:10px; align-items:baseline; flex-wrap:wrap; }
.head b { flex:1 1 240px; }
.tag { font-size:12px; font-weight:700; letter-spacing:.04em; }
.running { color:var(--run); } .stalled { color:var(--warn); } .PASSED { color:var(--ok); }
.FAILED { color:var(--bad); } .INCONCLUSIVE, .stopped, .paused { color:var(--warn); }
.extra { color:var(--mute); font-size:12px; }
.bar { position:relative; height:8px; background:var(--track); border-radius:99px; margin:10px 0 8px; }
.bar i { position:absolute; left:0; top:0; bottom:0; background:var(--run); border-radius:99px; }
.bar u { position:absolute; top:-3px; bottom:-3px; width:2px; background:var(--mute); }
.stalled .bar i { background:var(--warn); }
.facts { display:flex; gap:6px 18px; flex-wrap:wrap; color:var(--mute); }
.facts span b { color:var(--ink); font-weight:600; }
.llr { position:relative; height:8px; margin:14px 0 4px; border-radius:99px;
  background:linear-gradient(90deg, var(--bad), var(--track) 50%, var(--ok)); opacity:.85; }
.llr i { position:absolute; top:-4px; width:4px; height:16px; margin-left:-2px; border-radius:2px;
  background:var(--ink); }
.llr u { position:absolute; top:0; bottom:0; width:1px; background:var(--ink); opacity:.4; }
.ends { display:flex; justify-content:space-between; color:var(--mute); font-size:12px; }
table { width:100%; border-collapse:collapse; }
td { padding:7px 6px; border-top:1px solid var(--line); vertical-align:baseline; }
tr:first-child td { border-top:0; }
td.r { text-align:right; white-space:nowrap; }
.queued td { color:var(--mute); }
h2 { font-size:13px; text-transform:uppercase; letter-spacing:.06em; color:var(--mute); margin:22px 0 8px; }
.warn { color:var(--warn); font-weight:600; }
#stale { color:var(--warn); }
.params { display:grid; grid-template-columns:repeat(auto-fill, minmax(240px, 1fr)); gap:6px 16px;
  margin-top:10px; font-size:13px; }
/* One line whatever the lengths, so every cell is the same height and the rows stay aligned. */
.p .pt { display:flex; justify-content:space-between; gap:8px; white-space:nowrap; }
.p .pn { color:var(--mute); min-width:0; overflow:hidden; text-overflow:ellipsis; }
.p .pt .num { flex-shrink:0; }
.p.ch .pn { color:var(--ink); font-weight:600; }
.rng { position:relative; height:4px; background:var(--track); border-radius:99px; margin-top:3px; }
.rng u { position:absolute; top:-2px; bottom:-2px; width:1px; background:var(--mute); }
.rng i { position:absolute; top:-2px; width:8px; height:8px; margin-left:-4px; border-radius:99px;
  background:var(--run); }
.p.ch .rng i { background:var(--warn); }
.held { color:var(--warn); } .error { color:var(--bad); }
.q-held td, .q-done td:not(.ctl):not(.tag), .q-error td:not(.ctl):not(.tag) { color:var(--mute); }
td.ctl { white-space:nowrap; text-align:right; }
tr.qgroup td { padding-top:12px; border-bottom:1px solid var(--line); }
tr.qgroup:first-child td { padding-top:2px; }
button { font:inherit; font-size:12px; line-height:1.2; padding:3px 8px; margin-left:4px;
  border:1px solid var(--line); border-radius:6px; background:var(--card); color:var(--ink);
  cursor:pointer; }
button:hover { border-color:var(--mute); }
#runner { flex:1 1 240px; }
@media (max-width:560px) { .hide { display:none; } }
</style></head>
<body><main>
<h1 id="title">Runs</h1>
<div class="sub num"><span id="summary"></span> <span id="stale" hidden>· the server is not answering</span></div>
<div id="live"></div>
<h2 id="mh">Match queue</h2><div class="card" id="mcard">
<div class="head"><span id="runner" class="extra"></span><span id="qctl"></span></div>
<table id="mq"></table><div id="msg" class="extra" style="margin-top:6px"></div></div>
<h2 id="qh">Queued</h2><div class="card"><table id="queued"></table></div>
<h2 id="dh">Done</h2><div class="card"><table id="done"></table></div>
</main>
<script>
const $ = s => document.querySelector(s);
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
// A day as well when it is not today: a queue of long tests ends days away.
const clock = t => {
  if (!t) return '?';
  const d = new Date(t * 1000), now = new Date();
  const hm = d.toLocaleTimeString([], {hour: '2-digit', minute: '2-digit'});
  if (d.toDateString() === now.toDateString()) return hm;
  return d.toLocaleDateString([], Math.abs(d - now) < 6 * 864e5 ? {weekday: 'short'} : {month: 'short', day: 'numeric'}) + ' ' + hm;
};
const dur = s => { s = Math.max(0, Math.round(s)); if (s < 60) return s + 's';
  const m = Math.floor(s / 60); return m >= 60 ? Math.floor(m / 60) + 'h ' + String(m % 60).padStart(2, '0') + 'm' : m + 'm'; };
const sign = x => (x >= 0 ? '+' : '') + x;
const ended = r => ['done', 'stopped', 'paused'].includes(r.status);
function score(r, short) {
  if (r.w === undefined || r.w === null) return '';
  if (r.lo !== undefined) return `+${r.w} −${r.l} =${r.d} &nbsp; <b>${sign(r.elo)}</b> [${sign(r.lo)}, ${sign(r.hi)}]`;
  const elo = `<b>${sign((r.elo || 0).toFixed(1))}</b> ± ${(r.err || 0).toFixed(1)}`;
  return short ? elo : `+${r.w} −${r.l} =${r.d} &nbsp; Elo ${elo}`;
}
const line = html => `<div class="facts num" style="margin-top:4px">${html}</div>`;
const losses = (what, held, results) => line(`${what}: held out <b>${held.toFixed(6)}</b>, against results <b>${results.toFixed(6)}</b>`);
function jobScore(r) {
  if (r.kind === 'fit') return r.averaged ? `held out <b>${r.averaged[0].toFixed(4)}</b>, results <b>${r.averaged[1].toFixed(4)}</b>` : '';
  if (r.kind === 'datagen') return `${r.positions.toLocaleString()} positions`;
  return score(r, true);
}
// Half up, as tools/tune.py rounds what it would ship.
const shipped = x => Math.floor(x + 0.5);
// In src/tune.h's order, which never changes, so a parameter stays where the eye left it.
function params(spsa) {
  const at = (x, p) => 100 * (x - p[3]) / Math.max(1, p[4] - p[3]);
  const changed = spsa.filter(p => shipped(p[2]) !== shipped(p[1])).length;
  const cells = spsa.map(p => {
    const ch = shipped(p[2]) !== shipped(p[1]);
    return `<div class="p${ch ? ' ch' : ''}" title="range ${p[3]} to ${p[4]}; would ship as ${shipped(p[2])}">
      <div class="pt"><span class="pn">${esc(p[0])}</span><span class="num">${p[1]} → <b>${p[2].toFixed(1)}</b></span></div>
      <div class="rng"><u style="left:${at(p[1], p)}%"></u><i style="left:${at(p[2], p)}%"></i></div></div>`;
  }).join('');
  return line(`${spsa.length} parameters, <b>${changed}</b> would ship changed`) + `<div class="params">${cells}</div>`;
}
function live(r, now) {
  let bar = '', facts = [], lines = '';
  if (r.kind === 'fit') {
    const reading = !r.steps;
    const part = reading ? (r.files[1] ? r.files[0] / r.files[1] : 0) : r.step / r.steps;
    bar = `<div class="bar"><i style="width:${100 * part}%"></i></div>`;
    facts.push(reading ? `<span>read <b class="num">${r.files[0]}</b> / ${r.files[1]} files</span>`
      : `<span>step <b class="num">${r.step}</b> / ${r.steps}, epoch <b>${r.epoch}</b> / ${r.epochs}</span>`);
    facts.push(`<span>${esc(r.phase)}</span>`);
    if (r.positions) facts.push(`<span><b class="num">${r.positions.toLocaleString()}</b> positions${r.device ? ' on ' + esc(r.device) : ''}</span>`);
    lines = r.losses.map((l, i) => losses('epoch ' + (i + 1), l[1], l[2])).join('');
    if (r.averaged) lines += losses('averaged', r.averaged[0], r.averaged[1]);
  } else if (r.cap) {
    const mark = r.eta && r.rate ? `<u style="left:${Math.min(100, 100 * (r.games + (r.eta - now) * r.rate) / r.cap)}%" title="expected end"></u>` : '';
    bar = `<div class="bar"><i style="width:${100 * r.games / r.cap}%"></i>${mark}</div>`;
    facts.push(`<span><b class="num">${r.games}</b> / ${r.cap} games</span>`);
  } else if (r.eta && r.rate) {
    // No cap: an SPRT plays to its verdict, so the bar is against where it is expected to end.
    const total = Math.max(1, r.games + (r.eta - now) * r.rate);
    bar = `<div class="bar"><i style="width:${100 * r.games / total}%"></i></div>`;
    facts.push(`<span><b class="num">${r.games}</b> games of ~${Math.round(total)} expected</span>`);
  } else facts.push(`<span><b class="num">${r.games}</b> games</span>`);
  if (r.kind === 'datagen' && r.positions) lines = line(`<b>${r.positions.toLocaleString()}</b> positions`);
  if (r.rate) facts.push(`<span><b class="num">${Math.round(r.rate * 60)}</b>/min</span>`);
  facts.push(`<span>started <b>${clock(r.start)}</b></span>`);
  if (r.status === 'stalled') facts.push(`<span class="warn">no game for ${dur(now - r.touched)}: hung?</span>`);
  else if (r.eta) facts.push(`<span>ends ~<b>${clock(r.eta)}</b>, ${dur(r.eta - now)} left` +
    (r.worst && r.worst - r.eta > 60 ? `, ${clock(r.worst)} at the cap` : '') + '</span>');
  let llr = '';
  if (r.llr !== undefined && r.llr !== null) {
    const at = x => 100 * (x - r.lower) / (r.upper - r.lower);
    llr = `<div class="llr"><u style="left:${at(0)}%"></u><i style="left:${Math.max(0, Math.min(100, at(r.llr)))}%"></i></div>
      <div class="ends num"><span>${r.lower.toFixed(2)} fail</span><span>LLR <b>${sign(r.llr.toFixed(2))}</b></span><span>pass ${sign(r.upper.toFixed(2))}</span></div>`;
  }
  return `<div class="card ${r.status}"><div class="head"><b>${esc(r.label)}</b>
    ${r.job ? `<span class="extra">queue #${r.job.id}</span>` : r.planned ? '' : '<span class="extra">not queued</span>'}
    <span class="tag ${r.status}">${r.status.toUpperCase()}</span></div>${bar}
    <div class="facts" style="margin-top:${bar ? 0 : 8}px">${facts.join('')}</div>
    <div class="facts num" style="margin-top:4px">${score(r)}${r.pairs ? ' &nbsp; pairs [' + r.pairs.join(', ') + ']' : ''}</div>${lines}${llr}
    ${r.spsa ? params(r.spsa) : r.moved ? line('moved ' + esc(r.moved)) : ''}</div>`;
}
// The header is what keeps another site open in this browser from driving the queue: a page
// elsewhere cannot send it without the server's leave, which it never gives.
async function act(id, op, group) {
  try {
    const res = await fetch('action', {method: 'POST', cache: 'no-store',
      headers: {'Content-Type': 'application/json', 'X-Queue': '1'}, body: JSON.stringify({id, op, group})});
    const m = await res.json();
    $('#msg').textContent = m.ok ? m.message : 'refused: ' + m.error;
  } catch (e) { $('#msg').textContent = 'the server is not answering'; }
  tick();
}
// Group names are letters, digits, '.', '_' and '-' (tools/matchq.py), so safe in a quoted argument.
function groupRow(g) {
  const b = (op, text, title) => `<button onclick="act(null,'${op}','${g.name}')" title="${title}">${text}</button>`;
  const ctl = b('up', '▲', 'group priority up') + b('down', '▼', 'group priority down')
    + (g.hold ? b('resume', 'Resume', 'the group plays again')
              : b('pause', 'Pause', 'hold the group; what of it plays stops now, its games kept'));
  return `<tr class="qgroup"><td colspan="5"><b>${esc(g.name)}</b>
    <span class="extra">group priority ${g.priority}${g.hold ? ' · held' : ''}</span></td><td class="ctl">${ctl}</td></tr>`;
}
function queueRows(q) {
  let group = null, out = '';
  for (const r of q) {
    if (r.group.name !== group) { group = r.group.name; out += groupRow(r.group); }
    out += queueRow(r);
  }
  return out;
}
function queueRow(r) {
  const j = r.job, tag = j.verdict || r.status;
  const what = esc(j.rung ? j.rung.toUpperCase() + ' ' + j.tc : j.tc) + (r.sprt ? ` [${r.sprt[0]}, ${r.sprt[1]}]` : '')
    + (j.verify ? ` → ${j.verify.rung.toUpperCase()} if it passes` : '');
  let detail = r.games ? `${r.games}${r.cap ? ' / ' + r.cap : ''} g · ${score(r, true)}` : '';
  if (r.llr !== undefined && r.llr !== null) detail += ` · LLR <b>${sign(r.llr.toFixed(2))}</b>`;
  const when = r.eta ? (r.status === 'queued' ? `~${clock(r.starts)} – ${clock(r.eta)}` : `ends ~${clock(r.eta)}`) : '';
  const b = (op, text, title) => `<button onclick="act(${j.id},'${op}')" title="${title}">${text}</button>`;
  let ctl = b('up', '▲', 'priority up') + b('down', '▼', 'priority down');
  if (j.state === 'error' || j.hold) ctl += b('resume', 'Resume', 'back in the queue');
  else if (j.state !== 'done') ctl += b('pause', 'Pause', 'hold it; if it is playing it stops now, its games kept');
  if (j.state === 'done' && j.verdict === 'INCONCLUSIVE') ctl += b('uncap', 'Carry on', 'play on to a verdict');
  ctl += `<button onclick="if (confirm('Take #${j.id} off the queue? Its games and status stay.')) act(${j.id},'remove')" title="off the queue">✕</button>`;
  return `<tr class="q-${r.status}"><td class="num">#${j.id}</td>
    <td>${esc(r.label)}<div class="extra">${what} · priority ${j.priority}${j.light ? ' · light' : ''}${j.note ? ' · ' + esc(j.note) : ''}</div></td>
    <td class="tag ${tag}">${tag.toUpperCase()}</td><td class="r num hide">${detail}</td>
    <td class="r num">${when}</td><td class="ctl">${ctl}</td></tr>`;
}
function render(m) {
  const now = m.now, runs = m.runs, q = m.queue || [];
  $('#title').textContent = m.title || 'Runs';
  document.title = m.title ? 'Queue: ' + m.title : 'Run Queue';
  $('#summary').textContent = m.summary + ` · updated ${new Date(now * 1000).toLocaleTimeString()}`;
  $('#live').innerHTML = runs.concat(q).filter(r => r.status === 'running' || r.status === 'stalled').map(r => live(r, now)).join('');
  $('#mh').hidden = $('#mcard').hidden = !q.length && !m.runner;
  $('#runner').textContent = m.runner ? `runner ${m.runner.pid}: ${m.runner.waiting}`
    : 'no runner: start one with  python tools/matchq.py run';
  $('#qctl').innerHTML = m.queue_paused ? `<button onclick="act(null,'resume')">Resume queue</button>`
    : `<button onclick="act(null,'pause')" title="what plays stops now, its games kept">Pause queue</button>`;
  $('#mq').innerHTML = queueRows(q);
  const queued = runs.filter(r => r.status === 'queued');
  $('#qh').hidden = $('#queued').parentNode.hidden = !queued.length;
  $('#queued').innerHTML = queued.map(r => `<tr class="queued"><td>${esc(r.label)}</td>
    <td class="r num">${r.eta ? '~' + clock(r.starts) + ' – ' + clock(r.eta) : ''}</td></tr>`).join('');
  const done = runs.filter(ended);
  $('#dh').hidden = $('#done').parentNode.hidden = !done.length;
  $('#done').innerHTML = done.sort((a, b) => b.touched - a.touched).map(r => {
    const tag = r.verdict || r.status;
    return `<tr><td>${esc(r.label)}</td><td class="tag ${tag}">${tag.toUpperCase()}</td>
      <td class="r num hide">${r.kind === 'fit' ? r.epochs + ' ep' : (r.status !== 'done' && r.cap ? r.games + '/' + r.cap : r.games) + ' g'}</td>
      <td class="r num">${jobScore(r)}</td><td class="r num hide">${dur(r.touched - r.start)}</td></tr>`;
  }).join('');
}
async function tick() {
  try { render(await (await fetch('data', {cache: 'no-store'})).json()); $('#stale').hidden = true; }
  catch (e) { $('#stale').hidden = false; }
}
tick(); setInterval(tick, 3000);
</script></body></html>
"""


def serve(queue: Path, host: str, port: int) -> None:
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.path.split("?")[0] == "/data":
                model = build(queue)
                model["summary"] = summary(model)
                body, kind = json.dumps(model).encode(), "application/json"
            else:
                body, kind = PAGE.encode(), "text/html; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self) -> None:
            # Only the page's own script sends the header, so no other site can change the queue.
            if self.path.split("?")[0] != "/action" or self.headers.get("X-Queue") != "1":
                self.send_error(403)
                return
            try:
                length = min(int(self.headers.get("Content-Length") or 0), 4096)
                ask = json.loads(self.rfile.read(length) or b"{}")
                op, job, group = str(ask.get("op")), ask.get("id"), ask.get("group")
                if op not in ("pause", "resume", "up", "down", "remove", "uncap"):
                    raise ValueError(f"no such change: {op}")
                target = str(group) if group is not None else None if job is None else int(job)
                reply = {"ok": True, "message": matchq.act(op, target)}
            except (ValueError, TypeError, TimeoutError) as error:
                reply = {"ok": False, "error": str(error)}
            body = json.dumps(reply).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args) -> None:
            pass

    server = http.server.ThreadingHTTPServer((host, port), Handler)
    print(f"serving at http://{'localhost' if host == '127.0.0.1' else host}:{port}", flush=True)
    server.serve_forever()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--queue", type=Path, default=QUEUE)
    parser.add_argument("--interval", type=float, default=5.0, help="seconds between redraws")
    parser.add_argument("--once", action="store_true", help="print once and exit")
    parser.add_argument("--serve", type=int, metavar="PORT", help="serve a page instead")
    parser.add_argument("--host", default="127.0.0.1",
                        help="0.0.0.0 lets other machines on the network see the page")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        if args.serve:
            serve(args.queue, args.host, args.serve)
        elif args.once:
            print(render_text(build(args.queue), sys.stdout.isatty()))
        else:
            os.system("")  # lets a Windows console take ANSI escapes
            while True:
                text = render_text(build(args.queue), True).replace("\n", "\x1b[K\n")
                sys.stdout.write("\x1b[H" + text + "\x1b[K\n\x1b[J")
                sys.stdout.flush()
                time.sleep(args.interval)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
