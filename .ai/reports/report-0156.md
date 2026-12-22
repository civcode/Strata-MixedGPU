# Report 0156

**Status: Paused for Human User analysis; incomplete.** The Human User authorized the otherwise read-only archive for this turn: “i authorize you to use the path and write”. The User then directed that the second recording not start until they had analyzed the first.

The first usable attempt stalled during pi's `bash` tool call `call_fcb22006fe7d43cbbdd51b54`: it launched four background GitHub dependency clones with individual 120–240 second timeouts, then ran a bare `wait`. At inspection, no clone was visible, but the sandbox wrapper's two background `socat` proxy processes were still alive in the same shell; the bare `wait` is therefore the likely cause of the indefinite wait. The call had no completion event in pi's log. The 4070 was idle while the tool was pending. At the User's direction the run was stopped cooperatively after 14.9 minutes; the after-run check was normal, and no started GPU process remained. This is not a valid 30-minute benchmark. Evidence: `out/handoff-0156/pi-a3/` and its private recording in the archive; no recording is entered as a benchmark asset.

Two earlier startup attempts failed: a missing results directory and the transient service's missing pi executable on PATH. The results directory bug is corrected in `bench_set.py`; unexpected exceptions now also flow through its after-run check. The interrupted startup's check was completed manually and was normal. The service now receives PATH. All `pi-agent` copies from this turn were deleted.

No second recording, slices, or replay has been started. Handoff 0155 remains waiting. The model's shell command or sandbox interaction needs attention before another recording can be useful; the precise cause is inferred from the live process tree, not reproduced independently.

The Human User stated that `pi-sandbox` and `pi-ssh-remote-autocomplete-fix` cannot be loaded together and directed: “disable pi-ssh-remote-autocomplete-fix”. The 0156 runner now removes that package from each freshly copied agent's settings, retaining `pi-sandbox` and leaving the Human User's settings unchanged. This change has not yet been exercised in a recording.
