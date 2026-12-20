/* search.c - iterative deepening principal variation search. */
#include "search.h"

#include <math.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#include "bitboard.h"
#include "eval.h"
#include "movegen.h"
#include "notation.h"
#include "prior.h"
#include "thread.h"
#include "tt.h"
#include "tune.h"

/* Enough for every ply to hold a worst-case move list, which never happens: this is
 * address space, and only the part a search reaches is ever touched. */
#define ARENA_MOVES (MAX_PLY * MAX_MOVES)

#define CHECK_EVERY 2048

/* The clock runs while a move travels back through a pipe, a runner or a network. Not tunable:
 * a tune on local pipes would push it toward flagging. */
#define MOVE_OVERHEAD_MS 20

/* A move as what came before: a placement by square and stone, a spread by where it ended and
 * which way it went. A table keyed by the low byte instead puts a flat on a square with every
 * spread east from it, which is what E41's and the replies' tables were, and E40 fixed in the
 * main history. */
#define CONT_ROWS 448
/* A move as what follows: a placement by square and stone, a spread by square, way and carry. */
#define CONT_COLS 2240

static inline int cont_row(Move m) {
    if (move_is_place(m)) {
        return move_square(m) * 3 + (int)move_stone(m);
    }
    const int dir = (int)move_direction(m);
    const int end = move_square(m) + DirectionStep[dir] * __builtin_popcount(move_pattern(m));
    return 192 + end * 4 + dir;
}

static inline int cont_col(Move m) {
    if (move_is_place(m)) {
        return move_square(m) * 3 + (int)move_stone(m);
    }
    return 192 + (move_square(m) * 4 + (int)move_direction(m)) * 8 + move_carry(m) - 1;
}

typedef struct Worker {
    Board board;
    u64 nodes;
    int seldepth;

    i64 start_ms;
    i64 soft_ms; /* do not begin another iteration past this */
    i64 hard_ms; /* abandon the search past this, 0 for no limit */
    u64 node_limit;

    Move root_best;
    int root_score;

    Move pv[MAX_PLY][MAX_PLY];
    int pv_length[MAX_PLY];

    Move killers[MAX_PLY][2];
    /* By side, then the whole move. Square plus kind put every spread from a square in one
     * direction in one slot, and a spread east in a flat placement's, whatever it carried. */
    i32 history[2][65536];
    /* History in the context of a move before: [plies back - 1][side][that move][this move], by
     * the keys of cont_row() and cont_col(). In 4.0 MB each, a node reads one row of each. */
    i16 cont[2][2][CONT_ROWS][CONT_COLS];
    Move played[MAX_PLY + 1];
    /* What the searches so far found the evaluation short by, for the side to move, in 4096ths:
     * at any node of that side, then beyond that after the move that led to the node, and after
     * that side's own move before it. A move leaves the same thing on the board wherever in the
     * tree it is played, and the evaluation misses it each time: within one search the errors of
     * two nodes reached by the same move correlate at 0.34, E82. */
    i32 corr_side[2];
    i32 corr_last[2][65536];
    i32 corr_own[2][65536];
    /* The static evaluation of each node on the path. */
    int evals[MAX_PLY + 1];
    /* The move a node at this ply leaves out, while it asks whether its table move is the only
     * good one. MOVE_NONE otherwise. */
    Move excluded[MAX_PLY + 1];
    int root_depth;

    /* Positions on the way here, for repetition. */
    u64 keys[MAX_GAME_PLIES + MAX_PLY];
    int key_count;

    Move *arena;
    i32 *arena_scores;

    /* The network's accumulator for each node on the path, filled only when that node is
     * evaluated, and cleared by the make that reaches it. A table hit skips the evaluation, so
     * a frame comes from the nearest ancestor that has one, through the squares the moves since
     * then changed. The root's is built before the search starts. */
    NNFrame frames[MAX_PLY + 1];
} Worker;

static Worker Search;
static atomic_bool StopFlag;
static ThreadHandle SearchThread;
static bool SearchThreadRunning;
static int LmrTable[64][64];

/* The evaluation of every position scored lately. Reverse futility and the leaves return without
 * writing to the table, so each new iteration, and each transposition, came back to a quarter of
 * them and asked the network again, which is the dearest thing a node does: E74. An entry is the
 * key with the score in its low 16 bits, the slot is the key's low bits, and between them all 64
 * are compared, so a hit is the same score the network would give and the search cannot tell.
 * Scores are of this network and komi, and in a tune build of its price for a road threat, as the
 * table's are, so search_clear() empties it. */
#define EVAL_CACHE_BITS 20
#define EVAL_CACHE_SIZE ((size_t)1 << EVAL_CACHE_BITS)
static u64 *EvalCache;

/* The position hash is a sum, and its low bits pick the slot. */
static inline u64 eval_cache_key(u64 hash) {
    hash ^= hash >> 31;
    hash *= 0x9E3779B97F4A7C15ULL;
    hash ^= hash >> 29;
    hash *= 0xBF58476D1CE4E5B9ULL;
    return hash ^ hash >> 32;
}

static inline void eval_cache_prefetch(u64 hash) {
    __builtin_prefetch(&EvalCache[eval_cache_key(hash) & (EVAL_CACHE_SIZE - 1)]);
}

/* The prior's logits of every list read lately. A search asks again for a fifth of the lists it
 * reads, where it comes back to a node deeper or on another window, and a list is a tenth of its
 * time: E195. An entry is the key of the position with the last two moves, which the prior reads
 * too, and where its logits start in a ring of them and how many there are. It holds only
 * movegen_all()'s whole list, the same moves in the same order for a position, and must never be
 * asked for any other. An entry counts while the ring still holds every one of its logits, and is
 * made only when each fits 16 bits, so a hit is the integers the prior would give and the search
 * cannot tell. Logits are of this size and komi, so search_clear() empties it. */
#define LOGIT_CACHE_BITS 17
#define LOGIT_CACHE_SIZE ((size_t)1 << LOGIT_CACHE_BITS)
#define LOGIT_RING       ((u64)1 << 23)
typedef struct LogitEntry {
    u64 key;
    u64 at; /* where in the ring its logits start, times 65536, plus how many */
} LogitEntry;
static LogitEntry *LogitCache;
static i16 *LogitRing;
static u64 LogitRingAt; /* where the next list goes, counted from the first: never wraps */

static i64 now_ms(void) { return clock_ms(); }

/* In hundredths, divided out in floating point so no reduction is lost to integer division. */
void search_retune(void) {
    for (int depth = 1; depth < 64; depth++) {
        for (int moves = 1; moves < 64; moves++) {
            LmrTable[depth][moves] =
                (int)(LmrBase / 100.0 +
                      log((double)depth) * log((double)moves) / (LmrDivisor / 100.0));
        }
    }
}

void search_init(void) {
    search_retune();
    Search.arena        = malloc(ARENA_MOVES * sizeof(Move));
    Search.arena_scores = malloc(ARENA_MOVES * sizeof(i32));
    EvalCache           = calloc(EVAL_CACHE_SIZE, sizeof(u64));
    LogitCache          = calloc(LOGIT_CACHE_SIZE, sizeof(LogitEntry));
    LogitRing           = malloc(LOGIT_RING * sizeof(i16));
    if (!Search.arena || !Search.arena_scores || !EvalCache || !LogitCache || !LogitRing ||
        !tt_resize(TT_DEFAULT_MB)) {
        fprintf(stderr, "out of memory\n");
        exit(1);
    }
}

void search_clear(void) {
    tt_clear();
    memset(EvalCache, 0, EVAL_CACHE_SIZE * sizeof(u64));
    memset(LogitCache, 0, LOGIT_CACHE_SIZE * sizeof(LogitEntry));
    LogitRingAt = 0;
    memset(Search.killers, 0, sizeof(Search.killers));
    memset(Search.history, 0, sizeof(Search.history));
    memset(Search.cont, 0, sizeof(Search.cont));
    memset(Search.corr_side, 0, sizeof(Search.corr_side));
    memset(Search.corr_last, 0, sizeof(Search.corr_last));
    memset(Search.corr_own, 0, sizeof(Search.corr_own));
}

static inline int score_to_tt(int score, int ply) {
    return score >= SCORE_WIN_BOUND ? score + ply : score <= -SCORE_WIN_BOUND ? score - ply : score;
}

static inline int score_from_tt(int score, int ply) {
    return score >= SCORE_WIN_BOUND ? score - ply : score <= -SCORE_WIN_BOUND ? score + ply : score;
}

/* The value for `us` of a game that ended at `ply`. */
static inline int outcome_score(Outcome outcome, int us, int ply) {
    if (outcome == DRAW) {
        return 0;
    }
    const int winner = outcome == WHITE_ROAD || outcome == WHITE_FLATS ? WHITE : BLACK;
    return winner == us ? SCORE_WIN - ply : -SCORE_WIN + ply;
}

/* Tak has no repetition rule, but match runners draw a threefold, and a line that
 * can be forced back to where it started is going nowhere under any rules. */
static inline bool is_repetition(const Worker *w) {
    const Board *b = &w->board;
    if (b->reversible < 4) {
        return false;
    }
    const int oldest = w->key_count - b->reversible;
    for (int i = w->key_count - 2; i >= 0 && i >= oldest; i -= 2) {
        if (w->keys[i] == b->hash) {
            return true;
        }
    }
    return false;
}

static inline bool out_of_time(Worker *w) {
    if (w->node_limit && w->nodes >= w->node_limit) {
        return true;
    }
    return w->hard_ms && now_ms() - w->start_ms >= w->hard_ms;
}

static inline bool should_stop(Worker *w) {
    if ((w->nodes & (CHECK_EVERY - 1)) == 0 && out_of_time(w)) {
        atomic_store_explicit(&StopFlag, true, memory_order_relaxed);
    }
    return atomic_load_explicit(&StopFlag, memory_order_relaxed);
}

static inline i32 *history_slot(Worker *w, int us, Move m) { return &w->history[us][m]; }

static inline void history_update(i32 *slot, int bonus) {
    *slot += bonus - *slot * abs(bonus) / HistoryLimit;
}

/* The row of continuation history `back` plies before the node at `ply`, or NULL with no move
 * there: the root, the ply after it, and after a null move. */
static inline i16 *cont_rows(Worker *w, int us, int ply, int back) {
    const Move before = ply >= back ? w->played[ply - back] : MOVE_NONE;
    return before == MOVE_NONE ? NULL : w->cont[back - 1][us][cont_row(before)];
}

static inline void cont_update(Worker *w, int us, int ply, Move m, int bonus) {
    const int col = cont_col(m);
    for (int back = 1; back <= 2; back++) {
        i16 *row = cont_rows(w, us, ply, back);
        if (row) {
            const int value = row[col];
            row[col]        = (i16)(value + bonus - value * abs(bonus) / ContLimit);
        }
    }
}

#define CORR_GRAIN 4096

/* What the moves that led to the node at `ply` add to its evaluation, for `us` to move there, and
 * in `fitted` that with the side's own slot, which is what the slots are fitted as. The search
 * never reads the side's slot: its margins were tuned with that already in them, and read at every
 * node it feeds on itself, one side's up and the other's down, to -190 in E82. A null move and the
 * moves before the root share the slot of no move. */
static inline int correction(const Worker *w, int us, int ply, int *fitted) {
    const Move last = ply >= 1 ? w->played[ply - 1] : MOVE_NONE;
    const Move own  = ply >= 2 ? w->played[ply - 2] : MOVE_NONE;
    const i64 sum   = (i64)CorrLast * w->corr_last[us][last] + (i64)CorrOwn * w->corr_own[us][own];
    const int keyed = (int)(sum / (100 * CORR_GRAIN));
    const int all   = w->corr_side[us] / CORR_GRAIN + keyed;
    *fitted         = all > CorrMax ? CorrMax : all < -CorrMax ? -CorrMax : all;
    return keyed > CorrMax ? CorrMax : keyed < -CorrMax ? -CorrMax : keyed;
}

static inline void correction_learn(i32 *slot, int step) {
    const int limit = CorrMax * CORR_GRAIN;
    const int next  = *slot + step;
    *slot           = next > limit ? limit : next < -limit ? -limit : next;
}

/* A bound only says the evaluation was wrong when it lies on the far side of it. */
static inline bool correction_tells(int score, Bound bound, int guess) {
    return bound == BOUND_EXACT || (bound == BOUND_LOWER && score > guess) ||
           (bound == BOUND_UPPER && score < guess);
}

/* The side's slot is fitted to the search's score on its own, so it holds what any node of that
 * side is short by; the two by move are fitted together to what it leaves, so each holds only
 * what its move adds, and deeper searches count for more. */
static inline void correction_update(Worker *w, int us, int ply, int depth, int raw_eval, int score,
                                     Bound bound) {
    const Move last = ply >= 1 ? w->played[ply - 1] : MOVE_NONE;
    const Move own  = ply >= 2 ? w->played[ply - 2] : MOVE_NONE;
    const int rate  = depth * CorrRate < CorrRateMax ? depth * CorrRate : CorrRateMax;
    int fitted;
    correction(w, us, ply, &fitted);
    const int side = raw_eval + w->corr_side[us] / CORR_GRAIN;
    if (correction_tells(score, bound, side)) {
        correction_learn(&w->corr_side[us], (score - side) * rate);
    }
    fitted += raw_eval;
    if (correction_tells(score, bound, fitted)) {
        const int step = (score - fitted) * rate;
        correction_learn(&w->corr_last[us][last], step);
        correction_learn(&w->corr_own[us][own], step);
    }
}

/* The frame of the node at `ply`, carried from the nearest ancestor that has one. Make and unmake
 * know nothing of the network: the moves on the path are in `played`, and that is all it takes. */
static void frame_update(Worker *w, int ply) {
    const Board *b = &w->board;
    NNFrame *frame = &w->frames[ply];
    if (frame->computed || !nn_ready(b->size)) {
        return;
    }
    u64 touched = 0;
    int base    = ply - 1;
    while (base >= 0) {
        touched |= movegen_squares(w->played[base]);
        if (w->frames[base].computed) {
            break;
        }
        base--;
    }
    if (base >= 0) {
        nn_derive(b, frame, &w->frames[base], touched);
    } else {
        nn_refresh(b, frame);
    }
}

/* The evaluation of the node at `ply`. */
static int node_eval(Worker *w, int ply, u64 threats) {
    const Board *b = &w->board;
    if (!nn_ready(b->size)) {
        return evaluate(b, threats);
    }
    /* A hit leaves this node without a frame, as a table hit does. One that goes on to search is
     * given its frame then. */
    const u64 key = eval_cache_key(board_key(b));
    u64 *slot     = &EvalCache[key & (EVAL_CACHE_SIZE - 1)];
    if ((*slot ^ key) >> 16 == 0) {
        return (i16)*slot;
    }
    NNFrame *frame = &w->frames[ply];
    frame_update(w, ply);
    const int score = evaluate_frame(b, threats, frame);
    *slot           = (key & ~0xFFFFULL) | (u16)score;
    return score;
}

/* With the last stones going in, the flat count can end the game before the road comes, and
 * the reasoning in movegen_may_answer() no longer holds. */
static inline bool last_stones(const Board *b, int us) {
    return (b->flats[us] + b->capstones[us] <= 1) || (b->flats[!us] + b->capstones[!us] <= 1) ||
           (board_empty(b) & (board_empty(b) - 1)) == 0;
}

/* The evaluation trusts a quiet position, and a position with a road hanging is not one.
 * So a leaf only stands pat if there is nothing forcing; otherwise it plays out the
 * replies that stop the road. */
static int quiesce(Worker *w, int alpha, int beta, int ply, int qply, Move *moves) {
    Board *b     = &w->board;
    const int us = board_stm(b);

    w->nodes++;
    if (ply > w->seldepth) {
        w->seldepth = ply;
    }
    if (should_stop(w)) {
        return 0;
    }
    if (b->ply < 2) {
        return node_eval(w, ply, 0);
    }

    /* A win on the spot needs no search, and most of Tak's tactics hang off this test. */
    u64 ends[4], their_ends[4];
    board_road_ends_both(b, us, ends, their_ends);
    if (board_road_gaps(ends) & board_empty(b)) {
        return SCORE_WIN - ply - 1;
    }

    /* Looking for a spread is the dearest thing a node does after the evaluation, and a stand pat
     * that already fails high can only be confirmed by what it finds. A node that goes on to
     * answer a road never reads its stand pat, so it is not evaluated at all. */
    const u64 threats  = board_road_gaps(their_ends) & board_empty(b);
    const bool answers = threats && !last_stones(b, us) && qply < QuiesceDepth && ply < MAX_PLY - 1;
    int stand_pat      = 0;
    if (!answers) {
        stand_pat = node_eval(w, ply, threats);
        if (!threats && stand_pat >= beta) {
            return stand_pat;
        }
    }
    if (movegen_road_spread(b, us, ends)) {
        return SCORE_WIN - ply - 1;
    }
    if (!answers) {
        return stand_pat;
    }

    frame_update(w, ply);
    const int count = movegen_all(b, moves);
    int best        = -SCORE_WIN + ply + 2; /* the road lands unless a reply stops it */
    RoadAnswer answer;
    movegen_road_answer(b, !us, threats, &answer);
    Undo undo;
    board_save(b, &undo);
    for (int i = 0; i < count; i++) {
        const Move m = moves[i];
        if (!movegen_may_answer(&answer, m)) {
            continue;
        }
        board_play(b, m, &undo);
        eval_cache_prefetch(board_key(b));
        w->played[ply]              = m;
        w->frames[ply + 1].computed = false;
        const Outcome outcome       = board_outcome_after(b, &undo);
        int score;
        if (outcome != ONGOING) {
            score = outcome_score(outcome, us, ply + 1);
        } else if (board_road_placements(b, board_stm(b))) {
            /* Still lost to a road. */
            score = -SCORE_WIN + ply + 2;
        } else {
            w->keys[w->key_count++] = undo.hash;
            score                   = -quiesce(w, -beta, -alpha, ply + 1, qply + 1, moves + count);
            w->key_count--;
        }
        board_unmake(b, m, &undo);
        if (atomic_load_explicit(&StopFlag, memory_order_relaxed)) {
            return 0;
        }
        if (score > best) {
            best = score;
            if (score > alpha) {
                alpha = score;
                if (score >= beta) {
                    break;
                }
            }
        }
    }
    return best;
}

static inline u64 logit_key(const Board *b, Move prev, Move prev2) {
    return eval_cache_key(board_key(b) ^ ((u64)prev << 16 | prev2) * 0x9E3779B97F4A7C15ULL);
}

/* The prior's logits for a node's whole list, from the cache if it holds them. */
static void cached_logits(const Board *b, Move prev, Move prev2, const Move *moves, int count,
                          i32 *out) {
    const u64 key   = logit_key(b, prev, prev2);
    LogitEntry *e   = &LogitCache[key & (LOGIT_CACHE_SIZE - 1)];
    const u64 start = e->at >> 16;
    if (e->key == key && (int)(e->at & 0xFFFF) == count && LogitRingAt - start <= LOGIT_RING) {
        const i16 *from = LogitRing + (start & (LOGIT_RING - 1));
        for (int i = 0; i < count; i++) {
            out[i] = from[i];
        }
        return;
    }
    prior_logits(b, prev, prev2, moves, count, out);
    /* A list starts the ring again rather than wrap. What it writes is the ring's from then on,
     * whether or not it gets an entry. */
    u64 at = LogitRingAt;
    if ((at & (LOGIT_RING - 1)) + (u64)count > LOGIT_RING) {
        at = (at | (LOGIT_RING - 1)) + 1;
    }
    i16 *to   = LogitRing + (at & (LOGIT_RING - 1));
    bool fits = true;
    for (int i = 0; i < count; i++) {
        fits  = fits && out[i] >= INT16_MIN && out[i] <= INT16_MAX;
        to[i] = (i16)out[i];
    }
    LogitRingAt = at + (u64)count;
    if (fits) {
        e->key = key;
        e->at  = at << 16 | (u64)count;
    }
}

/* Besides the history, a prior. From PriorDepth, on a board it has weights for, it is prior.c's
 * network, which reads the position once and every move from that, the last two moves among what
 * it reads: E185. A node nearer the leaves has too little below its moves to pay for reading the
 * position, E51 and E100. There, and on any other board, a placement that leaves a road to finish,
 * or takes a square where the other side would leave one, is far more likely to cut than the
 * rest, and a spread is worth the tops it wins: E50. */
static void score_moves(Worker *w, const Move *moves, i32 *scores, int count, Move tt_move, int ply,
                        int depth, u64 threats, const u64 ends[4], const u64 their_ends[4]) {
    const Board *b      = &w->board;
    const int us        = board_stm(b);
    const Move killer_a = w->killers[ply][0];
    const Move killer_b = w->killers[ply][1];

    /* The prior, or what the order by hand reads. */
    const bool prior = b->ply >= 2 && depth >= PriorDepth && prior_ready(b->size);
    u64 near_mine = 0, near_ours = 0, near_theirs = 0;
    if (prior) {
        cached_logits(b, ply >= 1 ? w->played[ply - 1] : MOVE_NONE,
                      ply >= 2 ? w->played[ply - 2] : MOVE_NONE, moves, count, scores);
    } else {
        const u64 empty = board_empty(b);
        near_mine       = neighbours(board_road_stones(b, us));
        near_ours       = b->ply >= 2 ? board_road_near(ends, empty) : 0;
        near_theirs     = b->ply >= 2 ? board_road_near(their_ends, empty) : 0;
    }

    const i16 *cont1 = cont_rows(w, us, ply, 1), *cont2 = cont_rows(w, us, ply, 2);
    for (int i = 0; i < count; i++) {
        const Move m = moves[i];
        i32 score    = w->history[us][m];
        if (cont1 || cont2) {
            const int col = cont_col(m);
            score += ContWeight * ((cont1 ? cont1[col] : 0) + (cont2 ? cont2[col] : 0)) / 16;
        }
        if (m == tt_move) {
            score += 1 << 28;
        } else if (m == killer_a) {
            score += 1 << 24;
        } else if (m == killer_b) {
            score += 1 << 23;
        }
        if (prior) {
            if (move_is_place(m) && ((threats >> move_square(m)) & 1)) {
                score += 1 << 26;
            }
            scores[i] = score + PriorWeight * scores[i];
            continue;
        }
        if (move_is_place(m)) {
            const int sq         = move_square(m);
            const StoneType type = move_stone(m);
            if ((threats >> sq) & 1) {
                score += 1 << 26;
            }
            if (type == FLAT) {
                score += ((near_mine >> sq) & 1) ? OrderFlatNear : OrderFlat;
            } else if (type == CAP) {
                score += OrderCap;
            }
            if (type != WALL && ((near_ours >> sq) & 1)) {
                score += OrderRoadOurs;
            }
            if ((near_theirs >> sq) & 1) {
                score += OrderRoadTheirs;
            }
        } else {
            score += OrderSwing * movegen_spread_swing(b, m, us);
        }
        scores[i] = score;
    }
}

#if defined(__AVX2__)
#define PICK_BYTES 32
#else
#define PICK_BYTES 16
#endif
#define PICK_LANES (PICK_BYTES / (int)sizeof(i32))
typedef i32 PickVec __attribute__((vector_size(PICK_BYTES), aligned(4), may_alias));

/* A bit for each lane that is set. */
static inline unsigned lanes_set(PickVec v) {
#if defined(__AVX2__)
    typedef float Floats __attribute__((vector_size(32)));
    return (unsigned)__builtin_ia32_movmskps256((Floats)v);
#elif defined(__SSE2__)
    typedef float Floats __attribute__((vector_size(16)));
    return (unsigned)__builtin_ia32_movmskps((Floats)v);
#else
    return (v[0] & 1u) | (v[1] & 2u) | (v[2] & 4u) | (v[3] & 8u);
#endif
}

/* Two passes in vectors, the highest score and then where it is, neither with an early exit: where
 * the best lies cannot be predicted. The second runs from the end back, so a tie goes to the
 * earlier move. It must: the generator lists placements first, and an order among ties that loses
 * that costs real nodes. The last lanes overlap those before them. */
static inline Move pick_next(Move *moves, i32 *scores, int from, int count) {
    i32 top  = scores[from];
    int best = from;
    if (count - from >= PICK_LANES) {
        const int last   = count - PICK_LANES;
        const int blocks = (last - from + PICK_LANES - 1) / PICK_LANES;
        PickVec high     = *(const PickVec *)(scores + last);
        for (int k = 0; k < blocks; k++) {
            const PickVec next = *(const PickVec *)(scores + from + k * PICK_LANES);
            const PickVec more = (PickVec)(next > high);
            high               = (next & more) | (high & ~more);
        }
        top = high[0];
        for (int j = 1; j < PICK_LANES; j++) {
            top = high[j] > top ? high[j] : top;
        }
        const PickVec want = (PickVec){0} + top;
        const unsigned end = 1u << PICK_LANES; /* so there is always a bit to find */
        unsigned held      = lanes_set((PickVec)(*(const PickVec *)(scores + last) == want));
        best               = last + __builtin_ctz(held | end);
        for (int k = blocks - 1; k >= 0; k--) {
            const int at = from + k * PICK_LANES;
            held         = lanes_set((PickVec)(*(const PickVec *)(scores + at) == want));
            best         = held ? at + __builtin_ctz(held | end) : best;
        }
    } else {
        for (int i = from + 1; i < count; i++) {
            best = scores[i] > top ? i : best;
            top  = scores[i] > top ? scores[i] : top;
        }
    }
    const Move m = moves[best];
    const i32 s  = scores[best];
    moves[best]  = moves[from];
    scores[best] = scores[from];
    moves[from]  = m;
    scores[from] = s;
    return m;
}

/* How many moves a shallow node searches before it stops looking. Quarters, so a slope of 1.5 is
 * exact. */
static inline int late_move_count(int depth, bool improving) {
    const int base  = improving ? LmpImprovingBase : LmpBase;
    const int slope = improving ? LmpImprovingSlope : LmpSlope;
    return (base + slope * depth * depth) / 4;
}

/* `cut_node` is a null window expected to fail high: a late move there is very unlikely to be the
 * one that does, so it may be worth less depth than at a node where every move must be refuted:
 * `LmrCutNode` plies less, which E209's tune took to none. */
static int search(Worker *w, int alpha, int beta, int depth, int ply, bool cut_node, Move *moves,
                  i32 *scores) {
    Board *b           = &w->board;
    const int us       = board_stm(b);
    const bool pv_node = beta - alpha > 1;
    const bool root    = ply == 0;

    if (depth <= 0) {
        return quiesce(w, alpha, beta, ply, 0, moves);
    }

    w->nodes++;
    w->pv_length[ply] = 0;
    if (ply > w->seldepth) {
        w->seldepth = ply;
    }
    if (should_stop(w)) {
        return 0;
    }

    if (!root) {
        if (is_repetition(w)) {
            return 0;
        }
        if (ply >= MAX_PLY - 1) {
            return node_eval(w, ply, b->ply >= 2 ? board_road_placements(b, !us) : 0);
        }
        alpha = alpha > -SCORE_WIN + ply ? alpha : -SCORE_WIN + ply;
        beta  = beta < SCORE_WIN - ply - 1 ? beta : SCORE_WIN - ply - 1;
        if (alpha >= beta) {
            return alpha;
        }
    }

    const Move excluded = w->excluded[ply];
    TTEntry entry       = {0};
    const u64 key       = board_key(b);
    /* The entry of the list this node may read, asked for long before its moves are scored: a
     * miss waited a few hundred cycles for it. */
    if (depth >= PriorDepth && b->ply >= 2 && prior_ready(b->size)) {
        __builtin_prefetch(&LogitCache[logit_key(b, ply >= 1 ? w->played[ply - 1] : MOVE_NONE,
                                                 ply >= 2 ? w->played[ply - 2] : MOVE_NONE) &
                                       (LOGIT_CACHE_SIZE - 1)]);
    }

    /* Both sides' ends, which the ordering reads as well. Before the probe, though a hit may not
     * need them: the make asked for the table's line, and this is done while it is on its way. */
    u64 ends[4]       = {0};
    u64 their_ends[4] = {0};
    if (b->ply >= 2) {
        board_road_ends_both(b, us, ends, their_ends);
    }

    const bool hit = tt_probe(key, &entry);
    Move tt_move   = hit && !excluded ? entry.move : MOVE_NONE;
    if (hit && !pv_node && !excluded && entry.depth >= depth) {
        const int score   = score_from_tt(entry.score, ply);
        const Bound bound = tt_bound(&entry);
        if (bound == BOUND_EXACT || (bound == BOUND_LOWER && score >= beta) ||
            (bound == BOUND_UPPER && score <= alpha)) {
            return score;
        }
    }

    u64 threats = 0;
    if (b->ply >= 2) {
        if (!root && (board_road_gaps(ends) & board_empty(b))) {
            return SCORE_WIN - ply - 1;
        }
        threats = board_road_gaps(their_ends) & board_empty(b);
    }
    /* The table and the cache hold the network's word; what the search has learned since is
     * added each time it is read. The leaves do without: reading it there gained nothing. */
    const int raw_eval = hit ? entry.eval : node_eval(w, ply, threats);
    int fitted;
    const int eval = raw_eval + correction(w, us, ply, &fitted);

    /* A side whose position has got better since its last move is more likely to find something
     * late in its list. */
    w->evals[ply]        = eval;
    const bool improving = ply >= 2 && eval > w->evals[ply - 2];

    if (!pv_node && !threats && !root && !excluded && depth <= RfpDepth &&
        eval - RfpMargin * depth >= beta && abs(beta) < SCORE_WIN_BOUND) {
        return eval;
    }

    if (!root && b->ply >= 2 && movegen_road_spread(b, us, ends)) {
        return SCORE_WIN - ply - 1;
    }

    /* From here the node has children. One that came from the table or the cache has no frame, and
     * every child of it would carry its own from further up, over the same moves. */
    frame_update(w, ply);

    /* A node the evaluation puts above beta is searched a few plies shallower first, against a
     * bound a margin above beta, and cut if even that holds: the shallow search of a node foretells
     * the deep one, which is how Othello programs prune. A null move does this job in chess, and
     * little of it here, because a pass costs a flat: its search holds at a tenth of the nodes it
     * is tried at, nine tenths of which fail high anyway, E75. The reduction was even, so that
     * both searches ended with the same side to move, until E209's tune made it 3. This node's
     * list does not exist yet, so the shallow search can have its space, as the singular one
     * does. */
    if (!pv_node && !threats && !root && !excluded && depth >= ProbcutDepth && eval >= beta &&
        b->ply >= 4 && abs(beta) < SCORE_WIN_BOUND) {
        const int bound = beta + ProbcutMargin;
        const int value =
            search(w, bound - 1, bound, depth - ProbcutReduction, ply, cut_node, moves, scores);
        if (atomic_load_explicit(&StopFlag, memory_order_relaxed)) {
            return 0;
        }
        if (value >= bound) {
            /* A win it found is a win at any depth. */
            return value >= SCORE_WIN_BOUND ? value : value - ProbcutMargin;
        }
    }

    if (!pv_node && !threats && !root && !excluded) {
        if (depth >= NmpDepth && eval >= beta && b->ply >= 4 && abs(beta) < SCORE_WIN_BOUND) {
            const int reduction = NmpBase + depth / NmpDivisor;
            Undo undo;
            board_make_null(b, &undo);
            w->played[ply]              = MOVE_NONE;
            w->frames[ply + 1].computed = false;
            w->keys[w->key_count++]     = b->hash;
            const int score = -search(w, -beta, -beta + 1, depth - 1 - reduction, ply + 1,
                                      !cut_node, moves, scores);
            w->key_count--;
            board_unmake_null(b, &undo);
            if (atomic_load_explicit(&StopFlag, memory_order_relaxed)) {
                return 0;
            }
            if (score >= beta && abs(score) < SCORE_WIN_BOUND) {
                return score;
            }
        }
    }

    if (tt_move != MOVE_NONE && !movegen_is_legal(b, tt_move)) {
        tt_move = MOVE_NONE;
    }

    /* A table move that beats every other by a margin is searched a ply deeper: a line that
     * hangs on one move is where a short horizon misjudges. This node's list does not exist
     * yet, so the search without that move can have its space. If even the others reach beta,
     * more than one move cuts and the node is done. */
    int extension = 0;
    if (!root && depth >= SingularDepth && tt_move != MOVE_NONE &&
        entry.depth >= depth - SingularTtDepth && tt_bound(&entry) != BOUND_UPPER &&
        abs(entry.score) < SCORE_WIN_BOUND && ply < 2 * w->root_depth) {
        const int singular_beta = score_from_tt(entry.score, ply) -
                                  (pv_node ? SingularPvMargin : SingularMargin) * depth / 16;
        w->excluded[ply] = tt_move;
        const int value  = search(w, singular_beta - 1, singular_beta, (depth - 1) / 2, ply,
                                  cut_node, moves, scores);
        w->excluded[ply] = MOVE_NONE;
        if (atomic_load_explicit(&StopFlag, memory_order_relaxed)) {
            return 0;
        }
        if (value < singular_beta) {
            extension = 1;
        } else if (singular_beta >= beta) {
            return singular_beta;
        }
    }

    /* Most nodes cut on their first move, and that is nearly always the table's or a killer, so
     * these are tried before there is a list at all, which is far from free to make and sort. A
     * road to answer outranks a killer, so a node with one does not try them early. */
    Move first[3];
    int first_count = 0;
    if (tt_move != MOVE_NONE) {
        first[first_count++] = tt_move;
    }
    if (!threats) {
        for (int k = 0; k < 2; k++) {
            const Move killer = w->killers[ply][k];
            if (killer != MOVE_NONE && killer != tt_move && movegen_is_legal(b, killer)) {
                first[first_count++] = killer;
            }
        }
    }

    /* The other side's road lands unless a reply stops it. */
    const bool must_answer = threats && !root && !last_stones(b, us);
    RoadAnswer answer;
    if (must_answer) {
        movegen_road_answer(b, !us, threats, &answer);
    }
    const int original_alpha = alpha;
    int best_score           = must_answer ? -SCORE_WIN + ply + 2 : -SCORE_WIN;
    Move best_move           = MOVE_NONE;
    int searched             = 0;
    Undo undo;
    board_save(b, &undo);

    int count = 0;
    for (int i = 0;; i++) {
        if (i == first_count) {
            count = movegen_all(b, moves);
            score_moves(w, moves, scores, count, tt_move, ply, depth, threats, ends, their_ends);
            for (int j = 0; j < first_count; j++) {
                pick_next(moves, scores, j, count);
            }
        }
        if (i >= first_count && i >= count) {
            break;
        }
        const Move m = i < first_count ? first[i] : pick_next(moves, scores, i, count);
        if ((must_answer && !movegen_may_answer(&answer, m)) || m == excluded) {
            continue;
        }

        /* Late move pruning: a shallow node has seen enough once this far down the list, and
         * sooner when its position is getting worse. */
        if (!root && !pv_node && !threats && depth <= LmpDepth &&
            searched >= late_move_count(depth, improving) && best_score > -SCORE_WIN_BOUND) {
            break;
        }

        board_play(b, m, &undo);
        const u64 child_key = board_key(b);
        if (depth > 1) {
            tt_prefetch(child_key);
        }
        eval_cache_prefetch(child_key);
        const Outcome outcome = board_outcome_after(b, &undo);
        searched++;
        w->played[ply]              = m;
        w->frames[ply + 1].computed = false;
        w->pv_length[ply + 1]       = 0;

        int score;
        if (outcome != ONGOING) {
            score = outcome_score(outcome, us, ply + 1);
        } else {
            w->keys[w->key_count++] = undo.hash;
            int reduction           = 0;
            if (depth >= LmrDepth && searched >= LmrMoves && !threats) {
                reduction = LmrTable[depth < 63 ? depth : 63][searched < 63 ? searched : 63];
                reduction += cut_node * LmrCutNode - pv_node * LmrPvNode;
                const int most = depth > 2 ? depth - 2 : 0;
                reduction      = reduction < 0 ? 0 : reduction > most ? most : reduction;
            } else if (threats && !root && depth >= LmrDepth && searched >= AnswerFrom) {
                const int most = depth > 2 ? depth - 2 : 0;
                reduction      = AnswerReduce < most ? AnswerReduce : most;
            }

            if (searched == 1) {
                score = -search(w, -beta, -alpha, depth - 1 + (m == tt_move) * extension, ply + 1,
                                !pv_node && !cut_node, moves + count, scores + count);
            } else {
                score = -search(w, -alpha - 1, -alpha, depth - 1 - reduction, ply + 1, true,
                                moves + count, scores + count);
                if (score > alpha && reduction) {
                    score = -search(w, -alpha - 1, -alpha, depth - 1, ply + 1, !cut_node,
                                    moves + count, scores + count);
                }
                if (score > alpha && pv_node) {
                    score = -search(w, -beta, -alpha, depth - 1, ply + 1, false, moves + count,
                                    scores + count);
                }
            }
            w->key_count--;
        }
        board_unmake(b, m, &undo);

        if (atomic_load_explicit(&StopFlag, memory_order_relaxed)) {
            return 0;
        }

        if (score > best_score) {
            best_score = score;
            if (score > alpha) {
                best_move = m;
                alpha     = score;
                if (pv_node) {
                    w->pv[ply][0] = m;
                    memcpy(&w->pv[ply][1], w->pv[ply + 1], sizeof(Move) * w->pv_length[ply + 1]);
                    w->pv_length[ply] = w->pv_length[ply + 1] + 1;
                }
                if (root) {
                    w->root_best  = m;
                    w->root_score = score;
                }
                if (score >= beta) {
                    if (w->killers[ply][0] != m) {
                        w->killers[ply][1] = w->killers[ply][0];
                        w->killers[ply][0] = m;
                    }
                    const int bonus = depth * depth * HistoryBonusMul < HistoryBonusMax
                                          ? depth * depth * HistoryBonusMul
                                          : HistoryBonusMax;
                    history_update(history_slot(w, us, m), bonus);
                    cont_update(w, us, ply, m, bonus);
                    const Move *tried = i < first_count ? first : moves;
                    for (int j = 0; j < i; j++) {
                        if (tried[j] == excluded) {
                            continue;
                        }
                        history_update(history_slot(w, us, tried[j]), -bonus);
                        cont_update(w, us, ply, tried[j], -bonus);
                    }
                    break;
                }
            }
        }
    }

    /* Without its best move, a node's score says nothing about the position. */
    if (excluded) {
        return best_score;
    }
    const Bound bound = best_score >= beta            ? BOUND_LOWER
                        : best_score > original_alpha ? BOUND_EXACT
                                                      : BOUND_UPPER;
    tt_store(key, best_move != MOVE_NONE ? best_move : tt_move, score_to_tt(best_score, ply),
             raw_eval, depth, bound);
    /* With a road to answer the evaluation was never asked to stand for the node. */
    if (!threats && !root && abs(best_score) < SCORE_WIN_BOUND) {
        correction_update(w, us, ply, depth, raw_eval, best_score, bound);
    }
    return best_score;
}

static void print_info(Worker *w, int depth, int score) {
    const i64 elapsed = now_ms() - w->start_ms;
    printf("info depth %d seldepth %d ", depth, w->seldepth);
    if (abs(score) >= SCORE_WIN_BOUND) {
        /* In plies, which is how PTN Ninja reads it. racetrack only understands cp and
         * skips the line with a warning. */
        const int plies = SCORE_WIN - abs(score);
        printf("score mate %d ", score > 0 ? plies : -plies);
    } else {
        printf("score cp %d ", score);
    }
    printf("nodes %llu nps %llu hashfull %d time %lld pv", (unsigned long long)w->nodes,
           (unsigned long long)(w->nodes * 1000 / (u64)(elapsed > 0 ? elapsed : 1)), tt_hashfull(),
           (long long)elapsed);
    for (int i = 0; i < w->pv_length[0]; i++) {
        char text[MOVE_BUFFER];
        printf(" %s", move_format(w->pv[0][i], text));
    }
    printf("\n");
    fflush(stdout);
}

static void set_time_budget(Worker *w, const SearchLimits *limits) {
    w->soft_ms = 0;
    w->hard_ms = 0;
    if (limits->movetime) {
        w->hard_ms = limits->movetime > 10 ? limits->movetime - 5 : limits->movetime;
        w->soft_ms = w->hard_ms;
    } else if (limits->clock) {
        /* Never staking more than about half of what is left, `TimeHardCap`, lets a low clock
         * settle at the increment, where spending it all flags on the first slow reply. */
        const i64 left   = limits->time[board_stm(&w->board)] - MOVE_OVERHEAD_MS;
        const i64 usable = left > 0 ? left : 0;
        const i64 inc    = limits->inc[board_stm(&w->board)];

        /* A game lasts about as long as the shorter reserve, at about three moves for every two
         * stones, `TimeMovesPerStone`, so that says how far the clock has to go. */
        const Board *b  = &w->board;
        const int white = b->flats[WHITE] + b->capstones[WHITE];
        const int black = b->flats[BLACK] + b->capstones[BLACK];
        const int moves = TimeMoves + (white < black ? white : black) * TimeMovesPerStone / 100;
        w->soft_ms =
            usable / (moves > TimeMovesMin ? moves : TimeMovesMin) + inc * TimeIncrement / 100;
        w->hard_ms = w->soft_ms * TimeHard / 100;
        if (w->hard_ms > usable * TimeHardCap / 100) {
            w->hard_ms = usable * TimeHardCap / 100;
        }
        if (w->hard_ms < 1) {
            w->hard_ms = 1;
        }
        if (w->soft_ms > w->hard_ms) {
            w->soft_ms = w->hard_ms;
        }
    }
}

static SearchReport run_search(const Board *root, const u64 *history, int history_count,
                               const SearchLimits *limits, bool verbose) {
    Worker *w     = &Search;
    w->board      = *root;
    w->nodes      = 0;
    w->seldepth   = 0;
    w->start_ms   = now_ms();
    w->node_limit = limits->nodes;
    w->root_best  = MOVE_NONE;
    w->root_score = 0;
    w->key_count  = history_count < MAX_GAME_PLIES ? history_count : MAX_GAME_PLIES;
    memcpy(w->keys, history, sizeof(u64) * (size_t)w->key_count);
    set_time_budget(w, limits);
    tt_new_search();
    /* History from earlier moves was earned in other positions. Cut back, the prior leads until
     * this search has evidence of its own: halving it gained 26 with the network prior, though it
     * lost 9 with E51's, E52. */
    for (int c = 0; c < 2; c++) {
        for (int m = 0; m < 65536; m++) {
            w->history[c][m] = w->history[c][m] * HistoryKeep / 16;
        }
    }

    /* The root never changes during a search, and every frame is carried from it at worst. A
     * root left to its own evaluation would go unbuilt whenever the table answers for it. */
    w->frames[0].computed = false;
    if (nn_ready(w->board.size)) {
        nn_refresh(&w->board, &w->frames[0]);
    }

    SearchReport report = {MOVE_NONE, 0, 0, 0};

    /* A move to fall back on, however early the stop comes. */
    if (board_outcome(root) == ONGOING) {
        Move fallback[MAX_MOVES];
        movegen_all(root, fallback);
        report.best = fallback[0];
    } else {
        return report;
    }

    const int depth_limit = limits->depth ? limits->depth : MAX_PLY - 1;
    int score             = 0;
    Move held             = MOVE_NONE; /* the best move of the last iteration */
    int stable            = 0;         /* and how many iterations it has held */
    for (int depth = 1; depth <= depth_limit; depth++) {
        w->root_depth = depth;
        int window    = AspirationWindow;
        int alpha     = depth >= AspirationDepth ? score - window : -SCORE_WIN;
        int beta      = depth >= AspirationDepth ? score + window : SCORE_WIN;
        int value;
        for (;;) {
            value = search(w, alpha, beta, depth, 0, false, w->arena, w->arena_scores);
            if (atomic_load_explicit(&StopFlag, memory_order_relaxed)) {
                break;
            }
            if (value <= alpha) {
                alpha = alpha - window > -SCORE_WIN ? alpha - window : -SCORE_WIN;
            } else if (value >= beta) {
                beta = beta + window < SCORE_WIN ? beta + window : SCORE_WIN;
            } else {
                break;
            }
            window = window * AspirationGrowth / 100;
            if (window > AspirationLimit) {
                alpha = -SCORE_WIN;
                beta  = SCORE_WIN;
            }
        }

        /* A partial iteration still counts for the root moves it finished, because the
         * previous best is searched first and only a better one replaces it. */
        if (w->root_best != MOVE_NONE) {
            report.best  = w->root_best;
            report.score = w->root_score;
        }
        if (atomic_load_explicit(&StopFlag, memory_order_relaxed)) {
            break;
        }

        const int fell = depth > 1 ? score - value : 0;
        stable         = w->root_best == held ? stable + 1 : 0;
        held           = w->root_best;
        score          = value;
        report.depth   = depth;
        report.score   = value;
        if (verbose) {
            print_info(w, depth, value);
        }
        if (abs(value) >= SCORE_WIN_BOUND && !limits->infinite && SCORE_WIN - abs(value) <= depth) {
            break;
        }
        /* The next iteration takes about twice this one, so starting it late only spends the
         * clock on a search that will not finish. How late is late goes by what another
         * iteration is likely to change: it names another move a third of the time when the move
         * has just changed and one time in seventeen once it has held for seven, and twice as
         * often after the score fell 60 as after it held. Spending by that ends on the move a
         * search seven times as long chooses as often as half as much time again would, E76. */
        if (w->soft_ms) {
            /* A fixed time for the move is not a clock to share out. */
            int share = 100;
            if (limits->clock && !limits->movetime) {
                share          = TimeStableMax - TimeStableStep * stable;
                share          = share < TimeStableMin ? TimeStableMin : share;
                const int drop = fell > TimeFallMax        ? TimeFallMax
                                 : fell < -TimeFallMax / 4 ? -TimeFallMax / 4
                                                           : fell;
                share += share * drop * TimeFall / 10000;
            }
            if ((now_ms() - w->start_ms) * 10000 >= w->soft_ms * TimeIteration * share) {
                break;
            }
        }
        if (limits->soft_nodes && w->nodes >= limits->soft_nodes) {
            break;
        }
    }

    report.nodes = w->nodes;
    return report;
}

/* Arguments of the running search, owned here so the caller's may go away. */
static Board StartBoard;
static u64 StartHistory[MAX_GAME_PLIES];
static int StartHistoryCount;
static SearchLimits StartLimits;

static void search_thread_main(void *unused) {
    (void)unused;
    const SearchReport report =
        run_search(&StartBoard, StartHistory, StartHistoryCount, &StartLimits, true);

    /* `go infinite` owes its bestmove to the `stop` that ends it, never to itself. */
    while (StartLimits.infinite && !atomic_load_explicit(&StopFlag, memory_order_relaxed)) {
        thread_sleep_ms(1);
    }

    char text[MOVE_BUFFER];
    printf("bestmove %s\n", report.best ? move_format(report.best, text) : "(none)");
    fflush(stdout);
}

/* Before a search, never during one: the tables of other sizes go. */
static void select_network(int size) {
    if (!nn_select(size) || !prior_select(size)) {
        fprintf(stderr, "out of memory\n");
        exit(1);
    }
}

SearchReport search_run(const Board *root, const u64 *history, int history_count,
                        const SearchLimits *limits, bool verbose) {
    select_network(root->size);
    atomic_store_explicit(&StopFlag, false, memory_order_relaxed);
    return run_search(root, history, history_count, limits, verbose);
}

void search_wait(void) {
    if (SearchThreadRunning) {
        thread_join(SearchThread);
        SearchThreadRunning = false;
    }
}

void search_stop(void) { atomic_store_explicit(&StopFlag, true, memory_order_relaxed); }

void search_start(const Board *root, const u64 *history, int history_count,
                  const SearchLimits *limits) {
    search_wait();
    select_network(root->size);
    atomic_store_explicit(&StopFlag, false, memory_order_relaxed);
    StartBoard        = *root;
    StartHistoryCount = history_count < MAX_GAME_PLIES ? history_count : MAX_GAME_PLIES;
    memcpy(StartHistory, history, sizeof(u64) * (size_t)StartHistoryCount);
    StartLimits = *limits;
    if (!thread_create(&SearchThread, search_thread_main, NULL)) {
        fprintf(stderr, "cannot start the search thread\n");
        exit(1);
    }
    SearchThreadRunning = true;
}
