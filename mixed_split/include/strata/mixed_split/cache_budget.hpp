#pragma once
// The conversation cache's automatic size in a mixed split build (--conversation-cache-mib not given).
//
// Vanilla (core/conversation_memory.hpp) takes 40% of the RAM that is free above the parking floor, at most 8 GiB.  Two
// AMD cards with 45 GB of RAM free then evicted a conversation of three (report 0172); with room for all three they and the
// mixed split did the same work (report 0175).  Here the maximum is 16 GiB, the 40% stay.
//
// A mixed split parks each conversation twice: the host its layers' part, in this cache, and the front stage its own
// (FrontSessionBook), which the cache does not see: about front : host layers.  What goes beyond vanilla's 8 GiB is
// therefore the host's share of a total for both.  Never less than vanilla's size.
#include <algorithm>
#include <cstdint>
#include <optional>

namespace strata::mixed_split {

inline constexpr int64_t kAutoCacheMaxMib = 16384;

/// `vanilla_mib`: what vanilla's rule gives (0: off, and it stays off); `front_layers` 0: no front stage.
inline int64_t auto_cache_mib(int64_t vanilla_mib, std::optional<uint64_t> available, int64_t min_free_mib, int64_t front_layers,
                              int64_t n_layers) {
    if (vanilla_mib <= 0 || !available) return vanilla_mib;
    const int64_t usable = (int64_t) (*available >> 20) - min_free_mib;
    if (usable <= 0) return vanilla_mib;
    int64_t mib = std::min(usable * 2 / 5, kAutoCacheMaxMib);
    if (front_layers > 0 && n_layers > front_layers) mib = mib * (n_layers - front_layers) / n_layers;
    return std::max(vanilla_mib, mib - mib % 256);
}

} // namespace strata::mixed_split
