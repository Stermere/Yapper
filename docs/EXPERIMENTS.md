# Experiments

Every measurement, with the conditions that produced it and what was decided. One entry an
experiment, numbered in the order they were begun. This is the compact log: each entry says what
was tried, how it was measured, what it read and what was decided. Full write-ups, every table and
figure, live outside git in `external/experiments/` under the same numbers: `E001-E187.md` is this
file word for word as it stood before it was compacted on 2026-12-04, also in git history. Where
an entry and its full write-up differ, the full write-up is the record.

## Reading an entry

```
## E109: late replies to a road a ply shallower

**Verdict:** Kept, +15.1 +/- 11.4 over 1446 games at 30+0.3 against E102. **Area:** search.

<what was tried and why; the deciding measurement and its conditions; the decision and why>
```

The verdict is one of: **Kept** (went into the engine or the tools), **Kept in part**, **Not
kept** (played to a result and not kept: failed, lost or level), **Stopped** (ended by hand or
abandoned before a result), **Inconclusive** (reached a game cap without a verdict), **Measurement**
(a count, profile, probe or diagnosis that proposed no change), **Tooling** and **Data** (a
generation of training games). The area is one or two of search, evaluation (the hand-written
one, retired in E38), network, prior, data, tuning, clock, speed, board, harness and rivals.

## Standing conditions

An entry says only where it departs from these.

- **Machine**: Ryzen 7 5800X, Windows 11, one thread a game. Up to E6 gcc 12.2 `-O3 -flto
  -march=native`; from E7 clang 15.0.7 `-O3 -march=native` as one translation unit.
- **Matches**: `tools/match.py`, 6x6 with 2 komi (half komi 4), 7 games at once, nothing else
  running. Each opening is played twice with colours reversed, and the pair is the unit the
  pentanomial SPRT reads. Book `tests/books/6s_4ply.txt` (1,000 openings) up to E186, and
  `tests/books/6s_4ply_12k.txt` (12,000) for every test begun after it.
- **Results** are written `+W -L =D, Elo +/- 95% interval, pairs [LL, LD, DD/WL, WD, WW]`, Elo for
  the first-named build. A match against another engine gives Elo with its interval in brackets.

## Reading older results

The rules for a test changed as the project learnt, and an old entry is read by the rules of its
day ([TESTING.md](TESTING.md) has today's):

- **Bounds.** Before 2026-11-30 gains were often tested on `[0, 10]`, and removals on `[-20, 5]`,
  which passes a change that loses 7 half the time. Today: `[0, 5]` for a gain, `[-5, 0]` for
  non-regression.
- **Caps.** Before 2026-11-30 SPRTs stopped at 2,000 to 4,000 games and read INCONCLUSIVE there.
  Today an SPRT plays to a bound; a capped one is unfinished, not a result.
- **Clocks.** VSTC 2+0.02 (smoke only), STC 8+0.08 (a screen), LTC 30+0.3 (decides) and VLTC
  120+1.2 (scaling). Many early results were decided at 2+0.02 or 8+0.08, or at fixed nodes, which
  measures judgement at equal effort and nothing about speed.
- **The short book.** In a test longer than about 2,000 games the 1,000 openings came round again
  and the pairs agreed with their earlier selves (+0.11 at 30+0.3), so such a test's interval is
  somewhat too narrow (E186).

Bench at the time of this rewrite, 2026-12-04: **880653**. Every kept change gives its own bench
in its entry.

## Index

| # | What was tried | Verdict | Area |
|---|---|---|---|
| E4 | time management | Kept | clock |
| E5 | move generation against the baselines | Measurement | speed, rivals |
| E6 | first games against another engine | Measurement | rivals |
| E7 | where the time went in make and unmake | Kept | speed, board |
| E8 | move generation against the baselines | Measurement | speed, rivals |
| E9 | stacks that carry their height, and a hash that is a sum | Kept | board, speed |
| E10 | lone stones generated in bulk | Kept | board, speed |
| E11 | the side to move taken out of the hash and the board | Kept in part | board, speed |
| E12 | the move generation work, all of it together | Kept | speed, rivals |
| E13 | the newer engines | Measurement | speed, rivals |
| E14 | how the placeholder lost | Measurement | rivals, evaluation |
| E15 | a fitted evaluation | Kept | evaluation, data |
| E16 | road distance | Not kept | evaluation |
| E17 | generations of data | Kept | data, evaluation |
| E18 | the evaluation base, all of it together | Kept | evaluation, rivals |
| E19 | what the search was doing | Measurement | search |
| E20 | roads by spread at the leaf | Kept | search |
| E21 | tighter late move pruning | Not kept | search |
| E22 | a longer clock, budgeting on 20 moves left instead of 30 | Inconclusive | clock |
| E23 | spread roads at interior nodes, a refit without spread wins, stand pats in the table | Not kept | search, evaluation |
| E24 | where a node's time goes | Kept | search, speed |
| E25 | the rest of the pass, and where it leaves us | Kept in part | search, clock |
| E26 | the first match against syntaks | Measurement | rivals |
| E27 | generation 6, and a refit on it | Kept | data, evaluation |
| E28 | the first network against E27 | Inconclusive | network |
| E29 | generation 7, a million games from the network | Data | data |
| E30 | what a network would cost, measured before building one | Measurement | network, speed |
| E31 | the network's machinery, with nothing trained | Kept | network |
| E32 | the first network, v0 | Kept | network |
| E33 | v1, the same network fitted with gen 7 | Kept | network, data |
| E34 | generation 8, and v2 | Kept | data, network |
| E35 | each side's stones left, as an input to the network | Not kept | network |
| E36 | a more selective search for the network | Kept in part | search |
| E37 | more varied data, and fitting on the GPU | Kept | data, network |
| E38 | a network for every size, and the hand-written evaluation retired | Kept in part | network, data |
| E39 | one network for every size, and a better fit from the same games | Kept | network |
| E40 | a handicapped syntaks, a wider network and history by the whole move | Kept | network, search |
| E41 | four search variants on E40, and Topaz | Not kept | search, rivals |
| E42 | gen 10, its refit, a second layer, and trials of the recipe, clock and search | Kept in part | network, search |
| E43 | what the network costs, and what it cannot see | Kept | network, speed |
| E44 | a view for each side | Kept | network |
| E45 | output buckets by the race to the end | Inconclusive | network |
| E46 | units multiplied in pairs | Inconclusive | network |
| E47 | shared rows in the fit, for the sizes with few games | Measurement | network |
| E48 | a head of two layers | Kept | network |
| E49 | gen 11, and E48 fine-tuned on it | Kept | data, network |
| E50 | move ordering and search from Tak's own structure | Kept in part | search |
| E51 | a move prior fitted on the games' own moves | Kept | prior, search |
| E52 | the move prior as a network, and history halved each search | Kept | prior, search |
| E53 | a review without the history, and stronger reductions | Kept in part | search |
| E54 | every tunable in one list, and a tuner | Tooling | tuning |
| E55 | quiet spreads pruned by their own count | Not kept | search |
| E56 | history by the prior's features | Not kept | search |
| E57 | roads and reach as inputs to the evaluation's head | Not kept | network |
| E58 | a local feature-map network, as a prototype | Measurement | network |
| E59 | the prior fitted on the search's own cutoffs | Not kept | prior |
| E60 | a generation from the opponents' openings | Inconclusive | data, network |
| E61 | where a node's time goes, and where the network and the prior fall short | Measurement | network, prior |
| E62 | a prior to match a depth 1 search, and ordering by one | Not kept | prior, search |
| E65 | four pieces tested for harm, and a refactor | Kept in part | search, prior |
| E66 | the first SPSA run, 38 tunables at once | Kept | tuning, rivals |
| E67 | the scale a score is read through in the loss, by size | Not kept | network |
| E68 | the search's score smoothed over the next plies | Kept | network |
| E69 | gen 13, from our own seeds and people's games | Kept | data, network |
| E70 | gen 13 with the smoothed target | Kept | network, rivals |
| E71 | gen 14, a day of E70's games | Kept | data, network |
| E72 | SPSA again, at 8+0.08 | Kept | tuning, rivals |
| E73 | the clock's seven tunables at 8+0.08 | Stopped | tuning, clock |
| E74 | evaluations asked twice, and a cache for them | Kept | speed, search |
| E75 | a shallow search of the node itself, where a null move cannot work | Stopped | search |
| E76 | the clock spends by how long the best move has held | Kept | clock |
| E77 | the head's two layers by pairs of inputs | Kept | speed, network |
| E78 | gen 14 listed four times | Inconclusive | network, data |
| E79 | 6x6 from gen 10 on | Kept | network, data |
| E80 | where the gap to syntaks is, fifteen search changes, and what the evaluation is asked | Not kept | search, network |
| E81 | shapes on the search's own positions, a perfect order, and the target's look-ahead | Not kept | network, search |
| E82 | the search learns the evaluation's error by move | Kept | search |
| E83 | the table's score in place of the evaluation | Stopped | search |
| E85 | does more data still pay | Measurement | data, network |
| E84 | SPSA on E82 | Stopped | tuning |
| E86 | gen 15's first games, and a trainer that keeps games rather than positions | Kept | network, data |
| E87 | E86's games fitted from nothing | Kept | network |
| E88 | scaling by what is left of the game | Stopped | search |
| E89 | gen 16 so far, the other sizes' gen 16, and twice the epochs | Kept in part | network, data |
| E90 | 6x6 from gens 15 and 16 alone | Inconclusive | network, data |
| E91 | 128 filters a view, on gen 16 so far | Stopped | network |
| E92 | 16 epochs, and which size the filters serve | Kept in part | network |
| E93 | a longer window for the mean of the weights | Inconclusive | network |
| E94 | the older 6x6 generations at half weight, gen 16 at double | Not kept | network, data |
| E95 | the end of the game weighted up, and then the opening | Not kept | network |
| E96 | lambda by phase | Not kept | network |
| E97 | decay on the filters | Kept | network |
| E98 | the head's first layer, 16 units to 32 | Inconclusive | network |
| E100 | the prior on gen 16, and where it starts | Not kept | prior, search |
| E101 | two changes to the search's shape | Not kept | search |
| E102 | SPSA over every tunable, the clock's with them | Kept | tuning, rivals |
| E103 | the prior's moves cheaper to score | Kept | speed, prior |
| E104 | a prior of filters on the value network's tokens | Not kept | prior |
| E105 | a ply off a table move that is not singular | Inconclusive | search |
| E106 | the filters' prior made narrow, to cost less than policy.c | Stopped | prior |
| E107 | E102's tune at a long control | Measurement | tuning, rivals |
| E108 | the rest of gen 16, and where a deep search's nodes go | Inconclusive | network, search |
| E109 | late replies to a road a ply shallower | Kept | search |
| E110 | late road replies two plies shallower | Stopped | search |
| E111 | where a node's time goes | Measurement | speed, search |
| E112 | ProbCut again, from depth 7, at a longer control | Kept | search |
| E113 | what the prior's probability says about a late move | Measurement | prior, search |
| E114 | a re-search after a narrow win a ply shorter | Not kept | search |
| E115 | how well the shallow search foretells the node, by depth and margin | Measurement | search |
| E116 | ProbCut from depth 6 | Not kept | search |
| E117 | ProbCut only at nodes expected to cut | Stopped | search |
| E119 | a network for each size, of one shape, and only the size in play loaded | Kept | network |
| E120 | 6x6's network fitted on 6x6's games alone | Not kept | network |
| E121 | E108's 6x6 network in E119's tree | Kept | network |
| E122 | E121 against gen 16's player, at the nodes datagen plays | Measurement | data |
| E123 | a search tuned for datagen's budget | Kept | tuning, data |
| E124 | quirky starts, six kinds self-play would never reach | Data | data |
| E125 | the shape of the clock, spending early and spending late | Not kept | clock |
| E126 | the newest syntaks, and the old one again | Measurement | rivals |
| E127 | the search's kernels by hand, and what knowing the board's size is worth | Kept | speed |
| E128 | input buckets, by the game's stage and by the capstone | Not kept | network |
| E129 | a deep network, its judgement in a search, and what it costs there | Not kept | network |
| E130 | what the deep network knows that the engine's does not, and the one fact a node can count | Stopped | network |
| E131 | one block of the deep network against the engine's | Measurement | network |
| E132 | what pooling over the orientations loses, and a tail of experts chosen by a gate | Not kept | network |
| E133 | trained selectors, for E130's bit and for the tail | Not kept | network |
| E134 | gen 17 fitted, the six quirky kinds judged | Kept | network, data |
| E135 | untied filters | Stopped | network |
| E136 | the network steering the search | Not kept | network, search |
| E137 | the deep network on the search's own positions | Measurement | network |
| E138 | why the engine's network cannot copy the deep one | Measurement | network |
| E139 | a second level over the board | Not kept | network, speed |
| E140 | a wider head | Stopped | network |
| E141 | more output buckets, free at a node | Not kept | network |
| E142 | master's network fitted better, with the fit steered from inside | Not kept | network |
| E143 | the head alone, the straight sum of the pools taken out | Kept | network |
| E144 | input buckets by stack regime, capstone ring and stackiness | Stopped | network |
| E145 | the other sizes on gen 18 | Kept | network, data |
| E146 | the final flat margin as a second target | Not kept | network |
| E147 | reverse futility's margin widened with the evaluation | Stopped | search |
| E148 | a head of 64 then 32 units | Not kept | network |
| E149 | the head's units squared, as the filters' are | Stopped | network |
| E150 | a second pool per filter, the sum of its plain units | Stopped | network |
| E151 | the head's activation as a table | Not kept | network |
| E152 | what limits the layer that reads the stacks | Not kept | network |
| E154 | lone stones onto an empty square or onto one's own, counted | Measurement | search |
| E155 | a lab of new network shapes | Measurement | network |
| E156 | line product units in the engine | Stopped | network |
| E157 | a much bigger network | Stopped | network |
| E158 | a node that must answer a road lists only the answers | Inconclusive | search |
| E159 | aspiration widened from the score returned | Inconclusive | search |
| E160 | the singular search at the table entry's parity | Not kept | search |
| E161 | the prior sees the game's last two moves | Stopped | prior, search |
| E162 | continuation history with keys that tell moves apart | Kept | search |
| E164 | a reduced move that leaves a road to place gets its ply back | Inconclusive | search |
| E166 | a root move that beat the best on the null window kept when the clock stops | Not kept | search, clock |
| E167 | what ProbCut's own shallow search ends on, counted | Measurement | search |
| E168 | the prior's last step as one multiply-add | Kept | speed, prior |
| E169 | the first moves from where scoring found them | Not kept | speed |
| E170 | the reductions' cap and the search's clock | Kept | search, clock |
| E171 | the table move's lines sent for early | Not kept | speed |
| E172 | the networks as binary files in git LFS | Tooling | harness, network |
| E173 | move-count pruning past depth 9, counted | Measurement | search |
| E174 | a ply off every node with no table move, on the long clock | Inconclusive | search |
| E177 | 39 exact inputs to the head, now that it carries the board | Stopped | network |
| E178 | master's 6x6 fit over 32 epochs for 16 | Not kept | network |
| E179 | groundwork for gen 19: the cost of 5,000 nodes, a tune that bought time, rare stacks | Measurement | data, tuning |
| E184 | a score for every move, and the prior fitted towards them | Not kept | prior, data |
| E185 | a prior that reads the position once, designed from nothing | Kept | prior |
| E186 | would a better book shorten an SPRT? | Kept | harness |
| E187 | the queue pruned, and its short tests begun again on the new book | Stopped | harness, search |
| E188 | move-count pruning from 9 and 18, with the new prior | Not kept | prior, search |
| E189 | a ply more reduction for moves the prior gives under 1% | Not kept | prior, search |
| E190 | a ply less reduction for moves the prior gives 10% or more | Not kept | prior, search |
| E191 | a prior for every size | Kept | prior |
| E192 | the new prior made cheaper with nothing changed | Not kept | prior, speed |
| E193 | 8x8's prior | Kept | prior |
| E194 | gen 19's pilot: five ways to make data, fitted on equal machine time | Measurement | data |
| E195 | 6x6's prior brought to policy.c's cost, nothing retrained | Kept | prior, speed |
| E196 | gen 19's main run, and the engine that plays it | Kept | data |
| E197 | a learned key for input buckets, and the capstone's cell | Measurement | network |
| E198 | the capstone's planes in the engine, and what they cost a node | Measurement | network, speed |
| E199 | fourteen search changes measured before any was played, and where a deep search's nodes go now | Measurement | search |
| E200 | ProbCut's shallow search 6 plies down from depth 10 | Not kept | search |
| E201 | the continuation row two plies back unread | Not kept | search |
| E202 | a trainer that leaves the games on disk, and gen 19's first full fit | Kept: the trainer, and the fit as 6x6's network, +17.7 at 30+0.3 | data, network |
| E203 | a second network asked only near a bar, and a unit that reads a square's row and column | Measurement; two tiers PASSED at STC on E91's pair, +22.8, nothing built | network, search |
| E204 | 128 filters fitted on all of gen 19, alone and as a second tier, and what a match costs an engine's speed | Kept: 128 filters and the fit as 6x6's network, +72.1 at 30+0.3 | network, speed |
| E205 | 192 filters on 6x6, and two ways to fit them better | Kept: 192 filters and the 16-epoch fit as 6x6's network, +13.8 at 30+0.3 | network |
| E206 | a round with no new games: where a node's time goes on the 192, and its rows in 8 bits | Kept: 6x6's rows in 8 bits and the 192 carried on inside them, +11.2 at 30+0.3 | speed, network, search |
| E207 | reverse futility without the network, after a late spread that wins its side no flat | Not kept | search, speed |
| E208 | a hunt for a large gain in the search, and where a search's depth is held | Not kept; closed with nothing large found | search, speed |
| E209 | SPSA at 30+0.3 over every tunable, played on eight cloud servers, and a fault in the tuner's step | Kept: 56 values, +39.6 at 30+0.3 and +33.6 at 120+1.2; game slots on other machines and the step's fix | tuning |

Numbers with no entry of their own: E1 to E3 are rows of the harness table below; E118 is
described inside E117; E175 (the long-control SPSA run), E176, E180, E181, E182 and E183 were
under test when this log was compacted, and E187 lists where they stand; E63, E64, E99, E153,
E163 and E165 have no write-up. E85 was written up before E84.

## Speed

Nodes per second on one thread, with the hash and road check running as in search, from before E7
(E8 has the later numbers). With make/unmake at every leaf and with a bulk count at the leaves,
the 6x6 start at depth 5 ran at 112 M/s and 3.1 G/s, the 6x6 endgame at depth 4 at 48 M/s and
1.5 G/s, and the 8x8 start at depth 5 at 118 M/s and 6.0 G/s (E5 gives 103.3 and 2915.7 for the
6x6 start, and E8 120.5 and 6,552.7 for the 8x8 start, both before E7). The endgame is the
honest number: starts are nearly all placements. The full published suite, depth 5 of that
endgame included, took 36 seconds. Search ran at about 3.6 M/s with the placeholder evaluation
(E12 gives 4.6, up from 3.7). The race against other engines is E5, then E8.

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

| # | Match | Bounds | Expected | Result | Games | Elo |
|---|---|---|---|---|---|---|
| E1 | 20k nodes vs 5k nodes | [0, 5] | PASS | **PASSED** | 462 | +207.3 +/- 35.2 |
| E2 | 5k nodes vs 20k nodes | [0, 5] | FAIL | **FAILED** | 454 | -208.7 +/- 35.5 |
| E3 | same binary, 1+0.01 | [0, 20] | not PASS | **FAILED** | 476 | -22.7 +/- 29.0 |

E1 and E2 are the same match with the roles swapped, and came back mirror images. E3's interval
includes zero, as a null's should.

## E4: time management

**Verdict:** Kept, flags on 8x8 at 2+0.02 fell from 7 in 48 games to 0 in 60. **Area:** clock.

`set_time_budget()` could stake almost the whole clock on one move and reserved nothing for
getting the move back, so a low clock flagged. It now keeps 20 ms aside and never stakes more
than half of what is left; bench unchanged. Faster clocks still flagged after the fix, 3 in 40 on
8x8 and 3 in 476 on 6x6 at 1+0.01: below 2+0.02 on 8x8 the increment is shorter than this
runner's turnaround. Moving the runner from threads to processes was not the fix: 5 flags
remained after it.

## E5: move generation against the baselines

**Verdict:** Measurement, Yapper led Topaz and Tiltak on all four 6x6 race positions, 13 to 19
times Tiltak on bulk counting. **Area:** speed, rivals.

`make speed` on 2026-11-01, best of three, each baseline through its own perft: Tiltak fc4f52f
and Topaz 2989527, built with rustc 1.90 and `-C target-cpu=native`. On the endgame at depth 4
Yapper made 48.1 Mnps with make/unmake at every leaf to Topaz's 19.3 and Tiltak's 8.5, and 1550.7
bulk to Tiltak's 90.4. Topaz has no bulk mode, and its perft runs past finished games (454M nodes
to 395M on the endgame) with no game-end check, which flatters it; Tiltak's full mode carries
per-node checking, so bulk is its fairer number. Node counts matched Tiltak exactly on all four,
two of them positions neither suite covered: one more independent check of the rules. This is
perft, not search, and says nothing about strength.

## E6: first games against another engine

**Verdict:** Measurement, the placeholder evaluation lost +1 -39 to Tiltak at 5+0.05, about -636
Elo [-1106, -289]. **Area:** rivals.

The real racetrack, 40 games. No illegal moves, crashes or time losses, so TEI held up. No
strength work was planned until move generation was settled.

## E7: where the time went in make and unmake

**Verdict:** Kept, the endgame race position went from 48 / 1500 to 118 / 5100 Mnps full / bulk,
and the start from 112 / 3100 to 347 / 10000. **Area:** speed, board.

Three probes set the direction, on a build at 48 Mnps on the endgame. Stubbing out the hash
gained 50% on spreads but a hash with half the multiplies only 10%, so the multiplies were not
the cost. One move made and unmade in a loop, perfectly predicted, cost 16 ns for a 1-hop spread
and 5 ns more a hop, and shuffling the moves added 3 ns, so it was not branch misses or stalls.
The disassembly showed 290 instructions for a 1-hop spread, most of them spills: the compiler had
run out of registers, and placements paid to save them too because they shared a function with
spreads.

The changes in order, with the endgame's full / bulk Mnps after each, all keeping bench and move
order exactly except the E9 and E10 rows: `tall`, a line table for reach, the road filter, owners
in registers and state as one block (48 / 2900); spreads out of line and state copied in two
moves (51 / 3100); stacks that carry their height and a hash as a sum, E9 (69 / 3400); no calls
in the fast spread, towers flagged once per move (82 / 3800); moves on an arena in perft, since
16 KB frames cost a Windows stack probe at every node (81 / 4300); saving once per node instead
of once per move (82 / 4100); `flatten` on `perft_node` and the flood out of line (93 / 4700);
placements a rank at a time (94 / 4600); lone stones a direction at a time (E10), loops split by
kind, no `stm` to flip and keys in the board (108 / 4800); clang as one translation unit
(111 / 5000); lone stones on a make and unmake path of their own (118 / 5100). Lone steps are 7%
to 35% of the leaves on the race positions; one-hop spreads from stacks, another quarter on all
but the start, had no shortcut then, since they are not listed together.

Tried and dropped: gcc PGO (no gain on top of `flatten`, 8% off bulk); clang PGO (no profile
runtime in this install); 10 sets of other optimiser flags (all within 3%, what a rebuild moves
anyway); `flatten` on `search` (the compile unfinished after 4 CPU minutes); testing both road
filters and branching once (5 to 15% off bulk: the branch was predicting fine); 16 or 8 byte
state copies (16 no change, 8 slower); reading the parent's state from the Undo (on the start,
+17% bulk on gcc but -12% full on clang); and, each with no change, a pool sorted by hops,
`shr mem, cl` split into three steps, and a lone step's unmake reading the mover from the board.

## E8: move generation against the baselines

**Verdict:** Measurement, after E7 Yapper led these two baselines by 6.0 to 7.5 times on full
make/unmake and 43 to 56 times on bulk counting on 6x6. **Area:** speed, rivals.

`make speed` on 2026-11-01, best of three, against E5's baseline builds, whose notes apply.
Yapper made 346.5 Mnps full and 10038.8 bulk on the start and 118.3 and 5132.4 on the endgame,
and node counts again matched Tiltak exactly. Raw generation, with no make, was 0.44 to 0.53 ns a
move on the midgame, late and endgame positions and 0.29 on a position from the fourth ply.

Other sizes from the start, against the build from before E7: 8x8 at depth 5 rose from 120.5 to
387.8 full and from 6,552.7 to 20,502.4 bulk, and 5x5 at depth 6 from 101.0 to 310.3 and from
1,962.9 to 5,831.6, with 7x7 at 372.8 and 4x4 at 212.9 full. Starts flatter any board, and these
runs predate E7's lone-step row, which does nothing on a start. Shallower, on the final build,
against Tiltak, the one baseline raced on other sizes, it was about 20 times on full (389.5 to
17.9 on 8x8 at depth 4). `make ARCH=generic`, with popcount in software and vectors in SSE2, kept
79% to 88% of native on full and 73% to 81% on bulk: still 4.8 to 6.6 times Topaz on full and 8.0
to 9.2 times syntaks on bulk, both built for this CPU. The newer engines' race is E13.

## E9: stacks that carry their height, and a hash that is a sum

**Verdict:** Kept, PASSED twice against the skeleton at [-20, +5], the check reading +20.2 +/-
29.7 over 464 games at 2+0.02. **Area:** board, speed.

Dropping `height[]` for a sentinel bit took a load and a store out of every hop, and hashing a
change as `(new - old) * key` took each square from two full mixes to one multiply. Every hash
changed, so bench and the table's behaviour moved: a behavioural change. At 1+0.01 it PASSED in
138 games at +76.8 +/- 49.8, too fast and too large to believe, so it was checked at 2+0.02 on a
new seed: PASSED, 464 games, +20.2 +/- 29.7, pairs [42, 10, 113, 13, 54]. The two agree on the
verdict and not the size, the early-stop bias TESTING.md warns about. The bounds are coarse on
purpose: pairs here are far more polarised than a chess engine's, and [-10, +2] projected to
hours, so these tests say "does not lose strength" and nothing finer.

## E10: lone stones generated in bulk

**Verdict:** Kept, PASSED against E9 at 2+0.02 under E9's bounds, +23.8 +/- 31.5 over 380 games.
**Area:** board, speed.

Lone stones used to go through the per-stack path. Generating them a direction and a rank at a
time halved raw generation on the stack-heavy positions, from about 100 ns to about 50 ns a
position. It also put lone stones' moves first in search, grouped by direction rather than in
square order, so bench moved from 50077923 to 44927798. Pairs [28, 13, 98, 7, 44].

## E11: the side to move taken out of the hash and the board

**Verdict:** Kept in part, the speed was kept with the table's keys unchanged; the first version,
which changed the keys, FAILED at -17.2 +/- 17.7 over 1374 games. **Area:** board, speed.

Taking the side to move out of the hash and out of the board altogether saves about seven
instructions a move. As first written it changed the table's keys, so it was tested under E10's
conditions: FAILED, 1374 games, -17.2 +/- 17.7, pairs [167, 31, 329, 23, 137]. There is no logic
in it to lose Elo, but that was no reason to rerun it. Instead the side key is added back where
the table reads the key, with the same value, so the keys are identical; repetition never
compares different sides, so bench went back to exactly 44927798. The speed stayed, nothing was
left to test, and the failed variant is gone.

## E12: the move generation work, all of it together

**Verdict:** Kept, the final build PASSED against the skeleton, +43.3 +/- 40.0 over 250 games,
and still lost +1 -39 to Tiltak at 5+0.05. **Area:** speed, rivals.

Against the skeleton it started from, under E10's conditions: PASSED, 250 games, pairs [18, 6,
60, 9, 32]. Through the real racetrack against Tiltak, 40 games as in E6: +1 -39, exactly E6's
score, with no illegal moves, crashes or time losses. Move generation does not make up for the
evaluation. Search then ran at about 4.6 M/s, up from 3.7: modest, because the evaluation and the
road-threat floods dominate a node, not move generation.

## E13: the newer engines

**Verdict:** Measurement, Yapper's bulk count was 9.9 to 12.6 times the fastest of syntaks,
pentakle and Tiltak on the race positions. **Area:** speed, rivals.

`Ciekce/syntaks` 905022f and `87flowers/pentakle` c30915d, built on 2026-11-01 as black boxes
with `-C target-cpu=native` (Rust 1.99.1, nightly for pentakle), source deleted unread, raced in
E8's run. On the endgame at depth 4, bulk Mnps: Yapper 5132.4, syntaks 447.1, pentakle 359.3,
Tiltak 91.3. Both are single-threaded, and the rates they report match an outside clock to within
1%. Neither has a separate full count, so whether their perft makes its leaves was judged by
timing on a position where White has far more moves than Black: making leaves slows on White's
plies, which are expensive spreads (Yapper full 119.2 at depth 3, 143.3 at 4, 90.4 at 5), while a
count speeds up, and both rivals sped up (syntaks 395.0, 313.2, 492.1), so they are read as bulk.
That is an inference, and nothing confirms it directly. syntaks keeps going past a finished game,
as Topaz does. pentakle agrees with Yapper on the race positions but gives 1,302,224 at depth 3
on that position where takref and Yapper give 1,293,989; the cause is unknown, and finding it
would mean reading its source. No match had been played against either, so nothing here ranks
them.

## E14: how the placeholder lost

**Verdict:** Measurement, of the 39 losses to Tiltak in E12, 24 were on flats and 15 by road, 12
of those on a spread the threat term and `quiesce` cannot see. **Area:** rivals, evaluation.

The losses replayed through `tools/gamestats.py` from the game records alone. Yapper played its
first capstone at a median ply of 29 to Tiltak's 9, and at ply 80 held 13.4 stones in reserve to
3.3, with 11.8 enemy stones under its tops to Tiltak's 6.0. Flat losses were by a median of 2
with komi. Yapper read above +3 at some point in 16 lost games, and its score moved a median 0.69
flats from one of its moves to the next. Tiltak's own score passed 0.7 for good by a median of
ply 17, on a scale not confirmed here, so the games were decided long before the endgame. Scores
in PTN comments read from white's side; a first version of this analysis took them as the
mover's own, a mistake worth checking for in any tool that reads them.

## E15: a fitted evaluation

**Verdict:** Kept, the fitted evaluation PASSED against the original at 2+0.02, +365.2 +/- 52.1
over 418 games, and read -123 [-197, -47] against Tiltak. **Area:** evaluation, data.

The evaluation was first split into terms and weights with no change in behaviour, bench exactly
44927798, and three deliberate bugs confirmed the new selftest gates fail. A hand-set capstone
value alone at 2+0.02 reached +21.5 +/- 25.2 over 648 games, LLR +0.58, and was stopped there,
inconclusive, since datagen cannot share the machine with a match and a fit was about to replace
the value; it makes no claim. Then the 40 terms of `eval.h` were fitted to 60,000 games of
self-play at 5000 nodes a move, 4.7M positions, held-out loss falling from 0.620 to 0.560.
Against the original evaluation: PASSED, 418 games, +371 -44 =3, pairs [1, 0, 42, 3, 163]. Bench
8932865 at 4.77M nps, a fifth of the nodes at the same depth: the search prunes far harder, since
a side to move reads about a flat better than its opponent. What that cost was not checked then
(E19 found the drop in bench sound on its measure).

Through the real racetrack against Tiltak at 5+0.05, 100 games: +32 -66 =2, -123 Elo [-197, -47],
from +1 -39 in E6 and E12, with no illegal moves or time losses. It then lost on flats, 58 of the
66, and played 6.0 walls a game to Tiltak's 1.3. Fitted at scale 620 a flat came out near 228;
refitting at 310 put it near 100 and bench barely moved, from 7881622 to 8932865, so the size of
the side-to-move term is the likelier cause of the drop in nodes. The scale stayed at 310.

## E16: road distance

**Verdict:** Not kept, FAILED against E15 at 2+0.02, -67.5 +/- 20.2 over 698 games.
**Area:** evaluation.

Fewest stones to finish a road for each side, out to three, split by who moves next. It cost 20%
of the search's speed, from 4.85 to 3.9 Mnps (E15 gives 4.77M nps for the same build), and
improved held-out loss by only 0.0006. The match: +206 -340 =152, pairs [63, 81, 154, 29, 22].
Dropped, and bench went back to exactly 8932865. Expected to be the plan's largest gain, it was
its clearest loss.

## E17: generations of data

**Verdict:** Kept, fits on rounds of self-play up to gens 1-5, whose SPRT was INCONCLUSIVE at
+32.4 +/- 14.4 at the 2000-game cap and which read -38 [-85, +9] against Tiltak. **Area:** data,
evaluation.

Each round played 60,000 games with the best engine so far, at 5000 nodes a move on 15 jobs, and
fitted again at scale 310; SPRTs at 2+0.02 on [0, 5] against the previous best, and Tiltak
through the real racetrack at 5+0.05. The road share is of the games that generation played.

| Fit on | Ended by road | Against the last best | Against Tiltak |
|---|---|---|---|
| Gen 1 (E15) | 61% | **PASSED** +365.2 +/- 52.1 | +32 -66 =2, -123 [-197, -47] |
| Gen 2 alone | 3% | not run | +21 -174 =5 |
| Gens 1-2 | | **PASSED** +171.0 +/- 33.3 | +26 -67 =7 |
| Gens 1-3 | 52% | **PASSED** +397.5 +/- 55.8 | +69 -114 =17, -79 [-128, -30] |
| Gens 1-4 | 39% | **PASSED** +89.7 +/- 23.2 | +73 -105 =22, -56 [-103, -8] |
| Gens 1-5 | 37% | INCONCLUSIVE +32.4 +/- 14.4 | +79 -101 =20, -38 [-85, +9] |

The last SPRT hit the cap at an LLR of +2.75 against a bound of +2.94. Gen 5 was kept: nothing
says it is worse, and it was the best against Tiltak. The loop stopped as converged: gens 4 and 5
ended almost identically, White scoring 49.7% and 49.5%, and the last fit moved held-out loss by
0.0004, so further gain needs new terms or the search. Gen 2 shows the danger: the gen 1 engine
won by racing stones down, barely built a road against itself, and a fit on those games alone
forgot roads; mixing in gen 1 kept its correction to walls, 6.0 a game down to 2.2. Self-play
overstates: gens 1-2 read +171 against gen 1 and level with it against Tiltak. Gen 3's top flats
and walls were level with Tiltak's and its flat losses down to a median of one flat, but it held
7.1 stones in reserve at ply 80 to Tiltak's 4.1 and 11.2 enemy stones under its tops to 6.8, and
what remained was mostly roads: 50 of its 114 losses, 48 of them on a spread.

## E18: the evaluation base, all of it together

**Verdict:** Kept, the gens 1-5 build beat the evaluation it started from +414 -0 at 10+0.1, and
read -38 [-85, +9] against Tiltak over 200 games. **Area:** evaluation, rivals.

Against the evaluation it started from, 414 games at 10+0.1 on 6x6: PASSED, +414 -0. Sizes share
weights fitted on 6x6 alone, and held up at 2+0.02: +100 -0 on 5x5 with no komi and +60 -0 on 8x8
with 2 komi, with no forfeits; the +2400 the runner prints for a perfect score is its cap and
means nothing. Against Tiltak through the real racetrack at 5+0.05: +79 -101 =20, the first
interval to include level, though Tiltak was still ahead on the point estimate. 40 of the 101
losses were by road, 37 on a spread, and the search had not yet been touched for this evaluation.
300,000 games made 26.2M positions in 105 MB. `make check` passed, and bench was 10797140 from
all three builds tried. The two `THREAT` weights were still hand-set, since no position a fit
reads has them.

## E19: what the search was doing

**Verdict:** Measurement, 18.9% of leaves stood pat with a road by spread on the board for the
side to move, and doubling the nodes, 200,000 against 100,000 a move, was worth +205.0 +/- 35.0.
**Area:** search.

An instrumented copy on 120 self-play positions from gen 5 at 300,000 nodes each, before any
change: 18.9% of leaves stood pat with a road by spread on the board for the side to move and
12.8% for the other side; reverse futility cut 60% of interior nodes; null move was tried 1.25%
of the time and cut on 16% of tries; 86% of beta cutoffs came on the first move; 0.33% of
reductions needed a search again; aspiration failed 19% of the time each way. Doubling the nodes,
200,000 against 100,000 a move over 400 games, read +205.0 +/- 35.0, and +218.6 +/- 38.8 on the
build of E20. Reverse futility looked like the fault, since the side to move reads 1.4 flats
better (E15's gen 1 fit read about one). It is not: with it and null move taken out, a node at
the margin then in use, 90 a ply, fails beta about 1% of the time at depths 1 to 5 and 2% at 6,
so the drop in bench noted in E15 is sound on this measure.

## E20: roads by spread at the leaf

**Verdict:** Kept, PASSED against E18 at 2+0.02, +78.8 +/- 22.0 over 870 games, and read
+12 [-34, +58] against Tiltak over 200. **Area:** search.

`movegen_road_spread()` says whether a spread finishes a road without generating or playing
anything but the few lines that could: a road's first new square has to touch the group at one
edge and its last the group at the other, and a spread's squares are one line. Selftest holds it
to a brute force count at every position. The match: +488 -294 =88, pairs [47, 27, 179, 49, 133],
with each pattern played out at 4.03 Mnps to E18's 4.80; reading the top stones off the stack's
bits then made 4.29 Mnps, bench unchanged at 9409521. Against Tiltak through the real racetrack
at 5+0.05: +92 -85 =23, the first result ahead of it, from -38. Road losses fell from 40 to 14
and those by spread from 37 to 12; 71 of the 85 losses were on flats, by a median of one flat,
with Tiltak's own score at its final level 40 plies from the end while Yapper's read about -0.5
and fell past -1 only in the last 16.

## E21: tighter late move pruning

**Verdict:** Not kept, a tighter limit was INCONCLUSIVE at +2.1 +/- 13.8 over 2000 games and the
same from depth 2 keeping threat moves FAILED at -42.9 +/- 17.1, at 2+0.02 against E20.
**Area:** search.

With late move pruning taken out, at a non-PV node at depth 3 the first move cut 56% of the time,
moves 2-3 2.6%, and moves past the 32nd 0.03% or less while doing two thirds of that depth's
work, so a much tighter limit looked free. `4 + 4d^2` to depth 6, in place of `12 + 8d^2` to
depth 4, bench 4587776: INCONCLUSIVE at 2000 games, half the nodes for nothing. Past the 8th
move, moves that make a threat were 3.7% of moves and 34% of cutoffs, and walls 12.6% and 0.9%,
so the same limit from depth 2, keeping any move that makes a threat, was tried, bench 5589263:
FAILED, 1358 games, with asking after every late move taking the speed down to 2.96 Mnps. Both
dropped.

## E22: a longer clock, budgeting on 20 moves left instead of 30

**Verdict:** Inconclusive, +10.8 +/- 13.7 over 2000 games at 2+0.02 against E20, LLR +0.85; not
kept. **Area:** clock.

Yapper spent 5.46 of about 7.25 seconds a game at 5+0.05, and Tiltak 6.67, with 1.65 times as
long on its first ten moves. The test budgeted on 20 moves left instead of 30. Not kept: it moved
time from the end of the game to the start as well as adding some, and E25, which went the other
way, passed.

## E23: spread roads at interior nodes, a refit without spread wins, stand pats in the table

**Verdict:** Not kept, spread roads treated as placement roads at interior nodes read -25.9 +/-
14.0 at the 2000-game cap, counted a failure; the other two gained nothing. **Area:** search,
evaluation.

Treating a road by spread like a road by placement at interior nodes, so that nothing under one
is pruned or reduced, reached -25.9 +/- 14.0 over 2000 games at the cap, LLR -2.79 against a
bound of -2.94: counted as a failure. It cost 9% of the speed and made those nodes full width,
more than it gave back. Refitting without the positions where a spread wins on the spot changed
not one weight: the search finds those wins at the root, so their score is forced and the fit
already leaves them out. Storing leaf stand pats and reverse futility exits in the table left the
node count exactly the same and took 3% longer.

## E24: where a node's time goes

**Verdict:** Kept, the changes down to the deferred road check PASSED against E20 at 2+0.02,
+87.1 +/- 23.1 over 802 games. **Area:** search, speed.

Cycle counts by part of a node, on E19's 120 positions at depth 8, real middlegames with tall
stacks, put the road check at 38% of the time where bench put it at 21%. Seconds of search to
depth 8 after each change, from E20's 5.03 (16481834 nodes): history of what answered what, 4.80;
the table move and killers tried before a list exists, with a prefetch of the child's table
bucket, 4.78; looking for a road by spread only once pruning has passed the node by, 3.68; lone
stones counted without a flood, 3.56, bench unchanged, a pure speedup. The match covered
everything down to the deferred check: +456 -259 =87, pairs [41, 25, 159, 48, 128]. Deferring the
check was the row that mattered, and it is sound: a position already failing high can only be
confirmed by finding a win. A filter on how few hops a pattern can have moved nothing and was
dropped. The 27% cut in time reads as about +99 at the rate of E19, close to the +87 measured.

## E25: the rest of the pass, and where it leaves us

**Verdict:** Kept in part, the answer filter, the clock shared over the moves left
(+41.7 +/- 15.9) and a two-pass `pick_next()` stayed; the build read +116 [+92, +140] against
Tiltak over 800 games. **Area:** search, clock.

At 2+0.02 against the last best:

| Change | Result |
|---|---|
| A node answering a road skips the placements that cannot stop it, as `quiesce` did | **PASSED** non-regression on [-20, 5], 836 games, +6.2 +/- 20.6, 6.8% fewer nodes, 2.5% less time |
| A win on flats by the last stone or square, seen at a leaf | INCONCLUSIVE, 2000 games, +1.9 +/- 13.6. Dropped |
| The clock shared out over the moves left, from the shorter reserve | **PASSED**, 1498 games, +750 -571 =177, **+41.7 +/- 15.9** |
| A shell sort of a list past its fourth pick | 7.4% more nodes, ties losing the generator's order. Dropped |
| `pick_next()` in two passes, the first of them vectorised | Bench unchanged, 6.3% faster |
| Reductions a quarter stronger, `/ 2.0` for `/ 2.5` | INCONCLUSIVE, 2000 games, **+27.0 +/- 13.9**, LLR +2.42, bench 5392249. Not kept |

The reductions test stopped at the cap with its interval above zero, and work stopped before it
could play Tiltak. It was left out so that the results below describe the code as it stood, and
was named the first thing to try next.

Against Tiltak through the real racetrack at 5+0.05, E24 with the answer filter read
+111 -75 =14, +63 [+14, +111]; the final build read +132 -46 =22, +159 [+107, +210] over 200
games, then +487 -228 =85, +116 [+92, +140] over 800. The 800 are the number: the 200 ran high.
That is about +154 on E18, against an aim of +200. Against E18's build, with no illegal moves or
forfeits: at 10+0.1 on 6x6 PASSED, 424 games, +336 -48 =40, +287.6 +/- 39.4; at 2+0.02 on 5x5
with no komi +135.0 +/- 38.7 over 200 games; at 2+0.02 on 8x8 with 2 komi +407.3 +/- 114.3 over
120.

`make check` and `make datacheck` passed, takref replaying 100 of 100 games, and `make perftdiff`
passed 101,986 positions with 0 differences; five deliberate bugs in the road check each failed
selftest. Bench 9465377 from all three builds, at about 6.3 Mnps. Of the 228 losses, 196 were on
flats and 32 by road, 28 of those on a spread. In every one of the 196 Tiltak ran out of stones
first, while Yapper held a median of 3, and in 138 of Yapper's 143 flat wins it was Yapper that
ran out first: whoever gets there chooses when the game ends. At ply 80 of the 200 games Yapper
had 6.2 stones in hand to Tiltak's 4.7 and 10.3 enemy stones under its tops to 7.3; whether that
was the evaluation or the search was not settled. One game of the 5242 played on this clock was
lost on time, in the reductions test at 2+0.02, by a side already reading -18 at move 48; the
clock runs lower late in a game by design, so the risk is real if small, and it was not looked
into further. Yapper spent 5.93 seconds a game at 5+0.05 to Tiltak's 6.52, so some of the clock
went unused.

## E26: the first match against syntaks

**Verdict:** Measurement, E25's build lost +1 -99 to syntaks at 5+0.05, -798 [-1266, -453].
**Area:** rivals.

Through the real racetrack, 100 games, with no time losses or illegal moves. syntaks takes one
thread and 64 MB by default, so the conditions matched, and it spent 5.76 seconds a game to
Yapper's 5.52. 51 games were lost by road, 50 of them on a spread, and 48 on flats. It reported
depth 14 to Yapper's 10 in the opening and 12 to 10 in the middlegame, though engines need not
count depth alike, and read itself 3 flats ahead by a median of ply 35, on its own scale. One
sampled game had the two disagreeing by about 2 flats on the same position near ply 30, so it
looked like judgement as well as depth; neither was measured apart. Beating Tiltak by 116 did not
put Yapper close to the top.

## E27: generation 6, and a refit on it

**Verdict:** Kept, the refit on gens 1 to 6 PASSED against E25 at 2+0.02, +53.0 +/- 18.1 over
1236 games, and read +146 [+110, +181] against Tiltak over 400. **Area:** data, evaluation.

Gen 6 was the first data from an engine that sees a road by spread at the leaf: 100,000 games
from E25's build, frozen as its own binary, at 5000 nodes a move on 15 jobs, 9.05M positions at
4.18 bytes each and 49.6 games/s, takref replaying 500 games with no failures. Only 24.8% ended
by road, from 37% in gen 5: two sides that see spreads build fewer roads that land. So the fit
used gens 1 to 6 together at scale 310, held-out loss going from 0.501065 to 0.500399; bench
9125938. The match: +630 -443 =163, pairs [73, 66, 242, 75, 162]. Against Tiltak at 5+0.05:
+255 -96 =49, with 9 of the 96 losses by road, so mixing in older generations kept roads in. It
became the baseline the first network was gated against.

## E28: the first network against E27

**Verdict:** Inconclusive, with the accumulator bug fixed +27.9 +/- 14.3 over 2000 games at
2+0.02 against E27, LLR +2.38. **Area:** network.

v0 from the `nnue` branch: E27's search with a 6x6 net trained on gens 1 to 6, bench 11032593.
Against E27 at 100,000 nodes a move each: PASSED, 1270 games, +693 -499 =78, +53.5 +/- 18.1,
pairs [90, 27, 294, 47, 177]. At 2+0.02: INCONCLUSIVE, 2000 games, +912 -945 =143, -5.7 +/- 14.6,
LLR -0.74. It judged better and played level because it was slower: on E19's 120 positions at
depth 8, two alternating runs agreeing within 2%, it cost 530 cycles an evaluation to E27's 314,
ran 3.55 Mnps to 4.37, and needed 18.90M nodes to 15.72M (bench had said 13% slower). At the rate
of E19, the 19% in nodes per second alone is worth about -65, about what the net's judgement
gains. Most of that was a bug, found on the branch: the root's accumulator was cleared every
iteration and never built again, so 45% of evaluations rebuilt from scratch (the fix E32 also
records). Fixed, bench unchanged, it cost 289 cycles an evaluation and ran at E27's nodes per
second. Against E27 again at 2+0.02: INCONCLUSIVE at the cap, 2000 games, +1003 -843 =154, LLR
+2.38, pairs [165, 66, 454, 74, 241]: its interval is above zero, but it did not pass.

## E29: generation 7, a million games from the network

**Verdict:** Data, gen 7, 1,000,000 games from v0 at 5000 nodes a move, 86.7M positions, 16.7%
ended by road. **Area:** data.

v0 with E32's fix as the teacher, on 15 jobs, seed 7000: 4.18 bytes a position, 362.7 MB, in
5.75 hours. At 48.3 games/s against gen 6's 49.6, a network teacher costs next to nothing at
this depth. takref replayed 5000 games with no failures. Road endings fell from gen 6's 24.8% to
16.7% (white 10.0%, black 6.7%), as from gen 5 to gen 6; 75.7% ended on flats and 7.6% were
drawn, White scored 49.0%, and the median game ran 88 plies. Gen 7 is 77% of the positions in
gens 1 to 7 (E18 and E27 give 26.2M for gens 1-5 and 9.05M for gen 6), so a fit on all of them
sees fewer roads land than v0's did.

## E30: what a network would cost, measured before building one

**Verdict:** Measurement, one token per stack would touch 5.27 accumulator rows an evaluation,
and a network costing 300 ns would start about 110 Elo down, so the first got 256 units on one
accumulator (77 ns). **Area:** network, speed.

An instrumented copy of E25's search on 120 gen 5 positions at 100,000 nodes each, beside a
match, so times are good to about 30%: `evaluate()` ran on 75% of nodes at 98 ns a call, 23% of
the search's time. A table hit skips the evaluation, so only 57% of evaluations had an evaluated
parent, and the rest reached 2 to 8 plies back. Rows an accumulator would touch an evaluation,
carried from the nearest evaluated ancestor: 4.68 for the top stone by square, 5.27 for one token
per stack of its top 3 or top 6 stones, 8.86 for each of the top 6 stones by depth (renumbered
whenever a stone lands), 8.87 for 12 lines of 6 squares, 14.81 for 25 2x2 patches and 16.45 for
20 two-rank bands. Patterns over lines change so often across a carry that they are better read
afresh. Over the 26.2M positions on disk, 76% of occupied squares are lone stones, 92.4% are 3
high or less and 98.6% 6 or less, and 538 of the 20,736 rows of square and token serve 90% of
reads. A canonical rotation by the fullest quadrant would change on 18.9% of plies, so the
symmetries are in the weights instead. In plain loops, 5 rows an evaluation, update and squared
activation cost 35 ns at 128 units, 77 at 256, 140 at 256 on two accumulators, 309 at 512 on two
and 570 at 1024 on two. At about 205 Elo a doubling of nodes (E19), a network costing 300 ns
would start about 110 Elo down on speed alone, so the first one has 256 units and one
accumulator. (E32 later found 45% of evaluations building from scratch, where E30 had counted
0.001%: this model never cleared its root.)

## E31: the network's machinery, with nothing trained

**Verdict:** Kept, with no network bench stayed exactly 9465377, so the search was unchanged.
**Area:** network.

`src/nn.c`, the search's frames, `yapper nntrain` and `make release` went in. With no network
header (`netN.h` at the time) bench was 9465377 as before, selftest passed 585,968,615 checks, a
planted bug failed each network check, and the release build benched 9465377 too. A smoke fit,
not a candidate, on 2.8M positions reached 0.5083 held out against results to the hand-written
evaluation's 0.5034, fitted on these same games. Fitted on floating point weights, the engine read
12.6 hundredths from its fit on average and 67 at worst; fitted on the rounded weights, 0.49 and
1, with bench 9956630 from clang, gcc and a generic build alike. A clang-only pragma halved
clang's output loop to gcc's 16 multiply-adds. Speed could not be measured beside datagen: bench
swung from 2.2 to 3.6 Mnps.

## E32: the first network, v0

**Verdict:** Kept, +27.9 +/- 14.3 over 2000 games at 2+0.02 against hce6 once the root's frame
was fixed, INCONCLUSIVE at the cap with its interval above zero. **Area:** network.

v0 was fitted on gens 1-6, since gen 6 alone ended only 24.8% of its games by road: 25.9M
positions, 0.4950 held out against results to hce6's 0.5004, though hce6 was fitted on these
games. Against hce6 (E28) it PASSED at 100,000 nodes a move, +53.5 +/- 18.1 over 1270 games, but
read -5.7 +/- 14.6 at 2+0.02, INCONCLUSIVE at the cap, costing 530 cycles an evaluation to hce6's
314 on 120 gen 5 middlegames. Most of that was a bug: each iteration cleared the root's frame,
which a table hit never rebuilt, so 45% of evaluations built from scratch, where E30 had counted
0.001%. Building it once a search took an evaluation from 470 cycles to 289 (the comparison with
hce6 had read 530) and the search from 3.73 to 4.37 Mnps, bench 11032593 unchanged; applying a
carry's rows in one pass was slower, 346 cycles at best against 289, and was dropped. With the
fix, at 2+0.02: +1003 -843 =154, LLR +2.38 against a bound of +2.94. Kept, the interval being
above zero as gen 5's was in E17 when it was kept; v0 became the teacher for gen 7.

## E33: v1, the same network fitted with gen 7

**Verdict:** Kept, PASSED +355.5 +/- 48.5 over 424 games at 2+0.02 against v0, from more data
alone. **Area:** network, data.

v1 is v0's network and settings refitted on gens 1 to 7, 91.1M positions; bench 10745633. Against
v0 it PASSED at 100,000 nodes a move, +338.0 +/- 47.4, and at 2+0.02, +364 -37 =23, 424 games
each. Tiltak at 5+0.05, which shares nothing with the self-play, moved about as much:
+428 [+384, +471] over 800 games, to hce6's +146 in E27; syntaks won 99 of 100, as in E26. More
data from a better teacher was the only change, the largest gain in the log at the time. Gen 7's
fewer roads did not cost roads: v1 lost 1 game to Tiltak by road, 48 of its 49 losses were on
flats, and in 34 of the 49 it had been above +1 late, counted once `tools/gamestats.py` skipped
scores below depth 3, since racetrack drops mate scores. On E19's 120 positions the tree to depth
8 was 15% smaller than v0's at the same cost an evaluation: v0's larger tree in E28 belonged to
its judgement, not to having a network.

## E34: generation 8, and v2

**Verdict:** Kept, v2 fitted on gens 1 to 8 PASSED +137.0 +/- 28.4 over 576 games at 2+0.02
against v1. **Area:** data, network.

Gen 8 is 1,000,007 games from v1 at 5000 nodes a move on 15 jobs, 88.7M positions. v2 is v1's
network fitted on gens 1 to 8, 157.7M positions; bench 11191478. Against v1 it PASSED at 100,000
nodes a move, +103.2 +/- 24.9 over 662 games, and at 2+0.02, +355 -139 =82. Against syntaks at
5+0.05 it went +9 -381 =10, -576 [-665, -481] over 400 games, the first syntaks match long enough
to read, where E26's and E33's 100 games said only that the gap was wider than about 450; the
day's aim of -300 was missed. Of its 381 losses, 110 were by road, 106 of them by spread, and 271
on flats by a median of 2 flats with komi; v2 was above +1 late in 61 of them. On one position at
2 seconds on one thread, syntaks reached depth 18 at 1.65M nodes searching 824k a second, where v1
reached 13 at 3.6M searching 3.0M a second: the gap is in how selective the search is, not in
speed.

## E35: each side's stones left, as an input to the network

**Verdict:** Not kept, FAILED -32.6 +/- 15.0 over 1766 games at 2+0.02 against v2.
**Area:** network.

v1 lost 48 of its 49 games against Tiltak on flats (E33). At its last score above +1 searched to
depth 3 or more it was usually behind on the board, in 21 of 33, with 5 to 11 of its stones buried
to Tiltak's 1 to 3, counted as flats to come when the other side could end the game first. Tiltak
usually had fewer stones left, and all 47 games that ended with empty squares ended with Tiltak
placing its last stone; v1's hidden layer never saw the reserves. v3 gives the hidden layer each
side's stones left, 0 to 14 exactly and 15 or more as one, as shogi networks see pieces in hand.
Fitted beside v2 on the same data, it reached 0.4654 held out against results to v2's 0.4658.
Against v2 it FAILED at 2+0.02 and read -25.4 +/- 13.9 at 100,000 nodes, INCONCLUSIVE at the cap;
against syntaks at 5+0.05 it read -557 [-648, -464] over 400 games to v2's -576. It judged its
lost games better, above +1 late in 31 of 383 losses to syntaks against v2's 61 of 381, and played
worse. Not kept: v2 stayed the network.

## E36: a more selective search for the network

**Verdict:** Kept in part, four of six search changes (ns1, ns2, ns5, ns6); together they PASSED
+82.5 +/- 31.3 over 386 games at 2+0.02 against v2's search. **Area:** search.

On 40 positions from the v2-syntaks games at 1 second each, Yapper finished depth 12.85 on 2.82M
nodes and syntaks 19.5 on 1.22M; an instrumented copy of v2's search found move-count pruning
stopping at depth 4, so a deeper all-node searched about 75 of its moves. Each change was tested
against the last one kept at 2+0.02, the first on [0, 5] with the then usual cap of 2000 games,
the rest on [0, 10] with a cap of 3000:

| | Change | Result |
|---|---|---|
| ns1 | Reductions `/ 2.0` for `/ 2.5`, E25's last item | INCONCLUSIVE at the cap, 2000 games, +23.8 +/- 13.0; kept, with E25's +27.0 +/- 13.9 for the same change |
| ns2 | One more ply of reduction at a node expected to cut | INCONCLUSIVE at the cap, 3000 games, +11.6 +/- 10.6; kept |
| ns3 | No reduction for a late move that leaves a road to answer | **FAILED**, 838 games, -26.6 +/- 20.2 |
| ns4 | Improving (the evaluation above its own two plies up): reverse futility a ply looser, reductions a ply stronger without it | **FAILED**, 2144 games, -6.6 +/- 12.2 |
| ns5 | Move-count pruning to depth 6, after `12 + 6d^2` moves improving and `6 + 3d^2` not, for `12 + 8d^2` to depth 4 | **PASSED**, 2592 games, +15.0 +/- 11.4 |
| ns6 | Singular extensions from depth 6 at a margin of `2d`, cutting a node whose others still reach beta | **PASSED**, 2140 games, +16.7 +/- 12.4 |

ns1 and ns2 stopped at the cap with their intervals above zero, so the whole build was tested
against v2's search, which settled them too: +198 -108 =80, PASSED on [0, 10]; bench 5871664.
Against syntaks at 5+0.05 it read -665 [-784, -541] over 400 games to v2's -576 [-665, -481],
which at this gap cannot tell the builds apart, though it lost to a road by spread in 34% of its
losses against 29%: about 1.6 standard errors, a lead and not a finding, and one self-play cannot
see. A handicap for syntaks, such as less time, would put the score where a few hundred games can
measure it. ns3 and ns4 say the same as E21 and E23: in Tak, a search that spares the moves that
threaten a road loses more to the cost than it gains in what it sees. ns4 halved bench and lost:
a smaller tree is not a stronger one, and how the cut is made matters more than how much is cut.
The improving flag did pay once it only decided how many moves to search.

## E37: more varied data, and fitting on the GPU

**Verdict:** Kept, `nntrain` on the GPU at about 18M positions a second to the CPU's 1.05M on 15
threads, and datagen with longer openings and deviations. **Area:** data, network.

**Measured first.** Of 300,000 gen 8 games, 0.07% of positions after ply 10 repeat an earlier
game's line, so more random openings could not remove repeats, only add structures the network's
own play never builds. On E19's 120 middlegames, four times the soft budget cost 4.8 times the
nodes and took a fifth off a score's error; this cannot say which buys more strength per hour, so
Gen-1Big ran both. On 2.35M gen 8 positions, the scale that best turned the search's score into
the result was 240, not the 310 `nntrain` then used; not changed, since the search's margins
share those units and it needs its own fit and SPRT.

**Datagen.** Openings went from 4 to 9 random plies to 4 to 16, and the 2000-node search that
judged an opening went: the game's first search does it. On one ply in ten a random move was
searched too and played if within 40 hundredths of the search's choice, stored with no score so
that a scored ply's move is still the search's own; the format and magic were unchanged. On 6x6
at 5000 nodes it ran 48.9 games a second to gen 8's 48.7, one deviation in 100 to 111 searched
plies, 8% more search; at 1 in 16 it was one in 158.

**GPU fitting**, on an RTX 3070: 5.8M positions a second with every gradient added in 64-bit fixed
point, about 18M with a filter's gradients in 32-bit, which cannot overflow and did not move the
fit; against the CPU on the same 5.65M positions it held out 0.516669 to 0.516719, two GPU fits
gave the same bytes, and bench stayed 5871664. v2's own fit took 4 minutes 4 seconds against about
40 on the CPU, and its held-out loss moved by up to 0.003 between epochs even at the end, so which
network a fit ends on is partly luck.

**Gen-1Big** started at 23:25 on 2026-11-02 from E36's search with v2 frozen: gen 1 of 3x3, 4x4
and 5x5 (200,000 games each) and of 7x7 and 8x8 (150,000 each) at 5000 nodes, then 6x6 gen 9 as
600,000 games at 5000 nodes on 10 jobs beside 64,000 at 20,000 on 5, equal time for five jobs of
each.

## E38: a network for every size, and the hand-written evaluation retired

**Verdict:** Kept in part, networks went in for every size but 6x6 (+50.7 to +233.2 at 2+0.02
against the hand-written evaluation on 4x4, 5x5, 7x7 and 8x8) and that evaluation was deleted; no
6x6 refit was shown better than v2. **Area:** network, data.

Gen-1Big ran from 23:25 to 08:58 as planned in E37; every size but 6x6 was played by the
hand-written evaluation. The other sizes' first networks took v2's shape and settings, with 3
epochs on 7x7 and 8x8, where held-out loss rose after one or two: 150,000 games are too few for 49
or 64 squares of filters. Every fit beat the hand-written evaluation held out against results,
and against it at 2+0.02, E36's search for both, all PASSED: 4x4 +161.3 +/- 22.0 over 422 games,
5x5 +233.2 +/- 34.6 over 420, 7x7 +198.4 +/- 35.1 over 498 and 8x8 +50.7 +/- 17.6 over 1456. On
3x3 every pair went 1-1 at 2+0.02, and at 200 nodes a move the network FAILED, -29.9 +/- 11.5 over
408 games, its fit having left out every position with a forced score, where a 200-node search
lives. With 200,000 more games at 500 nodes in its refit, every one of 408 games at 200 and at 50
nodes went to the side that moved first, so no budget tried tells two evaluations apart on 3x3;
the refit went in. New 4x4, 7x7 and 8x8 books were judged by these networks; the 4x4 median, 139,
says white is well ahead after four plies with 2 komi.

**6x6, and whether 5k is too few.** Three fits on gens 1-8 and part of gen 9: A with 300,000 games
at 5k, B with 64,000 at 20k (five jobs' worth each), C with all 664,000. At 2+0.02, A FAILED
against B, -58.2 +/- 19.5 over 994 games, and against v2, INCONCLUSIVE at the cap, C read
-15.1 +/- 13.9 and B +18.8 +/- 13.8; B read +6.3 +/- 13.4 at 100,000 nodes, also INCONCLUSIVE. At
equal time the 20k games taught far more and the 5k games looked harmful, though gen 8's 5k games
gave v2 its +137, so the harm would be in E36's search or E37's longer openings and deviations,
which the 20k games share; this cannot say which. 6x6 datagen was to run at 20k from then. B was
not shown better, so v2 stayed; how far apart two fits of the same games play had not been
measured then, so a gap of 15 between fits said little.

**The hand-written evaluation was deleted**, with `weights.h`, `tune.c` and `yapper tune`; the two
threat values, hand-set at -60 and -220, stayed in `eval.c` as constants, and from then a size with
no network counted flats. With nothing playing it, the deletion was pure: bench 3204012 with it
and without. The new networks had moved bench from 5871664.

## E39: one network for every size, and a better fit from the same games

**Verdict:** Kept, F0, one network for every size: +16.9 +/- 13.8 over 2000 games at 100,000
nodes against v2 on 6x6 (INCONCLUSIVE at the cap), and U3, standing in for it, +63.6 to +202.8
against E38's networks on 5x5, 7x7 and 8x8. **Area:** network.

Matches are at 100,000 nodes a move with E36's search unless said, and losses are held out against
results. **Trainer:** a game was now held out by its place in its own file, each group of games was
scored on its own, and `--seed` varies the first weights and the order. **Averaging the weights**
over the last tenth of the steps became the written network: on B1, gens 1-8 and gen 9's 20k
games, it scored 0.4640 to the last step's 0.4651 and read +15.6 +/- 13.7 against the last-step
weights, INCONCLUSIVE at the cap; kept, its interval being above zero and the fit better on the
same games. **Seeds:** B2, B1 with seed 1, held out within 0.0004 of it and read +18.3 +/- 14.2
over a fixed 2000 games, and the final recipe's seeds later spread wider, F1 FAILED against F0 at
-37.0 +/- 16.0 over 1538 games and F2 read -13.7 +/- 13.8, INCONCLUSIVE at the cap: two fits of
the same games play as far apart as most changes here move them, so one fit against another says
little unless something else agrees, and choosing among seeds is itself worth something.

**Which 6x6 games.** D1, on gens 7-8 and gen 9's 20k, scored better than B1 on every newer
generation and read +15.6 +/- 14.0 against it, INCONCLUSIVE, so gens 1-6, the hand-written
evaluation's 400,000 games, can go. Gen 7 cannot: E1, on gen 8 and gen 9's 20k, scored best on
the newest games and FAILED against D1, -80.0 +/- 22.8 over 800 games: a fit on the last
generations forgets the positions their play does not reach, which no loss on those games can
show. D1 against v2 read +7.6 +/- 13.6, INCONCLUSIVE. **lambda**, on D1's games against 0.5: 0.3
scored best against results and FAILED, -33.2 +/- 15.2 over 1712 games, so the loss cannot choose
lambda; 0.7 read +16.3 +/- 13.6, INCONCLUSIVE. Half the learning rate scored within the seeds.

**One network for every size**: the `nnue` branch's shared 8x8 grid of filters, each board on it
with its edges on the grid's edges, each size with its own bias, output and skip. 8x8's held-out
loss rose after the first epoch, so `--share` put a part of a size's positions, drawn afresh, into
each epoch: a fifth of 8x8's, a third of 7x7's. U3 is one network on D1's 6x6 games and every
other size's at lambda 0.5; a first shared fit, U1, on E1's 6x6 games with no shares, had played
8x8 at -6.8 +/- 19.9 over 1126 games, so the shares and the 6x6 games together made U3's +130. The
sizes with the fewest games for their squares gained most from the one with the most. U3 against
E38's networks, and U3 refitted with lambda 0.7 against U3:

| Size | U3 against E38's | lambda 0.7 against U3 |
|---|---|---|
| 8x8 | **PASSED**, 586 games, +130.3 +/- 28.0 | **PASSED**, 1010 games, +77.3 +/- 21.9 |
| 7x7 | **PASSED**, 514 games, +202.8 +/- 36.1 | **PASSED**, 1046 games, +70.4 +/- 21.0 |
| 5x5 | **PASSED**, 862 games, +63.6 +/- 19.3 | INCONCLUSIVE at the cap, +12.5 +/- 12.5 |
| 6x6 | INCONCLUSIVE at the cap, +13.2 +/- 14.0 against v2 and -6.4 +/- 13.6 against D1 | INCONCLUSIVE at the cap, +9.0 +/- 13.7; lambda 0.9 **FAILED**, 1744 games, -32.8 +/- 15.1 |
| 4x4 | INCONCLUSIVE at the cap, -7.5 +/- 9.0 | **FAILED**, 1282 games, -14.4 +/- 10.4 |

**The network.** The larger the board, the more lambda 0.7 gained, and 4x4 lost, so `--lambda`
was set per size: 0.7, and 0.5 on 3x3 and 4x4. F0, seed 0 of that recipe, became the network, in
`src/net.h`, then the only one. On 6x6 against v2 it read +16.9 +/- 13.8 at 100,000 nodes and
+23.7 +/- 13.9 at 2+0.02, both INCONCLUSIVE at the cap: a small gain, as gens 7-9 hold little that
v2 did not already have and what the recipe added is about the size of the seeds' own spread. On
4x4 it PASSED at 100,000 nodes, +14.3 +/- 8.8 over 1990 games, where U3 had not, and read
+7.3 +/- 8.2 at 2+0.02, INCONCLUSIVE. F0 itself was not matched on 5x5, 7x7 and 8x8, where U3
stands for it, and 3x3 scores better on its held-out games; the large gains are on the sizes whose
games were still all the hand-written evaluation's. Bench 3378307. At 5+0.05 through racetrack,
100 games each, F0 read +530 [+354, +714] against Tiltak and -676 [-965, -426] against syntaks,
neither long enough to set beside the earlier matches.

## E40: a handicapped syntaks, a wider network and history by the whole move

**Verdict:** Kept, 128 filters with whole-move history, +156.7 +/- 30.3 over 504 games against
E39 at 2+0.02. **Area:** network, search.

The aim was to come within 100 of syntaks at full strength, from E39's -676, so the measure became
syntaks on 1/k of Yapper's 5+0.05, through racetrack with the book shuffled and nothing else
running: E39 read -240 [-325, -153] at k=4 and +477 [+329, +625] at 32, and k=8, -54 [-82, -26]
over 600 games, became the stick. At 1/4 syntaks reached Yapper's median depth, 10, and still won
by 240: the gap is in what a node is worth more than in how deep the search goes.

At 100,000 nodes against E39, history keyed by the whole 16-bit move rather than by square and kind
PASSED, 588 games, +121.7 +/- 26.5, and 64 filters for 32 PASSED, 810 games, +79.4 +/- 21.8;
history in the reductions, less by history / 8192, was stopped at 778 games against whole-move
history, +8.0 +/- 21.3. Against syntaks at k=8, each with whole-move history, 64 filters read +15
[-12, +42] and 128 read +60 [+32, +87] (E42 says the +60 was not taken on a known quiet machine;
run again alone, E40 read +39 [+11, +67]), so 128 was taken despite 0.8 of 64's speed. With
whole-move history against E39 at 2+0.02 it PASSED, 504 games, **+156.7 +/- 30.3**. Kept, bench
3296722.

## E41: four search variants on E40, and Topaz

**Verdict:** Not kept, three variants INCONCLUSIVE at the 2000-game cap and one FAILED at -105.5
+/- 24.7, each against E40 at 2+0.02; Topaz taken as a second stick. **Area:** search, rivals.

| Variant | Result |
|---|---|
| Reverse futility asks first whether the other side has a road by spread | **INCONCLUSIVE** at the cap, **-19.0 +/- 12.8** |
| The leaf search asks the same before trusting a stand pat above alpha, and plays out every reply if so | **FAILED**, 560 games, **-105.5 +/- 24.7** |
| A follow-up history, by this side's move before, beside the one by the other side's | **INCONCLUSIVE** at the cap, **-10.8 +/- 13.1** |
| Internal iterative reduction: a ply less at a PV or cut node from depth 4 with no table move | **INCONCLUSIVE** at the cap, **-5.9 +/- 13.0** |

None was kept; the four are a diff behind switches in `external/build/search-variants-e41.diff`.
Looking for the other side's spread where the search trusts a quiet position cost more than it
found: a leaf that has to answer one must try every move, and the reverse futility test costs a
spread search at each node it would cut.

**Topaz, as a second stick**: commit dcb8cd2 on its `back` branch, of 2026-10-30, built as a black
box with the source deleted unread. E40 at full strength, 5+0.05, 200 games each, read -99 [-146,
-52] against Topaz (E42 says this was not taken on a known quiet machine; run again alone, E40 read
-92 [-140, -43]) and -442 [-532, -348] against syntaks, up from E39's -676 [-965, -426]. Topaz
scores near enough to half to measure a change without a handicap.

## E42: gen 10, its refit, a second layer, and trials of the recipe, clock and search

**Verdict:** Kept in part, F1 (the refit with gen 10) and move-count pruning at half, the build
+36.8 +/- 14.8 over 1556 games against E40 at 2+0.02; the second layer and the other trials not
kept. **Area:** network, search.

**Gen 10 and F1.** 120,000 games of 6x6 at 20,000 nodes from E40, 11.0M positions. F1, E40's fit
with gen 10 added, scored better on every 6x6 group held out, and against E40 at 2+0.02 was
INCONCLUSIVE at the cap, 2000 games, +11.8 +/- 13.5 (+5.9 +/- 13.5 at seed 1); it was kept on its
self-play and its fit, as E38 kept D1.

**A match against another engine depends on the machine being quiet.** The same F1 binary read 72
higher against syntaks at 1/8 and 94 higher against Topaz while a GPU fit held two of the sixteen
threads: a busy machine seems to cost the other engine more, most of all syntaks at an eighth with
its 10 ms `MoveOverhead`. E40's +60 [+32, +87] and -99 [-146, -52] were not taken on a known quiet
machine either; alone, E40 read +39 [+11, +67] and -92 [-140, -43], and F1 +27 [+0, +55] and -132
[-181, -82], inside the noise but leaning the other way from self-play's +11.8. At full strength F1
read -427 [-488, -362] against syntaks over 400 games.

**A second layer**, sixteen clipped units on each filter's eight units pooled into one, fitted
better on every 6x6 group by 0.0012 to 0.0016 but FAILED against F1 at 2+0.02, 1436 games, -37.4
+/- 16.1, and read +14.5 +/- 25.1 at 100,000 nodes: the fit was worth about 15 at equal nodes, and
the speed, 0.72 of F1's at best, cost more. Two orientations of a filter squared by one
multiply-add timed slower, and eight units ran at 0.82 of F1; neither layer was kept
(`external/build/l2`). Across E40 to E42 a fit's gain played at about 10 Elo at equal nodes for
each 0.001 of held-out loss.

**The recipe, the clock and the search**, each INCONCLUSIVE at the 2000-game cap, the clock and
the search at 2+0.02:

| Change | Against | Result |
|---|---|---|
| lambda 0.85 on 6x6, for 0.7 | F1 | **-8.5 +/- 13.5** |
| Three times the budget at the start, falling to none extra by half the stones down | F1 | **-22.4 +/- 12.9** |
| Half the budget at the start, the same way | F1 | **-9.0 +/- 12.2** |
| No new iteration past 60% of the budget, for 50% | F1 | **-6.9 +/- 12.4** |
| Move-count pruning at half: after `3 + 1.5d^2` moves, `6 + 3d^2` when improving | F1 | **+19.7 +/- 12.9**, kept |
| Reductions `/ 1.75`, for `/ 2.0` | F1 | **-1.2 +/- 12.9** |
| Pruning at a quarter, `2 + d^2` and `4 + 2d^2` | the half | **+2.4 +/- 12.9** |
| The half to depth 8, for 6 | the half | **+1.2 +/- 12.7** |

25 epochs, for 15, held out 0.50497 against F1's 0.50484 and was not played; 256 filters read +6
[-20, +34] against syntaks at 1/8 and -166 [-215, -115] against Topaz, at about 0.65 of F1's speed.
syntaks spends 0.36 s a move over the first 15 plies to Yapper's 0.12, but the same did not help
Yapper, nor the opposite, and the budget was left as it was. As F1 and the half both stopped at
the cap, the build was played against E40: **PASSED**, 1556 games, +692 -528 =336, **+36.8 +/-
14.8**; on a quiet machine the half, +26 [+0, +54] against syntaks at 1/8 and -86 [-133, -38]
against Topaz, sat within the noise of E40. Kept, bench 1388639. syntaks reports 2 to 3 plies more
throughout; given one second after the book, each of its plies cost 1.5 times the last to Yapper's
1.8 to 2.4.

## E43: what the network costs, and what it cannot see

**Verdict:** Kept, the one-pass accumulator update `nn_derive()`, 6% faster on clang native and
+19% on gcc POPCNT, bench unchanged at 1388639; the rest measured E42's network. **Area:**
network, speed.

Measurements of E42's network from an instrumented copy, in `external/build/e43`. On 120 positions
searched to 200,000 nodes, updating the accumulator took 33.7% of the search and scoring it 9.4%,
and a table an eighth the size ran no faster, so the update was not waiting on memory. Applying all
of a carry's rows in one pass, an orientation at a time in vector registers, became `nn_derive()`:
clang native went from 1339 to 1260 cycles a node, gcc POPCNT +19% in bench nps and clang generic
+8%. A pure speedup, bench 1388639, so no match was played.

On gen 10's held-out games 77.7% of units are below zero, and the largest accumulator in gen 10 is
2280, where 16 bits hold 32767. The skip's part of the score correlates with the search's at 0.80
and the hidden layer's at 0.42: the lead, reserves and komi carry most of the score, and the hidden
layer is a positional correction, worth about 0.1 of loss over the skip alone. The network trails a
20,000-node search by 0.015 at the start and 0.084 at the end, where the games are lost. Every lone
stone and 85.5% of stacks read a row seen more than a million times, so 6x6's token table is not
short of data. A black top subtracts what a white top adds, so a unit weighs only the difference
between the sides, never a total, and a wall across a road counts equal and opposite for either
side, though only one of them blocks.

## E44: a view for each side

**Verdict:** Kept, +87.7 +/- 31.9 over 368 games against E43's build at 2+0.02, [0, 10].
**Area:** network.

E43 found that one view, which a black top subtracted from, could only weigh the difference
between the sides. Each side now has a view of its own, with weights for a stack of its own and for
one of the other side's, and the output weighs the side to move's view apart from the other, at 64
filters a view. On F1's fit, games and seed, 6x6 gen 10 held out against results went from 0.4337
to 0.4292, **-0.0045**, worth about 45 by E42's rule; against E43's build it PASSED, 368 games,
**+87.7 +/- 31.9**, twice that. Against syntaks at 1/8 it read +83 [+55, +110] to E42's +26, and
against Topaz at 5+0.05 +17 [-27, +61], score 0.525, to E42's -86, the first time Yapper had
scored above half against Topaz at full strength. The search runs 1.5% slower. Kept, bench
1347007.

## E45: output buckets by the race to the end

**Verdict:** Inconclusive, +2.4 +/- 12.7 at the 2000-game cap against E44 at 2+0.02, [0, 10]; not
kept. **Area:** network.

E43 found the network furthest behind the search at the end. The output buckets, the smaller of
the stones left and the empty squares, cannot say who places last; these 16 counted the placements
left if both sides only place, `min(empty, 2 * mine - 1, 2 * theirs)`, odd when the side to move
places last. 6x6 gen 10 held out went from 0.4292 to 0.4280, and against E44: **INCONCLUSIVE** at
the cap, 2000 games, +759 -745 =496, **+2.4 +/- 12.7**. Not kept: what a flat is worth at the end
is not what the buckets were missing, or the search already sees who places last.

## E46: units multiplied in pairs

**Verdict:** Inconclusive, -4.0 +/- 12.8 at the 2000-game cap against E44 at 2+0.02, [0, 10]; not
kept. **Area:** network.

The output had weighed each unit squared; here it weighs filter f times filter f + 32, of one view
and orientation, so the symmetries still hold, with half as many products. On E44's fit it was
worse on every 6x6 group and better on 7x7 and 8x8. The score took 188 cycles to E44's 208 and the
search 1257 cycles a node to 1279 (E44 gives its own as 196 and 1252). Against E44:
**INCONCLUSIVE** at the cap, 2000 games, +769 -792 =439, **-4.0 +/- 12.8**. Not kept: what the
speed bought, the fit gave back.

## E47: shared rows in the fit, for the sizes with few games

**Verdict:** Measurement, 8x8 held out 0.5869 to 0.5847 on E44's fit with 6x6 unmoved; not played.
**Area:** network.

Two blocks only the fit has: a row for each token, as its own side's or the other's, that every
cell shares, and a row for each cell and top type. A filter weight plays as its own plus those two,
rounded, so the engine is given the sum and nothing in it changes. 6x6 did not move, where E43
found the rows well fed, and 8x8, with the fewest games for its squares, gained 0.0022. Not played:
no 6x6 match could see it, and it was left for the next fit, on new games of 7x7 and 8x8. The
trainer is in `external/build/p5`.

## E48: a head of two layers

**Verdict:** Kept, +54.0 +/- 24.7 over 512 games against E44 at 2+0.02, [0, 10], at about 0.8 of
E44's speed. **Area:** network.

The user asked for a standard chess idea: small layers between the main one and the output. Each
filter's eight squared units are pooled into one in each view, 16 clipped units read the 128 pools
and the lead, reserves and komi, 32 read those, and the output adds the 32 to the straight sum of
the pools it had before, with a head for every size and bucket. 6x6 gen 10 held out went from
0.4292 to 0.4254, and at 100,000 nodes a move against E44 it PASSED, 338 games, +86.0 +/- 31.3,
where E42's one-layer head had played +14.5. As first written the search ran at 0.69 of the speed;
cutting each square to 16 bits before pooling and each layer a row a call brought it to about 0.8.

| Match | Result |
|---|---|
| Against E44, 2+0.02, [0, 10] | **PASSED**, 512 games, +243 -164 =105, **+54.0 +/- 24.7** |
| syntaks at 1/8 of 5+0.05, 600 games | **+104 [+76, +131]**, score 0.646, against E44's +83 |
| Topaz at 5+0.05, 200 games | **+48 [+3, +93]**, score 0.570, against E44's +17 |
| syntaks at 5+0.05, 400 games | **-410 [-467, -349]**, score 0.083, against -427 for E42's F1 |

Against syntaks at full strength nothing measurable moved, where at an eighth of its clock E42 to
E48 gained 78 and Topaz 134: at full time syntaks searches two to three plies deeper, E42, and that
is where the rest of the gap is. Kept, bench 1495587.

## E49: gen 11, and E48 fine-tuned on it

**Verdict:** Kept, the warm fine-tune on gen 11, +23.4 +/- 15.4 over 1324 games against E48 at
2+0.02, [0, 10]; the same games fitted from nothing FAILED against it, -28.7 +/- 20.5.
**Area:** data, network.

**Gen 11.** Rounds over 5x5 to 8x8 at 20,000 nodes a move from E48; four were planned, and the user
stopped it after two to try the games: 202,000 games, 21.5M positions, takref replaying 1010 of
them without a failure.

**The fine-tune.** In trials on a quarter of the positions with the first round, gen 11, a
twentieth of the positions, hardly moved the network listed once, even at the full rate; listed
four times it moved every group, the old ones included, and the rate made no difference. The fit:
`nntrain --warm` from E48, E48's games and both rounds listed four times, at 0.0005 for 2 epochs,
in 4 minutes. Gen 11 held out went from 0.4230 to 0.4160 on 6x6, 0.4724 to 0.4630 on 7x7, 0.5138
to 0.5041 on 8x8 and 0.4043 to 0.3876 on 5x5.

| Match | Result |
|---|---|
| Against E48, 2+0.02, [0, 10] | **PASSED**, 1324 games, +518 -429 =377, **+23.4 +/- 15.4** |
| The same games fitted from nothing, against E49, 2+0.02, [0, 10] | **FAILED**, 680 games, +222 -278 =180, **-28.7 +/- 20.5** |
| syntaks at 1/8 of 5+0.05, 600 games | **+150 [+120, +179]**, score 0.704, against E48's +104 |
| syntaks at 1/4 of 5+0.05, 600 games | **-17 [-44, +9]**, score 0.475 |
| Topaz at 5+0.05, 200 games | **+103 [+55, +150]**, score 0.645, against E48's +48 |
| syntaks at 5+0.05, 400 games | **-391 [-446, -334]**, score 0.095, against E48's -410 |

The fit from nothing, the usual 15 epochs at 0.002 in 21 minutes, held out level on 6x6 yet lost
the match by no more than two seeds of one fit can play apart, E39: this says the fine-tune is no
worse, not that it is better, in a fifth of the time. Against the other engines the 23 of self-play
read as about 50, and at 0.704 an eighth no longer measured much, so syntaks at a quarter,
1.25+0.0125, became the stick for the next changes. 7x7, 8x8 and 5x5 moved more than 6x6 and had
not been played. Kept, bench 1209000.

## E50: move ordering and search from Tak's own structure

**Verdict:** Kept in part, the answer filter and the near, block and swing priors: together +29.3
+/- 17.6 over 940 games at 2+0.02; the other priors were inconclusive at the cap and three search
ideas failed. **Area:** search.

Eleven ideas built on what only Tak has, each a switch on E49's search (bench 1209000) tested alone
against every switch off at 2+0.02. The answer filter is exact: with the other side able to place a
road on squares T, a spread helps only if, for every square of T, it lands on the square or on a
stone of a group the square would join, and with two squares in T no placement can. It moved the
nodes to depth 11 by -20% and **PASSED** a non-regression test at [-20, 5], +18.6 +/- 28.6 over
356 games. Six order priors were each INCONCLUSIVE at the cap, 2000 games: block type (a wall or
capstone first where the other side can reach) +0.5 +/- 12.0, near (+8192 for a flat or capstone
that leaves a road to finish) +4.9 +/- 12.3, swing (256 a top for a spread, ours less theirs) +5.6
+/- 12.5, block (+4096 on the other side's mask) +4.5 +/- 12.4, walls (-4096 for a wall beside
nothing of theirs) -4.5 +/- 12.5, and end (flats first when ahead, spreads when behind) +1.0 +/-
12.3. Near, block and swing together **PASSED**, +19.6 +/- 13.8 over 1632 games: sorting threat
moves earlier was untried and measures about +5, and the three say enough more than history
already learns.

Three lost against a rebuild of the switches off, all **FAILED**: **tinue**, a prover that plays a
forced road at once and sets aside the preferred move if it hands one over, -9.4 +/- 13.6 over 1550
games, finding no forced road the search had missed on 150 positions and costing 48% of the time
asked at each depth; **silhouettes**, skipping at depth 2 or less off the PV a spread that leaves
the same tops as one already failed low, -30.0 +/- 21.1 over 650, since what a spread buries
matters and a skip did not count towards move-count pruning; and a **leaf** that, when the other
side has a road by spread, plays only walls and capstones on its lines and spreads that touch them
or its road stones (E41's leaf narrowed), -48.2 +/- 25.8 over 522, the third such leaf to lose.
Two were only measured: a road-by-spread bit in the table entry moved the time by -2.3% and +0.3%
in two runs, and asking the prover of every root move, estimated at about 6 ms a move, was not
built.

Staged together, bench 1621886, the filter and the three priors **PASSED** against the switches
off on [0, 10], +29.3 +/- 17.6 over 940 games. Gauntlets, -33 [-60, -6] against syntaks at 1/4 of
5+0.05 and +79 [+34, +123] against Topaz at 5+0.05, read 7 and 5 ahead of E49 run beside it, inside
either interval, while E49 had moved 23 and 29 since its own run: a gauntlet compares only with one
run under the same conditions. Variants in `external/build/tak/search-variants-e50.diff`.

## E51: a move prior fitted on the games' own moves

**Verdict:** Kept, the fitted prior in the ordering from depth 2 at 1024 a nat: +42.5 +/- 22.0 over
608 games against E50 from depth 1, then +20.1 +/- 14.0 over 1612 for depth 2 over depth 1, at
2+0.02. **Area:** prior, search.

An instrumented E50 found that where move-count pruning stopped, a move it left still cut in 11.0%
of 113,679 sampled nodes, 8507 of those 12,478 moves spreads. `policy.c` scores a move by 262
weights, one a feature of the placement or spread, read the same under the board's symmetries and a
colour swap; `yapper policyfit` fitted them by Adagrad as a softmax aimed at the searched move, on
9.0M positions of 6x6 gens 10 and 11. On 1.12M held out it ranked that move first 14.4% to E50's
hand-set 8.7%, loss 3.2507 against uniform 4.5324, and moved 0.003 after the first epoch.

In the order, the prior times a weight replaced E50's hand-set terms and searched 5% to 17% more
nodes to depth 11, yet won, since it changes which moves the pruning and reductions keep. At
2+0.02, [0, 10]: 1024 a nat from depth 1 **PASSED** against E50, +42.5 +/- 22.0 over 608 games;
against 1024, 2048 was stopped at 834 games as neutral, -2.5 +/- 19.1, and 512 **FAILED**, -38.4
+/- 23.4 over 582; from depth 2, with E50's terms at depth 1 where four interior nodes in five are,
it **PASSED** against depth 1, +20.1 +/- 14.0 over 1612. In the pruning, searching the moves within
half a nat of the best prior where move-count pruning stops (+3.6 +/- 12.4) and skipping at depth 2
a move six nats below it (+2.1 +/- 12.4) were INCONCLUSIVE at the cap, 2000 games, and not kept.
Staged from depth 2 at 1024 a nat, bench 1614296; its gauntlets read 16 and 62 ahead of E50 run
beside it. Fitted on 6x6 alone, it played every size, untried on the others at the time. Variants
in `external/build/pol/search-variants-e51.diff`.

## E52: the move prior as a network, and history halved each search

**Verdict:** Kept, h4: the network prior at 1536 a nat with history halved at each search, +28.1
+/- 17.3 over 1002 games at 2+0.02 against E51. **Area:** prior, search.

E51's prior was weakest on spreads, the searched move 42.7% of the time and ranked first 11.0%. A
fitter by Adam on all threads (18 seconds a fit, 281k held out) priced groups added to E51's linear
features, loss 3.249: the road distance through the square 3.111, the last move's place 3.180, the
line of road stones 3.224, a spread's landing 3.231, ten square classes 3.246, all five 3.017. A
hidden layer of 16 clipped units took them to 2.836, the position's own features to 2.829, and our
own last move with the last move's kind to 2.804; 8, 32 and 64 units read 2.851, 2.814 and 2.804,
and squared activation and 8 epochs fitted no better. As staged, `policy.c` is 1314 features, each
a row of 15 clipped units and a linear lane, fitted on 6x6 gens 10-11: held-out loss 2.7987 (the
engine 2.7990), top 1 21.9%, mean rank 7.36, better than E51 on 5x5, 7x7 and 8x8 too; a fit on
every size, better on 7x7 and 8x8, had not played then. Bitboard road distance, one 8-lane GCC
vector for both sides' edges and a node's moves scored at once left every logit the same; the prior
cost 2.7 us a position to E51's 2.0, bench nps 2.13M to 1.98M. Alone it ranked the cutting move
first 32.0% to E51's 22.1% and history 35.6%, but the search's order with each did 53.5% and 52.0%:
history already holds much of what the better prior knows.

| At 2+0.02, [0, 10], against E51 unless said | Result |
|---|---|
| c1: the network prior, a move at a time | **FAILED**, 916 games, -19.7 +/- 17.8 |
| c2a: the same, a node's moves at once | INCONCLUSIVE at the cap, 2000 games, +0.3 +/- 12.2 |
| c2b: c2a at 640 a nat | **FAILED**, 448 games, -51.6 +/- 26.4 |
| d1: c2a, a ply more reduction 4 nats below the best prior, a ply less within 1 | **FAILED**, 1468 games, -13.3 +/- 15.4 |
| d2: d1's more reduction only | **FAILED**, 902 games, -20.8 +/- 18.1 |
| d3: c2a from depth 3, E51's prior at depth 2 | **FAILED**, 1638 games, -10.0 +/- 13.9 |
| h1: c2a with history and replies halved at the start of each search, against c2a | **PASSED**, 1218 games, +26.0 +/- 16.4 |
| c3: the staged features and fit, at 1024 a nat | INCONCLUSIVE at the cap, 2000 games, -0.7 +/- 12.3 |
| h0: E51 with history halved | **FAILED**, 1798 games, -9.3 +/- 13.6 |
| h3: c3 with history halved | INCONCLUSIVE at the cap, 2000 games, +10.9 +/- 12.5 |
| h4: h3 at 1536 a nat | **PASSED**, 1002 games, +28.1 +/- 17.3 |

History had carried at full weight between searches. Halving it lets the prior order a new
position until the search has evidence of its own, which paid with this prior and cost 9 with
E51's; bench clears history before every position, so it cannot see the change. The heavier
weight followed probes with history warm, where 1536 to 2048 ordered best. Committed: h4,
bench 1250165, binary `external/baselines/e52.exe`; its gauntlets are in E53. Work in
`external/build/pa`.

## E53: a review without the history, and stronger reductions

**Verdict:** Kept in part, r8 alone of nine suggestions, reductions `/ 1.6` for `/ 2.0`: +21.7 +/-
10.8 over 2694 games in two runs at 2+0.02 against E52. **Area:** search.

A subagent read `src/` and the rules but not this log, STATUS.md or ARCHITECTURE.md, so earlier
conclusions could not steer it. Nine of its suggestions were built, each one change on E52, r1 and
r2 Tak's own. The one defect it found was real: history penalised the moves a road answer skipped
as if they had failed (r4).

| At 2+0.02, [0, 10], against E52 | Result |
|---|---|
| r1: ending the game on the count scores the win at once in search and quiescence | INCONCLUSIVE at the cap, 2000 games, +2.8 +/- 12.3 |
| r2: r1, and no reverse futility, null move or move-count pruning on the last stones, against r1 | **FAILED**, 422 games, -50.6 +/- 26.0 |
| r3: no null move | INCONCLUSIVE at the cap, 2000 games, +5.2 +/- 12.5 |
| r4: history spares the moves a road answer skipped | INCONCLUSIVE at the cap, 2000 games, +0.7 +/- 12.3 |
| r5: the stand pat 50 lower when the other side can finish a road by a spread | **FAILED**, 1078 games, -19.7 +/- 17.7 |
| r6: a quarter more of the clock a move | INCONCLUSIVE at the cap, 2000 games, +16.3 +/- 12.3; again, INCONCLUSIVE at the cap, 4000 games, +4.5 +/- 8.7 |
| r7: the killers moved two plies toward the root at each search | **FAILED**, 1596 games, -10.9 +/- 14.3 |
| r8: reductions `/ 1.6`, for `/ 2.0` | INCONCLUSIVE at the cap, 2000 games, +14.4 +/- 12.4; again, **PASSED**, 694 games, +42.8 +/- 22.0 |
| r9: spreads that win two tops or more searched at the first leaf ply with no road to answer | INCONCLUSIVE at the cap, 2000 games, -1.7 +/- 12.4 |

r6 and r8 ended with their intervals above zero and ran again from nothing with `--seed 2` and a
cap of 4000. A pass on a second run is a second chance to pass, so r8's size is the two runs
together, 2694 games, +21.7 +/- 10.8 (E42 had found `/ 1.75` neutral, -1.2 +/- 12.9, before E52's
prior); r6's two make 6000 games at +8.5 +/- 7.1, which [0, 10] cannot pass at the cap. Staged: r8,
bench 1060614, binary `external/baselines/e53.exe`. Its gauntlets, +23 [-3, +49] against syntaks at
a quarter and +134 [+85, +182] against Topaz, read 13 and 21 behind E52 run beside it, inside
either interval: against other engines the gain was not seen then. E52's own that afternoon, -27
[-53, +0] and +143 [+94, +190], were 4 and 11 ahead of E51.

## E54: every tunable in one list, and a tuner

**Verdict:** Tooling, 45 tunables in `src/tune.h` and SPSA in `tools/tune.py`; bench 1060614 from
`make`, `make release` and `make TUNE=on`, no change to play. **Area:** tuning.

The 45 numbers the search plays by, from margins, reductions and history to the prior's weight,
the evaluation's price for a road threat and the clock, each became a line `X(name, default, min,
max)` in `src/tune.h`: enum constants in a normal build, TEI spin options under `make TUNE=on`, in
units that give the old integer arithmetic exactly. `tools/tune.py` is SPSA on fishtest's schedule
over match.py's referee, one pair an iteration. `LmrDivisor` 200 in a tune build gave E52's
1250165, the tune build ran 1.846 M nps to `make`'s 1.902 M, and 400 pairs at 10,000 nodes, killed
at 21 and resumed, wrote one history row each. Nothing was tuned here (E66 ran the tuner for the
first time). Found on the way: a bench in a process that had already searched read 974794, because
`policy_context()` read the network's bias before `rows_now()` installed it, so every bench since
E52 counted a first prior without bias. The fix moves bench, so it was left for a change of its own
(E65 made it).

## E55: quiet spreads pruned by their own count

**Verdict:** Not kept, with the gate +0.7 +/- 12.4 over 2000 games at 2+0.02, inconclusive at the
cap; without the gate, with futility and with a ply more reduction it failed. **Area:** search.

The first of the night of 2026-11-06's ideas from Tak's own structure, E55 to E60. E21 found the
moves past the 32nd two thirds of the work, and E51 that the rare late moves which do cut are three
in five spreads that win tops. So a *quiet spread*, one that wins no tops and lands on no square
where a placement would leave either side a road to finish, was skipped after `(8 + 2 d^2) / 4`
moves at depth 10 and below, still counting towards the limits; a *gate* allowed it only where
neither side was within two placements of a road. With the gate, only 15,145 quiet spreads were
skipped in 1.07M bench nodes: at depth 1 and 2 the move-count limit already stops before them.
Against E54 (master then, bench 1060614), [0, 10]: the gate off (b) **FAILED**, -13.3 +/- 16.9
over 1048 games; with the gate (a) INCONCLUSIVE at the cap, +0.7 +/- 12.4 over 2000; a with
futility to depth 4 at 150 a ply (d) **FAILED**, -7.4 +/- 12.6 over 1880; a with quiet spreads
reduced a ply more (c) **FAILED**, -26.0 +/- 20.0 over 762. The spreads the search still reaches
are the ones it needs, as in E21 and E36. A first run of a, +8.9 +/- 14.0, is void: 368 of its
games were lost on time because E59's cutoff logger and E58's prototype shared the machine.

## E56: history by the prior's features

**Verdict:** Not kept, FAILED at -65.1 +/- 29.5 over 378 games at 2+0.02, and at -24.4 +/- 19.4
over 842 with one malus shared over the tried moves. **Area:** search.

Whole-move history had been the largest search gain, +121.7 in E40, and halving it gave +26 more
(E52's h1), but its 16-bit key makes a spread earn its reputation on every square separately. Here
each of the prior's 1314 features had a history entry by side, the bonus to the cutting move's
features and the malus to the tried moves', summed into the order and halved each search; bench
1012552, about 10% slower. Against E54, [0, 10], it **FAILED**, -65.1 +/- 29.5 over 378 games, far
more than the speed costs: a feature twenty tried moves share sinks twenty times for the once it
rises, so the order drifted towards spreads with rare features. `e56b`, one malus shared over the
tried moves as `-bonus * 2 / (i + 1)` each (bench 1015544), **FAILED** too, -24.4 +/- 19.4 over 842.
Dropped: history by the whole move, with the prior for what it has not seen, divides the work
better.

## E57: roads and reach as inputs to the evaluation's head

**Verdict:** Not kept, level in loss from nothing on all games at 15 epochs (0.459313 against the
control's 0.459165) for a bench 15% slower; the match was not played. **Area:** network.

The network, a sum of per-square templates squared and pooled, cannot compute connectivity, so four
exact quantities went to the head beside the lead, reserves and komi: each side's fewest placements
to a road, from the policy's flood, and how many empty squares finish one at that distance, the skip
rows widening from 3 to 7. Selftest held the symmetries on random weights with 0 failures; the flood
at every evaluated node made the bench 15% slower. Fitted from nothing on 6x6 gens 10-11 (14.7M
positions, 5 epochs), the inputs were worth about 0.0025 against results (0.416874 against
0.419360), by E42's rule about 25 at equal nodes against about 20 to 25 lost to the flood; warm
fine-tunes from zero rows, at 0.0005 and 0.002, never learned to use them. Two networks fitted from
nothing on all games with E48's 15-epoch recipe read level, every difference inside a seed's
spread: given 254M positions the filters learn what the inputs say, and the 14.7M-position fit had
found a shortcut. The match was not played, since it could only measure the flood's cost; the idea
stands only in a form that costs nothing, such as a bucket the search already knows the key of.
Work in `external/build/e57`.

## E58: a local feature-map network, as a prototype

**Verdict:** Measurement, a tied 8-filter feature map held out 0.0061 better against the target
and 0.0073 against results than the engine's network, on 14.7M positions. **Area:** network.

Each square gets a hidden vector from a kernel over the 5x5 window around it, read from its
neighbours' tokens, empty squares and the board's edge, pooled per channel in each side's view for
the engine's head. CPU prototypes (`external/build/e58/proto.c`, `proto_tied.c`) were fitted for 5
epochs on the same 14.7M positions as the control, the engine's network fitted from nothing by
`nntrain`. Untied (947,424 parameters), locality alone was worth 0.0030 against the target and
0.0038 against results. Tied under the eight symmetries, as an engine version must be (F base
filters seen through the eight orientations, pooled to F pools a view), F 16 held out 0.490807 /
0.416761 against the target / results and F 8, with 123,000 parameters against the control's
2.4M, 0.488298 / 0.412087, to the control's 0.494441 / 0.419360 with its weights averaged, which
the prototypes lacked: on 14.7M positions, learning against memorising, and by E42's rule about 70
at equal nodes. In play F 8 was estimated at 1600 adds an update against the engine's 1024 then,
with a prior read off the accumulator for a few hundred cycles. Whether the gain held on all 254M
positions was not measured; the untied run suggested more width was not what the data wanted.
(E61, on every 6x6 game: "E58's 0.0073 was the small set's", the 8-filter map trails by 0.0011
against results and 16 filters tie the engine's network; E61 lists the 8-filter 5x5 map at 160k
parameters and measured an 8-filter map's update at about three times the engine's and a whole
list's prior at 4,970 cycles.)

## E59: the prior fitted on the search's own cutoffs

**Verdict:** Not kept, FAILED at -7.9 +/- 13.0 over 1836 games against E54 at 2+0.02. **Area:**
prior.

The prior is fitted on the moves the search chose at the root but read in the tree, where its job
is to find the refutation. `yapper cutlog` (`external/build/e59`) recorded 1,334,407 cutoffs by a
move from a list the prior orders, from 20,000-node searches of the 6x6 gen 10 and 11 games, each
as a game in docs/DATA.md's format with the cutting move scored, for `policyfit` to fit. The prior
fitted on them named the cutting move first 37.4% of the time held out, where E52's prior named
the root's choice first 21.9%; a cutoff is an easier target, since the order that found it is in
the data. In place of E52's prior, bench 1195823, against E54, 2+0.02, [0, 10]: FAILED, 1836
games, +623 -665 =548, -7.9 +/- 13.0, pairs [114, 192, 331, 184, 97]. What it learned is largely
the old order itself, the first move that happened to reach beta. Fitting on both targets at once,
or on cutoffs recorded with the order scrambled, was not tried.

## E60: a generation from the opponents' openings

**Verdict:** Inconclusive, the refit with gen 12 read +12.0 +/- 12.5 at the 2000-game cap against
E54 at 2+0.02. **Area:** data, network.

Self-play from random plies only adds the structures the engine's own play reaches, as E37 noted.
`tools/mkopenings.py` then took the 19,663 games against syntaks and Topaz in `external/games` and
wrote the first 10 to 30 plies of each as a book of 111,258 openings, which `yapper datagen` played
in place of the random plies. Gen 12: 50,000 games of 6x6 at 20,000 nodes from E54's search and
E49's network, 4.8M positions; 22.8% were drawn to gen 11's 13%, since a position syntaks or Topaz
reached by ply 10 to 30 is a level one. E49's warm recipe with gen 11 and gen 12 each listed four
times moved 6x6's gen 11 held out, against the same refit without gen 12, from 0.415905 to
0.413993 against results and gen 10 from 0.419801 to 0.418240, the other sizes not at all. Bench
1301784. Against E54, 2+0.02, [0, 10]: INCONCLUSIVE at the cap, 2000 games, +750 -681 =569, +12.0
+/- 12.5, pairs [104, 201, 348, 216, 131]. The entry read it as the same shape as E42's +11.8 and
E49's +23.4 and called the source worth drawing on in the next generation, mixed with self-play
from random plies (E67 records the user's direction of 2026-11-08 that the data hold no other
engine's play).

## E61: where a node's time goes, and where the network and the prior fall short

**Verdict:** Measurement, every network shape tried landed within 0.0013 of the others on every
6x6 game, and the prior was the weakest part measured. **Area:** network, prior.

After E55 to E60 the user's view was that search changes kept failing because the evaluation and
the prior were not yet good enough to trust, so the architecture was where to look. Measured on
E54's build, bench 1060614, in an instrumented copy in `external/build/diag`.

**Time and order.** Searching 300 held-out 6x6 positions to 200,000 nodes, the value network took
19.4% of the search to update and 19.9% to score, the prior's network 16.6% and its context 0.8%.
78.4% of cuts came on the first move; a cut from the list at depth 2 to 4 was ranked first by the
prior alone 33% to 35% of the time, by history plus prior 47% to 49%. Each iteration took 1.9 to
2.3 times the one before up to depth 9, where E42 put syntaks at 1.5.

**The network against the search**, on 225,948 held-out 6x6 positions: 0.4163 against results to
the stored 20,000-node search's 0.3918, the gap growing with tall stacks, walls and the bucket
(0.0100 at the start to 0.0767 at the end), with what a stack can do to its neighbours and along
its lines, which a sum of per-square templates cannot see. Searching 1200 of them to depth 10 took
0.4365 static to 0.3973.

**The network's shape.** E57's control on all 254M positions held out 0.4609 against results after
one epoch and 0.4592 after fifteen, and road inputs, 256 filters and buckets all landed within a
seed of it. A GPU trainer (`external/build/arch/gproto.c`), matching `nntrain` at 0.448714 against
0.448732, fitted the shapes for three epochs on the same 150.7M positions of gens 7 to 11:

| Held out, every 6x6 game | Parameters | Against the target | Against results |
|---|---|---|---|
| The engine's network, `nntrain` | 2.4M | 0.499287 | 0.448732 |
| Feature map, 8 filters, the 3x3 box with the whole rank and file | 160k | 0.499195 | 0.449837 |
| Feature map, 8 filters, the 5x5 box | 160k | 0.499303 | 0.449758 |
| Feature map, 16 filters, the 3x3 box with the whole rank and file | 278k | 0.498524 | 0.448705 |

E58's 0.0073 was the small set's. The 16-filter map tied the engine's network, still underfitting,
and the 8-filter map's pools beside the engine's own added nothing (0.449050). In the engine's
integer form (`diag fmcost`) the 8-filter map's update cost 2945 to 3184 cycles against 906 to
936, and a whole list's prior read off its frame 4,970 against policy.c's 14,800 to 15,100; for a
gain of nothing at 8 filters it does not pay as an evaluation.

**The prior.** On 4000 held-out 6x6 positions `policy.c` named the 20,000-node search's move 21.8%
of the time, the value network's best child by its static score 25.4% (27.5% with a child that
leaves a road to finish scored as lost), a search to depth 1, 2, 3 and 4 34.0%, 40.1%, 42.9% and
47.0%, and the value network linearised at the node 12.9%. Twice the games, one in 4 of gens 10
and 11, held out 21.87% to one in 8's 21.75%: the prior was at the ceiling of its features. A prior
read off the 8-filter map's trunk (`external/build/arch/proto3.c`) named 23.4% top 1 to policy.c's
21.1%, and a policy weight of 1.0 for 0.3 gained nothing and cost the value 0.008 of held-out loss.
The entry left a better order as the lever, for an SPRT to say.

## E62: a prior to match a depth 1 search, and ordering by one

**Verdict:** Not kept, three orderings by a depth 1 search FAILED at -24.7 to -32.2 against E54 at
2+0.02, and a GPU-fitted prior reached 28.33% top 1 without matching a depth 1 search.
**Area:** prior, search.

The user's plan after E61: a prior naming the 20,000-node search's move 30% to 35% of the time
would match a depth 1 search more cheaply, which on quiet positions named it 32.4% to policy.c's
20.9%; failing that, order by a depth 1 search. The label is noisy: a fresh 20,000-node search
named the stored move 56.9% of the time. A GPU-fitted prior (`external/build/arch/gpolicy.c`),
E58's feature map as a trunk read in the eight orientations, was built up on a quarter of gens 10
and 11: a trunk of 8 filters 22.91% top 1, what a spread does 23.76%, a trunk of 16 24.28%, the
value network's 128 pools 25.57%, against policy.c's 21.97%. On all of gens 10 and 11 it reached
28.33% (quiet 27.54%) to policy.c's 21.92%, still underfitting, short of a depth 1 search on
quiet positions and at 75,000 to 100,000 cycles a list, by the entry seven times the prior then
(E61 gives 14,600 cycles a list for it in the search).

Ordering by a depth 1 search (`external/build/e62`): from `OrderSearchDepth` remaining depth, each
move is played and its reply searched by the leaf search, the table move and killers staying
first. From depth 6 benched smallest, 974537 against 1060614. Against E54, 2+0.02, [0, 10]:

| From remaining depth 6 | Result |
|---|---|
| The leaf search's score replaces the order | FAILED, 790 games, +258 -314 =218, -24.7 +/- 19.4, pairs [53, 87, 154, 65, 36] |
| Its score added to the order, 32 history units a hundredth | FAILED, 700 games, +218 -278 =204, -29.9 +/- 21.3, pairs [55, 75, 125, 65, 30] |
| Only its best move first, after the table move and killers | FAILED, 692 games, +215 -279 =198, -32.2 +/- 21.8, pairs [59, 71, 121, 65, 30] |

The bench misled, its 13 positions being openings and other sizes: to depth 10 on 180 6x6
positions (`external/build/e62/ttd.py`) the three took 17% to 22% more nodes than E54. A depth 1
search names the root move half again as often as the prior and still orders no better, so a
better prior on top 1 need not be a better order. Time to depth on real positions is the measure
to take before an SPRT, not bench.

## E65: four pieces tested for harm, and a refactor

**Verdict:** Kept in part, the refactor, the bias fix and the cut of the reply history with the
prior's position features (non-regression PASSED, +22.3 +/- 30.5 over 218 games at 2+0.02), bench
902225; the threat price and the depth 1 order terms stayed. **Area:** search, prior.

A review for code that is more than it needs to be found the network lean: on bench the straight
sum of the pools had a standard deviation of 253 hundredths against the head's 126, so it is the
main positional path. A refactor merged duplicated code (`move_squares()`, `board_flat_lead()`,
`board_komi()`) at an unchanged bench 1060614. Four pieces were then each removed alone against it
at 2+0.02, a non-regression test first, then a gain test of the removal on a fresh seed; a piece
counts as harmful only if the gain test passes:

| Removed | Non-regression, [-20, 5] | Gain, [0, 10], seed 2 |
|---|---|---|
| a: the evaluation's price for a road threat, 60 and 220 | PASSED, 1134 games, +1.5 +/- 17.1 | FAILED, 1742 games, -8.2 +/- 13.0 |
| b: the order's flat, flat-near and capstone terms at depth 1 | PASSED, 882 games, +3.9 +/- 19.2 | FAILED, 1504 games, -11.3 +/- 14.5 |
| c: the history of what answered what | PASSED, 284 games, +23.3 +/- 31.0 | INCONCLUSIVE at the cap, 2000 games, -0.5 +/- 12.5 |
| d: the prior's position features, square classes and lines, against d0 | PASSED, 1286 games, -0.0 +/- 15.3 | INCONCLUSIVE at the cap, 2000 games, +3.8 +/- 12.4 |

None is harmful, and taking out any of them costs nothing measurable either: c's +23 came from a
test that stopped at 284 games. a's price reaches a score the search returns in 0.08% of bench's
evaluations; d's two priors held out 2.7999 with the three groups and 2.8449 without and play the
same. The user chose to cut c and d, which went together, with d1's prior: against the refactor,
[-20, 5], seed 3, PASSED, 218 games, +75 -61 =82, +22.3 +/- 30.5, pairs [4, 23, 43, 33, 6]. A test
that stops this early reads high, and what it says is that the cut loses nothing. a and b stayed,
their gain tests leaning the other way. A fix rode along: `policy_context()` had copied the prior's
biases before the first call installed them, so the first node each process scored had none; after
it every bench reads 902225, the first included, as a second bench in one process already had, so
nothing past that node changed and no match was played. Bench 902225; the variants are in
`external/build/e65`.

## E66: the first SPSA run, 38 tunables at once

**Verdict:** Kept, the candidate PASSED at +51.0 +/- 17.6 over 982 games against the defaults at
2+0.02 on [0, 5]. **Area:** tuning, rivals.

E54's tuner, run for the first time, on E65's engine (bench 902225): `tools/tune.py --name
e66-test --pairs 10000 --tc 2+0.02 --book tests/books/6s_4ply.txt --concurrency 8 --r-end 0.004`,
10,000 pairs in 3 h 32 m, the seven `Time` tunables left out since 2+0.02 reaches them only as one
clock; tune.py had just learned `--pause` and `--resume`. 29 tunables moved a whole step and nine
rounded back; the largest moves for their range were `RfpMargin` 90 to 49, `ThreatOne` 60 to 36,
`AspirationWindow` 40 to 25, `LmpDepth` 6 to 8 with `LmpSlope` 6 to 4, `QuiesceDepth` 4 to 3 and
`PriorDepth` 2 to 3. Against the defaults, the same tune build both sides, 2+0.02, [0, 5]: PASSED,
982 games, +431 -288 =263, +51.0 +/- 17.6, pairs [32, 77, 182, 116, 84]. Kept, bench 1485338. A
confirmation at another time control, which TESTING.md asks for, and a run with the clock's
tunables had not been done then.

Against syntaks at full strength, 8+0.08 each, through racetrack, stopped at 509 of 1000:
+49 -434 =26, -343 [-387, -297]. The losses were not the clock, each side using about 10 s a
game. 300 came on flats by a median of 2 flats and 134 by road, and the turn, after which syntaks
scores Yapper below -1 for good, came at a median ply 40 with the flat count level. syntaks
foresaw the result better at every stage, and Yapper was too hopeful as black, in 32 of 41 losses
turned between plies 20 and 50 with Yapper above +0.3. So the gap was judgement more than speed:
positions that count level and that syntaks already reads as lost, about three of Yapper's moves
before Yapper does (`external/analysis/analyse.py`). The user had heard on the Tak Discord that
syntaks was the strongest engine by a wide margin, so this was the gap at the top, not a fault.

## E67: the scale a score is read through in the loss, by size

**Verdict:** Not kept, scales by size FAILED at -10.2 +/- 14.0 over 1532 games against E66 at
2+0.02; the default stayed 310 and `nntrain --scale` stayed as an option. **Area:** network.

Under the user's direction of 2026-11-08, to make the network better through its data and from
that morning without another engine's play in it, gen 11's own 6x6 games, 100,000 of them, were
read for how well the stored 20,000-node scores foretell the results. The fit reads a score as
`sigmoid(score / 310)`, and self-play's results are far more decisive: the best scale ran from
140 at plies 0 to 9 to 180 from ply 40, and by size was 120 for 3x3 and 4x4, 140 for 5x5, 160 for
6x6's gen 11 and 170 for its gen 10, 240 for 7x7 and 280 for 8x8, where 310 costs nothing. With
lambda 0.7 the fit had been blending a search target too timid with results that disagree with
it, weakening the gradient on level positions, where E66 found the games against syntaks lost. A
side's score moved by 37 rms between its moves in level positions at plies 20 to 40, and at 2 komi
the first scored ply's mean score foretold white's result to the point (0.482 against 0.478).

`nntrain --scale` sets the scale the loss reads a score through, in target and prediction alike,
leaving the engine's units and the search's margins alone; at its default E49's recipe wrote E49's
`net.h` byte for byte. One scale of 170 for every size fitted 6x6 better and 7x7 and 8x8 worse, so
the scales went by size, 120, 120, 140, 170, 240 and 280 for 3x3 to 8x8; held out they moved 6x6
gen 11 from 0.416033 to 0.387644 against results, mostly the reading of a score as a result and
not a better order of positions, which only play can tell. Against E66 (E49's network), 2+0.02,
[0, 10]: FAILED, 1532 games, +518 -563 =451, -10.2 +/- 14.0, pairs [98, 146, 304, 139, 79]. At
170 a position three flats up already reads as 85% won and gets little gradient, so the scores
past it, which the search's margins read when pruning, are learned less well, and the weight moves
onto level positions the network already ranks about as well as it can. The default stayed 310,
and `--scale` stayed as an option at no cost. Fits and logs in `external/build/e67`.

## E68: the search's score smoothed over the next plies

**Verdict:** Kept, +16.3 +/- 9.2 over 3708 games pooled from two runs at 2+0.02 against E66, the
second PASSED; the option went into the trainer with E70. **Area:** network.

E67 found a side's stored score moving by about half a flat from one of its moves to its next in
level middle games, so one search's score is a noisy target. `nntrain --smooth n` replaces it in
the target with the mean, as a chance of winning, of the next n scored plies' scores; the data is
unchanged. E49's recipe with `--smooth 4` (`external/build/e68`) against E66 (E49's network),
2+0.02, [0, 10]: INCONCLUSIVE at the cap, 2000 games, +14.1 +/- 12.7, bench 1534984; again at
`--seed 2`, another order of the book, PASSED, 1708 games, +640 -547 =521, +18.9 +/- 13.4; pooled,
+16.3 +/- 9.2, pairs [195, 351, 637, 427, 244]. A game's later scores are a better target than one
search's, at no cost in data or play.

## E69: gen 13, from our own seeds and people's games

**Verdict:** Kept, the fit on all of gen 13, +35.3 +/- 19.7 over 730 games at 2+0.02 against E66;
the halves and both fine-tunes were not kept. **Area:** data, network.

Gen 13 is 6x6 only, played by E66 with no other engine's play in it: 130,395 games, 12.7M positions
(`external/data/gen13`) in three sets, self, variants from Yapper's own match games and humans from
19,381 PlayTak games between people, each played at 20k nodes and at 60k for the same time.
Counted by kind, the variants held the most stacks of a kind gen 11 rarely shows (1.8% against
1.1%) and the human-seeded games spread widest over kinds of position; road wins fell to 5-6% of
the games, from 8-9% in gen 10 and 11. Of seven fits from E49 by its recipe (all of gen 13, each
half, each set alone, a control without it), all of it lowered held-out 6x6 gen 11 most, 0.416033
to 0.411143. At 2+0.02, [0, 10], against E66 (E49's network) it PASSED, 730 games, +282 -208 =240,
+35.3 +/- 19.7, pairs [24, 69, 129, 95, 48], and became the network, bench 1341109. The 60k half
FAILED against the 20k half, -19.6 +/- 17.8 over 976 games: for the same machine time, three times
the games at 20k nodes beat a third of them at 60k, more positions teaching more than deeper scores
at these budgets. Two fine-tunes of the fit, at rate 0.0002 for two epochs, were not kept; against
the fit, on gen 13's 60k games alone it FAILED, -12.3 +/- 14.9, and forgot, and on every game of
20k nodes and up it was INCONCLUSIVE at the cap twice, +11.5 +/- 12.6 and -0.7 +/- 12.3, pooled
+5.4 +/- 8.8 over 4000 games, too little to show.

## E70: gen 13 with the smoothed target

**Verdict:** Kept, +28.3 +/- 17.4 over 1096 games at 2+0.02 against E69. **Area:** network, rivals.

E68 and E69 had each passed against E66, never against each other, so E69's fit was made again with
E68's `--smooth 4`, by then an option of the trainer. Against E69, 2+0.02, [0, 10]: PASSED, 1096
games, +418 -329 =349, +28.3 +/- 17.4, pairs [54, 103, 174, 134, 83], bench 1357917. The two gains
add: the target and the games teach different things. E70 became the network. Through racetrack,
with E66 (E49's network) straight after, E70 read +55 [+28, +81] to E66's +56 against syntaks at
1/4 of 5+0.05 over 600 games, +172 [+121, +221] to +151 against Topaz at 5+0.05 over 200, and -290
[-345, -233] to -339 against syntaks at 8+0.08 over 250 with the book in order: the 60 of self-play
over the day read as nothing at a quarter, 21 against Topaz and 49 against syntaks at full
strength, each inside its interval. E66 itself read 33 above E53 at a quarter and 17 against
Topaz, for the 51 its SPSA run gained in self-play.

## E71: gen 14, a day of E70's games

**Verdict:** Kept, f2, gen 14 listed twice, +76.4 +/- 30.1 over 388 games at 2+0.02 against E70;
bench 1323465. **Area:** data, network.

Gen 14 is 6x6 only, played by E70 at 20,000 nodes with no other engine's play in it: 684,720 games,
68.3M positions (`external/data/gen14`), one plan of `tools/datagen.py` over about 24 hours of play,
paused twice and carried on with the same bytes an unpaused run writes. Beside humans, variants and
self-play it has a new set of 276,480 games, swings (`mkopenings.py --swing`): positions from
Yapper's match games scored within 3 flats where its own score moved 2 flats or more within the
next 8 plies. Their seeds held the most rare stack kinds and 39% were unstable, the noisiest
targets; a deeper search steadied them only at 100,000 nodes, at 1.9 games a second to 11.0, and
the smoothed target already sat as near the results at 20,000, so the run stayed there.

Three fits by E70's recipe from E49 (`external/build/e71/fit.sh`) all PASSED against E70 at 2+0.02,
[0, 10]: f1, gen 14 once, +44.7 +/- 22.5 over 602 games; f2, gen 14 twice, +190 -106 =92, +76.4
+/- 30.1 over 388, pairs [12, 28, 63, 46, 45]; f3, once without swings, +31.4 +/- 18.4 over 910.
The intervals overlap and an SPRT that stops as early as f2's reads high, so the held-out losses
order them: f2, f1, f3, E70 in every 6x6 group, 0.403621 for f2 against 0.408845 for E70 on 6x6 gen
11. f2 became the network, bench 1323465. With swings, f1 led f3 by 0.0005 to 0.001 on every 6x6
group and by 13 in play; no match had then tested the two head to head.

## E72: SPSA again, at 8+0.08

**Verdict:** Kept, +44.4 +/- 16.3 over 1110 games at 8+0.08, [0, 5], against E71's values; bench
1013724. **Area:** tuning, rivals.

E66 tuned at 2+0.02, and values that suit a shallow search can be wrong for a deep one, so this run
tuned at 8+0.08 on E71's engine (bench 1323465), the seven `Time` tunables excluded: 10,000 pairs in
14 h 2 m (`external/build/e72/tune.sh`). 29 tunables moved a whole step, the most LmrBase 39 to 25,
LmrPvNode 1 to 0, HistoryLimit 12966 to 8716, the flat placement's order term down by 40%,
QuiesceDepth 3 to 2 and null move from a ply deeper. Against E71's values, the same tune build both
sides, [0, 5]: PASSED, 1110 games, +434 -293 =383, +44.4 +/- 16.3, pairs [35, 102, 188, 147, 83].
Bench 1013724. A confirmation at another time control, which TESTING.md then asked for, had not
been played at the time.

Against syntaks at 8+0.08 through `tools/match.py`, each run on the same 250 openings with each
colour, back to back on 2026-11-10: E72 -260 [-294, -225], E71 -277 [-313, -240], E70 -308 [-348,
-268]. Both steps showed in self-play's order at about two fifths of their self-play size, the
network's (+76) and the tune's (+44) alike: a tune at the control it is measured at carries over as
a network does. E72 read -301 at 226 games, which looked like no gain over E70's -290 of 2026-11-08
(E70's racetrack run, the book in order): only runs played alike, side by side, compare.

## E73: the clock's seven tunables at 8+0.08

**Verdict:** Stopped, by the user at 592 games, +8.8 +/- 19.8 at 8+0.08 against E72's values; the
clock kept its defaults. **Area:** tuning, clock.

SPSA over the seven `Time` tunables alone from E72's engine, 10,000 pairs in 14 h 35 m
(`external/build/e73/tune.sh`), ended at TimeMoves 4 to 2, TimeMovesMin 10 to 6, TimeHard 300 to
277 and TimeIteration 50 to 56, with smaller moves elsewhere. Against E72's values, the same tune
build both sides, [0, 5]: stopped at 592 games, +201 -186 =205, +8.8 +/- 19.8, LLR +0.31 of 2.94.
The user stopped it: a gain this size would take thousands of games at 8+0.08 to show and is worth
less than the time. The clock's tunables were left for one tune of every parameter at once.

## E74: evaluations asked twice, and a cache for them

**Verdict:** Kept, a cache of evaluations that changes no node, +7.6% speed under a match's load;
bench 1013724. **Area:** speed, search.

The user asked for new candidates against syntaks, measured before built. An instrumented copy of
E72's engine (`external/build/e74/diag`) searched the positions of 12 of E72's games against syntaks
in game order to 450,000 nodes (`flow.py`): 530 searches, 224M nodes. Four nodes in five evaluate
and return, and neither reverse futility nor a leaf writes to the table, so a position met again is
evaluated again: a cache would answer 24.1% of evaluations at 8 MB. `EvalCache` in `search.c` holds
2^20 entries of 8 bytes, the position's key with the score in its low 16 bits, all 64 bits compared,
and `search_clear()` empties it with the table; a leaf that goes on to answer a road also no longer
evaluates. Not one node differs, in bench, 203 searches in game order, 28 match games, selftest and
perft, so no match was played. Speed, builds alternated: bench +18%, 5 games alone +9.6%, 28 games
of seven engines at once, as an SPRT loads the machine, +7.6%. Under that load the cache's size
hardly mattered; 8 MB was kept for a machine that is not busy.

Measured and not built. *A stand pat guessed from the parent*, trusted by a margin of 300, would
skip 8% of leaf evaluations and be wrong in 1.3%. *The table at the leaves*: 1.8% of leaves have an
entry that would cut, less than a probe costs. *What a pass costs*: this side's evaluation plus the
other's after the pass averages 450, so the null move held at 10% of the 3.98M nodes it was tried
at, while 88% of the rest failed high anyway (E53's r3, no null move, read +5.2 +/- 12.5); E75 takes
this up. *The evaluation's error by what the position has*: one number for each side to move cuts
the mean error from 125.5 to 88.4 at depth 5 and more, the best key tried only to 81.8: a constant
is only a margin the tuner already set.

## E75: a shallow search of the node itself, where a null move cannot work

**Verdict:** Stopped, by hand at 1218 games, -0.6 +/- 15.1 at 8+0.08 against E74, and not kept;
from depth 7, on E77, it was INCONCLUSIVE at +5.7 +/- 11.2 over 2000 games, not kept either.
**Area:** search.

A pass costs 450 (E74), so the null move holds at a tenth of the nodes it is tried at, and nothing
else prunes a node a little above beta. Three ways to do its job were counted on E74's instrumented
copy, on 340 searches of 8 of E72's games against syntaks at 450,000 nodes. **The margin alone** is
worth less above beta with every ply, and below alpha a position recovers far too often for any
margin to stand in for its search (under 50 below at depth 1, it stays below 36.0% of the time), so
nothing like razoring or futility has a place, as E55 found by playing. **A null move against beta
less a shift** of 200 to 350 held at 20% to 70% of tries, right 99.1% to 96.1%: the margin
restated, how right it is going by the margin and not the shift. **ProbCut**, the node itself
searched shallower against a bound past beta: from depth 5, 4 plies shallower at beta + 100 was
right 97.9% to 99.3% when it held and saved 42.5M nodes, 28%, for 9.2M spent. Beta + 50 or + 150
and 3 or 2 plies shallower traded nodes saved against rightness, and below alpha, at alpha - 100,
it was right only 90.1% to 94.5%, not usable.

Built as `ProbcutDepth` 5, `ProbcutReduction` 4 and `ProbcutMargin` 100 in `src/tune.h`, it reached
depth 12 in 30% less time on 279 searches; bench rose to 1635489, misleading again, 570,000 of its
622,000 more nodes being one position lost by force. Against E74, 8+0.08, [0, 10]: stopped by hand
at 1218 games, +384 -386 =448, -0.6 +/- 15.1, pairs [57, 138, 220, 138, 56], LLR -0.94 of 2.94,
when it could end only as FAILED or INCONCLUSIVE. Not kept: reaching a depth 30% sooner bought
nothing, so the nodes it saves are the ones whose deeper search was doing the work, and the singular
search already cut half of the 618,000 nodes it was tried at, the ones this test would cut
(`external/build/e75`). From depth 7, avoiding 86% of the wrong cuts for 64% of the nodes saved, on
E77's build against E77 (`external/build/e78/pc7`, bench 1156289): INCONCLUSIVE at the cap, 2000
games, +605 -572 =823, +5.7 +/- 11.2, pairs [77, 218, 372, 261, 72], not kept either (E112 gives
both runs as played at 8+0.08, and kept the cut from depth 7 at 30+0.3, +34.4 +/- 19.1).

Three more were counted and not built. *A cache of the prior's lists* would find 5.5% of lists
scored before at 1,024 lists and 12.0% at 65,536. *A reduction by an odd number of plies* changes
which side moves last, and successive depths' scores swing by 40 to 80, but moving the reduced
search's bound 30 or 60 toward the side the parity is unfair to raised the moves searched again at
depth 2 and 3 from 120,000 to 218,000 and 387,000 while those that then beat alpha stayed at
91,000, 91,000 and 90,000. *History in the reductions*, which E40 stopped at +8.0 +/- 21.3 and
STATUS then still listed: a reduced move beat alpha in full 0.30% of the time with history against
it, 0.45% with none and 0.82% to 1.15% with it for, a factor of three at a base rate of one in a
hundred (`external/build/e75/patch_lmrhist.py`).

## E76: the clock spends by how long the best move has held

**Verdict:** Kept, +23.2 +/- 15.2 over 1066 games at 8+0.08, [0, 10], against E74. **Area:** clock.

The clock gave every move a share and started no iteration past half of it, and E73's tune gained
nothing it could show, so a signal from the search was measured first: on 580 searches of E72's
games against syntaks, the next iteration named another move 33.9% of the time just after a change
and 5.9% once the move had held seven iterations or more. Rules were then replayed over 7,466 more
searches to 1.8M nodes (`tmsim3.py`), right if they ended on the move the whole search chose, each
scaled to the engine's spend of 260,500 nodes a move; over the 5,886 that finished an iteration
past 900,000 nodes the engine's rule was right 75.6% of the time. At equal spend:

| Rule, as a percent of the engine's threshold | Against the engine's rule |
|---|---|
| 228 when the move has just changed, 43 less for each iteration held, never under 57, and 30% more for every 100 the score fell | **+2.43 +/- 0.39** |
| 207, 25 less, never under 46, the same for a fall | +2.43 +/- 0.39 |
| 245, 49 less, never under 57, nothing for a fall | +2.41 +/- 0.39 |
| 165, 21 less, never under 72, the same for a fall: the shares first guessed | +1.51 +/- 0.32 |
| The best of 885 rules on a quarter of the searches, read on the other three quarters | +1.65 to +2.29, **+2.00** on average |

The top twenty rules are within 0.12 of each other: about twice the threshold for a move that has
just changed and half for one held four iterations is what matters. Built as `TimeStableMax` 228,
`TimeStableStep` 43, `TimeStableMin` 57, `TimeFall` 30 and `TimeFallMax` 100 in `src/tune.h`,
percents of the threshold `TimeIteration` sets; the clock's tunables became twelve, and bench was
unchanged, 1013724. Against E74, 8+0.08, [0, 10]: PASSED, 1066 games, +364 -293 =409, +23.2 +/-
15.2, pairs [39, 87, 216, 146, 45], using 9.83 s a game to E74's 10.10. A rule that knew each
search's future could be right on all 5,886 for 211,500 nodes a move; this rule takes 2.4 points of
those 24. The binary is `external/baselines/e76.exe`.

Other signs added nothing, read on the games their rules were not fitted on, where E76's rule reads
+1.85 (+2.43 over the 5,886 searches in the table): the share of an iteration's nodes under its
best move, +1.92 to +1.99 (`tmsim4.py`); how long the reply to the best move or its line of three
moves has stood, +1.48 to +1.85 (`tmsim5.py`, `tmsim6.py`); and the move the search before planned,
which does foretell the move, but twice or three times the share for another move read only +0.07
to +0.31 over E76's rule in ten forms, each +/- 0.13 to 0.22.

## E77: the head's two layers by pairs of inputs

**Verdict:** Kept, +5.7% faster alone and +6.5% under a match's load with not one node changed.
**Area:** speed, network.

After E74's cache the network was still the dearest part of a node, and its scoring was mostly
sums across a register, each its own call. A layer's weights are now kept by pairs of inputs,
`[pair][unit][which of the two]`, so a pair's two activations are multiplied into a register of
units at once: as many multiply-adds as before and none of the 48 sums across. Neither clang 15
nor gcc 12 finds that multiply-add, so x86 asks for `pmaddwd` by its builtin, for AVX2 and SSE2,
and everything else takes even lanes times even and odd times odd, or a plain loop; every form
benches 1013724, and selftest passes 984,138,986 checks. Against E74's build over the same nodes it
ran +4.4% in bench, +5.7% on 203 searches in game order alone and +6.5% with seven engines at once;
ARM was not timed. No match of this change alone was played, since not one node differs. A gcc
profile-guided build benched within 1% of plain gcc and of clang and was left. Bench 1013724 also
from `make release` and `make TUNE=on`; the binary is `external/baselines/e77.exe`.

**The three together**, E74's cache, E76's clock and this, at 8+0.08. Against syntaks at full
strength, back to back, E77 read +70 -352 =78, -222 [-256, -191], and E72 straight after read +65
-373 =62, -250 [-287, -217]: paired game by game about +28 +/- 35, which 500 games do not separate
from none (the same E72 binary read -260 two days earlier, +10 +/- 37 against itself). Against
E72, [0, 10], seed 2: PASSED, 284 games, +129 -54 =101, +94.0 +/- 31.8, pairs [5, 13, 56, 38, 30],
none on time. A test that stops this early reads high, and the parts say less: E76's +23.2 and
about 15% more nodes a second.

## E78: gen 14 listed four times

**Verdict:** Inconclusive, +3.0 +/- 11.1 at the 2000-game cap against E77 at 8+0.08; not kept.
**Area:** network, data.

E71 had listed gen 14 once (+44.7) and twice (+76.4, the network then). Listed four times, as gens
11 and 13 are, with E71's trainer, recipe and other lists to the byte (`external/build/e79/fit.sh`),
the fit scored better on every 6x6 group held out, against results: gen 14 0.465092 to 0.461829,
gen 10 0.409626 to 0.407610. Against E77, the same build with E71's network, 8+0.08, [0, 10]:
INCONCLUSIVE at the cap, 2000 games, +610 -593 =797, +3.0 +/- 11.1, pairs [76, 218, 392, 241, 73],
none on time. The loss moved about what E71's step from once to twice moved it, and the play was
nothing like what that step played. Not kept: the network stayed E71's f2. The binary is
`external/baselines/e79-f4.exe`, bench 1032641.

## E79: 6x6 from gen 10 on

**Verdict:** Kept, +35.1 +/- 19.7 over 666 games against E77 at 8+0.08, with 6x6 gens 7 to 9 out
of the fit. **Area:** network, data.

The user asked whether the network still learned from the early generations. E71's recipe listed
6x6 gens 7 and 8, 5,000-node games from the first networks, as its largest lists, and gen 9's
20,000-node games; E39 had found that dropping gen 7 lost 80, when it was a large share of what
6x6 had. With gens 10 to 14 since and a fit warm from E49, which had already learned from those
games, they were taken out, E71's f2 recipe otherwise to the byte (`external/build/e79/fit10.sh`):
204.5M positions where f2 had 340.6M, 4 minutes where it took 17. Held out against results it
gained 0.009 to 0.012 on every 6x6 group and a little on the other sizes, and the engine read
within 0.49 of the fit on average on 6x6. Against E77, the same build with E71's network, 8+0.08,
[0, 10]: PASSED, 666 games, +241 -174 =251, +35.1 +/- 19.7, pairs [18, 62, 126, 89, 38], none on
time. A test that stops this early reads high, and 0.01 of held-out loss played for less than
E42's rate of 10 Elo a thousandth would say: the early games taught something the loss does not
measure, or the rate does not hold this far. Only 6x6 was played. It became the network, bench
837239 from `make`, `make release` and `make TUNE=on`; the binary that played is
`external/baselines/e79-f5.exe`.

## E80: where the gap to syntaks is, fifteen search changes, and what the evaluation is asked

**Verdict:** Not kept, fifteen search changes and three fits on E79's build, none kept; the
evaluation is level with a depth 12 search on a game's line and a flat and a half short for the
side to move off it. **Area:** search, network.

All measured on E79's build, bench 837239, in trees under `external/build/e80` (the depth and road
probes under `external/build/e79`). Fifteen search changes were played and three fits made, and
none is kept: the engine stayed E79's.

**syntaks.** In E77's 500 games against it at 8+0.08 its last iteration reached 13.9 plies to
Yapper's 12.4 in moves 11-20, where the two took equal time, and 11.6 to 10.4 from move 31: 1.5
plies ahead at equal time and 1 later (STATUS had syntaks at depth 18 to Yapper's 13, from E34's
one position at 2 seconds). Of 352 losses 236 were on flats and 116 by road. Both to a fixed depth
with no clock, 200 games a leg, Yapper read +552 +/- 130 at 6-6, +162 +/- 50 at 8-8, -24 +/- 42 at
10-10, -93 +/- 46 at 12-12 and -238 +/- 54 at 10-12, the last what the clocked games read: about
90 at equal depth and the rest from the plies syntaks is ahead. On forced roads from Yapper's own
games, chosen in its favour, syntaks reports a road later at a depth, and its depth 7 is 6,400
nodes to Yapper's 22,700: it searches a third of the tree and wins at equal depth 12, so what
carries it is how it judges quiet positions, by its evaluation or by which moves it reduces. That
was to be all the probing of it.

**What reductions find.** On 480 searches of 12 self-play games, one ply more of reduction cut a
reduced search to 28% to 36% of its nodes from depth 8 and let go of 35% to 50% of the moves that
were right in full, at every depth and place in the list: SPSA had evened the formula out, and
another shape of it has nothing to find. On 1,094 searches of 24 other games, 0.190% of 55.8M
reduced moves at depth 6 and up beat alpha in full, and against moves at the same place in the
list the evaluation against alpha separated them 47 to 1 (lift 0.09 at 300 or more under, 4.28 at
150 or more over); no fact about the move came near. Of the Tak facts, a move leaving a road to
finish lifted 2.36 by a placement and 3.66 by a spread only, and a flat with under 12 stones left
from place 32 on lifted 16.2.

**The width no reduction reaches.** Reductions start at the fourth move, `LmrMoves`, so the second
and third moves at a quiet node hold 67.6% of the tree under parents of depth 10 and up, where
every reduced move together holds 38.0%. Replies past the third to a road hold a fifth of what the
second and third do and beat alpha 0.9% of the time or less from depth 6, too little to reduce
first. The score moves 24 to 36 an iteration at depths 8 to 12, with no odd and even swing from
depth 7, so the window is centred.

**Where the evaluation and the search part.** Counted at every node off the PV with no road to
answer (60 of Yapper's own games at 300,000 nodes a move): where the other side has a road by
spread, reverse futility's returns failed 11.0 times as often as their margins and depths would
give, 4.5% of the returns and 57% of the wrong ones. That and the rest (few stones left, a falling
evaluation, walls and stacks) were known: the road by spread lost four ways in the search (E23,
E41 twice, E54's r5), `improving` in reverse futility lost as ns4, and the rest is E61's table
again. A flat lead against the evaluation lifted 1.5 on the syntaks games and 1.0 to 1.2 on
Yapper's own, so it is not one. By the node's expected type, the evaluation says next to nothing
at a node expected to fail low (400 over beta it holds 56% of the time at depth 6 to 8, 20% at 9
or more) and hardly matters at one expected to fail high (400 under, three in four still end
over); reverse futility's returns were wrong 8.8% of the time at a node expected to fail low and
0.4% at a cut node reached by the 16th or later move, and it treats them alike. A generic fact of
an alpha-beta tree, not one of Tak.

**The fifteen tests**, each alone against E79 at 8+0.08, [0, 10]. The cost is to depth 12 against
E79, on 263 searches of 6 games in round one, 240 in rounds two to four and 1145 searches of 24
games in round five, rounds four and five in the tunable build.

| Round | Tree | Change | Cost to depth 12 | Result |
|---|---|---|---|---|
| one | `below` | reduce 1 more with the evaluation 100 under alpha, 2 more at 300 | -7.5% time | FAILED, 460 games, +118 -161 =181, -32.6 +/- 21.7 |
| one | `lmpbelow` | half the late-move count with the evaluation 150 under alpha | -9.5% time | INCONCLUSIVE at the cap, 2000 games, +619 -592 =789, +4.7 +/- 11.3 |
| one | `evaldir` | `below`, and 1 less with the evaluation 150 over alpha | -3.9% time | FAILED, 1356 games, +388 -428 =540, -10.3 +/- 14.0 |
| one | `lateflat` | a flat with under 12 stones left is reduced as the 12th move at most | +4.2% time | FAILED, 848 games, +234 -271 =343, -15.2 +/- 16.2 |
| one | `threat` | 1 less for a move that leaves a road to finish | +33% time | INCONCLUSIVE at the cap, 2000 games, +615 -576 =809, +6.8 +/- 11.4 |
| one | `idle` | 1 more for a spread that wins no top, a stone beside nothing, a wall beside none of theirs | +15% time | not played |
| two | `forced6` | a road to answer with 6 or fewer moves that may stop it costs no depth | +1.7% nodes | Stopped by hand at 1442 games, +415 -434 =593, -4.6 +/- 13.3, LLR -2.07 of -2.94 |
| two | `forced12` | the same with 12 or fewer | +17% nodes | FAILED, 878 games, +249 -296 =333, -18.6 +/- 17.3 |
| two | `above` | 1 less with the evaluation 150 over alpha | +10% nodes | INCONCLUSIVE at the cap, 2000 games, +600 -600 =800, -0.0 +/- 11.6 |
| three | `early` | the second and third moves reduced a ply at least, from depth 3 | -24% time | FAILED, 526 games, +137 -179 =210, -27.8 +/- 19.9 |
| three | `early2` | the same, two plies at least | -30% time | FAILED, 234 games, +41 -103 =90, -94.3 +/- 32.2 |
| four | `lmr5` | reductions from the fifth move, `LmrMoves` 5 | +24% time | FAILED, 1716 games, +512 -540 =664, -5.7 +/- 11.8 |
| four | `cut0` | no extra reduction at a cut node, `LmrCutNode` 0 | +7.6% time | FAILED, 1720 games, +487 -515 =718, -5.7 +/- 11.7 |
| five | `rfplow` | no reverse futility at a node expected to fail low | +3.7% nodes | INCONCLUSIVE at the cap, 2000 games, +596 -580 =824, +2.8 +/- 10.9 |
| five | `rfpdeep` | reverse futility to depth 8 at a node expected to fail high | -9.3% nodes | FAILED, 1014 games, +284 -320 =410, -12.3 +/- 14.9 |
| five | `rfpmargin` | reverse futility by 40 a ply for 55 at a node expected to fail high | -12.9% nodes | FAILED, 1102 games, +305 -342 =455, -11.7 +/- 14.6 |

Timed and not played: `early` off the PV only, on the third move only or from depth 6 (-6%, -12%,
-15% nodes); `LmrMoves` 6 and 8 (+48%, +115% time), `LmrPvNode` 1 and 2 (+30%, +82%) and
`LmrCutNode` 2 (+0.8%); the road extension with no limit on the replies (it doubles the nodes) or
with 1 or 3 (the same 1.5% to 1.8% as 6); reverse futility at a node expected to fail high to
depth 6 or 12 (-2.4%, -3.9% nodes), and to depth 12 by 40 a ply or by 70 (-25.8%, +6.7%).

**Round one**: reducing by the evaluation under alpha, the widest spread in the counts, lost the
most, since how often a move beats alpha does not say what missing it costs: the moves that beat
alpha from far under it show the other side's last move was wrong, as E55 and E75 found.
`evaldir`, `below` with a ply back over alpha, read 22 better than it, and `above` tested that ply
alone. `threat` is E36's ns3 and E21 again, which lost 27, and `idle` E55's quiet spreads: both
should have been read off the log first. **Round three** saved most at PV nodes, and the share not
reduced is the share that most needs its depth. **Round four** went the other way on `LmrMoves`,
`LmrCutNode` and `LmrPvNode`, whole numbers both SPSA runs had left at their defaults while
`LmrBase` and `LmrDivisor` moved to less reduction each time: the reductions are where the tuner
left them because nothing near them is better. **Round five**: returning at nodes that hold 99.4%
of the time or better cost 12, and searching returns that are wrong 8.8% of the time gained nothing
to measure, since the few that do not hold are the moves the search is there to find. Every trade
of nodes for sight, either way, came out level or behind, and none of the fifteen passed.

**On the game's line and off it.** 8882 positions of 300 of those games and 17,764 a move away, two
moves drawn evenly from each, read by the evaluation and a depth 12 search from an empty table: on
the line the evaluation is level with the search, and a move off it the search reads +141 to +178
over it for the side to move at evaluations from -250 to 250, a flat and a half. No shallow search
finds it: against depth 12 those positions read -230 static, -126 at depth 1, -176 at depth 2 and
-143 at depth 4, where the game's own read -7, +69, -15 and -16. Datagen then left a game's line
only by a move within 0.4 of a flat of the best, so no network had been fitted on such a position,
and most of the tree is made of them.

**A pilot of games a move off the line** (`external/data/pilot15`, generation 150): 98,000 games
by E79 at 20,000 nodes, 5.5M scored positions, each started from a position of Yapper's own match
games and one legal move drawn evenly that its depth 6 search says gave up 0.4 to 7 flats. E79's
recipe with the pilot listed four times held out better on every 6x6 group by 0.0010 to 0.0024,
but the gap off the line did not move (+145 to +181 where E79's read +141 to +178): its 98,000
positions off the line were 0.17% of what the fit read, and the gain is as likely 5.5M fresh
positions from the newest engine. Against E79, 8+0.08, [0, 10]: stopped by hand at 1014 games,
+316 -294 =404, +7.5 +/- 15.9, LLR +0.38, heading for the cap, when the machine was wanted for the
tests that follow.

**The search's own positions**, the user's question: why a position a move off a game, when the
evaluation is asked about the search's? A copy of datagen drew six of the nodes where a
20,000-node search of a position from Yapper's own games asked the evaluation, and searched each to
20,000 nodes: 3.3M positions (`stubdata`, generation 151, no training data). On the 2,476,740 not
forced, the search less the evaluation for the side to move is +149, spread 230, alike at every
depth into the tree and for both sides, rising with the game's ply from +94 at ply 8-19 to +341
from 90: the one-move test's flat and a half is the whole tree's, though at evaluations from -250
to 250 it reads +77 to +120. Most of the tree follows a move the other side would not play, and
only 30% of the squared gap is the shift.

**Can the network learn them?** E70's trainer, rebuilt from git with E49's network, was changed
only to fit a generation 151 record to its search's score alone. With the tree's positions listed
four times, 10M of 214M (`t4`), on the 154,962 held out the mean gap fell from +148.3 to +125.8
and the spread only from 230.0 to 224.4, no more than a fit that never saw them (the lambda fit
below: +137.1, 224.7). The gate set beforehand was that the spread must fall and not only the mean,
since a shift for the side to move mostly cancels in a search, so `t4` was not played; held-out
games read 0.0007 to 0.0013 better. Either this shape cannot see what the search finds there or a
warm fit at this weight cannot be moved to it: E81 was to tell which, fitting shapes from nothing.

**Lambda by how near the end a position is**, the user's idea. On a game's positions the search's
score moves 0.71 to 0.75 for a point of evaluation before ply 40 and 1.24 to 1.37 after ply 60.
`NT_LAMBDA_END=0.4,10,40` made the search's share of the 6x6 target 0.4 within 10 plies of the
game's last and 0.7 from 40 out, a line between. Its held-out loss against results was better by
0.0006 to 0.0020, which means nothing (a target nearer the results scores nearer them, E42).
Against E79, 8+0.08, [0, 10]: stopped by hand at 178 games, +54 -50 =74, +7.8 +/- 34.7, when the
user called it a few Elo at most with larger things to look for. Not measured, not kept.

**What the swing goes with.** On the 154,962 held-out tree positions no fact a node could count
carries the gap: stones left holds 6.4% of its variance, the game's ply 5.9%, the tops the best
spread wins 5.2%, the other side's road by spread 1.5%, and seven facts crossed 11.0%, a ninth.
The evaluation's own size with the stones left holds 13.4%, which is scale and not sight; the rest
is what the search finds.

## E81: shapes on the search's own positions, a perfect order, and the target's look-ahead

**Verdict:** Not kept, no shape read the search's own positions better than the engine's (spread
233.2 against E79's 230.0), a perfect order left the node total level, and smoothing the target
over 8 or 16 plies did not beat 4. **Area:** network, search.

E80 found the evaluation 230 off, position by position, on the positions the search asks it
about, while every shape from E42 to E61 had been judged on games' positions. Each was fitted from
nothing by E61's GPU prototype (`external/build/e81/run.sh`) on 6x6 gens 10, 11, 13 and 14 and
E80's tree positions, 60.0M positions over 3 epochs, and read on 619,848 tree positions held out.
The engine's shape, 64 templates a view, read them with a spread of 233.2, where E79 has 230.0
without seeing one; a feature map read 253.2 at 16 filters and 249.7 at 32, 0.010 worse on games
too, and beside the engine's templates it took away rather than added (239.6). By width, 16
templates read 245.1 and 32 to 64 were level, a thousandth against results; 96 and 128 fit worse
as well as holding out worse, so three epochs had not fitted them (E85: that result "was the
data", a wider network having more to fit than 50M positions hold). The swing is not on the board
for a static shape to read.

**A perfect order** (`oracle.py`): 650 positions of 48 own games, searched to depth 12 with the
table's cutoffs off and then again with the table holding the first search's best move at every
node it reached, took 323.4M nodes and then 324.4M. A second search took 0.84 of the first at the
median, so the order was within a sixth of what any prior could give; the total was level, since a
different order is a different tree. A better prior could shrink the tree only by trust in a
reduction, saying what need not be searched.

**The target's look-ahead.** E68's mean of the next 4 scored plies had been the only number tried,
and E66 found syntaks reading a level position as lost about six plies before Yapper. E79's
recipe smoothed over 8 plies (`fitx.sh`) was INCONCLUSIVE against E79 at the cap, 8+0.08, [0, 10],
2000 games, +603 -578 =819, +4.3 +/- 11.0, and over 16 FAILED, 626 games, +177 -227 =222,
-27.8 +/- 20.3. Four is about right: a score from far down the game pulls the fit as a lower
lambda does. Nothing was kept and the engine stayed E79's; what had paid every time it was tried
was a generation of games from a stronger engine, 30 to 45 a step: E69, E71.

## E82: the search learns the evaluation's error by move

**Verdict:** Kept, +42.4 +/- 21.8 over 486 games at 8+0.08 against E79; against syntaks it read
-220 [-243, -198], where E77's build read -222. **Area:** search.

On E80's tree samples (`external/build/e82/icc.py`, 1.98M nodes of 426,527 searches), the errors
of two nodes of one search correlate +0.002 across the side to move, +0.195 for the same side and
+0.337 for the same side reached by the same move: a fifth of the swing belongs to the side and
the search, a third to the move. E74 had counted this by key and not built it, since "a constant
is only a margin the tuner already set"; that count was right about the constant and wrong about
the keys, whose worth is at the nodes a margin decides.

**The change** is chess's correction history with these keys: for each side to move, a slot for
the side, one for the move that led to the node and one for the mover's own move before it
(65,536 moves each), moved by a node that ends beyond its bound from the evaluation toward its
score, by `CorrRate` 4096ths a ply of depth up to `CorrRateMax`. Reverse futility, the null
move's test and "improving" read the evaluation plus the two move slots, at most `CorrMax`, and
`search_clear()` empties them. The side's slot is fitted but never read: read at every node of a
side, it feeds on itself through reverse futility, and the first build, reading all three slots,
lost by 176 +/- 48 in 180 games at 8+0.08.

Screens at 100,000 nodes a move against E79 rank and are not results. The side's slot alone read
-190.8 +/- 43.5; the last move and own move, at a rate a ply to its most in 4096ths, read +6.9 at
32 to 512, +43.7 at three tenths weight, +1.7 at 16 to 64, +27.9 at 10 to 160 and +49.0 +/- 28.7
at 5 to 80. At 10 to 160, the leaves' stand pat reading it too read +42.8, a slot by walls,
capstones and stacks +29.6, a slot by the pair of moves +16.5, the last move alone +49.0 and the
own move alone +5.2. **The SPRT**, 5 to 80 against E79, 8+0.08, [0, 10]: **PASSED**, 486 games,
+178 -119 =189, +42.4 +/- 21.8. Against E82 at 100,000 nodes, nothing was outside its error: the
last move alone +14.8 (+11.3 at 10 to 160), the leaves reading it +0.9, 3 to 48 +12.2, at most
200 +1.7. The last move's slot carries the gain; the own move's stays, since a piece goes only
when its going gains, and the slots by the pair and the standing pieces, the leaves' reading and
the side's weight are not in the code.

**Against syntaks**, 8+0.08, 500 games on each of two seeds pooled by pairs: +151 -711 =138,
-220 [-243, -198], where E77's build read -222 [-256, -191] and E79 was never measured: the 42
against E79 do not show there. As with E36, a gain against Yapper's own evaluation is not yet a
gain against an engine that reads the position differently. From here on the games went to the
new build instead of a rerun of the old. Bench 888446 (`external/baselines/e82-r5.exe`); in
`src/tune.h`, `CorrLast` 100, `CorrOwn` 100, `CorrRate` 5, `CorrRateMax` 80, `CorrMax` 400.

## E83: the table's score in place of the evaluation

**Verdict:** Stopped, -4.3 +/- 18.6 at 652 games against E82 at 8+0.08, stopped by hand and not
kept. **Area:** search.

A table entry too shallow to end a node has still searched it, so where its bound lies beyond the
evaluation, reverse futility and the null move's test read its score instead, as chess engines
do. On E82 (`external/build/e83/ttev`) it benched 723923 against 888446, a fifth fewer nodes to
the bench's depths. Against E82, 8+0.08, [0, 10], it was stopped by hand at 652 games, +186 -194
=272, -4.3 +/- 18.6, LLR -1.03: nothing for it in play, so not kept. E74 had found the same of the
table at the leaves.

## E85: does more data still pay

**Verdict:** Measurement, the plateau is the data's: E79 on all of gens 13 and 14 beat the same fit
on half of them by +27.0 +/- 16.8 over 902 games at 8+0.08. **Area:** data, network.

E61 and E81 found the network at a plateau; before a run of a billion positions, this asked
whether the plateau was the network's or the data's. From nothing, by E81's prototype trainer with
one switch (`external/build/e85/gproto.c`), on a quarter, half or all of the 6x6 games of gens 10,
11, 13 and 14 at equal steps, each doubling of the games was worth 0.0098 and then 0.0069 held out
against results, and twice the epochs on all of them 0.0004: the games are short, not the steps.
At 128 templates the held-out loss rose from the third epoch while the fit went on falling, and a
doubling was worth as much (0.0103) as at 64, so E81's width result was the data: a wider network
has more to fit than 50M positions hold.

In play, E79's fit to the byte (`fith.sh`, warm from E49) with every other game of gens 13 and 14,
40.5M of their 81.0M plies, against E79 on all of them, 8+0.08, [0, 10]: **PASSED**, 902 games,
+309 -239 =354, +27.0 +/- 16.8, pairs [26, 93, 160, 129, 43]. 27 for a doubling of the newest two
generations, in a network already carried through every generation before them: the data is still
what the evaluation is short of, and a run of ten times everything since gen 10 is worth making.

## E84: SPSA on E82

**Verdict:** Stopped, the candidate read +12.0 +/- 16.2 at 842 games against E82 at 8+0.08,
stopped by hand and not kept. **Area:** tuning.

`tools/tune.py` over every tunable but the clock's, on E82 with five refinements that start at
nothing (`external/build/e84/knobs`: reverse futility's margin less when improving, a deeper null
move when the evaluation clears beta, reductions by history, by not improving and by the
correction's size), 10,000 pairs at 8+0.08. The candidate moved four of the five off nothing
(`RfpImproving` 3, `NmpEvalMax` 1, `LmrHistory` 1, `LmrCorrection` 1; `LmrNotImproving` stayed 0).
Against E82, the tune build, [0, 5]: stopped by hand at 842 games, +252 -223 =367, +12.0 +/- 16.2,
LLR 0.69, pairs [18, 106, 153, 117, 27]. Not kept: E82's values stay and the refinements are not
in the code. Tuning was to wait until the gap to syntaks had closed; it was the evaluation that
was short.

## E86: gen 15's first games, and a trainer that keeps games rather than positions

**Verdict:** Kept, a warm fit with 219.8M positions of gen 15 beat E82 by +104.3 +/- 33.1 over 302
games at 8+0.08, and the trainer was rebuilt to keep games, not positions. **Area:** network,
data.

Gen 15 is 6x6 by E82 (bench 888446) at 20,000 nodes on four rented 16-core machines, in rounds of
36,000 games a machine in five sets, as gen 14's with the fourth set new. It was to stop at 124
rounds (E87: "gen 15 was stopped there"); takref replayed 379 of its games without a fault
(`external/data/gen15/README.txt`). About 480M plies had been played.

**The trainer.** Keeping positions at about 83 bytes, a fit could hold at most 64M of gen 15's in
32 GB. On the user's suggestion it was rebuilt to keep the games, at 4 bytes a ply, and make each
epoch's positions a block at a time, the same whatever the threads; `--from net.h` carries on any
network of its shape, `@file` lists games past the command line's limit, and the CPU fit is gone.
Checks on 6.1M positions matched the old trainer, with the same bytes across threads and blocks;
at scale, E79's recipe took the same 204,506,667 positions in 2 minutes 50 against E79's 4 and
landed on E79 within 0.0002 in every held-out group.

**The fits**, from E49 by E79's recipe: a with 53M positions of gen 15, and b with 100M and gens
13 and 14 listed once, on the old ceiling; then the full fit with every gen 15 file listed once,
219.8M of 424.3M positions in 7 minutes. Every 6x6 held-out group fell with each step, by 0.007 to
0.012 at the full fit; 5x5, 7x7 and 8x8 held, and 3x3 and 4x4 lost a little. The full fit against
E82, the same build with E79's network, 8+0.08, [0, 10]: **PASSED**, 302 games, +141 -53 =108,
+104.3 +/- 33.1, pairs [8, 13, 47, 49, 34], none on time: more than any network step since E44's
two views (+87.7 at 2+0.02), and three times what E79's same fall in held-out loss played for
(+35.1). An early stop reads high; the interval's floor is still +71. The network went in (then
`src/net.h`), kept as `external/nets/e86.h`; bench 817253.

## E87: E86's games fitted from nothing

**Verdict:** Kept, +66.3 +/- 27.2 over 382 games at 8+0.08 against E86, and -136 [-156, -118]
against syntaks where E82 read -220. **Area:** network.

The user asked for a network fitted from nothing. E49's games fitted from nothing had lost to E49
by 28.7 on 254M positions; this fit read 424M, 220M of them gen 15's. E86's games and options
to the byte, with no start, a first rate of 0.002 and 8 epochs where a warm fit takes 2
(`external/build/e87/scratch.sh`), passed E86's 0.453305 held out against results in the sixth
epoch and was still falling at the last. Every 6x6 group was 0.002 to 0.005 better than E86's,
and 5x5 too; 7x7 and 8x8 were 0.0016 worse and 3x3 and 4x4 more. Only 6x6 was played: against
E86, the same build, 8+0.08, [0, 10], **PASSED**, 382 games, +159 -87 =136, +66.3 +/- 27.2,
pairs [10, 27, 63, 63, 28], none on time. With enough games, the start every fit since E49 kept
had become a weight.

**Against syntaks**, 8+0.08, on E82's 1000 openings (`external/build/e87/gauntlet.sh`): +210 -583
=207, -136 [-156, -118], 84 nearer than E82's -220 [-243, -198], the intervals well apart. E86
and E87 together were about +170 on E82 by addition, and where E82's +42 in self-play did not
show against syntaks, this showed as half of itself. The gap left looked no less the evaluation's
and its data's, so gen 15 was stopped there and gen 16 played by E87. The network went in (then
`src/net.h`), kept as `external/nets/e87.h`; bench 852343. Left next: the other sizes from
nothing, more epochs, and a refit partway through gen 16.

## E88: scaling by what is left of the game

**Verdict:** Stopped, `RfpBuried` 800 passed at 100,000 nodes a move (+16.2 +/- 12.1) but read
-3.5 +/- 14.9 after 1000 games at 8+0.08, stopped by the user; nothing staged. **Area:** search.

The user asked where chess's scaling of the evaluation by material lands in Tak, where stones go
on rather than come off. Measured first on 123,724 positions of E80's tree samples
(`external/build/e88/phase.py`), score minus evaluation is +56 (sd 77, slope 1.06) with 0.8 to 1
of the stones in hand and +268 (sd 354, slope 1.24) with 0 to 0.2, and +74 with no buried stones
against +310 with 25 or more. Three knobs, zero by default: `EvalPhase` scales the evaluation per
mille by the phase, `RfpPhase` scales reverse futility's margin the same way, and `RfpBuried`
widens the margin per mille for every 12 stones under the tops of stacks beyond 12 and narrows it
below. Screens at 100,000 nodes a move against E87, 400 games each, then the best three as SPRTs
at 100k nodes on [0, 10], on seed 2, since at fixed nodes seed 1 would replay the screens:

| Knob | Screen, 400 games | SPRT at 100k nodes |
|---|---|---|
| `EvalPhase` 100 | +12.2 +/- 26.8 | INCONCLUSIVE, 2000 games, +1.2 +/- 11.7 |
| `EvalPhase` 200 | -1.7 +/- 27.1 | |
| `RfpPhase` 400 | -13.0 +/- 26.0 | |
| `RfpPhase` 800 | +16.5 +/- 26.7 | INCONCLUSIVE, 2000 games, +6.1 +/- 12.2 |
| `RfpBuried` 400 | +2.6 +/- 27.1 | |
| `RfpBuried` 800 | +12.2 +/- 25.7 | **PASSED**, 1862 games, +663 -576 =623, **+16.2 +/- 12.1** |

Scaling the evaluation itself measured nothing, and RfpPhase's +6.1 sits inside RfpBuried's
interval. `RfpBuried` alone at 800 benched 537239 from 852343, the opening pruning more, and
against E87, 8+0.08, [0, 10], was stopped by the user at 1000 games, +270 -280 =450,
-3.5 +/- 14.9, LLR -1.47: the 100k pass did not carry to the clock, and the match cannot tell
pruning that pays only for a shallow search from a pass that was partly luck. Nothing was staged.
The evaluation is least sure late in a game and with stones buried, but that is for the network
and its data to fix, not for a multiplier in the search. A pruning change that wins at 100k nodes
needs the time control before it means anything.

## E89: gen 16 so far, the other sizes' gen 16, and twice the epochs

**Verdict:** Kept in part, the 8-epoch fit on 613M positions went in (+18.0 +/- 13.0 over 1486
games at 8+0.08 against E87 on 6x6); 16 epochs was inconclusive at the cap and not kept.
**Area:** network, data.

The user asked for a refit on everything home the morning after gen 16 of the other sizes
finished, and whether more than 8 epochs pays: two fits from nothing with E87's options
(`external/build/e89/run.sh`), on E87's listings plus the 960 gen 15 files it never read, gen 16's
6x6 files home on 2026-11-16 (7,648 files) and gen 16 of the other sizes, played overnight on this
machine by E87 at 20,000 nodes (14.5M scored positions): 612,979,081 positions against E87's 424M.
At 8 epochs every group E87 also read was better held out, 6x6 by 0.0025 to 0.0053, 7x7 by 0.0047
and 8x8 by 0.0034. 16 epochs lowered every 6x6 group again by 0.0001 to 0.0009 but left 7x7 and
8x8 0.0007 to 0.0021 worse. At 8+0.08, [0, 10], 7x7 from `7s_4ply` and 5x5 from `5s_4ply`:

| Match | Result |
|---|---|
| 8 epochs vs E87, 6x6 | **PASSED**, 1486 games, +482 -405 =599, **+18.0 +/- 13.0** |
| 16 epochs vs 8, 6x6 | INCONCLUSIVE at the cap, 2000 games, +631 -572 =797, +10.3 +/- 11.1, LLR 1.64 |
| 8 epochs vs E87, 7x7 | **PASSED**, 490 games, +275 -172 =43, **+74.1 +/- 29.8** |
| 8 epochs vs E87, 5x5 | **PASSED**, 1330 games, +513 -458 =359, **+14.4 +/- 10.9** |

A first 5x5 SPRT, stopped at 850 games (+15.1, LLR 2.22) to free the machine for E90's fit, was
run again from the start on the same seed. These were the first games on any size but 6x6 since
E39. On 6x6, 424M to 613M positions is about half a doubling, and E85 found the second half of
gens 13 and 14 worth 27, so +18 is in line. The 8-epoch network went in (then `src/net.h`), kept
as `external/nets/e89-8.h`; bench 683290. Twice the epochs leaned the right way but did not pass
and cost 7x7 and 8x8; it was to be asked again on more of gen 16, where it doubles a fit's time.

## E90: 6x6 from gens 15 and 16 alone

**Verdict:** Inconclusive, +11.1 +/- 10.8 at the cap of 2000 games against E89 at 8+0.08, LLR
2.03; not kept. **Area:** network, data.

The user asked whether 6x6's older generations still help, now that gens 15 and 16 come from much
stronger players. E89's frozen list with 6x6 gens 10, 11, 13 and 14 taken out, 167 of 20,775
listings, and nothing added (`external/build/e90/mklist.py`), was fitted from nothing by E89's
recipe at 8 epochs: 491,597,730 positions against 612,979,081, in 27 minutes. The other sizes
kept all their games. Held out against results, gens 15 and 16 were foretold 0.0025 and 0.0029
better (0.4479 / 0.4488 against 0.4504 / 0.4517), three times what E89's 16 epochs bought them;
the other sizes moved both ways by about 0.001. Against E89, 6x6, 8+0.08, [0, 10]: INCONCLUSIVE
at the cap, 2000 games, +629 -565 =806, +11.1 +/- 10.8, pairs [53, 229, 401, 235, 82], LLR 2.03.
Bench 599213 (`external/baselines/e90.exe`). Not kept: an SPRT that does not pass changes nothing.
It leans the same way as E89's 16 epochs, and further: the older 6x6 games cost the newest a
little, by held-out loss and by about 11 in play, as far as 2000 games can tell.

## E91: 128 filters a view, on gen 16 so far

**Verdict:** Stopped, 128 filters against 64 ended by the user at 316 games, +8.8 +/- 24.8 at
8+0.08, at 0.75 to 0.78 of the speed; not kept. **Area:** network.

The user asked for a larger network now that gen 16 brings far more games: 128 filters a view,
the most the engine's 32-bit bounds allow, for 64, both fitted by E89's recipe at 8 epochs on
E90's list and gen 16's 6x6 files home at 19:31. At 128 all held out went 0.450722 to 0.448710
and 6x6 gen 15 / 16 0.4463 / 0.4434 to 0.4438 / 0.4408, and the other sizes went worse but for
8x8 gen 16 (0.4966 against 0.4974). Not kept: 0.0025 on 6x6 at three quarters of the speed is a
marginal trade, and the other sizes lost ground; the trainer's change was left in
`external/build/e91/head`. The 64-filter control (bench 622682) beat E89 at 100,000 nodes a
move, PASSED at 930 games, +366 -288 =276, +29.2 +/- 17.6 (at 8+0.08 it was stopped at 390
games, +7.1 +/- 26.4, to free the card), and is what E92 to E98 are measured against
(`external/baselines/e91-64.exe`).

## E92: 16 epochs, and which size the filters serve

**Verdict:** Kept in part, the late join of 7x7 and 8x8 (`--join`) went into the trainer, its
network beating E89 by +36.6 +/- 20.2 on 6x6 and +90.6 +/- 33.1 on 7x7 at 100,000 nodes a move,
though E97's network, with decay, was the one staged; halved shares and 24 epochs did not.
**Area:** network.

The user gave eighteen hours to the training process with a list to try: this, and E93 to E98.
Unless said otherwise a fit read E91's list and seed and played E91's control at 100,000 nodes
a move, SPRT [0, 10], up to 2000 games, which a fit running beside it cannot change. Two pairs
with an 8+0.08 result, E89's 16 epochs against its 8 and E90 against E89, played again this way,
read +11.3 +/- 12.7 and +5.0 +/- 12.6 to the clock's +10.3 +/- 11.1 and +11.1 +/- 10.8. The
control fitted again at seed 1 led the first by +10.3 +/- 12.6 over 2000 games: a lead under
about 15 is still a seed's.

**Twice the epochs**, 7x7's and 8x8's shares halved to 0.165 and 0.1, beat the control on 6x6
(PASSED at 1242 games, +469 -384 =389, +23.8 +/- 15.5) and E89 on 5x5 (PASSED, +15.8 +/- 11.9)
but lost 7x7 to E89 (FAILED, -34.7 +/- 22.5), as E89's own 16 epochs had to its 8 (-30.4 +/-
21.5), where the control was level. 24 epochs lost to 16 (FAILED, -16.2 +/- 16.5). Refitting
only 7x7's and 8x8's own weights on frozen filters (`--freeze`) moved 7x7 gen 11 held out only
0.4599 to 0.4596: what 16 epochs spends is in the shared filters, spent on 6x6, which has thirty
times the games. **The big boards joining late** (`--join 7=9 --join 8=9`: 7x7 and 8x8 sit out
the first 8 of 16 epochs, then come in at their usual shares on filters 6x6 has shaped) beat E89
on 7x7, PASSED at 468 games, +277 -162 =29, +87.2 +/- 32.5, the largest step of the night, while
on 6x6 it was level with the control (-1.0 +/- 12.5) and 16 epochs beat it (PASSED, +20.4 +/-
14.0).

**The last list** (every gen 16 6x6 file home at 05:27, 711,393,066 positions to fit) took back
that first reading of a trade, on which a second set of filters for the big boards had been
drafted (`external/build/e99/two`). There 16 epochs with halved shares lost to the late join on
6x6 (FAILED, -11.6 +/- 14.6) and to E89 on 5x5 (FAILED, -11.1 +/- 14.5), the late join led 8
epochs (+5.4 +/- 11.9) and 8 epochs the control (+5.4 +/- 12.3), both at the cap, and 8 epochs
lost 7x7 to E89 (FAILED, -21.7 +/- 18.7). A pair of fits is one draw of the seed: twice the
epochs against the usual eight read +24, +11, -1, +5 and about -6 on 6x6 over the five pairs
there were then, some 7 in all, and no schedule owns more of it than another. What repeats is
on the big boards: as gen 16 grows, 6x6 takes more of every step, and the late join gains on
both lists.

**What E92 is**: the late join on the last list. Against E89 at 100,000 nodes a move it PASSED
on 6x6 (+36.6 +/- 20.2 at 658 games), 7x7 (+90.6 +/- 33.1) and 8x8 (+58.8 +/- 26.2) and reached
the cap on 5x5 (+5.6 +/- 10.3); at 8+0.08 6x6 PASSED [0, 10] at 328 games, +66.5 +/- 27.7,
ending early and reading high, and 7x7 and 5x5 PASSED [-20, 5]. Of the 6x6 gain most is the
games: the control's 29 over E89, and 5 for the last 100M positions. Bench 653037; the recipe
went into docs/DATA.md and `--join` into `src/nntrain.c`, but E97 added decay the same day and
its network was the one staged; the night's other options stayed in `external/build/e92/head`.
A loader fix went in beside it: a listing's held-out room fell from 3.7 MB, 97 GB over 26,352
listings that Windows charged in full, which beside a match failed the night's first five fits,
to 90 KB.

## E93: a longer window for the mean of the weights

**Verdict:** Inconclusive, the 20% window +3.0 +/- 11.5 against the control at the 2000-game
cap, 100,000 nodes a move; not kept. **Area:** network.

`--average 0.1,0.2,0.3` wrote, from one fit, a network for each window of the mean of the
weights, the last 10% of the steps being the control's (E37). The 20% window held out best,
0.450562 to the control's 0.450722 and 30%'s 0.450673, and reached the cap against it at 2000
games, +671 -654 =675, +3.0 +/- 11.5. Not kept: 0.0002 is a tenth of what a change that shows in
play has moved the loss by, and the games agree.

## E94: the older 6x6 generations at half weight, gen 16 at double

**Verdict:** Not kept, FAILED at 1912 games, -6.7 +/- 12.3 against the control at 100,000 nodes
a move. **Area:** network, data.

The user's mix: E91's list with 6x6 gens 10, 11, 13 and 14 back in at half weight (`--share` by
size and generation) and gen 16's 6x6 at double, 5 epochs for the control's 8 to keep the same
steps and shares. 6x6 gen 15 / 16 held out 0.4474 / 0.4443 to the control's 0.4463 / 0.4434,
though gen 16 was seen ten times for the control's eight, and it lost a little in play, +651
-688 =573. With E90 this was the second time the older 6x6 games cost the newest, and gens 15
and 16 alone stayed the 6x6 list.

## E95: the end of the game weighted up, and then the opening

**Verdict:** Not kept, the end weighted up FAILED at 604 games, -36.4 +/- 22.7 against the
control at 100,000 nodes a move; the opening weighted up a lean, +9.6 +/- 12.6 at the cap.
**Area:** network.

E61 found the network trailing the search most in the last bucket, so `--weigh 2,1.857,...,1`
counted a position for more the nearer the end, which moves the filters toward the buckets it
favours. 6x6 held out worse in every bucket, the favoured ones among them, and it FAILED, +183
-246 =175: the clearest loss of the night, more than a seed. The network does trail the search
most at the end, but that is where the search needs it least. The mirror, 2 in the opening and
1 in the last bucket, led the control by 10 (+9.6 +/- 12.6 at the 2000-game cap), what the
control fitted at seed 1 led it by: a lean and no more. Both stayed in `external/build/e92/head`
as `--weigh`.

## E96: lambda by phase

**Verdict:** Not kept, on 6x6 at 100,000 nodes a move PASSED at +19.3 +/- 13.6 against the
control at seed 0 but level with the control at seed 1 (+2.1 +/- 12.2), and refitted on E92's
recipe +7.1 +/- 11.8 against E92. **Area:** network.

The target blends the search's score, `lambda` 0.7, with the game's result. Early scores carry
the bias of the network that made them, while the result's noise averages away over 600M
positions, so `--tilt` moved `lambda` by +0.108 in the last bucket down to -0.092 in the
opening, its mean over 6x6 still 0.7; that it then holds out nearer the results says nothing
(E39). On 6x6 it PASSED against the control at 1548 games, +572 -486 =490, +19.3 +/- 13.6, but
was level (+2.1 +/- 12.2 at the cap) with the control fitted at seed 1, which beat the seed 0
control by 10, and E92's recipe tilted led E92 by +7.1 +/- 11.8 at the cap. On 7x7 the first
fit FAILED against the control, -55.0 +/- 27.7, and the second was level with E92, a fit's
swing. Not kept: +19, +2 and +7 lean the right way and no more, and asked again it wants two
fits a side.

## E97: decay on the filters

**Verdict:** Kept, decay 0.01 on E92's recipe beat E92 by +29.4 +/- 17.7 at 100,000 nodes a
move (960 games) and E89 by +79.5 +/- 30.6 at 8+0.08 (298 games). **Area:** network.

`--decay d` shrinks every filter weight by the rate times `d` at each step, so a row few
positions reach, which nothing else pulls back toward zero, fades unless the loss holds it up;
the heads are left alone. On E91's list at 8 epochs, 0.01 held out better in every size and
every bucket, by 0.0013 on 6x6, four times what two seeds differ by, and at 100,000 nodes a move
PASSED against the control at 1924 games, +721 -632 =571, +16.1 +/- 12.0, but reached the cap
at +6.9 +/- 12.1 against the control fitted at seed 1; 0.001 was stopped at 538 games to play
0.01 (+3.2 +/- 23.4). The second pair, E92's recipe with `--decay 0.01` on the last list against
E92, held out the same 0.0013 better on 6x6 and PASSED at 960 games, +375 -294 =291, +29.4 +/-
17.7, and read +139.0 +/- 41.0 on 7x7 at 300 games before the user set the other sizes aside
until syntaks was beaten; against E89 at 8+0.08 it PASSED at 298 games, +129 -62 =107, +79.5
+/- 30.6, ending early and reading high, as E92's +66.5 did. Kept on the same 0.0013 from both
pairs and the three matches of 0.01 at 100,000 nodes on the same side of level, two of them
passes: the second pair's network went into the engine (`src/net.h` at the time), bench 631025,
and `--decay` into `src/nntrain.c`.

Decay 0.03 held out 0.0004 better again on 6x6, a seed's worth, but its network, 8 epochs on
the shorter list, lost to the one kept (FAILED at 666 games, -31.4 +/- 21.5), which says the
kept network was the best there was, not which decay is; 0.03 in the kept recipe was the next
fit to ask, with a second pair before it is believed.

## E98: the head's first layer, 16 units to 32

**Verdict:** Inconclusive, +8.2 +/- 12.2 against the control at the 2000-game cap, 100,000
nodes a move, at 0.86 to 0.87 of the speed; not kept. **Area:** network.

The user asked whether the head wants more layers; the narrowest is the first, where 128 pools
feed 16 units. `NN_L2` 32 held out 0.4460 / 0.4430 on 6x6 gen 15 / 16 to the control's 0.4463 /
0.4434, with 5x5 and 7x7 worse, and reached the cap against the control at 2000 games, +733 -686
=581, +8.2 +/- 12.2. Bench 935109, at 0.86 to 0.87 of the control's speed (1.89M nps to 2.20M,
the best of ten runs each on the machine alone). Not kept: 0.0004 on 6x6 is what two seeds of
one recipe differ by, the lean of 8 is a seed's too, and a clock would take an eighth of the
speed off that. A third layer was to follow only if the second paid.

## E100: the prior on gen 16, and where it starts

**Verdict:** Not kept, at 8+0.08 a light order at depths 1-2 read -6.1 +/- 22.4 (400 games,
stopped) and the prior from depth 1 -15.5 +/- 26.2 (314, stopped) and from depth 5 -28.7 +/-
25.6 (400); the prior stayed from depth 3. **Area:** prior, search.

The user's direction on 2026-11-17, with gen 16 stopped for it: the prior, then the search, then
a tune. Matches are the tune build against itself at its defaults (`external/build/e100`). The
prior, fitted on gens 10 and 11, was not stale: a refit on a sixteenth of gen 16 took 0.015 off
its 2.8731 held out, where E65 took 0.045 out and played the same, and was not played; nor
short of games, as the refit's loss on what it fitted, 2.8559, is its held-out loss. Counters
over 199 positions of E97's games at 500,000 nodes gave the evaluation 33.0% of the search's
time and the prior's lists at depth 3 and up 18.5%, nearly all of it scoring the moves. Two
lists in three are at nodes where every move fails low, and four in five of those end in
move-count pruning, which at depth 1 searches 4 moves of 86: there the order chooses the moves
rather than sorting them. The null move from depth 4 never cut at depths 4 and 5.

At 200,000 nodes a move, where its cost does not count, the prior from depth 1 against depth 3
read +47.2 +/- 30.4 over 274 games and from depth 2 +5.7 +/- 27.8 over 306, both stopped by
hand. A light order for depths 1 and 2, a table of 909 cells over facts such a node works out
anyway and the last two moves, fitted like the prior, picks the search's move 15.8% of the time
held out without the history, to 7.5% for the six tuned terms by hand and 21.0% for the prior;
in the tree it ended 42.6% to 43.2% of depth-1 lists in a cut, to 40.9% by hand and 44.5% for
the prior, and costs what the order by hand costs.

| On the clock, 8+0.08 | Games | Result |
|---|---|---|
| The light table at depth 1-2, weight 5, and the prior on its first 8 from depth 3 | 150, stopped | +36 -41 =73, -11.6 +/- 34.9 |
| The light table at depth 1-2, weight 12 | 400, stopped | +94 -101 =205, -6.1 +/- 22.4 |
| The prior from depth 1, the order by hand gone | 314, stopped | +82 -96 =136, -15.5 +/- 26.2 |
| The prior from depth 5 | 400 | +102 -135 =163, -28.7 +/- 25.6 |

The light table finds more cuts and plays level: E62 and E65 again, a better guess at the move
is not a better order in the tree, and the six terms by hand were set by the tuner in games.
From depth 5 the prior reaches a depth in the same nodes 14% sooner and loses 29, so it earns
its sixth of the search at depths 3 and 4; from depth 1 it gains at equal nodes, and a fifth of
the speed takes more than that back. Depth 3 stayed: the prior is worth having at every depth
and is kept out of depths 1 and 2 by what a move costs to score. E103 took that up.

## E101: two changes to the search's shape

**Verdict:** Not kept, a 400-game triage at 8+0.08: `SingularDouble=60` level (-3.5 +/- 22.0
and +6.9 +/- 25.5) and `LmrFloor=0` -22.6 +/- 22.8; no SPRT reached. **Area:** search.

Two knobs beyond E80's fifteen reductions and reverse futility tests, in
`external/build/e100/sing` (bench 631025 at its defaults), each played 400 games at 8+0.08
against its defaults. A second ply of singular extension when the others fall 60 further short
(`SingularDouble=60`) read level in two runs that were one started twice by mistake, each under
twice the load; by E100's counters the singular search already extends 40% of the nodes it
tries. Letting reduced moves fall to the leaf search (`LmrFloor=0`) read +94 -120 =186, -22.6
+/- 22.8: reduced moves are searched again 0.4% to 1.7% of the time, which reads as room to
reduce more, and one more ply at the bottom loses 23, E80 again. Built and not played, the
machine going to the tune: `SingularNegative` and `SingularCutNode` (a ply off a table move that
is not singular) and `IirDepth` (a ply off a node expected to cut that has no table move).

## E102: SPSA over every tunable, the clock's with them

**Verdict:** Kept, +22.3 +/- 11.2 over 1640 games at 8+0.08 [0, 5] against the values it started
from. **Area:** tuning, rivals.

`tools/tune.py` played 10,000 pairs at 8+0.08 over all 55 tunables, the clock's twelve in for the
first time since E73, in 14 h 18 m from 2026-11-17 (`external/build/e100/tune.sh`). It started from
E72's values, with the correction's five as E82 set them, though the network had gained some 290
in self-play since. 42 values moved a whole step and 13 rounded back. Three trends ran on for a
third tune: the leaf search a ply shorter (4, 3, 2, then 1), the reductions' base lower (50, 39,
25, then 19) and history's limit too (16384, 12966, 8716, then 6300); reverse futility reached two
plies deeper, the prior started a ply later at depth 4, and the clock took more time a move. The
SPRT, the same tune build on both sides: PASSED, +491 -386 =763, pairs [34, 174, 304, 269, 39].
Kept, bench 1009458. It held at 30+0.3 in E107, +34.2 +/- 18.6. The gains in self-play since E87
then came to some 120 on the clock: E89's 18, E97's 79.5 and this 22.

**Against syntaks** (e282ebb) at 8+0.08 on E87's 1000 openings, 2026-11-18: +290 -443 =267,
-54 [-72, -36], pairs [94, 117, 170, 86, 33], where E87 had read -136 [-156, -118], not rerun
beside it; paired with E87's games opening by opening, +83 [+61, +104]. It was the first build
within 100 of syntaks, the gains since E87 showing there at about two thirds of their size in
self-play.

**At 60+1**, Hash 256 MB each, on seed 1's 250 openings: +36 -319 =145, -222.9 +/- 27.0, pairs
[99, 94, 49, 7, 1], -173 [-223, -129] against 8+0.08 paired opening by opening. The flats
decide it: 230 of the 319 losses came on the count, to 142 at 8+0.08. The games turned early and
not for want of clock: syntaks's own score had it a flat or more ahead in 60% of games at move 35,
while Yapper had the more time left at moves 15 and 25. In the middlegame Yapper reached depth 16.8
to syntaks's 19.3 (12.6 to 14.1 at 8+0.08): eight times the time bought it 4.2 plies to syntaks's
5.2, a ply on the clock costing 1.65 times the last to its 1.48. The tune was not the cause (E107).

## E103: the prior's moves cheaper to score

**Verdict:** Kept, 4.8% faster at the same nodes with bench 631025 unchanged, measured beside the
tune. **Area:** speed, prior.

A pure speedup of `policy.c`, every logit the same, after E100 found the prior kept from depths 1
and 2 by what a move costs to score. On a harness that checksums every logit
(`external/build/e100/polbench.inc`), beside the tune, a move cost 137 to 153 cycles as it was,
132 to 143 with the dot product written as vectors (`__builtin_convertvector`; inlined, it had
become 22 scalar multiplies), then 119 to 127 with a placement's rows in eight fixed slots read
without a branch. The same devices on spreads measured nothing and were not kept. Bench 631025
from clang, gcc, `make release` and `make TUNE=on`. The same nodes on 90 positions at 300,000
nodes took 20.00 s against 20.96, 4.8% faster; bench 1,656,298 nps against 1,573,334, 5.3%. Not
done at the time: the speed with the machine alone, and whether a prior this much cheaper pays
from depth 2.

## E104: a prior of filters on the value network's tokens

**Verdict:** Not kept, +7.5 +/- 11.1 over 2,000 games against policy.c at 200,000 nodes, and no
clocked match played. **Area:** prior.

A prior read off the value network's tokens at policy.c's cost, where E61 and E62's feature map had
reached 28.3% top 1 at seven times it. `pfilter.c`: 16 filters laid in eight orientations from each
side (256 units), a move scored by the position it leaves (`pf_changes()`) and weighed by output
weights the value network's 128 pools set; a head with a hidden layer of 16, written first, cost
155 of a move's 300 cycles. The filters cost 147 to 164 cycles a move and 1,450 to 1,550 a node,
to policy.c's 122 to 158 and 650 to 900. Fitted on the GPU (`yapper pffit`), the engine reading
what was fitted within 0.001 to 0.009, held out from gen 16: policy.c 2.8685 and 21.00% top 1; the
filters 2.8311 on a sixteenth of gen 16, 2.7513 on an eighth and 2.6900 and 24.83% on all of it; a
mix with a third of policy.c's logit 2.5822 and 26.73%. The eighth's fit cut on the first move at
59.5% of nodes to policy.c's 55.0%, yet nodes to depth 12 came out 3.4% to 7.8% more, as E62 found
of a better root predictor.

At 200,000 nodes against policy.c, 400 games each, four at once at idle priority beside E102's
tune: the eighth's fit from depth 3 +6.1 +/- 25.5; all of gen 16's from depth 3 +3.5 +/- 25.1, and
from depth 1 with the order by hand gone +3.5 +/- 24.5; the mix from depth 3 +6.1 +/- 23.8 and
from depth 1 +18.3 +/- 24.9 (depth 1 against policy.c from depth 1). Together +7.5 +/- 11.1, and
the clock takes some back: the filters' lists cost a fifth more, the mix costs both priors, and
policy.c from depth 1 lost 15.5 on the clock to the depth 3 then played (E100; E102 moved it to
depth 4). Not kept. Four priors, from E51's 14% top 1 to these at 25% and the mix at 27%, played
alike once history was there. Work in `external/build/e104`.

## E105: a ply off a table move that is not singular

**Verdict:** Inconclusive, `SingularNegative=1` read +5.4 +/- 10.3 over 2000 games at 8+0.08
[0, 10] on E102's values, at the cap; not kept. **Area:** search.

E101's three knobs were screened at fixed nodes beside E102's tune, the tune build of
`external/build/e100/sing` against itself, 400 games a sample, four at once at idle priority.
`SingularNegative=1`, a ply off a table move that is not the only one to reach the singular bound
but whose score clears beta, read +22.6 +/- 18.5 over two samples at 200,000 nodes and
+7.4 +/- 17.3 over two at 400,000; two plies read +23.5 +/- 17.3 at 200,000 and -4.3 at 400,000.
The same ply at nodes expected to cut (`SingularCutNode=1`) read +8.7 +/- 24.1, IIR from depth 4
+10.4 +/- 14.5 over three samples against two bases, and IIR from depth 6 -6.1 +/- 23.4; neither
the cut-node ply nor IIR from depth 4 added to the negative extension. The clocked SPRT on E102's
values (bench 925847): INCONCLUSIVE at the cap, +556 -525 =919, pairs [44, 254, 387, 257, 58],
LLR +0.14. Not kept: on the clock it read as the screens at 400,000 nodes did, the ply saved worth
less the deeper the search, and 8+0.08 reaches depth 12.6 on average to 11.6 at 200,000 nodes and
13.0 at 400,000. Work in `external/build/e105`.

## E106: the filters' prior made narrow, to cost less than policy.c

**Verdict:** Stopped, not pursued: the cheapest shape that reads as well as policy.c costs about
policy.c's cost in all, and no match was played. **Area:** prior.

Accuracy past policy.c's had not played since E51, so narrower shapes of E104's prior were tried,
on three switches: eight orientations pooled or one, both views or the mover's alone, output
weights set by the value pools or fixed. Held out in the engine on all of gen 16, against
policy.c's 2.8685 and E104's 2.6900 at 1.10 to 1.14 of policy.c's cost a move: 16 filters in 8
orientations from the mover's view (16 x 8) 2.7290 at about 1.0; 8 x 8 from both views 2.8181 on
the GPU at about 1.0; 8 x 8 from the mover's view 2.8909 at 0.75 to 0.92, and 3.0745 without the
gate; 32 filters in one orientation 2.9130 at about 0.9. The orientations matter most, one reading
3.10 to eight's 2.92 after an epoch, and width costs next to nothing once cached: of about 105
cycles a move at 16 filters in one orientation, about 40 were the table's misses. A fault was
found: the engine read the gated narrow shapes 0.035 to 0.10 worse than the GPU had fitted them, a
node's output weight held to 16 in the engine and to nothing on the GPU; at 64 in both, 16 x 8
reads 2.7290 to the GPU's 2.7287, and E104's own fit lost at most its 0.008 (E104 gives 0.001 to
0.009). Not pursued: the floor is a move's 1.5 rows from a table too big to stay in cache and
working out what the move leaves, not the width, and 16 x 8, 0.14 better than policy.c at about its
cost, is E104's case again. Work in `external/build/e106`.

## E107: E102's tune at a long control

**Verdict:** Measurement, E102 led its start values by +34.2 +/- 18.6 over 500 games at 30+0.3,
and those values did no better against syntaks at 60+1. **Area:** tuning, rivals.

Did a tune fitted to 8+0.08 cost E102 some of the 173 it lost against syntaks from 8+0.08 to 60+1?
E102 (e282ebb) played the values it started from, 4cc0ad0's `src/tune.h` on the same source
(`external/baselines/e102-old.exe`), at 30+0.3, Hash 128 MB each: +146 -97 =257, pairs [2, 51,
108, 74, 15]. The tune held at four times the clock, to +22.3 in E102's SPRT at 8+0.08, the two
inside each other's error. The start values then played syntaks at 60+1 as E102 had, replayed
from the start after Windows Update restarted the machine 44 games in: +25 -329 =146,
-245.2 +/- 28.0, pairs [105, 105, 29, 11, 0], to E102's -222.9 +/- 27.0, E102 ahead by
+22 [-14, +55] pair by pair. They lose as E102 does, 227 of their 329 losses on the flat count to
E102's 230 of 319. So the tune did not cost E102 its long games: the 173 is the search's, a ply
costing Yapper more than it costs syntaks (E102). `external/build/e107/run.sh`.

## E108: the rest of gen 16, and where a deep search's nodes go

**Verdict:** Inconclusive, the fit on all of gen 16 read +6.9 +/- 10.6 against E102 over 2000
games at 8+0.08 [0, 10], at the cap, and was not kept then; its 6x6 network went in the next day,
E121. **Area:** network, search.

Two things the user asked for on 2026-11-19; gen 17 was to start if the first gained 10 or more.
**All of gen 16**: the 7,408 files written after 05:27 on 2026-11-17 had never been fitted, E97's
list holding 465.7M of gen 16's 655.9M scored positions. E97's recipe on the whole list fitted
865,885,221 positions where E97 had 711,393,066; bench 870926. The SPRT against E102:
+590 -550 =860, pairs [58, 227, 392, 263, 60], LLR 0.67. At E85's rate, +27 for a doubling, a
fifth more data would be worth about 8, so this reads as the rate holding rather than the data
running out; fits of one recipe differ by 10 to 20 (E92), so it bounds the gain rather than
measuring it. Not kept: E102's network stayed and gen 17 did not start. Its 6x6 network went in
the next day on two more readings, E121.

**Where a deep search's nodes go**, past the depth 12 where E80's counts stopped: the engine then
at HEAD with counters added (bench 1009458) searched 109 positions of E107's self-play afresh to
depth 20. A ply costs 1.78 times the last from depth 12 to 20, with a fresh table and no clock,
and no part of the tree comes apart deeper down. From depth 10 to 20 the share under a third or
later reply to a road climbs from 24.0% to 45.7%, and under a reduced move searched again in full
from 14.4% to 30.0%; the rest holds still. Nodes with a road to answer are 3.4% of nodes and
search 9 to 11 replies each, none reduced, where E80, at depth 12, had judged such replies too few
to reduce first. The null move works 0.2% of its tries at depth 10 and 7.9% at 20, and two cutoffs
in three come on the first move at every depth. E109 tries reducing the late road replies. Work in
`external/build/e108`.

## E109: late replies to a road a ply shallower

**Verdict:** Kept, +15.1 +/- 11.4 over 1446 games at 30+0.3 against E102. **Area:** search.

From the third reply on, a node with a road to answer searches its replies a ply shallower
(`AnswerFrom` 3, `AnswerReduce` 1), never at the root, and a reply that beats alpha is searched
again in full, after E108 found those subtrees growing from 24% of the tree at depth 10 to 46% at
20. On E108's positions (110 positions, 109 from depth 17) nodes to depth 19 fell to 0.848 of the
old count, about 7% saved at the depth 8+0.08 reaches and 11% to 15% at 60+1's, so it was played
at 30+0.3, Hash 128 MB each: +379 -316 =751, pairs [24, 158, 306, 201, 34], PASSED on [0, 10] in
4 h 20 m. Kept, bench 1025277. Neither value was tuned, and it was not played at 8+0.08, where it
saves half as much. `external/build/e109/patch.py`.

## E110: late road replies two plies shallower

**Verdict:** Stopped, -4.1 +/- 17.6 at 600 games at 30+0.3 against E109's one ply, LLR -1.11.
**Area:** search.

`AnswerReduce` 2 against E109's 1, one `make TUNE=on` build of E109 on both sides
(`external/build/e110`), was stopped by hand at 600 games, +143 -150 =307, pairs [13, 71, 140,
62, 14]. It was not heading for a pass, and the slot went to the search changes that followed. Not
kept.

## E111: where a node's time goes

**Verdict:** Measurement, the network took 35.1% of a node's time and road ends worked out from
scratch 11.1%. **Area:** speed, search.

A timing copy of E109 (`external/build/e111/prof`, rdtsc around each function) on E108's 110 deep
positions to depth 15, 220M nodes at 2,507 cycles a node with the counting on: the network
(`node_eval`) 35.1%, of which bringing the accumulator up to date 20.3% and the head 10.4%; the
prior 16.1%; the leaf search 14.6%, overlapping the rest; both sides' road ends
(`board_road_ends`) 11.1% at 1.64 calls a node; `pick_next` 6.3%, `movegen_road_spread` 5.4%,
make, unmake and the outcome 5.9%. Road ends could be carried move by move, a pure speedup of up
to a tenth; not built then, as the search's shape came first.

## E112: ProbCut again, from depth 7, at a longer control

**Verdict:** Kept, +34.4 +/- 19.1 over 486 games at 30+0.3 against E109. **Area:** search.

E75 and E78's ProbCut: off the PV, with no road to answer and the evaluation at or above beta, the
node is first searched `ProbcutReduction` 4 plies shallower at beta + `ProbcutMargin` 100 and
returns that less the margin if it holds. From depth 5 it had read -0.6 +/- 15.1 and from depth 7,
on E77, +5.7 +/- 11.2 at the cap, both at 8+0.08, where a search reaches depth 10 or 11 (E105
gives 12.6 on average) and the cut has little to cut. With E107 to E109 pointing at the long clock
and the tree past depth 12, E78's patch from depth 7 went onto E109 at 30+0.3. Nodes to depth 15
fell to 0.691 of the old count, the saving growing by about 7% a ply past depth 11, more than any
change measured this way. The SPRT, Hash 128 MB each: +139 -91 =256, pairs [6, 42, 105, 78, 12],
PASSED on [0, 10]. Kept with E78's values, none tuned, bench 1156007. What was dead at 8+0.08
passed at 30+0.3: a cut whose saving grows with depth has to be played where the depth is.

## E113: what the prior's probability says about a late move

**Verdict:** Measurement, dropping every move the prior puts under 0.1% would save 2% to 3% of the
tree; the cut, `PriorDrop`, was written and not played. **Area:** prior, search.

To see whether moves the prior all but rules out could be cut, a counting copy of E109
(`external/build/e113/diag`) recorded every move after the first at nodes with a prior, on E108's
positions to depth 13 (183M nodes). Over depth, node kind and place in the list, the prior's
probability lifts the chance of beating alpha in full 4.13 times at 30%+ and 0.41 times under
0.1%, and between 0.3% and 10% barely beats the place. Moves under 0.1% are 79% of what move-count
pruning drops and 5.6% of its misses, those at 1% and over 4% and 45%, but a move under 0.1% costs
about a node. Pruning by the prior's mass searched before a move would save about 2%, the nodes
being in the first moves. Re-searches, to depth 15: a reduced move that beats alpha and is searched
again in full is 30% of the tree, and the full search holds 68% of the time; after a win by 10 or
less it holds 46% of the time, on 11.5% of the tree, by 11 to 40 51% on 7.9%, and by more than 120
91% on 3.1%. The narrow wins are a fifth of the tree and a coin toss, which is E114. A cut that
drops whole nodes, as ProbCut does, is where depth is.

## E114: a re-search after a narrow win a ply shorter

**Verdict:** Not kept, -7.6 +/- 12.8 over 1046 games at 30+0.3 against E112, FAILED on [0, 10].
**Area:** search.

A reduced move that beat alpha by `ReShallowMargin` 25 or less was searched again a ply short of
full, and with a reduction of one the reduced result stood (`external/build/e114/patch.py`), on
E112, bench 1153657. Nodes to depth 15 fell to 0.911 of E112's, and to 0.902 of E109's without
ProbCut. The SPRT: +226 -249 =571, pairs [20, 127, 249, 110, 17], FAILED. Fewer nodes to a depth
is not the measure: ProbCut saved 31% and gained 34, this saved 9% and lost 8. A narrow win that
holds in full is a move about to become best, and searching it short was the wrong place to save.

## E115: how well the shallow search foretells the node, by depth and margin

**Verdict:** Measurement, from depth 6 ProbCut's cut is as right as from 7 (99.1% against 98.9%)
and depth 5 errs twice as often, on 110 positions to depth 13. **Area:** search.

A counting copy of E112 (`external/build/e115/diag`) searched one node in eight of those ProbCut
could try from depth 5 first 4 plies shallower at beta + m, for m from 0 to 300: 110 positions to
depth 13, 54.6M nodes. With the evaluation at beta or above, the real search agreed with the cut
97.7% of the time at depth 5 (16.9 wrong cuts per 1000 tries), 99.1% at 6 (6.1), 98.9% at 7 (8.2)
and 99.3% to 99.9% at 8 to 10: from depth 6 it is as right as from 7, hence E116. No narrower
margin deeper: at 75 it saves 1.6% to 1.7% more of the tree at depths 8 and 9, but its errors at 9
go from 0.5 to 4.6 per 1000. It errs at nodes expected to fail low, wrong 27% of the times it holds
there at depth 7: 2% of the nodes its cuts save, a sixth of its wrong cuts. At cut nodes it is
right 99.1%, and with the evaluation up to 100 under beta, 92.7% to 97% up to depth 8.

## E116: ProbCut from depth 6

**Verdict:** Not kept, -2.7 +/- 10.0 over 1656 games at 30+0.3 against E112, SPRT [0, 10]
FAILED. **Area:** search.

`ProbcutDepth` 6 on E112 (bench 952302, `external/build/e116`), as right per try as depth 7 by
E115's count, took 15% fewer nodes to depth 15 (0.853 of E112's) yet played level: +368 -381 =907,
pairs [30, 189, 398, 186, 25]. Below depth 7 the shallow search is 2 plies, nearly the evaluation,
and agreeing with the deep search 99% of the time did not make up for what the other 1% decide.
Depth 7, where E112 put it, stays.

## E117: ProbCut only at nodes expected to cut

**Verdict:** Stopped, +5.6 +/- 20.4 at 434 games at 30+0.3 against E112, ended by hand undecided.
**Area:** search.

After E115 found the cut wrong 27% of the time at nodes expected to fail low, E117 tried it only at
cut nodes (`external/build/e117/patch.py`, bench 1120391), at 0.954 of E112's nodes to depth 15.
SPRT [0, 10]: LLR about +0.1 at 434 games, having read -6.7 at 258 and +6.8 at 410. Stopped by
hand when the day turned to the networks; not kept, and it could be played again as it was.

E118, a late move that leaves a road to finish reduced a ply less (E80's `threat`, +6.8 +/- 11.4 at
8+0.08), was built on E112 (`external/build/e118`, bench 973916, 1.09 times the nodes to depth 15)
and not played.

## E119: a network for each size, of one shape, and only the size in play loaded

**Verdict:** Kept, nothing plays differently (bench 1156007) and memory after a search fell from
150.9 MB to 54.5 MB on 6x6 and 72.7 MB on 8x8. **Area:** network.

The user's call, 2026-11-20: the other sizes pull on the filters 6x6 plays by, so each size got
weights of its own in the shared shape, only the size in play loaded. E39's -6.4 +/- 13.6 for 6x6's
own network came from an engine some 600 Elo further behind syntaks, and the user did not take it
as the answer then. `src/net.h` became `src/net3.h` to `src/net8.h`, each its size's part of the
old 8x8 grid; a size's table was built when a game or search of that size began and the others
freed (`nn_select()`), and `nntrain` wrote a header for each size its games had. The split was made
by `external/build/e119/split.py` from E97's `net.h`. Bench 1156007 from `make`, `make release`,
`make TUNE=on` and `ARCH=generic`, selftest clean, and 6027 random positions from 3x3 to 8x8
scored alike by old and new. Memory after `teinewgame` and a search to depth 8 with Hash 16 fell
from 150.9 MB on either size, as the old build made all six tables at start, to 54.5 MB on 6x6 and
72.7 MB on 8x8.

## E120: 6x6's network fitted on 6x6's games alone

**Verdict:** Not kept, two seeds level with E119 at 100,000 nodes a move (+0.9 +/- 11.8 and
-1.2 +/- 11.8, 2000 games each), about 6 below the shared fit of the same games. **Area:** network.

E119's premise put to a match: 6x6's network fitted on every 6x6 file of gens 15 and 16 in E108's
list and no other size's, 771,027,275 positions where E108's shared fit had 865,885,221, by E97's
options, seeds 0 and 1 (`external/build/e120/plan.sh`); both held out a little worse than E108's
shared fit. With only `net6.h` swapped into E119's tree, at 100,000 nodes a move, SPRT [0, 10],
seed 0 read +0.9 +/- 11.8 and seed 1 -1.2 +/- 11.8 against E119, inconclusive, and seed 0
-21.9 +/- 18.6 against E108's network over 890 games, FAILED. E108's network, played to read
that, read +6.4 +/- 12.1 against E119 over 2000, inconclusive, where E108 had read +6.9 against
E102 on the clock: most of the 22 was an SPRT stopping on a low run, and fitted alone, 6x6 plays as
E119's network does, about 6 below the shared fit, E39's -6.4 again on five times the positions.
The other sizes cost 6x6 nothing a match can find; if they help, it is as more positions on the
filters or the 11% more steps an epoch they bring, which this does not tell apart. E119's network
stayed, separate weights keeping its memory saving and the freedom to fit a big board for itself.

## E121: E108's 6x6 network in E119's tree

**Verdict:** Kept, +8.0 +/- 10.8 over 2000 games at 8+0.08 against E119, inconclusive; the user
kept it on three readings together. **Area:** network.

The best 6x6 network then to hand was E108's, so its `net6.h` alone went into E119's tree, every
other size E97's (`external/baselines/e121.exe`, bench 1040418), and played E119 at 8+0.08, SPRT
[0, 10]: +585 -539 =876, pairs [62, 228, 380, 262, 68], LLR 0.98, inconclusive at the cap. With +6.9
against E102 on the clock (E108) and +6.4 at 100,000 nodes (E120), three readings of one network
read about +7 +/- 6 over 6000 games. No one SPRT passed, so the rule would have left it out; the
user kept it on the three together, as marginally better.

## E122: E121 against gen 16's player, at the nodes datagen plays

**Verdict:** Measurement, E121 reads +47.2 +/- 19.1 over 1000 games against E87 at 20,000 nodes a
move. **Area:** data.

The user asked, as a case for gen 17, how far the engine had come at datagen's count: E121 against
E87, which played all of gen 16 (bench 852343), at 20,000 nodes a move: +459 -324 =217,
pairs [55, 64, 173, 107, 101]. Gen 16 started on E87 being about 170 above E82. Most of the
search's gains since passed on clocks reaching depth 10 or more, where 20,000 nodes ends at depth
7 on 99 of 159 positions and at 6 to 9 on the rest, so the networks carry most of these 47 (E123:
played by `go nodes`, this measured a search a ply shallower than datagen's).

## E123: a search tuned for datagen's budget

**Verdict:** Kept, as datagen's player only: the candidate PASSED at +37.6 +/- 20.4 over 714 games
at 20,000 soft nodes, and its build `yapper-dg.exe` played gen 17. **Area:** tuning, data.

The user's idea, 2026-11-20: tune the search at datagen's budget for gen 17's games alone, keeping
the shipped engine's tune. A datagen search begins no iteration past its budget and is cut off at
4 times it, where `go nodes` stops where it is: on 400 of gen 16's positions
(`external/build/e123/budget.py`), E121 reached depth 7.88 at `go softnodes 20000` and 6.91 at
`go nodes 20000`, so E122 measured a search a ply shallower. `go softnodes <n>` went into TEI,
match.py and tune.py, with bench 1040418 and 20 datagen games byte for byte as before.

SPSA over 47 tunables, all but the clock's 12 and `PriorDepth`, since equal nodes cannot see what
a move costs to score (E100's prior read +47 at equal nodes and -15 on the clock): 20,000 pairs at
20,000 soft nodes (`external/build/e123/tune.sh`). It stopped once, at pair 1520, when Windows
refused to swap in the state file, and was resumed; tune.py was made to retry that swap. 42 of the
47 would change, among the largest `ProbcutDepth` 7 to 9, `NmpDepth` 4 to 6, `LmrBase` 19 to 26 and
`AspirationWindow` 21 to 46 (`python tools/tune.py --name e123-dg --report`), for depth 7.88 to
8.64 at 10% more time a move. Against the start values at 20,000 soft nodes, [0, 10]: +290 -213
=211, +37.6 +/- 20.4, pairs [28, 60, 125, 95, 49], PASSED.

The candidate's 42 lines in a copy of the tree made `yapper-dg.exe` (`external/build/e123/dgsrc`,
bench 792113), which took 19% more time a datagen game than E121's values, 11% more than gen 16's
own cost. Against E87 rebuilt with `go softnodes` (bench 852343), at 20,000 soft nodes over 1000
games, it read +510 -242 =248, +95.4 +/- 19.1, pairs [30, 59, 150, 135, 126], where E122 read
+47.2 at `go nodes`; the SPRT puts about 38 of the difference on the tune.

Gen 17 started the same night on this build, eight Hetzner CPX62 at 66 rounds of 30,500 games (a
round was 30,544 from E124's second mix on). The user ended it on 2026-11-22: 421 rounds of the 528
planned, 12,858,400 games, 905.2M scored positions, 478 games of the last rounds clean through
takref; 360.7 server-hours, $75.14.

## E124: quirky starts, six kinds self-play would never reach

**Verdict:** Data, six kinds of quirky start joined gen 17 as a second mix at 1,024 games a kind a
round, to be judged after gen 17. **Area:** data.

The user's idea, 2026-11-20: starts self-play would never reach, many kinds together, to widen what
the network sees, since tall stacks, walls, uneven reserves and road races came only where the
engine's own play led; E81, where tree positions left the evaluation's spread where it was, made
it a match's to judge, not a loss's. `external/build/e124/quirky.c` writes six kinds as books of
legal moves from the empty board, so the data format is unchanged: stacks, reserves (one side
placing while the other spreads onto its stones), walls, caps, roads and regions, of 8 to 40
plies. 6,000 lines and 960 datagen games from them replayed clean through takref. In 160 datagen
games a kind they start at plies 15.7 to 25.7 against gen 16 self's 9.4; stacks reach a tallest
stack of 3.54 to self's 1.08, walls 4.04 walls to 0.48. The first reserves book rejected 25,727
starts for 40 games, a placer far ahead on flats being a start the search calls won; fixed, 38.7
a game. They went into gen 17 as a second mix (`external/data/gen17/mkplans2.py`) at 1,024 games a
kind, a round 30,544 games. The plan was one fit with the kinds and one without, then an SPRT,
twice over, since one pair of fits is one seed (E134 judged the kinds on held-out games instead,
and kept all six).

## E125: the shape of the clock, spending early and spending late

**Verdict:** Not kept, spending early read -6.0 +/- 11.9 over 1108 games and spending late
-12.3 +/- 14.5 over 734, both FAILED at 30+0.3. **Area:** clock.

In E102's 500 games against syntaks at 60+1 syntaks spent early (5.9 s a move at move 3, 1.6 from
move 30) and Yapper late (2.6 at move 30), yet Yapper's clock did not lose those games: it had a
median 42 s left at the turn to syntaks's 38, and its late seconds went to lost games. Its
moves-left guess runs 5 to 8 moves short in the middle game, and E73's tune barely moved it, so
the shape had never been tested. The user: one SPRT a hypothesis, then an SPSA if one paid. One
`make TUNE=on` build (bench 1040418), values on dev alone, 30+0.3, [0, 10]: spending early
(`TimeMovesPerStone` 80, `TimeMovesMin` 16: moves 3-20 x1.35, 30-45 x0.68) read +232 -251 =625,
FAILED; spending late (`TimeMoves` 0, `TimeMovesPerStone` 240, `TimeMovesMin` 5: x0.81 and x1.21)
read +148 -174 =412, FAILED. The shape sits at or near the best this formula gives in self-play,
early and late depth each worth about what they cost; with E73's tune barely moving the same knobs,
an SPSA had nothing to find and was not run, and the clock kept its defaults: whatever syntaks
gains on the longer clock, it is not from how Yapper shares its own out.

## E126: the newest syntaks, and the old one again

**Verdict:** Measurement, -307.5 [-332, -286] against syntaks 4f224c9 and -50 [-69, -31] against
the 905022f yardstick, 1000 games each at 8+0.08. **Area:** rivals.

The user heard syntaks had grown much stronger: `main` at 4f224c9 (2026-11-14) was built stock as a
black box with the network its build fetches, cnet023, source deleted unread
(`external/engines/syntaks-4f224c9.exe`), and master c5a6104 (bench 1040418, E121's play) played
it and the 905022f yardstick as E102 was measured, on E87's 1000 openings. Against 905022f:
+322 -465 =213, pairs [105, 95, 182, 74, 44], 213 lost by road and 252 on flats; against 4f224c9:
+50 -759 =191, pairs [280, 156, 57, 7, 0], 257 by road and 502 on flats. Against the yardstick
master was where E102 was (-7 +/- 31 and +14 +/- 30 paired on the two seeds): E109, E112 and E121
passed for about 56 in self-play (E121 on the user's call over three inconclusive readings), E109
and E112 at 30+0.3, and none of it showed at 8+0.08. Master lost 46 more games by road than E102,
213 to 167, with E109's shallower late road replies the first suspect, though about 2.4 standard
errors is a lead, not a finding. The new syntaks is about 240 above the old, nearly all on the
count, Yapper's losses on flats doubling, 252 to 502, which points at judgement more than tactics.
syntaks 4f224c9 became the bar and 905022f stayed the yardstick.

## E127: the search's kernels by hand, and what knowing the board's size is worth

**Verdict:** Kept, the search runs 36% to 38% faster on clang native with the same move, nodes and
score, bench 1040418; a 6x6-only build would add about +1.5%. **Area:** speed.

A pure speedup of c5a6104: a profile of E121's search (`external/build/e127/profile.py`) put the
time in a few kernels, each written by hand and raced alone, at 300,000 nodes a search from 25
positions of E107's self-play, pinned, median of 7 paired rounds, clang native, gen 17's download
running throughout (an identical copy of the baseline read -0.4% to +0.4%). Alone: a node that
goes on to search gets its frame before its children need it, +14.8%, since a table or cache hit
had left its children carrying 7.17 rows an update from further up; a spread's squares and swing
from a table and popcounts, +3.0%; both sides' road ends flooded at once, +2.7%, +3.8% without
wrap masks below 8x8 and +5.5% also before the table's probe; the best move left found in vectors,
+2.2%; and three worth nothing alone but about +2%, +1% and +1% on the rest: the bias kept in the
accumulator, the pool's rounded square as one multiply, and a stack's road lines tested four
directions at once.

All together, as in `src/`: +38.1% [+37.4, +39.0] on clang native, +38.4% on 116 positions not
used while building, +36.5% with seven engines at once, and +36.9% and +36.3% raced again as
staged with the desktop in use: 36% to 38%. gcc native +29.2%, clang generic +21.7%, gcc popcnt
+21.9%; 5x5, 7x7 and 8x8 +31.3%, +24.8% and +24.6%. A build for 6x6 alone gained about +1.5% in
search, so one code path stayed, only the wrap masks going by size. Not kept: a kernel for each
count of rows (-2.5%), the network's table laid out by token (level), and that layout with a row
for each orbit of the size's squares, a sixth of the memory on 6x6, about 4% slower alone and
level with seven engines at once, left for input buckets to retest, which E128 did. `make check`,
`make perftdiff` over 101,986 positions and new selftest checks pass, and bench is 1040418 from
clang and gcc, release, `TUNE=on` and debug. Each AVX2 path has a portable fallback, which
compiles for ARM and was not timed there. Not played: no Elo is claimed.

## E128: input buckets, by the game's stage and by the capstone

**Verdict:** Not kept, on all the data stage (+33.2 +/- 19.2) and edge (+48.1 +/- 23.3) PASSED at
100,000 nodes but played level at 8+0.08 (+2.4 +/- 15.6, +2.2 +/- 19.2), where the user stopped
both. **Area:** network.

Input buckets give the filters more weights for the same rows a move: a view's key picks the plane
its rows are read from, fitted as a shared plane plus each bucket's difference. Three keys, on
7432b40 in `external/build/e128`: stage (4 planes by stones left), edge (4, by the ring of a side's
own capstone, or none) and quadrant (5, by its capstone's quadrant), dropped during its first fit
since on 6x6 the symmetries undo it (0 differences over 200,000 random positions). E127's table
with a row for each orbit came back: one plane in the buckets' layout cost about 5% against master
for its update (-5.5% alone), packing taking back 2 to 3 points (-3.2%), and the packed tables
cost 7.3% to 9.6% for stage and 6.5% to 7.5% for edge. Fits at lambda 0.7, decay 0.01, smooth 4,
seed 0, each against a control on the same positions: a quarter is 193M positions of gens 16 and
17 over 8 epochs, all is 991M over 16 epochs. SPRT [0, 10], the clocked matches on frozen copies
of the binaries that played at 100,000 nodes:

| Fit | Held out (control) | 100,000 nodes a move | 8+0.08 |
|---|---|---|---|
| stage, quarter | 0.443800 (0.441730) | -8.9 +/- 13.4, 1790 games, FAILED | |
| edge, quarter | 0.445479 (0.441730) | -27.0 +/- 20.2, 798 games, FAILED | |
| stage, all | 0.435846 (0.436648) | **+33.2 +/- 19.2**, 808 games, PASSED | +2.4 +/- 15.6, 860 games, stopped |
| edge, all | 0.435964 (0.436648) | **+48.1 +/- 23.3**, 458 games, PASSED | +2.2 +/- 19.2, 474 games, stopped |

On all the data both held out better and won at equal nodes, though a test that stops early on a
pass reads high and each is one seed. On the clock both played level: the table's cost is 20 to 30
at E19's 205 a doubling, measured on a much older engine, about what each won, and the user stopped
both. Stage's key is the output bucket's made coarser, so the game's stage was specialised
already. Edge's networks also searched bigger trees to the same depth (bench 1565510 to control's
1154384 on all the data). Each clocked log runs three pairs past its result, since the stop killed
an engine and `tools/match.py` scored it a loss; the results are the games before. A schema has to
win more at equal nodes than its table costs, about 25 here, or cost less.

## E129: a deep network, its judgement in a search, and what it costs there

**Verdict:** Not kept, as the whole evaluation it read +269.4 +/- 54.7 at equal depth 5 but costs
about 800 of master's nodes an evaluation, and its move ordering FAILED at 8+0.08, -36.3 +/- 15.5
over 816 games. **Area:** network.

The fixed-depth ladder against both syntaks builds (master 7432b40, 400 games a leg) put the gap in
judgement: 4f224c9 gained about 460 on the old build at depth 6 alone. So a residual tower on 6x6,
6 blocks of two 3x3 convolutions at 64 channels, with a value head and a policy head, fitted by
hand-written CUDA in `external/build/deep` on nntrain's own positions and target. On E128's
quarter, two epochs held out 0.429294 against results, against 0.439208 for the shipped `net6.h`
(E108's, kept by E121) and 0.441735 for this trainer's baseline pass of the quarter control
(E128's log: 0.441730), and its policy's top-1 was 39.5% to policy.c's 20.1%. In the engine
(`external/build/e129`), Winograd F(2x2, 3x3) brought an evaluation to 282 us, about 800 of
master's nodes; with no option set it benches 1040418.

| Use | Test | Result |
|---|---|---|
| the whole evaluation, every node | equal depth 5, one-epoch net, 200 games | **+269.4 +/- 54.7** |
| its value as the level of the subtree, from 6 plies left | equal depth 8, one-epoch net, 300 games | **-125.7 +/- 35.9** |
| its policy ordering nodes with 8 plies or more left | equal depth 10, 400 games | **+33.1 +/- 25.7** |
| the same | 8+0.08, SPRT [0, 5] | **-36.3 +/- 15.5**, 816 games, FAILED |

It judges far better inside a search too, where E81 found no static shape that did, but at 800
nodes an evaluation it cannot be the evaluation. As a correction carried down a subtree it lost
126: the tower already sees some of what the search below finds, and the two add. Its policy
ordered better at equal depth, but nodes to depth 12 rose 15 to 18% and the clock took that and
more; ordering is not where a better judge pays, the table move and the killers already leading at
the nodes it can afford. What it judges has to reach the evaluation every node reads, which left
teaching the NNUE on its scores, on these positions and on ones off the game line, where E80 found
the evaluation 150 short; not yet tried at the time.

## E130: what the deep network knows that the engine's does not, and the one fact a node can count

**Verdict:** Stopped, the other side's road by spread as an input gained 0.0019 on the quarter but
cost 22% of the speed; its match at 8+0.08 was stopped by the user at 92 games, -18.9 +/- 49.8.
**Area:** network.

E129's deep network judges far better than the engine's but costs 800 nodes an
evaluation, so it was used as an oracle: where the two disagree, what on the board says
so, and whether a node can compute it (`external/build/resid`). On 2,695,431 positions of
503 gen 17 files no list had fitted then, the deep network (two epochs) scores 0.42987
against results, the engine's (E121's net6.h) 0.44094, recalibrated 0.43004, and both
logits together, as a ceiling, 0.41844: a gap of 0.01160. Each group of quantities,
binned and added to the NNUE's logit, closes a share of that gap: board counts 0.4% to 0.8%;
fewest placements to a road 0.4% to 0.9%; placements that leave a road to finish 0.3%;
groups and stacks 0.4% to 0.6%; spread reach and moves 0.1% to 0.4%; moves that threaten
a road 0.7% to 2.2%; **the other side can finish a road with a spread**
(`movegen_road_spread`, a bit) **8.0%**; all of them linear 12.7%, a small network on
them 11.4% at best; a one-ply search on the NNUE 24.7%, the other side's best reply to a
pass 7.9%; everything with both searches 46.2%.

As in E57, the NNUE has learned every count of the board for itself, roads included; what
it lacks is what a move can do, and the one piece of that a node can afford is the other
side's road by spread. It stands in 12.5% of game positions, where the NNUE reads 50.3%
for the side to move, the games 46.0% and the deep network 47.1%. The four ways the
search was taught to act on it had lost (E23, E41, E54), and no fit had been given it. A
probe of 533,947 square pairs on 1500 positions (`probe.c`) found the engine's network
reading pairs as strongly as the deep one at every distance, the two disagreeing equally
everywhere: no line or local patch holds what it misses, and what the deep network has
beyond it is judgement spread over the whole board.

**The fact as an input.** `NN_BUCKETS` 16: a position whose other side has a road by
spread reads heads of its own (the stones-left bucket plus 8). On E128's quarter recipe,
seed 0, it held out 0.439800 against results to the control's 0.441730: 0.0019, five
times what two seeds of one recipe differ by (E92). But on 24 positions of Yapper's games
to depth 11, the build that works the bit out and throws it away runs at 2.04M nodes a
second against 2.63M: 22% of the speed, about 400 cycles an evaluation. Bounding a line
by everything it can reach becoming the mover's prunes none, and a version skipping
spreads inside a set that already failed (`external/build/e130f`) was built and not timed
then. The input against the control, both quarter fits, 8+0.08, [0, 5], was stopped by
the user at 92 games, +25 -30 =37, -18.9 +/- 49.8: the fit's 0.0019 (about 19 by E42's
rule) against a fifth of the speed (E57 put 15% at 20 to 25) was not worth the games. Not
kept.

## E131: one block of the deep network against the engine's

**Verdict:** Measurement, one block of the deep network reads 0.447350 against results to
the engine's network's 0.441735, at about 54 us an evaluation; convolutional networks set
aside. **Area:** network.

If local composition were where the deep network's judgement came from, exact local
patterns as tokens, a design the search could keep up to date, would follow. So the deep
trainer fitted the smallest tower first, one block of two 3x3 convolutions at 64
channels, on E128's quarter for two epochs, scored on the same 13,074,769 held-out
positions. Deep 64x1 (139,456 weights) read 0.447350 against results; the engine's
network, E128's quarter control (2.4M weights, about 0.15 us), 0.441735 (E129: the log's
0.441730, reproduced by the deep trainer); E129's 64x6 0.429294 at 282 us. One block is
0.0056 worse than the templates over the whole board, as E58 and E81 found for one layer
of local filters: what the deep network adds comes from stacking blocks. At 50 us, 150 of
master's nodes, even one block cannot be the evaluation at a node. The user stopped the
ladder there, with 64x2 part way through its first epoch, and convolutional networks
were set aside.

## E132: what pooling over the orientations loses, and a tail of experts chosen by a gate

**Verdict:** Not kept, co-location in the pooling is worth nothing against results, and
experts chosen by a gate never beat the same gate given as an input. **Area:** network.

The head squares each filter's units and sums them over the eight orientations before
combining two filters. An outside proposal called that blind to two patterns firing in
the same place and offered two fixes that keep the score symmetric: the 64 products of a
filter's unit in the two views, orientation by orientation (A), or units reading all 128
units of an orientation before the sum (B). The user then asked for a tail of experts
chosen by a gate. Every head was a residual on the NNUE's logit over E130's 2,695,431
positions, fitted on even files and scored on odd ones (`external/build/resid/coloc.c` and
its scripts). As a share of E130's results gap, the 128 pooled squares (P) through an MLP
of 32 close 2.4%, P + A 2.6%, P + B 3.2%, and P + B with each unit's orientations
shuffled, which destroys every co-location, 3.3%; against the deep network's logit,
co-location is worth 0.19 points of R2 and A 0.09. The pooling is not where the deep
network's judgement lies.

The tail, by gate (held-out R2 of deep - NNUE, four epochs; one head and no gate 7.69%):

| Gate | As an input | An expert for each value |
|---|---|---|
| The other side has a road by spread, 12.5% | **11.28%** | 11.11% |
| They have a move that threatens a road | 8.14% | 7.59% |
| We have one | 7.88% | 7.29% |
| Their road cost with captures, three bins | 8.13% | 7.25% |
| Ours | 7.88% | 6.91% |
| Capstones on the board; either side's tallest stack | 7.73% to 7.76% | 7.45% to 7.67% |
| No fact: a router over four experts of 32, against one head of 128 | 9.34%, 9.22% on a second seed | 8.55%, 8.51% |

Splitting the positions costs more than the specialising gains. And R2 overstates: added
to the NNUE's logit and recalibrated, the router's prediction closes 0.1% of the results
gap, a head of 128 at most 0.1%, one of 32 nothing, and each position routed to its
likeliest expert no more. Only the spread road counts, 4.9% of the gap this way (8.0% in
E130's linear fit), and E130's sixteen buckets were exactly this tail with this gate.
Nothing kept.

## E133: trained selectors, for E130's bit and for the tail

**Verdict:** Not kept, no cheaper way to E130's bit was found (a trained selector's guess
closes 0.0% of the gap), and a router over tails adds capacity, not information.
**Area:** network.

E130's bit is worth 4.9% of the results gap as a head's input (E132) and costs 22% of the
speed. Three ways to have it cheaper were tried, then the user's router over tails.
**The exact check made faster**: `external/build/e130f` skips spreads whose road stones
lie inside a set that already failed; patched into E130's speed builds it searches the
same trees (bench 4,327,504 each). Timed beside them over two rounds on 24 positions to depth
11, it ran at 2.041 and 2.051 Mnps against 2.081 and 2.091 for the unpatched build that
works the bit out, and 2.649, 2.631 / 2.645, 2.624 for the builds that never do
(v2 / v2f): no faster. **A sub-case, exactly** (`sbits.c`): a lone stone of theirs onto
a gap stands in 46% of the bit's positions and closes 0.7% of the gap, any stone one
square onto a gap 59% and 1.5%: what makes the bit worth having is what a stack can do.
**A trained selector** read off the network's own units reaches AUC 0.831 with one unit,
0.858 with 32 and 0.866 with E132's 32 an orientation, and as the gate closes 0.0%: what
a selector reads off the units, the head can. Eight filters of its own trained on the bit
alone (`selnet.py`), an eighth of the accumulator's work: AUC 0.771 and 0.0% again.

**A router over tails** (`tail.py`): corrections on the engine's logit trained to the
fit's own target on even files, scored on odd, as gains over the recalibrated logit:

| Tail | Against the target | Against results |
|---|---|---|
| One of 32 | -0.1e-4 | +3.6e-4 |
| One of 128, four times the cost | -2.1e-4 | +2.9e-4 |
| A router over four of 32, all computed | -2.3e-4 | +3.4e-4 |
| A router to one of four, switch-style and load balanced | -2.0e-4 | +2.3e-4 |
| ... to one of eight | -3.7e-4 | +0.6e-4 |
| The nearest of four centres of the pooled squares, a tail each | -2.9e-4 | +1.5e-4 |
| ... of eight | -5.0e-4 | -0.3e-4 |

Past its first epoch every tail beyond one fits its own positions and loses held-out
ones. E128 found capacity paying only on all the data, so 1.35M positions cannot exclude
a gain at that scale, but nothing here points to one. Nothing kept.

## E134: gen 17 fitted, the six quirky kinds judged

**Verdict:** Kept, the fit of all of gens 16 and 17 with all six quirky kinds, +29.4 +/- 17.7
over 794 games against master at 8+0.08, SPRT [0, 10] passed. **Area:** network, data.

The user, once gen 17 was in: find whether any of E124's six kinds is bad, and keep only
what gains. The kinds were judged on held-out games, with only the resulting network
played: `external/build/e134/heldeval.c` scores any network on the held-out games of the
normal files, which every fit read and none fitted. **Stage A** (`stageA.sh`), a quarter:
every fourth file of gens 16 and 17, 317.8M positions, 8 epochs at E128's settings
(lambda 0.7, decay 0.01, smooth 4), on seeds 0 and 1. On the normal held-out games (18.9M
positions), against results, x 1e-4 better than all six of the same seed:

| Fit | Seed 0 | Seed 1 |
|---|---|---|
| none | -15.9 | -11.8 |
| all but stacks | -6.8 | -1.3 |
| all but reserves | -5.1 | -5.0 |
| all but regions | -2.5 | -2.9 |
| all but caps | -1.2 | -2.6 |
| all but walls | +0.7 | +0.9 |
| all but roads | +0.7 | +0.8 |

All six on three seeds spread 4.8e-4 against results. The rule, set before the fits: a
kind goes only if leaving it out beats all six by more than the seed spread on both seeds.
None does, so all six stay; together they are worth 13.9e-4 against results from 13% of
the positions. Stacks and reserves help every kind's positions, walls helps its own and
little else, and roads shows no gain anywhere and is the one to try without if any is.

**Stage B** (`full.sh`): all 98,528 files, 1,271M positions, 16 epochs, seed 0, in blocks
of 16M positions to fit the memory, 2 h 48 min. On the held-out games of every normal
file (75.5M positions) it read 0.439599 against results: 11.4e-4 better than E128's
control (0.440740) and 50.4e-4 better than the network then shipped (0.444635), on both
generations; its engine within 4 hundredths of its fit (mean 0.64). Against master, which
then played E121's network, at 8+0.08, SPRT [0, 10], seed 134 (`sprt.sh`): +252 -185 =357,
**+29.4 +/- 17.7**, pairs [20, 86, 133, 123, 35], LLR 2.96, PASSED in 794 games; a test
that stops early on a pass reads high. Kept: `src/net6.h` became this fit's, every other
size staying E97's. Bench 1033020, the same for `make release`, `make TUNE=on` and
`ARCH=generic`, and `make check` passed.

## E135: untied filters

**Verdict:** Stopped, at the smoke fit the untied network read 0.493449 against results to
the tied one's 0.479208; not fitted in full. **Area:** network.

The user's first pick from the architecture rebuilds, 2026-11-23: each of the 1024 units a
filter of its own (512 a view, weights at every square) in place of 64 filters seen
through the board's eight symmetries, the same table and work a move
(`external/build/e135/make_tree.py`; each game in a fit turned by a symmetry drawn each
epoch). On every 49th file of E134's list (26.0M positions, 2 epochs at E134's settings),
the untied fit read 0.493449 in 91 s, the tied one 0.479208 in 32 s, and the tied one on
games turned the same way 0.478990: the 142e-4 is the untied network's, each weight
learning from an eighth of the positions, and all the data would take about 9.5 hours.
Nor is it eight times the filters: the best untied network still spends a pattern's units
in all eight orientations, saving only on symmetric patterns. Not fitted in full.

## E136: the network steering the search

**Verdict:** Not kept, killed by its own test: the units' head put 19.6% of the large misses
in its top tenth, against a bar of 30% and cheap facts' 20.1%. **Area:** network, search.

The user asked for something more innovative than a larger network, 2026-11-23. Proposed:
two more outputs on the accumulator, volatility (how far a search will move from the
static score) and threat (the other side has a winning blow next move), for the search's
margins, stand pat and reductions to read. E80 had found reverse futility's wrong returns
gathered where the other side can finish a road by spread, so the hope was a free and
wider version of what four exact checks had paid too much for (E23, E41, E54). The bar,
set before it ran: on 1,374,263 held-out positions of E134's normal files
(`external/build/e136/vol.c`, fitted on even files, scored on odd), the units' head had
to put at least 30% of the large misses (search score over two flats from E134's) in its
top tenth, and 1.25 times what a head on cheap facts puts there. It put 19.6% to cheap
facts' 20.1% (the score's size alone 13.0%, both 21.8%), and 19.6% against 20.3% on the
smoothed score: how far a search moves is barely on the board. The threat head reads the
spread bit at AUC 0.842 (cheap facts 0.663), the bit itself less exactly. Killed.

Logistic fits on E130's positions (`phase.py`) put the gap between the engine's score and
both networks' at 0.01159 (0.01160 in E130's fit): 0.011 a position from 6 to 30 stones
left and 0.014 with 2 or fewer, spread over the game as E130 found it spread over the
board.

## E137: the deep network on the search's own positions

**Verdict:** Measurement, the deep network takes 17.9% of E134's leftover variance on the
search's tree positions and 18.7% of E121's on games' own: no extra store off the game
line. **Area:** network.

The user asked whether teaching the engine's network from the deep one could be a large
step. E129's case leaned on E80: the evaluation 150 short one move off the game line.
`external/build/e137/tree.c` scored E80's 2,476,740 tree positions with E134's net6.h and
E129's two-epoch deep network, neither ever fitted on a tree position, against each
node's own 20,000-node search (`tree.py`, a line fitted on even files, read on odd);
games' own positions are E130's, with E121's network. On tree positions the search less
the network is +27.9 for E134's, +149.0 for E79's (whose search wrote them) and -6.5 for
the deep one; both in one line, the deep network takes 17.9% of E134's leftover
variance, against 18.7% of E121's on games' own. By plies into the tree it takes 15.9%,
17.4% and 18.6%, by the game's ply 23.2%, 17.2% and 16.5%, and 19.4% where the other side
has a road by spread. E80's flat and a half is mostly gone, and off the line holds no
store of judgement beyond what the deep network brings on it, so teaching is worth at
most its edge on games (99e-4 against results, E129), of which the engine's shape takes
only part (twice the width took 25e-4, E91). What neither network reads, 82% of the
leftover, is what the search finds. No fit was made then.

## E138: why the engine's network cannot copy the deep one

**Verdict:** Measurement, fitted on the deep network's own scores, master's shape stays
0.0107 above the teacher on the very positions it was fitted on: it cannot represent the
judgement. **Area:** network.

The user asked why the engine's network cannot reach the deep network's accuracy (99e-4
better against results, E129), and for the remedy. Either it cannot learn the judgement
from results (E128's quarter control scores its held-out games 0.0053 worse than its
own, where the deep network scores both alike) or it cannot represent it. So it was
fitted on the deep network's noiseless scores: `deep.c --relabel` (`external/build/deep`)
wrote E129's two-epoch network, averaged over the eight symmetries (0.426937 held out
against results), into copies of E128's quarter, read with lambda 1 and no smoothing, so
what a fit scores above the teacher's entropy is KL(teacher || fit). E128's quarter recipe
otherwise, seed 0; 128 filters used E91's step kernel, ported to the trainer of the time
(`external/build/e138`).

| Fit | Labels | Above the teacher, fitted / held out | Held out, against results |
|---|---|---|---|
| t64, master's shape | teacher | 0.0107 / 0.0113 | 0.442343 |
| t64e16, the same, 16 epochs | teacher | 0.0103 / 0.0108 | 0.441771 |
| th64, head 64-64 | teacher | 0.0094 / 0.0099 | 0.440412 |
| t128, 128 filters | teacher | 0.0079 / 0.0087 | **0.438219** |
| r128, 128 filters | results | | 0.439286 |

Master's shape ends where it ends on results and stays 0.0107 above the teacher on its own
fitted positions, with nothing left to generalise: it cannot represent the judgement, the
0.0053 it lost between its own games and held-out ones was noise learned by heart, and
relabelling gives it nothing, as the user held. Twice the epochs take 4% of that distance, a
head four times as wide 13%, twice the filters 26% for a quarter of the speed (E91);
twice the filters gain 0.0041 against results on the teacher's labels and 0.0024 on
results. Where t64 parts from the teacher (1,310,915 positions, `resid/resid_t.py`) the
error is broad: every count of E130 closes 3.9% of it, roads by spread 2.6%, a one-ply
search 9.6%, all 11.6%, a weight for every stack, direction and the next two squares
(5,880 tokens, `resid/rays.py`) 1.0%; it grows with the tallest stack in every stage
(with under three stones left, 0.0105 for stacks up to 3 to 0.0228 for 10 or more). The
network misses how what is on the board combines: two layers over the board, where the
deep network composes block on block (E131). What would buy that in kind is depth over
the board the search can keep up to date move by move.

## E139: a second level over the board

**Verdict:** Not kept, the best fit gained 37e-4 against results on the quarter but runs
at 0.47 of master on 6x6. **Area:** network, speed.

E138's remedy, fitted on the usual target as the user asked, with merged sizes kept
working, since every size was then to be refitted from 6x6 with one network path
(`external/build/e139`). Windows: in each orientation and view, the board's four corner
windows of side size / 2 + 1, 16 units each, rows of the same accumulator; a second
level: both views' clipped window units through 32 units in each orientation, clipped,
squared and pooled as the filters are; the head reads 160 pools. Selftest and a gradient
check (`gradcheck.c`) passed, and with the second level zeroed it benched 1033020,
master's count then. On E128's quarter, held out against results: the control 0.441730,
E138's r128 0.439286 (about 0.75 of master's speed on 6x6), windows and a second level
0.438962 (0.55), the same also reading the filter units **0.438001** (0.47,
`speed6.py`). 37e-4 is a third of the deep network's lead, about 37 at equal nodes by
E42's rule. The window rows cost a fifth of a node and the second level most of the rest;
the mixed bench flatters it to 0.75.

Cheaper forms: skipping input pairs both clipped to zero by a scalar list was slower,
found eight at a time by a compare and a mask +12% on the fitted network (whose units went
sparse by themselves, 80% of filter units at zero where 71% were before); the second
level in one orientation only, the one whose side to move's filter units sum highest, ran
at 0.69 of master with windows, its fit stopped by the user before its first epoch, and
at 0.81 without, epoch 1 behind the control's (0.456856 to 0.456279), stopped. An L1 pull
on the second level's inputs was stopped by the user in its first epoch, since its shape
could not ship. Computing the second level only near a bound: 15%, 28%, 46% and 57% of
evaluations land within 25, 50, 100 and 150 hundredths of the bound that reads them, and
keeping most of its correction (about 75 rms) means half of all evaluations, 0.75 or 0.88
of master in eight orientations or one. A point of speed is worth four to seven by E128's
buckets, so 37 at equal nodes cannot pay for even the best of these. Not kept; the second
level at every node was closed at the speed of the time. Two seeds of one recipe differ by
more than the whole second level does, which leaves the fit's own variance as an error that
costs a node nothing to attack.

## E140: a wider head

**Verdict:** Stopped, the 32-32 head runs at 0.953 of master on 6x6 and its quarter fit
stood 6e-4 ahead of the control at epoch 1; stopped in epoch 2, not kept. **Area:** network.

More weights where a node pays least for them: the head, 16-32 then. Widened with every
new unit zero, master's six networks bench 1033020 (`external/build/e139/widen_head.py`),
so any change in speed is the width's own: on 6x6 alone (`speed6.py`, depth 11, median of
four) 32-32 runs at 0.953 of master and 64-64 at 0.773, so 64-64 cannot pay and 32-32
needed 0.002 to 0.003 against results on the quarter. Its quarter fit in E128's control's
recipe stood 0.455674 against results at epoch 1, 6e-4 ahead of the control's 0.456279
where the second level had stood 19e-4 ahead, and was stopped in epoch 2. Not kept.

## E141: more output buckets, free at a node

**Verdict:** Not kept, the 72-bucket fit of all the data played -11.0 +/- 14.4 against
master at 8+0.08, SPRT [0, 10] failed in 982 games. **Area:** network.

Capacity with no cost at a node: master's eight output buckets by stones left, each split
three ways by a second count from the side to move's view, so the key holds under the
board's symmetries and a colour swap (`external/build/e141`). Of three keys weighed on
5.2M 6x6 positions of E128's quarter, whether each side's capstone is on the board was
dropped (both out in 97% to 100% of positions past the opening); stones buried under
others, cut at each stage's own thirds, and the flat lead with komi went on. Master's
heads copied into every new bucket bench 1033020 in all three trees, which run at 1.013,
1.004 and 0.992 of master on 6x6, inside the runs' noise. Quarter fits in E128's
control's recipe, all eight epochs (the user: more heads on less data converge later, so
none was judged before its third), held out against results: the control 0.441730,
buried stones 0.440736, flat lead 0.440680, both, 72 buckets, **0.440182**. Three seeds
of one recipe spread 4e-4 here (E134 gives 4.8e-4 against results), so each key won by
2.5 to 4 spreads. Fitted on all the data in master's own recipe and list (E134's, 16
epochs), the 72-bucket fit was level or behind master's fit for seven epochs and ahead
from the eighth, ending 5e-4 ahead against results, the same on both gens, a third of
the quarter's. Against master at 8+0.08, master's other sizes carried in all 72 buckets
so only 6x6 differed: **-11.0 +/- 14.4**, SPRT [0, 10] failed in 982 games.

Not kept. Unlike E128's input buckets, capacity in the head paid less on all the data
than on the quarter: 6.5 times the data let eight heads learn most of what the split
gave 72. 5e-4 is about 5 at equal nodes by E42's rule, within the 10 to 20 that two fits
of one recipe differ by. The head is not where master's network is short.

## E142: master's network fitted better, with the fit steered from inside

**Verdict:** Not kept, nothing played; reviving the head's dead units read 5e-4 better on all data,
on the half of the held-out positions no decision read. **Area:** network.

Master's shape, fitted differently (`external/build/e142`). Averaging E134's three quarter fits of
one recipe held out 20e-4 better against results (0.436902 against 0.438909 alone on average), but a
network distilled from their mean score led its seed's usual fit by 75e-4 after one epoch and was
behind from the seventh, when it was stopped: as in E138, a teacher's scores do not lift this shape.
A trainer that stops at checkpoints for a file of decisions (`make_loop.py`, `loop_code.c`), judged
on the half of the held-out positions the decisions do not read, found at its first checkpoint on
all of master's data, recipe and seed **34 of the head's 128 second-layer units dead**, with no
gradient for tens of thousands of steps; master's shipped network had them too. Revived on a saved
state (`revive.c`) with no momentum and their layer's typical second moment, they lived to the end
(with Adam's moments cleared most died again within an epoch): 0.435056 against results and
0.435315 on the reporting half, against master's 0.435604 and 0.435838, one to a few seeds' worth.
Averaging checkpoints half an epoch apart held out 24e-4 better than either, but the rest of the
schedule brought 26e-4 beyond that, so the schedule was left alone.

Quarter screens in E128's control's recipe, against the control at each seed (its two seeds differ
by 8e-4): on seed 0, peak rate 0.001 or 0.004 for 0.002 +5e-4 and +7e-4 (the rate is at its best),
and a filter weight absent from the batch taking no step +1e-4; on both seeds, warm-up over the
first 2% of steps -6e-4 and -4e-4 (12 second-layer units dead after the first epoch instead of 40
to 66), filter decay 0.03 for 0.01 -5e-4 and -5e-4, revival every epoch -15e-4 and -5e-4, all
three -15e-4 and -11e-4. All three on all the data (`f-combo`) trailed master's fit on held out
from the third epoch to the fifteenth and ended level with the revived run (0.435216 against
results), the engine reading it least closely of any fit (1.24 hundredths on average); decay 0.03
is the suspect for both. Not kept: nothing played. Revival is the one gain to hold on all the
data, twice, and E141's verdict on the head needs a rider: master's recipe leaves a quarter of it
dead. The fit then proposed was warm-up and revival at decay 0.01.

## E143: the head alone, the straight sum of the pools taken out

**Verdict:** Kept, level in the fit and +21.0 +/- 29.7 over 248 games at 8+0.08, non-regression
[-20, 5] PASSED. **Area:** network.

At the user's request the linear term on the 128 pools was taken out, leaving the head of 16 then
32 units (`external/build/e143`): it had been the head's starting point since E48, a reason gone
once fits started from nothing (E87), and E65 had measured it as the main positional path. In
E134's recipe, list and seed on gens 16 and 17, the head alone read 0.481057 held out and 0.435471
against results, master's fit 0.481219 and 0.435604: level within the seeds' spread. Over 336,710
held-out positions (`deadunits.c`) dead units fell from master's network's 37 of 128 to 4 of 128 in
the first head layer and from 6 of 256 to 0 of 256 in the second: the linear sum had carried the
board and left a third of the head with no gradient. Against master at 8+0.08, non-regression
[-20, 5]: +66 -51 =131, +21.0 +/- 29.7, pairs [6, 25, 49, 36, 8], PASSED.

The other sizes (E97), which leaned on the linear sum, refitted head-only and warm from the new 6x6
filters (`f-others`), held out against results on gen 16's games at 20,000 nodes 1.8e-4 to 2.7e-4
better than E97 on 4x4, 5x5 and 8x8 and worse on 7x7 and 3x3; at 8+0.08, non-regression [-20, 5],
4x4 read +4.6 +/- 19.3, PASSED in 150 games, 5x5 -6.4 +/- 16.4 when the user stopped it at 650
games, and 7x7 and 8x8 were not played. E145's gen 18 networks replaced them the next day. Kept as
a full removal (`make_clean.py`); an older header still starts a fit. Bench 1082203 from native,
generic, release and TUNE=on builds; make check clean.

## E144: input buckets by stack regime, capstone ring and stackiness

**Verdict:** Stopped, ring PASSED at 100,000 nodes a move, +26.5 +/- 16.7 over 1,092 games;
regime's pass came from a replayed book; the clock SPRTs were never run. **Area:** network.

The user wanted a cleverer key than E128's stage for bucketing the filters, each bucket's plane a
shared one plus its difference, fitted from zero, and a view whose key changed carried exactly from
its last accumulator under that key (`external/build/e144`). Three keys no turn of the board
changes: regime (which sides top a stack of 5 or more), ring (where one's own capstone stands,
E128's edge) and stacky (buried stones against E141's thirds). Each was fitted on all of E134's
data, seed 0, against E143's f-nolin (0.481057 held out, 0.435471 against results), then played
against the head-only build at 100,000 nodes a move, [0, 10]:

| Key | Held out | Against results | 100,000 nodes a move | Speed |
|---|---|---|---|---|
| regime | 0.481645 | 0.436007 (+5.4e-4) | INCONCLUSIVE on 2,000 distinct games, +10.8 +/- 11.8, LLR +1.60 | 0.950 |
| ring | 0.481207 | 0.435318 (-1.5e-4) | **PASSED**, 1,092 games, **+26.5 +/- 16.7** | 0.950 |
| stacky | 0.482015 | 0.436368 (+9.0e-4) | not played | 0.921 |

regime's SPRT read PASSED, +10.5 +/- 8.5 over 3,898 games, but at fixed nodes both builds repeat
themselves, and past 2,000 games the book's 1,000 openings came round again move for move. Found
2026-11-29, after which match.py refuses more pairs than openings at fixed nodes or depth; ring's
games played no opening twice. As in E128, buckets win at equal nodes while holding out no better.
On the clock the packed table costs 20 to 35 at four to seven a point, about what ring won; the
clock SPRTs were never run, as the session turned to E146.

## E145: the other sizes on gen 18

**Verdict:** Kept, 3x3 and 4x4 fitted alone, 5x5, 7x7 and 8x8 from a fit of every size; against
E143's refits at 8+0.08 the four played read +52.2 to +463.4, each PASSED. **Area:** network, data.

Gen 18 played 3x3, 4x4, 5x5, 7x7 and 8x8 on four rented servers from 2026-11-24 23:55 PST at
20,000 soft nodes, by master's engine with E123's datagen tune (so E97's networks played), from
random openings (external/data/gen18/README.txt): by 16:00 the next day 79 cells of each size were
home, 38.5M to 41.0M scored positions a size. Two head-only fits: every size together in E97's
multi-size recipe, gen 17 6x6 files up to the other sizes' total (16 epochs, 28 minutes), and
each size alone in E134's recipe (2 to 6 minutes each). Held out against results on gen 18's
held-out games:

| Size | E143's refit | Together | Alone |
|---|---|---|---|
| 3x3 | 0.596015 | 0.504869 | 0.500615 (all 79 cells' games) |
| 4x4 | 0.432900 | 0.379636 | **0.376395** |
| 5x5 | 0.378304 | **0.334529** | 0.335523 |
| 7x7 | 0.449046 | **0.433065** | 0.439747 |
| 8x8 | 0.491454 | **0.478257** | 0.486782 |

The small boards fit better alone, and only alone did the engine read them as closely as their fits
(3x3 3.09 together, 0.55 alone; 4x4 1.29 and 0.58): sharing the grid with bigger boards gave their
heads weights large enough to magnify the fixed point's rounding. 7x7 and 8x8 ran short of data
alone and gained from 6x6's filters, as E92 found. Against E143's networks at 8+0.08, SPRT [0, 10],
each size's 4-ply book, all PASSED: 4x4 +56 -25 =127, +52.2 +/- 18.3 in 208 games; 5x5 +105 -57
=46, +81.6 +/- 27.3 in 208; 7x7 +196 -50 =14, +220.6 +/- 53.0 in 260; 8x8 +194 -13 =1, +463.4 +/-
99.6 in 208. The 7x7 and 8x8 margins say more about E143's warm refits, never played there, than
about gen 18; nothing was played against E97's networks. 6x6 stayed E143's. Bench 932009 from
native, generic, release and TUNE=on builds; make check clean.

## E146: the final flat margin as a second target

**Verdict:** Not kept, level at best on the quarter: +0.1e-4 against results at weight 0.1, +8.5e-4
at weight 0.3; not taken to all data. **Area:** network.

After KataGo: a head of its own on the last layer's 32 units, never written out, aimed at the final
flat margin, komi included, for the side to move (`external/build/e146/tree`). A probe found 17% of
road wins end with the winner behind on flats, and readouts on master's network explain 0.349 of the
margin's variance from the value alone, 0.385 from the last layer. Quarter fits (8 epochs, seed 0)
against master's trainer at 0.440627 against results, the first head-only control on the quarter:
weight 0.3 read 0.441477 (+8.5e-4, behind at every epoch), weight 0.1 0.440636 (+0.1e-4), weight
0.3 with road games left out 0.441156 (+5.3e-4). The margin head's error stayed at 1.935 flats,
where a readout of master's untrained last layer already was: aiming at the margin taught the
network no margin it did not hold. The value's target is mostly the search's score, already in
flats, so a target restating the outcome has little to add, as E138 and E142 found of other labels.
The same session found that datagen draws komi: 2 in two games of three, and 0, 1, 1.5, 2.5 and 3
for the rest.

## E147: reverse futility's margin widened with the evaluation

**Verdict:** Stopped, RfpEval 32 against master read -0.6 +/- 10.0, LLR -2.15, when the user
stopped the SPRT at 1,844 games at 8+0.08; not kept. **Area:** search.

KataGo trusts uncertain positions less. A probe (`external/build/e147`) on E80's 2.48M tree nodes,
each searched again to 20,000 nodes, found that where reverse futility trusts the evaluation, its
being too high is almost all in the evaluation itself: readouts explain 0.030 of it from E88's keys,
0.208 from the evaluation's own size and 0.221 from the last layer, and above 8 flats it beats even
the depth-7 margin of 371 at 8.5% of nodes, against 0.4% near level. So no head was built: `RfpEval`
grows the margin a ply by RfpEval/1024 of the evaluation above level, default 0. Screens of the tune
build against itself at 8+0.08, 400 games each: 16 -7.8 +/- 23.3, 32 +7.8 +/- 21.3, 64 +6.1 +/-
22.5. RfpEval 32 against master, [0, 10]: +453 -456 =935, -0.6 +/- 10.0, pairs [40, 211, 418, 218,
35], LLR -2.15 when the user stopped it at 1,844 games. Not kept: like E88's margins by phase and by
buried stones, a margin shaped by what the evaluation gets wrong is level once the clock pays for
the nodes it keeps.

## E148: a head of 64 then 32 units

**Verdict:** Not kept, -16.6e-4 against results on the quarter at 0.798 of master's speed, a fifth
of what that speed costs; not taken to all data. **Area:** network.

The user asked for a 64-32 head in place of the 16-32 of the time. Master's networks widened with
zero units bench as master (`widen_head.py`) and run at 0.798 of its speed, which at the usual
exchange wants 0.008 to 0.014 against results. On E128's quarter against E146's head-only control
it read 0.438963 against 0.440627 (-16.6e-4), ahead at every epoch by 12e-4 to 21e-4. A fifth of
its cost, and the quarter had overstated head capacity before (E141), so it was not taken to all
data.

## E149: the head's units squared, as the filters' are

**Verdict:** Stopped, -7.7e-4 against results on the quarter, ahead at every epoch; left as the
candidate for an all-data fit, not run. **Area:** network.

The user's first pick for more activations after E148: both head layers read their inputs clipped
and squared, as the filters' units are before pooling, the engine squaring each unit cut to 16 bits
as (u * u + 2^13) >> 14 and the fit reading the same; 48 multiplies a score, free at a node. On
E128's quarter against E146's control it averaged 0.439861 against 0.440627, -7.7e-4 against
results and -6.5e-4 held out against the target, ahead at every epoch, one to two seeds' spread. It
was then the head candidate for an all-data fit, not yet run.

## E150: a second pool per filter, the sum of its plain units

**Verdict:** Stopped, behind at every epoch on the quarter when the user killed it in its seventh,
at 0.945 of master's speed; not kept. **Area:** network.

The user's second pick: each filter pooled twice over its orientations, the sum of its clipped
squares as before and the sum of its clipped values, so the head reads 256 pools. With the plain
pools weighed zero the build benches master's 932009 and runs at 0.945. On the quarter it was
behind at every epoch, +4.7e-4 to +15.5e-4, and the user killed it in its seventh. Not kept.

## E151: the head's activation as a table

**Verdict:** Not kept, the best of three, a smooth clip, read -6.0e-4 against results on the
quarter at 0.943 of the speed, a hair behind E149's squares. **Area:** network.

The engine reads each head unit through a table of 1025 16-bit entries over [-4, 4), interpolated,
written once by a script so no machine's libm can move a bench; with the clip as its table the
build benches 932009, so the mechanism is exact, and it runs at 0.943. The user's three functions on
the quarter against the control (0.440627): a leaky clip +1.0 +5.8 +4.1 +6.8 (e-4) by epoch, killed
by the user in epoch 5; a smooth clip, 0.5 + 0.5 tanh(2x - 1), 0.440025 (-6.0e-4); SiLU, x
sigmoid(4x) capped near 2, 0.440550 (-0.8e-4). Smooth sits a hair behind E149's squares and costs a
table; nothing kept, and E149 stayed the head candidate.

## E152: what limits the layer that reads the stacks

**Verdict:** Not kept, no slack and no cheap fix: only a second threshold (-3.8e-4 against the
teacher, at 0.924) and cubes (-3.3e-4, free) gained, and the cube was level on the usual target.
**Area:** network.

The user held that the feature transformer limits the network. On E138's quarter relabelled by the
deep network, lambda 1, a shape's held-out loss less the teacher's entropy is what it cannot
represent: master's head-only shape sits **0.01105** above the teacher, 0.01119 on seed 1, so fits
of one shape differ by about 1.4e-4 (`external/build/e152`). Counted (`census.c`), every one of the
128 pools carries something no other does, and most are local, 75 with fewer than two of their 8
orientations live and 79% of their lone stones' weight in a 3x3 window. The update was then a tenth
of a node and the network under a fifth; 128 filters run at 0.819. Changes, from master's gap to the
teacher: no fixed point in the fit +0.05e-4; a stack over six carrying its seventh stone -1.2e-4;
products of unit f and unit f + 32, 32 more pools a view, +1.6e-4; a second threshold on every unit,
pooled beside the first, -3.8e-4 at 0.924; cubes, clip(z)^3 for clip(z)^2, -3.3e-4 and -4.5e-4 on
seed 1, at 1.004; fourth powers +0.5e-4; x^2 + alpha x^3, alpha learned, +1.8e-4; the strongest
orientation in place of the sum +40e-4; 128 filters each the same under the half turn, in 4
orientations, +315e-4, since they cannot tell a road along one edge from half of one along each of
two opposite edges.

So the fixed point costs the fit nothing, the token's window is not the limit, co-location adds
nothing (as E132 found), and each filter's eight orientations and their sum are worth far more than
their lanes. Only a sharper reading of each unit gained, about 3.5% of the gap. The cube is free,
exact across builds and replicates on a second seed, but on the usual target on E146's quarter it
was level, -0.8e-4 held out and +0.3e-4 against results: like width in E138, it shows on clean
labels and is spent on noise in the usual ones (E149's squared head units: -7.7e-4 there). A
canonical orientation was not fitted, the occupied squares' centre of mass changing octant on 25%
to 37% of plies (`canonprobe.c`), nor windowed filters, whose exact update runs at 0.96 where a
perfect one is worth 5% at most. The layer is one layer of templates, and width and depth (E139)
cost speed in proportion. Nothing kept.

## E154: lone stones onto an empty square or onto one's own, counted

**Verdict:** Measurement, removing every reduced move of both kinds outright would save under 2% of
the nodes under reduced moves; not built. **Area:** search.

A player's idea: a lone stone moved to an empty square, or onto one's own, is nearly always wasted,
so such moves could be reduced further. E113's counting copy (`external/build/e154/diag`) counted
them apart from the stack spreads E55 and E80 had lumped them with, on master (bench 932009), E108's
positions from 24 games to depth 15, reduced moves off the PV with no road to answer. Lone flats to
an empty square were 0.8% of reduced moves and 0.2% of reduced nodes and beat alpha 0 of 39,407
times; lone walls or capstones to an empty square 0.3% and 0.1%, 1 of 13,118; lone stones onto one's
own 4.5% and 1.5%, 603 of 234,599, lift 0.65 against 1.08 onto theirs. The search knew already: the
prior gives 99.9% of lone flats to an empty square under 0.1%, so they come last, mostly pruned by
move count, a reduced one costing a single node; a ply more of reduction would save a fraction of
the under 2%, below what a match could measure. Not built.

## E155: a lab of new network shapes

**Verdict:** Measurement, products along lines read -31.4e-4 against the teacher and -48.1e-4
against results on `teach8`, ten times the noise and the one find; their 4x4 form is the shape E156
builds. **Area:** network.

The user asked for a whole new network, shapes nobody had tried and no cost argument before a fit.
`external/build/scan1126/nnue_lab.py` is a PyTorch bench of nntrain's recipe in floats (E152: the
fixed point costs a fit nothing) on nntrain's positions, outside the build. Each fit is master's 64
filters and head with one part added or changed, held to the board's symmetries, on `teach8` (every
eighth file of E138's list relabelled by the deep network, 24.16M positions, lambda 1, 8 epochs,
seed 0), where master reads 0.496630 against the teacher and 0.450086 against results:

| Added to master's shape | Teacher | Results |
|---|---|---|
| **Products along lines**: each line a product of 6x6 matrices, one a square by what stands there, 8 units read off, a set per distance from the edge | **-31.4e-4** | **-48.1e-4** |
| The same with 4x4 matrices | -26.7e-4 | -37.2e-4 |
| Span tokens: road groups by the box they span, empty squares beside one by the box a stone there would join | -9.5e-4 | -14.5e-4 |
| Influence tokens: each empty square by how near each side's nearest stack is | -8.4e-4 | -12.3e-4 |
| The empty squares' span tokens alone | -4.9e-4 | -8.5e-4 |
| A second level of 32 units on the clipped units of their own orientation (a ceiling: no engine could keep it up to date) | -3.9e-4 | -9.1e-4 |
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

Two fits of master's shape differ by 3e-4 against the teacher here, so the entry counts everything
from the second level down to the whole-board products as nothing: a layer above the first adds
nothing even where no engine could afford it, nor do lookup or orbit tables or pooling beside the
squares (E138 again). Units read as bits are worse than nothing, exact patterns and hashed
neighbourhoods far worse, tables of rows seen too rarely to learn; the tokens for what a placement
would join and whose the empty squares are are real and small. The products along lines are ten
times the noise: a line's product is a small state machine run along it, what a square does
depending on what came before it on the line, which no sum of rows can say and which is what a road
is; along the whole board in one path it is worth nothing. With 4x4 matrices it keeps 85% of the
gain against the teacher and 77% against results at a quarter of the arithmetic: the shape E156
builds.

Before the lab, the C trainer on E138's benchmark found window-confined filters worse than 64 whole
ones (0.491032): 16 whole with 112 in a 3x3 window read 0.494043, with 112 in a 4x4 corner window
0.492297. Kept, in the lab and E157's trainer: each part takes a share of Adam's step that goes with
how many inputs its units sum (a second level reading 1024 bits died in six steps), and a head past
256 pools starts narrower. Fifteen more shapes, among them cheapest-road and conductance layers,
sorted pooling and 128 filters for scale, were written and checked, and held when the lines won
(`lab_queue.txt`).

## E156: line product units in the engine

**Verdict:** Stopped, the clock SPRT ended by the user at 862 games on +6.4 +/- 16.8 at 8+0.08,
after +56.1 +/- 17.3 at 100,000 nodes a move; not kept. **Area:** network.

E155's find built in C with its trainer (`external/build/scan1126/lines`, nothing in `src/`): each
of a 6x6 board's twelve lines, read from either end by either view, is a product of six 4x4
matrices chosen by what stands on each square, and its eight units, squared and pooled by the
line's distance from the edge, give 48 pools beside master's 128 into the same head. The engine
keeps a line's units in a table by the line's exact contents, with keys carried by differences, an
early fetch and a clip without branches; on master's tree 4x4 matrices ran at 0.87 of its speed and
6x6 ones at 0.83, and the fitted network at 0.93. A table of half lines, the four readings in step,
early fetch of a new token's matrices and warm matrices did not pay. With master's network it
benched 932009, master's bench then. Fitted on all the data in E134's recipe, list and seed, it
averaged -15.9e-4 held out and -24.7e-4 against results below master's fit (E143): the lead held
steady on the fitted positions, but held out it halved from the sixth epoch on as the step fell.
The engine read its fit to 1.40 hundredths against master's 0.64, from rounding, not a mismatch.

Against master built the same way, at 100,000 nodes a move: 1000 games, +429 -269 =302, pairs
[31, 78, 171, 140, 80]. At 8+0.08, [0, 10], until the user stopped it: +257 -241 =364, pairs
[34, 89, 163, 117, 28], LLR +0.20 of 2.94, no game lost on time. Not passed, not kept. Fifty Elo
went between the two for 7% to 8% of the speed, E128's rate of 4 to 7 Elo a percent, unless part of
it went to depth. The lines' own step and decay were left open.

## E157: a much bigger network

**Verdict:** Stopped, by the user in the seventh epoch of sixteen, 40e-4 ahead of master held out at
0.35 of its speed; no network written or played. **Area:** network.

The user asked for one fit of a network sized to about a million nodes a second, to see whether
size pays for speed on all the data (`external/build/scan1126/big`). Four shapes of 256 filters ran
at 0.31 to 0.49 of master's 2.8M nodes a second; the one fitted, with a 64-64 head where master has
64 filters and a 16-32 head, ran at 0.35 and fitted at a quarter of master's speed. When stopped it
led master by 59e-4 on its fitted positions and 40e-4 held out, where E156's lines led by 16e-4 and
32e-4 at the same epochs: the size fits its positions faster than it learns the game, and wants
more data first. The lines' lead cost 7% of the speed, this one 65%. The trainer and the trees were
kept for when there is more data.

## E158: a node that must answer a road lists only the answers

**Verdict:** Inconclusive, +1.7 +/- 6.9 over 4,000 games at 8+0.08, the cap; not kept. **Area:**
search.

Where the other side has a road to complete, master made and scored the whole list, skipped the
moves that could not stop it one at a time, and at a cutoff gave the history malus to every move
ahead of the cut, skipped ones too (four readers of the 2026-11-29 code review). E158 lists only the
answers and the table move and maluses only moves searched; bench 1,025,317. Against master,
[0, 5]: +1035 -1015 =1950, pairs [87, 464, 870, 500, 79], LLR -0.31. Not kept: whatever the lost
history cost, it was not costing games.

## E159: aspiration widened from the score returned

**Verdict:** Inconclusive, +6.5 +/- 6.7 over 4,000 games at 8+0.08, the cap, LLR +1.72; not kept on
this test. **Area:** search.

A search that failed outside its window had the window widened from the failed bound, however far
beyond it the score came back (review readers 01 and 15). E159 widens from the score returned, by
the same AspirationWindow (21) grown by AspirationGrowth; it benches 837,192. Against E162,
[0, 5]: +1045 -970 =1985, pairs [63, 473, 862, 530, 72]. Not kept on this test, though it leans the
right way.

## E160: the singular search at the table entry's parity

**Verdict:** Not kept, failed at 3,794 games on -5.3 +/- 7.1 at 8+0.08, LLR -2.98. **Area:** search.

The singular test compares a search without the table move, at (depth - 1) / 2, with the table's
score less a margin, a score from a search to entry.depth; half the time the two end with different
sides to move, where E75 measured swings of 40 to 80 against a margin of 15 to 25 (review 23).
E160 adds a ply to the excluded search when the parities differ, as ProbCut keeps its reduction
even; it benches 849,940. Against E162, [0, 5]: +903 -961 =1930, pairs [76, 500, 807, 434, 80].
The extra ply made each test dearer, and the test was not misled often enough to pay for it.

## E161: the prior sees the game's last two moves

**Verdict:** Stopped, by hand at 1,554 games on -3.4 +/- 10.9 at 8+0.08, the user's call to save
time; not kept. **Area:** prior, search.

The prior reads a node's moves in the context of the two moves before it, taken from the moves
searched, so at the root it saw neither and at ply 1 only one (review readers 01, 04, 06, 23).
E161 passes the game's last two moves to the search from TEI's `position`, bench and datagen, for
the prior to read where the tree is too short; bench 1,005,149 on E162. Against E162, [0, 5]:
+370 -385 =799, pairs [26, 205, 340, 170, 36], LLR -0.93. The root's order comes mostly from the
iterations before it, so what the prior saw there could matter little.

## E162: continuation history with keys that tell moves apart

**Verdict:** Kept, passed at 862 games on +38.4 +/- 14.8 at 8+0.08, LLR +2.96; bench 880,653.
**Area:** search.

E41's table for the move two plies back and the replies table E65 removed were keyed by the move's
low byte, which lumps a placement on a square together with the spreads one way from it: E40's
fault in the main history, whose fix was worth +121.7. E162 keeps a history for the move one ply
back and one for two plies back, each by side, that move and this one, with keys that tell
placements and spreads apart: 448 by 2240 entries of 16 bits, 4 MB a ply back. Ordering adds
ContWeight/16 (16) of the two to the main history, and a cutoff gives the main history's bonus and
malus up to ContLimit (6300); neither knob is tuned. Against master, [0, 5]: +261 -166 =435, pairs
[12, 73, 179, 142, 25]. The experiments queued behind it were moved onto it and played against it.
Selftest passed 1,057,232,816 checks on the build staged with E168 and E170.

## E164: a reduced move that leaves a road to place gets its ply back

**Verdict:** Inconclusive, -0.6 +/- 6.9 over 4,000 games at 8+0.08, the cap; not kept. **Area:**
search.

Review 16: a quiet move reduced late can leave its side a road to complete with one placement, a
threat the reduced search reads a ply short. E80 tested for it at every move and took a third longer
to depth 12; here the child knows it free from the road floods it makes anyway. A child whose mover
now has a road gap on an empty square takes back up to LmrThreat (1) of the plies its parent
reduced. It benches 824,891. Against E162, [0, 5]: +977 -984 =2039, pairs [93, 471, 871, 480, 85],
LLR -1.24.

## E166: a root move that beat the best on the null window kept when the clock stops

**Verdict:** Not kept, failed at 2,400 games on -8.0 +/- 8.2 at 8+0.08, LLR -2.95. **Area:**
search, clock.

A later root move that beats alpha on the null window at full depth is searched again on the full
window, and a stop during that search dropped it for the old best (bug 7, readers 08 and 15). E166
plays it, scored alpha + 1; bench 880,653 as E162, since bench never stops a search. Against E162,
[0, 5]: +548 -603 =1249, pairs [32, 304, 595, 225, 44]. A null-window win is often taken back on
the full window, which is why the search looks again, so the old best was the better bet.

## E167: what ProbCut's own shallow search ends on, counted

**Verdict:** Measurement, ProbCut's cuts are wrong once in two hundred (712 of 129,261 at depths
7-9), and no more often when reverse futility settled the shallow search. **Area:** search.

ProbCut's shallow search, four plies down against a bound 100 past beta, can be settled by the same
node's reverse futility, its table entry or a ProbCut of its own. A counting copy of master
(`external/build/night1129/pcount`) recorded how each try ended and searched every cut node to full
depth with ProbCut off, on bench's positions at depth 16, 83M nodes. At depths 7-9, 712 of 129,261
cuts were wrong (0.55%), and 164 of the 29,759 that reverse futility settled (0.55%); at 10-12, 34
of 9,460 (0.36%) and 4 of 1,998 (0.20%); at 13+, none of 195. Reverse futility needs no guard
there; cuts a null move settled are weaker, 11 wrong of 69 at depths 10-12, too few to matter. The
full search runs on a table the shallow one filled, so the count leans towards agreement.

## E168: the prior's last step as one multiply-add

**Verdict:** Kept, +2.9% [+1.4, +3.9] and +2.1% [+1.8, +3.0] faster on e127's race; bench 932,009,
as master at the time. **Area:** speed, prior.

The prior's 32-byte rows were read wherever the compiled table started, so every other one crossed
a cache line, and finish() worked lane by lane. E168 copies the rows to an aligned buffer when the
prior is installed and finishes with one AVX2 multiply-add, the linear lane riding as a sixteenth
unit, exact while that lane has no output weight of its own (no table had one then), and
spread_parts is inlined and skipped when nothing needs it; the portable finish stays for builds
without AVX2, and on 20M random accumulators the fold matched the old one. The race was one core,
300,000 nodes a position, seven interleaved rounds, set a of 25 positions and set b of 116; on it
E169 read +1.0% [-1.0, +1.8] and +0.4% [-0.8, +0.9], and E170 +0.2% [-1.6, +1.5] on set a.
Release and tune builds bench as master, and selftest passes with E162.

## E169: the first moves from where scoring found them

**Verdict:** Not kept, +1.0% then +0.4% on e127's race (E168), inside the noise; bench as master.
**Area:** speed.

Review 13: the table move and the killers were found by four scans of the list after scoring, and
late move pruning asked only after a pick. E169 has score_moves note where each sits and swap it
into place, and asks late move pruning before the pick and before the list is made.

## E170: the reductions' cap and the search's clock

**Verdict:** Kept, two review bugs fixed that move no node at master's settings; bench 932,009 in
all three builds. **Area:** search, clock.

The cap on late move and answer reductions, depth - 2, was -1 at depth 1 with LmrDepth 1, as the
datagen build of gens 17 and 18 ran: an extension and a re-search. It is now max(depth - 2, 0). The
search's clock read timespec_get(TIME_UTC), which jumps when the system clock is set, and now reads
a monotonic counter in thread.c. Perft passes, and six clocked games at 2+0.02 had no time loss.

## E171: the table move's lines sent for early

**Verdict:** Not kept, +0.0% [-1.4, +1.9] and +0.7% [-0.7, +2.1] on e127's race, inside the noise;
bench as master. **Area:** speed.

Review 13 put 9.5% of the profile on the table probe's first touch of its line. E171 adds
board_key_after(), the key after a move without making it, so a node with a legal table move sends
for that child's table line and eval-cache slot before its frame, ProbCut and the null move, whose
child sends for its own two lines. On 72M moves the new key matched the made move's every time. The
race ran on a quiet machine; the review's sibling prefetch was not built, and nothing was timed
with seven engines running, where memory waits are longer.

## E172: the networks as binary files in git LFS

**Verdict:** Tooling, the networks moved from C headers to binary files in git LFS, `.git` from
115 MB to a 0.6 MB packed history beside 15 MB in LFS; bench 880,653 unchanged. **Area:** harness,
network.

The networks were C headers in `src/`, 26 MB of text, each refit adding 2 to 10 MB to the history.
They became `nets/net3.bin` to `nets/net8.bin` and `nets/policy.bin` in git LFS, in docs/DATA.md's
format, which `src/netembed.c` turns into headers under `build/nets/` at build time and `nntrain`
and `policyfit` write. The headers were taken out of every commit, so commits from 2026-11-03 on
got new hashes, and those cited in the log were changed to match. Every array came back value for
value; `make`, `make release`, `make TUNE=on` and gcc benched 880,653; two positions of every size
from 3x3 to 8x8 at 150,000 nodes searched line for line the same; a warm `nntrain` at a rate of
1e-30 wrote back `net6.bin` and `net8.bin` byte for byte; a clone without LFS stopped asking for
`git lfs pull`.

## E173: move-count pruning past depth 9, counted

**Verdict:** Measurement, moves past depth 9's count took 0.6% of the nodes to depth 16 and 0.9% to
depth 18, too little for an SPRT to see; not played. **Area:** search.

Move-count pruning stops a node after `(13 + 3d^2) / 4` moves up to `LmpDepth` 9, and past it the
formula gives 78 moves at depth 10 and 94 at 11, more than a 6x6 list of about 86 holds. Tunes had
moved it deeper and flatter (E66, E72), all at 2+0.02 or 8+0.08, where depth 10 is only the top
few plies, so the idea was to keep depth 9's count deeper and play it at 30+0.3. A counting copy of
HEAD then (`external/build/ltc1129/probe`, bench 880,653) recorded where that count would stop each
non-PV node deeper than 9, on E108's 110 positions. Moves past it cut at 0.00% to 0.14% of the
nodes that reached them, at depths 10 to 17, and took 0.6% and 0.9% of the nodes searching to
depths 16 and 18, against 2.7% and 4.0% past the 32nd move and 29.6% and 42.6% past the 2nd. Under
1% of a deep search, so it was not played: width at deep nodes costs in moves 3 to 32, where the
reductions decide, not in the tail a count could cut.

## E174: a ply off every node with no table move, on the long clock

**Verdict:** Inconclusive, +5.8 +/- 7.3 over 3,000 games at 30+0.3, the cap, LLR +0.57; not kept on
this test. **Area:** search.

Every node but the root, from `IirDepth` (4), is searched a ply shallower when it has no table move.
On 2026-11-26 the rule on master saved more the deeper the search (it took 0.72 of the nodes to
depth 11, 0.61 to 18) and read level at 400,000 nodes (-9.6 +/- 24.5; the cut and PV form
-5.2 +/- 24.0); a saving that grows with depth is what passed at 30+0.3 in E109 and E112. An
earlier run on master stopped at 66 games for no recorded reason. E174 benches 693,496. Against
HEAD then (bench 880,653), [0, 10], Hash 128 each, 8.5 hours: +667 -617 =1716, pairs
[39, 329, 725, 357, 50]. HEAD's clock fell under 1.25% of its base in 46 games and E174's in 21,
every one a loss, so 25 of E174's 50 more wins came from games where a clock ran out; without
those games it reads about +3. Whether IIR keeps the clock from collapsing or those games were lost
anyway, the log cannot say.

## E177: 39 exact inputs to the head, now that it carries the board

**Verdict:** Stopped, by the user after quarter fits: all 39 inputs -6.6e-4 against the control,
under the 0.001 set beforehand and inside seed noise; no match. **Area:** network.

After E143 the head's dead units fell from 37 of 128 to 4, so the inputs E35, E57 and E130 found
the network did not need went to the first head layer again, 39 scalars in three groups: A, 11
counters the board keeps (stones in hand, empty squares, walls, top flats); B, 18 bit operations
(buried stones, tallest stack, edges touched, 2x2 blocks and the like); C, 10 from a flood or move
generation (E130's `road_cost()`, a road by spread, group count). In `external/build/e177`, benching
880653 as HEAD then. Quarter fits in E146's recipe, seed 0, averaged against results: the control
q-ctl-s0 0.440627, all 39 0.439965 (-6.6e-4, ahead at every epoch by 5.6e-4 to 9.3e-4), A alone
0.440391 (-2.4e-4, within a seed); two quarter seeds differ by 4e-4 to 8e-4. The user stopped it
there: A and B together ran three epochs, about level with A, and C alone never ran, so B and C are
not told apart. A livelier head uses exact inputs a little more than the old one (E57 read nothing
on full data), not enough to pay for a flood. Any inputs on took a fit 22 minutes against 13, for A
alone as for all three, so the time is in carrying the inputs, not the floods.

## E178: master's 6x6 fit over 32 epochs for 16

**Verdict:** Not kept, level: 32 epochs averaged 0.435732 against results to master's 0.435471
(+2.6e-4), inside what two seeds differ by; no match played. **Area:** network.

Master's fit (E143's f-nolin) was not overfitting when it ended: fit and held-out losses were
0.0104 apart at epoch 1 and 0.0021 at epoch 16, held out still falling 0.001 an epoch (E92's 24
epochs had lost to 16, but on half the positions with filters every size shared). The same recipe,
list and seed ran with the cosine over 32 epochs, 1.27 billion positions, 5 h 38 m
(`external/build/e178`, each epoch's weights kept as `f32/e01` to `e32`). Held out it read 0.481012
to 0.481057 (-0.5e-4), and the two fits sat together at every point of the cosine: the held-out
loss follows the rate, not the count of passes. Twice the steps lowered the fit's own loss by
1.5e-4 and held out by nothing, E61's plateau again. No epoch's own weights beat the averaged ones.

## E179: groundwork for gen 19: the cost of 5,000 nodes, a tune that bought time, rare stacks

**Verdict:** Measurement, 5,000 soft nodes a move played -554 +/- 31 against 20,000 at 5.7 games for
the time of one; nothing kept in `src/`, the choices left to a five-arm pilot. **Area:** data,
tuning.

The plan for gen 19 was volume, about ten billion scored 6x6 positions at 5,000 soft nodes a move,
with more of the middle game and the end where stacks are rare. Groundwork before any server, in
`external/build/gen19` with engines from 89abd0e:

**Budget.** A soft budget ends on the iteration that crosses it, so 5,000 is about depth 5 to 7 and
20,000 depth 8 to 9. E123's values, which played gens 17 and 18, against themselves at 20,000, Hash
16, 2000 games: at 5,000, +22 -1864 =114 for 0.176 seconds a game, 5.7 games for the time of one;
at 10,000, **-253 +/- 15** (+176 -1421 =403) for 0.438 seconds, 2.3 games. Games were 96 plies, 86
scored, at every budget. E69's "more games beat deeper scores" was 20,000 against 60,000; nothing
had measured a fit this far down.

**Noise.** 2,076 held-out gen 17 positions searched from a cleared table (`noise.c`; a game carries
its table, so every budget reads a little worse here than in datagen) sat 1.80 flats / 0.094 in
chance of winning (rms) from the 1M-node score at 5,000 soft, 1.63 / 0.084 at 10,000 and
1.44 / 0.075 at 20,000, with losses against results of 0.4401, 0.4345 and 0.4263 to 1,000,000's
0.4101: a quarter more noise than 20,000, most at the end (0.135 against 0.103 with under four
stones left). The side ahead agreed with the deep search 96% of the time at every budget.

**The tune at 5,000.** HEAD's defaults then lost to E123's values at 5,000 soft nodes by
29.6 +/- 13.3, so SPSA started from E123's (`--softnodes 5000`, 40,000 pairs, 49 tunables). The
candidate PASSED against E123's values on [0, 5], Hash 16, at 752 games (+387 -213 =152,
+81.9 +/- 22.7) and read **+89.3 +/- 13.6** over every opening, but lost **-110.0 +/- 13.6**
(+472 -1085 =443) to E123's values at 7,500. It prunes less (bench 1,800,527 to E123's 716,578),
so runs further past a soft budget: 0.260 seconds a game to 0.176, 48% more, while E123's at 7,500
cost 0.314, a fifth more, and at the candidate's own time would still be ahead by something like
50. A tune at soft nodes is paid in time it does not see; E123's own +37.6 cost 19% more time a
game, so that pass was partly this too. Not worth playing; a tune that holds the time a game was
not built.

**Stacks.** Of gens 16 and 17's 1,357.5M fitted positions (`census.c`; the playing network's
held-out loss 0.4355), 46% have seven stones or fewer left. What is rare is the kind of stack: ten
or more on 1.5% of boards, and 1,218 of the 2,270 stack names by stage each on fewer than 3 boards
in 10,000. Against results the network is no worse on tall stacks until the very end, where ten or
more costs 0.017; E138's "error doubles with the tallest stack" was against the deep network's
scores, which this does not measure.

**Books** (`g19books.c`, checked by takref): *branch*, gen 16 or 17 positions from ply 30 on with a
stack on under 1 board in 1,000 of its stage, half one legal move off; *tall*, 50 to 90 made-up
plies piling onto the tallest stacks; *late*, made-up plies until a side has 2 to 8 stones left. In
300 games a kind at 5,000 nodes they put 65.5%, 52.1% and 97.0% of positions at 0-7 stones left and
5.7%, 6.1% and 10.1% with a tallest stack of 10+, against self-play's 36.3% and 1.5%, fitting 41,
53 and 27 positions a game to its 76, about as many a second.

**Leaving the search's choice.** In 200 self-play games at 10,000 soft nodes, datagen's random move,
tried one ply in ten and played if a search of it comes within 40 of the best, was played 92 times
of 1606 tried, 0.5 a game. A second choice (`--second`, datagen tree only) searches again without
the best move to the depth it was found at, cheap on the same table, and plays its choice if within
40: tried one ply in four of the first 30 after the opening, it was played 587 of 1452 times, 2.9 a
game (1.7 from gen 17's swings book), in 94.6 seconds to the random move's 94.3 and none's 91.1. A
ply so played carries no score, 3% of a game's positions.

Nothing was kept in `src/`: the budget, the way to leave the search's choice and the kinds' shares
were left to a pilot of five arms on equal machine time, 20,000, 10,000 and 5,000 nodes with the
random move and 10,000 with none and with the second choice.

## E184: a score for every move, and the prior fitted towards them

**Verdict:** Not kept, every target and width ordered held-out moves as the shipped prior did, the
best-scored move first 24% of the time and in the first eight 70%; no fit was played.
**Area:** prior, data.

The games tell the prior only the search's move, so the user proposed a score for every move.
`yapper movescores`, a scratch tree's command, searched every legal move's reply to depth 5 for
226,064 positions of gen 17's 6x6 games, 25.1M scored moves in a file kind of its own, magic
`YMS1` (`external/data/e184/d5`).

`policyfit` fitted 212,134 positions, each fit scored on 13,930 held out as the engine plays it, by
how often the best-scored move comes first and in the first eight: the shipped prior of the time
(gens 10-11, 2.25M positions of games) 24.18% and 70.32%; towards the game's move 23.88% and
70.30%, or 23.78% and 70.31% without positions where it gives up over 100; towards the best-scored
move 23.97% and 70.51%; towards every move by exp((score - best) / temp), 23.96% and 70.09% at
temp 50, 23.71% and 69.63% at 100, 22.99% and 68.85% at 200; temp 100 with half the game's move
24.03% and 70.20%. Wider, in the fitter alone, 15, 31 and 63 hidden units towards the game's move
and 31 and 63 towards every move at temp 50 and 100 fitted better with width and held out the
same, the best-scored move first 23.62% to 24.42%.

So any target at any width orders as the shipped prior does, half a point being the held-out set's
noise (temp 200 reads lower): the other moves' scores teach this network nothing about their
order, and the limit is what the 1,314 features can say about a move, not the games (E100), the
target or the width. Softer targets change only the spread, which matters only to a rule that
reads the probability (E182, E183), and the first move lost outright a point less often. No fit
was played: none orders differently enough to. What was left of the idea: the data as a yardstick,
the scores calling the game's move best only 62% of the time, and E104's filters prior fitted on
it. Not tried. Work in `external/build/e184`.

## E186: would a better book shorten an SPRT?

**Verdict:** Kept, a longer book by the same rule, `6s_4ply_12k.txt`, now the book of every
self-play test, since a repeated opening's pair scores in one match correlated +0.114 +/- 0.013 at
30+0.3 on the 1,000-opening book; a book picked by balance or for fewer draws was not shown to
shorten a test, and the lopsided book queued to check it was dropped by the user before it
finished. **Area:** harness.

The user's idea, from chess, whose self-play draws nine games in ten on even openings: testing on
slightly lopsided ones cuts its tests by a large factor. Here 56% of games are drawn at 30+0.3 and
44% at 8+0.08. No game was played: 85,690 self-play games at 8+0.08 and 32,664 at 30+0.3, all on
`6s_4ply.txt`, were read (`external/analysis/book1204`).

**Balance.** The book, kept for a depth-6 score near the median, is wide by results (at 30+0.3
white scores 0.29 a tenth of the way up, 0.74 nine tenths up), but classed by white's score in
every other match, the signal of matches off level read +0.051 to +0.055 in the three most lopsided
fifths against +0.039 and +0.042 in the two most even at 8+0.08, each +/- 0.006, two standard
errors at most, and leaned the other way at 30+0.3, +0.043, +0.030 and +0.021 by thirds, each
+/- 0.010, with no fall in variance. By draw rate no order held at both clocks. A fifth either way
is not ruled out; it would take about 4,500 pairs on each book to see.

**Repeats.** A `[0, 5]` test averages 5,250 pairs, so each of 1,000 openings comes round five
times. A repeated opening's pair scores in one match correlated **+0.114** +/- 0.013 at 30+0.3 (a
neighbouring opening's -0.001) and +0.058 +/- 0.016 at 8+0.08, so 5,250 pairs carry what about
3,500 would and error rates asked for at 5% come out nearer 13% by Wald's approximation, an
estimate from the correlation, not a count of wrong verdicts; a test over in 1,000 pairs is
untouched. Four plies give 44,000 positions on 6x6 after turning and mirroring, so the fix was
`tests/books/6s_4ply_12k.txt` by the same rule (`mkbook.py --count 12000`), 24,000 games before any
opening returns: long tests made worth their length, not shorter. New tests took it, tests already
begun stayed on theirs (E187 later began the short ones again on it), and `mkbook.py --scores` was
made to write every opening tried with its score.

**Fewer draws.** A depth-6 score follows white's result at 30+0.3 with a correlation of 0.87, so a
book could draw 42% for 64%, and the median rule keeps the most drawn; but what leaves with the
draws is the other side's wins. Classed by that score at 8+0.08 the signal was level and the least
drawn fifth varied 13% less, which would be a test 13% to 19% shorter, the most even fifth reading
lowest at 0.72 of the book's worth; at 30+0.3 the variance did not fall, and a three-result model
put 5% between best and worst.

**The check** was queued as two matches of HEAD then against E112, 2,000 games each, one on
`6s_4ply_12k.txt` and one on `6s_lopsided.txt` (12,084 openings scored between 100 and 250 either
way); a book would have earned the place only by a lead of 20% or more. Begun at 30+0.3, both moved
to 8+0.08 with the queue's other long tests, the games played there set aside. The user dropped the
lopsided book as not worth the games: its match left the queue at 166 games, not read, and the book
was deleted. The user ended the even book's match at 522 games as enough to settle on the book:
+255 -74 =193, **+125.7 +/- 22.8**, pairs [6, 19, 77, 106, 53], 37% drawn, a pair's score 0.730
+/- 0.070 standard deviations off level (`bookcheck.py`), no opening played twice. With its other
half gone it compares no books; it shows the new book giving a clear result on 261 fresh openings,
and the case for the book rests on the repeats above. **Stopping decided games** at 5 flats or more
for four moves a side saves 7.5% of the time and is wrong in 0.7% of the games it stops (at 3
flats, 18% and 8%), on 9,558 games: not worth a rule.

## E187: the queue pruned, and its short tests begun again on the new book

**Verdict:** Stopped, four tests at 30+0.3 past 2,000 games and level or below ended by the user,
none at a bound; six short ones begun again on `6s_4ply_12k.txt`. **Area:** harness, search.

With the queue paused for E186's book, the user had it pruned by games played, not by which way a
test leaned: past 2,000 games and level or below, stopped for good; about 1,000 games or fewer,
begun again on `6s_4ply_12k.txt`; never started, moved to it. All at 30+0.3, `[0, 5]`. None of the
four stopped reached a bound, so none FAILED; each is left as not shown to gain:

| Test | Games | Result | LLR, bounds at 2.94 |
|---|---|---|---|
| E176 history in the reductions | 5,372 | +1160 -1158 =3054, **+0.1 +/- 5.3**, pairs [69, 617, 1308, 627, 65] | -1.59 |
| E80 `lmpbelow`, fewer late moves under alpha | 4,186 | +916 -916 =2354, **0.0 +/- 6.1**, pairs [61, 466, 1027, 490, 49] | -1.30 |
| E52's r3, no null move | 2,402 | +510 -536 =1356, **-3.8 +/- 7.6**, pairs [27, 268, 637, 242, 27] | -2.05 |
| E105 a ply off a non-singular table move | 2,092 | +460 -471 =1161, **-1.8 +/- 8.5**, pairs [25, 248, 512, 235, 26] | -1.14 |

E176 and `lmpbelow` had been 2.7 and 2.1 times round the old book, so by E186 their intervals are
about a tenth too narrow; a gain of 5 is at the edge of each even so. The null move stays: a
removal counts as harmful only when it gains.

Begun again, the games so far set aside and not counted: E180 tt_pv (1,022 games, +2.7 +/- 12.2),
E159 aspiration widened from the score, held (778 games, -3.1 +/- 13.6), E117 ProbCut only at cut
nodes (342 games, -14.2 +/- 21.0), E174 a ply off any node with no table move (342 games,
-10.2 +/- 20.3), E182 LmpSpare (180 games, -13.5 +/- 31.0) and E113 PriorDrop (164 games,
-6.4 +/- 32.5). E181, E183, E156's line products and E144's ring and regime buckets had not
started and only changed book; E175's candidate, then held at 4,760 games and +3.0 +/- 5.6, was
neither short nor going nowhere and stayed on the old book. This was the one exception to a
stopped test never being started again: the book changed under every test at once, and the line
was drawn by length alone (`external/analysis/book1204/requeue.py`).

## E185: a prior that reads the position once, designed from nothing

**Verdict:** Kept, in place of policy.c, and passed at both rungs: on master 9b6dcd0 against
master 880653 (policy.c), **+16.1 +/- 9.3** over 2,208 games at 8+0.08 and **+11.9 +/- 7.8** over
2,508 at 30+0.3, [0, 5]. As staged it passed its screen, +12.5 +/- 8.0 over 3,126 games at
8+0.08. Far more accurate, and stronger at equal nodes, +16.7 +/- 16.3 over 1,000 games at 100,000
nodes a move and +20.3 +/- 19.4 over 600 at 400,000. **Area:** prior.

E184 left policy.c's features as the limit, and the user asked for the prior to be designed again
with nothing kept: read the position once, and score every legal move from that. A lab in PyTorch
(`external/build/e185`: `pxport.c` writes positions with their legal moves as numbers into a table
of all 4,572 moves of a 6x6 board, `prior_lab.py` fits shapes on the card) read every shape on
E184's 13,930 held-out positions, where policy.c names the game's move 20.78% of the time, puts
the best-scored move first 24.18% and in its first eight 70.32%, and has a first move that loses
outright 15.66%.

One vector for the whole board with a row a move, the cheap shape first proposed, read 8% to 17%
by the first of those: a move has to see what stands on and around its own squares. What works is
one layer in which a square's vector is a sum of rows for what stands on each square of its 3x3
window, clipped, each move then scored from the vectors at the squares it touches against a row
for what it does there, plus the whole board's vector against a row of the move's own: 26.98%,
30.39%, 79.46% and 10.25% on 5.3M positions, with nothing gained from a wider window and 0.7 of a
point from policy.c's road facts, less than they cost. What is free where it plays added more: a
row for each whole stack, a spread's source read against each landing, local rows by what tops the
square, the board's vector sent back into every square. That shape drawn towards a six-block
teacher (37.75%, 41.45%, 90.65% and 4.31% itself, far too dear to play) on 21M positions is the
candidate, **30.37%, 34.07%, 84.14% and 7.82%**. Fitting turned to one orientation lost 1.2 points,
a smaller squeeze and local read lost one, and 96 wide for 64 gained 0.7 for a list a sixth dearer.

In the engine's integers (`p2gen.c`, within a tenth of a point of the lab on the yardstick) the
candidate's list is 0.94 of policy.c's in a timing loop and 1.30 inside a search, 12.2% of its
time for 9.9%. Timed part by part there, reading the position costs what it does in the loop and
a move's dot products 16.7 cycles each for 9.3, the mix of moves being the same: some 80 nodes
pass between lists, so a list starts with none of its rows in the cache, and asking ahead for the
moves' rows moved the waiting without shortening it. What held: dot products eight at a time,
8-bit weights at a scale a row, no cache of the parts, the stacks read once, and each square's sum
built and clipped in one pass. The stacks' own rows do not fit 8 bits. Turned to one
canonical orientation before it is read, with the mean taken where turns tie, every move's prior
is the same on a position and its mirror images: 0 of 938,455 differed on real games played again
turned, where 936,243 did as fitted, and turned against unturned was level in play. Bench 847,691,
the same with no CPU assumed; 880,653 with the prior switched back.

At 100,000 nodes a move the first form beat policy.c by +23.0 +/- 15.5 and the candidate beat the
first form by +16.7 +/- 17.0, 1,000 games each; at 400,000 the candidate beat policy.c by +20.3
+/- 19.4 over 600, so the gain does not shrink as the search grows, and what the clock can take
back is a list's cost, some 3% of the search's speed. Read from depth 3 for 4 the first form gained
+17.0 +/- 16.3 at equal nodes and was losing at 8+0.08, -10.8 +/- 13.6 after 1,062 games when
stopped: its lists still decide where it can be read, as in E100. Weights of 3 and 8 for 5 were
level and worse. Move-count pruning from a base of 9 and 18 for 13 and 26 gained +16.7 +/- 16.6 at
equal nodes with the new prior and +8.3 +/- 16.3 with policy.c: a test of its own.

Counted inside searches as E113 counted policy.c, the new prior's probability says much more of a
move after the first: the reduced moves it gives 10% or more are 5% of the reduced and 36% of
those that beat alpha in full, for policy.c's 22%; those under 1% are 53% and 8.5%, for 42% and
13%; and move-count pruning drops half as many moves that would have beaten alpha. Switches that
read the probability for the reductions and the pruning are built, off by default, and queued as
E188 to E190 in place of the tests of policy.c's probabilities.

The shape is not short of data: 85M positions for the candidate's 21M, at the same count of steps,
read level on the yardstick (30.67% and 30.65%) and a little behind on every loss, and both gained
0.3 of a point on the candidate by their steps alone. Nor are match games a better target: the
candidate reads the moves of 36,023 games played at 30+0.3, searched to depth 17 on average, as it
reads datagen's (30.39% for 30.71%), and fitted on with them it moves half a point their way and
gives a third of one back on datagen's. What is left for accuracy at this size is width.

In `src/` it is `prior.c`, its weights the integers of `nets/prior6.bin`, and `policy.c`,
`policyfit` and `nets/policy.bin` are gone. The weights staged are the candidate's recipe fitted
for 8 epochs, at the user's word: it played the candidate +12.5 +/- 16.1 over 1,000 games at
100,000 nodes, and every match against master above was the candidate's, so the build that ships
had a test of its own: at 8+0.08 against master (880653), 6s_4ply_12k, it passed [0, 5] at 3,126
games, +790 -678 =1,658, **+12.5 +/- 8.0**, pairs [65, 341, 665, 401, 91], LLR 2.95, no game lost
on time. `prior.c` is the scratch code that played, node
for node: with either fit's weights, on the bench's 6x6 positions and on 110 positions to depth 13
(43,108,384 nodes with the staged ones). Selftest holds every move's prior the same under the
board's eight turns and with the colours exchanged. Bench 871,561, the same from the release,
tune, generic and debug builds; the other sizes order their moves by hand until theirs are
fitted, which was begun the same day.

The screen's LTC test waited behind gen 19's pilot and was replaced, unplayed, by a test of
master once E191, E193 and E195 were in: on 6x6 that is this prior, the same node for node, with
E195's lists 2.0% cheaper. Against master 880653, `6s_4ply_12k`, both rungs at [0, 5]: at 8+0.08
it passed at 2,208 games, +560 -458 =1,190, **+16.1 +/- 9.3**, pairs [43, 226, 476, 304, 55], LLR
2.96; at 30+0.3 it passed at 2,508, +525 -439 =1,544, **+11.9 +/- 7.8**, pairs [25, 257, 616,
319, 37], LLR 2.98. No game was lost on time at either control. At 30+0.3 a clock fell under 1.25%
of its base in 66 games, 41 of them the old prior's, and the side whose clock fell lost every one.
Without those games the score is +10.0, so the gain does not come from the clock. The 5-epoch
fit's own test at 30+0.3, the first of all, was closed on the user's call at 5,498 games: +1,120
-1,030 =3,348, **+5.7 +/- 5.2**, pairs [47, 625, 1,350, 645, 82], LLR 2.24 on [0, 5]. It was
above zero, and the fit that ships had passed on its own. None of the three ways of reading the
probability in the search paid, E188 to E190. Full write-up in `external/experiments/E185.md`.

## E188: move-count pruning from 9 and 18, with the new prior

**Verdict:** Not kept. Level at 8+0.08: **+0.3 +/- 5.3** over 6,758 games, LLR -1.55 on [0, 5],
closed there on the user's call. **Area:** prior, search.

With E185's prior, move-count pruning from a base of 9, or 18 when improving, in place of 13 and
26 gained +16.7 +/- 16.6 at 100,000 nodes a move. With `policy.c` it gained +8.3 +/- 16.3, so
the change needed a test of its own. It is two defaults in `src/tune.h`, `LmpBase` and
`LmpImprovingBase` (bench 1,062,709). It played master 9b6dcd0 at 8+0.08, `6s_4ply_12k`, seed
1881: +1,542 -1,537 =3,679, pairs [125, 849, 1,442, 822, 141]. The gain at equal nodes did not
reach the clock, and the interval holds nothing near the 5 the bounds look for. Screens of E188 to
E190 on the 5-epoch fit's build were removed after 102 to 132 games, when the queued tests were
rebuilt on the prior that ships. Full write-up in `external/experiments/E188.md`.

## E189: a ply more reduction for moves the prior gives under 1%

**Verdict:** Not kept. FAILED at 8+0.08: **-6.6 +/- 7.7** over 3,104 games. **Area:** prior,
search.

Counted inside searches (E185), the moves the new prior gives under 1% were 53% of the reduced
moves and 8.5% of those that beat alpha when searched again in full. For `policy.c` they were
42% and 13%. A ply more for them took 0.89 of the nodes to depth 13 on 110 positions. A switch
reads the probability as the list is scored and marks the move in the two low bits of its score.
`LmrLowPlies` is added to the reduction of a move under `PriorLow` ten-thousandths of the list:
here 1 ply under 100 (bench 1,086,507). It played master 9b6dcd0 at 8+0.08, seed 1891: +670 -729
=1,705, pairs [64, 399, 674, 362, 53], LLR -2.95. The switches stay out of `src/`, in
`external/build/e185/levers`. Full write-up in `external/experiments/E189.md`.

## E190: a ply less reduction for moves the prior gives 10% or more

**Verdict:** Not kept. FAILED at 8+0.08: **-5.6 +/- 7.2** over 3,670 games. **Area:** prior,
search.

The reduced moves the new prior gives 10% or more were 5% of the reduced and 36% of those that
beat alpha in full. For `policy.c` they were 5% and 22% (E185). A ply less for them took 1.08 of
the nodes to depth 13. It uses E189's switch, at `PriorHigh` 1000 and `LmrHighPlies` 1 (bench
1,165,197), and played master 9b6dcd0 at 8+0.08, seed 1901: +828 -887 =1,955, pairs [86, 451,
813, 406, 79], LLR -2.97. The moves this prior rates highly beat alpha more often than
`policy.c`'s did, but searching them deeper cost more than it found. Full write-up in
`external/experiments/E190.md`.

## E191: a prior for every size

**Verdict:** Kept: each size from 3x3 to 7x7 has the new prior, fitted on its own games, where
it had none since E185; level with the old prior at 2+0.02 on every size it could be told on, 500
games each. 8x8's fit was paused a seventh of the way. **Area:** prior.

E185's prior is 6x6's: every move of a board has a row and its layer reads every square. The same
shape was fitted for each other size on gen 18's games of that size, about 21M positions each, one
ply in two, 8 epochs, no teacher. On held-out positions the fits name the game's move 70.2% of the
time on 3x3, 46.1% on 4x4, 35.5% on 5x5 and 27.9% on 7x7. `prior.c` holds a set of weights a size,
`nets/prior<N>.bin`, and builds the tables of the size in play only, beside the value network's,
before a search; the code that reads a position is compiled once a size. A converter from the
lab's fit writes the committed `nets/prior6.bin` byte for byte. On exactly the fits' own held-out
positions the engine names the game's move within 0.12 of a point of their floats from 4x4 to 7x7,
and 1.9 below on 3x3, where 2.2% of the squeeze's units pass the 7 bits the engine reads them in.

Checking the ports found a bug: a spread's landing is read by its source through a role that 7x7
numbers to 335 and 8x8 to 447, and it was held in a byte. Westward spreads of two hops and more on
7x7 read the wrong rows, and the engine's logits stood a median 2.8 nats from the fit's at a
position's worst move; held in 16 bits, 0.32, as on 5x5.

Against the old prior (master 880653, policy.c on every size) at 2+0.02, half komi 4, 500 games:
4x4 +0.7 +/- 10.1 (353 drawn), 5x5 -9.7 +/- 18.3, 7x7 -13.2 +/- 26.4 with the fix (+22.3 +/- 28.6
without it). On 3x3 every pair split one game each, its result set by the opening. Bench 932392,
the same from the release, tune, generic and debug builds; the eight 6x6 positions unchanged.
Full write-up in `external/experiments/E191.md`.

## E192: the new prior made cheaper with nothing changed

**Verdict:** None kept: eight rewrites of the prior that leave every logit as it was, none of them
cheaper in a search; a list stays 1.36 of policy.c's. **Area:** prior, speed.

The user asked for 6x6's list to cost about what policy.c's did. Timed inside real searches (12
positions at a million nodes, each build pinned to one core at high priority, builds interleaved
round by round), a list of E191's prior cost 13,100 cycles for policy.c's 9,600, 12.3% of the
search for 9.5%. Every rewrite gave the same logits as the build it came from, on 20,000 held-out
positions of every size and to the node on 110 positions to depth 13. Leaving empty cells out of
a square's sums, the second clip in one saturating add and a byte pack, and no clearing of the
squares the marks miss each cut its own part by 130 to 320 cycles, and together left the total
level, 13,166 for 13,108. A move's row on a line of its own with its facts coded in 16 bytes, a
move's number worked out from its bits, and the parts' dot products queued and taken eight or four
at a time were each 1,000 to 4,000 cycles dearer; asking early for a stack's rows or for the next
eight moves' was level or dearer. No list in these searches had tied turns, and 31% of the layer's
inputs are zero, too few for skipping them to pay. What the list costs is set by what these leave
alone, the stack table's 2.6 MB and the moves' 439 KB, read cold. A cheaper list needs a cheaper
prior, a narrower trunk or a squeeze or stem in 8 bits, each a fit and a test of its own; the
difference is some 3% of the search's speed against E185's +17 at equal nodes. Full write-up in
`external/experiments/E192.md`.

## E193: 8x8's prior

**Verdict:** Kept: 8x8 has the new prior, E191's last size; level with the old prior at 8+0.08
over 500 games. **Area:** prior.

E191's recipe on gen 18's 8x8 games, 21.1M positions, 8 epochs, carried on from where the user had
paused it. Held out it names the game's move 25.4% of the time and has it among its first 8 74.1%;
the engine, on exactly those 1,402,050 positions, 25.3% and 74.0%, as close as 4x4 to 7x7. The
file is 15.7 MB, 32,704 moves and 448 sources, none of its weights past 8 bits. At the start of a
game it searches some 5% slower than the old prior. Against the old prior (master 880653) at
8+0.08, since engines flag on 8x8 at 2+0.02, half komi 4, `8s_4ply.txt`: **+11.1 +/- 25.6** over
500 games, no game lost on time. Selftest now checks 8x8's prior too, 661,782,674 checks; bench
932392, the same from the release, tune, generic and debug builds. Full write-up in
`external/experiments/E193.md`.

## E194: gen 19's pilot, five ways to make data fitted on equal machine time

**Verdict:** Done. On equal server-hours 5,000 nodes a move beat 10,000 (+10.7) and 20,000
(+60.9), and 10,000 beat 20,000 (+49.8), all PASSED at STC. The new kinds at 22.5% FAILED (-8.3)
though they read free held out, and both changes to the random move FAILED (-5.1, -9.8): gen 17's
random move stays. **Area:** data.

E179's pilot ran on 8 CPX62 from 2026-12-04 01:07 to 12-06 02:42, about 389 billed server-hours: 79
rounds a box, the five arms in turn, then 9 rounds of E179's kinds at 10,000. It made 52,066,432
games and 3,462,667,006 scored positions, every file checked at home and on the storage box.
E123's values played every arm, on the datagen tree with `--second` (bench 716578).

Each arm's whole rounds were taken up to 58.3 server-hours, the least any arm took, timed from the
boxes' own file times. Each was fitted from scratch on master's 6x6 recipe (E134's: 16 epochs,
decay 0.01, smooth 4, seed 0) by a4b785c's trainer. Losses against results on held-out games no
fit saw (lower is better): gens 16 and 17's normal games (9.43M positions), the 20,000 and 5,000
arms' and the kinds':

| Fit | Data | Positions | Gens 16-17 | 20k | 5k | Kinds |
|---|---|---|---|---|---|---|
| master | gens 16-17 with kinds (E143) | 1,357M | 0.4394 | 0.4516 | 0.4783 | 0.4949 |
| a20 | 20,000, 58.5 h | 185M | 0.4409 | 0.4526 | 0.4826 | 0.5132 |
| a10 | 10,000, 58.3 h | 436M | **0.4390** | 0.4509 | 0.4790 | 0.5010 |
| a5 | 5,000, 58.3 h | 1,079M | 0.4391 | 0.4513 | **0.4773** | 0.4943 |
| a10n | 10,000, no random move, 58.3 h | 465M | 0.4396 | 0.4516 | 0.4794 | 0.5028 |
| a10s | 10,000, second choice, 58.0 h | 411M | 0.4392 | 0.4513 | 0.4794 | 0.5023 |
| a10kinds | a10 with 22.5% of its hours on kinds | 438M | 0.4391 | 0.4509 | 0.4789 | **0.4902** |
| a5p | 5,000, a20's bytes, 10.2 h | 186M | 0.4434 | 0.4559 | 0.4816 | 0.5121 |

**Budget.** The same time buys 2.4 times 20,000's positions at 10,000 and 5.8 times at 5,000, and
both are 0.0018 ahead of 20,000 on gens 16 and 17. Against the 20,000 arm's own scores a5 is
nearer than a20 is (0.4850 to 0.4884). At equal positions a 5,000 label costs 0.0025 (a5p against
a20), which 5.8 times the positions more than bought back here. Not measured is how that trade
moves at ten billion positions: the label's cost stays while more positions return less.

**Kinds and the random move.** a10kinds is level with a10 on every normal yardstick and 0.0108
better on the kinds, E134 again; a5 was 0.0067 better there with no kind rounds at all. No random
move (6% more positions) and the second choice in its place were 0.0005 and 0.0002 behind a10 on
gens 16 and 17, inside the spread of one recipe's fits.

One fit a recipe, so each SPRT measures two fits: #44 a10 against a20, #45 a5 against a10, #46 a5
against a20, #47 a10kinds against a10, #48 a10s and #49 a10n against a10, at STC [0, 5] alone:
on the user's word, an LTC test of each would take too long.

| SPRT | Dev against base | Games | Elo | Verdict |
|---|---|---|---|---|
| #44 | a10 against a20 | 850 | +49.8 ± 17.3 | PASSED |
| #45 | a5 against a10 | 4,280 | +10.7 ± 7.3 | PASSED |
| #46 | a5 against a20 | 680 | +60.9 ± 18.9 | PASSED |
| #47 | a10kinds against a10 | 3,196 | -8.3 ± 8.3 | FAILED |
| #48 | a10s against a10 | 4,572 | -5.1 ± 7.0 | FAILED |
| #49 | a10n against a10 | 2,732 | -9.8 ± 8.9 | FAILED |

The budget results add up: 49.8 and 10.7 make 60.5, against 60.9 measured. Play ranks the budgets
as the search scores did (5,000, 10,000, 20,000), not as results did, where 10,000 and 5,000 were
level. The three failures are each inside the 10 to 20 Elo that fits of one recipe differ by, so
they say the kinds and the two other ways off the search's move bought nothing in play, not that
they cost; the held-out losses had said as much for the random move. nntrain took 2.8 GB plus 1.74
GB a GB of games; a5's 7.8 GB came to 17.0 GB, about all this machine has beside the desktop. Full
write-up in `external/experiments/E194.md`.

## E195: 6x6's prior brought to policy.c's cost, nothing retrained

**Verdict:** Kept, three exact speedups: a cache of the prior's lists, its arithmetic eight lanes at
a time, and its second clip one saturating add. The same tree **2.0% faster** than master, and a
list 1.04 to 1.08 of `policy.c`'s cycles inside a search where it was 1.37. **Area:** prior, speed.

E192 left a list of 6x6's prior at 1.36 of `policy.c`'s inside a search, and the user asked for
1.0 without a refit, 8 bits allowed. Counted in searches, a list comes once every 62 nodes and a
search asks again for 22.6% of them on fresh positions, 24.9% along a game with the table kept,
when it comes back to a node deeper or on another window. So `search.c` keeps them: 2^17 entries by
the position's key with the last two moves, pointing into a ring of 2^23 logits in 16 bits, where
every logit of 17.2M counted fits. An entry holds only the generator's whole list and counts while
the ring still holds it, so a hit is what the prior would give; the node asks for its entry as it
starts, since a miss waited some 250 cycles for it. In `prior.c` the squeeze, the layer and the row
sent back finished each output alone; now eight come out of one register, the squeezed units
stored a square at a time with the layer's columns put in that order when the tables are built,
and the second clip is a saturating add and a byte pack, which clips by itself.

Timed part by part (12 positions at a million nodes, builds pinned and interleaved, 7 rounds), the
cache took a list from 1.37 to 1.13 of `policy.c`'s, the eight lanes to 1.09 and the clip to 1.04;
over five runs the staged build read 1.04 to 1.08, at 10.1% to 10.3% of the search for `policy.c`'s
9.9% to 10.2%. Against master on the same trees it ran 2.0% faster over 116 positions at a million
nodes, +1.5% to +3.4% by round, where the whole of `policy.c`'s cost would be some 3% to 3.5%. Left
out: the marks folded into the gather (level, its count of rows guessed wrong), a 96-byte move
record, the parts in groups by their count, tokens without a branch, early fetches, a cache twice
the size, all level or worse. Every stack row held in cache moved their part 5%: the stacks are paid
in arithmetic, so 8-bit stack rows, though only 0.03 of a point less accurate on 1.4M held-out
positions, would cost a widening a row and were not built. The squeeze on 7-bit activations reads
level in accuracy and saved some 180 cycles before the eight lanes; a test of its own if wanted.
Bench 932392, the same from the release, tune, generic and debug builds, and every logit on the 1.4M
positions unchanged. Full write-up in `external/experiments/E195.md`.

## E196: gen 19's main run, and the engine that plays it

**Verdict:** Kept. Master's new prior with E123's datagen values **PASSED** against the pilot's
engine at 10,000 soft nodes, +37.1 ± 15.0 over 1,524 games, and plays gen 19's main run. **Area:**
data.

After E194 the user chose 10,000 nodes over 5,000, which won the pilot by 10.7, as the hedge at
scale, and cut the human openings from this generation. The mix is gen 17's second without them:
variants, swings, off-line seeds, self-play and E124's six quirky kinds, each in its old share of
what is left, with gen 17's random move and none of E179's kinds. People's games had been average
in length at 10,000 (411 bytes a game, the other sets 377 to 445), so the cut leaves a round's
yield where it was.

The pilot's engine was 89abd0e's tree; the candidate is master 9b6dcd0 with the same tune.h, so
E185 to E195's prior is the change. On one core at 10,000 nodes it took 0.449 s a game to 0.445
over 400 self-play games each, level, and the SPRT (match.py at 10,000 soft nodes, Hash 16 as
datagen sets it, [0, 5], 6s_4ply_12k) read the gain on the moves the data is made of: W 623 L 461 D 440,
pentanomial [65, 151, 245, 159, 142]. Bench 716382.

The run: 8 CPX62 from 2026-12-07 12:13, planned as 95 rounds a box of 139,296 games for 6.5B
scored positions. A round took about 73 minutes, not the 64 planned, and made 9.6M scored, and on
2026-12-10 the user ended it early as enough: each box played out the round it was in and was
paused as the next began, so every round kept is whole and the sets stay in their shares. Kept: 59
to 84 rounds a box, 547 in all, 87,520 files, **76,194,912 games and 5,249,533,177 scored
positions**, every file checked at home and on the storage box before its box was deleted, the
last at 00:49 on 12-11. About 674 server-hours, $140, at 7.8M scored a server-hour. With the
pilot's 3.46B gen 19 is 8.71B scored positions in 53.1 GB. Seeds from 70,000,000, files
`m<box>-r<round>-10k-<set>-<seed>.ydg` beside the pilot's.

## E197: a learned key for input buckets, and the capstone's cell

**Verdict:** Measurement. In a probe on the lab's control the capstone's cell, read by each
orientation and merged into 8 or 16 planes by a learned layout, beat the ring in every setting, net
+1.2e-4 to +7.6e-4 where the ring nets -1.5e-4 to +1.5e-4; gates learned from nothing came out as
random keys do. Nothing built in the engine or the trainer. **Area:** network.

The user asked for keys cleverer than E144's, as a king bucket is in chess, perhaps learned.
`external/build/e197/bucket_lab.py` prices a key without a full fit: E155's control (master's
shape in floats, fitted on every eighth file of E138's teacher-relabelled quarter, 24.2M positions,
1.63M held out) is frozen, each bucket's plane begins as the control's filters, and only the planes
are fitted, for one pass. A key is read off (position, view, orientation): a unit reads the board
as its orientation turns it, so its key may too, as E128's quadrant did, and pooling keeps the
score blind to the turn. A key is read against no planes and against itself shuffled, read off
another game's position: the same planes with nothing in them. Gains held out against the teacher,
in 1e-4; flips are the share of a view's units whose plane a move of a game changes:

| Key, planes | Gain | Shuffled | Flips |
|---|---|---|---|
| ring, 4 | +1.5 | -4.4 | 3.1% |
| stage, 4; regime, 4; stackiness, 3 | +0.7, +0.3, -2.5 | | 14.5%, 7.0%, 17.0% |
| capstone's quadrant, 5 | +3.7 | -7.3 | 2.8% |
| capstone's cell, 37 | +2.9 | -25.7 | 5.8% |
| the other capstone's cell, 37 | +2.8 | | 5.8% |
| the tallest stack's cell, 37 | -6.3 | | 13.7% |
| capstone's cell merged to 8, 16, 24 | **+5.0, +5.2, +5.5** | -8.6, -16.4, | 3.6%, 4.9%, 5.5% |
| both capstones' cells merged to 16 | +3.8 | -15.8 | 5.7% |
| learned gates of 8: two tables, two routers | -5.7 to -10.3 | a random key: -11.2 | 10% to 36% |

The layouts are `cluster.py`'s: the 37 cells' fitted planes merged pair by pair, the most alike
first, which left the four centre cells each alone, most of the twelve around them alone, the
outer ring as one, and no capstone. The gates, a table of logits over both capstones' cells or
over six counts and a router of learned sums over the stacks, were fitted soft with their planes
and again by turns of planes then gate; the table did not find the capstone, where an answer is
known, so the fitting failed and not the kind of gate, and the routers changed a fifth of the
units' planes a move. Planes of two keys summed cost two and a half times one key's noise and
drowned.

With the whole network fitted along, less the control fitted on alone the same way: on the 24.2M
the ring +1.4, the 16-plane map +7.6, all 37 cells +8.8; on four eighths, 96.7M, the ring -1.5,
the 8-plane map +2.1, the 16-plane map +1.2, and that map shuffled -23.8. Against results on the
96.7M: -1.8, +6.1, +7.5. So in each of the three settings sixteen planes with nothing in them cost
14 to 24, the capstone's map carries 22 to 25, which pays that and leaves 1 to 8, and the ring
carries 6 and nets nothing. On the 96.7M with the control frozen every key read +11 to +24, the
ring +21.4, because three of the eighths are new to the control and the planes learn what any more
data teaches: no key is priced there, and it was read as one for an hour.

The probe does not say whether a full fit sheds the planes' noise, which is one pass and
unaveraged here; E128's four planes held out 21e-4 to 37e-4 worse on a quarter and 7e-4 to 8e-4
better on all the data. Nor does it say anything of play: E128 and E144's buckets won 26 to 48 at
equal nodes while holding out no better than 8e-4. The match queue gave way for 4 h 52 min.

## E198: the capstone's planes in the engine, and what they cost a node

**Verdict:** Measurement. With master's network copied into every plane, so the tree is master's,
8 planes ran at **0.90** of master's speed on 6x6 and 16 at **0.87 to 0.88**, from 0.83 and 0.79
as first built; one plane through the same code 0.96. Nothing in `src/`. **Area:** network, speed.

E197's step 1 (`external/build/e198`). A network may carry up to 16 planes of filter weights, and
each unit reads the one its side's capstone picks as the unit's orientation sees the board, through
a map over the size's cells and one entry for none; with two capstones each orientation keys on
the one it sees first. The table is E144's packed one, a row an orbit of the squares, made
orbit-major, so each 128-byte piece (a view's orientation) is addressed apart. A view whose planes
are unchanged is carried as master's is; one whose planes changed is carried from a cache of the
last accumulator for its capstone's square and the tokens it was summed from, which adds wrap to
make exact. A network of one plane keeps master's table and code. Every build benched 932,392 and
every keyed selftest passed, now with random networks of three planes under random maps on every
size. Speed by `external/build/e185/race.py`, fixed nodes, one core, rounds interleaved, the queue
paused through `yield.txt`:

| Build | Set a, 300,000 nodes | Set b, later in games | Set a, 1,000,000 nodes |
|---|---|---|---|
| one plane | 0.955 | 0.96 | 0.955 |
| 8 planes, E197's 8-plane map | 0.89 | 0.90 | 0.90 |
| 16 planes | 0.87 | 0.88 | 0.88 |

The first build's carry cost 647 ticks for one plane and 841 for eight against master's 458, the
scoring level throughout. Its assembly showed two functions left out of line and called twice a
carry, each call saving ten vector registers under the Windows convention, a stack probe from a
frame past 4 KB, and nn_derive() saving every register for master's inlined carry before branching
to the keyed one. As one function with a small frame behind a dispatcher it costs 490. A cache
in thread-local storage lost (0.82) where the same as a plain static gained (0.855): thread-local
storage is slow in this toolchain. In search 6.2% of views change planes, nearly all eight
orientations at once; summed from nothing that read half as many rows again as the carries, and
the view cache serves 99.8% of them. What is left of the 10%: about 4% the pieces' addressing,
which master's layout through the same code did not avoid (0.94); 2% key changes; 3.5% the larger
table, 28 MB for eight planes. Two orientations a slice, addresses worked out first, interleaved
planes, the cache written by the carry, the changed view in the same carry, a held-back write and
prefetching each gained nothing or lost.

At E19's 205 a doubling 0.90 costs about 31 Elo, at E144's four to seven a point 40 to 70: eight
planes must win that at equal nodes. Not tried: a 6x6-only table (E127, about 1.5%), planes only
for the commonest tokens, which the trainer would have to fit under.

## E199: fourteen search changes measured before any was played, and where a deep search's nodes go now

**Verdict:** Measurement. Fourteen candidate changes were each counted against a gate fixed
beforehand and none cleared it as proposed; the counts found ProbCut's shallow searches to be 23%
of a search to depth 17 and 30% of one to depth 18, which E200 played and lost on. **Area:** search.

With the search queue's tests ending level, ten readers each took one lens to the code and the log
and returned 35 candidates, 14 lines once merged. For each a sceptic fixed one form and a numeric
gate, and a builder measured a counting copy that benches as master, or the patch, on E108's 110
positions or on Yapper's own games in order (`external/build/dive1209`, full tables in
`external/experiments/E199.md`). Exact and worth nothing to measure: the road-answer filter kept on
in the last-stone phase (0 of 21.7M turned-away moves failed to lose; time to depth 13 on endgame
positions 1.004 of master's), and the count's result as a floor where the mover can end the game
(it would change 0.04% of leaf-search calls). No saving: ProbCut at nodes that must answer a road
(0.982 of the nodes to depth 16, no trend), a failed ProbCut putting back the table entry it
replaced (1.2% of nodes at stake), a second ply off late road replies at either kind of road node,
a wider or a moving aspiration window (1.001 on held-out games), replies that miss a standing road
by spread scored without a search (exact, 1.1% slower to depth 13). No information: a table cutoff
made a killer cuts 0.60 as often as the killer it displaces; continuation history four plies back
carries a tenth to a fifth of what plies 1 and 2 do; cutting continuation history back each search
raised nodes 1.4%; reverse futility is overruled by the node's own table bound at 4 returns in
100,000, and its returns claim too little, not too much. A count of new correction keys could not
tell the slot that gained 49 from the one that gained 5, so it ranked nothing. Three of these
gates could not have seen a gain (a shadow order always ranks behind the order that built the
tree; nodes to depth 11 do not see the main history's own cut), so a table cutoff's credit to
history and the continuation cut are unmeasured, not refuted.

E108's census on today's master: the share under late road replies is 20% to 27% where it was 24%
to 44% before E109, singular's excluded searches hold a flat tenth, and ProbCut's shallow searches
climb from 1.9% of a search to depth 10 to 12.0% at 14, 23.1% at 17 and 29.6% at 18, where E115
had sampled 2%. Searched 6 plies down for 4 from depth 10 they cost a fifth as much a try and cut
as often: 0.984 of master's nodes to depth 14, 0.935 to 15, 0.893 to 16, 0.844 to 17 and 0.823 to
19. Against that, its cuts at depths 10 to 15 are wrong 2.36 times a thousand to master's 1.14,
which failed its gate, and to depth 14 it reports 356 forced roads of 720 where master reports
366. It was queued on the user's word as E200.

## E200: ProbCut's shallow search 6 plies down from depth 10

**Verdict:** Not kept, failed at 3,090 games on -11.5 +/- 7.6 at 8+0.08 on [-5, 0], LLR -2.98.
**Area:** search.

E199's census put ProbCut's shallow searches at 23% of a search to depth 17, climbing six points a
ply. From `ProbcutDeepDepth` (10) the node is searched `ProbcutDeepReduction` (6) plies shallower
for 4 (`external/build/dive1209/probcut-deep`); the standard bench, at depth 9, cannot see it and
reads master's 932392, and `bench 14` reads 15,478,034 to master's 19,077,243. On E108's 110
positions it took 0.984 of master's nodes to depth 14, 0.893 to 16, 0.844 to 17 and 0.823 to 19,
from shallow searches a fifth the cost that cut as often. It went on as an override of two gates
set before it was measured: its cuts at depths 10 to 15 were wrong 2.36 times a thousand to
master's 1.14, against a limit of one and a half times, and at the depths 8+0.08 reaches most of
its saving was a side effect, a store 6 plies short no longer displacing the node's table entry.
To depth 14 it reported 356 forced roads of 720 to master's 366; to depth 17, 219 of 360 to 221.

The screen was non-regression at 8+0.08 with a pass to go to 30+0.3 on [0, 5], the route for a
saving that grows with depth. Against master: +615 -717 =1758, pairs [57, 421, 687, 327, 53], no
forfeit. The accuracy gate was right and the node count was not: at the depth this clock plays the
change saves 2% of the nodes and pays for it in sight, as E116 did. It was never played at
30+0.3, where its saving is. A fail at the screen stands.

## E201: the continuation row two plies back unread

**Verdict:** Not kept, failed at 1,752 games on -14.3 +/- 10.4 at 8+0.08 on [0, 5], LLR -2.97.
**Area:** search.

E162's continuation history adds two rows to a move's score at one weight, `ContWeight` 16: the
row of the move a ply back and the row of the move two plies back. Neither had been tuned. With
the weight split in a tune build (`ContWeight2` for the second row, master's bench at 16 and 16),
four settings were screened against master at 100,000 nodes a move over 1,000 games each, with
+12 set beforehand as the bar for an SPRT:

| Setting | Elo |
|---|---|
| both rows at 32 | -16.3 +/- 16.3 |
| both rows at 8 | +8.3 +/- 16.6 |
| a ply back at 32, two back at 16 | +1.4 +/- 16.2 |
| a ply back at 16, two back unread | +14.3 +/- 16.8 |

The last cleared the bar and was built with `ContWeight2` 0, the table still kept up
(`external/build/dive1209/cont2-off`, bench 966126 in plain, TUNE=on and release). Against master
at 8+0.08: +389 -461 =902, pairs [44, 232, 382, 188, 30], no forfeit.

The screen and the clock disagree by 28.6, near three of their joint standard errors before
allowing that the setting was the highest of four. Some of it is that choice, and the rest is
either chance or the row being worth more at five times the nodes; nothing here tells them apart.
A screen at 100,000 nodes of a setting picked as the best of several is not a reason for an SPRT
at +12. The row two plies back stays read, and the weights stay where E162 put them. A fail at the
screen stands.

## E202: a trainer that leaves the games on disk, and gen 19's first full fit

**Verdict:** The trainer is kept: `nntrain --stream` fits from files it reads a block at a time,
the same network byte for byte where the two can be compared, and within 0.0001 of the in-memory
fit where they cannot. The fit of all of gen 19 is kept as 6x6's network: ahead of master on
every yardstick, it **PASSED** at 8+0.08 on +28.0 +/- 12.7 over 1,282 games and at 30+0.3 on
+17.7 +/- 9.9 over 1,670. **Area:** data, network.

`nntrain` held every game in memory, 2.8 GB and 1.74 GB a GB of games, so E194's a5 at 7.8 GB of
games was about all this machine fits and gen 19's 53 GB is seven times that. With `--stream` it
keeps only an index, 24 bytes a game. Reading counts each file and lets it go; an epoch then
takes the files in a new order, not the games, and a block reads its own files as it makes their
positions, which are shuffled within the block as before. `--held n` scores one held-out game in
n: one game in 16 of every file still stays out of the fit, but a sixteenth of 8.7B positions made
whole would not fit either. `--resume` leaves `fit.ckpt` in the output folder as each epoch ends
(weights, both moments, the running mean, the step and the shuffle's state), and a fit started
again with the same arguments goes on from it. Three things only this many files showed went too:
a search of every earlier path for each path listed, each file's index started at 4,096 games and
cut back (81 KB of the heap a file, 15 GB over 190,000), and a 16 MB buffer for every file read.

Gates, on lists of the pilot's files, each a compare of `net6.bin`:

| Gate | Result |
|---|---|
| No new flag, 3 blocks, against a4b785c's trainer | same bytes, same log |
| One block streamed against the same block in memory | same bytes |
| Streamed over 7 blocks: with `--resume`, with `--held 8`, and run twice | same bytes |
| Killed in its third epoch, the process seen gone, started again | same bytes as never stopped |
| a5p's list (186M positions, 12 blocks an epoch), files shuffled against games shuffled | 0.488346 and 0.479072 against results, to 0.488448 and 0.479193 in memory |

The last is the only one that is not an identity, since an epoch's order differs: the streamed
fit is within 0.0009 of the in-memory one's loss against results at every epoch, within 0.0002
from the fifth on, and 0.0001 better at the end, inside what two seeds differ by. Bench 932392, unchanged; the engine is not touched.

**The fit.** All of gen 19, the pilot's five arms and kinds with the main run: 189,536 files, 53.1
GB, 7,161,589,666 positions to fit after the 1 in 16 held out and the positions a fit never takes.
From scratch on master's 6x6 recipe unchanged (E134's: 16 epochs, lambda 0.7, decay 0.01, smooth
4, seed 0), so the data is the one change, in blocks of 48M with one held-out game in 32 scored.
Read in 5.1 minutes, then 15.8 hours at 2.0M positions a second on the RTX 3070, 59 minutes an
epoch, at 10.5 GB. A first start was lost 47 minutes in to a restart by Windows Update, before any
checkpoint; the fit reported is the one started again from nothing.

Against results on its own held-out games it fell every epoch, 0.472463 after the first to
0.458290 after the sixteenth, by 0.0005 in the last, and the averaged network reads 0.481189 held
out and 0.457626 against results. Those games are gen 19's, so they are no comparison with an
earlier fit. The yardsticks are: E194's seven lists, held-out games alone, against results.

| Yardstick | master | a5 | this fit | to master |
|---|---|---|---|---|
| normal games of gens 16 and 17 | 0.439412 | 0.439090 | 0.437296 | -0.0021 |
| pilot at 20k | 0.451577 | 0.451253 | 0.449187 | -0.0024 |
| pilot at 10k | 0.463679 | 0.462980 | 0.461514 | -0.0022 |
| pilot at 5k | 0.478290 | 0.477326 | 0.476798 | -0.0015 |
| pilot at 10k, no random move | 0.462777 | 0.462093 | 0.460577 | -0.0022 |
| pilot at 10k, second choice | 0.457512 | 0.456789 | 0.455424 | -0.0021 |
| kinds | 0.494868 | 0.494288 | 0.487811 | -0.0071 |

It leads master on all seven, and a5, the pilot's best in play, on all seven: by 0.0005 at 5k,
a5's own budget, by 0.0014 to 0.0021 on the other normal lists and by 0.0065 on the kinds. The
first row says most: master was fitted on gens 16 and 17 and this network has seen no game of
either. The engine reads the fit's positions at a mean of
0.88 hundredths from it and 6 at worst, where the pilot's fits read 0.55 to 0.66 and 2 to 4.

With the network in place of master's 6x6 one the bench is 1007614
(`external/build/gen19/stream/eng`). Against master 984f313 at 8+0.08 on [0, 5], matchq #72, it
PASSED at 1,282 games on +28.0 +/- 12.7, LLR 2.95: +357 -254 =671, pairs [25, 124, 254, 199, 39],
no forfeit. At 30+0.3 on [0, 5], matchq #73, it PASSED at 1,670 games on +17.7 +/- 9.9, LLR 2.98:
+375 -290 =1005, pairs [15, 180, 373, 239, 28], no forfeit. One fit, so the numbers are this
fit's and not the recipe's.

Kept: `nets/net6.bin` is this network. `make check` passes with it, and the bench is 1007614
from the plain, release and tune builds. Not tried: more epochs, though the loss was still
falling at the sixteenth, and the main run's 5.25B without the pilot's.

## E203: a second network asked only near a bar, and a unit that reads a square's row and column

**Verdict:** Measurement; nothing in `src/` changed. A better evaluation is worth what it is worth
only where it lands near the bar the search compares it with. A second network asked at a stand
pat within 50 of beta, 3.6% of nodes, PASSED at 8+0.08 on E91's two networks at +22.8 +/- 11.4
over 1,664 games, where the wider of them at every node had been +8.8. No second tier far better
than gen 19's network was found: by these numbers the rule is worth +20 to +60 with a wider
network fitted on gen 19, a generation of data again and not a step past the architecture.
**Area:** network, search.

Gen 19's fit is worth about 30 (E202), and the question put was what could be worth far more.
Everything ran in `external/build/e203` on a scratch copy of master's source, bench 932392 with
every hook off. The full record is `external/experiments/E203.md`.

**The frontier.** Master against itself at fixed nodes, 400 games a leg: 500,000 against 250,000
is +178.3 +/- 25.7 and 2,000,000 against 1,000,000 is +156.6 +/- 26.1, so 1% of speed is 2.2 to
2.6. Every shape tried in an engine (E91, E139, E155 to E157, E198) gained at equal nodes about
what its speed cost: a heavier evaluation at every node moves along one line, not off it.

**Dead ends.** A search that learns E129's deep network from a few hundred of its answers inside
one tree takes 3.7% of the NNUE's leftover against a 20,000-node search at best, where the deep
network takes 17.0%, and one model over every tree under 1% (3.5M evaluations of 42 games'
searches, both networks on each). Gen 19's network averaged with master's at every evaluation
against gen 19's alone: -3.5 +/- 24.6 over 398 games at 100,000 nodes. From #68's PTN, syntaks
reports Yapper's depth on 2.4 times fewer nodes, which was read as judgement a node; the second
look below found the two engines' depths are not one measure.

**Two tiers.** A search asks an evaluation which side of a bar it is on (beta at a stand pat, beta
plus RFP's margin in the main search, beta at the null move's and ProbCut's gates), and only 13%
of evaluations land within 50 of theirs, 25% within 100 (120M nodes counted). So a first network
answers every evaluation and a second, heavier one is asked only near the bar; the table and the
evaluation cache keep the first's word. At equal nodes, each row against the first network alone:

| Second tier | Asked | Computed at | Elo |
|---|---|---|---|
| E129's deep network, 20,000 nodes, 200 games | within 100 of any bar | 8.9% of nodes | +212.4 +/- 46.5 |
| | at a random 17% of the same places | 7.2% | +27.9 +/- 39.5 |
| | within 100 of any bar, 100,000 nodes | | +165.2 +/- 52.7 (122 games) |
| E91's 128 filters over its 64, 100,000 nodes, 400 games | at every evaluation | all | +78.6 +/- 28.1 |
| | within 100 of any bar | 11.6% | +79.5 +/- 26.3 |
| | within 50 of any bar | 6.8% | +76.8 +/- 27.9 |
| | within 25 of any bar | 3.9% | +28.7 +/- 26.5 |
| | only at a stand pat within 100 | 4.4% | +54.3 +/- 27.2 |
| | only at a stand pat within 50 | 2.4% | +44.5 +/- 27.1 |
| | only where RFP is about to stop a node | 4.8% | -1.7 +/- 24.4 |
| | at a random 14% of the same places | 6.8% | +4.3 +/- 28.2 |

A better evaluation is worth what it is worth near the bar, and nothing elsewhere. E139 closed a
second level computed only near a bound by counting, taking the margin to be the size of the
correction, 100 to 150; in play the margin a near pair needs is 50.

**On a clock.** A network built to be carried a move at a time is dear to ask now and then: an ask
of the 128 costs 1.2 node-times at a stand pat, its frames made from the nearest ancestor that has
one and its rows cold, so the stand-pat rule at 50 runs at 0.960 of the 64 alone with the 128
computed at 3.6% of nodes, where the 128 at every node runs at 0.828. Matchq #74, `e91tier5.exe
tier:10:50:2` against the same binary as `tier:0:0`, 8+0.08 on [0, 5], the 12k book, seed 2035:
PASSED at 1,664 games on **+22.8 +/- 11.4**, +495 -386 =783, pairs [34, 181, 313, 250, 54], LLR
2.96, no forfeit. E91's 128 at every node was +8.8 +/- 24.8 on a clock. The pair is two
generations old and stands for the rule, not for something to ship. Matchq #75, the same pair at
30+0.3 on [0, 5], seed 2038: PASSED at 1,286 games on **+28.2 +/- 12.9**, +366 -262 =658, pairs
[20, 139, 252, 181, 51], LLR 2.95, no forfeit. The rule holds as the clock grows.

**The cross unit.** In the lab (`nnue_lab.py` on `teach8`, the control 0.496630 held out and
0.450086 against results) a unit for every square, made from what one small network says of it
over its whole row and over its whole column, reads -71.9 ten-thousandths held out and -102.7
against results joined through a layer of 32, and -45.1 and -67.2 joined by products: the best
single units the lab has read (3x3 windows -39.0, E155's line products -31.4). A line's reading
depends on its six squares alone, so an engine can keep it by contents. In the scratch search, in
floating point, 20,000 nodes and 400 games against the lab's control:

| Network | Asked | Computed at | Elo |
|---|---|---|---|
| cross joined through 32 | at every evaluation | all | +225.0 +/- 36.8 |
| | within 100 of any bar | 10.7% of nodes | +172.8 +/- 31.5 |
| | within 50 of any bar | 6.3% | +102.8 +/- 31.9 |
| | only at a stand pat within 50 | 2.6% | +75.0 +/- 28.9 |
| cross joined by products | at every evaluation | all | +130.9 +/- 34.0 |
| | within 100 of any bar | 10.8% | +87.8 +/- 28.6 |
| | only at a stand pat within 50 | 2.5% | +92.5 +/- 31.2 |
| the control over the product network, against that network alone | only at a stand pat within 50 | 2.2% | -49.8 +/- 29.6 |

Three Elo a ten-thousandth for both joins: the lab's ranking of shapes is a ranking in play. The
margin a second tier needs grows with how far it stands from the first.

**Over gen 19's network the lab does not carry over.** On teach8's held-out positions gen 19's
network reads 0.431147 against results, the lab's best 0.439816 and its control 0.450086, where
the teacher reads 0.426357: what a shape gains in the lab is what it learns faster from 24M
positions. Fits on gen 19's filters held still, played against gen 19's own integers:

| Fitted on teach8 over gen 19's filters | Asked | Nodes | Elo |
|---|---|---|---|
| the head alone, to the teacher's label | at every evaluation | 20,000 | -52.5 +/- 29.8 |
| the product cross unit and the head | at every evaluation | 20,000 | -42.8 +/- 26.9 |
| | within 100 of any bar (9.6% of nodes) | 100,000 | -9.6 +/- 27.7 |
| | at a stand pat within 50 (1.8%) | 100,000 | +10.8 +/- 15.6 (1,000 games; the first 400 read +27.9) |

The teacher's label is the worse target for a network that has read 7B positions, though the
teacher is the better judge, and with results in the target the unit overfits 22M positions in two
epochs. The ask as an engine would make it (pools off gen 19's own frame, lines kept by contents
as 16 bits a number) costs 8 node-times in the prototype, about 3 in integers by estimate, since a
line is new at an ask far more often (0.56 an ask) than at every evaluation (0.07): 0.78 of the
speed at 3.5% of nodes. It went to no clock. What the unit would add to a network fitted on
billions needs it in `nntrain`, and was not begun.

**A second look, 12 December**, the user having said to keep looking. Measurement only: no match
against syntaks, nothing of its games kept, its binary asked by TEI for scores on positions of
Yapper's own games and of people's. Withdrawn from the first reading: a stronger side's stack moves
cost Yapper's score 1.5 to 2.1 times its flats whoever the side is, Yapper at twice the nodes
included; syntaks's score tells the result no better than Yapper's to ply 24 and leads by 0.013
to 0.031 nats from there, where twice the nodes leads by 0.001 to 0.009 (a first table that put
its lead in the opening had split a match's games by who had White); on equal nodes the two reach
the same deepest line while syntaks counts two to four more plies of depth; and the ladder's fall
with depth was syntaks beaten by roads at depth 6 (43% of Yapper's wins there, 82% against the
older build), not Yapper scaling worse. On positions of Yapper's games and of people's, syntaks's
score at depths 1 to 6 and at 1,000 to 1M nodes is no better a judge of the result than Yapper's,
and on people's games worse by 0.007 to 0.014 at equal nodes. It takes 41% of its wins by road
where the mirror has 10%, twice the nodes or not; were those games to split as the rest do, the
gap would be 70 less, and the rest is lost on flats, 378 to 53, a flat at a time from ply 24. A
count is won by the side that places its own last stone (all 379 and all 53; 99% in self-play),
by one flat in 54%. Tried and dead: shallow nodes ordered by the list the prior made for the same
side above them, **-14.9 +/- 16.1** over 1,000 games at 100,000 nodes; master pruned far less
(`LmpDepth` 1, `LmrDivisor` 400) needs four times the nodes to stand level with master (+24.4 +/-
34.0) and lands no more roads on it (11% of its wins to 10%), so the pruning hides none; and
nothing is solved late that Yapper misses (60 positions from ply 80, 1M nodes each); and a leaf
that comes back within 50 of beta searched one ply by the search itself, in place of a second
network, is level at equal nodes (-6.9, -13.0 and +0.0, each +/- 25 over 400 games at 100,000
nodes, for under beta, over it and both; a stand pat just under beta is wrong 35% of the time and
the ply that mends it costs what it gains). What the
mirror has passed carried to syntaks at two thirds to all of its size (E66, E87, E102, E126 to
#69; E109 with E112 and E121 the exception), so it is not misjudging what it sees gain. No count
of the board, stage of the clock or hole in the pruning explains the gap: it reads as an engine
further along the same road.

**syntaks as the measure for four search settings**, which the user allowed; equal-node matches
against it and its games' positions as starts for play stay not allowed. Master's tune build
against syntaks 4f224c9, 500 games each at 8+0.08 on #69's book and seed, so the same 250 openings
in each (matchq #76 to #80). They measure and decide nothing.

| Setting | Elo | Games | Against the defaults, paired by opening | Lost by road |
|---|---|---|---|---|
| the defaults | -189.0 +/- 26.4 | +53 -301 =146 | | 114 |
| `AnswerReduce` 0, replies to a road unreduced | -207.9 +/- 26.8 | +50 -318 =132 | -18.9 [-56.1, +18.7] | 111 |
| `QuiesceDepth` 2 | -212.9 +/- 27.2 | +43 -316 =141 | -23.9 [-60.9, +12.7] | 130 |
| `ProbcutDepth` 12, out of reach | -179.9 +/- 26.5 | +55 -293 =152 | +9.1 [-28.1, +46.4] | 80 |
| `LmrDivisor` 240 for 194 | -182.6 +/- 24.6 | +59 -300 =141 | +6.4 [-30.0, +42.8] | 98 |

None differs from the defaults by its noise: the mirror's verdict on these four stands against an
unlike engine. Without ProbCut the losses move from roads to flats (80 and 213 for 114 and 187),
level on the score, and two plies of road answers at a leaf do not lower the road losses. With the
78 to 112 games where syntaks ran under 1.25% of its clock set aside, the five read -284 to -321.
#69, before gen 19's network, read -197.9 +/- 18.0: the network's +28.0 in the mirror is +9 +/- 32
here.

**What it comes to.** By the stand-pat rule a second tier worth G at equal nodes and costing c
node-times an ask is worth about 0.55 G - 9 c on a clock when the tiers stand near each other, and
the pair is inside that (43 - 10 against 22.8 +/- 11.4): +20 to +35 for 128 filters, +10 to +60
for 256 and a larger head, by what gen 19's data does for width. Every shape that won at equal
nodes and lost its gain to speed (E91, E156, E157) is a second tier to price again.
`TODO(engine):` the user's to decide: two tiers in master (a second network slot, the margin in
`src/tune.h`, invariants 12, 14 and 16 held for both networks) with a wider network fitted on gen
19 as the second; and whether the cross unit goes into `nntrain` to be read at scale.

## E204: 128 filters fitted on all of gen 19, alone and as a second tier, and what a match costs an engine's speed

**Verdict:** Kept: the network is 128 filters wide, and the fit of all of gen 19 at that width
is 6x6's network. It **PASSED** against master at 8+0.08 on +70.6 +/- 21.6 over 434 games and at
30+0.3 on **+72.1 +/- 18.9** over 508, after +114.3 +/- 27.7 at 100,000 nodes a move. The other
sizes carry their 64 filters beside 64 of zeros until each is fitted at the width. As a second
tier beside master's network the 128 keeps 44% to 63% of its gain at equal nodes and is the
lesser engine. 256 filters cost 0.575 of the speed and were not fitted. Found on the way: seven
engines at once, as every SPRT here runs, each run at three quarters of their speed unless each
is held to a core. **Area:** network, speed.

The user named the direction after E203: two tiers, or simply a bigger network. Gen 19's fit said
which first: master's 64 filters end 16 epochs of 7.16B positions with no gap between fitted and
held out (0.483197 and 0.481989) where gen 16's fit had 0.005, so the network is short of
capacity, not of games. Everything ran in `external/build/e204` on scratch copies of master
8677ca4, and went into `src/` and `nets/` only after both rungs passed. The full record is
`external/experiments/E204.md`.

**The trainer.** `nntrain` gives a hidden unit a thread and a block holds 1,024, master's shape
exactly. E157's kernel (several units a thread, a warp still 32 neighbouring filters) went onto
the streaming trainer: at 64 filters it writes master's network byte for byte.

**The fit.** E202's recipe on all 189,536 files, 128 filters for 64 and 8 epochs for 16 (E178:
the loss follows the rate, not the passes), 1.41M positions a second, 11.3 hours. Epoch k of 8
against the 64's epoch 2k was ahead by 29 ten-thousandths against results after the first and 52
after the last. Averaged: 0.477816 held out and 0.452515 against results, to master's 0.481189
and 0.457626. On E194's seven yardsticks it leads master by 46 to 52 ten-thousandths on the six
normal lists and 74 on the kinds (E91's width was worth 20 on gen 16). The engine reads it at a
mean of 0.79 hundredths from the fit, 4 at worst. Fitted and held out still show no gap.

**At equal nodes**, 100,000 a move against master, 400 games each on the same openings:

| | Elo | Games |
|---|---|---|
| 128 filters alone | **+114.3 +/- 27.7** | +202 -75 =123 |
| master + the 128 within 50 of any bar | +72.2 +/- 26.2 | +160 -78 =162 |
| master + the 128 at a stand pat within 50 | +50.7 +/- 22.9 | +133 -75 =192 |

**What it costs.** One engine alone on 12 middle-game positions to 1.5M nodes each. Master's own
network written in a wider shape, the new filters weighed zero, searches master's tree node for
node: 0.836 of the speed at 128 and 0.575 at 256, where E152's count of the network's share of a
node says 0.84 and 0.64. The fit itself runs at 0.95 to 0.96 of master, its tree a third of a ply
deeper on the same nodes with more of them ending at the table (with Hash 1 it runs at its
width's 0.82).

**Seven at once is another machine.** `load.py`, the same positions, so many copies searching at
once, Hash 64, Mnps a copy:

| | master | the 128 fit | of master |
|---|---|---|---|
| alone | 1.74 to 1.81 | 1.68 to 1.73 | 0.95 to 0.96 |
| 7 at once, as `match.py` starts them | 1.37 to 1.40 | 1.12 to 1.13 | 0.81 |
| 7 at once, each held to a core of its own | 1.86 to 1.88 | 1.56 to 1.57 | 0.84 |

Left to Windows' scheduler seven busy engines each run at 0.74 of their speed, and held to a core
each (`SetProcessAffinityMask`) master runs as it does alone: it is the scheduler, not the
memory. A match says the same. At a fixed 400,000 nodes a move, seven games at once, the same 70
games move for move took 0.211 s a move as `match.py` starts its engines and 0.161 with each
worker and its two engines held to one core (`match_pin.py`, a scratch copy with that one
change): 1.31 times the speed, and 1.35 with the 128 as one side. Every SPRT here has played at
three quarters of the nodes its clock could buy. `match.py` does not pin; `TODO(engine):` the
user's to decide. Every speed in this log was taken alone, and for the 128 that is not a match's
speed: pinned or not it runs at 0.82 to 0.84 of master in a match (0.836 by the equal-node
matches' own seconds a move; the two tiers 0.88 at any bar and 0.95 at stand pats, where alone
they read 0.97 and 1.02). What in its tree is dear there was not found: not the hash alone, and
not the table's size (the filters kept as the trainer wrote them, an eighth of the 42 MB, in file
order or by orbit, bench the same, pass selftest and run at 0.95 to 0.98 and 0.98 to 1.01 of the
spread table alone, seven at once and pinned, as E127 found at 64).

**On a clock.** Matchq #81, `w128e8.exe` against master 8677ca4, 8+0.08 on [0, 5], the 12k book,
seed 2052: PASSED at 434 games on **+70.6 +/- 21.6**, +150 -63 =221, pairs [0, 39, 74, 82, 22],
LLR 2.97, no game near either clock. 114 at equal nodes less 0.81 of the speed at 2.2 to 2.6 Elo
a percent is 65 to 72. Matchq #84, the same pair at 30+0.3 on [0, 5], seed 2053: PASSED at 508
games on **+72.1 +/- 18.9**, +169 -65 =274, pairs [4, 28, 102, 100, 20], LLR 2.95, no forfeit;
master ran under 1.25% of its clock in 13 games and the 128 in 5, each losing all of its own. The
gain did not shrink as the clock grew. One fit, so the numbers are this fit's and not the
recipe's. The two tiers of the table above, each against master alone at 8+0.08 on [0, 5], which
by their seconds a move should read about +40: matchq #82, the 128 asked within 50 of any bar,
PASSED at 650 games on **+47.9 +/- 16.6**, +196 -107 =347, pairs [6, 46, 150, 99, 24], LLR 2.94;
matchq #83, the 128 asked at a stand pat, PASSED at 1,396 games on **+23.9 +/- 11.8**, +369 -273
=754, pairs [20, 142, 303, 188, 45], LLR 2.96. A second network gains on a clock, the more the
more often it is asked, and asked at every node, as the wider network alone, it gains most.

**A nested second tier: exact, and no cheaper.** If the 128's first 64 filters were master's own,
an ask would need a frame of the other 64 alone. `nntrain --nest` (scratch) holds a narrower
network's filters still as the first of a wider one, to the integer, and an engine built on it
searches the same nodes as the plain two tiers with every score equal. By a cycle counter around
the ask it costs 1.3 to 1.7 node-times against the plain build's 1.3 to 1.8: the frames come a
quarter cheaper and reading two frames costs the scoring what they saved. No nested fit was run.

**A width for each size.** Written 128 wide with zeros, the other sizes' networks score as before
and ran at 0.81 to 0.84 of their speed. So the width is a line a size in `src/nn.h`,
`NN_FILTERS_3` to `NN_FILTERS_8`: `nn.c` compiles its kernels once for each size with that
size's count a constant in them, and the trainer fits at the width of the sizes in its games,
refusing a list whose sizes differ. On four positions a size to 1.5M nodes, one core, engines
turn about, 3x3 to 5x5, 7x7 and 8x8 at 64 run at 0.97 to 1.00 of master (0.98 over three
batches) on the same nodes, and 6x6 at 128 level with the all-128 build (0.99 to 1.01, alone and
seven at once). The 2% is not the frame, now sized for the widest (frames end to end at the
size's own length, or 2 KB longer, ran the same), nor the table the kernels are reached by (a
switch ran 0.98 of it, and master with the same functions kept out of line ran level).

**Kept** (`ship.py`, `stage.py`, `psz.py`): 128 filters on 6x6 and 64 on the rest, the wide
kernel in `src/nntrain.c`, and the fit as `nets/net6.bin`; the other sizes' networks are as they
were. With master's 6x6 network written 128 wide with zeros the bench is master's 1007614: the
widening is exact. With the fit it is 1024721 from `make`, `make release` and `make TUNE=on`,
`make check` passes, every size searches its opening to the nodes it did, and the trainer writes
the bytes it wrote before, at 128 on 6x6 and at 64 on 5x5 alone and with 7x7. Not tried: 16
epochs, a second seed, the other sizes at 128.

**256 filters.** The tree builds with the second layer's limit at 192 for the 32-bit sums, a
limit that would bind (both networks' largest such weights sit on 384): one epoch of a 24M list
read 0.483128 against results so, and 0.479313 with a weight of 1 at 128 for 256 and a bit less
of shift after it, which keeps master's range of 1.5 (the 128 reads 0.479261 there, a list too
small to judge a width on). It would fit in about 20 hours. At every node it starts at 0.69 of
the 128's speed, about 90 Elo, where the first doubling was worth 114 at equal nodes; on this
processor (AVX2, no 512-bit registers) it was not begun.

## E205: 192 filters on 6x6, and two ways to fit them better

**Verdict:** Kept: 6x6's network is 192 filters wide, and the fit of all of gen 19 at that width
over 16 epochs is 6x6's network. It **PASSED** against master's 128 at 8+0.08 on +14.7 +/- 8.8
over 2,776 games and at 30+0.3 on **+13.8 +/- 8.5** over 2,400. Past 128 filters a second-layer
weight of 1 is 128, not 256, so the layer's sum stays in 32 bits; the other sizes keep 256, their
64 filters and their speed. Fitting it over 32 epochs, or carrying it on at a lower end rate,
gained nothing in play. Bench 916943. **Area:** network.

**The fit** (the user, after E204's 128: "We should then try 192 as the next step", "we should
run this to 16 epochs"), in a scratch tree at one width for every size
(`external/build/e204/w192a`), with the fixed point E204 worked out for the 256 (a second-layer
weight of 1 at 128, limit 192, its unit cut by 4 not 5) and E202's recipe: 28.2 hours. Its lead over the 128 at the same place on the cosine held near 20
ten-thousandths against results from the second epoch to the last; over the 64 on its own
schedule it grew from 57 to 72 in the last four, as the rate fell. Averaged: 0.476425 held out
and **0.450391** against results, 21 ahead of the 128 (19 to 22 on the six normal yardsticks, 32
on the kinds); the engine reads it at 0.90 hundredths from the fit, 5 at worst. Twice the 128's
epochs are in the 21: the 128 at 16 epochs was not fitted. Against the 128 at 100,000 nodes a
move, the same 400 openings: **+52.5 +/- 25.2**, +150 -90 =160, a little under half what the
first doubling gave. It runs at 0.864 of master alone and 0.834 seven at once, 37 to 43 Elo.
Matchq #85, the 192 (`w192e16.exe`, a 6x6-only scratch build) against master 0e12c9a, 8+0.08 on
[0, 5], seed 2055: PASSED at 2,776 games on **+14.7 +/- 8.8**, +734 -617 =1425, pairs [70, 297,
551, 386, 84], LLR 2.97, no game near either clock. The 30+0.3 test that a pass queues (#86)
was taken off the queue unplayed by the user, for a better fit of the 192 first. None came, and
the same pair went back on as #87, seed 2056: PASSED at 2,400 games on **+13.8 +/- 8.5**, +545
-450 =1405, pairs [37, 240, 567, 303, 53], LLR 2.97, no game lost on time.

**A better fit of the 192** (the user: "start a new fit aimed at training an even better net").
The same fit over 32 epochs from scratch, judged by its epoch 2k against the 16-epoch fit's epoch
k, the same place on the cosine: +4.8, -4.2, -3.8 and +1.5 ten-thousandths against results at
k = 1 to 4, level as E178 was at 64 filters, and stopped there after 14.8 hours. At three times
the width the loss still follows the rate, not the count of passes. The rate the schedule ends
on (2% of the peak) had never been tried: the 16-epoch network carried on 2 epochs from its own
net6.bin (`--from`, Adam fresh), the cosine from that end rate, 0.00004, down to a fiftieth of
it, the last tenth averaged, 3.7 hours. It reads **0.449893** against results, 5.0 ahead, 2.6 to
7.7 ahead on all seven yardsticks, the engine 1.06 hundredths from it and 10 at worst. Against
the 16-epoch network at 100,000 nodes a move over 2,000 games on two sets of openings,
**-4.7 +/- 11**, +559 -586 =855: level, where the loss's usual rate said +11, the second recipe
gain of 5 ten-thousandths that does not play (E141's buckets, all data -0.0005, lost their SPRT
at -11.0). Not kept. The width and the data were what played: twice the passes and a lower end
rate, the two training levers left untried, do not.

**In the source.** In master's per-size source the second layer's fixed point becomes a function
of a size's width: `NN_Q2(filters)` is 128 past 128 filters and 256 below, `NN_L2_LIMIT(filters)`
one and a half of that, the unit's shift 4 or 5, each a constant in its size's kernels, with the
32-bit bound asserted size by size. A network file needs nothing new, its width saying how it is
written. Gates (`external/build/e204/p192.py`): `make check`; `make release` and `make TUNE=on`
bench as `make`, 916943; every other size searched to a fixed depth visits master's nodes; 6x6
from four positions at depths 7 and 9 visits the nodes of the binary #85 and #87 passed on; the
trainer writes the scratch 192 trainer's bytes at 192 and master's at 64. Searching 3M nodes from
each size's opening, best of 3, the other sizes run at 0.98 to 1.04 of master, and 6x6 at 0.79 of
master's 128, level with the scratch build.

**Against syntaks** (the user: "Once this is finished I think we run another syntaks match to see
where we are"), the staged build against syntaks 4f224c9 over 1000 games of 6s_4ply.txt seed 1,
the openings of #68 and #69, which master 9b6dcd0 played before gen 19's network:

| control | 9b6dcd0 | 192 filters | road losses | flat losses | flat wins | syntaks under 1.25% | its clock held |
|---|---|---|---|---|---|---|---|
| 8+0.08, #88 | -197.9 +/- 18.0 | **-129.7 +/- 16.7** | 236 -> 198 | 371 -> 317 | 61 -> 111 | 180 -> 241 | -292 -> -252 |
| 30+0.3, #89 | -230.7 +/- 18.5 | **-175.4 +/- 17.2** | 266 -> 268 | 378 -> 294 | 53 -> 74 | 90 -> 117 | -298 -> -255 |

Three networks (gen 19's 64, then 128 and 192 filters) took 68 and 55 off the gap, against 113 and
104 in the mirror over the same steps (E202, E204, E205). With syntaks's clock holding, about 40 at either control.
At 30+0.3 the gain is all on the flat count, and the road losses do not move.

## E206: a round with no new games: where a node's time goes on the 192, and its rows in 8 bits

**Verdict:** Kept: 6x6's rows are in 8 bits, half as much for a node to read, and its network is master's
carried on two epochs with every filter weight held there. It **PASSED** against master at 8+0.08
on +30.0 +/- 13.2 over 1,080 games and at 30+0.3 on **+11.2 +/- 7.5** over 2,668. A network with a
weight outside 8 bits keeps its rows in 16 and plays as before, as the other sizes' do; the trainer
holds every later fit inside. Nothing else the round measured earned a match but the one E207
took up. Bench 940709. **Area:** speed, network, search.

The user put gen 20 off after E205: "no gen 20 yet I think before that we can do a round of
improvments that do not require datagen since this engine is quite a bit stronger now and we can
trust eval more than before". On master fbd7a6f, bench 916943. The full record is
`external/experiments/E206.md`, the scratch trees `external/build/e206/`.

**Where a node's time goes**, by cycle counters round a node's parts, over 12 middle-game
positions of our own games searched to 1.5M nodes each:

| Part | Share of the time | Cycles a call |
|---|---|---|
| frame update (`nn_derive`) | 27.5% | 870 to 885, 1.6 rows |
| score (two pools and the head) | 20.9% | 735 |
| prior | 7.1% | 9,300 a node that asks |
| the rest of ordering | 7.9% | |
| road ends, road by spread | 3.6%, 3.3% | |
| table probe, move generation | 1.5%, 1.4% | 43 a probe |

The network is 48% of a node. Leaves are a quarter of the nodes, not most: 65% of search nodes
return by reverse futility, and seven in ten of those paid for a fresh evaluation to do it. The
evaluation cache answers 27.9% of its asks, 31.0% at four times the size and 32.1% at sixteen
(+1.4% and +1.6% speed): most asks are positions never seen. Frames made for a node with children
are seldom wasted, 5.7% unused. Scoring a node from its ancestor's frame without writing its own,
exact, gave +0.8% and +1.9%. Neither was taken further.

**Can the search lean on the evaluation harder?** Every null-window node with no road to answer
was filed by depth and by how far its evaluation lay from beta, with whether its search reached
beta, and one reverse-futility return in 64 was searched instead; gen 19's 64-filter network went
through the same source. 240M nodes each. How often a reverse-futility return would have fallen
short:

| Depth | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| 192 filters | 1.46% | 1.90% | 1.65% | 0.65% | 1.12% | 1.45% | 1.26% |
| 64 filters | 1.54% | 2.07% | 1.76% | 0.60% | 0.93% | 1.16% | 1.34% |

The 192 is no more right about its own search than the 64 was: by the margin cleared the two read
5.14% and 5.20% just over the bar, 1.00% and 1.06% far over. A stronger evaluation moves where the
search goes and leaves the margin as safe as it was, since each was measured against its own
network's search. So tighter margins hold no ready gain. Above beta but too deep for the margin,
the search reaches beta 99.85% of the time from depth 8: the shape of E200's deep ProbCut, which
lost, at two to four times ProbCut's error, and not queued. Below beta the evaluation says little
(300 a ply under at depth 1 still reaches beta 35.6% of the time), so razoring and futility stay
dead. A move given main history by what it did to its side's evaluation read -35.7 +/- 25.6,
-26.1 +/- 24.7 and -2.6 +/- 26.0 at three strengths over 400 games at 100,000 nodes: the median
move "costs" 320, so with no offset every move tried is penalised. Foretelling a child's
evaluation from its parent's and the move's running mean, to return by reverse futility without
asking the network, looked too often wrong over every move alike (13.3 more wrong returns in a
thousand at a reach of 87% of them, 6.8 at 54%) and was set aside; counted again by the move that
led to the node it is E207.

**Rows in 8 bits.** A token's row on a square is 3,072 16-bit units, and a frame update reads 1.6
of them from a table of 63.7 MB: most of what a node reads from memory. 0.29% of the 192's filter
weights lie outside 8 bits (11,553 of 3,981,312, from -290 to 253). Cut off there, not exact, the
update takes 687 to 692 cycles against 870 to 877 and a node 7% less time. Three exact ways to
keep master's weights were built, each with master's bench, and none was faster than master:

| What keeps it exact | Update, cycles | Whole games, against master |
|---|---|---|
| a list for each half row of the units that do not fit, 4.5 on average | | +1.2% and -0.6% |
| a 16-bit base for each (token, filter), with 146 weights left for a list | 941 to 952 | -0.1% and +1.3% |
| the same, with a bit a half for "has a list" | | -0.5% and +1.7% |

Cut-down copies say why: the update is bound by its loads, two 256-bit loads a cycle on this CPU,
so one more operand for each register of the accumulator is 192 loads and about 100 cycles, the
bases' own rows 60 to 90 and finding a half's list 50 even when it is empty, against 190 saved. A
token's weights for one filter do lie close together over the cells; it is the adding that costs.
Cutting the weights off with no fit costs 29 ten-thousandths on every yardstick, more than the
step from 128 filters to 192 gained. So the fit keeps them there: the trainer already limits a
filter weight at every step, at 1.5, and the limit becomes 127 units.

**The fit.** Master's net6.bin carried on 2 epochs over all of gen 19 by E205's continuation
recipe with the limit, 3.75 hours; its twin without the limit is E205's, which played level with
master at equal nodes and was not kept.

| Network | Against results | y-normal | y-20k | y-10k | y-5k | y-10kn | y-10ks | y-kinds |
|---|---|---|---|---|---|---|---|---|
| master (E205) | 0.450391 | 0.430509 | 0.441972 | 0.454416 | 0.470151 | 0.453386 | 0.448192 | 0.477300 |
| carried on, no limit (E205) | 0.449893 | 0.429798 | 0.441205 | 0.453873 | 0.469896 | 0.452898 | 0.447676 | 0.476878 |
| carried on, limited | **0.449800** | 0.429715 | 0.441050 | 0.453800 | 0.469830 | 0.452824 | 0.447537 | 0.476795 |

The limit costs nothing the loss can see: level with the twin, 3.2 to 9.2 ten-thousandths ahead
of master, the engine 1.13 hundredths from the fit and 12 at worst. Every filter weight lies in
-127 to 127 and 0.08% of them sit at the limit, where 0.29% of master's lay outside it. A probe
of 8 epochs on 1.3% of the data had read the limit at 2 to 5 ten-thousandths: that was the price
of three minutes, not of the limit.

**The engine** keeps a network's rows in 8 bits when every filter weight fits and in 16 as before
when not, with the two kernels that read rows compiled for both, so master's network and the
other sizes' play to the bit (bench 916943 with master's network). A narrow row is widened as it
is added, one pointer a row and a slice as before: indexing each register from the row's start
had the compiler hold eight indices and spill, 926 to 933 cycles on wide rows against master's
870. Selftest plays half its random-network games on weights that fit 8 bits and half with one in
sixteen outside, and now holds a fresh accumulator to the plain sum of its weights; before, a
frame was only held to a refresh, and both read the same rows. On the limited network narrow rows
search the nodes wide rows do (bench 940709 both ways) at 1.096 of their speed over four whole
games at 1.3M nodes a move, and 1.075 seven engines at once; against master on its own network,
whose tree runs 1.7% faster a node, 1.057 seven at once.

**The match.** Matchq #90, `c8.exe` (master with the engine's change, the trainer's limit and the
limited network) against master fbd7a6f, 8+0.08 on [0, 5], 6s_4ply_12k.txt, seed 2061: PASSED at
1,080 games on **+30.0 +/- 13.2**, +304 -211 =565, pairs [15, 103, 224, 170, 28], LLR 2.95, no clock
near its end. #91, the 30+0.3 test a pass queues, seed 2062: PASSED at 2,668 games on
**+11.2 +/- 7.5**, +546 -460 =1662, pairs [27, 263, 685, 315, 44], LLR 2.99. A clock fell under 1.25%
of its base in 44 of the new build's games and 43 of master's, each of them lost, as long games
go at this control (#87: 21 and 40). #91 was paused twice for counting runs behind the guard and
carried on from 428 and 566 games.

**In the source.** `nn_install` keeps a network's rows in 8 bits when every filter weight fits and
in 16 when not; `nn_refresh` and `nn_derive` are compiled for both at each size's width, and a
size takes the pair its network allows: one jump, as before. `nntrain` holds a filter weight
inside 127 at every step, where it held it inside 382, so every later fit of any size comes out in
8 bits; the other sizes' networks, fitted before, have weights outside and play to the bit as
they did. Gates (`external/build/e206/port.py`): `make check`; `make release`, `make TUNE=on` and
`make ARCH=generic` bench as `make`, 940709, which is what the binary #90 and #91 passed on
benches; every other size searched to a fixed depth visits master's nodes; 6x6 from four
positions at depths 7 and 9 visits the passed binary's; the trainer writes the bytes of the one
that made the fit, at 192 filters and at 64. Searching 3M nodes from each size's opening, best
of 3, the other sizes run at 0.99 to 1.04 of master.

## E207: reverse futility without the network, after a late spread that wins its side no flat

**Verdict:** Not kept. 15.4% of all nodes returned so, for 11.4% more nodes a second at the same
depth and, by the counts, 1.3% more wrong returns than reverse futility makes now; it **FAILED**
against E206's build at 8+0.08 on -31.5 +/- 14.8 over 808 games, and read -39.3 +/- 24.2 at equal
nodes. **Area:** search, speed.

Over four whole games at 1.3M nodes a move, 115.5M of the 240.2M nodes (48.1%) are reverse
futility returns the table did not answer: each asks the network for what its parent's evaluation
had mostly said. 74.6% of them follow a spread. The foretold evaluation of a node is its
parent's, turned round, plus a running mean of what the move has cost its side by the two
evaluations round it (by side and whole move, an eighth of each new reading). A reading less that
mean has a standard deviation of 270, and the parent's other children share little of it: the
mean of the first four explains 8% of its variance, of every earlier child 17%, the parent's own
0.2%. So the rule is in which nodes to trust, not in a sharper forecast.

Counting copies (`pred3_patch.py` to `pred5_patch.py`, nothing pruned) file every node where the
foretold evaluation clears reverse futility's bar: whether reverse futility returns there, and if
not whether its search reached beta; one return in 64 is searched anyway, which gives reverse
futility's own error on the same nodes. By the move that led to the node and what it did to the
mover's flat lead, depths 1 to 3, clearing by 300:

| The move | Share of the returns | More wrong in 1000 | Reverse futility's own in 1000 |
|---|---|---|---|
| a flat placed | 3.3% | 1.19 | 25.51 |
| a wall or capstone placed | 2.8% | 2.19 | 9.70 |
| a spread losing two flats or more | 3.8% | 0.55 | 0.95 |
| a spread losing one | 9.7% | 1.41 | 2.24 |
| a spread, the lead as it was | 12.2% | 1.43 | 2.99 |
| a spread winning one | 17.2% | 11.58 | 8.90 |
| a spread winning two or more | 4.7% | 26.25 | 16.66 |

and for the spreads that win nothing, by the parent's move number: its first 20.40 more wrong in a
thousand (0.5% of the returns), second and third 8.05 (1.2%), fourth to seventh 1.90 (4.1%), eighth
and later 0.30 (20.0%). Reverse futility's own error runs from 0.9 in a thousand, after a late
spread that lost two flats, to 65 and 74 after a first move that placed a flat or won two: the
spread E80 found by node type, where three margins by type lost, so no margin by the move was
tried here.

**The rule:** at a node the table did not answer, reached by a spread that left its side's flat
lead no better, the parent's fourth move or a later one, where reverse futility may return, the
node returns the foretold evaluation when it clears the bar by 300. The checks for a road stand
as they were, and only spreads keep a mean. By the counts that is 31.8% of the returns and 15.3% of
all nodes, for 0.45 more wrong returns in a thousand where reverse futility's own are 1.78: about
1.3% more wrong returns than it makes now.

**The gate**, set before the build: 6% more nodes a second, or dropped. The prototype
(`lz_patch.py` on E206's ported source) returns so at 36.96M of 240.0M nodes, 15.4%. Four whole
games at 1.3M nodes a move, the builds in turn, twice: 116.72 and 118.03 s against 127.29 and
128.80 s at the same mean depth (16.73 and 16.74), 1.543M and 1.526M nodes a second against 1.385M
and 1.369M, **+11.4%**. Bench 923596, `make check` passes.

**The match.** Matchq #92, `lzm.exe` against E206's build (`port.exe`, bench 940709), 8+0.08 on
[0, 5], 6s_4ply_12k.txt, seed 2063: FAILED at 808 games on **-31.5 +/- 14.8**, +145 -218 =445,
pairs [23, 119, 176, 80, 6], LLR -2.95, no clock near its end. Then the same pair at 100,000 nodes
a move over 400 games: **-39.3 +/- 24.2**, +89 -134 =177. The returns themselves cost that, a node
for a node, and the speed bought little of it back. The counts filed a wrong return by how often,
as E80's did: 16,500 in 240M nodes. Each is a spread that is good where it has mostly been bad,
which both the evaluation and the search would have said, and which is returned as bad at every
depth reverse futility reaches, however late and reduced it came: not counted, but it is the move
a search is there to find. The gate asked only for speed. A change that claims to alter almost
nothing is level at equal nodes or it is not what it claims, and six minutes would have said so
before the match.

## E208: a hunt for a large gain in the search, and where a search's depth is held

**Verdict:** Not kept, and closed by the user with nothing large found. The prior from depth 3
**PASSED** at 8+0.08 on +10.7 +/- 7.3 over 3,326 games and was then left to SPSA, as a value of a
tunable; the singular extension withheld reaches depth 16 in 0.35 of the nodes and loses 80 at
equal nodes. **Area:** search, speed.

Master 2008652, bench 940709. Every line had its gate written before its measurement, a line that
claims to change little was played at equal nodes first (E207), and an equal-nodes screen only
ruled out. The full record is `external/experiments/E208.md`, the scratch `external/build/e208/`.

**The prior a ply shallower.** `PriorDepth` 3 against master's 4, the tune build both sides, 1,000
games at 100,000 nodes a move: **+32.1 +/- 15.0**, for 5.7% more time a node. Depth 2 against 3
read +21.6 +/- 15.3 for 8.1% more and depth 1 against 3 +32.4 +/- 15.8 for 21%: at 2.4 Elo a
percent of time, depth 2 is a wash and depth 1 a loss. Matchq #93, 8+0.08 on [0, 5], seed 2082:
PASSED, +779 -677 =1870, pairs [39, 395, 725, 433, 71]. Its 30+0.3 test (#95) was taken off the
queue by the user at 312 games, not a result: "it is not the kind of thing we should be tuning by
hand". A new value for a line of `src/tune.h` is SPSA's to propose; E209 began from 4.

**The singular bar capped at beta.** Off the PV the bar lies above beta at 69% of tries. A capped
bar's new returns would carry 16.9% of the tree, and their nodes fall short of beta 1.73 times as
often as the returns master makes now (1.26% to 0.73%, one try in 16 searched instead, 173M
nodes); the gate allowed 1.5. Not built: E116's, E200's and E80's family again.

**The extension only where the node needs the move** (`SingularNeed`: no extension where the
excluded search falls short of the bar but stands at beta or over; nothing returns that did not).
1,000 games at 400,000 nodes a move: **+9.0 +/- 14.1**, +251 -225 =524, over its gate of +5. Its
8+0.08 test (#96) was removed by the user at 1,228 games, on +0.6 +/- 11.6 and LLR -0.27:
unfinished, not a result. Not kept.

**Time to depth**, the user's direction on 2026-12-18. `ttd.py` searches 140 positions of our own
games to a depth with every engine side by side; master against itself reads nodes identical and
time 1.0018 [0.9932, 1.0105]. Twenty-five readers over eight lenses found 18 candidates, none over
about 2% of time by its own sceptic. Measured:

| Candidate | Reading | |
|---|---|---|
| a proven result in the table cuts at any depth | nodes to depth 16: 1.013 of master's; the loss half alone 1.010 | dropped |
| the evaluation cache at 2^22 entries | 0.3% of time in game order | dropped |
| continuation rows on cache lines and fetched before the list | 1.0% to 1.5% of time, bench unchanged | withdrawn |

The last was ported, passed every gate, and was withdrawn on the user's word: "small speedups are
not what I was after". Its release build read level with master's plain build where its plain
build read 1.9% faster: layout moves a build as much as the change did.

**Where the depth is held.** Nodes to depth 16 against master, one rule pushed a step (a map, not
candidates):

| Rule | Nodes to depth 16 |
|---|---|
| `SingularDepth` 12 (nearly off) / `SingularMargin` 160 | 0.60 / 0.55 |
| `ProbcutDepth` 12 (off) / 5 / `ProbcutMargin` 60 | 1.63 / 0.77 / 0.80 |
| `LmrDivisor` 150 / `LmrBase` 60 / `RfpMargin` 40 | 0.79 / 0.85 / 0.85 |
| `LmpBase` 6 with `LmpImprovingBase` 13 | 0.89 |
| `NmpBase` 3 with `NmpDivisor` 6 / `AnswerReduce` 2 / `RfpDepth` 10 | 1.00 / 0.99 / 1.00 |

The singular extension holds the most, so it was withheld by the kind of node (`SingularSkip`,
the excluded search and its return left as they are) and played, 1,000 games at 100,000 nodes:

| Extension withheld at | Nodes to depth 16 | Result | Mean depth (master's) |
|---|---|---|---|
| PV nodes | 0.55 | **-46.8 +/- 16.6** | 11.78 (10.54) |
| everywhere | 0.35 | **-79.9 +/- 16.3** | 12.58 (10.54) |
| cut nodes with the bar at beta or under | 0.85 | **-10.4 +/- 15.9** | 10.73 (10.53) |

PV nodes are 5% of the singular tries and their extension is 45% of the tree. 1.24 plies of depth
at equal nodes lose 47 to it, and 2.04 plies lose 80 to all of it: the depth the counter shows is
worth far less than the same nodes spent down the line the search believes. The other way, a
margin of their own for PV nodes (`SingularPvMargin`, 41 = master's shared one): 20 read +11.5 +/-
15.9 and 0 read -8.3 +/- 15.9 at 100,000 nodes. That one line rode into E209's tune build as a
63rd parameter.

## E209: SPSA at 30+0.3 over every tunable, played on eight cloud servers, and a fault in the tuner's step

**Verdict:** Kept. The candidate's 56 values are `src/tune.h`'s defaults and `SingularPvMargin`
its 63rd line, after **+39.6 +/- 14.4** at 30+0.3 on [0, 5] and **+33.6 +/- 15.3** at 120+1.2 on
[-5, 0] against the values it started from; bench 601528 from 940709. Kept as tooling:
`tools/tune.py` plays pairs on other machines, and its step no longer throws a value across its
range from beside a bound. **Area:** tuning.

`src/tune.h` held E102's values, tuned at 8+0.08 on a 64-filter network at about twice today's
speed, and E208 had found the depth held by numbers. The user: "lets do a massive ltc spsa its
time", then three times the pairs. Run `e209-ltc30`: master 2008652's tune build with E208's one
line added (`SingularPvMargin`; bench 940709 as master's), 63 parameters, the clock's with them,
30,000 pairs at 30+0.3, the 12k book, seed 209, `--r-end 0.002`. At home, 7 at once, that is
about 200 hours.

**Slots on other machines.** A pair is self-contained, so `tools/tune.py --worker` at the far end
of a pipe is handed the run's limits and then a task a line; `--hosts` names such slots and the
command that starts each, and they play beside the local ones. A slot whose pipe breaks is started
again and its pair replayed; a worker whose pipe is gone kills its engines, but on Windows plays
its pair out and ends at the closed pipe. Both engines of a pair are on one machine, so a slow
machine shortens the clock for both and favours neither; `--clock-scale` stretches a session's
clock for one.

**The servers.** Eight CPX62 (16 shared cores), the account's limit, the tuner on the first with
14 games and 15 on each other: 119 at once. Bench 940709 and one binary on all. With 16 searches
at once they ran 1.36 to 1.64 Mnps for home's 1.32 to 1.34 under a match's load, so the clock was
left alone. Five servers made that evening ran at half speed under the same CPU name (0.81 to 0.88
Mnps) and were deleted and made again until none did.

**The fault.** Since 2026-11-29 the draw narrows a parameter's two values to the room it has to
its nearer bound, so beside a bound the two engines stand a sliver apart, and the step divided the
pair's result by that separation. `HistoryLimit` drifted to its floor, and at pair 452 one result
threw it from 4,249 to 65,536; it crossed its range thirteen times in 150 pairs. A pair's result
is as noisy however close the engines are. Now, under half the separation asked for, the step is
cut by the square of the shortfall, which is how the schedule sizes a step for any separation it
asks for; rounding alone never takes a separation under half, so a value with room steps as it
did. Of the earlier runs only E179's 5,000-node tune met the fault (79 throws in its first 439
pairs, the first at pair 18), and nothing of that run was kept; E175, the other run since the
draw changed, never moved a value more than 0.053 of its range in one pair. A value thrown exactly
onto its ceiling then drew two engines alike and never moved again, which is where E179's
`HistoryLimit` stayed; the draw now steps the inner engine a whole unit there. The 110 pairs
played at home and the first 649 on the servers were dropped and the run began again from zero.

The cure has a cost: a step now falls with the room that is left, so a value beside a bound leaves
it slowly. `HistoryLimit`'s end separation, a twentieth of its range, is 3,072, more than the
2,204 its default stands over its floor, so its steps were cut from the first pair (to a quarter
there, to a six-hundredth at the end). Where it ended says that it did not want to rise much, not
where in that corner it belongs. Its range should not end where it lives: narrowed, before the
next run.

**The run.** 30,000 pairs in 10 hours 31 minutes, 47.5 a minute. Plus against minus over the
60,000 games: +12251 -12275 =35474, pairs [873, 7030, 14214, 7014, 869]. No game lost on time, 222
threefold repetitions. Twelve slots failed as the run started and were started again, none
after. No value moved a fiftieth of its range in one pair. The servers cost about $21 and
are deleted.

**The candidate** moves 56 of the 63 after rounding. Among them:

| Parameter | Start | Ended | Candidate |
|---|---|---|---|
| `LmrDivisor` | 194 | 162.9 | 163 |
| `LmrCutNode` | 1 | 0.33 | 0 |
| `PriorDepth` | 4 | 2.54 | 3 |
| `RfpMargin` / `RfpDepth` | 53 / 7 | 64.4 / 6.27 | 64 / 6 |
| `NmpDepth` / `NmpDivisor` | 4 / 4 | 5.12 / 3.47 | 5 / 3 |
| `ProbcutMargin` / `ProbcutReduction` | 100 / 4 | 87.9 / 3.49 | 88 / 3 |
| `SingularMargin` / `SingularPvMargin` | 41 / 41 | 46.5 / 38.6 | 46 / 39 |
| `LmpSlope` / `LmpImprovingSlope` | 3 / 4 | 1.69 / 1.85 | 2 / 2 |
| `QuiesceDepth` | 1 | 1.76 | 2 |
| `AnswerFrom` / `AnswerReduce` | 3 / 1 | 4.20 / 1.53 | 4 / 2 |
| `HistoryLimit` / `ContLimit` | 6300 / 6300 | 4158 / 5064 | 4158 / 5064 |
| `OrderRoadOurs` | 6080 | 4459 | 4459 |
| `AspirationWindow` | 21 | 16.3 | 16 |
| `TimeHard` | 303 | 338.1 | 338 |
| `ContWeight` / `PriorWeight` | 16 / 5 | 13.5 / 6.63 | 14 / 7 |
| `TimeMoves` / `TimeMovesMin` | 3 / 9 | 2.22 / 6.70 | 2 / 7 |
| `TimeMovesPerStone` / `TimeIteration` | 150 / 57 | 140.3 / 63.5 | 140 / 64 |

`PriorDepth` reached 3, which E208 had read at +10.7 at 8+0.08, and stayed off 2. The reductions
grew (`LmrDivisor`), but a node expected to cut lost its ply more (`LmrCutNode`); the margins of
reverse futility and of the singular test off the PV grew, and the PV's own margin ended 8 under
the rest's, so more of its nodes are extended. `HistoryLimit` ended 62 over its floor, held there
by the step's cure as much as by its results. `LmrCutNode` and `QuiesceDepth` round across a whole
step from 0.33 and 1.76, and `ProbcutReduction` rounds down from 3.49 to an odd 3. `LmrDepth` went
from 3 to 2 and plays as it did: no reduction is taken under depth 3.

**The test.** A candidate tuned at 30+0.3 starts there (docs/TESTING.md). An 8+0.08 test (#98) was
queued first by mistake and removed at 30 games, not a result. Matchq #99: the tune build both
sides, the candidate's 56 values as options on one, 30+0.3 on [0, 5], 6s_4ply_12k.txt, seed 2092:
**PASSED** at 634 games on **+39.6 +/- 14.4**, +146 -74 =414, pairs [5, 36, 167, 100, 9], LLR 2.95,
two threefold repetitions and no game lost on time. The candidate's clock fell under 1.25% of its
base in 41 games, of which it scored 2, and the start values' in 16, of which they scored none: a
side that is losing thinks longer, and the candidate's clock goes nearer the wire. The queue added
the 120+1.2 test on [-5, 0] itself, #100, seed 2093: **PASSED** at 446 games on
**+33.6 +/- 15.3**, +80 -37 =329, pairs [0, 26, 134, 57, 6], LLR 2.99, four threefold repetitions
and no game lost on time. There the candidate's clock fell under 1.25% in 22 games, of which it
scored none, and the start values' in 8, of which they scored none.

**The port.** The 56 values went into `src/tune.h`, and E208's one line into `src/search.c`: a PV
node's singular margin is `SingularPvMargin`, the 63rd tunable. `make`, `make release`,
`make TUNE=on` and `make ARCH=generic` bench 601528, and `make check` passes. What was tested is
what ships: to depth 12 on 28 positions the built source searches node for node what the binary of
#99 and #100 searches under the candidate's options, and so does its own tune build at its
defaults.

## Mistakes worth not repeating

### Matches and how to read them

- **At fixed nodes a match plays each opening once; a repeat is the same games again.** E144's
  regime test read PASSED on 3,898 games from 1,000 openings, inconclusive on the 2,000 distinct.
  From 2026-11-29 match.py refused more pairs than openings at fixed nodes or depth.
- **A book's lines are not all distinct positions once turns, mirrors and transpositions count as
  one.** mkbook was made to keep one opening a position; the books it built before held 977 in
  6x6's 1,000 lines, 434 in 4x4's and 12 in 3x3's 72.
- **A fixed score window for an opening book rejects nearly everything.** With 2 komi this
  evaluation put every opening near -200, so mkbook was made to keep those nearest the median.
- **A gain at equal nodes is not a gain until its cost has been on the clock.** E100's prior
  from depth 1 read +47 at 200,000 nodes a move, and three cheaper ways to it were built before it
  read -15 at 8+0.08; E128's buckets won 33 and 48 at 100,000 nodes and were level at 8+0.08.
- **Read a match from its pairs: a stopped one ends on forfeits, and an SPRT can fail on no
  evidence.** Killing a match scores each game in play as a loss for the engine found gone, so
  read the pairs before the stop, E128. On 3x3 the side to move first won all 408 games, every
  pair 1-1, and the SPRT read FAILED in three seconds.
- **One change at a time, at values that have been looked at.** E100's first clocked match set
  two knobs from guesses, where the counts that would have set them took ten minutes.
- **Narrow bounds take a while even for a huge gain, as the LLR grows linearly.** With [0, 5] a
  200 Elo gain needs about 235 pairs, and a cap of 400 games read INCONCLUSIVE at +201 Elo.
- **200 games is a sketch.** Against Tiltak they read +159 and were called the target reached;
  800 games on the same build read +116, and only that interval was narrow enough to report.
- **Four hundred games rank a knob well enough to say whether an SPRT is worth its hour.** On the
  clock they took about twenty minutes; at fixed nodes they check what a count rules out in six.
- **A rival gauntlet is one build and more games.** Rerunning the old build beside the new halves
  the games behind the number that matters; from E82 on, the new build played 1000 games.
- **A score in racetrack's PTN is not always the search's last.** It drops mate scores, so a
  proven loss can read +2.56 from depth 1: read the depth and time beside every score.

### A quiet machine, queues and chains

- **Nothing runs beside a match, perftdiff takes every core, and a gauntlet needs quiet most.**
  Beside perftdiff an E3 had 470 time losses in 1200 games. A GPU fit on two threads lifted the
  same binary by 72 against syntaks at an eighth and 94 against Topaz, E42: self-play shares a
  slowdown, a rival does not, so compare only gauntlets run alike.
- **A speed taken alone is not a match's speed.** Seven engines at once, left to Windows'
  scheduler, each run at three quarters of what they run pinned to a core or alone, and the 128
  that read 0.95 of master alone ran at 0.82 to 0.84 in a match: time a build seven at once, or
  read a fixed-node match's seconds a move, before pricing its speed in Elo, E204.
- **The editor's indexer is load too.** VS Code's C++ indexer wakes when a scratch tree is made
  and ran through one whole timing run, master reading 161 s where it reads 133 to 139: wait for
  it to go quiet, and take the builds in turn so a disturbance shows, E206.
- **A chain is shown dead before it is started again.** Killed by a name that did not match its
  host, E101's chain ran twice into one log; match command lines and count matches after starting.
- **Every non-comment line of `external/games/queue.txt` is `<kind> <cap> <path> <label>`, or
  `tools/progress.py` stops.**
- **A wait on a log line must wait for a line nothing else prints.** A gauntlet waiting for
  `exit` met an earlier job's `exit 0` and started at once beside an SPRT, E42.
- **A racetrack run can hang with both engines idle: run it under `timeout`.** E52's Topaz
  gauntlet hung four hours on its last game, holding up everything queued behind it.
- **A rented machine is timed before it plays.** Five of thirteen servers of one type and CPU
  name ran the engine at half the others' speed, 1.03 to 1.12 Mnps on a lone bench for the others'
  1.71 to 1.98, E209.
- **A tune's largest single move is read through its first few hundred pairs.** A step divided
  by the sliver left beside a bound threw `HistoryLimit` across its whole range from pair 452, and
  had done it 79 times in E179's run unseen, E209.
- **A script that ends a paid run is tried on its last line.** E209's closing script compared a
  count that carried Windows' carriage return, took the finished run for a paused one and deleted
  no server; it failed the safe way, and was watched.
- **Read the log of a run that ends suspiciously fast.** The first SPRT played no games, as
  Windows will not start a relative path with forward slashes, and its exit code read success.

### Builds, timing and the compiler

- **A build with no network still plays, so a network must change bench from a build with none.**
  One candidate, its weights under a file name no longer read, counted flats on every size and
  lost 274 of 274; its bench was new, which passed for a new network.
- **Check bench after every swap.** `Copy-Item` kept a source's old date so `make` rebuilt
  nothing, which identical bench from two sets of weights gave away; a failed build left a stale
  wrapper, copied as a rival and given away by matching sizes.
- **One timing run proves nothing: repeat it, alternating the builds.** One binary read 3.90 and
  3.25 seconds minutes apart; time to depth read 20% either way on 6 games and agreed on 24, E80.
- **Bench and loops over boards are not a real tree: measure on positions from games.** Bench's
  13 positions, then mostly openings and other sizes, put the road check under half its real
  share; E62's leaf-search order benched 8% fewer nodes, took 17% to 22% more on 6x6 middlegames
  and lost 25 to 32; a loop over 100 boards of over a kilobyte each measured L2.
- **Count the real thing before trusting a cost model or an estimate.** E30's model counted
  0.001% full rebuilds, as its root never lost its frame; the real search cleared it every
  iteration and rebuilt 45% of the time, E32. E106, put to the user at 40 to 70 cycles by row
  width, went mostly on the table's misses and the move's changes, which switching parts off
  showed in minutes; its narrowest shapes cost 0.8 to 0.9 of policy.c.
- **Check what the compiler made of a timing, slow or fast.** A single accumulator pass dropped
  as slower in E32 is 5% faster with the slice in vector registers, E43; inlined, the second
  layer's pooling and rows rebuilt the pools for every row, 210 ns a score where the parts apart
  take 158, E42; and a PGO build read 517 Mnps by deleting most of make and unmake.
- **Nodes a second of a build that searches another tree is not its speed.** Weights cut off at
  8 bits read 8% to 11% more nodes a second where the cycles of the part changed said 7%: count
  cycles round what changed, or time builds that visit the same nodes, E206.
- **Fewer bytes read is not less time if it adds a load.** Three exact ways to keep 16-bit
  weights in 8-bit rows each halved what the frame update read and none was faster: the update
  is bound by loads a cycle, and each added one for every register, E206.

### Counts, proxies and choosing what to try

- **A count is not a match, and "not built" is not "lost": a mean over every node misses the few
  nodes where a margin decides.** E74's error keys took 2% to 7% more off the mean error than one
  constant and were not built; built, they gained 42, E82.
- **How rarely a node fails or a move cuts is not what pruning it costs.** Nodes holding 99.4% of
  the time lost 12 when returned at, E80: the few that do not hold are the moves the search is
  there to find. Moves past the 32nd cut under 0.1% of the time and were two thirds of the work,
  yet cutting them gained nothing, E21.
- **A change that should alter almost nothing is played at equal nodes before it is timed.**
  E207 returned at 15% of nodes without the network, 1.3% more wrong returns by the counts and
  11.4% more nodes a second, passed a gate set on speed alone and lost 31.5 at 8+0.08; at equal
  nodes it read -39.3 in six minutes.
- **Depth on the counter is not strength.** Withholding the singular extension reached depth
  16 in a third of the nodes, searched 2 plies deeper at equal nodes and lost 80; at PV nodes
  alone, 1.24 plies deeper and 47 down, E208.
- **A measured mean is not what a table will learn, and a table every node reads feeds on itself:
  print what it holds first.** E80 measured the evaluation 149 short on average where the search
  asks; E82's first build read a slot for the side alone, expecting it to hold that, but it held
  20 to 60, ran away between the sides when read at every node, and lost 176.
- **Judge a prior as the search uses it: in the tree beside history, and by place, not margin.**
  E52's ranked the cutting move first a third more often than E51's for 1.5 points of order, as
  history already knew most of it, and paid only once history was halved at each search. E104's
  filters lost the move played twice as often as policy.c below a margin, as they spread their
  logits wider; by place, which move-count pruning and the reductions read, they kept it better
  at every depth.
- **Two bits taken from a score change its ties.** Masked to carry a flag they moved bench by
  7.5%, where shifting the score up to make room left it alone, E52.
- **Read the log before a night is spent.** Two of E80's first six candidates were E21, E36 and
  E55 again.
- **Ideas are not left out for coming from chess, but thought through for what changes in Tak.**
  E82's gain was in exactly that: which key to read, and which never to.

### Fits and data

- **A better fit is not a stronger engine.** E16 lowered the held-out loss and lost 67 Elo.
- **A network fitted in floating point is not the one that plays.** Rounding to 16 bits put the
  engine 12.6 hundredths from its fit on average, E31; fitting on the rounded weights took that
  under one.
- **A quarter of the data does not judge a bigger network.** E128's buckets fitted worse on a
  quarter and lost at equal nodes, then fitted better on all of it and won there.
- **What a limit costs after three minutes of fitting is not what it costs.** Eight epochs on
  1.3% of the data read the 8-bit limit at 2 to 5 ten-thousandths; two epochs on all of it read
  nothing, E206.
- **A shape judged on a game's positions is judged where the network has nothing left to give.**
  There it is level with a deep search, and 230 off position by position where the search asks;
  E42 to E61 judged shapes on games alone: read both, E81.
