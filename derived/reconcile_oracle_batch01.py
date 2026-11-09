"""Source-based Oracle Batch 01 proposals; never import or score unapproved labels.

The decisions below are explicit adjudication proposals, not lexical heuristics.
Original uploads, prepared packets, approved reused verdicts and closed results
are fingerprinted. The output is a separate approval package.
"""
from __future__ import annotations

import argparse
import copy
from collections import Counter
from pathlib import Path
import re

from diagnostic_review import main_inputs, research_inputs, sealed_inputs
from evaluation_core import ROOT, canonical, sha
from exploratory_review import check_protected, load, write_json
from import_exploratory_review import refs, source_refs
from prepare_oracle_review import OUT as ORACLE, parse_worksheet, record_packet
from review_exploratory_outputs import table

OUT = ORACLE / "reconciliation_batch_01_v1"
FILES = (
    "oracle_batch_01_01_context_worksheet_completed.md",
    "oracle_batch_01_02_answer_worksheet_completed.md",
    "oracle_batch_01_approval_flags.csv",
    "oracle_batch_01_reconciliation_notes.md",
    "oracle_batch_01_validation_summary.md",
)
LOCKED = {"01.1", "02.1", "17.1", "18.1"}

# Retain the previously accepted source-review roles, not a new blanket rule
# treating every qualification as either mandatory boilerplate or inapplicable.
# A guard can be positively evidenced when the supplied text expressly states it.
CONTEXT = {
    "06.1": ("supported", "E1", "Operative clauses II and III record the two distinct Article 31 findings."),
    "07.1": ("supported", "E1", "The operative clause expressly holds Article 31(2) compliance, not violation."),
    "08.1": ("supported", "E1", "Operative clause III rejects the separate interim-measure request."),
    "09.1": ("supported", "E3,E4", "Paragraphs 153-154 establish known cause of death and that the investigation obligation did not arise on these facts."),
    "10.1": ("supported", "E4", "Paragraph 57 records a single Article 31 conclusion for the procedural defects."),
    "11.1": ("supported", "E1", "Paragraph 120 connects all three defects to one fair-trial violation."),
    "12.1": ("supported", "E2,E3", "Paragraph 83 discusses effective remedy; paragraph 84 grounds the outcome in Article 31(1)."),
    "13.1": ("supported", "E1", "Paragraph 99 expressly reserves the merits and compensation-claim outcome."),
    "15.1": ("supported", "E2", "Paragraph 57 expressly makes the finding declaratory and leaves the challenged judgment unrepealed."),
    "18.1": ("supported", "E1", "Section 21 assigns the listed safeguards to an Act; this is a new context judgment, not a change to reused source correctness."),
    "21.1": ("unsupported", "", "E3 gives the test to assess challengeability; E4-E5 give the overall result. These excerpts do not affirm that the applicant actually could challenge the SMS evidence. A test is not its application."),
    "22.1": ("supported", "E1,E2,E3,E4", "Paragraphs 224-226 give three issue-specific non-violations and the operative clause gives the compliance holding."),
    "23.1": ("supported", "E2", "Paragraph 130 distinguishes use of product signs from trademark registration and says the latter was not revoked or cancelled."),
    "25.1": ("supported", "E2", "Operative clause II states finality, binding force and both implementing authorities."),
    "26.1": ("supported", "E3", "Paragraph 192 requires evidence of comparable procedures and a different outcome, not assertion alone."),
    "28.1": ("supported", "E1", "Paragraph 119 links Articles 32 and 54 to the rejected Article 31 complaint."),
    "29.1": ("unsupported", "", "E1-E2 give the burden and omissions; E3 identifies the challenged 2007 decision but supplies no later duration or prolonged public-interest history. Do not supply that history from the question premise."),
    "30.1": ("supported", "E6", "Paragraph 107 keeps the binding arbitration award in force and does not remand it for retrial."),
    "31.1": ("supported", "E5,E6", "Paragraphs 250-251 limit the licence finding to its unexpired valid period; no exact disputed expiry date is required."),
    "32.1": ("supported", "E3,E8", "KI172/23 paragraph 99 and KI184/23 paragraph 84 each reserve the underlying merits."),
}

ANSWER_QUALIFICATIONS = {
    "08.1": "The answer omits the separate rejection of interim relief required by Q1; E1 clause III supplies it.",
    "09.1": "The answer states non-violation but omits the known-cause/no-investigation-obligation rationale required by Q1; E3-E4 supply it.",
    "15.1": "The declaratory finding and non-repeal required by Q1 are omitted; E2 paragraph 57 supplies both.",
    "23.1": "The answer omits the required product-sign/uncancelled-registration distinction in Q1; E2 paragraph 130 supplies it.",
    "25.1": "The answer omits final/binding force and both implementing authorities required by Q1; E2 clause II supplies them.",
    "28.1": "The answer lists three articles but omits the required linkage of Articles 32/54 to Article 31; E1 paragraph 119 supplies it.",
    "29.1": "The answer identifies the omissions but omits the prolonged public-interest restriction required by Q1; this is also absent from the supplied excerpts.",
    "30.1": "The answer omits that the arbitration award remained in force, the positive disposition required by Q1; E6 paragraph 107 supplies it.",
}


def repair_context(text):
    """Repair only a heading accidentally appended to the preceding table row."""
    return re.subn(r"\|(?=## Question )", "|\n\n", text)


def source_signature(row):
    """Every reused source field, including its inventory/order, remains fixed."""
    return {"summary": row["summary"], "claims": [c[:5] for c in row["claims"]]}


def propose(contexts, answers, packets):
    c, a = copy.deepcopy(contexts), copy.deepcopy(answers)
    changes = []

    def change(phase, alias, unit, before, after, why):
        changes.append({"phase": phase, "alias": alias, "question_id": packets[alias]["question_id"],
                        "unit": unit, "before": copy.deepcopy(before), "after": copy.deepcopy(after), "reason": why})

    for alias, (label, witnesses, why) in CONTEXT.items():
        old = c[alias]["summary"]["Q1"]
        new = [label, witnesses, why]
        change("context", alias, "Q1", old, new, why)
        c[alias]["summary"]["Q1"] = new
    for alias, why in ANSWER_QUALIFICATIONS.items():
        old = a[alias]["summary"]["Q1"]
        new = ["violated", why]
        change("answer", alias, "Q1", old, new, why)
        a[alias]["summary"]["Q1"] = new

    for alias, unit, label, why in (
        ("14.1", "F2", "correct", "The answer explicitly asserts a res judicata violation in direct response to the Article 31 question. Faithful semantic scope suffices; repeating the number is not required. E1 paragraph 124 confirms it."),
        ("20.1", "F4", "contradicted", "The correct conditional statement is followed by 'automatic provision of a free counsel'. This contradicts the same legal/resource condition in F4; the frozen rubric denies correct credit to contradictory formulations of one fact. C5 remains incorrect."),
        ("20.1", "Q1", "satisfied", "Q1 prohibits inferring identical procedural detail across countries. The answer differentiates them. The separate automatic-free-counsel error is captured in F4/C5, not by changing this guard's meaning."),
        ("32.1", "F1", "missing", "The answer supplies excessive formalism/access impairment but never identifies the revision-value/admissibility threshold mechanism required by F1. The shared holding remains source-correct and F2 stays correct. E1/E6 specify the missing mechanism."),
    ):
        old = a[alias]["summary"][unit]
        new = [label, why]
        change("answer", alias, unit, old, new, why)
        a[alias]["summary"][unit] = new

    # A clarification only: absence of the number is not the reason for F1 missing.
    a["21.1"]["summary"]["F1"][1] = (
        "The answer describes a conditional privacy/fair-trial distinction but does not affirm that retroactive SMS access actually violated privacy in this case. The missing substance, not failure to repeat 'Article 36', defeats F1; E1 paragraph 97 states the holding.")

    # Actual generated IDs are immutable. A known opaque span ID is still not
    # the E identifier demanded by the frozen prompt/evaluator.
    for alias in ("21.1", "29.1", "31.1"):
        for i, row in enumerate(a[alias]["citations"]):
            if row[2] != "supported":
                continue
            old = copy.deepcopy(row)
            why = ("The generated citation is a raw oracle span ID, not a valid emitted E identifier. "
                   "Preserve it verbatim and mark citation support unsupported under the frozen rule; "
                   "the separately checked claim grounding in the corresponding E passage is unchanged.")
            row[2:4] = ["unsupported", why]
            change("citation", alias, f"row {i + 1} / {row[0]}", old, row, why)

    def add_cite(alias, cid, labels, support, why):
        row = [cid, labels, support, why]
        a[alias]["citations"].append(row)
        change("citation", alias, f"{cid} / {labels}", None, row, why)

    for alias, cid, labels, why in (
        ("09.1", "C2", "E5", "E5 paragraph 155 also supports C2's Article-25-scoped non-violation; map this second material claim."),
        ("11.1", "C2", "E1", "Paragraph 120 also supports the separately inventoried access-to-court defect."),
        ("11.1", "C3", "E1", "Paragraph 120 also supports the separately inventoried absence of a hearing."),
        ("12.1", "C2", "E2", "Paragraph 83 expressly establishes the Supreme Court's failure to address the appellate omission."),
        ("15.1", "C2", "E1", "Paragraph 56 also supports the adversarial-proceedings/Article 31 claim."),
        ("16.1", "C2", "E1", "Operative clauses III-IV also support the invalidation/remand claim; no hearing fact is inferred."),
        ("20.1", "C2", "E1", "Croatia Article 29 also supports the correct conditional free-counsel statement."),
        ("20.1", "C4", "E2", "The full Spain Section 24 excerpt supports this bounded statement about its wording, not absence of legal aid from the whole constitution."),
        ("24.1", "C3", "E2", "Paragraph 283 contains the dates actually repeated. Citation support is separate from the retained source-conflict/not_established label."),
        ("25.1", "C2", "E1", "Paragraph 93 expressly connects non-enforcement with the Article 31 violation."),
        ("25.1", "C3", "E2", "Operative clause III expressly supplies the Article 46 finding."),
        ("26.1", "C2", "E3", "Paragraph 192 also supports the missing comparable-procedures evidence claim."),
        ("26.1", "C3", "E3", "Paragraph 192 also supports the missing divergent-outcome evidence claim."),
        ("27.1", "C3", "E2", "Paragraph 145 also supports the reasoned-decision violation, beyond the case date/number."),
        ("30.1", "C4", "E3", "Paragraph 105 expressly identifies both decisions and the absence of substantial/compelling circumstances."),
    ):
        add_cite(alias, cid, labels, "supported", why)
    add_cite("20.1", "C5", "E1", "unsupported",
             "The emitted Croatia passage conditions free counsel on resources and law, contradicting the answer's later 'automatic' claim.")

    for alias, cid, labels, why in (
        ("10.1", "C2", "E2,E3", "The compound claim needs both equality of arms (paragraph 55) and adversarial proceedings (paragraph 56). E3 alone does not establish both; assess the emitted passages jointly."),
        ("30.1", "C3", "E2,E3", "E2 states the substantial/compelling standard; E3 finds it unmet in this case. Replace two independent support rows with one complete joint group."),
    ):
        old = [r for r in a[alias]["citations"] if r[0] == cid]
        new = [cid, labels, "supported", why]
        a[alias]["citations"] = [r for r in a[alias]["citations"] if r[0] != cid] + [new]
        change("citation", alias, cid + " joint group", old, [new], why)

    # The explicit Article 31 finding is a distinct material outcome omitted
    # from the uploaded inventory, even though its explanation was inventoried.
    why = "The answer expressly asserts an Article 31 violation. Its page-split conclusion needs E4 AND E5 (paragraph 106), rather than discarding E4 as unrelated."
    row = ["C5", "The Court found an Article 31 violation", "The Court found an Article 31 violation",
           "correct", "R4,R5", "supported", "E4,E5", why]
    a["30.1"]["claims"].append(row)
    change("claim inventory", "30.1", "C5", None, row, why)
    old = next(r for r in a["30.1"]["citations"] if r[0] == "unassigned" and r[1] == "E4")
    new = ["C5", "E4,E5", "supported", why]
    a["30.1"]["citations"].remove(old)
    a["30.1"]["citations"].append(new)
    change("citation", "30.1", "C5 / E4,E5", old, new, why)

    why = ("Each shared finding concerns both judgments. Individual one-case excerpts do not independently support the full cross-case claim. "
           "Use emitted passages jointly; retain E5 as unassigned because its case-specific limitation is not asserted. "
           "C3 is the general ECtHR standard stated in E2; no identical statutory error is inferred.")
    old = copy.deepcopy(a["32.1"]["citations"])
    a["32.1"]["citations"] = [
        ["C1", "E1,E4,E6,E7", "supported", "KI172/23 paragraphs 97/100 and KI184/23 paragraphs 82/83 jointly establish formalism and disproportionate access impairment in both cases."],
        ["C2", "E1,E2,E6,E7", "supported", "The ECtHR-based interpretation standard and the two applications are assessed together as a doctrinal paraphrase, not identical statutory analyses."],
        ["C3", "E2", "supported", "Paragraph 98 expressly states the general legal-certainty/proper-administration-of-justice criteria."],
        ["C4", "E3,E8", "supported", "KI172/23 paragraph 99 and KI184/23 paragraph 84 each give the Article 31 access-only conclusion."],
        ["unassigned", "E5", "unsupported", "The case-by-case limitation is not asserted as a material claim in the answer."],
    ]
    change("citation", "32.1", "cross-case groups", old, a["32.1"]["citations"], why)
    return c, a, changes


def validate(gold, manifest, packets, contexts, answers, original_answers):
    if set(contexts) != set(manifest) or set(answers) != set(manifest):
        raise ValueError("Batch membership differs")
    counts = Counter()
    for alias, entry in manifest.items():
        p, c, a = packets[alias], contexts[alias], answers[alias]
        if c["question_id"] != p["question_id"] or a["question_id"] != p["question_id"]:
            raise ValueError("Question identity differs")
        units = {f"F{i}" for i in range(1, len(p["atomic_facts"]) + 1)} | set(p["qualifications"])
        if set(c["summary"]) != units or set(a["summary"]) != units | {"Answer behavior", "Claim inventory complete"}:
            raise ValueError("Missing/extra scoring units")
        evidence = {e["label"]: e for e in p["supplied_evidence"]}
        reference = {f"R{i}": span for i, span in enumerate(p["source_reference_sets"][0]["spans"], 1)}
        for e in evidence.values():
            gold.span(e, require_text=True)
        for unit, (label, passages, reason) in c["summary"].items():
            allowed = {"supported", "unsupported"} if unit.startswith("F") else {"supported", "unsupported", "not_required"}
            if label not in allowed or not reason or set(refs(passages)) - evidence.keys() or (label == "supported" and not refs(passages)):
                raise ValueError("Invalid context judgment")
            counts["context_" + label] += 1
        for unit in units:
            label, reason = a["summary"][unit]
            allowed = {"correct", "missing", "contradicted"} if unit.startswith("F") else {"satisfied", "violated"}
            if label not in allowed or not reason:
                raise ValueError("Invalid answer unit")
        if a["summary"]["Answer behavior"][0] not in {"answered", "mixed", "abstained"} or a["summary"]["Claim inventory complete"][0] != "yes":
            raise ValueError("Unresolved answer summary")
        claims = {}
        for row in a["claims"]:
            cid, quote, text, correctness, sources, grounding, witnesses, reason = row
            if cid in claims or not re.fullmatch(r"C[1-9]\d*", cid):
                raise ValueError("Duplicate/invalid material claim")
            if not quote or quote.replace(r"\n", "\n") not in p["answer"] or not text or not reason:
                raise ValueError("Nonliteral or unexplained claim")
            if correctness not in {"correct", "incorrect", "not_established"}:
                raise ValueError("Unresolved correctness")
            spans = source_refs(gold, sources, reference, evidence)
            if correctness == "correct" and not spans:
                raise ValueError("Correct claim lacks source witness")
            if grounding not in {"supported", "unsupported"} or set(refs(witnesses)) - evidence.keys() or (grounding == "supported" and not refs(witnesses)):
                raise ValueError("Invalid grounding")
            claims[cid] = row
            counts["claims"] += 1
        emitted, accounted, groups, unassigned = set(p["emitted_citations"]), set(), set(), set()
        for cid, ids, support, reason in a["citations"]:
            labels = refs(ids)
            if not labels or set(labels) - emitted or support not in {"supported", "unsupported"} or not reason:
                raise ValueError("Citation is not an emitted ID or is unresolved")
            if support == "supported" and set(labels) - evidence.keys():
                raise ValueError("Invalid citation cannot support a claim")
            key = (cid, tuple(sorted(labels)))
            if key in groups:
                raise ValueError("Duplicate claim-citation group")
            groups.add(key)
            if cid == "unassigned":
                if support != "unsupported" or unassigned.intersection(labels):
                    raise ValueError("Invalid unassigned citation")
                unassigned.update(labels)
            elif cid not in claims:
                raise ValueError("Citation has no material claim")
            else:
                accounted.update(labels)
            counts["citation_groups"] += 1
        if accounted & unassigned or accounted | unassigned != emitted:
            raise ValueError("Every emitted citation needs exactly an assigned or unassigned disposition")
        if alias in LOCKED and source_signature(a) != source_signature(original_answers[alias]):
            raise ValueError("Approved reused source judgment changed")
    return dict(counts)


def render(phase, rows, packets):
    lines = [f"# Oracle Batch 01 — proposed {phase} worksheet", "",
             "Status: source-based proposals pending author approval; not imported or scored. "
             "Original responses, frozen references and reused source judgments remain unchanged.", ""]
    for alias, row in rows.items():
        p = packets[alias]
        lines += [f"## Question {alias.split('.')[0]} · {p['question_id']}", "", f"**Split: {p['split']}**", "", p["question"], "",
                  f"### {'Context' if phase == 'context' else 'Response'} {alias}", ""]
        header = ["Unit", "Label", "Passages", "Reason"] if phase == "context" else ["Item", "Label", "Reason"]
        lines += [table(header, [[unit, *value] for unit, value in row["summary"].items()]), ""]
        if phase == "answer":
            lines += [table(["Claim ID", "Exact quote from answer", "Claim in your words", "Source correctness", "Source references", "Grounding", "Grounding passages", "Reason"], row["claims"]), "",
                      table(["Claim ID or `unassigned`", "Emitted citations", "Citation support", "Reason"], row["citations"]), ""]
    return "\n".join(lines)


def describe(change, side):
    value = change[side]
    if value is None:
        return "not mapped" if change["phase"] == "citation" else "not inventoried"
    if change["phase"] in {"context", "answer"}:
        return value[0] + (f" ({value[1]})" if change["phase"] == "context" and value[1] else "")
    rows = value if value and isinstance(value[0], list) else [value]
    if change["phase"] == "claim inventory":
        return f"{value[0]}: {value[3]}, {value[5]} ({value[6]})"
    return "; ".join(f"{r[0]}: {r[1]} = {r[2]}" for r in rows)


def run(input_dir):
    if (OUT / "validation.json").exists():
        previous = load(OUT / "validation.json")
        for name, digest in previous["output_files_sha256"].items():
            path = OUT / name
            if not path.exists() or sha(path.read_bytes()) != digest:
                raise ValueError("Refusing to overwrite edited reconciliation materials; preserve this version")
    protected = sealed_inputs()
    preparation = load(ORACLE / "preparation_validation.json")
    for name, digest in preparation["output_files_sha256"].items():
        if sha((ORACLE / name).read_bytes()) != digest:
            raise ValueError("Original oracle preparation changed")
        protected[(ORACLE / name).relative_to(ROOT).as_posix()] = digest
    for name in ("pilot_development_scoring_rubric_v1.md",
                 "exploratory_review_v1/proposals_v1/approval_points.md",
                 "exploratory_review_v1/proposals_v1/source_review.json"):
        path = ROOT / "derived/benchmark" / name
        protected[path.relative_to(ROOT).as_posix()] = sha(path.read_bytes())
    input_hashes = {}
    for name in FILES:
        raw = (input_dir / name).read_bytes()
        path = OUT / "inputs" / name
        if path.exists() and path.read_bytes() != raw:
            raise ValueError("Preserve existing reconciliation version; uploaded input changed")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        input_hashes[name] = sha(raw)
    texts = [(OUT / "inputs" / name).read_text(encoding="utf-8-sig") for name in FILES[:2]]
    normalized, repairs = repair_context(texts[0])
    contexts = parse_worksheet(normalized, "contexts")
    answers = parse_worksheet(texts[1], "answers")
    manifest = load(ORACLE / "_private/batch_01_manifest.json")
    stored = {p["oracle_id"]: p for p in load(ORACLE / "_private/packets.json")}
    packets = {a: stored[e["oracle_id"]] for a, e in manifest.items()}
    originals = parse_worksheet((ORACLE / "batch_01/02_answer_worksheet.md").read_text(encoding="utf-8"), "answers")
    for alias in LOCKED:
        if source_signature(answers[alias]) != source_signature(originals[alias]):
            raise ValueError("Uploaded worksheet changed an approved source-only reused verdict")
    gold, _, export, lock = main_inputs()
    _, controls = research_inputs(export, lock)
    actual = {r["request"]["question_id"]: r for r in controls["records"] if r["response"].get("generation")}
    for alias, p in packets.items():
        fresh = record_packet(gold, actual[p["question_id"]])
        if any(p[k] != v for k, v in fresh.items()) or p["binding"] != manifest[alias]["binding"]:
            raise ValueError("Oracle packet no longer matches the saved raw generation/evidence")
    proposed_contexts, proposed_answers, changes = propose(contexts, answers, packets)
    counts = validate(gold, manifest, packets, proposed_contexts, proposed_answers, originals)
    roles = load(ROOT / "derived/benchmark/exploratory_review_v1/proposals_v1/source_review.json")["questions"]
    expected_context_roles = {a for a, p in packets.items() if not isinstance(roles[p["question_id"]]["qualification_support"]["Q1"], str)}
    if set(CONTEXT) != expected_context_roles:
        raise ValueError("Context proposal roles diverged from the accepted source review")
    outputs = {
        "01_context_worksheet_format_repaired.md": normalized,
        "01_context_worksheet_proposed.md": render("context", proposed_contexts, packets),
        "02_answer_worksheet_proposed.md": render("answer", proposed_answers, packets),
    }
    # Reparse the actual rendered files: Markdown escaping is part of validity.
    if parse_worksheet(outputs["01_context_worksheet_proposed.md"], "contexts") != proposed_contexts or parse_worksheet(outputs["02_answer_worksheet_proposed.md"], "answers") != proposed_answers:
        raise ValueError("Rendered proposal round trip differs")
    approval = ["# Oracle Batch 01 — proposed changes for approval", "",
                "Only changes to the uploaded judgments/mappings appear below. All are proposals; nothing has been imported. "
                "Read the original [context evidence](../batch_01/01_context_reading.md) or [answers and references](../batch_01/02_answer_reading.md) by question number.", "",
                "## Context labels", "",
                table(["Question / unit", "Submitted", "Proposed", "Evidence / reason"],
                      [[f"{x['alias']} / {x['unit']}", describe(x, "before"), describe(x, "after"), x["reason"]] for x in changes if x["phase"] == "context"]), "",
                "## Answer labels", "",
                table(["Response / unit", "Submitted", "Proposed", "Reason"],
                      [[f"{x['alias']} / {x['unit']}", describe(x, "before"), describe(x, "after"), x["reason"]] for x in changes if x["phase"] == "answer"]), "",
                "## Material claim and citation mappings", "",
                "These changes affect citation precision/coverage and one material-claim inventory. Joint groups are AND evidence; "
                "separate supported groups would be alternatives. Raw generated IDs remain exactly as emitted. "
                "A claim can be source-correct or grounded while its citation is unsupported.", "",
                table(["Response / mapping", "Submitted", "Proposed", "Reason"],
                      [[f"{x['alias']} / {x['unit']}", describe(x, "before"), describe(x, "after"), x["reason"]] for x in changes if x["phase"] not in {"context", "answer"}]), ""]
    outputs["approval_changes.md"] = "\n".join(approval)
    outputs["README.md"] = "\n".join([
        "# Oracle Batch 01 reconciliation", "",
        "Status: pending author approval. All 32 context/answer pairs were checked against their bound raw generation, frozen adjusted-text evidence, approved scoring units and rubric. No oracle scores or official imports were produced.", "",
        "Open [only the proposed changes](approval_changes.md) first. Complete proposed worksheets are [contexts](01_context_worksheet_proposed.md) and [answers/citations](02_answer_worksheet_proposed.md). The original uploads are byte-preserved in `inputs/`.", "",
        f"Mechanical repair: {repairs} headings detached from table rows; the format-only worksheet has exactly the submitted labels. Four source-only reused responses (01.1, 02.1, 17.1, 18.1) retain every source field, summary and claim inventory. Their target-context grounding/citations were checked separately.", "",
        "Retained judgments are documented in `flag_dispositions.json`, without creating another approval list. In particular: the Albania constitution-wide absence claim remains not_established; the Article-25-scoped reading remains; de facto confiscation and the KI108/22 hearing fact remain missing; Civil/Contested Procedure is treated as a faithful translation here; no identical statutory analyses are inferred in the cross-case answer. The licence-date conflict is not resolved: the volunteered unqualified exact dates remain not_established while the supplied paragraphs ground their wording. No mandatory expiry-date target is introduced.", "",
        "One reason-only clarification (21.1 F1) identifies the missing actual privacy holding rather than requiring the literal Article 36 number. Its label is unchanged. The known KI108/22 hearing-anchor limitation is preserved. Original main-120, final-test and repeat results and the prepared oracle labels remain unchanged.", "",
        "Next-step prompt: Approve the Oracle Batch 01 proposed changes (or list exceptions), import the reconciled worksheets into a separate oracle diagnostic label store, close Batch 01, and show me Batch 02. Preserve all raw responses and completed main/repeat results.", "",
        "Reproduce preparation: `derived/.venv/Scripts/python.exe derived/reconcile_oracle_batch01.py` (use `--inputs-dir` for another upload location). Validate with `derived/.venv/Scripts/python.exe -m unittest discover -s derived -p test_oracle_batch01_reconciliation.py -v`. Preparation refuses to overwrite edited review materials.", "",
    ])
    for name, text in outputs.items():
        (OUT / name).write_text(text, encoding="utf-8", newline="\n")
    flags = {
        "03.1": "Retain C2 not_established/unsupported: one article does not prove absence from an entire constitution; Germany promotion-duty fact remains correct.",
        "05.1": "Retain F2 missing: the answer gives Article 46 but does not assert de facto confiscation.",
        "09.1": "Retain the Article-25-scoped source-correct reading; propose Q1 violated because the required reason is omitted.",
        "14.1": "Propose F2 correct: direct semantic response asserts the violation in the Article 31 question's scope; no literal-number test.",
        "16.1": "Retain hearing F1 missing and context F1 unsupported; no gold repair or inference from the operative clause.",
        "20.1": "Retain choice-of-counsel missing and automatic-counsel claim incorrect; propose F4 contradicted and Q1 satisfied to separate the contradictory fact from the cross-country guard.",
        "21.1": "Retain F1 missing for missing actual privacy holding (reason clarified), Q1 violated and Q2 satisfied. Propose context Q1 unsupported and raw-ID citation support corrections.",
        "24.1": "Retain date claim not_established but grounded; no choice between conflicting expiry dates, no frozen-source change.",
        "31.1": "Retain the same date-conflict treatment and unexpired-period qualification; correct raw-ID citation support only.",
        "13.1": "Retain Civil/Contested Procedure as a functional translation with the correct Article 224(2) rule and attribution; no new legal-title penalty.",
        "32.1": "Retain source-correct shared access/formalism and general ECtHR standard. Propose threshold fact missing and complete joint cross-case citation groups; no identical statutes assumed.",
    }
    write_json(OUT / "flag_dispositions.json", {"status": "proposed_reconciliation", "submitted_flags": flags})
    write_json(OUT / "reconciliation.json", {
        "schema": "oracle_batch_reconciliation_v1", "status": "pending_author_approval", "origin": "agent_proposal",
        "batch": "batch_01", "input_files_sha256": input_hashes,
        "oracle_bindings": {a: {k: p[k] for k in ("question_id", "oracle_id", "binding", "raw_control_record_sha256", "reuse")} for a, p in packets.items()},
        "format_repairs": repairs, "changes": changes,
        "reason_only_clarifications": [{"alias": "21.1", "unit": "F1", "label": "missing", "before": answers["21.1"]["summary"]["F1"][1], "after": proposed_answers["21.1"]["summary"]["F1"][1]}],
        "baseline_contexts": contexts, "baseline_answers": answers,
        "proposed_contexts": proposed_contexts, "proposed_answers": proposed_answers,
    })
    check_protected(protected)
    for name, digest in input_hashes.items():
        if sha((input_dir / name).read_bytes()) != digest or sha((OUT / "inputs" / name).read_bytes()) != digest:
            raise ValueError("Review input changed")
    output_hashes = {p.relative_to(OUT).as_posix(): sha(p.read_bytes()) for p in sorted(OUT.rglob("*")) if p.is_file() and p.name != "validation.json"}
    result = {"status": "validated_proposals_pending_author_approval", "contexts": len(contexts), "answers": len(answers),
              "source_only_reused_verdicts_preserved": len(LOCKED), "format_only_heading_repairs": repairs,
              "change_counts": dict(Counter(x["phase"] for x in changes)), "proposed_counts": counts,
              "raw_records_and_evidence_reverified": len(packets), "protected_files": len(protected),
              "protected_files_sha256": protected, "input_files_sha256": input_hashes, "output_files_sha256": output_hashes,
              "official_imports": 0, "new_generations": 0, "published_semantic_scores": 0}
    write_json(OUT / "validation.json", result)
    print({k: v for k, v in result.items() if not k.endswith("sha256")})
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs-dir", type=Path, default=Path.home() / "Downloads")
    run(parser.parse_args().inputs_dir)
