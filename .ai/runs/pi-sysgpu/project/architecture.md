# System + GPU Overview — Architecture Specification

**Status:** Implementation-ready design, revision 1.0  
**Target:** Linux, C++20, CMake + Ninja, FTXUI  
**Working project/executable name:** `sysgpu`  
**Date:** 2026-11-20  
**Audience:** AI coding agent and project maintainers

## 1. Implementation contract

Implement a read-only terminal monitor for host CPU, host RAM, NVIDIA GPUs, AMD discrete GPUs and AMD integrated GPUs. It must present all supported devices simultaneously, aggregate dedicated VRAM, and show GPU memory attributed to processes on each device. The reference layout in §3 is the visual target, not a hard-coded hardware configuration.

The words MUST, SHOULD and MAY denote required behavior, recommended behavior and optional behavior respectively. Deliver the CLI-based release first (Phase A). Native GPU APIs are a separate, explicitly specified follow-up (Phase B, §12); do not make Phase A depend on their headers, libraries or hardware. Keep the provider boundary stable across both phases.

### 1.1 Required features

- Real-time FTXUI dashboard, default refresh interval 2 seconds, with responsive keyboard input and terminal resize handling.
- Aggregate host CPU non-idle percentage and RAM used/total/percentage.
- GPU vendor, model, stable session label, GPU utilization, temperature, current power and configured power cap, fan percentage, memory used/total and allocation percentage.
- Dedicated VRAM sum across distinct physical dedicated-memory GPUs, excluding integrated/shared-memory GPUs and unknown memory types.
- GPU process tree grouped by PID, with one child per GPU and vendor-reported VRAM usage; include graphics processes when the vendor exposes them.
- Driver/runtime versions, local timestamp with UTC offset, provider health and stale-data indicators.
- Graceful operation with no GPUs, missing tools, unsupported metrics or ordinary user permissions.
- Headless `--once` and deterministic `--demo` modes for development, unattended runs and tests.

### 1.2 Out of scope

No daemon, root requirement, GPU control, process killing, power/fan/clock changes, remote collection, historical database, network telemetry, web UI, CUDA/HIP kernels, cross-platform support or detailed per-engine scheduling analytics. Intel GPU monitoring is not part of this release. MIG/SR-IOV and AMD partition accounting are not full monitoring targets; they must be detected where exposed and handled conservatively rather than double-counted.

### 1.3 Design defaults selected for this specification

The user did not prescribe the executable name, C++ standard, sampling interval, parser libraries or exact controls. This specification selects `sysgpu`, C++20, CMake 3.24+, two-second refresh, structured-output parsers (pugixml and nlohmann/json), CTest, a read-only design and a two-phase implementation. Use `docs/` consistently despite the `doc/` spelling in the directory notes. License selection is reserved for the owner; do not invent a copyright holder or license grant.

## 2. System architecture

Use a small layered application with constructor injection at I/O boundaries. Avoid frameworks, plugin loaders, dependency-injection containers, shell scripting and vendor code in the UI.

```mermaid
flowchart TD
    MAIN[main / Application] --> UI[FTXUI dashboard + input]
    MAIN --> COORD[Sampling service]
    UI --> STORE[Immutable snapshot store]
    COORD --> STORE
    COORD --> HOST[Linux host provider]
    COORD --> NV[IGpuProvider: NVIDIA]
    COORD --> AMD[IGpuProvider: AMD]
    COORD --> PROC[Linux process resolver]
    HOST --> FS[procfs / sysfs reader]
    PROC --> FS
    NV --> RUN[Bounded command runner]
    AMD --> RUN
    AMD --> FS
    RUN --> TOOLS[nvidia-smi XML / amd-smi JSON]
    NV -. Phase B .-> NVML[NVML]
    AMD -. Phase B .-> AMDSMI[AMD SMI C library]
```

| Component | Responsibility | Must not do |
|---|---|---|
| `Application` | Configuration, composition, lifecycle, exit status | Parse GPU output or calculate metrics |
| `SamplingService` | Schedule independent providers, cache, merge, publish, cancellation | Render FTXUI elements |
| `LinuxSystemProvider` | Read CPU counters and memory information | Launch `top` |
| `IGpuProvider` | Enumerate and sample one vendor; expose capabilities and coverage | Depend on FTXUI |
| `NvidiaCliProvider` | Run/parse NVIDIA XML | Interpret AMD data |
| `AmdCliProvider` | Run/parse AMD JSON and join inventory | Treat GTT as dedicated VRAM |
| `LinuxGpuDiscovery` | PCI/DRM inventory and narrowly scoped sysfs evidence | Assume a device's memory type from capacity |
| `ProcessResolver` | PID identity and display-name lookup from procfs | Identify GPU users from CPU activity |
| `SnapshotAssembler` | Validate joins, labels, aggregate and group | Perform blocking I/O |
| `SnapshotStore` | Thread-safe latest immutable snapshot | Unbounded history |
| `Dashboard` | Render and handle UI events, sorting, scrolling | Execute commands or access procfs |
| `CommandRunner` | Bounded subprocess execution and cleanup | Use shell interpretation |

Data flow: collect → parse → normalize and validate → resolve identities → assemble → publish immutable snapshot → render. Dependencies point from orchestration/UI to core contracts; core contracts know nothing of FTXUI, XML, JSON, NVML or AMD SMI. The renderer and aggregator must be deterministic for fixed inputs.

## 3. Dashboard and interaction

### 3.1 Reference layout (wide terminal)

Illustrative values follow the supplied reference. The dedicated total below is rounded coherently from the displayed row values; production calculations must use unrounded byte counters. Shared pool availability is separate from dedicated VRAM.

```text
SYSTEM + GPU OVERVIEW • 2026-11-19T21:49:13+01:00 • 4 GPU devices • NV 580.178.04 / ROCm 10.1.0
═════════════════════════════════════════════════════════════════════════════════════════════════════
SYSTEM
CPU non-idle:                    0.1%  [........................]
RAM used:      13.4 / 60.5 GiB   22.1%  [=====...................]

GPU MEMORY
Dedicated VRAM allocated: 59.4 / 79.8 GiB  [===============.....] 74%
(Combined allocations, not a single addressable memory pool)

GPU   MODEL                        GPU%  TEMP      POWER    FAN  VRAM USED / TOTAL    VRAM%  MEMORY
──────────────────────────────────────────────────────────────────────────────────────────────────────
NV0   NVIDIA GeForce RTX 4070 ...    0%  42°C     10/285W     0%  14.6 / 16.0 GiB       91%  [===========.]
AMD0  Radeon AI PRO R9700            3%  37°C     14/300W    25%  20.5 / 31.9 GiB       64%  [========....]
AMD1  Radeon AI PRO R9700            3%  36°C     15/300W    25%  24.3 / 31.9 GiB       76%  [=========...]
AMD2  AMD Radeon Graphics            —     —           —      —  0.0 / 30.2 GiB*        0%  shared

GPU PROCESSES (VRAM reported per GPU)
──────────────────────────────────────────────────────────────────────────────────────────────────────
4659    /usr/lib/xorg/Xorg
         └─ NV0      0.00 GiB
462625  strata-vision-
         └─ AMD0     1.30 GiB
462645  strata
         ├─ AMD0    18.50 GiB
         └─ AMD1    23.50 GiB
462651  ...eneous/build-0092-cuda/strata
         └─ NV0     14.55 GiB

* AMD Radeon Graphics: reported shared pool; excluded from dedicated VRAM totals.
q Quit  p Pause  r Refresh  s Sort  ↑↓ Scroll  ? Help      Updated 0.2s ago
```

For this example, `59.4 / 79.8` is about 74.4%. The supplied display says 75% and 79.7 GiB; a real independently rounded source can disagree with a sum of rounded rows. Tests use exact fixture bytes, not arithmetic inferred from formatted numbers. The demo defines its own exact input corresponding approximately to the example and renders the mathematically correct result.

### 3.2 Layout rules

- Header and footer remain visible. The body scrolls vertically with GPU and process sections in the same viewport; the process table is not allowed to push controls off-screen.
- At ≥120 columns show complete GPU table with fixed numeric column widths and elastic model column. At 80–119 columns use a compact table: shorten model, omit memory bar first, then merge power/fan into a secondary detail line if needed. Below 80 columns use stacked GPU cards; below 40 columns show a minimal resize hint and quit control. Never omit device identity or memory type silently.
- Align numeric columns right. Model truncation uses terminal cell width and Unicode-aware ellipsis, not byte count. Process paths use left ellipsis to preserve executable suffix. Allow selected row details to show complete model, PCI address, UUID, process name and metric provenance/age (no wrapping outside viewport).
- Use FTXUI `vbox`, `hbox`, `text`, `separator`, flex and a scrollable/focusable frame; implement a fixed-width ASCII meter for consistent testing. Render empty unavailable bars distinctly (`[------------]`), not as 0% bars. For 24-cell system / 20-cell total / 12-cell GPU bars, fill nearest integer to fraction×width, clamped only for presentation. Color is supplementary: thresholds 80% amber and 95% red for allocation; no temperature danger claims without thresholds verified for the device.
- `--no-color` and `--ascii` must work with UTF-8 and plain terminals respectively; ASCII mode replaces box drawing, degree symbol, bullets and dashes with ASCII equivalents, and sanitizes non-ASCII text if necessary for strict ASCII output.
- A memory value rounded to `0.00 GiB` is not necessarily zero; exact bytes are retained. Missing values use `—` (or `-` in ASCII), stale values have `~` plus age, and unsupported metrics may have explanatory detail. Section labels distinguish unknown, unavailable and verified-empty states.

| Key | Behavior |
|---|---|
| `q`, Esc | Quit; Esc first closes help/details if open |
| `p` | Freeze visible snapshot; sampling continues; footer shows PAUSED; resume displays latest |
| `r` | Request an immediate sample, coalesced with work already running |
| `s` | Cycle GPU order: stable identity, VRAM %, GPU utilization; unknown last, deterministic ties |
| Up/Down, PgUp/PgDn, Home/End | Scroll body; support focus/selection without losing footer |
| Enter | Toggle selected GPU/process details |
| `?` | Toggle help |
| Ctrl-C / SIGTERM | Exit cleanly; stop work and restore terminal where possible |

Process groups are sorted by ascending PID by default, children by stable GPU label order, not dynamic utilization sorting. Preserve selection by identity across updates, not by row number. Empty lists have specific messages: `No GPU processes reported` only when collection coverage allows that conclusion; otherwise `GPU process data unavailable/partial`.

## 4. Repository and build outputs

```text
sysgpu/
├── bin/                           # generated, ignored
│   ├── sysgpu
│   └── sysgpu-test
├── build/                         # generated, ignored (Ninja, FetchContent)
├── docs/
│   ├── README.md
│   ├── architecture.md            # this file
│   └── telemetry-compatibility.md  # tested versions, schemas, units, known gaps
├── example/
│   ├── snapshot_example.cpp
│   └── demo_snapshot.json          # optional human-readable demo example
├── include/sysgpu/
│   ├── application.hpp
│   ├── config.hpp
│   ├── model.hpp
│   ├── provider.hpp
│   ├── command_runner.hpp
│   ├── filesystem.hpp
│   ├── linux_system_provider.hpp
│   ├── linux_gpu_discovery.hpp
│   ├── process_resolver.hpp
│   ├── nvidia_cli_provider.hpp
│   ├── amd_cli_provider.hpp
│   ├── snapshot_assembler.hpp
│   ├── snapshot_store.hpp
│   ├── sampling_service.hpp
│   ├── formatting.hpp
│   └── dashboard.hpp
├── lib/                           # generated archives, ignored
├── spike/
│   ├── ftxui_refresh.cpp
│   ├── inspect_smi_outputs.md
│   ├── nvml_probe.cpp              # Phase B only
│   └── amdsmi_probe.cpp            # Phase B only
├── src/
│   ├── main.cpp
│   ├── application.cpp
│   ├── config.cpp
│   ├── core/                      # model, formatting, assembler, store, service
│   ├── platform/linux/            # command runner, fs, procfs and sysfs providers
│   ├── gpu/nvidia/                # CLI provider and pure XML parser
│   ├── gpu/amd/                   # CLI provider and pure JSON adapters
│   └── ui/                       # dashboard, controls, plain renderer
├── test/
│   ├── CMakeLists.txt
│   ├── test_main.cpp
│   ├── test_cpu_ram.cpp
│   ├── test_nvidia_parser.cpp
│   ├── test_amd_parser.cpp
│   ├── test_aggregation.cpp
│   ├── test_process_resolver.cpp
│   ├── test_command_runner.cpp
│   ├── test_sampling.cpp
│   ├── test_formatting.cpp
│   ├── test_dashboard.cpp
│   └── fixtures/{procfs,sysfs,nvidia,amd,expected}/
├── cmake/Dependencies.cmake
├── CMakeLists.txt
├── CMakePresets.json               # optional convenience presets
├── .gitignore
├── LICENSE                        # only after owner selects license
└── README.md
```

Keep private parser headers beside their implementation. No `utils.hpp` grab bag; use named responsibilities. All code under `namespace sysgpu` (subnamespaces for vendor-specific details). Do not commit binaries, build outputs, downloaded dependencies or live process dumps. Use explicit CMake source lists. `spike/` is not built by default.

## 5. Build system and dependencies

Use GCC 12+ or Clang 15+ with a Linux C++20 standard library, CMake 3.24+, Ninja and Git. No GPU SDK required in Phase A. Only Linux is supported; report a clear configure error on other platforms. Use `Threads::Threads`; `CMAKE_DL_LIBS` is needed only if the native loader uses dynamic symbol resolution. No Boost, CUDA toolkit or HIP compiler dependency.

| Dependency | Initial pinned revision/tag | Purpose |
|---|---|---|
| FTXUI | `v6.1.9` | Terminal DOM, event loop, components |
| cxxopts | `v3.3.1` | Command-line argument parsing |
| nlohmann/json | `v3.12.0` | AMD structured output parser |
| pugixml | `v1.15` | NVIDIA XML parser without external entity resolution |
| Threads | system | Worker/process execution synchronization |
| CTest | bundled with CMake | Test discovery and execution |

The pinned versions are known release tags, not claims about latest versions. Upstream tag references were checked. The two extra parser dependencies are deliberate: do not implement a JSON or XML parser using regex or line splitting. Fetch them all through CMake FetchContent. For stronger reproducibility lock reviewed full commit SHAs (resolve annotated tags to commits), or archive hashes, in a future lock update. Do not auto-upgrade dependencies or use floating branches.

Suggested `cmake/Dependencies.cmake`:

```cmake
include(FetchContent)
set(FTXUI_BUILD_EXAMPLES OFF CACHE BOOL "" FORCE)
set(FTXUI_BUILD_DOCS OFF CACHE BOOL "" FORCE)
set(FTXUI_BUILD_TESTS OFF CACHE BOOL "" FORCE)
set(CXXOPTS_BUILD_EXAMPLES OFF CACHE BOOL "" FORCE)
set(CXXOPTS_BUILD_TESTS OFF CACHE BOOL "" FORCE)
set(JSON_BuildTests OFF CACHE INTERNAL "")
set(PUGIXML_BUILD_TESTS OFF CACHE BOOL "" FORCE)

FetchContent_Declare(ftxui
  GIT_REPOSITORY https://github.com/ArthurSonzogni/FTXUI.git
  GIT_TAG v6.1.9 GIT_SHALLOW TRUE)
FetchContent_Declare(cxxopts
  GIT_REPOSITORY https://github.com/jarro2783/cxxopts.git
  GIT_TAG v3.3.1 GIT_SHALLOW TRUE)
FetchContent_Declare(nlohmann_json
  GIT_REPOSITORY https://github.com/nlohmann/json.git
  GIT_TAG v3.12.0 GIT_SHALLOW TRUE)
FetchContent_Declare(pugixml
  GIT_REPOSITORY https://github.com/zeux/pugixml.git
  GIT_TAG v1.15 GIT_SHALLOW TRUE)
FetchContent_MakeAvailable(ftxui cxxopts nlohmann_json pugixml)
```

Top-level structure (illustrative, expand the source lists to match actual implementation):

```cmake
cmake_minimum_required(VERSION 3.24)
project(sysgpu VERSION 0.1.0 LANGUAGES CXX)
if(NOT CMAKE_SYSTEM_NAME STREQUAL "Linux")
  message(FATAL_ERROR "sysgpu requires Linux")
endif()
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)
include(CTest)
find_package(Threads REQUIRED)
include(cmake/Dependencies.cmake)

# Define sysgpu_core, sysgpu_providers, sysgpu_ui, sysgpu using explicit sources.
# Apply includes, warning flags and output settings to project targets only.
# See target table below. No global compiler flags affecting dependencies.
# add_subdirectory(test) if BUILD_TESTING is enabled.
```

| Target | Kind and dependencies |
|---|---|
| `sysgpu_core` | Static: model/aggregation/formatting/store/service; public Threads if required |
| `sysgpu_providers` | Static: Linux and vendor backends; PUBLIC core, PRIVATE JSON, pugixml, Threads |
| `sysgpu_ui` | Static: FTXUI view and controls; PUBLIC core, PRIVATE FTXUI screen/dom/component (PUBLIC if exposed by a public header) |
| `sysgpu` | Executable: main/application/config; PRIVATE core, providers, ui, `cxxopts::cxxopts` |
| `sysgpu-test` | Test executable: core, providers, ui; CTest registered; no real GPU required |

Use library targets `ftxui::screen`, `ftxui::dom`, `ftxui::component`, `nlohmann_json::nlohmann_json`, `pugixml::pugixml`. Keep FTXUI headers out of public core headers. Use `target_include_directories` with build interface includes. Project targets get `-Wall -Wextra -Wpedantic` on GCC/Clang; do not make dependency warnings fatal. Optional sanitizer and warnings-as-errors toggles affect only project targets.

Output convention: set `RUNTIME_OUTPUT_DIRECTORY` for project executables to `${PROJECT_SOURCE_DIR}/bin` and `ARCHIVE_OUTPUT_DIRECTORY` for project archives to `${PROJECT_SOURCE_DIR}/lib` (cache-overridable for multi-build setups); third-party outputs remain in `build/`. Both directories are generated automatically. Separate debug/release trees must override output directories if used concurrently. Provide `install(TARGETS sysgpu RUNTIME DESTINATION bin)` using standard install conventions.

```bash
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON
cmake --build build
ctest --test-dir build --output-on-failure
./bin/sysgpu --demo
./bin/sysgpu --once
```

First configure requires network or a prepopulated FetchContent cache. Document `FETCHCONTENT_SOURCE_DIR_<NAME>` overrides for offline development. Use local build and tests; no GitHub Actions required. If a workflow is explicitly added in a future task, default to `workflow_dispatch` only and do not run it without explicit permission.

## 6. Configuration and command line

Parse with cxxopts before constructing the interactive terminal. No config file in Phase A. Reject unknown options and invalid values with a concise stderr error and nonzero exit.

| Option | Default | Contract |
|---|---|---|
| `-h, --help` | — | Show help then exit; no probes |
| `--version` | — | Application version then exit |
| `-i, --interval-ms N` | 2000 | Sampling interval, integer 250–60000 ms; warn for CLI interval <1000 ms |
| `--timeout-ms N` | 1500 | Per subprocess deadline, 100–10000 ms; vendor-cycle budget separate |
| `--nvidia-backend cli\|off` | cli | Phase B adds `auto\|native`, see §12 |
| `--amd-backend cli\|off` | cli | Same independent selection |
| `--nvidia-smi PATH` | PATH lookup | Optional explicit executable, no shell expansion |
| `--amd-smi PATH` | PATH lookup | Optional explicit executable, no shell expansion |
| `--once` | false | One collection cycle, plain text stdout, no FTXUI terminal ownership |
| `--demo` | false | Deterministic simulated hardware; no system/SMI reads; compatible with `--once` |
| `--memory-kind BDF=KIND` | none | Repeatable override for a device whose type cannot be established; KIND is `dedicated` or `shared`; validate canonical BDF and reject conflicting overrides; show override provenance |
| `--no-processes` | false | Skip process lookup and AMD process command; do not expose process section; NVIDIA XML may still contain unused process records |
| `--no-color` | false | Disable colors; also respect NO_COLOR environment |
| `--ascii` | false | ASCII-compatible display |
| `--debug` | false | Diagnostic details in UI / noninteractive stderr, never print over active terminal |

Exit codes: 0 on normal exit, help/version and `--once` with at least one valid requested telemetry domain (including partial data); 1 for fatal startup/runtime failure or no valid live domain in `--once`; 2 for argument error. A successfully sampled empty GPU inventory alone is not meaningful live telemetry; valid host CPU/RAM or a GPU metric qualifies. Non-TTY stdout: require/use plain `--once` automatically, never emit interactive escapes. `--once` obtains two CPU samples about 250 ms apart before final output; GPU workers start concurrently. A single failed backend must not prevent available metrics from rendering.

## 7. Normalized domain model

Store quantities in canonical units: bytes (`uint64_t`), watts (`double`), degrees Celsius (`double`), percent on 0–100 scale (`double`), PID (`int32_t` or checked `pid_t`). Convert only at ingestion and format only at view boundaries. Do not use floating GiB for sums. Use monotonic clock for age/timeouts and system clock for display.

Illustrative public declarations; complete them in `model.hpp` and `provider.hpp`:

```cpp
namespace sysgpu {
using Bytes = std::uint64_t;
using MonoTime = std::chrono::steady_clock::time_point;
using WallTime = std::chrono::system_clock::time_point;
enum class Vendor { Nvidia, Amd };
enum class MemoryKind { Dedicated, Shared, Unknown };
enum class Quality { Fresh, Stale, Unsupported, Unavailable, PermissionDenied, Error };
enum class Coverage { Complete, Partial, Unavailable, Disabled };
enum class BackendHealth { Starting, Healthy, Degraded, Missing, Disabled, Error };

template<class T> struct Metric {
  std::optional<T> value;
  Quality quality{Quality::Unavailable};
  std::optional<MonoTime> observed_at;
  std::string source;  // stable source name, diagnostic provenance
};
struct DeviceId {
  Vendor vendor;
  std::string stable_key;  // validated canonical UUID/BDF-derived identity
  auto operator<=>(const DeviceId&) const = default;
};
struct DeviceInfo {
  DeviceId id;
  std::optional<std::string> pci_bdf;
  std::optional<std::string> uuid;
  std::string model;
  std::optional<unsigned> vendor_index; // transient join key only
  MemoryKind memory_kind{MemoryKind::Unknown};
  bool partitioned_or_ambiguous{false};
};
struct MemorySample {
  Metric<Bytes> used, total;
  // For shared devices, record the actual pool kind/semantics separately.
  std::string pool_description;
};
struct GpuSample {
  DeviceInfo device;
  Metric<double> gpu_percent, temperature_c, power_w, power_cap_w, fan_percent;
  MemorySample memory;
};
struct CpuRamSample {
  Metric<double> cpu_non_idle_percent;
  Metric<Bytes> ram_used, ram_total;
};
struct ProcessGpuUsage {
  DeviceId gpu;
  std::int32_t pid;
  std::optional<std::uint64_t> start_ticks; // /proc/<pid>/stat field 22
  std::string reported_name;
  Metric<Bytes> vram_bytes;
  std::string context; // compute, graphics, both, other, unknown
};
struct ProviderStatus {
  Vendor vendor;
  std::string backend, message;
  BackendHealth health;
  Coverage inventory_coverage, metric_coverage, process_coverage;
  std::optional<MonoTime> last_attempt, last_success;
};
struct GpuBatch {
  std::vector<GpuSample> gpus;
  std::vector<ProcessGpuUsage> processes;
  ProviderStatus status;
  std::optional<std::string> driver_version, runtime_version, tool_version;
};
struct SampleRequest {
  MonoTime deadline;
  bool include_processes;
  bool refresh_inventory;
};
class IGpuProvider {
public:
  virtual ~IGpuProvider() = default;
  virtual Vendor vendor() const noexcept = 0;
  virtual GpuBatch sample(const SampleRequest&, std::stop_token) = 0;
};
} // namespace sysgpu
```

`Snapshot` contains host metrics, ordered GPU view records (including display label), grouped processes, derived dedicated-memory aggregate (bytes and completeness), per-vendor statuses, sequence number, wall-clock publication time and monotonic publication time. Published snapshots are immutable (`shared_ptr<const Snapshot>`). Include per-device process coverage in the final model; a global vendor result alone is insufficient when only one device fails. Do not overload an empty vector to mean failure. A successful complete inventory with zero devices is distinct from failed discovery. Health is not equivalent to metric availability.

Metric invariants: Fresh/Stale require a value and observation time; missing states carry no numeric value. Keep last good data only under explicit stale policy (§10). Reject NaN, infinity, negative counters, integer overflow and out-of-domain percentages; exact zero remains valid. Do not conflate a device reading with its configured limit, a temperature sensor location with another, or bandwidth utilization with allocation occupancy. Source and sensor semantics are visible in details.

## 8. Linux host and identity providers

### 8.1 System CPU and RAM — no `top` dependency

Read the first aggregate `cpu` line in `/proc/stat`. The first eight counters are user, nice, system, idle, iowait, irq, softirq, steal; optional trailing guest and guest_nice are already included in earlier counters. For two consecutive samples:

```text
total = user + nice + system + idle + iowait + irq + softirq + steal
non_idle_percent = 100 * (delta_total - delta_idle - delta_iowait) / delta_total
```

iowait is explicitly treated as idle here; this is the application's chosen busy-time convention, not a guarantee of matching every `top` configuration. Do not sum per-CPU lines or double-count guest. First sample is unavailable/warming up. If counters regress (including iowait), total delta is zero, arithmetic overflows or input is malformed, emit unavailable and re-baseline on the next valid sample; do not divide by zero. Extract named fields from `/proc/meminfo`, convert kB to bytes using 1024, and compute `used = MemTotal - MemAvailable`. If missing or inconsistent, show unknown used rather than substitute `MemFree`. Display `100 * used / total`; RAM counts host-visible kernel memory, not cgroup quota. No separate addition of GPU shared allocations to host RAM.

### 8.2 Inventory and stable device labels

Enumerate `/sys/class/drm/card[0-9]+/device` (exact card pattern; exclude connector and render names) and deduplicate canonical PCI device paths. Accept PCI graphics/display/3D entries from `/sys/bus/pci/devices` when DRM inventory is absent, restricting vendor IDs to `0x10de` and `0x1002` and PCI display class; exclude audio, NIC and management functions. Sysfs inventory can supply placeholder rows when a vendor tool is absent, but does not claim usable telemetry or complete visibility into all containers. Omit disabled vendor inventory. Vendor report may contain devices not in DRM; union using strong identifiers only.

Normalize PCI BDF to lowercase `dddd:bb:dd.f`, accepting padded eight-digit domains only when the upper digits are zero; reject malformed fields, never drop meaningful domain bits. Preserve vendor UUID (normalized only according to documented vendor format); reject empty or duplicate UUIDs. Prefer verified physical UUID as a stable key, with canonical physical BDF alias. If UUID unavailable, use BDF; if neither valid, isolate as an explicitly unstable vendor-local identity scoped to enumeration generation, do not merge or count ambiguous duplicates. If a known BDF later gains a UUID, attach as alias without changing the session label. If BDF/UUID disagree, mark ambiguity and do not join by index. Do not conflate physical devices with partition handles or AMD socket handles.

At start assign `NV0`, `NV1`, ... and `AMD0`, `AMD1`, ... in ascending PCI address order within each vendor, UUID fallback. Retain labels during refresh/sort/re-enumeration; newly seen devices get next unused ordinal; retired label not recycled in same session. Vendor indices are transient and only usable against the corresponding current inventory. Default display order is NVIDIA then AMD by numeric session ordinal (not lexicographic `AMD10` before `AMD2`). Expose actual vendor index and UUID/BDF in detail.

### 8.3 Memory classification and aggregation

Classify as Dedicated, Shared or Unknown, with source/evidence. A device with a reported VRAM total is not automatically discrete. In NVIDIA Phase A, use positive validated framebuffer memory on an ordinary physical discrete NVIDIA device and corroborating platform/device evidence where needed; unknown/unified or partitioned devices remain excluded. On AMD, prioritize an explicit integrated/discrete or APU flag from the installed API/tool schema if present and verified. Otherwise use a small documented PCI-device/subsystem classification table backed by verified hardware evidence or the explicit validated `--memory-kind` override (§6); no guessing from model strings, VRAM size or GTT size. Linux KFD topology `simd_count` or `local_mem_size` alone is not a universal integrated/discrete discriminator. If evidence is absent, allow an explicit user override by BDF; do not override verified contrary evidence or ambiguous partition accounting. If still no evidence, classify Unknown; record that the total is incomplete. Supply verified fixture classification for the demo R9700 cards and integrated AMD row; the coding agent must obtain target machine PCI IDs and explicit evidence, not invent them.

AMDGPU `mem_info_vram_used` and `mem_info_vram_total` report the driver's VRAM accounting, not necessarily physical dedicated memory. `mem_info_gtt_used/total` refer to a different pool. Do not substitute GTT into dedicated VRAM. For shared devices, show a clearly named shared pool pair only when both values are documented as comparable for that pool (e.g., verified GTT usage/capacity), never pair VRAM usage with GTT total. If only a carved-out UMA/VRAM aperture is reported, label it accordingly; do not infer total shared GPU capacity from half of RAM. Shared usage may be displayed but excluded from dedicated total.

Aggregate over unique physical GPUs proven Dedicated, non-ambiguous, with a valid matched used/total pair (total > 0 and used <= total). For each pair retain provenance and timestamp. Compute checked sum of used bytes and checked sum of total bytes; percent = 100 × sum_used / sum_total. Do not average device percentages. Missing one side excludes both from aggregate and makes it partial. Stale pairs are excluded from the live aggregate and show separately per-device; mark partial. Unknown classifications or missing requested inventory coverage make the aggregate partial even if other pairs are fresh. If no valid dedicated pair, display unavailable (`No dedicated GPUs` only with complete inventory and known shared-only/empty classification). An intentionally disabled vendor limits scope; disclose disabled coverage. Do not sum physical and logical partition totals or duplicate aliases. If physical accounting cannot be established safely, exclude that device with a partial indicator. Never present the combined sum as a single usable allocation pool.

### 8.4 Process resolution

Use PID supplied by GPU provider as association, validated positive and in range. Attempt `/proc/<pid>/stat` starttime, `/proc/<pid>/exe` via `readlink`, then first NUL-delimited arg from `/proc/<pid>/cmdline`, then `/proc/<pid>/comm`, then vendor-reported name or `<unknown>`. Limit input bytes; never concatenate all arguments, which may contain secrets. Parse `/proc/<pid>/stat` using closing parenthesis of comm to locate remaining fields; check PID and field count. Read starttime before/after resolution; if changed or process exited, do not attach metadata from the wrong process. Resolve once per PID per assembly cycle, cache only by `(pid,start_ticks)` with a bounded lifetime, never PID alone. GPU PID namespaces may not match current `/proc`; keep GPU-reported PID and name, mark unresolved, do not fabricate a mapping.

Group by `(pid,start_ticks)` when known; if unknown, group by PID only within a single snapshot, with the limitation indicated. Preserve one record per `(process identity, device identity)`. If the same GPU/PID is reported as graphics and compute with duplicate memory, merge context flags and keep one value. For conflicting values with no documented additive breakdown, prefer max of valid readings, mark estimate/conflict; never blindly sum overlapping contexts. Different GPU IDs remain separate children. Do not reconcile process sums with device memory used: driver overhead, allocations, shared objects, contexts, and sampling skew can prevent equality. Process information is best effort; partial coverage must be visible.

## 9. Phase A: GPU collection using command-line tools

Both vendor commands are optional runtime dependencies, installed separately by the user. Never install drivers or invoke privileged commands automatically. Resolve executable path at startup; if missing, report it, keep other providers running, and retry discovery periodically. Supply a controlled locale (`LC_ALL=C`, `LANG=C`) to subprocesses without mutating the parent environment. Keep vendor-specific parsing separate from execution; parser entry points accept text and return normalized records plus structured diagnostics. Tests inject a fake runner and an in-memory filesystem.

### 9.1 NVIDIA: XML query

Primary command (one invocation for all visible GPUs):

```bash
nvidia-smi -q -x
```

Use XML rather than the default text table or compute-only CSV process query. The XML query can contain compute and display/graphics contexts, which is necessary for a process such as Xorg. The exact fields and supported contexts vary with driver and hardware; the NVIDIA documentation does not guarantee a fixed NVSMI output across versions [R3]. Treat the XML root `nvidia_smi_log` and GPU record structure as versioned input; parse by child names, not positions. Do not load DTDs or external resources. Retain observed driver version and XML schema family in diagnostics.

| Normalized value | Typical XML path relative to GPU node (verify with fixtures) |
|---|---|
| Identity | `uuid`, `pci/pci_bus_id` or GPU `id` attribute |
| Model | `product_name` |
| GPU busy | `utilization/gpu_util` |
| Temperature | `temperature/gpu_temp` |
| Memory | `fb_memory_usage/used`, `fb_memory_usage/total` (not BAR1 or memory utilization) |
| Fan | `fan_speed` |
| Power | `gpu_power_readings/power_draw` or explicit `average_power_draw` / `instant_power_draw`; older `power_readings` tree |
| Configured cap | Matching tree `current_power_limit` or legacy `power_limit`, with verified semantics; never default/max cap as substitute |
| Processes | `processes/process_info`: `pid`, `type`, `process_name`, `used_memory` |
| Versions | Root `driver_version`; `cuda_version` optional and not shown as ROCm |

Known path aliases must be supported by captured fixtures, not generic recursive search for similarly named nodes. Explicitly verify the power keys for driver 580.178.04 before certifying that version. Record instantaneous vs averaged power in provenance; prefer a consistent documented source if both are available. A present empty valid processes container is an empty result; a missing/unsupported container is unavailable. A malformed process entry makes coverage partial but must not drop unrelated valid GPUs. Unknown XML elements are ignored, unknown root or invalid XML is a failed sample. `N/A`, `Not Supported`, absent nodes and `Insufficient Permissions` map to their metric states. Values with MiB convert using 2^20, watts as W, percentages as percent. Parse numeric strings using a locale-independent parser with full token and suffix validation.

Useful developer cross-checks (not the primary data path):

```bash
nvidia-smi --help-query-gpu
nvidia-smi --query-gpu=index,uuid,pci.bus_id,name,utilization.gpu,temperature.gpu,power.draw,power.limit,fan.speed,memory.used,memory.total,driver_version --format=csv,noheader,nounits
nvidia-smi --query-compute-apps=gpu_uuid,pid,process_name,used_memory --format=csv
```

The last command omits graphics-only processes and must not replace the primary process path if full coverage is expected. Do not introduce a second parser solely as a fallback in Phase A; report unsupported XML metrics instead. Detect MIG mode or virtualization/partition hints from XML and inventory where available; do not sum parent and instance memory. Phase A need not represent per-instance usage; diagnostic and conservative aggregate exclusion are required if scope is unclear.

### 9.2 AMD: JSON queries

Use the documented AMD SMI commands [R4]; no `sudo`, no watch mode, no text-table scraping. An example initial probe sequence:

```bash
amd-smi version
amd-smi list --json
amd-smi static --json
amd-smi metric --json
amd-smi process --json
```

Probe `amd-smi <subcommand> --help` during adapter development and when runtime compatibility is unknown. `version` may be text depending on installed release; parse only unambiguous anchored version fields or display unavailable (do not confuse AMD SMI release, amdgpu driver and ROCm runtime). At startup read inventory, static device metadata and version. Refresh metadata every 30 seconds or on detected inventory changes; metric and process commands run each sampling cycle. `--no-processes` skips process command. Cache version for at least 60 seconds or until tool changes. Prefer all-GPU invocation over spawning per GPU; use per-GPU query only as a documented fallback for a verified adapter with bounded cost.

| Source | Required extraction and behavior |
|---|---|
| `list --json` | Device identifier/index, UUID, BDF; construct per-enumeration mapping. |
| `static --json` | ASIC/market name, explicit memory-type evidence if exposed, static VRAM capacity, configured power cap only if explicitly documented as current; version-related fields where available. |
| `metric --json` | GFX activity, GPU temperature (edge preferred where available, otherwise clearly tagged hotspot), socket/board power and current cap if available, fan percentage and VRAM allocated/total pair. |
| `process --json` | GPU association, PID, process name, per-process VRAM field (e.g. `memory_usage.vram_mem` in supported schema; verify JSON path and units). Do not substitute `mem`, which can include other pools. |
| Linux sysfs | Supplement missing AMD identity and same-pool VRAM counters reads by canonical BDF; optional read-only fallback for unsupported metrics as described in §9.3. |

JSON schemas are not assumed stable. Implement explicit `AmdJsonAdapter` implementations selected by known version and structural signature. In the initial adapter recognize only shapes proven by actual captures or documented samples: top-level arrays or known keyed containers, exact nested field paths, numeric values vs unit-bearing objects/strings. Index must join against the current inventory generation; when inventory changes or a reported index cannot be resolved, skip ambiguous records, force re-discovery and mark coverage partial. Prefer UUID/BDF where present. Do not assume an arbitrary JSON object key is the GPU index; do not recursively search for the first `used`, `temperature` or `power` field. Handle per-device unsupported/null sections, numeric zero, errors and absent lists individually. Unknown schema produces a visible adapter error, not an invented all-zero snapshot. Document supported versions and fixture provenance in `docs/telemetry-compatibility.md`.

AMD memory units require particular attention: API units may differ from CLI text, and some versions display human-readable GB/MB labels without recording the base in the field name. Normalize using the actual schema/version contract (factor for each field); preserve bytes when provided. If the base of a label or bare integer is not verified, mark the field unavailable; never assume all `MB` labels denote MiB. For a target release, cross-check against sysfs byte counters and the API documentation. The per-process VRAM fields may use bytes even when total card VRAM is reported in MB. Percent occupancy always derives from normalized allocation bytes / capacity, not GFX or memory-controller busy percentage.

**Hardware validation work item (required for certification):** collect anonymized outputs of the five commands above from the target mixed machine, including AMD R9700 and integrated Radeon devices, and a NVIDIA XML sample. Retain exact numeric values and keys while redacting sensitive names, UUIDs and paths consistently. Match AMD static/metric/process rows by stable identity. Check memory classification evidence, temperature sensor types, power-cap semantics, and units. The supplied example display is not a raw vendor fixture, so no exact target JSON schema is claimed in this specification.

### 9.3 Narrow Linux fallback

Use an injected filesystem reader; only read from sysfs associated with a resolved AMD BDF. `mem_info_vram_used` + `mem_info_vram_total` can replace a missing pair together, with driver accounting and classification rules in §8.3. For shared pool use `mem_info_gtt_used` + `mem_info_gtt_total` only with explicit `GTT/shared` label. Optional fields: `gpu_busy_percent`, hwmon `temp*_input` + `temp*_label` (millidegrees Celsius), `power*_average`/`power*_input` (microwatts), `power*_cap` (microwatts), and `pwm1`/`pwm1_max` (only if documented for the device; standard PWM scale where applicable). Match hwmon to the correct device; not arbitrary global hwmon index. Do not infer fan percentage from RPM or a guessed max. Never open any writable sysfs attributes for writing. Missing files or EACCES are expected conditions. If `amd-smi` is absent, inventory plus this limited fallback may provide AMD card-level data; process coverage remains unavailable unless a separately implemented, tested provider supports it. No NVIDIA Nouveau fallback is required.

### 9.4 Subprocess infrastructure

```cpp
struct CommandSpec {
  std::filesystem::path executable;
  std::vector<std::string> args; // excludes argv[0]
  std::chrono::milliseconds timeout;
};
struct CommandResult {
  enum class Status { Exited, SpawnFailed, Timeout, Cancelled, OutputLimit, Signaled };
  Status status;
  std::optional<int> exit_code;
  std::string stdout_text, stderr_text;
};
class ICommandRunner {
public:
  virtual ~ICommandRunner() = default;
  virtual CommandResult run(const CommandSpec&, std::stop_token) = 0;
};
```

Use `posix_spawn` plus file actions and process-group attributes, pipes and `poll`; avoid `system`, `popen`, and a custom shell command string. Resolve PATH once with a documented executable search strategy; explicit path is preferred. Use close-on-exec, close unused pipe ends in parent and child, `/dev/null` for stdin, and nonblocking reads on the parent side. Inherit a controlled copy of environment including locale. Read stdout and stderr concurrently to avoid deadlock; preserve separation. Set a new process group for each child; on timeout/cancel send SIGTERM to group, allow at most 150 ms grace, SIGKILL if needed, drain/close descriptors with a bound, and reap leader via `waitpid` (retry EINTR). Only signal verified positive child/group IDs. Handle ECHILD and descendants retaining pipes. Always reap on normal and error paths, use RAII wrappers for descriptors and spawn state. Do not use thread cancellation or detach workers to hide a stuck child.

Bound stdout to 16 MiB, stderr to 256 KiB per command; on breach terminate and mark OutputLimit. Deadline is measured on monotonic clock and includes pipe collection. Poll timeout must be short enough to observe stop requests within 50 ms. Normal nonzero exit is a provider error unless an explicit adapter knows a documented partial-output contract; don't parse arbitrary failed output as successful telemetry. Truncate/sanitize diagnostic excerpts and never render raw ANSI escape sequences, control characters or malicious terminal text. Treat vendor output and process names as untrusted. Use fixed command arguments; no user-supplied arbitrary CLI flags. Unit/integration tests exercise large outputs, nonzero exits, missing executable, timeout, cancellation, signaled children, and descendants holding pipe ends.

## 10. Sampling, concurrency and failure behavior

### 10.1 Independent scheduling

Keep all FTXUI calls that mutate components or render on the UI thread. An orchestration worker (`std::jthread`) and bounded independent provider workers (at most one per vendor plus one for host) collect off the UI thread. A simple implementation can use one long-lived worker per vendor and one host/coordinator worker, with condition variables and stop tokens; no general-purpose thread pool is necessary. Work for the same provider never overlaps; vendor handles and parser caches are worker-owned. Different providers run concurrently, not serially on the UI thread. Avoid per-frame command execution and avoid spawning threads indefinitely. Process resolution belongs on the coordinator or another bounded worker, never the UI thread.

Each vendor service maintains latest result plus per-field observation time. Host updates on its own interval even when an SMI command is hung. A vendor cycle has a budget of `max(interval, 4 * per-command timeout)`; per-command timeout is also capped by remaining budget. Prioritize inventory (if absent/invalid), metrics, processes, then nonessential static/version refresh (initial static data may be required for classification). If the budget expires, mark skipped domain partial or stale, not verified empty. For AMD metrics and processes, run sequentially within its worker initially; cached inventory/static/version usually reduce steady-state to two subprocesses. If a cycle runs longer than the interval, skip missed periods; no backlog or busy loop. Manual refresh coalesces into at most one pending request. Re-probe missing tools or degraded inventory with bounded exponential retry, 2–30 seconds, reset on success. Keep healthy domains on their normal cadence. Process and metric timestamps may differ; never present them as an atomic hardware capture.

### 10.2 Publishing to FTXUI

```mermaid
sequenceDiagram
    participant UI as FTXUI UI thread
    participant C as Sampling coordinator
    participant N as NVIDIA worker
    participant A as AMD worker
    UI->>C: start and request sample
    par independent polls
        C->>N: sample request
        N-->>C: batch + timestamps/status
    and
        C->>A: sample request
        A-->>C: batch + timestamps/status
    end
    C->>C: merge latest + host sample; publish immutable snapshot
    C-->>UI: PostEvent(Event::Custom)
    UI->>UI: read latest snapshot and render
    UI->>C: stop request on quit
    C->>C: cancel/join workers and reap children
```

Use `std::atomic<std::shared_ptr<const Snapshot>>` with acquire/release publication, or a mutex-protected shared pointer. No lock is held during subprocess, filesystem reads, rendering or `PostEvent`. FTXUI 6.1.9 has `ScreenInteractive` and `PostEvent`; use `ScreenInteractive::Fullscreen()`, `Renderer`/`CatchEvent` and `Event::Custom`. Keep a shared lifetime-safe notifier with a pending-event flag to coalesce custom refresh events. After consuming a notification, clear the flag and acquire latest snapshot in an order that cannot lose a racing publication (e.g., clear before loading, producer stores then exchanges flag); check for updates without event flooding. The view reads one snapshot pointer per render. Pause is a UI concern: continue sampling, hold displayed immutable pointer, resume loads latest. For once/demo mode no terminal event posting needed.

Lifecycle: construct dependencies and screen; install coordinated shutdown; start workers; call interactive loop; on quit disable notifier and request stop; after loop joins all workers before screen destruction. Screen must outlive any notifier invocation, including a racing one. Ctrl-C and SIGTERM use FTXUI's documented handling or a `sigaction` handler writing only an async-signal-safe self-pipe, with a normal thread translating it to a quit notification; restore prior handlers. No locks, logging or object destruction in a signal handler. Verify using PTY integration tests; do not claim recovery from SIGKILL or terminal loss. For `--once`, bounded cycle completion replaces screen loop.

### 10.3 Staleness policy

- On success, update exact observations; successful inventory omission removes a retired GPU, but a failed inventory never removes known devices.
- On transient failure, retain prior field/row values marked Stale for up to `max(3 × interval, 10 s)` from observation; after that clear numeric values and process records, keep last-known device identity with unavailable status. Apply age independently of successful updates to other fields. A successful unsupported/permission-denied result clears the affected reading immediately rather than silently keeping an old value.
- A fresh sample older than `max(2 × interval, 4 s)` is displayed stale even if no new worker result arrives; coordinator periodically reevaluates age. Visible timestamps identify last observation, not just screen redraw. Prefix stale rows/values and show an age/status detail. Stale process rows are visibly stale and must not be described as currently running. A successful empty process list replaces cached records at once.
- No stale numeric pair contributes to the live total. Unknown device inventory count is labeled as known/partial count rather than total certainty. Header shows NVIDIA/AMD health independently and actual detected version strings only.

### 10.4 Performance and reliability goals

On a supported four-GPU workstation, aim for key response under 100 ms (95th percentile while mock commands sleep), no cumulative refresh backlog, and stable memory use over a 30-minute run. Default overhead target <1% of one CPU core for application itself excluding child commands on a normally idle host; measure and report child-process overhead separately, not a guarantee for every machine. CLI subprocess overhead motivates Phase B. Phase A quit should finish in approximately one second with cancellable child commands (normal OS scheduling); explicitly test timeout cleanup. Never claim hard deadlines for uninterruptible driver/syscall hangs or a wedged kernel. Bound retained output, cached metadata and process rows. Suggested defensive limits: 256 device records and 100,000 process associations per provider; if truncated mark coverage partial. Sanitize terminal strings and truncate diagnostic lengths before display. The tool operates at caller privileges and makes no network requests at runtime.

## 11. Testing and observability

Use CTest and a small self-contained C++ test harness with hard failures (not `assert` compiled out in Release); optional additional test framework requires approval. Register selectable cases and separate pure tests from subprocess and PTY integration. Use fake filesystem roots, scripted command results and fake clock where timing is important. Temporary executable fixtures for subprocess tests can be C++ helper targets. All routine tests run without root, display or GPU. Do not rely on third-party SMI tools being installed for unit tests.

| Area | Minimum cases |
|---|---|
| CPU/RAM | first sample, 0/100%, iowait handling, guest not double counted, counter reset, overflow, missing MemAvailable, invalid total |
| NVIDIA XML | multiple GPU nodes, Xorg graphics process, compute process, C+G duplicate, N/A, 0% fan, absent metrics, old/new power paths, missing/empty process sections, invalid XML, MIG flag |
| AMD JSON | two discrete + one APU, both numeric/unit-bearing fixtures for supported schema, zero, unsupported/null, per-device failures, reordered indices, unknown schema, incompatible unit, malformed JSON |
| Identity | same model on two BDFs, mixed vendors, padded BDF domain, UUID/BDF aliases, disagreement, hotplug, removal, stable labels, partition exclusion |
| Aggregation | weighted byte ratio, shared-only/no GPUs, unknown class, missing/stale pair, incomplete inventory, 64-bit overflow; no sum of percentages |
| Process resolution | NUL cmdline, paths with spaces/parentheses, permission denied, vanished PID, PID reuse, graphics/compute overlap, one PID across three GPUs, unknown memory |
| Runner | separate streams, both pipes > pipe capacity, timeout, cancellation, output cap, descendant cleanup, nonzero exit, missing executable, no remaining children |
| Sampling | slow/failing provider does not stall host/UI, coalesced refresh, no overlaps, stale expiry, empty replacement, stop and callback lifetime |
| Rendering | deterministic output for demo, wide/compact/card layout, Unicode cell widths, no-color/ASCII, no negative bar widths, empty/partial sections, scroll visible controls |
| Integration | `--demo --once`, no vendor tools, one vendor disabled, bad CLI options, piped output, interactive PTY keyboard/resize/quit and terminal restoration |

Use synthetic demo data with exact deterministic byte values, fixed timestamp/clock under test, and known memory-kind evidence. Suggested sample values: dedicated 16.0, 31.9 and 31.9 GiB totals and 14.6, 20.5, 24.3 GiB used, converted once to nearest integer byte in fixture generation; shared 30.2 GiB as a labeled synthetic shared pool. Dedicated sum at presentation is 59.4 / 79.8 GiB, 74%. Verify 4 devices, shared exclusion, grouping PID 462645 under AMD0 and AMD1, Xorg graphics entry, and no fictional connection between process sum and GPU total. Snapshot golden outputs for at least terminal widths 120, 90 and 60; prefer structural assertions for escape sequences rather than snapshotting ANSI styling. Add deterministic test for a nonzero allocation that rounds to 0.00 GiB.

Document manual hardware checks:

```bash
nvidia-smi -q -x
amd-smi version
amd-smi list --json
amd-smi static --json
amd-smi metric --json
amd-smi process --json
./bin/sysgpu --once
./bin/sysgpu --interval-ms 2000
```

Compare exact identities, memory units, driver versions and per-process associations to vendor data collected near the same time. Sensor changes between invocations are expected; record sampling skew. Check that ordinary non-root access works where vendor permissions permit. Document unsupported cases rather than enabling root. Test CPU/GPU workloads, inactive GPUs, no GPU tools, one slow tool, SIGINT and rapid resizes. Inspect process/zombie counts and file descriptors during repeated samples. Optional sanitizer build uses separate output locations; run ASan/UBSan, and a separate TSan build if dependencies permit. Do not claim tests passed unless actually executed.

Diagnostics: include backend, operation, device identity if known, error class, exit code and short sanitized message, last success age, command latency, skipped cycles and sample counts. Keep a bounded ring (e.g. 128 entries) for detail screen/debug output; rate-limit repeats. No default disk logging of process names, memory readings or full CLI output. Errors before screen setup go to stderr; interactive errors stay in application UI. Never emit raw XML/JSON to active terminal.

## 12. Phase B: replace SMI executables with native C/C++ backends

### 12.1 Objective and migration boundary

Replace command execution and XML/JSON parsing with direct calls into NVIDIA Management Library (NVML) and AMD SMI (C API callable from C++). These are management APIs, not CUDA/HIP compute APIs. The monitor still uses the same normalized model, `IGpuProvider`, snapshot store, process resolution, aggregation, scheduling and FTXUI dashboard. Never implement a user-space GPU driver or issue undocumented device ioctls. Continue to rely on the installed kernel and vendor drivers.

```mermaid
flowchart LR
    S[SamplingService] --> F[Provider factory]
    F --> NC[NvidiaCliProvider]
    F --> NN[NvidiaNvmlProvider]
    F --> AC[AmdCliProvider]
    F --> AN[AmdNativeProvider]
    NC --> NCLI[nvidia-smi]
    AC --> ACLI[amd-smi]
    NN --> NVML[libnvidia-ml.so.1]
    AN --> AMDSMI[libamd_smi.so]
    AC --> L[Linux sysfs]
    AN --> L
```

New files (no vendor headers in public core interfaces):

```text
include/sysgpu/nvidia_nvml_provider.hpp
include/sysgpu/amd_native_provider.hpp
src/gpu/nvidia/nvidia_nvml_provider.cpp
src/gpu/nvidia/nvml_library.cpp
src/gpu/amd/amd_native_provider.cpp
src/gpu/amd/amdsmi_library.cpp
src/gpu/provider_factory.cpp
cmake/NativeGpu.cmake
spike/nvml_probe.cpp
spike/amdsmi_probe.cpp
test/test_native_provider_contract.cpp
```

### 12.2 Native NVIDIA using NVML

Header: `nvml.h`, runtime library: `libnvidia-ml.so.1` on typical Linux installations. Use the supported versioned API from the headers matching the target driver; the NVML device-query reference [R5] is the authoritative API contract. An installed NVIDIA driver provides NVML at runtime, while development headers may be packaged separately. Do not ship driver libraries or assume a CUDA toolkit is available. Acquire headers from the official SDK or distribution package.

Use RAII `NvmlSession`: load library, resolve required exact symbols, call `nvmlInit_v2()`, enumerate devices, and call `nvmlShutdown()` once after successful init and all calls complete; then release the library. Use the same worker for the lifetime of the session. Treat handles as opaque; reacquire after device loss, driver restart or re-enumeration. No native calls from render code.

| Metric | NVML API candidate | Conversion / notes |
|---|---|---|
| Inventory | `nvmlDeviceGetCount_v2`, `nvmlDeviceGetHandleByIndex_v2` | Physical enumeration; handle errors per device |
| UUID, PCI | `nvmlDeviceGetUUID`, `nvmlDeviceGetPciInfo_v3` | Stable identity; confirm struct version |
| Name | `nvmlDeviceGetName` | Bounded buffers; sanitize |
| Driver | `nvmlSystemGetDriverVersion` | Actual driver version |
| GPU utilization | `nvmlDeviceGetUtilizationRates` | `gpu`, not `memory` |
| Temperature | `nvmlDeviceGetTemperature` | `NVML_TEMPERATURE_GPU`, °C |
| Power | `nvmlDeviceGetPowerUsage` | mW / 1000; actual averaging semantics vary by architecture |
| Configured cap | `nvmlDeviceGetPowerManagementLimit` | mW / 1000; distinguish enforced/default/max limits |
| Fan | `nvmlDeviceGetFanSpeed` | Percent of intended maximum; documented device/API semantics |
| Dedicated memory | `nvmlDeviceGetMemoryInfo` | `used`, `total`, bytes; use versioned v2 only after checking reserved-memory semantics against CLI |
| Compute processes | `nvmlDeviceGetComputeRunningProcesses_v3` | PID + used GPU memory |
| Graphics processes | `nvmlDeviceGetGraphicsRunningProcesses_v3` | Required when supported for Xorg/display workloads |
| Partition status | `nvmlDeviceGetMigMode` and applicable virtualization queries | Conservative physical-level scope; no instance sum |

For process queries, request count with null buffer as specified by API, allocate a bounded vector of the correct ABI struct, call again, handle `NVML_ERROR_INSUFFICIENT_SIZE` by resizing and retrying up to three times; inventory/process races are expected. Distinguish successful zero processes, permission denial and unsupported query. Recognize `NVML_VALUE_NOT_AVAILABLE` and other documented unavailable sentinels before conversion. Merge compute and graphics records by GPU/PID using §8.4; if one process source fails, coverage is partial. Do not count MIG instances as extra physical devices. If the API returns memory for a physical device under MIG and you cannot establish matching accounting scope, follow §8.3.

Translate `NVML_ERROR_NOT_SUPPORTED`, `NVML_ERROR_NO_PERMISSION`, `NVML_ERROR_GPU_IS_LOST`, missing symbols, driver/library mismatch and other failures into normalized health/quality. One metric's NOT_SUPPORTED is not provider failure. Resolve versioned symbols deliberately: `decltype(&nvmlDeviceGetMemoryInfo)` can help with function pointer type safety, but account for header macro aliases and load the actual exported symbol name. Do not call unversioned symbols with newer struct layouts by guessing compatibility. Keep NVML helper/probe small and verify actual compilation and output against the target NVIDIA driver before integrating. For samples, initialize structs and check each return status rather than trusting zero-initialized output.

### 12.3 Native AMD using AMD SMI

Header: `<amd_smi/amdsmi.h>`, library: `libamd_smi.so` (installed ROCm/AMD SMI or distribution package; confirm SONAME). AMD SMI is preferred over legacy ROCm SMI (`librocm_smi64.so`). Use the AMD SMI C/C++ documentation for the target installed release [R6–R8]. AMD CLI is itself a client of AMD SMI; native calls avoid launching its Python wrapper and parsing formatted data.

RAII `AmdSmiSession`: initialize with `amdsmi_init(AMDSMI_INIT_AMD_GPUS)` if this flag exists in the installed release, otherwise its documented GPU-only equivalent. Query socket count/handles with `amdsmi_get_socket_handles`, then processor handles using `amdsmi_get_processor_handles` or `amdsmi_get_processor_handles_by_type` on newer releases, selecting AMD GPU type only. An APU socket may also contain CPU processors. Deduplicate physical GPUs by BDF/UUID; do not equate socket ID with GPU index. Call `amdsmi_shut_down()` after all queries stop. Size-query and bounded retry rules apply to socket and processor enumerations too.

| Metric | AMD SMI API candidate | Normalization / note |
|---|---|---|
| PCI identity | `amdsmi_get_gpu_device_bdf` | Decode documented BDF union/structure; canonicalize |
| UUID | `amdsmi_get_gpu_device_uuid` where available | Check signature/version and uniqueness |
| Model / ASIC | `amdsmi_get_gpu_asic_info` | Choose documented market/product name field |
| Driver | `amdsmi_get_gpu_driver_info` | Do not confuse driver, AMD SMI and ROCm versions |
| GPU busy | `amdsmi_get_gpu_activity` | GFX activity; reject sentinel (e.g. 0xFFFF in relevant releases) |
| Temperature | `amdsmi_get_temp_metric` | Edge/current where supported; hotspot fallback labeled; verify scaling for installed version |
| Actual power | `amdsmi_get_power_info` | Use documented current/average socket power field and units |
| Power cap | `amdsmi_get_power_cap_info` | Current configured cap; verify sensor index and units, not maximum supported cap |
| Fan | `amdsmi_get_gpu_fan_speed`, `amdsmi_get_gpu_fan_speed_max` | `100 × speed/max`, max > 0; use the documented maximum if API unavailable for a known legacy device |
| Memory | `amdsmi_get_gpu_memory_usage`, `amdsmi_get_gpu_memory_total` | Same `AMDSMI_MEM_TYPE_VRAM` pool; verify byte units against headers/implementation/sysfs |
| Alternative VRAM | `amdsmi_get_gpu_vram_usage` | Coarser MB fields; convert only with verified scale |
| Processes | `amdsmi_get_gpu_process_list` | Use process VRAM member, not total memory or GTT; verify struct and byte units |
| Memory type | Documented APU/integrated evidence, otherwise §8.3 | Never assume successful VRAM query proves dGPU |

Use the installed headers as source of truth for function names, parameters, struct layout, initialization flags, return statuses and units. The table identifies the implementation direction and known APIs, not a substitute for a compiled compatibility adapter. AMD SMI releases may change struct fields, units and availability. `amdsmi_get_gpu_process_list` supports a size-discovery call followed by caller-allocated storage in relevant versions; handle `AMDSMI_STATUS_OUT_OF_RESOURCES` and count changes with at most three retries and a bounded allocation. Separate unknown VRAM from reported zero and process visibility from lack of processes. For versions exposing `memory_usage.vram_mem` (or equivalent native struct member), retain bytes; older versions with only total process memory cannot populate `vram_bytes` correctly. Do not guess per-process VRAM. Respect the documented minimum sampling interval where a particular API needs deltas.

Translate success, NOT_SUPPORTED, NO_PERM/permission-related statuses, out-of-resources, initialization failures and device loss into the shared domain model. Use `amdsmi_status_code_to_string` only when supported and with its documented signature; sanitize returned messages. API call success may still include unsupported-value sentinels. Do not hardcode one sentinel across all fields. Native AMD integrated GPU support depends on driver/ASIC; keep read-only sysfs fallback by BDF. Use explicit GTT/shared pool semantics and no double counting. Driver/library release mismatch is degraded availability, not reason to install or modify system packages automatically.

ROCm version label: use an authoritative version query if provided by the installed library/package metadata. If no runtime version is obtainable without executing external commands in strict native mode, omit the ROCm version or show `ROCm —`; expose AMD SMI library and amdgpu versions separately. Do not call `amd-smi version` in native mode just to populate the header.

### 12.4 Optional native alternatives below AMD SMI

If native AMD SMI lacks specific metrics, reuse the Linux sysfs collector (§9.3). A future optional read-only `libdrm_amdgpu` adapter may query documented GPU information and memory data, including integrated flags where supported. Its render-node mapping must be verified by BDF; an integrated device flag from a documented driver query is stronger evidence than capacity heuristics. Do not require ROCm/HIP compute access solely to classify basic DRM devices.

For GPU processes, Linux DRM fdinfo (`/proc/<pid>/fdinfo/<fd>`) is a possible supplementary collector [R11]. It must understand `drm-pdev`, `drm-client-id` and driver-reported memory-region keys. Deduplicate repeated descriptors referring to the same DRM client, respect permissions and limit PID/fd scans. Shared clients across processes and memory-accounting semantics make exact per-PID attribution uncertain; never label fdinfo-derived estimates as authoritative vendor VRAM or add them to vendor process bytes. This fallback is optional, deferred until there is a demonstrated target gap. NVIDIA proprietary driver fdinfo coverage is not assumed. Do not use `fuser` or `lsof` as a VRAM measurement.

### 12.5 Native build and runtime selection

Phase B adds `SYSGPU_WITH_NVML` and `SYSGPU_WITH_AMDSMI` (default OFF initially; independent options). An enabled option with missing development headers fails configuration with installation guidance, not silently disables the requested target. A normal Phase A/default build remains SDK-free. Native source files and include paths are added only for enabled targets, and compile definitions communicate provider availability to the factory. Use CMake `find_path` for `nvml.h` and `amd_smi/amdsmi.h`, with configurable SDK roots (e.g. `/opt/rocm/include`); prefer documented package configs if provided. `find_library` is appropriate for smoke probes/direct-link builds. Never silently select a stub NVIDIA library as production runtime. Native APIs are system-managed dependencies, not fetched/built as part of FTXUI dependency setup.

Preferred production architecture: compile against a supported vendor header with a small internal function-pointer wrapper; at runtime load `libnvidia-ml.so.1` or the compatible AMD SMI SONAME using `dlopen(..., RTLD_NOW | RTLD_LOCAL)` and `dlsym`; link `${CMAKE_DL_LIBS}`. For AMD SMI require a tested ABI/major version before invoking struct-taking symbols. Maintain an explicit allowlist per compiled adapter, do not probe arbitrary mismatched versions by calling them. If no reliable version check or stable ABI exists for a chosen AMD release, use a separately built version-matched helper with direct linkage and check its availability instead; do not risk crash from undefined ABI. Expose explicit library path overrides as advanced options only if requested. Avoid current-directory/untrusted library search paths. Close libraries only after all handles, calls and worker threads are released. Runtime loading permits the same executable to start on hosts without either vendor runtime, provided it was built with the selected loader adapters. Direct linking both vendor libraries into the main executable is unsuitable for graceful absent-library fallback because the ELF loader can fail before `main`.

```bash
cmake -S . -B build-native -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSYSGPU_WITH_NVML=ON -DSYSGPU_WITH_AMDSMI=ON \
  -DBUILD_TESTING=ON
cmake --build build-native
ctest --test-dir build-native --output-on-failure
./bin/sysgpu --nvidia-backend native --amd-backend native --once
```

Use separate artifact output directories when building Phase A and Phase B side-by-side. The build commands assume appropriate headers and vendor libraries are installed; exact distro package names are environment-specific.

Backend selection remains independent for each vendor:

| Selection | Behavior |
|---|---|
| `cli` | Force CLI provider; no native load for this vendor |
| `native` | Force native backend; no invocation of SMI executable; if unsupported show diagnostic and keep other telemetry |
| `auto` | Try compiled native provider, then CLI if native is absent, cannot initialize or encounters sustained backend-level failure |
| `off` | No probing or sampling this vendor |

Phase B initially preserves default `cli`. Make `auto` default only after parity certification and owner approval. In auto, pin one active backend per vendor generation; don't alternate each field or sum results from both. On backend-level loss, retry with backoff and switch after a documented threshold (e.g. three failed cycles). No fallback on a single unsupported sensor. Retain labels by physical identity, mark transition and discard incompatible old field/provenance caches. Strict `native` mode never silently runs CLI. Tests assert this via fake command runner invocation count.

### 12.6 Blocking native calls and failure isolation

Unlike a subprocess, a foreign library call cannot safely be killed or forcibly interrupted from a C++ thread. Do not call `pthread_cancel`, unload a library with running code, or detach a hung worker. The worker design protects UI responsiveness but in-process native shutdown cannot guarantee a hard timeout on a hung driver. Document this limitation explicitly.

If bounded shutdown is mandatory, build a native helper executable (`sysgpu-native-nvidia` / `sysgpu-native-amd`) that links the vendor library and implements a versioned, length-bounded snapshot IPC protocol over pipes or Unix socket. Keep one persistent helper per vendor, use no shell, include request ID/status/timestamps/units in responses, validate lengths and reuse subprocess deadlines and group cleanup. Terminate/restart a wedged helper. The main UI never needs to load that vendor SDK. This remains native C/C++ collection; the helpers replace vendor CLI tools and avoid repeated startup and formatting overhead. A kernel-blocked uninterruptible process can defeat even SIGKILL until the kernel returns. Phase B can initially ship in-process collection with this limitation reported, unless strict shutdown is an acceptance requirement.

### 12.7 Migration sequence and native parity tests

1. Finish Phase A with normalized snapshot contracts and captured fixtures on supported hardware.
2. Build `nvml_probe.cpp` and `amdsmi_probe.cpp` separately with the installed headers; record library version, symbols, fields, units, supported device/metric and permission matrix in compatibility docs.
3. Implement NVML adapter behind `IGpuProvider`, run mock ABI-wrapper tests with fake return codes, sentinels, size races, lost devices and unavailable library. Add native initialization/shutdown lifecycle tests.
4. Implement AMD SMI adapter, explicit per-release normalizers, and same mock tests including APU and shared vs dedicated classification. Reuse sysfs/identity/process resolver components unchanged.
5. Compare CLI and native readings on the same BDFs, close timestamps, idle and under workload. Exact identity and memory-kind classification must match; VRAM counters compare allowing documented CLI precision rounding and allocation changes; temperatures/power/utilization may differ with sampling window. Verify process association including Xorg and multi-GPU allocations; distinguish incomplete coverage. Use no arbitrary tolerance to hide unit conversion errors.
6. Measure application and subprocess CPU overhead, memory, sample duration, UI responsiveness and shutdown behavior. Verify native forced mode runs with vendor executables removed from PATH and auto mode fallback works when native runtime is absent. Only then recommend native preference.

Phase B acceptance: no changes required in UI business logic, equivalent supported metrics in canonical units, stable labels when backend changes, explicit diagnostics for unsupported fields, no `nvidia-smi` or `amd-smi` subprocess in forced native mode, no mandatory GPU runtime at startup of a CLI-only build, and real target driver parity documented. Native API availability and exact ABI compatibility must be measured; this document does not claim they have already been compiled or tested on the supplied hardware.

## 13. Delivery plan for the coding agent

Implement in incremental local milestones. Keep the project compiling and all implemented tests passing after each milestone. Do not attempt native Phase B before Phase A is accepted.

| Milestone | Tasks | Definition of done |
|---|---|---|
| A0: Scaffold | CMake FetchContent, directory convention, targets, cxxopts, README | Local configure/build/CTest; help works without any GPU |
| A1: Domain + host | Metric model, procfs, stable ID contracts, aggregate, formatting, demo fixtures | Unit tests cover missing data, exact units and shared exclusion |
| A2: Command runner | Spawn/poll/deadline/cancel, fake runner, cleanup tests | Real local subprocess tests pass; no shell or zombie leak |
| A3: NVIDIA | XML parser, inventory, process coverage, error handling | Valid fixture includes graphics and compute; target XML validation if available |
| A4: AMD | JSON adapters, sysfs discovery/fallback, classification, process resolver | Verified fixture joins stable device identities; target units/keys recorded |
| A5: FTXUI | Snapshot store, workers, responsive layout, interaction, pause, once/demo | PTY and golden fixture tests; responsive on slow backend |
| A6: Release | Documentation, compatibility matrix, packaging via install target, local checks | Phase A acceptance checklist complete; hardware gaps disclosed |
| B1–B3: Native | Probes, NVML and AMD SMI adapters, factory, parity and optional helper isolation | §12 acceptance satisfied, separately scoped work |

Required Phase A deliverables: source tree, top-level CMake, deterministic dependencies, functioning binary, CTest suite and fixtures, README with build/run/controls/dependencies, `docs/architecture.md`, `docs/telemetry-compatibility.md` with tested versions/known limitations, and a short implementation summary of local validation. Keep debug spikes isolated. Do not create workflows or modify external repositories as part of this specification; the owner must identify any destination and authorize future writes.

## 14. Acceptance checklist and outstanding validation

- [ ] Build on Linux with CMake + Ninja using FetchContent for FTXUI/cxxopts; no vendor development SDK in Phase A.
- [ ] Run `--help`, `--version`, `--demo --once`, `--once`, normal interactive mode; no root required by application.
- [ ] Four-device fixture shows NVIDIA, two discrete AMD and one shared AMD row; dynamic hardware counts not hard-coded.
- [ ] Dedicated memory sums exact bytes, excludes shared/unknown/ambiguous devices, shows completeness and correct percentage.
- [ ] CPU uses delta counters, RAM uses MemAvailable, unsupported and zero are distinct.
- [ ] GPU process tree includes graphics when available and PID with multiple GPU children; no cross-device or overlapping-context double-counting.
- [ ] Mixed-vendor and CPU-only machines work independently of vendor tool failures.
- [ ] Inactive GPUs, missing metrics, permission failures, bad schema, hotplug and stale data visibly diagnosed.
- [ ] UI remains responsive during subprocess waits; resize, scroll, pause and quit work; child cleanup and terminal restoration tested.
- [ ] No hard-coded version, driver, GPU count, data, device names or paths outside demo fixtures.
- [ ] Tests are hardware-independent by default; captured raw outputs validate supported adapters and actual units.
- [ ] Phase B is separately implementable without changing core model or rendering contracts.

Outstanding inputs: raw outputs from target NVIDIA and AMD tools, exact target PCI device/subsystem IDs or authoritative integrated/discrete evidence, native headers/libraries and ABI versions, owner-selected license. These do not block scaffolding, fixture tests or CLI architecture implementation. They do block a defensible claim of full physical hardware compatibility and native parity. Provide an explicit coverage matrix rather than marking unverified support as passed. The specification is not itself application source code and no application build or hardware test was performed while authoring it.

## 15. Upstream references

Official references for implementation; use the installed release's documentation rather than blindly following the newest branch. The initial dependency tags and central vendor/kernel references were checked on 2026-11-20. API/CLI field tables above are implementation-oriented summaries and must be validated against captured target output and headers.

- **[R1] FTXUI:** <https://github.com/ArthurSonzogni/FTXUI/tree/v6.1.9> (pinned tag; commit `5cfed50702f52d51c1b189b5f97f8beaf5eaa2a6`), <https://arthursonzogni.github.io/FTXUI/>.
- **[R2] cxxopts:** <https://github.com/jarro2783/cxxopts/tree/v3.3.1> (pinned tag; commit `44380e5a44706ab7347f400698c703eb2a196202`).
- **[R3] NVIDIA SMI:** <https://docs.nvidia.com/deploy/nvidia-smi/>.
- **[R4] AMD SMI CLI (ROCm 10.1.0 documentation path):** <https://rocm.docs.amd.com/projects/amdsmi/en/docs-10.1.0/how-to/amdsmi-cli-tool.html>.
- **[R5] NVML device queries:** <https://docs.nvidia.com/deploy/nvml-api/latest/api/group__nvmlDeviceQueries.html>.
- **[R6] AMD SMI C/C++ API:** <https://rocm.docs.amd.com/projects/amdsmi/en/docs-10.1.0/reference/amdsmi-cpp-api/functions.html>.
- **[R7] AMD SMI library headers/source:** <https://github.com/ROCm/amdsmi>.
- **[R8] AMD SMI Python API (useful for relating CLI fields to native units):** <https://rocm.docs.amd.com/projects/amdsmi/en/docs-10.1.0/reference/amdsmi-py-api.html>.
- **[R9] Linux procfs:** <https://docs.kernel.org/6.1/filesystems/proc.html>.
- **[R10] AMDGPU sysfs memory accounting:** <https://docs.kernel.org/gpu/amdgpu/driver-misc.html>.
- **[R11] Linux DRM client usage stats:** <https://docs.kernel.org/gpu/drm-usage-stats.html>.
- **[R12] JSON library:** <https://github.com/nlohmann/json/tree/v3.12.0>.
- **[R13] XML library:** <https://github.com/zeux/pugixml/tree/v1.15>.
- **[R14] CMake FetchContent:** <https://cmake.org/cmake/help/latest/module/FetchContent.html>.
