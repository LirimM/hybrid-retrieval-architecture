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
durable = intake.validate(template)
assert len(durable) >= 8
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
           "evidence_role": "court_assessment", "context_supports": []}
positive = copy.deepcopy(template)
positive["assessments"].append(fixture)
validated = intake.validate(positive)
assert len(validated) == len(durable) + 1
with tempfile.TemporaryDirectory(dir=ART) as temporary:
    with patch.object(graph_builder, "OUT", Path(temporary)), \
         patch.object(intake, "load", return_value=(validated, sha(json.dumps(positive).encode("utf-8")))):
        temporary_index = graph_builder.build_graph()
        assert temporary_index["manual_semantic_assessments"] == len(durable) + 1
        assert temporary_index["semantic_assessments"] == 8 + len(durable) + 1
        assert temporary_index["semantic_assertions"] == 5 * (8 + len(durable) + 1)

for field, altered in (("quote_start", fixture["quote_start"] + 1),
                       ("source_sha256", "0" * 64),
                       ("attribution", "applicant_submission"),
                       ("support_chunk_id", "wrong-chunk"),
                       ("outcome", "no_separate_examination")):
    negative = copy.deepcopy(positive)
    negative["assessments"][-1][field] = altered
    try:
        intake.validate(negative)
    except RuntimeError:
        pass
    else:
        raise AssertionError(f"Invalid semantic intake was admitted: {field}")

bad_context = copy.deepcopy(template)
target = next(row for row in bad_context["assessments"] if row["id"] == "ki11325_adversarial")
target["context_supports"][0]["quote_start"] += 1
try:
    intake.validate(bad_context)
except RuntimeError:
    pass
else:
    raise AssertionError("Invalid second evidence span was admitted")

print(json.dumps({"durable_intake_assessments": len(durable), "synthetic_location_verified": True,
                  "tamper_cases_rejected": 6,
                  "temporary_graph_with_valid_intake": True,
                  "legal_interpretation_automatically_verified": False}, indent=2))
