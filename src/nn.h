/* nn.h - the network: a position's stacks summed into hidden units, and those units scored.
 * docs/ARCHITECTURE.md says why it has this shape. Every size has a network of its own in this
 * shape, as wide as its games can fill, compiled in from nets/net<size>.bin, and only the size in
 * play is spread into a table. */
#ifndef NN_H
#define NN_H

#include "board.h"

/* A hidden unit is one of the filters seen through one of the board's eight symmetries, from one
 * side's view, and the output weighs all eight alike, so turning the board cannot change the
 * score. Each view has weights for a stack of its own and for one of the other side's, so a unit
 * can weigh what both sides have, where one view whose rows the other side subtracts could only
 * weigh the difference: E43. White's view and black's are the same weights, so swapping the
 * colours and the side to move swaps the views and cannot change the score either. */
#define NN_ORIENTATIONS 8
#define NN_SIDES        2

/* Each size's filters: as many as its games can fill and no more, since a node pays for every one
 * (E204). nn.c compiles its kernels once for each size with that size's count a constant in them,
 * so a narrow size runs as it would if no other were wider. Sizes fitted together share their
 * filters, so they must share a count. */
#define NN_FILTERS_3 64
#define NN_FILTERS_4 64
#define NN_FILTERS_5 64
#define NN_FILTERS_6 192
#define NN_FILTERS_7 64
#define NN_FILTERS_8 64

/* The widest, which sizes whatever every size shares: a frame, and a head's first layer. */
#define NN_WIDER(a, b) ((a) > (b) ? (a) : (b))
#define NN_FILTERS_MAX                                                                             \
    NN_WIDER(NN_WIDER(NN_WIDER(NN_FILTERS_3, NN_FILTERS_4), NN_WIDER(NN_FILTERS_5, NN_FILTERS_6)), \
             NN_WIDER(NN_FILTERS_7, NN_FILTERS_8))

/* One view's units at a width, both views', and the pools a head reads: [view][filter]. */
#define NN_VIEW(filters)   (NN_ORIENTATIONS * (filters))
#define NN_HIDDEN(filters) (NN_SIDES * NN_VIEW(filters))
#define NN_POOLS(filters)  (NN_SIDES * (filters))
#define NN_HIDDEN_MAX      NN_HIDDEN(NN_FILTERS_MAX)
#define NN_POOLS_MAX       NN_POOLS(NN_FILTERS_MAX)

static inline int nn_filters(int size) {
    static const int filters[MAX_SIZE + 1] = {
        [3] = NN_FILTERS_3, [4] = NN_FILTERS_4, [5] = NN_FILTERS_5,
        [6] = NN_FILTERS_6, [7] = NN_FILTERS_7, [8] = NN_FILTERS_8,
    };
    return filters[size];
}

/* An occupied square is one token: its top stone's type and the colours of its top six stones,
 * which are the low bits of the stack's word. The colours are folded so the top stone is its
 * owner's, and a view reads the token as its own or the other side's.
 * 96 per type: 63 stacks of six stones or fewer, 32 taller ones, and one never used. */
#define NN_WINDOW 6
#define NN_TOKENS (3 * 96)
#define NN_INPUTS                                                                  \
    (NN_SIDES * NN_TOKENS) /* a cell's rows: the viewer's tokens, then the other's \
                            */
#define NN_BUCKETS 8

/* Fixed point. An activation of 1 is NN_QA. An output of 1 is NN_SCALE hundredths of a flat,
 * which keeps a flat near 100: the search's margins are written in those units. */
#define NN_QA    255
#define NN_SCALE 310

/* A head reads each filter's units pooled over the eight orientations, in both views, with the
 * skip inputs, through NN_L2 and then NN_L3 clipped units. It is the only reading of the stacks:
 * a straight sum of the pools beside it carried the board while a third of the head died, E143.
 * Pooling first keeps the head blind to how the board is turned. */
#define NN_L2 16
#define NN_L3 32

/* The head's fixed point. A filter's squares pooled over the orientations are cut by
 * NN_POOL_SHIFT to fit 16 bits, after which a pooled 1 is NN_QU and stands for QA * QA / 2^16 of
 * the squares, and the fit reads them so. A weight of 1 is NN_Q2, NN_Q3 and NN_Q4 by layer, and a
 * unit of the head is cut back to 16 bits, where 1 is NN_QY, before the next layer reads it.
 * Past 128 filters the second layer's 1 is 128, or its sum would outgrow 32 bits: a network's
 * width says how its weights are written, so a file needs nothing more. */
#define NN_POOL_SHIFT  5
#define NN_QU          2048
#define NN_Q2(filters) ((filters) > 128 ? 128 : 256)
#define NN_Q3          256
#define NN_Q4          256
#define NN_QY          16384

/* The largest weight a trainer may write in each layer, which keeps every sum in 32 bits. */
#define NN_L2_LIMIT(filters) (NN_Q2(filters) * 3 / 2)
#define NN_L3_LIMIT          512
#define NN_L4_LIMIT          1024

/* The skip inputs in the units both the fit and the head read them in. */
#define NN_LEAD_UNIT    16
#define NN_RESERVE_UNIT 16
#define NN_KOMI_UNIT    4

/* Weights as a trainer writes them for one size: each of that size's filters once, before the
 * symmetries are applied, with a cell for each square of that size, and its bias, skip and head. A
 * pool is [view][filter], the side to move's view first. */
typedef struct NNWeights {
    const i16 *filters; /* [cell][input][filter], a cell a square, rank by rank */
    const i16 *bias;    /* [filter], the same in both views */
    const i32 *skip;    /* [bucket][4]: lead, reserve, komi and a constant, in 64ths */
    const i16 *l2;      /* [bucket][unit][pool] */
    const i16 *l2_skip; /* [bucket][unit][3]: lead, reserve and komi */
    const i32 *l2_bias; /* [bucket][unit], in NN_QU * NN_Q2 */
    const i16 *l3;      /* [bucket][unit][unit of the layer before] */
    const i32 *l3_bias; /* [bucket][unit], in NN_QY * NN_Q3 */
    const i16 *l4;      /* [bucket][unit of the layer before] */
} NNWeights;

/* The accumulator of one node, white's view and then black's, each begun at the bias, and the
 * tokens it was summed from. A size narrower than the widest fills the front of it and leaves the
 * rest unset. */
typedef struct NNFrame {
    _Alignas(64) i16 acc[NN_HIDDEN_MAX];
    i16 feature[SQUARE_COUNT]; /* 0 for empty, else token + 1, negated for a black top */
    bool computed;
} NNFrame;

/* What the network is scored on besides the stacks, all from the side to move's view. */
typedef struct NNInputs {
    int stm;
    int bucket;  /* by stones left */
    int lead;    /* flats ahead in half flats, komi included */
    int reserve; /* stones in hand ahead */
    int komi;    /* in half flats */
} NNInputs;

/* Readies the network compiled in for `size`, unless one is already installed there, and frees
 * every other size's table: a table is tens of megabytes, and a game plays one size. Not while a
 * search runs. False if out of memory; true for a size with no network, which counts flats. */
bool nn_select(int size);

/* Replaces the network for a size, or removes it with NULL. False if out of memory. */
bool nn_install(int size, const NNWeights *weights);

/* The weights compiled in for a size, or NULL. */
const NNWeights *nn_builtin(int size);

bool nn_ready(int size);

/* Whether a size's network is kept with its rows in 8 bits: every filter weight fits. */
bool nn_narrow(int size);

/* The cell whose weights square `sq` of a board of `size` reads under symmetry `g`, both counted
 * rank by rank on that board. The trainer uses it too. */
int nn_cell(int size, int g, int sq);

/* A square's token as stored in a frame. */
int nn_feature(const Board *b, int sq);

void nn_refresh(const Board *b, NNFrame *frame);

/* `frame` for `b`, from `from`, the frame of an ancestor, where every square a move has
 * changed since is in `touched`. Must equal nn_refresh() bit for bit: selftest holds it. */
void nn_derive(const Board *b, NNFrame *frame, const NNFrame *from, u64 touched);

/* The score in 64ths of a hundredth of a flat, for the side to move. */
i64 nn_score(int size, const NNFrame *frame, const NNInputs *in);

#endif
