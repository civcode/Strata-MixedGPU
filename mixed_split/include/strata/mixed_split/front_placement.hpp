#pragma once

#include <fstream>
#include <set>
#include <sstream>
#include <string>
#include <vector>

namespace strata::mixed_split {

// Where the front stage's threads run.  The host and the front stage each pin their main thread and their CPU expert
// pool; left alone, both take the same layout (main thread on the first core, one pool worker on every other physical
// core), so the two processes share logical CPUs.  Pool workers and main threads spin while they wait, and two of
// them on one logical CPU take turns in the OS's time slices: report 0093's collapse (pipelined) and report 0135
// (serial, 17 front layers: +21.5% with the front stage moved to the SMT siblings).  An explicit front-stage choice
// (--front-arg --host-core / --pool-cores) is left alone.

inline bool front_arg_given(const std::vector<std::string>& front_args, const char* name) {
    for (const auto& arg : front_args)
        if (arg == name) return true;
    return false;
}

// The front stage's main thread.  Pipelined (report 0093): the other end of the CPU from the host's.  Serial (report
// 0135): the SMT sibling of the host's first core.  A host that is itself on that sibling keeps today's layout.
inline std::string front_host_core(int windows, const std::string& host_core, const std::vector<std::string>& front_args) {
    if (front_arg_given(front_args, "--host-core")) return {};
    if (windows > 0) return host_core == "last" ? "first" : "last";
    return host_core == "sibling" ? std::string() : std::string("sibling");
}

// Kept for the pipelined callers and tests of report 0093.
inline std::string front_pipeline_host_core(int windows, const std::string& host_core,
                                            const std::vector<std::string>& front_args) {
    if (windows <= 0) return {};
    return front_host_core(windows, host_core, front_args);
}

// The logical CPUs of a sysfs list ("0,16" or "0-1" or "3,19-20").  Empty if it cannot be read.
inline std::vector<int> parse_cpu_list(const std::string& text) {
    std::vector<int> out;
    std::stringstream ss(text);
    std::string part;
    while (std::getline(ss, part, ',')) {
        while (!part.empty() && (part.back() == '\n' || part.back() == ' ')) part.pop_back();
        if (part.empty()) continue;
        const auto dash = part.find('-');
        try {
            const int a = std::stoi(part.substr(0, dash));
            const int b = dash == std::string::npos ? a : std::stoi(part.substr(dash + 1));
            for (int c = a; c <= b; ++c) out.push_back(c);
        } catch (...) {
            return {};
        }
    }
    return out;
}

// The front stage's pool: the SMT siblings of the host's pool cores, as a --pool-cores list ("17,18,...").  Empty
// (the front stage keeps its own default) when the front stage's options place it, when the host's cores are not
// known, or when a core has no sibling (SMT off: there is no other logical CPU to move to).  `sys_root` is "/sys" or a
// test's copy.
inline std::string front_pool_cores(const std::vector<int>& host_pool_cores, const std::vector<std::string>& front_args,
                                    const std::string& sys_root = "/sys") {
    if (front_arg_given(front_args, "--pool-cores") || host_pool_cores.empty()) return {};
    const std::set<int> host(host_pool_cores.begin(), host_pool_cores.end());
    std::string out;
    for (const int c : host_pool_cores) {
        std::ifstream f(sys_root + "/devices/system/cpu/cpu" + std::to_string(c) + "/topology/thread_siblings_list");
        std::string text;
        if (!f || !std::getline(f, text)) return {};
        int sib = -1;
        for (const int s : parse_cpu_list(text))
            if (s != c && host.count(s) == 0) { sib = s; break; }
        if (sib < 0) return {};
        out += (out.empty() ? "" : ",") + std::to_string(sib);
    }
    return out;
}

} // namespace strata::mixed_split
