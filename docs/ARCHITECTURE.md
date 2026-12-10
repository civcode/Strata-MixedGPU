# Architecture of the mixed split

This page describes how the mixed split works inside Strata: what it reuses, what it adds and how prompt processing
and speculative decoding stay pipelined across two GPU vendors. For an overview in plain words, see the
[README](../README.md); for setting it up, [MIXED_SPLIT.md](MIXED_SPLIT.md). The full list of changes to vanilla files
and the reason for each is in [.ai/DIVERGENCE.md](../.ai/DIVERGENCE.md); the design of the link between the two
processes is in [.ai/SEAM.md](../.ai/SEAM.md).

## Native heterogeneous GPU inference

Mixed Split extends Strata's existing inference architecture with three core capabilities:

- **Heterogeneous layer splitting.** Distribute a single model across NVIDIA and AMD GPUs using their native CUDA and
  HIP backends.
- **Pipelined prefill.** Overlap prompt processing across GPU vendors using shared, double-buffered activation memory.
- **Pipelined MTP speculative decoding.** Preserve Strata's native speculative decoding pipeline, including
  overlapping verification windows, distributed session state and speculative rollback.

Mixed Split focuses on CUDA/HIP interoperability while reusing vanilla Strata's inference algorithms, GPU kernels and
generation logic wherever possible.

## Vanilla Strata wherever possible

Vanilla Strata already splits a model across GPUs of one make. Each GPU runs a stage of layers, and a stage hands its
activations to the next through **mapped pinned host memory**, with a ready flag the next GPU waits on. The mixed split
keeps that design and moves one boundary of it between two processes: a CUDA process for the NVIDIA card and the
ordinary HIP Strata process for the AMD cards. What crosses the boundary is exactly what vanilla already puts in host
memory between its stages, now in a shared memory mapping that both processes see.

```mermaid
flowchart TB

    subgraph VANILLA["Vanilla Strata — Native Layer Split"]
        direction LR

        V0["GPU 0<br/>Verifier / Prefill"]
        VB["Mapped Pinned<br/>Host Memory"]
        V1["GPU 1<br/>Verifier / Prefill"]
        VB2["Mapped Pinned<br/>Host Memory"]
        V2["GPU 2<br/>Verifier / Prefill<br/>+ Output Head"]

        V0 ==> VB ==> V1 ==> VB2 ==> V2
    end

    subgraph MIXED["Strata Mixed Split — n × NVIDIA + m × AMD"]
        direction LR

        subgraph CPROC["CUDA Process"]
            C0["NVIDIA GPUs 1 … n<br/>Vanilla Verifier / Prefill<br/>(n > 1: planned)"]
        end

        subgraph SEAM["Mixed Split Seam"]
            MB["Shared memfd Mapping<br/>Pinned Host Memory"]
            ML["FrontLink<br/>Control Protocol"]
        end

        subgraph HPROC["HIP Process"]
            H0["AMD GPU 1<br/>Vanilla Verifier / Prefill"]
            H1["AMD GPU m<br/>Vanilla Verifier / Prefill"]
            HH["Output Head<br/>on the last AMD GPU"]
            HOST["Vanilla Generation Loop"]

            H0 ==>|"vanilla layer split"| H1 --> HH
            HH --> HOST
        end

        C0 ==> MB ==> H0
        C0 <-.-> ML
        ML <-.-> HOST
    end

    VANILLA ~~~ MIXED

    classDef vanilla fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef mixed fill:#ede9fe,stroke:#7c3aed,color:#3b0764
    classDef cuda fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef hip fill:#fee2e2,stroke:#dc2626,color:#450a0a
    classDef memory fill:#fef3c7,stroke:#d97706,color:#78350f

    class V0,V1,V2,HH,HOST vanilla
    class C0 cuda
    class H0,H1 hip
    class ML mixed
    class VB,VB2,MB memory
```

The HIP process is the host: it runs vanilla's generation loop, output head, sampler, MTP drafter, prompt and
conversation caches and the serving API, all unchanged. The CUDA process is a **front stage**: a vanilla Strata engine
started for the first layers only, driven over a small control protocol (FrontLink) instead of the serving API.

| Reused from vanilla Strata, unchanged | Added by the mixed split |
| --- | --- |
| GPU kernels (CUDA and HIP), weights and expert caches | The front-stage worker process and its launcher |
| Verifier, prefill, layer-split stages and their hand-off format | A shared memfd region for activations and ready flags |
| Generation loop, sampling, MTP speculative decoding, pipelined windows | FrontLink: a control protocol for windows, prompt chunks and session operations |
| Prompt cache, conversation snapshots, parking and restore | Mirroring of session operations on the front stage |
| Server, OpenAI- and Anthropic-compatible API, setup | `--front-exe` / `--front-layers` options and a setup choice |

In numbers: the seam library is about 1,700 lines (`mixed_split/`). The hooks in vanilla's engine are 1,537 added
lines in 7 files, none deleted, and every one is inside `#if defined(STRATA_MIXED_SPLIT)`. Built without that option,
the engine is vanilla 0.2.15; [`mixed_split/tools/check_off_is_vanilla.py`](../mixed_split/tools/check_off_is_vanilla.py) checks this without a GPU. The full list
of changes and the reasons for them: [.ai/DIVERGENCE.md](../.ai/DIVERGENCE.md).

## Two builds, two processes

The mixed split runs two engines built from the same source: a HIP build on the AMD cards and a CUDA build on the
NVIDIA card, each in its own process. This is a design decision, not a limitation to work around later:

- **Vanilla builds one backend at a time.** Strata's CMake refuses `STRATA_ENABLE_CUDA` and `STRATA_ENABLE_HIP`
  together. The kernels, the graph capture and the memory handling are compiled for one GPU runtime per binary.
  Putting both into one program would mean changing vanilla's build and engine throughout, which the mixed split
  avoids on purpose.
- **Each runtime stays alone in its process.** The CUDA and HIP runtimes, their drivers, streams and memory
  registrations never share an address space, so neither can disturb the other.
- **Each side stays vanilla.** The HIP process is the ordinary Strata engine with its generation loop, head, caches
  and server; the CUDA process is the same engine started for the first layers only. The mixed split adds the link
  between them, not a second way of running a model.
- **The seam is where vanilla already has one.** A layer split already hands activations between stages through
  pinned host memory; between two processes that memory is a shared mapping, and a small control protocol replaces
  the in-process calls.

The two builds must come from the same commit; `mixed_split/tools/check_launch.py` checks that before a start, and
setup builds both together. The commands for a manual build are in
[MIXED_SPLIT.md](MIXED_SPLIT.md#build-by-hand).

## Pipelined prefill

A long prompt is read in chunks. While the AMD cards process chunk *c*, the NVIDIA card already computes chunk *c+1*
into the second of two shared row buffers, so the two sides work at the same time. Vanilla's chunk plan is unchanged;
nothing is read ahead past a checkpoint.

```mermaid
sequenceDiagram
    participant N as NVIDIA GPU (CUDA process)
    participant B as Shared rows (buffers A and B)
    participant A as AMD GPUs (HIP process)
    N->>B: chunk 1 into buffer A
    par
        B->>A: AMD GPUs read chunk 1 from buffer A
    and
        N->>B: chunk 2 into buffer B
    end
    par
        B->>A: AMD GPUs read chunk 2 from buffer B
    and
        N->>B: chunk 3 into buffer A
    end
```

## Pipelined MTP speculative decoding

Strata drafts several tokens with the model's own MTP layer and verifies them in one window. With
`--pipeline-windows 2` it starts the next window before the current one is judged, guessing that all drafts will be
accepted. The mixed split keeps this: the front stage mirrors the first local stage's two verifiers (one per window
parity), snapshots its state before each launch, and on a wrong guess restores it and replays the commit with the real
count. The guessing and rollback logic is vanilla's.

```mermaid
sequenceDiagram
    participant L as Vanilla generation loop (HIP)
    participant F as Front stage (NVIDIA)
    participant H as AMD stages and head
    L->>F: run window n
    F->>H: activations and ready flag (shared memory)
    L->>F: run window n+1 on the guess that n is fully accepted
    F->>H: activations of window n+1
    H-->>L: verdict for window n
    alt guess right
        L->>F: commit window n, keep window n+1
    else guess wrong
        L->>F: roll back window n+1, commit window n with the real count
    end
```

Session operations travel the same way: when vanilla snapshots, restores, parks or drops a conversation, the front
stage does the same for its layers, so long agent sessions with caching and compaction work across both processes.
