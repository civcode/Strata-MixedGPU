#pragma once

// The front stage of a mixed CUDA/HIP layer split (.ai/SEAM.md).
//
// The host process runs the ordinary engine over the later layers.  Its first stage does not start at layer 0: it
// takes its residual from the stage hand-off, as every later stage of a vanilla layer split does.  The layers before
// it run in another process, on a card of the other make.  `FrontStage` is what the host calls so that this front
// stage follows it: each call mirrors the call vanilla makes on its own first stage.
//
// This header has no GPU, engine or transport dependency.

#include <cstdint>
#include <string>
#include <vector>

namespace strata::mixed_split {

/// A session operation of the first stage that the front stage must repeat on its own session.  The arguments `a`
/// and `b` are the ones the mirrored vanilla call takes; they are bound to those calls where the front link is wired
/// into the engine.
enum class SessionOp : int32_t {
    Reset = 1,      ///< a new sequence: the session is zeroed
    Rollback = 2,   ///< the state goes back to position `a` (no call site in vanilla's serve loop: refused)
    Snapshot = 3,   ///< save a checkpoint of the state, which holds the `b` tokens whose token_key is `a`
    Restore = 4,    ///< restore the checkpoint of the `b` tokens whose token_key is `a`
    Truncate = 5,   ///< drop the state past position `a` (no call site in vanilla's serve loop: refused)
    Abandon = 6,    ///< the last window is dropped without a commit (vanilla runs the next window over it)
    Park = 7,       ///< park the whole session (K/V, state, checkpoints) of the `b` tokens whose token_key is `a`
    Unpark = 8,     ///< restore (and drop) the parked session of the `b` tokens whose token_key is `a`
    Drop = 9,       ///< the host's conversation cache dropped (or refused) its copy of the `b` tokens whose token_key is
                    ///< `a`: drop the front stage's.  No copy is not an error.  Leaves the session and an open window alone.
    Steer = 10,     ///< the request's control-vector switch: on (`a` = 1) or off (`a` = 0), vanilla's cvec_set_enabled.
                    ///< The keys of the states saved from then on carry it (steer_key).
};
constexpr SessionOp kLastSessionOp = SessionOp::Steer;
/// Whether `op` ends a window that was not committed (every session operation but Drop does).
constexpr bool ends_window(SessionOp op) { return op != SessionOp::Drop; }

// ---- The MTP drafter in the front process (STRATA_MTP_STAGE0=1 in a mixed split, handoff 0144).  The host's
// MtpDrafter forwards what its loops call; the rows a call reads are in the shared memory: source 0 is the drafter's
// row slot (at most kDraftRows rows), 1 and 2 are the prompt row buffers 0 and 1 (a chunk's final rows, written by the
// host once its first stage has read the front stage's rows of that chunk from the same buffer).
constexpr int kDraftRows = 16;
constexpr int kDraftMaxOut = 16;

/// MtpDrafter::draft_long (the serial loop) and MtpDrafter::chain_launch (the pipelined loop).
struct DraftCall {
    int T = 0;                       ///< the window's rows: their tokens and the final rows in the row slot
    int64_t p = 0;                   ///< the window's first cell
    int a = 0;                       ///< the last accepted row
    std::vector<int32_t> tokens;     ///< T: the window's argmaxes (row t pairs R_{p+t} with the token at p+t+1)
    int max_drafts = 0;              ///< draft: MtpDrafter::set_max_drafts's value
    float min_p = 0.0f;              ///< draft: the chain ends below it
    std::vector<int32_t> force;      ///< chain: the forced inputs of its first steps
    int n_out = 0, n_early = 0;      ///< chain: outputs, of them published as they land
    uint32_t seq = 0;                ///< chain: its number in the output slot (DraftChainSlot)
};
/// A draft's reply: the drafts and their probabilities as draft_long leaves them (its max_t - 1 entries, unused ones 0),
/// and the count it reports.
struct DraftOut {
    int n_drafts = 0;
    std::vector<int32_t> drafts;
    std::vector<float> probs;
};

/// A chain's outputs in the shared memory: the front stage writes output j, then `ready` = j + 1, and at the last one
/// `done` = the chain's `seq` (`failed` = seq when it failed).  The host reads them without a link call.  Plain words
/// read and written with atomics (both processes map the same page).
struct DraftChainSlot {
    uint32_t seq, ready, done, failed;
    int32_t tok[kDraftMaxOut];
    float prob[kDraftMaxOut];
};
inline void chain_begin(DraftChainSlot* s, uint32_t seq) {
    __atomic_store_n(&s->ready, 0u, __ATOMIC_RELAXED);
    __atomic_store_n(&s->done, 0u, __ATOMIC_RELAXED);
    __atomic_store_n(&s->failed, 0u, __ATOMIC_RELAXED);
    __atomic_store_n(&s->seq, seq, __ATOMIC_RELEASE);
}
inline void chain_publish(DraftChainSlot* s, int j, int32_t tok, float prob, bool last) {
    if (j < 0 || j >= kDraftMaxOut) return;
    s->tok[j] = tok;
    s->prob[j] = prob;
    __atomic_store_n(&s->ready, (uint32_t) (j + 1), __ATOMIC_RELEASE);
    if (last) __atomic_store_n(&s->done, __atomic_load_n(&s->seq, __ATOMIC_RELAXED), __ATOMIC_RELEASE);
}
inline void chain_fail(DraftChainSlot* s) {
    __atomic_store_n(&s->failed, __atomic_load_n(&s->seq, __ATOMIC_RELAXED), __ATOMIC_RELEASE);
}
/// The host's read of chain `seq`: the outputs landed (copied into tok / prob from `from` on), whether it has ended.
/// False: the slot holds another chain, or the chain failed.
inline bool chain_read(const DraftChainSlot* s, uint32_t seq, int from, int32_t* tok, float* prob, int& landed, bool& done) {
    if (__atomic_load_n(&s->seq, __ATOMIC_ACQUIRE) != seq || __atomic_load_n(&s->failed, __ATOMIC_ACQUIRE) == seq) return false;
    done = __atomic_load_n(&s->done, __ATOMIC_ACQUIRE) == seq;
    landed = (int) __atomic_load_n(&s->ready, __ATOMIC_ACQUIRE);
    if (landed > kDraftMaxOut) landed = kDraftMaxOut;
    for (int j = from < 0 ? 0 : from; j < landed; ++j) {
        tok[j] = s->tok[j];
        prob[j] = s->prob[j];
    }
    return true;
}

/// The front stage's drafter after a session operation: the first cell its K/V may be read from (MtpDrafter's cell
/// floor).  A new sequence (Reset) is rebuilt from cell 0.  A checkpoint (Restore, at `b` tokens) moves the live
/// conversation back: it holds the running state only, and the K/V cells below `b` are the live ones, the drafter's as
/// the main layers' (vanilla keeps them too), so the floor stays where it was, or comes down to `b`.  (Until report 0165
/// the floor went up to `b` here: the drafter forgot the conversation at every agent turn.)  A parked conversation
/// (Unpark, `b` tokens) comes back without the drafter's K/V: its chain starts fresh there (`cleared`).  Every other
/// operation leaves the live state and the floor alone.
inline int64_t drafter_floor_after(SessionOp op, int64_t b, int64_t floor, bool& cleared) {
    cleared = false;
    switch (op) {
    case SessionOp::Reset: return 0;
    case SessionOp::Restore: {
        const int64_t at = b < 0 ? 0 : b;
        return floor < at ? floor : at;
    }
    case SessionOp::Unpark:
        cleared = true;
        return b < 0 ? 0 : b;
    default: return floor;
    }
}

/// A picture in a request (vanilla's ConversationImageKey): its first `<|image_pad|>` position and its hash.
struct ImageKey {
    int64_t start = 0;
    uint64_t hash = 0;
    bool operator==(const ImageKey& o) const { return start == o.start && hash == o.hash; }
    bool operator!=(const ImageKey& o) const { return !(*this == o); }
};

/// A picture's place in the prompt: its key and how many `<|image_pad|>` tokens (= embedding rows) it covers.
struct ImageSpan {
    int64_t start = 0;
    uint64_t hash = 0;
    int64_t rows = 0;
};

/// A request's image input as the host built it (vanilla's per-request vision setup in generate.cpp), sent to the
/// front stage before the request's first prompt chunk.  A text request sends no images and no table: the front stage
/// puts the identity table back if it holds another.
struct FrontImages {
    int64_t n = 0;                   ///< the prompt's tokens (the image rows are indexed by prompt position below it)
    std::vector<ImageSpan> images;   ///< in prompt order
    std::vector<int32_t> mrope;      ///< the (t, h, w) position of every cell; empty for a text request
    std::vector<float> rows;         ///< the image rows in prompt order, n_embd floats each (sum of `rows` rows)
};

class FrontStage {
public:
    virtual ~FrontStage() = default;

    /// Run the window of `T` tokens at `pos0` on the front layers (Verifier::run / prelaunch of the first stage).
    /// Returns when the front stage has taken the window; it does not wait for the window.  The residual rows reach
    /// the host through the stage hand-off and its ready word, as between two cards of one make.
    virtual bool run(int T, const int32_t* tokens, int64_t pos0, std::string& err) = 0;

    /// Keep the first `n_keep` tokens of the last window (Verifier::commit and wait_commit).  Returns true only when
    /// the front stage has finished that window without an error and has committed it.
    virtual bool commit(int n_keep, std::string& err) = 0;

    /// Read `n` prompt tokens at `pos0` on the front layers (the first stage of the Prefill chain).  `last` marks the
    /// last chunk of the prompt.  Returns when the front stage has written the chunk's rows for the next stage.
    virtual bool prefill(const int32_t* tokens, int64_t n, int64_t pos0, bool last, std::string& err) = 0;

    /// The same chunk read ahead (the host's first stage reads the chunk before meanwhile): start reading it into prompt
    /// row buffer `buf` (0 or 1) and return once it is taken.  At most one chunk is in flight; any other call waits for
    /// it first.  `prefill_wait(buf)` returns when its rows are in that buffer (true), or with its error.
    virtual bool prefill_start(const int32_t* tokens, int64_t n, int64_t pos0, int buf, std::string& err) {
        (void) tokens; (void) n; (void) pos0; (void) buf;
        err = "this front stage cannot read a prompt chunk ahead";
        return false;
    }
    virtual bool prefill_wait(int buf, std::string& err) {
        (void) buf;
        err = "this front stage cannot read a prompt chunk ahead";
        return false;
    }

    /// Repeat a session operation on the front stage's session.
    virtual bool session(SessionOp op, int64_t a, int64_t b, std::string& err) = 0;

    /// The request's image positions, rows and keys (or none, for a text request).  Ends a window not committed.
    virtual bool images(FrontImages& im, std::string& err) = 0;

    // ---- --pipeline-windows (vanilla's pipelined loop): the first stage has a verifier per window parity (0, 1), and
    // the front stage mirrors each.  A window and its commit are queued, not waited for; a window's rows reach the host
    // through the parity's own hand-off and ready word.

    /// Launch the window of `T` tokens at `pos0` on the verifier of `parity` (Verifier::pl_launch).  The front stage
    /// first saves the GDN state the window reads, for that parity (vanilla's snap_take, taken before every launch).
    /// Returns once the window is launched.
    virtual bool pl_run(int parity, int T, const int32_t* tokens, int64_t pos0, std::string& err) = 0;
    /// Queue the commit of the first `n_keep` tokens of `parity`'s last window (Verifier::pl_commit_async).  A second
    /// call for the same window, after pl_undo, replays it with the real count.  Returns once that window has finished
    /// without an error and its commit is queued.
    virtual bool pl_commit(int parity, int n_keep, std::string& err) = 0;
    /// A wrong speculative guess: restore the GDN state saved before `parity`'s last window (the undo of vanilla's
    /// pipelined loop), so the session holds what it held when that window was launched.
    virtual bool pl_undo(int parity, std::string& err) = 0;

    // ---- the MTP drafter on the front stage (see DraftCall).  None of these ends a window or a prompt chunk in flight.
    /// MtpDrafter::prefill: the draft layer's K/V for cells [cell0, cell0 + n) from the rows in source `src` and
    /// `next_tokens` (the token at cell + 1).  Returns when the rows have been read.  Sources: 0 the drafter's rows
    /// (slot 6), 1 and 2 the prompt row buffers (slots 2 and 5: one host card, called on the thread that reads
    /// the prompt), 3 the drafter's own prompt rows (slot 8: several host cards, from the last stage's thread).
    virtual bool mtp_prefill(int src, int64_t n, int64_t cell0, int64_t prompt_len, const int32_t* next_tokens, std::string& err) {
        (void) src; (void) n; (void) cell0; (void) prompt_len; (void) next_tokens;
        err = "this front stage has no drafter";
        return false;
    }
    /// MtpDrafter::draft_long over the rows in the row slot; returns with the drafts.
    virtual bool mtp_draft(const DraftCall& c, DraftOut& out, std::string& err) {
        (void) c; (void) out;
        err = "this front stage has no drafter";
        return false;
    }
    /// MtpDrafter::chain_launch over the rows in the row slot; returns once launched.  Its outputs land in the chain slot.
    virtual bool mtp_chain(const DraftCall& c, std::string& err) {
        (void) c;
        err = "this front stage has no drafter";
        return false;
    }
    /// MtpDrafter::chain_extend for chain `seq` (the guess gate): its steps up to `n_out` outputs go on behind it, the
    /// outputs land in the chain slot as before.  Returns once launched; never waits for the chain.
    virtual bool mtp_chain_extend(uint32_t seq, int n_out, std::string& err) {
        (void) seq; (void) n_out;
        err = "this front stage has no drafter";
        return false;
    }
    /// MtpDrafter::kv_restore (a ring's cells below `upto` from its host copy).
    virtual bool mtp_kv_restore(int64_t upto, std::string& err) {
        (void) upto;
        err = "this front stage has no drafter";
        return false;
    }
};

} // namespace strata::mixed_split
