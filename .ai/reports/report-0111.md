# Report 0111

**Partial — stopped at the Human User's request.** No SDMA-on rounds were started. The user instructed: “Stop the running park_stress round cooperatively (SIGINT to the park_stress process, then wait for it to finish its cleanup). Start no further rounds. Report Partial: the switches did not restore (cached 0), so the test did not exercise park and restore.”

The tool call running the SDMA-off control returned **“Command aborted”** before I could send SIGINT. On inspection, no `park_stress`, server, engine or memory-hog process was present. The control produced no `summary.md` or final after-run result, and its server log ends during a prompt. I cannot verify that its cleanup was cooperative. I started no further GPU rounds.

| SDMA | Completed requests | Switches / restores seen | Errors | Non-finite logits | GPU pauses (max ms) | Swap peak MiB | Min available MiB | Outcome / after-run |
| --- | ---: | --- | ---: | ---: | --- | ---: | ---: | --- |
| off | 146 | 102 / no demonstrated restores | 0 | 0 | 0 (0) in server log | 942 | 2782 | Interrupted; original after-run check did not run |
| on 1, 2, 3 | — | — | — | — | — | — | — | Not started at user request |

Figures are derived from the 146 completed rows in `out/handoff-0111/sdma-off/rows.jsonl` and `server.log`, not a final summary. Of 102 switches, 101 had cached tokens 0. The first switch reported 206,844 cached tokens, but it immediately followed growth of the same conversation A, so it is not evidence of a park-and-restore between conversations. Thus this control did **not** establish that the intended restore path was exercised. Available memory fell to about 2.7 GiB, but swap rose only from 926 MiB in the first sampled row to a 942 MiB peak: the intended substantial swapping was not achieved. The SDMA question remains unanswered.

After interruption, the machine still listed the NVIDIA card and both AMD cards, no relevant processes remained, and a new `after_run.py` begin/end check returned normal. This post-stop check is **not** the missing before/after check for the original run; the tool did not persist its original state. The persistent journal shows the current boot began before the run and no scoped kernel errors since its start (`out/handoff-0111/kernel-since-start.log`). One warning at 22:58:50: `workqueue: kfd_process_wq_release [amdgpu] hogged CPU for >10000us 4 times` (`out/handoff-0111/workqueue.log`). No reboot was observed.

Before the run, persistent previous boots and 16 GiB swap were present; all four `test_park_stress.py` stub tests passed, with unclosed-socket ResourceWarnings. `HSA_ENABLE_SDMA=0` was used for the control. No source changes were made. Assets used: `model-iq3_xxs`, `pack-iq3_xxs` and `mtp-rt` in `.ai/DATA.md`. The three on-round summaries are absent because those rounds were not run.
