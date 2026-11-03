# Final-test fact-unit freeze v2 — approved

**64 answerable questions; 239 approved mandatory units; 16 negatives with no
answer-fact units.** Question wording, approved references, qualifications and
source evidence remain in their existing frozen gold snapshots.

The submitted review accepted 63 question partitions and proposed one exact
correction. The correction is adopted: FT-B3-08 F8 becomes F8a (evidence-informed
declaratory remedy) and F8b (conviction not invalidated). Article 31 F7 and the
no-erasure qualification remain intact. This matches FT-B2-03's granularity.

Use [approved sidecar](final_test_atomic_units_v2.approved.json) and
[accepted ledger](final_test_atomic_units_v2.decisions.csv). The old v1 ledger
records 63 accepts/one revision and is superseded for execution. External prefixed
fact IDs were matched exactly to the existing local IDs, with source hashes and
all 238 reviewed texts checked before applying the correction.

The sidecar also pins the clarified dev_kosovo_005 qualification: finality is
essential; agency names are contextual; later implementation must not be inferred.
See [supplement v2](evaluation_supplement_v2.md).

Reproduce with `derived/.venv/Scripts/python.exe derived/reconcile_benchmark_review.py check`.
The main runner loads this approved sidecar and pins its canonical units hash.
The main experiment still awaits the remaining calibration detail and control
setup; this approval does not trigger model generation.
