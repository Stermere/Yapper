"""
mkbook.py - build an opening book of four-ply positions the engine sees as typical.

    python tools/mkbook.py --size 6 --halfkomi 4 --out tests/books/6s_4ply.txt
    python tools/mkbook.py --size 3 --plies 2 --out tests/books/3s_2ply.txt
    python tools/mkbook.py --size 6 --count 12000 --out tests/books/6s_4ply_12k.txt

An opening is only fair if it does not hand one side the game, and match.py plays each one
with both colours, so what is left of any bias cancels. The filter is the engine's own
shallow search, so rebuild a book only with a reason: changing it changes every later match.

Stdlib only.
"""

from __future__ import annotations

import argparse
import itertools
import math
import os
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import takref
from perftdiff import Engine


def search_score(engine: Engine, opening: str, depth: int) -> int:
    engine.send(f"position startpos moves {opening}")
    engine.send(f"go depth {depth}")
    score = 0
    while True:
        line = engine.process.stdout.readline()
        if not line:
            raise RuntimeError("engine exited")
        if line.startswith("bestmove"):
            return score
        words = line.split()
        if "cp" in words:
            score = int(words[words.index("cp") + 1])


def stone_colors(plies: int) -> list[int]:
    """The colour of the stone each ply places: the first two are the opponent's."""
    return [1 - k if k < 2 else k % 2 for k in range(plies)]


def position_class(opening: list[str], where: dict[str, tuple[int, int]], size: int) -> tuple:
    """One key for every opening that reaches the same position, by transposition or by turning
    and mirroring the board: each would be the same game twice at fixed nodes."""
    colors = stone_colors(len(opening))
    best = None
    for turn in range(8):
        stones: list[list[tuple[int, int]]] = [[], []]
        for name, color in zip(opening, colors):
            r, f = where[name]
            if turn & 4:
                r, f = f, r
            if turn & 2:
                r = size - 1 - r
            if turn & 1:
                f = size - 1 - f
            stones[color].append((r, f))
        key = (tuple(sorted(stones[0])), tuple(sorted(stones[1])))
        best = key if best is None or key < best else best
    return best


def main() -> int:
    default_engine = "./yapper.exe" if os.name == "nt" else "./yapper"
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--engine", default=default_engine)
    parser.add_argument("--size", type=int, default=6)
    parser.add_argument("--plies", type=int, default=4)
    parser.add_argument("--halfkomi", type=int, default=4)
    parser.add_argument("--count", type=int, default=1000)
    parser.add_argument("--depth", type=int, default=6)
    parser.add_argument("--sample", type=int, default=3, help="openings tried per one kept")
    parser.add_argument("--seed", type=int, default=20261031)
    parser.add_argument("--out", required=True)
    parser.add_argument("--scores", help="write every opening tried here, with its score")
    args = parser.parse_args()

    rng = random.Random(args.seed)
    engine = Engine(args.engine)
    engine.send(f"setoption name HalfKomi value {args.halfkomi}")
    engine.send(f"teinewgame {args.size}")

    where = {takref.square_name(r, f): (r, f) for r in range(args.size) for f in range(args.size)}
    squares = list(where)
    # Positions, not move orders: one opening of each, so no game is played twice. A small board
    # has fewer than were asked for; then every one of them is kept.
    if math.perm(len(squares), args.plies) <= 100_000:
        classes = {}
        for opening in itertools.permutations(squares, args.plies):
            classes.setdefault(position_class(list(opening), where, args.size), " ".join(opening))
        candidates = list(classes.values())
        rng.shuffle(candidates)
        candidates = candidates[: args.count * args.sample]
    else:
        seen, candidates = set(), []
        while len(candidates) < args.count * args.sample:
            opening = rng.sample(squares, args.plies)
            key = position_class(opening, where, args.size)
            if key not in seen:
                seen.add(key)
                candidates.append(" ".join(opening))
    count = min(args.count, len(candidates))
    scored = {opening: search_score(engine, opening, args.depth) for opening in candidates}
    engine.close()
    if args.scores:
        Path(args.scores).write_text(
            "".join(f"{score} {opening}\n" for opening, score in scored.items()), newline="\n")

    # The engine's opinion of an even position drifts with komi and with the evaluation, so
    # a fixed window around zero can reject nearly everything. The median follows it.
    median = sorted(scored.values())[len(scored) // 2]
    even = sorted(scored, key=lambda opening: abs(scored[opening] - median))[:count]
    rng.shuffle(even)
    book = {opening: None for opening in even}
    spread = [scored[opening] for opening in even]
    print(f"median {median} cp, kept {min(spread)} to {max(spread)} cp")

    Path(args.out).write_text("\n".join(book) + "\n", newline="\n")
    print(f"{args.out}: kept {len(book)} of {len(scored)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
