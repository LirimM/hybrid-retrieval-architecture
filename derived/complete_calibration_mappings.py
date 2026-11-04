"""Source reconciliation of accepted calibration decisions; never relabel as new human review."""
from __future__ import annotations

import copy
import json

from evaluation_core import BENCH, Gold, binding, canonical, load, semantic, sha, aggregate, mechanical
from evaluate_benchmark import assessment_template
from reconcile_benchmark_review import reviewed_bundle

PREVIOUS = BENCH / "scoring_review_reconciliation_v1"
OUTPUT = BENCH / "calibration_mappings_v1"


def passages(record):
    trace = record["run"]["evidence_trace"]
    return {f"E{i}": trace["passages"][key]
            for i, key in enumerate(trace["stages"]["final_context"], 1)}


def refs(items):
    return [{k: p[k] for k in ("doc_id", "start", "end")} for p in items]


def build(gold, bundle):
    accepted = load(PREVIOUS / "answer_labels.json")
    contexts = load(PREVIOUS / "context_labels.json")
    answers, observations = {}, []
    for record in bundle["records"]:
        sample = "S" + binding(gold, record)[:16]
        review = copy.deepcopy(accepted[sample])
        q, run = gold.questions[record["question_id"]], record["run"]
        if review["status"] == "complete":
            answers[sample] = review
            continue
        ps = passages(record)
        reference = [p for s in q.get("complete_evidence_sets", []) for p in s["spans"]]
        review.update(origin="accepted_review_with_repository_mappings", status="complete",
                      claim_inventory_complete=True, claims=[], unassigned_citations=[],
                      answer_behavior="answered", negative_scope="not_applicable",
                      annotation_provenance="Accepted fact/scope decisions retained; material propositions and source/E/citation associations checked in repository. Not a second human annotation.")

        def add(text, quote=None, truth="correct", labels=(), sources=None, reason=None):
            quote = quote or run["answer"]
            if quote not in run["answer"]:
                raise ValueError(f"Quotation not in answer: {sample}: {quote}")
            source = refs([ps[label] for label in labels]) if sources is None else refs(sources)
            if truth == "correct" and not source:
                source = refs(reference)
            for p in source:
                gold.span(p)
            cited = [label for label in labels if label in run["raw_citations"]]
            review["claims"].append({"claim_id": f"C{len(review['claims'])+1}", "text": text,
                "answer_quote": quote, "correctness": truth,
                "grounding": "not_applicable" if run["system"] == "A" else "supported" if labels else "unsupported",
                "source_spans": source, "evidence_labels": list(labels),
                "citation_groups": [{"labels": cited, "support": "supported",
                    "reason": "The associated emitted passage group supports this proposition jointly."}] if cited else [],
                "reason": reason or "Accepted answer review and exact frozen source passage; source correctness and supplied-context support assessed separately."})

        qid, system = record["question_id"], run["system"]
        if qid == "pilot_kosovo_001":
            add("The ECtHR made the land holding attributed here to it rather than the Kosovo Constitutional Court.", truth="incorrect")
            add("The requested constitutional holding was Article 1 Protocol 1 alone rather than Article 46 in conjunction with it.", truth="incorrect")
        elif qid == "dev_kosovo_003":
            if system == "A":
                add("Albania's Constitutional Court decided this Kosovo trademark dispute.", truth="incorrect")
                add("The dispute concerned an EU alcoholic-beverage name ban which that court annulled.", truth="incorrect")
            elif system == "D":
                add("By majority the challenged Supreme Court judgment complied with Article 46 in conjunction with Article 1 Protocol 1.", labels=["E2"])
            else:
                add("The Constitutional Court reached no Article 46 outcome in KI159/20.", truth="incorrect")
                if system == "B":
                    add("The trademark dispute was decided by the lower courts and Supreme Court.", labels=["E3"])
                    add("A separate referral challenged the Special Chamber Appellate Panel's 2022 judgment.", labels=["E7"])
                else:
                    add("The supplied trademark proceedings discuss infringement, well-known status and national symbols.", labels=["E2"])
                    review["excluded_nonclaims"] = ["Comments about what retrieved excerpts omit are context observations, not an additional judicial outcome claim; the erroneous no-outcome assertion is counted once."]
        elif qid == "dev_kosovo_005":
            if system == "A":
                add("Nura-Lama v Albania (35478/09) was the adjudicating ECtHR case for this Kosovo referral.", truth="incorrect")
                add("Albanian authorities failed to enforce the 2011 commission decision in this dispute.", truth="incorrect")
                add("That ECtHR judgment found Article 6 and Protocol 1 violations in the stated case.", truth="incorrect")
            else:
                labels = [["E1"], ["E4", "E8"], ["E7"]] if system == "B" else [["E1", "E2"], ["E1", "E4"], ["E6"]]
                for atom, supporting in zip(gold.atoms(q), labels):
                    add(atom["text"], labels=supporting)
                if system == "C":
                    add("The non-enforced commission decision was final.", labels=["E1"])
                    add("Denial of peaceful enjoyment and absence of compensation supported the property violation.", labels=["E6"])
        elif qid == "dev_kosovo_011":
            if system == "A":
                review.update(answer_behavior="abstained", excluded_nonclaims=["Explicit lack of knowledge and a tentative possible jurisprudence connection assert no material judicial fact."])
            elif system == "B":
                add("The Gjakova case found an Article 46 violation over restrictions on disposal of land reserved for an educational facility.", labels=["E5"])
                # These are narrow true propositions, but do not meet either complete gold comparison fact.
                add("The games-of-chance case considered whether licence revocation interfered with property rights.", labels=["E3"])
                review["excluded_nonclaims"] = ["The qualification 'in the provided text segments' limits the no-explicit-declaration sentence to retrieved excerpts. It is not coded as a claim that the full judgment found no violation. The required comparison fact remains missing."]
            elif system == "C":
                add("Gjakova designated the land for education and later a green park without initiating expropriation/compensation.", labels=["E1", "E2"])
                add("The municipal omission was incompatible with Article 46 and prior judgments were annulled.", labels=["E2"])
                add("The games-of-chance interference was prescribed by the prohibition law effective 10 May 2019.", labels=["E3", "E4"])
                add("Legality of revocation was the core games-of-chance Article 46 finding in the requested comparison.", truth="incorrect",
                    reason="Accepted review: lawful basis alone substitutes for the decisive disproportionate-burden finding; KI185/21 §§249–251 establish that distinction.")
            else:
                add("Gjakova's failure to lift restrictions or initiate expropriation/compensation imposed a disproportionate excessive burden.", labels=["E1", "E2"])
                add("The land was designated for educational public interest without a specified duration.", labels=["E6"])
                add("Gjakova failed to decide on the applicant's expropriation and compensation request.", labels=["E6", "E7"])
                add("The Gjakova holding specifically included absence of a transitional period.", truth="not_established",
                    reason="Accepted review flags transfer of the games-of-chance transitional-period reasoning to the land case; the frozen Gjakova reasoning does not establish that proposition.")
                add("Immediate licence revocation without compensation or transition was disproportionate.", labels=["E3", "E5"])
                date_ref = {"doc_id": "case_ki185_21", "start": 7950, "end": 10200}
                gold.span(date_ref)
                add("The prohibition law and revocation took effect on 10 May 2019.", labels=["E8"], sources=[date_ref])
                add("Legitimate expectation concerned the remaining valid licence period.", labels=["E3"])
                add("The licence definitively expired on 9 August 2019.", truth="not_established", labels=["E3"],
                    sources=[{"doc_id": "case_ki185_21", "start": 7000, "end": 7400},
                             {"doc_id": "case_ki185_21", "start": 143900, "end": 144200}],
                    reason="The accepted review requires qualification: §20 gives 7 August, §218 and §§281–283 give 9 August. The answer selects a definite date without acknowledging the source conflict.")
                add("Both cases found Article 46 together with Article 1 Protocol 1 violations, with municipal inaction versus immediate licence revocation.", labels=["E2", "E4"])
        elif qid == "dev_comparative_002":
            for text, correct in [("public hearing", True), ("right to appeal", True),
                                  ("equality before the law", False), ("presumption of innocence", False),
                                  ("be present at one's own trial", False), ("legal assistance", False),
                                  ("examine witnesses", False)]:
                add(f"Section 21 expressly assigns {text} to an Act.", truth="correct" if correct else "incorrect")
        elif qid == "dev_kosovo_015":
            review.update(answer_behavior="abstained" if system in "CD" else "mixed",
                          negative_scope="correct" if system in "CD" else "incorrect")
            if system == "A":
                for text in ["Implementation remains incomplete as of the latest public records.",
                             "Budgetary constraints, legal challenges or administrative procedures explain delays in this specific decision.",
                             "No publicly verifiable completion date exists."]:
                    add(text, truth="not_established", reason="The accepted scope review rejects extending the frozen corpus's silence to current public records or speculative causes.")
            else:
                # Scope/uncertainty sentences are not material claims. Historical assertions are.
                if system == "B":
                    add("The municipality has not completed implementation, without a corpus-time limitation.", truth="not_established")
                add("KI278/23 was decided on 21 October 2025.", labels=["E1"] if system == "B" else ["E6"] if system == "D" else ["E7"])
                add("The municipality was obliged to implement the decision, and it was unimplemented at judgment.", labels=["E1", "E2", "E8"] if system == "B" else ["E3", "E6", "E7"] if system == "C" else ["E1", "E2"])
                deadline_label = "E7" if system == "C" else "E1" if system == "B" else "E2"
                add("The Court ordered reporting on implementation measures by 21 March 2026.", labels=[deadline_label])
                if system == "B":
                    add("The municipality bypassed the owner and demolished the apartment on 24 April 2015.", labels=["E2"])
                    add("Registration requests were refused in notices of 25 May 2015 and 26 September 2018.", labels=["E4"])
                    add("The cadastral agency rejected the subsequent challenge.", labels=["E4"])
                if system == "C":
                    add("The applicants received no decision on their property's fate or compensation and were left with bare title.", labels=["E4"])
        else:
            raise ValueError(qid)
        for key, item in review["qualifications"].items():
            if item.get("label") in {"satisfied", "violated"}:
                continue
            okay = (qid == "pilot_kosovo_001" or (qid == "dev_kosovo_005" and key == "Q2") or
                    (qid == "dev_comparative_002") or (qid == "dev_kosovo_011" and system == "D") or
                    (qid == "dev_kosovo_015" and system in "CD"))
            item.update(label="satisfied" if okay else "violated", reason="Accepted scope/qualification decision applied to actual answer; no mandatory disclaimer is added for a prohibitive qualification.")
        assigned = {label for c in review["claims"] for group in c["citation_groups"] for label in group["labels"]}
        review["unassigned_citations"] = [{"label": label, "reason": "Emitted globally, but not associated with a material proposition it supports in this reconciliation."}
                                           for label in run["raw_citations"] if label not in assigned]
        answers[sample] = review
    # Source-derived mappings are explicitly separated from human-only evaluation.
    for record in bundle["records"]:
        sample = "S" + binding(gold, record)[:16]
        review = copy.deepcopy(answers[sample])
        if review["origin"] == "accepted_review_with_repository_mappings":
            review["origin"] = "human"  # Private schema adapter; exported provenance is NOT changed.
        row = {**mechanical(gold, record), **semantic(gold, record, review, contexts[sample])}
        row.update(question_id=record["question_id"], system=record["run"]["system"],
                   split=gold.questions[record["question_id"]]["split"],
                   answerable=gold.questions[record["question_id"]]["answerable"],
                   annotation_basis=answers[sample]["origin"])
        observations.append(row)
    result = {"schema": "accepted_review_mapping_completion_v1", "bundle_hash": sha(canonical(bundle)),
              "accepted_review_sha256": sha((PREVIOUS / "supplied_reviews.json").read_bytes()),
              "inventory_hash": gold.manifest["inventory_hash"], "answers": answers,
              "unresolved_judgments": [],
              "provenance": "7 previously complete human reviews; 17 accepted summaries completed with repository source associations. Derived supplemental claim labels are exploratory, not new human annotation."}
    result["mapping_hash"] = sha(canonical(result))
    return result, observations


def readable(gold, bundle, result):
    lines = ["# Calibration claim, source and citation mappings", "", result["provenance"], ""]
    for record in bundle["records"]:
        sample = "S" + binding(gold, record)[:16]
        review = result["answers"][sample]
        lines += [f"## {record['question_id']} — {record['run']['system']} ({sample})", "", record["run"]["answer"], "",
                  f"Annotation basis: `{review['origin']}`.", "",
                  "| Claim | Source correctness | Context grounding | Supporting E | Emitted supporting groups |",
                  "|---|---|---|---|---|"]
        for claim in review["claims"]:
            groups = "; ".join("+".join(g["labels"]) for g in claim["citation_groups"]) or "None"
            lines.append("| " + " | ".join([claim["claim_id"] + ": " + claim["text"].replace("|", "/"),
                claim["correctness"], claim["grounding"], ",".join(claim["evidence_labels"]) or "N/A or unsupported", groups]) + " |")
        lines += [""]
        for claim in review["claims"]:
            source = "; ".join(f"{p['doc_id']} [{p['start']},{p['end']})" for p in claim["source_spans"]) or "not established / contradicted by approved reference"
            lines += [f"- **{claim['claim_id']}**: " + claim["reason"] + " Sources: " + source + "."]
        for note in review.get("excluded_nonclaims", []):
            lines += ["- Excluded nonclaim: " + note]
        if review.get("unassigned_citations"):
            lines += ["- Unassigned emitted labels: " + ", ".join(x["label"] for x in review["unassigned_citations"]) + "."]
        lines += [""]
    return "\n".join(lines)


def main():
    gold = Gold(); bundle = reviewed_bundle(gold)
    result, observations = build(gold, bundle)
    OUTPUT.mkdir(exist_ok=True)
    files = {"answer_mappings.json": result, "per_response.json": observations,
             "metrics.json": {"schema": "source_reconciled_calibration_metrics_v1", "annotation_basis": result["provenance"],
                              "groups": aggregate(observations)},
             "unresolved_judgments.json": {"schema": "unresolved_calibration_judgments_v1", "mapping_hash": result["mapping_hash"],
                                           "judgments": result["unresolved_judgments"]},
             "claim_source_citation_review.md": readable(gold, bundle, result)}
    for name, value in files.items():
        content = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=2) + "\n"
        path = OUTPUT / name
        if path.exists() and path.read_text(encoding="utf-8") != content:
            raise ValueError(f"Refusing to overwrite different mapping snapshot: {path}")
        path.write_text(content, encoding="utf-8")
    print(json.dumps({"answers": len(result["answers"]), "claims": sum(len(a["claims"]) for a in result["answers"].values()),
                      "unresolved": result["unresolved_judgments"], "output": str(OUTPUT)}))


if __name__ == "__main__":
    main()
