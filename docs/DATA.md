# Training data

Self-play games are the one training input Yapper has. **A file holds games, never positions or
features.** Replaying a game gives back every position in it, so nothing has to be regenerated
when a network's inputs or its shape change, and the games that taught the hand-written
evaluation went on to teach every network after it.

## Making data

```sh
python tools/datagen.py --out external/data/gen11/6s/gen11 --games 60000 --nodes 20000 \
    --generation 11
python tools/datacheck.py external/data/gen11/6s/gen11-*.ydg
```

`yapper datagen` plays the games inside the engine, one process a job, so there is no protocol,
referee or pipe in the loop, and a run uses every logical core. Each job writes its own file and
shares nothing. The budget is in nodes, so a busy machine changes the speed and not the games:
the same seed and build give the same bytes. `external/` is gitignored, so data is never
committed.

A run stops and starts again. `--pause`, with what names the run, stops every job at once and loses
only the games being played; the same command run again carries on. Each try at a game draws from
the seed and the game's place in its file alone, so a file stopped and resumed holds the same bytes
as one that never stopped, and `make datacheck` holds it to that. A file that a stopped job left
part way through a game is cut back to its last whole game, and the jobs die with the run however
it ends. For a run of a day or more, `--plan` plays a list of runs one after another under one
name, with its counts written down before it starts and the engine's bench checked at every start:
`external/data/gen14/plan.json` is one.

```sh
python tools/datagen.py --plan external/data/gen14/plan.json
python tools/datagen.py --plan external/data/gen14/plan.json --pause    # from another terminal
```

A generation gets a folder, with a folder for each size inside it and the run's log beside them:
`external/data/gen10/6s/`. Generations before 10 are under `external/data/early/`: gen 1 to 8 of
6x6 each in its own folder, and `gen1big` for gen 1 of the other sizes along with gen 9 of 6x6.
`external/data/smoke/` holds the short runs that tried datagen out.

Each game starts from 4 to 16 random plies, chosen by kind so that capstones turn up at every
point of the opening. The longer openings leave structures on the board that the engine's own
play would never build. A game is thrown away if its first search already calls it decided, which
costs no search of its own: that search's move is the game's first.

Random plies only reach the structures the engine's own play builds. `--openings <book>` plays
a line of a book in place of them, one position a line as PTN moves, the same form the match
books take; the book plies are stored unscored, as random plies are, and the format does not
change. `tools/mkopenings.py` writes such a book from Yapper's own match games or from people's,
at any point of a game, and `tools/playtak.py` turns PlayTak's history of games between people
into PTN for it. `--exclude` leaves out an earlier book's lines, so a generation starts where the
last did not, and `--swing` keeps only the positions Yapper's own search misjudged, read from the
scores it left in its own games.

**No other engine's play goes into the data**: not its games, moves or scores, as games,
openings, seeds, targets or anything a fit or a tuner is chosen by. Matches against other engines
only measure. `mkopenings.py` leaves out any game with another engine on either side, and
`playtak.py` any game with a program on either side.

Gen 12 came before that rule. E60 seeded it from the openings of games against syntaks and Topaz.
It was fitted on once, in E60, and that network was not kept. No network since has read it. Every
later fit starts from E49's network or from nothing, and names its files without gen 12. The prior
reads gens 10 and 11 only. The networks now, E97's and E108's on 6x6, were fitted from nothing. Gen 12's games were
deleted on 2026-11-15, so no list or pattern can reach them, and the generations skip from 11 to 13.

On about one ply in ten, a random move is searched as well, and played in place of the search's
choice if it comes within 0.4 of a flat of it. That is about one such deviation in 110 plies, for
8% more search. It takes games off the lines one network keeps to, and the margin keeps it from
being a blunder that the game's result would then pin on the positions before it. Komi is
mostly 2, with enough of 0, 1, 1.5, 2.5 and 3 for a network to learn what it does. Games
are played to the end under the rules, with a threefold repetition or 512 plies as a draw, the
same convention matches use. There is no adjudication: a game costs little once it is decided,
and a stored result is then always the true one.

`datacheck` reads the files with no engine and replays a sample through `tools/takref.py`, so a
game's moves and result are confirmed by code that shares nothing with `src/`. Run it on anything
new. It is also the reference reader for this format.

## The format

Files are little-endian and are plain lists of games, so joining files joins datasets. A game is
a 16-byte header, then 4 bytes for each ply:

| Offset | Type | Field |
|---|---|---|
| 0 | u32 | magic, `0x31474459`, the bytes `YDG1` |
| 4 | u8 | board size |
| 5 | i8 | komi in half flats, in black's favour |
| 6 | u8 | outcome: 1 white road, 2 black road, 3 white flats, 4 black flats, 5 draw |
| 7 | u8 | ending: 0 by the rules, 1 threefold repetition, 2 ply limit |
| 8 | u16 | plies |
| 10 | u8 | random plies at the start, which carry no score |
| 11 | u8 | generation, the round of training that made this game |
| 12 | u32 | search budget per move, in nodes |

Then for each ply, starting from the empty board:

| Offset | Type | Field |
|---|---|---|
| 0 | u16 | the move, encoded as in `src/types.h` |
| 2 | i16 | the search's score, for the side to move, or `0x7FFF` for a move the search did not choose: a random ply or a deviation |

A score at or beyond 29872 in size is a forced win or loss in `30000 - |score|` plies. Any change
to any of this needs a new magic. A file that ends part way through a game came from a killed
run, and readers stop at the last whole game.

## Reading it

In C, `data_replay()` calls a function with every position of a file, its game and its ply. That
function is the seam for any reader. `nntrain.c` keeps the files' bytes in
memory and replays their games itself, a block at a time. Moves off a disk go through
`movegen_is_legal()` like any other unproven move.

What a position gives a trainer, with nothing regenerated:

| Target or input | Where it comes from |
|---|---|
| The whole position, stacks, reserves and side to move | Replay |
| Game result, and whether it was a road or the flats | The header's outcome |
| A search score, as a second value target | The ply |
| The best move, as a policy target | The ply: every scored ply's move is the search's choice |
| Komi and board size, as inputs | The header |
| A split by game, so positions of one game never land on both sides | The file's structure |
| The eight symmetries, for augmentation | Worked out at training time, so not stored |

## Training a network

Each size has a network of its own, `nets/net<size>.bin`, and a fit writes one for each size its
games have, into the folder given first: `nets` to play it. Sizes listed together share the filters
where their boards overlap, which is how every network up to E97 was fitted, all sizes in one list.
A list of one size fits that size alone and leaves the other networks as they are, E119. Until
2026-11-29 a network was a C header in `src/`, which the write-ups below still call them. The
recipes are as they were run, when the first argument was the one file `src/net.h`:

```sh
E=external/data/early
D=$E/gen1big
yapper nntrain src/net.h 1 0.7 15 15 --share 7=0.33 --share 8=0.2 --lambda 3=0.5 \
    --lambda 4=0.5 external/data/gen10/6s/gen10-20k-*.ydg $E/gen[78]/6s/gen[78]-*.ydg \
    $D/6s/gen9-20k-*.ydg $D/3s/*.ydg $D/4s/gen1-*.ydg $D/5s/gen1-*.ydg $D/7s/gen1-*.ydg \
    $D/8s/gen1-*.ydg
make format && make
```

That is the fit of E48's network: two views of 64 filters and a head of 16 and 32 units. E44's
was the same without the head, E42's at one view of 128 filters, E40's that without gen 10, and
E39's that at 32 filters. E49's is E48's carried on, built with E48's `net.h`:

```sh
G="external/data/gen11/[5678]s/gen11-20k-*.ydg"
yapper nntrain src/net.h 1 0.7 2 15 --warm --rate 0.0005 --share 7=0.33 --share 8=0.2 \
    --lambda 3=0.5 --lambda 4=0.5 <E48's games, as above> $G $G $G $G
```

E69's is the same from E49's `net.h`, with gen 13 listed four times after gen 11, one file a cell:
`external/data/gen13/joined/gen13-*.ydg`. E70's is E69's with `--smooth 4`, E71's is E70's with
gen 14 listed twice after gen 13, one file a set: `external/data/gen14/joined/gen14-*.ydg`, and
E79's is E71's without 6x6 gens 7 to 9. E86's is E79's with gen 15's first 10,800 files listed
once after gen 14, from E49's `net.h` by `--from external/nets/e49.h`. E87's is the same games
from nothing, over 8 epochs at the first rate, and needs no network to start from:

```sh
yapper nntrain src/net.h 1 0.7 8 15 --share 7=0.33 --share 8=0.2 --lambda 3=0.5 --lambda 4=0.5 \
    --smooth 4 @external/build/e86/full.list
```

`full.list` is E79's games, gen 11 four times, gen 13 four times and gen 14 twice, then gen 15's.
With 424M positions, a fit from nothing beat the one carried on from E49 by 66, E87, where on
E49's 254M it had lost by 29. E89's, which played until E97, is E87's command on E87's list plus the 960
files of gen 15 it never read, gen 16's 6x6 files home at 07:53 on 2026-11-16 and gen 16 of the
other sizes, each listed once after the rest: `external/build/e89/full.list`, 20,775 listings,
613M positions.

E97's, which played every size but 6x6 until E143, drops 6x6's generations before 15, which E90 found
a weight, takes every gen 16 6x6 file home at 05:27 on 2026-11-17, fits twice as long with the two
big boards sitting out the first half, E92, and decays the filters, E97
(`external/build/e99/full.list`, 31,232 listings, 711M positions):

```sh
yapper nntrain src/net.h 1 0.7 16 15 --share 7=0.33 --share 8=0.2 --join 7=9 --join 8=9 \
    --decay 0.01 --lambda 3=0.5 --lambda 4=0.5 --smooth 4 @external/build/e99/full.list
```

6x6 played E108's, the same command on every file of gen 16 (`external/build/e108/full.list`,
38,640 listings, 866M positions), of whose headers only `net6.h` was kept, E121; then E134's, 6x6
alone on every file of gens 16 and 17. Since E143 the network has no linear term on the pools and
every header was fitted again. 6x6 plays E134's command in the head-only trainer
(`external/build/e134/lists/f-all.list`, 98,528 files, 1,271M positions):

```sh
yapper nntrain <out> 1 0.7 16 8 --decay 0.01 --smooth 4 --seed 0 --block 16 @f-all.list
```

The other sizes play E145's fits of gen 18 (3x3 to 8x8 but 6x6, `external/data/gen18`). 5x5, 7x7
and 8x8 come from one fit of every size: gen 18's files of 4x4 to 8x8, a quarter of 3x3's, and gen
17 6x6 files to about the other sizes' total, since the big boards need 6x6's filters
(`external/build/e145/lists/gen18.list`; its 6x6 header was thrown away):

```sh
yapper nntrain <out> 1 0.7 16 8 --share 7=0.33 --share 8=0.2 --join 7=9 --join 8=9 --decay 0.01 \
    --lambda 3=0.5 --lambda 4=0.5 --smooth 4 --seed 0 --block 16 @gen18.list
```

3x3 and 4x4 are each fitted alone on their gen 18 files (`lists/alone-<n>.list`), which fits them
better and keeps their engine within a hundredth of the fit, where sharing the grid with bigger
boards did not:

```sh
yapper nntrain <out> 1 0.7 16 8 --decay 0.01 --smooth 4 --seed 0 --block 16 --lambda 4=0.5 @alone-4.list
```

A network has no Output array since E143. A trainer reads a network's arrays by name, so an older
one still starts a fit, with its straight sum of the pools dropped.

`--join 7=9` keeps 7x7's positions out of every epoch before the ninth. The filters are shared by
every size, and a size with few games for its squares is fitted best late and briefly: the big
boards then take their usual share of each step on filters 6x6 has already shaped, and are seen
no more often than in a fit of eight epochs. Without it, as gen 16 grows, 6x6 takes more of every
step and 7x7 pays for it: E92.

`--decay 0.01` shrinks every filter weight by a hundredth of the rate at each step, apart from
the step the loss asks for. A row few positions reach then fades toward zero rather than keeping
what a few examples left in it, and every size held out better for it: E97. The heads are left
alone.

Every step also holds a filter weight inside 8 bits, 127 where a weight of 1 is 255, since the
engine keeps a network's rows in 8 bits when every one fits and in 16 when not. Master's 192
carried on two epochs inside the limit fitted as well as without it: E206. A network fitted
before the limit still plays, on rows of 16.

Gen 11 is listed four times, which weighs it four times as heavily: listed once, as a twentieth of
the positions, it hardly moved the network. A file listed again is read once and weighed again.
Windows starts no command longer than 32,767 characters, so a long list goes in a file, a path a
line, `#` for a comment, and is given as `@file`: `ls ... > games.list`, then `@games.list` among
the games. The arguments are the
folder the networks go in, the one-in-N positions to keep, `lambda`, the epochs and the threads,
then the options, then the games. A fit writes a network for each size the games have and no
other, and a size with no network counts flats. The engine picks up a network the next time it is
built. After swapping one in by hand, check that bench changed: a copied file can keep an older
date, and `make` will then quietly do nothing. Bench plays 4x4 to 7x7, so a new 3x3 or 8x8 does not
move it.

A size's width is its `NN_FILTERS_<size>` in `src/nn.h`, a multiple of 32, in each of the
`NN_SIDES` views, and the head is `NN_L2` and `NN_L3`. A fit takes the width of the sizes in its
games and stops if they differ, since sizes fitted together share their filters. A network of
another shape or width stops the build, so to fit a new one, move that size's network aside,
build, which then counts flats there, and fit.

`--seed n`, before the game files, picks other first weights and another order of the
positions, which is how to see how far two fits of the same games play apart. `--share 8=0.2`
puts a fifth of 8x8's positions into each epoch, drawn afresh each time, for a size with too few
games for every epoch to see them all. Weighting its loss instead would not do: the optimiser
rescales the steps of the weights only that size reaches, so they would move as far as ever.
`--lambda 4=0.5` gives one size a `lambda` of its own, since the best one differs by board: E39.
`--scale 6=170` reads a score through a scale of its own in the loss, for one size or, without the
size, for all; the engine's units stay NN_SCALE's, since the search's score in the target holds
the output to them. Self-play's results are more decisive than 310 says, and more so the smaller
the board: the scale that fits gen 11's results best is 120 on 3x3 and 4x4, 140 on 5x5, 160 to 170
on 6x6, 240 on 7x7 and 280 on 8x8. Fitted with those, E49's recipe lost 10.2 to E49 itself, so
310 stays: E67.

`--smooth 4` puts in the target, in place of a position's own score, the mean as a chance of
winning of the next four scored plies' scores, each read for the side to move there; a deviation's
unscored ply is skipped and a forced result counts as a win or a loss. A side's score moves by about
half a flat from one of its moves to its next in level middle games, and the later searches see
further, so the mean is the steadier target. The data does not change: the trainer reads ahead in
the game it already holds. It gained 16 on E49's games and 28 more on gen 13's: E68, E70.

`--warm` starts each size in the games from the network the binary was built with instead of
random weights, and `--from net6.bin`, given once a size, from that file, so any build can carry on
any network of its shape; either prints the held-out loss before the first step, so the report says
what the fit added. Sizes started together must agree where their boards share the grid, as sizes
fitted together always have; once one has been fitted alone, start it alone. Under `--from`, a
size in the games with no file of its own starts its head, and any cells no file reaches, from
random weights, which is how a size can start from another's filters: `--from nets/net6.bin` with
7x7's games takes 6x6's filters for all of 7x7's lines but the middle one. `--rate r` sets the first
step's rate, which then falls on the usual cosine; a fit from a network that has already learned
wants a smaller one than the 0.002 a fit from nothing starts at. A warm fit at a rate near zero
writes back the network it started from, byte for byte.

Only positions the evaluation is really asked about are used. A side able to win on the spot, a
road being answered, a forced result and the random plies all go to the search rather than to a
stand pat, so they are left out. That is why what a road threat is worth is still set by hand.

The target is `lambda` times the search's score, through the scale of 310, plus the rest times
the game's result. The scale is held fixed, which keeps a flat near 100. It sets what a hundredth
of a flat means, and the search's margins are written in those units: letting it float would
retune them by accident.

A sixteenth of the games are held out, chosen by a game's place in its own file, so a game is
held out whatever else a fit reads. The report gives the held-out loss against the target and
against results alone, after every epoch, and at the end for each group of games: one size,
generation and budget. Results alone is the one to compare across fits, and a group's line
compares between any two fits that read its files. It cannot choose `lambda`, since a target
nearer the results always scores nearer them, nor which games to fit on: a fit on only the last
two generations scored best on them by far and lost 80 to one that kept the one before, E39.

Each size's held-out loss is printed every epoch too, since one size can run out of games while
the rest still learn. A held-out loss that rises while the fit's falls means it has: 150,000 games
of 7x7 or 8x8 did that after two epochs, E38 and E39, where 6x6's millions never have. That is
what `--share` is for.

The network written is the mean of the weights over the last tenth of the steps, not where the
last step left them. Even that late, a held-out loss moves by up to 0.003 from one epoch to the
next, so where a fit happened to stop would otherwise decide much of how good it is: E39.

**Fit on more than the last generation.** Self-play only teaches what self-play does. One engine
won so well by racing stones down that only 3% of its games against itself ended in a road, and a
fit on those games alone forgot what roads are worth: it fell far behind against an outside
opponent while its loss looked excellent. Check the outcomes `datacheck` prints before fitting,
and judge a fit against an engine that does not play like it.

A network is fitted on the same rounded weights the engine runs, so the last line, the engine
against the fit on held-out positions, should read within a hundredth or so. Anything more means
the engine and the trainer read a position differently.

An NVIDIA GPU does the fitting, and `nntrain` stops at once on a machine without one: a CPU is a
hundred times slower, which the data has outgrown. Nothing is needed to build for it: the tooling
build finds the CUDA driver and NVRTC, the toolkit's runtime compiler, when it runs, on the path
or under `CUDA_PATH`, and compiles its kernels for the card it finds. `make release` leaves it
out. The threads read the games, make their positions, lay out batches and score the held-out
positions.

A fit gives the same bytes on every run and whatever the threads: the GPU adds gradients in fixed
point, where order does not matter. The held-out positions are scored, and the engine checked
against the fit, on the CPU, so a kernel that read a position differently would show in the last
line.

The trainer keeps the games in memory as the files hold them, 4 bytes a ply, and makes positions
from them as it goes. Reading replays each game once, to count what the fit takes from it, and
makes the held-out positions then. When the positions to fit are more than a block, 64 million
unless `--block m` says how many millions, each epoch shuffles the games and makes their
positions a block of games at a time, while the card waits; a block of 6x6 takes about 6 GB.
Otherwise they are made once. Gen 15's first 4.3 million games were 1.83 GB.

Games that do not fit in memory stay on disk with `--stream`: the trainer keeps an index of 24
bytes a game, each epoch takes the files in a new order rather than the games, and a block reads
its own files as it makes their positions, shuffled within the block as before. A list that fits
one block gives the same network either way, byte for byte. One game in 16 of each file is held
out of every fit, by its place in the file; `--held n` scores one in n of those, for a list whose
held-out positions would not fit either. With `--resume` a fit leaves `fit.ckpt` in its output
folder as each epoch ends and, started again with the same arguments, goes on from it to the same
network; a checkpoint of other games, arguments or weights is refused, not overwritten. Gen 19's
8.7 billion positions, 53 GB in 190,000 files, are read in six minutes and fitted at 10.5 GB:

```sh
yapper nntrain <out> 1 0.7 16 8 --decay 0.01 --smooth 4 --seed 0 --block 48 --stream --held 32 \
    --resume @gen19-all.list
```

A fit takes every core it is given, so nothing can be timed or matched alongside it. A lower loss
is not a claim of strength: only an SPRT makes one.

A fit run from the repository's root writes where it stands to
`external/games/live/fit-<parent>-<folder>.json`, after the last two parts of the output folder's
path, every two seconds, and
`tools/progress.py` shows it with the matches; `--status file` writes it elsewhere. `datagen.py`
does the same for a run of self-play. Nothing in either file feeds the fit or the games.

## The move prior's weights

The search's prior over moves, `prior.c`, is fitted on the same games, aimed at the move each
scored ply played, which is the search's own choice. `nets/prior<N>.bin` holds it for an N x N
board as the integers the engine plays with, so that `prior.c` rounds nothing and what was checked
is what plays. Every size has the same shape, 64 wide, and its own weights, since every move of a
board has a row and the layer reads every square. The arrays are named for the size, `Prior6Stack`
and so on:

| Array | Values | What it is |
|---|---|---|
| `Stack` | 2,299 x 9 x 64, 16 bits | what a stack adds to a square's sums, by where it lies in that square's 3x3 window; at 256 to 1 |
| `Mark` | 4 x 9 x 64 | the same for a square where either side's placement ends a road, and for the squares of the last two moves |
| `Base` | 9 x 64 | a square's sums on an empty board, by which cells of its window are on the board |
| `Fact` | facts x 64 | a row for each whole fact: each side's reserves and capstones, the flat lead from -20 to 20, komi from -4 to 4 |
| `Squeeze`, `SqueezeBias` | 8 x 64, and 8 of 32 bits | a square's vector to the 8 units the whole board's layer reads |
| `Layer`, `LayerBias` | 64 x inputs in 8 bits at 64 to 1, and 64 | the whole board's layer: 8 units a square, padded with nothing to a multiple of 32 |
| `Before` | 2 x (moves + 1) x 64 | a row of the whole board's vector for the last move and for the one before, the last of each for none |
| `Back`, `BackShift` | 64 x 64 in 8 bits, and 64 | the whole board's vector back into a square's sums |
| `Move`, `MoveBias`, `MoveShift` | moves x 64 in 8 bits, and one each | every move's own row against the whole board's vector, and its bias in 256ths of a nat |
| `Role`, `RoleShift` | roles x 7 x 64 in 8 bits, and one each | what a move does to a square, by what tops the square, against the square's vector |
| `Source`, `SourceShift` | sources x 64 in 8 bits, and one each | a spread's landing as its source square reads it |
| `Turn` | N^2 + 2 of 64 bits, low word first | the weights of the sum that picks the orientation a position is read in |

| Size | Moves | Facts | Inputs | Roles | Sources |
|---|---|---|---|---|---|
| 3x3 | 135 | 74 | 96 | 39 | 48 |
| 4x4 | 496 | 84 | 128 | 51 | 96 |
| 5x5 | 1,575 | 98 | 224 | 63 | 160 |
| 6x6 | 4,572 | 116 | 288 | 75 | 240 |
| 7x7 | 12,495 | 138 | 416 | 87 | 336 |
| 8x8 | 32,704 | 158 | 512 | 99 | 448 |

What a move does to a square is a placement by its stone, a spread at its source by direction and
stones carried, and at each landing by direction, stones dropped and whether it is the last: 3 +
12N. A landing as its source reads it is by direction, which hop, stones dropped and whether it is
the last: 8N(N - 1), past 255 from 7x7, so nothing that holds one may be a byte.

A row in 8 bits is at 2 to the power of its shift to a weight of 1, the largest that holds its
largest weight, and is written 16 bits wide, the narrowest a file has. The moves are numbered
placements first, square by square from a1 along the rank, a flat, a wall and a capstone each;
then the spreads, by square, by direction north, east, south and west, and by the pattern of their
drops as `move_spread()` takes it.

The fitter is not in the repository. E185's was a lab in PyTorch under `external/`: it reads the
games through the engine's own board and move generator, fits in floating point with a random
symmetry a batch, and turns the fit into these integers as the 6x6 prototype that was played did,
byte for byte on 6x6. On each size's held-out positions the engine names the game's move within
0.12 of a point of the fit's floats from 4x4 to 8x8 (E191, E193); on 3x3 1.9 below, where the fit's
squeeze passes the 7 bits it is read in. `TODO(engine)`: a fitter here, as `nntrain` is for the
evaluation, before the prior is next refitted. Selftest holds what a file
cannot break silently: every move's prior the same on a position's eight turns and with the
colours exchanged, and the same alone as in a list.

## Network files

The networks are `nets/net3.bin` to `nets/net8.bin` and the priors' `nets/prior3.bin` to
`nets/prior8.bin`, kept in git
LFS, so a clone needs `git lfs pull` before it builds. The build turns each into a header under
`build/nets/` with `src/netembed.c`, which it compiles for the host, and the engine includes those,
so a binary carries its networks and reads no file to play. A file that is still an LFS pointer, or
is damaged, stops the build: an engine without its network still plays, badly, and says nothing.

A file is named arrays of integers, every number little-endian:

| Bytes | Field |
|---|---|
| 4 | `YNET` |
| 4 | version, 1 |
| 4 | how many arrays |

and then, for each array:

| Bytes | Field |
|---|---|
| 32 | its name, NUL-padded: the C name the engine is built with, `Net6Filters`, `Prior6Stack` |
| 4 | bytes a value: 2 or 4, signed |
| 4 | how many values |
| 2 or 4 each | the values |

Nothing follows the last array. The format knows no shape: the names and counts are the trainer's,
the engine checks the counts when it is built, so a new shape needs no new version. `nntrain`
writes these through `src/netfile.c`, and the prior's file is written the same way.
