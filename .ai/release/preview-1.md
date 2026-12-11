# Publishing preview 1

Prepared by Chat AI, 2026-12-10, for when the release condition is met (`.ai/STATUS.md`: 1 NVIDIA + 1 AMD and
1 NVIDIA + n AMD, both with overlapping windows). The Human User runs every step; tags and branch deletions cannot be
pushed from Chat AI's session.

## 1. Before

- [ ] The release condition is met and reported (the handoff after 0099).
- [ ] The Human User's own run-through from a fresh clone: setup, start, chat, Ctrl-C, `./bench.sh` (names all cards).
- [ ] The docs say "one or more AMD cards" and give the measured 1+1 result (README "You need", MIXED_SPLIT.md Limits).
- [ ] `docs/TEST_SETUP.md`: the tested version tag and the results for both target configurations.
- [ ] GitHub → Settings → Actions: actions disabled (vanilla's workflows have automatic triggers).

## 2. Publish

```sh
git fetch origin
# main holds the release history from before the author rewrite (2026-12-10 17:36, ece4e777b): replace it
git push --force-with-lease=main:ece4e777b0 origin origin/release/mixed-split-preview:refs/heads/main
git fetch origin                                                       # main now at the release head
git tag -a mixed-split-0.2.15-preview-1 origin/main -m "Strata-MixedGPU preview 1 (Strata 0.2.15 + mixed split)"
git tag -a mixed-split-0.2.15-tested-1plus2 70cff17f8 -m "Engine sources of the build used for two weeks (1 NVIDIA + 2 AMD)"
git push origin mixed-split-0.2.15-preview-1 mixed-split-0.2.15-tested-1plus2
```

Then on GitHub:
- **Release:** Releases → Draft a new release → tag `mixed-split-0.2.15-preview-1`, title and text below, tick "Set as a
  pre-release".
- **Issues:** Settings → General → Features → Issues on.
- **About** (the gear beside "About"): the description below, website empty, topics
  `llm`, `inference`, `cuda`, `rocm`, `hip`, `amd`, `nvidia`, `multi-gpu`, `qwen`, `local-llm`.

## 3. Texts

**About:**
> Run one AI model on NVIDIA and AMD GPUs at the same time: native CUDA + HIP layer split for Strata (experimental,
> Linux).

**Release title:** Strata-MixedGPU preview 1

**Release text:**

```markdown
First public preview of **Strata-MixedGPU**: one model on NVIDIA and AMD graphics cards at the same time, each with its
native backend (CUDA and HIP), built on [Strata](https://github.com/Niko1221/Strata) 0.2.15.

**What works**
- One NVIDIA card plus one or more AMD cards, Linux, built from source through `./setup.sh` (answer 3: MixedGPU).
- Pipelined prompt processing across both kinds of card; with two or more AMD cards also Strata's pipelined MTP
  speculative decoding (one AMD card decodes serially, as vanilla Strata does with two stages).
- Existing Strata installs and model files are reused (`--data-dir`, `--gguf-dir`).

**Tested on** one machine: RTX 4070 Ti SUPER + 2× Radeon AI PRO R9700, Qwen3.8-Flash-Next GSQ-RCO IQ3_XXS
(details: docs/TEST_SETUP.md).

**Limits:** experimental; one request at a time; more than one NVIDIA card is not supported yet.

**For developers:** pull requests and issues with a diagnosis are welcome; see Contributing in the README. Setup,
manual build and known issues: docs/MIXED_SPLIT.md.
```

## 4. After: branch cleanup

The full history is in the Human User's private repository (`civcode/strata-dev-private`, pushed 2026-12-10). Delete
every public branch except `main`, and the old tag that points into the history with the run logs:

```sh
git push origin --delete \
  archive/hardened-0069 archive/heterogeneous-adapter-0062 archive/mixed-native-0.2.15 archive/mixed-native-0.2.16 \
  base/vanilla-0.2.15-pinned-readback \
  chat/cuda-side-split chat/mixed-config-tool chat/mixed-info chat/model-reuse chat/overlap-1plus1 chat/production-mirror chat/readme chat/readme-svgs chat/sdma-rule \
  chat/setup-mixed-split \
  docs/known-good-strata-configuration experiment/common-numerical-contract experiment/hc-numerical-parity \
  feature/heterogeneous-256k feature/heterogeneous-cuda-file-experts feature/heterogeneous-cuda-final-verifier \
  feature/heterogeneous-cuda-native-ple feature/heterogeneous-cuda-stage-loading feature/heterogeneous-cuda-stage-resources \
  feature/heterogeneous-cuda-supervised-worker feature/heterogeneous-cuda-verifier-integration \
  feature/heterogeneous-cuda-verifier-review feature/heterogeneous-cuda-window-admission \
  feature/heterogeneous-final-pipeline feature/heterogeneous-final-results feature/heterogeneous-hip-only \
  feature/heterogeneous-host-foundation feature/heterogeneous-real-workloads feature/mixed-native \
  feature/oberon-launchers fix/layer-split-stage-owner-upstream investigation/vanilla-numerical-contract \
  release/mixed-split-preview wip/mixed-front-0066
git push origin --delete tag mixed-split-0.2.15-stable-1
```

Check that the private repository has each branch first (`git ls-remote private`). Branches made after 2026-12-10 are
not in this list. GitHub may keep deleted commits reachable by their hash (the repository is a fork); its support can
purge them on request.

## 5. Announcement

The text for the upstream feature-request issues (agreed 2026-12-10): one sentence about the issue, the project in two
sentences with the repository link, the test system with the model link and "about 146 tokens/s over a whole agent session
with the best configuration found" (corrected 2026-12-11: the same task, repeated while tuning; whole-session figures), the limits as a list, reuse of existing models, the guide link, and the closing paragraph for developers. One AMD card is
supported (serial decode).
