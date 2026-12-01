# Experiments

Every measurement goes here, with the conditions that produced it. Machine unless noted:
Ryzen 7 5800X, Windows 11, one thread. Up to E6 that is gcc 12.2 `-O3 -flto -march=native`, and
from E7 clang 15.0.7 `-O3 -march=native` as one translation unit.

Bench signature now: **1388639 nodes**, identical from clang native, clang generic and gcc
`popcnt`. It was 49104542 at the end of the skeleton, E9 and E10 moved it to 44927798, the fitted
evaluation of E15 and E17 to 10797140, the search work of E20 to E25 to 9465377, the network of E34
to 11191478, the search work of E36 to 5871664, E38's networks to 3204012, E39's one network to
3378307, E40's wider network and history to 3296722, E42's refit on gen 10 to 2723456, and its
tighter move-count pruning moved it here.

## Speed

Nodes per second, single thread, with the hash and road check running as they do in search.
These numbers are from before E7, and E8 has the current ones.

| Position | Depth | Nodes | make/unmake every leaf | Bulk count at the leaves |
|---|---|---|---|---|
| 6x6 start | 5 | 1,253,506,520 | 112 M/s | 3.1 G/s |
| 6x6 endgame | 4 | 395,359,484 | 48 M/s | 1.5 G/s |
| 8x8 start | 5 | 26,642,455,192 | 118 M/s | 6.0 G/s |

The endgame is the honest number: the start positions are nearly all placements. The
full published suite, depth 5 of that endgame included (48,986,506,534 nodes), takes 36
seconds. Search runs at about 3.6 M/s with the placeholder evaluation.

The race against other engines is E5, then E8.

## Correctness

| Check | Result |
|---|---|
| `published.perft`, 9 positions, full depth | 0 failures |
| `sealed.perft`, 144 positions, sizes 3-8 | 0 failures |
| selftest | 576,610,929 checks, 0 failures |
| perftdiff, 48 games per size, depth 3 | 101,986 positions, 0 differences |
| UB trap build (`-fsanitize=undefined`), selftest and perft | clean |

## Harness known-answer tests

A test that cannot pass a clear gain and reject a null means nothing, so these came first.
All on 6x6, 2 komi, `tests/books/6s_4ply.txt`, 7 concurrent.

| # | Match | Bounds | Expected | Result | Games | Elo |
|---|---|---|---|---|---|---|
| E1 | 20k nodes vs 5k nodes | [0, 5] | PASS | **PASSED** | 462 | +207.3 +/- 35.2 |
| E2 | 5k nodes vs 20k nodes | [0, 5] | FAIL | **FAILED** | 454 | -208.7 +/- 35.5 |
| E3 | same binary, 1+0.01 | [0, 20] | not PASS | **FAILED** | 476 | -22.7 +/- 29.0 |

E1 and E2 are the same match with the roles swapped, and came back mirror images. E3's
interval includes zero, as a null's should.

## E4: time management

`set_time_budget()` could spend almost the whole clock on one move and reserved nothing for
getting the move back, so a low clock flagged. It now keeps 20 ms aside and never stakes
more than half of what is left. Bench unchanged.

| Match | Before | After |
|---|---|---|
| 8x8, 2+0.02 | 7 flags in 48 games | 0 in 60 |
| 8x8, 1+0.01 | - | 3 in 40 |
| 6x6, 1+0.01 | - | 3 in 476 |

Moving the runner from threads to processes was not what fixed it: 5 flags remained
afterwards. Below 2+0.02 on 8x8 the increment is shorter than this runner's turnaround.

## E5: move generation against the baselines

`make speed`, 2026-11-01, best of three, nothing else running. Mnps on 6x6.

| Position | Depth | Yapper full | Topaz full | Tiltak full | Yapper bulk | Tiltak bulk |
|---|---|---|---|---|---|---|
| Start | 5 | **103.3** | 44.8 | 15.9 | **2915.7** | 221.3 |
| Midgame | 4 | **54.6** | 23.9 | 9.3 | **958.1** | 66.3 |
| Late | 4 | **48.3** | 19.0 | 8.4 | **2062.5** | 107.4 |
| Endgame | 4 | **48.1** | 19.3 | 8.5 | **1550.7** | 90.4 |

Yapper leads by 2.1 to 2.5 times on full make/unmake, and 13 to 19 times on bulk counting.

Each baseline was timed through its own perft: Tiltak fc4f52f and Topaz 2989527, with rustc
1.90 and `-C target-cpu=native`, as Yapper uses `-march=native`. Read it with these in mind:

- Topaz has no bulk mode, so there is only a full number for it.
- Topaz's perft does not stop at finished games, so it reports more nodes (454M against 395M
  on the endgame) and does no game-end check at them. That flatters it, so the lead is
  understated if anything.
- Tiltak's full mode carries per-node checking overhead, so bulk is its fairer number.
- Node counts matched Tiltak exactly on all four, two of them positions neither suite had
  covered, which is one more independent check of the rules.
- This is perft, not search. It says nothing about strength.

## E6: first games against another engine

The real racetrack, Yapper against Tiltak at 5+0.05 on 6x6 with 2 komi, 40 games from
`tests/books/6s_4ply.txt`: **+1 -39**, about -636 Elo [-1106, -289]. No illegal moves,
crashes or time losses, so TEI holds up. The score is the placeholder evaluation, and no
strength work is planned until move generation is settled.

## E7: where the time went in make and unmake

Three experiments set the direction, on a build that still ran at 48 Mnps on the endgame:

- Stubbing out the hash gained 50% on spreads. A hash with half the multiplies gained only 10%,
  so the multiplies were not the cost.
- One move made and unmade in a loop, so perfectly predicted, cost 16 ns for a 1-hop spread, and
  another 5 ns per hop. Shuffling the moves added 3 ns. So it was not branch misses or stalls.
- The disassembly explained both: 290 instructions for a 1-hop spread, most of them spills. The
  compiler had run out of registers, and every placement paid to save them too because it
  shared a function with spreads.

Then, in order, on the race positions, full / bulk Mnps. Bulk below 100 ms is noisy, so read
those to two figures. All of this kept bench and move order exactly, except where marked.

| Change | Start | Midgame | Late | Endgame |
|---|---|---|---|---|
| Baseline | 112 / 3100 | 54 / 960 | 49 / 2000 | 48 / 1500 |
| `tall`, line table for reach, road filter, owners in registers, state as one block | 98 / 4100 | 54 / 2000 | 49 / 3200 | 48 / 2900 |
| Spreads out of line, state copied in two moves | 159 / 4800 | 59 / 2100 | 52 / 3400 | 51 / 3100 |
| Stacks carry their height, hash as a sum (E9) | 163 / 4800 | 77 / 2300 | 72 / 3700 | 69 / 3400 |
| No calls in the fast spread: towers flagged once per move | 168 / 4600 | 90 / 2500 | 86 / 4200 | 82 / 3800 |
| Moves on an arena in perft: 16 KB frames cost a Windows stack probe at every node | 166 / 6100 | 87 / 2700 | 85 / 4700 | 81 / 4300 |
| Save once per node instead of once per move | 179 / 6000 | 89 / 2700 | 87 / 4500 | 82 / 4100 |
| `flatten` on `perft_node`, flood out of line | 200 / 7100 | 99 / 3000 | 98 / 5100 | 93 / 4700 |
| Placements a rank at a time | 215 / 7300 | 103 / 3100 | 100 / 5000 | 94 / 4600 |
| Lone stones a direction at a time (E10), loops split by kind, no `stm` to flip, keys in the board | 261 / 8300 | 126 / 3200 | 113 / 5300 | 108 / 4800 |
| clang, one translation unit | 345 / 9700 | 130 / 3400 | 116 / 5500 | 111 / 5000 |
| Lone stones make and unmake on a path of their own | 347 / 10000 | 149 / 3400 | 119 / 5600 | 118 / 5100 |

The last row follows the leaves. Lone steps are 7% of them on the start, 35% on the midgame, 10%
on the late position and 17% on the endgame. One-hop spreads from stacks are another quarter of
the last three, and have no shortcut yet: unlike lone steps, they are not listed together.

Tried and dropped, because they did not earn their place:

| Idea | Result |
|---|---|
| gcc PGO | No gain on top of `flatten`, and 8% off bulk |
| clang PGO | The profile runtime is not in this install |
| Other optimiser flags, 10 sets of them | All within 3%, which is what a rebuild moves anyway |
| `flatten` on `search` | The compile had not finished after 4 CPU minutes |
| Testing both road filters and branching once | 5 to 15% off bulk: the branch was predicting fine |
| Pool sorted by hops, to help the hop branch | No change |
| Splitting `shr mem, cl` into three steps | No change |
| 16 or 8 byte state copies | 16 no change, 8 slower: store forwarding is not the limit |
| Reading the parent's state from the Undo | On the start position, +17% bulk on gcc but -12% full on clang |
| A lone step's unmake reading the mover from the board, not the Undo | No change |

## E8: move generation against the baselines

`make speed`, 2026-11-01, best of three, nothing else running. Mnps on 6x6, and the baselines
are the same builds as E5.

| Position | Depth | Yapper full | Topaz full | Tiltak full | Yapper bulk | Tiltak bulk |
|---|---|---|---|---|---|---|
| Start | 5 | **346.5** | 46.0 | 16.8 | **10038.8** | 233.0 |
| Midgame | 4 | **148.6** | 24.6 | 9.7 | **3442.1** | 68.4 |
| Late | 4 | **119.3** | 19.7 | 8.7 | **5598.9** | 107.6 |
| Endgame | 4 | **118.3** | 19.2 | 8.5 | **5132.4** | 91.3 |

Yapper leads these two by 6.0 to 7.5 times on full make/unmake, and 43 to 56 times on bulk
counting. It was 2.1 to 2.5 and 13 to 19 before E7. The notes under E5 still apply. Node counts again matched
Tiltak exactly on all four.

Raw generation, with no make at all, is 0.44 to 0.53 ns a move on the midgame, late and endgame
positions, and 0.29 on a position from the fourth ply.

Other sizes from the start position, in Mnps, against the build from before E7. Starts are nearly
all placements, so these flatter any board the way the 6x6 start does.

| Board | Depth | Nodes | Full, before | Full, now | Bulk, before | Bulk, now |
|---|---|---|---|---|---|---|
| 8x8 | 5 | 26,642,455,192 | 120.5 | **387.8** | 6,552.7 | **20,502.4** |
| 7x7 | 5 | 6,813,380,628 | - | **372.8** | - | **14,134.0** |
| 5x5 | 6 | 11,293,470,152 | 101.0 | **310.3** | 1,962.9 | **5,831.6** |
| 4x4 | 7 | 5,231,815,136 | - | **212.9** | - | **2,918.5** |

Those deep runs are from just before the lone-step row of E7, which does nothing on a start
position. Shallower, on the final build, against Tiltak, the one baseline raced on other sizes:

| Board | Depth | Nodes | Yapper full | Tiltak full | Yapper bulk | Tiltak bulk |
|---|---|---|---|---|---|---|
| 8x8 | 4 | 142,512,336 | **389.5** | 17.9 | **24853.0** | 385.5 |
| 7x7 | 4 | 48,051,008 | **390.2** | 17.1 | **18802.2** | 328.5 |
| 5x5 | 5 | 187,855,252 | **327.0** | 16.4 | **6712.5** | 189.5 |

That is about 20 times on full. Yapper's bulk runs here took under 30 ms, so read them to one
figure, or take the deep table above.

`make ARCH=generic` assumes nothing about the CPU, so popcount falls back to software and vectors
to SSE2. On the race positions:

| Position | Full | Share of native | Bulk | Share of native |
|---|---|---|---|---|
| Start | 304.9 | 88% | 7342.2 | 73% |
| Midgame | 124.6 | 84% | 2778.5 | 81% |
| Late | 94.6 | 79% | 4278.7 | 76% |
| Endgame | 93.6 | 79% | 4012.2 | 78% |

Even so it is 4.8 to 6.6 times Topaz on full, and 8.0 to 9.2 times syntaks on bulk, with both of
those built for this exact CPU.

The two newer engines race on bulk alone, and that result is E13.

## E9: stacks that carry their height, and a hash that is a sum

Dropping `height[]` for a sentinel bit took a load and a store out of every hop, and hashing
the change as `(new - old) * key` took each square from two full mixes to one multiply. This
changes every hash, so bench and the table's behaviour both move: a behavioural change.

6x6, 2 komi, `tests/books/6s_4ply.txt`, 7 concurrent, bounds [-20, +5], against the skeleton:

| TC | Result | Games | Elo | Pairs |
|---|---|---|---|---|
| 1+0.01 | **PASSED** | 138 | +76.8 +/- 49.8 | [6, 0, 40, 4, 19] |
| 2+0.02, new seed | **PASSED** | 464 | +20.2 +/- 29.7 | [42, 10, 113, 13, 54] |

The first was too fast and too large to believe, so the second was run to check it. It agrees on
the verdict and not on the size, which is the early-stop bias TESTING.md warns about. The bounds
are coarse on purpose. Pairs here are far more polarised than a chess engine's, and [-10, +2]
projected to hours. These tests say "does not lose strength", and nothing finer.

## E10: lone stones generated in bulk

Lone stones used to go through the per-stack path like everything else. Generating them a
direction and a rank at a time halves raw generation on the stack-heavy positions, from about
100 ns to about 50 ns a position. It also means search sees lone stones' moves first, grouped
by direction, rather than in square order, so bench moved, from 50077923 to 44927798.

Same conditions, 2+0.02, against E9: **PASSED**, 380 games, +23.8 +/- 31.5, pairs [28, 13, 98, 7,
44].

## E11: a failed test, and why nothing was lost

Taking the side to move out of the hash, and out of the board altogether, saves about seven
instructions a move. As first written it changed the table's keys, so it was tested: **FAILED**,
1374 games, -17.2 +/- 17.7, pairs [167, 31, 329, 23, 137], same conditions as E10.

There is no logic in that change to lose Elo, but that is not a reason to rerun it. Instead the
side key is added back where the table reads the key, with the same value as before, which
makes the keys identical. Repetition never compares different sides, so bench went back to
exactly 44927798. The speed stayed, and with no change in behaviour there is nothing left to
test. The failed variant is gone.

## E12: all of it together

The final build against the skeleton it started from, same conditions as E10: **PASSED**, 250
games, +43.3 +/- 40.0, pairs [18, 6, 60, 9, 32].

The real racetrack against Tiltak at 5+0.05, as in E6, 40 games: **+1 -39**, exactly the score
of E6, with no illegal moves, crashes or time losses, and nothing about any in its debug log. Move
generation does not make up for the evaluation, and it was never going to.

Search runs at about 4.6 M/s, up from 3.7. That is modest because the evaluation and the
road-threat floods dominate a node, not move generation.

## E13: the newer engines

`Ciekce/syntaks` 905022f and `87flowers/pentakle` c30915d, built 2026-11-01 as black boxes with
`-C target-cpu=native`, source deleted unread. Rust 1.99.1, and nightly for pentakle.

`make speed`, same run as E8. Bulk Mnps:

| Position | Depth | Yapper | syntaks | pentakle | Tiltak | Lead over the fastest |
|---|---|---|---|---|---|---|
| Start | 5 | **10038.8** | 798.2 | 727.8 | 233.0 | 12.6x |
| Midgame | 4 | **3442.1** | 346.7 | 314.8 | 68.4 | 9.9x |
| Late | 4 | **5598.9** | 493.0 | 404.8 | 107.6 | 11.4x |
| Endgame | 4 | **5132.4** | 447.1 | 359.3 | 91.3 | 11.5x |

Both are single-threaded, with 1.69 CPU seconds in 1.72 of wall clock for syntaks and 1.73 in 1.79
for pentakle, and the rates they report match an outside clock to within 1%.

Neither has a separate full count, and whether their one perft makes its leaves had to be found
out, because it decides which column they belong in. A count that stops at the last ply speeds
up as that ply gets busier, and making every leaf does not. So, on a position built so that White
has far more moves than Black, in Mnps:

| Last ply | Moves there | Yapper full | Yapper bulk | syntaks | pentakle |
|---|---|---|---|---|---|
| White, depth 3 | 225 | 119.2 | 4352.4 | 395.0 | 382.5 |
| Black, depth 4 | 43 | 143.3 | 2225.7 | 313.2 | 303.0 |
| White, depth 5 | 217 | 90.4 | 4298.2 | 492.1 | 462.5 |

Making leaves slows down on White's plies, which are expensive spreads. Both rivals speed up, as
a count does, so they are read as bulk. That is an inference from timing, and nothing confirms
it directly. The position:
`21,21,21,21,21,2/21,x,21,21,2,21/1,21,21,2,21,1/1,21,2,21,21,1/21,2,21,21,x,21/2,21,1,21,1,21 1 40`

Their counts need care. syntaks keeps going past a finished game, as Topaz does. pentakle agrees
with Yapper on all four race positions, but on the position above it says 1,302,224 at depth 3
where takref and Yapper both say 1,293,989. The cause is unknown, and looking for it would mean
reading its source.

This is about speed alone: no match has been played against either, so nothing here ranks them
or says which is strongest.

## E14: how the placeholder lost

The 39 losses of E12 replayed through `tools/gamestats.py`, from the game records alone:

| Measure | Yapper | Tiltak |
|---|---|---|
| First capstone, median ply | 29 | 9 |
| Stones in reserve at ply 80 (25 games got there) | 13.4 | 3.3 |
| Spreads a game | 22.6 | 14.2 |
| Under own tops at ply 80, own / enemy stones | 1.3 / 11.8 | 6.2 / 6.0 |

24 were lost on flats, by a median of 2 with komi, and 15 by road, 12 of those on a spread that
the threat term and `quiesce` cannot see. Yapper read above +3 at some point in 16 of the lost
games, and its score moved a median 0.69 flats from one of its moves to the next. Tiltak's own
score passed 0.7 for good by a median of ply 17. That is its opinion on a scale not confirmed
here, but it says the games were decided long before the endgame.

Scores in PTN comments read from white's side. A first version of this analysis took them as
the mover's own, and had Yapper ahead in lost games it knew it was losing. Worth checking in any
tool that reads them.

## E15: a fitted evaluation

The evaluation was split into terms and weights first, with no change in behaviour: bench stayed
exactly 44927798. Three deliberate bugs confirmed the new selftest gates fail when they should.

A hand-set capstone value, tested alone at 2+0.02 against that build, reached **+21.5 +/- 25.2**
over 648 games with an LLR of +0.58. It was stopped there, inconclusive, because datagen cannot
share the machine with a match and a fit was about to replace the value anyway. It makes no claim.

Then the 40 terms of `eval.h`, fitted to 60,000 games of self-play at 5000 nodes a move: 4.7M
positions kept, 33.1 games/s on 15 jobs, 92 seconds to fit. Held-out loss fell from 0.620 to
0.560.

At 2+0.02 against the original evaluation: **PASSED**, 418 games, +371 -44 =3, **+365.2 +/- 52.1**,
pairs [1, 0, 42, 3, 163]. Bench is 8932865 at 4.77M nps, a fifth of the nodes at the same depth.
That is the search pruning far harder, since a side to move now reads about a flat better than
its opponent. It has not been checked for what it costs.

The real racetrack against Tiltak at 5+0.05, 100 games: **+32 -66 =2, -123 Elo [-197, -47]**, from
+1 -39 in E6 and E12, with no illegal moves or time losses. It now loses on flats, 58 of the 66,
trailing by about 3 flats through the middlegame, and plays 6.0 walls a game to Tiltak's 1.3.

The scale matters less than expected. Fitted at 620, the best fit for the hand-set weights, a
flat came out near 228. Refitting at 310 put it back near 100 and bench barely moved, from 7881622
to 8932865, so the size of the side-to-move term is the likelier cause of the drop in nodes. The
scale stays at 310.

## E16: road distance, a failed test

Fewest stones to finish a road for each side, out to three, split by who moves next. It cost 20%
of the search's speed, from 4.85 to 3.9 Mnps, and held-out loss improved by only 0.0006.

Against E15 at 2+0.02: **FAILED**, 698 games, +206 -340 =152, **-67.5 +/- 20.2**, pairs [63, 81, 154,
29, 22]. Dropped, and bench went back to exactly 8932865. This was expected to be the largest
gain of the plan, and it is the clearest loss.

## E17: generations of data

Each round plays 60,000 games with the best engine so far, at 5000 nodes a move and 15 jobs, then
fits again. All at scale 310, and SPRTs at 2+0.02 with [0, 5] against the previous best. Tiltak
is the real racetrack at 5+0.05, as in E6.

| Fit on | Games ended by road | Against the last best | Against Tiltak |
|---|---|---|---|
| Gen 1 (E15) | 61% | **PASSED** +365.2 +/- 52.1 | +32 -66 =2, -123 [-197, -47] |
| Gen 2 alone | 3% | not run | +21 -174 =5 |
| Gens 1-2 | | **PASSED** +171.0 +/- 33.3 | +26 -67 =7 |
| Gens 1-3 | 52% | **PASSED** +397.5 +/- 55.8 | +69 -114 =17, -79 [-128, -30] |
| Gens 1-4 | 39% | **PASSED** +89.7 +/- 23.2 | +73 -105 =22, -56 [-103, -8] |
| Gens 1-5 | 37% | INCONCLUSIVE +32.4 +/- 14.4 | +79 -101 =20, -38 [-85, +9] |

The last SPRT hit the 2000-game cap at an LLR of +2.75 against a bound of +2.94, so the cap ended
it rather than the test. Gen 5 was kept: nothing says it is worse, and it is the best result
against Tiltak. The loop stopped there because it has converged. Gens 4 and 5 ended almost
identically, White scoring 49.7% and 49.5%, and the last fit moved held-out loss by 0.0004. More of
the same data will not move these terms, so any further gain needs new terms or the search.

The road share is of the games that generation played, which is what the next fit reads. Gen 2
shows the danger: the gen 1 engine won by racing stones down, so against itself it barely built a
road, and a fit on those games alone forgot them. Mixing in gen 1 kept the correction it brought
to walls, 6.0 a game down to 2.2, and gen 3 then came out balanced by itself.

Self-play overstates all of this: gens 1-2 read +171 against gen 1 and level with it against
Tiltak. Gen 3's top flats and walls are now level with Tiltak's at every ply checked, and flat
losses are down to a median of one flat. It still differs in two ways: at ply 80 it has 7.1 stones
in reserve to Tiltak's 4.1, and holds 11.2 enemy stones under its tops to Tiltak's 6.8. What
remains is mostly roads: 50 of the 114 losses, 48 of them on a spread.

## E18: the evaluation base, all of it together

The final build, gens 1-5, against the evaluation it started from: **PASSED**, 414 games at 10+0.1
on 6x6, **+414 -0**. Sizes share weights fitted on 6x6 alone, and held up at 2+0.02: **+100 -0** on
5x5 with no komi, and **+60 -0** on 8x8 with 2 komi. No game in any of the three ended on a forfeit.
A perfect score has no Elo, so the +2400 the runner prints is its cap and means nothing.

Against Tiltak the same day, at 5+0.05 through the real racetrack:

| Build | Score | Elo |
|---|---|---|
| Placeholder, E12 | +1 -39 | about -636 |
| Final, 200 games | +79 -101 =20 | **-38 [-85, +9]** |

This is the first result whose interval includes level, and Tiltak is still ahead on the point
estimate. 40 of the 101 losses were by road, 37 of those on a spread, and the search has not been
touched for this evaluation.

300,000 games made 26.2M positions in 105 MB. `make check` passes, and bench is 10797140 from all
three builds tried. The cost of the harder pruning noted in E15 is still unmeasured, and the two
`THREAT` weights are still hand-set, since no position a fit reads has them.

## E19: what the search was doing

An instrumented copy, 120 self-play positions from gen 5 at 300,000 nodes each, before any change:

| Measure | |
|---|---|
| Leaves standing pat with a road by spread on the board for the side to move | **18.9%** |
| The same for the other side | 12.8% |
| Interior nodes cut by reverse futility | 60% |
| Null move tried, and cutting when tried | 1.25%, 16% |
| Beta cutoffs on the first move, and on a killer | 86%, 71% |
| Reductions needing a search again | 0.33% |
| Aspiration fails, each way | 19% |

Doubling the nodes, 200,000 against 100,000 a move, 400 games: **+205.0 +/- 35.0**, and **+218.6 +/-
38.8** on the build of E20.

Reverse futility looked like the fault, since the side to move reads 1.4 flats better. It is not.
With it and null move taken out, a node at the current margin of 90 a ply really fails beta about
1% of the time at depths 1 to 5 and 2% at 6, so the drop in bench noted in E15 is sound on this
measure.

## E20: roads by spread at the leaf

`movegen_road_spread()` answers whether a spread finishes a road without generating or playing
anything but the few lines that could. A road's first new square has to touch the group at one
edge and its last the group at the other, and the spread's squares are one line, so a line that
does not touch both cannot do it. Selftest holds it to a brute force count at every position.

Against E18 at 2+0.02: **PASSED**, 870 games, +488 -294 =88, **+78.8 +/- 22.0**, pairs [47, 27, 179,
49, 133]. That was with it playing out each pattern, at 4.03 Mnps against 4.80, and reading the top
stones off the stack's bits instead then made 4.29 Mnps with bench unchanged at 9409521.

The real racetrack against Tiltak at 5+0.05, 200 games: **+92 -85 =23, +12 [-34, +58]**, the first
result ahead of it, from -38. Road losses fell from 40 to 14 and those by spread from 37 to 12. What
is left is flats, 71 of the 85 losses by a median of one flat. Those are not lost late: Tiltak's own
score is at its final level 40 plies from the end, while Yapper's reads about -0.5 and only falls
past -1 in the last 16.

## E21: late move pruning, a failed direction

With it taken out, how often a move still cuts at a non-PV node at depth 3:

| Move | 1 | 2-3 | 4-7 | 8-15 | 16-31 | 32-63 | 64+ |
|---|---|---|---|---|---|---|---|
| Share cutting | 56% | 2.6% | 0.7% | 0.2% | 0.06% | 0.03% | 0.02% |

Moves past the 32nd were two thirds of that depth's work, so a much tighter limit looked free. At
2+0.02 against E20:

| Limit | Bench | Result |
|---|---|---|
| `4 + 4d^2` to depth 6, in place of `12 + 8d^2` to depth 4 | 4587776 | INCONCLUSIVE, 2000 games, **+2.1 +/- 13.8** |
| The same from depth 2, keeping any move that makes a threat | 5589263 | **FAILED**, 1358 games, **-42.9 +/- 17.1** |

Half the nodes for nothing. Past the 8th move, moves that make a threat are 3.7% of the moves and
34% of the cutoffs, and walls 12.6% and 0.9%, which is what suggested keeping the first. It did not
save it, and asking after every late move took the speed down to 2.96 Mnps. Both dropped.

## E22: a longer clock

Yapper spends 5.46 of about 7.25 seconds a game at 5+0.05, and Tiltak 6.67, with 1.65 times as long
on its first ten moves. Budgeting on 20 moves left instead of 30 at 2+0.02 against E20: INCONCLUSIVE,
2000 games, **+10.8 +/- 13.7**, LLR +0.85. Not kept. It moved time from the end of the game to the
start as well as adding some, and E25, which went the other way, passed.

## E23: three that did nothing

Treating a road by spread like a road by placement at interior nodes, so that nothing is pruned or
reduced under one, reached **-25.9 +/- 14.0** over 2000 games at the cap, with an LLR of -2.79
against a bound of -2.94. Counted as a failure. It cost 9% of the speed and made those nodes full
width, which is more than it gave back.

Refitting without the positions where a spread wins on the spot changed nothing, not one weight.
Those positions were never in the fit: the search finds the win at the root, so their score is
forced, and the fit already leaves those out.

Storing leaf stand pats and reverse futility exits in the table left the node count exactly the
same and took 3% longer, so the probes cost whatever they saved.

## E24: where a node's time goes

Cycle counts by part of a node, on the 120 positions of E19 at depth 8. These are real middlegames
with tall stacks, and bench is not: it put the road check at 21% of the time, where these put it at
38%. Its 570 cycles a call at an interior node also carry the stall of the table probe before it,
since the counter does not wait for memory. Times here are the search alone.

| Change | Nodes | Seconds |
|---|---|---|
| E20 | 16481834 | 5.03 |
| History of what answered what | 15890198 | 4.80 |
| Table move and killers tried before a list exists, and a prefetch of the child's table bucket | 16116606 | 4.78 |
| Looking for a road by spread only once pruning has passed the node by | 15505248 | 3.68 |
| Lone stones counted without a flood | 15505248 | 3.56 |

Everything down to the deferred road check, at 2+0.02 against E20: **PASSED**, 802 games, +456 -259
=87, **+87.1 +/- 23.1**, pairs [41, 25, 159, 48, 128]. Deferring the check is the row that mattered,
and it is sound: a position already failing high can only be confirmed by finding a win. Lone stones
left bench unchanged, so they are a pure speedup. A filter on how few hops a pattern can have moved
nothing and was dropped.

That 27% cut in time reads as about +99 at the rate of E19, which is close to the +87 measured.

## E25: the rest of the pass, and where it leaves us

At 2+0.02 against the last best:

| Change | Result |
|---|---|
| A node answering a road skips the placements that cannot stop it, as `quiesce` did | **PASSED** a non-regression test at [-20, 5], 836 games, +6.2 +/- 20.6, with 6.8% fewer nodes and 2.5% less time |
| A win on flats by the last stone or square, seen at a leaf | INCONCLUSIVE, 2000 games, +1.9 +/- 13.6. Dropped |
| The clock shared out over the moves left, from the shorter reserve | **PASSED**, 1498 games, +750 -571 =177, **+41.7 +/- 15.9**, pairs [90, 77, 326, 76, 180] |
| A shell sort of a list past its fourth pick | 7.4% more nodes, because ties lost the generator's order. Dropped |
| `pick_next()` in two passes, the first of them vectorised | Bench unchanged, 6.3% faster |
| Reductions a quarter stronger, `/ 2.0` for `/ 2.5` | INCONCLUSIVE, 2000 games, +930 -775 =295, **+27.0 +/- 13.9**, LLR +2.42, bench 5392249. Not kept |

The last one stopped at the cap with its interval above zero, and work stopped before it could play
Tiltak. It is left out so that every result below describes the code as it stands. It is the first
thing to try next.

The real racetrack against Tiltak at 5+0.05:

| Build | Score | Elo |
|---|---|---|
| E18 | +79 -101 =20 | -38 [-85, +9] |
| E20 | +92 -85 =23 | +12 [-34, +58] |
| E24 and the answer filter | +111 -75 =14 | +63 [+14, +111] |
| Final, 200 games | +132 -46 =22 | +159 [+107, +210] |
| Final, 800 games | **+487 -228 =85** | **+116 [+92, +140]** |

The 800 games are the number: the 200 ran high. That is about +154 on E18, against an aim of +200.

The final build against E18's, with no illegal moves or forfeits:

| Conditions | Result |
|---|---|
| 6x6, 10+0.1 | **PASSED**, 424 games, +336 -48 =40, **+287.6 +/- 39.4**, pairs [2, 2, 43, 36, 129] |
| 5x5, 2+0.02, no komi | 200 games, +129 -55 =16, +135.0 +/- 38.7 |
| 8x8, 2+0.02, 2 komi | 120 games, +109 -10 =1, +407.3 +/- 114.3 |

`make check` and `make datacheck` pass, with takref replaying 100 of 100 games. Bench is 9465377
from all three builds at about 6.3 Mnps. Five deliberate bugs in the road check each failed selftest
with hundreds of failures or more. `make perftdiff` passed, 101,986 positions with 0 differences in
44 minutes. The board and generator only gained the road check, and `board_road_placements()` moved
onto it.

What is left of the 228 losses is flats: 196 of them, and 32 by road, 28 of those on a spread. In
every one of the 196 Tiltak ran out of stones first, while Yapper held a median of 3, and in 138 of
Yapper's 143 flat wins it was Yapper that ran out first. Whoever gets there chooses when the game
ends. In the 200 games, flats on the board are level through ply 60 and Yapper leads slightly at ply
80, but with 6.2 stones in hand to Tiltak's 4.7 and 10.3 enemy stones under its tops to 7.3. Whether
that is the evaluation or the search has not been settled.

One game of the 5242 played on this clock was lost on time, in the reductions test at 2+0.02, by a
side already reading -18 at move 48. It is the only one this work has seen. The clock now runs lower
late in a game by design, so this is a real if small risk, and it has not been looked into further.
Yapper spends 5.93 seconds a game at 5+0.05 to Tiltak's 6.52, so some of the clock still goes unused.

## E26: the first match against syntaks

The build of E25 through the real racetrack at 5+0.05, as for Tiltak, 100 games: **+1 -99, -798
[-1266, -453]**, with no time losses or illegal moves. syntaks takes one thread and 64 MB by default,
so the conditions match, and it spent 5.76 seconds a game to Yapper's 5.52.

51 games were lost by road, 50 of those on a spread, and 48 on flats. It reports depth 14 to Yapper's
10 in the opening and 12 to 10 in the middlegame, though two engines need not count depth alike. It
reads itself 3 flats ahead by a median of ply 35, on its own scale. One sampled game has the two
disagreeing by about 2 flats on the same position near ply 30, so this looks like judgement as well
as depth, and neither has been measured apart. Beating Tiltak by 116 does not make Yapper close to
the top.

## E27: generation 6, and a refit on it

The first data from an engine that sees a road by spread at the leaf: 100,000 games from the build
of E25, frozen as its own binary, at 5000 nodes a move on 15 jobs. 9.05M positions, 4.18 bytes
each, 49.6 games/s, and takref replayed 500 games with no failures. Only 24.8% ended by road, from
37% in gen 5: two sides that see spreads build fewer roads that land.

So the fit used gens 1 to 6 together, at scale 310, and held-out loss went from 0.501065 to
0.500399. Bench is 9125938.

| Test | Result |
|---|---|
| Against E25 at 2+0.02 | **PASSED**, 1236 games, +630 -443 =163, **+53.0 +/- 18.1**, pairs [73, 66, 242, 75, 162] |
| Against Tiltak at 5+0.05, 400 games | +255 -96 =49, **+146 [+110, +181]** |

Road losses to Tiltak were 9 of 96, so mixing in the older generations kept roads in. This is the
baseline the first network is gated against.

## E28: the first network against E27

v0 from the `nnue` branch: E27's search, with a net for 6x6 trained on gens 1 to 6. Bench 11032593.
Against E27 on 6x6 with 2 komi:

| Conditions | Result |
|---|---|
| 100,000 nodes a move each | **PASSED**, 1270 games, +693 -499 =78, **+53.5 +/- 18.1**, pairs [90, 27, 294, 47, 177] |
| 2+0.02 | INCONCLUSIVE, 2000 games, +912 -945 =143, **-5.7 +/- 14.6**, LLR -0.74, pairs [217, 77, 438, 58, 210] |

It judges better and plays level, because it is slower. Timed at the search's two call sites on the
120 positions of E19 at depth 8, two alternating runs agreeing within 2%:

| | E27 | v0 |
|---|---|---|
| Cycles per evaluation | 314 | 530 |
| Mnps | 4.37 | 3.55 |
| Nodes to depth 8 | 15.72M | 18.90M |
| Seconds to depth 8 | 3.60 | 5.30 |

Bench put it at 13% slower, and these put it at 19% in nodes per second, plus a fifth more nodes to
reach the same depth. At the rate of E19, the 19% alone is worth about -65, which is about what the
net's judgement gains.

Most of that was a bug, found on the branch: the root's accumulator was cleared every iteration and
never built again, so 45% of evaluations rebuilt from scratch. Fixed, with bench unchanged, it costs
289 cycles an evaluation on the same positions and runs at the same nodes per second as E27. Against
E27 again at 2+0.02: INCONCLUSIVE at the cap, 2000 games, +1003 -843 =154, **+27.9 +/- 14.3**, LLR
+2.38, pairs [165, 66, 454, 74, 241]. Its interval is above zero, but it did not pass.

## E29: generation 7, a million games from the network

1,000,000 games from v0 with E32's fix, at 5000 nodes a move on 15 jobs, seed 7000: 86.7M
positions, 4.18 bytes each, 362.7 MB, in 5.75 hours. 48.3 games/s against gen 6's 49.6, so a
network teacher costs next to nothing at this depth. takref replayed 5000 games with no failures.

| | Gen 6 | Gen 7 |
|---|---|---|
| Games | 100,000 | 1,000,000 |
| Ended by road | 24.8% | **16.7%**, white 10.0%, black 6.7% |
| Ended by flats | | 75.7%, white 35.2%, black 40.5% |
| Draws | | 7.6% |
| White scored | | 49.0% |
| Median plies | | 88, longest 181 |

Roads fell again, as from gen 5 to gen 6. Gen 7 is 77% of the positions in gens 1 to 7, so a fit
on all of them sees fewer roads land than v0's did.

## E30: what a network would cost, measured before building one

An instrumented copy of the E25 search on 120 gen 5 positions at 100,000 nodes each, run on one
thread at low priority beside a match, so read the times to about 30%. `evaluate()` was called on
75% of nodes, at 98 ns a call and 23% of the search's time, at 320 ns a node.

A table hit skips the evaluation, so only 57% of evaluations had an evaluated parent, and the rest
reached 2 to 8 plies back. Rows an accumulator would touch per evaluation, carried from the nearest
evaluated ancestor:

| Inputs | Rows an evaluation | Rows in a full build |
|---|---|---|
| Top stone only, by square | 4.68 | 23.4 |
| **One token per stack, top 3 or top 6 stones** | **5.27** | 23.4 |
| Each of the top 6 stones by depth | 8.86 | 34.0 |
| 12 lines of 6 squares, 4 states | 8.87 | 11.8 |
| 25 2x2 patches | 14.81 | 24.1 |
| 20 two-rank bands, a colour each | 16.45 | 19.5 |

A whole stack as one token costs a tenth more than its top stone alone, and less than encoding
stones by depth, which renumbers a stack whenever a stone lands on it. Patterns over lines change
so often across a carry that they gain little from being kept up, and are better read afresh.

Over the 26.2M positions on disk, 76% of occupied squares are lone stones, 92.4% are 3 high or
less and 98.6% 6 or less. Of the 20,736 rows of square and token on 6x6, 17,706 were seen, and 538
of them serve 90% of reads. A capstone moves on 9.5% of its owner's moves. A canonical rotation by
the fullest quadrant would change on 18.9% of plies, which is why the symmetries are in the weights
instead.

The cost of an evaluation in plain loops, rows drawn from those frequencies at random, 5 rows each:

| Hidden units | Accumulators | ns, update and squared activation |
|---|---|---|
| 128 | 1 | 35 |
| 256 | 1 | 77 |
| 256 | 2 | 140 |
| 512 | 2 | 309 |
| 1024 | 2 | 570 |

At about 205 Elo a doubling of nodes, E19, a network costing 300 ns would start about 110 Elo down
on speed alone, which is why the first one has 256 units and one accumulator.

## E31: the network's machinery, with nothing trained

`src/nn.c`, the search's frames, `yapper nntrain` and `make release`, as ARCHITECTURE.md describes.

With no `netN.h`, bench is exactly 9465377, as before, so the search is unchanged. Selftest passes
585,968,615 checks, including random networks on every size. One deliberate bug per network check
confirmed each fails: an orientation left untied failed the transforms, a carry that forgot to take
black tokens away failed the carried accumulator and its score, and colours not folded under a
black top failed the colour swap.

The release build is 291,479 bytes against 450,689 and benches 9465377 too.

A smoke test, not a candidate: gens 3-5 at one position in four, 2.8M positions, 3 epochs on 3
threads beside datagen, in 100 seconds. Held out against results it reached 0.5083 to the
hand-written evaluation's 0.5034, which was fitted on these same games.

Fitted on floating point weights, the engine read 12.6 hundredths from its fit on average and 67
at worst, which is the rounding of 16-bit weights adding up over 256 squared units. Fitted on the
rounded weights themselves it reads 0.49 on average and 1 at worst, and the held-out loss did not
move. Built with that network, bench is 9956630 from clang native, gcc and a build with no CPU
assumptions alike.

clang sized the output loop by its 32-bit sum, so it ran 128-bit vectors where gcc ran 256: 32
multiply-adds where 16 do. A clang-only pragma takes it to 16, and gcc never sees it. The speed
against the hand-written evaluation could not be measured: datagen had 15 cores, and bench swung
from 2.2 to 3.6 Mnps between runs of the same binary.

## E32: the first network, v0

Fitted on gens 1-6 together, since gen 6 alone ended only 24.8% of its games by road: 25.9M
positions, 1.73M held out by game, lambda 0.5, 15 epochs on 15 threads, in 6 minutes. Held out
against results it reached 0.4950 to hce6's 0.5004, though hce6 was fitted on these games. The
engine reads 0.48 hundredths from its fit on average and 1 at worst. Built on hce6's weights for
every other size, so that only the 6x6 evaluation differs; bench 11032593.

Against hce6, E28 on master: at 100,000 nodes a move **PASSED**, 1270 games, **+53.5 +/- 18.1**. At
2+0.02 **INCONCLUSIVE** at the cap, 2000 games, **-5.7 +/- 14.6**. Better judgement, paid back in
speed: on 120 gen 5 middlegames to depth 8 it cost 530 cycles an evaluation to hce6's 314, ran 19%
fewer nodes a second, and searched 20% more nodes to the same depth.

Most of that cost was a mistake. Each iteration cleared the root's frame, and the root is a table
hit from the second iteration on, so it was never built again. A chain with no evaluated node
above it then went back to the root, found nothing and built from scratch: 45% of evaluations,
where E30 had counted 0.001%. E30's model never cleared its root, which is why it missed this.
Building the root's frame once a search, with each make clearing its child's frame instead, took
an evaluation from 470 cycles to 289 and the search from 3.73 to 4.37 Mnps on the same positions,
nodes unchanged at 18,902,916 and bench unchanged at 11032593.

Applying all of a carry's rows in one pass over the accumulator, rather than a pass a row, was
slower: 346 cycles with slices of 128, 372 with 64, against 289. Dropped.

With the fix, against hce6 at 2+0.02: **INCONCLUSIVE** at the cap, 2000 games, +1003 -843 =154,
**+27.9 +/- 14.3**, LLR +2.38 against a bound of +2.94, pairs [165, 66, 454, 74, 241]. The interval
is above zero, as gen 5's was in E17 when it was kept. v0 is the teacher for gen 7.

## E33: v1, the same network fitted with gen 7

v0's settings unchanged, on gens 1 to 7: 91.1M positions, 6.07M held out by game, lambda 0.5, 15
epochs, in 22 minutes. Held out against results, v1 reached 0.4654 to the hand-written
evaluation's 0.4782; the held-out games now include gen 7, so these do not compare with E32's. The
engine reads 0.49 hundredths from its fit on average and 1 at worst. Only `src/net6.h` differs
from 2d3659a. Bench 10745633, and `make release` the same.

Against v0 as committed in 2d3659a, on 6x6 with 2 komi:

| Conditions | Result |
|---|---|
| 100,000 nodes a move each | **PASSED**, 424 games, +362 -44 =18, **+338.0 +/- 47.4**, pairs [2, 1, 39, 17, 153] |
| 2+0.02 | **PASSED**, 424 games, +364 -37 =23, **+355.5 +/- 48.5**, pairs [2, 0, 34, 21, 155] |
| Tiltak at 5+0.05, 800 games | +724 -49 =27, **+428 [+384, +471]**, against hce6's +146 in E27 |
| syntaks at 5+0.05, 100 games | +1 -99, as in E26 |

No game in either SPRT was lost on time. The only change is more data, from a better teacher, and
it is the largest gain of any experiment here. Tiltak, which shares nothing with the self-play,
moved by about as much.

Gen 7's fewer roads did not cost roads. v1 won 583 games against Tiltak by road and lost 1 that
way, where hce6 lost 9 of its 96. Of the 49 losses, 48 were on flats, and in 34 of the 49 v1 had
been above +1 in the last third of the game. Against syntaks, 30 losses were by road, 28 of them by
spread, and 69 on flats, and v1 was above +1 late in 9 of 99.

These first read 36 and 12. racetrack drops mate scores, so a search that proved the result left
the score of an iteration before the proof: every v1 score recorded in 0.00s at depth 5 or less
fell within 7 plies of the end. `tools/gamestats.py` now skips scores below depth 3 or in no
measurable time.

On E19's 120 positions to depth 8, three runs each, alternating:

| | v0 | v1 |
|---|---|---|
| Cycles per evaluation | 294 | 290 |
| Nodes to depth 8 | 18.90M | 16.07M |
| Seconds to depth 8 | 4.39 | 3.60 |

One v1 run of four read 4.27 seconds with the same nodes; the others agreed within 0.3%. The
evaluation costs what v0's did, but the tree to the same depth is 15% smaller, close to hce6's
15.72M in E28. The larger tree in E28 belonged to v0's judgement, not to having a network.

## E34: generation 8, and v2

1,000,007 games from v1 at 5000 nodes a move on 15 jobs. Seeds 8000-8014 were stopped at 636,257
games when the plan changed, then 363,750 more came from seeds 8015-8029, so no game repeats.
88.7M positions, 4.18 bytes each, and takref replayed 5,001 games with no failures. 48.7 games/s,
and 45.1 for the second part, which shared the machine with a stray fit; datagen counts nodes, so
the games are the same either way.

| | Gen 7 | Gen 8 |
|---|---|---|
| Ended by road | 16.7% | 16.8%, white 10.7%, black 6.1% |
| Ended by flats | 75.7% | 73.8%, white 33.1%, black 40.7% |
| Draws | 7.6% | 9.3% |
| White scored | 49.0% | 48.5% |
| Median plies | 88 | 91 |

v2 is v1's network fitted on gens 1 to 8: 157.7M positions, 10.5M held out by game, lambda 0.5,
15 epochs. Held out against results it reached 0.4658 to the hand-written evaluation's 0.4840; the
held-out games now include gen 8, so these do not compare with E33's. The engine reads 0.50
hundredths from its fit on average and 1 at worst. Bench 11191478.

| Conditions | Result |
|---|---|
| Against v1, 100,000 nodes a move | **PASSED**, 662 games, +383 -192 =87, **+103.2 +/- 24.9**, pairs [25, 23, 126, 50, 107] |
| Against v1, 2+0.02 | **PASSED**, 576 games, +355 -139 =82, **+137.0 +/- 28.4**, pairs [19, 20, 83, 58, 108] |
| syntaks at 5+0.05, 400 games | +9 -381 =10, **-576 [-665, -481]** |

The first match against syntaks long enough to read: E26 and E33 lost 99 of 100, which says only
that the gap is wider than about 450. The aim for the day was -300 by 18:00, and it was missed.
Of the 381 losses, 110 were by road, 106 of them by spread, and 271 on flats by a median of 2
flats with komi. v2 was above +1 late in 61 of them.

On one position at 2 seconds on one thread, syntaks searched 824k nodes a second and reached depth
18 at 1.65M nodes, where v1 searched 3.0M a second and reached depth 13 at 3.6M. The gap is in how
selective the search is, not in speed.

## E35: each side's stones left, as an input to the network, a failed test

v1 lost 48 of its 49 games against Tiltak on flats, E33. At its last score above +1 searched to
depth 3 or more, it was usually behind on the board, in 21 of 33 by 2 to 14 half flats with komi.
Tiltak usually had fewer stones left, v1 had 5 to 11 of its own stones buried under its tops
against Tiltak's 1 to 3, and all 47 games that ended with empty squares ended with Tiltak placing
its last stone. v1 counted buried stones as flats to come when the other side could end the game
first. Its hidden layer never saw the reserves: they reached the output only through the bucket,
which takes the smaller reserve and so cannot say who is short, and through one linear term.

v3, 595c209 on the `nnue` branch, gives the hidden layer each side's stones left, 0 to 14 exactly
and 15 or more as one, the way shogi networks see pieces in hand. v1 with its hand weights at zero
benches 10745633, unchanged. Selftest passes 586,084,324 checks, and two planted bugs, a carry that
skipped the hands and black's hand added rather than subtracted, failed it 137k and 102k times.

Fitted beside v2 on the same data and settings: 0.4654 against results to v2's 0.4658, and 0.4979
against the targets to 0.4984. The engine reads 0.49 hundredths from its fit on average and 1 at
worst. Bench 9877540. Against v2:

| Conditions | Result |
|---|---|
| 100,000 nodes a move | INCONCLUSIVE at the cap, 2000 games, +771 -917 =312, **-25.4 +/- 13.9**, pairs [204, 151, 375, 127, 143] |
| 2+0.02 | **FAILED**, 1766 games, +670 -835 =261, **-32.6 +/- 15.0**, pairs [196, 131, 321, 112, 123] |
| syntaks at 5+0.05, 400 games | +14 -383 =3, -557 [-648, -464], against v2's -576 |

It judged its lost games better, above +1 late in 31 of 383 losses to syntaks against v2's 61 of
381, and played worse. One of its 14 wins against syntaks was syntaks losing on time while v3 read
-19. Not kept: v2 is the network.

## E36: a more selective search for the network

E34 left Yapper reaching depth 13 where syntaks reaches 18 on fewer nodes. On 40 positions from the
v2-syntaks games at 1 second each, Yapper finished depth 12.85 on 2.82M nodes, with each iteration
costing about 2.0 times the last from depth 6 on. syntaks finished 19.5 on 1.22M, at 1.7 times
falling to 1.5. It needed a sixth of the nodes at depth 5, though the two need not count depth
alike. They chose the same move in 16 of 40.

An instrumented copy of v2's search on 60 of those positions at 2M nodes each:

| Depth left | 1 | 2 | 3 | 4 | 5 | 6 | 8 | 10 |
|---|---|---|---|---|---|---|---|---|
| Share of interior nodes | 79% | 12% | 4.9% | 2.1% | 0.8% | 0.4% | 0.07% | 0.01% |
| Cut by reverse futility | 82.8% | 52.1% | 37.2% | 25.0% | 14.0% | 7.2% | | |
| Null move cutting when tried | | | 1.3% | 4.4% | 10.6% | 17.2% | 27.3% | 32.6% |
| Moves searched at an all-node | 25 | 45 | 71 | 76 | 76 | 76 | 76 | 79 |
| Cutoffs on the first move | 77% | 80% | 87% | 91% | 92% | 94% | 95% | 96% |
| Reduced moves searched again | | | 0.35% | 0.21% | 0.24% | 0.16% | 0.13% | 0.15% |

Interior nodes were 80M of the 117M counted, the rest leaf searches. Late moves were nearly always reduced
and almost never needed a second look. Move-count pruning stopped at depth 4 and bound only at depths
1 and 2, so an all-node deeper than that searched about 75 of its moves.

Each change was tested against the last one kept, at 2+0.02 on 6x6 with 2 komi. The first used
[0, 5] with the usual cap of 2000 games. The rest used [0, 10] with a cap of 3000: that settles a
gain of 25 in about half the games, and a smaller one was not worth the time in this session.

| | Change | Bench | Result |
|---|---|---|---|
| ns1 | Reductions `/ 2.0` for `/ 2.5`, E25's last item | 5466538 | INCONCLUSIVE at the cap, 2000 games, +841 -704 =455, **+23.8 +/- 13.0**, pairs [112, 161, 372, 188, 167]. Kept, with E25's +27.0 +/- 13.9 for the same change |
| ns2 | One more ply of reduction at a node expected to cut | 5673872 | INCONCLUSIVE at the cap, 3000 games, +1194 -1094 =712, **+11.6 +/- 10.6**, pairs [183, 267, 545, 277, 228]. Kept |
| ns3 | No reduction for a late move that leaves a road to answer, found once and passed to the child | 5475681 | **FAILED**, 838 games, +296 -360 =182, **-26.6 +/- 20.2**, pairs [73, 76, 159, 64, 47] |
| ns4 | Improving, the evaluation above its own two plies up: reverse futility a ply looser, reductions a ply stronger without it | 2785363 | **FAILED**, 2144 games, +802 -843 =499, **-6.6 +/- 12.2**, pairs [138, 212, 411, 175, 136] |
| ns5 | Move-count pruning to depth 6, after `12 + 6d^2` moves when improving and `6 + 3d^2` when not, for `12 + 8d^2` to depth 4 | 3744360 | **PASSED**, 2592 games, +1047 -935 =610, **+15.0 +/- 11.4**, pairs [157, 224, 461, 258, 196] |
| ns6 | Singular extensions: from depth 6, a table move whose others all fall `2d` below its score is searched a ply deeper, and a node whose others still reach beta is cut | 5871664 | **PASSED**, 2140 games, +850 -747 =543, **+16.7 +/- 12.4**, pairs [114, 197, 396, 198, 165] |

ns1 and ns2 stopped at the cap with their intervals above zero, so the build as a whole was tested
against v2's search, and that settles them too:

| Conditions | Result |
|---|---|
| Against E34's v2, 2+0.02, [0, 10] | **PASSED**, 386 games, +198 -108 =80, **+82.5 +/- 31.3**, pairs [14, 22, 69, 36, 52] |
| syntaks at 5+0.05, 400 games | +6 -389 =5, **-665 [-784, -541]**, against v2's -576 [-665, -481] |

Against syntaks it did not show. The two intervals overlap almost entirely, and at this gap 400 games
hold only a few points, 8 here to v2's 14, so the match cannot tell the builds apart in either
direction. How the games were lost did move:

| | v2, E34 | E36 |
|---|---|---|
| Lost by road, by spread | 110, 106 | **133, 129** |
| Lost on flats, median margin in half flats | 271, 4 | 256, 4 |
| Above +1 late in a lost game | 61 of 381 | 61 of 389 |

The more selective search loses more often to a road by spread, 34% of its losses against 29%.
That is about 1.6 standard errors, so it is a lead and not a finding. Self-play would not see it,
because both sides share the blind spot. A match against syntaks will not settle which build is
better until it is close enough to score: a handicap, such as less time for syntaks, would put the
score where a few hundred games can measure it.

Two of the failures say the same as E21 and E23: in Tak, a search that spares the moves that
threaten a road loses more to the cost than it gains in what it sees. ns3 spared the moves that E21
found to be 3.7% of late moves and a third of their cutoffs, and it lost 27. ns4 halved bench
and lost. A smaller tree is not a stronger one, and how the cut is made matters more than how much
is cut. The improving flag did pay once it only decided how many moves to search.

`make release` benches 5871664 as well. One candidate was first built from stale source, because a
failed `diff` ended the shell chain before the new file was written. Its bench equalled the build
before it, which gave it away before any game was played.

## E37: more varied data, and fitting on the GPU

Measured on what was there before changing anything.

**Repeats are rare.** Of 300,000 gen 8 games, 0.07% of positions after ply 10 repeat an earlier
game's line of moves, and 24% do in the first 10 plies. More random openings would not remove
repeats, since there are almost none. What they can add is structures the network's own play never
builds.

**What a node budget buys.** On E19's 120 middlegames, from an empty table, one search of 3M
nodes, reading off each iteration where a soft budget would have stopped it:

| Soft budget | Depth | Nodes used | Win chance off the 3M search, mean |
|---|---|---|---|
| 2,500 | 4.4 | 4.2k | 5.9% |
| 5,000 | 5.3 | 7.7k | 5.6% |
| 10,000 | 6.2 | 17k | 5.2% |
| 20,000 | 7.1 | 37k | 4.4% |
| 50,000 | 8.1 | 82k | 3.7% |

Four times the budget costs 4.8 times the nodes and takes a fifth off the error of a score. This
cannot say which buys more strength per hour, so Gen-1Big runs both: below.

**The score half of the target is less sure than the results.** On 2.35M gen 8 positions after the
opening, the scale that best turns the search's score into the game's result is 240, not the 310
`nntrain` uses: 0.4450 against 0.4537, and 220 to 240 in every third of the game. So
`sigmoid(score / 310)` pulls the target towards a draw that the results do not. Not changed: the
search's margins are in the same units, so this needs its own fit and SPRT.

**Datagen.** Openings are 4 to 16 random plies, from 4 to 9. The 2000-node search that judged an
opening is gone: the game's first search does it, and its move is played. On one ply in ten a
random move, chosen by kind as in the opening, is searched as well, and played in place of the
search's choice if it comes within 40 hundredths of it. It is stored with no score, so a scored
ply's move is still the search's own, and the format and magic are unchanged.

On 6x6 at 5000 nodes from E36's build, 15 jobs: 48.9 games a second, as gen 8's 48.7. 20% of
openings were thrown away, against 9% with the shorter openings; each costs one search. Of the
random moves searched, 11 to 13.5% came within the margin, one deviation in 100 to 111 searched
plies, for 8% more search. At 1 in 16 it was one in 158. `make datacheck` passes, and takref
replayed 250 games with no failures.

Games a second per job, on 15 jobs: 3x3 21.4, 4x4 9.2, 5x5 4.8, 6x6 3.3, 7x7 2.0, 8x8 1.4. At
20,000 nodes, 6x6 plays 0.69.

**Fitting on the GPU.** `nntrain` on the CPU fitted 1.05M positions a second on 15 threads, and
v2's fit took about 40 minutes. On an RTX 3070, through `src/gpu.c`:

| Version | Positions a second |
|---|---|
| CPU, 15 threads | 1.05M |
| GPU, every gradient added in 64-bit fixed point | 5.8M |
| GPU, a filter's gradients in 32-bit | about 18M |

The 64-bit adds were two thirds of the card's time: without them an epoch took a third as long.
A filter's gradient moves by at most 4 in a batch, so 2^28 in 32 bits cannot overflow, and the
fit did not move: 10 epochs on 5.65M positions ended at 0.490104 against 0.490128, and 0.478982
against 0.479399 held out against results. Laying out a batch was then the limit, because threads
were started for every batch of 16,384. Laying out 16 batches at a time fixed that.

Against the CPU on the same 5.65M positions, 2 epochs: held out 0.516669 against 0.516719, and
against results 0.494333 against 0.494421. The engine reads 0.49 hundredths from either fit on
average and 1 at worst. Two GPU fits gave the same bytes, as did 4 threads and 15, and `--cpu`
gives exactly the network the trainer gave before. Bench is 5871664 from clang native, clang
generic, gcc `popcnt` and `make release`.

v2's own fit again, gens 1-8 with its settings, took 4 minutes 4 seconds on the GPU against about
40 on the CPU. A minute of that was reading 157.7M positions, and an epoch was 13 seconds with the
10.5M held-out positions scored on the CPU. It reached 0.4979 against the targets and 0.4652
against results, to v2's 0.4984 and 0.4658, and the engine reads 0.50 hundredths from it on
average and 1 at worst. The held-out loss moved by up to 0.003 from one epoch to the next, even in
the last few, so which network a fit ends on is partly luck.

**Gen-1Big**, from 23:25 on 2026-11-02, from E36's search with v2 frozen as
`external/baselines/gen1big.exe`, into `external/data/gen1big/`. Gen 1 for the other sizes on 15
jobs at 5000 nodes, one after another: 200,000 games each of 3x3, 4x4 and 5x5, then 150,000 each of
7x7 and 8x8. Then 6x6, generation 9 in its headers: 600,000 games at 5000 nodes on 10 jobs and
64,000 at 20,000 on 5, side by side, so that five jobs of each are equal time.

## E38: a network for every size, and the hand-written evaluation retired

**Gen-1Big** ran from 23:25 to 08:58, as planned in E37, and `datacheck` replayed 8,634 of its
games through takref with no failures.

| Size | Games | Games a second | Median plies | Roads | Flats | Draws | A deviation in |
|---|---|---|---|---|---|---|---|
| 3x3 | 200,000 | 105.8 | 22 | 43.3% | 42.0% | 14.7% | 344 plies |
| 4x4 | 200,000 | 148.2 | 41 | 17.0% | 67.7% | 15.3% | 120 |
| 5x5 | 200,000 | 76.7 | 62 | 24.1% | 66.9% | 9.0% | 98 |
| 6x6, 5k on 10 jobs | 600,000 | 32.6 | 92 | 12.8% | 76.1% | 11.1% | 89 |
| 6x6, 20k on 5 jobs | 64,000 | 3.6 | 93 | 10.1% | 76.5% | 13.3% | 93 |
| 7x7 | 150,000 | 34.5 | 126 | 29.6% | 64.8% | 5.6% | 56 |
| 8x8 | 150,000 | 25.8 | 158 | 31.1% | 63.2% | 5.7% | 43 |

Every size but 6x6 was played by the hand-written evaluation, which was fitted on 6x6 alone. A
flatter evaluation finds more random moves within 40 hundredths of the best, which is why 7x7 and
8x8 deviate most.

**The other sizes' first networks**, v2's network and settings, lambda 0.5, on GPU fits of a
minute or two:

| Size | Positions | Epochs | Held out against results | The hand-written evaluation's |
|---|---|---|---|---|
| 3x3 | 975k | 15 | 0.3962 | 0.5340 |
| 4x4 | 4.06M | 15 | 0.3788 | 0.4657 |
| 5x5 | 7.39M | 15 | 0.4238 | 0.4639 |
| 7x7 | 14.0M | 3 | 0.5396, and 0.5453 on 15 | 0.5549 |
| 8x8 | 18.4M | 3 | 0.5861, and 0.5996 on 15 | 0.6097 |

On 7x7 and 8x8 the held-out loss was lowest after one or two epochs and rose from there while the
fit's kept falling: 150,000 games are too few for 49 or 64 squares of filters. Three epochs, on a
cosine of their own, beat fifteen. The engine reads within 0.51 hundredths of every fit on average
and 1 at worst.

New books, as `mkbook.py` builds them by default, judged by these networks: `4s_4ply.txt`
(median 139, kept 66 to 211), `7s_4ply.txt` (10, from -9 to 29) and `8s_4ply.txt` (21, from 8 to
34). The 4x4 median says white is well ahead after four plies with 2 komi.

Against the hand-written evaluation, E36's search for both, 2+0.02, 2 komi:

| Size | Result |
|---|---|
| 4x4 | **PASSED**, 422 games, +229 -46 =147, **+161.3 +/- 22.0**, pairs [1, 4, 59, 105, 42] |
| 5x5 | **PASSED**, 420 games, +308 -62 =50, **+233.2 +/- 34.6**, pairs [1, 7, 55, 39, 108] |
| 7x7 | **PASSED**, 498 games, +374 -117 =7, **+198.4 +/- 35.1**, pairs [13, 1, 90, 6, 139] |
| 8x8 | **PASSED**, 1456 games, +825 -614 =17, **+50.7 +/- 17.6**, pairs [124, 6, 360, 11, 227], 2 of them lost on time |
| 3x3 | 408 games, every pair 1-1: the side to move first won every game |

3x3 at a real clock is played out by the search, so no evaluation can be told apart there. At 200
nodes a move it can, and the network **FAILED**: 408 games, +178 -213 =17, **-29.9 +/- 11.5**,
pairs [9, 17, 178, 0, 0]. Only 975k of 4.5M positions were fitted on, 5 a game, because a 5000-node
search already sees the result of most of the rest, and a fit leaves out every position with a
forced score. A 200-node search lives in exactly those positions.

So 200,000 more 3x3 games were played at 500 nodes, by the hand-written evaluation, and the
network refitted on both sets: 2.06M positions, reaching 0.3392 held out against results to that
evaluation's 0.5053. At 200 nodes and again at 50, every one of 408 games went to the side that
moved first, as at 2+0.02: pairs [0, 0, 204, 0, 0]. With 2 komi and these openings, no budget that
was tried tells two evaluations apart on 3x3, where the first network had lost 26 pairs. The
refitted network went in.

**6x6, and whether 5k is too few.** Three fits with v2's settings, each on gens 1-8 and part of
gen 9:

| Fit | Gen 9 games in it | Positions | Held out against results |
|---|---|---|---|
| A | 300,000 at 5k, seeds 9000-9004: five jobs' worth | 177.2M | 0.4644 |
| B | 64,000 at 20k: five jobs' worth | 162.0M | 0.4644 |
| C | all 664,000 | 200.9M | 0.4636 |

The held-out games differ between fits, so these do not compare with each other.

| Match, 2+0.02 unless said | Result |
|---|---|
| A against B | **FAILED**, 994 games, +329 -494 =171, **-58.2 +/- 19.5**, pairs [114, 99, 174, 58, 52] |
| C against v2 | **INCONCLUSIVE** at the cap, 2000 games, +790 -877 =333, **-15.1 +/- 13.9**, pairs [195, 139, 380, 130, 156] |
| B against v2 | **INCONCLUSIVE** at the cap, 2000 games, +886 -778 =336, **+18.8 +/- 13.8**, pairs [152, 123, 374, 167, 184] |
| B against v2, 100,000 nodes a move | **INCONCLUSIVE** at the cap, 2000 games, +829 -793 =378, **+6.3 +/- 13.4**, pairs [159, 128, 385, 174, 154] |

At equal time, 64,000 games at 20,000 nodes taught far more than 300,000 at 5,000. Gen 9's 5k
games look harmful as well: C has B's games and more, and read -15 against v2 where B read +19 and
+6. Gen 8 was 5k games too and gave v2 its +137, so the harm would be in what changed since: E36's search, which is
more selective and may need more nodes before its scores mean as much, or E37's longer openings
and deviations, which the 20k games share. This cannot say which. Datagen for 6x6 should run at
20k from here.

B is not shown to be better than v2: one interval is above zero and the other holds it, so v2 stays.
How far apart two fits of the same games play has never been measured, and until it is, a gap of
15 between fits says little.

**The hand-written evaluation is gone.** `eval.c` keeps what the network is scored on besides the
stacks, and the two threat values, hand-set at -60 and -220 for the opening and the end alike, so
their blend was always exactly that and is now a constant. `weights.h`, `tune.c`, the trace and
selftest's check of it, `yapper tune`, and nntrain's comparison against the hand-written score
went with it. A size with no network now counts flats, which only a build whose network has
changed shape would ever play.

With every size on a network, nothing played the hand-written evaluation any more, so deleting it
had to be a pure change, and it measured as one: bench 3204012 from the source with it and without,
and from `make release`, and the same evaluation of one position on each of 3x3, 4x4, 7x7 and 8x8.
`make check` and `make datacheck` pass, and `nntrain` writes the same bytes as before, on the GPU
and with `--cpu`. The new networks had moved bench from 5871664 to 3204012, as bench has positions
on other sizes. It has none on 3x3, so that network was checked by an evaluation instead.

## E39: one network for every size, and a better fit from the same games

The aim was more from 6x6's games without new ones, and one network that plays every size. Matches
are at 100,000 nodes a move, 2 komi, E36's search, unless said, so that fits could run beside
them: two networks of one shape cost the same to run, so a fixed budget is fair between them.

**The trainer first.** A game is now held out by its place in its own file, so two fits that
read a file are scored on the same games of it, and the report scores each group of games, one
size, generation and budget, on its own. `--seed` varies the first weights and the order of the
positions. Every loss below is on one group's held-out games, against results.

**Averaging the weights.** E37 saw the held-out loss move by up to 0.003 between epochs, even at
the end. The network written is now the mean of the weights over the last tenth of the steps. On
B1, gens 1-8 and gen 9's 20k games, the mean scored 0.4640 where the last step's weights scored
0.4651, and it beat every epoch's own. Against those last-step weights: **INCONCLUSIVE** at the
cap, 2000 games, +846 -756 =398, **+15.6 +/- 13.7**, pairs [158, 123, 356, 197, 166]. Kept: its
interval is above zero, and the fit is better on the same games.

**How far apart two fits play.** B2 is B1 with seed 1. Their held-out losses differ by 0.0004 at
most, and in play, a fixed 2000 games: +896 -791 =313, **+18.3 +/- 14.2**, pairs [164, 121, 368,
140, 207]. Three seeds of the final recipe later spread wider still, below. Two fits of the same
games can play 15 to 35 apart, as far as most changes here move them, so one fit against another
says little unless something else agrees, and choosing among seeds is itself worth something.

**Which 6x6 games.**

| Fit | Games | Positions | Gen 7 | Gen 8 | Gen 9, 20k |
|---|---|---|---|---|---|
| B1 | gens 1-8, gen 9's 20k | 162.0M | 0.4516 | 0.4691 | 0.4467 |
| B2 | the same, seed 1 | 162.0M | 0.4517 | 0.4690 | 0.4463 |
| D1 | gens 7-8, gen 9's 20k | 136.0M | 0.4502 | 0.4669 | 0.4438 |
| E1 | gen 8, gen 9's 20k | 70.9M | | 0.4657 | 0.4402 |

| Match | Result |
|---|---|
| D1 against B1 | **INCONCLUSIVE** at the cap, 2000 games, +890 -800 =310, **+15.6 +/- 14.0**, pairs [159, 125, 381, 137, 198] |
| E1 against D1 | **FAILED**, 800 games, +256 -437 =107, **-80.0 +/- 22.8**, pairs [118, 59, 148, 36, 39] |
| D1 against v2 | **INCONCLUSIVE** at the cap, 2000 games, +867 -823 =310, **+7.6 +/- 13.6**, pairs [165, 113, 407, 143, 172] |

Gens 1-6, 400,000 games from the hand-written evaluation, can go, and gen 9's 5k games already
had, E38: D1 scores better on every newer generation, and the match leans its way. Gen 7 cannot.
E1 scored best of all on the newest games, by far more than a seed moves them, and lost 80. A fit
on the last generations learns the positions their play reaches and forgets the rest, which no
loss on those games can show.

**lambda.** On D1's games:

| lambda | Against lambda 0.5 |
|---|---|
| 0.3 | **FAILED**, 1712 games, +663 -826 =223, **-33.2 +/- 15.2**, pairs [191, 112, 346, 83, 124] |
| 0.7 | **INCONCLUSIVE** at the cap, 2000 games, +889 -795 =316, **+16.3 +/- 13.6**, pairs [143, 135, 391, 147, 184] |

lambda 0.3 scored best against results and lost: a target nearer the results always scores
nearer them, so the loss cannot choose `lambda`. Half the learning rate scored 0.4429 on gen 9's
20k games against 0.4430 to 0.4438 from three seeds at the usual rate, which is within them.

**One network for every size.** The shared grid of the `nnue` branch, brought onto the GPU
trainer without E35's stones in hand: an 8x8 grid of filters, each board on it with its edges on
the grid's edges, and each size with its own bias, output and skip. Selftest plays random networks
on it, and dropping the grid's transpose for the smaller boards failed it 155,380 times. The GPU
and the CPU fit the same network to within float rounding, and the engine reads within 0.51
hundredths of every size's fit on average and 1 at worst.

Fitting every size at once, 8x8's held-out loss was lowest after the first epoch and rose from
there, as on its own in E38. Weighting its loss down would not help, since the optimiser rescales
the steps of the weights only 8x8 reaches, so `--share` puts a part of a size's positions into each
epoch, drawn afresh each time: a fifth of 8x8's and a third of 7x7's.

Each size's own network refitted with this trainer, on E38's games and settings, against U3, one
network on D1's 6x6 games and every other size's at lambda 0.5:

| Size | Its own | Shared, U3 |
|---|---|---|
| 3x3 | 0.3531, and 0.3246 at 500 nodes | 0.3350, 0.3091 |
| 4x4 | 0.3737 | 0.3756 |
| 5x5 | 0.4134 | 0.4108 |
| 6x6, gen 9's 20k | 0.4438, D1 | 0.4440 |
| 7x7 | 0.5391 | 0.5328 |
| 8x8 | 0.5856 | 0.5814 |

U3 against E38's networks:

| Size | Result |
|---|---|
| 8x8 | **PASSED**, 586 games, +393 -183 =10, **+130.3 +/- 28.0**, pairs [21, 3, 138, 7, 124] |
| 7x7 | **PASSED**, 514 games, +386 -116 =12, **+202.8 +/- 36.1**, pairs [16, 3, 81, 9, 148] |
| 5x5 | **PASSED**, 862 games, +452 -296 =114, **+63.6 +/- 19.3**, pairs [38, 23, 208, 69, 93] |
| 6x6, v2 | **INCONCLUSIVE** at the cap, 2000 games, +869 -793 =338, **+13.2 +/- 14.0**, pairs [161, 134, 365, 148, 192] |
| 6x6, against D1 | **INCONCLUSIVE** at the cap, 2000 games, +831 -868 =301, **-6.4 +/- 13.6**, pairs [172, 139, 402, 128, 159] |
| 4x4 | **INCONCLUSIVE** at the cap, 2000 games, +515 -558 =927, **-7.5 +/- 9.0**, pairs [36, 238, 482, 221, 23] |

The sizes with the fewest games for their squares gain most from the one with the most. 6x6
plays as its own fit does, within the seeds. A first shared fit, U1, on E1's 6x6 games and with no
shares, had played 8x8 at -6.8 +/- 19.9 over 1126 games: the shares and the 6x6 games together
made that +130.

**lambda by size.** U3 refitted with lambda 0.7, and on 6x6 with 0.9, against U3:

| Size | lambda 0.7 | lambda 0.9 |
|---|---|---|
| 8x8 | **PASSED**, 1010 games, +600 -379 =31, **+77.3 +/- 21.9**, pairs [75, 10, 219, 21, 180] | |
| 7x7 | **PASSED**, 1046 games, +594 -385 =67, **+70.4 +/- 21.0**, pairs [70, 29, 221, 28, 175] | |
| 6x6 | **INCONCLUSIVE** at the cap, 2000 games, +852 -800 =348, **+9.0 +/- 13.7**, pairs [156, 142, 372, 154, 176] | **FAILED**, 1744 games, +663 -827 =254, **-32.8 +/- 15.1**, pairs [191, 125, 342, 85, 129] |
| 5x5 | **INCONCLUSIVE** at the cap, 2000 games, +873 -801 =326, **+12.5 +/- 12.5**, pairs [121, 130, 454, 146, 149] | |
| 4x4 | **FAILED**, 1282 games, +316 -369 =597, **-14.4 +/- 10.4**, pairs [17, 163, 324, 130, 7] | |

On 6x6 lambda 0.7 has read +16.3 and +9.0 in two separate fits. The larger the board, the more it
gained, and 4x4, the smallest that can be measured, lost. `--lambda` gives a size its own: 0.7, and 0.5 on 3x3
and 4x4.

**The network.** That recipe, three seeds:

| Seed | Gen 9, 20k | 4x4 | 7x7 | 8x8 | Against seed 0, 6x6 |
|---|---|---|---|---|---|
| 0, F0 | 0.4496 | 0.3741 | 0.5361 | 0.5863 | |
| 1, F1 | 0.4502 | 0.3739 | 0.5360 | 0.5851 | **FAILED**, 1538 games, +565 -728 =245, **-37.0 +/- 16.0**, pairs [171, 116, 291, 87, 104] |
| 2, F2 | 0.4503 | 0.3736 | 0.5352 | 0.5854 | **INCONCLUSIVE** at the cap, 2000 games, +781 -860 =359, **-13.7 +/- 13.8**, pairs [183, 155, 371, 140, 151] |

F0 is the network, `src/net.h`. Against E38's:

| Size | Result |
|---|---|
| 6x6, v2, 100,000 nodes | **INCONCLUSIVE** at the cap, 2000 games, +882 -785 =333, **+16.9 +/- 13.8**, pairs [155, 123, 380, 154, 188] |
| 4x4, 100,000 nodes | **PASSED**, 1990 games, +570 -488 =932, **+14.3 +/- 8.8**, pairs [20, 192, 507, 238, 38] |
| 6x6, v2, 2+0.02 | **INCONCLUSIVE** at the cap, 2000 games, +896 -760 =344, **+23.7 +/- 13.9**, pairs [146, 127, 368, 163, 196] |
| 4x4, 2+0.02 | **INCONCLUSIVE** at the cap, 2000 games, +496 -454 =1050, **+7.3 +/- 8.2**, pairs [15, 205, 520, 243, 17] |

With 4x4 back at 0.5, F0 beat 4x4's own network at 100,000 nodes where U3 had not. F0 itself was
not matched on 5x5, 7x7 and 8x8: U3 stands for it there, with lambda 0.7's gains on top. Every
size that can be measured plays at least as well on the one network as on its own, 5x5, 7x7 and
8x8 far better, and 3x3 scores better on its held-out games.

The per-size networks and their code are gone: `src/net.h` is the only network, `nntrain` always
fits every size in the games it is given, and the engine has one path. The trainer, without its
size argument, refits F0 to the same bytes. Bench 3378307 from clang, gcc and `make release`,
`make check` and `make datacheck` pass, and selftest passes 584,534,452 checks.

On 6x6 the gain is small: +16.9 at 100,000 nodes and +23.7 at 2+0.02, neither a passed SPRT,
though both intervals are above zero. Gens 7-9 hold little that v2 did not already have, and what
the recipe added, lambda 0.7 for 0.5 and the best of three seeds, is about the size of the seeds'
own spread. The large gains are on the sizes whose games are still all the hand-written
evaluation's.

Two short checks against outside engines, 6x6 at 5+0.05 with 2 komi through racetrack, 100 games
each, which say where F0 stands rather than measure a change:

| Opponent | Result | Earlier |
|---|---|---|
| Tiltak | +95 -4 =1, **+530 [+354, +714]** | v1 +428 [+384, +471] over 800 games, E33 |
| syntaks | +1 -97 =2, **-676 [-965, -426]** | v2 -576 [-665, -481] and E36 -665 [-784, -541], 400 games each |

Against syntaks, 28 games were lost by road, 27 of them by spread, and 69 on flats by a median of 4
half flats with komi; F0 was above +1 late in 15 of its 97 losses, against v2's 61 of 381. Neither
match is long enough to set beside the earlier ones, and at this gap no length of match against
syntaks would be.

A candidate was once built after the per-size networks were removed, with its weights under the
old file name: it compiled, played every size on flats, and lost 274 games of 274 before it was
stopped. Its bench, 3529232, was new and so passed for a different network.

## E40: a handicapped syntaks, a wider network and history by the whole move

The aim is to come within 100 of syntaks at full strength, from E39's -676. At that gap no match
can tell two builds apart, so the measure is syntaks on a fraction of its clock. Everything against
syntaks here is through racetrack on 6x6 with 2 komi, from `6s_4ply.txt` shuffled, 7 games at once
and nothing else running, with Yapper at 5+0.05 and syntaks at 1/k of it.

**The stick.** E39's build against syntaks at 1/k:

| k | syntaks's clock | Games | Result |
|---|---|---|---|
| 4 | 1.25+0.0125 | 100 | +17 -77 =6, **-240 [-325, -153]** |
| 8 | 0.625+0.00625 | 100 | +29 -65 =6, **-130 [-204, -56]** |
| 16 | 0.3125+0.003125 | 100 | +64 -27 =9, **+134 [+61, +206]** |
| 32 | 0.156+0.0016 | 100 | +92 -4 =4, **+477 [+329, +625]**, 8 games lost on time |
| 8 | 0.625+0.00625 | 600 | +233 -327 =40, **-54 [-82, -26]**, score 0.422 |

k=8 is the stick. Three of its 600 games ended on the clock, two of them syntaks's, where k=32
lost 8 of 100. At 1/4 of the time syntaks reached Yapper's median depth, 10, and still won by 240,
so the gap is in what a node is worth more than in how deep the search goes. At full time both
sides use about 6 s of a game's 7.5. Of the base's 95 road losses, 90 were finished by a spread,
and its 231 losses on flats were by a median of 4 half flats.

**A wider network.** E39's recipe and games, seed 0, with only `NN_FILTERS` changed. The kernels
had added the output up in one warp, a filter a lane, which only works at exactly 32: they now
add a warp at a time and then the warps in order, the same arithmetic at 32. The engine sums the
units 256 at a time, since 1024 activations times weights could overflow 32 bits, and a `net.h`
now carries its width so that one of another width cannot compile: C fills a short initialiser
with zeros. Bench was unchanged by all of it, 3378307.

| Fit | 6x6 gen 9, 20k | 4x4 | 7x7 | 8x8 | Speed on bench |
|---|---|---|---|---|---|
| F0, 32 filters | 0.4496 | 0.3741 | 0.5361 | 0.5863 | 4.85M nps |
| 64 filters | 0.4459 | 0.3690 | 0.5356 | 0.5853 | 4.13M, 0.85 times |
| 128 filters | 0.4437 | 0.3651 | 0.5355 | 0.5873 | 3.30M, 0.68 times |

6x6, 4x4 and 5x5 gained most, and 8x8 not at all at 128. The engine reads within 0.5 hundredths
of each fit on average and 1 at worst, on every size. A fit takes about a minute an epoch at 64
filters and 1.3 at 128.

**History by the whole move.** History was kept by square and kind, so every spread from a square
in one direction shared a slot, and a spread east shared one with a flat placed there. Keyed by
the whole 16-bit move instead, 512 kB, bench fell from 3378307 to 2492576 nodes.

| Match | Result |
|---|---|
| Whole-move history against E39, 100,000 nodes | **PASSED**, 588 games, +343 -145 =100, **+121.7 +/- 26.5**, pairs [18, 23, 92, 65, 96] |
| 64 filters against E39, 100,000 nodes | **PASSED**, 810 games, +416 -234 =160, **+79.4 +/- 21.8**, pairs [37, 37, 143, 83, 105] |
| History in the reductions, less by history / 8192, against whole-move history, 100,000 nodes | stopped at 778 games, +315 -297 =166, **+8.0 +/- 21.3** |

Against syntaks at k=8, both with whole-move history:

| Build | Result | Road losses, by spread | Losses on flats |
|---|---|---|---|
| E39 | +233 -327 =40, **-54 [-82, -26]**, 0.422 | 90 | 231 |
| 64 filters | +287 -261 =52, **+15 [-12, +42]**, 0.522 | 68 | 188 |
| 128 filters | +330 -227 =43, **+60 [+32, +87]**, 0.586 | 56 | 168 |

128 filters is the network: 45 above 64 against syntaks despite running at 0.8 of its speed, and
about 114 above E39. Fewer road losses by spread came with it, though nothing here looks for them.

At a time control, 128 filters with whole-move history against E39, 2+0.02: **PASSED**, 504
games, +320 -107 =77, **+156.7 +/- 30.3**, pairs [10, 20, 71, 49, 102].

Bench 3296722 from clang native, clang generic, gcc `popcnt` and `make release`. `make check`
and `make datacheck` pass, and selftest passes 584,540,980 checks. Without `-march=native` the
build runs at 0.7 of native speed, where E39's ran at 0.8: the wider loops want the wider
vectors.

Built and not yet measured: the other side's road by spread looked for before reverse futility
trusts a node, and in the leaf search before a stand pat above alpha is trusted; a two-ply
continuation history; internal iterative reduction.

## E41: four search variants on E40, and Topaz

Each against E40 at 2+0.02, 7 games at once:

| Variant | Bench | Result |
|---|---|---|
| Reverse futility asks first whether the other side has a road by spread | 3125225 | **INCONCLUSIVE** at the cap, 2000 games, +704 -813 =483, **-19.0 +/- 12.8**, pairs [149, 202, 366, 175, 108] |
| The leaf search asks the same before trusting a stand pat above alpha, and plays out every reply if so | 3651819 | **FAILED**, 560 games, +138 -303 =119, **-105.5 +/- 24.7**, pairs [74, 67, 103, 22, 14] |
| A follow-up history, by this side's move before, beside the one by the other side's | 3693396 | **INCONCLUSIVE** at the cap, 2000 games, +733 -795 =472, **-10.8 +/- 13.1**, pairs [149, 187, 379, 147, 138] |
| Internal iterative reduction: a ply less at a PV or cut node from depth 4 with no table move | 2746378 | **INCONCLUSIVE** at the cap, 2000 games, +729 -763 =508, **-5.9 +/- 13.0**, pairs [142, 184, 372, 170, 132] |

None is kept, and `search.c` is E40's. The four are kept as a diff behind switches in
`external/build/search-variants-e41.diff`.

Most of E40's road losses to syntaks are still by spread, but looking for the other side's spread
where the search trusts a quiet position costs more than it finds: a leaf that has to answer one
must try every move, since any spread or wall might stop it, and that is nearly a ply more of
search at every such leaf. The reverse futility test costs a spread search at each node it
would cut, and those are the nodes the search can least afford.

**Topaz, as a second stick.** The perft build kept since E8 is only Topaz's perft example. Its
main branch, 2989527, needs a network kept outside the repository, and none of those published
fit it, so the engine is the newer commit dcb8cd2 on its `back` branch, of 2026-10-30, with that
day's network: built as a black box like syntaks, the source deleted unread. E40 against both
at full strength, 5+0.05, 200 games each:

| Opponent | Result | Score | Road losses, by spread | Losses on flats, median margin |
|---|---|---|---|---|
| Topaz | +55 -111 =34, **-99 [-146, -52]** | 0.360 | 14 of 15 | 96, 2 half flats |
| syntaks | +10 -181 =9, **-442 [-532, -348]** | 0.072 | 49 of 52 | 129, 4 half flats |

Against syntaks that is up from E39's -676 [-965, -426] over 100 games. Topaz at full strength
scores near enough to half to measure a change without a handicap, and both sides reach a median
depth of 10. Most losses to it are close flat games.

## E42: gen 10, its refit, and a second layer that did not pay

**Gen 10.** 120,000 games of 6x6 at 20,000 nodes from E40, seeds 10000 to 10014 on 15 jobs, in 4.9
hours: 6.8 games a second, where E39's 32 filters made 10.8. 11.0M positions. takref replayed 600
of them without a failure, and they read like gen 9's 20,000-node games: a median of 93 plies, 9%
roads and 13% draws.

**F1** is E40's fit with gen 10 added: 190M positions in 13 minutes. It scores better on every 6x6
group, though gen 10 adds only 6% to the positions:

| Held out, against results | Gen 7 | Gen 8 | Gen 9, 20k | Gen 10 |
|---|---|---|---|---|
| E40's network | 0.4507 | 0.4663 | 0.4437 | |
| F1 | 0.4503 | 0.4655 | 0.4429 | 0.4337 |

| Match | Result |
|---|---|
| F1 against E40, 2+0.02 | **INCONCLUSIVE** at the cap, 2000 games, +839 -771 =390, **+11.8 +/- 13.5**, pairs [152, 131, 378, 175, 164] |
| The same fit at seed 1, against E40 | **INCONCLUSIVE** at the cap, 2000 games, +804 -770 =426, **+5.9 +/- 13.5**, pairs [145, 172, 352, 166, 165] |
| F1 against syntaks at 1/8 of 5+0.05, 600 games, beside a GPU fit | +355 -187 =58, **+99 [+71, +127]**, score 0.640 |
| The same, with nothing else running | +298 -250 =52, **+27 [+0, +55]**, score 0.540 |
| F1 against Topaz at 5+0.05, 200 games, beside a GPU fit | +76 -98 =26, **-38 [-85, +8]**, score 0.445 |
| The same, with nothing else running | +50 -123 =27, **-132 [-181, -82]**, score 0.318 |
| F1 against syntaks at 5+0.05, 400 games, nothing else running | +25 -362 =13, **-427 [-488, -362]**, score 0.079 |
| E40 against syntaks at 1/8, 600 games, nothing else running | +313 -245 =42, **+39 [+11, +67]**, score 0.557 |
| E40 against Topaz at 5+0.05, 200 games, nothing else running | +64 -116 =20, **-92 [-140, -43]**, score 0.370 |

**A match against another engine depends on the machine being quiet.** The same F1 binary read 72
higher at an eighth and 94 higher against Topaz while a GPU fit held two of the sixteen threads,
which is far past chance for either. A busy machine seems to cost the other engine more than
Yapper, and most of all syntaks on an eighth of the clock, with its 10 ms `MoveOverhead`. E40's
+60 [+32, +87] and -99 [-146, -52] were not taken on a known quiet machine either. Run again alone,
E40 leads F1 by 12 at an eighth and by 40 against Topaz. Both are inside the noise, but they lean
the other way from self-play's +11.8.

F1 is kept on its self-play and its fit, as E38 kept D1. Of its 362 losses to syntaks at full
strength, 264 were on flats by a median of 4 half flats, and 95 of the 98 roads were finished by a
spread. In 60 of them Yapper scored itself above +1 in the game's last third.

**A second layer.** Each filter's eight units are pooled into one, the sum of their clipped squares.
Turning the board only permutes the eight, so the pool cannot change. Sixteen units then read the
128 pools and the skip inputs, clipped to [0, 1], with weights per size and bucket, and the output
adds them to the straight sum of the pools it had before. The engine cuts each pool to 16 bits,
`(sum + 16) >> 5`, which the fit reads as `NN_QA^2 / 2^16` of it, so both layers are 16-bit
products into 32-bit sums. The engine read within 0.50 hundredths of the fit on average and 2 at
worst. Selftest passed its random networks through the layer on every size, and the GPU and CPU
fits agreed to float rounding. It fitted better on every 6x6 group, by 0.0012 to 0.0016, about
three times what one seed moves the loss.

| Second layer | Result |
|---|---|
| Against F1, 2+0.02 | **FAILED**, 1436 games, +494 -648 =294, **-37.4 +/- 16.1**, pairs [146, 132, 253, 104, 83] |
| Against F1, 100,000 nodes each, 600 games | +263 -238 =99, **+14.5 +/- 25.1**, pairs [44, 41, 119, 38, 58] |
| Against syntaks at 1/8, 600 games, beside F1's rerun on a quiet machine | +300 -249 =51, **+29 [+2, +56]**, F1 +27 |
| Against Topaz at 5+0.05, 200 games, the same | +51 -123 =26, **-130 [-179, -80]**, F1 -132 |

The fit was worth about 15 at equal nodes, and the speed cost more than that. As first written the
engine ran at 0.64 of F1's nodes a second. Timed on its own, F1 scores a position in 50 ns and the
layer took 210. Inlined, clang never stored the pools as 16-bit numbers: it widened all 128 once,
spilled them, and packed them back for every row with half-width multiply-adds. Pooling in a
function of its own, four rows a pass, and the full-width pragma on every loop brought it to 158 ns
and 0.72 of F1's speed, with the bench unchanged. That is about 75 ns for the rows and 35 more
for pooling than F1's whole score. Two orientations of a filter side by side, so that one
multiply-add squares both, timed slower. Eight units fitted between, at 0.50460 held out against
16's 0.50434 and F1's 0.50484, and ran at 0.82 of F1. Neither is kept, and the code is in
`external/build/l2`.

Across E40 to E42 a fit's gain played at about 10 Elo at equal nodes for each 0.001 of held-out
loss: the width, gen 10 and the second layer all fall near it. A network that costs speed has to
buy more loss than that. 256 filters needed the trainer's kernel to take two hidden units a thread,
since 2048 is over CUDA's 1024 to a block. That kernel is kept in `external/build/w256`, and it
matches the CPU to float rounding.

**The recipe**, on F1's games and seed:

| Change | Result |
|---|---|
| lambda 0.85 on 6x6, for 0.7 | **INCONCLUSIVE** at the cap against F1, 2000 games, +767 -816 =417, **-8.5 +/- 13.5**, pairs [170, 157, 367, 164, 142] |
| 25 epochs, for 15 | 0.50497 held out against F1's 0.50484, so not played |
| 256 filters, with the kernel taking two units a thread | 6x6 held out between F1's and the second layer's. On a quiet machine, +285 -273 =42, **+6 [-20, +34]** against syntaks at 1/8, and +39 -128 =33, **-166 [-215, -115]** against Topaz, at about 0.65 of F1's speed |

**The clock**, each against F1 at 2+0.02:

| Change | Result |
|---|---|
| Three times the budget at the start, falling to none extra by half the stones down | **INCONCLUSIVE** at the cap, 2000 games, +706 -835 =459, **-22.4 +/- 12.9**, pairs [166, 178, 384, 163, 109] |
| Half the budget at the start, the same way | **INCONCLUSIVE** at the cap, 2000 games, +718 -770 =512, **-9.0 +/- 12.2**, pairs [121, 204, 385, 186, 104] |
| No new iteration past 60% of the budget, for 50% | **INCONCLUSIVE** at the cap, 2000 games, +727 -767 =506, **-6.9 +/- 12.4**, pairs [127, 187, 396, 179, 111] |

syntaks spends its clock on the opening, as below, but the same did not help Yapper, and neither
did the opposite. The budget stays as it was.

**The search**, at 2+0.02:

| Change | Bench | Result |
|---|---|---|
| Move-count pruning at half: after `3 + 1.5d^2` moves, `6 + 3d^2` when improving | 1388639 | **INCONCLUSIVE** at the cap against F1, 2000 games, +815 -702 =483, **+19.7 +/- 12.9**, pairs [116, 164, 365, 201, 154]. Kept |
| Reductions `/ 1.75`, for `/ 2.0` | 1788389 | **INCONCLUSIVE** at the cap against F1, 2000 games, +755 -762 =483, **-1.2 +/- 12.9**, pairs [128, 195, 370, 170, 137] |
| Pruning at a quarter, `2 + d^2` and `4 + 2d^2`, on the half | 1346183 | **INCONCLUSIVE** at the cap against the half, 2000 games, +758 -744 =498, **+2.4 +/- 12.9**, pairs [131, 188, 348, 202, 131] |
| The half to depth 8, for 6 | 1399090 | **INCONCLUSIVE** at the cap against the half, 2000 games, +738 -731 =531, **+1.2 +/- 12.7**, pairs [132, 180, 356, 213, 119] |

On a quiet machine the half read +301 -255 =44, **+26 [+0, +54]** against syntaks at 1/8 and +61
-110 =29, **-86 [-133, -38]** against Topaz, where F1 read +27 and -132. With E36's ns5 that makes
two steps where tighter move-count pruning gained, and the third did not.

F1's network and the half both stopped at the cap, so the build as a whole was tested against
E40, as E36 settled ns1 and ns2:

| Conditions | Result |
|---|---|
| E42 against E40, 2+0.02 | **PASSED**, 1556 games, +692 -528 =336, **+36.8 +/- 14.8**, pairs [81, 112, 287, 158, 140] |

Against the other engines on a quiet machine, E42 sits within the noise of E40, which 600 and 200
games cannot resolve at this size. Self-play's +36.8 is the result that settles it.

**Where syntaks spends.** Both engines use about 6.1 to 6.4 s of a 7.5 s game. syntaks spends 0.36
s a move over the first 15 plies to Yapper's 0.12, and less than Yapper from ply 30 on. It reports
2 to 3 plies more throughout, even where it spends less. Given one second on a position just after
the book, syntaks reached depth 17 on 1.48M nodes at 1.52M a second, each ply 1.5 times the last.
Yapper reached 14 on 1.93M at 3.6M a second, at 1.8 to 2.4 times. That is E34's and E36's gap,
still there. syntaks's `MoveOverhead` is 10 ms by default, which at 1/8 is more than its 6.25 ms
increment, so that handicap takes more from it than the clock alone says.

## E43: what the network costs, and what it cannot see

Measurements of E42's network from an instrumented copy of the source, kept with its diff in
`external/build/e43`. Nothing here changes the engine, and the copy benches 1388639, as E42 does.

**Where a node's time goes.** 120 positions from gen 10 games, each searched to 200,000 nodes from
an empty table on a quiet machine, with cycles counted around the network inside the search. The
search ran at 1263 to 1271 cycles a node, and the counters added 3%.

| Part | Cycles an evaluation | Share of the search |
|---|---|---|
| Bringing the accumulator up to date | 615 | 33.7% |
| Scoring it | 172 | 9.4% |

71% of nodes evaluate. A frame comes from an ancestor 2.91 plies back on average, through 3.88
changed squares and 5.27 rows of 1024. Most of the network's cost is the update, not the score.

The table a search reads repeats each filter row once per symmetry, 21 MB on 6x6. Reading the
trainer's layout instead, an eighth of the size, ran at 1290 to 1307 cycles a node, so the update
is not waiting on memory. Applying all of a carry's rows in one pass, an orientation at a time in
eight vector registers, from the ancestor's accumulator straight into the frame, ran at 1197 and
1211 cycles against 1263 and 1271: **about 5% faster**, with the update at 526 cycles, the bench
unchanged and selftest clean. E32's single pass was slower because the compiler did not keep the
slice in registers. The vector types that movegen already uses make it do so.

That pass is now `nn_derive()`. Its vectors are as wide as the target's registers: eight of 32
bytes on SSE took all sixteen registers and spilled, and gcc with POPCNT, CI's build, ran 14%
slower than before until they were cut to 16 bytes there. Then, alternating builds on the same
machine:

| Build | Before | After |
|---|---|---|
| clang native, the 120 positions, cycles a node, median of 4 | 1339 | 1260, **6% faster** |
| gcc POPCNT, bench nps, 3 runs | 2.34M to 2.37M | 2.79M to 2.81M, **+19%** |
| clang generic, bench nps, 3 runs | 2.35M to 2.45M | 2.59M to 2.62M, **+8%** |

Bench is 1388639 from clang native, clang generic, gcc POPCNT and `make release`, perft and
selftest pass, and gcc's selftest passes too. A pure speedup, so no match was played.

**What the units do.** On the 532,651 positions of gen 10's held-out games, from the side to
move's view, 77.7% of units are below zero, 2.5% are at the clip and 19.8% are between. Every
position has an eighth to a quarter of the layer live. No unit is never live, and 56 are below
zero in 95% of positions. The largest accumulator in all 8.5M positions of gen 10 is 2280, where
16 bits hold 32767.

**Where the score comes from.** The hidden layer's part has a standard deviation of 288 hundredths
and the linear skip's 445. They correlate with the search's score at 0.42 and 0.80, the flat lead
alone at 0.48 and their sum at 0.96. The lead, reserves and komi, linear within each bucket, carry
most of the score, and the hidden layer is a positional correction on top of them.

**Where it falls short of the search**, by bucket on the same positions, against results:

| Bucket | Positions | Network | Skip alone | 20,000-node search | Network minus search | Mean difference from the search |
|---|---|---|---|---|---|---|
| 0, the end | 20,102 | 0.4238 | 0.5339 | 0.3404 | 0.0835 | 245 |
| 1 | 40,164 | 0.3320 | 0.4306 | 0.2831 | 0.0489 | 205 |
| 2 | 42,772 | 0.3351 | 0.4344 | 0.2998 | 0.0353 | 158 |
| 3 | 37,286 | 0.3614 | 0.4623 | 0.3265 | 0.0349 | 137 |
| 4 | 61,974 | 0.3797 | 0.4788 | 0.3493 | 0.0304 | 123 |
| 5 | 78,145 | 0.4236 | 0.5197 | 0.3940 | 0.0296 | 106 |
| 6 | 107,573 | 0.4644 | 0.5620 | 0.4396 | 0.0248 | 89 |
| 7, the start | 144,635 | 0.5168 | 0.6185 | 0.5015 | 0.0153 | 59 |

The network trails the search by 0.015 at the start and 0.084 at the end, where the two differ by
2.45 flats on average. Part of that is the search seeing the end, but it is also where the games
are lost: most losses to syntaks are flat games by 2 to 4 half flats, E42. The hidden layer is
worth about 0.1 of loss over the skip alone in every bucket.

**What the stacks are fitted on.** Each filter row, by cell and token, was counted over the 144M
6x6 positions of gens 7 to 10 that a fit reads, and then over gen 10's held-out positions. Every
lone stone, 78% of what a position reads, reads a row seen more than a million times. Of the stacks,
85.5% read such a row and 2.65% one seen fewer than 100,000 times. 319 of the 18,432 filter rows
never moved from their random start, and no position, in a game or a search, read one. 6x6's token
table is not short of data.

**What it cannot see.** A black top subtracts the row that the same stack under a white top adds,
so every unit weighs a stack of the other side's at exactly minus the same stack of its own. A
unit can only measure the difference between the sides, never a total: how full the board or a
line is reaches the network only through the eight buckets. A wall of the other side's across a
road, and a wall of this side's in the same place, are equal and opposite in every unit, though
only one of them blocks. E35's stones in hand went into the hidden layer under the same rule.

**Clips.** The fit holds biases within 1.98, and 19 of 8x8's 128 are at that limit, with 3 of
7x7's and 1 of 4x4's. Accumulators would leave room for far more. Output weights span -34 to 21
on 6x6 and -15 to 16 on 8x8, of the 127 the fixed point allows, so most are within a few steps of
1/64. 5713 filter weights, 0.24%, are at their limit of 1.5.

## E44: a view for each side

E43 found that one view, which a black top subtracted from, could only weigh the difference
between the sides. Now each side has a view of its own, with weights for a stack of its own and
for one of the other side's, and the output weighs the side to move's view apart from the other.
Both views are the same weights, so swapping the colours and the side to move swaps the views. At
64 filters a view, the accumulator is 1024 wide as before, a changed stack still costs one row of
1024, and the table is the same size: a stack's row holds its owner's view first, and a black top
sends the halves the other way.

Selftest passes 584,543,208 checks with random networks of two views on every size. A score that
read white's view whoever was to move failed 101,832 of them, and an update that took every stack
for black's failed 222,132. The GPU and the CPU fit one file for two epochs to 0.601785 and
0.601804 held out, and the engine reads within 0.50 hundredths of every size's fit, 1 at worst.

The fit is F1's, E42: the same games, `lambda`, shares, epochs and seed.

| Held out, against results | F1, one view of 128 | Two views of 64 | Change |
|---|---|---|---|
| 6x6 gen 10 | 0.4337 | 0.4292 | **-0.0045** |
| 6x6 gen 9, 20k | 0.4429 | 0.4382 | -0.0046 |
| 6x6 gen 8 | 0.4655 | 0.4616 | -0.0040 |
| 6x6 gen 7 | 0.4503 | 0.4471 | -0.0032 |
| 3x3, 4x4, 5x5 | 0.3197, 0.3655, 0.4136 | 0.3141, 0.3602, 0.4089 | -0.005 |
| 7x7, 8x8 | 0.5353, 0.5867 | 0.5333, 0.5869 | -0.002, 0.000 |

Against the blended targets the gain was only 0.0010, against results 0.0033: the scores in the
targets are a one-view network's.

| Match | Result |
|---|---|
| Against E43's build, 2+0.02, [0, 10] | **PASSED**, 368 games, +202 -111 =55, **+87.7 +/- 31.9**, pairs [14, 16, 68, 37, 49] |
| syntaks at 1/8 of 5+0.05, 600 games, nothing else running | +335 -194 =71, **+83 [+55, +110]**, score 0.618, against E42's +26 |
| Topaz at 5+0.05, 200 games, the same | +84 -74 =42, **+17 [-27, +61]**, score 0.525, against E42's -86 |

The first time Yapper has scored above half against Topaz at full strength. By E42's rule of 10
Elo at equal nodes for each 0.001 of held-out loss, the fit was worth about 45; it played twice
that.

**What it costs.** On E43's 120 positions, the update costs 545 cycles an evaluation to the one
view's 535. Scoring each view in a loop of its own took 217 cycles to the one view's 180, and one
loop over both, a step adding a unit of each, takes 196. The search then runs at 1252 cycles a
node to 1232, 1.5% slower. The matches above played the two-loop build, the same evaluation 1%
slower.

Bench 1347007 from clang native, clang generic, gcc POPCNT and `make release`. Perft and
selftest pass, gcc's selftest too.

## E45: output buckets by the race to the end, a neutral test

E43 found the network furthest behind the search at the end of the game, and most losses are
close flat games. The buckets were the smaller of the stones either side has left and the empty
squares, which cannot say who places last. These were the placements left if both sides only
place, `min(empty, 2 * mine - 1, 2 * theirs)`, odd when the side to move places last: 16 buckets,
each count from 1 to 8 alone, then 9-12, 13-18, 19-26 and more, each split by who places last.
The rest is E44's network, fit and seed.

| Held out, against results | E44 | Race buckets |
|---|---|---|
| 6x6 gen 10 | 0.4292 | 0.4280 |
| 6x6 gen 9, 20k | 0.4382 | 0.4388 |
| 6x6 gen 8, gen 7 | 0.4616, 0.4471 | 0.4617, 0.4471 |
| 4x4, 5x5 | 0.3602, 0.4089 | 0.3606, 0.4103 |
| 7x7, 8x8 | 0.5333, 0.5869 | 0.5327, 0.5858 |

Against E44, 2+0.02, [0, 10]: **INCONCLUSIVE** at the cap, 2000 games, +759 -745 =496,
**+2.4 +/- 12.7**, pairs [128, 174, 382, 188, 128]. Not kept. What a flat is worth at the end is
not what the buckets were missing, or the search already sees who places last.

## E46: units multiplied in pairs, a neutral test

The output weighed each unit squared. Here it weighs filter f times filter f + 32, of one view
and orientation, so the symmetries still hold: half as many products, each of two patterns. The
fit is E44's.

| Held out, against results | E44 | Pairs |
|---|---|---|
| 6x6 gen 10, gen 9 | 0.4292, 0.4382 | 0.4296, 0.4394 |
| 6x6 gen 8, gen 7 | 0.4616, 0.4471 | 0.4617, 0.4473 |
| 4x4, 5x5 | 0.3602, 0.4089 | 0.3612, 0.4093 |
| 7x7, 8x8 | 0.5333, 0.5869 | 0.5325, 0.5859 |

Worse on every 6x6 group, better on 7x7 and 8x8. The score took 188 cycles to 208, both views in
one loop, and the search 1257 cycles a node to 1279. Against E44, 2+0.02, [0, 10]:
**INCONCLUSIVE** at the cap, 2000 games, +769 -792 =439, **-4.0 +/- 12.8**, pairs [138, 178,
381, 175, 128]. Not kept: what the speed bought, the fit gave back.

## E47: shared rows in the fit, for the sizes with few games

Two blocks only the fit has: a row for each token, as its own side's or the other's, that every
cell shares, and a row for each cell and top type. A filter weight plays as its own plus those
two, rounded, so the engine is given the sum and nothing in it changes. A shared row's gradient is
the sum of its filter weights' gradients, added after each batch rather than in the kernel. The
shared block first started 32 past a multiple of 64, and the CPU read its filters from the whole
array's index: on one file for two epochs the CPU then fitted 0.588026 held out to the GPU's
0.583373. Fixed, 0.583393 to 0.583373. That file alone without the shared rows fitted 0.601785.

On E44's fit:

| Held out, against results | E44 | Shared rows |
|---|---|---|
| 6x6 gen 10, gen 9 | 0.4292, 0.4382 | 0.4291, 0.4387 |
| 6x6 gen 8, gen 7 | 0.4616, 0.4471 | 0.4618, 0.4470 |
| 3x3, 4x4, 5x5 | 0.3141, 0.3602, 0.4089 | 0.3128, 0.3600, 0.4101 |
| 7x7, 8x8 | 0.5333, 0.5869 | 0.5325, **0.5847** |

6x6 is where E43 found the rows well fed, and nothing moved there. 8x8, with the fewest games for
its squares, gained 0.0022. Not played yet: no 6x6 match could see it, and it belongs with the
next fit, on new games of 7x7 and 8x8. The trainer is in `external/build/p5`.

## E48: a head of two layers

The user asked for a standard chess idea: small layers between the main one and the output.
Each filter's eight units, squared, are pooled into one, in each view, so the 128 pools cannot
change when the board is turned. 16 clipped units read the pools and the lead, reserves and komi,
32 clipped units read those, and the output adds the 32 to the straight sum of the pools it had
before, which keeps the network's old judgement as the head's starting point. Every size and
bucket has its own head. In the engine a pool is cut to 16 bits, as in E42, and each layer's
units are cut back to 16 bits before the next reads them, so every product is 16 by 16 bits into
32 and the score fits 64. Selftest passes 584,523,449 checks with random heads on every size.

On E44's fit:

| Held out, against results | E44 | The head |
|---|---|---|
| 6x6 gen 10 | 0.4292 | **0.4254** |
| 6x6 gen 9, 20k | 0.4382 | 0.4349 |
| 6x6 gen 8, gen 7 | 0.4616, 0.4471 | 0.4592, 0.4452 |
| 3x3, 4x4, 5x5 | 0.3141, 0.3602, 0.4089 | 0.2883, 0.3528, 0.4072 |
| 7x7, 8x8 | 0.5333, 0.5869 | 0.5327, 0.5857 |

The engine reads within 0.52 hundredths of every size's fit, 2 at worst. E42's head of one layer
on one view fitted 0.0016 better on 6x6; this one 0.0038, and against E44 at 100,000 nodes a move
each, [0, 10]: **PASSED**, 338 games, +175 -93 =70, **+86.0 +/- 31.3**, pairs [9, 19, 61, 41, 39].
E42's played +14.5 there.

**What it costs, and what the compiler made of it.** As first written the score took 980 cycles to
E44's 197, and the search ran at 0.69 of the speed: four rows of the first layer in one loop were
widened to 32-bit multiplies, and the second layer was built a word at a time. Each part was
timed alone, and the candidates, on data in L1, in cycles a call:

| Part | clang | gcc |
|---|---|---|
| Pooling both views, squares summed in 32 bits | 269 | 214 |
| The same, each square cut to 16 bits first, in GCC's vectors | **122** | 158 |
| First layer, four rows a loop | 227 | 93 |
| First layer, a row a call | **128** | 131 |
| Second layer, rows inline | 257 | 289 |
| Second layer, a row a call | **117** | 149 |
| Second layer, by column | 124 | 801 |

Cutting each square before the sum moves a pool by at most 1 of 2048. With the three in bold, the
score takes about 520 cycles and the search runs at about 0.8 of E44's speed.

| Match | Result |
|---|---|
| Against E44, 2+0.02, [0, 10] | **PASSED**, 512 games, +243 -164 =105, **+54.0 +/- 24.7**, pairs [22, 25, 107, 56, 46] |
| syntaks at 1/8 of 5+0.05, 600 games, nothing else running | +349 -174 =77, **+104 [+76, +131]**, score 0.646, against E44's +83 |
| Topaz at 5+0.05, 200 games, the same | +93 -65 =42, **+48 [+3, +93]**, score 0.570, against E44's +17 |
| syntaks at 5+0.05, 400 games, the same | +25 -356 =19, **-410 [-467, -349]**, score 0.083, against E42's -427 |

Against syntaks at full strength nothing measurable moved, where at an eighth of its clock E42 to
E48 gained 78 and Topaz 134. At full time syntaks searches two to three plies deeper, E42, and
that is where the rest of the gap is.

The GPU and the CPU fit one file for two epochs to 0.601273 and 0.601208 held out. Bench 1495587
from clang native, clang generic, gcc POPCNT and `make release`; perft and selftest pass, gcc's
selftest too.

## E49: gen 11, and E48 fine-tuned on it

**Gen 11.** Rounds over 5x5 to 8x8 at 20,000 nodes a move from E48, each round 50,000 games of
6x6, 22,000 of 7x7, 17,000 of 8x8 and 12,000 of 5x5, on 15 jobs, with seeds of 110000 + 1000 a
size + 100 a round. A round took 5.7 hours, at 6.1, 4.0, 3.0 and 10.3 games a second. Four rounds
were planned; the user stopped it after two to try the games: 202,000 games, 21.5M positions.
takref replayed 1010 of them without a failure. Roads end fewer games than before: 8% on 6x6,
where gen 10 had 9%, and 12% and 11% on 7x7 and 8x8, where the gen 1 games of those sizes had 30%.

**Fine-tuning.** `nntrain --warm` starts from the network the binary was built with, and `--rate`
sets the first step's rate. A warm fit at a rate of 1e-12 wrote back `net.h` byte for byte. Trials
on a quarter of the positions, with E48's games and the first round, for 2 or 3 epochs:

| Held out, against results | Start | 0.0005, gen 11 4× | 0.002, gen 11 once | 0.001, gen 11 4× |
|---|---|---|---|---|
| 6x6 gen 11 | 0.4237 | **0.4196** | 0.4223 | 0.4196 |
| 7x7 gen 11 | 0.4639 | **0.4571** | 0.4592 | 0.4570 |
| 8x8 gen 11 | 0.5190 | **0.5125** | 0.5132 | 0.5125 |
| 6x6 gen 10 | 0.4260 | **0.4227** | 0.4252 | 0.4227 |

Listed once, a quarter of gen 11 is drawn from other positions, and its start reads 0.4232, 0.4628
and 0.5180. Gen 11 is a twentieth of the positions, and listed once it hardly moved the network,
even at the full rate. Listed four times it moved every group of games, the old ones included, and the rate
made no difference. Listing a file again weighs it again; its held-out games are counted again
too, so a group's mean does not change.

The fit: E48 warm, E48's games and both rounds listed four times, every position, at 0.0005 for 2
epochs. 254M positions, in 4 minutes:

| Held out, against results | E48 | E49 |
|---|---|---|
| 6x6 gen 11, gen 10 | 0.4230, 0.4254 | **0.4160, 0.4199** |
| 6x6 gen 9, 8, 7 | 0.4349, 0.4592, 0.4452 | 0.4302, 0.4577, 0.4441 |
| 7x7 gen 11, gen 1 | 0.4724, 0.5327 | **0.4630**, 0.5310 |
| 8x8 gen 11, gen 1 | 0.5138, 0.5857 | **0.5041**, 0.5846 |
| 5x5 gen 11, gen 1 | 0.4043, 0.4072 | **0.3876**, 0.3985 |
| 3x3, 4x4 | 0.2883, 0.3528 | 0.2881, 0.3532 |

The engine reads within 0.52 hundredths of the fit on average, 0.68 on 3x3, and 5 at worst there.

| Match | Result |
|---|---|
| Against E48, 2+0.02, [0, 10] | **PASSED**, 1324 games, +518 -429 =377, **+23.4 +/- 15.4**, pairs [68, 113, 231, 162, 88] |
| The same games fitted from nothing, against E49, 2+0.02, [0, 10] | **FAILED**, 680 games, +222 -278 =180, **-28.7 +/- 20.5**, pairs [47, 69, 146, 49, 29] |
| syntaks at 1/8 of 5+0.05, 600 games, nothing else running | +395 -150 =55, **+150 [+120, +179]**, score 0.704, against E48's +104 |
| syntaks at 1/4 of 5+0.05, 600 games, the same | +252 -282 =66, **-17 [-44, +9]**, score 0.475: the stick from here on |
| Topaz at 5+0.05, 200 games, the same | +112 -54 =34, **+103 [+55, +150]**, score 0.645, against E48's +48 |
| syntaks at 5+0.05, 400 games, the same | +27 -351 =22, **-391 [-446, -334]**, score 0.095, against E48's -410 |

The fit from nothing took the usual 15 epochs at 0.002, in 21 minutes, and held out level with
E49 on 6x6, 0.4162 on gen 11 and 0.4201 on gen 10, a little behind on 7x7's 0.4636 and 8x8's
0.5077, and ahead on 5x5's 0.3862. It still lost on 6x6, though by no more than two seeds of one
fit can play apart, E39, so this says the fine-tune is no worse, not that it is better. It is a
fifth of the time.

Against the other engines the 23 of self-play read as about 50: 46 more at an eighth of syntaks's
clock and 55 more against Topaz. syntaks at full strength moved 19, inside either interval. At
0.704, an eighth no longer measures much, so syntaks at a quarter, 1.25+0.0125, is the stick
for the next changes. Doubling its clock cost E49 167.

The match is on 6x6, where the fit moved least; 7x7, 8x8 and 5x5 moved more and have not been
played. Gen 10, added by a fit from nothing, moved its groups by about 0.001 and played +11.8 at
the cap, E42. Bench 1209000 from `make` and `make release`, and selftest passes.

## E50: move ordering and search from Tak's own structure

Eleven ideas, each built on something only Tak has: roads and their ends, spread patterns and the
stack's bits, tops and reserves. Nothing taken from chess. Each was a switch on E49's search, tested
alone against the build with every switch off, which benched E49's 1209000.

**Measured first**, on 150 positions from E49's games against syntaks at a quarter and against
Topaz, every 7th ply from the 12th, each searched to depth 11 from an empty table. Time is the
search alone:

| Change | Nodes | Time |
|---|---|---|
| A road to answer plays only what can stop it, below | -20% | -7.4% |
| A block placed by whether the other side can cover it | -8.5% | -8% |
| A spread scored by the tops it wins | -2% | +5% |
| Placements that leave a road to finish | +1% | 0% |
| Placements where the other side would leave one | +5% | +5% |
| Walls with no purpose last | -1% | +1% |
| Placements first when ahead near the end, spreads when behind | +2% | +5% |

**The answer filter** is exact. With the other side able to place a road on squares T, a spread
can only help if, for every square of T, it lands on the square or on a stone of a group the
square would join; anything else leaves that road to be placed, and the child returns a win on
the spot. With two squares in T, no placement can help at all. The search already had no road of
its own by then, and `last_stones()` keeps out the flat count, so this is the same tree less
nodes that lose at once. Selftest plays every move it turns away and requires the road to be
there after it. A copy that turned away every spread failed 47,518 of those checks.

At 2+0.02 on 6x6 with 2 komi, 7 games at once, against the switches off:

| Change | Bench | Result |
|---|---|---|
| The answer filter, a non-regression test at [-20, 5] | 1053668 | **PASSED**, 356 games, +134 -115 =107, **+18.6 +/- 28.6**, pairs [18, 29, 66, 46, 19] |
| Block type: a wall or capstone first on a square the other side can reach, a flat first otherwise | 1518872 | INCONCLUSIVE at the cap, 2000 games, +707 -704 =589, **+0.5 +/- 12.0** |
| Near: +8192 for a flat or capstone that leaves a road to finish, the mask from the ends a node already has | 1370690 | INCONCLUSIVE at the cap, 2000 games, +738 -710 =552, **+4.9 +/- 12.3** |
| Swing: 256 a top for a spread, ours less theirs, before against after | 1776565 | INCONCLUSIVE at the cap, 2000 games, +733 -701 =566, **+5.6 +/- 12.5** |
| Block: +4096 for any placement where the other side's mask is | 1283760 | INCONCLUSIVE at the cap, 2000 games, +717 -691 =592, **+4.5 +/- 12.4** |
| Walls: -4096 for a wall beside nothing of theirs and off their mask | 1471502 | INCONCLUSIVE at the cap, 2000 games, +692 -718 =590, **-4.5 +/- 12.5** |
| End: +4096 to flat placements when ahead, to spreads when behind, with 6 stones or squares left | 1305733 | INCONCLUSIVE at the cap, 2000 games, +730 -724 =546, **+1.0 +/- 12.3** |
| Near, block and swing together | 1879457 | **PASSED**, 1632 games, +627 -535 =470, **+19.6 +/- 13.8**, pairs [83, 139, 310, 171, 113] |

E21 found that past the 8th move, moves that make a threat are 3.7% of the moves and a third of
the cutoffs. Sparing them from pruning and reductions lost, E21 and E36. Sorting them earlier was
untried, and measures about +5. History already learns most of what one static prior says, and
the three together say enough more to pass.

**Three that lost**, against a rebuild of the switches off from the same tree:

| Change | Result |
|---|---|
| Tinue: a prover for forced roads, below. A road the side to move can force is played at once, and the move each depth prefers is set aside if it hands the other side one | **FAILED**, 1550 games, +538 -580 =432, **-9.4 +/- 13.6** |
| Silhouettes: at depth 2 or less off the PV, a spread that leaves the same tops as one already failed low is skipped | **FAILED**, 650 games, +201 -257 =192, **-30.0 +/- 21.1** |
| A leaf whose stand pat would count asks whether the other side has a road by spread, and if so plays only walls and capstones on its lines and spreads that touch them or its road stones | **FAILED**, 522 games, +154 -226 =142, **-48.2 +/- 25.8** |

The prover's attacker plays only moves that leave a road to finish, and its defender only the
answer filter's moves, so its trees are narrow, and anything it leaves out can only make a proof
fail. Selftest checked every proof it found on random games of 3x3 to 6x6 by trying every move
for both sides, and a prover whose defender never spread failed 6,056 of those. On the 150
positions it found no forced road the search had missed, and set aside root moves that handed one
over at plies 68, 75 and 82. Asking again at each depth cost 48% of the search's time, because a
question cut short by its budget remembers nothing; asking each move once cost 3%. The few roads
it finds do not pay for asking at every move.

Spreads that leave the same tops, by line, hops, whose stone ends on each and on the source, were
8.8% of the spreads searched at depth 2 or less off the PV and 11.7% deeper, and such a repeat beat
alpha 0.12% and 0.05% of the time. Skipping them at depth 2 or less took 4.8% off the time, and
lost 30: what a spread buries matters, and a skipped move does not count towards move-count
pruning, which lets later moves in.

The leaf search is E41's -105.5 with the reply set narrowed. Only a wall or capstone on its line
stops a spread among the placements, since it lands on a flat, and only a spread that touches the
line or the road stones can change either. It still cost 19% of the time at depth 11, and lost.
That is the third leaf that looks for the other side's spreads and loses.

Two more went no further than measuring. Whether the side to move has a road by a spread, kept in
the top bit of a table entry's depth, left bench unchanged and moved the time by -2.3% and +0.3% in
two runs: the check after the prunes is no longer a large part of a node. Asking the prover of
every root move, not only the preferred one, was estimated at about 6 ms a move at 2+0.02, a tenth
of the clock, and not built.

**The answer filter and the three priors together**, as staged, bench 1621886 from `make` and
`make release`:

| Match | Result |
|---|---|
| Against the switches off, 2+0.02, [0, 10] | **PASSED**, 940 games, +373 -294 =273, **+29.3 +/- 17.6**, pairs [36, 88, 169, 115, 62] |
| syntaks at 1/4 of 5+0.05, 600 games, nothing else running | +238 -295 =67, **-33 [-60, -6]** |
| E49 again, straight after, the same | +232 -302 =66, -40 [-67, -13], where E49's own run read -17 |
| Topaz at 5+0.05, 200 games, the same | +100 -55 =45, **+79 [+34, +123]** |
| E49 again, the same | +97 -55 =48, +74 [+29, +117], where E49's own run read +103 |

Against E49 run beside it, E50 is 7 and 5 ahead, inside either interval, and E49 itself moved by
23 and 29 since its own run: a gauntlet only compares with one run under the same conditions.
Against syntaks, E50 lost 209 games on flats to E49's 225 and won 152 there to 143, and was above
+1 late in 40 of its losses to 52. It lost 86 by road to 76, 82 of them by spread to 66: about 1.3
standard errors, so a lead and not a finding, but the way E36's more selective search went too.

The other variants are kept behind their switches in `external/build/tak/search-variants-e50.diff`,
with the prover's `tinue.c` and `tinue.h` beside it. `make check` passes.

## E51: a move prior fitted on the games' own moves

**Where the ordering stood.** An instrumented E50, on the 150 positions of E50 at depth 11. The
cutting move's place among the moves tried, at nodes off the PV that cut:

| Depth left | Cuts | 1st | 2nd | 3-4 | 5-8 | 9-16 | 17+ |
|---|---|---|---|---|---|---|---|
| 1 | 2433038 | 81.5% | 8.7% | 7.7% | 1.6% | 0.3% | 0.2% |
| 2 | 950960 | 77.1% | 10.3% | 7.3% | 3.8% | 1.3% | 0.2% |
| 3-4 | 900990 | 82.7% | 8.6% | 5.1% | 2.0% | 1.1% | 0.6% |
| 5+ | 229329 | 86.2% | 6.7% | 4.1% | 1.5% | 0.7% | 0.9% |

At one in 16 of the nodes where move-count pruning stopped, the moves it would have left were
searched anyway: in 11.0% of 113,679, one of them cut. Of those 12,478 moves, 8507 were spreads,
7477 of which won tops, and 3971 placements, 6 of them near squares. 44% sat 17 or more moves past
the limit.

**The prior.** `policy.c` scores a move by a weight for each feature it has, all read the same
under the board's symmetries and from either side: for a placement, its stone by the game's phase,
its ring, a corner, how many of each kind of neighbour it has, whether it is on either side's near
squares, the other side's road squares or either side's ends, and how the flat race stands near
the end; for a spread, its carry, hops, whether it lifts the whole stack, the tops it wins by
phase, the stone on top, what it leaves behind, the tallest of the other side's stacks it covers,
how many near squares and road squares it lands on, a crush, the race and the ring it ends on. 262
weights. `yapper policyfit` fits them as a softmax over each scored ply's legal moves, aimed at the
move the search played, by Adagrad, on half of the 6x6 games of gens 10 and 11 and one game in 16
held out. 9.0M positions, 3 epochs, 5.5 minutes on one thread. The engine's own `policy_logit()` on
the rounded weights scores the held-out games as the fit does:

| Held out, 1.12M positions | Top 1 | Top 3 | Top 8 | Mean rank | Loss |
|---|---|---|---|---|---|
| The fitted prior | 14.4% | 32.6% | 58.7% | 10.42 | 3.2507, uniform 4.5324 |
| E50's hand-set prior | 8.7% | 21.7% | 43.7% | 15.79 | |

The loss moved 0.003 after the first epoch: a weight per feature is all this can learn from any
amount of games. Selftest holds every move's prior unchanged under the eight symmetries and a
colour swap, on random weights; a ring read off the file alone failed 3.6M of those checks.

**In the ordering**, from depth 1 or 2, the prior times a weight in place of E50's hand-set terms,
the bonus for a road square to answer kept. On the 150 positions at depth 11, every weight
searched more nodes and took longer than E50: 5% to 17% and 26% to 43%. The matches say otherwise,
at 2+0.02, [0, 10]:

| Change | Bench | Result |
|---|---|---|
| The prior at 1024 a nat from depth 1, against E50 | 1224480 | **PASSED**, 608 games, +262 -188 =158, **+42.5 +/- 22.0**, pairs [19, 53, 115, 69, 48] |
| 2048 a nat, against 1024 | 1319817 | Stopped at 834 games as neutral, +298 -304 =232, **-2.5 +/- 19.1** |
| 512 a nat, against 1024 | 1316764 | **FAILED**, 582 games, +180 -244 =158, **-38.4 +/- 23.4** |
| From depth 2, with E50's ordering at depth 1, against 1024 from depth 1 | 1614296 | **PASSED**, 1612 games, +613 -520 =479, **+20.1 +/- 14.0**, pairs [77, 163, 264, 194, 108] |

A tree that takes longer to reach a depth was the stronger one: what the prior changes is which
moves the pruning and the reductions keep. At depth 1, where four interior nodes in five are, a
prior for every move costs more than it gives, and E50's terms there are the better trade.

**In the pruning**, on the prior from depth 2, against it:

| Change | Bench | Result |
|---|---|---|
| Spare: where move-count pruning stops, the moves left within half a nat of the node's best prior are still searched | 1514873 | INCONCLUSIVE at the cap, 2000 games, +711 -690 =599, **+3.6 +/- 12.4** |
| Floor: at depth 2 off the PV, after one move, a move six nats below the node's best prior is skipped | 1617786 | INCONCLUSIVE at the cap, 2000 games, +725 -713 =562, **+2.1 +/- 12.4** |

Neither is kept. With the prior in the order, the moves the pruning leaves are already the ones it
rates least, and asking it again when the pruning stops adds nothing measurable.

**As staged**, the prior from depth 2 at 1024 a nat, bench 1614296 from `make` and `make release`:

| Match | Result |
|---|---|
| syntaks at 1/4 of 5+0.05, 600 games, nothing else running | +234 -296 =70, **-36 [-62, -9]** |
| E50 again, straight after, the same | +212 -302 =86, -52 [-79, -25], where E50's own run read -33 |
| Topaz at 5+0.05, 200 games, the same | +122 -56 =22, **+119 [+68, +168]** |
| E50 again, the same | +92 -59 =49, +57 [+13, +101], where E50's own run read +79 |

16 and 62 ahead of E50 run beside it, about the 60 that the two passes add up to in self-play.
Against syntaks it lost 75 games by road to E50's 82, 71 of them by spread to 79, and won 152 on
flats to 130.

The prior was fitted on 6x6 alone and plays every size; no other size has been played with it. The
variants are kept in `external/build/pol/search-variants-e51.diff`.

## E52: the move prior as a network, and history halved each search

**Where E51's prior stood.** On 231k held-out 6x6 positions of gens 10-11, 99.3 legal moves each,
22.6 placements and 76.7 spreads. The searched move was a spread 42.7% of the time, and that was
where the prior was weakest:

| Target | Share | Top 1 | Mean rank |
|---|---|---|---|
| Flat | 48.5% | 17.5% | 5.8 |
| Wall | 7.4% | 10.5% | 15.3 |
| Capstone | 1.4% | 41.2% | 7.6 |
| Spread | 42.7% | 11.0% | 14.7 |

It cost 17 ns a node and 20 ns a move, 2.0 us a position. On 150 held-out positions searched to
1M nodes, half the nodes that reach the move loop build a list; a list costs 0.6 us at depth 1 with
E50's hand-set terms and 1.9 us from depth 2, 12.5% of the search's time.

**Capacity.** A fitter that reads every position into memory on all threads and fits minibatches by
Adam made a fit 18 seconds, on 2.25M positions (one game in 8 of gens 10-11) and 281k held out.
Added to E51's 262 features, one group at a time, in its linear form:

| Linear, held out | Loss | Top 1 | Mean rank |
|---|---|---|---|
| E51's features | 3.249 | 14.4% | 10.41 |
| + how many placements each side's best road through the square needs | 3.111 | 16.6% | 9.47 |
| + where the last move was: on, beside, two away | 3.180 | 16.3% | 9.87 |
| + the line of road stones through it, ours and theirs it cuts | 3.224 | 15.0% | 10.21 |
| + how a spread lands: stones dropped last, landings on empty, ours, theirs, height, ours carried | 3.231 | 14.5% | 10.17 |
| + ten square classes | 3.246 | 14.4% | 10.36 |
| All five | 3.017 | 18.5% | 8.70 |

Then a hidden layer of clipped units beside the linear term, the position's own features (phase,
race, each side's road distance, lead, capstones in hand, empty squares) summed into every move's
units:

| Hidden layer | Loss |
|---|---|
| E51's features, 16 units | 3.109 |
| All five groups, 16 units | 2.836 |
| + the position's features | 2.829 |
| 8 / 32 / 64 units | 2.851 / 2.814 / 2.804 |
| 16 units, + our own last move, + the last move's kind | 2.804 |

Squared activation and 8 epochs fitted no better. Taking one group out of the 16-unit fit cost
0.067 for the last move, 0.061 for the road distance, 0.022 for the spread's landing, 0.018 for the
lines, 0.011 for the classes and 0.006 for the position. Small features that always come together,
crossed into one (a placement's five road flags by stone and phase, a spread's landing counts, its
hops by its last drop, the last two moves with the last one's kind), fitted slightly better and
read 15% fewer features. Rings and corners are subsumed by the classes and went.

**As staged**, `policy.c` is 1314 features, each a row of 16 lanes: 15 clipped units and a linear
lane, in 16 bits at 128 a unit. Fitted on 6x6 gens 10-11, one game in 8, 4 epochs: held-out loss
2.7987, and the engine's own integer prior 2.7990, top 1 21.9%, top 3 44.8%, top 8 71.6%, mean
rank 7.36. It was never fitted on the other sizes:

| Held out | E52 | E51 | E52 fitted on every size |
|---|---|---|---|
| 5x5 | 2.540 | 2.946 | 2.535 |
| 6x6 | 2.778 | 3.234 | 2.780 |
| 7x7 | 3.166 | 3.560 | 3.058 |
| 8x8 | 3.505 | 3.815 | 3.313 |

The fit on every size added gen 11's 5x5, 7x7 and 8x8 and has not played.

**Cost.** Read naively the features took 40 ns of the 47 a move, the road distance 14 of them and
185 ns a node. Every step below left every logit the same, checked by a checksum over all held-out
moves and by bench:

- The road distance as bitboards: for each side and edge, what k placements reach, flooding at
  each level only from what it added, then the squares within 0, 1 and 2 of the side's best as
  three sets a node, so a move's distance is three bit tests.
- Both sides' eight edges flooded at once in one 8-lane GCC vector: the node's context 38% less.
- A node's moves scored at once, `policy_logits()`, with what they share summed once: a
  placement's square (10.9 squares for 22.9 placements), a spread's source (12.2) and carry
  (17.5), the squares a stack's spread lands on, kept per source and direction and hops (14.9 for
  48.9 spreads), and a single stone's step, which depends only on where it lands (19.8 for 27.5).

On a quiet machine the prior costs 2.7 us a position against E51's 2.0, a list from depth 2 3.85
us against 1.92, and the order 24.1% of the search's time against 16.7%. Bench nps fell from 2.13M
to 1.98M, 0.93 times. Selftest holds scoring at once equal to scoring each move alone, and every
prior unchanged under the eight symmetries and a colour swap, now with the last two moves turned
with the board, on random weights.

**In the tree.** At cuts by a move from the list at depth 2 or more, 150 positions to 300k nodes,
each cleared before its search, the cutting move's rank:

| Ranked by | First | Top 2 | Top 4 |
|---|---|---|---|
| E52's prior alone | 32.0% | 48.0% | 66.1% |
| E51's prior alone | 22.1% | 35.3% | 53.0% |
| History alone | 35.6% | 50.1% | 64.1% |
| The search's order with E52 | 53.5% | 70.4% | 85.6% |
| The search's order with E51, in its own tree | 52.0% | 68.6% | 83.9% |

On the same tree, history with E52's prior at 1024 a nat put the cut first 53.5%, with E51's 47.4%,
both best at 1024 to 2048. History already holds much of what the better prior knows, and the tree
adapts to whichever order explores it. E52's logits spread 1.63 times E51's, a standard deviation of
3.19 nats to 1.96. Weighing the prior up for moves whose history is near zero changed nothing.

**In play**, 2+0.02, [0, 10], against E51 unless said:

| Change | Bench | Result |
|---|---|---|
| c1: the network prior, a move at a time | 1493414 | **FAILED**, 916 games, -19.7 +/- 17.8 |
| c2a: the same, a node's moves at once | 1493414 | INCONCLUSIVE at the cap, 2000 games, +0.3 +/- 12.2 |
| c2b: c2a at 640 a nat | 1462328 | **FAILED**, 448 games, -51.6 +/- 26.4 |
| d1: c2a, a ply more reduction for moves 4 nats below the best prior, a ply less within 1 | 1543852 | **FAILED**, 1468 games, -13.3 +/- 15.4 |
| d2: d1's more reduction only | 1269633 | **FAILED**, 902 games, -20.8 +/- 18.1 |
| d3: c2a from depth 3, E51's prior at depth 2 | 1364646 | **FAILED**, 1638 games, -10.0 +/- 13.9 |
| h1: c2a with history and replies halved at the start of each search, against c2a | 1493414 | **PASSED**, 1218 games, **+26.0 +/- 16.4** |
| c3: the staged features and fit, at 1024 a nat | 1465868 | INCONCLUSIVE at the cap, 2000 games, -0.7 +/- 12.3 |
| h0: E51 with history halved | 1614296 | **FAILED**, 1798 games, -9.3 +/- 13.6 |
| h3: c3 with history halved | 1465868 | INCONCLUSIVE at the cap, 2000 games, +10.9 +/- 12.5 |
| h4: h3 at 1536 a nat | 1250165 | **PASSED**, 1002 games, **+28.1 +/- 17.3**, pairs [44, 81, 199, 104, 73] |

History carried from earlier moves at full weight before this, cleared only by `teinewgame`, a
komi change, bench and datagen. Halving it at each search lets the prior order a new position until
the search has evidence of its own, which pays with this prior and costs 9 with E51's. Bench clears
history before every position, so it cannot see the change. The heavier weight followed probes with
history warm, every own ply of a game searched in turn, where 1536 to 2048 ordered best.

Committed: h4, bench 1250165 from `make` and `make release`, binary external/baselines/e52.exe.
The fitter is `yapper policyfit` with threads, DATA.md. Its gauntlets are in E53. Not yet run: the
fit on every size. The work copy, the probes and the candidates are in external/build/pa, pc, pd,
pf and ph.

## E53: a review without the history, and stronger reductions

**How the changes were found.** A subagent read `src/` and the rules but not this file, STATUS.md
or ARCHITECTURE.md, so that what earlier experiments concluded could not steer it. Nine of its
suggestions were built, each one change on E52. Two of them are Tak's own, r1 and r2, and the rest
are generic search and time knobs. The one defect it found was real: a road to answer skips the
moves that cannot stop it, and history still penalised them as if they had failed (r4).

**Against E52**, 2+0.02, [0, 10]:

| Change | Bench | Result |
|---|---|---|
| r1: a side that ends the game on the count, by a flat on its last stone or on the last empty square, scores the win at once in search and quiescence | 1248872 | INCONCLUSIVE at the cap, 2000 games, +728 -712 =560, +2.8 +/- 12.3, pairs [113, 190, 379, 204, 114] |
| r2: r1, and no reverse futility, null move or move-count pruning while the side to move is on its last stones, against r1 | 1247270 | **FAILED**, 422 games, +120 -181 =121, -50.6 +/- 26.0, pairs [31, 56, 81, 29, 14] |
| r3: no null move | 1232932 | INCONCLUSIVE at the cap, 2000 games, +744 -714 =542, +5.2 +/- 12.5, pairs [114, 199, 348, 221, 118] |
| r4: history spares the moves a road answer skipped | 1273229 | INCONCLUSIVE at the cap, 2000 games, +703 -699 =598, +0.7 +/- 12.3, pairs [111, 212, 343, 230, 104] |
| r5: the stand pat 50 lower when the other side can finish a road by a spread | 1290195 | **FAILED**, 1078 games, +365 -426 =287, -19.7 +/- 17.7, pairs [78, 125, 182, 88, 66] |
| r6: a quarter more of the clock a move | 1250165 | INCONCLUSIVE at the cap, 2000 games, +763 -669 =568, +16.3 +/- 12.3, pairs [92, 200, 364, 210, 134] |
| r7: the killers moved two plies toward the root at each search | 1250165 | **FAILED**, 1596 games, +564 -614 =418, -10.9 +/- 14.3, pairs [101, 183, 281, 131, 102] |
| r8: reductions `/ 1.6`, for `/ 2.0` | 1060614 | INCONCLUSIVE at the cap, 2000 games, +754 -671 =575, +14.4 +/- 12.4, pairs [103, 181, 378, 206, 132] |
| r9: at the first leaf ply with no road to answer, spreads that win two tops or more are searched | 1388465 | INCONCLUSIVE at the cap, 2000 games, +721 -731 =548, -1.7 +/- 12.4, pairs [117, 195, 387, 183, 118] |

r6 and r8 ended with their intervals above zero, so each ran again from nothing, with another
opening order (`--seed 2`) and a cap of 4000:

| Again | Result |
|---|---|
| r8 | **PASSED**, 694 games, +291 -206 =197, **+42.8 +/- 22.0**, pairs [31, 59, 111, 86, 60] |
| r6 | INCONCLUSIVE at the cap, 4000 games, +1456 -1404 =1140, +4.5 +/- 8.7, pairs [231, 366, 749, 428, 226] |

r8 passed on its second run, which is a second chance to pass, so the size to believe is the two
runs together: 2694 games, **+21.7 +/- 10.8**. r6's two runs make 6000 games at +8.5 +/- 7.1,
which [0, 10] cannot pass at the cap. E42 found `/ 1.75` neutral against F1, -1.2 +/- 12.9. E52's
prior has come since, and a guess, not measured, is that a better order leaves the late moves less
often best, so reducing them harder costs less. Bench fell 15%, to 1060614.

In r1's 2000 games one was lost on time. The engine averaged 0.06 s a move on the 0.02 increment
until its clock sat near the 20 ms it keeps back, and then one slow reply flagged. Nothing in r1
touches the clock, and older match logs hold the same kind of loss.

**As staged**, r8, bench 1060614 from `make` and `make release`, binary
external/baselines/e53.exe, against E52 run beside it:

| Match | Result |
|---|---|
| syntaks at 1/4 of 5+0.05, 600 games, nothing else running | +285 -245 =70, **+23 [-3, +49]** |
| E52 again, straight after, the same | +289 -226 =85, +36 [+10, +63], where E52's own run read -27 |
| Topaz at 5+0.05, 200 games, the same | +121 -47 =32, **+134 [+85, +182]** |
| E52 again, the same | +119 -35 =46, +155 [+107, +201], where E52's own run read +143 |

13 and 21 behind E52 run beside it, both inside either interval and both the other way from
self-play: against other engines the gain is not seen yet. E52 itself moved 63 against syntaks
between the afternoon and the evening of one day, so only a run beside it compares.

E52's own gauntlets, that afternoon, read +238 -285 =77, -27 [-53, +0] against syntaks at a
quarter and +119 -41 =39, +143 [+94, +190] against Topaz over 199 games, with E51 straight after
at +236 -290 =74, -31 [-58, -4] and +120 -47 =33, +132 [+83, +180]: E52 4 and 11 ahead. The
variants are in external/build/rv, the work notes in external/build/pa/notes.md.

## E54: every tunable in one list, and a tuner

No change to play. The 45 numbers the search plays by, its margins and depths, reductions,
singular extension, aspiration, history, the prior's weight and depth, the hand-set order a ply
from the leaves, the evaluation's price for a road threat and the clock, are each a line in
`src/tune.h`: `X(name, default, min, max)`. A normal build makes them enum constants; `make
TUNE=on` makes them variables and TEI spin options. Where a value wanted finer steps for a tuner,
its units were chosen to give the old integer arithmetic exactly: reductions as hundredths
divided out in floating point, which are the same doubles as 0.5 and 1.6, the singular margin in
sixteenths a ply, and move-count pruning in quarters. `tools/tune.py` is SPSA on fishtest's
schedule over match.py's referee, one pair an iteration, with workers that do not wait for each
other. Nothing has been tuned.

| Check | Result |
|---|---|
| bench, `make`, `make release`, `make TUNE=on` | 1060614 each, as before |
| `setoption name LmrDivisor value 200` in a fresh tune build | 1250165, E52's bench, before E53's `/ 1.6` |
| Speed, five benches each, alternated | old 1.900 M nps, `make` 1.902 M, `make TUNE=on` 1.846 M |
| 60 pairs at 2000 nodes, four at once | played, state and history written |
| 400 pairs at 10,000 nodes, killed at 21 and resumed | 400 pairs, one history row each |
| 16 pairs at 1+0.01, the clock's tunables | no time losses |

**Found on the way.** A bench in a process that has already searched reads 974794, not 1060614:
only the first position differs, and only on the first search a process makes. `policy_context()`
reads the network's bias before `rows_now()` installs the compiled network, so the first prior a
process computes has no bias. Every bench since E52 counts it, and so does the first search of
every engine in a match. Reading the bias after the install gives 974794 on every pass. It moves
bench, so it is left for a change of its own.

## E55: quiet spreads pruned by their own count

The night of 2026-11-06, five ideas from Tak's own structure were built and tested side by side,
E55 to E60. This is the first: a tree that is wide only where Tak is tactical. E21 found that
moves past the 32nd were two thirds of the work and that cutting them all gained nothing, and E51
that the rare late moves which do cut are three in five spreads that win tops, with placements
most of the rest. So a *quiet spread*, one that wins no tops and lands on no square where a
placement would leave either side a road to finish, is skipped after `(8 + 2 d^2) / 4` moves at
depth 10 and below, twice that when improving, while placements and the other spreads go on to
the usual move-count limit. A skipped move still counts towards the limits, since E50's
silhouettes showed that skips which do not let later moves in. The *gate* applies it only at
nodes where neither side is within two placements of a road, where the rare late move that
matters, a defence against a road, cannot exist. Each knob is a tunable: `QuietDepth`,
`QuietBase`, `QuietSlope`, `QuietDanger`, `QuietReduce`, `FutilityDepth`, `FutilityMargin`.

Measured first on bench: road-free nodes are 84% of interior nodes, 176,543 of 209,632, so the
gate is not what limits this. With it, only 15,145 quiet spreads were skipped in 1.07M nodes: at
depth 1 and 2 the move-count limit already stops before the quiet spreads, which the order puts
last, and deeper nodes are few.

Against E54 (master, bench 1060614), 2+0.02, [0, 10], 7 games at once:

| Variant | Bench | Result |
|---|---|---|
| b: the gate off, quiet spreads pruned everywhere | 1004912 | **FAILED**, 1048 games, +339 -379 =330, **-13.3 +/- 16.9**, pairs [60, 129, 176, 109, 50] |
| a: with the gate, on a quiet machine | 1074788 | INCONCLUSIVE at the cap, 2000 games, +695 -691 =614, **+0.7 +/- 12.4**, pairs [114, 204, 360, 208, 114] |
| d: a, and futility to depth 4: a quiet spread or a placement off those squares is skipped when the evaluation plus 150 a ply is still below alpha | 1041602 | **FAILED**, 1880 games, +648 -688 =544, **-7.4 +/- 12.6**, pairs [118, 184, 345, 206, 87] |
| c: a, and quiet spreads reduced a ply more | 1081948 | **FAILED**, 762 games, +235 -292 =235, **-26.0 +/- 20.0**, pairs [56, 84, 131, 81, 29] |

Pruning the quiet spreads everywhere lost, as did reducing them more and the futility margin;
the gate keeps the pruning away from the nodes where it could cost a defence, and there it barely
prunes at all, and is neutral. The quiet spreads are not where the tree's width is: by the order
they are already last, and E42's move count already stops before them below depth 6. What is
left is the same lesson as E21 and E36: the spreads the search still reaches are the ones it
needs.

A first run of `a` read INCONCLUSIVE at the cap, +8.9 +/- 14.0 at 1648 games, and is void: 368 of
its 2000 games were lost on time, 185 by one side and 183 by the other, because the cutoff logger
of E59 and the prototype of E58 shared the machine with it. `b` had none. TESTING.md says to run
nothing beside a match, and the `endings` line of a match's log is where that shows; the rest of
the night's matches ran one stage at a time with the heavy work between them.

## E56: history by the prior's features

Whole-move history was the largest search gain, +121.7 in E40, and halving it so the prior leads
gave +26 more, E52: within a game the search learns what the fitted prior cannot know. But a
16-bit key means a spread earns its reputation on every square separately. Here each of the
prior's 1314 features has a history entry of its own, by side: on a cutoff from a node's list,
the cutting move's features earn the bonus and the tried moves' features the malus, with the
same gravity as history and a limit of 2048 an entry, and a move's order adds the sum over its
features. `policy_logits_history()` sums the entries over the same shared parts that the prior's
rows are summed over, so the order costs one more lane; the updates cost `policy_features()` for
each tried move at those cutoffs. Halved at the start of every search as history is. Bench
1012552, and about 10% slower on the bench, alternated with master under load.

Against E54, 2+0.02, [0, 10]: **FAILED**, 378 games, +106 -176 =96, **-65.1 +/- 29.5**, pairs
[39, 43, 68, 27, 12], 4 of them lost on time. Far more than the speed costs. The flaw is in how
the malus lands: a feature that twenty tried moves share sinks twenty times at a cutoff for the
once it rises when such a move cuts, so the features that placements share sink furthest and the
order drifts towards the spreads with rare features. `e56b` shares one malus over the tried
moves, `-bonus * 2 / (i + 1)` each, bench 1015544: **FAILED** too, 842 games, +268 -327 =247,
**-24.4 +/- 19.4**, pairs [62, 95, 142, 84, 38]. Better by 40 and still well below zero. A
move's sum over its features also grows with how many it has, which favours spreads over
placements, and the 10% of speed is there either way. History by the whole move, with the prior
for what it has not seen, is the better division of labour; dropped.

## E57: roads and reach as inputs to the evaluation's head

The network is a sum of per-square templates, squared and pooled, so it cannot compute
connectivity. Four exact quantities now reach the head beside the lead, reserves and komi: each
side's fewest placements to a road, from the policy's flood, and how many empty squares finish
one at that distance, up to 8 (`NN_TAK_INPUTS`, `policy_road_summary()`). The head's skip rows
widen from 3 to 7 (`NN_SKIP_INPUTS`), a `net.h` carries `NET_SKIP_INPUTS`, the trainer reads the
inputs through `eval_net_inputs()` as the engine does, and selftest holds the evaluation to the
eight symmetries and the colour swap with random weights on the new rows: 987,124,428 checks, 0
failures. The flood runs at every evaluated node: bench nodes unchanged with the new rows at
zero, and the bench 15% slower, 1.55M against 1.31M nps alternated under load.

Fits, each beside a control of the same recipe without the inputs:

| Fit | Control | With the inputs |
|---|---|---|
| E49's warm recipe again, 2 epochs at 0.0005 on all games, 6x6 gen 11 held out | 0.415905 | 0.415704 |
| The same, 6x6 gen 10 | 0.419801 | 0.419597 |
| The same, 8x8 gen 11 | 0.504538 | 0.504112 |
| From nothing on 6x6 gens 10-11, 14.7M positions, 5 epochs, held out against the target | 0.494441 | **0.492990** |
| The same, against results | 0.419360 | **0.416874** |
| The same, 6x6 gen 10 | 0.421626 | 0.419325 |
| The same, 6x6 gen 11 | 0.416686 | 0.413983 |
| Warm at 0.002 for 3 epochs, against results | 0.458833 | 0.458823 |
| The same, 6x6 gen 11 | 0.415905 at 0.0005 | 0.415956 |

Learned from nothing the inputs are worth about 0.0025 against results, two and a half times a
seed's spread; a warm fine-tune from zero rows never learns to use them at either rate, and the
higher rate only disturbs a converged network. By E42's rule 0.0025 is about 25 at equal nodes,
against about 20 to 25 lost to the flood's cost: a wash unless the flood gets cheaper. So two
networks were fitted from nothing on all the games with E48's 15-epoch recipe, one with the
inputs and one without, to be played against each other so that the inputs are measured and not
the lineage:

| From nothing, all games, 15 epochs, against results | Control | With the inputs |
|---|---|---|
| All held out | 0.459165 | 0.459313 |
| 6x6 gen 11 | 0.416171 | 0.416575 |
| 6x6 gen 10 | 0.420054 | 0.419991 |
| 7x7 gen 11 | 0.463586 | 0.462881 |
| 8x8 gen 11 | 0.507679 | 0.507512 |

Nothing: every difference is inside a seed's spread. Given 254M positions and 15 epochs, the
filters learn what the inputs say by themselves, and the 14.7M-position fit had only found a
shortcut. The match was not played, since it could only measure the flood's cost. The idea
stands only in a form that costs nothing, such as a bucket the search already knows the key of,
and the e57 build, its fits and the flood are in `external/build/e57`.

## E58: a local feature-map network, as a prototype

Each square gets a hidden vector from a kernel over the 5x5 window around it: an occupied
neighbour adds the row of its token, as the viewer's own or the other side's, an empty neighbour
the empty row and a square off the board the off-board row. The squares' clipped squares are
pooled per channel in each side's view, 64 channels a view, and the engine's head reads the 128
pools with the lead, reserves and komi, as it reads the pools now. 947,424 parameters.
`external/build/e58/proto.c` fits it on the CPU with Adam, the trainer's batch, rate schedule
and lambda, on the same 14.7M positions and the same held-out games as the control, which is the
engine's own network fitted from nothing by `nntrain` on those files for the same 5 epochs.
Nothing ties the kernel under the board's symmetries here: this measures capacity.

| Epoch | Control, held out / against results | Feature map |
|---|---|---|
| 1 | 0.497270 / 0.427063 | 0.495780 / 0.424536 |
| 2 | 0.494831 / 0.421339 | 0.493131 / 0.419164 |
| 3 | 0.494526 / 0.420205 | 0.491777 / 0.416126 |
| 4 | 0.494449 / 0.419392 | 0.491561 / 0.415850 |
| 5, the control's weights averaged | 0.494441 / 0.419360 | **0.491422 / 0.415588** |

Locality alone is worth 0.0030 against the target and 0.0038 against results, more than the
head gave in E48. An engine version must tie the kernel under the eight symmetries, which at
equal cost leaves far fewer pooled features: `proto_tied.c` fits that, F base filters each seen
through the eight orientations of the window, 8F units a square, pooled over squares and
orientations to F pools a view, so turning the board cannot change the score. The same games,
epochs and recipe, 4 threads beside the gen 12 datagen:

| Epoch | Control | Untied, 64 channels, 128 pools | Tied, F 16, 128 units a square, 32 pools | Tied, F 8, 64 units a square, 16 pools |
|---|---|---|---|---|
| 1 | 0.497270 / 0.427063 | 0.495780 / 0.424536 | 0.497847 / 0.429348 | 0.494089 / 0.422553 |
| 3 | 0.494526 / 0.420205 | 0.491777 / 0.416126 | 0.491713 / 0.417898 | 0.489160 / 0.413202 |
| 5 | 0.494441 / 0.419360 | 0.491422 / 0.415588 | 0.490807 / 0.416761 | **0.488298 / 0.412087** |

The tied networks, with the symmetries built in and a quarter or an eighth of the pooled
features, beat the engine's own architecture, and the smaller one beats everything: F 8 is
**0.0061 better against the target and 0.0073 against results** than the control, 123,000
parameters against the control's 2.4M, which on 14.7M positions is the difference between
learning and memorising. The sharing across translations and orientations is where the capacity
is, and there is no symmetry tax to speak of. By E42's rule 0.007 is about 70 at equal nodes,
more than E44's two views. What it would cost in play at F 8: a changed square touches 25
squares' vectors of 64 units, 1600 adds against today's 1024, the frame is 36 squares by 64
units by two views, 9 KB against 2 KB, and the pooling runs over 4608 units against 1024;
against that, the prior could be read off the same accumulator for a few hundred cycles and run
at depth 1, where E51 found it too dear. The prototype has no weight averaging and the control
has, which flatters the control if anything. Not measured: whether the gain holds on all 254M
positions, where E57's did not, and what the right F is there; the untied run suggests that more
width is not what the data wants.

## E59: the prior fitted on the search's own cutoffs

The prior is fitted on the moves the search chose at the root, and read in the tree, where its
job is to find the refutation. `yapper cutlog` in `external/build/e59` searches one position in
20 of the 6x6 gen 10 and 11 games at 20,000 nodes and records one in 32 of the cutoffs by a
move from a node's list where the prior orders, each as a game in docs/DATA.md's format: the
game's moves to the position, then the search's path to the node, unscored, and the cutting move
scored, so `policyfit` fits it as it fits a played move. The records read as games cut off at the
ply limit; takref accepts every move. Six files were logged before the SPRTs needed the machine:
184,217 searches, 1,334,407 cutoffs, 310 MB. Fitted with `policyfit`'s recipe, every record, 4
epochs: held out 1.25M positions, loss 2.0927, **top 1 37.4%**, top 3 65.6%, top 8 88.0%, mean
rank 4.05, and the engine's own prior on the rounded weights 2.0930. E52's prior predicted the
root's choice first 21.9% of the time; a cutoff is an easier target, since the order that found
it is in the data. Built in place of E52's prior, bench 1195823. Against E54, 2+0.02, [0, 10]:
**FAILED**, 1836 games, +623 -665 =548, **-7.9 +/- 13.0**, pairs [114, 192, 331, 184, 97].

A prior that predicts the cutoffs of the old order better does not order better: what it learned
is largely the old order itself, the first move that happened to reach beta, and the root's
choice carries something the cutoffs do not. Fitting on both at once, or on cutoffs recorded
with the order scrambled, was not tried.

## E60: a generation from the opponents' openings

All training data is self-play from random plies, and E37 noted the limit: it only adds the
structures the engine's own play reaches. `tools/mkopenings.py` takes the games against syntaks
and Topaz in `external/games`, 19,663 of them, and writes the first 10 to 30 plies of each, every
4, as a book of 111,258 openings; `yapper datagen` plays a line of the book in place of the
random plies, the book plies unscored as random plies are, and the format is unchanged. Gen 12:
50,000 games of 6x6 at 20,000 nodes from E54's search and E49's network, on 11 jobs beside the
prototypes, 3.7 games a second, 4.8M positions; takref replayed 250 with no failures. They read
unlike self-play from random plies: a median of 98 plies to gen 11's 93, roads end 5.9% of them
to 8%, and **22.8% are drawn** to 13%, since a position syntaks or Topaz reached by ply 10 to 30
is a level one, and white scores 47.8%.

E49's warm recipe again, 2 epochs at 0.0005, with gen 11 and gen 12 each listed four times:

| Held out, against results | E49 refitted the same way without gen 12 | With gen 12 |
|---|---|---|
| 6x6 gen 11 | 0.415905 | **0.413993** |
| 6x6 gen 10 | 0.419801 | **0.418240** |
| 7x7 gen 11 | 0.462945 | 0.462982 |
| 8x8 gen 11 | 0.504538 | 0.504712 |
| 6x6 gen 12 | | 0.489052 |

A fifth as many games as gen 11 moved 6x6's older groups by 0.0016 to 0.0019, about what gen 11
itself moved gen 10 in E49, and the other sizes not at all, as they had none of it. The engine
reads within 0.50 of the fit on average, 2 at worst. Bench 1301784. Against E54, 2+0.02, [0, 10]:
INCONCLUSIVE at the cap, 2000 games, +750 -681 =569, **+12.0 +/- 12.5**, pairs [104, 201, 348,
216, 131], no time losses. The same shape as the data steps before it, E42's +11.8 and E49's
+23.4, from a fifth of gen 11's games: a source worth drawing on in the next generation, mixed
with self-play from random plies so the roads do not go the way of E17's gen 2.

## E61: where a node's time goes, and where the network and the prior fall short

The user's view after E55 to E60: search changes keep failing because the evaluation and the
prior are not good enough yet for a sharper search to trust, so the architecture is where to look.
Everything here is measured on E54's build, master at bench 1060614, from an instrumented copy
in `external/build/diag` (`yapper diag search | value | policy | depth`, under `-DDIAG`, and
`-DDIAG_TIME` for cycle counters). Its three builds bench 1060614 like master; the counters cost
11% of the speed.

**Time.** 300 positions from gen 11's held-out 6x6 games, every 7th scored ply from the 12th,
each searched to 200,000 nodes from an empty table: 2787 cycles a node with the counters.

| Part | Share of the search | Cycles a node |
|---|---|---|
| The network: bringing the accumulator up to date | 19.4% | 540 |
| The network: scoring it, pooling and head | 19.9% | 555 |
| The prior's network, `policy_logits()` | 16.6% | 461 |
| The prior's context | 0.8% | 23 |
| The rest of the order: history, hand order | 4.4% | 123 |
| Picking the next move | 5.1% | 142 |
| Road ends, gaps and placements | 8.9% | 247 |
| Roads by spread | 4.6% | 129 |
| Make and unmake | 4.8% | 134 |
| Table 1.4%, movegen 1.0%, legality 0.5%, road answers 0.1% | 3.0% | 86 |
| Everything else | 12.5% | |

The two networks take 57% of the search. 86% of nodes evaluate, at 628 cycles to update and 645
to score. A list scored by the prior costs **14,600 cycles for 89.5 moves, 163 a move**, as much
as 11 evaluations; 2.0M lists had the prior and 2.4M, a ply from the leaves, the hand order.

**The order.** 78.4% of cuts come on the first move searched. Killers make 60.3% of all cuts, the
table move 14.4% and the list 25.3%. When the cut comes from the list, after the table move and
the killers have failed, it is the list's first move far less often:

| A cut from the list, at depth 2 to 4: ranked first by | Share |
|---|---|
| The prior alone | 33% to 35% |
| History alone | 29% to 32% (17% to 20% of cut moves have no history at all) |
| History plus prior, as the search orders | **47% to 49%** |

Null move cut on 1.4% of 1.13M tries, reverse futility returned at 21.0M of the 36M interior
nodes, and 1.0% of reduced moves were searched again. A node that refutes nothing searched 55
moves at depth 4 and 78 at 5 and 6. Each iteration took 1.9 to 2.3 times the one before up to
depth 9, where E42 put syntaks at 1.5.

**The prior's accuracy**, against the move the search chose, on half of gen 11's held-out games:

| Held out | Plies | Top 1 | Top 3 | Top 5 | Top 10 | Mean rank |
|---|---|---|---|---|---|---|
| 5x5 | 41,001 | 24.5% | 50.0% | 65.1% | 84.1% | 4.6 |
| 6x6 | 258,246 | **21.6%** | 44.5% | 58.2% | 77.2% | 6.4 |
| 7x7 | 155,785 | 17.9% | 37.4% | 49.6% | 67.8% | 9.3 |
| 8x8 | 148,304 | **14.4%** | 30.8% | 41.5% | 58.5% | 13.3 |
| Flats, all sizes | 297,674 | 20.7% | 46.8% | 62.2% | 81.6% | 5.6 |
| Walls | 39,392 | 10.0% | 26.4% | 38.5% | 58.7% | 12.8 |
| Spreads | 254,648 | 18.4% | 33.5% | 43.2% | 60.2% | 11.6 |

Those games are the ones the network holds out, which policyfit fits on; on the games policyfit
holds out the prior reads the same, 21.7% top 1 on 6x6 and 14.6% on 8x8, so it does not overfit.

**Where the network falls short of the search**, on the 225,948 positions of half of gen 11's
held-out 6x6 games that a fit reads: the network scores 0.4163 against results and the stored
20,000-node search 0.3918, 105 hundredths apart on average, 160 rms. By kind of position, the gap
between the two:

| Position | Fewest | | | | Most |
|---|---|---|---|---|---|
| Tallest stack, 1 to 7+ | 0.0054 | 0.0133 | 0.0203 | 0.0297 | **0.0495** |
| Stacks of 3 or more, 0 to 8+ | 0.0096 | 0.0151 | 0.0238 | 0.0380 | **0.0740** |
| Walls on the board, 0 to 8+ | 0.0112 | 0.0132 | 0.0213 | 0.0353 | **0.0529** |
| Tops the best spread wins for the side to move, 1 to 4+ | 0.0176 | 0.0328 | 0.0340 | | **0.0485** |
| Bucket, the start to the end | 0.0100 | 0.0188 | 0.0248 | 0.0342 | **0.0767** |

Fewest placements to a road do not sort the gap: 0.012 to 0.028 at distances 2 to 5, and 0.030
where neither side has a road within six, which are the crowded boards. The network is also
shrunk towards level: 46 hundredths above the search when 7 or more half flats behind, and 50
below it when as far ahead. The gap grows with what a stack can do to its neighbours and along
its lines, which is what a sum of per-square templates cannot see: E43 found every unit weighs a
square's token alone, and E57 that given the data the templates learn road distance by
themselves.

**What search adds to the network**, on 1200 of those positions, each searched from an empty
table to a fixed depth:

| Depth | Static | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | Stored 20k |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Against results | 0.4365 | 0.4347 | 0.4269 | 0.4232 | 0.4193 | 0.4162 | 0.4125 | 0.4078 | 0.4060 | 0.4010 | 0.3973 | 0.4064 |

A ply is worth 0.002 to 0.005 here, and the second ply most, 0.0078: the reply.

**The network has stopped learning, and its shape is not why.** E57's control, E48's recipe fitted
from nothing on all 254M positions for 15 epochs, held out 0.4609 against results after the first
epoch, 0.4599 after the second, and 0.4592 after the fifteenth, while its fit loss fell from 0.4987
to 0.4914. More epochs, inputs that say where the roads are (E57), 256 filters (E42) and buckets
(E45) all land within a seed of it. On 14.7M positions it overfits outright, 0.4816 fitted against
0.4944 held out, where E58's tied feature map, with a twentieth of the parameters, fitted 0.4870 to
0.4883. That read as the shape being the limit, so the shapes were fitted on every 6x6 game.

A trainer for the feature maps on the GPU, `external/build/arch/gproto.c` with its kernels in
`gproto.cu`, fits E58's networks, the engine's own and a hybrid of the two, by the same recipe,
on the same 150.7M positions of gens 7 to 11 and the same 10.0M held out as `nntrain`. On a slice
it matched the CPU prototype to the fifth decimal, and its version of the engine's network matched
`nntrain`'s fit epoch by epoch, 0.448714 against 0.448732 after the third. Each block is a position;
the kernel's gradient for the map goes through shared memory before it reaches the card's memory,
since every position adds to the same few rows of empty squares and lone flats: written as one
scatter a unit, a step took 66 ms, and 24 ms gathered. An epoch takes 4 to 6 minutes, where the CPU
prototype took 19. Three epochs each:

| On every 6x6 game, held out | Parameters | Against the target | Against results | Fitted minus held out |
|---|---|---|---|---|
| The engine's network, `nntrain` | 2.4M | 0.499287 | 0.448732 | -0.003 |
| The same, on the GPU prototype | 2.4M | 0.499333 | **0.448714** | -0.003 |
| Feature map, 8 filters, the 3x3 box with the whole rank and file | 160k | 0.499195 | 0.449837 | 0.000 |
| Feature map, 8 filters, the 5x5 box | 160k | 0.499303 | 0.449758 | 0.000 |
| Both: the engine's network with the 8-filter map's pools beside its own | 2.5M | 0.499262 | 0.449050 | |
| Feature map, 16 filters, the 3x3 box with the whole rank and file | 278k | **0.498524** | **0.448705** | 0.000 |

E58's 0.0073 was the small set's. On every game the 8-filter map trails by 0.0011 against results,
and the 16-filter one ties the engine's network against results and leads it by 0.0008 against the
target, with a ninth of the parameters and still underfitting, so 32 filters would gain a little
more. Added beside the engine's network, the map adds nothing. Every shape tried lands within
0.0013 of the others: the network seems near what a static evaluation learns from these games, and
the errors it keeps, in crowded positions with captures to make, may be ones only a search finds.

**What a feature map would cost**, from `yapper diag fmcost` in the same copy: the 8-filter map
in the engine's integer form on 300 positions, against the engine's network on the same moves.
Its update adds the changed squares' rows to every square whose window holds them, keeps each
square's pooled part, and moves the pools by the squares it changed:

| Cycles | Today's network | Feature map, 8 filters |
|---|---|---|
| Update from three plies back, as the search's frames are | 906 to 936 | 2945 to 3184 |
| Score | 570 | 537, with a head left unvectorised |
| A whole list's prior | 14,800 to 15,100, `policy.c` | 4,970, read off the frame |

About three times today's update, most of it the rows: each changed square reads 100 rows spread
over a 1.85 MB table. Against a gain of nothing at 8 filters and of 0.0008 against the target at 16,
it does not pay as an evaluation.

**The prior is the weak part.** On 4000 positions of gen 11's 6x6 games that policyfit held out,
how often each names the 20,000-node search's move (`diag vpol`, `diag nngrad`):

| Chooser | Matches |
|---|---|
| `policy.c` | 21.8% |
| The network's best child, its static score alone | 25.4% |
| The same, with a child that leaves a road to finish scored as lost | 27.5% |
| A depth 1 search, 2, 3 and 4 | 34.0%, 40.1%, 42.9%, 47.0% |
| The network linearised at the node, each move scored by the gradient times its rows | 12.9% |

The value network one ply down names the search's move more often than the prior made for the job.
Linearising it would have scored a list for about the prior's cost, but a changed row moves the
clipped units too far for a first-order estimate: it correlates 0.38 with the exact child scores.
More games do not help the prior either: policyfit on one game in 4 of gens 10 and 11, twice what
it fits now, held out 21.87% to one in 8's 21.75%, its fit loss level with its held-out loss. It is
at the ceiling of its features.

A prior read off the 8-filter map's trunk, fitted with the value on gens 10 and 11 for 5 epochs
(`external/build/arch/proto3.c`, the side to move's units of a placement's square pooled over the
orientations, a spread's source and landings read turned to its direction, and policy.c's road
and last-move squares as flags), named 23.4% top 1 and 47.4% top 3 on the positions both held out,
where policy.c names 21.1% and 43.5% there. A policy weight of 1.0 for 0.3 gained nothing and cost
the value 0.008 of held-out loss. The trunk sized for the value is small for the prior; the gain is
real but modest.

So no shape within reach makes the evaluation much better on these games, and the prior is the
weakest part measured: it ranks below what the evaluation knows one ply down, its features are
spent, and it takes 17% of the search. Whether a better order is what the failed search changes
were missing is for an SPRT to say; it is the lever this measurement leaves.

## E62: a prior to match a depth 1 search, and ordering by one

E61 left the prior below the value network one ply down. The user's plan: a prior that names the
20,000-node search's move 30% to 35% of the time would match a depth 1 search more cheaply than
searching every move; failing that, order by a depth 1 search where the tree can pay for it.

**What there is to match.** On the 4000 positions of E61's `diag vpol`, split by whether a road
hangs, since a win on the spot never reaches the order and a road to answer limits it to the
answers:

| Names the search's move | Quiet, 92.5% | A road to answer, 7.5% |
|---|---|---|
| `policy.c` | 20.9% | 32.8% |
| The value network's best child | 26.7% | 37.1% |
| A depth 1 search | **32.4%** | 52.6% |
| A depth 2 search | 38.9% | 54.3% |

The label itself is noisy: a fresh 20,000-node search of the same position names the stored move
56.9% of the time and an 80,000-node one 59.7%, and the two fresh ones agree on 69.9%. The ceiling
is far above any of these.

**A prior fitted on the GPU.** `external/build/arch/gpolicy.c` with its kernels in `gpolicy.cu`,
through a copy of `src/gpu.c` that adds dynamic shared memory: the feature map of E58 as a trunk,
each square read in each of the eight orientations of the board by a layer of rectified units that
also see policy.c's road and last-move squares and the lead, reserves, komi and bucket; a placement
averages its square's frames, a spread reads its source and each landing in the two frames that turn
north to its direction. Everything reads alike under the symmetries. Held out: the games policyfit
holds out, where policy.c is scored on the same positions. Each step on a quarter of gens 10 and 11
for 3 epochs, then all of them:

| Prior | Top 1 | Top 3 |
|---|---|---|
| policy.c, on the same positions | 21.97% | 45.03% |
| Trunk of 8 filters, 32 hidden units | 22.91% | 46.32% |
| ... and what a spread does: the top it leaves at each landing against what it covers, what is left on the source, the tops it wins | 23.76% | 47.79% |
| ... trunk of 16 | 24.28% | 48.65% |
| ... and the value network's 128 pools beside the lead | 25.57% | 50.77% |
| ... on all of gens 10 and 11, 16.7M positions | **28.33%**, quiet 27.54% | **54.76%** |
| policy.c on all of them | 21.92%, quiet 21.10% | 44.99% |

Games did most: four times as many gained 2.8 where every change to the network gained 0.5 to 1.3.
It still underfits, fitted top 1 level with held out, so more games would gain more; the 20,000-node
games not yet read, gen 9's and gen 12's, add about half again. It does not reach a depth 1 search
on quiet positions, 27.5% to 32.4%, and it is not cheap: 288 frames by 256 inputs by 32 units is
about 2.4M multiply-adds a list, 75,000 to 100,000 cycles, half of what a depth 1 search of the list
costs and seven times today's prior. Where it could pay, it competes with the depth 1 search itself.

**Ordering by a depth 1 search** (`external/build/e62`). From `OrderSearchDepth` in `src/tune.h`,
remaining depth and so near the root, each move of the list is played and its reply searched by the
leaf search, and the list goes by that score; the table move and killers stay first, and the old
order breaks ties. Bench, a fixed depth, so fewer nodes is a smaller tree, the leaf searches counted:

| From remaining depth | Never | 3 | 4 | 5 | 6 | 8 |
|---|---|---|---|---|---|---|
| Bench nodes | 1060614 | 2688287 | 1519656 | 1088682 | **974537** | 1003932 |

Against E54, 2+0.02, [0, 10], one change each on the same work copy, `OrderSearchMode`:

| From remaining depth 6 | Bench | Result |
|---|---|---|
| The leaf search's score replaces the order | 974537 | **FAILED**, 790 games, +258 -314 =218, **-24.7 +/- 19.4**, pairs [53, 87, 154, 65, 36] |
| Its score added to the order, 32 history units a hundredth | 1032611 | **FAILED**, 700 games, +218 -278 =204, **-29.9 +/- 21.3**, pairs [55, 75, 125, 65, 30] |
| Only its best move put first, after the table move and killers | 1125857 | **FAILED**, 692 games, +215 -279 =198, **-32.2 +/- 21.8**, pairs [59, 71, 121, 65, 30] |

No game was lost on time. The bench misled: its 13 positions are openings and other sizes. On 180
6x6 positions from these games, every 10th ply from the 14th, each searched to depth 10 from a new
game (`external/build/e62/ttd.py`, over TEI):

| Engine | Nodes to depth 10 | Time |
|---|---|---|
| E54 | 21.19M | 12.8 to 13.5 s |
| Replaces the order | 25.82M, **+22%** | 15.3 s |
| Best move first | 24.93M, +18% | 14.9 s |
| Added to the order | 24.88M, +17% | 14.8 s |

The leaf searches cost about a sixth of the search, and the order they give makes the main tree no
smaller: the version that changes it most is the largest. Naming the deep search's move at the root
is not what orders a node inside the tree, where history has seen which moves refute in this very
search; a depth 1 search names the root move half again as often as the prior and still orders no
better. That speaks against chasing the prior's top 1 as well: a better prior on that measure
need not be a better order, and the one here costs seven times today's. Time to depth on real
positions is the measure to take before an SPRT, not bench.

## E65: four pieces tested for harm, and a refactor

A review of the code for what is more than it needs to be found the network lean. Measured with
counters on bench, in a scratch copy that benches 1060614: the straight sum of the pools has a
standard deviation of 253 hundredths, the head 126 and the skip 553, and the head correlates with
the skip at 0.61, so the straight sum is the main positional path and not a leftover of E48's warm
start. Every one of the 48 heads has every second-layer unit weighted in and out. 3x3's buckets 6
and 7 and 4x4's bucket 7 are still at their starting weights, since no fitted position reaches them.

**The refactor**, committed as the baseline in 27a7272. One `move_squares()` beside the move accessors, for
`nn_move_squares()` and the prior's copy of it. One `board_flat_lead()` and `board_komi()` for the
four copies of the flat count with komi: `flat_outcome()`, the network's inputs, and twice in the
prior's context, which now keeps it in `PolicyContext`. The hand order's road masks are built only
at depth 1, where they are read; from depth 2 the prior's context built the same two again. Bench
1060614 from clang native and generic, gcc POPCNT, `make release` and `make TUNE=on`. `make check`
passes, perftdiff found 0 differences in 101,986 positions, and gcc's selftest passes 987,121,304
checks.

**Four pieces**, each removed alone and played against the refactor: first a non-regression test,
then, if that passed, a gain test of the removal on a fresh seed. A piece counts as harmful only if
taking it out passes the gain test. 2+0.02 on 6x6 with 2 komi, 7 games at once, nothing else
running, and no game ended on time.

| Removed | Bench | Non-regression, [-20, 5] | Gain, [0, 10], seed 2 |
|---|---|---|---|
| a: the evaluation's price for a road threat, 60 and 220 | 1012070 | PASSED, 1134 games, +1.5 +/- 17.1, pairs [67, 127, 182, 116, 75] | **FAILED**, 1742 games, **-8.2 +/- 13.0**, pairs [97, 193, 325, 166, 90] |
| b: the order's flat, flat-near and capstone terms at depth 1 | 1197290 | PASSED, 882 games, +3.9 +/- 19.2, pairs [54, 87, 150, 95, 55] | **FAILED**, 1504 games, **-11.3 +/- 14.5**, pairs [100, 155, 273, 142, 82] |
| c: the history of what answered what | 1086287 | PASSED, 284 games, +23.3 +/- 31.0, pairs [10, 28, 53, 35, 16] | INCONCLUSIVE at the cap, 2000 games, **-0.5 +/- 12.5**, pairs [116, 209, 356, 200, 119] |
| d: the prior's position features, square classes and lines, against d0 | 1147531 | PASSED, 1286 games, -0.0 +/- 15.3, pairs [72, 129, 242, 127, 73] | INCONCLUSIVE at the cap, 2000 games, **+3.8 +/- 12.4**, pairs [104, 218, 349, 210, 119] |

None is harmful, and taking out any of them costs nothing measurable either. c's +23 came from a
test that stopped at 284 games, and the gain test's 2000 put it at -0.5.

a's price reaches a score the search returns in 0.08% of bench's evaluations, at quiesce's depth
cap or with the last stones going in, since reverse futility, null move and quiesce's stand pat all
pass a node with a road hanging by. It flips `improving` at 0.30% of the nodes that reach
move-count pruning. b's terms date from the first commit and were never measured alone. c's only
measurement was a row of E24's bundle, on the hand-written evaluation, before any prior.

d's two priors were fitted by DATA.md's recipe, seed 0, 16 threads, so that they differ only by
their features: 1314 for d0 and 1210 without the three groups. Held out, d0 2.7999 and d1 2.8449,
read by the engine at 2.8001 and 2.8451; top 1 21.73% and 21.06%. d0 benches 951898, since the
staged prior came from E52's two-thread fitter. E52 priced the groups one at a time at 0.006, 0.011
and 0.018; together they cost 0.045 and play the same, as E62 found for a prior's accuracy.

**The cut.** The user chose c and d, which went together: the history of what answered what, and
the prior's position features, square classes and lines, with `policy_context_features()`,
`class_of()`, `run_through()` and the position's rows in `policyfit`. The prior is d1's, and the
cleaned fitter writes it again to the byte. With the history kept, the cut benches d1's 1147531;
with both gone, 928599 from clang native and generic, gcc POPCNT, `make release` and `make
TUNE=on`. `make check` and `make datacheck` pass, and gcc's selftest passes 984,138,986 checks.

| Match | Result |
|---|---|
| Against the refactor, the engine that shipped, 2+0.02, [-20, 5], seed 3 | **PASSED**, 218 games, +75 -61 =82, **+22.3 +/- 30.5**, pairs [4, 23, 43, 33, 6] |

A test that stops this early reads high, as c's first did. What it says is that the cut, with d1's
fit in place of E52's, loses nothing. a and b stay: their gain tests leaned the other way.

**The first prior's biases.** `policy_context()` copied the prior's biases before the first call
installed them, so the first node each process scored had none, as E54 found. The context no
longer carries them, and `policy_logits()` reads them after installing. Before the fix a second
bench in the same process read 902225; now every bench reads it, the first included, so nothing
past that one node changed. Bench 902225 from clang native and generic, gcc POPCNT, `make release`
and `make TUNE=on`; `make check`, `make datacheck` and gcc's selftest pass. No match was played
for one node a process.

The variants are in `external/build/e65`, each tree with its own `src`, and `chain.sh` ran them;
the cut's binary is `external/build/e65cut/e65cut.exe`.

## E66: the first SPSA run, 38 tunables at once

E54's tuner, run for the first time, on E65's engine (bench 902225). `tools/tune.py --name
e66-test --pairs 10000 --tc 2+0.02 --book tests/books/6s_4ply.txt --concurrency 8 --r-end 0.004`,
the seven `Time` tunables excluded since a test at 2+0.02 reaches them only as one clock. 10,000
pairs in 3 h 32 m, seed 914742700, nothing else running, one game of 20,000 lost on time. Its own
tally, +7299 -7259 =5442, is each pair's plus side against its minus side, so it measures nothing.

Before the run, tune.py learned to pause: `--pause` lets the pairs in flight end and exits,
`--resume` carries on, a run plays its own copy of the engine, and its workers die with it, where
before a killed tuner left 8 workers and 16 engines playing. `tools/progress.py` shows an unfinished
run as paused. A 300-pair test paused, was killed twice and resumed to the end, with the state and
the per-pair history agreeing each time.

Where it ended, rounded, for the 29 that moved a whole step; the other nine rounded back to their
defaults (RfpDepth, the three null move numbers, LmpBase, LmrMoves, LmrCutNode, LmrPvNode,
AspirationDepth):

| Tunable | Was | Now | | Tunable | Was | Now |
|---|---|---|---|---|---|---|
| QuiesceDepth | 4 | 3 | | HistoryLimit | 16384 | 12966 |
| RfpMargin | 90 | 49 | | HistoryKeep | 8 | 10 |
| SingularDepth | 6 | 5 | | PriorWeight | 6 | 5 |
| SingularTtDepth | 3 | 2 | | PriorDepth | 2 | 3 |
| SingularMargin | 32 | 44 | | OrderFlatNear | 300 | 262 |
| LmpDepth | 6 | 8 | | OrderFlat | 100 | 114 |
| LmpSlope | 6 | 4 | | OrderCap | 150 | 197 |
| LmpImprovingBase | 24 | 22 | | OrderRoadOurs | 8192 | 7710 |
| LmpImprovingSlope | 12 | 7 | | OrderRoadTheirs | 4096 | 3916 |
| LmrBase | 50 | 39 | | OrderSwing | 256 | 367 |
| LmrDivisor | 160 | 170 | | AspirationWindow | 40 | 25 |
| LmrDepth | 3 | 2 | | AspirationGrowth | 200 | 176 |
| HistoryBonusMul | 16 | 19 | | AspirationLimit | 500 | 482 |
| HistoryBonusMax | 4000 | 3983 | | ThreatOne | 60 | 36 |
| | | | | ThreatMany | 220 | 217 |

The largest moves for their range: reverse futility's margin nearly halved, the price of one road
threat down by 40%, the aspiration window narrowed, move-count pruning out to depth 8 with a
gentler slope, one ply less of quiescence, and the prior used from depth 3 rather than 2.

| Match | Result |
|---|---|
| The candidate against the defaults, the same tune build both sides, 2+0.02, [0, 5] | **PASSED**, 982 games, +431 -288 =263, **+51.0 +/- 17.6**, pairs [32, 77, 182, 116, 84], no game on time |
| Against syntaks at full strength, 8+0.08 each, 2 komi, racetrack, stopped at 509 of 1000 | +49 -434 =26, **-343 [-387, -297]**; white +10 -228 =17, black +39 -206 =9 |

Bench 1485338 from `make`, `make release` and `make TUNE=on`, and from the tune build that played
the SPRT given the candidate's options, so what is staged is what was tested. `make check` passes.
Not yet done: a confirmation against the old defaults at another time control, which TESTING.md
asks for, and a run with the clock's tunables. The binary is `external/baselines/e66.exe`.

**Where the 434 losses come from**, read from the PTN by `tools/gamestats.py` and a scratch script
over the scores racetrack keeps. The user heard on the Tak Discord that syntaks is the strongest
engine by a wide margin, so this is the gap at the top rather than a fault.

- Not the clock. Each side used about 10 s a game, the median 10.1 for Yapper and 10.3 for syntaks;
  syntaks spends more in the opening, mean 0.44 s a move before ply 20 against 0.19, and less after.
  On that time it reports depth 15, 14 and 12 by phase against 13, 13 and 11, though two engines'
  depths need not mean the same.
- Mostly flats, by a little. 300 losses on flats with a median margin of 2 flats, 134 by road, 130
  of them finished by a spread. syntaks ended all 300 flat losses itself, placing its last stone;
  by then Yapper scored itself near -10. In 82 losses Yapper scored itself above +1 in the last
  third of the game.
- Decided in the middle game, at level flats. Taking the turn as the ply after which syntaks scores
  Yapper below -1 for good, 428 losses have one: 80 before ply 20, 188 from 20 to 49, 160 at 50 or
  later, median ply 40. At the turn the flat count with komi is level (median 0) and Yapper's own
  score just before it is -0.18; Yapper's score falls below -1 a median of 6 plies later (p90 21).
- syntaks foresees the result better at every stage. Where a score is past 0.3 either way, its sign
  matches the result for syntaks at 56, 70, 77, 83 and 89% at plies 20, 30, 40, 50 and 60, and for
  Yapper at 44, 52, 61, 70 and 76%. Yapper loses 85% of these games, so its numbers say it is too
  hopeful, not that it is worse than chance.
- Too hopeful as black. Of 41 losses turned between plies 20 and 50 with Yapper above +0.3 just
  before, 32 had Yapper as black, which with 2 komi is the side the score already favours.

So the gap is judgement more than speed: positions that count level and that syntaks already
reads as lost, about three of Yapper's moves before Yapper does. The scripts are
`external/analysis/analyse.py` and `analyse2.py`; the games are `external/games/tak/e66-stc.ptn`.

## E67: the scale a score is read through in the loss, by size

The user's direction on 2026-11-08: make the network better through its data, and since that
morning without another engine's play in it, DATA.md. Before generating anything, gen 11's own 6x6
games, 100,000 of them, were read for how well the stored 20,000-node scores foretell the results.
The fit turns a score into a chance of winning as `sigmoid(score / 310)`, and self-play's results are
far more decisive than that:

| Plies | Positions | Scale that fits best | Loss against results, at 310 and at best |
|---|---|---|---|
| 0 to 9 | 182,954 | 140 | 0.5252, 0.4675 |
| 10 to 19 | 850,360 | 140 | 0.4975, 0.4413 |
| 20 to 29 | 989,219 | 160 | 0.4697, 0.4195 |
| 30 to 39 | 986,648 | 160 | 0.4417, 0.3955 |
| 40 to 59 | 1,941,602 | 180 | 0.3922, 0.3561 |
| 60 to 79 | 1,771,250 | 180 | 0.3175, 0.2870 |
| 80 to 119 | 1,017,334 | 180 | 0.2882, 0.2611 |

By size, on all scored plies: 120 for 3x3 and 4x4 (gen 1), 140 for 5x5, 160 for 6x6's gen 11 and
170 for its gen 10, 240 for 7x7 and 280 for 8x8, where 310 costs nothing (0.4911 to 0.4903). E37
had read 240 on 6x6's earlier games; a stronger engine turns a small lead into a win more surely.
With lambda 0.7 the fit has been blending a search target that is too timid with results that
disagree with it, and the gradient on level positions, where E66 found the games against syntaks
are lost, is the weaker for it. Two smaller findings from the same games: a side's score moves by
37 rms from one of its moves to its next in level positions at plies 20 to 40, and 49 at 40 to 60;
and at 2 komi the first scored ply's mean score foretells white's result to the point (0.482
against 0.478), while at 0 and 3 komi it under-reacts (0.554 against 0.596, 0.440 against 0.408).

`nntrain --scale 6=170`, or `--scale 170` for every size, sets the scale the loss reads a score
through: the target is `lambda * sigmoid(score / s) + (1 - lambda) * result`, the prediction
`sigmoid(output * 310 / s)`, and the slope gains the factor `310 / s`. The engine's units stay
NN_SCALE's, since the search's score in the target holds the output to them, so no margin in the
search moves. The GPU kernels read the ratio by size from a constant array; at the default it is
exactly 1 and a fit keeps its bytes. **Checked: E49's recipe from E48's network, on the GPU, writes
E49's `net.h` byte for byte** with the option in, so this is E49 with one thing changed. (A first
build printed the array's ones as `1f`, which NVRTC refused, and both fits fell back to the CPU,
whose control then differed from E49 in the float rounding; the CPU fits are kept in
`external/build/e67/cpu`.)

One scale of 170 for every size, E49's recipe otherwise, fitted 6x6 better and 7x7 and 8x8 worse
than the control after its first epoch (0.5091 and 0.5733 against 0.4943 and 0.5463 against
results), so the scale is by size: 120, 120, 140, 170, 240 and 280 for 3x3 to 8x8. Held out,
against results, E49's recipe and the same with the scales by size:

| Group | E49, 310 | By size |
|---|---|---|
| 5x5 gen 11 | 0.387641 | 0.346770 |
| 6x6 gen 10 | 0.419904 | 0.396853 |
| 6x6 gen 11 | 0.416033 | 0.387644 |
| 7x7 gen 11 | 0.462961 | 0.460220 |
| 8x8 gen 11 | 0.504147 | 0.504338 |

Most of the 5x5 and 6x6 gain is the reading of a score as a result, not a better order of
positions, which only play can tell. The engine reads within 0.58 of the fit on average, 4 at
worst. Fits and logs in `external/build/e67`.

| Match | Result |
|---|---|
| Scales by size against E66 (E49's network), 2+0.02, [0, 10] | **FAILED**, 1532 games, +518 -563 =451, **-10.2 +/- 14.0**, pairs [98, 146, 304, 139, 79], one loss on time |

Calibrated to its own results, the network plays no better and leans worse. At 170 a position
three flats up is already read as 85% won and gets little gradient, so the scores past that, which
the search's margins read when it prunes, are learned less well; and the weight moves onto level
positions, which the network already ranks about as well as it can. The default stays 310, and
`--scale` stays as an option at no cost.

## E68: the search's score smoothed over the next plies

E67's second finding: a side's stored score moves by about half a flat from one of its moves to its
next in level middle games, so one search's score is a noisy target, and the searches after it see
further. `nntrain --smooth n` replaces a position's score in the target with the mean, as a chance
of winning, of the next n scored plies' scores, each read for the side to move at the position; a
deviation's unscored ply is skipped and a forced result counts as 0 or 1. The data is unchanged,
the trainer reads ahead in the game it already holds. E49's recipe from E48's network with
`--smooth 4`, on the GPU, in `external/build/e68`; the option went into the trainer with E70:

| Held out, against results | E49 | Smoothed over 4 |
|---|---|---|
| 5x5 gen 11 | 0.387641 | 0.383223 |
| 6x6 gen 10 | 0.419904 | 0.417741 |
| 6x6 gen 11 | 0.416033 | 0.413635 |
| 7x7 gen 11 | 0.462961 | 0.462664 |
| 8x8 gen 11 | 0.504147 | 0.504035 |

The scale is the same, so these compare, but a target drawn from later scores sits nearer the
result and so scores nearer it, as a higher lambda would: the SPRT decides. The engine reads within
0.77 of the fit on average, 6 at worst on 3x3.

| Match | Result |
|---|---|
| Smoothed over 4 against E66 (E49's network), 2+0.02, [0, 10] | INCONCLUSIVE at the cap, 2000 games, +741 -660 =599, **+14.1 +/- 12.7**, LLR +2.15, pairs [111, 193, 332, 232, 132], bench 1534984, none on time |
| The same at `--seed 2`, another order of the book | **PASSED**, 1708 games, +640 -547 =521, **+18.9 +/- 13.4**, pairs [84, 158, 305, 195, 112], none on time |
| Both, pooled | 3708 games, **+16.3 +/- 9.2**, pairs [195, 351, 637, 427, 244] |

A first build of it was E49 by mistake, its chain having deleted the network before copying it;
the refit gave the same bytes, as a GPU fit does. The later scores of a game are a better target
than one search's: about 16 Elo at no cost in data or play.

## E69: gen 13, from our own seeds and people's games

Gen 13 is 6x6 only, played by E66, with no other engine's play in it (DATA.md): 130,395 games, 12.7M
positions, `external/data/gen13`, takref replaying 652 of them without a fault. Three sets, each at
20k nodes and at 60k nodes for the same time, about 100 minutes a cell:

| Set | Seeded from | 20k | 60k |
|---|---|---|---|
| self | random plies, as before | 27,000 | 9,000 |
| variants | positions from Yapper's own match games, 46 plies in on average (`mkopenings.py`) | 38,400 | 12,795 |
| humans | positions from 19,381 PlayTak games between people (`playtak.py`) | 32,400 | 10,800 |

Nearly every position of every set, gen 11's included, is new, so variety was counted by kind:
stacks (height, top, the colours of the top six) and positions (empty squares, tallest stack,
walls, capstones, flat lead, reserves). Self-play is gen 11 again. The variants have the most
stacks of a kind gen 11 rarely shows (1.8% of them against 1.1%), tall stacks and walls of the late
middle game, and a quarter of their games drawn; the human-seeded games spread widest over kinds
of position (18.8% of a kind under one in 10,000 of gen 11's, against 14.2%). Road wins fell to
5-6% of the games in every set, self-play's too, from 8-9% in gen 10 and 11.

Seven fits from E49 by its recipe, gen 13's part listed four times (one file a cell: 90 files
four times passed Windows' command line). Held out, against results:

| Fit | 6x6 gen 10 | 6x6 gen 11 | 6x6 gen 13 20k | 6x6 gen 13 60k |
|---|---|---|---|---|
| E49, before any step | 0.419904 | 0.416033 | 0.448693 | 0.447475 |
| control, no gen 13 | 0.419801 | 0.415905 | | |
| all of gen 13 | 0.415989 | 0.411143 | 0.441786 | 0.439708 |
| its 20k half | 0.416674 | 0.411997 | 0.443109 | |
| its 60k half | 0.418276 | 0.413980 | | 0.444487 |
| self alone | 0.417755 | 0.413354 | | |
| variants alone | 0.418594 | 0.414465 | | |
| humans alone | 0.418131 | 0.413787 | | |

Gen 13 was far from what E49 knew, 0.033 worse than gen 11 on 6x6, and fitting on it improved gen
11's held-out games too, each set alone included. Then two fine-tunes of the fit on all of it, at
rate 0.0002 for two epochs: on every game of 20k nodes and up (3x3 and 4x4 keeping their 5k games,
which are all they have), and on gen 13's 60k games alone for 6x6, the other sizes at a twentieth.

| Match, 2+0.02, [0, 10] | Result |
|---|---|
| All of gen 13 against E66 (E49's network) | **PASSED**, 730 games, +282 -208 =240, **+35.3 +/- 19.7**, pairs [24, 69, 129, 95, 48], bench 1341109 |
| The 60k half against the 20k half | **FAILED**, 976 games, +313 -368 =295, **-19.6 +/- 17.8**, pairs [63, 117, 166, 96, 46] |
| 20k+ fine-tune against all | INCONCLUSIVE at the cap, 2000 games, +749 -683 =568, **+11.5 +/- 12.6**, LLR +1.56, pairs [105, 205, 345, 209, 136], bench 1350467 |
| 60k fine-tune against all | **FAILED**, 1446 games, +504 -555 =387, **-12.3 +/- 14.9**, pairs [97, 155, 256, 132, 83] |
| 20k+ fine-tune against all, `--seed 2` | INCONCLUSIVE at the cap, 2000 games, +716 -720 =564, **-0.7 +/- 12.3**, pairs [118, 198, 358, 222, 104], one loss on time |
| The two 20k+ runs, pooled | 4000 games, **+5.4 +/- 8.8**, pairs [223, 403, 703, 431, 240] |

None of the others lost on time. For the same machine time, three times the games at 20k nodes beat
a third of them at 60k: more positions teach more than deeper scores do, at these budgets.
Finishing on the deeper games alone forgets, and finishing on everything at 20k and up gains too
little to show. A fine-tune's held-out losses do not compare with the fits above: it reads other
games. The fit on all of gen 13 is the network now, bench 1341109.

## E70: gen 13 with the smoothed target

E68 and E69 each passed against E66, one by its target and the other by its games, and never
against each other. E69's fit again, from E49 with gen 13, with E68's `--smooth 4`, now an option
of the trainer, which wrote this network from the source committed with it:

| Held out, against results | E69 | E70 |
|---|---|---|
| 6x6 gen 10 | 0.415989 | 0.414018 |
| 6x6 gen 11 | 0.411143 | 0.408845 |
| 6x6 gen 13 20k | 0.441786 | 0.439070 |
| 6x6 gen 13 60k | 0.439708 | 0.437067 |

The smoothed target sits nearer the results, so these lean its way, as E68's did. The engine reads
within 0.80 of the fit on average, 8 at worst on 3x3.

| Match, 2+0.02, [0, 10] | Result |
|---|---|
| E70 against E69 | **PASSED**, 1096 games, +418 -329 =349, **+28.3 +/- 17.4**, pairs [54, 103, 174, 134, 83], bench 1357917, none on time |

The two gains add: the target and the games teach different things. E70 is the network now.

**Against the other engines**, through racetrack on 6x6 with 2 komi and 7 games at once, nothing
else running, E66 (the morning's engine, E49's network) straight after each under the same
conditions:

| Opponent | E70 | E66 straight after |
|---|---|---|
| syntaks at 1/4 of 5+0.05, 600 games, book shuffled | +303 -208 =89, **+55 [+28, +81]**, score 0.579 | +304 -207 =89, +56 [+29, +83] |
| Topaz at 5+0.05, 200 games, book shuffled | +129 -37 =34, **+172 [+121, +221]**, score 0.730 | +122 -40 =38, +151 [+101, +198] |
| syntaks at 8+0.08, 250 games, the book in order | +27 -198 =25, **-290 [-345, -233]**, score 0.158 | +21 -209 =20, -339 [-400, -275] |

Every game lost on time was syntaks's: 11 of each 600 at a quarter of the clock, 3 of E70's 250 at
full. The full-strength runs played the same openings in the same order, as E66's run of the night
before did, which read -380 over its first 250; 110 games paired by opening and colour put E70
+0.046 +/- 0.072 in score ahead. So the 60 of self-play over the day reads as nothing at a quarter,
21 against Topaz and 49 against syntaks at full strength, each inside its interval. E66 itself
reads 33 above E53 at a quarter and 17 against Topaz, where the SPSA run, E66, gained 51 in
self-play.

## E71: gen 14, a day of E70's games

Gen 14 is 6x6 only, played by E70 at 20,000 nodes on 15 jobs, with no other engine's play in it
(DATA.md): 684,720 games, 68.3M positions, `external/data/gen14`. It ran as one plan of
`tools/datagen.py`, about 24 hours of play over 27, paused twice and carried on with the same bytes
an unpaused run writes. Four rounds of four sets, so a run stopped after any round would still have
been balanced, the counts fixed beforehand from 450 games of each set by E70:

| Set | Seeded from | Games | Positions | Drawn |
|---|---|---|---|---|
| humans | the same 19,381 PlayTak games between people as gen 13, at plies its book did not start from | 142,560 | 13.9M | 18.5% |
| variants | positions from Yapper's own match games that gen 13's book did not hold | 179,280 | 17.8M | 25.6% |
| swings | positions from Yapper's own match games since 2026-11-05 scored within 3 flats, where its own score moved 2 flats or more within the next 8 plies (`mkopenings.py --swing`) | 276,480 | 28.4M | 27.1% |
| self | random plies, as before | 86,400 | 8.2M | 16.3% |

takref replayed 345 of them without a fault. A swing game is short, since its seed is 75 plies in
at the median, so its set has the most games for its share of the time.

Before the run, on the 450 games of each set. Rare stack kinds are the share of stacks of a kind
under 1 in 10,000 of the stacks in what E70 was fitted on, gen 11's and gen 13's 6x6, and an
unstable seed is a game's first scored position whose 20,000-node score moves 2 flats within 8
plies:

| Set | Rare stack kinds | Unstable seed |
|---|---|---|
| gen 11 and gen 13, already fitted on | 0.9% to 1.5% | 0.2% to 9% |
| gen 14 self | 1.0% | 0.7% |
| gen 14 variants | 1.7% | 13% |
| gen 14 humans | 1.4% | 2.8% |
| gen 14 swings | 2.3% | 39% |

So variants and humans are new positions of the kinds gen 13's sets already were, and the swing
seeds stay unstable for the datagen search as well as for the matches' searches they were found
by: the newest kinds, and the noisiest targets. A deeper search steadies them only at 100,000
nodes, and the fit's target, four searches smoothed, already sits as near the results at 20,000:

| Swing games, 450 each | Moves 2 flats within 8 plies | Seed's score agrees with the result | Smoothed target agrees | Games a second |
|---|---|---|---|---|
| 20,000 nodes | 30% | 88% | 93% | 11.0 |
| 60,000 nodes | 26% | 89% | 90% | 3.2 |
| 100,000 nodes | 21% | 93% | 93% | 1.9 |

The run stayed at 20,000. Each budget's results come from its own games, so agreement is a check
of the data against itself, to about 2 points either way.

Three fits by E70's recipe from E49, `external/build/e71/fit.sh`, with gen 14 joined into a file a
set and listed after gen 13. Held out, against results, on the groups all of them share:

| Held out, against results | E70 | f1, gen 14 once | f2, twice | f3, once without swings |
|---|---|---|---|---|
| 6x6 gen 10 | 0.414018 | 0.411153 | **0.409626** | 0.411664 |
| 6x6 gen 11 | 0.408845 | 0.405470 | **0.403621** | 0.406076 |
| 6x6 gen 13 20k | 0.439070 | 0.434035 | **0.431332** | 0.434997 |
| 5x5 gen 11 | 0.382910 | 0.382798 | 0.382710 | 0.382421 |
| 7x7 gen 11 | 0.462486 | 0.462073 | 0.462166 | 0.462214 |

The order is f2, f1, f3, E70 in every 6x6 group, and gen 14 moved the other sizes hardly at all.
The engine reads within 0.50 of the fit on average on 6x6, 0.81 on 3x3, 7 at worst.

| Match, 2+0.02, [0, 10], against E70 | Result |
|---|---|
| f1 | **PASSED**, 602 games, +257 -180 =165, **+44.7 +/- 22.5**, pairs [22, 49, 108, 74, 48] |
| f2 | **PASSED**, 388 games, +190 -106 =92, **+76.4 +/- 30.1**, pairs [12, 28, 63, 46, 45] |
| f3 | **PASSED**, 910 games, +358 -276 =276, **+31.4 +/- 18.4**, pairs [40, 80, 155, 118, 62] |

f1's first run was stopped at 84 games and played again from the start. f2 is the network now,
bench 1323465 from `make`, `make release` and `make TUNE=on`, as from the binary that played.
The three intervals overlap, and an SPRT that stops as early as f2's reads high, so the matches
alone do not order them; the held-out losses do, the same way. The swings: with them, f1 led f3 by
0.0005 to 0.001 on every 6x6 group and by 13 in play, which no match has tested head to head
(`sprt.sh f1 1 f3`).

## E72: SPSA again, at 8+0.08

E66's run tuned at 2+0.02, and E69 to E71 have changed the network under its values since. Tuning
at a time control that short is a known pitfall in chess engines, values that suit a shallow
search being wrong for a deep one, so this run tuned at 8+0.08, the control syntaks is measured
at, on E71's engine (bench 1323465), as large as E66 and otherwise the same:
`external/build/e72/tune.sh`, which is `tools/tune.py --name e72-stc --exclude <the seven Time
tunables> --pairs 10000 --tc 8+0.08 --book tests/books/6s_4ply.txt --concurrency 8 --r-end
0.004`. 10,000 pairs in 14 h 2 m, nothing else running, no game lost on time.

Where it ended, rounded, for the 29 that moved a whole step; the other nine rounded back to their
defaults (NmpDivisor, SingularDepth, SingularTtDepth, SingularMargin, LmrDepth, LmrMoves,
LmrCutNode, PriorWeight, PriorDepth):

| Tunable | Was | Now | | Tunable | Was | Now |
|---|---|---|---|---|---|---|
| QuiesceDepth | 3 | 2 | | HistoryLimit | 12966 | 8716 |
| RfpDepth | 6 | 5 | | HistoryKeep | 10 | 11 |
| RfpMargin | 49 | 55 | | OrderFlatNear | 262 | 311 |
| NmpDepth | 3 | 4 | | OrderFlat | 114 | 67 |
| NmpBase | 3 | 4 | | OrderCap | 197 | 221 |
| LmpDepth | 8 | 9 | | OrderRoadOurs | 7710 | 7644 |
| LmpBase | 12 | 13 | | OrderRoadTheirs | 3916 | 3727 |
| LmpSlope | 4 | 3 | | OrderSwing | 367 | 497 |
| LmpImprovingBase | 22 | 27 | | AspirationDepth | 4 | 5 |
| LmpImprovingSlope | 7 | 4 | | AspirationWindow | 25 | 21 |
| LmrBase | 39 | 25 | | AspirationGrowth | 176 | 174 |
| LmrDivisor | 170 | 183 | | AspirationLimit | 482 | 460 |
| LmrPvNode | 1 | 0 | | ThreatOne | 36 | 49 |
| HistoryBonusMul | 19 | 21 | | ThreatMany | 217 | 219 |
| HistoryBonusMax | 3983 | 3766 | | | | |

The largest moves for their range: the reductions' base down by a third and none extra at PV
nodes, the history's limit down by a third, the flat placement's order term down by 40% and the
order by tops won up by a third, one ply less of quiescence again, and null move from a ply deeper
with a larger reduction. Two of E66's moves came partly back, the price of one road threat (60,
36, now 49) and reverse futility's margin (90, 49, now 55).

| Match | Result |
|---|---|
| The candidate against E71's values, the same tune build both sides, 8+0.08, [0, 5] | **PASSED**, 1110 games, +434 -293 =383, **+44.4 +/- 16.3**, pairs [35, 102, 188, 147, 83], none on time |

Bench 1013724 from `make`, `make TUNE=on` and `make release`, and from the tune build that played
the SPRT given the candidate's options; given none, that build benches E71's 1323465. `make check`
passes. Not yet done: a confirmation at another time control, which TESTING.md asks for.

**Against syntaks at full strength**, 8+0.08 each, 2 komi, through `tools/match.py` with the
6s_4ply book at seed 1, so each run played the same 250 openings with each colour; 7 games at
once, nothing else running, the three back to back on 2026-11-10:

| Engine | Result | Score |
|---|---|---|
| E72 | +64 -381 =55, **-260 [-294, -225]** | 0.183 |
| E71 | +59 -390 =51, **-277 [-313, -240]** | 0.169 |
| E70 | +51 -406 =43, **-308 [-348, -268]** | 0.145 |

Paired game by game: E71 against E70 +0.024 +/- 0.034 in score, about +34 +/- 48; E72 against E71
+0.014 +/- 0.035, about +17 +/- 43; E72 against E70 +0.038 +/- 0.036, about +53 +/- 50. The one
game lost on time was syntaks's, against E70. Both steps show against syntaks in the order
self-play gave them, at about two fifths of their self-play size, the network's (+76) and the
tune's (+44) alike: a tune at the control it is measured at carries over as a network does. E72
read -301 at 226 games, which looked like no gain over E70's -290 of 2026-11-08; only runs played
alike, side by side, can be compared.

## E73: the clock's seven tunables at 8+0.08, stopped

SPSA over the seven `Time` tunables alone, from E72's engine (bench 1013724), at 8+0.08 where the
clock is more than one budget, as large as E72: `external/build/e73/tune.sh`, 10,000 pairs in
14 h 35 m. Five of its 20,000 games ended by a forfeit rather than on the board, all with the
clock's values perturbed. Where it ended, rounded: TimeMoves 4 to 2, TimeMovesPerStone 150 to 155,
TimeMovesMin 10 to 6, TimeIncrement 75 to 79, TimeHard 300 to 277, TimeIteration 50 to 56;
TimeHardCap rounded back to 50.

| Match | Result |
|---|---|
| The candidate against E72's values, the same tune build both sides, 8+0.08, [0, 5] | stopped at 592 games, +201 -186 =205, **+8.8 +/- 19.8**, pairs [17, 66, 122, 67, 24], LLR +0.31 of 2.94, none on time |

Stopped by the user: a gain this size would take thousands of games at 8+0.08 to show, and is
worth less than the time. The clock keeps its defaults. Its tunables wait for one tune of every
parameter at once, nearer syntaks's strength.

## E74: evaluations asked twice, and a cache for them

The user asked for new candidates against syntaks, measured before built. Everything here is from an
instrumented copy of E72's engine in `external/build/e74/diag`, which benches E72's 1013724 with its
switches off. It searches the positions of E72's own games against syntaks in game order, every
second ply from the 8th to 450,000 nodes, with the table, history and killers carried from the move
before as a match carries them (`external/build/e74/flow.py`): 12 games, 530 searches, 224M nodes,
mean depth 12.2.

**Where the nodes are.**

| | Nodes | |
|---|---|---|
| Inside the tree | 156.1M | 70% of all |
| ... left by reverse futility | 85.8M | 55% of those |
| ... at depth 1 | 82.7M | 53% |
| ... with a table entry, and cut by it | 19.8M, 9.6M | |
| ... with a road to answer | 5.1M | |
| Leaves | 67.6M | 30% of all |
| ... a road placed on the spot | 10.4M | |
| ... stand pat at or above beta | 42.9M | |
| ... a road by spread, found after the evaluation | 3.2M | |
| ... answering a road, the stand pat never read | 2.4M | |
| ... stand pat returned below beta | 8.8M | |
| Evaluated by the network | 174.1M | 78% of all: 116.9M inside, 57.3M at leaves |

Four nodes in five evaluate and return. Reverse futility and the leaves write nothing to the table,
so a position met again, by another order of the same moves or at the next iteration, is evaluated
again. How often, against a cache of one entry a slot:

| Cache | Evaluations inside the tree | At leaves | All |
|---|---|---|---|
| 512 kB, 2^16 entries | 19.5% | 8.3% | 15.8% |
| 2 MB | 25.8% | 10.6% | 20.8% |
| 8 MB | 29.8% | 12.3% | **24.1%** |
| 32 MB | 31.4% | 13.0% | 25.4% |

**The cache.** `EvalCache` in `search.c`: 2^20 entries of 8 bytes, the position's key with the score
in its low 16 bits, the slot from the key's low bits, so all 64 bits are compared and a hit is the
score the network would give. `node_eval()` asks it before it builds a frame, a hit leaves the node
without one as a table hit does, and the slot is fetched as the move is made. `search_clear()`
empties it with the table, since its scores are of one network and komi as the table's are. A leaf
that goes on to answer a road also no longer evaluates: its stand pat was computed and never read.

| Check | Result |
|---|---|
| bench, before and after | 1013724 nodes both |
| 203 searches of 5 games in game order, 450,000 nodes each | 61,904,844 nodes both |
| 28 games, seven engines at once | 361,257,459 nodes both |
| selftest, perft | 984,138,986 checks and 153 positions, no failures |

Not one node differs, so this is a pure speedup and no match was played for it. Speed, builds
alternated:

| Conditions | E72 | With the cache | |
|---|---|---|---|
| bench, five runs each | 1.90M nps | 2.25M | +18% |
| 5 games in game order, alone, twice | 36.5 s | 33.3 s | **+9.6%** |
| 28 games, seven engines at once, as an SPRT loads the machine | 1355 knps | 1458 | **+7.6%** |

Bench clears everything before each position and is mostly openings, where an iteration returns to
more of the last one. Under a match's load the gain is smaller than alone, because seven engines
share the memory the cache lives in. Its size hardly matters there: 512 kB, 2 MB and 32 MB read
1488, 1447 and 1473 knps over two runs each, to 8 MB's 1458 over four, all inside the 3% that two
runs of one build differ by. 8 MB is kept for the machine that is not busy.

**Measured and not built**, on the same searches:

- *A stand pat guessed from the parent.* At leaves with a null window and no road to answer, the
  leaf's score less the negated score of the node above has a mean of +158 and a standard deviation
  of 314. Trusting the parent by a margin of 300 would skip 8% of leaf evaluations and be wrong in
  1.3% of them; by 100, 37% and 4.1%. A move changes the evaluation too much for the one before it
  to stand in.
- *The table at the leaves.* 2.4% of leaves have an entry and 1.8% one that would cut: a probe
  costs more than that returns.
- *What a pass costs.* Where a null move is tried, this side's evaluation plus the other's after
  the pass has a mean of **450** and a standard deviation of 161: each side reads itself 225 better
  for having the move. So a pass must leave beta 450 behind, and the null move was tried at 3.98M
  nodes and held at 0.40M of them, 10%, while 88% of the nodes where it failed went on to fail high
  anyway. E53's r3, no null move at all, read +5.2 +/- 12.5. E75 takes this up.
- *The evaluation's error against the search, by what the position has.* At nodes whose result
  bounds the evaluation's error, a running mean of that error kept by a key of the position, each
  read before it is updated, against the mean error of 106 at depth 1 and 126 at depth 5 and more:

  | Key | Depth 1 | Depth 5+ |
  |---|---|---|
  | None: the raw error | 105.7 | 125.5 |
  | One number for each side to move | 89.5 | 88.4 |
  | Walls and capstones | 89.8 | 85.5 |
  | The last move | 88.1 | 87.6 |
  | Stacks, walls and capstones | 95.0 | 93.3 |
  | Each side's tops | 98.2, 99.8 | 97.5, 103.9 |
  | Four of them summed | 87.6 | 81.8 |

  One constant takes most of what any key takes, and a constant is only a margin the tuner already
  set. The keys add 2% at depth 1 and 7% at depth 5 and more. Not built.

Bench 1013724 from `make`, `make release` and `make TUNE=on`. The binary is
`external/baselines/e74.exe`; the instrumented copy, its patches and the scripts are in
`external/build/e74`.

## E75: a shallow search of the node itself, where a null move cannot work

E74 measured what a pass costs in Tak: 450 on the evaluation's scale, so the null move holds at a
tenth of the nodes it is tried at while nine tenths of the rest fail high anyway. Nothing else
prunes a node that sits a little above beta: reverse futility stops at depth 5 and asks 55 a ply.
Three ways to do the null move's job were measured on E74's instrumented copy before one was built,
each on 8 games of E72's against syntaks in game order, 340 searches of 450,000 nodes, 153M nodes.
Every test was only counted, and the node then searched in full, so each count is of the engine as
it plays. A test that holds at a node inside another's subtree is left out of the nodes saved.

**What the margin alone foretells.** Nodes off the PV with no road to answer that reverse futility
left, by how far the evaluation is past the bound, and how often the node then ends on that side:

| Above beta by | under 50 | 50-99 | 100-149 | 150-199 | 200-299 | 300-399 | 400+ |
|---|---|---|---|---|---|---|---|
| Depth 4 | 80.0% | 89.4% | 94.4% | 97.2% | 98.3% | | |
| Depth 5 | 72.6% | 81.7% | 88.6% | 93.3% | 97.1% | | |
| Depth 6 | 67.1% | 75.8% | 82.0% | 86.2% | 92.9% | 97.1% | 96.5% |
| Depth 7-8 | 69.1% | 75.5% | 81.0% | 83.4% | 85.9% | 90.6% | 93.2% |
| Depth 9+ | 68.4% | 71.0% | 73.4% | 76.1% | 80.5% | 88.3% | 92.8% |

| Below alpha by | under 50 | 50-99 | 100-149 | 150-199 | 200-299 | 300-399 | 400+ |
|---|---|---|---|---|---|---|---|
| Depth 1 | 36.0% | 64.2% | 77.7% | 81.8% | 86.1% | 91.1% | 95.8% |
| Depth 3 | 38.7% | 57.6% | 72.3% | 82.1% | 86.6% | 87.1% | 91.9% |
| Depth 5 | 39.2% | 49.9% | 60.0% | 68.4% | 77.4% | 86.2% | 91.0% |
| Depth 9+ | 37.7% | 41.6% | 42.5% | 46.4% | 53.4% | 54.9% | 71.0% |

A position below alpha recovers far too often for any margin to stand in for its search, even a
ply from the leaves: nothing like razoring or futility has a place here, which is what E55 found by
playing. Above beta a margin is worth less with every ply.

**A null move against beta less what a pass costs.** The null search as it is, R = 4 + depth / 4,
its window moved down by a shift:

| Shift | Held | Right when it held | Nodes under those, top level | Wrong, top level |
|---|---|---|---|---|
| 200 | 20% of tries | 99.1% | 11.1M, 7% of all | 1,855 |
| 250 | 34% | 98.5% | 17.7M, 12% | 4,681 |
| 300 | 51% | 97.3% | 27.4M, 18% | 10,587 |
| 350 | 70% | 96.1% | 38.8M, 25% | 18,484 |

It works, and it is the margin restated. At that depth the null search is a leaf, so it holds when
the evaluation is past beta by more than the pass costs here less the shift, and how right it is
goes by the margin and not by the shift: with the evaluation 100 to 199 above beta it was right 97.8%
to 98.0% of the time at every shift, whether 14% of those nodes held or 86%. Not built.

**The node itself, searched shallower against a bound past beta**, as Othello programs prune
(ProbCut), with a real move in place of the pass. From depth 5, by how much shallower and how far
past:

| Above beta | Held | Right, depth 5 to 9+ | Nodes saved, top level | Nodes spent | Wrong, top level |
|---|---|---|---|---|---|
| 4 plies, beta + 50 | 75-87% | 96.5% to 98.1% | 52.0M, 34% | 6.5M | 7,454 |
| 4 plies, beta + 100 | 69-81% | **97.9% to 99.3%** | **42.5M, 28%** | 9.2M, 6% | 4,851 |
| 4 plies, beta + 150 | 58-73% | 98.6% to 99.5% | 31.9M, 21% | 11.3M | 2,878 |
| 3 plies, beta + 100 | 66-82% | 98.5% to 99.6% | 38.2M, 25% | 17.8M | 2,892 |
| 2 plies, beta + 100 | 63-75% | 98.9% to 99.6% | 35.1M | 34.1M | 2,442 |

| Below alpha, 4 plies | Held | Right |
|---|---|---|
| alpha - 50 | 35-54% | 85.7% to 91.2% |
| alpha - 100 | 27-44% | 90.1% to 94.5% |
| alpha - 150 | 23-35% | 92.4% to 95.9% |

Above beta it is right as often as reverse futility is where the tuner left it, and saves four
times what it spends. Below alpha it is not usable, as the margins said. Four plies keeps the side
to move at the leaves the same in both searches, which matters when the side to move reads itself
225 better.

**As built.** Off the PV, with no road to answer and the evaluation at or above beta, from
`ProbcutDepth` 5 the node is searched `ProbcutReduction` 4 plies shallower with a null window at
beta + `ProbcutMargin` 100; if that holds, the node returns it less the margin, and a win it found
as it stands. Three lines in `src/tune.h`. The shallow search runs in the node's own space before its
list exists, as the singular search does.

| Measure | E74 | E75 |
|---|---|---|
| bench | 1013724 | 1635489 |
| 279 searches of 6 games to depth 12 | 100.2M nodes, 58.4 s | 72.0M, 40.8 s: **30% less time** |
| 251 searches of 6 other games to depth 11 | 38.0M, 22.6 s | 30.9M, 17.3 s: 23% less |

Bench rose 61% and misleads again: 570,000 of its 622,000 more nodes are one position that is lost
by force, two openings add 95,000, and the other ten positions together search 43,000 fewer.

| Match | Result |
|---|---|
| Against E74, 8+0.08, [0, 10], 7 games at once | stopped at 1218 games, +384 -386 =448, **-0.6 +/- 15.1**, pairs [57, 138, 220, 138, 56], LLR -0.94 of 2.94, none on time |

Stopped by hand once it could no longer pass inside the cap: from an LLR of -0.94 the 782 games left
could end it only as FAILED or INCONCLUSIVE, and neither keeps it. **Not kept.** Reaching a depth
30% sooner bought nothing, so the plies it reaches are worth that much less: the nodes it saves are
the ones whose deeper search was doing the work. Part of the job was also already done. The singular
search cuts a node whose other moves reach beta as well, and on the same searches it did so at
half of the 618,000 nodes it was tried at, which are nodes above beta with a table move, the ones
this test would cut. `src/` is E74's; the tree is `external/build/e75`.

The same cut only from depth 7, where 86% of the wrong cuts are avoided for 64% of the nodes saved,
was played on E77's build against E77 (`external/build/e78/pc7`, bench 1156289): INCONCLUSIVE at the
cap, 2000 games, +605 -572 =823, **+5.7 +/- 11.2**, pairs [77, 218, 372, 261, 72], none on time. Not
kept either.

**Three more, counted on the same searches and not built:**

- *A cache of the prior's lists*, as E74 caches evaluations. 5.5% of lists were scored before for a
  cache of 1,024 lists and 12.0% for 65,536: the table already ends most second visits before a
  list is made. A list is 102 moves on average and 21% are longer than 128.
- *A reduction by an odd number of plies changes which side moves last*, and the scores of
  successive depths swing by 40 to 80 with that: a search to depth 1 reads 60 above the static
  evaluation, depth 2 reads 82 below depth 1, depth 3 38 above, depth 4 58 below. It shows in the
  reductions. At depth 4 and 5, a move reduced by one ply beat alpha at the reduced depth 0.55% of
  the time and again in full 83% of those times where the full search is even, and 1.21% and 46%
  where it is odd; of the reduced moves that failed, searched in full all the same, 0.75% and
  0.15% beat alpha. Reductions by two plies showed no such split, 49.4% and 49.7%. Moving the reduced
  search's bound 30 or 60 towards the side the parity is unfair to moved the searches and not what
  they found: at depth 2 and 3 the reduced moves searched again went from 120,000 to 218,000 and
  387,000 while those that then beat alpha stayed at 91,000, 91,000 and 90,000, and the last
  iteration a search finished took 2% more nodes for a mean depth of 10.40 where it had been 10.44.
  A node has only one move to find, and it finds another.
- *History in the reductions*, which E40 stopped at +8.0 +/- 21.3 and STATUS still listed
  (`external/build/e75/patch_lmrhist.py`). A reduced move beat alpha at full depth 0.30% of the
  time with history against it, 0.45% with none and 0.82% to 1.15% with history for it, so history
  does foretell it, by a factor of three at a base rate of one in a hundred. 84% of reduced moves
  have none or have it against them.

## E76: the clock spends by how long the best move has held

The clock gives every move a share and starts no iteration past half of it, whatever the search has
found. E73 tuned its seven numbers and gained nothing it could show. What it never had is a signal
from the search, so one was measured before it was built, on E74's engine.

**What foretells that another iteration will change the move.** 580 searches of 14 of E72's games
against syntaks in game order, 450,000 nodes each, every finished iteration from depth 6
(`external/build/e74/stability.py`):

| The best move has held for | 0 iterations | 1 | 2 | 3 | 4 | 5 | 6 | 7 or more |
|---|---|---|---|---|---|---|---|---|
| The next iteration names another | **33.9%** | 25.5% | 20.6% | 12.1% | 14.5% | 14.5% | 8.1% | **5.9%** |

| At this iteration the score | fell 60 or more | fell 25 to 59 | moved under 25 | rose 25 or more |
|---|---|---|---|---|
| The next iteration names another move | 28.8% | 22.0% | 14.4% | 8.9% |

Together they run from 53% just after a change with the score down 60, to 3.9% for a move held
three iterations with the score up 25. An iteration costs 1.75 times the one before at the median.
Of the 580 searches, 262 ended on a move held seven iterations or more, and 95 on one that had just
changed: the same threshold for both.

**Which rule.** 7,466 searches of 184 more of those games, each to 1.8M nodes, seven times what a
move gets at 8+0.08, with every iteration's nodes, score and move logged
(`external/build/e74/tmlog.py`). A rule is replayed over a search's iterations and ends where it
would have, and is right if it ends on the move the whole search chose. Every rule is scaled to
spend what the engine's rule spends, 260,500 nodes a move, so they differ only in where they spend
it (`tmsim3.py`). The 5,886 searches that finished an iteration past 900,000 nodes are counted.

| The engine's rule, at a budget of | half | 0.71 | 1 | 1.41 | twice |
|---|---|---|---|---|---|
| Ends on the long search's move | 72.7% | 74.0% | **75.6%** | 77.0% | 79.0% |

| Rule, as a percent of the engine's threshold | Against the engine's rule, at equal spend |
|---|---|
| 228 when the move has just changed, 43 less for each iteration held, never under 57, and 30% more for every 100 the score fell | **+2.43 +/- 0.39** |
| 207, 25 less, never under 46, the same for a fall | +2.43 +/- 0.39 |
| 245, 49 less, never under 57, nothing for a fall | +2.41 +/- 0.39 |
| 165, 21 less, never under 72, the same for a fall: the shares first guessed | +1.51 +/- 0.32 |
| The best of 885 rules on a quarter of the searches, read on the other three quarters | +1.65 to +2.29, **+2.00** on average |

Two points of agreement is what the engine's own rule gains from half as much time again. The top
twenty rules are within 0.12 of each other and differ in shape, so the shape is not what matters:
any rule that gives a move that has just changed about twice the threshold and one that has held
for four iterations about half of it does the same. A fall in the score adds little beside that.
The measure has a known lean: a move that changes back and forth between two near-equal moves
counts as much as one that is refuted, and a rule that waits on the first kind is paid for it here.

**As built.** `TimeStableMax` 228, `TimeStableStep` 43, `TimeStableMin` 57, `TimeFall` 30 and
`TimeFallMax` 100 in `src/tune.h`, as percents of the threshold `TimeIteration` already sets, which
stays 50, as do the hard limit and the share itself. A search given a fixed time for the move keeps
the old rule. Bench is unchanged, 1013724, since bench has no clock. The clock's tunables are now
twelve: a tune that leaves the clock out has five more names to exclude.

| Match | Result |
|---|---|
| Against E74, 8+0.08, [0, 10], 7 games at once | **PASSED**, 1066 games, +364 -293 =409, **+23.2 +/- 15.2**, pairs [39, 87, 216, 146, 45], none on time |

It did not win by spending more. Read from the games' own times (`external/build/e74/clockuse.py`),
it used 9.83 s a game to E74's 10.10 and 0.213 s a move to 0.219, and its searches ended a little
shallower on average, depth 11.83 to 11.99: the same clock, put where a move was still in doubt.

**The room left.** A rule that knew each search's future could end every one of the 5,886 on the
long search's move for 211,500 nodes a move, less than the engine's rule spends to be right three
times in four (`tmoracle.py`). The rule here takes 2.4 points of those 24, so a better sign that the
move is settled is worth looking for.

Bench 1013724 from `make`, `make release` and `make TUNE=on`; selftest and perft pass. The binary
that played is `external/baselines/e76.exe`; the logs, the simulators and the tree are in
`external/build/e74` and `external/build/e76`. The share of an iteration's nodes under its best
move, the sign chess programs add to this one, was logged for the same searches and adds nothing
here: a rule with it read +1.92 to +1.99 on the games it was not fitted on, to +1.85 without it,
and a model of whether the move is final fitted no better for knowing it (`tmsim4.py`).

Two more signs were logged the same way and add as little (`tmsim5.py`, `tmsim6.py`). How long the
reply to the best move has stood, or its line of three moves, shifts the share of unsettled moves
by a few points once the move's own hold is known, and rules with them read +1.48 to +1.85 on the
games they were not fitted on, to E76's +1.85. What the search before planned does foretell the
move. Where the game went as that search expected, 2,171 of the 5,886 searches, a best move other
than the one it had planned is not the long search's 43% to 64% of the time however long it has
held, and the planned one 6% to 29%. But time does not mend it: twice or three times the share for
such a move, and less for the planned one, read +0.07 to +0.31 over E76's rule in ten forms, each
+/- 0.13 to 0.22.

## E77: the head's two layers by pairs of inputs

After E74's cache the network is still the dearest part of a node, and E61 put scoring an
accumulator at as much as bringing it up to date. Read off the compiler's output, the scoring was
mostly sums across a register: the second layer is 16 dot products of 128 pools and the third 32
of 16 units, each its own call ending in a sum across, because E48 found that rows sharing a loop
were widened to 32-bit multiplies.

A layer's weights are now kept by pairs of inputs, `[pair][unit][which of the two]`. The two
activations of a pair are set in every pair of lanes of a register and multiplied into a register
of units at once, adjacent products added, so a layer is one multiply-add and one add for every
pair and register: as many multiply-adds as before, and none of the 48 sums across a register, each
of which was a call. The second layer keeps two sets of sums, turn about, so that an add does not
wait for the one before. The sums are the same integers added in another order.

Neither clang 15 nor gcc 12 finds that multiply-add from a loop over the lanes or from shuffles:
both widen and use 32-bit multiplies, which is slower than what it replaced. So on x86 it is asked
for by its builtin, `pmaddwd` for AVX2 and for SSE2, and everything else takes the same products
written as even lanes times even and odd times odd, each widened, which NEON has as one multiply,
or a plain loop for a compiler without that. All of them compute the same thing:

| Build | bench |
|---|---|
| clang, AVX2 | 1013724 |
| clang, no CPU assumptions (SSE2) | 1013724 |
| gcc, AVX2 and SSE2 | 1013724, 1013724 |
| the shuffle form forced on x86, 16 and 32 bytes | 1013724, 1013724 |
| the plain loop forced on x86, 16 and 32 bytes | 1013724, 1013724 |

Selftest passes 984,138,986 checks, which score random networks of every size through it, and perft
153 positions. Speed against E74's build, alternated, the same nodes in every row:

| Conditions | Before | Paired | |
|---|---|---|---|
| bench, five runs each | 2.24M nps | 2.34M | +4.4% |
| 203 searches of 5 games in game order, alone, three runs each | 36.6 s | 34.6 s | **+5.7%** |
| 28 games, seven engines at once, two runs each | 1229 knps | 1309 | **+6.5%** |

Not run on ARM: there it takes the shuffle form, which is right by the table above and untimed.
No match was played, since not one node differs. A cache of the prior's lists, the third thing a
node pays for, was counted in E75 and is not worth building.

**The three together against syntaks at full strength**, E74's cache, E76's clock and this: 8+0.08
each, 2 komi, `tools/match.py` with the 6s_4ply book at seed 1, 7 games at once, nothing else
running, back to back on 2026-11-12 (`external/build/e77/gauntlet.sh`):

| Engine | Result | Score | Lost by road, on flats |
|---|---|---|---|
| E77 | +70 -352 =78, **-222 [-256, -191]** | 0.218 | 116, 236 |
| E72 again, straight after | +65 -373 =62, -250 [-287, -217] | 0.192 | 112, 261 |

Paired game by game (`external/build/e77/paired.py`): +0.026 +/- 0.032 in score, about **+28 +/-
35**. The same E72 binary read -260 two days earlier, +10 +/- 37 against itself, which is what one
build moves between days. The gain is the size self-play's has shown against syntaks before, and
as before 500 games do not separate it from none.

| Match | Result |
|---|---|
| E77 against E72: the cache, the clock and the head together, 8+0.08, [0, 10], seed 2 | **PASSED**, 284 games, +129 -54 =101, **+94.0 +/- 31.8**, pairs [5, 13, 56, 38, 30], none on time |

A test that stops this early reads high. The parts say less: E76's +23.2, and about 15% more nodes a
second from E74 and this, 1.076 times 1.065 under a match's load. It used 9.80 s a game to E72's
10.07.

Bench 1013724 from clang and gcc, each for this machine and with no CPU assumptions, and from `make
release` and `make TUNE=on`; `make check` passes. The binary is `external/baselines/e77.exe`.

A profile-guided build was tried and left: gcc's, trained on bench and on four games in game order,
benched within 1% of plain gcc and of clang, alternated. clang's own needs a runtime this machine
does not have.

## E78: gen 14 listed four times

E71 listed gen 14 once (+44.7) and twice (+76.4, the network since). Listed four times, as gens 11
and 13 are, with E71's trainer, recipe and other lists to the byte (`external/build/e79/fit.sh`), the
fit took 17 minutes and scored better on every 6x6 group held out, against results:

| Held out | E71's f2, the network | Four times |
|---|---|---|
| 6x6 gen 10 | 0.409626 | **0.407610** |
| 6x6 gen 11 | 0.403621 | **0.401174** |
| 6x6 gen 13 20k | 0.431332 | **0.428122** |
| 6x6 gen 14 | 0.465092 | **0.461829** |
| 5x5 gen 11 | 0.382710 | 0.382844 |
| 7x7 gen 11 | 0.462166 | 0.461942 |

| Match | Result |
|---|---|
| Against E77, the same build with E71's network, 8+0.08, [0, 10] | INCONCLUSIVE at the cap, 2000 games, +610 -593 =797, **+3.0 +/- 11.1**, pairs [76, 218, 392, 241, 73], none on time |

About what E71's step from once to twice moved the loss, and nothing like what it played. Not kept:
the network is still E71's f2. The binary is `external/baselines/e79-f4.exe`, bench 1032641.

## E79: 6x6 from gen 10 on

The user asked whether the network still learned from the early generations. It did: E71's recipe
listed 6x6 gens 7 and 8, 5,000-node games from the first networks, and gen 9's 20,000-node games, and
gens 7 and 8 were the largest lists in it. E39 had found that dropping gen 7 lost 80, when it was a
large share of what 6x6 had. With gens 10 to 14 since, and a fit warm from E49, which had already
learned from those games, they were taken out (`external/build/e79/fit10.sh`): E71's f2 recipe to the
byte otherwise, gen 14 listed twice, the other sizes' first generations kept. 204.5M positions to
fit where f2 had 340.6M, in 4 minutes where it took 17.

| Held out, against results | E71's f2, the network | From gen 10 on |
|---|---|---|
| 6x6 gen 10 | 0.409626 | **0.398620** |
| 6x6 gen 11 | 0.403621 | **0.391274** |
| 6x6 gen 13 20k | 0.431332 | **0.419476** |
| 6x6 gen 14 | 0.465092 | **0.455665** |
| 5x5 gen 11 | 0.382710 | 0.382315 |
| 7x7 gen 11 | 0.462166 | 0.461647 |
| 8x8 gen 11 | 0.504366 | 0.504020 |

0.009 to 0.012 on every 6x6 group, four times what E71's step moved them and three times E78's, and
the other sizes a little better too. The engine reads within 0.49 of the fit on average on 6x6, 0.82
on 3x3, 8 at worst.

| Match | Result |
|---|---|
| Against E77, the same build with E71's network, 8+0.08, [0, 10] | **PASSED**, 666 games, +241 -174 =251, **+35.1 +/- 19.7**, pairs [18, 62, 126, 89, 38], none on time |

A test that stops this early reads high, and 0.01 of held-out loss played for less than E42's rate
of 10 Elo a thousandth would say: the early games taught something the loss does not measure, or
the rate does not hold this far. Only 6x6 was played.

This is the network now, bench 837239 from `make`, `make release` and `make TUNE=on`, and `make check`
passes. The binary that played is `external/baselines/e79-f5.exe`. Next: the same data fitted from
nothing, which now takes a fraction of the time it did.

## E80: where the gap to syntaks is, fifteen reductions, and what the evaluation is asked

Everything here is measured on E79's build, bench 837239, in trees of their own under
`external/build/e80`. Fifteen search changes and three fits were played and none is kept: the
engine is E79's.

**Depth in the games at 8+0.08.** E77's 500 games against syntaks (`e77-stc-match.ptn`), by move
number: the depth each side's last iteration reached and the time it took.

| Moves | Yapper depth | syntaks depth | Yapper s a move | syntaks s a move |
|---|---|---|---|---|
| 3-10 | 12.4 | 14.6 | 0.185 | 0.464 |
| 11-20 | 12.4 | 13.9 | 0.222 | 0.230 |
| 21-30 | 12.1 | 13.0 | 0.256 | 0.200 |
| 31 on | 10.4 | 11.6 | 0.216 | 0.140 |

STATUS had syntaks at depth 18 to Yapper's 13, from E34. It is 1.5 plies at equal time now and 1
later. Of 352 losses 236 are on flats and 116 by road, in games of 50 moves at the median; Yapper's
own score stays under -0.5 from move 13, 24 and 36 at the quartiles, and in 125 only after move 30.
In the 78 draws its own score was +1.3 at the median twenty of its moves before the end.

**Both to a fixed depth, no clock.** `external/build/e79/fixeddepth.sh`, 200 games a leg on the same
openings. A depth is each engine's own count.

| Yapper - syntaks depth | Result | Elo | Yapper ms a move | syntaks ms a move | Yapper won by road | lost by road |
|---|---|---|---|---|---|---|
| 6 - 6 | +190 -6 =4 | +552 +/- 130 | 2.7 | 8.7 | 158, in 23 moves at the median | 1 |
| 8 - 8 | +135 -48 =17 | +162 +/- 50 | 19 | 31 | 63 | 18 |
| 10 - 10 | +78 -92 =30 | -24 +/- 42 | 76 | 66 | 15 | 39 |
| 12 - 12 | +61 -113 =26 | -93 +/- 46 | 260 | 187 | 11 | 37 |
| 10 - 12 | +31 -150 =19 | -238 +/- 54 | 64 | 144 | 1 | 54 |

Yapper's ply costs 1.85 times the last from depth 10 to 12 and syntaks's 1.7. The last leg is the
games at 8+0.08 without the clock, and reads what they read: about 90 at equal depth and the rest
from the plies syntaks is ahead.

**A forced road of k plies, by the depth that first reports it.** `external/build/e79/roadprobe.py`,
on positions k plies before the end of 173 of Yapper's own self-play games that ended by road, kept
when Yapper to depth 10 says a win in exactly k. That choice favours Yapper, most in the last row.

| Road in | Positions | syntaks | Yapper |
|---|---|---|---|
| 3 plies | 138 | 33 by depth 2, none at 3-4, 79 at 5-7, 26 not by 7 | 87 by depth 2, 26 at 3-7, 25 not by 7 |
| 5 plies | 84 | 1 by depth 5, 27 at 6-7, 32 at 8-9, 24 not by 9 | 43 by depth 5, 22 at 6-7, 9 at 8-9, 10 not by 9 |
| 7 plies | 46 | none by 7, 12 at 8-9, 14 at 10-11, 20 not by 11 | 21 by 7, 17 at 8-9, 8 at 10 |

syntaks's `seldepth` is never more than a ply past its depth, where Yapper's is two, and its depth 7
is 6,400 nodes on the 7-ply positions to Yapper's 22,700. It sees roads later at a depth, searches a
third of the tree and wins at equal depth 12: what carries it is how it judges quiet positions,
by its evaluation or by which moves it reduces. That is all the probing of it there will be.

**What a ply more of reduction costs and finds** (`diag` tree, `lmrtab.py`, `lmr-cf*.txt`). 480
searches of 12 self-play games, 143.6M nodes, with every reduced move searched one and two plies
shallower first, counted only.

| Place in the list | Reduced moves | Mean reduction | Beat alpha in full | Nodes under them |
|---|---|---|---|---|
| 4-7 | 15.7M | 1.2 | 1.77% | 67% |
| 8-15 | 23.7M | 1.7 | 0.43% | 52% |
| 16-31 | 17.7M | 2.8 | 0.089% | 31% |
| 32-63 | 10.1M | 3.6 | 0.019% | 12% |
| 64 on | 6.2M | 3.3 | 0.002% | 5% |

Shares count a subtree again under its ancestors. A move past the 32nd at depth 10 and up costs 4
nodes. One ply more of reduction cuts a reduced search to 28% to 36% of its nodes from depth 8 and
lets go of 35% to 50% of the moves that were right in full, at every depth and place: the price of
a miss for a node saved is level by depth and within a factor of 2 to 4 across the list. SPSA has
evened the formula out, and a different shape of it has nothing to find.

**What a player would say of the move, against whether it beat alpha** (`feattab.py`, `feat.txt`).
1,094 searches of 24 other games, 314.7M nodes, 55.8M reduced moves at depth 6 and up, of which
0.190% beat alpha in full. Lift is that rate against moves at the same place in the list, so it is
what the order does not already hold.

| Fact | Share of moves | Share of reduced nodes | Lift |
|---|---|---|---|
| Evaluation under alpha by 300 or more | 13.2% | 4.9% | 0.09 |
| under by 150 to 300 | 15.9% | 9.0% | 0.22 |
| under by 50 to 150 | 21.0% | 18.9% | 0.50 |
| over by 50 to 150 | 14.3% | 21.5% | 1.95 |
| over by 150 or more | 10.7% | 15.0% | 4.28 |
| Improving / not | 35.8% / 64.2% | 35.2% / 64.8% | 1.87 / 0.62 |
| Table entry a lower bound / an upper bound | 13.1% / 69.1% | 12.7% / 64.6% | 1.94 / 0.6-0.7 |
| Leaves a road to finish by a placement | 2.2% | 6.5% | 2.36 |
| by a spread only | 3.1% | 4.8% | 3.66 |
| A spread that wins no top | 30.8% | 10.0% | 0.56 |
| A stone placed beside nothing | 3.2% | 3.4% | 0.26 |
| A wall beside none of theirs | 2.5% | 1.0% | 0.53 |
| On the square of their last move | 6.6% | 8.6% | 1.84 |
| Three or more squares from it | 38.0% | 36.1% | 0.77 |
| A flat with under 12 stones left, at places 16-31 / 32 on | | | 2.85 / 16.2 |

The evaluation against alpha separates 47 to 1, and no fact about the move comes near it. Of the
Tak facts, a move that leaves a road to finish is the one a late move is likeliest to be, and a flat
late in the game is ranked far lower by the order than it plays.

**Candidates**, each a tree of its own in `external/build/e80`, timed to depth 12 on 263 searches of
6 games (E79: 83.2M nodes, 49.3 s):

| Tree | Change | bench | To depth 12 |
|---|---|---|---|
| `below` | reduce 1 more with the evaluation 100 under alpha, 2 more at 300 | 780918 | 45.6 s, -7.5% |
| `lmpbelow` | half the late-move count with the evaluation 150 under alpha | 751678 | 44.6 s, -9.5% |
| `evaldir` | `below`, and 1 less with the evaluation 150 over alpha | 762700 | 47.3 s, -3.9% |
| `lateflat` | a flat with under 12 stones left is reduced as the 12th move at most | 847472 | 51.4 s, +4.2% |
| `threat` | 1 less for a move that leaves a road to finish | 762406 | 65.3 s, +33% |
| `idle` | 1 more for a spread that wins no top, a stone beside nothing, a wall beside none of theirs | 670528 | 56.6 s, +15%: not played |

`idle` reduces more and takes longer. Why was not found: a reduced search that beats alpha and
fails in full is only about half of the 12% of nodes spent searching again, so there is little
there to explain 15%.

**Round one**, each alone against E79, 8+0.08, [0, 10], 7 at once, the night of 2026-11-12:

| Tree | Result |
|---|---|
| `below` | **FAILED**, 460 games, +118 -161 =181, **-32.6 +/- 21.7**, pairs [18, 70, 86, 49, 7] |
| `lmpbelow` | INCONCLUSIVE at the cap, 2000 games, +619 -592 =789, **+4.7 +/- 11.3**, pairs [71, 239, 363, 246, 81] |
| `evaldir` | **FAILED**, 1356 games, +388 -428 =540, **-10.3 +/- 14.0**, pairs [65, 166, 241, 156, 50] |
| `lateflat` | **FAILED**, 848 games, +234 -271 =343, **-15.2 +/- 16.2**, pairs [37, 91, 189, 86, 21] |
| `threat` | INCONCLUSIVE at the cap, 2000 games, +615 -576 =809, **+6.8 +/- 11.4**, pairs [77, 223, 367, 250, 83] |

Nothing passed. The evaluation under alpha held the widest spread in the counts, 47 to 1, and
reducing by it lost the most: how often a move beats alpha does not say what missing it costs. The
moves that beat alpha from far under it are the ones that show the other side's last move was
wrong, and a search that reaches them a ply or two later believes that move. It is what E55 and
E75 found of futility and of a shallow cut below alpha. `evaldir` is `below` with a ply back over
alpha, and reads 22 better than it, which is what round two's `above` tests alone.

`threat` is E36's ns3 and E21 again, which lost 27 by sparing such moves any reduction; a ply less
costs a third more time to depth 12 and reads level or a little ahead. `idle` is E55's quiet
spreads. Both should have been read off the log before a night was spent on them.

**Round two**, three the log does not hold, the morning of 2026-11-13. Timed on 240 searches of 6
games to depth 12 (E79: 52.2M nodes, 28.8 s):

| Tree | Change | bench | To depth 12 |
|---|---|---|---|
| `forced6` | a road to answer with 6 or fewer moves that may stop it costs no depth | 829876 | +1.7% nodes |
| `forced12` | the same with 12 or fewer | 870095 | +17% nodes, +22% time against the same tunable build at 0 |
| `above` | 1 less with the evaluation 150 over alpha | 813595 | +10% nodes, +8.5% time |

With no limit on the replies the extension doubles the nodes to depth 12; with 1, 3 or 6 it costs
the same 1.5% to 1.8%.

| Tree | Result |
|---|---|
| `forced12` | **FAILED**, 878 games, +249 -296 =333, **-18.6 +/- 17.3**, pairs [41, 116, 165, 83, 34] |
| `above` | INCONCLUSIVE at the cap, 2000 games, +600 -600 =800, **-0.0 +/- 11.6**, pairs [86, 231, 368, 227, 88] |
| `forced6` | Stopped by hand at 1442 games, +415 -434 =593, **-4.6 +/- 13.3**, LLR -2.07 of -2.94 |

Eight tests in two rounds, and each trade of nodes for sight came out level or behind, whichever
way it went: what E75's cut found at 30% less time and E21, E36 and E55 before it.

**Where the width that no reduction reaches is** (`answer.txt`, the `diag` tree again, 517 searches
of 12 games, 100.6M nodes). Nodes under each kind of move as a share of all nodes, by the parent's
depth, a subtree counted again under its ancestors:

| Parent's depth | Second and third moves, quiet node | They beat alpha | Every reduced move | A road to answer: first reply | later replies |
|---|---|---|---|---|---|
| 4-5 | 32.4% | 11.6% | 34.4% | 6.1% | 7.3% |
| 6-7 | 42.7% | 8.1% | 34.9% | 8.8% | 8.3% |
| 8-9 | 44.4% | 5.4% | 30.4% | 11.3% | 7.5% |
| 10 on | 67.6% | 3.2% | 38.0% | 16.6% | 6.6% |

Reductions start at the fourth move, `LmrMoves`, a default neither SPSA run moved, so the second
and third are searched to full depth and hold more of the tree than every reduced move together.
The table would give the second move nothing below depth 8 either, since it rounds 0.93 down.
A reply past the third at a node with a road to answer beats alpha 0.9% of the time or less from
depth 6 and is one node 43% to 99% of the time; the later replies together are a fifth of what the
second and third moves hold, too little to be worth reducing first.
The leaf search is 35.1% of all nodes at the leaf itself, 6.5% a reply deeper and 1.0% beyond.

The score moves by 24 to 36 from one iteration to the next at depths 8 to 12 and has no swing by
odd and even from depth 7, so the window is centred where it should be (`iters.py`).

**Round three: the second and third moves reduced.** A least reduction for them from depth 3, on
240 searches of 6 games to depth 12 (E79: 52.2M nodes, 25.9 s):

| Tree | Change | bench | To depth 12 |
|---|---|---|---|
| `early` | a ply at least | 677698 | 41.6M nodes, 19.6 s, -24% |
| `early2` | two plies at least | 667063 | 38.7M nodes, 18.1 s, -30% |
| | a ply, off the PV only | | 49.1M nodes, -6% |
| | a ply, the third move only | | 46.1M nodes, -12% |
| | a ply, from depth 6 | | 44.3M nodes, -15% |

Most of it is at PV nodes: the second and third moves of the root and of the line under it are
each a whole search at full depth.

| Tree | Result |
|---|---|
| `early` | **FAILED**, 526 games, +137 -179 =210, **-27.8 +/- 19.9**, pairs [15, 83, 107, 45, 13] |
| `early2` | **FAILED**, 234 games, +41 -103 =90, **-94.3 +/- 32.2**, pairs [19, 41, 42, 13, 2] |

The largest share of the tree that is not reduced is the share that most needs its depth: a
quarter less time to depth 12 cost 28, and 30% less cost 94. E75's table says why a smaller tree is
so hard to come by here: with the evaluation 200 to 299 over beta a node at depth 9 or more still
ends under it one time in five, and 400 under alpha it recovers three times in ten. A margin that
cannot foretell the search cannot stand in for it.

**Round four: the other way, on two settings neither SPSA run moved.** `LmrMoves`, `LmrCutNode`
and `LmrPvNode` are whole numbers with a step of 1, and both runs left them at their defaults,
while `LmrBase` went 50, 39, 25 and `LmrDivisor` 160, 170, 183: less reduction each time. To
depth 12 on the same 240 searches, in the tunable build (52.2M nodes, 26.4 s):

| Setting | Nodes | Time |
|---|---|---|
| `LmrMoves` 5 | 62.7M | +24% |
| `LmrMoves` 6 | 74.2M | +48% |
| `LmrMoves` 8 | 106.3M | +115% |
| `LmrPvNode` 1 | 66.9M | +30% |
| `LmrPvNode` 2 | 91.6M | +82% |
| `LmrCutNode` 0 | 56.0M | +7.6% |
| `LmrCutNode` 2 | 51.7M | +0.8% |

`lmr5` (bench 977750) and `cut0` (bench 807399) play.

| Tree | Result |
|---|---|
| `lmr5`, reductions from the fifth move | **FAILED**, 1716 games, +512 -540 =664, **-5.7 +/- 11.8**, pairs [63, 208, 338, 192, 57] |
| `cut0`, no extra reduction at a cut node | **FAILED**, 1720 games, +487 -515 =718, **-5.7 +/- 11.7**, pairs [61, 221, 312, 217, 49] |

Twelve tests in four rounds, none ahead: every trade of nodes for accuracy, in either direction,
comes out level or behind. The reductions are where the tuner left them because nothing near them
is better.

**Where the evaluation and the search part.** With the reductions settled, the question became
what the evaluation gets wrong. The instrumented copy counts, at every node off the PV with no road
to answer, whether the search ends on the side of beta the evaluation said (`diagnode 1`,
`nodetab.py`): 60 of Yapper's own games from `above.ptn`, each move searched to 300,000 nodes,
532M nodes in all. Lift is a kind of node's failures against what its own margins and depths
would give.

| What stands on the board | Share of nodes | Lift, evaluation over beta | Lift, at reverse futility's returns |
|---|---|---|---|
| The other side has a road by spread | 7% to 8% | 3.3 to 4.0 | **11.0**: 4.5% of the returns, 57% of the wrong ones |
| 5 stones or fewer left | 24% to 30% | 1.4 to 1.6 | 1.9 to 2.4 |
| The evaluation fell over the last two plies | 23% to 36% | 1.4 to 1.7 | 1.9 to 3.6 |
| 5 walls or more, a stack of 5 or more | 27% to 33% | 1.2 to 1.5 | 1.6 to 2.2 |

All of it is known. The road by spread was acted on four ways in the search and lost each time
(E23, E41 twice, E54's r5), `improving` in reverse futility lost as ns4, and the late game, walls
and stacks are E61's table again on E79's network. A flat lead against the evaluation showed a lift
of 1.5 on positions from the match against syntaks and 1.0 to 1.2 on Yapper's own, so it is not one.

**On the game's line and off it.** 8882 positions of 300 of those games, and 17,764 a move away,
by two moves drawn evenly from each one's legal moves; 4613 of those ended the game or forced it
and are left out. Each read by its evaluation and a depth 12 search from an empty table
(`offline.py`, `offcond.py`). The search's score less the evaluation, at the same evaluation:

| Evaluation, side to move | On the line | A move off it |
|---|---|---|
| -250 to -100 | +19 | **+178** |
| -100 to 0 | +10 | **+151** |
| 0 to 100 | -2 | **+141** |
| 100 to 250 | -8 | **+148** |
| 250 to 500 | +56 | +182 |

On a game's line the evaluation is level with the search. After a move a game would not hold it is
a flat and a half short for the side to move, at every evaluation, and no shallow search finds the
difference: against depth 12 the same positions read -230 static, -126 at depth 1, -176 at depth
2 and -143 at depth 4, where the game's own read -7, +69, -15 and -16 (`offdepth.py`). Datagen
leaves a game's line only by a move within 0.4 of a flat of the best, so no network has been
fitted on such a position, and most of the tree is made of them.

**The node's expected type sorts it better than any fact on the board.** The same count by whether
the node is a null window expected to fail high, and by which of its parent's moves led to it
(`cametab.py`). The share ending at or over beta, at depth 6 to 8:

| Evaluation against beta | Expected to fail low | Cut, by the first move | Cut, by the 2nd to 15th | Cut, by the 16th or later |
|---|---|---|---|---|
| 400 or more under | 5.7% | 76.1% | 72.2% | 84.7% |
| under 50 under | 22.7% | 82.9% | 90.6% | 96.0% |
| under 50 over | 26.2% | 85.5% | 93.1% | 97.4% |
| 200 to 299 over | 33.9% | 97.3% | 98.8% | 99.9% |
| 400 or more over | 56.1% | 99.4% | 99.7% | 100.0% |

At a node expected to fail low the evaluation says next to nothing: 400 over beta it holds 56% of
the time, and at depth 9 or more 20%. At one expected to fail high it hardly matters either: 400
under beta, three in four still end over it. Reverse futility's own returns, sampled and searched
all the same: wrong **8.8%** of the time at a node expected to fail low, 2.6% at a cut node reached
by the first move, 1.5% by the 2nd to 15th and 0.4% by the 16th or later. It treats them alike.

A generic fact about an alpha-beta tree and not one about Tak. To depth 12 on 1145 searches of 24
of Yapper's own games, in a tunable build (403.7M nodes; 6 games gave figures 20% apart in either
direction, so those are not used):

| Setting | Nodes |
|---|---|
| No reverse futility at a node expected to fail low | +3.7% |
| To depth 6, 8 and 12 at a node expected to fail high | -2.4%, -9.3%, -3.9% |
| By 40 a ply at one, for 55 | -12.9% |
| To depth 12 by 40 a ply, and by 70 | -25.8%, +6.7% |

**Round five.** `rfplow` (bench 831463), `rfpdeep` to depth 8 (934899) and `rfpmargin` at 40
(1049113), each alone against E79.

| Tree | Result |
|---|---|
| `rfplow`, no reverse futility at a node expected to fail low | **INCONCLUSIVE** at the cap, 2000 games, +596 -580 =824, **+2.8 +/- 10.9**, pairs [68, 232, 383, 250, 67] |
| `rfpdeep`, to depth 8 at a node expected to fail high | **FAILED**, 1014 games, +284 -320 =410, **-12.3 +/- 14.9**, pairs [38, 124, 209, 108, 28] |
| `rfpmargin`, by 40 a ply at a node expected to fail high | **FAILED**, 1102 games, +305 -342 =455, **-11.7 +/- 14.6**, pairs [43, 135, 224, 114, 35] |

Nodes that hold 99.4% of the time or better, returned at, cost 12; the returns that are wrong 8.8%
of the time, searched, gain nothing to measure. The share of a class that holds is not what a
return there costs: the few that do not hold are the moves the search is there to find. Fifteen
tests in five rounds, none ahead.

**A pilot of games a move off the line.** `external/data/pilot15`, generation 150 in the files so
that no fit takes it for gen 15: 98,000 games by E79 at 20,000 nodes on 15 jobs in 2 hours 43
minutes, 5.5M scored positions. Every game starts from a position of one of Yapper's own match games
since E74 (25,984 games, none with another engine) and one legal move drawn evenly, kept when
Yapper's own depth 6 search says the move gave up 0.4 to 7 flats (`offseeds.py`: 146,085 seeds of
300,000 positions, 3.8 flats at the median). The seed's plies are book plies, unscored, so the
format is unchanged and the move is not pinned on the positions before it. 23.3% drawn, and takref
replayed 49 games without a fault.

E79's recipe to the byte with the pilot listed four times beside it (`fitp.sh p4 4`), 4 minutes 45
seconds. Held out, against results:

| Held out | E79, the network | With the pilot |
|---|---|---|
| 6x6 gen 10 | 0.398620 | **0.397642** |
| 6x6 gen 11 | 0.391274 | **0.389898** |
| 6x6 gen 13 20k | 0.419476 | **0.417795** |
| 6x6 gen 13 60k | 0.416370 | **0.413971** |
| 6x6 gen 14 | 0.455665 | **0.453978** |
| 5x5 gen 11 | 0.382315 | 0.382394 |
| 7x7 gen 11 | 0.461647 | 0.461502 |
| 8x8 gen 11 | 0.504020 | 0.504157 |

Better on every 6x6 group, by 0.0010 to 0.0024, on games it holds none of: positions a move off
the line teach something the games' own positions use. Bench 1032662, `external/baselines/e80-p4.exe`.

The gap off the line did not move. The same 300 games and moves read by the pilot's network and
its own depth 12 search: +145 to +181 at evaluations from -250 to 250, where E79's read +141 to
+178, and -5 on the line for -7. The pilot cannot say whether the gap can be taught: a game gives
one position a move off the line, its first, so the 98,000 of them were 0.17% of what the fit
read, and the other 5.4M are positions of games played on properly from there. What the held-out
loss gained is as likely 5.5M fresh positions from the newest engine as where they started.

| Match | Result |
|---|---|
| The pilot's network against E79, 8+0.08, [0, 10] | Stopped by hand at 1014 games, +316 -294 =404, **+7.5 +/- 15.9**, pairs [37, 117, 182, 129, 42], LLR +0.38: heading for the cap, and the machine was wanted for the two tests below |

**The search's own positions.** The user's question: why a position one move off a game, when the
evaluation is asked about the positions of the search? So a copy of datagen and the search
(`external/build/e80/stub`, bench 837239 with it off) searches a position of one of Yapper's own
games to 20,000 nodes, draws six of the nodes where that search asked the evaluation, evenly and
with their paths, and searches each to 20,000 nodes itself. 3.3M positions in 2 hours 13 minutes on
15 jobs, from 2.18M positions of 26,586 games (`stubdata`, generation 151, a placeholder outcome,
and a README that says they are no training data: a record stops after its one search).

24.9% are a forced result inside that search. On the other 2,476,740 (`treetab.py`), the search's
score less the evaluation, for the side to move:

| | Share | Score less evaluation | Spread |
|---|---|---|---|
| Every position | | **+149** | 230 |
| 1 ply into the tree, 2, 3 to 4, 5 to 6, 7 to 8, 9 to 11, 12 or more | 4%, 5%, 20%, 26%, 25%, 18%, 2% | +180, +141, +148, +147, +150, +148, +142 | 212 to 237 |
| The root's side to move, the other side | 47%, 53% | +141, +156 | 231, 228 |
| The game at ply 8-19, 20-39, 40-59, 60-89, 90 on | 14%, 30%, 28%, 26%, 3% | +94, +114, +129, +221, +341 | 131, 160, 193, 304, 442 |
| Evaluation -250 to -100, -100 to 0, 0 to 100, 100 to 250 | 7%, 7%, 10%, 18% | +77, +91, +104, +120 | 199 to 212 |

The flat and a half of the one-move test is the whole tree's, at every depth into it and for both
sides, where a game's own positions read level. The side to move is 4.6 flats ahead on average:
most of the tree follows a move the other side would not play. Only 30% of the squared gap is the
shift; the search is worse for the side to move than the evaluation says 22% of the time, better by
300 or more 19% of the time, and where the evaluation is within 250 of level the search's sign
differs 21% of the time.

**Can the network learn them?** The trainer was rebuilt from git (E70's `nntrain.c` at 2a354a6 with
E49's network, bench 1485338) with one change, that a record of generation 151 is fitted to its
search's score alone; with no new data it gives E79's network byte for byte (`fitx.sh v5 0`). With
the tree's positions listed four times, 10M of 214M (`t4`), on the 154,962 it holds out
(`evaldump.sh`, `gate.py`: the same positions and scores, each network's own evaluation):

| Network | Mean gap | Spread | Correlation | Search under a bound 55, 110, 165 below the evaluation | Sign wrong within 250 of level |
|---|---|---|---|---|---|
| E79 | +148.3 | 230.0 | 0.890 | 13.4%, 7.6%, 4.3% | 20.6% |
| With the tree's positions | +125.8 | 224.4 | 0.893 | 15.7%, 8.8%, 4.8% | 20.5% |
| Lambda by the end, below, no tree positions | +137.1 | 224.7 | 0.891 | 14.4%, 8.4%, 4.7% | 20.7% |

The mean moved by 22 and the spread by 2%, no more than a fit that never saw them. The gate set
beforehand was that the spread must fall and not only the mean, so `t4` is not played: a shift for
the side to move mostly cancels in a search. Held-out games read 0.0007 to 0.0013 better with them.
Either this shape cannot see what the search finds there, or a warm fit at this weight cannot be
moved to: E81 fits shapes from nothing on the same positions to tell which.

**Lambda by how near the end a position is.** The user's idea. On a game's positions the search's
score moves 0.71 to 0.75 for a point of evaluation before ply 40 and 1.24 to 1.37 after ply 60,
and late is where the network is furthest from the search. `NT_LAMBDA_END=0.4,10,40` in the rebuilt
trainer: on 6x6 the search's share of the target is 0.4 within 10 plies of the game's last, 0.7
from 40 plies out, a line between (`fitx.sh le 0 0.4,10,40`, bench 687904). Its held-out loss
against results is better by 0.0006 to 0.0020 and means nothing: a target nearer the results always
scores nearer them, E42. So it plays whatever the loss says.

**What the swing goes with.** The 154,962 held-out tree positions against what stands on the board
(`featdump`, `feattab.py`): the share of the gap's variance that lies between the bins of each fact.

| Fact | Share | The gap across its bins |
|---|---|---|
| The fewer stones left | 6.4% | +92 with 20 or more, +293 with 2 or fewer |
| The game's ply | 5.9% | +81 before 20, +324 from 90 |
| Tops the side to move's best spread wins | 5.2% | +111 for one, +320 for four or more |
| Its spreads that win a top | 3.5% | +95 to +233 |
| Its tallest stack | 3.4% | +86 to +243 |
| The other side has a road by spread | 1.5% | +27 with one, +155 without |
| Everything about the other side's spreads, walls and stacks | 0.6% to 1.8% each | |
| Squares a placement from a road threat, either side | 0.1% | |
| Seven of them crossed, 771 cells | **11.0%** | |
| The evaluation's own size and the stones left | **13.4%** | |

No fact a node could count carries the swing: all of them together hold a ninth of it, and the
evaluation's own size with the stones left holds more, which is scale and not sight. The rest is
what the search finds.

| Match | Result |
|---|---|
| Lambda 0.4 near the end against E79, 8+0.08, [0, 10] | Stopped by hand at 178 games, +54 -50 =74, **+7.8 +/- 34.7**: the user called it a few Elo at most with larger things to look for. Not measured, not kept |

## E81: shapes on the search's own positions, a perfect order, and the target's look-ahead

E80 found the evaluation level with the search on a game's positions and 230 off, position by
position, on the positions the search asks it about, and that a warm fit of the network on those
positions moved the mean and not the spread. Every shape so far, E42 to E61, was judged on games'
positions. So: each shape fitted from nothing by one trainer on the same data, and read on tree
positions it holds out.

The trainer is E61's GPU prototype, `gproto`, copied to `external/build/e81` and taught that a
record of generation 151 is a tree position, fitted to its search's score alone and reported apart:
the gap, its spread, and how often the search ends under a bound below the evaluation. 6x6 gens 10,
11, 13 and 14 once each and E80's tree positions four times: 60.0M positions to fit, 4.0M held out,
619,848 of them tree positions. 3 epochs (`run.sh`).

| Shape | Parameters | Games held out: target / results | Tree: loss | Gap | Spread | Search under a bound 55, 110, 165 below |
|---|---|---|---|---|---|---|
| E79's network, warm, no tree positions (E80) | 2.4M | | | +148.3 | 230.0 | 13.4%, 7.6%, 4.3% |
| The engine's shape, 64 templates a view | 2.4M | 0.507479 / 0.435931 | 0.484680 | +119.7 | 233.2 | 18.3%, 10.7%, 6.0% |
| Feature map, 16 filters, 3x3 box with the rank and file | 278k | 0.512000 / 0.446065 | 0.491347 | +140.5 | 253.2 | 17.5%, 10.7%, 6.3% |
| Both: the engine's templates with the 16-filter map's pools beside them | 2.7M | 0.509822 / 0.440290 | 0.486087 | +122.9 | 239.6 | 18.2%, 10.8%, 6.1% |
| Feature map, 32 filters | 513k | 0.511449 / 0.444918 | 0.490281 | +137.6 | 249.7 | 17.6%, 10.7%, 6.3% |

No shape reads the tree's positions better than the engine's own, and its own, from nothing with a
sixth of its fit made of them, reads them with the spread E79 has without ever seeing one: 233 to
230. The map is worse on games as well, by 0.010 against results, at 16 filters and at 32, and
beside the engine's templates it takes away rather than adds; E61's tie was on gens 7 to 11. The
swing between the evaluation and the search on the search's own positions is not on the board for a
static shape to read: seven facts a node could count hold a ninth of it (E80), and a depth 4 search
of the same position still leaves most of it.

**The engine's shape by width**, the same fit:

| Templates a view | Parameters | Games held out: target / results | Tree spread |
|---|---|---|---|
| 16 | 0.6M | 0.509288 / 0.440447 | 245.1 |
| 32 | 1.2M | 0.507470 / 0.436939 | 235.4 |
| 48 | 1.8M | 0.508377 / 0.437630 | 236.6 |
| 64, the engine's | 2.4M | 0.507479 / 0.435931 | 233.2 |
| 96 | 3.6M | 0.515719 / 0.448988 | 255.8 |
| 128 | 4.8M | 0.514747 / 0.446694 | 250.7 |

Level from 32 to 64, a thousandth against results, which is a seed's spread. 96 and 128 fit worse
than 64 as well as holding out worse, so three epochs of this schedule have not fitted them and
their rows say nothing about width; E42 found 256 no better with a proper fit. Half the width for
the same judgement would be a faster search, not a better one.

**What knowing every node's best move would save** (`oracle.py`, the instrumented copy with
`diagnocut 1`: the table gives its move and never a cutoff). 650 positions of 48 of Yapper's own
games, each searched to depth 12 from an empty table and then again at once, the table still
holding the first search's best move at every node it reached:

| Search | Nodes |
|---|---|
| As the engine plays | 253.4M |
| The table's cutoffs off, first search | 323.4M |
| The same again, every reached node's best move known | 324.4M |

A position's second search takes 0.84 of its first at the median, 0.65 and 1.08 at the quartiles,
and the total is level: the few large trees grow as often as they shrink, since a different order
is a different tree. The order is already within a sixth of what any prior could give it. A better
prior cannot make the tree much smaller by ordering it; only by saying what need not be searched,
which is trust in a reduction, and E80's fifteen tests are what that costs today.

So neither half of the idea the night started from holds a large step: no shape reads the
positions better, and the order has little left to give.

**The target's look-ahead.** E68 took a position's score in the target as the mean of the next 4
scored plies' and gained 16.3; no other number was tried. E66 found syntaks reading a level position
as lost about six plies before Yapper does, and scores from further down the same game are the one
place a fit can learn that from. E79's recipe to the byte by the rebuilt trainer, which gives E79's
network byte for byte at `--smooth 4` (`SMOOTH=n fitx.sh`):

| Smoothed over | Bench | 6x6 gen 14 held out, against results |
|---|---|---|
| 4, E79 | 837239 | 0.455665 |
| 8 | 1029147 | 0.454375 |
| 16 | 1065656 | 0.452723 |

The loss means nothing here, as with any target nearer the results. Each plays E79.

| Match against E79, 8+0.08, [0, 10] | Result |
|---|---|
| Smoothed over 8 | **INCONCLUSIVE** at the cap, 2000 games, +603 -578 =819, **+4.3 +/- 11.0**, pairs [66, 234, 383, 243, 74] |
| Smoothed over 16 | **FAILED**, 626 games, +177 -227 =222, **-27.8 +/- 20.3**, pairs [29, 93, 111, 59, 21] |

Four plies is about right: eight is level with it and sixteen loses. A score from far down the
game is nearer the result, and that pulls the fit as a lower lambda does, which has lost before.

Nothing here is kept, and the engine is E79's. What the night rules out is worth more than what it
found: the evaluation's error on the search's own positions is not a shape's to fix, the order has
a sixth left to give, and the target's look-ahead is where it should be. What has paid every time
it was tried is a generation of games from a stronger engine, 30 to 45 a step: E69, E71.

## E82: the search learns the evaluation's error by move

E80 found the evaluation 149 short for the side to move, with a spread of 230, on the positions the
search asks it about, and E81 that no shape of network reads that swing off the board. The other
place to look is the search itself: whether the error of one node says anything about the error of
another node of the same search.

**It does.** E80's tree samples are six nodes of one search each, with the evaluation and a fresh
search's score (`external/build/e82/icc.py`, 1.98M nodes of 426,527 searches of own games, no road
to answer). Pairs of nodes of one search, by the error for the side to move:

| Pair | Pairs | Correlation of the two errors |
|---|---|---|
| The other side to move | 1,850,534 | +0.002 |
| The same side to move | 2,003,177 | +0.195 |
| The same side, nothing of the path shared | 1,003,014 | +0.178 |
| The same side, three plies of path or more shared | 278,557 | +0.247 |
| The same side, reached by the same move | 26,628 | +0.337 |
| The same side, the same own move before | 151,201 | +0.331 |

Nothing carries from one side to the other, so it is not that one colour stands better than the
evaluation says. A fifth of the swing belongs to the side and the search, and a third to the move:
after a given move by the other side, the side to move is better off than the evaluation says by
much the same amount wherever in the tree the move was played. Seven facts of the board held a
ninth (E80).

E74 had counted this from the other end, a running mean of the error by a key of the position,
and not built it: one number for each side took the mean error at depth 5 from 126 to 88, the last
move as a key to 88 as well, four keys summed to 82, "and a constant is only a margin the tuner
already set". That count was right about the constant and wrong about the keys, as the table above
and the matches below say: what a key adds to the mean over every node is small, and what it adds
at the nodes a margin decides is the point.

**The change.** This is the correction history of chess engines, with its keys taken from the
table above: generic, and said to be. The search keeps, for each side to move, what its finished
nodes found beyond the evaluation: in one slot for the side, and beyond that in a slot for the move
that led to the node and one for the mover's own move before it, 65,536 moves each. A node that
ends with a score on the far side of its bound from the fitted evaluation moves the slots toward
it, by `CorrRate` 4096ths of the error for each ply of depth up to `CorrRateMax`. The side's slot is
fitted on its own and the two by move to what it leaves. Reverse futility, the null move's test and
"improving" read the evaluation with the two move slots added, at most `CorrMax`; the table and the
evaluation cache keep the network's own word. The slots carry from move to move of a game and
`search_clear()` empties them.

**What went wrong first, and why it matters.** The first build read all three slots, and lost by
176 +/- 48 in 180 games at 8+0.08. The side's slot alone, read, lost 191 +/- 44 at 100,000 nodes a
move. Read at every node of a side it feeds on itself: one side's reverse futility returns more,
the other side's nodes score lower and their slot falls, their reverse futility returns less, and
the first side's slot rises again. Chess engines read every table; here the one keyed by nothing
but the side runs away, and the gain is in the keys that tell one node of a side from another. The
side's slot is still fitted, so the others hold only what a move adds, and never read: the pruning's
margins were tuned with it in them.

Screens at 100,000 nodes a move, the tune build with options against E79, 6s_4ply
(`external/build/e82/nscreen.sh`, results in `chain.log`). A screen ranks; it is not a result.

| Read by the search, rate a ply to its most, in 4096ths | Games | Against E79 |
|---|---|---|
| The side's slot alone, 32 to 512 | 200 | -190.8 +/- 43.5 |
| Last move and own move, 32 to 512 | 200 | +6.9 +/- 39.3 |
| The same at three tenths weight, which is three tenths the rate | 200 | +43.7 +/- 35.9 |
| The same, 16 to 64 | 200 | +1.7 +/- 38.8 |
| Last move and own move, 10 to 160 | 400 | +27.9 +/- 28.4 |
| **Last move and own move, 5 to 80** | 400 | **+49.0 +/- 28.7** |
| 10 to 160, the leaves' stand pat reading it too | 400 | +42.8 +/- 28.0 |
| 10 to 160, with a slot by the walls, capstones and stacks | 400 | +29.6 +/- 28.3 |
| 10 to 160, with a slot by the pair of moves together | 400 | +16.5 +/- 29.5 |
| 10 to 160, last move alone | 400 | +49.0 +/- 29.4 |
| 10 to 160, own move alone | 400 | +5.2 +/- 28.4 |

**The SPRT**, the plain build at 5 to 80 against E79, 8+0.08, [0, 10], seed 1:

| | Result |
|---|---|
| E82 vs E79 | **PASSED**, 486 games, +178 -119 =189, **+42.4 +/- 21.8**, pairs [8, 48, 87, 77, 23] |

Then what might add to it, each against E82 itself at 100,000 nodes a move, 400 games:

| Change to E82 | Against E82 |
|---|---|
| Last move alone | +14.8 +/- 29.7 |
| Last move alone, 10 to 160 | +11.3 +/- 26.8 |
| The leaves read it too | +0.9 +/- 28.4 |
| 3 to 48 | +12.2 +/- 26.3 |
| At most 200 | +1.7 +/- 22.1 |

None is outside its error. The last move's slot carries the gain and the own move's is not shown to
add; it stays, by the rule that a piece goes only when its going gains, and its weight is the
tuner's to settle. The slots by the pair and by the standing pieces, the leaves' reading and the
side's weight are not in the code.

**Against syntaks** at full strength, 8+0.08, 6s_4ply, the machine otherwise idle
(`external/build/e82/gauntlet2.sh`). No rerun of the old build beside it from here on: the games
go to the new build instead, 500 on each of two seeds, pooled by pairs (`pool.py`).

| | Games | Result |
|---|---|---|
| E82, seed 1 | 500 | +79 -361 =60, -221.9 +/- 32.6 |
| E82, seed 2 | 500 | +72 -350 =78, -217.9 +/- 31.9 |
| **E82, pooled** | 1000 | +151 -711 =138, **-220 [-243, -198]** |
| E77's build, for reference (E77) | 500 | -222 [-256, -191] |

The 42 against E79 do not show against syntaks: E77's build read -222 and E79 was never measured
there, so the bounds leave room for a gain of a few tens or none, and the middle says none. As with
E36 (+82 in self-play, nothing against syntaks), a gain against Yapper's own evaluation is not yet
a gain against an engine that reads the position differently.

Bench 888446 from `make`, `make TUNE=on`, `make release` and `make ARCH=generic`, the count of the
binary that passed (`external/baselines/e82-r5.exe`), which had the unread slots still in it. Both
perft suites pass and selftest passes 984,138,986 checks. Five lines in `src/tune.h`: `CorrLast`
100, `CorrOwn` 100, `CorrRate` 5, `CorrRateMax` 80, `CorrMax` 400.

## E83: the table's score in place of the evaluation, stopped

A table entry too shallow to end a node has still searched it. Where its bound lies beyond the
evaluation, reverse futility and the null move's test read its score instead, as chess engines do;
the log had no trace of it. On E82, `external/build/e83/ttev`, bench 723923 with it and 888446
without.

| | Result |
|---|---|
| E83 vs E82, 8+0.08, [0, 10] | stopped by hand at 652 games, +186 -194 =272, **-4.3 +/- 18.6**, LLR -1.03 |

A fifth fewer nodes to the bench's depths and nothing for it in play: not kept. E74 found the same
of the table at the leaves, and E80 that a class of nodes that holds is not a class worth pruning
by.

## E85: does more data still pay

E61 and E81 found the network at a plateau: no shape and no width fitted the games there are any
better. Before a run of a billion positions, whether that plateau is the network's or the data's.

**From nothing, by share of the games.** E81's prototype trainer with one switch
(`external/build/e85/gproto.c`, `run.sh`): the 6x6 games of gens 10, 11, 13 and 14, the same
sixteenth of them held out every time (3.38M positions), and of the rest a quarter, a half or all
fitted, at equal steps, so fewer games get more epochs. No tree positions.

| Templates a view | Games fitted | Positions | Epochs | Fit | Held out: target / results |
|---|---|---|---|---|---|
| 64, the engine's | a quarter | 13.5M | 16 | 0.489430 | 0.521716 / 0.453997 |
| 64 | half | 27.0M | 8 | 0.494598 | 0.513181 / 0.444226 |
| 64 | all | 50.7M | 4 | 0.497599 | 0.507457 / 0.437298 |
| 64 | all | 50.7M | 8 | 0.495688 | 0.507637 / 0.436896 |
| 128 | half | 27.0M | 8 | 0.494020 | 0.522086 / 0.456293 |
| 128 | all | 50.7M | 8 | 0.495356 | 0.514350 / 0.445992 |

Against results, each doubling of the games is worth 0.0098 and then 0.0069 at twice the games less
an eighth, and twice the epochs on all of them 0.0004: it is the games that are short, not the
steps. The fit and the held-out loss are 0.012 apart at 64 templates on all the games and 0.019 at
128, where the held-out loss rises from the third epoch while the fit goes on falling. So E81's
"32 templates tie 64, and 96 and 128 fit worse" was the data: a wider network has more to fit than
50M positions hold, and gains as much from a doubling (0.0103) as the engine's does. The plateau
is the data's.

These are fits from nothing on four generations. The network that plays is carried on from E49's,
which had learned from every generation before, so its place on the curve is further along and
flatter. For that, in play:

**In play, by E79's own recipe.** E79's fit to the byte (`fith.sh`, the trainer of
`external/build/e80/trainer`, warm from E49) with every other game of gens 13 and 14 in place of
all of them, 40.5M of their 81.0M plies, the older generations and other sizes as they were.
E79 is the same fit on all of them, so the match is what the second half of the newest games is
worth:

| | Result |
|---|---|
| E79, all of gens 13 and 14, vs the fit on half, 8+0.08, [0, 10] | **PASSED**, 902 games, +309 -239 =354, **+27.0 +/- 16.8**, pairs [26, 93, 160, 129, 43] |

Its held-out losses cannot be laid beside E79's, the held-out games being half as many and not the
same ones. 27 for a doubling of the newest two generations, in a network already carried through
every generation before them: the data is still what the evaluation is short of, and a run of ten
times everything since gen 10 is worth making. What it could teach a wider network is the other
half of the case: 128 templates overfit 50M positions and gain as much from a doubling as 64.

## E84: SPSA on E82, stopped

`tools/tune.py` over every tunable but the clock's, on E82 with five refinements that start at
nothing (`external/build/e84/knobs`: reverse futility's margin less when improving, a deeper null
move when the evaluation clears beta, reductions by history, by not improving and by the
correction's size), 10,000 pairs at 8+0.08. The candidate moved four of the five off nothing
(`RfpImproving` 3, `NmpEvalMax` 1, `LmrHistory` 1, `LmrCorrection` 1; `LmrNotImproving` stayed 0)
and the rest a little.

| | Result |
|---|---|
| The candidate vs E82, the tune build, 8+0.08, [0, 5] | stopped by hand at 842 games, +252 -223 =367, **+12.0 +/- 16.2**, LLR 0.69, pairs [18, 106, 153, 117, 27] |

Not kept: E82's values stay, and the refinements are not in the code. Tuning waits until the gap
to syntaks has closed; it is the evaluation that is short.

## E86: gen 15's first games, and a trainer that keeps games rather than positions

Gen 15 is 6x6 by E82 (0f89ec0, bench 888446) at 20,000 nodes on four rented 16-core machines,
rounds of 36,000 games a machine in five sets, so a run stopped after any round is balanced:
people's PlayTak games 18%, variants of Yapper's own 22%, swings 33%, positions a move off a game's
line 15% and random plies 12%, as gen 14's with the fourth set new. It stops at a billion positions
a fit takes, 124 rounds; `external/data/gen15/README.txt` has the run, and takref replayed 379 of
its games, sampled across machines, rounds and sets, without a fault. With about 480M plies
played, a fit on what was home: does it already pay?

**What a fit could hold.** The trainer kept every position made, at about 83 bytes (a 24-byte
record and two bytes a stack), in arrays that doubled as they filled. E79's recipe alone is 204.5M
positions, and the arrays' next doubling past 268M positions wants more than this machine's 32 GB,
so a fit could take at most 64M of gen 15's: an eighth of what was home. Two fits by E79's recipe
from E49, `external/build/e86/fit.sh`, on that ceiling (and 3,177 files are past Windows' command
line, so gen 15 went in joined by set):

- a: E79's lists to the byte, and gen 15's rounds 1 to 8 of every box, 53M positions
- b: gens 13 and 14 listed once rather than four times and twice, and rounds 1 to 15, 100M

**The trainer.** On the user's suggestion, it now keeps the games, not the positions. Every
distinct file is read once into memory, at 4 bytes a ply; each listing's games are replayed once,
on every thread, to count what the fit takes from each game and to make the held-out positions;
then each epoch shuffles the games and makes their positions a block at a time, 64M unless
`--block` says otherwise, each game's into slots its count fixes, so a fit is the same whatever the
threads. A position is drawn for `--share` (and keep) by its game's listing and place in its file.
When everything fits one block its positions are made once. With it: `--from net.h` starts from a
network file, so any build carries on any network of its shape, where `--warm` could only start
from the one built in, and fits ran from a build of an old tree (`external/build/e80/trainer`) for
that alone; `@file` lists games a path a line, past the command line's limit. The CPU fit is gone:
at 1.05M positions a second against the card's 18M it cannot fit these games, and the CPU still
scores the held-out positions through `forward()` and checks the engine against the fit.

Checks, on six files of 3x3, 6x6 and 7x7, 6.1M positions, fitted from nothing:

| Check | Result |
|---|---|
| Positions taken and held out, against the old trainer | 6,062,345 and 402,145 both, 25.4 stacks a position both |
| 15 threads against 4, one block; 15 against 3 in blocks of 1M | the same bytes, both |
| 6x6 gen 13 held out, seeds 0, 1, 2 | old 0.4466, 0.4420, 0.4408; new 0.4489, 0.4418, 0.4399; blocks of 1M or 3M 0.4512, 0.4376, 0.4390, 0.4450, 0.4362: one spread |
| `--from` E49's net.h at a rate of 1e-30 | every weight back unchanged; only `NetSizes` differs, which follows the sizes read |

And at scale, the control: E79's recipe on the new trainer from E49's net.h, four blocks an epoch.
It read the 617 listings in 3 seconds, where the old trainer took about two minutes, took the same
204,506,667 positions, and fitted in 2 minutes 50 against E79's 4. Held out, against results, it
lands on E79 in every group, within 0.0002 (6x6 gen 14 0.455820 against 0.455665, gen 10 0.398621
against 0.398620).

**The full fit:** E79's recipe and lists to the byte, from E49's net.h, with every gen 15 file home
and checked against its box listed once: 10,800 files, 4.4M games, 219.8M of the 424.3M positions.
It held 2.78 GB of games and about 10 GB in all, and took 7 minutes.

| Held out, against results | E79, the network | a, 53M of gen 15 | b, 100M | full, 220M |
|---|---|---|---|---|
| 6x6 gen 10 | 0.3986 | 0.3955 | 0.3940 | **0.3920** |
| 6x6 gen 11 | 0.3913 | 0.3875 | 0.3856 | **0.3830** |
| 6x6 gen 13 20k | 0.4195 | 0.4148 | 0.4120 | **0.4095** |
| 6x6 gen 13 60k | 0.4164 | 0.4108 | 0.4074 | **0.4045** |
| 6x6 gen 14 | 0.4557 | 0.4509 | 0.4482 | **0.4455** |
| 6x6 gen 15 | | 0.4635 | 0.4620 | **0.4587** |
| 5x5 gen 11 | 0.3823 | 0.3816 | 0.3810 | 0.3821 |
| 7x7 gen 11 | 0.4616 | 0.4615 | 0.4612 | 0.4614 |
| 8x8 gen 11 | 0.5040 | 0.5040 | 0.5040 | 0.5042 |
| 3x3 gen 1 | 0.2710 | 0.2718 | 0.2710 | 0.2736 |
| 4x4 gen 1 | 0.3480 | 0.3483 | 0.3480 | 0.3493 |

Every 6x6 group falls with every step of gen 15, by 0.007 to 0.012 at the full fit, as much as E79's
step from gen 10 on (0.009 to 0.012, +35.1). Gen 15's own group cannot be compared between fits,
each holding out the games of the rounds it read. 5x5, 7x7 and 8x8 hold; 3x3 and 4x4 lose a
little, diluted by 6x6. The engine reads within 0.49 of the fit on 6x6, 0.84 on 3x3, 10 at worst.
`e86-full`, bench 817253 from HEAD's source with the network:

| Match | Result |
|---|---|
| E86 full vs E82, the same build with E79's network, 8+0.08, [0, 10] | **PASSED**, 302 games, +141 -53 =108, **+104.3 +/- 33.1**, pairs [8, 13, 47, 49, 34], none on time |

More than any network step since E44's two views (+87.7 at 2+0.02), from a fifth of gen 15 with
four fifths of it still to come, and three times what E79's same fall in held-out loss played for (+35.1): at this
end of the curve 0.01 of held-out loss is worth far more than E42's 10 Elo a thousandth said. A
test that stops this early reads high; the interval's floor is still +71.

This is the network now: `src/net.h` is `external/build/e86/net-full.h`, kept with E49's start as
`external/nets/e86.h` and `external/nets/e49.h`. Bench 817253 from `make`, `make release`,
`make TUNE=on` and `make ARCH=generic`, as from the binary that played
(`external/baselines/e86-full.exe`), and `make check` passes. The recipe, from any build:

```sh
yapper nntrain src/net.h 1 0.7 2 15 --from external/nets/e49.h --rate 0.0005 --share 7=0.33 \
    --share 8=0.2 --lambda 3=0.5 --lambda 4=0.5 --smooth 4 @external/build/e86/full.list
```

Next: the same games fitted from nothing (E87), and then all of gen 15 once its machines finish.

## E87: E86's games fitted from nothing

The user asked for a network fitted from nothing. Every network since E49 had been carried on from
the one before, and E49's own games, 254M positions with gen 11 listed four times, fitted from
nothing had lost to it by 28.7. The fit now reads 424M, 220M of them gen 15's.
`external/build/e87/scratch.sh`: E86's games and options to the byte
(`@external/build/e86/full.list`), no start and the first rate of a fit from nothing, 0.002, over
8 epochs where a warm fit takes 2. 23 minutes on the streaming trainer, beside `make check` for
part of it.

| Epoch | Fit | Held out | Against results |
|---|---|---|---|
| 1 | 0.501897 | 0.505460 | 0.458343 |
| 2 | 0.495847 | 0.504221 | 0.457103 |
| 4 | 0.493942 | 0.502258 | 0.454168 |
| 6 | 0.492773 | 0.500368 | 0.451573 |
| 8 | 0.492256 | 0.499384 | 0.450256 |
| Averaged | | 0.499288 | 0.450309 |

It passed E86's 0.453305 against results in the sixth epoch and was still falling at the last,
where the cosine schedule ends: more epochs may yet pay.

| Held out, against results | E79 | E86, from E49 | E87, from nothing |
|---|---|---|---|
| 6x6 gen 10 | 0.3986 | 0.3920 | **0.3896** |
| 6x6 gen 11 | 0.3913 | 0.3830 | **0.3809** |
| 6x6 gen 13 20k | 0.4195 | 0.4095 | **0.4060** |
| 6x6 gen 14 | 0.4557 | 0.4455 | **0.4409** |
| 6x6 gen 15 | | 0.4587 | **0.4546** |
| 5x5 gen 11 | 0.3823 | 0.3821 | **0.3809** |
| 7x7 gen 11 | 0.4616 | 0.4614 | 0.4630 |
| 8x8 gen 11 | 0.5040 | 0.5042 | 0.5058 |
| 3x3 gen 1 | 0.2710 | 0.2736 | 0.2811 |
| 4x4 gen 1 | 0.3480 | 0.3493 | 0.3515 |

Every 6x6 group 0.002 to 0.005 better than E86, and 5x5 too; 7x7 and 8x8 0.0016 worse, 3x3 and 4x4
more. The sizes with few games are where the networks carried on had the most still to give: what
E49's line learned of games no longer listed, 6x6's older generations among them, which no fit from
nothing sees. Only 6x6 has been played. The engine reads within 0.49 of the fit on 6x6, 0.93 on 3x3.

| Match | Result |
|---|---|
| E87 vs E86, the same build, 8+0.08, [0, 10] | **PASSED**, 382 games, +159 -87 =136, **+66.3 +/- 27.2**, pairs [10, 27, 63, 63, 28], none on time |

So with enough games, the start that every fit since E49 kept had become a weight: a network from
nothing fits the games it is given better than one carried through generations it no longer reads.
E49's 28.7 the other way was on 254M positions, with no generation near gen 15's size. The two
steps together, E86 and E87, are about +170 on E82 by addition; E87 and E82 have not met.

This is the network now: `src/net.h` is `external/build/e87/net-scratch.h`, kept as
`external/nets/e87.h`. Bench 852343 from `make`, `make release`, `make TUNE=on` and
`make ARCH=generic`, as from the binary that played (`external/baselines/e87-scratch.exe`), and
`make check` passes. The recipe, which needs no network to start from:

```sh
yapper nntrain src/net.h 1 0.7 8 15 --share 7=0.33 --share 8=0.2 --lambda 3=0.5 --lambda 4=0.5 \
    --smooth 4 @external/build/e86/full.list
```

**Against syntaks** at full strength, 8+0.08, 6s_4ply, on E82's 1000 openings (seeds 1 and 2),
this machine running nothing else (`external/build/e87/gauntlet.sh`):

| | Games | Result | E82 on the same openings |
|---|---|---|---|
| E87, seed 1 | 500 | +116 -280 =104, -118.3 +/- 27.0 | -221.9 +/- 32.6 |
| E87, seed 2 | 500 | +94 -303 =103, -154.7 +/- 26.8 | -217.9 +/- 31.9 |
| **E87, pooled** | 1000 | +210 -583 =207, **-136 [-156, -118]** | **-220 [-243, -198]** |

84 nearer syntaks, the intervals well apart, none on time: where E82's +42 in self-play did not show
against syntaks, the networks' +170 shows as half of itself. The gap that is left looks no less a
matter of the evaluation and its data than it did, so gen 15 was stopped there and gen 16 is
played by E87.

Next: the other sizes from nothing want their own look (their older games back in the lists, or a
larger share), more epochs, and a refit partway through gen 16.

## E88: scaling by what is left of the game

Chess engines scale the evaluation by the material left on the board. The user asked where that idea
lands in Tak. Material runs the other way here: in chess pieces come off the board, while in Tak
stones go on, and a game's end comes from the last stones placed or from a road, so the measure
was taken before any guess. `external/build/e88/phase.py` read E80's tree samples, 123,724
positions from E79's own search (one record in 20). It replays each through takref and buckets
score minus evaluation for the side to move by what is left. Slope is the score's slope on the
evaluation, the scale that bucket would want.

| Bucket | Share | Score - eval | sd | Slope |
|---|---|---|---|---|
| stones in hand 0.8 to 1 of the start | 0.6% | +56 | 77 | 1.06 |
| stones in hand 0 to 0.2 | 18.8% | +268 | 354 | 1.24 |
| buried stones 0 | 3.2% | +74 | 118 | 1.05 |
| buried stones 15 to 25 | 28.3% | +193 | 267 | 1.21 |
| buried stones 25 or more | 6.8% | +310 | 412 | 1.22 |

The search strays furthest from the evaluation where the fewest stones are left to place and the
most lie under the tops of stacks: the spread goes up fivefold, and the slope from 1.05 to 1.24.
That gave three knobs, each zero by default so the build benched as HEAD's
(`external/build/e88/patch_scale.py`):

- `EvalPhase`: the evaluation scaled per mille by the phase, which goes from -32 with every stone
  in hand to +32 with none, so it lowers the evaluation early in a game and raises it late.
- `RfpPhase`: reverse futility's margin scaled the same way.
- `RfpBuried`: the margin per mille more for every 12 stones under the tops of stacks beyond 12,
  narrower below 12.

Screens at 100,000 nodes a move against E87's own binary, 400 games each on 6s_4ply, seed 1
(`screens.sh`), then the best three as SPRTs at 100k nodes, [0, 10]. The SPRTs used seed 2: at
fixed nodes a game repeats exactly, so seed 1 would have replayed the screens (`sprts.sh`).

| Knob | Screen, 400 games | SPRT at 100k nodes |
|---|---|---|
| EvalPhase 100 | +12.2 +/- 26.8 | INCONCLUSIVE, 2000 games, +1.2 +/- 11.7 |
| EvalPhase 200 | -1.7 +/- 27.1 | |
| RfpPhase 400 | -13.0 +/- 26.0 | |
| RfpPhase 800 | +16.5 +/- 26.7 | INCONCLUSIVE, 2000 games, +6.1 +/- 12.2 |
| RfpBuried 400 | +2.6 +/- 27.1 | |
| RfpBuried 800 | +12.2 +/- 25.7 | **PASSED**, 1862 games, +663 -576 =623, **+16.2 +/- 12.1**, pairs [78, 174, 357, 227, 95] |

Scaling the evaluation itself measured nothing, perhaps because correction history already takes
up much of what a slope by phase would. The margin by buried stones passed where the margin by
phase did not, though the two are not shown to differ: RfpPhase's +6.1 sits inside RfpBuried's
interval. A buried stone is material that one spread can turn over.

The form that would have been staged kept `RfpBuried` alone, at 800 with a range of 0 to 1600, and
took out `EvalPhase` and `RfpPhase` (`external/build/e88/patch_final.py`). At its defaults it
searched node for node as the tune build did with `RfpBuried=800`, from six openings at 300,000
nodes (`same.py`). Bench 537239, from 852343: with nothing buried the margin narrows to a fifth of
what it was, so the opening prunes more, and bench is mostly openings.

| Match | Result |
|---|---|
| E88 vs E87, 8+0.08, [0, 10] | stopped by the user, 1000 games, +270 -280 =450, **-3.5 +/- 14.9**, pairs [31, 119, 210, 109, 31], LLR -1.47 |

The +16.2 at 100,000 nodes a move did not carry to 8+0.08, where a move gets several times the
nodes. One reading is that more pruning in the opening pays for a shallow search and gives nothing
back for a deeper one; the match cannot tell that from a 100k pass that was partly luck.
Nothing staged: `src/` stays as E87's.

So in Tak, the chess idea measured flat in both of its forms: scaling the evaluation by what is
left, and scaling how far pruning trusts it. The measurement still holds. The evaluation is least
sure late in a game and with stones buried, but that is for the network and its data to fix, not
for a multiplier in the search. A pruning change that wins at 100k nodes needs the time control
before it means anything.

## E89: gen 16 so far, the other sizes' gen 16, and twice the epochs

The user asked for a refit on everything home the morning after gen 16 of the other sizes finished,
and whether more than 8 epochs pays. Two fits from nothing with E87's options, one change each
(`external/build/e89/run.sh`):

- **8 epochs.** E87's listings, plus the 960 files of gen 15 it never read, plus gen 16's 6x6
  files home at 07:53 on 2026-11-16. That is 7,648 files, about 24 of each box's 124 rounds, both
  mixes. It adds gen 16 of the other sizes, played overnight on this machine by E87 at 20,000
  nodes from random plies: 45,000 games each of 7x7, 5x5 and 4x4, 36,000 of 8x8 and 15,000 of
  3x3, 14.5M scored positions (`external/data/gen16/README.txt`). 20,775 listings, 612,979,081
  positions to fit against E87's 424M, in 34 minutes.
- **16 epochs.** The same listings and options, the cosine falling over twice the steps: 67
  minutes.

```sh
yapper nntrain net.h 1 0.7 8 15 --share 7=0.33 --share 8=0.2 --lambda 3=0.5 --lambda 4=0.5 \
    --smooth 4 @external/build/e89/full.list
```

| Epoch | 8 epochs: held out, against results | 16 epochs |
|---|---|---|
| 2 | 0.502749, 0.455805 | 0.503327, 0.456277 |
| 4 | 0.500893, 0.453341 | 0.502862, 0.455454 |
| 8 | 0.496843, 0.448472 | 0.500214, 0.452057 |
| 12 | | 0.497924, 0.449556 |
| 16 | | 0.496624, 0.447948 |
| Averaged | 0.496695, 0.448317 | 0.496423, 0.447763 |

Held out against results, by group:

| Group | E87 | 8 epochs | 16 epochs |
|---|---|---|---|
| 6x6 gen 10 / 11 | 0.3896 / 0.3809 | 0.3871 / 0.3784 | 0.3870 / 0.3775 |
| 6x6 gen 13 at 20k / 60k | 0.4060 / 0.4025 | 0.4018 / 0.3972 | 0.4016 / 0.3971 |
| 6x6 gen 14 | 0.4409 | 0.4375 | 0.4366 |
| 6x6 gen 15 / 16 | | 0.4504 / 0.4517 | 0.4495 / 0.4509 |
| 5x5 gen 11 / 16 | 0.3809 / | 0.3752 / 0.3768 | 0.3743 / 0.3775 |
| 7x7 gen 11 / 16 | 0.4630 / | 0.4583 / 0.4676 | 0.4592 / 0.4683 |
| 8x8 gen 11 / 16 | 0.5058 / | 0.5024 / 0.4962 | 0.5045 / 0.4971 |
| 4x4 gen 1 / 16 | 0.3515 / | 0.3461 / 0.4281 | 0.3448 / 0.4273 |
| 3x3 gen 1 / 16 | 0.2811 / | 0.2808 / 0.6031 | 0.2786 / 0.6008 |

E87 held out fewer of gen 15's files, so its gen 15 group is left out.

At 8 epochs, every group E87 also read is better:
- 6x6 by 0.0025 to 0.0053.
- 5x5 by 0.0057, 4x4 by 0.0054.
- 7x7 by 0.0047 and 8x8 by 0.0034. These were the two sizes E87 had fitted worse than E86.

16 epochs lowered every 6x6 group again, by 0.0001 to 0.0009, and 3x3, 4x4 and 5x5's older games
too. 7x7 and 8x8 came out 0.0007 to 0.0021 worse: at shares of 0.33 and 0.2 they see each game
about five times instead of 2.6. The engine reads within 0.50 of the 8-epoch fit on 6x6, and 0.94
on 3x3.

| Match | Result |
|---|---|
| 8 epochs vs E87, 6x6, 8+0.08, [0, 10] | **PASSED**, 1486 games, +482 -405 =599, **+18.0 +/- 13.0**, pairs [48, 149, 295, 180, 71] |
| 16 epochs vs 8, the same | INCONCLUSIVE at the cap, 2000 games, +631 -572 =797, +10.3 +/- 11.1, pairs [64, 229, 371, 256, 80], LLR 1.64 |
| 8 epochs vs E87, 7x7, 2 komi, 7s_4ply, 8+0.08, [0, 10] | **PASSED**, 490 games, +275 -172 =43, **+74.1 +/- 29.8**, pairs [29, 16, 99, 25, 76] |
| 8 epochs vs E87, 5x5, 2 komi, 5s_4ply, 8+0.08, [0, 10] | **PASSED**, 1330 games, +513 -458 =359, **+14.4 +/- 10.9**, pairs [21, 106, 365, 143, 30] |

The first 5x5 SPRT was stopped at 850 games, +15.1 with an LLR of 2.22, to free the machine for
E90's fit. The one above was run again from the start on the same seed. The first is kept as
`external/games/e89/s5-stopped.*`.

These are the first games on any size but 6x6 since E39, and a night of the other sizes on this
machine was enough for 7x7's +74. On 6x6, 424M to 613M positions is about half a doubling. E85
found the second half of gens 13 and 14 worth 27, so +18 is in line with the data's growth.

The 8-epoch network goes in: `src/net.h` is `external/build/e89/net-8.h`, kept as
`external/nets/e89-8.h`. It benches 683290 from `make`, `make release`, `make TUNE=on` and
`make ARCH=generic`, as does the binary that played (`external/baselines/e89-8.exe`), and
`make check` passes. Twice the epochs leaned the right way, in the games and in 6x6's held-out
loss, but it did not pass and it cost 7x7 and 8x8. It is to be asked again on more of gen 16,
where it doubles a fit's time as well.

## E90: 6x6 from gens 15 and 16 alone

The user asked whether 6x6's older generations still help, now that gens 15 and 16 come from much
stronger players. E89's frozen list with 6x6 gens 10, 11, 13 and 14 taken out and nothing added
(`external/build/e90/mklist.py`, which reads each file's headers). The other sizes keep all their
games. E89's recipe at 8 epochs, from nothing.

The cut removes 167 of 20,775 listings: gen 10's 15, gen 11's 30 files listed four times, gen 13's
6 listed four times, and gen 14's 4 listed twice. That leaves 491,597,730 positions to fit against
E89's 612,979,081, in 27 minutes.

| Held out, against results | E89 | E90 |
|---|---|---|
| 6x6 gen 15 / 16 | 0.4504 / 0.4517 | **0.4479 / 0.4488** |
| 5x5 gen 11 / 16 | 0.3752 / 0.3768 | 0.3747 / 0.3759 |
| 7x7 gen 11 / 16 | 0.4583 / 0.4676 | 0.4598 / 0.4669 |
| 8x8 gen 11 / 16 | 0.5024 / 0.4962 | 0.5029 / 0.4975 |
| 4x4 gen 1 / 16 | 0.3461 / 0.4281 | 0.3453 / 0.4277 |
| 3x3 gen 1 / 16 | 0.2808 / 0.6031 | 0.2801 / 0.5984 |

Gens 15 and 16 are foretold 0.0025 and 0.0029 better, three times what E89's 16 epochs bought them.
The other sizes move both ways, by about 0.001. The engine reads within 0.50 of the fit on 6x6.

| Match | Result |
|---|---|
| E90 vs E89, 6x6, 8+0.08, [0, 10] | INCONCLUSIVE at the cap, 2000 games, +629 -565 =806, +11.1 +/- 10.8, pairs [53, 229, 401, 235, 82], LLR 2.03 |

Bench 599213 (`external/baselines/e90.exe`). Not kept: an SPRT that does not pass changes nothing.
It leans the same way as E89's 16 epochs, and further: the older 6x6 games now cost the newest a
little, by held-out loss and by about 11 in play, as far as 2000 games can tell.

## E91: 128 filters a view, on gen 16 so far, stopped

The user asked for a larger network now that gen 16 brings far more games than E40 or E42 had. 128
filters a view in place of 64, so 2048 units and 256 pools; nothing else changed. A block on the
card holds at most 1024 threads, and the step kernel had a thread a unit, so a thread now takes
several units of one view and orientation, filters 64 apart, which keeps a warp's 32 filters
neighbours and every sum in its old order. At 64 filters the new trainer writes the old one's
network byte for byte; at 128 a fit repeats to the byte and the engine reads within 0.51 of it.
The engine's 32-bit bounds allow 128 and no more. Selftest passes 984,152,444 checks at 128.

One list for both, `external/build/e91/mklist.py`: E90's, and the 5,744 gen 16 6x6 files home at
19:31 that it did not have (146M scored positions), 26,352 listings, 610,099,773 positions to fit.
E89's recipe at 8 epochs, from nothing: 35 minutes at 64, 50 at 128.

| Held out, against results | 64, the control | 128 |
|---|---|---|
| All | 0.450722 | **0.448710** |
| 6x6 gen 15 / 16 | 0.4463 / 0.4434 | **0.4438 / 0.4408** |
| 5x5 gen 11 / 16 | **0.3741 / 0.3762** | 0.3771 / 0.3828 |
| 7x7 gen 11 / 16 | **0.4591 / 0.4677** | 0.4601 / 0.4692 |
| 8x8 gen 11 / 16 | **0.5031** / 0.4974 | 0.5043 / **0.4966** |

The same 16.25M positions of gen 15 are held out by every fit since E89: 0.4504 for E89, 0.4479 for
E90, 0.4463 for this control and 0.4438 at 128. Bench 622682 at 64 and 554837 at 128, which runs
at 0.75 to 0.78 of the speed (1.69M nps to 2.22M).

| Match, 6x6, 6s_4ply | Result |
|---|---|
| 128 vs 64, 8+0.08, [0, 10] | stopped by the user at 316 games, +99 -91 =126, +8.8 +/- 24.8, LLR 0.24 |
| 64 vs E89, 8+0.08, [0, 10] | stopped at 390 games to free the card for E92 to E98, +122 -114 =154, +7.1 +/- 26.4, LLR 0.12 |
| 64 vs E89, 100,000 nodes a move, [0, 10] | **PASSED** at 930 games, +366 -288 =276, **+29.2 +/- 17.6**, pairs [38, 77, 181, 107, 62] |

128 filters are not kept. 0.0025 on 6x6 at three quarters of the speed is a marginal trade, and the
other sizes lost ground. The trainer's change waits in `external/build/e91/head` for a width that
needs it. The control, E90's cut with twelve hours more of gen 16, is what E92 to E98 are each
measured against (`external/baselines/e91-64.exe`).

## E92: 16 epochs, and which size the filters serve

The user gave eighteen hours to the training process, with a list to try: twice the epochs, a
longer mean of the weights (E93), the older generations back at half weight with gen 16 at double
(E94), the end of the game weighted up (E95), `lambda` by phase (E96), decay on the filters (E97)
and a wider head (E98). Every fit read E91's list and seed, and each network played E91's control
(`external/baselines/e91-64.exe`) at **100,000 nodes a move**, SPRT [0, 10], up to 2000 games on
6s_4ply, beside the next fit: a count of nodes takes nothing from the clock, so a fit can slow
such a match and cannot change a game. Two pairs that already had an 8+0.08 result were played
again this way, to see that the two agree for networks of one speed:

| Pair | 8+0.08 | 100,000 nodes a move, 2000 games |
|---|---|---|
| E89's 16 epochs vs its 8 | +10.3 +/- 11.1 | +11.3 +/- 12.7, pairs [112, 193, 344, 220, 131] |
| E90 vs E89 | +11.1 +/- 10.8 | +5.0 +/- 12.6, pairs [115, 199, 356, 202, 128] |

And the control was fitted again at seed 1, to see how far apart two fits of one recipe land:
**+10.3 +/- 12.6** over 2000 games, pairs [113, 186, 355, 221, 125], and 0.0003 to 0.0004 apart
on 6x6 held out. E39's 15 to 35 has shrunk with the games, but a lead under about 15 is still
a seed's.

**Twice the epochs.** E89's 16 epochs leaned +10 and fitted 7x7 and 8x8 worse, which was laid to
their being seen twice as often. So 16 epochs with their shares halved, 0.165 and 0.1, and they
are seen as often as in the control. 71 minutes.

| Held out, against results | The control, 8 epochs | 16 epochs | 24 epochs, shares a third |
|---|---|---|---|
| 6x6 gen 15 / 16 | 0.4463 / 0.4434 | 0.4457 / 0.4428 | **0.4456 / 0.4426** |
| 5x5 gen 11 / 16 | **0.3741 / 0.3762** | 0.3743 / 0.3765 | 0.3749 / 0.3777 |
| 7x7 gen 11 / 16 | **0.4591 / 0.4677** | 0.4599 / 0.4688 | 0.4625 / 0.4710 |
| 8x8 gen 11 / 16 | **0.5031** / 0.4974 | 0.5038 / **0.4968** | **0.5031** / 0.4996 |

| Match, 100,000 nodes a move, [0, 10] | Result |
|---|---|
| 16 epochs vs the control, 6x6 | **PASSED** at 1242 games, +469 -384 =389, **+23.8 +/- 15.5**, pairs [50, 128, 212, 149, 82] |
| 24 epochs vs 16, 6x6 | **FAILED** at 1070 games, +355 -405 =310, -16.2 +/- 16.5, pairs [71, 102, 216, 98, 48] |
| 16 epochs vs E89, 5x5 | **PASSED** at 1610 games, +654 -581 =375, **+15.8 +/- 11.9**, pairs [48, 138, 388, 155, 76] |
| 16 epochs vs E89, 7x7 | **FAILED** at 834 games, +345 -428 =61, **-34.7 +/- 22.5**, pairs [106, 34, 184, 23, 70] |
| The control vs E89, 7x7 | INCONCLUSIVE at the cap, 2000 games, +936 -916 =148, +3.5 +/- 14.6, pairs [206, 68, 443, 66, 217] |
| E89's 16 epochs vs its 8, 7x7 | **FAILED** at 984 games, +418 -504 =62, **-30.4 +/- 21.5**, pairs [135, 28, 207, 32, 90] |

Twice the epochs is worth about 24 on 6x6 and 16 on 5x5, three readings on two lists agreeing on
6x6, and no more than twice: 24 epochs lost to 16. But it costs 7x7 about 30 against E89 whether
the big boards keep their share of each epoch, as in E89's, or their count of visits, as here,
while the control is level there. A held-out loss 0.001 worse on 7x7 was all the fit showed of
it; halving the shares was the wrong repair.

**Where the loss sits.** E92's filters frozen and only the weights that are 7x7's and 8x8's own
fitted again on those games (`--freeze`, three epochs, six minutes; `netdiff.py` finds the
filters and every other size's weights byte for byte E92's): 7x7 gen 11 held out 0.4599 to
0.4596, gen 16 and 8x8 unmoved. The big boards' own weights were already as good as those
filters allow. What 16 epochs spends is in the filters every size shares, and it spends them on
6x6, which has thirty times the games.

**The big boards joining late.** `--join 7=9 --join 8=9`: 7x7 and 8x8 sit out the first 8 of 16
epochs and then come in at their usual shares, 0.33 and 0.2, so they are seen as often as in the
control, at their full share of every step while the fit settles, on filters 6x6 has already
shaped. 73 minutes.

| Held out, against results | The control | 16 epochs | 16 epochs, joining at 9 |
|---|---|---|---|
| 6x6 gen 15 / 16 | 0.4463 / 0.4434 | **0.4457 / 0.4428** | 0.4464 / 0.4434 |
| 5x5 gen 11 / 16 | 0.3741 / 0.3762 | 0.3743 / 0.3765 | **0.3731 / 0.3755** |
| 7x7 gen 11 / 16 | 0.4591 / 0.4677 | 0.4599 / 0.4688 | **0.4565 / 0.4653** |
| 8x8 gen 11 / 16 | 0.5031 / 0.4974 | 0.5038 / 0.4968 | **0.5025 / 0.4923** |

| Match, 100,000 nodes a move, [0, 10] | Result |
|---|---|
| Joining at 9 vs E89, 7x7 | **PASSED** at 468 games, +277 -162 =29, **+87.2 +/- 32.5**, pairs [31, 10, 92, 15, 86] |
| Joining at 9 vs the control, 6x6 | INCONCLUSIVE at the cap, 2000 games, +695 -701 =604, -1.0 +/- 12.5, pairs [112, 224, 337, 212, 115] |
| 16 epochs vs joining at 9, 6x6 | **PASSED** at 1498 games, +568 -480 =450, **+20.4 +/- 14.0**, pairs [66, 147, 255, 195, 86] |

The big boards gain 87 on 7x7 from it, the largest step of the night. On 6x6 it read as a trade,
the long fit worth 24 there and the late join nothing, and a second set of filters for the big
boards was drafted on that reading (`external/build/e99/two`). The last list took the reading
back.

**The same recipes on the last list.** Every gen 16 6x6 file home at 05:27 added to E91's list
(`external/build/e99/mklist.py`): 4,880 files and 124.7M scored positions more, 31,232 listings,
711,393,066 positions to fit. 8 epochs in 45 minutes, 16 in 87 to 91.

| Held out, against results | 8 epochs | 16 epochs, shares halved | 16 epochs, joining at 9 |
|---|---|---|---|
| 6x6 gen 15 / 16 | 0.4461 / 0.4416 | 0.4458 / 0.4413 | **0.4453 / 0.4408** |
| 5x5 gen 11 / 16 | 0.3758 / 0.3771 | 0.3759 / 0.3794 | **0.3744 / 0.3764** |
| 7x7 gen 11 / 16 | 0.4600 / 0.4689 | 0.4608 / 0.4701 | **0.4582 / 0.4662** |
| 8x8 gen 11 / 16 | 0.5034 / 0.4956 | 0.5040 / 0.4971 | **0.5021 / 0.4951** |

| Match, 100,000 nodes a move, [0, 10] | Result |
|---|---|
| 8 epochs vs the control, 6x6 | INCONCLUSIVE at the cap, 2000 games, +726 -695 =579, +5.4 +/- 12.3, pairs [110, 193, 364, 222, 111] |
| 8 epochs vs E89, 7x7 | **FAILED** at 1188 games, +511 -585 =92, **-21.7 +/- 18.7**, pairs [141, 42, 262, 48, 101] |
| Joining at 9 vs 8 epochs, 6x6 | INCONCLUSIVE at the cap, 2000 games, +696 -665 =639, +5.4 +/- 11.9, pairs [97, 207, 365, 230, 101] |
| 16 epochs, shares halved, vs joining at 9, 6x6 | **FAILED** at 1466 games, +483 -532 =451, -11.6 +/- 14.6, pairs [92, 161, 265, 134, 81] |
| 16 epochs, shares halved, vs E89, 5x5 | **FAILED** at 1034 games, +384 -417 =233, -11.1 +/- 14.5, pairs [48, 86, 263, 91, 29] |

The long fit that beat the late join by 20 on E91's list lost to it by 12 on this one, and the
held-out loss turned with it each time, by 0.0005. Both were one pair of fits, and a pair of fits
is one draw of the seed: twice the epochs against the usual eight reads +24, +11, -1, +5 and
about -6 on 6x6 over the five pairs there now are, some 7 in all, and no schedule owns more of
it than another. What repeats is on the big boards, and it runs both ways. The plain recipe on
the longer list now loses 22 on 7x7 to E89, where the control on the shorter one was level: as
gen 16 grows, 6x6 takes more of every step and the filters go with it. The late join gives the
big boards the filters 6x6 has shaped and their full share of the steps that settle them, and
they gain on both lists. The halved shares did the same on 5x5 as on 6x6: +16 on E91's list
and -11 on this one.

**What E92 is.** The late join on the last list (`external/build/e99/net-join.h`), against E89,
which played until now. On the clock the machine ran nothing else. E97 added decay to this recipe
the same day, and its network is the one that was staged in the end.

| Against E89 | 8+0.08 | 100,000 nodes a move, [0, 10] |
|---|---|---|
| 6x6 | **PASSED** [0, 10] at 328 games, +134 -72 =122, **+66.5 +/- 27.7**, pairs [4, 26, 63, 46, 25] | **PASSED** at 658 games, +263 -194 =201, +36.6 +/- 20.2, pairs [18, 61, 128, 78, 44] |
| 7x7 | **PASSED** [-20, 5] at 128 games, +76 -40 =12, **+100.4 +/- 57.2**, pairs [5, 4, 26, 8, 21] | **PASSED** at 404 games, +242 -139 =23, +90.6 +/- 33.1, pairs [21, 9, 88, 14, 70] |
| 5x5 | **PASSED** [-20, 5] at 338 games, +122 -115 =101, +7.2 +/- 21.0, pairs [6, 25, 102, 28, 8] | INCONCLUSIVE at the cap, 2000 games, +789 -757 =454, +5.6 +/- 10.3, pairs [63, 170, 525, 156, 86] |
| 8x8 | not played | **PASSED** at 656 games, +377 -267 =12, +58.8 +/- 26.2, pairs [52, 3, 160, 9, 104] |

No game ended on time. The 6x6 test on the clock stopped early and reads high; the count of
nodes is the nearer figure. Bench 653037, the same for `make release`, `make TUNE=on` and
`ARCH=generic`, and `make check` passes. The recipe is in docs/DATA.md. Of what it gains on 6x6,
most is the games: the control's 29 over E89, and 5 for the last 100M positions.

`--join` and E97's `--decay` are the options of the night that went into `src/nntrain.c`. The
others (`--average`, `--share` by generation, `--freeze`, `--weigh`, `--tilt`) stay in
`external/build/e92/head`, whose trainer writes the committed one's network byte for byte when
none of them is given, on the small list and on the full one. One fix went in beside it. The
loader kept 3.7 MB for each listing's held-out positions, 97 GB over 26,352 listings, which
Windows charges in full whether or not it is touched; the full list had only just fitted under
the machine's limit, and beside a match the first five fits of the night failed before reading a
game. A listing now starts at 90 KB, and no network changes by a byte.

## E93: a longer window for the mean of the weights

The network written is the mean of the weights over the last tenth of the steps, E37. `--average`
takes the window, and up to three of them in one fit, each a network of its own, so they differ in
nothing else. The first window of `--average 0.1,0.2,0.3` is the control byte for byte.

| Held out, against results | Last 10%, the control | 20% | 30% |
|---|---|---|---|
| All | 0.450722 | **0.450562** | 0.450673 |
| 6x6 gen 15 / 16 | 0.446332 / 0.443365 | **0.446199 / 0.443182** | 0.446308 / 0.443294 |

| Match, 6x6, 100,000 nodes a move, [0, 10] | Result |
|---|---|
| 20% vs the control | INCONCLUSIVE at the cap, 2000 games, +671 -654 =675, +3.0 +/- 11.5, pairs [81, 224, 389, 209, 97] |

Not kept. 0.0002 is a tenth of what a change that shows in play has moved the loss by, and the
games agree.

## E94: the older 6x6 generations at half weight, gen 16 at double

The user's mix: E91's list, with 6x6 gens 10, 11, 13 and 14 back in (the 167 listings E90 cut) at
half weight, and gen 16's 6x6 at double. `--share` now takes a size and a generation,
`--share 6.11=0.5`, for the half; a file listed twice is weighed twice, for the double
(`external/build/e94/mklist.py`, 39,911 listings, 1,007,605,206 positions). An epoch is then 1.6
times as long, so the fit ran 5 epochs for the control's 8, and 7x7 and 8x8 took 0.528 and 0.32
of their positions an epoch for the control's 0.33 and 0.2: the same steps, and the same share of
them for the other sizes.

| Held out, against results | The control | E94 |
|---|---|---|
| 6x6 gen 15 / 16 | **0.4463 / 0.4434** | 0.4474 / 0.4443 |
| 6x6 gen 14 / 13 / 11 / 10, which the control never saw | | 0.4350 / 0.3986 / 0.3744 / 0.3851 |
| 5x5 gen 11 / 16 | **0.3741 / 0.3762** | 0.3765 / 0.3799 |
| 7x7 gen 11 / 16 | **0.4591** / 0.4677 | 0.4601 / **0.4674** |

| Match, 6x6, 100,000 nodes a move, [0, 10] | Result |
|---|---|
| E94 vs the control | **FAILED** at 1912 games, +651 -688 =573, -6.7 +/- 12.3, pairs [101, 221, 339, 204, 91] |

Not kept. The two newest generations are foretold 0.001 worse though gen 16 was seen ten times
for the control's eight, and it lost a little in play. With E90 this is the second time the older
6x6 games have cost the newest: gens 15 and 16 alone stay the 6x6 list.

## E95: the end of the game weighted up, and then the opening

E61 found the network trailing the search most in the last bucket, so the loss counted a position
for more the nearer the end of the game: `--weigh 2,1.857,...,1`, a weight a bucket, 2 in the last
and 1 in the opening. Each size and bucket has a head of its own, which an optimiser that scales
its steps does not notice a weight on, so what a weight moves is the filters, toward the buckets
it favours.

| Held out against results, 6x6, by bucket, the end first | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| Share of the positions | 10.6% | 12.4% | 11.4% | 9.0% | 12.8% | 13.2% | 15.4% | 15.1% |
| The control | **0.4080** | **0.3791** | **0.3974** | **0.4160** | **0.4357** | 0.4621 | 0.4903 | 0.5236 |
| The end weighted up | 0.4087 | 0.3798 | 0.3978 | 0.4166 | 0.4364 | 0.4632 | 0.4917 | 0.5247 |
| The opening weighted up | 0.4100 | 0.3803 | 0.3986 | 0.4165 | 0.4358 | **0.4620** | **0.4895** | **0.5230** |

| Match, 6x6, 100,000 nodes a move, [0, 10] | Result |
|---|---|
| The end weighted up vs the control | **FAILED** at 604 games, +183 -246 =175, **-36.4 +/- 22.7**, pairs [43, 79, 106, 46, 28] |
| The opening weighted up vs the control | INCONCLUSIVE at the cap, 2000 games, +720 -665 =615, +9.6 +/- 12.6, pairs [109, 200, 344, 221, 126] |

Not kept, and the clearest loss of the night: 6x6 held out 0.4472 / 0.4442 to the control's
0.4463 / 0.4434, worse in every bucket, the ones it favoured among them, and 36 in play, which is
more than a seed. The network does trail the search most at the end, but that is where the search
needs it least.

Its mirror, 1 in the last bucket and 2 in the opening, moved the loss the other way round, held
out 0.4467 / 0.4436 in all, and led the control by 10, which is what the control at seed 1 led it
by: a lean and no more. Both stay in `external/build/e92/head` as `--weigh`.

## E96: lambda by phase

The target blends the search's score, weighted `lambda` 0.7, with the game's result. Early in a
game the score carries the bias of the network that made it, which no number of games averages
away, while the result's noise does average away over 600M positions; near the end the search
sees the result and the two agree. So `--tilt` moves `lambda` by bucket: +0.108 in the last
bucket, falling by 0.2 over the eight to -0.092 in the opening, which leaves its mean over 6x6's
positions at 0.7. The result is then 0.39 of the target in the opening and 0.19 at the end.

Held out against results it reads nearer them where the result weighs more, 0.5207 to the
control's 0.5236 in the opening bucket and 0.4098 to 0.4080 in the last, which says nothing: a
target nearer the results always scores nearer them, E39.

| Match, 100,000 nodes a move, [0, 10] | Result |
|---|---|
| Tilted vs the control, 6x6 | **PASSED** at 1548 games, +572 -486 =490, **+19.3 +/- 13.6**, pairs [63, 158, 275, 186, 92] |
| Tilted vs the control fitted at seed 1, 6x6 | INCONCLUSIVE at the cap, 2000 games, +716 -704 =580, +2.1 +/- 12.2, pairs [105, 204, 379, 198, 114] |
| Tilted vs the control, 7x7 | **FAILED** at 580 games, +222 -313 =45, **-55.0 +/- 27.7**, pairs [87, 22, 117, 23, 41] |
| E92's recipe tilted vs E92, the last list, 6x6 | INCONCLUSIVE at the cap, 2000 games, +704 -663 =633, +7.1 +/- 11.8, pairs [96, 196, 377, 233, 98] |
| E92's recipe tilted vs E92, the last list, 7x7 | INCONCLUSIVE at the cap, 2000 games, +942 -908 =150, +5.9 +/- 14.3, pairs [197, 63, 456, 77, 207] |

Not kept. The pass was against the control at seed 0, which the same control at seed 1 beat by
10: against that one the tilt is level, and fitted again with E92's recipe on the last list it
leads E92 by 7, a seed's lead. Three readings on 6x6, +19, +2 and +7. On 7x7 the first fit lost
55 to the control and the second, with the late join, was level with E92, so that is a fit's
swing too, on a size where fits swing most. It leans the right way and no more; asked again it
wants two fits a side. `--tilt` stays in `external/build/e92/head`.

## E97: decay on the filters

A row of the filters that few positions reach is fitted on few examples, and nothing pulls it back
toward zero. `--decay d` shrinks every filter weight by the rate times `d` at each step, apart
from the step the loss asks for, so a weight the loss does not hold up fades: over a fit, one no
gradient reached would lose a quarter at 0.001 and nineteen parts in twenty at 0.01. The heads
are left alone. E91's list, 8 epochs, the last fits of the eighteen hours and the first after.

| Held out, against results | The control | Decay 0.001 | Decay 0.01 | Decay 0.03 |
|---|---|---|---|---|
| All | 0.450722 | 0.450490 | 0.449264 | **0.448707** |
| 6x6 gen 15 / 16 | 0.4463 / 0.4434 | 0.4461 / 0.4431 | 0.4450 / 0.4421 | **0.4446 / 0.4416** |
| 5x5 gen 11 / 16 | 0.3741 / 0.3762 | 0.3747 / 0.3768 | **0.3734 / 0.3754** | 0.3743 / 0.3764 |
| 7x7 gen 11 / 16 | 0.4591 / 0.4677 | 0.4594 / 0.4678 | 0.4561 / 0.4652 | **0.4545 / 0.4632** |
| 8x8 gen 11 / 16 | 0.5031 / 0.4974 | 0.5040 / 0.4958 | 0.5011 / 0.4937 | **0.4972 / 0.4921** |

| Held out against results, 6x6, by bucket, the end first | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| The control | 0.4080 | 0.3791 | 0.3974 | 0.4160 | 0.4357 | 0.4621 | 0.4903 | 0.5236 |
| Decay 0.01 | 0.4060 | 0.3769 | 0.3955 | 0.4144 | 0.4346 | 0.4612 | 0.4896 | 0.5229 |
| Decay 0.03 | **0.4048** | **0.3767** | **0.3953** | **0.4140** | **0.4338** | **0.4609** | **0.4894** | **0.5227** |

At 0.01 every size and every bucket holds out better, by 0.0013 on 6x6, four times what two seeds
differ by and twice what 16 epochs bought, and by 0.003 on 7x7. The most is at the end of the
game, where the stacks are tall and their tokens rare. It is the one change to the recipe that
moved the loss by more than a seed in the right direction, and unlike E96's the target is the
control's, so the numbers compare.

Then the second pair of fits that E92 taught to ask for: E92's recipe with `--decay 0.01` on the
last list, against E92 itself.

| Held out, against results, the last list | E92 | E92's recipe with decay 0.01 |
|---|---|---|
| 6x6 gen 15 / 16 | 0.4453 / 0.4408 | **0.4440 / 0.4394** |
| 5x5 gen 11 / 16 | **0.3744** / 0.3764 | 0.3749 / **0.3763** |
| 7x7 gen 11 / 16 | 0.4582 / 0.4662 | **0.4560 / 0.4635** |
| 8x8 gen 11 / 16 | 0.5021 / 0.4951 | **0.4980 / 0.4931** |

| Match, 6x6 | Result |
|---|---|
| Decay 0.001 vs the control, 100,000 nodes | stopped at 538 games to play 0.01, +181 -176 =181, +3.2 +/- 23.4 |
| Decay 0.01 vs the control, 100,000 nodes, [0, 10] | **PASSED** at 1924 games, +721 -632 =571, **+16.1 +/- 12.0**, pairs [85, 172, 375, 229, 101] |
| Decay 0.01 vs the control fitted at seed 1, 100,000 nodes | INCONCLUSIVE at the cap, 2000 games, +713 -673 =614, +6.9 +/- 12.1, pairs [92, 219, 366, 203, 120] |
| E92's recipe with decay vs E92, the last list, 100,000 nodes, [0, 10] | **PASSED** at 960 games, +375 -294 =291, **+29.4 +/- 17.7**, pairs [45, 73, 181, 118, 63] |
| E92's recipe with decay vs E89, 8+0.08, alone on the machine, [0, 10] | **PASSED** at 298 games, +129 -62 =107, **+79.5 +/- 30.6**, pairs [3, 26, 48, 45, 27] |
| Decay 0.03 on E91's list, 8 epochs, vs the network kept, 100,000 nodes, [0, 10] | **FAILED** at 666 games, +201 -261 =204, -31.4 +/- 21.5, pairs [47, 82, 117, 58, 29] |

The same 0.0013 on 6x6 from both pairs, and three matches on the same side of level, two of them
passes. Kept: the network of the second pair is the one in `src/net.h`, bench 631025, the same
for `make release`, `make TUNE=on` and `ARCH=generic`, with `make check` passing, and `--decay`
went into `src/nntrain.c`, where it writes the draft trainer's network byte for byte. No game
ended on time, and the match on the clock stopped early and reads high, as E92's +66.5 did; the
count of nodes puts decay at 29 over E92 and E92 at 37 over E89. The pair also played 7x7 before
the user set the other sizes aside until syntaks is beaten: +139.0 +/- 41.0 for decay at 300
games, pairs [11, 6, 56, 12, 65].

Decay 0.03 holds out 0.0004 better again on 6x6 than 0.01, which is a seed's worth, and more on
the big boards. Its network, eight epochs on the shorter list, lost 31 to the one kept, which says
the kept network is the best there is, not which decay is: 0.03 in the kept recipe is the next
fit to ask, with a second pair before it is believed.

## E98: the head's first layer, 16 units to 32

The user asked whether the head wants more layers. It has two between the pools and the output,
16 units then 32, since E48, and nothing had widened either since; the narrowest point is the
first, where 128 pools feed 16 units. `NN_L2` 32 is one line of `nn.h`: the engine's sums stay
inside 32 bits, and the trainer's kernel already gave a thread every eighth unit. A fit repeats to
the byte, the engine reads within 0.50 of it, and selftest passes 984,155,823 checks.

| Held out, against results | 16 units, the control | 32 |
|---|---|---|
| All | 0.450722 | **0.450413** |
| 6x6 gen 15 / 16 | 0.4463 / 0.4434 | **0.4460 / 0.4430** |
| 5x5 gen 11 / 16 | **0.3741 / 0.3762** | 0.3752 / 0.3770 |
| 7x7 gen 11 / 16 | **0.4591 / 0.4677** | 0.4594 / 0.4678 |
| 8x8 gen 11 / 16 | **0.5031** / 0.4974 | 0.5040 / **0.4946** |

| Match, 6x6, 100,000 nodes a move, [0, 10] | Result |
|---|---|
| 32 vs the control | INCONCLUSIVE at the cap, 2000 games, +733 -686 =581, +8.2 +/- 12.2, pairs [103, 197, 358, 234, 108] |

Bench 935109, at 0.86 to 0.87 of the control's speed on this machine alone (1.89M nps to 2.20M,
the best of ten runs each). Not kept: 0.0004 on 6x6 is what two seeds of one recipe differ by,
the match at equal nodes leans by 8, which is a seed's lead too, and a clock would take an eighth
of the speed off that. A third layer was to follow only if the second paid.

## E100: the prior on gen 16, and where it starts

The user's direction on 2026-11-17, with gen 16 stopped for it: the prior, now that gens 15 and
16 exist, then the search, since its tree has halved since either was last worked on, then a
tune. Nothing here was kept. The work is in `external/build/e100`, every match in its
`chain.log`, and all matches are 6x6 with 2 komi on 6s_4ply, the tune build against itself at
its defaults.

**Is the prior stale?** It was fitted on gens 10 and 11, the choices of engines some 600 of
self-play ago. Held out, one game in 64 of every sixteenth file of gen 16's 6x6, 476k positions,
scored by the engine's own `policy_logits()`:

| Prior | On gens 10-11 | On gen 16 | Top 1 on gen 16 |
|---|---|---|---|
| The engine's, fitted on gens 10-11 | 2.8451 | 2.8731 | 20.95% |
| DATA.md's recipe on that sixteenth of gen 16, 3.66M positions | | 2.8584 | 21.28% |

Not stale: 0.015 for a refit, where E65 took 0.045 out and played the same. Not short of games
either: the refit's loss on what it fitted, 2.8559, is its held-out loss, so the rest of gen 16's
656M positions would move nothing. The refit was not played.

**Where the search's time and nodes go now.** Counters in a copy of `search.c` that still benches
631025 (`patch_diag.py`), over 199 positions of E97's own games at 500,000 nodes each, mean depth
13.1:

| | Share of the search's time | Calls | Cycles a call |
|---|---|---|---|
| The evaluation | 33.0% | 83.2M | 847 |
| The prior's lists, depth 3 and up | 18.5% | 3.03M | 13,078 |
| of that, the node's context | 0.9% | | 1,235 |
| of that, its moves, 86 a list | 16.1% | | |
| The order by hand, depth 1 and 2 | 5.3% | 6.32M | 1,782 |
| Road by spread | 4.6% | 25.0M | 392 |
| Move generation | 1.3% | 9.35M | 292 |

| Nodes by remaining depth | 1 | 2 | 3 | 4-5 | 6+ |
|---|---|---|---|---|---|
| Nodes | 35.5M | 17.4M | 9.0M | 6.8M | 1.7M |
| Returned by reverse futility | 25.2M | 11.0M | 5.0M | 2.9M | |
| Built a list | 3.74M | 2.29M | 1.37M | 1.13M | 0.40M |
| Cut by the table's move or a killer | 1.43M | 1.06M | 0.95M | 1.05M | 0.49M |
| Cut by a move from the list | 1.56M | 0.75M | 0.45M | 0.33M | 0.07M |
| Every move failed low | 2.14M | 1.51M | 0.90M | 0.77M | 0.29M |
| of those, stopped by move-count pruning | 1.87M | 1.32M | 0.78M | 0.67M | 0.24M |
| Null move tried / cut | | | | 1.20M / 0 | 0.75M / 0.11M |
| Singular search: tried / extended / returned | | | | 259k / 117k / 106k | 366k / 135k / 159k |
| Moves reduced / searched again | | | 8.2M / 138k | 13.9M / 169k | 12.3M / 50k |

Another 29.5M nodes are the leaf search's. A list scored by the prior costs fifteen evaluations,
and nearly all of that is the moves, not the node. Two lists in three are at nodes where every
move fails low, and four in five of those are ended by move-count pruning, which at depth 1
searches 4 moves of 86 and at depth 2 six: there the order does not sort the moves, it chooses
them. The null move from depth 4 never cut at depths 4 and 5, since its reduction leaves no
search.

**The prior lower, at equal nodes.** The prior from depth 1 and from depth 2, against depth 3,
at 200,000 nodes a move, so its cost is not in it. Both stopped by hand to free the machine:

| | Games | Result |
|---|---|---|
| The prior from depth 1 | 274 | +105 -68 =101, **+47.2 +/- 30.4** |
| The prior from depth 2 | 306 | +95 -90 =121, +5.7 +/- 27.8 |

**A light order for depth 1 and 2**, to have that for nothing. A table of 909 cells over what such
a node works out anyway (a placement beside our road stones, near either side's road, on a threat;
a spread's tops won, its shape, what it lands on) and where the last two moves were, three cells
a placement and five a spread, fitted like the prior on the same sixteenth of gen 16
(`patch_litefit.py`, `policyfit --lite` in the scratch tree). Held out, each without the history:

| Order | Top 1 | Top 4 | Top 6 | Top 8 | Mean rank |
|---|---|---|---|---|---|
| By hand, the six tuned terms | 7.5% | 17.9% | 22.9% | 27.6% | 20.1 |
| The light table | 15.8% | 41.0% | 51.4% | 59.5% | 10.4 |
| The prior | 21.0% | 50.4% | 61.5% | 69.6% | 7.8 |
| The prior on the light table's first 8 / 12 / 16 / 24 | 20.4 / 20.7 / 20.9 / 20.9% | 46.8 / 48.8 / 49.7 / 50.2% | | | |

In the tree, 80 positions at 300,000 nodes, the lists at depth 1 that ended in a cut: by hand
40.9%, the light table at weight 5 42.6% and at 10 to 15 43.2%, the prior 44.5%. It costs what
the order by hand costs. With the light table below it the prior from depth 6 reaches depth 12 in
the nodes it takes from depth 3.

**On the clock**, 8+0.08, nothing else running:

| | Games | Result |
|---|---|---|
| The light table at depth 1-2, weight 5, and the prior on its first 8 from depth 3 | 150, stopped | +36 -41 =73, -11.6 +/- 34.9 |
| The light table at depth 1-2, weight 12 | 400, stopped | +94 -101 =205, **-6.1 +/- 22.4**, pairs [10, 52, 81, 49, 8] |
| The prior from depth 1, the order by hand gone | 314, stopped | +82 -96 =136, **-15.5 +/- 26.2**, pairs [12, 34, 77, 24, 10] |
| The prior from depth 5 | 400 | +102 -135 =163, **-28.7 +/- 25.6**, pairs [22, 51, 78, 36, 13] |

The first was two changes at values not yet looked at, and was stopped when the counts above said
so. The light table names the search's move twice as often as the order by hand, finds more cuts
at depth 1, and plays level: E62 and E65 again, a better guess at the move is not a better order
in the tree, and the six terms by hand were set by the tuner in games. From depth 5 the prior
reaches a depth in the same nodes 14% sooner and loses 29, so it earns its sixth of the search at
depths 3 and 4. From depth 1 it gains at equal nodes, and a fifth of the speed takes more than
that back. Depth 3 is where the tuner left it and where it belongs from both sides: the prior is
worth having at every depth, and is kept out of depths 1 and 2 by what a move costs to score.
E103 takes that up.

The trees: `fit` (the fitter with `@list` and a pass that only scores), `lite` and `two` (the
light order, its fit and its two uses), `diag`, `diag2` and `diag3` (counters).

## E101: two changes to the search's shape, neither kept

E80's fifteen were reductions and reverse futility. These are what it did not try, each a knob off
by default in `external/build/e100/sing`, which benches 631025 at its defaults: 400 games on the
clock at 8+0.08 against the same binary at its defaults, as a triage for an SPRT neither reached.

| Knob | Bench | Games | Result |
|---|---|---|---|
| A second ply of singular extension when the others fall 60 further short, `SingularDouble=60` | 674133 | 400 and 400 | +113 -117 =170, -3.5 +/- 22.0, and +123 -115 =162, +6.9 +/- 25.5 |
| Reduced moves may fall to the leaf search, `LmrFloor=0` | 705499 | 400 | +94 -120 =186, **-22.6 +/- 22.8**, pairs [13, 57, 80, 43, 7] |

The first knob's two runs were one by mistake: the chain that played it was started twice, so 14
games were on the clock at once and each run played under twice the load. Both read level. Built
and not played, the machine going to the tune: a ply off a table move that is not singular
(`SingularNegative`, `SingularCutNode`), and a ply off a node expected to cut that has no table
move (`IirDepth`).

By E100's counters the singular search extends 40% of the nodes it tries and returns at once at
42%, so it is already near to an extension of every table move, and a second ply on top gained
nothing. Reduced moves are searched again 0.4% to 1.7% of the time, which reads as room to reduce
more, and one more ply at the bottom loses 23: E80 again.

## E102: SPSA over every tunable, the clock's with them

The values were E72's, tuned on E71's network, with the correction's five as E82 set them; the
network had gained some 290 in self-play since, bench had gone from 1013724 nodes to 631025, and
E84's run on E82 came before most of that. `external/build/e100/tune.sh`: `tools/tune.py --name
e102-stc --pairs 10000 --tc 8+0.08 --book tests/books/6s_4ply.txt --concurrency 8 --r-end 0.004`,
with E84's smaller steps for the correction's five, on all 55 tunables. The clock's twelve were in
for the first time since E73, which left them for one tune of every parameter at once. 10,000
pairs from 21:53 on 2026-11-17 to 12:18 the next day, 14 h 18 m of play, from the engine before
E103, which searches the same tree. E104's and E105's screens ran beside it at idle priority; two
of its 20,000 games were lost on time.

Where it ended, rounded, for the 42 that moved a whole step; the other 13 rounded back to their
defaults (NmpDepth, NmpDivisor, SingularDepth, LmpDepth, LmpBase, LmpSlope, LmpImprovingSlope,
LmrMoves, LmrCutNode, PriorWeight, AspirationWindow, CorrRate, TimeMovesPerStone):

| Tunable | Was | Now | | Tunable | Was | Now |
|---|---|---|---|---|---|---|
| QuiesceDepth | 2 | 1 | | OrderSwing | 497 | 570 |
| RfpDepth | 5 | 7 | | AspirationDepth | 5 | 4 |
| RfpMargin | 55 | 53 | | AspirationGrowth | 174 | 154 |
| NmpBase | 4 | 5 | | AspirationLimit | 460 | 478 |
| SingularTtDepth | 2 | 3 | | CorrLast | 100 | 105 |
| SingularMargin | 44 | 41 | | CorrOwn | 100 | 98 |
| LmpImprovingBase | 27 | 26 | | CorrRateMax | 80 | 86 |
| LmrBase | 25 | 19 | | CorrMax | 400 | 395 |
| LmrDivisor | 183 | 194 | | ThreatOne | 49 | 42 |
| LmrDepth | 2 | 3 | | ThreatMany | 219 | 222 |
| LmrPvNode | 0 | 1 | | TimeMoves | 4 | 3 |
| HistoryBonusMul | 21 | 20 | | TimeMovesMin | 10 | 9 |
| HistoryBonusMax | 3766 | 3698 | | TimeIncrement | 75 | 78 |
| HistoryLimit | 8716 | 6300 | | TimeHard | 300 | 303 |
| HistoryKeep | 11 | 12 | | TimeHardCap | 50 | 49 |
| PriorDepth | 3 | 4 | | TimeIteration | 50 | 57 |
| OrderFlatNear | 311 | 339 | | TimeStableMax | 228 | 240 |
| OrderFlat | 67 | 91 | | TimeStableStep | 43 | 40 |
| OrderCap | 221 | 222 | | TimeStableMin | 57 | 60 |
| OrderRoadOurs | 7644 | 6080 | | TimeFall | 30 | 31 |
| OrderRoadTheirs | 3727 | 3918 | | TimeFallMax | 100 | 118 |

Three trends ran on for a third tune: the leaf search a ply shorter each time (4, 3, 2, now 1),
the reductions' base down each time (50, 39, 25, now 19) and history's limit too (16384, 12966,
8716, now 6300). Reductions are lighter all round: a smaller log term, from depth 3, and a ply
less again at PV nodes, which E72 had taken away. Reverse futility reaches two plies deeper, and
the prior starts a ply later, at depth 4, where E100 played only 1 and 5 by hand and both lost.
The order by hand gives less to a placement that leaves our road to finish (down a fifth) and more
to flats away from our road stones (up a third, partly undoing E72) and to spreads by the tops
they win. The clock went the way E73's stopped run
took it, more time a move: one move fewer counted, a later last iteration, more of the increment,
and more time while the best move is new and after a fall in score.

| Match | Result |
|---|---|
| The candidate against the values it started from, the same tune build both sides, 8+0.08, [0, 5] | **PASSED**, 1640 games, +491 -386 =763, **+22.3 +/- 11.2**, pairs [34, 174, 304, 269, 39], none on time |

Bench 1009458 from `make`, `make TUNE=on` and `make release`, and from the tune build that played
the SPRT given the candidate's options; given none, that build benches 631025. `make check`
passes. Confirmed at 30+0.3 in E107, +34.2 +/- 18.6 against the same start values. The
gains in self-play since E87 now come to some 120 on the clock: E89's 18, E97's 79.5 and this 22.

**Against syntaks at full strength**, as E82 and E87 were measured: e282ebb, 8+0.08, 2 komi,
6s_4ply on seeds 1 and 2, so E87's 1000 openings, 7 games at once, nothing else running
(`external/build/e102/gauntlet.sh`), on 2026-11-18. No rerun of E87 beside it.

| | Games | Result | E87 on the same openings |
|---|---|---|---|
| E102, seed 1 | 500 | +151 -223 =126, -50.4 +/- 26.0 | -118.3 +/- 27.0 |
| E102, seed 2 | 500 | +139 -220 =141, -56.8 +/- 24.9 | -154.7 +/- 26.8 |
| **E102, pooled** | 1000 | +290 -443 =267, **-54 [-72, -36]**, pairs [94, 117, 170, 86, 33] | **-136 [-156, -118]** |

Paired opening by opening with E87's games, Yapper scores 0.110 +/- 0.030 more, **+83 [+61,
+104]**. One game was lost on time, by syntaks. The first build within 100 of syntaks: what has
come since E87, E89's and E97's networks, E103's speed and this tune, some 120 in self-play,
shows there at about two thirds of its size, where E87's networks showed at half and E72's tune at
two fifths.

**At 60+1**, the same binary against syntaks, Hash 256 MB each for 64, on seed 1's 250 openings,
7 at once, nothing else running (`external/build/e102/ltc.sh`), 3 h 44 m:

| | Games | Result |
|---|---|---|
| E102 at 60+1, seed 1 | 500 | +36 -319 =145, **-222.9 +/- 27.0**, pairs [99, 94, 49, 7, 1] |
| E102 at 8+0.08 on the same openings | 500 | +151 -223 =126, -50.4 +/- 26.0 |

Paired opening by opening, **-173 [-223, -129]** at the long control. No game was lost on time.
The flats decide it: 230 of the 319 losses are on the count, to 142 at 8+0.08, and the wins on the
count fall from 122 to 31; roads are lost as often at both.

The games turn early and not for want of clock. syntaks's own score, read from Yapper's side, has
it a flat or more ahead in 21% of games at move 15, 39% at 25 and 60% at 35 (at 8+0.08: 14%, 30%,
41%). At moves 15 and 25 Yapper has the more time left, 48 s to 42 and 35 s to 33, and at 35 a
little less, 21 s to 26. Yapper's clock does run short later, as at 8+0.08: it is under 6 s in 284
games of 500 to syntaks's 61, and plays on the increment from about move 42 with syntaks 20 s to
the good, but by then two games in three are lost on syntaks's reading.

What the time buys differs. In the middlegame Yapper reaches depth 16.8 in 2.0 s a move and
syntaks 19.3 in 1.9 s; at 8+0.08 it was 12.6 in 0.24 s to syntaks's 14.1 in 0.25 s. Eight times
the time is 4.2 plies to Yapper and 5.2 to syntaks, a ply costing 1.65 times the last to its 1.48,
so the gap in depth grows from 1.5 plies to 2.5 with the clock (each engine's depth by its own
count). The tune, fitted to 8+0.08, is not the cause: in E107 the values it started from did no
better at 60+1, -245.2 +/- 28.0, and E102 led them by +22 [-14, +55] pair by pair.

## E103: the prior's moves cheaper to score

A pure speedup: every logit the same, and the search's tree with them. Only `policy.c` changes.

E100 found the prior kept from depths 1 and 2 by what a move costs to score. A harness
(`external/build/e100/polbench.inc`, not in `src/`) scores 3,886 positions of gen 16, 104 moves
each, through `policy_context()` and `policy_logits()`, takes the least cycles of 30 passes, and
checksums every logit. With parts switched off, of a move's 146 cycles the units' dot product is
28 and the row sums 17, and the rest is reading features; a placement cost about 165 cycles and a
spread about 150.

| Step | Cycles a move | Checksum |
|---|---|---|
| As it was | 137 to 153 | 9a5a36f5a26373da |
| The dot product widened by halves and multiplied as vectors | 132 to 143 | the same |
| A placement's rows as eight sums and no branch | 119 to 127 | the same |
| A spread's landing as a line, its optional rows as the row of zeros | 122 | the same; not kept |

Measured beside the tune, hence the ranges; each step was run in turn with the one before it.

- **The dot product.** In `policy_logit()` the compiler made the loop over the 16 lanes one
  `vpmaddwd`. Inlined four times into `policy_logits()`, which is the one the search calls, it
  took each unit out of the vector and multiplied it alone: 22 scalar multiplies in the function
  and no vector one. Written with `__builtin_convertvector` on the two halves it is a vector
  multiply wherever it lands, from clang and gcc alike.
- **Placements.** Which of nine kinds a square's neighbours are, and whether the last moves were
  near, decided how many rows a placement summed, by loops and tests no predictor can learn. Now
  a square's eight rows are in fixed slots, each neighbour's kind is read without a branch, and a
  row that is not there is the row of zeros. `policy_features()` keeps the old path, which the
  fitter and selftest read, and selftest holds the two equal on random weights for every size.
- **Spreads** are three moves in four and no one piece of theirs stands out: the drop's features
  about 52 cycles a spread, where it lands 27, source and carry 24, the rest 35. The same two
  devices there measured nothing and are not in the code.

Bench 631025 from clang native and generic, gcc, `make release` and `make TUNE=on`. `make check`
passes, and selftest passes 984,138,986 checks from clang and gcc. The same nodes on 90 positions
of E97's own games at 300,000 nodes each, best of five runs each in turn: 20.00 s against 20.96,
**4.8% faster**; bench 1,656,298 nps against 1,573,334, best of six, 5.3%. Both were measured
beside the tune, which keeps 16 engines busy, so the machine alone may read differently.
Not yet done: the speed with the machine alone, and whether a prior this much cheaper pays from
depth 2.

## E104: a prior of filters on the value network's tokens, not kept

Why is the prior not fitted on the value network's trunk? The trunk has nothing per move to read:
a node keeps 1,024 sums, 64 whole-board filters under eight orientations from each side, which the
head pools over the orientations. E61 and E62 had used E58's feature map, a vector per square, as
the trunk: 28.3% top 1 on the GPU at seven times policy.c's cost, never played. This is the shape
that costs what policy.c costs. Work in `external/build/e104`; nothing in `src/` changed.

**The shape**, `pfilter.c` beside policy.c. K = 16 filters, each a weight for every cell of nn.h's
8x8 grid and every token, laid on the board in the eight orientations from each side as nn.c lays
the value network's: 256 units. A node sums its squares' rows once. A move is scored by the
position it leaves, the node's units less the rows of what it takes off the squares it changes
and plus what it leaves there, clipped and pooled over the orientations, then weighed by output
weights that the value network's 128 pools of the node set, one product of 32 by 128 a node.
`pf_changes()` says what a move leaves on each square without making it. Turning or recolouring
the board only permutes orientations and views, so it reads alike under all of them by
construction. A head with a hidden layer of 16 was written first and cost 155 of a move's 300
cycles.

**Gates**, in selftest on random weights: what `pf_changes()` says each legal move leaves against
`nn_feature()` after the move is made, the squares it names against `move_squares()`, one move in
seven scored at once against a sum from nothing, and one position in four under the eight
symmetries and a colour swap. Three bugs planted one at a time were caught by 1.05M, 12.1M and
1.56M failures. 1,032,411,557 checks pass; bench 631025 with the prior off.

**Cost**, on 3,886 positions of gen 16, least of 30 passes, beside the tune: policy.c 122 to 158
cycles a move and 650 to 900 a node; the filters 147 to 164 a move and 1,450 to 1,550 a node. In
the search from depth 3: policy.c 16,440 cycles a list, 15.9% of the search; the filters 19,770,
18.6%, the node's value frame derived where the table had answered for it.

**The fit**, `yapper pffit`: positions read through the engine's own `nn_feature()`, `nn_pools()`
and `movegen_all()`, a softmax over each position's moves aimed at the move played, Adam on the
GPU, then the weights rounded as the engine reads them and the held-out games scored by
`pf_logits()` itself beside policy.c. The engine reads what was fitted within 0.001 to 0.009.

| Fit, held out from gen 16 | Positions | Held out | Top 1 | Top 4 | Top 8 | Mean rank |
|---|---|---|---|---|---|---|
| policy.c as it plays | | 2.8685 | 21.00% | 50.48% | 69.65% | 7.79 |
| Filters, a sixteenth of gen 16, 8 epochs | 3.61M | 2.8311 | 22.86% | 54.09% | 73.37% | 7.23 |
| Filters, an eighth, 10 epochs | 7.22M | 2.7513 | 23.87% | 55.99% | 75.26% | 6.74 |
| Filters, all of gen 16, a new eighth of the files each epoch | 115M over 16 epochs | **2.6900** | 24.83% | 57.67% | 76.85% | 6.38 |
| A third of policy.c's logit in the filters' | | **2.5822** | 26.73% | 60.52% | 79.18% | 5.84 |

Unlike policy.c, the filters were short of games until they had all of gen 16. The two err
apart: mixed, the move played falls outside the first 48 0.28% of the time, to the filters' 0.48%
and policy.c's 0.53%, policy.c's road features catching what the filters put last.

**In the tree**, 80 positions of E97's games at 300,000 nodes, the eighth's fit: the list's first
move cuts at 59.5% of nodes from depth 3 to policy.c's 55.0%, the first four at 87.6% to 85.3%.
Nodes to depth 12 on 90 positions came out 3.4% to 7.8% more, as E62 found of a better root
predictor.

**In play**, at 200,000 nodes so neither list's cost is in it: the tune build against itself,
6s_4ply, 400 games each, four at once at idle priority beside E102's tune, node counts not
depending on the load.

| Against policy.c | Result |
|---|---|
| The eighth's fit from depth 3 | +123 -116 =161, +6.1 +/- 25.5 |
| All of gen 16's fit from depth 3 | +133 -129 =138, +3.5 +/- 25.1 |
| All of gen 16's fit from depth 1, the order by hand gone, against policy.c from depth 1 | +128 -124 =148, +3.5 +/- 24.5 |
| The mix from depth 3 | +123 -116 =161, +6.1 +/- 23.8 |
| The mix from depth 1, against policy.c from depth 1 | +129 -108 =163, +18.3 +/- 24.9 |

Together **+7.5 +/- 11.1** over 2,000 games at equal nodes, and the clock takes some of it back:
the filters' lists cost a fifth more, the mix costs both priors, and policy.c from depth 1 lost
15.5 on the clock to the depth 3 that plays, E100. Not kept, and no clocked match was played. Four
priors now, from E51's 14% top 1 to these at 25% and the mix at 27%, have played alike once
history was there: the order the tree needs is the table's move, the killers and history, and
E81's perfect order saved nothing in total.

What stays, in `external/build/e104`: `pfilter.c` and its gates, the GPU fitter, the fits in
`nets/`, and the search's knobs (`patch_search.py`, `patch_mix.py`).

## E105: a ply off a table move that is not singular, level on the clock

E101 built three knobs and did not play them. While E102's tune held the machine at 8+0.08 on
2026-11-18 they were screened at fixed nodes: the tune build of `external/build/e100/sing` (bench
631025 at its defaults) against itself, 6s_4ply, 400 games each, four at once at idle priority.
Node counts do not depend on the load, so the tune left the screens' results alone, and the tune
lost two of its 20,000 games on time. A screen ranks and the clock decides, as E88 found of a
pruning knob that passed at 100,000 nodes and read -3.5 at 8+0.08.

| Knob, against the defaults unless said | Bench | Openings | Result, 400 games |
|---|---|---|---|
| `SingularNegative=1`: a ply off a table move that is not the only one to reach the singular bound but whose score clears beta | 584981 | seed 2 | +147 -112 =141, **+30.5 +/- 25.9**, pairs [9, 46, 72, 47, 26] |
| the same | | seed 3 | +136 -119 =145, **+14.8 +/- 26.3**, pairs [15, 47, 63, 56, 19] |
| `SingularNegative=1` at 400,000 nodes | | seed 4 | +110 -106 =184, +3.5 +/- 23.7, pairs [11, 49, 78, 49, 13] |
| the same | | seed 5 | +116 -103 =181, +11.3 +/- 25.3, pairs [12, 47, 78, 42, 21] |
| `SingularNegative=2`, two plies | | seed 2 | +124 -97 =179, +23.5 +/- 25.3, pairs [6, 55, 69, 46, 24] |
| the same | | seed 3 | +133 -106 =161, +23.5 +/- 23.6, pairs [7, 44, 82, 49, 18] |
| the same at 400,000 nodes | | seed 4 | +117 -122 =161, -4.3 +/- 25.6, pairs [16, 49, 77, 40, 18] |
| `SingularCutNode=1`: a ply off such a table move at a node expected to cut | 610786 | seed 2 | +123 -113 =164, +8.7 +/- 24.1, pairs [12, 45, 78, 51, 14] |
| the same on top of `SingularNegative=1`, against it | | seed 2 | +123 -114 =163, +7.8 +/- 24.2, pairs [12, 43, 86, 42, 17] |
| `IirDepth=4`: a ply off a node expected to cut that has no table move, from depth 4 | 574041 | seed 2 | +122 -108 =170, +12.2 +/- 25.0, pairs [14, 40, 83, 44, 19] |
| the same on top of `SingularNegative=1`, against it | | seed 2 | +132 -114 =154, +15.6 +/- 25.3, pairs [11, 49, 70, 51, 19] |
| the same | | seed 3 | +122 -118 =160, +3.5 +/- 25.3, pairs [13, 50, 76, 42, 19] |
| `IirDepth=6`, from depth 6 | 624696 | seed 2 | +111 -118 =171, -6.1 +/- 23.4, pairs [11, 55, 74, 50, 10] |

The negative extension stands out, and gives less as the search goes deeper: one ply off reads
**+22.6 +/- 18.5** over its two samples at 200,000 nodes and **+7.4 +/- 17.3** over its two at
400,000, +15.0 +/- 12.7 over all four. Two plies read +23.5 +/- 17.3 at 200,000 and -4.3 at
400,000, on openings where one ply read +3.5. At 8+0.08 a move reaches depth 12.6 on average
(E100's games on the clock), at 200,000 nodes 11.6 and at 400,000 nodes 13.0: the clock sits near
the weaker screens. Neither the cut-node ply nor IIR from depth 4 adds to it; IIR from depth 4
reads +10.4 +/- 14.5 over its three samples, against two bases.

By E100's counters the singular search extends 40% of the nodes it tries and returns at once at
42%. At the rest other moves reach the singular bound too, and a table move whose score clears
beta was still searched to the full depth. A ply less is cheaper as well: bench falls 7%.

**The change**, in `external/build/e105`, not in `src/`: one line in `src/tune.h`,
`SingularNegative` in plies, and one branch after the singular search. Built from `src/` at
4cc0ad0 with the knob at 0 it benches 631025, that commit's count, from `make` and `make TUNE=on`;
at 1 it benches 584981, the count of the binary screened. Its clocked SPRT, one ply against none
at 8+0.08 [0, 10] on E102's values, which passed, started at 13:28 on 2026-11-18 as E102's ended.
Rebuilt on E102's `src/tune.h` (`patch_negext_e102.py`, the same change), it benches 925847
from `make`, `make TUNE=on` and `make release`, as does the binary that played the SPRT given its
options, and `make check` passes.

| Match | Result |
|---|---|
| `SingularNegative=1` against 0, both on E102's values, the same tune build, 8+0.08, [0, 10] | **INCONCLUSIVE** at the cap, 2000 games, +556 -525 =919, **+5.4 +/- 10.3**, pairs [44, 254, 387, 257, 58], LLR +0.14, none on time |

Not kept. On the clock it reads what the screens at 400,000 nodes did, +7.4 +/- 17.3, and not
what they did at 200,000: the ply saved is worth less the deeper the search, and 8+0.08 searches
deep enough that what is left, if anything, is under what 2,000 games can show.

## E106: the filters' prior made narrow, to cost less than policy.c, not pursued

E104 spent policy.c's budget on accuracy, and accuracy past policy.c's has not played since E51:
cost is the lever, E100. Could a narrower shape of E104's prior read the same tokens for a
fraction of the cost? A move's work was taken to go as the width of a row, 2 views x 8
orientations x 16 filters = 256 in E104. Work in `external/build/e106`; nothing in `src/` changed.

**Shapes.** `pfilter.h` took three switches: eight orientations pooled, or one, the orientation
the node reads as its least of eight, so turning the board still changes nothing; both views or
the mover's alone; output weights set by the value pools, or fixed. At E104's shape it scores bit
for bit as E104 did, polbench's checksum on its random weights unchanged. The fitter's kernel
takes a lane to a unit, so any shape fits; narrow shapes take 4 to 8 s an epoch on the GPU.

**Where a move's cycles go**, polbench on 3,886 positions, least of 30 passes, beside the tune, so
each shape is read against policy.c in the same run. At 16 filters in one orientation, about 105
cycles a move: the loop 7, clip and score 7 to 15, working out what the move leaves 31, and rows
taken off and added about 60, of which about 40 are the table's misses: aliased to a few
kilobytes, the table took the move to 76 at 16 filters and 72 at 32. Once cached, width costs
next to nothing. A move changes 2.11 squares on average; sharing each spread's source, as E104
does, makes 1.54 rows a move, and sharing every prefix of the drops as a tree would make 1.43.
Asking for every move's rows first helped one orientation, 130 to 140 cycles to 113, and not
eight.

| Shape | Width | A move, against policy.c | Held out, the engine | Top 1 |
|---|---|---|---|---|
| policy.c | | 1 | 2.8685 | 21.00% |
| E104: 16 filters, 8 orientations, both views | 256 | 1.10 to 1.14 | 2.6900 | 24.83% |
| 16 x 8, the mover's view | 128 | about 1.0 | **2.7290** | 24.19% |
| 8 x 8, both views | 128 | about 1.0 | 2.8181 on the GPU | 22.7% |
| 8 x 8, the mover's view | 64 | 0.75 to 0.92 | 2.8909 | 21.44% |
| 8 x 8, the mover's view, no gate | 64 | about 0.9 | 3.0745 | 18.19% |
| 32 filters in one orientation, the mover's view | 32 | about 0.9 | 2.9130 | 20.95% |

Fits on all of gen 16, 16 epochs, a new eighth of the files each, as E104's. The orientations
matter most: one orientation starts at 3.10 to eight's 2.92 after an epoch, each weight learning
from an eighth as much, and local patterns turn up in every orientation anyway. The gate is worth
0.19 at 8 x 8.

**A fault found: what was fitted was not what played.** The engine read the gated narrow shapes
0.035 to 0.10 worse than the GPU had fitted them. A node's output weight was held to 16 in the
engine and to nothing on the GPU, and with few filters the weights grow. At 64 in both, which keeps
every shape's sums inside 32 bits, with no gradient past it, 16 x 8 reads 2.7290 in the engine to
the GPU's 2.7287. E104's own fit lost at most its 0.008. Selftest passes 1,033,210,149 checks on
the 8 x 8 shape.

**Not pursued.** The cheapest shape that reads as well as policy.c costs 0.8 to 0.9 of it a move
and some 150 cycles more a node, before the value pools and the node's frame where the table
answered: about policy.c's cost in all. Without the gate it needs no pools and reads 0.21 worse
than policy.c. The floor is a move's 1.5 rows from a table too big to stay in cache and working
out what the move leaves, not the width. 16 x 8 from the mover's view is 0.14 better than policy.c
at about its cost, which is E104's case again. No match was played.

## E107: E102's tune at a long control

Against syntaks E102 did 173 worse at 60+1 than at 8+0.08 on the same openings. Did a tune fitted
to 8+0.08 cost some of that? Two matches, one after the other, nothing else running
(`external/build/e107/run.sh`), from 23:38 on 2026-11-18:

1. E102 (e282ebb, bench 1009458) against the values it started from: the same source with
   4cc0ad0's `src/tune.h`, bench 631025 (`external/baselines/e102-old.exe`), so everything but
   the 42 values the tune moved is equal. 30+0.3, four times 8+0.08, Hash 128 MB each, 6s_4ply
   on seed 1, 2 komi as E102's SPRT, 7 at once.
2. Those old values against syntaks at 60+1, as E102 was there: 2 komi, seed 1's 250 openings,
   Hash 256 MB each, 7 at once. Windows Update restarted the machine 44 games in, at 01:29 on
   2026-11-19; the match was played again from the start from 07:48 (`ltc.sh`), the 44 games set
   aside.

| Match | Games | Result |
|---|---|---|
| E102 against its start values, 30+0.3 | 500 | +146 -97 =257, **+34.2 +/- 18.6**, pairs [2, 51, 108, 74, 15] |
| The same at 8+0.08, E102's SPRT | 1640 | +22.3 +/- 11.2 |
| The start values against syntaks, 60+1 | 500 | +25 -329 =146, **-245.2 +/- 28.0**, pairs [105, 105, 29, 11, 0] |
| E102 against syntaks, 60+1 | 500 | +36 -319 =145, -222.9 +/- 27.0, pairs [99, 94, 49, 7, 1] |
| E102 less the start values against syntaks, pair by pair on the 250 openings | | **+22 [-14, +55]** |

The tune holds at four times the clock, and if anything gains more, though the two are inside
each other's error. Against syntaks at 60+1 the start values do no better than E102, and lean
worse by about what self-play says. They lose as E102 does, 227 of their 329 losses on the flat
count to E102's 230 of 319. So the tune did not cost E102 its long games: the 173 lost from
8+0.08 to 60+1 is the search's, a ply costing Yapper more than it costs syntaks (E102, above).
Neither match lost a game on time, and each had one threefold repetition. 1 h 29 m and 3 h 36 m.

## E108: the rest of gen 16, not kept, and where a deep search's nodes go

Two things the user asked for on 2026-11-19, on the way to gen 17, which waits on the first: if it
gains 10 or more, gen 17 starts.

**All of gen 16.** E97's list holds 465.7M of gen 16's 655.9M scored positions: the 7,408 files
written after 05:27 on 2026-11-17 were never fitted, 2,834,608 games and 190,188,180 scored
positions (`external/build/e108/mklist.py`). E97's recipe on the whole list, 38,640 listings, by
HEAD's trainer (`external/build/e108/run.sh`): 16 epochs, 7x7 and 8x8 joining at the ninth, decay
0.01 on the filters, seed 1. 865,885,221 positions to fit where E97 had 711,393,066, in 1 h 41 m on
the RTX 3070. Averaged over the last epochs: 0.4895 held out, 0.4438 against results; 6x6 gen 16
alone 0.4375 against results on 35.8M held-out positions. The new files bring their own held-out
games, so these do not compare with E97's 0.4925 to 0.4938. The engine reads within 3 hundredths of
the fit on 6x6 at worst, 0.54 on average. Bench 870926. Then an SPRT [0, 10] against E102
(`external/baselines/e102.exe`, bench 1009458), 8+0.08, 6s_4ply, seed 108, 2 komi, 7 at once,
nothing else running, from 14:10:

| Match | Games | Result |
|---|---|---|
| E108 against E102, 8+0.08, SPRT [0, 10] | 2000 | +590 -550 =860, **+6.9 +/- 10.6**, pairs [58, 227, 392, 263, 60], LLR 0.67 |

Inconclusive at the cap, in 1 h 40 m, with five threefold repetitions and no game lost on time.
A fifth more data to fit is worth under 10 here. At E85's rate, +27 for a doubling, it would be
worth about 8, so this reads as that rate holding rather than the data running out. One fit is one
seed, and fits of one recipe differ by 10 to 20 (E92), so this bounds the gain rather than measuring
it. Not kept: E102's network stays. Gen 17 was to start on 10 or more, and does not. Its 6x6
network went in the next day on two more readings, E121.

**Where a deep search's nodes go.** At 60+1 Yapper reaches 16.8 plies a move to syntaks's 19.3,
and E80's counts stop at depth 12. HEAD's search with counters added and nothing else
(`external/build/e108/diag`, `patch.py`; bench 1009458 as HEAD), on 109 positions of E107's
self-play at 30+0.3, moves 15, 20, 25, 30 and 35 of 24 games, each searched afresh to depth 20 with
256 MB of table (`deep.py`, `analyze.py`): 1.45G nodes in the 20th iterations, 19.6 s a search at
the median. Each row is one iteration's own tree, summed over the positions. A node "under" a kind
of move is anywhere in a subtree such a move began, counted once however many lie above it.

| Depth | x the last | Leaf search | Under a 3rd or later reply to a road | Under a reduced move searched again | Cutoffs on the first move | Expected cut nodes that do not cut |
|---|---|---|---|---|---|---|
| 10 | 1.70 | 29.3% | 24.0% | 14.4% | 68.6% | 27.7% |
| 12 | 1.49 | 27.3% | 27.3% | 18.3% | 68.2% | 27.8% |
| 14 | 1.77 | 26.1% | 32.5% | 24.3% | 67.2% | 28.3% |
| 16 | 1.85 | 25.7% | 41.0% | 28.1% | 66.2% | 28.8% |
| 18 | 1.78 | 24.4% | 44.3% | 29.0% | 67.1% | 28.3% |
| 20 | 1.96 | 23.7% | 45.7% | 30.0% | 66.8% | 28.6% |

A ply costs 1.78 times the last from depth 12 to 20, with a fresh table and no clock, and holds
there: no part of the tree comes apart deeper down. Nodes with a road to answer are 3.4% of nodes at
every depth and 15% to 17% of the nodes that search moves, and search 9 to 11 replies each, none of
them reduced. The subtrees under their third and later replies are the one share of the tree that
climbs with depth, from a quarter at 10 to nearly half at 20, where E80 found such a reply beats
alpha 0.9% of the time or less from depth 6 and judged them, at depth 12, too few to reduce first.
Reduced moves searched again in full climb too, from 14% to 30%; the rest holds still. Reverse
futility returns at 63% to 65% of nodes, the null move works 0.2% of its tries at depth 10 and 7.9%
at 20, and a singular test extends half the time at 10 and a third at 20. Two cutoffs in three come
on the first move and one in eight on the third or fourth, at every depth.

E109 tries reducing them.

## E109: late replies to a road a ply shallower

E108's counts found the subtrees under the third and later replies to a road growing from 24% of
the tree at depth 10 to 46% at 20, none of them reduced. Two tunables in `src/tune.h`: from the
`AnswerFrom`th reply on (3), a node with a road to answer searches its replies `AnswerReduce` plies
shallower (1). None are reduced at the root, and a reply that beats alpha is searched again in full,
as any reduced move is (`external/build/e109/patch.py`). At 0 the engine is HEAD node for node,
bench 1009458 under `make TUNE=on` too; at 1, bench 1025277.

Nodes to each depth on E108's positions, each searched afresh by both builds (`ttd.py`, `cmp.py`;
110 positions, 109 from depth 17):

| Depth | Nodes, with / without | Same move |
|---|---|---|
| 10 | 0.961 | 88 of 110 |
| 12 | 0.929 | 86 |
| 14 | 0.934 | 86 |
| 16 | 0.909 | 89 |
| 18 | 0.869 | 87 of 109 |
| 19 | 0.848 | 85 |

Time follows nodes. The saving grows with depth, about 7% at the depth 8+0.08 reaches and 11% to
15% at 60+1's. So the match was played at 30+0.3, as E107 was: Hash 128 MB each, 6s_4ply on seed
109, 2 komi, 7 at once, nothing else running (`run.sh`), from 15:51:

| Match | Games | Result |
|---|---|---|
| E109 against E102, 30+0.3, SPRT [0, 10] | 1446 | +379 -316 =751, **+15.1 +/- 11.4**, pairs [24, 158, 306, 201, 34], **PASSED** |

Passed in 4 h 20 m, with three threefold repetitions and no game lost on time. Kept, with
AnswerFrom 3 and AnswerReduce 1 as the defaults: `make`, `make release` and `make TUNE=on` all
bench 1025277, and `make check` passes. Neither value was tuned, and the change was not played at
8+0.08, where it saves half as much.

## E110: late road replies two plies shallower, stopped

AnswerReduce 2 against E109's 1, one `make TUNE=on` build of E109 on both sides, at 30+0.3 as E109
was (`external/build/e110`): stopped by hand at 600 games, +143 -150 =307, **-4.1 +/- 17.6**, pairs
[13, 71, 140, 62, 14], LLR -1.11. It was not heading for a pass, and the slot went to the search
changes below. Not kept.

## E111: where a node's time goes

A timing copy of E109 (`external/build/e111/prof`: rdtsc around each function, so not node for node
with `make`) on E108's 110 deep positions to depth 15, 220M nodes at 2,507 cycles a node with the
counting on:

| Part | Share | Calls a node |
|---|---|---|
| The network, `node_eval` | 35.1% | 0.83 |
| of which `nn_derive`, the accumulator brought up to date | 20.3% | 0.68 |
| of which `evaluate_frame`, the head | 10.4% | 0.68 |
| The leaf search, `quiesce_from_search` (overlaps the rest) | 14.6% | 0.21 |
| The prior, `score_moves` | 16.1% | 0.09 |
| Both sides' road ends, `board_road_ends` | 11.1% | 1.64 |
| `pick_next` | 6.3% | 1.34 |
| `movegen_road_spread` | 5.4% | 0.23 |
| make, unmake and the outcome together | 5.9% | 1.02 each |

Road ends are worked out from scratch 1.6 times a node and could be carried move by move, a pure
speedup of up to a tenth. Not built: the search's shape came first.

## E112: ProbCut again, from depth 7, on the clock that pays for depth

E75 and E78 built ProbCut: off the PV, with no road to answer and the evaluation at or above beta,
from `ProbcutDepth` the node is first searched `ProbcutReduction` 4 plies shallower at beta +
`ProbcutMargin` 100, and returns that less the margin if it holds. From depth 5 it read -0.6 +/- 15.1
at 8+0.08, and from depth 7, on E77, +5.7 +/- 11.2 at the cap; neither was kept. Both were played at
8+0.08, where a search reaches depth 10 or 11 and the cut has little to cut. E108 and E109 showed the
tree past depth 12 is where the nodes go, and E107 that the engine's trouble is the long clock. So
E78's patch, from depth 7, on E109 (`external/build/e75/patch_probcut.py`, tree `external/build/e112`,
bench 1156007), played at 30+0.3.

Nodes to each depth on E108's positions, each searched afresh by both builds (`external/build/e114`,
`ttd_idle.py`, `../e109/cmp.py`):

| Depth | Nodes, with / without | Same move |
|---|---|---|
| 10 | 0.979 | 89 of 110 |
| 12 | 0.907 | 89 |
| 13 | 0.827 | 89 |
| 14 | 0.763 | 89 |
| 15 | 0.691 | 89 |

The saving grows by about 7% a ply past depth 11, more than any change measured this way.

| Match | Games | Result |
|---|---|---|
| E112 against E109, 30+0.3, SPRT [0, 10] | 486 | +139 -91 =256, **+34.4 +/- 19.1**, pairs [6, 42, 105, 78, 12], **PASSED** |

Hash 128 MB each, 6s_4ply on seed 112, 2 komi, 7 at once, nothing else running, in 1 h 27 m; none
lost on time. Kept with E78's values, none of them tuned: `make`, `make release` and `make TUNE=on`
all bench 1156007, and `make check` passes. What was dead at 8+0.08 passed at 30+0.3, so a cut whose
saving grows with depth has to be played where the depth is.

## E113: what the prior's probability says about a late move

The idea: cut by probability, dropping moves the prior all but rules out. A counting copy of E109
(`external/build/e113/diag`) recorded every move after the first at nodes with a prior, on E108's
positions to depth 13 (183M nodes): its depth, node kind, place in the list, the prior's
probability, the probability mass searched before it, how it was searched, and whether it beat
alpha in full.

| Prior's probability | Reduced moves | Beat alpha in full | Lift over depth, kind and place |
|---|---|---|---|
| 30%+ | 0.1% | 13.96% | 4.13 |
| 10-30% | 4.5% | 4.38% | 1.69 |
| 3-10% | 21.8% | 1.74% | 0.99 |
| 1-3% | 31.3% | 0.78% | 0.82 |
| 0.3-1% | 24.8% | 0.40% | 0.81 |
| 0.1-0.3% | 7.0% | 0.19% | 0.67 |
| under 0.1% | 10.4% | 0.03% | 0.41 |

Between 0.3% and 10% the probability barely beats the move's place in the list. Of the moves
move-count pruning drops, those under 0.1% are 79% and their misses 5.6%, while those at 1% and
over are 4% of the drops and 45% of the misses. So there is a signal at both ends, but no nodes
behind it at the bottom: a move under 0.1% costs about a node, since the search under it ends at
once, and dropping them all would save 2% to 3% of the tree. The cut was written
(`external/build/e113/patch.py`, `PriorDrop`) and not played.

Re-searches, counted on the same positions to depth 15 (`run_re.py`, `restat-d15.txt`): a reduced
move that beats alpha and is searched again in full is 30% of the tree, and the full search holds
68% of the time. By how far the reduced search beat alpha:

| Beat alpha by | Re-searches | Full search holds | Share of the tree |
|---|---|---|---|
| 10 or less | 94,141 | 46% | 11.5% |
| 11 to 40 | 183,268 | 51% | 7.9% |
| 41 to 120 | 285,594 | 67% | 7.8% |
| more than 120 | 239,400 | 91% | 3.1% |

The narrow wins are a fifth of the tree and a coin toss, which is E114.

The prior's mass searched before a move says even less about cost. Reduced moves after 95% of
it cost 1.2 to 1.7 nodes each, so pruning by mass would save about 2% of the tree. The nodes are
in the first moves: those searched in full cost 46 nodes each, against 11 for reduced moves under
half the mass. A cut that drops whole nodes, as ProbCut does, is where depth is.

## E114: a re-search after a narrow win a ply shorter, not kept

A reduced move that beat alpha by `ReShallowMargin` 25 or less was searched again a ply short of
full, and with a reduction of one the reduced result stood (`external/build/e114/patch.py`). On
E112, bench 1153657. Nodes to depth 15 on E108's positions: 0.902 of E109's without ProbCut, 0.911
of E112's with it, growing with depth like E109's.

| Match | Games | Result |
|---|---|---|
| E114 against E112, 30+0.3, SPRT [0, 10] | 1046 | +226 -249 =571, **-7.6 +/- 12.8**, pairs [20, 127, 249, 110, 17], **FAILED** |

**Not kept.** Fewer nodes to a depth is not the measure: ProbCut saved 31% and gained 34, this
saved 9% and lost 8. A narrow win that holds in full is a move about to become best, and searching
it short was the wrong place to save.

## E115: how well the shallow search foretells the node, by depth and margin

A counting copy of E112 (`external/build/e115/diag`: patch.py, run.py, analyze.py,
pcstat-d13.txt). At one node in eight, by key, of those ProbCut could try from depth 5, the node
is first searched 4 plies shallower at beta + m, for m from 0 to 300 until one fails, then searched
as it plays. 110 deep positions to depth 13, 54.6M nodes. With the evaluation at beta or above, as
ProbCut runs:

| Depth | Holds at +100 | Real search agrees | Wrong cuts per 1000 tries | Nodes under its cuts, share of tree |
|---|---|---|---|---|
| 5 | 74% | 97.7% | 16.9 | 12.3% |
| 6 | 67% | 99.1% | 6.1 | 8.9% |
| 7 | 73% | 98.9% | 8.2 | 10.1% |
| 8 | 76% | 99.5% | 3.8 | 8.1% |
| 9 | 70% | 99.9% | 0.5 | 5.7% |
| 10 | 65% | 99.3% | 4.5 | 3.4% |

The shares overlap, since a node at depth 6 lies under one at 8. What it says:

- **From depth 6 the cut is as right as from 7**, and saves about as much again. Depth 5 errs
  twice as often. So E116.
- **No narrower margin deeper.** At 75 the cut saves 1.6% to 1.7% more of the tree at depths 8 and
  9, but its errors at 9 go from 0.5 to 4.6 per 1000, and at 10 from 4.5 to 9.0. The shallow
  search does not foretell the deep one better with depth, not at these depths.
- **Nodes expected to fail low are where it errs.** There it holds 3.8% of the time at depth 7 and
  is wrong 27% of those times: 2% of the nodes its cuts save, a sixth of its wrong cuts. At cut
  nodes it is right 99.1%.
- **Below beta it errs more.** With the evaluation under beta by up to 100, at cut nodes, it holds
  29% to 39% at +100 and is right 92.7% to 97% up to depth 8, for 1% to 2% of the tree a depth.

## E116: ProbCut from depth 6, not kept

`ProbcutDepth` 6 on E112, bench 952302 (`external/build/e116`). Nodes to each depth on E108's
positions, against E112: 0.932 at depth 10, 0.887 at 11, 0.877 at 13, **0.853 at 15**, with the
same move in 85 of 110.

| Match | Games | Result |
|---|---|---|
| E116 against E112, 30+0.3, SPRT [0, 10] | 1656 | +368 -381 =907, **-2.7 +/- 10.0**, pairs [30, 189, 398, 186, 25], **FAILED** |

**Not kept.** As right per try as depth 7 by E115's count, and 15% fewer nodes to depth 15, yet
level. Below depth 7 the shallow search is 2 plies, nearly the evaluation, and agreeing with the
deep search 99% of the time did not make up for what the other 1% decide. Depth 7, where E112 put
it, stays.

## E117: ProbCut only at nodes expected to cut, stopped

E115 found the cut wrong 27% of the time at nodes expected to fail low, a sixth of its wrong cuts
for 2% of what it saves, so E117 tried it only at cut nodes (`external/build/e117/patch.py`, bench
1120391). Nodes to depth 15 on E108's positions: 0.954 of E112's, since the shallow searches at
those nodes rarely held.

| Match | Games | Result |
|---|---|---|
| E117 against E112, 30+0.3, SPRT [0, 10] | 434 | **+5.6 +/- 20.4**, LLR about +0.1, stopped |

Stopped by hand when the day turned to the networks, undecided: it read -6.7 at 258 games and
+6.8 at 410. Not kept; it can be played again as it is.

E118, a late move that leaves a road to finish reduced a ply less (E80's `threat`, +6.8 +/- 11.4 at
8+0.08), was built on E112 (`external/build/e118`, bench 973916, 1.09 times the nodes to depth 15)
and not played.

## E119: a network for each size, of one shape, and only the size in play loaded

The user's call, 2026-11-20: the other sizes pull on the filters 6x6 plays by, so each size gets
weights of its own in the shared network's shape, and only the size in play is loaded. E39's
measure of sharing on 6x6, -6.4 +/- 13.6 for 6x6's own network, came from an engine some 600 Elo
further behind syntaks, fitted on a fifth of today's 6x6 positions, and the user did not take it
as the answer now.

**What changed.** `src/net.h` is now `src/net3.h` to `src/net8.h`, one a size: its filters with
a cell for each of its squares, which is the part of the old 8x8 grid that size reached, and its own
bias, output, skip and head. The arrays carry no length, and `nn.c` checks every one against the
build's shape. The engine builds a size's table, 21 MB on 6x6 and 38 MB on 8x8, when a game of that
size starts or a search of it begins, and frees the others (`nn_select()`, from `teinewgame`,
`search_run()`, `search_start()` and `evaluate()`). `nntrain`'s first argument is a folder, and it
writes a header for each size its games have and no other, so a list of one size fits that size
alone. It still fits several sizes on the grid when they are listed together. `--warm` takes the
built-in networks of the sizes in the games, and `--from` takes one header a size; sizes started
together must agree where they share the grid. The split was made by
`external/build/e119/split.py` from E97's `net.h`, kept there as `net-shared.h`.

**Nothing plays differently.**

| Check | Result |
|---|---|
| bench, `make`, `make release`, `make TUNE=on`, `ARCH=generic` | 1156007 each, as before |
| `make check` | perft passes; selftest 984,120,205 checks, 0 failures |
| Old and new scoring 6027 random positions, 3x3 to 8x8 (`sameeval.py`) | 0 scored apart |
| A 6x6 fit of 3 files, 1 epoch: engine against fit | mean 0.50, worst 1 hundredth; only `net6.h` written |
| The same from that file by `--from`, and 6x6 with 7x7 by `--warm` | read back; 7x7 worst 2 |
| `--from` a 6x6 fit and the built-in 7x7 together | refused: they differ where both sit on the grid |

Memory after `teinewgame` and a search to depth 8 with Hash 16: **54.5 MB on 6x6 and 72.7 MB on
8x8, where the old build took 150.9 MB on either**, since it built all six tables at start. The
binary is 15.7 MB, and the build takes 22 seconds.

## E120: 6x6 fitted alone, level with the shared network

E119's premise put to a match: 6x6's network fitted on 6x6's games and no other size's. The list is
every 6x6 file of gens 15 and 16 in E108's list, all of gen 16 as the user asked: 37,440 files,
14,347,865 games, 771,027,275 positions to fit, where E108's shared fit of the same games had
865,885,221 with the other sizes' 930 files. E97's options that reach 6x6, by E119's trainer:
`lambda` 0.7, 16 epochs, decay 0.01 on the filters, the search's score smoothed over 4 plies
(`external/build/e120/plan.sh`). Two fits, seeds 0 and 1, 1 h 37 m each on the RTX 3070. The
engine reads within 2 and 3 hundredths of them, 0.55 and 0.56 on average.

| Held out, 6x6, against results | gen 15 | gen 16 |
|---|---|---|
| E108, shared, the same 6x6 games | **0.443226** | **0.437460** |
| E120, seed 0 | 0.443411 | 0.437816 |
| E120, seed 1 | 0.443396 | 0.437609 |

Each was built into E119's tree with only `net6.h` swapped and played at 100,000 nodes a move,
SPRT [0, 10], 6s_4ply, seed 1, 7 at once: against E119, which is E97's network split, and the first
seed against E108's network split the same way into the same tree
(`external/baselines/e108split.exe`, which scores 2408 positions exactly as `e108.exe` does).

| Match, 100,000 nodes a move | Games | Result |
|---|---|---|
| E120 seed 0 against E119 | 2000 | +679 -674 =647, **+0.9 +/- 11.8**, pairs [93, 226, 361, 223, 97], inconclusive |
| E120 seed 1 against E119 | 2000 | +682 -689 =629, **-1.2 +/- 11.8**, pairs [100, 208, 382, 219, 91], inconclusive |
| E120 seed 0 against E108's network | 890 | +273 -329 =288, **-21.9 +/- 18.6**, pairs [63, 104, 136, 110, 32], **FAILED** |
| E108's network against E119 | 2000 | +699 -662 =639, **+6.4 +/- 12.1**, pairs [103, 194, 373, 223, 107], inconclusive |

The last was played to read the third. Two seeds level with E119 and a loss of 22 to E108 would put
E108 some 22 over E119, where it had read +6.9 on the clock. It reads +6.4 at equal nodes, so most
of the 22 is an SPRT that stopped on a low run, and the four agree: fitted alone, 6x6 plays as
today's network does, about 6 below the shared fit of the same games. That is E39's -6.4 for 6x6's
own network again, on five times the positions. The other sizes cost 6x6 nothing a match can find.
If they help, it is as more positions on the filters or as the 11% more steps an epoch they bring,
which this does not tell apart. Not kept: E119's network stays. Separate weights keep what E119
measured, 55 MB on 6x6 where 151 were, and the freedom to fit a big board for itself, where E92
found 6x6 taking the filters from 7x7.

## E121: E108's 6x6 network, kept on three readings

The best 6x6 network to hand after E120 is E108's, so its `net6.h` alone went into E119's tree, every
other size E97's (`external/baselines/e121.exe`, bench 1040418), and played E119 on the clock with
nothing else running: 8+0.08, SPRT [0, 10], 6s_4ply, seed 121, 7 at once.

| Match | Games | Result |
|---|---|---|
| E121 against E119, 8+0.08 | 2000 | +585 -539 =876, **+8.0 +/- 10.8**, pairs [62, 228, 380, 262, 68], LLR 0.98, inconclusive |

In 1 h 37 m, with three threefold repetitions and no game lost on time. That is three readings of
one network, each inconclusive at the cap: +6.9 against E102 on the clock (E108), +6.4 at 100,000
nodes (E120) and +8.0 here. Taken together, 6000 games, they read about +7 +/- 6. No one SPRT
passed, so the rule that one which does not pass changes nothing would leave it out; the user kept
it on the three together, as marginally better. Kept: `src/net6.h` is E108's, every other size
E97's. Bench 1040418, the same for `make release`, `make TUNE=on` and `ARCH=generic`, and
`make check` passes.

## E122: today's build against gen 16's player, at the nodes datagen plays

The user asked, as a case for gen 17, how far the engine has come at the count datagen plays: E121
(`external/baselines/e121.exe`, bench 1040418) against E87, which played all of gen 16
(`external/baselines/e87-scratch.exe`, bench 852343), at 20,000 nodes a move, 1000 games on
6s_4ply, 2 komi, seed 1, 7 at once.

| Match | Games | Result |
|---|---|---|
| E121 against E87, 20,000 nodes a move | 1000 | +459 -324 =217, **+47.2 +/- 19.1**, pairs [55, 64, 173, 107, 101] |

In 139 seconds. Gen 16 started on E87 being about 170 above E82, which played gen 15. Most of what
the search has gained since passed on clocks that reach depth 10 or more, ProbCut from depth 7 among
it, where a search of 20,000 nodes ends at depth 7: on 99 of 159 positions from these games, plies
10 to 40, and at 6 to 9 on the rest. So the networks carry most of these 47, and the clock readings
say less about the data a new generation would hold.

## E123: a search tuned for datagen's budget

The user's idea, 2026-11-20: tune the search at the budget datagen plays and use that build for gen
17's games alone, keeping today's tune for the engine that ships, which plays longer clocks. A plan
names its engine and checks its bench, so a separate player for datagen changes neither the data's
format nor what ships.

**Datagen's budget is not `go nodes`.** A datagen search begins no iteration past its budget and
is cut off at 4 times it (`SOFT_NODES_HARD`, now in `search.h`); `go nodes` stops where it is. On
400 positions of gen 16's own games, scored plies 8 to 80, each from a fresh table at Hash 16
(`external/build/e123/budget.py`), E121 reads:

| Budget | Nodes a move, mean / median | Depth reached | ms a move |
|---|---|---|---|
| `go softnodes 20000`, datagen's | 29,714 / 27,466 | 7.88 | 12.3 |
| `go nodes 20000` | 14,649 / 14,920 in its last finished iteration | 6.91 | 8.0 |

So E122, played by `go nodes 20000`, measured a search a ply shallower than the one gen 17 would be
played with. `go softnodes <n>` now gives datagen's budget over TEI, and match.py's
`--dev-softnodes` and `--base-softnodes` and tune.py's `--softnodes` play it. Bench 1040418 from
`make`, `make release` and `make TUNE=on`, `make check` passes, and 20 games of `yapper datagen`
are byte for byte E121's. The tune build at its defaults reads the same nodes and depths at the
same speed.

Datagen today: 100 games on one core in 105.5 s, 96.5 plies a game and 111 openings rejected,
about 3,400 games an hour a core.

**The tune.** It stopped once, at pair 1520, when Windows refused to swap in the state file for a
moment, held by something else on the machine; tune.py now retries that swap, and skips a save
that keeps failing mid-run, since the next pair saves again. Resumed from 1520. 47 tunables: every
one but the clock's 12, which a node budget never reaches, and `PriorDepth`, since equal nodes
cannot see what a move costs to score (E100: the prior from depth 1 read +47 at equal nodes and -15
on the clock). 20,000 pairs at 20,000 soft nodes, Hash 16, 6s_4ply, `r_end` 0.003, 8 at once
(`external/build/e123/tune.sh`), about two and a half hours of play. Plus against minus over its
40,000 games: +1.6 +/- 2.8.

42 of the 47 would change. The largest moves, start to candidate: `QuiesceDepth` 1 to 2,
`NmpDepth` 4 to 6, `ProbcutDepth` 7 to 9, `SingularDepth` 5 to 7, `SingularTtDepth` 3 to 1,
`SingularMargin` 41 to 26, `LmrBase` 19 to 26, `LmrDepth` 3 to 1, `LmrCutNode`, `LmrPvNode` and
`AnswerReduce` 1 to 0, `AspirationWindow` 21 to 46, `CorrRate` 5 to 18, `CorrRateMax` 86 to 148,
`ThreatOne` 42 to 16, `OrderFlat` 91 to 180, `OrderRoadTheirs` 3918 to 2889, `HistoryLimit` 6300
to 4311. Every value is in `python tools/tune.py --name e123-dg --report`.

What it costs a move, on budget.py's 400 positions, one binary, start values run before and after:

| Values | Nodes a move, mean / median | Depth reached | ms a move, mean / median |
|---|---|---|---|
| start | 29,714 / 27,466 | 7.88 | 12.58 / 11.27 |
| candidate | 30,517 / 28,276 | 8.64 | 13.89 / 12.47 |

Three quarters of a ply deeper for 10% more time a move, 2.7% of it in nodes and the rest a
dearer node.

| Match | Games | Result |
|---|---|---|
| Candidate against start values, one binary, 20,000 soft nodes, Hash 16, 6s_4ply, [0, 10] | 714 | **PASSED**, +290 -213 =211, **+37.6 +/- 20.4**, pairs [28, 60, 125, 95, 49] |

**The datagen build.** Today's tree copied to `external/build/e123/dgsrc`, with the candidate's 42
lines put in its `tune.h` by `external/build/e123/apply.py` (the values in `candidate.txt`), built
as `yapper-dg.exe`: bench 792113. On budget.py's positions it reads 30,517 nodes and depth 8.64,
the tune binary's numbers with the candidate's options to the node, so it plays what passed.

**Datagen itself costs more than a move does.** 200 games, seed 7, 20,000 nodes, one core, the
machine otherwise idle:

| Build | Seconds | Positions |
|---|---|---|
| today's values | 237.5, again 234.4 with the same games | 19,645 |
| candidate | 281.4 | 19,528 |
| E87, which played gen 16 | 253.3 | 18,869 |

So 19% more time a game than today's values, about 16% fewer games an hour, where budget.py read
10% a move. Datagen keeps its table through a game, which budget.py does not; that is the likely
difference, not measured. Against gen 16's own cost it is 11% more a game.

**The gen 17 case, E122 again at datagen's budget.** E87 has no `go softnodes`, so its commit
(ec3cd6e) was built again in `external/build/e123/e87src` with only that token added, cut off at 4
times as its datagen.c was: bench 852343, as the binary that played. At this budget it reaches
depth 8.25 on budget.py's positions, 13.39 ms a move; today's values reach 7.88.

| Match | Games | Result |
|---|---|---|
| The datagen build against E87, 20,000 soft nodes, Hash 16 both, 6s_4ply, seed 1, 7 at once | 1000 | +510 -242 =248, **+95.4 +/- 19.1**, pairs [30, 59, 150, 135, 126] |

E122 read +47.2 at `go nodes 20000`. The two moved together: datagen's budget against `go nodes`,
and the tune; the SPRT above puts about 38 of the difference on the tune. So gen 17 played by this
build would come from a player about 95 above gen 16's, at 11% more time a game.

Gen 17 started the same night on this build, eight Hetzner CPX62 at 66 rounds of 30,500 games
(`external/data/gen17/README.txt`). The user ended it on 2026-11-22, each box at a round's end: 421
rounds of the 528 planned, 12,858,400 games, 905.2M scored positions, every file the same size on
its box, at home and on the storage box, and 478 games of the last rounds clean through takref.
360.7 server-hours, $75.14.

## E124: quirky starts, under way

The user's idea, 2026-11-20: starts self-play would never reach, many kinds together, so that
kinds which might each measure level could still widen what the network has seen. Today's starts
are books from games (people's, Yapper's own, positions its search misjudged, one move off a game)
or 4 to 16 random plies that are 70% flats, so tall stacks, walls, uneven reserves and road races
come only where the engine's own play leads. E81 is the caution: tree positions as a sixth of a
fit left the evaluation's spread on held-out tree positions where it was, 233 to 230, so whether
this pays is a match's to say, not a loss's.

Six kinds, each a book of legal moves from the empty board, so the data format and its checks are
unchanged. `external/build/e124/quirky.c` writes them with the engine's own board and move
generator, deterministic from a seed:

| Kind | Plies | How |
|---|---|---|
| stacks | 12-40 | stones put down beside stones 8x, spreads 65% from ply 4, a pile onto one stack weighted 8 x carry x (1 + its height) |
| reserves | 16-40 | one side mostly places, the other mostly spreads, piling onto the placer's stones; top flats within 2 at the end |
| walls | 8-24 | walls 30% of moves |
| caps | 8-30 | half: each side's capstone early, cap-topped stacks moved 6x; half: no capstone |
| roads | 12-30 | a flat weighted by (1 + the longest own line it joins)^2 |
| regions | 10-24 | placements 20x on the edge ring, or the centre, one per line |

A line is drawn again when it ends the game or leaves the side to move a road in one placement.
6,000 lines replayed through takref, every move legal and no game over (`check.py`); 960 datagen
games from them, all replayed by takref (`tools/datacheck.py --check-every 1`).

What datagen kept, 160 games a kind by the gen 17 build, beside a gen 16 file of three sets
(`starts.py`; at the start position, plies scored a game):

| Set | Start ply | Scored a game | Tallest | Buried | Walls | Reserve gap | Starts rejected a game |
|---|---|---|---|---|---|---|---|
| gen 16 self | 9.4 | 84.6 | 1.08 | 0.09 | 0.48 | 0.71 | |
| gen 16 humans | 22.8 | 75.8 | 2.71 | 3.78 | 0.85 | 1.20 | |
| gen 16 off | 39.6 | 59.4 | 3.53 | 7.91 | 2.36 | 1.58 | |
| stacks | 25.7 | 82.6 | 3.54 | 4.47 | 1.05 | 1.15 | 2.0 |
| reserves | 18.9 | 81.5 | 2.31 | 2.14 | 0.81 | 2.79 | 38.7 |
| walls | 15.7 | 76.0 | 1.18 | 0.23 | 4.04 | 0.96 | 1.6 |
| caps | 17.9 | 82.1 | 1.47 | 0.64 | 1.23 | 0.90 | 2.1 |
| roads | 19.0 | 75.6 | 1.41 | 0.53 | 0.96 | 0.89 | 1.8 |
| regions | 16.7 | 79.7 | 1.27 | 0.31 | 0.79 | 0.85 | 1.5 |

The first reserves book, without the piling and the flat check, gave 25,727 rejected starts for
40 games: a placer far ahead on flats is a start the search calls won. Fixed, it keeps a gap of
2.8 of the book's 5.0, the search turning the larger ones away, and costs about a quarter more
time a game for its rejections; the rest cost about what self does.

**Into gen 17** as a second mix (`external/data/gen17/mkplans2.py`, `switch2.sh`), each box from the
round after the one it is paused in: the five sets displaced in proportion (humans 16, variants 12,
swings 16, off 8, self 28%) and the six kinds at 1,024 games each, a round 30,544 games. Each box
builds its own books at seed 1240 + box (`qbooks.sh`): 400,000 lines a kind and 3,000,000 of
reserves, since it draws about 40 starts for each game it keeps. Rewritten rounds take seeds from
40,000,000 + box * 1,000,000 + 500,000, above any the first mix has.

**How it will be judged:** the files are named by set, so after gen 17 one fit with the six kinds
and one without, on otherwise the same files, then an SPRT between them, twice over, since one
pair of fits is one seed.

## E125: the shape of the clock, both ways lost

E102's 500 games against syntaks at 60+1 show the two clocks spending in opposite shapes. Mean
seconds a move:

| Move | 3 | 4 | 5-10 | 15 | 20 | 30 | 40 |
|---|---|---|---|---|---|---|---|
| Yapper | 2.1 | 1.9 | 1.8-1.9 | 2.1 | 2.3 | 2.6 | 2.3 |
| syntaks | 5.9 | 3.5 | 2.0-2.6 | 1.9 | 1.8 | 1.6 | 1.6 |

Yapper's clock does not lose those games. At the turn, its own score first under -1, it has a
median 42 s left to syntaks's 38. It first falls under 5 s in 248 of its 319 losses, but at a
median own score of -12.7, and in only 18 of them above -3; 75 of its 8,813 moves within 1 of level
were played under 5 s, and no game was lost on time. The late seconds go to lost games. E112's
self-play at 30+0.3 spends the same way: 72% of the clock left at move 20, half at move 30.

The moves-left guess, 3 + 1.5 stones of the shorter reserve, is 5 to 8 moves short in the middle
game: at 8 to 11 stones it expects 15 and games went 24. E73 tuned the guess at 8+0.08 and it
barely moved, so the clock's shape had never been tested. The user: hypotheses one SPRT each, then
an SPSA if one pays. Both sides play one `make TUNE=on` build (bench 1040418) with the values set on
dev alone, at 30+0.3 and [0, 10], as E109 and E112 were. The values come from a model of the clock
fitted to Yapper's own spending: a move spends 0.88 to 0.93 of its share, through each game's
median reserve.

| Test | Values | Clock, dev against base | Result |
|---|---|---|---|
| E125a: spend early, as syntaks does | TimeMovesPerStone 80, TimeMovesMin 16 | moves 3-20 x1.35 (depth +0.9), 30-45 x0.68 (depth -0.7), level at move 45 | 1108 games, +232 -251 =625, **-6.0 +/- 11.9**, pairs [20, 127, 269, 128, 10], FAILED in 3 h 15 m |
| E125b: spend late | TimeMoves 0, TimeMovesPerStone 240, TimeMovesMin 5 | moves 3-20 x0.81 (depth -0.5), 30-45 x1.21 (depth +0.6), level at move 45 | 734 games, +148 -174 =412, **-12.3 +/- 14.5**, pairs [9, 96, 187, 62, 13], FAILED in 2 h 8 m |

Both did what they set out to and both lost. Today's shape sits at or near the best this
formula gives in self-play: early depth and late depth are each worth about what they cost, so
moving a fifth to a third of the time either way loses. With E73's tune barely moving the same
knobs, an SPSA over them has nothing to find and was not run. Whatever syntaks gains on the
longer clock, it is not from how Yapper shares its own out. The clock keeps its defaults.

## E126: the newest syntaks, and the old one again

The user heard that syntaks had grown much stronger, and asked for the newest build beside the old,
which stays the yardstick every result since E40 was read against. `main` at 4f224c9 (2026-11-14),
17 commits past 905022f, built stock as a black box with the network its build fetches, cnet023,
the newest published; source deleted unread: `external/engines/syntaks-4f224c9.exe`. Today's
master, c5a6104 (bench 1040418, E121's play), against each as E102 was measured: 8+0.08, 2 komi,
E87's 1000 openings (6s_4ply, seeds 1 and 2), 7 at once, nothing beside it. No game lost on time.

| Against | Games | Result | Lost by road / on flats |
|---|---|---|---|
| syntaks 905022f, the yardstick | 1000 | +322 -465 =213, **-50 [-69, -31]**, pairs [105, 95, 182, 74, 44] | 213 / 252 |
| syntaks 4f224c9, cnet023 | 1000 | +50 -759 =191, **-307.5 [-332, -286]**, pairs [280, 156, 57, 7, 0] | 257 / 502 |

Against the yardstick master is where E102 was: paired with E102's games opening by opening, -7
+/- 31 and +14 +/- 30 on the two seeds. E109, E112 and E121 passed for about 56 in self-play, E109
and E112 at 30+0.3, and none of it shows at 8+0.08 here. Master loses 46 more games by road than
E102 did, 213 to 167, and 22 fewer on flats: E109 searches late road replies a ply shallower, so
that is the first suspect, though about 2.4 standard errors is a lead, not a finding.

The new syntaks is about 240 above the old on the same openings, +231 and +249 paired. Nearly all
of what it adds comes on the count: Yapper's losses on flats double, 252 to 502, where those by
road move from 213 to 257. It wins quiet games that the old one drew or lost, which points at
judgement more than tactics. syntaks 4f224c9 is the bar from here; 905022f stays as the yardstick.
Logs in `external/games/e126`, script `external/build/e126/gauntlet.sh`.

## E127: the search's kernels by hand, and what knowing the board's size is worth

A pure speedup of c5a6104: the same move, nodes and score on every position raced, and bench
1040418. The question was what code specialised by board size would gain. A sampled profile of
E121's search on its own self-play (`external/build/e127/profile.py`) put the time in a few
kernels, so each was written by hand and raced alone and together, with and without the size
compiled in.

Conditions: 300,000 nodes a search from 25 positions of E107's self-play games 0-5, pinned to a
core, builds interleaved, median of 7 paired rounds, clang native, gen 17's download running
throughout. An identical copy of the baseline read between -0.4% and +0.4% over these runs.

| Change | Alone |
|---|---|
| A node that goes on to search gets its frame before its children need it | **+14.8%** |
| A spread's squares and swing from a table and popcounts | +3.0% |
| Both sides' road ends flooded at once | +2.7% |
| ... without wrap masks below 8x8 | +3.8%, with the row above |
| ... and before the table's probe, while its line is on the way | +5.5%, with the two above |
| The best move left found in vectors, with no early exit | +2.2% |
| The bias kept in the accumulator | nothing alone, about +2% on the rest |
| The pool's rounded square as one multiply | nothing alone, about +1% on the rest |
| A stack's road lines tested four directions at once | nothing alone, about +1% on the rest |

The first was a fault of the search's, not of the network's. A table or cache hit leaves a node
without a frame, so each of its children carried its own from further up: 7.17 rows an update, and
a quarter of updates added seven rows or more.

All of them together, as in `src/`:

| Build | Faster |
|---|---|
| clang native | **+38.1%** [+37.4, +39.0] |
| ... on 116 positions of games 40-63, not used while building | **+38.4%** [+37.7, +38.6] |
| ... with seven engines at once, as a match runs | **+36.5%** [+35.1, +38.5] |
| gcc native | +29.2% [+28.6, +29.6] |
| clang generic | +21.7% [+21.3, +22.4] |
| gcc popcnt | +21.9% [+21.3, +24.1] |
| 5x5, 7x7, 8x8, from the books | +31.3%, +24.8%, +24.6% |

Raced again from the index as staged, the same machine code, later the same night with the desktop
in use: +36.9% [+35.5, +38.2] on the first positions and +36.3% [+35.5, +37.1] on the unused ones.
So it is 36% to 38% on clang native.

What the size itself is worth, from a build for 6x6 alone: size, masks, edges and links constants,
no wrap masks and no towers.

| 6x6 alone, against the same kernels for every size | Gain |
|---|---|
| Search, on the unused positions | about +1.5% |
| Perft, full, start and middle game | +3.5%, +1.5% |

So there is still one code path, and one thing in it goes by size: the wrap masks, which only 8x8
needs. Also tried and not kept: a kernel for each count of rows (-2.5%), the network's table laid
out by token (level), and that layout with a row for each orbit of the size's squares, a sixth of
the memory on 6x6, which read about 4% slower alone and level with seven engines at once. That
table is for input buckets to retest, since theirs would be four and five times the size.

Perft's code is instruction for instruction what it was. The start position's full count reads 6%
lower where the linker now puts it, and level with both builds' functions aligned to a page.

Gates: `make check`, and `make perftdiff` over 101,986 positions with no difference. Selftest
now holds the paired floods to the single ones, the swing to the move played and the table's
squares to `move_squares()`, 0 failures on native, generic and popcnt builds. Bench 1040418 from
clang and gcc, native and not, release, `TUNE=on` and debug. The AVX2 paths each have a portable
fallback, which compiles for ARM and has not been timed there. Not played: no Elo is claimed.

## E128: input buckets, by the game's stage and by the capstone, not kept

A wider network costs every move. Input buckets give the filters more weights for the same rows a
move: a view's key picks the plane its rows are read from. The fit keeps a plane every bucket
shares and each bucket's difference from it, begun at zero, and writes the engine their sum. The
other sizes' networks are copied into every plane, and with copied weights every build benches
1040418 with selftest clean. Built on 7432b40 in `external/build/e128`; nothing of it is in `src/`.

| Schema | Planes | A view's key |
|---|---|---|
| stage | 4 | stones left: 0-4, 5-9, 10-14, 15 and more |
| edge | 4 | its own capstone on the edge's ring, the next ring, further in, or none on the board |
| quadrant | 5 | the quadrant of its own capstone as each orientation sees it, or none |

Quadrant was dropped during its first fit, as the symmetries undo it. On 6x6 every square puts the
capstone in each quadrant in two of the eight orientations, so its four planes score exactly as one
quadrant with four times the filters summed in fours: 0 differences over 200,000 random positions
and weights (`capsym.c`). Edge is the key no turn of the board changes: 89,148 checks on every
size, two capstones included, 0 failures (`edgekey.c`). In E107's self-play after the book a side's
own capstone is on the outer ring in 12.7% of positions, the next in 34.9%, the centre four in
45.0% and off the board in 7.4%.

E127's table with a row for each orbit of the size's squares came back for these. 6x6, weights
copied into every plane, so every build searched master's tree, clang native, pinned:

| Build | Table | Against master, alone | Seven engines at once |
|---|---|---|---|
| one plane, expanded | 21.2 MB | -5.5% | -5.4% |
| one plane, packed | 3.5 MB | -3.2% | -2.5% |
| stage, expanded | 84.9 MB | -10.7% | -11.8% |
| stage, packed | 14.2 MB | -9.0%, again -9.2% | -7.3%, again -9.6% |
| edge, expanded | 84.9 MB | -10.1% | -11.3% |
| edge, packed | 14.2 MB | -7.5% | -6.5% |
| quadrant, expanded | 106.2 MB | -11.9% | -13.1% |
| quadrant, packed | 17.7 MB | -8.0% | -6.8% |

The one-plane builds hold master's weights in the buckets' layout: their update alone costs about
5%, and packing takes back 2 to 3 points of it. Master keeps its own table and loop.

Fits: lambda 0.7, decay 0.01, smooth 4, seed 0, each schema against a control fitted on the same
positions. A quarter is 193M positions of gens 16 and 17 over 8 epochs; all is 991M, every file of
gens 16 and 17 as they stood, 70,384, over 16 epochs, with 67.2M held out. Gen 15 is left out, as
g17fit's fit without it held out better on both newer generations, on one seed each. Matches on
6s_4ply, 7 at once, SPRT [0, 10]; the matches on the clock played frozen copies of the binaries
that played at 100,000 nodes (`full.py`, `clock.py`).

| Fit | Held out, against results | 100,000 nodes a move | 8+0.08 |
|---|---|---|---|
| control, quarter | 0.441730 | | |
| stage, quarter | 0.443800 | -8.9 +/- 13.4, 1790 games, FAILED | |
| edge, quarter | 0.445479 | -27.0 +/- 20.2, 798 games, FAILED | |
| control, all | 0.436648 | | |
| stage, all | 0.435846 | **+33.2 +/- 19.2**, 808 games, PASSED | **+2.4 +/- 15.6**, 860 games, stopped |
| edge, all | 0.435964 | **+48.1 +/- 23.3**, 458 games, PASSED | **+2.2 +/- 19.2**, 474 games, stopped |

On the quarter both schemas fitted their own games better than control and held-out games worse.
On all of it both held out better, by 0.0008 and 0.0007 on each generation, and won at equal
nodes, though a test that stops early on a pass reads high, and each is one seed. On the clock both
played level: the table's cost, 7.3% to 9.6% for stage and 6.5% to 7.5% for edge, is 20 to 30 at
E19's 205 a doubling, measured on a much older engine, which is about what each won. The user
stopped both. Stage's key is the output bucket's made coarser, and every layer after the filters
already has weights for each output bucket: the game's stage was specialised already.

Edge's networks also search bigger trees to the same depth: bench 1565510 to control's 1154384 on
all the data, and 2075734 to 1002509 on the quarter. 89% of the quarter's increase is bench's third
position, a forced loss control proves at depth 4 and edge at 11; the other 6x6 positions took 28%
more. Checked before the long fits: every frame of bench and of 25 self-play searches on each
quarter network, 5.24M, equal to a refresh, and 270,277 of them to a naive sum from the exported
header (`verify.py`). Each fit's engine stayed within a hundredth of its fit.

Each clocked log runs three pairs past the result above: the stop killed an engine in each, and
`tools/match.py` scored it a loss. The results are the games before them, with no time loss, crash
or illegal move. Logs in `external/games/e128`.

For a larger network later: a schema has to win more at equal nodes than its table costs, about 25
here, or cost less. A loop for one key a view might take back some of the buckets' 5%; not built.

## E129: a deep network, its judgement in a search, and what it costs there

The fixed-depth ladder against both syntaks builds (master 7432b40, 400 games a leg) put the gap in
judgement: the new build (4f224c9) has gained about 460 on the old one at depth 6 alone, where
Yapper went from +636 to +178. So a value network with depth over the board, in place of one layer
of whole-board filters: a residual tower on 6x6, fitted by hand-written CUDA in
`external/build/deep` (no framework), every source file of the engine compiled in, so positions,
held-out games and the smoothed target are nntrain's own. Nothing of it is in `src/`.

| Piece | What it is |
|---|---|
| input | a square's token (top stone and what lies under it, nn_feature), its height and own stones, the square's place, and E80's twelve globals |
| tower | 6 blocks of two 3x3 convolutions, 64 channels, a gate on each residual, the board's mean and max fed back as a bias every third block |
| value | 1x1 to 32, mean and max over the board with the globals, 128 hidden, a logit for the side to move |
| policy | 1x1 to 32 a square; a move's logit sums what its squares say: a placement's square and stone, a spread's source, every square it drops on by whose stone lands, where it ends, carry, hops, a wall flattened |

The kernels were checked against plain loops (forward 2.6e-5, gradients 5.7e-5), every gradient
group against finite differences at the best of four steps (31 groups under 1%), and the baseline
pass reproduced E128's quarter control on the same held-out games exactly (0.441735 against the
log's 0.441730). AdamW, lr 2e-3, decay 1e-4, warm-up 2%, a cosine to 2%, gradients clipped at 5, a
mean of the weights at 0.9998 for scoring, the policy's loss at half weight; 4096 positions a step,
about 77,000 a second on the 3070.

On E128's quarter (193M positions, 13.07M held out), two epochs:

| Network | Held out, against results | Gen 16 | Gen 17 | Moves, top-1 |
|---|---|---|---|---|
| quarter control, the NNUE on the same positions, 8 epochs | 0.441735 | 0.439167 | 0.447583 | |
| net6.h as shipped (E121, all data) | 0.439208 | 0.436556 | 0.445252 | policy.c 20.1% |
| deep 64x6, one epoch | 0.431153 (1 game in 4) | 0.428978 | 0.436113 | 38.9% |
| deep 64x6, two epochs | **0.429294** | 0.426959 | 0.434612 | **39.5%**, 1.88 nats |

In the engine (`external/build/e129`, a copy of master with `deepnet.c`): the same forward pass in
floats, checked against the card on 85,469 held-out positions, every loss the same to 2e-9. Winograd
F(2x2, 3x3) halves its convolutions: 282 us an evaluation alone against 557 direct, about 800 of
master's nodes at 2.9M a second. Options `DeepNet`, `DeepDepth`, `DeepWeight`, `DeepValueDepth`,
`DeepMix`, `DeepAll`; with none set it benches 1040418.

| Use | Test | Result |
|---|---|---|
| the whole evaluation, every node | equal depth 5, one-epoch net, 200 games | **+269.4 +/- 54.7**, penta [1, 2, 19, 22, 56] |
| its value as the level of the subtree, from 6 plies left | equal depth 8, one-epoch net, 300 games | **-125.7 +/- 35.9** |
| its policy ordering nodes with 8 plies or more left | equal depth 10, 400 games | **+33.1 +/- 25.7** |
| the same | 8+0.08, SPRT [0, 5] | **-36.3 +/- 15.5**, 816 games, FAILED |

The network judges far better inside a search too, not only on the games' own positions, where E81
found no static shape that did. But at 800 nodes an evaluation it cannot be the evaluation. Read at
a node with many plies below, as a correction carried down to every leaf of the subtree, it lost
126: the tower already sees some of what the search below goes on to find, and the two add. Its
policy orders better at equal depth, but nodes to depth 12 rose 15 to 18% (24 positions), and with
the evaluations' own time the clock took that and more. Ordering the moves is not where a better
judge pays: the table move and the killers already lead at the nodes it can afford. What it judges
has to reach the evaluation every node reads, which leaves teaching the NNUE: its scores in place
of the search's as the target (the data's format keeps a score a ply, so a copy of the games
relabelled reads unchanged), on these positions and on ones off the game line, where E80 found the
evaluation 150 short. Not yet tried.

## E130: what the deep network knows that the engine's does not, and the one fact a node can count

E129's network judges far better than the engine's but costs 800 nodes an evaluation. Teaching the
engine's network from its scores on the same positions cannot give it what it failed to learn from
them, so the deep network was used as an oracle instead: where the two disagree, what on the board
says so, and can a node compute it. `external/build/resid`: `resid.c` replays games, takes the
positions a fit takes, scores each with both networks and writes exact quantities beside them;
`resid.py` fits on half the games and scores the other half.

The positions are 2,695,431 from 503 of the 28,144 gen 17 files no list has fitted (E128's lists
predate them), so neither network has seen them: the deep network (two epochs) scores 0.42987
against results, the engine's (E121's net6.h) 0.44094, recalibrated 0.43004. The NNUE's logit
plus the deep one's, as a ceiling, 0.41844: a gap of 0.01160. A group of quantities is scored by
what it closes of that gap when added to the NNUE's logit, binned, in a logistic fit of the
result.

| Quantities | Closes |
|---|---|
| Stones left, empties, buckets; flats, walls, capstones; the lead by the stones left | 0.4% to 0.8% |
| Each side's fewest placements to a road, with captures, squares on a cheapest road | 0.4% to 0.9% |
| Placements that leave a road to finish, one or two | 0.3% |
| Groups: how many, spans, edges; stacks: how many, tallest, own stones and captives under the top | 0.4% to 0.6% |
| Reach of each side's spreads, tops within it, walls a capstone can flatten, moves | 0.1% to 0.4% |
| Each side's moves that threaten a road, the best swing of tops in a move, of road cost | 0.7% to 2.2% |
| **The other side can finish a road with a spread** (`movegen_road_spread`, a bit) | **8.0%** |
| All the above, binned, linear | 12.7% |
| A small network on all of them | 11.4% at best |
| A one-ply search on the NNUE; the other side's best reply to a pass | 24.7%; 7.9% |
| Everything, with both searches | 46.2% |

E57 again: the NNUE has learned every count of the board for itself, roads included. What it has
not is what a move can do, and the one piece of that a node can afford is the other side's road by
spread. It stands in 12.5% of game positions, which no fit excludes (only roads by placement are),
and there the NNUE reads 50.3% for the side to move where the games give 46.0% and the deep network
47.1%. The four ways the search was taught to act on it lost (E23, E41, E54); no fit had been given
it.

**Where the two networks part on the board.** 1500 of those positions, every occupied square
emptied alone and every pair together (`probe.c`): a pair's interaction f - f(-i) - f(-j) + f(-i-j)
in each network, 533,947 pairs.

| Pair | Share of pairs | Mean interaction, deep / NNUE | Correlation | Share of the squared difference |
|---|---|---|---|---|
| Same rank or file, 1 apart | 10.1% | 0.336 / 0.332 | 0.63 | 11.2% |
| Same line, 2 to 5 apart | 18.7% | 0.28 to 0.30, both | 0.55 to 0.59 | 19.2% |
| Diagonal, knight's move, 2 diagonal | 27.1% | 0.27 to 0.30, both | 0.58 | 26.4% |
| Further | 43.9% | 0.276 / 0.281 | 0.57 | 43.3% |

The engine's network reads pairs of squares as strongly as the deep one at every distance, and the
two disagree equally everywhere: no rank, file or neighbourhood holds what it misses, so neither
lines nor local patches as inputs have anything here to aim at. What the deep network has beyond it
is judgement spread over the whole board, about two fifths of it the kind a move ahead supplies.

**The fact as an input.** `NN_BUCKETS` 16: a position whose other side has a road by spread reads
heads of its own, the stones-left bucket plus 8, so the fit learns what the threat is worth in each
phase and through the head in each position. `eval_net_inputs_ends()` takes the other side's ends
that the search already has, and the fit works them out with the same `board_road_ends_both()`, so
the two read the same bit. Selftest passes 1,057,231,412 checks. E128's quarter recipe, seed 0,
against its control:

| Held out | The control (E128's q-control) | With the input |
|---|---|---|
| Against the target | 0.487771 | **0.486168** |
| Against results | 0.441730 | **0.439800** |
| 6x6 gen 16 / gen 17 | 0.439163 / 0.447579 | 0.437294 / 0.445508 |

0.0019, five times what two seeds of one recipe differ by (E92), and twice what the bit added on
top of the network predicted: the fit uses it in context. But the check costs as much as it buys.
On 24 positions of Yapper's own games searched to depth 11, the same build with the bit worked out
and thrown away runs at 2.04M nodes a second against 2.63M without it: **22% of the speed**, about
400 cycles an evaluation, where E61 put the search's own check at 4.6% of its time. Counted inside
it, an evaluation's check tries 13 spreads, 1.2 lines a call touching both ends of a road; bounding
a line by everything it can reach becoming the mover's prunes none, since a line touching both ends
always makes a road that way. A version that skips any spread whose stones fall inside a set that
already failed (`external/build/e130f`) was built and not timed.

| Match | Result |
|---|---|
| With the input vs the control, both quarter fits, 8+0.08, [0, 5] | Stopped by the user at 92 games, +25 -30 =37, -18.9 +/- 49.8: at that price the fit's 0.0019 (about 19 by E42's rule) against a fifth of the speed (E57 put 15% at 20 to 25) is not worth the games. Not kept |

## E131: one block of the deep network against the engine's

If local composition were where the deep network's judgement came from, a design the search could
keep up to date move by move would follow: exact local patterns as tokens, beside the templates. So
the deep trainer fitted the smallest tower first, one block of two 3x3 convolutions at 64 channels
with the board's mean and max fed back, a 5x5 view of each square and nothing more, on E128's
quarter for two epochs in the 64x6 run's recipe, scored on the same 13,074,769 held-out positions:

| Network | Weights | Against results | CPU, an evaluation |
|---|---|---|---|
| The engine's, E128's quarter control | 2.4M | 0.441735 | about 0.15 us |
| Deep 64x1 | 139,456 | **0.447350** | 62 us with a fit beside it, about 54 alone |
| Deep 64x6, E129 | 517,312 | 0.429294 | 282 us |

One block is 0.0056 worse than the engine's network, which E58 and E81 found for one layer of local
filters: the templates over the whole board are the stronger reading, and what the deep network adds
comes from stacking blocks. And at 50 us, 150 of master's nodes, even one block cannot be the
evaluation at a node, so no depth of tower can. The ladder was stopped there by the user, with 64x2
part way through its first epoch, and convolutional networks are set aside.

## E132: what pooling over the orientations loses, and a tail of experts chosen by a gate

The head squares each filter's units and sums them over the eight orientations before anything
combines two filters. An outside proposal called that blind to two patterns firing in the same
orientation, that is in the same place, and offered two fixes that keep the score blind to how the
board is turned: the 64 products of a filter's unit in the two views, orientation by orientation
(A), or units that read all 128 units of an orientation together before the sum (B). The user asked
next for a tail of experts chosen by a gate, such as a road threat.

One co-location is within reach already: a filter with the weights of two others squares to
z1² + 2 z1 z2 + z2², and every unit reads both sides' stones, so any one product costs a filter.
What the head lacks is many at once. Whether that binds was measured on E130's 2,695,431 held-out
positions: `external/build/resid/coloc.c` writes the 1,024 clipped units the head pools, row for row
with `study.f32` (the engine's logit matches exactly), and every head below is a residual on the
NNUE's logit, fitted on even files and scored on odd ones (`coloc.py`, `coloc2.py`, `gates.py`,
`gates2.py`). B's control shuffles each unit's eight orientations on its own, which leaves every
pooled square as it was and destroys every co-location.

| Head | Against results, share of the gap | deep - NNUE, held-out R² |
|---|---|---|
| P, the 128 pooled squares, MLP 32 | 2.4% | 8.10% |
| P + A | 2.6% | 8.19% |
| P + B, 32 units | 3.2% | 9.52% |
| P + B, orientations shuffled | **3.3%** | 9.33% |

Fitted to results the heads overfit after one or two epochs and are read at their best; fitted to
the deep network's logit, after six. Co-location is worth 0.19 points of R², A 0.09, where E130's
weakest board counts were 0.1 to 0.8, and nothing against results. The pooling is not where the deep
network's judgement lies.

The tail, by gate (deep - NNUE, held-out R², four epochs; one head and no gate 7.69%, the NNUE's
logit, skips and bucket alone 5.39%):

| Gate | As an input | An expert for each value |
|---|---|---|
| The other side has a road by spread, 12.5% | **11.28%** | 11.11% |
| They have a move that threatens a road | 8.14% | 7.59% |
| We have one | 7.88% | 7.29% |
| Their road cost with captures, three bins | 8.13% | 7.25% |
| Ours | 7.88% | 6.91% |
| Capstones on the board; either side's tallest stack | 7.73% to 7.76% | 7.45% to 7.67% |
| No fact: a router over four experts of 32, against one head of 128 | 9.34%, 9.22% on a second seed | 8.55%, 8.51% |

Experts never beat the same gate given as an input: splitting the positions costs more than the
specialising gains. And R² of deep - NNUE overstates. Added to the NNUE's logit and recalibrated on
half of the held-out games, scored on the other half, the router's prediction closes 0.1% of the
results gap, a head of 128 at most 0.1%, one of 32 nothing, and each position routed to its likeliest
expert (the router's top weight averaged 0.42) no more. What the NNUE's own pooled squares predict of
the deep network is how the two are calibrated, not what the deep network knows. Only the spread road
counts: 4.9% of the gap this way, 8.0% in E130's linear fit, and E130's sixteen buckets were exactly
this tail with this gate. That fit gained 0.0019 and its check cost 22% of the speed, so the question
left is the price of that one bit. Nothing kept.

## E133: trained selectors, for E130's bit and for the tail

E130's bit, the other side's road by spread, is worth 4.9% of the results gap as a head's input
(E132) and costs 22% of the speed to work out. Three ways to have it cheaper were tried, and then the
user's selector for the tail itself: a router sending each position to one of several heads.

**The exact check made faster.** `external/build/e130f` skips any spread whose road stones lie
inside a set that already failed. It is exact: E130's speed builds patched with it
(`external/build/e130v/v1f`, `v2f`) search the same trees, bench 4,327,504 each. On 24 positions of
Yapper's games to depth 11, two rounds:

| Build | Mnps |
|---|---|
| The bit never worked out (v2 / v2f) | 2.649, 2.631 / 2.645, 2.624 |
| The bit worked out and thrown away (v1) | 2.081, 2.091 |
| ... with the pruning (v1f) | 2.041, 2.051 |

No faster: the floods it saves are not where the time goes.

**A sub-case of the bit, exactly.** Fitted positions never have a road by placement, so a gap the
other side could fill holds a flat of ours. `external/build/resid/sbits.c`, scored as E132's gates:

| Gate | Positions | Of the bit's positions | Results gap closed |
|---|---|---|---|
| The whole bit | 12.48% | | 4.9% |
| A lone stone of theirs onto a gap | 5.74% | 46% | 0.7% |
| Any stone of theirs one square onto a gap | 7.39% | 59% | 1.5% |

Half the positions carry a seventh of the worth: what makes the bit worth having is what a stack can
do.

**A trained selector for the bit.** Read off the network's own units (the pooled squares, skips and
bucket, never its logit, which a selector has to precede), it reaches AUC 0.831 with one unit, 0.858
with 32, and 0.866 with E132's 32 units an orientation; its guess as the gate closes 0.0% of the
gap. It cannot help by construction: what a selector reads off the units, the head can. With
filters of its own, eight in the engine's shape trained on the bit alone (`selnet.py`, `feats.c`),
an eighth of the accumulator's work, AUC 0.771 and 0.0% again. No template finds the threat.

**A selector for the tail.** Corrections on the engine's logit, trained to the fit's own target
(0.7 of the smoothed search score, 0.3 of the result) on even files and scored on odd ones (`tail.py`),
as gains over the recalibrated logit (target 0.47722, results 0.43487), negative being worse:

| Tail | Against the target | Against results |
|---|---|---|
| One of 32 | -0.1e-4 | +3.6e-4 |
| One of 128, four times the cost | -2.1e-4 | +2.9e-4 |
| A router over four of 32, all computed | -2.3e-4 | +3.4e-4 |
| A router to one of four, switch-style and load balanced | -2.0e-4 | +2.3e-4 |
| ... to one of eight | -3.7e-4 | +0.6e-4 |
| The nearest of four centres of the pooled squares, a tail each | -2.9e-4 | +1.5e-4 |
| ... of eight | -5.0e-4 | -0.3e-4 |

Past its first epoch every tail beyond one fits its own positions and loses held-out ones, and at the
first epoch none gains more than 0.6e-4 on the target. The engine's tail already reads what the
pooled squares hold, and a router adds capacity, not information. E128 found capacity paying only on
all the data, so 1.35M positions cannot exclude a gain at that scale, but nothing here points to one.
Nothing kept.

## E134: gen 17 fitted, every quirky kind kept

The user, once gen 17 was in: find whether any of E124's six kinds is bad, and keep only what
gains. E124 planned one fit with the kinds and one without, played against each other twice over;
asking after each kind needed more fits than matches could judge, so the kinds were judged on
held-out games and only the network that came of it played. A fit reports on the held-out games of
the files it lists, so fits of different lists report on different games. `external/build/e134/heldeval.c` scores a network as nntrain scores a warm
start, on the held-out games of any list. A game is held out by its place in its own file, so a
file's held-out games are the same whichever fit read it, and heldeval gives a fit's own report to
the last digit. Every network here is scored on the held-out games of the normal files (gen 16, and
gen 17's humans, variants, swings, off and self), which all of them read and none fitted, and on
each kind's own.

**Stage A**, on a quarter: every fourth file of gens 16 and 17 in order, 24,632 files and 317.8M
positions to fit, 8 epochs at E128's settings (lambda 0.7, decay 0.01, smooth 4); all six kinds,
none, and each left out, on seeds 0 and 1, and all six again on seed 2 (`stageA.sh`). The six are
13.0% of the quarter's positions, each 2.1 to 2.3%. The normal held-out games, 18.9M positions,
against results, x 1e-4 better than all six of the same seed, and against the fit's target, the
mean of the two seeds:

| Fit | Positions | Seed 0 | Seed 1 | Against the target |
|---|---|---|---|---|
| none | 276.6M | -15.9 | -11.8 | -9.1 |
| all but stacks | 310.6M | -6.8 | -1.3 | -4.6 |
| all but reserves | 310.8M | -5.1 | -5.0 | -4.8 |
| all but regions | 310.9M | -2.5 | -2.9 | -3.5 |
| all but caps | 310.9M | -1.2 | -2.6 | -1.5 |
| all but walls | 311.2M | +0.7 | +0.9 | -0.4 |
| all but roads | 311.2M | +0.7 | +0.8 | +0.1 |

All six on three seeds: 0.443175, 0.442986 and 0.442697 against results, a spread of 4.8e-4, and
2.1e-4 against the target. Each kind's own held-out games, against the target, x 1e-4 worse than
all six, the mean of seeds 0 and 1:

| Fit | stacks | reserves | walls | caps | roads | regions |
|---|---|---|---|---|---|---|
| none | +17.3 | +15.5 | +26.6 | +11.3 | +11.9 | +11.6 |
| all but stacks | +6.2 | +4.2 | +4.4 | +4.1 | +3.6 | +2.8 |
| all but reserves | +3.8 | +5.8 | +4.2 | +4.4 | +5.2 | +4.1 |
| all but walls | -0.5 | +1.3 | +11.7 | +0.3 | +1.1 | -0.8 |
| all but caps | +0.8 | +1.6 | +4.2 | +2.7 | +2.2 | +1.1 |
| all but roads | -0.6 | +0.3 | +1.5 | +0.3 | +0.5 | -0.2 |
| all but regions | +0.5 | +3.4 | +5.0 | +2.5 | +3.2 | +1.8 |

The rule, set before the fits: a kind goes only if leaving it out beats all six by more than the
seed spread on both seeds. None does, so all six stay. Together they are worth 13.9e-4 against
results from 13% of the positions; for scale, E128's control gained 50.8e-4 from a quarter to all
of it, four times the positions over twice the epochs. Stacks and reserves help every kind's
positions as well as the normal games, and every kind helps the others: none is worse on each
kind's games than leaving out that kind alone. Walls helps walls' positions and little else. Roads
shows no gain anywhere, its own positions included, and is the one to try without if any is.

**Stage B**, all of it: every file of gens 16 and 17, 98,528, 1,271M positions to fit, the same
settings over 16 epochs, seed 0, in blocks of 16M positions rather than 64M to fit the memory free
(a block's size changes only the shuffle) (`full.sh`). The load committed 40.3 GB at its peak, the
page file growing from 16 to 22.6 GB, then the fit held 17.3 GB and ran at full speed, 2 h 48 min.
On the held-out games of every normal file, 75.5M positions, which none of the three fitted:

| Network | Against the target | Against results | gen 16 | gen 17 |
|---|---|---|---|---|
| all of gens 16 and 17 | 0.485274 | 0.439599 | 0.433000 | 0.445547 |
| E128's control, 70,384 files | 0.485557 | 0.440740 | 0.433986 | 0.446828 |
| shipped | 0.486139 | 0.444635 | 0.437460 | 0.451103 |

11.4e-4 better against results than E128's control, which never played master, and 50.4e-4 better
than the shipped network, on both generations. For scale, E128's buckets held out 7e-4 to 8e-4
better than their control and won 33 and 48 at 100,000 nodes; this network has the same shape, so
nothing to pay on the clock. Its engine is within 4 hundredths of its fit (mean 0.64), bench
1033020, selftest clean; frozen copies of it and master in `external/build/e134/bin`. Against
master, which plays E121's network, 8+0.08, SPRT [0, 10], 6s_4ply, seed 134, 7 at once, nothing
else running (`sprt.sh`):

| Match | Games | Result |
|---|---|---|
| E134 against master, 8+0.08 | 794 | +252 -185 =357, **+29.4 +/- 17.7**, pairs [20, 86, 133, 123, 35], LLR 2.96, **PASSED** |

In 39 minutes, with two threefold repetitions and no game lost on time; a test that stops early on
a pass reads high. Kept: `src/net6.h` is this fit's, every other size E97's. Bench 1033020, the
same for `make release`, `make TUNE=on` and `ARCH=generic`, and `make check` passes.

## E135: untied filters, stopped at the smoke fit

The user's first pick from the architecture rebuilds, 2026-11-23: each of the 1024 units a filter of
its own, 512 a view with weights at every square, in place of 64 filters seen through the board's
eight symmetries, so the same table and the same work a move. `external/build/e135/make_tree.py`
makes it from master: `NN_FILTERS` 512 and `NN_ORIENTATIONS` 1, which the engine, its 32-bit bounds
and the card's kernel all take as written; each game in a fit turned by a symmetry drawn each epoch
from the seed and its key, held-out games as played; selftest's eight-way check of the evaluation
off in that tree only (1,052,227,848 checks, 0 failures). A fit repeats to the byte, the engine reads
within 2 hundredths of it, and the 6x6 header is 37 MB.

Every 49th file of E134's list, 2,011 files and 26.0M positions, 2 epochs at E134's settings:

| Fit | Held out, target | Against results | Time |
|---|---|---|---|
| tied, master | 0.515042 | 0.479208 | 32 s |
| tied, its games turned as the untied fit's are | 0.514618 | 0.478990 | 31 s |
| untied | 0.526642 | 0.493449 | 91 s |

Turning the games leaves the tied fit where it was, so the 142e-4 is the untied network's: each of
its weights learns from an eighth of the positions a tied one does, and the head's gradient adds
make its fit 3.4 times as slow, about 9.5 hours for all the data. Nor is it eight times the filters:
Tak's value and the turned games are symmetric, so the best untied network still spends a pattern's
units in all eight orientations, and saves only on patterns that are themselves symmetric. Not
fitted in full.

## E136: the network steering the search, killed by its own test

The user asked for something more innovative than a larger network, 2026-11-23. The proposal: two
more outputs on the same accumulator, one for how far a search will move from the static score
(volatility) and one for the other side having a winning blow next move (threat), with the search's
margins, stand pat and reductions reading them. E80 had found reverse futility's wrong returns
gathered where the other side can finish a road by spread (4.5% of the returns, 57% of the wrong
ones), and E133 the network's own units reading that bit at AUC 0.87, so the hope was a free and
wider version of what four exact checks had paid too much for (E23, E41, E54).

The test, with its bar set before it ran: on held-out positions of E134's normal files, which it
never fitted (`external/build/e136/vol.c`, 1,374,263 positions of 990 files), heads fitted on even
files and scored on odd ones (`vol.py`). The units' head had to put at least 30% of the large misses
(the game's search score over two flats from E134's) in its top tenth, and 1.25 times what a head on
cheap facts puts there (the stones left, buried stones, walls, empties, the tallest stack, both
sides' road by spread, lead, reserve, ply, the score itself).

| Head on | Spearman | R2, log | Large misses in the top 10% | top 20% |
|---|---|---|---|---|
| The score's size alone | 0.293 | 0.386 | 13.0% | 26.1% |
| Cheap facts | 0.428 | 0.450 | **20.1%** | 37.6% |
| The network's pooled units | 0.412 | 0.452 | **19.6%** | 36.0% |
| Both | 0.444 | 0.477 | 21.8% | 38.5% |

Against the smoothed score it reads the same: 19.6% against 20.3%. A fifth of positions miss by over
two flats and the best head's top tenth holds twice its share of them: how far a search moves is
barely on the board, and the units know no more of it than a few counts do. The threat head reads
the spread bit at AUC 0.842 (cheap facts 0.663), which is the bit itself, less exactly. Killed.

**Where the deep network's knowledge sits.** On E130's positions (`phase.py`), logistic fits of the
result on each network's score and on both: the engine's 0.43001, the deep one's 0.42073, both
0.41842, a gap of 0.01159. Per position the gap is 0.011 from 6 to 30 stones left and 0.014 with
2 or fewer; the last five stones hold half of it because half the positions are there. It is spread
over the game as E130 found it spread over the board.

## E137: the deep network on the search's own positions

The user asked whether teaching the engine's network from the deep one (E129's last paragraph) could
be a large step. E129's case leaned on E80: the evaluation 150 short one move off the game line, on
positions no fit had seen. So before any fit: does the deep network read the positions the search
asks about better than the engine's does, by more than it reads games' own positions better?

`external/build/e137/tree.c` scores E80's 2,476,740 tree positions (no road to answer, no forced
result; every score matches E80's side files) with E134's net6.h and E129's two-epoch deep network,
neither ever fitted on a tree position. `tree.py` reads each against the node's own 20,000-node
search, and fits a line of the search's score on each network's score (both clipped to 1000) on
even files and reads what it leaves on odd ones. Games' own positions are E130's study, with E121's
network, the same way.

| Positions | Network | Search less the network | Spread | Spread after a line |
|---|---|---|---|---|
| Tree, E80 | E79, whose search wrote them | +149.0 | 229.5 | 182.4 |
| | E134 | **+27.9** | 223.2 | 170.2 |
| | deep | -6.5 | 215.6 | 157.1 |
| | both in one line | | | 154.2: the deep network takes **17.9%** of E134's leftover variance |
| Games, E130 | E121 | +8.8 | 283.1 | 182.3 |
| | deep | +4.4 | 259.8 | 174.0 |
| | both in one line | | | 164.4: **18.7%** of E121's |

What the deep network takes of the engine's leftover on tree positions, by plies into the tree (1-2,
3-6, 7 on): 15.9%, 17.4%, 18.6%. By the game's ply (before 40, 40-79, 80 on): 23.2%, 17.2%, 16.5%.
Where the other side has a road by spread: 19.4%.

E80's flat and a half is mostly gone: E134's network reads the search's own positions 28 short where
E79's read them 149 short, and it has never been fitted on one either. The deep network adds the
same share off the game line as on it, about 18% of what the engine's network leaves, at every depth
into the tree and in every phase. Off the line holds no store of judgement for a teacher beyond what
it brings on the line, so teaching is worth at most the deep network's edge on games (99e-4 against
results, E129), of which the engine's shape takes only part (twice the width took 25e-4, E91). What
neither network reads, 82% of the leftover against a 20,000-node search, is what the search finds.
No fit yet.

## E138: why the engine's network cannot copy the deep one

The user asked why the engine's network cannot reach the deep network's accuracy (E129, 99e-4
better against results), and for the remedy. Two causes were open. It may not learn the judgement
from game results: one result labels about sixty positions, and E128's quarter control scores its
held-out games 0.0053 worse than its own, where the deep network scores both alike (0.428998 fitted,
0.429306 held out). Or it may not be able to represent it. So the engine's network was fitted on the
deep network's own scores, which carry no noise.

`deep.c --relabel` (`external/build/deep`, built as deep5.exe) scores every position the fit takes
with E129's two-epoch network averaged over the eight symmetries, so that a student exactly
symmetric is not asked to copy the teacher's asymmetry, and writes round(310 x logit) into that
ply's score, in copies of E128's quarter. Averaged, the teacher reads the held-out games at 0.426937
against results, against 0.429306 one way round (its own log, 0.429294). nntrain reads the copies
unchanged with lambda 1 and no smoothing, so held out against the target is against the teacher,
whose own entropy (0.479474 on the fitted positions, 0.479734 held out) is the floor; what a fit
scores above it is KL(teacher || fit). E128's quarter recipe otherwise, seed 0. 128 filters needed
E91's step kernel, several units a thread, ported to today's trainer; at 64 it writes master's
network byte for byte. All in `external/build/e138`.

| Fit | Labels | Above the teacher, its own positions | Held out | Held out, against results |
|---|---|---|---|---|
| quarter control, E128 | results | | | 0.441735 |
| t64, master's shape | teacher | 0.0107 | 0.0113 | 0.442343 |
| t64e16, the same, 16 epochs | teacher | 0.0103 | 0.0108 | 0.441771 |
| th64, head 64-64 | teacher | 0.0094 | 0.0099 | 0.440412 |
| t128, 128 filters | teacher | 0.0079 | 0.0087 | **0.438219** |
| r128, 128 filters | results | | | 0.439286 |
| the teacher | | 0 | 0 | 0.426937 |

Fitted on the teacher, master's shape ends where it ends on results, and stays 0.0107 above the
teacher on the very positions it was fitted on, with nothing left to generalise (0.0008 between
them). It cannot represent the judgement; the 0.0053 it loses on results between its own games and
held-out ones was noise it learned by heart. Relabelling the games gives it nothing, as the user
held. Twice the epochs take 4% of it, so the fit is not stopping short. Every lever of capacity takes a slice: a head four times as wide 13%, twice the filters 26%,
which costs a quarter of the speed (E91). And labels and capacity work together: twice the filters
gain 0.0041 against results on the teacher's labels and 0.0024 on results, where r128 spends its
extra units learning noise (0.0092 between its own games and held-out ones, the control 0.0053).

Where t64 parts from the teacher, on 1,310,915 positions of 303 relabelled files
(`resid/resid_t.py`, E130's `resid.c` built with t64's network; a correction fitted on even files,
scored on odd): the error is broad (rms 0.45 logits, the worst tenth of positions holds half of it).
Every count of E130 together closes 3.9% of it, roads by spread 2.6%, a one-ply search on t64 9.6%,
all of them 11.6%. A weight for every stack and direction by what the stack is and the next two
squares that way (5,880 tokens, `resid/rays.py`) closes 1.0%, the control of square tokens 0.1%. It
grows with the stacks in every stage of the game (`resid/split.py`): with under three stones left,
0.0105, 0.0145, 0.0173 and 0.0228 for a tallest stack of up to 3, 4 to 6, 7 to 9 and 10 or more; with
fifteen or more left, 0.0064, 0.0085, 0.0102. Heights up to six are exact in the token, so the window
is not it.

So the engine's network misses how what is on the board combines, which no count, no move ahead and
no sum of local patterns supplies: a sum of templates squared and pooled, then 128 numbers into a
head, is two layers over the board, and the deep network's edge is in composing what it sees, block
on block (E131: one block is worse than the templates). Width and head buy composition slowly by
brute force. What would buy it in kind is depth over the board the search can keep up to date move
by move.

## E139: a second level over the board, accurate and too slow

E138's remedy, fitted on the usual target as the user asked, with merged sizes kept working, since
every size is to be refitted from 6x6 with one network path. `external/build/e139`: each tree is a
copy of master with `nn.h`, `nn.c`, `nntrain.c` and selftest changed; nothing is in `src/`.

| Piece | What it is |
|---|---|
| windows | in each orientation and view, the board's four corner windows of side size / 2 + 1, 16 units each, reading only the stacks inside: rows of the same accumulator, zero outside their window |
| second level | in each orientation, both views' window units clipped, through 32 units, the same in every orientation; clipped, squared and pooled over the orientations as the filters are |
| head | reads 160 pools, the filters' 128 and the second level's 32 |
| fit | window rows on the trainer's grid as the filters are; window bias and second level per size, as the head |

Symmetry and the colour swap hold by construction, and selftest passes 1,057,225,781 checks on random
weights. The trainer's step kernel was checked weight by weight against finite differences of
`forward()` (`gradcheck.c`, every block within 1.5%). With master's six networks and the second level
zeroed it benches 1033020, master's count. A fit of 5x5, 6x6 and 7x7 together writes all three, each
within a hundredth of the engine, and a warm start from them scores exactly what they ended at.

Fits on E128's quarter in its control's recipe, held out against results:

| Fit | Held out, against the target | Against results | 6x6 alone, against master |
|---|---|---|---|
| E128's control | 0.487771 | 0.441730 | 1.00 |
| twice the filters, E138's r128 | 0.486542 | 0.439286 | about 0.75 |
| windows and a second level | 0.485925 | 0.438962 | 0.55 |
| the same, the second level also reading the filter units | 0.485386 | **0.438001** | 0.47 |

37e-4 from master's shape is a third of the deep network's lead, about 37 at equal nodes by E42's
rule, and a little more than twice the filters. The engine reads the last within 1.01 hundredths
of its fit on average, worst 7: cutting a second-level unit by 8 bits before it is squared costs
more with 256 inputs. On 6x6 alone (`speed6.py`, bench's eight 6x6 positions to depth 11 over TEI)
it runs at 0.47 of master: the window rows a fifth of a node, the second level, eight orientations
of 32 by 256, most of the rest. The mixed bench, whose other sizes count flats, flatters it to 0.75.

Ways to make it cheaper, each exact unless said:

| Change | 6x6 speed | Accuracy |
|---|---|---|
| skip input pairs both clipped to zero, by a scalar list | slower | |
| the same found eight at a time by a compare and a mask | +12% on the fitted network | |
| the second level in one orientation only, the one whose side to move's filter units sum highest, a tie going to the smaller units as bytes | 0.69 of master with windows | fit stopped by the user before its first epoch |
| the same without windows | 0.81 | epoch 1 behind the control's (0.456856 to 0.456279), stopped |

Fitted with the second level reading them, the units went sparse by themselves: 80% of filter units
and 73% of window units at zero, where 71% and 53% were before. The one-orientation level is symmetric
by construction: turning the board permutes the orientations' sums, so the frame turns with it, and two
orientations whose units are equal give the same second level whichever is taken. Its trainer picks
the orientation from the engine's own integers and reads within 0.48 hundredths. An L1 pull toward
zero on the second level's inputs was stopped by the user in its first epoch, since its shape could
not ship.

Last, the second level computed only where it could change a decision. In a copy of master's search
that only counts (bench unchanged), of the evaluations the network computes, 15%, 28%, 46% and 57%
land within 25, 50, 100 and 150 hundredths of the bound that reads them: stand pat against alpha and
beta, reverse futility against beta and its margin, ProbCut and the null move against beta. Two fits
of master's shape that differ only by seed differ by 100 rms on 212,964 positions; the second level's
network differs from the control by 125, so its own correction is about 75 rms, and keeping most of
it means half of all evaluations. At 0.4 us each in eight orientations, or 0.14 in one, that is 0.75
or 0.88 of master. E128's buckets gave up 33 to 48 at equal nodes to 6.5% to 10% of speed, four to
seven a point, so 37 at equal nodes cannot pay for even the best of these. Not kept; the second level at every
node is closed at today's speed. Two seeds of one recipe disagreeing by more than the whole second
level does leaves the fit's own variance as an error that costs a node nothing to attack.

## E140: a wider head, stopped in its second epoch

More weights where a node pays least for them: the head, 16-32 today. Its cost was measured exactly
first (`external/build/e139/widen_head.py`): master's six networks with the head widened and every new
unit zero bench 1033020, master's count, so any change in speed is the width's own. On 6x6 alone
(`speed6.py`, depth 11, median of four) 32-32 runs at 0.953 of master and 64-64 at 0.773, so 64-64
cannot pay and 32-32 needed 0.002 to 0.003 against results on the quarter. Its quarter fit in
E128's control's recipe stood 0.455674 against results at epoch 1, 6e-4 ahead of the control's
0.456279 where the second level had stood 19e-4 ahead, and was stopped in epoch 2. Not kept.

## E141: more output buckets, free at a node, level in play

Capacity with no cost at a node: master's eight output buckets by stones left, each split three ways
by a second count. A key has to be the same under the board's symmetries and a colour swap, so each
is a count from the side to move's view. `external/build/e141`: a tree is master with `NN_BUCKETS`
and `eval_net_inputs()` changed; the trainer reads the bucket through the latter, so fit and engine
agree with nothing else touched.

Three keys were weighed on 5.2M 6x6 positions of E128's quarter. Whether each side's capstone is
on the board was dropped there: both are out in 97% to 100% of positions past the opening and 72% in
it, and one on the board is always a top stone the inputs already read. Stones buried under others
(stones played less squares covered) follow the stage so closely that fixed cuts would empty most
buckets, so each stage is cut at its own thirds. The flat lead with komi splits behind, level and
ahead about 50, 16 and 34 in every stage. Each key's cost was measured exactly: master's heads copied
into every new bucket bench 1033020 for all three trees, and on 6x6 alone they run at 1.013, 1.004
and 0.992 of master, inside the runs' noise.

Quarter fits in E128's control's recipe, all eight epochs (the user: more heads on less data
converge later, so none was judged before its third), averaged, held out against results:

| Fit | Buckets | Held out | Against results | Gen 16 | Gen 17 |
|---|---|---|---|---|---|
| E128's control | 8 | 0.487771 | 0.441730 | 0.439163 | 0.447579 |
| buried stones | 24 | 0.486920 | 0.440736 | 0.438241 | 0.446420 |
| flat lead | 24 | 0.486875 | 0.440680 | 0.438163 | 0.446414 |
| both | 72 | 0.486597 | **0.440182** | 0.437672 | 0.445900 |

Three seeds of one recipe spread 4e-4 here (E134), so each key wins by 2.5 to 4 spreads and both
together by about one more. The 72-bucket fit started worst, 9e-4 behind the control at epoch 1,
and finished best. Fitted on all the data in master's own recipe and list (E134's, 16 epochs), it
was level or behind master's fit for seven epochs and ahead from the eighth, ending 0.480826 held
out and **0.435134** against results to 0.481219 and 0.435604: 5e-4, the same on both gens, a third
of the quarter's. The engine read it within 0.65 hundredths on average, worst 5, as master's own.
Against master at 8+0.08, with master's other sizes carried in all 72 buckets so only 6x6 differed:
**-11.0 +/- 14.4**, SPRT [0, 10] failed in 982 games.

Not kept. Unlike E128's input buckets, capacity in the head paid less on all the data than on the
quarter, not more: 6.5 times the data let eight heads learn most of what the split gave 72. 5e-4
is about 5 at equal nodes by E42's rule, within the 10 to 20 that two fits of one recipe differ by,
and the match found nothing of it. The head is not where master's network is short.

## E142: master's network fitted better, with the fit steered from inside

Master's shape left alone; only how it is fitted changes. `external/build/e142`, nothing in `src/`.

**Seeds averaged, then distilled.** E134 left three quarter fits of one recipe that differ only by
seed. They sit 93 to 104 hundredths apart on the same positions, and averaging their outputs holds
the quarter out 15e-4 better against results for two and 20e-4 for three (0.438909 alone on average,
0.436902 for all three). A network of master's shape fitted on the three's mean score, written into
a copy of the quarter (`relabel.c`, λ 1, no smoothing, as E138 did), led the same seed's usual fit by
75e-4 after one epoch, stopped improving by the third and was behind from the seventh, when it was
stopped. E138 again: a teacher's scores do not lift this shape, even a teacher of its own shape.

**The fit steered from inside.** The trainer (`make_loop.py`, `loop_code.c`) stops at a checkpoint
every so many epochs, saves its whole state (weights, Adam's moments, the mean), writes what it knows
about itself, and waits for a file of decisions: the rate, a rate per layer, decay, λ, smoothing,
when the mean starts, a rollback to any saved state, stop. Every decision is logged with its step,
and a replay of the log writes the same bytes. Without the options it writes master's trainer's
bytes. Decisions read half of the held-out positions, chunks of 4096 taken alternately; the other
half judges. The target was left alone: moving λ toward the results would improve the loss against
results without playing better (E81).

Fitted on all of master's data in master's own recipe and seed, it was master's fit to the digit
until the first decision. The first checkpoint found **34 of the head's 128 second-layer units dead**:
in their bucket each sat at 0 or 1 on every position and had had no gradient for tens of thousands of
steps. Master's shipped network has them too. `revive.c` brings such a unit back on a saved state: its
constant goes into the next layer's bias, using the weights as rounded (the raw weights moved the
output up to 8.5 hundredths, the rounded ones 0.0007), its outgoing weights go to zero, and it starts
again as at a fit's start; the fit loads the state by rollback. Revived with Adam's moments cleared,
most died again within an epoch: the step counter's correction then makes a restarted weight step
three to six times the rate for hundreds of steps. With no momentum and its layer's typical second
moment, the head stayed alive to the end. That was the only decision taken.

| All data, averaged | Held out | Against results | Reporting half |
|---|---|---|---|
| master's network (E134) | 0.481219 | 0.435604 | 0.435838 |
| steered, head revived from epoch 2 | 0.480795 | **0.435056** | **0.435315** |

5e-4 on the half no decision read. A shared seed does not remove a seed's noise, since any change
sends the fit down another path, so this is one to a few seeds' worth, not a clean measure.

Two other readings. At a rate around 0.0008 the weights bounce across the valley floor: the mean of
two checkpoints half an epoch apart held out 24e-4 better than either, where half an epoch's progress
was 7e-4. But the rest of the schedule still brought 26e-4 beyond that mean, so the schedule was left
alone, and afterwards the best mean of saved states (epochs 15 and 16) added only 0.7e-4 to the
trainer's own last-tenth mean: the cosine and the mean already take the noise. And 5% to 9% of the
second layer's lead, reserve and komi weights sit at the fixed point's clip, which no loop decision
can relieve.

**Trainer screens.** Quarter fits in E128's control's recipe, one change each, two seeds each against
the control at the same seed. The control's two seeds differ by 8e-4 here, twice E134's spread, so
only a change that agrees across seeds counts:

| Change, against its own seed's control | Seed 0 | Seed 1 |
|---|---|---|
| peak rate 0.001 (0.002) | +5e-4 | |
| peak rate 0.004 | +7e-4 | |
| warm-up over the first 2% of steps | -6e-4 | -4e-4 |
| a filter weight whose token was in no position of the batch keeps its moments and takes no step | +1e-4 | |
| filter decay 0.03 (0.01) | -5e-4 | -5e-4 |
| dead head units revived at every epoch | -15e-4 | -5e-4 |
| warm-up, decay 0.03 and revival together | -15e-4 | -11e-4 |

The rate is at its best. Without warm-up 40 to 66 second-layer units are dead after the first epoch
of the quarter, with it 12: the first steps at the full rate are what kill them. The untaken branch
of the sparse update, compiled in, changed how the card's compiler fuses the Adam step and moved a
default fit at the sixth digit, so it is compiled in only when asked for. Revival first missed most
dead units on the quarter: its test, a second moment below 1e-30, suits an epoch of all the data; it
now asks for a second moment below a thousandth of its layer's.

The three together on all the data, in master's recipe (`f-combo`), ran behind master's fit on held
out from the third epoch to the fifteenth, as much as 1.2e-3 behind the revived run against results,
and the last tenth's mean brought it level with that run:

| All data, averaged | Held out | Against results | Reporting half |
|---|---|---|---|
| master's network | 0.481219 | 0.435604 | 0.435838 |
| head revived from epoch 2 | 0.480795 | 0.435056 | 0.435315 |
| warm-up, decay 0.03, revival every epoch | 0.480852 | 0.435216 | 0.435477 |

The engine reads it less closely than any other fit, within 1.24 hundredths on average and 7 at
worst against the usual 0.5 to 0.65 and 3 to 5. Decay 0.03, which won both quarter seeds, is the
suspect for both: on six and a half times the data the rare rows it calms get positions enough of
their own, the stronger pull holds the filters back, and the smaller weights round more coarsely to
the fixed point.

Not kept: nothing has played. Revival is the one gain to hold on all the data, twice, and E141's
verdict on the head needs a rider: it is short of nothing, but master's recipe leaves a quarter of it
dead. The fit to make is warm-up and revival at decay 0.01.

## E143: the head alone, the straight sum of the pools taken out

The user asked why the network had both a linear term on the 128 pools and a head of 16 then 32
units, and to take the linear term out. It was there as the head's starting point: E48 added the head
beside the network of E44, so a head that had learned nothing added nothing. Fits are from nothing
since E87, so that reason was gone; E65 had measured the linear sum as the main positional path (a
spread of 253 hundredths on bench against the head's 126), and no experiment had removed it.

`external/build/e143/make_tree.py` made the test tree: the trainer holds the output weights at zero
(their random draw still taken, so every other weight starts as in master's fit of the same seed),
and nn_score() drops the dot product. E134's recipe, list and seed, all of gens 16 and 17:

| Averaged weights, the same held-out games | Master's fit (E134) | The head alone | |
|---|---|---|---|
| Held out, against the target | 0.481219 | 0.481057 | -1.6e-4 |
| Against results | 0.435604 | **0.435471** | -1.3e-4 |
| Gen 16 / gen 17 | 0.433000 / 0.437443 | 0.432805 / 0.437353 | |
| Engine against the fit | 0.64, worst 4 | 0.64, worst 4 | |

Level within the seeds' spread. What changed is the head. On 336,710 held-out positions of 401
files (`deadunits.c`), a unit is dead when it sits at one side of its clip on every position of its
bucket:

| | Master's network | The head alone |
|---|---|---|
| First head layer, dead | 37 of 128 | 4 of 128 |
| Second head layer, dead | 6 of 256 | 0 of 256 |
| First layer inside its clip, on an average position | 51.2% | 61.8% |
| Second layer inside its clip | 30.4% | 60.3% |

The linear sum carried the board and left a third of the head with no gradient; without it the head
carries the board and stays alive.

| Match | Games | Result |
|---|---|---|
| The head alone against master, 8+0.08, non-regression [-20, 5] | 248 | +66 -51 =131, **+21.0 +/- 29.7**, pairs [6, 25, 49, 36, 8], **PASSED** |

The other sizes' networks (E97) leaned on the linear sum, so they were fitted again head-only, warm
from the new 6x6 network's filters with fresh heads: E97's listings of 3x3 to 5x5, 7x7 and 8x8 as
E97 weighted them, and every sixteenth gen 17 6x6 file, 141M positions, 8 epochs at rate 0.001,
E97's shares and lambdas, decay 0.01 (`lists/others.list`, `f-others`); its 6x6 network was
discarded. On the newest games, gen 16 at 20,000 nodes, it held out against results 1.8e-4, 2.7e-4
and 2.0e-4 better than E97 on 4x4, 5x5 and 8x8 and 1.5e-4 worse on 7x7 (3x3 2.7e-4 worse). At
8+0.08, non-regression [-20, 5]: 4x4 **+4.6 +/- 19.3**, PASSED in 150 games; 5x5 -6.4 +/- 16.4 when
the user stopped it at 650 games; 7x7 and 8x8 not played. Gen 18 (more games of those sizes) is
under way to fit them properly.

Kept as a full removal (`make_clean.py`): no Output array in a header, no output weights in the
engine, the trainer, its two kernels or selftest. A trainer reads a header's arrays by name, so an
older header still starts a fit, its straight sum dropped. Every network shipped has zero output
weights, so the removal benches as the test tree did, 1082203, from native, generic, release and
TUNE=on builds; a warm fit at rate 1e-12 writes the 6x6 header back byte for byte; make check
clean. The other sizes' warm refits were replaced the next day by E145's.

## E144: input buckets by stack regime, capstone ring and stackiness, won at equal nodes

The user wanted a cleverer bucketing key than E128's stage, for the filters: a view's key picks the
plane its rows are read from, each plane a shared one plus the bucket's difference from it, fitted
from zero. Three keys, each a count that no turn of the board changes (`external/build/e144`):

| Key | Buckets | Changed by a carry from an ancestor (6x6 searches) |
|---|---|---|
| regime | neither, theirs only, ours only or both side tops a stack of 5 or more, each view | 3.9% |
| ring | its own capstone on the edge's ring, the next, further in, or not placed (E128's edge), each view | 10.4% |
| stacky | buried stones against the thirds of the output stage (E141's cuts), both views alike | 13.5% |

A view whose key changed is carried from its last accumulator under that key, exactly, as E128's
were. Every build with the head-only network copied into each plane benches the head-only count,
selftest clean. Each key fitted on all of E134's data in its recipe, seed 0, against E143's f-nolin
(held out 0.481057, against results 0.435471), then a fixed-node SPRT against the head-only build:

| Key | Held out | Against results | 100,000 nodes a move, [0, 10] | Speed, packed table |
|---|---|---|---|---|
| regime | 0.481645 | 0.436007 (+5.4e-4) | INCONCLUSIVE: 2,000 games, +10.8 +/- 11.8, LLR +1.60 (read PASSED, see below) | 0.950 |
| ring | 0.481207 | 0.435318 (-1.5e-4) | **PASSED**, 1,092 games, **+26.5 +/- 16.7** | 0.950 |
| stacky | 0.482015 | 0.436368 (+9.0e-4) | not played | 0.921 |

regime's SPRT read PASSED, +10.5 +/- 8.5 over 3,898 games, but at fixed nodes both builds repeat
themselves, and past 2,000 games the book's 1,000 openings came round again: the PTN holds 2,000
distinct games, each later pair the earlier one move for move (948 of 949 with the same result).
The first 2,000 alone read +10.8 +/- 11.8, pairs [88, 197, 385, 225, 105], LLR +1.60 of 2.94. Found
2026-11-29; match.py now refuses more pairs than openings at fixed nodes or depth. ring's 1,092
games played no opening twice.

Speed is speed6 at depth 13 on a quiet machine; E127/E128's table with a row per orbit of the squares
beat the expanded one by 1 to 1.6 points. As in E128, buckets win at equal nodes while holding out no
better. On the clock the table costs 20 to 35 at four to seven a point, about what ring won; the clock
SPRTs were never run, as the session turned to E146.

## E145: the other sizes on gen 18

Gen 18 played 3x3, 4x4, 5x5, 7x7 and 8x8 on four rented servers from 2026-11-24 23:55 PST, at
20,000 soft nodes, by master's engine with E123's datagen tune (so E97's networks played those
sizes), from random openings, every round giving each size about the same scored positions
(external/data/gen18/README.txt). At 16:00 the next day 79 cells of each size were home: 38.5M to
41.0M scored positions a size. Two ways of fitting them, both in the head-only trainer:

- Every size together: 4x4 to 8x8 every file home, 3x3 a quarter, and gen 17 6x6 files spread
  evenly to the other sizes' total (13,671 files, about 170M positions), E97's multi-size recipe
  (16 epochs, shares 7=0.33 and 8=0.2, both joining at the ninth, decay 0.01, lambda 0.5 on 3x3
  and 4x4, smoothed over 4): 28 minutes, its 6x6 network thrown away.
- Each size alone, E134's single-size recipe on the same files (3x3 every file of the same 79
  cells): 2 to 6 minutes each.

Held out against results on gen 18's held-out games, with the networks staged by E143 (its warm
refit) on the same games:

| Size | E143's refit | Together | Alone | Engine against fit, together / alone |
|---|---|---|---|---|
| 3x3 | 0.596015 | 0.504869 | 0.500615 (all 79 cells' games) | 3.09, worst 36 / 0.55, worst 5 |
| 4x4 | 0.432900 | 0.379636 | **0.376395** | 1.29, worst 15 / 0.58, worst 3 |
| 5x5 | 0.378304 | **0.334529** | 0.335523 | 0.56 / 0.51 |
| 7x7 | 0.449046 | **0.433065** | 0.439747 | 0.49 / 0.50 |
| 8x8 | 0.491454 | **0.478257** | 0.486782 | 0.49 / 0.50 |

The small boards fit better alone, and only alone does the engine read them as closely as their fits:
sharing the grid with bigger boards gave their heads weights large enough to magnify the fixed
point's rounding. 7x7 and 8x8 run short of data alone (7x7 held out flat from the fourth epoch,
8x8's loss against the target rising) and gain from 6x6's filters, as E92 found.

Kept: 3x3 and 4x4 fitted alone, 5x5, 7x7 and 8x8 from the fit of every size, 6x6 E143's. Against
the networks E143 staged, 8+0.08, SPRT [0, 10], each size's 4-ply book:

| Size | Games | Result |
|---|---|---|
| 4x4 | 208 | +56 -25 =127, **+52.2 +/- 18.3**, PASSED |
| 5x5 | 208 | +105 -57 =46, **+81.6 +/- 27.3**, PASSED |
| 7x7 | 260 | +196 -50 =14, **+220.6 +/- 53.0**, PASSED |
| 8x8 | 208 | +194 -13 =1, **+463.4 +/- 99.6**, PASSED |

The margins on 7x7 and 8x8 say more about E143's warm refits, which were never played there, than
about gen 18. Against E97's networks, which leaned on the straight sum, nothing was played. Bench
932009 from native, generic, release and TUNE=on builds; make check clean.

## E146: the final flat margin as a second target, level at best

KataGo learns faster for predicting the final score beside the win. The Tak form: the flat margin
at the game's end, komi included, for the side to move, aimed at by a head of its own that reads
the last layer's 32 units, a weight a unit and a bias for each bucket, and is never written out, so
the network that plays keeps its shape. Its gradient joins the value's at the last layer.
`external/build/e146/tree` (`margin.diff`) adds `--margin w`, `--margin-roads r`, `--margin-unit`
(3.1 flats, the value's own units) and `--margin-clip`; at weight 0 it writes master's trainer's
bytes, and bench is master's.

First a probe on the quarter's held-out games (`probe.c`, 225,624 games, one position in 16): not
one flat win ends with the winner behind, nor a flat draw off level, and 17% of road wins end with
the road's winner behind on flats. The margin's spread is about 2.5 flats at every stage; flat wins
are by 2.1 on average, roads leave 3.3 either way. Readouts of the margin on master's network, fit
on half the games and scored on the other half, explain 0.349 of its variance from the value alone,
0.367 with the skip inputs, 0.385 from the last layer and 0.355 from the pools. So most of the
margin was unexplained, and the last layer held a little more of it than the value used.

Quarter fits (E128's quarter, 8 epochs, seed 0) against master's trainer on the same games, the
first head-only control on the quarter:

| Averaged weights | Against results | | Margin head, rms error |
|---|---|---|---|
| Master's trainer | **0.440627** | | |
| Margin, weight 0.3 | 0.441477 | +8.5e-4, behind at every epoch | 1.935 flats |
| Margin, weight 0.1 | 0.440636 | +0.1e-4 | 1.935 |
| Weight 0.3, road games left out of it | 0.441156 | +5.3e-4, behind at every epoch | 1.936 |

The margin's spread is 2.48. Both weights leave the margin head at the error a readout from
master's untrained last layer already had: aiming at the margin taught the network no margin it did
not hold. The rest of it is the rest of the game. Where the target pulls hard it costs the value,
road games' noise about a third of that. Not taken to all data. The value's target here is
mostly the search's score, which is already in flats, so a target that only restates the outcome
has little to add, which is what E138 and E142 found of other labels. Not kept.

The same session checked the list's guess that self-play plays one komi. It does not: datagen draws
it, 2 in two games of three and 0, 1, 1.5, 2.5 and 3 for the rest. At 2, white and black each win
32% on flats, and half a flat either way moves 9% of the games.

## E147: reverse futility's margin widened with the evaluation, level on the clock

KataGo predicts how far its own value will be off and trusts uncertain positions less. Before any
head was built, a probe asked whether the network knows where it is wrong (`external/build/e147`,
`probe.c`), on E80's 2.48M nodes of real search trees, each searched again to 20,000 nodes: the
nodes reverse futility trusts the evaluation at. Readouts fit on half the roots and scored on the
other half explain, of the distance from the search, 0.119 from E88's keys (buried stones, stones
left, tallest stack), 0.124 from the evaluation's own size and 0.164 from the last layer; of the
evaluation being too high, which is what the prune bets against, 0.030, 0.208 and 0.221. So that
direction is almost all in the evaluation itself: in a tree the side to move is ahead at most nodes,
and the further ahead the evaluation puts it, the more it overshoots (above 8 flats it beats even
the depth-7 margin of 371 at 8.5% of nodes, against 0.4% near level). Fit on game positions, as a
trainer would, the last layer loses a third of its power on tree nodes: on the game line the
evaluation sits near the search, E81.

So the test needed no head: `RfpEval`, the margin a ply grown by RfpEval/1024 of the evaluation above
level, default 0, both builds benching as master. At 128 one position took 59% more nodes to depth
12. The tune build against itself at 8+0.08, 400 games each, then an SPRT:

| | Result |
|---|---|
| RfpEval 16 / 32 / 64, screens | -7.8 +/- 23.3 / +7.8 +/- 21.3 / +6.1 +/- 22.5 |
| RfpEval 32 against master, [0, 10] | stopped by the user at 1,844 games, +453 -456 =935, **-0.6 +/- 10.0**, pairs [40, 211, 418, 218, 35], LLR -2.15 |

Not kept. Like E88's margins by phase and by buried stones, a margin shaped by what the evaluation
gets wrong is level once the clock pays for the nodes it keeps.

## E148: a head of 64 then 32 units, a fifth of its cost

The user asked for a 64-32 head, 16-32 today, the head being the network's only reading of the board
since E143. Master's networks widened with every new unit zero bench as master (`widen_head.py`), and
run at **0.798** of its speed over the same nodes (depth 13, five rounds); at the usual exchange that
wants 0.008 to 0.014 against results. On E128's quarter against E146's head-only control:

| Averaged weights | Against results | Held out against the target |
|---|---|---|
| 16-32 (master's) | 0.440627 | 0.486888 |
| 64-32 | **0.438963** (-16.6e-4) | 0.485553 |

Ahead at every epoch, by 12e-4 to 21e-4, about four seeds' spread and two and a half times what E140's
32-32 head showed at its first epoch; engine against the fit 0.53, worst 2. A fifth of what its speed
costs, and the quarter overstated head capacity before (E141), so not taken to all data.

## E149: the head's units squared, as the filters' are

After E148 the user asked for more activations, and picked squared units in the head first. Both head
layers now read their inputs clipped and squared, as the filters' units are before pooling: in the
engine each unit is squared once it is cut to 16 bits, (u * u + 2^13) >> 14, and the fit reads the
same, its slope inside the clip times 2u. 48 multiplies a score, free at a node. Selftest clean, the
engine within 0.53 of its fit. E128's quarter against E146's head-only control, by epoch:

| Epoch | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | averaged |
|---|---|---|---|---|---|---|---|---|---|
| control, against results | 0.454723 | 0.451189 | 0.449451 | 0.447014 | 0.444874 | 0.442845 | 0.441380 | 0.440817 | **0.440627** |
| squared head units | 0.454253 | 0.450546 | 0.448904 | 0.446413 | 0.444119 | 0.442113 | 0.440451 | 0.440079 | **0.439861** |

-7.7e-4, ahead at every epoch, one to two seeds' spread; held out against the target -6.5e-4. The
head candidate for an all-data fit, not yet run.

## E150: a second pool per filter, the sum of its plain units

The user's second pick: each filter pooled twice over its orientations, the sum of its clipped
squares as now and the sum of its clipped values, so the head reads 256 pools. With the plain pools
weighed zero the build benches master's 932009, and runs at **0.945**. On the quarter it was behind
at every epoch (+4.7e-4 to +15.5e-4) and was killed by the user in its seventh. Not kept.

## E151: the head's activation as a table

The user picked three functions for the head: a leaky clip, a smooth clip (0.5 + 0.5 tanh(2x - 1))
and SiLU (x sigmoid(4x), capped near 2). The engine reads each head unit through a table of 1025
16-bit entries over [-4, 4), interpolated, written once by a script so no machine's libm can move a
bench; the fit reads the same integers. With the clip as its table the build benches 932009, so
the mechanism is exact; as built it runs at **0.943** (48 lookups replace a loop the compiler
vectorised). Quarter against the control (0.440627):

| Head | By epoch against the control (e-4) | Averaged |
|---|---|---|
| leaky | +1.0 +5.8 +4.1 +6.8, killed by the user in epoch 5 | |
| smooth | -12.7 -5.1 -7.6 -4.6 -6.4 -8.4 -8.5 -6.6 | 0.440025 (-6.0e-4) |
| SiLU | +3.0 +2.6 +2.0 +0.2 +0.0 -0.2 -1.6 -0.6 | 0.440550 (-0.8e-4) |

Smooth sits a hair behind E149's squares and costs a table; nothing kept. E149 stays the head
candidate.

## E152: what limits the layer that reads the stacks

The user held that the feature transformer limits the network, and asked for targeted changes and
new formats built for Tak. The measure is E138's copy of the quarter relabelled by the deep network:
fitted with lambda 1 and no smoothing, a shape's held-out loss less the teacher's own entropy is
what it cannot represent, without the results' noise. Master's shape (head only, since E143) sits
**0.01105** above the teacher, and on seed 1 0.01119, so two fits of one shape differ by about
1.4e-4 here. Everything is in `external/build/e152`; nothing is in `src/`.

**Master's layer, counted** (`census.c`, 204,559 held-out positions). Every one of the 128 pools
carries something no other does: replacing one by its mean costs 2.7e-4 to 1.5e-2 nats, no two
correlate beyond 0.9, and 99% of their variance needs 111 of the 128 directions. Most filters are
local: a pool has 2.3 of its 8 orientations live on average, 75 of the 128 fewer than two, and those
hold 79% of their lone stones' weight in a 3x3 window (`support.py`; uniform weights would put 25%
there). The layer is a bank of local patterns, each at a place of its own and seen in eight
orientations, beside a few broad counters that the head values most. About 70% of its lanes are
below zero in a position, and no unit reaches the clip at 1.

**Where a node's time goes now.** Master with the update done twice runs at 0.909 of itself on 6x6,
with the scoring done twice at 0.916: the update is a tenth of a node and the network under a fifth,
where E43 found the update alone a third. 128 filters, master's network padded with zero filters so
that the nodes are master's, run at **0.819**.

| Change | Above the teacher | From master | Cost at a node |
|---|---|---|---|
| master, seed 0 / seed 1 | 0.01105 / 0.01119 | | |
| no fixed point in the fit | 0.01106 | +0.05e-4 | |
| a stack over six carries its seventh stone | 0.01093 | -1.2e-4 | table 4/3 |
| products: unit f times unit f + 32 in each orientation, 32 more pools a view | 0.01121 | +1.6e-4 | head 192 inputs |
| a second threshold on every unit, its own bias, pooled beside the first | 0.01067 | **-3.8e-4** | **0.924** |
| cubes, clip(z)^3 for clip(z)^2 | 0.01072, seed 1 0.01074 | **-3.3e-4, -4.5e-4** | **1.004** |
| fourth powers | 0.01110 | +0.5e-4 | |
| x^2 + alpha x^3, alpha learned a filter from 0 | 0.01123 | +1.8e-4 | |
| the strongest orientation in place of the sum | 0.01506 | +40e-4 | |
| 128 filters each the same under the half turn, in 4 orientations | 0.04250 | **+315e-4** | head 256 inputs |

The fixed point costs the fit nothing, and the token's window is not the limit. Co-location adds
nothing, as E132 found offline. The half-turn filters, twice as many on the same lanes, cannot fit
their own positions: a filter that reads the same under the half turn sums a place and the place
opposite before its clip, so a road along one edge and half of one along each of two opposite edges
read alike. Their engine reads the fit within 0.45, so it is the shape and not a bug. Each filter's
eight distinct orientations are worth far more than the lanes they cost, and so is the sum over
them: the strongest orientation alone loses 4e-3.

Only a sharper reading of each unit gained: a second threshold, or the cube, about 3.5% of the gap.
The second threshold costs 7.6%. The cube is free (computed beside the square in master's pool it
runs at 1.004), exact across builds (native and generic bench alike with its engine), and replicates
on a second seed; but fitted on the usual target it was level, -0.8e-4 held out and +0.3e-4 against
results on E146's quarter, starting a thousandth behind. Like width in E138, it shows on clean
labels and is spent on noise in the usual ones. E149's squared head units, on the same quarter:
-7.7e-4.

Two formats did not reach a fit. **A canonical orientation** would compute each filter once instead
of eight times, but Tak positions have no stable direction: the centre of mass of the occupied
squares changes octant on 25% to 37% of plies, and on 41% to 57% against three plies back, where a
frame's ancestor is (`canonprobe.c`). The frame would be near random, E135's untied network again,
and the engine would refresh at most nodes. **Windows**: an update that adds a windowed filter's
lanes only in the orientations whose window holds the square is exact but runs at 0.96, the branch
per row and orientation being unpredictable where master's update is branch-free in registers; and
with the update a tenth of a node, a perfect one is worth 5% at most.

So the layer has no slack and no cheap fix. Its limit is that it is one layer of templates, and the
only levers that buy representation, width and depth (E139), cost speed in proportion. Nothing kept.

## E154: lone stones onto an empty square or onto one's own, counted

The idea, from a player: a lone stone moved to an empty square is nearly always a wasted move, and
one moved onto your own stone nearly always too, so such moves could be reduced further. E55's
quiet spreads (-26.0 when reduced a ply more) and E80's `idle` lumped them with stack spreads that
capture nothing, so they were counted alone first. E113's counting copy, with its mass bucket
replaced by the move's kind and whether it leaves the mover a road to finish by a placement
(`external/build/e154/diag`), was run on master (bench 932009) on E108's positions from 24 games,
to depth 15 (`kstat-d15.report.txt`; depth 13 reads the same). Every move after the first at a
quarter of the nodes from depth 4, off the PV, with no road to answer; lift as in E113, against
moves at the same depth, node kind, place and way of search.

| Kind | Reduced moves | Reduced nodes | Nodes each | Beat alpha | Lift | Pruned moves, beat alpha |
|---|---|---|---|---|---|---|
| Lone flat to an empty square | 0.8% | 0.2% | 1.0 | 0 of 39,407 | 0 | 0 of 1,059,065 |
| Lone wall or capstone to an empty square | 0.3% | 0.1% | 1.2 | 1 of 13,118 | 0.02 | 4 of 97,126 |
| Lone stone onto one's own | 4.5% | 1.5% | 1.7 | 603 of 234,599 | 0.65 | 40 of 2,186,532 |
| Lone stone onto theirs, for comparison | 26.5% | 23.2% | 4.3 | 11,596 | 1.08 | 1,321 |

The player is right about the moves and the search knew it already. The prior gives 99.9% of lone
flats to an empty square under 0.1%, so they are ordered last: most are dropped by move-count
pruning, and a reduced one costs a single node, the child cutting at once. A lone stone onto one's
own does beat alpha now and then, nearly always when the prior gives it 1% to 10%, and at depth 7
and up costs 1.8 nodes. Removing every reduced move of both kinds outright would save under 2% of
the nodes under reduced moves; a ply more of reduction saves a fraction of that, below what a match
could measure. Not built.

## E155: a lab of new network shapes: products along lines the one find

The user asked for a whole new network from scratch, shapes nobody has tried, and no cost argument
ruling one out before it was fitted. `external/build/scan1126/nnue_lab.py` is a PyTorch bench for
that: nntrain's recipe in floats (E152: the fixed point costs a fit nothing) on exactly nntrain's
positions, written out by `export.c`, so a new shape is a few lines and not a kernel. Nothing in the
build depends on it. Every fit is master's 64 filters and head with one part added or changed, each
part held to the board's symmetries by construction, on `teach8`: every eighth file of E138's list
relabelled by the deep network, 24.16M positions and 1.63M held out, lambda 1, 8 epochs, seed 0.
Master's shape reads **0.496630** held out against the teacher and 0.450086 against results. These
compare only with each other.

| Added to master's shape | Against the teacher | Against results |
|---|---|---|
| **Products along lines**: each line of the board as a product of 6x6 matrices, one a square by what stands there, 8 units read off it, a set for each distance from the edge | **-31.4e-4** | **-48.1e-4** |
| The same with 4x4 matrices | -26.7e-4 | -37.2e-4 |
| Span tokens: each group of road stones by the box it spans, and each empty square beside one by the box a stone there would join | -9.5e-4 | -14.5e-4 |
| Influence tokens: each empty square by how near each side's nearest stack is | -8.4e-4 | -12.3e-4 |
| The empty squares' span tokens alone | -4.9e-4 | -8.5e-4 |
| A second level of 32 units reading the clipped units of their own orientation (a ceiling: no engine could keep it up to date) | -3.9e-4 | -9.1e-4 |
| 32 units from tables addressed by which of a filter's orientations are on, up to the board's turns | -3.3e-4 | -4.8e-4 |
| Master's shape again, seed 1 | -2.9e-4 | -4.3e-4 |
| One view's units pooled against the other view's | -2.9e-4 | -4.8e-4 |
| The second level reading all eight orientations | -2.0e-4 | -4.3e-4 |
| Products along the whole board, 4x4 matrices, 16 units | -1.5e-4 | -3.5e-4 |
| The second level reading bits through lookup tables of four | -1.4e-4 | -6.3e-4 |
| Each filter's units pooled against its own under every turn | +2.0e-4 | +3.0e-4 |
| The second level reading the units as bits, own orientation | +25.5e-4 | +32.0e-4 |
| Every line's exact pattern as one token | +43.5e-4 | +52.3e-4 |
| Every square with its four neighbours as one hashed token | +179.4e-4 | +242.7e-4 |
| The second level reading the bits of all orientations | +182.6e-4 | +255.3e-4 |

Two fits of master's shape differ by 3e-4 here, so everything from the second level down to the
whole-board products is nothing. A layer above the first adds nothing even where no engine could
afford it, lookup tables and orbit tables add nothing, and what is pooled beside the squares adds
nothing: E138's finding again, that this network is not short of ways to combine its units. Units
read as bits are worse than nothing, and exact patterns and hashed neighbourhoods far worse: tables
of rows each seen too rarely to learn. The tokens that say something the stacks do not, what a
placement would join and whose the empty squares are, are real and small.

The products along lines are ten times the noise. A line's product is a small state machine run
along it: what a square does to the reading depends on what came before it on the line, which no
sum of rows can say, and it is what a road is. Along the whole board in one path the same thing is
worth nothing, so it is the line that matters and not the product. With 4x4 matrices it keeps 85%
of the gain against the teacher and 77% against results, at a quarter of the arithmetic: the shape
E156 builds.

Before the lab, the C trainer answered one question on E138's benchmark (64 filters 0.491032, 128
filters 0.488436): filters confined to a window do not fit as well as whole-board ones. 16 whole
filters with 112 in a 3x3 window at every place read 0.494043, and with 112 in a 4x4 corner window
0.492297, both behind 64 whole filters.

One thing found on the way is kept, in the lab and in E157's trainer. Adam moves every weight
alike, so a unit that sums many inputs is thrown about at the filters' rate and dies: a second
level reading 1024 bits was dead in six steps, and the head died under 896 pools. Each part now
takes a share of the step that goes with how many inputs its units sum, and a head past 256 pools
starts narrower.

Fifteen more shapes are written and checked, and were held when the lines won: cheapest-road and
conductance layers into the head, sorted pooling, shared and low-rank tables, largest-row and
sine-read filters, hashed 2x2 blocks, exact 2x3 blocks, more second levels and lookup tables,
whole-board products with 8x8 matrices, and 128 filters for scale (`lab_queue.txt`).

## E156: line product units in the engine: +56 at equal nodes, +6 on the clock, not kept

E155's find, built in C, with the fast trainer for it and a fit on all the data. Everything is in
`external/build/scan1126/lines`, a copy of `src` with the changes; nothing is in `src/`.

**The units.** A 6x6 board has twelve lines, and each is read from either end by either view. A
reading is the product of six 4x4 matrices, one a square, chosen by what stands there (empty, or
one of the viewer's 288 tokens, or one of the other side's), scaled by its own size; eight units
are read off the product, clipped and rounded as a filter's are. A line's class is its distance
from the edge, and a class's eight readings are squared and pooled as a filter's eight orientations
are: 48 pools beside master's 128, into the same head. 166,176 matrix entries, held as floats.

**The engine.** A line's units depend on its six squares alone, so they are kept in a table by the
line's exact contents: the key is the class and six 10-bit names, and one 64-byte entry holds both
views and both ends, already squared and summed. A frame carries its twelve keys, each changed by
a difference when a square changes, and 96 bytes of pools; the entries of the old and new keys are
fetched before the accumulator pass, and a line met before costs one add and one subtract of a
register. A new line is computed out of line, in floats, in a fixed order with no contraction, so
every build reads the same units. Searching, a move changes 5.1 lines and 3% of them are new at
2^16 entries; a new one costs about 650 cycles, where a carry without lines costs 556.

| On 6x6 positions, against master's source built the same way | Speed |
|---|---|
| The head reading 176 pools, no lines | 0.96 |
| Lines with 4x4 matrices, master's tree (the line weights of the head zero) | 0.87 |
| Lines with 6x6 matrices, master's tree | 0.83 |
| The fitted network, alone / seven copies at once | 0.93 / 0.92 |

The first version that worked ran at 0.83 and 0.77. What paid: the table by whole lines, the keys
carried by differences, the early fetch, a clip without branches (an unpredictable one cost a
third of a new line), and keeping the new-line code out of the carry (inlined, it slowed every
node). What did not: a table of half lines (new lines come from new tokens, so their halves are as
new), the four readings in step, fetching a new token's matrices early, and matrices kept warm.
Only 6x6 has lines, so the mixed bench hides two thirds of the cost: `BENCH_SIZE=6` measures it.
`linecheck` holds the engine to the lab's arithmetic, selftest holds carried keys and pools equal
to a refresh on random line weights (invariant 14), and with master's network the bench is
master's 932009.

**The trainer.** nntrain with the line weights after the rest of the model, so a seed draws
master's first weights. Matrices start at the identity with noise and decay towards it. On the
card a reading is 16 threads, one a matrix entry, and what many readings share (probes, biases,
the empty square's matrices) is summed inside a position before one atomic add. The units are
rounded in the fit as the engine rounds them. `yapper nncheck` holds the card's gradients to a
smooth double-precision loss: every kind of line weight agrees to 1e-5, at the first weights and
after 400 steps. The kernel fits 1.2M positions a second against master's 1.96M: 5 h 01 for all
the data, where master's fit took 2 h 53.

**The fit.** E134's recipe, list and seed, so it pairs with master's network (E143):

| Epoch | Master, held out / results | Lines | Difference |
|---|---|---|---|
| 1 | 0.494759 / 0.450882 | 0.491504 / 0.446463 | -32.6e-4 / -44.2e-4 |
| 4 | 0.492984 / 0.448205 | 0.489762 / 0.444197 | -32.2e-4 / -40.1e-4 |
| 8 | 0.489730 / 0.444531 | 0.487054 / 0.441339 | -26.8e-4 / -31.9e-4 |
| 12 | 0.485058 / 0.439711 | 0.482904 / 0.436768 | -21.5e-4 / -29.4e-4 |
| 16 | 0.481695 / 0.436024 | 0.479952 / 0.433324 | -17.4e-4 / -27.0e-4 |
| averaged | 0.481057 / 0.435471 | **0.479465 / 0.433003** | **-15.9e-4 / -24.7e-4** |

The lead on the fitted positions is steady at 15e-4 throughout, but held out it starts at the
lab's size and halves from the sixth epoch on, as the step falls: master's filters make up late
part of what the lines give at once. The engine reads 1.40 hundredths from its fit, worst 8, where
master's reads 0.64 and 4. That is rounding and not a mismatch: the head's weights on the line
pools are 2.7 times its weights on the filter pools (74% of their summed squares on 27% of the
weights, `headweights.py`), so the same rounding of a pool moves the score further.

**At equal nodes.** 100,000 nodes a move, 6x6, 6s_4ply, seed 1, 1000 games against master built
the same way: **+56.1 +/- 17.3** (+429 -269 =302, pairs [31, 78, 171, 140, 80]).

**On the clock.** 8+0.08, [0, 10], seed 156, 7 at once, the same two builds. The user stopped it at
862 games: **+6.4 +/- 16.8** (+257 -241 =364, pairs [34, 89, 163, 117, 28], LLR +0.20 of 2.94), no
game lost on time. Not passed, and not kept.

Fifty Elo went between the two matches for 7% to 8% of the speed. That is E128's rate again, 4 to 7
Elo a percent, unless part of it went to depth: a move at 8+0.08 gets several times 100,000 nodes,
and a match at equal nodes that deep would tell the two apart. Open besides: the lines' own step
and decay, since the held-out lead halves over the fit; and the head's 4%.

## E157: a much bigger network, stopped for want of data

The user asked for one fit of a network sized to about a million nodes a second, wider in both
its filters and its head, to see whether size pays for speed on all the data. Sized with master's
network padded with zeros, so that the nodes are master's (`external/build/scan1126/big`, 6x6
positions, against master's 2.8M nodes a second):

| Filters | Head | Speed |
|---|---|---|
| 256 | 32 then 64 | 0.49 |
| 256 | 64 then 64 | **0.35** |
| 256 | 64 then 96 | 0.37 |
| 256 | 96 then 96 | 0.31 |

256 filters with a 64-64 head, where master has 64 and 16-32, was fitted. A block of the kernel
holds 1024 threads, so a thread takes four hidden units (E91's way, on today's kernel), and 256
filters is the most its shared memory holds. At master's shape the trainer writes master's network
byte for byte. The head's first layer is capped at 0.75 so that 512 pools fit 32 bits, starts
narrower and steps by its share (E155). It fits at a quarter of master's speed.

| Epoch | Held out / results | Less master | Less E156's lines |
|---|---|---|---|
| 1 | 0.491163 / 0.444808 | -36.0e-4 / -60.7e-4 | -3.4e-4 / -16.6e-4 |
| 2 | 0.490318 / 0.443899 | -39.3e-4 / -63.4e-4 | -7.3e-4 / -18.7e-4 |
| 3 | 0.489508 / 0.443134 | -39.1e-4 / -61.8e-4 | -6.7e-4 / -18.9e-4 |
| 4 | 0.489112 / 0.442047 | -38.7e-4 / -61.6e-4 | -6.5e-4 / -21.5e-4 |
| 5 | 0.488283 / 0.441324 | -39.6e-4 / -64.3e-4 | -6.9e-4 / -21.6e-4 |
| 6 | 0.487378 / 0.440398 | -41.0e-4 / -63.6e-4 | -9.9e-4 / -23.4e-4 |

The user stopped it in the seventh epoch of sixteen. On its fitted positions it led master by
59e-4 and held out by 40e-4, where E156's lines lead by 16e-4 fitted and 32e-4 held out at the
same epochs: the size fits its positions faster than it learns the game, and a network this size
wants more data first. No network was written and none was played. For scale, the lines' lead
costs 7% of the speed and this one 65%. The trainer and the trees stay for when there is more data.

## E158: a node that must answer a road lists only the answers, level

Where the other side has a road to complete, only a move that may stop it is searched. Master made
and scored the whole list and skipped the rest one at a time, and at a cutoff its history malus fell
on every move ahead of the cut, the skipped ones too, so a move lost history at a node where it was
never asked. Four of the 2026-11-29 code review's readers found it. E158 keeps only the answers and
the table move when the list is made, and gives the malus only to moves searched. Bench 1,025,317.

At 8+0.08 against master, [0, 5], 6s_4ply, up to 4,000 games: +1035 -1015 =1950, **+1.7 +/- 6.9**,
pairs [87, 464, 870, 500, 79], LLR -0.31, inconclusive at the cap. Not kept: whatever the skipped
moves' lost history cost, it was not costing games.

## E159: aspiration widened from the score returned, inconclusive at +6.5

When a search fails outside its window, the window was widened from the bound it failed, however
far beyond it the score came back. Two of the 2026-11-29 code review's readers found it (01, 15).
E159 widens from the score returned instead, by the same AspirationWindow (21) grown by
AspirationGrowth. On E162 (bench 837,192), against it, 8+0.08, [0, 5]: 4,000 games, +1045 -970
=1985, **+6.5 +/- 6.7**, pairs [63, 473, 862, 530, 72], LLR +1.72, inconclusive at the cap. Not
kept on this test, though it leans the right way.

## E160: the singular search at the table entry's parity, lost

The singular test compares a search without the table move, at (depth - 1) / 2, against the
table's score less a margin, and that score came from a search to entry.depth. Half the time the
two end with different sides to move, where E75 measured swings of 40 to 80 against a margin of 15
to 25 (review 23). E160 adds a ply to the excluded search when its parity differs from the entry's,
as ProbCut keeps its reduction even. On E162 (bench 849,940), against it, 8+0.08, [0, 5]:
3,794 games, +903 -961 =1930, **-5.3 +/- 7.1**, pairs [76, 500, 807, 434, 80], LLR -2.98, failed.
The extra ply makes each test dearer, and the test was not misled often enough to pay for it.

## E161: the prior sees the game's last two moves, stopped level

The prior scores a node's moves in the context of the two moves before it, and took them from the
moves searched, so at the root it saw neither and at ply 1 only one, as four of the 2026-11-29 code
review's readers found (01, 04, 06, 23). E161 has the game's last two moves reach the search in its
limits, from TEI's `position`, bench and datagen, and the prior reads them where the tree is too
short. Bench 1,005,149 on E162; only the bench positions given as moves change. On E162, against it,
8+0.08, [0, 5]: stopped by hand at 1,554 games, the user's call to save time, +370 -385 =799, **-3.4
+/- 10.9**, pairs [26, 205, 340, 170, 36], LLR -0.93. Not kept. The root's order comes mostly from
the iterations before it, so what the prior saw there could matter little.

## E162: continuation history with keys that tell moves apart, +38

E41's table for the move two plies back and the replies table E65 removed were both keyed by the
move's low byte. That byte puts a flat placed on a square together with every spread east from it,
a wall with the spreads south and a capstone with those west: E40's fault in the main history, whose
fix was worth +121.7. E162 keeps history in the context of the move one ply back and the move two
plies back, each a table by side, by that move, and by this one. A move before is keyed by square
and stone if placed, by end square and direction if spread. A move now is keyed by square and
stone, or by square, direction and carry. That makes 448 by 2240 entries of 16 bits, 4 MB for each
ply back. Ordering adds ContWeight/16 (16) of the two entries to the main history. A cutoff gives
the bonus and malus the main history gets, levelled off at ContLimit (6300), the main history's
limit. Neither knob is tuned. Bench 880,653.

At 8+0.08 against master, [0, 5], 6s_4ply: passed at 862 games, +261 -166 =435, **+38.4 +/- 14.8**,
pairs [12, 73, 179, 142, 25], LLR +2.96. The experiments queued behind it were moved onto it and
played against it. Release and tune builds bench as it does, perft passes, and selftest passes
1,057,232,816 checks on the build staged with E168 and E170.

## E164: a reduced move that leaves a road to place gets its ply back, level

Review 16: a quiet move reduced late in the list can leave its side a road to complete with one
placement, a threat the reduced search then reads a ply short. E80 tested for that at every move
and took a third longer to depth 12. Here the child knows it for free, from the road floods it
makes anyway. The parent tells the child how much it was reduced. A child whose mover now has a
road gap on an empty square takes back up to LmrThreat (1) of those plies. On E162 (bench
824,891), against it, 8+0.08, [0, 5]: 4,000 games, +977 -984 =2039, **-0.6 +/- 6.9**, pairs
[93, 471, 871, 480, 85], LLR -1.24, inconclusive at the cap. Not kept.

## E166: a root move that beat the best on the null window kept when the clock stops, lost

At the root, a later move that beats alpha on the null window at full depth is searched again on
the full window. If the stop lands during that search, the move was dropped and the old best
played (bug 7, found by readers 08 and 15). E166 plays it instead, scored alpha + 1. Bench 880,653,
as E162, since bench never stops a search. On E162, against it, 8+0.08, [0, 5]: failed at 2,400
games, +548 -603 =1249, **-8.0 +/- 8.2**, pairs [32, 304, 595, 225, 44], LLR -2.95. A null window
win is often taken back on the full window, which is why the search looks again, so the old best
was the better bet.

## E167: what ProbCut's own shallow search ends on, counted

ProbCut searches the node itself four plies shallower against a bound 100 past beta, so the
shallow search can be settled by that same node's reverse futility, a cut on the evaluation alone,
or by its table entry or a ProbCut of its own. A counting copy of master
(`external/build/night1129/pcount`) recorded at every try how the shallow search ended, and after
every cut searched the node to its full depth with ProbCut off, to see whether it really failed
high. Bench's positions at depth 16, 83M nodes:

| Depth | Tries | Cuts | Wrong | Shallow search ended on reverse futility: cuts, wrong |
|---|---|---|---|---|
| 7-9 | 185,927 | 129,261 | 712 (0.55%) | 29,759, 164 (0.55%) |
| 10-12 | 15,186 | 9,460 | 34 (0.36%) | 1,998, 4 (0.20%) |
| 13+ | 464 | 195 | 0 | none |

A cut that reverse futility settled is as often right as any other, so nothing there needs a
guard. The ones a null move settled are the weak kind, 11 wrong of 69 at depths 10-12, too few to
matter. The full search after each cut runs on a table the shallow one has filled, so the count
leans towards agreement; it still says ProbCut's cuts are wrong once in two hundred.

## E168: the prior's last step as one multiply-add, 2-3% faster

The prior's rows were read from the compiled table wherever it happened to start, so every other
32-byte row crossed a cache line, and finish() clamped, weighed and summed its lanes one by one.
E168 copies the rows to an aligned buffer when the prior is installed, and finishes with one AVX2
multiply-add. The linear lane rides in it as a sixteenth unit that is never clamped, weighted so
the final shift turns it into 256ths, which is exact while that lane has no output weight of its
own, as no table has had. spread_parts is inlined, and skipped when nothing is needed. The
portable finish stays for builds without AVX2. Bench 932,009, as master. On 20M random
accumulators the fold matched the old finish every time.

On e127's race (one core, 300,000 nodes a position, seven interleaved rounds, every build on
master's tree at every position):

| Tree | Set a, 25 positions | Set b, 116 positions |
|---|---|---|
| E168, the prior | **+2.9%** [+1.4, +3.9] | **+2.1%** [+1.8, +3.0] |
| E169, the first moves | +1.0% [-1.0, +1.8] | +0.4% [-0.8, +0.9] |
| E170, two fixes | +0.2% [-1.6, +1.5] | |

Kept. Release and tune builds bench as master, perft passes, and selftest passes with E162.

## E169: the first moves from where scoring found them, not kept

Review 13: the table move and the killers are found by four scans of the list after scoring, and
late move pruning asks only after a move has been picked. E169 has score_moves note where each one
sits and swaps it into place, and asks late move pruning before the pick and before the list is
made. Bench as master, and +1.0% then +0.4% (above), inside the noise. Not kept.

## E170: the reductions' cap and the search's clock, bench unchanged

Two bugs from the review, fixed together because neither moves a node at master's settings. The
cap on late move and answer reductions was depth - 2. At depth 1 with LmrDepth 1, as the datagen
build that played gens 17 and 18 ran, that is -1: an extension, and a re-search. It is now
max(depth - 2, 0). The search's clock read timespec_get(TIME_UTC), which jumps when the system
clock is set. It now reads a monotonic counter, QueryPerformanceCounter or CLOCK_MONOTONIC, in
thread.c. Bench 932,009 in all three builds, perft passes, and six clocked games at 2+0.02 had no
time loss.

## E171: the table move's lines sent for early, level

Review 13 put 9.5% of the profile on the table probe's first touch of its line, and asked for the
child's line to be sent for sooner. E171 adds board_key_after(), the key after a move without
making it. A node with a legal table move sends for that child's table line and eval-cache slot
before it builds its frame and runs ProbCut and the null move. The null move's child sends for its
own two lines as it is made. Bench as master. On 72M moves of a depth-16 bench the new key matched
the made move's every time.

On e127's race: set a +0.0% [-1.4, +1.9], set b +0.7% [-0.7, +2.1], inside the noise on a quiet
machine. Not kept. The review's sibling prefetch, the next move's line sent for while this one is
searched, was not built. Neither was timing with seven engines running, where memory waits are
longer.

## E172: the networks as binary files in git LFS, bench unchanged

The networks were C headers in `src/`, 26 MB of text, and every refit added another 2 to 10 MB to
the history: `.git` had reached 115 MB. They are now `nets/net3.bin` to `nets/net8.bin` and
`nets/policy.bin`, 15 MB, in git LFS, in the format docs/DATA.md gives. The build turns each into a
header under `build/nets/` with `src/netembed.c`, so the binary still carries its networks.
`nntrain` and `policyfit` write the files, and `nntrain --from` reads them. The headers were then
taken out of every commit, and the packed history came to 0.6 MB, with the networks' 15 MB beside
it in `.git/lfs`. Commits from 2026-11-03 on have new hashes, and the ones cited here were changed
to match.

The files were written from the headers by the trainers' own writer, and every array came back
from the build value for value. Bench 880,653 from `make`, `make release`, `make TUNE=on` and gcc,
as before. Bench plays 6x6, so the old and new binaries also searched two positions of every size
from 3x3 to 8x8 at 150,000 nodes, with the same output line for line. Selftest gave 1,057,232,816
checks and no failures, and perft passed. A warm `nntrain` at a rate of 1e-30 wrote back
`net6.bin` and `net8.bin` byte for byte, and its start and engine-against-fit figures matched the
old build's on the old header. `policyfit` wrote the same table as the old build for the same seed.
A clone with LFS built and benched the same. A clone without it stopped at the first network with
`git lfs pull` in the message.

## E173: move-count pruning past depth 9, counted and not played

Move-count pruning stops a node after `(13 + 3d^2) / 4` moves up to `LmpDepth`, 9, so nothing
deeper prunes by count, and the formula has little room past it: 78 moves at depth 10 and 94 at
11, more than a 6x6 list of about 86 holds. Every tune moved it deeper and flatter, `LmpDepth` 6 to 8 and slope 6 to 4 in E66,
8 to 9 and 4 to 3 in E72, all at 2+0.02 or 8+0.08, where depth 10 is only the top few plies of the
tree. The idea was to keep pruning past depth 9 at depth 9's count, and to play it at 30+0.3.

A counting copy of HEAD (`external/build/ltc1129/probe`, bench 880,653, the same tree) recorded, at
every node deeper than 9 that is not PV, the root or under a road threat, the point where depth 9's
count would have stopped it: whether a later move still cut, and the nodes the moves after that
point took. As a check on where width costs, it recorded the same after the 2nd to the 32nd move.
E108's 110 positions from Yapper's own games, counted from the outermost such node only:

| Searched to | Nodes | Past depth 9's count | Past the 32nd move | 16th | 8th | 4th | 2nd |
|---|---|---|---|---|---|---|---|
| depth 16 | 158M | 0.6% | 2.7% | 6.4% | 11.3% | 17.9% | 29.6% |
| depth 18 | 365M | 0.9% | 4.0% | 9.6% | 17.1% | 27.1% | 42.6% |

A move past depth 9's count cut at 0.00% to 0.14% of the nodes that reached it, at every depth from
10 to 17. Those moves are reduced by five to seven plies, so the 30 to 37 of them a node still
searches take 0.2% to 1.8% of its own nodes. Pruning them would save under 1% of a deep search,
which no SPRT can see, so it was not played. Width at deep nodes does cost, and more the deeper the
search, but in moves 3 to 32, where the reductions decide, not in the tail a count could cut.

## E174: a ply off every node with no table move, inconclusive at +5.8 on the long clock

Every node type but the root, from `IirDepth` (4), is searched a ply shallower when it has no table
move. On 2026-11-26 the same rule on master took 0.64 to 0.72 of the nodes to a depth, with the
saving growing with depth (0.72 at depth 11, 0.61 at 18). At 400,000 nodes it read -9.6 +/- 24.5,
and the cut and PV form -5.2 +/- 24.0: level. A saving that grows with depth is what passed at
30+0.3 in E109 and E112, so this was played there. An earlier run on master stopped at 66 games
for no recorded reason, which is no result. Bench 693,496 on HEAD; the tune build benches the same,
and selftest passed 1,057,232,816 checks.

On HEAD (bench 880,653), against it, 30+0.3, [0, 10], 6s_4ply, Hash 128 each, seven at once:
3,000 games, +667 -617 =1716, **+5.8 +/- 7.3**, pairs [39, 329, 725, 357, 50], LLR +0.57,
inconclusive at the cap, 8.5 hours. Not kept on this test. The clock adds to it: HEAD's clock fell
under 1.25% of its base in 46 games, every one a loss, and E174's in 21, every one a loss, so 25 of
E174's 50 more wins came from games where a clock ran out. Without those games it reads about +3.
Whether IIR keeps the clock from collapsing in lost positions or those games were lost anyway, the
log cannot say.

## Mistakes worth not repeating

- **At fixed nodes a match plays each opening once.** Both builds repeat themselves, so a pair
  from an opening already played is the same two games, counted again. E144's regime test ran to
  3,898 games on 1,000 openings and passed on 2,000 distinct ones that alone were inconclusive.
  match.py refuses more pairs than openings at fixed nodes or depth since 2026-11-29, and mkbook
  keeps one opening per position, transpositions and the board's turns and mirrors counted as one.
  The books it built before hold 977 positions in 6x6's 1,000 lines, 434 in 4x4's and 12 in
  3x3's 72.
- **A gain at equal nodes is not a gain until its cost has been on the clock.** The prior from
  depth 1 read +47 at 200,000 nodes a move, and three ways of having it for less were built
  before the plain thing was played at 8+0.08, where it read -15, E100. One match on the clock
  first would have said what the cost was worth. E128's input buckets won 33 and 48 at 100,000
  nodes and played level at 8+0.08.
- **A quarter of the data does not judge a bigger network.** E128's buckets fitted held-out games
  worse on a quarter and lost at equal nodes, then fitted better on all of it and won there.
- **A stopped match ends on forfeits.** Killing it scores each game in play as a loss for the engine
  found gone. Read the result from the pairs before the stop, E128.
- **One change at values that have been looked at.** E100's first match on the clock set two
  knobs at once from guesses, and the counts that would have set them took ten minutes.
- **A tail is read by place in the list, not by a margin in nats.** E104's first reading had the
  filters losing the move played twice as often as policy.c below a margin. They spread their
  logits wider; by place, which is what move-count pruning and the reductions read, they kept it
  better at every depth.
- **Find where the cycles go before costing a new shape.** E106 was put to the user on a move's
  cost going as the width of its rows, 40 to 70 cycles for a narrow prior. Switching parts off
  showed the table's misses and the move's changes were most of it, and the narrowest shapes cost
  0.8 to 0.9 of policy.c. The probes took minutes; they belonged before the estimate.
  Four hundred games on the clock, about twenty minutes, ranks a knob well enough to say
  whether an SPRT is worth its hour.
- **A chain is shown dead before it is started again.** Killed by a name that did not match
  its host, E101's chain ran twice, 14 games on the clock into one log. Match the command line
  across every process, count the matches after starting, and every line of
  `external/games/queue.txt` that is not a comment is `<kind> <cap> <path> <label>`, or
  `tools/progress.py` stops.
- **A measured mean is not what a table will learn, and a table every node reads feeds on itself.**
  E80 measured the evaluation 149 short on the positions it is asked about; E82's first build read
  a slot for the side alone, expecting it to hold that, and lost 176. The slot held 20 to 60, and
  read at every node it ran away between the two sides. Print what a table holds before playing it.
- **A count is not a match, and "not built" is not "lost".** E74 kept a running mean of the
  evaluation's error by several keys, the last move among them, found the keys took 2% to 7% more
  off the mean error than one constant did, and did not build it. Built, it gained 42, E82. The
  mean error over every node says little about the few nodes where a margin decides, and a count
  cannot say what the search does with a better guess. What a count rules out, a screen of 400
  games at fixed nodes checks in six minutes.
- **Ideas are not left out for coming from chess.** Each is thought through for what changes in
  Tak, and E82's gain was in exactly that: which key to read, and which never to.
- **A rival gauntlet is one build and more games.** Rerunning the old build beside the new one
  halves the games behind the number that matters. 1000 games of the new build from E82 on.
- **A shape judged on a game's positions is judged where the network has nothing left to give.**
  On them the evaluation is level with a deep search; on the positions the search asks it about it
  is 230 off, position by position. E42 to E61 compared shapes on games alone. Read both, E81.
- **How often a class of node holds is not what pruning it costs.** Nodes that held 99.4% of the
  time, returned at, lost 12: the few that do not hold are the moves the search is there to find.
  And time to a depth on 6 games read 20% either way for one change; 24 games agree, E80.
- **Read the log before a night is spent.** Two of E80's first six candidates were E21, E36 and
  E55 again.
- **Bench is not a tree-size measure.** Its 13 positions are mostly openings and other sizes. E62's
  leaf-search order benched 8% fewer nodes and took 17% to 22% more on real 6x6 middlegames, then
  lost 25 to 32. Time to depth on positions from games (`external/build/e62/ttd.py`) first.

- **A racetrack run can hang with both engines idle.** E52's Topaz gauntlet stopped on its last
  game for four hours, neither engine thinking, and everything queued behind it waited. Run
  racetrack under `timeout`, and watch the queue in `tools/progress.py`, which marks a run
  stalled.

- **A prior that predicts better does not order better by as much.** E52's ranked the cutting
  move first a third more often than E51's, and the search's order gained 1.5 points, because
  history already knew most of it; it paid only once history was halved at each search. Measure a
  prior inside the tree, beside history, before paying for it.
- **Two bits taken from a score change its ties.** Masked to carry a flag, they moved bench by
  7.5%; shifting the score up to make room left it alone, E52.

- **An idea that times slower may be the compiler's fault.** E32 dropped a single pass over the
  accumulator as slower. With the slice held in vector registers it is 5% faster, E43. Check
  what the compiler made of an idea before dropping the idea.

- **A build with no network still plays.** One candidate's weights went in under a file name the
  engine no longer read, so it counted flats on every size and lost 274 games of 274. Its bench was
  new, which passed for a new network. A network that changes bench must also change it from a
  build with none.
- **An SPRT can fail on no evidence.** On 3x3 the side to move first won all 408 games, every pair
  went 1-1, and the test read FAILED in three seconds. Read the pairs before the verdict: a test
  where nothing can differ says nothing about either side.
- **200 games is a sketch.** A match against Tiltak read +159 and was called the target reached.
  800 games on the same build read +116. Both intervals held the truth, and only one was narrow
  enough to report as a result.
- **One timing run proves nothing.** The same binary read 3.90 and 3.25 seconds minutes apart.
  Repeat a timing, alternating the builds, before reading anything into it.
- **A score in racetrack's PTN is not always the search's last.** It drops mate scores, so a proven
  loss can be recorded as +2.56 from depth 1. Read the depth and time beside every score.
- **Bench is not a profile of a game.** Its 13 positions put the road check at under half its real
  share, and only cycle counts on positions from real games showed what the search spends.
- **A low rate of use does not make a move safe to drop.** Moves past the 32nd cut less than 0.1%
  of the time and were two thirds of the work, and cutting them gained nothing: E21.
- **A better fit is not a stronger engine.** E16 lowered the held-out loss and lost 67 Elo.
- **A network fitted in floating point is not the one that plays.** Rounding to 16 bits put the
  engine 12.6 hundredths from its fit on average, E31. Fitting on the rounded weights took that to
  under one.
- **A model of the search is only as good as its edge cases.** E30's count of full rebuilds was
  0.001% because its root never lost its frame; the real search cleared it every iteration and
  rebuilt 45% of the time, E32. Count the real thing before trusting a cost model.
- **Copying a file over a source does not rebuild it.** `Copy-Item` keeps the file's old date, so
  `make` saw nothing to do and a second candidate was the first one under another name. Identical
  bench counts from two sets of weights gave it away. Check bench after every swap.
- **perftdiff is not background work.** It takes every core, which was forgotten once: a duel
  run beside it read 35 Mnps on a position that runs at 145, and bench read 612k nps.

- **A match against another engine needs a quiet machine.** A GPU fit on two threads lifted the
  same binary by 72 against syntaks at an eighth and 94 against Topaz, E42. Self-play shares any
  slowdown between its sides; another engine does not. Run nothing beside a gauntlet, and compare
  only gauntlets run alike.
- **A wait on a log line must wait for a line nothing else prints.** A queued gauntlet waited for
  `exit` in an output that began with an earlier job's `exit 0`, and started at once beside an
  SPRT, E42.
- **A compiler can merge two stages into one slower one.** Inlined, the second layer's pooling
  and its rows became one function that rebuilt the pools for every row: 210 ns a score where the
  parts apart take 158, E42. Time each part alone before deciding what a design costs.
- **A compiler can delete the thing being timed.** A PGO build reported 517 Mnps on the start
  position. It had inlined make and unmake together and, with nothing reading the board between
  them, thrown most of both away. `board_touched()` in perft.c now forces the position to exist
  in memory at every leaf, and the plain numbers barely moved.
- **Measuring a part in a loop over 100 boards measures L2.** Each board is over a kilobyte, so
  those timings were dominated by cache misses a real tree never has.
- **Windows will not start a relative path with forward slashes.** The first SPRT here played no
  games at all and reported success as an exit code. `tools/match.py` now resolves the path, but
  read the log of any run that finished suspiciously fast.
- **A stale binary times as a rival.** A failed build left the previous wrapper in the output
  folder and it was copied under the wrong name. Sizes matched, which is what gave it away.
- **A run alongside a match ruins the match.** An E3 that shared the machine with perftdiff
  recorded 470 time losses in 1200 games. It was discarded and rerun alone.
- **Narrow bounds take a while even for a huge gain.** With [0, 5], a 200 Elo gain still
  needs about 235 pairs, because the LLR grows linearly. A cap of 400 games read as
  INCONCLUSIVE at +201 Elo, and that was the cap, not the test.
- **A fixed score window for an opening book** rejected nearly everything, because 2 komi
  puts every opening near -200 with this evaluation. mkbook now keeps those nearest the
  median.
