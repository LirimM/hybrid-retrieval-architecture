"""Create a standalone SVG of paired Qwen/Gemma held-out fact recall."""
from __future__ import annotations

import json
import statistics
from pathlib import Path


ROOT = Path(__file__).resolve().parent
BENCH = ROOT / "benchmark"
REVIEW = BENCH / "gemma_answer_review_batches_v1"


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    qwen = {(r["question_id"], r["system"]): r for r in
            read(BENCH / "final_test_results_v1/per_response.json") if r["answerable"]}
    gemma = read(REVIEW / "normalized_answer_level_assessments.json")
    values = []
    for system in "ABCD":
        rows = [r for r in gemma if r["question_id"].startswith("FT-")
                and r["answerable"] and r["system"] == system]
        if len(rows) != 64 or any("pending" in r["fact_labels"] for r in rows):
            raise ValueError(f"Incomplete fact assessment for system {system}")
        q = 100 * statistics.mean(qwen[(r["question_id"], system)]["fact_recall"] for r in rows)
        g = 100 * statistics.mean(sum(x == "correct" for x in r["fact_labels"])
                                  / len(r["fact_labels"]) for r in rows)
        values.append((system, q, g))

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="670" viewBox="0 0 1100 670" role="img" aria-label="Qwen and Gemma macro required-fact recall by system">',
        '<rect width="1100" height="670" fill="#ffffff"/>',
        '<style>text{font-family:Arial,Helvetica,sans-serif;fill:#1f2937}.title{font-size:28px;font-weight:700}.subtitle{font-size:17px}.axis{font-size:14px;fill:#475569}.label{font-size:17px;font-weight:700}.value{font-size:15px;font-weight:700}.note{font-size:13px;fill:#475569}</style>',
        '<text x="80" y="48" class="title">Generator sensitivity: required-fact recall</text>',
        '<text x="80" y="78" class="subtitle">Same 64 answerable held-out questions per system</text>',
        '<rect x="715" y="37" width="16" height="16" fill="#2b5d8a"/><text x="739" y="51" class="axis">Qwen 3.5 4B</text>',
        '<rect x="883" y="37" width="16" height="16" fill="#d9773b"/><text x="907" y="51" class="axis">Gemma 4 E2B</text>',
    ]
    left, bottom, height = 110, 505, 390
    for tick in range(0, 61, 10):
        y = bottom - tick / 60 * height
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="1030" y2="{y:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        parts.append(f'<text x="94" y="{y + 5:.1f}" text-anchor="end" class="axis">{tick}%</text>')
    for index, (system, q, g) in enumerate(values):
        center = 220 + index * 235
        for offset, value, color in ((-52, q, "#2b5d8a"), (8, g, "#d9773b")):
            x = center + offset
            bar_height = value / 60 * height
            y = bottom - bar_height
            parts.append(f'<rect x="{x}" y="{y:.1f}" width="54" height="{bar_height:.1f}" fill="{color}"/>')
            parts.append(f'<text x="{x + 27}" y="{y - 9:.1f}" text-anchor="middle" class="value">{value:.1f}%</text>')
        parts.append(f'<text x="{center - 22}" y="538" text-anchor="middle" class="label">System {system}</text>')
        delta = g - q
        parts.append(f'<text x="{center - 22}" y="563" text-anchor="middle" class="axis">Gemma − Qwen: {delta:+.1f} pp</text>')
    parts.extend([
        '<text x="80" y="613" class="note">Gemma values are assistant-assessed under author blanket approval; Qwen values use accepted answer reviews.</text>',
        '<text x="80" y="635" class="note">This measures required-fact recall, not factual F1, citation accuracy, or model equivalence.</text>',
        '</svg>',
    ])
    output = REVIEW / "focused_fact_recall.svg"
    output.write_text("\n".join(parts) + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
