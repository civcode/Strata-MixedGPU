// Mixed split (2026-12-23): an expert's host-to-device copy as a kernel on its stream, for the copies that reading a
// prompt makes into an AMD card (the streamed experts, and the lent slots' refill after it).  With HSA_ENABLE_SDMA=0
// (the project's first rule) the runtime makes these copies with its own shader copies, one per expert, slowly; vanilla's
// STRATA_HIP_ADAPT_KERNEL_COPY does the same thing for the adaptive tier's swaps only (reports 0167 and 0168).
// Off by default; HIP only: elsewhere, and for memory that is not mapped or not 16-byte aligned, the ordinary copy.
#pragma once
#include <cuda_runtime.h>

#include <atomic>
#include <cstdint>
#include <cstdio>
#include <cstdlib>

#include "strata/kernels/elementwise.hpp"

namespace strata::mixed_split {

inline bool prompt_kernel_copy_on() {
#if defined(STRATA_USE_HIP)
    static const bool on = [] {
        const char* e = std::getenv("STRATA_MIXED_PROMPT_KERNEL_COPY");
        const bool v = e != nullptr && e[0] == '1';
        if (v) std::fprintf(stderr, "strata: STRATA_MIXED_PROMPT_KERNEL_COPY=1: experts streamed for a prompt, and the lent slots' refill, copy with a kernel\n");
        return v;
    }();
    return on;
#else
    return false;
#endif
}

/// cudaMemcpyAsync(dst, src, bytes, HostToDevice, stream), as a kernel when the switch is on and the memory allows it.
/// Same bytes, same place in the stream's order: an event recorded after it covers it either way.
inline cudaError_t prompt_copy_h2d(void* dst, const void* src, size_t bytes, cudaStream_t stream) {
    if (prompt_kernel_copy_on()) {
        void* dsrc = nullptr;
        if (bytes % 16 == 0 && ((uintptr_t) src & 15) == 0 && ((uintptr_t) dst & 15) == 0 &&
            cudaHostGetDevicePointer(&dsrc, const_cast<void*>(src), 0) == cudaSuccess && dsrc != nullptr) {
            strata::kernels::copy_from_mapped((float*) dst, (const float*) dsrc, (int64_t) (bytes / 4), (void*) stream);
            return cudaGetLastError();
        }
        (void) cudaGetLastError();
        static std::atomic<bool> told{false};
        if (!told.exchange(true))
            std::fprintf(stderr, "strata: prompt kernel copy: an expert's host memory is not mapped or not aligned: the ordinary copy for it and others like it\n");
    }
    return cudaMemcpyAsync(dst, src, bytes, cudaMemcpyHostToDevice, stream);
}

}   // namespace strata::mixed_split
