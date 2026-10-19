"""Exercise the candidate finding intake without writing a legal assertion."""
from __future__ import annotations

import copy
import json
import re
import tempfile
from pathlib import Path
from unittest.mock import patch

from candidate_pipeline import ART, ROOT, sha
import build_candidate_graph as graph_builder
import validate_candidate_semantics as intake

template = json.loads(intake.INTAKE.read_text(encoding="utf-8"))
assert intake.validate(template) == []
seed = json.loads(intake.SEED.read_text(encoding="utf-8"))["assessments"][0]
canonical = (ROOT / "derived" / "adjusted_sources" / "candidate_text" /
             f"{seed['case_id']}.txt").read_text(encoding="utf-8")
match = re.search(r"\s+".join(map(re.escape, seed["anchor"].split())), canonical, re.I)
assert match is not None
fixture = {"id": "synthetic_location_only", "case_id": seed["case_id"],
           "source_path": seed["source_path"], "source_sha256": seed["source_sha256"],
           "page": seed["page"], "support_chunk_id": seed["candidate_support"]["chunk_id"],
           "quote_start": match.start(), "quote_end": match.end(), "quote": match.group(),
           "article": seed["article"], "right": seed["right"], "issue": seed["issue"],
           "outcome": seed["outcome"], "qualification": seed["qualification"],
           "attribution": "court_finding", "review_status": "source_checked",
           "reviewer": "synthetic_test_only", "reviewed_on": "2026-10-20",
           "review_method": "manual_original_pdf_and_adjusted_span",
           "evidence_role": "court_assessment"}
positive = copy.deepcopy(template)
positive["assessments"] = [fixture]
validated = intake.validate(positive)
assert len(validated) == 1
with tempfile.TemporaryDirectory(dir=ART) as temporary:
    with patch.object(graph_builder, "OUT", Path(temporary)), \
         patch.object(intake, "load", return_value=(validated, sha(json.dumps(positive).encode("utf-8")))):
        temporary_index = graph_builder.build_graph()
        assert temporary_index["manual_semantic_assessments"] == 1
        assert temporary_index["semantic_assessments"] == 9
        assert temporary_index["semantic_assertions"] == 45

for field, altered in (("quote_start", fixture["quote_start"] + 1),
                       ("source_sha256", "0" * 64),
                       ("attribution", "applicant_submission"),
                       ("support_chunk_id", "wrong-chunk"),
                       ("outcome", "no_separate_examination")):
    negative = copy.deepcopy(positive)
    negative["assessments"][0][field] = altered
    try:
        intake.validate(negative)
    except RuntimeError:
        pass
    else:
        raise AssertionError(f"Invalid semantic intake was admitted: {field}")

print(json.dumps({"durable_intake_assessments": 0, "synthetic_location_verified": True,
                  "tamper_cases_rejected": 5,
                  "temporary_graph_with_valid_intake": True,
                  "legal_interpretation_automatically_verified": False}, indent=2))
