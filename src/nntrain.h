/* nntrain.h - fits each size's network to self-play games. */
#ifndef NNTRAIN_H
#define NNTRAIN_H

#include <stdbool.h>

/* Millions of positions made at once: a block of 6x6 takes about 6 GB. */
#define NT_BLOCK_DEFAULT 64.0

/* Trains on one position in `keep` of the games in `paths`, aiming at a blend of the search's
 * score, weighted `lambda` by size, and the game's result, then writes net<size>.h into the folder
 * `out` for each size the games have. Sizes in one list share the filters where their boards
 * overlap, so a list of one size fits that size alone. An NVIDIA
 * GPU does the fitting, and without one it fails; `threads` read the games, make their positions,
 * lay out the card's batches and score the held-out positions. A path `@file` stands for the paths
 * in that file, one a line. `seed` picks the first weights and the order of the positions. `share`,
 * by size, is the part of a size's positions that each epoch sees, or NULL for all of them. `join`,
 * by size, is the first epoch a size's positions are in, or NULL or 0 for the first. `decay`
 * shrinks every filter weight by the rate times it at each step, or 0 for none. `rate`
 * is the first step's learning rate, or 0 for the usual one. With `warm`, the fit starts from the
 * networks this build plays for its sizes rather than from random weights, and with `from`, from
 * those `from_count` net<size>.h files.
 * `scale`, by size, is what the loss reads a score through, 0 or NULL for NN_SCALE; the engine's
 * units do not change with it. With `smooth` above 1, the search's score in the target is the mean
 * of that many scored plies' from the position on. The games stay in memory and their positions
 * are made `block` million at a time. With `stream` the games stay on disk instead: each epoch
 * takes the files in a new order and reads a block's files as it makes their positions, so a fit
 * is bounded by its index of games, 24 bytes each, not by the games. One game in 16 of each file
 * is held out of every fit, and one in `held_every` of those is scored, 1 for all of them.
 * With `resume` the fit leaves fit.ckpt in `out` as each epoch ends and, started again with the
 * same arguments, goes on from it to the same network. Progress goes to the JSON file `status` for
 * tools/progress.py, or with NULL to one named after `out` in external/games/live. Non-zero on
 * failure. */
int nntrain_run(const char *out, int keep, const double *lambda, int epochs, int threads,
                unsigned long long seed, double rate, bool warm, const char *const *from,
                int from_count, const double *share, const int *join, double decay,
                const double *scale, int smooth, double block, bool stream, int held_every,
                bool resume, const char *status, char **paths, int path_count);

#endif
