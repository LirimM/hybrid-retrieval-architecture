# Oracle Batch 02 reconciliation

Status: proposals pending author approval. All 32 final-test oracle answer/context pairs were checked against the bound saved generations, approved atomic facts, rubric and exact frozen source passages. No import or semantic score was published.

Open [only the proposed changes](approval_changes.md). Full proposed worksheets: [contexts](01_context_worksheet_proposed.md), [answers/citations](02_answer_worksheet_proposed.md). The five original supplied files are byte-preserved in `inputs/`; 17 space-separated context witness fields are normalized to commas without adding/removing E IDs or changing labels.

Two missing second-paragraph inventories are repaired (26.1 and 31.1). All twenty partial facts are individually resolved, and the single partial grounding claim is split into supported role history and a separately unestablished rationale. Unknown generated IDs remain verbatim and unsupported. Qualification omissions are separated from prohibitive guards. The proposed 26.1 conduct-contrast source-coverage limitation is explicit, not a post-hoc gold repair.

Current official oracle status stays 33/96 pairs complete; Batch 01 and all main/repeat results are preserved. Batch 02's 32 pairs remain pending until approval/import, followed by Batch 03's 31. No new generation, relevance review, corpus edit or frozen-system change is required.

Reproduce: `derived/.venv/Scripts/python.exe derived/reconcile_oracle_batch02.py`. Validate: `derived/.venv/Scripts/python.exe -m unittest discover -s derived -p test_oracle_batch02_reconciliation.py -v`. The script refuses to overwrite edited review outputs.

Next-step prompt: I approve the Oracle Batch 02 proposed changes, including the focused context-coverage judgment. Import the reconciled worksheets, close Batch 02, and show me Batch 03.
