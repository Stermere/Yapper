# Testing methodology

| Test | Question | When |
|---|---|---|
| **perft** | Is move generation legal and complete? | Any board change |
| **selftest** | Is the state behind the moves exactly right? | Any board change |
| **perftdiff** | Does an implementation sharing nothing with this one agree? | Any board change |
| **bench** | Did the search change, and how fast is it? | Every build |
| **speed** | Are we still ahead of the baselines? | Any change to the hot path |
| **datacheck** | Is training data right, and repeatable? | Any change to datagen |
| **SPRT** | Does this actually gain Elo? | Every behavioural change: screened at STC, kept at LTC, each to a verdict |
| **SPSA** | Where might the tunables be better? | Before an SPRT, never instead of one |

## Three independent opinions on the rules

A test written by the author of the code can only catch mistakes, not misreadings. So the
rules are checked against three sources that do not share a reading:

1. **Published counts** (`tests/perft/published.perft`), from two other engine projects.
   Only the transcription was done here. The deepest is a 48,986,506,534-node endgame.
2. **`tools/takref.py`**, a naive implementation written from the USTAK page. It reproduces
   the published counts by itself, so it earns its place as an oracle, and
   `tests/perft/sealed.perft` is sealed from it, covering sizes 3-8 and every game phase.
3. **The rule page itself**: `rules()` in `src/test/selftest.c` pins one position to each
   rule, so a failure names the rule that broke.

## perft

```sh
make perft
```

Two conventions exist and both have published numbers, so a suite line names which it uses.
`none`: a game that ends early contributes no leaves. `leaf`: it counts as one. They differ on any position with a win inside the horizon, which is why the
same "suicide" position reads 956,736 in one and 957,000 in the other.

To chase a mismatch, compare `divide N` from the engine's TEI loop with `perft` on the same
position in `takref`, then recurse into the first move that differs.

## selftest

```sh
make selftest
```

Plays thousands of random games on every size, biased towards spreads so tall stacks form,
and at every position checks: all derived state against the stacks; the incremental hash
against a full recompute; unmake against a byte compare of the whole board; the fast road
check against the slow one; PTN and TPS round trips; and legality of 400 random 16-bit words
against the generated list. The random words are what caught a stale-table bug in the first
build, and they are not optional.

From the third ply on it also checks the evaluation the build plays: that the score survives
every rotation and reflection of the board and, with no komi, swapping the colours. Nothing else
would catch an evaluation that treats a square or a colour differently, since games still play.
Deliberate bugs were put in to confirm each of these fails.

The test for a road by spread is held to a brute force over every generated move, at every
position. It rules moves out without playing them, so an error there means a win the search can
no longer see, and games would go on looking normal. Five deliberate bugs confirmed this fails too.

Then it installs a network of random weights on every size, whatever is compiled in, and plays
more games through it. At every position a frame carried over gaps from an earlier one, as table
hits leave them in a search, must equal one built from nothing, bit for bit, and score the same;
and the score must survive the eight symmetries and a colour swap. That last holds for any
weights, by construction, so random ones are a fair test. Three deliberate bugs, one per check,
confirmed each fails: one orientation left untied, a carry that forgot to take black tokens away,
and colours not folded under a black top. A fourth, from when every board sat on one grid, the
grid's transpose dropped for every board smaller than it, failed it 155,380 times.

## perftdiff

```sh
make perftdiff
python tools/perftdiff.py --games 400 --depth 3     # for a board rewrite
```

Random games from takref, compared with the engine on the exact move list, the game result
under four komi values, and perft. It takes every core for about 48 minutes, so nothing can be
timed alongside it. After a deliberate rule change only:

```sh
python tools/perftdiff.py --seal tests/perft/sealed.perft
```

Resealing to make a suite pass is how the numbers stop meaning anything.

## bench

```sh
make bench
```

Fixed depth on 13 frozen positions, single-threaded, table pinned at 64 MB. The last line is
`<nodes> nodes <nps> nps`. An unchanged node count proves a patch changed nothing about the
search; a changed one means it is behavioural and needs an SPRT.

`make release` leaves selftest, datagen and the fitting tools out of the binary, so its gates
cannot run on it. Its bench must equal the full build's, and that is what says it is the engine
the gates passed on. `make TUNE=on` must bench the same too, at its defaults: otherwise a tuning
run tunes another engine.

## speed

```sh
make speed
```

Races perft against the binaries in `external/engines`, best of three, and prints the lead on
each position. Takes about fifteen minutes, and needs the machine to itself. syntaks and pentakle
have no full count, so they only appear on bulk: E13 is how that was established.

A rebuild alone moves these numbers by about 3%, because code layout changes, so do not read
anything into a difference smaller than that. Bulk runs under 100 ms are noise: measure a
change at one depth deeper.

The full count must time real work. `board_touched()` in `perft.c` forces the position into
memory between make and unmake at every leaf. Without it, a compiler that inlines both may delete
nearly all of them, and report an empty loop as a record.

## SPRT

```sh
cp yapper.exe external/baselines/base.exe     # before making the change
make
python tools/matchq.py add --group search --label "what changed" -- \
    --base external/baselines/base.exe --sprt --tc stc --book tests/books/6s_4ply_12k.txt
python tools/matchq.py run                    # in a terminal of its own, left going
```

That is the screen. When it passes, the queue adds the LTC test that decides, by itself.

Matches are on 6x6 with 2 komi, where the strongest engines are compared. Each opening is
played twice with colours reversed, and the pair is the unit of evidence: the pentanomial model
reads pairs, which cancels the book's bias and needs far fewer games than counting wins. The
test is a GSPRT with bounds `[elo0, elo1]` and error rates `alpha`, `beta`, default `[0, 5]` and
0.05 each. One change per test.

The book is `6s_4ply_12k.txt`, 12,000 openings, so a test of 24,000 games meets none twice. The
1,000 of `6s_4ply.txt` came round five times in an average `[0, 5]` test, the games partly
replayed themselves, and the pairs the test counted as new agreed with their earlier selves,
+0.11 at 30+0.3: E186. A test begun on the short book stays on it, and so do rival gauntlets, which
are compared on its openings.

### Time controls

Four rungs, each about four times the last. `--tc` takes their names, in `tools/match.py` and
`tools/tune.py`, and each side then gets the rung's table unless its options name one. STC is
match.py's default.

| Rung | Clock | Hash | What it is for |
|---|---|---|---|
| VSTC | 2+0.02 | 64 | Smoke only: a short match before a long one, for crashes, illegal moves and forfeits. It decides nothing and tunes nothing. Too short for 8x8, where engines flag: smoke there at STC |
| STC | 8+0.08 | 64 | The screen, where every SPRT starts. A fail here stands; a pass goes on to LTC |
| LTC | 30+0.3 | 128 | What decides. Every behavioural change kept has passed the screen and then here. An SPSA candidate tuned here is the one test that starts here |
| VLTC | 120+1.2 | 256 | Scaling. A clock change and an SPSA result confirm here once they pass at LTC, as a non-regression test. Rival gauntlets read here as well as at STC |

The screen exists because most changes lose, and a loser ends three times sooner at STC: a test
that runs 27 hours at LTC runs 8 at STC, and one on a clear loser 2 to 3 hours rather than 6 to
10. LTC still decides, because a change can pay more at length than STC shows: ProbCut from depth
7 read +5.7 at 8+0.08 and +34.4 at 30+0.3, E112, a cut whose saving grows with every ply.

From 2026-11-30 to 2026-12-05 every change that cost speed or touched the search started at LTC,
on the reading that STC kills such changes. The cases behind that reading were tests stopped
short, not tests STC decided: ProbCut from depth 7 was left at a 2000-game cap on +5.7 +/- 11.2
(E75), and a change truly worth that passes a `[0, 5]` screen played on 97% of the time; E128's
buckets (+2.4, +2.2) and E156's line products (+6.4) were stopped by hand. syntaks led E102 by 50 at 8+0.08 and by 223 at 60+1, which
is why rival gauntlets read at length too.

A change measured to pay more with depth, such as a cut whose saving grows each ply past where STC
searches (E112's grew 7% a ply past depth 11), may screen on `[-5, 0]` instead of `[0, 5]`, so
that one level at STC still reaches LTC, with `--verify ltc:0,5`. The measurement goes in its
write-up; without one, a change screens on `[0, 5]`.

A match at fixed nodes or depth measures judgement at equal effort and nothing about speed. It
is a diagnostic, never a decision.

### Playing to a verdict

An SPRT ends at a bound and nowhere else. `tools/match.py` has no cap under `--sprt` unless
`--games` sets one, and a capped test that stops short of a bound is unfinished, not a result:
`matchq.py uncap <id>`, or `match.py --resume --games 0`, carries it on. Until 2026-11-30 SPRTs
stopped at 2000 to 4000 games and read INCONCLUSIVE: E105 at +5.4, E108 at +6.9, E117 at +5.6,
E159 at +6.5 and E174 at +5.8 were left there, which is just where a real gain of 5 sits.

How long a `[0, 5]` test takes on average, by the truth at its rung. A pair's score varies by
0.050 at 8+0.08 and 0.043 at 30+0.3, so the rungs need about as many games as each other; this
machine plays about 1,250 games an hour at STC and 350 at LTC, seven at a time. Simulated from
those, 2026-12-05:

| Truth | Passes | STC | LTC |
|---|---|---|---|
| -10 | 0% | 2,300 games, 2 h | 2,000 games, 6 h |
| -5 | 0% | 3,800 games, 3 h | 3,300 games, 10 h |
| 0 | 5% | 10,500 games, 8 h | 9,200 games, 27 h |
| +2.5 | 50% | 17,100 games, 14 h | 14,900 games, 43 h |
| +5 | 95% | 10,600 games, 8 h | 8,800 games, 26 h |
| +10 | 100% | 3,800 games, 3 h | 3,400 games, 10 h |

`[-5, 0]` is the same table moved down by 5. `[0, 10]` takes about 2,600 games at a bound and
passes a change worth 5 half the time.

Stopping is pausing. The match saves itself after every pair, so a pause, Ctrl+C, a kill or a
reboot loses only the pairs being played, and `--resume` carries on. A paused test is not read,
and it is never started again on a fresh seed: it is carried on. A resumed match must be the
same match, binaries to the byte, so one rebuilt in between is refused; `matchq.py add` copies
the binaries for that reason.

Do not stop early because the number looks good, and do not read the Elo of a passed test as
accurate: an SPRT measures which side of the bounds a change is on, and stopping at a bound
biases the estimate upward.

### Bounds

- A gain: `[0, 5]`. Not `[0, 10]`: a change worth 5 passes that only half the time.
- A change meant to be neutral, such as a new hash or a removal: non-regression,
  `--elo0 -5 --elo1 0`, screened at STC and decided at LTC (`--verify ltc:-5,0`). Not `[-20, 5]`,
  which passes a change that loses 7 half the time.
- A removal is harmful only when a gain test of the removal passes.

A failed test stands. Do not rerun it to get a pass; change the design, or drop it.

### The queue

`tools/matchq.py` plays queued matches one at a time, highest priority first, and keeps every
game. Jobs sit in groups, one to a line of work, so a session orders its own jobs without
reordering anyone else's: a group's priority decides between groups, a job's within its group,
and groups of one priority play in the order they were made. `pause`, `resume` and `priority`
take a job's number or a group's name.

An SPRT queued at STC is a screen. When it passes, the queue adds the same match at LTC on
`[0, 5]`, to its group at its priority, on the next seed so the openings come in another order.
`--verify` names other bounds or another rung, as `ltc:-5,0`, or `none` for a screen that is not
on its way to a keep.

A job waiting with higher standing stops the one playing once its pairs in flight end. A job or
group paused, a job removed, or a machine taken stops it at once, and it carries on later from its
last pair. The machine is taken while anything else runs that needs it or that a match beside
it would spoil: another `tools/match.py`, a tune, datagen, perftdiff, a speed race, racetrack,
or a fit or selftest. It counts as free again after three minutes clear, so a chain of runs keeps
it between steps. `external/games/matchq/yield.txt` adds to that list. A light job, limited by
nodes or depth on half the processors or fewer, plays on through its `user` lines, since load
cannot change its result. `tools/progress.py --serve` shows the queue with the same controls.

Run nothing beside a match that the runner cannot see, such as a timing job or a build. Keep
`--concurrency` below the core count: a starved engine flags, and the result is noise that looks
like data.

The harness was tested on cases with known answers. Results are in EXPERIMENTS.md, E1 to E3.

### Using racetrack instead

`racetrack` has the same GSPRT, but it cannot be paused or carried on, and the queue does not
run it. Only plain matches have been run through it so far:

```sh
external/engines/racetrack.exe --engine path=external/baselines/base.exe --engine path=yapper.exe \
    --all-engines tc=30+0.3 --komi 2 -s 6 -b tests/books/6s_4ply.txt \
    --format sprt --sprt elo0=0 elo1=5 alpha=0.05 beta=0.05
```

It draws on threefold repetition, as does `tools/match.py`. The USTAK rules have no
repetition rule, so that is a tournament convention rather than a rule of the game.

## SPSA

```sh
make TUNE=on EXE=yapper-tune
python tools/tune.py --list
python tools/tune.py --name lmr --params LmrBase,LmrDivisor --pairs 3000 --r-end 0.01 \
    --tc ltc --book tests/books/6s_4ply_12k.txt
python tools/tune.py --name lmr --report
```

Tune at the rung that decides, LTC, and never at VSTC: what a search wants at a few plies is not
what it wants at fifteen, and the clock's tunables least of all. 3000 pairs at LTC take about 17
hours on every core. Its candidate is the one SPRT that skips the STC screen: values tuned at
length can lose at STC and still be right.

Every number the search plays by is in `src/tune.h`, one line each with its default and range.
A normal build folds them as constants; `make TUNE=on` makes each a TEI spin option, so one
binary can play any set of values. `tools/tune.py` reads the list from the engine, plays pairs
between the values either side of where it stands, and moves every parameter at once along the
result: fishtest's schedule, one pair an iteration, on every core. It saves after every pair to
`external/tune/<name>.json`, `--resume` carries on, and `tools/progress.py` shows the run, as
paused while it waits for one. A run plays its own copy of the engine, `external/tune/<name>.exe`,
so it can span days and rebuilds. `--pause`, from another terminal, lets the pairs being played
finish and exits; Ctrl+C, a closed window or a reboot lose only those pairs. Keep the machine from
sleeping: a game asleep mid-move loses on time.

A pair takes the same minutes of clock on any machine, so a long run is shortened only by playing
more pairs at once. `--hosts` names a file of game slots on other machines, one line each: a
name, the games at once, and the command that starts a `tools/tune.py --worker` there, over ssh
or any pipe, split at its spaces with no quoting. They play beside the local slots; a slot whose
pipe breaks is started again and its pair replayed, and a session whose slots elsewhere have all
failed five times running stops with its state saved. A slot waits on its pipe with no deadline,
so give ssh a keepalive (`-o ServerAliveInterval=15`). A worker plays the engine that is there:
build it from the run's source and compare its bench, since nothing checks it. Both engines of a
pair share a machine, so a slow one shortens the clock for both and favours neither: time the
engine there under the load it will have, and if it is slower than the machine the rung was set
on give `--clock-scale`, which stretches the clock of every slot, the local ones too, so a
session's machines should be alike. Neither option is kept in the run's state. E209 played 30,000
pairs at LTC in ten and a half hours on eight rented servers.

A step falls with the room a value has to its nearer bound once that is under half the
separation asked for, so a range should not end where a value is expected to live: one that does
is held near that end.

SPSA does not measure. It walks wherever its noise leads and reports where it ended, so what it
prints is a candidate. `--report` gives the two tests that decide it, ready for the queue: the
tune build against itself with the candidate's values on one side, `[0, 5]` at the rung it tuned
at, then non-regression one rung up. Pass both, and only then change the defaults in
`src/tune.h`. Travel goes as `--r-end` times `--pairs`, so a short run at the default 0.002
barely moves and looks like a confirmation of the defaults.

A run at `--nodes` never sees the `Time` tunables, and one at a clock tunes for that clock: keep
them out of a run whose conditions cannot reach them, with `--params` or `--exclude`.
`--softnodes n` plays datagen's budget, which `--nodes` does not: no iteration begun past `n`
nodes, so every move comes from a finished one, and a cut-off at 4n.

## Viewing games

```sh
python tools/match.py ... --ptn external/games/run.ptn
python tools/ptnlink.py external/games/run.ptn 17
```

Open the file in https://ptn.ninja to browse a whole match, or open the printed link for one
game. For live analysis of a position, PTN Ninja connects to any TEI engine over a WebSocket:
run `websocketd --port=7731 ./yapper`, then connect from its engine panel with SSL off.
