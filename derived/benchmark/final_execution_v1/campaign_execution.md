# Authorized full campaign

The prepared lock files and preparation manifest remain unchanged. The campaign
is paused at the author's request after completing 480/480 main answers and 2/80
responses in repeat_1. See [execution status](execution_status.md) and
`pause_checkpoint_001.json` for the saved counts and hashes. The current response
was saved before the collector stopped; no raw response is left outside the journal.
The completion heartbeat is paused as well.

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
restarts a completed phase. On this checkpoint, it skips main and resumes repeat_1
at sequence 2, FT-B1-03 / D, after the excluded warmup. Restart the progress watcher
and reactivate the completion heartbeat when resuming. No commit or push is
performed by the campaign.
