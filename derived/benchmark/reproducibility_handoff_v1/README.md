# Final reproducibility handoff v1

The complete declared evaluation is closed: 120 main questions, their prescribed repeats and the separate gold-context diagnostic. All responses, accepted judgments, score populations and published uncertainty are preserved. The current thesis package is [presentation v3](../thesis_results_v3/README.md); [artifact_map.md](artifact_map.md) identifies authoritative labels and historical templates.

## Verify and recompute without model services

Extract the analysis archive to a new folder and run these commands from its root. Use Python 3.12 (the exact captured version is in [environment.json](environment.json)). `-B -S` disables bytecode writing and site packages. Ollama, Chroma, GPU drivers and third-party Python packages are not needed for this route.

```powershell
py -3.12 -B -S derived/reproducibility_handoff.py --verify
py -3.12 -B -S derived/reproducibility_handoff.py --verify --rescore
```

The first command checks every manifest file byte-for-byte. The second freshly recomputes 480 main, 240 repeat and 96 oracle score rows from raw saved responses and accepted labels in memory; checks macro/micro aggregates and the original primary/secondary uncertainty; and verifies 600 control and 160 performance records by certified archive hash. It never writes scores, changes judgments, measures new latency or generates answers. Exact original performance measurements are retained, not simulated. A mismatch fails the command rather than replacing a published result.

## Archive and inspect

From the original complete checkout:

```powershell
py -3.12 -B -S derived/reproducibility_handoff.py --archive
py -3.12 -B -S derived/reproducibility_handoff.py --roundtrip
```

The archive is written to `derived/artifacts/reproducibility_handoff_v1/analysis_archive.zip` with a separate SHA-256 file. It includes repository-relative source PDFs, adjusted texts, code, frozen locks, original saved response archives, accepted labels, review provenance, previous reports and current presentation. It excludes `.git`, virtual environments, runtime model weights and live databases. Its manifest and seal validation are included. The later archive/roundtrip receipts are external to the archive to avoid circular hashes. The roundtrip extracts to a fresh temporary directory and runs verification plus score recomputation with site packages disabled. [archive_receipt.json](archive_receipt.json) and [roundtrip_validation.json](roundtrip_validation.json) record the actual outcome once executed.

On another computer, compare the ZIP SHA-256 with the separately supplied checksum before extraction, then run the verification command. Git line-ending conversion can invalidate byte-level hashes; use the supplied archive to preserve exact bytes rather than normalizing locked files or recertifying them automatically. The archive is a preservation/analysis bundle, not a public redistribution license.

## Figures and full pipeline reproduction

Pre-rendered PNG/SVG figures and Markdown/LaTeX tables are included. To generate the new figure in a fresh copy with the v3 output directory absent, install [requirements-figures.txt](requirements-figures.txt) with `--no-deps --target derived/artifacts/reporting_dependencies_v1` in an isolated environment, then run `derived/build_thesis_presentation_v3.py`. An existing v3 publication is verified without rewriting. Rendering can vary across platforms/fonts; the exact supplied figure bytes remain archived.

```powershell
py -3.12 -m pip install --no-deps --target derived/artifacts/reporting_dependencies_v1 -r derived/benchmark/reproducibility_handoff_v1/requirements-figures.txt
py -3.12 derived/build_thesis_presentation_v3.py
```

The analysis archive can verify saved-response scoring; it does not demonstrate byte-identical model re-generation on a second machine. A full service build additionally requires the original Ollama generator/embedding digests, pinned reranker revision/weights, dependencies in `derived/requirements.txt` and frozen source/graph artifacts. The lock's `data_files_sha256` and runtime fingerprint identify those assets. Preserve the existing runtime cache separately if full offline re-execution is needed; large caches are omitted here. Do not update a tag/lock or overwrite the saved experiment to make a future run fit. Use a separate declared experiment for new execution. Local start/stop and build instructions remain in `derived/README.md`; the handoff never starts those services.

## Evaluation status and remaining thesis work

Main: 480 answer/citation reviews, 288 contexts and 1,605 pooled grades complete. Repeats: 240 answers, 162 contexts and 852 reused grade slots, with no added independent questions. Oracle: 96 pairs complete, 24 negative requests N/A; 91/96 contexts semantically sufficient and 41/96 strict answers. All 976 planned generations and 600 control requests are saved. No further evaluation review batch is pending.

The 80-question final test remains primary; pilot/development and combined 120-question views are descriptive. The primary D-C AllEvidence@3000 result on 52 Kosovo questions and its original paired uncertainty are unchanged. Gold context is a separate diagnostic, not a replacement for D or a guaranteed ceiling. Preserve the five accepted coverage limitations, conditional metric denominators, source/citation distinctions and assisted single-author annotation provenance.

Remaining work: insert the results and methods into the thesis; check final Word/LaTeX layout, captions and bibliography; choose permitted supplementary files for submission/public deposit. LaTeX compilation and a second-machine model execution have not been claimed. Manual curation time is unmeasured. No additional tuning or answer generation is needed for this closeout.
