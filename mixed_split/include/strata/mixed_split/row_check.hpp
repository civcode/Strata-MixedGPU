// Mixed split, diagnostics (2026-12-23, report 0171's finding): checksums of what the front stage hands over while a prompt is
// read, and of the checkpoint parts it saves and restores.  STRATA_MIXED_ROWS_CHECK=1 in both processes; logging only.
// The front stage holds all its experts on its card, so the same prompt in the same chunks should give the same bits
// every time, with and without the read ahead past checkpoints: a difference shows where a fault enters.
#pragma once
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <cstring>

namespace strata::mixed_split {

inline bool rows_check_on() {
    static const bool on = [] { const char* v = std::getenv("STRATA_MIXED_ROWS_CHECK"); return v != nullptr && v[0] == '1'; }();
    return on;
}

/// 64 bits over any bytes, four lanes at a time (a 16K chunk's rows are over 100 MB).  Not cryptographic.
inline uint64_t row_hash(const void* data, size_t bytes) {
    constexpr uint64_t K = 0x9E3779B97F4A7C15ull;
    uint64_t h[4] = {1, 2, 3, 4};
    const unsigned char* p = (const unsigned char*) data;
    size_t i = 0;
    for (; i + 32 <= bytes; i += 32) {
        uint64_t w[4];
        std::memcpy(w, p + i, 32);
        for (int k = 0; k < 4; ++k) { h[k] = (h[k] ^ w[k]) * K; h[k] ^= h[k] >> 29; }
    }
    uint64_t r = (uint64_t) bytes * K;
    for (; i < bytes; ++i) r = (r ^ p[i]) * K;
    for (int k = 0; k < 4; ++k) { r = (r ^ h[k]) * K; r ^= r >> 32; }
    return r;
}

/// The host's side of one prompt chunk: the rows' checksum when they arrive, and again when the first host stage has read them.
struct RowCheck {
    const void* rows = nullptr;
    size_t bytes = 0;
    int64_t pos = 0, n = 0;
    uint64_t at_arrival = 0;
    void arrive(const void* r, size_t b, int64_t pos0, int64_t rows_n) {
        rows = r; bytes = b; pos = pos0; n = rows_n;
        at_arrival = row_hash(r, b);
    }
    /// false: the rows changed while they were being read (`now` = what they are).  Once per chunk; true when there is none.
    bool still_the_same(uint64_t& now) {
        if (rows == nullptr) return true;
        now = row_hash(rows, bytes);
        rows = nullptr;
        return now == at_arrival;
    }
};

}   // namespace strata::mixed_split
