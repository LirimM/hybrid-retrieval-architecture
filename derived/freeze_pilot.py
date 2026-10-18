"""Freeze reviewed pilot bytes and selection metadata; never freeze the thesis corpus implicitly."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
review = json.loads((HERE / "pilot_review.json").read_text(encoding="utf-8"))
inventory = {r["path"]: r for r in json.loads((HERE / "audit" / "inventory.json").read_text(encoding="utf-8"))["records"]}
selected = json.loads((HERE / "pilot.json").read_text(encoding="utf-8"))["documents"]
if [x["path"] for x in review["documents"]] != selected:
    raise RuntimeError("Reviewed pilot order differs from selected pilot")
records = []
for item in review["documents"]:
    path = ROOT / item["path"]
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != inventory[item["path"]]["sha256"]:
        raise RuntimeError(f"Source changed after audit: {path}")
    records.append({**item, "sha256": digest,
                    "pages": inventory[item["path"]]["pages"]})
freeze = {"scope": review["freeze_scope"], "records": records,
          "final_thesis_corpus_frozen": False,
          "unresolved": ["judgment source URLs", "publication dates", "official translation and legal-version verification", "remaining candidate judgments"]}
freeze["freeze_hash"] = hashlib.sha256(json.dumps(freeze, sort_keys=True).encode()).hexdigest()
(HERE / "pilot_freeze.json").write_text(json.dumps(freeze, indent=2), encoding="utf-8")
print(freeze["freeze_hash"])
