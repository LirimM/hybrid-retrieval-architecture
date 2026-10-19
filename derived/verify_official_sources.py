"""Compare immutable local judgments to official court PDFs and record proven matches.

Only source identity, case identifiers, and the explicit translation disclaimer are
promoted. Selection, publication dates, and legal conclusions remain review tasks.
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen

from pypdf import PdfReader

from review_workflow import HERE, REVIEW, ROOT, digest, safe_source_path

URLS = HERE / "review" / "official_pdf_urls.json"
CACHE = HERE / "artifacts" / "source_checks"
REPORT = HERE / "review" / "official_pdf_matches.json"
DISCLAIMER = "this translation is unofficial and serves for informational purposes only"


def save_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def normalized_id(value: str) -> str:
    return re.sub(r"\W", "", value).upper()


def check_one(config: dict, candidate: dict, cache_dir: Path, download: bool) -> dict:
    rel = config["path"]
    url = config["url"]
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname != "gjk-ks.org" or not parsed.path.lower().endswith(".pdf"):
        raise ValueError(f"Not an official court PDF URL: {url}")
    cache_name = config["cache_name"]
    if Path(cache_name).name != cache_name or not cache_name.lower().endswith(".pdf"):
        raise ValueError(f"Unsafe cache name: {cache_name}")
    if candidate["kind"] != "judgment" or candidate["origin"] != "resources_pdf":
        raise ValueError(f"Expected an original judgment PDF: {rel}")
    cached = cache_dir / cache_name
    if download:
        cache_dir.mkdir(parents=True, exist_ok=True)
        with urlopen(url, timeout=30) as response:
            payload = response.read()
        if not payload.startswith(b"%PDF-"):
            raise ValueError(f"Official URL did not return a PDF: {url}")
        cached.write_bytes(payload)
    if not cached.is_file():
        raise FileNotFoundError(f"Official PDF not cached: {cached}. Run with --download.")
    source_hash = digest(safe_source_path(rel))
    official_hash = digest(cached)
    if source_hash != candidate["source_sha256"] or official_hash != source_hash:
        raise ValueError(f"SHA-256 mismatch for {rel}: local={source_hash}, official={official_hash}")
    first_page = " ".join((PdfReader(str(cached)).pages[0].extract_text() or "").split())
    compact_page = normalized_id(first_page)
    case_ids = candidate["case_ids"]
    if not case_ids or any(normalized_id(case_id) not in compact_page for case_id in case_ids):
        raise ValueError(f"First page lacks reviewed case identifier(s): {rel}")
    unofficial = DISCLAIMER in first_page.casefold()
    if not unofficial:
        raise ValueError(f"Expected English unofficial-translation notice absent: {rel}")
    return {"path": rel, "official_pdf_url": url, "source_sha256": source_hash,
            "official_sha256": official_hash, "case_ids_on_first_page": case_ids,
            "translation_notice": "unofficial", "checked_on": date.today().isoformat(),
            "method": "downloaded_official_pdf_exact_sha256_and_first_page"}


def apply_matches(review: dict, checks: list[dict]) -> None:
    by_path = {row["path"]: row for row in review["records"]}
    for check in checks:
        row = by_path[check["path"]]
        source = row["review"]["source"]
        if source.get("url") not in (None, check["official_pdf_url"]):
            raise ValueError(f"Conflicting reviewed source URL: {check['path']}")
        source.update(url=check["official_pdf_url"], checked=True,
                      matched_identifiers=True,
                      note="Official Constitutional Court PDF is byte-identical to the immutable local PDF; first-page case identifier matched.",
                      byte_match={"method": check["method"], "sha256": check["official_sha256"],
                                  "checked_on": check["checked_on"]})
        row["review"]["identifiers_checked"] = True
        row["review"]["translation"].update(status="unofficial", checked=True,
            evidence="Byte-identical official court PDF first page says: 'This translation is unofficial and serves for informational purposes only.'")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", help="Fetch official PDFs to ignored artifacts")
    parser.add_argument("--apply", action="store_true", help="Record proven fields in candidates.json")
    parser.add_argument("--urls", type=Path, default=URLS)
    parser.add_argument("--review", type=Path, default=REVIEW)
    parser.add_argument("--cache-dir", type=Path, default=CACHE)
    parser.add_argument("--report", type=Path, default=REPORT)
    args = parser.parse_args()
    config = json.loads(args.urls.read_text(encoding="utf-8"))
    review = json.loads(args.review.read_text(encoding="utf-8"))
    by_path = {row["path"]: row for row in review["records"]}
    checks = [check_one(row, by_path[row["path"]], args.cache_dir, args.download)
              for row in config["records"]]
    if len({row["path"] for row in checks}) != len(checks):
        raise ValueError("Duplicate official-source path")
    # A repeat verification should not rewrite the date on an unchanged match.
    if args.report.is_file():
        previous = {row["path"]: row for row in
                    json.loads(args.report.read_text(encoding="utf-8")).get("records", [])}
        for check in checks:
            prior = previous.get(check["path"], {})
            if all(prior.get(field) == check[field] for field in
                   ("official_pdf_url", "source_sha256", "official_sha256", "method")) and \
               prior.get("checked_on"):
                check["checked_on"] = prior["checked_on"]
    if args.apply:
        apply_matches(review, checks)
        save_json(args.review, review)
    save_json(args.report, {"scope": "official_pdf_byte_matches", "records": checks})
    print(json.dumps({"matched": len(checks), "applied": args.apply,
                      "report": str(args.report)}, indent=2))


if __name__ == "__main__":
    main()
