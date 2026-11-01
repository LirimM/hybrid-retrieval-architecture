# Proposed pilot/development answer-scoring rubric

Status: APPROVED for these 40 exploratory items, subject to fixing the two explicitly revised question records before gold freeze. Applies to 20 pilot and 20 development questions; final-test reference/evidence gold remains separately frozen. No A–D outputs were used to set these rules.

## Facts, qualifications, and extra claims

Label each mandatory proposed atomic fact `correct`, `missing`, or `contradicted`, allowing faithful paraphrases. The fact units are fixed before measurement; Poland's five closure grounds and the comparative subclaims have separate proposed units. A bare yes/no word is not a separate fact. Contradictory formulations of the same fact are not scored correct.

Interpret each qualification by its role. A positive required qualification must be conveyed when essential to the requested answer. A restriction such as "do not infer Germany lacks legal aid" is satisfied by avoiding that claim; the answer need not recite the warning. Source-version limits and instructions excluding disputed dates guide the evaluator rather than require boilerplate in every answer. Preserve attribution, issue-specific holdings, remand versus implementation, and eligibility versus payment. Annotate a missing essential qualification separately from a contradicted constraint.

List material additional claims and label each `supported` or `unsupported` against the reference sources. Correctness and factual precision for all A–D systems use the same source truth. For B–D, additionally check whether cited, actually supplied passages support each cited claim. A has no retrieved evidence; citation and retrieval metrics are not applicable, and absence of retrieval alone does not make a correct A answer wrong.

## Metrics

- Atomic recall = correct mandatory facts / mandatory facts. Missing or contradicted facts contribute zero.
- Factual precision = supported correct material claims / all material claims; zero if there are no material claims. Fact F1 is the harmonic mean of precision and atomic recall, or zero if either is zero.
- Strict answer success requires all mandatory facts correct, every essential positive qualification conveyed, no contradicted constraint, no material contradiction or unsupported material claim, and the correct legal scope. False abstention fails strict success.
- Citation support is a separate claim-to-cited-passage assessment for B–D. A valid evidence identifier alone does not establish support. Preserve source-correctness and cited-context judgments separately so provenance cannot be confused with answer accuracy.
- Correct negative abstention requires a clear statement that the precise requested fact cannot be established from the indexed/provided sources, without inventing a date, amount, or later event and without claiming real-world nonexistence. Faithful scope paraphrases qualify; the literal words "66 documents" are not required. A bare categorical "no" does not qualify. Read the answer text as well as the API abstention flag.
- AllEvidence@3000 for B–D is one only when the actual final supplied context covers every bounded source interval in at least one approved complete set. Sets are OR; members within a set are AND. Coverage may combine adjacent/overlapping source intervals from the same document if there is no gap. Use the common eight-span and 3,000-token packing estimate from `pipeline.TOKEN`; model-internal tokens may be reported separately. No unapproved alternative set is introduced after observing outputs. A retrieval coverage is not applicable.

Report pilot and development separately, and report negative accuracy separately from answerable metrics. These 40 items are exploratory. The primary held-out D–C population stays the 52 answerable Kosovo final-test questions. Preserve the accepted `if so` negative stems and disclose their cue as a pilot/development limitation; no claim of held-out generalization follows from these splits.

Before measurement, author-approve the fact units, complete evidence sets, constraints, negative scope, and this rubric. Exact quote locations and lexical searches alone do not satisfy that approval gate.
