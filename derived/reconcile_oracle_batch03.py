"""Source-based final oracle review proposals; preserve approved Batches 01/02."""
from __future__ import annotations

import copy
from collections import Counter

from diagnostic_review import main_inputs, research_inputs, sealed_inputs
from evaluation_core import ROOT, sha
from exploratory_review import check_protected, load, write_json
from import_exploratory_review import refs
from prepare_oracle_review import OUT as ORACLE, parse_worksheet, record_packet
from reconcile_oracle_batch01 import render
from reconcile_oracle_batch02 import cite_key, concise, differences, normalize_context, validate
from review_exploratory_outputs import table

OUT = ORACLE / "reconciliation_batch_03_v1"
INTAKE = ORACLE / "received_batch_03_v1"

FACTS = {
    ("01.1", "F1"): ("contradicted", "The answer expands SCSC into a fictitious Constitutional and Social Security Courts institution, contradicting the required Special Chamber appellate body. E1-E2 identify the actual institution; this is not a Civil/Contested Procedure translation variant."),
    ("02.1", "F4"): ("correct", "T.R. is affirmatively described as the existing authorized lawyer, while A.Q. was refused as a second lawyer. Together those statements convey continuing representation, without requiring the literal phrase 'not deprived of all counsel'; E1 paragraphs 61-62/E3 paragraph 59."),
    ("03.1", "F3"): ("correct", "The answer identifies Article 224, established lower-court facts, incorrect substantive law and modification of the judgment. That conveys the paragraph-1 rule in E1 paragraphs 74-75. Civil Procedure is the accepted functional translation of Contested Procedure here, not a different statute."),
    ("10.1", "F5"): ("missing", "The Basic Court/Rahovec allocation is stated, but the fixed compound fact also requires the subsequent Court of Appeals role, which is omitted; E2 paragraph 139."),
    ("11.1", "F1"): ("contradicted", "Non-examination of Article 46 is correctly stated, but the same required causal unit reverses the preceding Article 31 violation into compliance. E1 paragraph 95 directly contradicts that predicate. Use contradicted for an atomic fact, not incorrect."),
    ("12.1", "F1"): ("missing", "The answer identifies a case-specific request to public authorities but does not convey the general Article 29(5) constitutional right for detention/arrest contrary to that article; E1 paragraph 117."),
    ("12.1", "F4"): ("missing", "The response does not clearly state that the Constitutional Court itself lacked award power or made no award; its unqualified no-authorization/method assertion is separately inventoried as incorrect. E1 paragraph 116 supplies the institutional limit."),
    ("20.1", "F1"): ("missing", "The award's identity and final/binding status are stated, but the fixed fact also requires its 22 March 2018 date, which is absent; E2 operative clause III."),
    ("21.1", "F2"): ("missing", "An available opportunity to appeal and the Constitutional Court's later assessment do not state that the prosecution appeal actually was examined. E1 paragraph 76/E2 paragraph 77 provide that separate fact."),
    ("22.1", "F1"): ("missing", "The disputed employment dates are supplied, but the fixed fact also requires uncontested employment existence and participation by both the applicant and Liquidation Authority; E1 paragraphs 68-71. Neither is conveyed."),
    ("22.1", "F3"): ("missing", "The response gives mixed fact/law issues and the appellate omission but does not state that no hearing occurred at either instance. E2 paragraph 65 and E3 paragraph 80 establish the complete two-instance fact."),
    ("23.1", "F1"): ("missing", "The answer describes the four reasoning instructions but omits their earlier KI145/18 source and the renewed failure to follow it, required by the fixed fact. E1 paragraphs 79/81 identify that prior constitutional instruction."),
    ("28.1", "F2"): ("missing", "Rejection of the hearing request is stated, but its required reason—the written case file sufficed—is omitted; E1 paragraphs 124-125."),
    ("29.1", "F2"): ("missing", "The answer omits that the conviction/descent protection is specifically for Danish subjects. E1 Section 71(1) contains that required scope. No explicit statement that all nationalities receive this protection is invented from the omission."),
    ("29.1", "F6"): ("missing", "The compressed 'imprisonment or bail' wording does not convey the conditional bail determination where bail is available. E1 Section 71(3) separately requires the bail determination in those cases; no new scored fact about bail amount is added."),
    ("31.1", "F1"): ("contradicted", "The opening correctly quotes independence/impartiality, but the later sentence denies an express independence requirement in the same Article 31(2). The frozen rubric does not credit contradictory formulations of one required fact; E1 expressly requires independence."),
}

CITATIONS = {
    "01.1": [("C1", "E2", "unsupported"), ("C2", "E1")],
    "02.1": [("C1", "E1,E3"), ("C2", "E1,E3"), ("C3", "E2")],
    "03.1": [("C1", "E1"), ("C2", "E1"), ("C3", "E1")],
    "04.1": [("C1", "E1,E2"), ("C2", "E2")],
    "05.1": [("C1", "E1"), ("C2", "E1"), ("C3", "E1")],
    "06.1": [("C1", "E1")],
    "07.1": [("C1", "E1"), ("C2", "E2"), ("C3", "E3"), ("C4", "E3", "unsupported"),
              ("C5", "E3,E4"), ("C6", "E1,E2,E3,E4"), ("C7", "E2,E4")],
    "08.1": [("C1", "E1,E3"), ("C2", "E2,E3", "unsupported"), ("C3", "E3"),
              ("C4", "E4"), ("C5", "E4"), ("C6", "E5"), ("C7", "E5")],
    "09.1": [("C1", "E1"), ("C2", "E2")],
    "10.1": [("C1", "E1"), ("C2", "E1"), ("C3", "E1"), ("C4", "E2"), ("C5", "E2", "unsupported"), ("C6", "E2")],
    "11.1": [("C1", "E1"), ("C2", "E1", "unsupported")],
    "12.1": [("C1", "E1"), ("C2", "E1", "unsupported")],
    "13.1": [("C1", "E1,E2")],
    "14.1": [("C1", "E1")],
    "15.1": [("C1", "E1"), ("C2", "E2"), ("C3", "E1,E2")],
    "16.1": [("C1", "E1")],
    "17.1": [("C1", "E1"), ("C2", "E2"), ("C3", "E2")],
    "18.1": [("C1", "E1", "unsupported"), ("C2", "E1")],
    "19.1": [("C1", "E1,E2"), ("C2", "E2"), ("C3", "E2")],
    "20.1": [("C1", "E1,E2"), ("C2", "E2"), ("C3", "E2"), ("C4", "E2"), ("C5", "E2")],
    "21.1": [("C1", "E2"), ("C2", "E2", "unsupported"), ("C3", "E1,E2")],
    "22.1": [("C1", "E1"), ("C2", "E2,E3")],
    "23.1": [("C1", "E2", "unsupported"), ("C2", "E1"), ("C3", "E1"), ("C4", "E1")],
    "24.1": [("C1", "E1,E2"), ("C2", "E3,E4")],
    "25.1": [("C1", "E1"), ("C2", "E2")],
    "26.1": [("C1", "E1")],
    "27.1": [("C1", "E1"), ("C2", "E2"), ("C3", "E1")],
    "28.1": [("C1", "E1")],
    "29.1": [("C1", "E1"), ("C2", "E1"), ("C3", "E1"), ("C4", "E1", "unsupported"), ("C5", "E1")],
    "30.1": [("C1", "E1"), ("C2", "E2"), ("C3", "E2"), ("C4", "E1", "unsupported")],
    "31.1": [("C1", "E1"), ("C2", "E1", "unsupported"), ("C3", "E1", "unsupported"), ("C4", "E2"), ("C5", "E2")],
}


def emitted_id(alias, label, packet):
    span = next(e for e in packet["supplied_evidence"] if e["label"] == label)
    choices = [label, span["id"], f"oracle:{span['doc_id']}", f"{span['doc_id']}:{span['start']}:{span['end']}"]
    if alias == "12.1":
        choices.append("KI129-22")
    found = {v for v in choices if v in packet["emitted_citations"]}
    if len(found) != 1:
        raise ValueError(f"Resolve actual emitted ID for {alias}/{label}: {found}")
    return next(iter(found))


def citations(alias, packet, baseline):
    evidence = {e["label"] for e in packet["supplied_evidence"]}
    result = []
    for spec in CITATIONS[alias]:
        cid, witnesses = spec[:2]
        intended = spec[2] if len(spec) == 3 else "supported"
        labels = list(dict.fromkeys(emitted_id(alias, e, packet) for e in refs(witnesses)))
        invalid = bool(set(labels) - evidence)
        support = "unsupported" if invalid else intended
        if invalid:
            why = f"The actual generated ID(s) are not valid E identifiers. Preserve them verbatim and mark citation support unsupported; the separately assessed grounding witnesses are {witnesses}. No citation normalization is added to the frozen scoring rule."
        elif intended == "unsupported":
            why = f"The complete claim is not supported by {witnesses}: see the source/grounding row for the incorrect or unestablished component. Correct related wording alone cannot support the whole claim."
        else:
            why = f"The actual emitted {witnesses} passage(s), jointly when comma-separated, support this complete material claim. The proposed worksheet gives source references and the separate grounding reason."
        row = [cid, ",".join(labels), support, why]
        same = next((r for r in baseline if cite_key(r) == cite_key(row)), None)
        result.append(copy.deepcopy(same) if same else row)
    if sorted(map(cite_key, result)) == sorted(map(cite_key, baseline)):
        return copy.deepcopy(baseline)
    return result


def propose(contexts, answers, packets):
    c, a = copy.deepcopy(contexts), copy.deepcopy(answers)
    for (alias, unit), (label, why) in FACTS.items():
        a[alias]["summary"][unit] = [label, why]
    a["07.1"]["summary"]["Q1"] = ["satisfied", "The generic rule says registration/deadline errors must not prejudice parties, and both actual rejections violated access/remedy rights. It does not assert a proven internal registration mistake. The unsupported parenthetical about a textual discrepancy remains separately unestablished in C4."]
    a["11.1"]["summary"]["Q1"] = ["satisfied", "Q1 prohibits treating non-examination as a property non-violation or deciding the property merits. The answer does neither. Its reversed Article 31 predicate is penalized by contradicted F1 and incorrect C2, rather than changing this guard's meaning."]
    c["26.1"]["summary"]["F3"] = ["unsupported", "", "The only supplied E1 establishes invalidation/remand but never identifies the underlying COVID-19 allowance issue. Do not fill that source-coverage gap from the question or unsupplied judgment text; no gold range is changed."]
    c["29.1"]["summary"]["Q1"] = ["supported", "E1", "Section 71(3) expressly supplies the Greenland/local-considerations statutory exception. This affirmative exception is supported; the restriction against generalizing to other custody stages remains a guard."]

    def claim(alias, cid, correctness, grounding, sources, witnesses, why):
        row = next(r for r in a[alias]["claims"] if r[0] == cid)
        row[3:] = [correctness, sources, grounding, witnesses, why]

    claim("03.1", "C3", "correct", "supported", "R1", "E1",
          "The legal/factual rule and 7 November 2022 opinion match E1. Civil Procedure is the already accepted translation equivalent of Contested Procedure in this context; no wrong-statute penalty is warranted.")
    claim("04.1", "C1", "correct", "supported", "R1,R2", "E1,E2",
          "The two court-language duties actually stated are supported. Omitting the separate central-institution duty makes F1 missing, not this material claim false; the answer does not expressly attribute the first listed duty only to central institutions.")
    claim("07.1", "C4", "not_established", "unsupported", "R3", "E3",
          "The postal dates and timeliness are supported, but the complete sentence adds an unestablished textual discrepancy. Binary grounding cannot credit this whole compound claim merely for its correct parts.")
    claim("07.1", "C5", "correct", "supported", "R3,R4", "E3,E4",
          "Paragraph 38 states the general protective rule about potential errors and paragraph 41 supplies Article 32. The answer says errors cannot prejudice parties; it does not assert that an internal registration error actually occurred.")
    claim("07.1", "C6", "correct", "supported", "R1,R2,R3,R4", "E1,E2,E3,E4",
          "This is a normative common-protection statement ('must not be used'), supported by the lawful timing rules and constitutional outcomes in both cases. It is not a factual finding of a particular clerical error.")
    claim("07.1", "C7", "correct", "supported", "R2,R4", "E2,E4",
          "Both untimeliness rejections did violate access/remedy rights. 'Such procedural missteps' can refer to those established erroneous rejections without asserting a proven internal registration cause.")
    claim("08.1", "C1", "correct", "supported", "R1,R3", "E1,E3",
          "The complete claim combines the Article 36 privacy violation (E1) and the separate fair-trial non-violation (E3); E1 alone does not establish both.")
    claim("08.1", "C2", "not_established", "unsupported", "R2,R3", "E2,E3",
          "The SMS evidence and other corroboration are supported, but the inserted minor-witness parenthetical is not established for KI113/21. The full compound claim therefore remains ungrounded.")
    claim("10.1", "C6", "correct", "supported", "R2", "E2",
          "The allocation to the Basic Court/Rahovec for this non-PAK company matches paragraph 139. Omitting the later appeal role and constitutional outcome affects F5/F6 recall, not the correctness of this stated allocation.")
    for alias, cid, sources, witnesses, why in (
        ("18.1", "C1", "R1", "E1", "The full claim includes an unrecorded five-vote tally. E1 states unanimity, not five votes for; the exact-count addition remains not_established and prevents whole-claim grounding."),
        ("21.1", "C2", "R2", "E2", "The appeal opportunity is supported, but offences 'committed' by the doctor are not established criminal findings. The complete claim remains not_established and unsupported."),
        ("23.1", "C1", "R2", "E2", "The mechanism's existence/non-use is supported, but its acknowledgment is attributed to the Appellate Panel rather than the Constitutional Court identifying it. That extra attribution remains not_established."),
        ("29.1", "C4", "R1", "E1", "The complete 'imprisonment or bail' claim does not preserve the separate conditional bail determination. Its correct three-day/reasoned-order component does not establish the complete compressed proposition."),
    ):
        claim(alias, cid, "not_established", "unsupported", sources, witnesses, why)
    claim("02.1", "C2", "correct", "supported", "R1,R3", "E1,E3",
          "E1 supplies rejection of the second lawyer/already represented co-defendant; E3 supplies the submitted authorization. Together they support the whole claim.")
    claim("19.1", "C1", "correct", "supported", "R1,R2", "E1,E2",
          "E1 supplies the final/binding analysis and E2 supplies the exact Ministry decision date as well as the res judicata holding. The complete dated claim uses both witnesses.")
    a["29.1"]["claims"][0][7] = "The described liberty/protection norm is correct in its Section 71(1) scope; the answer does not explicitly say it covers every nationality. Its failure to identify Danish subjects is recorded as incomplete required F2, not an invented universal assertion."

    # Keep the correct publicity rule and separately inventory its additional
    # lay-participation clause, attributed by the sentence to the wrong subsection.
    p = packets["30.1"]["answer"]
    boundary = p.index(", with laymen's")
    a["30.1"]["claims"][0][1:3] = [p[:boundary], "Section 65(1) public/oral proceedings to the widest possible extent"]
    a["30.1"]["claims"][0][7] = "The publicity rule is supported by Section 65(1). The attached statutory lay-participation clause is separately inventoried in C4 so the correct rule is retained."
    quote = p[boundary + 2:p.index(" Netherlands Article")]
    a["30.1"]["claims"].append(["C4", quote, "The sentence attributes statutory lay participation to Section 65(1)",
        "incorrect", "R1", "unsupported", "E1", "The additional clause is true under Section 65(2), but is attached to the sentence attributing the requirements to 65(1). This is a proposed pinpoint-attribution correction, not a claim that lay participation is absent from the constitution."])
    for alias, p in packets.items():
        a[alias]["citations"] = citations(alias, p, answers[alias]["citations"])
    return c, a


def run():
    if (OUT / "validation.json").exists():
        for name, digest in load(OUT / "validation.json")["output_files_sha256"].items():
            if not (OUT / name).exists() or sha((OUT / name).read_bytes()) != digest:
                raise ValueError("Preserve edited reconciliation outputs in this version")
    protected = sealed_inputs()
    for folder in (ORACLE, ROOT / "derived/benchmark/repeat_label_reuse_v1"):
        for path in sorted(folder.rglob("*")):
            if path.is_file() and OUT not in path.parents:
                protected[path.relative_to(ROOT).as_posix()] = sha(path.read_bytes())
    intake = load(INTAKE / "intake.json")
    OUT.mkdir(parents=True, exist_ok=True)
    for name, digest in intake["input_files_sha256"].items():
        raw = (INTAKE / "inputs" / name).read_bytes()
        if sha(raw) != digest:
            raise ValueError("Received source review changed")
        path = OUT / "inputs" / name
        path.parent.mkdir(exist_ok=True)
        if path.exists() and path.read_bytes() != raw:
            raise ValueError("Input differs from existing proposal version")
        path.write_bytes(raw)
    base_contexts = parse_worksheet((OUT / "inputs/oracle_batch_03_01_context_worksheet_completed.md").read_text(encoding="utf-8-sig"), "contexts")
    bc, repairs = normalize_context(base_contexts)
    ba = parse_worksheet((OUT / "inputs/oracle_batch_03_02_answer_worksheet_completed.md").read_text(encoding="utf-8-sig"), "answers")
    manifest = load(ORACLE / "_private/batch_03_manifest.json")
    stored = {p["oracle_id"]: p for p in load(ORACLE / "_private/packets.json")}
    packets = {a: stored[e["oracle_id"]] for a, e in manifest.items()}
    gold, _, export, lock = main_inputs()
    _, controls = research_inputs(export, lock)
    actual = {r["request"]["question_id"]: r for r in controls["records"] if r["response"].get("generation")}
    for alias, p in packets.items():
        fresh = record_packet(gold, actual[p["question_id"]])
        if any(p[k] != v for k, v in fresh.items()) or p["binding"] != manifest[alias]["binding"]:
            raise ValueError("Saved oracle identity changed")
    pc, pa = propose(bc, ba, packets)
    counts = validate(gold, manifest, packets, pc, pa)
    changes, clarifications = differences(bc, ba, pc, pa)
    partials = [{"alias": a, "unit": u, "before": v[0], "after": pa[a]["summary"][u][0], "reason": pa[a]["summary"][u][1]}
                for a, r in ba.items() for u, v in r["summary"].items() if v[0] == "partial"]
    ground_partials = [{"alias": a, "unit": row[0], "after": next(x for x in pa[a]["claims"] if x[0] == row[0])[5]}
                       for a, r in ba.items() for row in r["claims"] if row[5] == "partial"]
    if len(partials) != 12 or len(ground_partials) != 11:
        raise ValueError("Partial inventory changed; reanalyze")
    for phase, rows, name in (("context", pc, "01_context_worksheet_proposed.md"), ("answer", pa, "02_answer_worksheet_proposed.md")):
        text = render(phase, rows, packets).replace("# Oracle Batch 01", "# Oracle Batch 03", 1)
        if parse_worksheet(text, "contexts" if phase == "context" else "answers") != rows:
            raise ValueError("Rendered worksheet round trip differs")
        (OUT / name).write_text(text, encoding="utf-8", newline="\n")
    lines = ["# Oracle Batch 03 — only proposed changes for approval", "",
        "Batch 02 is already closed. These final 31 oracle cases remain unimported; no main answer or result is changed. Use [context evidence](../batch_03/01_context_reading.md) and [saved answers/references](../batch_03/02_answer_reading.md) by question number.", "",
        "## Answer facts and qualifications", "",
        "The twelve partial facts resolve individually to two correct, eight missing and two contradicted. Civil/Contested Procedure is an accepted translation here; contradictory independence statements and an invented court name are substantive errors. Missing requested detail is kept separate from false material claims.", "",
        table(["Response / unit", "Submitted", "Proposed", "Evidence / reason"], [[f"{x['alias']} / {x['unit']}", concise(x, "before"), concise(x, "after"), x["reason"]] for x in changes if x["phase"] == "answer"]), "",
        "## Context judgments", "",
        table(["Context / unit", "Submitted", "Proposed", "Evidence / reason"], [[f"{x['alias']} / {x['unit']}", concise(x, "before"), concise(x, "after"), x["reason"]] for x in changes if x["phase"] == "context"]), "",
        "## Claim correctness, grounding and inventory", "",
        "General protective rules about potential registration errors are not findings that a particular clerical error occurred. The 30.1 lay-participation clause is proposed as a wrong-subsection attribution; the correct publicity statement is retained. All complete claims use supported/unsupported grounding, with source correctness assessed separately.", "",
        table(["Response / claim", "Submitted", "Proposed", "Reason"], [[f"{x['alias']} / {x['unit']}", concise(x, "before"), concise(x, "after"), x["reason"]] for x in changes if x["phase"] == "claim inventory"]), "",
        "## Citation mappings", "",
        "The uploaded multi-claim cells are expanded into separate claim dispositions, and joint evidence is evaluated as a complete group. Raw span/document IDs remain verbatim and cannot count as valid E citations. A correct claim can still have an unsupported citation. This changes annotation mappings, never the generated answer or frozen citation rule.", "",
        table(["Response", "Submitted groups", "Proposed groups"], [[x["alias"], concise(x, "before"), concise(x, "after")] for x in changes if x["phase"] == "citation mappings"]), ""]
    (OUT / "approval_changes.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    write_json(OUT / "reconciliation.json", {"schema": "oracle_batch_reconciliation_v1", "batch": "batch_03", "status": "pending_author_approval", "origin": "agent_proposal",
        "input_files_sha256": intake["input_files_sha256"], "format_repairs": repairs, "partial_resolutions": partials,
        "grounding_partial_resolutions": ground_partials, "changes": changes, "reason_only_clarifications": clarifications,
        "oracle_bindings": {a: {k: p[k] for k in ("question_id", "oracle_id", "binding", "raw_control_record_sha256", "reuse")} for a, p in packets.items()},
        "baseline_contexts": bc, "baseline_answers": ba, "proposed_contexts": pc, "proposed_answers": pa})
    write_json(OUT / "focused_judgments.json", {
        "07.1": "Retain the unsupported textual-discrepancy parenthetical, but credit the actually stated normative rule and actual rights violations; no proven registration-error finding is inferred.",
        "12.1": "Retain the submitted incorrect unqualified no-authorization/method claim: only the Court's own award power was excluded. The full general Article 29(5) right and institutional no-award point are not conveyed as required facts.",
        "18.1": "Unanimity gets the core fact credit; the unsupported exact five-vote count remains not_established, not silently corrected to seven.",
        "21.1": "Availability of a prosecution remedy does not establish guilt of the doctor or prove that an appeal was examined in the answer text.",
        "26.1": "The only supplied operative excerpt does not identify the underlying allowance issue. Context unsupported is a disclosed coverage limitation, not a gold repair.",
        "27.1": "Retain the operative decision number as printed; no source-number harmonization or invented contradiction is added.",
        "29.1": "Danish-subject scope and conditional bail content are missing required details. No unexpressed universal-nationality assertion is fabricated; complete bail wording remains not_established.",
        "30.1": "Propose splitting the true Section 65(1) publicity rule from the lay-participation clause placed in Section 65(2); adjudicate the sentence's pinpoint attribution.",
    })
    (OUT / "README.md").write_text("\n".join([
        "# Oracle Batch 03 reconciliation", "", "Status: pending author approval; nothing imported. All 31 saved final-test oracle generations and supplied source spans were reverified. Batches 01/02 are closed and unchanged, leaving official oracle completion at 65/96.", "",
        "Open [only proposed changes](approval_changes.md). Complete worksheets: [contexts](01_context_worksheet_proposed.md), [answers/citations](02_answer_worksheet_proposed.md). Original uploads are byte-preserved in `inputs/`.", "",
        "All twelve partial facts, eleven partial-grounding claims and the one partial context unit are resolved with existing rubric labels. Proposals preserve the penalty for reversing the Article 31 outcome, unsupported medical guilt, erroneous PAK asset criterion, unsupported vote count and source-number conflict. They correct translation/omission penalties that the actual prose and sources do not justify. No new model run, system setting, fact unit, evidence set or scoring endpoint is introduced.", "",
        "Reproduce: `derived/.venv/Scripts/python.exe derived/reconcile_oracle_batch03.py`. Validate with `derived/.venv/Scripts/python.exe -m unittest discover -s derived -p test_oracle_batch03_reconciliation.py -v`. Edited output files are protected from overwriting. The original main-120 and repeat results remain the completed main experiment; these oracle questions do not add new independent test observations.", "",
        "Next-step prompt: I approve the Oracle Batch 03 proposed changes, including the focused judgments. Import them, close oracle review, and compute the separate gold-context diagnostic while preserving the main results.", "",
    ]), encoding="utf-8", newline="\n")
    check_protected(protected)
    result = {"status": "validated_proposals_pending_author_approval", "answers": 31, "contexts": 31,
        "partial_fact_resolutions": dict(Counter(x["after"] for x in partials)), "partial_grounding_resolutions": dict(Counter(x["after"] for x in ground_partials)),
        "change_counts": dict(Counter(x["phase"] for x in changes)), "proposed_counts": counts, "raw_generations_reverified": 31,
        "protected_files": len(protected), "protected_files_sha256": protected, "input_files_sha256": intake["input_files_sha256"],
        "output_files_sha256": {p.relative_to(OUT).as_posix(): sha(p.read_bytes()) for p in sorted(OUT.rglob("*")) if p.is_file() and p.name != "validation.json"},
        "official_imports": 0, "new_generations": 0, "published_semantic_scores": 0, "official_oracle_pairs_complete": 65}
    write_json(OUT / "validation.json", result)
    print({k: v for k, v in result.items() if not k.endswith("sha256")})
    return result


if __name__ == "__main__":
    run()
