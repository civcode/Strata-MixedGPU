# Strata-MixedGPU

**One model on NVIDIA and AMD GPUs at the same time, each running its native backend.**

Strata-MixedGPU is a fork of [Strata](https://github.com/Niko1221/Strata) 0.2.15 by Niko1221 and the Strata
contributors. It adds the **mixed split**: the first layers of a model run on an NVIDIA card with CUDA, the rest on two
or more AMD cards with HIP, in one inference server. Everything else is vanilla Strata.

> **Experimental preview.** Linux only, built from source, tested on one machine (RTX 4070 Ti SUPER + 2× Radeon AI PRO
> R9700, Qwen3.8-Flash-Next). Setup and known issues: **[docs/MIXED_SPLIT.md](docs/MIXED_SPLIT.md)**; the test machine, its
> configuration and results: **[docs/TEST_SETUP.md](docs/TEST_SETUP.md)**.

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
        V2["GPU 2<br/>Verifier / Prefill"]
        VH["Output Head"]

        V0 ==> VB ==> V1 ==> V2 --> VH
    end

    subgraph MIXED["Strata Mixed Split — Heterogeneous Layer Split"]
        direction LR

        subgraph CPROC["CUDA Process"]
            C0["NVIDIA GPU<br/>Vanilla Verifier / Prefill"]
        end

        subgraph SEAM["Mixed Split Seam"]
            MB["Shared memfd Mapping<br/>Pinned Host Memory"]
            ML["FrontLink<br/>Control Protocol"]
        end

        subgraph HPROC["HIP Process"]
            H0["AMD GPU 0<br/>Vanilla Verifier / Prefill"]
            H1["AMD GPU 1<br/>Vanilla Verifier / Prefill"]
            HH["Output Head"]
            HOST["Vanilla Generation Loop"]

            H0 ==> H1 --> HH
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

    class V0,V1,V2,VH,HH,HOST vanilla
    class C0 cuda
    class H0,H1 hip
    class ML mixed
    class VB,MB memory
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
the engine is vanilla 0.2.15; `mixed_split/tools/check_off_is_vanilla.py` checks this without a GPU. The full list
of changes and the reasons for them: [.ai/DIVERGENCE.md](.ai/DIVERGENCE.md).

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

## Performance

On the tested machine (RTX 4070 Ti SUPER + 2× R9700, Qwen3.8-Flash-Next IQ3_XXS, a coding-agent workload), the mixed
split decoded at about 140 to 146 tokens per second (best live session: 146, with 163 while writing tool calls), against about 120 for vanilla Strata on the two AMD cards alone.
These figures come from different sessions; a side-by-side comparison on one recorded workload is in progress and
will replace them. Details, settings and per-phase results: [docs/TEST_SETUP.md](docs/TEST_SETUP.md#results).

## Quick start

You need Linux, an NVIDIA card, two or more AMD cards, the NVIDIA driver and ROCm.

```sh
git clone https://github.com/civcode/Strata-MixedGPU.git
cd Strata-MixedGPU
./setup.sh --setup        # answer 3: both together (mixed split)
```

Two rules before your first run: keep `HSA_ENABLE_SDMA=0` (setup writes it; it avoids a known AMD driver fault), and
stop the server with Ctrl-C, never `kill -9`. Everything else, including tuning and switching it off:
[docs/MIXED_SPLIT.md](docs/MIXED_SPLIT.md).

## Status and feedback

- Tested on one machine. Reports from other NVIDIA + AMD combinations are the most useful thing right now: please use
  the **Mixed split report** issue form, including "it did not start".
- Known issues and limits (one request at a time, two or more AMD cards): [docs/MIXED_SPLIT.md](docs/MIXED_SPLIT.md#known-issues).
- Problems that also happen with vanilla Strata belong upstream: [Niko1221/Strata](https://github.com/Niko1221/Strata/issues).

## How it was built

The mixed split was developed with an AI-assisted workflow: a chat AI wrote most of the code, the plans and the
reviews; a coding agent built, ran and measured it on the test machine; a person set the goals and made the decisions.
Every handoff and report is kept in [.ai/](.ai/), starting with [.ai/WORKFLOW.md](.ai/WORKFLOW.md).

## Vanilla Strata

Everything Strata itself offers (models, the desktop app, the Terminal, the API, other backends) is described in
vanilla's README, kept here unchanged as **[README.upstream.md](README.upstream.md)**, and at
[Niko1221/Strata](https://github.com/Niko1221/Strata). Strata is MIT-licensed; see [LICENSE](LICENSE) for the copyright
notice of Niko1221 and the Strata contributors.
