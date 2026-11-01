# Final author decisions for final-test gold

The supplied final decisions accept all 80 question/reference/evidence records:
64 answerable and 16 corpus-relative negatives. Both decision sheets match the
accepted question register, reference facts, qualifications, and evidence-set
counts. The supplied manifest matches the repository reconciliation hashes.

These local copies omit redundant attribution and decision-date fields.
`import_manifest.json` records original file checksums and normalized stored
file checksums. The accompanying narrative summary is retained by checksum;
the current status is generated in [the gold status report](../../final_test_gold_status.md).

The accepted ledger and immutable gold snapshot live directly under
`derived/benchmark/`. Verify with:

`derived/.venv/Scripts/python.exe derived/freeze_final_test_gold.py check`

The separate preparation/reconciliation outputs retain their original proposed
or pending state as historical inputs. Regenerating them cannot revoke or
replace the accepted gold snapshot.
