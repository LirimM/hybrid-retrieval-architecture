# Final reproducibility handoff v1

The 120-question main evaluation, prescribed repeats and separate gold-context diagnostic are complete. The [artifact map](artifact_map.md) identifies the saved responses, accepted labels and authoritative results.

## Recompute saved scores

From the checkout root, run the evaluator with Python 3.12. It uses the standard library and requires no model services.

```powershell
py -3.12 -B -S derived/reproducibility_handoff.py --rescore
```

This recomputes 480 main, 240 repeat and 96 gold-context score rows in memory. It compares macro and micro aggregates, checks the primary and secondary paired uncertainty, and validates the hashes and counts of 600 control requests and 160 saved performance records. Scores, labels and responses are read-only.

## Verify the original sealed snapshot

The original `analysis_archive.zip` and its checksum are stored separately from the checkout. Compare its SHA-256 with [archive_receipt.json](archive_receipt.json) before extracting the ZIP into a fresh directory. From that directory, run the archived verifier.

```powershell
py -3.12 -B -S derived/reproducibility_handoff.py --verify --rescore
```

The [original manifest](manifest.json) describes the exact bytes in that snapshot. The [seal](validation.json) and [round-trip receipt](roundtrip_validation.json) identify the snapshot and its clean-directory verification. The ZIP includes the original PDFs, adjusted texts, code, frozen locks, saved responses, accepted labels and review provenance. It excludes model weights, live indexes, virtual environments and Git history. The archive does not grant redistribution rights for source PDFs.

## Reproduce the live services

See the [runtime setup](../../README.md) and [architecture notes](../../architecture_notes.md) for service setup and boundaries. Full model re-execution needs the generator, embedding and reranker weights and revisions identified by the frozen locks, plus the frozen data and runtime dependencies. The archive verifies scoring from saved responses. The recorded performance values are original measurements.
