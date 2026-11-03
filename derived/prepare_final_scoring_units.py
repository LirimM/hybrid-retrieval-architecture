"""Prepare lossless, reviewable fact-unit partitions of the frozen final references."""
from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

from evaluation_core import BENCH, Gold, canonical, load, sha, verify_hash
from evaluate_benchmark import write_json

CANDIDATE = BENCH / "final_test_atomic_units_v1.candidate.json"
DECISIONS = BENCH / "final_test_atomic_units_v1.decisions.csv"
APPROVED = BENCH / "final_test_atomic_units_v1.approved.json"
REVIEW = BENCH / "final_test_atomic_units_v1.review.md"

# Explicit boundaries before exact phrases in each approved reference. These are
# semantic authoring decisions, not an automatic sentence-splitting heuristic.
# All characters remain assigned, so conjunctions/limitations cannot disappear.
CUTS = {
    "FT-B1-01": ["the Court found", "challenged Supreme"],
    "FT-B1-02": ["beginning and duration", "no hearing violated", "appellate judgment invalidated", "and remanded"],
    "FT-B1-03": ["Court found", "Supreme Court revision", "and remanded"],
    "FT-B1-04": ["that failure denied"],
    "FT-B1-05": ["no hearing at", "factual and legal", "appellate panel", "Article 31 violation"],
    "FT-B1-06": ["Article 31 violation", "the Article 24"],
    "FT-B1-07": ["alternative expert", "and the parties", "the challenged appellate"],
    "FT-B1-08": ["Article 31 violation", "KI73/24:", "no substantiated", "Contrast rests"],
    "FT-B1-09": ["The later audit", "and the applicant", "The Constitutional Court", "and 31."],
    "FT-B1-10": ["dismissal as moot", "and 32."],
    "FT-B1-11": ["postal submission controlled", "rejection infringed"],
    "FT-B1-12": ["corrected the application", "and acted within", "no Article 31", "KI121/23:", "Under Article 224(2)", "exercising merits-decision"],
    "FT-B1-13": ["state authorities had", "the fatal illness", "and the Court found", "KI19/26:", "obtained further", "and allowed evidentiary", "An autopsy was", "but other evidence", "The Court found", "and no substantiated"],
    "FT-B1-14": ["privileges on", "disability discrimination", "Federation,"],
    "FT-B1-15": ["conditional civil", "women–men equality", "Luxembourg:", "law specifies", "women–men rights", "and state action"],
    "FT-B1-16": ["decisions accompanied"],
    "FT-B2-01": [],
    "FT-B2-02": ["court filing", "Supreme Court’s contrary"],
    "FT-B2-03": ["evidence also", "testimony not", "Court found", "but gave a declaratory", "without annulling"],
    "FT-B2-04": ["lack of reasons"],
    "FT-B2-05": ["Article 31 violation"],
    "FT-B2-06": ["could not request", "lost procedural"],
    "FT-B2-07": ["Article 31 reasoned"],
    "FT-B2-08": ["Article 187(2)", "failure to notify", "KI113/25:", "it arrived", "addressed substantive", "influenced the judgment", "and was not disclosed", "Joint distinction:"],
    "FT-B2-09": ["The dispute concerned", "the regular courts'", "No Article 46", "KI185/21:", "Absence of compensation", "and an Article 46"],
    "FT-B2-10": ["Municipality of Prishtina", "KI266/24:", "courts reopened", "Article 31 was", "and the arbitration award", "Joint distinction:"],
    "FT-B2-11": ["remedies may"],
    "FT-B2-12": ["underlying appeal"],
    "FT-B2-13": ["The Constitutional Court"],
    "FT-B2-14": ["judicial authority", "no death sentence"],
    "FT-B2-15": ["and review of", "Netherlands:", "representation in", "and statutory legal aid"],
    "FT-B2-16": ["defence is", "appropriate means", "Germany Article 19(4):"],
    "FT-B3-01": ["Joint Panel mechanism", "legal-certainty defect"],
    "FT-B3-02": ["A.Q. was", "Article 54(1)", "the applicant was"],
    "FT-B3-03": ["found incorrect", "and used Article"],
    "FT-B3-04": ["Article 12 requires"],
    "FT-B3-05": ["S.B. not", "the refusals were", "and did not make"],
    "FT-B3-06": ["the Court found"],
    "FT-B3-07": ["KI272/23:", "so rejection violated", "shared legal relation"],
    "FT-B3-08": ["The applicant could", "which were neither", "the proceedings as", "KI18/25:", "testimony was unlawfully", "resulting in", "Other incriminating evidence"],
    "FT-B3-09": ["KI04/24:", "and notify constitutional", "contrast:"],
    "FT-B3-10": ["the Court of Appeals resolved", "violating Article 31", "KI159/25:", "the Basic Court", "no court-established"],
    "FT-B3-11": [],
    "FT-B3-12": ["with the procedure", "The applicant could", "The Constitutional Court"],
    "FT-B3-13": ["and Article 33"],
    "FT-B3-14": [],
    "FT-B3-15": ["right to counsel"],
    "FT-B3-16": ["subject to abuse", "Swedish Instrument:"],
    "FT-B4-01": ["approximately three"],
    "FT-B4-02": ["Court of Appeals", "Article 29(4)"],
    "FT-B4-03": ["legal certainty"],
    "FT-B4-04": ["final binding", "four later", "and 46."],
    "FT-B4-05": ["four acts invalid:", "Commercial 2nd", "Commercial 1st", "Court of Appeals AC"],
    "FT-B4-06": ["complaint was", "facts did not", "/54 violation"],
    "FT-B4-07": ["KI41/22:", "no instance", "appellate panel"],
    "FT-B4-08": ["KI18/24:", "contrast external"],
    "FT-B4-09": ["KI322/25:", "contrast poor"],
    "FT-B4-10": ["separately, interim"],
    "FT-B4-11": ["and remanded", "ordinary courts"],
    "FT-B4-12": ["and case remanded", "Appellate Prosecution"],
    "FT-B4-13": ["distinct Constitutional"],
    "FT-B4-14": ["Danish subjects", "detention requires", "arrested person", "if not promptly", "and bail decision"],
    "FT-B4-15": ["Netherlands:", "judgments provide", "and are pronounced"],
    "FT-B4-16": ["Poland:"],
}

# Make fragments independently intelligible. Every rewrite must be justified by
# its own exact assigned reference range AND the unchanged whole reference.
DISPLAY = {
    ("FT-B1-02", 5): "The appellate judgment was remanded for reconsideration.",
    ("FT-B1-03", 4): "The Supreme Court revision decision was remanded for reconsideration.",
    ("FT-B1-09", 4): "The Constitutional Court found a violation of Article 5.",
    ("FT-B1-09", 5): "The Constitutional Court found a violation of Article 31.",
    ("FT-B1-10", 2): "Dismissal as moot infringed Article 29(4).",
    ("FT-B1-10", 3): "Dismissal as moot infringed Article 32.",
    ("FT-B2-09", 7): "KI185/21: The Court found an Article 46 violation.",
    ("FT-B3-13", 1): "The Article 29 objection was not independently substantiated as a violation.",
    ("FT-B3-13", 2): "The Article 33 objection was not independently substantiated as a violation.",
    ("FT-B4-04", 3): "Four later enforcement/judicial acts were inconsistent with Article 31.",
    ("FT-B4-04", 4): "Four later enforcement/judicial acts were inconsistent with Article 46.",
    ("FT-B4-06", 3): "The facts did not demonstrate a separate Article 32 violation.",
    ("FT-B4-06", 4): "The facts did not demonstrate a separate Article 54 violation.",
    ("FT-B4-05", 2): "Enforcement act P.2054/17 was invalidated.",
    ("FT-B4-05", 3): "Commercial Court Second Instance K.Dh.Shk II.1170/24 was invalidated.",
    ("FT-B4-05", 4): "Commercial Court First Instance KPPP 1033/22 was invalidated.",
    ("FT-B4-05", 5): "Court of Appeals AC 4647/20 was invalidated.",
    ("FT-B4-11", 2): "The Supreme Court judgment CML no.13/2024 was remanded for reconsideration.",
}

FOCUS = {
    "FT-B1-09": "Articles 5 and 31 earn separate credit; draft-report translation must not imply later judicial compliance.",
    "FT-B1-12": "Keep each case's fact/law reasoning, power and outcome attributed correctly; no Supreme Court admission is implied.",
    "FT-B1-13": "Separate actual investigative steps from the circumstance-specific obligation/outcome; no general outside-custody exemption.",
    "FT-B2-08": "Case-specific provenance, timing and non-disclosure are separate; the joint contrast must compare both cases.",
    "FT-B2-09": "Separate Article 46 outcome from proportionality reasoning; omit conflicting licence-expiry dates.",
    "FT-B2-10": "Confirm finality and implementation/reopening are distinct, and that the joint contrast merits its own unit.",
    "FT-B2-13": "The harmonization direction is one conditional duty, not an awarded wage entitlement; wage dates excluded.",
    "FT-B3-08": "Other evidence supports the remedy in KI18/25, not erasure of the violation; use KI113/21 substantive reasoning.",
    "FT-B3-10": "Jurisdiction-specific non-violation is separate from the judgment's other Article 31 violation.",
    "FT-B3-12": "Constitutional compensation right, statutory procedure, eligible period and no actual award are distinct.",
    "FT-B3-13": "Articles 29 and 33 receive separate units for non-substantiation, never operative violations.",
    "FT-B4-04": "Separate Article 31 and Article 46 holdings, retaining common acts and res judicata background.",
    "FT-B4-05": "One unit per invalidated act, plus award identity/finality; no annulment of the award itself.",
    "FT-B4-06": "Articles 32 and 54 receive separate non-violation units; distinguish available/examined remedy from success.",
    "FT-B4-14": "Timing and bail rules are conditional; retain the Greenland qualification and avoid generalizing all detention.",
}


def prepare(gold):
    wanted = {qid for qid, q in gold.questions.items() if q["split"] == "final_test" and q["answerable"]}
    if wanted != set(CUTS):
        raise ValueError("Explicit boundary map must cover all and only 64 answerable questions")
    questions = {}
    for qid in sorted(wanted):
        q = gold.questions[qid]
        ref = q["expected_answer_facts"]
        starts = [0]
        for marker in CUTS[qid]:
            if ref.count(marker) != 1:
                raise ValueError(f"{qid}: boundary must uniquely identify exact reference text: {marker!r}")
            starts.append(ref.index(marker))
        if starts != sorted(set(starts)):
            raise ValueError(f"{qid}: unordered boundaries")
        atoms = []
        for i, (start, end) in enumerate(zip(starts, starts[1:] + [len(ref)]), 1):
            fragment = ref[start:end]
            text = fragment.strip().strip(";,. ")
            # Restore subject attribution for fragments after a case/country label.
            scope_pattern = r"\b(?:KI\d+/\d+|Belgium|Luxembourg|Czech|Netherlands|Italy|Germany Article 19\(4\)|French Declaration|Swedish Instrument|Denmark|Kosovo|Poland):"
            scopes = list(re.finditer(scope_pattern, ref[:start]))
            joint = re.match(r"(?:contrast|shared legal relation|joint distinction)\b", text, re.I)
            if joint:
                text = "Both cases: " + text
            elif scopes and not re.match(scope_pattern, text):
                text = scopes[-1].group() + " " + text
            text = DISPLAY.get((qid, i), text)
            atoms.append({"fact_id": f"F{i}", "text": text, "mandatory": True,
                          "reference_start": start, "reference_end": end, "reference_quote": fragment})
        if "".join(a["reference_quote"] for a in atoms) != ref:
            raise ValueError("Reference text was lost")
        questions[qid] = {"question_hash": sha(canonical(q)), "question": q["question"],
                          "approved_reference": ref, "required_qualifications": q["required_qualifications"],
                          "complete_evidence_set_ids": [s["set_id"] for s in q["complete_evidence_sets"]],
                          "atomic_facts": atoms, "focused_judgment": FOCUS.get(qid, "Confirm unit boundaries and equal credit; preserve the approved scope.")}
    value = {"schema": "final_test_atomic_units_v1", "status": "pending_author_unit_approval",
             "inventory_hash": gold.manifest["inventory_hash"],
             "policy": "Equal credit per mandatory fact within a question; macro question means primary for answer scores; micro pooled counts explicit. Compound identity, condition and enumerated scope remain together when they express one proposition. Qualifiers remain separate and are not additional fact points. Whole approved reference governs fragment interpretation.",
             "negative_question_ids": sorted(qid for qid, q in gold.questions.items() if q["split"] == "final_test" and not q["answerable"]),
             "questions": questions,
             "counts": {"answerable_questions": len(questions), "negative_questions": 16,
                        "fact_units": sum(len(q["atomic_facts"]) for q in questions.values())}}
    value["units_hash"] = sha(canonical(value))
    return value


def review_files(value):
    lines = ["# Final-test scoring-unit review v1", "", "The 80 question wordings, source offsets and approved reference answers remain frozen.",
             "This review approves **scoring granularity**, not a new PDF review. No generated final-test answer has been used.",
             "", f"{value['counts']['answerable_questions']} answerable questions; {value['counts']['fact_units']} proposed mandatory units. The 16 negatives have no answer-fact points.",
             "", "Read the question and whole reference with each unit. An answer need not copy the wording. Units inherit attribution and conditions from the full reference. A list that describes one scope or one dated identity is a single proposition; separate rights, orders and outcomes receive separate points. Qualifications are scored separately, without double-counting fact recall.",
             "", "Record accept/revise/reject and a short reason in `final_test_atomic_units_v1.decisions.csv`. No reviewer or review-date columns. A blanket approval may be given after checking the partition rule and the focused judgments below; no arbitrary waiting period applies.",
             "", "## Focused judgments", ""]
    lines += [f"- **{qid}**: {note}" for qid, note in FOCUS.items()]
    for qid, row in value["questions"].items():
        lines.extend(["", f"## {qid}", "", row["question"], "", "**Approved reference:** " + row["approved_reference"], ""])
        lines += [f"- **{a['fact_id']}**: {a['text']}" for a in row["atomic_facts"]]
        lines += ["", "**Qualifications (separate):** " + row["required_qualifications"],
                  "", "**Review focus:** " + row["focused_judgment"]]
    REVIEW.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    if not DECISIONS.exists():
        with DECISIONS.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=["question_id", "decision", "reason", "candidate_units_hash"], lineterminator="\n")
            writer.writeheader()
            writer.writerows({"question_id": qid, "decision": "pending", "reason": "", "candidate_units_hash": value["units_hash"]} for qid in value["questions"])


def approve(candidate, decisions, output):
    value = load(candidate)
    verify_hash(value, "units_hash")
    if value != prepare(Gold()):
        raise ValueError("Candidate differs from the reproducible current specification")
    with Path(decisions).open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 64 or {r["question_id"] for r in rows} != set(value["questions"]):
        raise ValueError("Approval ledger must contain each answerable question once")
    if any(r["decision"] != "accept" or r["candidate_units_hash"] != value["units_hash"] for r in rows):
        raise ValueError("Resolve pending/revise/reject unit decisions before freezing")
    value["status"] = "author_approved"
    value["approval_ledger_sha256"] = sha(Path(decisions).read_bytes())
    value.pop("units_hash")
    value["units_hash"] = sha(canonical(value))
    write_json(output, value, protect=True)
    Gold(units_path=output)
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "check", "approve"))
    args = parser.parse_args()
    if args.command == "approve":
        value = approve(CANDIDATE, DECISIONS, APPROVED)
    else:
        value = prepare(Gold())
        if args.command == "prepare":
            write_json(CANDIDATE, value, protect=True)
            review_files(value)
        elif load(CANDIDATE) != value:
            raise ValueError("Candidate differs from frozen references or boundary specification")
    print(value["counts"])


if __name__ == "__main__":
    main()
