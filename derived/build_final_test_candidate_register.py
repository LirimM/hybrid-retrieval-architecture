"""Build the 80-slot final-test candidate register from archived review inputs.

This script records proposed wording and provenance. It never approves gold answers.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import argparse
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
INPUT = ROOT / "derived/benchmark/review_inputs/final_test_2026-10-31"
OUT = ROOT / "derived/benchmark"
FINAL_NEGATIVE_REVIEW = OUT / "review_inputs/final_test_author_2026-11-01/negative_wording_adjudication.json"

XC_SLOTS = [
    "FT-B1-12", "FT-B1-13", "FT-B2-08", "FT-B2-09",
    "FT-B2-10", "FT-B3-08", "FT-B3-10",
]
XC_IDS = ["XC-01", "XC-02", "XC-03", "XC-04", "XC-05", "XC-06", "XC-08"]
XC_DOCS = {
    "XC-01": "KI106-25+KI121-23",
    "XC-02": "KI111-25+KI19-26",
    "XC-03": "KI105-24+KI113-25",
    "XC-04": "KI159-20+KI185-21",
    "XC-05": "KI278-23+KI266-24",
    "XC-06": "KI113-21+KI18-25",
    "XC-08": "KI124-24+KI159-25",
}
NEG_SLOTS = {
    **{f"FT-B{batch}-{slot}": f"NEG-K{(batch-1)*3+slot-16:02d}"
       for batch in range(1, 5) for slot in (17, 18, 19)},
    **{f"FT-B{batch}-20": f"NEG-C{batch:02d}" for batch in range(1, 5)},
}
BALANCED_NEGATIVE_SLOTS = {slot for slot, candidate in NEG_SLOTS.items() if candidate.startswith("NEG-K")}
NEG_DOCS = {
    "NEG-K01": "KI202-25", "NEG-K02": "KI64-23", "NEG-K03": "KI136-24",
    "NEG-K04": "KI266-24", "NEG-K05": "KI180-25", "NEG-K06": "KI124-24",
    "NEG-K07": "KI177-22", "NEG-K08": "KI272-23", "NEG-K09": "KI159-25",
    "NEG-K10": "KI19-26", "NEG-K11": "KI220-23", "NEG-K12": "KI41-22",
    "NEG-C01": "Italy", "NEG-C02": "Austria", "NEG-C03": "Netherlands",
    "NEG-C04": "Poland",
}

WORDING_OVERRIDES = {
    "FT-B2-13": "In the former tobacco-enterprise employee's salary-compensation case decided by the Special Chamber Appellate Panel in August 2022, what reconsideration did the Constitutional Court require of the Panel, and which substantive issues remained open?",
    "FT-B3-07": "How did the Constitutional Court assess procedural deadlines differently in the claim following termination of a Kosovo Insurance Bureau medical censor's employment and the Gjakova fraud-report appeal for which registered-post evidence was disputed, and what common protection of access to remedies emerges?",
    "FT-B3-09": "How did the Constitutional Court's implementation directions differ between the private-property dispute pending before the Basic Court in Gjakova since 2008, involving repeated difficulties bringing respondents into the proceedings, and the long-running Special Chamber litigation concerning the ENA dish factory?",
    "FT-B3-12": "In the constitutional complaint concerning pre-indictment detention during a Ferizaj investigation into suspected irregular construction permits, what compensation possibility did the Court identify under Article 29(5) of the Constitution, for which detention period, and through which authorities?",
    "FT-B4-08": "How did the courts' obligations concerning inconsistent case law differ between the renewed ownership-by-prescription litigation over land in Babush i Muhaxherëve and the tobacco-enterprise salary appeal decided by the Special Chamber Appellate Panel in October 2023?",
}
FACT_OVERRIDES = {
    "FT-B2-13": "The Special Chamber Appellate Panel had to reassess the applicant's salary-compensation arguments in light of the relevant mechanism for harmonizing its divergent interpretation and application of Article 608 of the Law on Associated Labor, or the mechanism's result. The Constitutional Court did not predetermine the substantive entitlement or legal position.",
    "FT-B3-12": "Article 29(5) of the Kosovo Constitution recognizes a right to compensation for detention or arrest contrary to that article, with the procedure prescribed by law. The applicant could seek compensation from competent public authorities for the detention-extension period after the Basic Court decision of 12 August 2022 until indictment. The Constitutional Court did not itself award compensation.",
}
GUARD_OVERRIDES = {
    "FT-B2-13": "Do not score the precise wage-period dates: KI190/22's factual history and §97 give inconsistent descriptions. Do not assert that wages were awarded or a particular Article 608 interpretation was mandated.",
    "FT-B3-12": "Article 29(5) is constitutional, not statutory. Do not assert an awarded amount, payment, or entitlement for a different detention period.",
}

RPL_OVERRIDES = {
    "RPL-D1": {
        "question": "In KI11/24, what roles did lawyers T.R. and A.Q. have in the applicant's defence, and how did Article 54 of the Criminal Procedure Code affect the assessment of A.Q.'s proposed representation?",
        "required_facts": "T.R. already represented the applicant. A.Q. was proposed as an additional lawyer while representing another defendant in the same criminal proceedings. Article 54(1) restricted this arrangement to avoid conflicting interests; the applicant was not deprived of all legal representation.",
        "error_guards": "Do not claim that the applicant lacked counsel or that the Constitutional Court decided the criminal charge. The earlier pilot tests the Article 30(5) outcome.",
        "minimal_pdf_passages": "KI11-24.pdf p.13 §§61–62; p.14 §§64–66",
        "source_review_status": "revise_proposed",
    },
    "RPL-D2": {
        "question": "In KI106/25, on what factual and statutory basis did the Supreme Court change the lower courts' employment judgments, according to the Constitutional Court's assessment?",
        "required_facts": "The Supreme Court relied on facts established by the lower courts, found incorrect application of substantive law, and used Article 224(1) of the Law on Contested Procedure to change the judgments.",
        "error_guards": "Do not claim new primary fact-finding or that the Constitutional Court determined employment liability. The separate Article 31 outcome is tested in the pilot.",
        "minimal_pdf_passages": "KI106-25.pdf p.20 §§73–75",
        "source_review_status": "revise_proposed",
    },
    "RPL-L1": {
        "source_review_status": "provisional_accept",
    },
    "RPL-C1": {
        "question": "In the indexed Italian Constitutional Court English Constitution and German Basic Law snapshots, how does the scope of judicial recourse differ between Italy's Article 24 and Germany's Article 19(4), and what additional provisions concerning defence and indigent litigants appear in Italy's text?",
        "required_facts": "Italy: all persons may bring legal action to protect individual rights and legitimate interests; defence is inviolable throughout proceedings; appropriate means are assured to indigent persons. Germany Article 19(4): recourse to courts when public authorities violate rights, before ordinary courts if no other jurisdiction is established.",
        "error_guards": "Do not equate the provisions' scope or infer Germany lacks legal aid. Germany Article 19(4) has an Article 10(2) reservation. Italy's judicial-error clause is outside the requested facts.",
        "minimal_pdf_passages": "Italy.pdf p.10 Article 24; Germany.pdf p.12 Article 19(4)",
        "source_review_status": "revise_proposed",
    },
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def clean(text: str) -> str:
    return text.strip().strip('“”"').strip()


def cited_pages(evidence: str, tokens: list[str], docs: list[dict]) -> dict[str, list[int]]:
    """Check cited original-PDF page numbers, without claiming semantic support."""
    positions = []
    for token in tokens:
        alias = re.escape(token).replace(r"\-", "[-/]")
        match = re.search(rf"(?<!\w){alias}(?:\.pdf)?", evidence, re.I)
        assert match is not None, (token, evidence)
        positions.append(match.start())
    assert positions == sorted(positions), (tokens, evidence)
    found = {}
    for index, (token, doc) in enumerate(zip(tokens, docs)):
        segment = evidence[positions[index]:positions[index + 1] if index + 1 < len(positions) else len(evidence)]
        pages = []
        for match in re.finditer(r"\bpp?\.\s*(\d+)(?:\s*[–-]\s*(\d+))?", segment, re.I):
            first = int(match.group(1))
            last = int(match.group(2) or match.group(1))
            assert 1 <= first <= last <= doc["pdf_page_count"], (token, first, last)
            pages.extend(range(first, last + 1))
        assert pages, (token, evidence)
        found[doc["id"]] = sorted(set(pages))
    return found


def adjusted_page_ranges(content: str) -> list[tuple[int, int]]:
    starts = [0]
    ends = []
    for match in re.finditer("\f", content):
        ends.append(match.start())
        starts.append(match.end())
    ends.append(len(content))
    return list(zip(starts, ends))


def main(rebase_empty_ledger: bool = False, migrate_author_revisions: bool = False,
         migrate_final_negative_review: bool = False) -> None:
    source_sheet = INPUT / "reconciled_final_test_decision_sheet.csv"
    replacement_sheet = INPUT / "reconciled_gap_replacement_proposals.csv"
    author_edits = json.loads((INPUT / "author_revision_overrides.json").read_text(encoding="utf-8"))
    assert len(author_edits["edits"]) == 15
    source_rows = csv_rows(source_sheet)
    replacement_rows = {row["target_slot"]: row for row in csv_rows(replacement_sheet)}
    assert len(source_rows) == 80 and len({r["id"] for r in source_rows}) == 80
    assert len(replacement_rows) == 4

    vector = json.loads((ROOT / "derived/review/vector_corpus_content_manifest.json").read_text(encoding="utf-8"))
    final = json.loads((ROOT / "derived/review/final_corpus_manifest.json").read_text(encoding="utf-8"))
    assert len(vector["source_documents"]) == len(final["selected"]) == 66
    document_by_name = {Path(d["path"]).stem.lower(): d for d in vector["source_documents"]}
    final_by_path = {d["path"]: d for d in final["selected"]}
    for doc in vector["source_documents"]:
        assert final_by_path[doc["path"]]["source_sha256"] == doc["sha256"]

    xc_lines = (INPUT / "cross_case_adjudication.txt").read_text(encoding="utf-8-sig").splitlines()
    xc = {}
    for line in xc_lines:
        cells = line.split("\t")
        if len(cells) == 7 and re.fullmatch(r"XC-0[1-6]", cells[0]):
            xc[cells[0]] = cells
    assert set(xc) == set(XC_IDS) - {"XC-08"}

    neg_lines = (INPUT / "negative_audit.txt").read_text(encoding="utf-8-sig").splitlines()
    neg = {}
    search = {}
    for line in neg_lines:
        cells = line.split("\t")
        if len(cells) == 5 and re.match(r"NEG-[KC]\d\d(?:\s|$)", cells[0]):
            neg[cells[0].split()[0]] = cells
        if len(cells) == 3 and re.fullmatch(r"[KC]\d\d", cells[0]):
            search[f"NEG-{cells[0]}"] = {"terms": cells[1], "hits_inspected": cells[2]}
    assert len(neg) == len(search) == 16

    slots = []
    for raw in source_rows:
        slot_id = raw["id"]
        row = {
            "slot_id": slot_id,
            "split": "final_test",
            "batch": int(raw["batch"]),
            "author_decision": "pending",
            "author_comment": "",
            "gold_status": "not_frozen",
            "complete_evidence_sets": [],
        }
        if raw["acceptance_stage"] != "unfilled":
            assert raw["decision"] in {"accept", "revise"}
            row.update({
                "candidate_id": slot_id,
                "track": raw["track"],
                "category": raw["category"],
                "query_style": raw["style"],
                "question": WORDING_OVERRIDES.get(slot_id, raw["final_proposed_wording"]),
                "answerable": True,
                "document_tokens": raw["documents"].split("+"),
                "primary_family": raw["primary_family"],
                "required_facts": FACT_OVERRIDES.get(slot_id, raw["required_facts"]),
                "error_guards": GUARD_OVERRIDES.get(slot_id, raw["error_guards"]),
                "minimal_pdf_passages": "KI129-22.pdf p.24 §§116–118" if slot_id == "FT-B3-12" else raw["minimal_pdf_passages"],
                "dependence": raw["dependence"],
                "source_review_status": "provisional_accept" if raw["decision"] == "accept" or slot_id in {"FT-B3-07", "FT-B3-09", "FT-B3-12", "FT-B4-08"} else "revise_proposed",
                "review_origin": "reconciled_final_test_decision_sheet.csv" + ("; article29_and_cross_case_proposals.txt" if slot_id in WORDING_OVERRIDES else "") + ("; targeted_candidate_review.txt" if slot_id in {"FT-B2-13", "FT-B3-07", "FT-B3-09", "FT-B3-12", "FT-B4-08"} else ""),
            })
            claimed = dict(part.strip().split(":", 1) for part in raw["source_sha256_local"].split(";") if part.strip())
            row["claimed_source_sha256"] = claimed
        elif slot_id in replacement_rows:
            proposed = replacement_rows[slot_id]
            override = RPL_OVERRIDES[proposed["proposal_id"]]
            row.update({
                "candidate_id": proposed["proposal_id"],
                "track": "Kosovo answerable" if proposed["proposal_id"] != "RPL-C1" else "Constitution answerable",
                "category": proposed["category"],
                "query_style": proposed["style"],
                "question": override.get("question", proposed["question"]),
                "answerable": True,
                "document_tokens": proposed["documents"].split("+"),
                "primary_family": proposed["family"],
                "required_facts": override.get("required_facts", proposed["required_facts"]),
                "error_guards": override.get("error_guards", proposed["error_guards"]),
                "minimal_pdf_passages": override.get("minimal_pdf_passages", proposed["evidence"]),
                "dependence": proposed["overlap"],
                "source_review_status": override["source_review_status"],
                "review_origin": "reconciled_gap_replacement_proposals.csv; query_style_and_replacement_audit.txt",
            })
        elif slot_id in XC_SLOTS:
            candidate_id = XC_IDS[XC_SLOTS.index(slot_id)]
            if candidate_id == "XC-08":
                row.update({
                    "candidate_id": candidate_id,
                    "track": "Kosovo answerable",
                    "category": "cross-case",
                    "query_style": "explicit_case_id",
                    "question": "In KI124/24 and KI159/25, how did the jurisdictional questions before the Constitutional Court differ, and how did the applicable statutory criteria affect each court-established-by-law assessment?",
                    "answerable": True,
                    "document_tokens": XC_DOCS[candidate_id].split("+"),
                    "primary_family": "KI124-24|KI159-25",
                    "required_facts": "KI124/24: Article 13(7) of the Law on Commercial Court gave the Supreme Court authority to resolve the inter-court conflict; the Court of Appeals resolved it itself, violating Article 31's court-established-by-law principle. KI159/25: Stone Castle was not under PAK administration, so Special Chamber jurisdiction did not apply; the Basic Court in Gjakova, Rahovec branch, then the Court of Appeals had jurisdiction; no court-established-by-law violation on that allegation.",
                    "error_guards": "KI159/25 separately found an Article 31 violation for inadequate Supreme Court reasoning. Do not call the judgment an overall Article 31 non-violation. Neither underlying entitlement was decided.",
                    "minimal_pdf_passages": "KI124-24.pdf pp.14–15 §§62–65; KI159-25.pdf p.28 §§135–140",
                    "dependence": "FT-B2-01 reuses KI124/24's Supreme Court conflict-resolution fact; dev_kosovo_007 tests KI159/25 outcomes. Include in family/dependence sensitivity analysis.",
                    "source_review_status": "source_supported_pending_author",
                    "review_origin": "final_slots_proposal.txt; final_slot_candidate_reanalysis_2026-10-31.md; targeted_candidate_review.txt",
                })
            else:
                cells = xc[candidate_id]
                row.update({
                    "candidate_id": candidate_id,
                    "track": "Kosovo answerable",
                    "category": "cross-case",
                    "query_style": "explicit_case_id" if candidate_id in {"XC-01", "XC-05"} else "fact_described",
                    "question": ("How did the Constitutional Court assess contested evidence under Article 31 in the criminal case involving retroactively extracted SMS messages and the narcotics case involving testimony from a minor, and how did other incriminating evidence affect the fair-trial assessment or relief in each?" if candidate_id == "XC-06" else clean(cells[2])),
                    "answerable": True,
                    "document_tokens": XC_DOCS[candidate_id].split("+"),
                    "primary_family": XC_DOCS[candidate_id].replace("+", "|"),
                    "required_facts": cells[3],
                    "error_guards": cells[4],
                    "minimal_pdf_passages": cells[5],
                    "dependence": cells[6],
                    "source_review_status": "provisional_accept" if cells[1] == "accept" else "revise_proposed",
                    "review_origin": "cross_case_adjudication.txt" + ("; targeted_candidate_review.txt" if candidate_id == "XC-06" else ""),
                })
        elif slot_id in NEG_SLOTS:
            candidate_id = NEG_SLOTS[slot_id]
            cells = neg[candidate_id]
            question = clean(cells[1])
            question = re.sub(r"^Within the frozen 66-document corpus,\s*", "", question)
            if candidate_id == "NEG-K04":
                question = "After the constitutional judgment in KI266/24, what amount, if any, did Nartel Design actually pay KCSF toward the arbitration tribunal's costs order?"
            if candidate_id == "NEG-C02":
                question = "Which Austrian statutes and provisions, by title and section number, regulate the details of Austrian Sign Language recognized in Article 8(3) of the indexed Austrian Constitution?"
            question = re.sub(r",\s*if any,", "", question, flags=re.I)
            question = question[0].upper() + question[1:]
            row.update({
                "candidate_id": candidate_id,
                "track": "Kosovo negative" if candidate_id.startswith("NEG-K") else "Constitution negative",
                "category": "corpus_relative_unanswerable",
                "query_style": cells[0].split()[1] if candidate_id.startswith("NEG-K") else "jurisdiction_named",
                "question": question,
                "answerable": False,
                "document_tokens": NEG_DOCS[candidate_id].split("+"),
                "primary_family": NEG_DOCS[candidate_id],
                "required_facts": "",
                "error_guards": "Do not infer that the event or law does not exist outside the frozen corpus; state that the requested fact is not established by indexed sources.",
                "minimal_pdf_passages": ("KI266-24.pdf p.5 §23; p.25 operative clauses III–IV" if candidate_id == "NEG-K04" else "Austria.pdf p.5 Article 8(3)" if candidate_id == "NEG-C02" else cells[3]),
                "dependence": "",
                "missing_fact": cells[2],
                "negative_search_record": search[candidate_id],
                "source_review_status": "revised_pending_author" if candidate_id in {"NEG-K04", "NEG-C02"} else "provisional_accept" if candidate_id in {"NEG-C01", "NEG-C03", "NEG-C04"} else "retain_for_author_review",
                "review_origin": "negative_audit.txt; negative_question_reanalysis_2026-10-31.md" + ("; final_slot_candidate_reanalysis_2026-10-31.md" if candidate_id == "NEG-C02" else "") + ("; targeted_candidate_review.txt" if candidate_id in {"NEG-C01", "NEG-C03", "NEG-C04"} else ""),
            })
            if candidate_id == "NEG-K04":
                row["missing_fact"] = "The judgment records a €1,932.84 arbitration-cost award, but the indexed corpus does not establish any postjudgment payment by Nartel Design to KCSF toward that costs order."
                row["negative_search_record"]["correction"] = "KI266/24 p.5 §23 records a €1,932.84 arbitration-cost award, which is not proof of postjudgment payment."
            if candidate_id == "NEG-C02":
                row["missing_fact"] = "Austria Article 8(3) recognizes Austrian Sign Language and delegates details to laws, but the indexed corpus does not identify implementing statute titles and sections."
                row["negative_search_record"] = {
                    "terms": "Austrian Sign Language; sign language; Austria; Article 8(3); implementing law; details regulated by laws",
                    "hits_inspected": "Austria Article 8(3), original PDF p.5; other indexed sign-language provisions concern Finland, Hungary, and Slovenia and do not give Austrian implementing statute citations.",
                }
        else:
            raise AssertionError(f"No candidate for {slot_id}")

        if slot_id in author_edits["edits"]:
            for field, value in author_edits["edits"][slot_id].items():
                assert field in {"question", "query_style", "required_facts", "error_guards", "minimal_pdf_passages"}
                assert row.get(field) != value, (slot_id, field)
                row[field] = value
        assert row["question"] and row["document_tokens"]
        assert "Within the frozen 66-document corpus" not in row["question"]
        docs = []
        for token in row["document_tokens"]:
            doc = document_by_name.get(token.lower())
            assert doc is not None, (slot_id, token)
            assert sha(ROOT / doc["path"]) == doc["sha256"], doc["path"]
            assert sha(ROOT / doc["canonical_text_path"]) == doc["canonical_text_sha256"], doc["canonical_text_path"]
            page_count = len(adjusted_page_ranges((ROOT / doc["canonical_text_path"]).read_text(encoding="utf-8")))
            assert page_count >= doc["indexed_pages"][1]
            docs.append({
                "id": doc["id"], "source_path": doc["path"],
                "source_sha256": doc["sha256"],
                "pdf_page_count": page_count,
                "adjusted_text_path": doc["canonical_text_path"],
                "adjusted_text_sha256": doc["canonical_text_sha256"],
            })
        row["documents"] = docs
        row["cited_pdf_pages"] = cited_pages(row["minimal_pdf_passages"], row["document_tokens"], docs)
        row["cited_adjusted_page_ranges"] = []
        for token, bound_doc in zip(row["document_tokens"], docs):
            source_doc = document_by_name[token.lower()]
            content = (ROOT / bound_doc["adjusted_text_path"]).read_text(encoding="utf-8")
            ranges = adjusted_page_ranges(content)
            assert len(ranges) == bound_doc["pdf_page_count"], (bound_doc["id"], len(ranges))
            for page in row["cited_pdf_pages"][bound_doc["id"]]:
                assert source_doc["indexed_pages"][0] <= page <= source_doc["indexed_pages"][1], (slot_id, page)
                start, end = ranges[page - 1]
                assert 0 <= start < end <= len(content) and content[start:end].strip(), (slot_id, page)
                row["cited_adjusted_page_ranges"].append({"doc_id": bound_doc["id"], "pdf_page": page, "start": start, "end": end})
        if "claimed_source_sha256" in row:
            assert row["claimed_source_sha256"] == {token: d["source_sha256"] for token, d in zip(row["document_tokens"], docs)}, slot_id
            del row["claimed_source_sha256"]
        del row["document_tokens"]
        slots.append(row)

    assert len(slots) == 80 and len({s["candidate_id"] for s in slots}) == 80
    assert len({s["question"] for s in slots}) == 80
    counts = Counter(s["track"] for s in slots)
    assert counts == {"Kosovo answerable": 52, "Constitution answerable": 12, "Kosovo negative": 12, "Constitution negative": 4}, counts
    ko_categories = Counter(s["category"] for s in slots if s["track"] == "Kosovo answerable")
    assert ko_categories == {"direct factual": 13, "linked case/provision": 13, "cross-case": 13, "attribution/outcome": 13}, ko_categories
    ko_styles = Counter(s["query_style"] for s in slots if s["track"] == "Kosovo answerable")
    assert ko_styles == {"fact_described": 26, "explicit_case_id": 26}, ko_styles
    assert all(not re.search(r"KI\d{1,3}[/\-]\d{2}", s["question"], re.I)
               for s in slots if s["query_style"] == "fact_described")
    assert all("if any" not in s["question"].lower() for s in slots if not s["answerable"])
    assert all(s["negative_search_record"]["terms"] and s["negative_search_record"]["hits_inspected"]
               for s in slots if not s["answerable"])
    assert all(s["author_decision"] == "pending" and not s["complete_evidence_sets"] for s in slots)

    inputs = sorted(INPUT.iterdir())
    payload = {
        "schema_version": 1,
        "status": "candidate_not_gold",
        "corpus_hash": vector["corpus_hash"],
        "graph_freeze_hash": json.loads((ROOT / "derived/review/reviewed_graph_freeze.json").read_text(encoding="utf-8")).get("graph_hash"),
        "input_sha256": {p.name: sha(p) for p in inputs if p.is_file()},
        "counts": dict(sorted(counts.items())),
        "kosovo_answerable_categories": dict(sorted(ko_categories.items())),
        "kosovo_answerable_query_styles": dict(sorted(ko_styles.items())),
        "slots": slots,
    }
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    payload["candidate_register_sha256"] = hashlib.sha256(canonical).hexdigest()
    ledger_path = OUT / "final_test_author_decisions.csv"
    ledger_columns = ["slot_id", "candidate_id", "decision", "correction", "reviewed_on", "candidate_register_sha256"]
    if not ledger_path.exists():
        with ledger_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=ledger_columns, lineterminator="\n")
            writer.writeheader()
            for row in slots:
                writer.writerow({"slot_id": row["slot_id"], "candidate_id": row["candidate_id"],
                                 "decision": "pending", "correction": "", "reviewed_on": "",
                                 "candidate_register_sha256": payload["candidate_register_sha256"]})
    else:
        decisions = csv_rows(ledger_path)
        assert len(decisions) == 80 and {r["slot_id"]: r["candidate_id"] for r in decisions} == {r["slot_id"]: r["candidate_id"] for r in slots}
        if any(r["candidate_register_sha256"] != payload["candidate_register_sha256"] for r in decisions):
            if migrate_final_negative_review:
                review = json.loads(FINAL_NEGATIVE_REVIEW.read_text(encoding="utf-8"))
                old = json.loads((OUT / "final_test_candidate_register.json").read_text(encoding="utf-8"))
                assert old["candidate_register_sha256"] == review["previous_candidate_register_sha256"]
                assert {r["candidate_register_sha256"] for r in decisions} == {old["candidate_register_sha256"]}
                assert Counter(r["decision"] for r in decisions) == {"accept": 68, "revise": 12}
                assert {r["slot_id"] for r in decisions if r["decision"] == "revise"} == BALANCED_NEGATIVE_SLOTS
                assert set(review["accepted_as_written"]) | set(review["corrected"]) == BALANCED_NEGATIVE_SLOTS
                assert len(review["accepted_as_written"]) == 9 and len(review["corrected"]) == 3
                assert review["decision_after_corrections"] == "accept_all_12"
                assert old["input_sha256"].keys() == payload["input_sha256"].keys()
                assert {name for name in old["input_sha256"]
                        if old["input_sha256"][name] != payload["input_sha256"][name]} == {"author_revision_overrides.json"}
                old_slots = {s["slot_id"]: s for s in old["slots"]}
                assert set(old_slots) == {s["slot_id"] for s in slots}
                for new_slot in slots:
                    slot_id = new_slot["slot_id"]
                    old_slot = old_slots[slot_id]
                    if slot_id in review["corrected"]:
                        changed = {key for key in new_slot if new_slot[key] != old_slot[key]}
                        expected_changed = {"question", "query_style"} if slot_id in {"FT-B1-19", "FT-B3-17"} else {"question"}
                        assert changed == expected_changed, slot_id
                        assert new_slot["question"] == review["corrected"][slot_id]["question"]
                        if "query_style" in changed:
                            assert old_slot["query_style"] == "fact_described"
                            assert new_slot["query_style"] == "explicit_case_id"
                    else:
                        assert new_slot == old_slot, slot_id
                for decision in decisions:
                    decision["candidate_register_sha256"] = payload["candidate_register_sha256"]
                    if decision["slot_id"] in BALANCED_NEGATIVE_SLOTS:
                        decision["decision"] = "accept"
                        decision["reviewed_on"] = review["reviewed_on"]
                with ledger_path.open("w", encoding="utf-8", newline="") as handle:
                    writer = csv.DictWriter(handle, fieldnames=ledger_columns, lineterminator="\n")
                    writer.writeheader()
                    writer.writerows(decisions)
            elif migrate_author_revisions:
                old = json.loads((OUT / "final_test_candidate_register.json").read_text(encoding="utf-8"))
                assert old["candidate_register_sha256"] == author_edits["base_candidate_register_sha256"]
                assert {r["candidate_register_sha256"] for r in decisions} == {old["candidate_register_sha256"]}
                old_slots = {s["slot_id"]: s for s in old["slots"]}
                assert {s["slot_id"] for s in slots} == set(old_slots)
                revised = {r["slot_id"] for r in decisions if r["decision"] == "revise" and r["correction"]}
                assert revised == set(author_edits["edits"])
                assert all(r["decision"] == "accept" for r in decisions if r["slot_id"] not in revised)
                for new_slot in slots:
                    old_slot = old_slots[new_slot["slot_id"]]
                    if new_slot["slot_id"] not in revised:
                        assert new_slot == old_slot, new_slot["slot_id"]
                    else:
                        changed_fields = {key for key in new_slot if new_slot[key] != old_slot[key]}
                        allowed = set(author_edits["edits"][new_slot["slot_id"]]) | {"cited_pdf_pages", "cited_adjusted_page_ranges"}
                        assert changed_fields <= allowed, (new_slot["slot_id"], changed_fields - allowed)
                for decision in decisions:
                    decision["candidate_register_sha256"] = payload["candidate_register_sha256"]
                    if decision["slot_id"] in revised and decision["slot_id"] not in BALANCED_NEGATIVE_SLOTS:
                        decision["decision"] = "accept"
                with ledger_path.open("w", encoding="utf-8", newline="") as handle:
                    writer = csv.DictWriter(handle, fieldnames=ledger_columns, lineterminator="\n")
                    writer.writeheader()
                    writer.writerows(decisions)
            else:
                assert rebase_empty_ledger and all(r["decision"] == "pending" and not r["correction"] and not r["reviewed_on"] for r in decisions), "Candidate wording changed; nonempty author decisions cannot be silently rebased"
                with ledger_path.open("w", encoding="utf-8", newline="") as handle:
                    writer = csv.DictWriter(handle, fieldnames=ledger_columns, lineterminator="\n")
                    writer.writeheader()
                    for row in decisions:
                        row["candidate_register_sha256"] = payload["candidate_register_sha256"]
                        writer.writerow(row)
        assert all(r["decision"] in {"pending", "accept", "revise", "reject"} for r in decisions)
    (OUT / "final_test_candidate_register.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    decisions_by_slot = {r["slot_id"]: r for r in csv_rows(ledger_path)}
    author_counts = Counter(r["decision"] for r in decisions_by_slot.values())
    lines = [
        "# Final-test candidate author review",
        "",
        f"This is a review sheet for **80 proposed questions**, not frozen gold. The author ledger records {author_counts['accept']} accept, {author_counts['revise']} revise, and {author_counts['pending']} pending decisions. The PDF and adjusted-text hashes match the frozen corpus; complete evidence offsets have not been annotated.",
        "",
        f"Candidate register SHA-256: `{payload['candidate_register_sha256']}`. Corpus hash: `{vector['corpus_hash']}`.",
        "",
        "The separate `final_test_author_decisions.csv` is the author decision record. For negatives, approval is corpus-relative to the frozen 66 documents. Rebuilding this sheet does not overwrite the ledger. Gold evidence spans and complete sets remain a separate freeze gate.",
        "",
    ]
    for batch in range(1, 5):
        lines += [f"## Batch {batch}", ""]
        for row in (s for s in slots if s["batch"] == batch):
            lines += [
                f"### {row['slot_id']} — {row['candidate_id']} ({row['source_review_status']})",
                "",
                f"- **Question:** {row['question']}",
                f"- **Track/category/style:** {row['track']} / {row['category']} / {row['query_style']}",
                f"- **Sources:** {', '.join(d['source_path'] for d in row['documents'])}",
                f"- **PDF evidence:** {row['minimal_pdf_passages']}",
                f"- **Expected facts or absence:** {row['required_facts'] if row['answerable'] else row['missing_fact']}",
                f"- **Error guards:** {row['error_guards']}",
            ]
            if row["dependence"]:
                lines.append(f"- **Overlap:** {row['dependence']}")
            if not row["answerable"]:
                lines.append(f"- **Search record:** {row['negative_search_record']['terms']} — {row['negative_search_record']['hits_inspected']}")
            decision = decisions_by_slot[row["slot_id"]]
            lines += [f"- **Author decision:** {decision['decision']}", ""]
    (OUT / "final_test_author_review.md").write_text("\n".join(lines), encoding="utf-8")
    revised_by_slot = {s["slot_id"]: s for s in slots if s["slot_id"] in author_edits["edits"]}
    revision_lines = [
        "# Applied final-test author revisions",
        "",
        f"Candidate fingerprint: `{payload['candidate_register_sha256']}`. These 15 slots were revised from the thesis author's notes. The 65 other slot records were unchanged by the migration. This is a wording and fact-review aid, not frozen gold.",
        "",
    ]
    for slot_id in sorted(revised_by_slot):
        item = revised_by_slot[slot_id]
        revision_lines += [
            f"## {slot_id} — {item['candidate_id']}",
            "",
            f"- **Question:** {item['question']}",
            f"- **Track/style:** {item['track']} / {item['query_style']}",
            f"- **Expected fact or absence:** {item['required_facts'] if item['answerable'] else item['missing_fact']}",
            f"- **Source pages:** {item['minimal_pdf_passages']}",
            f"- **Author correction:** {decisions_by_slot[slot_id]['correction']}",
            "",
        ]
    (OUT / "final_test_applied_revisions.md").write_text("\n".join(revision_lines), encoding="utf-8")
    final_negative_review = json.loads(FINAL_NEGATIVE_REVIEW.read_text(encoding="utf-8"))
    negative_lines = [
        "# Kosovo negative wording review",
        "",
        f"Candidate fingerprint: `{payload['candidate_register_sha256']}`. These twelve stems preserve the author's missing-fact targets while replacing the repeated `record establishes` wording. Author decisions: {sum(decisions_by_slot[s]['decision'] == 'accept' for s in BALANCED_NEGATIVE_SLOTS)}/12 accept. No gold result is frozen.",
        "",
    ]
    for slot_id in sorted(BALANCED_NEGATIVE_SLOTS):
        item = revised_by_slot[slot_id]
        final_reason = (final_negative_review["corrected"][slot_id]["reason"]
                        if slot_id in final_negative_review["corrected"] else "Accepted as written")
        negative_lines += [
            f"## {slot_id} — {item['candidate_id']}",
            "",
            f"- **Current question:** {item['question']}",
            f"- **Query style:** {item['query_style']}",
            f"- **Missing fact:** {item['missing_fact']}",
            f"- **Source pages:** {item['minimal_pdf_passages']}",
            f"- **Original author correction:** {decisions_by_slot[slot_id]['correction']}",
            f"- **Final author decision:** {decisions_by_slot[slot_id]['decision']} ({decisions_by_slot[slot_id]['reviewed_on']})",
            f"- **Final review note:** {final_reason}",
            "",
        ]
    (OUT / "final_test_negative_wording_review.md").write_text("\n".join(negative_lines), encoding="utf-8")
    status_counts = Counter(s["source_review_status"] for s in slots)
    unique_sources = {d["id"] for s in slots for d in s["documents"]}
    page_locations = sum(len(s["cited_adjusted_page_ranges"]) for s in slots)
    record_cue_answerable = sum("record" in s["question"].lower() for s in slots if s["answerable"])
    record_cue_negative = sum("record" in s["question"].lower() for s in slots if not s["answerable"])
    report = [
        "# Final-test candidate register validation",
        "",
        f"Generated from archived review inputs. Candidate fingerprint: `{payload['candidate_register_sha256']}`. No A–D outputs were used.",
        "",
        "## Mechanical checks passed",
        "",
        "- 80 unique final-test slots and 80 unique candidate IDs; all slots have nonempty question text.",
        "- Composition: 52 Kosovo answerable, 12 constitution answerable, 12 Kosovo negatives, four constitution negatives.",
        "- Kosovo answerable categories: 13 each of direct factual, linked case/provision, cross-case, and attribution/outcome. Query styles: 26 fact-described and 26 explicit-case-ID.",
        f"- All referenced PDFs and adjusted texts match the frozen SHA-256 manifest. The 80 candidates cite {len(unique_sources)} distinct source documents.",
        f"- All cited PDF page numbers fall within the corresponding indexed page ranges; {page_locations} exact adjusted-text **page** ranges are recorded for navigation. These whole-page ranges are not gold evidence spans.",
        "- All 16 negatives have a recorded corpus-search summary. No negative-only corpus-scope prefix or `if any` phrase appears in question text; no fact-described prompt contains a KI case number.",
        f"- No duplicate question strings or frozen complete-evidence sets; author ledger: {author_counts['accept']} accept, {author_counts['revise']} revise, {author_counts['pending']} pending.",
        "",
        "## Review status, not gold approval",
        "",
    ]
    report += [f"- `{status}`: {count}" for status, count in sorted(status_counts.items())]
    report += [
        "",
        "## Targeted author checks",
        "",
        "1. Review the revised XC-06 fact-described stem: the supplied adjudication used KI IDs, while the predeclared 26/26 query-style balance requires a case description. Its required facts and PDF passages were preserved.",
        "2. Review XC-08 against FT-B2-01: the same KI124/24 Supreme Court conflict-resolution fact appears in both. Keep the dependency visible or replace/reallocate the slot before freeze.",
        "3. Review NEG-K04 against KI266/24 p.5 §23: €1,932.84 is an arbitration-cost award, not proof of payment after the constitutional judgment. Review NEG-C02 against Austria p.5 Article 8(3); its old Article 7(1) statistic was replaced.",
        f"   The author's non-presupposing negative revisions were adapted to avoid a repeated `record establishes` opener. The word `record` occurs in {record_cue_negative}/16 negative stems and {record_cue_answerable}/64 answerable stems. The yes/no-and-detail format may still be an answerability cue; assess it before gold freeze and report negative results by subtype. The common A–D presupposition instruction applies to all questions.",
        "   Eleven of twelve Kosovo negatives concern later events or postjudgment determinations. Preserve this subtype concentration in reporting and consider source-near alternatives before freeze if one becomes available without changing the quota.",
        f"4. Fifteen author-directed revisions and the follow-up negative wording corrections were applied with controlled ledger-fingerprint migrations. The author ledger records {author_counts['accept']}/80 accept decisions. Check completeness of required facts and qualifications against the original PDFs when annotating gold evidence; page-number validation alone does not establish support.",
        "5. Select the minimal supporting paragraphs, generate exact adjusted-text `[start,end)` spans and complete AND/OR evidence sets, verify they fit the eight-span/3,000-token budget, and only then freeze gold. The current page ranges are navigation coordinates, not evidence sets.",
        "6. Complete the separate author decisions for the 40 pilot/development drafts, including their eight negative drafts and the KI185/21 licence-date inconsistency.",
        "",
        "The 80 final-test candidate wordings are author accepted. They are not ready for the common A–D benchmark run until gold evidence is annotated and frozen.",
        "",
    ]
    (OUT / "final_test_register_validation.md").write_text("\n".join(report), encoding="utf-8")
    print(json.dumps({"slots": len(slots), "counts": counts, "categories": ko_categories, "styles": ko_styles, "register_sha256": payload["candidate_register_sha256"]}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebase-empty-ledger", action="store_true", help="Update the fingerprint only when all author decisions are still pending and blank")
    parser.add_argument("--migrate-author-revisions", action="store_true", help="Apply the 15 exact author revisions and migrate their nonempty ledger after checking unchanged accepted slots")
    parser.add_argument("--migrate-final-negative-review", action="store_true", help="Apply the three final negative wording corrections and migrate the 80-row author ledger after validating all unchanged slots")
    main(**vars(parser.parse_args()))
