"""Reconcile supplied Batch 02 by substance; publish proposals, never import.

Decisions and evidence groups below are explicit source-based adjudications.
Frozen fact units, saved prose and emitted identifiers are never rewritten.
"""
from __future__ import annotations

import copy
from collections import Counter
import csv
import io
import re

from diagnostic_review import main_inputs, research_inputs, sealed_inputs
from evaluation_core import ROOT, sha
from exploratory_review import check_protected, load, write_json
from import_exploratory_review import refs, source_refs
from prepare_oracle_review import OUT as ORACLE, parse_worksheet, record_packet
from reconcile_oracle_batch01 import render
from review_exploratory_outputs import table

OUT = ORACLE / "reconciliation_batch_02_v1"
INTAKE = ORACLE / "received_batch_02_v1"

# Each of the twenty partial facts has its own substantive reason. No fraction
# or new partial-credit endpoint is introduced. A faithful holding paraphrase
# need not repeat its article number; an omitted required condition stays missing.
FACTS = {
    ("02.1", "F2"): ("missing", "The answer identifies the disputed start/duration, but omits participation by both the applicant and Liquidation Authority required by the complete fact; E1 paragraphs 70-71."),
    ("04.1", "F1"): ("missing", "Generic failure to review legality does not convey the substantive universal-supply criteria/Article 37(2) benchmark required by F1; E1 paragraph 75 plus E2 paragraph 78. This is missing content, not a literal article-number test."),
    ("06.1", "F1"): ("missing", "Naming KI145/18 and inadequate reasoning does not state the required response to inconsistent treatment of comparable cases; E1 paragraphs 79-80."),
    ("07.1", "F4"): ("correct", "The answer expressly calls the Article 25 allegations ungrounded and the investigation sufficient. This faithfully conveys the non-contravention outcome in E2 paragraphs 66-67/E3; repeating the appellate decision ID is unnecessary."),
    ("09.1", "F1"): ("contradicted", "The blanket assertion that no documents were translated conflicts with E1: TAK emailed the Serbian draft audit report on 21 July 2023. Use the frozen contradicted label, not incorrect for a required fact."),
    ("09.1", "F2"): ("correct", "The answer does assert non-Serbian later proceedings/documents. That part matches E2-E3, although its broader denial of any translation separately contradicts F1 and remains an incorrect material claim."),
    ("09.1", "F3"): ("missing", "A prospective 'unless the Applicant expressly waives' condition does not assert that he had not actually waived the right in this case. E3 paragraph 99(iii) states the historical fact."),
    ("08.1", "F2"): ("correct", "The Constitutional Court's express finding that the proceedings were unreasonable, contrasted with the other case's non-violation, conveys the reasonable-time violation. E2/E3 establish it; no verbatim Article 31 repetition is required."),
    ("12.1", "F4"): ("correct", "In this direct comparison of the two Article 31 conclusions, the answer characterizes KI106/25's exercise of powers as compliant and rightful while contrasting KI121/23's violation. That is a faithful scoped non-violation paraphrase, not merely an article-number match; E1 paragraphs 75-76."),
    ("12.1", "F5"): ("correct", "The sentence is expressly framed as the Constitutional Court's assessment of the Supreme Court's reasoning, matching E4 paragraph 100. It does not claim an express quotation or admission using the words 'facts were incomplete'."),
    ("13.1", "F11"): ("correct", "The question and opening establish Article 25 as the scope of both cases, and the answer affirmatively states that the second investigation fulfilled the obligations. This conveys the non-violation finding in E3 without repeating the number."),
    ("17.1", "F1"): ("missing", "The Supreme Court is correctly identified, but the fixed compound unit also requires the Court of Appeals' duty to refer rather than decide the allocation itself; this is absent. E1 paragraph 64 supplies it."),
    ("18.1", "F2"): ("missing", "A generic assertion of timeliness omits both the 5 May 2016 filing and the follow-up thirty-day period required by F2; E1 paragraph 61."),
    ("18.1", "F3"): ("missing", "The answer states a wrong deadline calculation but does not state impairment of court access/fair trial. A statutory error alone does not assert the separate constitutional outcome in E2 paragraphs 64-65."),
    ("19.1", "F3"): ("correct", "The answer says guilt rested on other identified evidence and the result would not change on retrial. This faithfully expresses that A.S.'s testimony was neither sole nor decisive; E2 paragraphs 78-81."),
    ("20.1", "F1"): ("contradicted", "The objection and Article 211(4)(c) are identified, but their attribution to a 'Law on Constitutional Petitions' contradicts the required Law on Contested Procedure. This is a different statute title, not the accepted Civil/Contested Procedure translation variant."),
    ("20.1", "F2"): ("correct", "The answer explicitly calls the omission incompatible with the right to a reasoned court decision. This conveys the Article 31 reasoning violation in E2 paragraphs 69-70 without requiring the numeral."),
    ("23.1", "F1"): ("missing", "The substantive demands and wage period are supplied, but the fixed fact also requires the contrast with the Supreme Court's costs-only discussion; the answer never states that contrast. E1 paragraphs 60-61."),
    ("24.1", "F4"): ("missing", "Receiving a Ministry opinion after the hearing does not supply the required fact that the Supreme Court itself sought it during protection-of-legality proceedings; E2 paragraph 47."),
    ("25.1", "F2"): ("missing", "The answer explains the national-symbol restriction but omits the other producer's well-known mark, a required part of F2; E1 paragraph 130."),
    ("25.1", "F3"): ("missing", "The property outcome and national-symbol explanation are correct, but the answer does not give the separate non-arbitrariness assessment of the regular courts' interpretation required by F3; E1 paragraphs 129/131."),
    ("25.1", "F7"): ("correct", "The answer expressly gives the Court's finding that licence-related property interference was disproportionate. This conveys the property-protection violation in E4 paragraphs 250-251; the Article 46 numeral is not necessary."),
    ("26.1", "F3"): ("correct", "The saved second paragraph expressly states that the AmCham award in KI266/24 was final and binding under the Law on Arbitration; E2 paragraphs 101-102/E5 paragraph 100. The worksheet had omitted this paragraph."),
    ("26.1", "F4"): ("correct", "The saved second paragraph states reopening of the same adjudicated matter as a disguised appeal without substantial and compelling circumstances; E2 paragraphs 101-105."),
    ("26.1", "F5"): ("correct", "The answer expressly states a constitutional res judicata violation in KI266/24. This is the Article 31 finality finding in E2 paragraph 106, conveyed semantically without the number."),
    ("26.1", "F6"): ("correct", "The answer's final sentence expressly keeps the final award in force and says it is not remanded; E3 paragraph 107. The uploaded review missed that sentence."),
    ("31.1", "F3"): ("correct", "The saved Dutch paragraph expressly states Article 17 court access; E2. The uploaded inventory stopped at the Czech paragraph."),
    ("31.1", "F4"): ("correct", "The saved Dutch paragraph expressly states legal representation in legal and administrative proceedings under Article 18(1); E2."),
    ("31.1", "F5"): ("correct", "The saved Dutch paragraph expressly states statutory legal aid for persons of limited means under Article 18(2); E2. The Czech subsection error remains separately incorrect."),
    ("32.1", "F4"): ("missing", "The public-authority condition is supplied, but the fallback to ordinary courts where no other jurisdiction exists is omitted; both are required by F4. E2 Article 19(4)."),
}

# Complete supporting sets for the actual material claims, not a list of every
# related excerpt. Separate rows for one claim are alternative complete groups;
# comma-separated members within a row are joint/AND witnesses.
CITATIONS = {
    "01.1": [("C1", "E1"), ("C2", "E2"), ("C3", "E1", "unsupported")],
    "02.1": [("C1", "E1"), ("C2", "E1,E2")],
    "03.1": [("C1", "E2"), ("C2", "E1"), ("C3", "E3"), ("C4", "E3", "unsupported")],
    "04.1": [("unassigned", "E1", "unsupported"), ("C1", "E2"), ("C2", "E3")],
    "05.1": [("C1", "E1"), ("C2", "E1"), ("C3", "E2,E3")],
    "06.1": [("C1", "E1"), ("C1", "E2"), ("C2", "E1")],
    "07.1": [("C1", "E1"), ("C2", "E1"), ("C3", "E1,E2,E3")],
    "08.1": [("C1", "E1,E2,E3"), ("C2", "E4,E5"), ("C3", "E1,E2,E4,E5")],
    "09.1": [("C1", "E1,E2,E3", "unsupported"), ("C2", "E1"), ("C3", "E3"), ("C4", "E3")],
    "10.1": [("C1", "E1"), ("unassigned", "E2", "unsupported")],
    "11.1": [("unassigned", "E1", "unsupported"), ("C1", "E2"), ("C2", "E2"), ("C3", "E3")],
    "12.1": [("C1", "E1"), ("C2", "E4"), ("C3", "E2,E3"), ("C4", "E1"), ("C5", "E3,E4")],
    "13.1": [("C1", "E1"), ("C2", "E2,E3")],
    "14.1": [("C1", "E1"), ("C2", "E1"), ("C3", "E1")],
    "15.1": [("C1", "E1"), ("C2", "E2"), ("C3", "E3")],
    "16.1": [("C1", "E1")],
    "17.1": [("C1", "E1")],
    "18.1": [("C1", "E1,E2")],
    "19.1": [("C1", "E3", "unsupported"), ("C2", "E1"), ("C3", "E2"), ("C4", "E2")],
    "20.1": [("C1", "E1", "unsupported"), ("C2", "E1"), ("C3", "E1"), ("C4", "E1,E2")],
    "21.1": [("C1", "E2"), ("C2", "E1"), ("C3", "E2")],
    "22.1": [("C1", "E1"), ("C2", "E1")],
    "23.1": [("C1", "E1"), ("C2", "E1")],
    "24.1": [("C1", "E1"), ("C2", "E1"), ("C3", "E2,E3"), ("C4", "E3")],
    "25.1": [("C1", "E1"), ("C2", "E3,E4")],
    "26.1": [("C1", "E1"), ("C1", "E4"), ("C2", "E1"), ("C3", "E4"),
              ("C4", "E2,E5"), ("C5", "E2"), ("C6", "E2"), ("C7", "E3")],
    "27.1": [("C1", "E1"), ("C2", "E1")],
    "28.1": [("C1", "E1,E2")],
    "29.1": [("C1", "E1"), ("C2", "E1"), ("C3", "E1")],
    "30.1": [("C1", "E1"), ("C2", "E1")],
    "31.1": [("C1", "E1"), ("C2", "E1"), ("C3", "E1", "unsupported"), ("C4", "E2"), ("C5", "E2"), ("C6", "E2")],
    "32.1": [("C1", "E1"), ("C2", "E2"), ("C3", "E1"), ("C4", "E2")],
}


def normalize_context(rows):
    result = copy.deepcopy(rows)
    repairs = []
    for alias, row in result.items():
        for unit, value in row["summary"].items():
            if re.fullmatch(r"E\d+(?:\s+E\d+)+", value[1]):
                old = value[1]
                value[1] = ",".join(old.split())
                repairs.append({"alias": alias, "unit": unit, "before": old, "after": value[1], "labels_changed": False})
    return result, repairs


def references(packet):
    spans = [s for group in packet["source_reference_sets"] for s in group["spans"]]
    return {f"R{i}": {k: s[k] for k in ("doc_id", "start", "end")} for i, s in enumerate(spans, 1)}


def emitted_id(alias, label, packet):
    """Resolve disposition identity only; never turn an opaque ID into valid E."""
    span = next(e for e in packet["supplied_evidence"] if e["label"] == label)
    choices = [label, span["id"], f"{span['doc_id']}:{span['start']}:{span['end']}", f"oracle:{span['doc_id']}"]
    if alias == "23.1":
        choices.append("KI161-25")
    found = [x for x in choices if x in packet["emitted_citations"]]
    if len(set(found)) != 1:
        raise ValueError(f"Resolve emitted identifier explicitly for {alias} {label}: {found}")
    return found[0]


def cite_key(row):
    return row[0], tuple(sorted(refs(row[1]))), row[2]


def build_citations(alias, packet, baseline):
    rows = []
    evidence = {e["label"] for e in packet["supplied_evidence"]}
    for spec in CITATIONS[alias]:
        cid, witnesses = spec[:2]
        intended = spec[2] if len(spec) == 3 else "supported"
        labels = list(dict.fromkeys(emitted_id(alias, x, packet) for x in refs(witnesses)))
        invalid = any(x not in evidence for x in labels)
        support = "unsupported" if invalid else intended
        if invalid:
            why = (f"Preserve the actual generated ID(s) verbatim. They are not the required E identifiers and cannot receive citation support under the frozen rule. "
                   f"The separate claim-grounding assessment uses {witnesses}; no ID is repaired in the saved answer.")
        elif intended == "unsupported":
            why = ("The cited passage does not establish this complete claim: it contradicts the asserted rule/attribution, contains only related background, or supports no asserted material claim. "
                   "Source correctness and claim grounding remain separate.")
        else:
            why = f"The emitted {witnesses} passage(s) support this complete material claim, assessed jointly when multiple members are listed; see the exact source/grounding witnesses in the claim row."
        row = [cid, ",".join(labels), support, why]
        same = next((r for r in baseline if cite_key(r) == cite_key(row)), None)
        rows.append(copy.deepcopy(same) if same else row)
    if sorted(map(cite_key, rows)) == sorted(map(cite_key, baseline)):
        return copy.deepcopy(baseline)
    return rows


def propose(contexts, answers, packets):
    c, a = copy.deepcopy(contexts), copy.deepcopy(answers)
    for (alias, unit), (label, why) in FACTS.items():
        a[alias]["summary"][unit] = [label, why]
    a["26.1"]["summary"]["F7"][1] = (
        "The second paragraph does describe reopening, but the first states the implementation obligation rather than explicitly identifying the earlier failure to implement. The complete two-case conduct contrast remains missing; no answer is truncated or ignored.")
    for alias, witnesses, why in (
        ("25.1", "E1,E2", "Q1 contains affirmative scope facts as well as guards: E1 says registration was not cancelled, and E2 distinguishes licence control from equipment confiscation. These are supported, not blanket not_required."),
        ("32.1", "E2", "The Article 10(2) reservation in Article 19(4) is an explicit required qualification in Q1 and is supplied by E2; the other wording limits remain guards."),
    ):
        c[alias]["summary"]["Q1"] = ["supported", witnesses, why]
    c["26.1"]["summary"]["F7"] = ["unsupported", "",
        "E1 states final enforceability and an obligation to implement, but does not expressly establish the prior failure to implement; E2 does expressly establish reopening. Conservatively, the complete historical conduct contrast is not supplied. E4's non-compliance holding does not independently state non-execution. Preserve this gold-context coverage limitation for approval rather than expanding frozen gold."]
    for alias, unit, witnesses, why in (
        ("04.1", "F1", "E1,E2", "E1 supplies the Article 37(2) substantive benchmark; E2 supplies the actual failure to review it. E1 alone states a duty, not its breach."),
        ("04.1", "F2", "E2,E3", "E2 supplies the access-to-court failure; E3 paragraph 81 supplies its Article 31 conclusion."),
        ("28.1", "F1", "E1,E2", "E1 identifies Article 46 among the complaints; E2 disposes of other complaints after the Article 31 finding. E2 alone does not identify Article 46."),
    ):
        c[alias]["summary"][unit] = ["supported", witnesses, why]
    a["25.1"]["summary"]["Q1"] = ["violated", "The affirmative registration-not-cancelled qualification is omitted, as also recorded by missing F1. No physical-equipment confiscation or universal licence rule is asserted; those guard components are not separately failed."]
    a["32.1"]["summary"]["Q1"] = ["violated", "The positive Article 10(2) reservation required by Q1 is omitted. The bounded statement about Article 19(4) does not claim Germany lacks legal aid generally, so that prohibition is respected."]

    # Split the single partial-grounding row at its actual material boundary.
    p = packets["01.1"]
    cut = p["answer"].index(", where she upheld")
    a["01.1"]["claims"][0] = ["C1", p["answer"][:cut], "Successive appellate and Supreme Court panel roles in the same proceedings",
        "correct", "R1", "supported", "E1", "E1 paragraphs 68-69 support this role history. The additional personal upholding/rationale assertion is separately retained as C3, not silently discarded."]
    quote = p["answer"][cut + 2:p["answer"].index(" The judgment affected")]
    a["01.1"]["claims"].append(["C3", quote, "Personal attribution and stated rationale for upholding the judgment",
        "not_established", "R1", "unsupported", "", "E1 describes the panel upholding the later judgment; it does not establish this personal rationale based on both acquittal and conviction findings. Splitting preserves the correct role history without crediting the overstatement."])

    second = packets["26.1"]["answer"].split("\n\n", 1)[1]
    sentences = [
        second[:second.index(" The Court determined")],
        second[second.index("The Court determined"):second.index(" The Court noted")],
        second[second.index("The Court noted"):second.index(" Therefore,")],
        second[second.index("Therefore,"):],
    ]
    for cid, quote, sources, witnesses in zip(("C4", "C5", "C6", "C7"), sentences, ("R2,R5", "R2", "R2", "R3"), ("E2,E5", "E2", "E2", "E3"), strict=True):
        a["26.1"]["claims"].append([cid, quote, quote, "correct", sources, "supported", witnesses,
            "This complete sentence is present in the saved second paragraph and supported by the listed frozen arbitration evidence. It was absent from the uploaded inventory, not absent from the answer."])
    dutch = packets["31.1"]["answer"].split("\n\n", 1)[1]
    sentences = [dutch[:dutch.index(" Article 18(1)")],
                 dutch[dutch.index("Article 18(1)"):dutch.index(" Additionally,")],
                 dutch[dutch.index("Additionally,"):]]
    for cid, quote in zip(("C4", "C5", "C6"), sentences, strict=True):
        a["31.1"]["claims"].append([cid, quote, quote, "correct", "R2", "supported", "E2",
            "This Dutch guarantee appears explicitly in the saved second paragraph and E2. Restoring its inventory does not remove C3's incorrect Czech compensation-subsection attribution."])

    # Explain retained scope interpretations without introducing new labels.
    a["07.1"]["claims"][1][7] = "E1 paragraph 62 reports expert/witness confirmation. Read in the answer's express expert-evidence framing, this is a summary of the Court's evidentiary review, not an independent clinical-negligence adjudication."
    a["20.1"]["claims"][1][7] = "E1 paragraph 65 reports the applicant's case-specific revision objection. The answer introduces it as that party's argument about this revision, not a freestanding judicial rule forbidding every extraordinary remedy. The wrong law title remains separately incorrect in C1."
    a["25.1"]["claims"][1][7] = "E3-E4 give the Court's proportionality reasoning about the challenged licence measure, including absence of a compensation route under that law. Read this as the stated reason at revocation, not denial of the separate post-judgment regular-court route in paragraph 283. No real-world payment finding is added."

    for alias, p in packets.items():
        a[alias]["citations"] = build_citations(alias, p, answers[alias]["citations"])
    return c, a


def validate(gold, manifest, packets, contexts, answers):
    if set(contexts) != set(manifest) or set(answers) != set(manifest):
        raise ValueError("Batch membership changed")
    counts = Counter()
    for alias, packet in packets.items():
        c, a = contexts[alias], answers[alias]
        if packet["reuse"] != "new_prose" or c["question_id"] != packet["question_id"] or a["question_id"] != packet["question_id"]:
            raise ValueError("Question identity or reuse scope changed")
        evidence = {e["label"]: e for e in packet["supplied_evidence"]}
        for e in evidence.values():
            gold.span(e, require_text=True)
        units = {f"F{i}" for i in range(1, len(packet["atomic_facts"]) + 1)} | set(packet["qualifications"])
        if set(c["summary"]) != units or set(a["summary"]) != units | {"Answer behavior", "Claim inventory complete"}:
            raise ValueError("Required units changed")
        for unit in sorted(units):
            label, witnesses, why = c["summary"][unit]
            allowed = {"supported", "unsupported"} if unit.startswith("F") else {"supported", "unsupported", "not_required"}
            if label not in allowed or not why or set(refs(witnesses)) - evidence.keys() or (label == "supported" and not refs(witnesses)):
                raise ValueError("Invalid context label or witness")
            counts["context_" + label] += 1
            label, why = a["summary"][unit]
            allowed = {"correct", "missing", "contradicted"} if unit.startswith("F") else {"satisfied", "violated"}
            if label not in allowed or not why:
                raise ValueError("Unresolved answer fact or qualification")
        if a["summary"]["Answer behavior"][0] not in {"answered", "abstained", "mixed"} or a["summary"]["Claim inventory complete"][0] != "yes":
            raise ValueError("Unresolved answer behavior/inventory")
        claims = {}
        for row in a["claims"]:
            cid, quote, text, correctness, sources, grounding, witnesses, why = row
            if cid in claims or not re.fullmatch(r"C[1-9]\d*", cid) or not quote or quote.replace(r"\n", "\n") not in packet["answer"] or not text or not why:
                raise ValueError("Invalid/nonliteral material claim")
            if correctness not in {"correct", "incorrect", "not_established"}:
                raise ValueError("Unresolved source correctness")
            spans = source_refs(gold, sources, references(packet), evidence)
            if correctness == "correct" and not spans:
                raise ValueError("Correct claim lacks a frozen source witness")
            if grounding not in {"supported", "unsupported"} or set(refs(witnesses)) - evidence.keys() or (grounding == "supported" and not refs(witnesses)):
                raise ValueError("Unresolved grounding or absent actual evidence")
            counts["claims_" + correctness] += 1
            counts["grounding_" + grounding] += 1
            claims[cid] = row
        groups, accounted, unassigned = set(), set(), set()
        for cid, witnesses, support, why in a["citations"]:
            ids = refs(witnesses)
            if not ids or set(ids) - set(packet["emitted_citations"]) or support not in {"supported", "unsupported"} or not why:
                raise ValueError("Citation is unresolved or was not emitted")
            if support == "supported" and set(ids) - evidence.keys():
                raise ValueError("Invalid citation cannot support a claim")
            key = (cid, tuple(sorted(ids)))
            if key in groups:
                raise ValueError("Duplicate claim-citation group")
            groups.add(key)
            if cid == "unassigned":
                if support != "unsupported" or unassigned.intersection(ids):
                    raise ValueError("Unassigned citation must be unsupported")
                unassigned.update(ids)
            elif cid in claims:
                accounted.update(ids)
            else:
                raise ValueError("Citation lacks a material claim")
            counts["citation_" + support] += 1
        if accounted & unassigned or accounted | unassigned != set(packet["emitted_citations"]):
            raise ValueError("Every emitted citation needs an assigned or unassigned disposition")
    return dict(counts)


def differences(bc, ba, pc, pa):
    changes, clarifications = [], []
    for alias in bc:
        qid = bc[alias]["question_id"]
        def add(phase, unit, old, new, why):
            changes.append({"phase": phase, "alias": alias, "question_id": qid, "unit": unit,
                            "before": old, "after": new, "reason": why})
        for phase, before, after in (("context", bc[alias]["summary"], pc[alias]["summary"]), ("answer", ba[alias]["summary"], pa[alias]["summary"])):
            for unit in before:
                old, new = before[unit], after[unit]
                if old[0] != new[0] or (phase == "context" and refs(old[1]) != refs(new[1])):
                    add(phase, unit, old, new, new[-1])
                elif old != new:
                    clarifications.append({"alias": alias, "phase": phase, "unit": unit, "before": old, "after": new})
        old = {r[0]: r for r in ba[alias]["claims"]}
        for row in pa[alias]["claims"]:
            previous = old.get(row[0])
            if previous is None or previous[:7] != row[:7]:
                add("claim inventory", row[0], previous, row, row[7])
            elif previous != row:
                clarifications.append({"alias": alias, "phase": "claim", "unit": row[0], "before": previous, "after": row})
        if sorted(map(cite_key, ba[alias]["citations"])) != sorted(map(cite_key, pa[alias]["citations"])):
            add("citation mappings", "complete groups", ba[alias]["citations"], pa[alias]["citations"],
                "Complete the actual prose-claim mappings, combine joint evidence for compound claims, and preserve malformed emitted IDs as unsupported. Source/grounding labels remain independent. Each group and its reason is in the proposed answer worksheet.")
    return changes, clarifications


def concise(change, side):
    value = change[side]
    if value is None:
        return "not inventoried"
    if change["phase"] in {"context", "answer"}:
        return value[0] + (f" ({value[1]})" if change["phase"] == "context" and value[1] else "")
    if change["phase"] == "claim inventory":
        return f"{value[3]} / {value[5]}: {value[1]}"
    return "; ".join(f"{r[0]} [{r[1]}]: {r[2]}" for r in value)


def run():
    if (OUT / "validation.json").exists():
        for name, digest in load(OUT / "validation.json")["output_files_sha256"].items():
            if not (OUT / name).exists() or sha((OUT / name).read_bytes()) != digest:
                raise ValueError("Preserve edited reconciliation materials; create another version")
    protected = sealed_inputs()
    # Include the now-closed Batch 01, its accepted proposals, current state,
    # original packets, next-batch intake and separately scored repeat copies.
    for folder in (ORACLE, ROOT / "derived/benchmark/repeat_label_reuse_v1"):
        for path in sorted(folder.rglob("*")):
            if path.is_file() and OUT not in path.parents:
                protected[path.relative_to(ROOT).as_posix()] = sha(path.read_bytes())
    for name in ("evaluation_supplement_v1.md", "pilot_development_scoring_rubric_v1.md"):
        path = ROOT / "derived/benchmark" / name
        protected[path.relative_to(ROOT).as_posix()] = sha(path.read_bytes())
    intake = load(INTAKE / "intake.json")
    OUT.mkdir(parents=True, exist_ok=True)
    for name, digest in intake["input_files_sha256"].items():
        raw = (INTAKE / "inputs" / name).read_bytes()
        if sha(raw) != digest:
            raise ValueError("Supplied review changed from the received snapshot")
        path = OUT / "inputs" / name
        path.parent.mkdir(exist_ok=True)
        if path.exists() and path.read_bytes() != raw:
            raise ValueError("Input differs from existing proposal version")
        path.write_bytes(raw)
    bc_raw = parse_worksheet((OUT / "inputs/oracle_batch_02_01_context_worksheet_completed.md").read_text(encoding="utf-8-sig"), "contexts")
    bc, format_repairs = normalize_context(bc_raw)
    ba = parse_worksheet((OUT / "inputs/oracle_batch_02_02_answer_worksheet_completed.md").read_text(encoding="utf-8-sig"), "answers")
    manifest = load(ORACLE / "_private/batch_02_manifest.json")
    stored = {p["oracle_id"]: p for p in load(ORACLE / "_private/packets.json")}
    packets = {a: stored[e["oracle_id"]] for a, e in manifest.items()}
    gold, _, export, lock = main_inputs()
    _, controls = research_inputs(export, lock)
    actual = {r["request"]["question_id"]: r for r in controls["records"] if r["response"].get("generation")}
    for alias, p in packets.items():
        fresh = record_packet(gold, actual[p["question_id"]])
        if any(p[k] != v for k, v in fresh.items()) or p["binding"] != manifest[alias]["binding"]:
            raise ValueError("Saved generation/evidence binding differs")
    pc, pa = propose(bc, ba, packets)
    counts = validate(gold, manifest, packets, pc, pa)
    changes, clarifications = differences(bc, ba, pc, pa)
    partials = [{"alias": a, "unit": u, "before": v[0], "after": pa[a]["summary"][u][0], "reason": pa[a]["summary"][u][1]}
                for a, row in ba.items() for u, v in row["summary"].items() if v[0] == "partial"]
    if len(partials) != 20:
        raise ValueError("Partial inventory changed; reanalyze instead of applying prior decisions")
    text = render("context", pc, packets).replace("# Oracle Batch 01", "# Oracle Batch 02", 1)
    (OUT / "01_context_worksheet_proposed.md").write_text(text, encoding="utf-8", newline="\n")
    text = render("answer", pa, packets).replace("# Oracle Batch 01", "# Oracle Batch 02", 1)
    (OUT / "02_answer_worksheet_proposed.md").write_text(text, encoding="utf-8", newline="\n")
    for phase, name, rows in (("contexts", "01_context_worksheet_proposed.md", pc), ("answers", "02_answer_worksheet_proposed.md", pa)):
        if parse_worksheet((OUT / name).read_text(encoding="utf-8"), phase) != rows:
            raise ValueError("Rendered worksheet round trip changed judgments")
    lines = ["# Oracle Batch 02 — only proposed changes for approval", "",
             "Nothing is imported. Use the unchanged [context reading](../batch_02/01_context_reading.md) and [saved answers/references](../batch_02/02_answer_reading.md) by question number. The tables below omit unchanged judgments.", "",
             "## Answer facts and qualifications", "",
             "Partial is not a frozen label. The twenty partial facts resolve to eight correct, eleven missing and one contradicted, each for the specific reason shown. Semantic credit does not require an article number to be repeated; incomplete compound facts still fail the full unit. No fractional scoring is added.", "",
             table(["Response / unit", "Submitted", "Proposed", "Evidence / reason"], [[f"{x['alias']} / {x['unit']}", concise(x, "before"), concise(x, "after"), x["reason"]] for x in changes if x["phase"] == "answer"]), "",
             "## Context labels and evidence mappings", "",
             "The proposed 26.1 F7 limitation is conservative: a duty to implement is not itself an explicit statement that implementation previously failed. This needs author adjudication; no gold span or supplied context has been expanded.", "",
             table(["Context / unit", "Submitted", "Proposed", "Evidence / reason"], [[f"{x['alias']} / {x['unit']}", concise(x, "before"), concise(x, "after"), x["reason"]] for x in changes if x["phase"] == "context"]), "",
             "## Material-claim inventory and grounding", "",
             "Responses 26.1 and 31.1 each contain a second saved paragraph missed by the uploaded review. Restore its claims; retain the Czech subsection error. In 01.1, separate supported role history from the unsupported personal rationale instead of awarding partial grounding.", "",
             table(["Response / claim", "Submitted", "Proposed", "Reason"], [[f"{x['alias']} / {x['unit']}", concise(x, "before"), concise(x, "after"), x["reason"]] for x in changes if x["phase"] == "claim inventory"]), "",
             "## Citation mappings", "",
             "Each comma-separated group is AND evidence for one complete material claim; multiple groups are alternatives. Raw span/case IDs stay exactly as generated and remain invalid under the required E-identifier rule, even when the underlying claim is grounded. Do not change or normalize the saved answer. The upload had 31 supported rows using non-E IDs; those support verdicts cannot be retained.", "",
             table(["Response", "Submitted groups", "Proposed groups"], [[x["alias"], concise(x, "before"), concise(x, "after")] for x in changes if x["phase"] == "citation mappings"]), ""]
    (OUT / "approval_changes.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    # Keep all 25 supplied flags traceable without asking to approve unchanged
    # findings a second time. These notes do not alter any frozen main label.
    submitted = list(csv.DictReader(io.StringIO((OUT / "inputs/oracle_batch_02_approval_flags.csv").read_text(encoding="utf-8-sig"))))
    flags = []
    for item in submitted:
        alias = f"{int(item['question']):02d}.1"
        flags.append({"submitted": item, "alias": alias,
                      "proposed_changes": [x["unit"] for x in changes if x["alias"] == alias],
                      "retained_fact_labels": {u: v[0] for u, v in pa[alias]["summary"].items() if u.startswith("F") and v[0] == ba[alias]["summary"][u][0]}})
    write_json(OUT / "flag_dispositions.json", {"status": "proposed_reconciliation", "submitted_flags": flags,
        "focused_interpretations": {
            "07.1": "Retain the expert-evidence framing, not a new medical-negligence adjudication.",
            "12.1": "The response attributes the assessment to the Constitutional Court; no express admission quotation is asserted.",
            "20.1": "The remedy objection is a reported applicant argument scoped to the pending revision; the law-title error remains.",
            "25.1": "Compensation wording is read as the Court's reason concerning the challenged measure, not a denial of later regular-court remedies.",
            "26.1": "Restore the omitted second paragraph and four facts. The complete failure-to-implement/reopening contrast remains missing; its context sufficiency is separately flagged.",
            "28.1": "Retain the underlying-merits reservation; no non-violation ruling on Article 46 is inferred.",
            "29.1": "Retain the source-conflicted exact-period claim as not_established but grounded; do not change the approved mechanism/merits facts.",
            "31.1": "Restore all three Dutch facts and claims; retain incorrect Czech compensation attribution to Article 36(2)."}})
    write_json(OUT / "reconciliation.json", {"schema": "oracle_batch_reconciliation_v1", "batch": "batch_02", "status": "pending_author_approval",
        "origin": "agent_proposal", "input_files_sha256": intake["input_files_sha256"],
        "oracle_bindings": {a: {k: p[k] for k in ("question_id", "oracle_id", "binding", "raw_control_record_sha256", "reuse")} for a, p in packets.items()},
        "format_repairs": format_repairs, "partial_resolutions": partials, "changes": changes, "reason_only_clarifications": clarifications,
        "baseline_contexts": bc, "baseline_answers": ba, "proposed_contexts": pc, "proposed_answers": pa})
    (OUT / "README.md").write_text("\n".join([
        "# Oracle Batch 02 reconciliation", "",
        "Status: proposals pending author approval. All 32 final-test oracle answer/context pairs were checked against the bound saved generations, approved atomic facts, rubric and exact frozen source passages. No import or semantic score was published.", "",
        "Open [only the proposed changes](approval_changes.md). Full proposed worksheets: [contexts](01_context_worksheet_proposed.md), [answers/citations](02_answer_worksheet_proposed.md). The five original supplied files are byte-preserved in `inputs/`; 17 space-separated context witness fields are normalized to commas without adding/removing E IDs or changing labels.", "",
        "Two missing second-paragraph inventories are repaired (26.1 and 31.1). All twenty partial facts are individually resolved, and the single partial grounding claim is split into supported role history and a separately unestablished rationale. Unknown generated IDs remain verbatim and unsupported. Qualification omissions are separated from prohibitive guards. The proposed 26.1 conduct-contrast source-coverage limitation is explicit, not a post-hoc gold repair.", "",
        "Current official oracle status stays 33/96 pairs complete; Batch 01 and all main/repeat results are preserved. Batch 02's 32 pairs remain pending until approval/import, followed by Batch 03's 31. No new generation, relevance review, corpus edit or frozen-system change is required.", "",
        "Reproduce: `derived/.venv/Scripts/python.exe derived/reconcile_oracle_batch02.py`. Validate: `derived/.venv/Scripts/python.exe -m unittest discover -s derived -p test_oracle_batch02_reconciliation.py -v`. The script refuses to overwrite edited review outputs.", "",
        "Next-step prompt: I approve the Oracle Batch 02 proposed changes, including the focused context-coverage judgment. Import the reconciled worksheets, close Batch 02, and show me Batch 03.", "",
    ]), encoding="utf-8", newline="\n")
    check_protected(protected)
    output_hashes = {p.relative_to(OUT).as_posix(): sha(p.read_bytes()) for p in sorted(OUT.rglob("*")) if p.is_file() and p.name != "validation.json"}
    result = {"status": "validated_proposals_pending_author_approval", "contexts": 32, "answers": 32,
              "partial_fact_resolutions": dict(Counter(x["after"] for x in partials)), "format_only_reference_repairs": len(format_repairs),
              "change_counts": dict(Counter(x["phase"] for x in changes)), "proposed_counts": counts,
              "raw_generations_and_evidence_reverified": 32, "protected_files": len(protected), "protected_files_sha256": protected,
              "input_files_sha256": intake["input_files_sha256"], "output_files_sha256": output_hashes,
              "official_imports": 0, "new_generations": 0, "published_semantic_scores": 0, "official_oracle_pairs_complete": 33}
    write_json(OUT / "validation.json", result)
    print({k: v for k, v in result.items() if not k.endswith("sha256")})
    return result


if __name__ == "__main__":
    run()
