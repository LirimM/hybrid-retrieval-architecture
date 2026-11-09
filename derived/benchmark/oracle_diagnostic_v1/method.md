# Oracle diagnostic method v1

The control uses the original 96 saved gold-context generations, not new model execution. Source/model/prompt settings and all source intervals are reverified against the locked control archive. Exact labels are bound by oracle_binding to the full raw control record, frozen inventory and approved 239-unit final sidecar plus 78 pilot/development units.

This control-specific scorer implements the frozen evaluator's answerable fact/qualification/claim/citation definitions and reuses its harmonic/label validation/aggregate functions. It accepts the oracle schema directly; it does not fabricate a D run, retrieval stages or main-run binding. Compatibility is tested against all 288 adjudicated main B-D answerable responses. The frozen evaluation_core.py is unchanged and its hash is recorded.

Strict success requires all mandatory facts correct, every qualification satisfied, every material claim source-correct, an answered response and valid generated JSON. Grounded success also requires every claim supported by the supplied E passages. Context sufficiency checks all fact/qualification units, independently of prose. Only correct earns atomic credit. No partial label or automatic semantic judge is used.

Fact F1 combines source-correct material-claim precision with required-fact recall. Macro is a mean of question F1; micro pools claims/facts before combining. Incorrect, not_established and context-unsupported claims are separate. Citation groups are AND witnesses; separate groups are alternatives. Every emitted ID, including malformed ones and E labels in prose, is assessed. Invalid IDs cannot support a claim; they are never silently normalized.

All three newly reviewed batches are source-based proposals accepted by the thesis author, not an independent annotation pass. One answer/context pair transfers exact approved prose/source witnesses, and four inherit source judgments with separately reviewed oracle-context fields. Proofs and original source reasons remain in the label state. The 24 negative requests are N/A; rank metrics and negative accuracy are not zero.

Main C/D comparisons use the same question IDs and fixed completed exports. They are descriptive diagnostics, not new primary tests or independent replications. Oracle performance is not a guaranteed maximum; approved evidence coverage, semantic sufficiency and successful answer synthesis differ. Any later system improvement needs a separately declared experiment.

Reproduce: `derived/.venv/Scripts/python.exe derived/compute_oracle_diagnostic.py`. The script refuses to replace changed published artifacts. All original main/final/repeat artifacts and frozen inputs are checked before and after publication.
