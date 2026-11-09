# Oracle Batch 01 reconciliation

Status: pending author approval. All 32 context/answer pairs were checked against their bound raw generation, frozen adjusted-text evidence, approved scoring units and rubric. No oracle scores or official imports were produced.

Open [only the proposed changes](approval_changes.md) first. Complete proposed worksheets are [contexts](01_context_worksheet_proposed.md) and [answers/citations](02_answer_worksheet_proposed.md). The original uploads are byte-preserved in `inputs/`.

Mechanical repair: 31 headings detached from table rows; the format-only worksheet has exactly the submitted labels. Four source-only reused responses (01.1, 02.1, 17.1, 18.1) retain every source field, summary and claim inventory. Their target-context grounding/citations were checked separately.

Retained judgments are documented in `flag_dispositions.json`, without creating another approval list. In particular: the Albania constitution-wide absence claim remains not_established; the Article-25-scoped reading remains; de facto confiscation and the KI108/22 hearing fact remain missing; Civil/Contested Procedure is treated as a faithful translation here; no identical statutory analyses are inferred in the cross-case answer. The licence-date conflict is not resolved: the volunteered unqualified exact dates remain not_established while the supplied paragraphs ground their wording. No mandatory expiry-date target is introduced.

One reason-only clarification (21.1 F1) identifies the missing actual privacy holding rather than requiring the literal Article 36 number. Its label is unchanged. The known KI108/22 hearing-anchor limitation is preserved. Original main-120, final-test and repeat results and the prepared oracle labels remain unchanged.

Next-step prompt: Approve the Oracle Batch 01 proposed changes (or list exceptions), import the reconciled worksheets into a separate oracle diagnostic label store, close Batch 01, and show me Batch 02. Preserve all raw responses and completed main/repeat results.

Reproduce preparation: `derived/.venv/Scripts/python.exe derived/reconcile_oracle_batch01.py` (use `--inputs-dir` for another upload location). Validate with `derived/.venv/Scripts/python.exe -m unittest discover -s derived -p test_oracle_batch01_reconciliation.py -v`. Preparation refuses to overwrite edited review materials.
