/* prior.h - a prior over the moves of a position, read from the position once: every square gets
 * a vector from the stacks around it, the whole board one from those, and each move is scored
 * from the vectors at the squares it touches. Fitted to the moves the search chose in self-play
 * games, a set of weights for each size. E185. */
#ifndef PRIOR_H
#define PRIOR_H

#include "board.h"
#include "types.h"

/* What every size shares. Once, before any other call. */
void prior_init(void);

/* Builds the tables of a size's prior, and lets the last size's go. Before a search, never during
 * one, as nn_select() is. A size without weights has no prior and is no error; false only when
 * the tables cannot be had. */
bool prior_select(int size);

/* Whether there is a prior for a board of this size: its weights are in the build and it was the
 * last size selected. */
bool prior_ready(int size);

/* Every move's prior in 256ths of a nat, where prior_ready() holds for the board. `prev` and
 * `prev2` are the moves that led to the position, either MOVE_NONE. A position and its mirror
 * images get the same numbers, move for move, as do two that differ by the colours exchanged. */
void prior_logits(const Board *b, Move prev, Move prev2, const Move *moves, int count, i32 *out);

#endif
