/* prior.c - a prior over the moves of a position, read from the position once.
 *
 * Every square gets a vector: a sum of rows, one for what stands on each square of the 3x3 window
 * around it and where in the window that is, with rows for the board's whole facts; clipped. The
 * whole board's vector reads those, squeezed to a few units a square, through one layer, with a
 * row for each of the last two moves, and is sent back into every square through a row of its own.
 * A move is scored from the vectors at the squares it touches, each against a row for what the
 * move does there, and from the whole board's vector against the move's own row. So the position
 * costs the same whatever the moves are, and a move costs a few short dot products. E185.
 *
 * Integers throughout. The weights are nets/prior<N>.bin's, already the integers played with:
 * nothing here rounds one, so what was fitted and checked is what plays. A square's sums are at
 * 256 to 1. What the moves read is in 7 bits against weights in 8, each row at its own power of
 * two, so 32 products fit a register. A logit is in 256ths of a nat.
 *
 * A position and its seven mirror images must read alike to the last bit, or a search differs on
 * a turned board. No fit is that symmetric, so the position is turned to one orientation before
 * anything reads it: the one that gives the least of a fixed sum over its stacks and its last two
 * moves. Where turns tie, which is when the position is its own mirror image, every tied turn is
 * read and the mean taken. Selftest holds it.
 *
 * Each size has weights of its own, since every move of a board has a row and the layer reads
 * every square, and only the size in play has its tables built, as the value network does. The
 * code that reads a position is compiled once for each size, so that the board's side is a
 * constant wherever a loop counts squares. */
#include "prior.h"

#include <assert.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#define PRIOR_C      64   /* a square's vector */
#define PRIOR_D      64   /* the whole board's */
#define PRIOR_FLAT   8    /* units a square is squeezed to for the whole board's layer */
#define PRIOR_STACKS 2299 /* the stacks told apart: a top, and up to eight stones by side */
#define PRIOR_MARKS  4    /* sets of squares: where either side ends a road, the last two moves */
#define PRIOR_TOPS   7    /* what tops a square: nothing, or either side's flat, wall, capstone */
#define PRIOR_ONE    256
#define PRIOR_MAX_SQ (MAX_SIZE * MAX_SIZE)
#define PRIOR_MAX_IN (PRIOR_FLAT * PRIOR_MAX_SQ)

/* What follows from a board's side: what a move does to a square (a placement by its stone; a
 * spread at its source by direction and stones carried, and at each landing by direction, stones
 * dropped and whether it is the last), each landing as its spread's source reads it, the layer's
 * inputs to a multiple of 32, and rows for the whole facts: each side's reserves and capstones,
 * the flat lead from -20 to 20 and komi from -4 to 4. */
#define PRIOR_ROLES(n)           (3 + 12 * (n))
#define PRIOR_SOURCES(n)         (8 * (n) * ((n)-1))
#define PRIOR_IN(n)              ((PRIOR_FLAT * (n) * (n) + 31) / 32 * 32)
#define PRIOR_FACTS(flats, caps) (2 * ((flats) + 1) + 2 * ((caps) + 1) + 41 + 9)

_Static_assert(PRIOR_C % 32 == 0 && PRIOR_D % 32 == 0 && PRIOR_FLAT == 8,
               "rows are read 32 lanes and eight at a time");

/* A size's weights, read where the build put them.
 *
 * stack: what a stack adds to an empty square's sums, by where its square lies in the window,
 * [stack][ky * 3 + kx][C]; an empty square's rows are nothing. mark: the same for a square in one
 * of the sets. base: a square's sums on an empty board, by which cells of its window are on the
 * board, nine classes. fact: a row for each whole fact. before: a row of the whole board's vector
 * for each move that can have been played last, then for the one before it, the last of each for
 * none. The 8-bit rows are held 16 wide: the layer's at 64 to 1, and the rest each at 2^shift to
 * 1, its row's largest power of two that holds every weight. turn: the weights of the sum that
 * picks the orientation, 64 bits each, low word first. */
typedef struct PriorWeights {
    int moves, flats, caps;
    const i16 *stack, *mark, *base, *fact, *squeeze;
    const i32 *squeeze_bias;
    const i16 *layer;
    const i32 *layer_bias;
    const i16 *before, *back, *back_shift, *move;
    const i32 *move_bias;
    const i16 *move_shift, *role, *role_shift, *source, *source_shift;
    const i32 *turn;
} PriorWeights;

#define PRIOR_BUILTIN(N, MOVES, FLATS, CAPS)                                                 \
    _Static_assert(                                                                          \
        sizeof(Prior##N##Stack) == sizeof(i16) * PRIOR_STACKS * 9 * PRIOR_C &&               \
            sizeof(Prior##N##Mark) == sizeof(i16) * PRIOR_MARKS * 9 * PRIOR_C &&             \
            sizeof(Prior##N##Base) == sizeof(i16) * 9 * PRIOR_C &&                           \
            sizeof(Prior##N##Fact) == sizeof(i16) * PRIOR_FACTS(FLATS, CAPS) * PRIOR_C &&    \
            sizeof(Prior##N##Squeeze) == sizeof(i16) * PRIOR_FLAT * PRIOR_C &&               \
            sizeof(Prior##N##SqueezeBias) == sizeof(i32) * PRIOR_FLAT &&                     \
            sizeof(Prior##N##Layer) == sizeof(i16) * PRIOR_D * PRIOR_IN(N) &&                \
            sizeof(Prior##N##LayerBias) == sizeof(i32) * PRIOR_D &&                          \
            sizeof(Prior##N##Before) == sizeof(i16) * 2 * ((MOVES) + 1) * PRIOR_D &&         \
            sizeof(Prior##N##Back) == sizeof(i16) * PRIOR_C * PRIOR_D &&                     \
            sizeof(Prior##N##BackShift) == sizeof(i16) * PRIOR_C &&                          \
            sizeof(Prior##N##Move) == sizeof(i16) * (MOVES)*PRIOR_D &&                       \
            sizeof(Prior##N##MoveBias) == sizeof(i32) * (MOVES) &&                           \
            sizeof(Prior##N##MoveShift) == sizeof(i16) * (MOVES) &&                          \
            sizeof(Prior##N##Role) == sizeof(i16) * PRIOR_ROLES(N) * PRIOR_TOPS * PRIOR_C && \
            sizeof(Prior##N##RoleShift) == sizeof(i16) * PRIOR_ROLES(N) * PRIOR_TOPS &&      \
            sizeof(Prior##N##Source) == sizeof(i16) * PRIOR_SOURCES(N) * PRIOR_C &&          \
            sizeof(Prior##N##SourceShift) == sizeof(i16) * PRIOR_SOURCES(N) &&               \
            sizeof(Prior##N##Turn) == sizeof(i32) * 2 * ((N) * (N) + 2),                     \
        "nets/prior" #N ".bin is another shape's");                                          \
    static const PriorWeights PriorBuiltin##N = {                                            \
        MOVES,                                                                               \
        FLATS,                                                                               \
        CAPS,                                                                                \
        Prior##N##Stack,                                                                     \
        Prior##N##Mark,                                                                      \
        Prior##N##Base,                                                                      \
        Prior##N##Fact,                                                                      \
        Prior##N##Squeeze,                                                                   \
        Prior##N##SqueezeBias,                                                               \
        Prior##N##Layer,                                                                     \
        Prior##N##LayerBias,                                                                 \
        Prior##N##Before,                                                                    \
        Prior##N##Back,                                                                      \
        Prior##N##BackShift,                                                                 \
        Prior##N##Move,                                                                      \
        Prior##N##MoveBias,                                                                  \
        Prior##N##MoveShift,                                                                 \
        Prior##N##Role,                                                                      \
        Prior##N##RoleShift,                                                                 \
        Prior##N##Source,                                                                    \
        Prior##N##SourceShift,                                                               \
        Prior##N##Turn,                                                                      \
    };

#if __has_include("nets/prior3.h")
#include "nets/prior3.h"
PRIOR_BUILTIN(3, 135, 10, 0)
#define PRIOR_BUILTIN3 &PriorBuiltin3
#else
#define PRIOR_BUILTIN3 NULL
#endif
#if __has_include("nets/prior4.h")
#include "nets/prior4.h"
PRIOR_BUILTIN(4, 496, 15, 0)
#define PRIOR_BUILTIN4 &PriorBuiltin4
#else
#define PRIOR_BUILTIN4 NULL
#endif
#if __has_include("nets/prior5.h")
#include "nets/prior5.h"
PRIOR_BUILTIN(5, 1575, 21, 1)
#define PRIOR_BUILTIN5 &PriorBuiltin5
#else
#define PRIOR_BUILTIN5 NULL
#endif
#if __has_include("nets/prior6.h")
#include "nets/prior6.h"
PRIOR_BUILTIN(6, 4572, 30, 1)
#define PRIOR_BUILTIN6 &PriorBuiltin6
#else
#define PRIOR_BUILTIN6 NULL
#endif
#if __has_include("nets/prior7.h")
#include "nets/prior7.h"
PRIOR_BUILTIN(7, 12495, 40, 2)
#define PRIOR_BUILTIN7 &PriorBuiltin7
#else
#define PRIOR_BUILTIN7 NULL
#endif
#if __has_include("nets/prior8.h")
#include "nets/prior8.h"
PRIOR_BUILTIN(8, 32704, 50, 2)
#define PRIOR_BUILTIN8 &PriorBuiltin8
#else
#define PRIOR_BUILTIN8 NULL
#endif

static const PriorWeights *const PriorBuiltin[MAX_SIZE + 1] = {
    [3] = PRIOR_BUILTIN3, [4] = PRIOR_BUILTIN4, [5] = PRIOR_BUILTIN5,
    [6] = PRIOR_BUILTIN6, [7] = PRIOR_BUILTIN7, [8] = PRIOR_BUILTIN8,
};

/* A move: its own row, its bias, and what it does where. */
typedef struct PriorMove {
    _Alignas(32) i8 row[PRIOR_D];
    i32 bias;
    u8 parts, sq[MAX_SIZE + 1], role[MAX_SIZE + 1];
    u16 source[MAX_SIZE]; /* each landing as the source square reads it: past 255 from 7x7 */
    u8 shift;
} PriorMove;

typedef struct PriorWindow {
    u8 count, square[9], row[9];
} PriorWindow;

/* The tables of the size in play. */
static struct {
    int size; /* 0 for none */
    const PriorWeights *w;
    void *block;
    PriorMove *move;
    u16 *id;    /* a move's number, as the fit numbers them: [65536] */
    u16 *under; /* every move's number once turned: [8][moves + 1] */
    i8 *layer, *back, *role, *source;
    u8 *back_shift, *role_shift, *source_shift;
    /* The board's eight symmetries: where each square goes, and each square's weight in the sum
     * that picks the turn under each. */
    u8 to[8][PRIOR_MAX_SQ];
    i64 turn[PRIOR_MAX_SQ + 2], turn_by[PRIOR_MAX_SQ][8];
    u8 cls[PRIOR_MAX_SQ];
    /* The squares whose windows hold a cell, each with the row of the cell's nine that it takes,
     * and the same from the other end: the cells of a square's window. */
    PriorWindow window[PRIOR_MAX_SQ], gather[PRIOR_MAX_SQ];
} Prior;

static int PriorStackBase[11];
static _Alignas(32) const i8 PriorNothing[PRIOR_D];

/* Squares count rank by rank here, from 0. */
static inline int prior_index(int n, int sq) { return (sq >> 3) * n + (sq & 7); }
static inline int prior_square(int n, int cell) { return (cell / n) << 3 | cell % n; }

/* Every move of the board, numbered as the fit numbers them, and what each does where. Returns
 * how many there are. */
static int prior_number_moves(int n) {
    const int sq_count = n * n;
    memset(Prior.id, 0xFF, sizeof(u16) * 65536);
    int id = 0;
    for (int cell = 0; cell < sq_count; cell++) {
        for (int type = 0; type < 3; type++) {
            Prior.id[move_place(prior_square(n, cell), (StoneType)type)] = (u16)id;
            Prior.move[id].parts                                         = 1;
            Prior.move[id].sq[0]                                         = (u8)cell;
            Prior.move[id].role[0]                                       = (u8)type;
            id++;
        }
    }
    for (int cell = 0; cell < sq_count; cell++) {
        const int file = cell % n, rank = cell / n;
        const int room[4] = {n - 1 - rank, n - 1 - file, rank, file};
        const int step[4] = {n, 1, -n, -1};
        for (int dir = 0; dir < 4; dir++) {
            for (int pattern = 1; pattern < 1 << n; pattern++) {
                const int hops = __builtin_popcount((unsigned)pattern);
                if (hops > room[dir]) {
                    continue;
                }
                const Move m  = move_spread(prior_square(n, cell), (Direction)dir, pattern);
                PriorMove *mv = &Prior.move[id];
                Prior.id[m]   = (u16)id;
                mv->sq[0]     = (u8)cell;
                mv->role[0]   = (u8)(3 + dir * n + move_carry(m) - 1);
                int at = cell, hop = 0, last = -1;
                for (int i = 0; i < n; i++) {
                    if (pattern >> i & 1) {
                        const int dropped = i - last, ends = hop + 1 == hops;
                        at += step[dir];
                        mv->sq[hop + 1] = (u8)at;
                        mv->role[hop + 1] =
                            (u8)(3 + 4 * n + dir * 2 * n + (dropped - 1) * 2 + ends);
                        mv->source[hop] =
                            (u16)(((dir * (n - 1) + hop) * n + dropped - 1) * 2 + ends);
                        last = i;
                        hop++;
                    }
                }
                mv->parts = (u8)(1 + hops);
                id++;
            }
        }
    }
    return id;
}

static void prior_windows(int n) {
    memset(Prior.window, 0, sizeof(Prior.window));
    memset(Prior.gather, 0, sizeof(Prior.gather));
    for (int cell = 0; cell < n * n; cell++) {
        const int cy = cell / n, cx = cell % n;
        Prior.cls[cell] = (u8)((cy == 0       ? 0
                                : cy == n - 1 ? 2
                                              : 1) *
                                   3 +
                               (cx == 0       ? 0
                                : cx == n - 1 ? 2
                                              : 1));
        for (int k = 0; k < 9; k++) {
            const int ty = cy - (k / 3 - 1), tx = cx - (k % 3 - 1);
            if (ty >= 0 && ty < n && tx >= 0 && tx < n) {
                const int to        = ty * n + tx;
                PriorWindow *w      = &Prior.window[cell];
                PriorWindow *g      = &Prior.gather[to];
                w->square[w->count] = (u8)to;
                w->row[w->count++]  = (u8)k;
                g->square[g->count] = (u8)cell;
                g->row[g->count++]  = (u8)k;
            }
        }
    }
}

static void prior_turns(int n, int moves) {
    static const int step[4][2] = {{0, 1}, {1, 0}, {0, -1}, {-1, 0}}; /* north, east, south, west */
    for (int g = 0; g < 8; g++) {
        int way[4] = {0};
        for (int i = 0; i < n * n; i++) {
            int x = i % n, y = i / n;
            if (g & 4) {
                const int held = x;
                x              = y;
                y              = held;
            }
            x              = g & 1 ? n - 1 - x : x;
            y              = g & 2 ? n - 1 - y : y;
            Prior.to[g][i] = (u8)(y * n + x);
        }
        for (int d = 0; d < 4; d++) {
            int dx = step[d][0], dy = step[d][1];
            if (g & 4) {
                const int held = dx;
                dx             = dy;
                dy             = held;
            }
            dx = g & 1 ? -dx : dx;
            dy = g & 2 ? -dy : dy;
            for (int e = 0; e < 4; e++) {
                if (step[e][0] == dx && step[e][1] == dy) {
                    way[d] = e;
                }
            }
        }
        u16 *under   = Prior.under + (size_t)g * (moves + 1);
        under[moves] = (u16)moves;
        for (int i = 0; i < n * n; i++) {
            Prior.turn_by[i][g] = Prior.turn[Prior.to[g][i]];
        }
        for (int m = 0; m < 65536; m++) {
            if (Prior.id[m] == 0xFFFF) {
                continue;
            }
            const int to = Prior.to[g][prior_index(n, move_square((Move)m))];
            const Move turned =
                move_is_place((Move)m)
                    ? move_place(prior_square(n, to), move_stone((Move)m))
                    : move_spread(prior_square(n, to), (Direction)way[move_direction((Move)m)],
                                  move_pattern((Move)m));
            under[Prior.id[m]] = Prior.id[turned];
        }
    }
}

static void prior_narrow(i8 *to, const i16 *from, size_t count) {
    for (size_t i = 0; i < count; i++) {
        assert(from[i] >= -127 && from[i] <= 127);
        to[i] = (i8)from[i];
    }
}

static void prior_shifts(u8 *to, const i16 *from, size_t count) {
    for (size_t i = 0; i < count; i++) {
        to[i] = (u8)from[i];
    }
}

void prior_init(void) {
    PriorStackBase[1] = 1;
    for (int h = 1; h <= 9; h++) {
        PriorStackBase[h + 1] = PriorStackBase[h] + 3 * (1 << (h < 8 ? h : 8));
    }
}

/* Room for `count` of `size` bytes from `at`, which moves on, each part on a line of its own. */
static void *prior_carve(char **at, size_t size, size_t count) {
    void *part = *at;
    *at += (size * count + 63) & ~(size_t)63;
    return part;
}

bool prior_select(int size) {
    if (Prior.size == size) {
        return true;
    }
    free(Prior.block);
    Prior.block           = NULL;
    Prior.size            = 0;
    const PriorWeights *w = size >= MIN_SIZE && size <= MAX_SIZE ? PriorBuiltin[size] : NULL;
    if (!w) {
        return true;
    }
    const int n = size, moves = w->moves, roles = PRIOR_ROLES(n) * PRIOR_TOPS;
    const int sources = PRIOR_SOURCES(n), in = PRIOR_IN(n);
    const size_t bytes = 64 + ((sizeof(PriorMove) * moves + 63) & ~(size_t)63) +
                         ((sizeof(u16) * 65536 + 63) & ~(size_t)63) +
                         ((sizeof(u16) * 8 * (moves + 1) + 63) & ~(size_t)63) +
                         ((size_t)PRIOR_D * in + 63) + ((size_t)PRIOR_C * PRIOR_D + 63) +
                         ((size_t)roles * PRIOR_C + 63) + ((size_t)sources * PRIOR_C + 63) +
                         (PRIOR_C + 63) + (roles + 63) + (sources + 63);
    Prior.block = malloc(bytes);
    if (!Prior.block) {
        return false;
    }
    char *at           = (char *)(((uintptr_t)Prior.block + 63) & ~(uintptr_t)63);
    Prior.move         = prior_carve(&at, sizeof(PriorMove), (size_t)moves);
    Prior.id           = prior_carve(&at, sizeof(u16), 65536);
    Prior.under        = prior_carve(&at, sizeof(u16), (size_t)8 * (moves + 1));
    Prior.layer        = prior_carve(&at, 1, (size_t)PRIOR_D * in);
    Prior.back         = prior_carve(&at, 1, (size_t)PRIOR_C * PRIOR_D);
    Prior.role         = prior_carve(&at, 1, (size_t)roles * PRIOR_C);
    Prior.source       = prior_carve(&at, 1, (size_t)sources * PRIOR_C);
    Prior.back_shift   = prior_carve(&at, 1, PRIOR_C);
    Prior.role_shift   = prior_carve(&at, 1, (size_t)roles);
    Prior.source_shift = prior_carve(&at, 1, (size_t)sources);
    assert(at <= (char *)Prior.block + bytes);

    for (int i = 0; i < n * n + 2; i++) {
        Prior.turn[i] = (i64)((u64)(u32)w->turn[2 * i] | (u64)(u32)w->turn[2 * i + 1] << 32);
    }
    memset(Prior.move, 0, sizeof(PriorMove) * moves);
    if (prior_number_moves(n) != moves) {
        free(Prior.block);
        Prior.block = NULL;
        return true;
    }
    prior_windows(n);
    prior_turns(n, moves);
    /* The layer's columns square by square, each square's eight units together, as the reading
     * stores them; fitted unit by unit. What pads the inputs stays at the end. */
    for (int j = 0; j < PRIOR_D; j++) {
        for (int i = 0; i < in; i++) {
            const int from = i < PRIOR_FLAT * n * n ? i % PRIOR_FLAT * n * n + i / PRIOR_FLAT : i;
            prior_narrow(Prior.layer + (size_t)j * in + i, w->layer + (size_t)j * in + from, 1);
        }
    }
    prior_narrow(Prior.back, w->back, (size_t)PRIOR_C * PRIOR_D);
    prior_narrow(Prior.role, w->role, (size_t)roles * PRIOR_C);
    prior_narrow(Prior.source, w->source, (size_t)sources * PRIOR_C);
    prior_shifts(Prior.back_shift, w->back_shift, PRIOR_C);
    prior_shifts(Prior.role_shift, w->role_shift, (size_t)roles);
    prior_shifts(Prior.source_shift, w->source_shift, (size_t)sources);
    for (int m = 0; m < moves; m++) {
        prior_narrow(Prior.move[m].row, w->move + (size_t)m * PRIOR_D, PRIOR_D);
        Prior.move[m].bias  = w->move_bias[m];
        Prior.move[m].shift = (u8)w->move_shift[m];
    }
    Prior.w    = w;
    Prior.size = size;
    return true;
}

bool prior_ready(int size) { return Prior.size == size && size != 0; }

/* A dot product of 7-bit activations with weights at 2^shift to 1, in 256ths of a nat. */
static inline i32 prior_nats(i32 dot, int shift) { return shift ? dot >> (shift - 1) : dot * 2; }

static inline u8 prior_seven(int v) { return (u8)(v >> 1 > 127 ? 127 : v >> 1); }

/* The dot products are the prior's cost, and a sum across a register costs more than its
 * products did: eight rows are taken at once, and their eight sums reduced together. In GCC's own
 * vectors with the one instruction x86 has for each product; a plain loop elsewhere, the same
 * integers. TODO(engine): time the plain loops on an ARM board, and give NEON its own if they are
 * what a list costs there. */
#if defined(__AVX2__)
typedef i16 PriorShorts __attribute__((vector_size(32), aligned(2), may_alias));
typedef u16 PriorWraps __attribute__((vector_size(32), aligned(2), may_alias));
typedef u8 PriorBytes __attribute__((vector_size(32), aligned(1), may_alias));
typedef short PriorHi __attribute__((vector_size(32)));
typedef char PriorQi __attribute__((vector_size(32)));
typedef int PriorSi __attribute__((vector_size(32)));
typedef int PriorSi4 __attribute__((vector_size(16)));

static inline void prior_sums8(const PriorSi acc[8], i32 out[8]) {
    /* Each pair of adds halves what is left of four sums at once, in both halves of a register. */
    const PriorSi a = __builtin_ia32_phaddd256(__builtin_ia32_phaddd256(acc[0], acc[1]),
                                               __builtin_ia32_phaddd256(acc[2], acc[3]));
    const PriorSi b = __builtin_ia32_phaddd256(__builtin_ia32_phaddd256(acc[4], acc[5]),
                                               __builtin_ia32_phaddd256(acc[6], acc[7]));
    PriorSi4 low, high;
    memcpy(&low, &a, sizeof(low));
    memcpy(&high, (const char *)&a + sizeof(low), sizeof(high));
    low += high;
    memcpy(out, &low, sizeof(low));
    memcpy(&low, &b, sizeof(low));
    memcpy(&high, (const char *)&b + sizeof(low), sizeof(high));
    low += high;
    memcpy(out + 4, &low, sizeof(low));
}
#endif

#if defined(__AVX2__)
typedef int PriorSiU __attribute__((vector_size(32), aligned(4), may_alias));
typedef short PriorHi8 __attribute__((vector_size(16)));
typedef short PriorHi8U __attribute__((vector_size(16), aligned(2), may_alias));
typedef u8 PriorBytes8 __attribute__((vector_size(8)));

/* Eight sums of eight registers, in one register. */
static inline PriorSi prior_sum8v(const PriorSi acc[8]) {
    const PriorSi a = __builtin_ia32_phaddd256(__builtin_ia32_phaddd256(acc[0], acc[1]),
                                               __builtin_ia32_phaddd256(acc[2], acc[3]));
    const PriorSi b = __builtin_ia32_phaddd256(__builtin_ia32_phaddd256(acc[4], acc[5]),
                                               __builtin_ia32_phaddd256(acc[6], acc[7]));
    PriorSi4 low, high, low2, high2;
    memcpy(&low, &a, sizeof(low));
    memcpy(&high, (const char *)&a + sizeof(low), sizeof(high));
    memcpy(&low2, &b, sizeof(low2));
    memcpy(&high2, (const char *)&b + sizeof(low2), sizeof(high2));
    low += high;
    low2 += high2;
    PriorSi out;
    memcpy(&out, &low, sizeof(low));
    memcpy((char *)&out + sizeof(low), &low2, sizeof(low2));
    return out;
}

/* Eight values of at least 0, held under 128, as bytes. */
static inline void prior_store8(PriorSi v, u8 *out) {
    const PriorSi most       = {127, 127, 127, 127, 127, 127, 127, 127};
    const PriorSi top        = (PriorSi)(v > most);
    v                        = (v & ~top) | (most & top);
    const PriorBytes8 narrow = __builtin_convertvector(v, PriorBytes8);
    memcpy(out, &narrow, sizeof(narrow));
}
#endif

/* A square's vector squeezed to its eight units, in 7 bits, stored together. */
static inline void prior_squeeze(const i16 *const rows[8], const i16 *x, const i32 *bias, u8 *out) {
#if defined(__AVX2__)
    PriorSi acc[8];
    memset(acc, 0, sizeof(acc));
    for (int i = 0; i < PRIOR_C; i += 16) {
        const PriorHi v = (PriorHi) * (const PriorShorts *)(x + i);
        for (int k = 0; k < 8; k++) {
            acc[k] += __builtin_ia32_pmaddwd256(v, (PriorHi) * (const PriorShorts *)(rows[k] + i));
        }
    }
    const PriorSi none = {0};
    PriorSi v          = (prior_sum8v(acc) + *(const PriorSiU *)bias) >> 8;
    v                  = (v & (PriorSi)(v > none)) >> 1;
    prior_store8(v, out);
#else
    for (int k = 0; k < 8; k++) {
        i32 sum = 0;
        for (int i = 0; i < PRIOR_C; i++) {
            sum += (i32)rows[k][i] * x[i];
        }
        const i32 v = (bias[k] + sum) >> 8;
        out[k]      = prior_seven(v < 0 ? 0 : v > 32767 ? 32767 : v);
    }
#endif
}

/* One 8-bit row against 7-bit activations: `n` is a multiple of 32. Two products never pass 16
 * bits, 2 * 127 * 127, so adding them by pairs first loses nothing. */
static inline i32 prior_dot(const u8 *x, const i8 *w, int n) {
#if defined(__AVX2__)
    const PriorHi ones = {1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1};
    PriorSi acc        = {0};
    for (int i = 0; i < n; i += 32) {
        const PriorHi pairs = __builtin_ia32_pmaddubsw256((PriorQi) * (const PriorBytes *)(x + i),
                                                          (PriorQi) * (const PriorBytes *)(w + i));
        acc += __builtin_ia32_pmaddwd256(pairs, ones);
    }
    PriorSi4 low, high;
    memcpy(&low, &acc, sizeof(low));
    memcpy(&high, (const char *)&acc + sizeof(low), sizeof(high));
    low += high;
    return low[0] + low[1] + low[2] + low[3];
#else
    i32 sum = 0;
    for (int i = 0; i < n; i++) {
        sum += (i32)x[i] * w[i];
    }
    return sum;
#endif
}

/* Eight such rows at once. */
static inline void prior_dots(const i8 *const rows[8], const u8 *x, int n, i32 out[8]) {
#if defined(__AVX2__)
    const PriorHi ones = {1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1};
    PriorSi acc[8];
    memset(acc, 0, sizeof(acc));
    for (int i = 0; i < n; i += 32) {
        const PriorQi v = (PriorQi) * (const PriorBytes *)(x + i);
        for (int k = 0; k < 8; k++) {
            const PriorHi pairs =
                __builtin_ia32_pmaddubsw256(v, (PriorQi) * (const PriorBytes *)(rows[k] + i));
            acc[k] += __builtin_ia32_pmaddwd256(pairs, ones);
        }
    }
    prior_sums8(acc, out);
#else
    for (int k = 0; k < 8; k++) {
        out[k] = prior_dot(x, rows[k], n);
    }
#endif
}

/* Eight of the whole board's units: the layer's rows against the squeezed squares, divided down
 * to 256 to 1, the rows of the last two moves added, clipped, in 7 bits. */
static inline void prior_units8(const i8 *const rows[8], const u8 *x, int n, const i32 *bias,
                                const i16 *before, const i16 *before2, u8 *out) {
#if defined(__AVX2__)
    const PriorHi ones = {1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1};
    PriorSi acc[8];
    memset(acc, 0, sizeof(acc));
    for (int i = 0; i < n; i += 32) {
        const PriorQi v = (PriorQi) * (const PriorBytes *)(x + i);
        for (int k = 0; k < 8; k++) {
            const PriorHi pairs =
                __builtin_ia32_pmaddubsw256(v, (PriorQi) * (const PriorBytes *)(rows[k] + i));
            acc[k] += __builtin_ia32_pmaddwd256(pairs, ones);
        }
    }
    const PriorSi none = {0}, one = none + PRIOR_ONE, low = none + 31;
    PriorSi v = prior_sum8v(acc) + *(const PriorSiU *)bias;
    /* Division by 32 as C divides, toward nothing. */
    v = (v + ((v >> 31) & low)) >> 5;
    v += __builtin_convertvector((PriorHi8) * (const PriorHi8U *)before, PriorSi) +
         __builtin_convertvector((PriorHi8) * (const PriorHi8U *)before2, PriorSi);
    v                  = v & (PriorSi)(v > none);
    const PriorSi over = (PriorSi)(v > one);
    v                  = ((v & ~over) | (one & over)) >> 1;
    prior_store8(v, out);
#else
    for (int k = 0; k < 8; k++) {
        const i32 v = (bias[k] + prior_dot(x, rows[k], n)) / 32 + before[k] + before2[k];
        out[k]      = prior_seven((i16)(v < 0 ? 0 : v > PRIOR_ONE ? PRIOR_ONE : v));
    }
#endif
}

/* Eight units of the row sent back: the board's vector against their rows, each at its own power
 * of two, in 256ths. */
static inline void prior_back8(const i8 *const rows[8], const u8 *x, const u8 *shift, i16 *out) {
#if defined(__AVX2__)
    const PriorHi ones = {1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1};
    PriorSi acc[8];
    memset(acc, 0, sizeof(acc));
    for (int i = 0; i < PRIOR_D; i += 32) {
        const PriorQi v = (PriorQi) * (const PriorBytes *)(x + i);
        for (int k = 0; k < 8; k++) {
            const PriorHi pairs =
                __builtin_ia32_pmaddubsw256(v, (PriorQi) * (const PriorBytes *)(rows[k] + i));
            acc[k] += __builtin_ia32_pmaddwd256(pairs, ones);
        }
    }
    const PriorSi dot = prior_sum8v(acc), none = {0};
    PriorSi s;
    for (int k = 0; k < 8; k++) {
        s[k] = shift[k];
    }
    const PriorSi zero = (PriorSi)(s == none);
    /* prior_nats(): a shift of nothing doubles. */
    const PriorSi v = ((dot >> ((s - 1) & ~zero)) & ~zero) | ((dot + dot) & zero);
    typedef short Shorts8 __attribute__((vector_size(16)));
    const Shorts8 narrow = __builtin_convertvector(v, Shorts8);
    memcpy(out, &narrow, sizeof(narrow));
#else
    for (int k = 0; k < 8; k++) {
        out[k] = (i16)prior_nats(prior_dot(x, rows[k], PRIOR_D), shift[k]);
    }
#endif
}

static inline void prior_add(i16 *restrict to, const i16 *restrict row) {
    for (int c = 0; c < PRIOR_C; c++) {
        to[c] = (i16)(to[c] + row[c]);
    }
}

#if defined(__AVX2__)
/* A saturating add, in one instruction where the compiler has a name for it. */
static inline PriorShorts prior_add_held(PriorShorts a, PriorShorts b) {
#if __has_builtin(__builtin_elementwise_add_sat)
    return __builtin_elementwise_add_sat(a, b);
#elif defined(__GNUC__) && !defined(__clang__)
    return (PriorShorts)__builtin_ia32_paddsw256((PriorHi)a, (PriorHi)b);
#else
    const PriorShorts none = {0}, sum = (PriorShorts)((PriorWraps)a + (PriorWraps)b);
    const PriorShorts passed = (PriorShorts)(((a ^ sum) & (b ^ sum)) < none);
    return (sum & ~passed) | (((a >> 15) ^ 32767) & passed);
#endif
}
#endif

/* `count` rows added to what `raw` holds, in registers, and stored once: as it is, and clipped.
 * The sums wrap at 16 bits on every path. */
static inline void prior_gather(i16 *raw, i16 *clipped, const i16 *const *rows, int count) {
#if defined(__AVX2__)
    PriorWraps sum[PRIOR_C / 16];
    memcpy(sum, raw, sizeof(sum));
    for (int j = 0; j < count; j++) {
        for (int v = 0; v < PRIOR_C / 16; v++) {
            sum[v] += *(const PriorWraps *)(rows[j] + 16 * v);
        }
    }
    memcpy(raw, sum, sizeof(sum));
    const PriorShorts none = {0}, one = none + PRIOR_ONE;
    for (int v = 0; v < PRIOR_C / 16; v++) {
        PriorShorts z                      = (PriorShorts)sum[v];
        z                                  = z & (PriorShorts)(z > none);
        const PriorShorts over             = (PriorShorts)(z > one);
        *(PriorShorts *)(clipped + 16 * v) = (z & ~over) | (one & over);
    }
#else
    for (int c = 0; c < PRIOR_C; c++) {
        int sum = raw[c];
        for (int j = 0; j < count; j++) {
            sum += rows[j][c];
        }
        const i16 v = (i16)sum;
        raw[c]      = v;
        clipped[c]  = v < 0 ? 0 : v > PRIOR_ONE ? PRIOR_ONE : v;
    }
#endif
}

/* A square's sums with the row sent back, clipped, in 7 bits. The two are added as the integers
 * they are: where 16 bits would not hold the sum it is far outside the clip either way, so the
 * vectors hold it at the end it passed. */
static inline void prior_back(const i16 *raw, const i16 *back, u8 *out) {
#if defined(__AVX2__)
    /* Clipped to 0..255 then halved is clipped to a nat and halved, then held under 128. The pack
     * clips, and works within each half of a register, so the quarters are put back in order. */
    typedef long long Quads __attribute__((vector_size(32)));
    const PriorWraps low7 = {0x7F7F, 0x7F7F, 0x7F7F, 0x7F7F, 0x7F7F, 0x7F7F, 0x7F7F, 0x7F7F,
                             0x7F7F, 0x7F7F, 0x7F7F, 0x7F7F, 0x7F7F, 0x7F7F, 0x7F7F, 0x7F7F};
    for (int c = 0; c < PRIOR_C; c += 32) {
        const PriorShorts a =
            prior_add_held(*(const PriorShorts *)(raw + c), *(const PriorShorts *)(back + c));
        const PriorShorts b = prior_add_held(*(const PriorShorts *)(raw + c + 16),
                                             *(const PriorShorts *)(back + c + 16));
        const Quads bytes   = __builtin_ia32_permdi256(
            (Quads)__builtin_ia32_packuswb256((PriorHi)a, (PriorHi)b), 0xD8);
        const PriorWraps half = ((PriorWraps)bytes >> 1) & low7;
        memcpy(out + c, &half, sizeof(half));
    }
#else
    for (int c = 0; c < PRIOR_C; c++) {
        const int v = raw[c] + back[c];
        out[c]      = prior_seven(v < 0 ? 0 : v > PRIOR_ONE ? PRIOR_ONE : v);
    }
#endif
}

/* A stack as the mover sees it: nothing, or its height up to nine, its top, and the eight stones
 * from the top down by side. */
static inline int prior_stack(const Board *b, int sq, int us) {
    const int height = board_short_height(b, sq);
    if (height == 0) {
        return 0;
    }
    const u64 word = b->stones[sq];
    const int seen = height < 8 ? height : 8;
    const int bits = (int)((us ? ~word : word) & ((1u << seen) - 1));
    return PriorStackBase[height < 9 ? height : 9] + ((int)board_top(b, sq) << seen) + bits;
}

static inline int prior_number(Move m) { return m == MOVE_NONE ? Prior.w->moves : Prior.id[m]; }

/* A move's number under a turn. */
static inline int prior_under(int turn, int id) {
    return Prior.under[(size_t)turn * (Prior.w->moves + 1) + id];
}

/* A position as read under one turn: what the moves are scored from. */
typedef struct PriorRead {
    _Alignas(32) i16 sums[PRIOR_MAX_SQ][PRIOR_C];    /* each square's vector before it is clipped */
    _Alignas(32) i16 squares[PRIOR_MAX_SQ][PRIOR_C]; /* clipped: what the whole board's reads */
    _Alignas(32) u8 squares7[PRIOR_MAX_SQ][PRIOR_C]; /* with the board's sent back, in 7 bits */
    _Alignas(32) u8 board7[PRIOR_D];                 /* the whole board's vector, in 7 bits */
    u8 top[PRIOR_MAX_SQ];                            /* what tops each square, the mover's first */
    int turn;
} PriorRead;

/* The turns to read the position under: every one that gives the least sum, which is one
 * unless the position is its own mirror image. Returns how many. */
static inline __attribute__((always_inline)) int
prior_tied_turns(const int n, const int *stack, Move prev, Move prev2, int tied[8]) {
    const int sq_count = n * n;
    const int was = prior_number(prev), was2 = prior_number(prev2);
    assert(was <= Prior.w->moves && was2 <= Prior.w->moves);
    i64 key[8];
    for (int g = 0; g < 8; g++) {
        key[g] = prior_under(g, was) * Prior.turn[sq_count] +
                 prior_under(g, was2) * Prior.turn[sq_count + 1];
    }
    for (int i = 0; i < sq_count; i++) {
        for (int g = 0; stack[i] && g < 8; g++) {
            key[g] += stack[i] * Prior.turn_by[i][g];
        }
    }
    i64 least = key[0];
    for (int g = 1; g < 8; g++) {
        least = key[g] < least ? key[g] : least;
    }
    int ties = 0;
    for (int g = 0; g < 8; g++) {
        if (key[g] == least) {
            tied[ties++] = g;
        }
    }
    return ties;
}

static inline __attribute__((always_inline)) void prior_read(const int n, const Board *b,
                                                             const int *stack, const u8 *top,
                                                             Move prev, Move prev2, int turn,
                                                             PriorRead *r) {
    const int sq_count = n * n, in = PRIOR_IN(n);
    const PriorWeights *w = Prior.w;
    const int us          = board_stm(b);
    const i16 *before     = w->before + (size_t)prior_under(turn, prior_number(prev)) * PRIOR_D;
    const i16 *before2 =
        w->before + (size_t)(w->moves + 1 + prior_under(turn, prior_number(prev2))) * PRIOR_D;
    const int lead = board_flat_lead(b, us), komi = board_komi(b, us);
    const int flats = w->flats, caps = w->caps;
    const int facts[6] = {
        b->flats[us] < flats ? b->flats[us] : flats,
        flats + 1 + (b->flats[!us] < flats ? b->flats[!us] : flats),
        2 * (flats + 1) + (b->capstones[us] < caps ? b->capstones[us] : caps),
        2 * (flats + 1) + caps + 1 + (b->capstones[!us] < caps ? b->capstones[!us] : caps),
        2 * (flats + 1) + 2 * (caps + 1) +
            (lead < -20  ? -20
             : lead > 20 ? 20
                         : lead) +
            20,
        2 * (flats + 1) + 2 * (caps + 1) + 41 +
            (komi < -4  ? -4
             : komi > 4 ? 4
                        : komi) +
            4,
    };
    const u64 marks[PRIOR_MARKS] = {board_road_placements(b, us), board_road_placements(b, !us),
                                    move_squares(prev), move_squares(prev2)};
    r->turn                      = turn;

    /* A class's row with the whole facts': the same for every square of the class. */
    _Alignas(32) i16 base[9][PRIOR_C];
    _Alignas(32) i16 whole[PRIOR_C] = {0};
    for (int i = 0; i < 6; i++) {
        prior_add(whole, w->fact + (size_t)facts[i] * PRIOR_C);
    }
    for (int cls = 0; cls < 9; cls++) {
        memcpy(base[cls], w->base + (size_t)cls * PRIOR_C, sizeof(base[cls]));
        prior_add(base[cls], whole);
    }

    /* Each square's sums: the marks' rows, few and scattered first into nothing, then its class's
     * row and the row of whatever stands on each cell of its window, gathered in registers. */
    memset(r->sums, 0, sizeof(i16) * PRIOR_C * (size_t)sq_count);
    for (int p = 0; p < PRIOR_MARKS; p++) {
        for (u64 bits = marks[p]; bits; bits &= bits - 1) {
            const PriorWindow *win =
                &Prior.window[Prior.to[turn][prior_index(n, __builtin_ctzll(bits))]];
            for (int i = 0; i < win->count; i++) {
                prior_add(r->sums[win->square[i]],
                          w->mark + ((size_t)p * 9 + win->row[i]) * PRIOR_C);
            }
        }
    }
    int turned[PRIOR_MAX_SQ];
    for (int i = 0; i < sq_count; i++) {
        turned[Prior.to[turn][i]] = stack[i];
        r->top[Prior.to[turn][i]] = top[i];
    }
    for (int t = 0; t < sq_count; t++) {
        const PriorWindow *g = &Prior.gather[t];
        const i16 *rows[10];
        rows[0] = base[Prior.cls[t]];
        for (int j = 0; j < g->count; j++) {
            rows[1 + j] = w->stack + ((size_t)turned[g->square[j]] * 9 + g->row[j]) * PRIOR_C;
        }
        prior_gather(r->sums[t], r->squares[t], rows, 1 + g->count);
    }

    /* The whole board: every square squeezed to a few units, and all of those into one layer,
     * with the rows of the last two moves. */
    _Alignas(32) u8 flat[PRIOR_MAX_IN];
    memset(flat + PRIOR_FLAT * sq_count, 0, (size_t)(in - PRIOR_FLAT * sq_count));
    const i16 *squeeze[8];
    for (int f = 0; f < PRIOR_FLAT; f++) {
        squeeze[f] = w->squeeze + (size_t)f * PRIOR_C;
    }
    for (int sq = 0; sq < sq_count; sq++) {
        prior_squeeze(squeeze, r->squares[sq], w->squeeze_bias, flat + PRIOR_FLAT * sq);
    }
    for (int from = 0; from < PRIOR_D; from += 8) {
        const i8 *rows[8];
        for (int k = 0; k < 8; k++) {
            rows[k] = Prior.layer + (size_t)(from + k) * in;
        }
        /* The dot products are at 64 by 128 to 1, the vector at 256. */
        prior_units8(rows, flat, in, w->layer_bias + from, before + from, before2 + from,
                     r->board7 + from);
    }

    /* The whole board's vector back into every square: one row for all of them, then the clip
     * again, which is what the moves read. The squeeze above read the first clip. */
    _Alignas(32) i16 back[PRIOR_C];
    for (int from = 0; from < PRIOR_C; from += 8) {
        const i8 *rows[8];
        for (int k = 0; k < 8; k++) {
            rows[k] = Prior.back + (size_t)(from + k) * PRIOR_D;
        }
        prior_back8(rows, r->board7, Prior.back_shift + from, back + from);
    }
    for (int sq = 0; sq < sq_count; sq++) {
        prior_back(r->sums[sq], back, r->squares7[sq]);
    }
}

/* Every move's prior from one reading, set or added to what `out` holds: its own row against the
 * whole board's vector, eight moves at a time, then each thing it does to a square against that
 * square's vector, and each landing of a spread against its source's. */
static inline __attribute__((always_inline)) void
prior_score(const int n, const PriorRead *r, const Move *moves, int count, i32 *out, bool add) {
    const int roles = PRIOR_ROLES(n);
    for (int from = 0; from < count; from += 8) {
        const PriorMove *mv[8];
        const i8 *rows[8];
        i32 dots[8];
        const int some = count - from < 8 ? count - from : 8;
        for (int k = 0; k < 8; k++) {
            assert(k >= some || Prior.id[moves[from + k]] < Prior.w->moves);
            mv[k] = k < some ? &Prior.move[prior_under(r->turn, Prior.id[moves[from + k]])] : NULL;
            rows[k] = k < some ? mv[k]->row : PriorNothing;
        }
        prior_dots(rows, r->board7, PRIOR_D, dots);
        for (int j = 0; j < some; j++) {
            const PriorMove *m = mv[j];
            i32 sum            = m->bias + prior_nats(dots[j], m->shift);
            for (int k = 0; k < m->parts; k++) {
                const int which = r->top[m->sq[k]] * roles + m->role[k];
                sum += prior_nats(
                    prior_dot(r->squares7[m->sq[k]], Prior.role + (size_t)which * PRIOR_C, PRIOR_C),
                    Prior.role_shift[which]);
            }
            for (int k = 0; k + 1 < m->parts; k++) {
                sum += prior_nats(prior_dot(r->squares7[m->sq[0]],
                                            Prior.source + (size_t)m->source[k] * PRIOR_C, PRIOR_C),
                                  Prior.source_shift[m->source[k]]);
            }
            out[from + j] = add ? out[from + j] + sum : sum;
        }
    }
}

static inline __attribute__((always_inline)) void prior_logits_of(const int n, const Board *b,
                                                                  Move prev, Move prev2,
                                                                  const Move *moves, int count,
                                                                  i32 *out) {
    const int us = board_stm(b);
    int stack[PRIOR_MAX_SQ], tied[8];
    u8 top[PRIOR_MAX_SQ];
    for (int i = 0; i < n * n; i++) {
        const int sq = prior_square(n, i);
        stack[i]     = prior_stack(b, sq, us);
        /* None, the mover's flat, wall, capstone, then the other side's. */
        top[i] = stack[i] == 0
                     ? 0
                     : (u8)(1 + (int)board_top(b, sq) + 3 * (int)((b->stones[sq] & 1) ^ (u64)us));
    }
    const int ties = prior_tied_turns(n, stack, prev, prev2, tied);
    PriorRead reading;
    for (int t = 0; t < ties; t++) {
        prior_read(n, b, stack, top, prev, prev2, tied[t], &reading);
        prior_score(n, &reading, moves, count, out, t > 0);
    }
    for (int i = 0; ties > 1 && i < count; i++) {
        out[i] /= ties;
    }
}

void prior_logits(const Board *b, Move prev, Move prev2, const Move *moves, int count, i32 *out) {
    assert(prior_ready(b->size));
    switch (b->size) {
    case 3: prior_logits_of(3, b, prev, prev2, moves, count, out); break;
    case 4: prior_logits_of(4, b, prev, prev2, moves, count, out); break;
    case 5: prior_logits_of(5, b, prev, prev2, moves, count, out); break;
    case 6: prior_logits_of(6, b, prev, prev2, moves, count, out); break;
    case 7: prior_logits_of(7, b, prev, prev2, moves, count, out); break;
    default: prior_logits_of(8, b, prev, prev2, moves, count, out); break;
    }
}
