# Oracle Batch 03 reconciliation

Status: pending author approval; nothing imported. All 31 saved final-test oracle generations and supplied source spans were reverified. Batches 01/02 are closed and unchanged, leaving official oracle completion at 65/96.

Open [only proposed changes](approval_changes.md). Complete worksheets: [contexts](01_context_worksheet_proposed.md), [answers/citations](02_answer_worksheet_proposed.md). Original uploads are byte-preserved in `inputs/`.

All twelve partial facts, eleven partial-grounding claims and the one partial context unit are resolved with existing rubric labels. Proposals preserve the penalty for reversing the Article 31 outcome, unsupported medical guilt, erroneous PAK asset criterion, unsupported vote count and source-number conflict. They correct translation/omission penalties that the actual prose and sources do not justify. No new model run, system setting, fact unit, evidence set or scoring endpoint is introduced.

Reproduce: `derived/.venv/Scripts/python.exe derived/reconcile_oracle_batch03.py`. Validate with `derived/.venv/Scripts/python.exe -m unittest discover -s derived -p test_oracle_batch03_reconciliation.py -v`. Edited output files are protected from overwriting. The original main-120 and repeat results remain the completed main experiment; these oracle questions do not add new independent test observations.

Next-step prompt: I approve the Oracle Batch 03 proposed changes, including the focused judgments. Import them, close oracle review, and compute the separate gold-context diagnostic while preserving the main results.
