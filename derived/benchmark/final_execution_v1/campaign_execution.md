# Authorized full campaign

**Collection is complete.** All 480 main, 240 repeat, 96 oracle and 160 performance
generations are saved and verified, with 600 control requests in total. Read the
[completed results and review handoff](../final_experiment_summary_v1/README.md).
The restart and recovery notes below document execution history.

The prepared lock files and preparation manifest remain unchanged. The campaign
has resumed at the author's request from the checkpoint containing 480/480 main
answers and 2/80 responses in repeat_1. The main bundle and saved repeat responses
were verified before restart and are preserved. See [execution status](execution_status.md)
for current counts, `pause_checkpoint_001.json` for the original pause, and
`resume_checkpoint_001.json` for restart verification. The progress watcher and
30-minute completion heartbeat are active again.

## Progress-writer recovery

After repeat_1 completed all 80 responses, Windows denied replacement of the
supervisor's `status.json`. The supervisor stopped before repeat_2. The main 480
responses and repeat_1's 80 responses remained intact; the latter's complete
bundle, journal, every raw record and locked schedule were checked before recovery.

The supervisor now retries Windows replacement errors 5/32/33 for at most five
seconds. It retains the previous complete JSON and pending JSON if the error
persists. This affects progress reporting only; locked collection/evaluation code,
model settings, input data, prompts and schedules are unchanged. Targeted checks
verified transient recovery, persistent-error propagation and old-JSON preservation.
No answer was regenerated. The campaign resumed at repeat_2.

`recovery_checkpoint_001.json` records hashes and validation; the exact earlier
supervisor is preserved as `supervisor_before_recovery_001.py.txt`. Original failure
logs and status snapshots remain under the working campaign's `recovery_001/`.

The supervisor runs these phases sequentially:

1. Main: 480 new native answers for all 120 questions and A–D.
2. Stability: three separate 80-response bundles for the 20 prespecified questions.
3. Controls: 600 requests, including 96 generated oracle answers. Negative oracle
   requests are not applicable and do not generate answers.
4. Performance: 160 new responses for 20 prespecified questions, A–D, model-cold
   and immediately following warm conditions.
5. Validation/export: complete compressed responses, exact source snapshots,
   readable system answers, split-specific blinded packets and mechanical scores.

The process lock prevents simultaneous supervisors. Every phase has its own log
and the original collectors retain raw responses, journals and configuration
checks. An error stops progression; invalid responses are retained, without
automatic model retries or selective replacements. The watcher keeps Windows
available for computation while the supervisor is alive, without changing the
persistent power configuration or keeping the display on.

## Inspect during collection

From a terminal at the repository root:

```powershell
Get-Content ./derived/benchmark/final_execution_v1/execution_status.md
Get-Content ./derived/artifacts/candidate/experiments/final_campaign_v1/supervisor.out.log -Tail 20
```

Validated answers are initially individual JSON records in
`derived/artifacts/candidate/experiments/final_main_v1/run/raw/` and the append-only
`responses.jsonl`. After full collection, read
`derived/benchmark/final_experiment_v1/main_answers.md` for all question/system
answers, and the corresponding `reviews/` folders for blinded assessment.

The full campaign contains 976 measured generations plus excluded warmups.
No old calibration answer is imported. Correctness, context sufficiency, grounding
and relevance judgments remain pending; mechanical evidence coverage and timings
are not substituted for answer accuracy.

## Resume an interrupted campaign

First inspect the failure log and ensure no old collector is still processing a
request. Restore the same locked services/configuration if they stopped; the final
research flag must still match the frozen inventory hash as documented in the
original preparation README. Resume the validated prefix explicitly:

```powershell
.\derived\.venv\Scripts\python.exe derived/run_final_campaign.py --resume
```

The supervisor rejects changed locks or conflicting completion artifacts. It never
restarts a completed phase. The first resume skipped main and continued repeat_1
at sequence 2, FT-B1-03 / D, after the excluded warmup. A later resume continues
from its next validated journal entry. Restart the progress watcher and reactivate
the completion heartbeat when resuming. No commit or push is performed by the campaign.
