"""Check Gazette publication dates against local judgment operative clauses."""
from __future__ import annotations

import argparse
import json
import re
from datetime import date, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen

from pypdf import PdfReader

from review_workflow import HERE, REVIEW, safe_source_path
from verify_official_sources import CACHE, save_json

RECORDS = HERE / "review" / "official_publications.json"
REPORT = HERE / "review" / "publication_checks.json"


class GazetteFields(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.current = None
        self.values: dict[str, str] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        ident = dict(attrs).get("id")
        if tag == "span" and ident in {"MainContent_lblDActNo", "MainContent_lblDPubDate"}:
            self.current = ident
            self.values[ident] = ""

    def handle_data(self, data: str) -> None:
        if self.current:
            self.values[self.current] += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "span":
            self.current = None


def check_one(config: dict, candidate: dict, cache_dir: Path, download: bool) -> dict:
    rel = config["path"]
    url = config["record_url"]
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname != "gzk.rks-gov.net" or \
       parsed.path != "/ActDetail.aspx" or not re.fullmatch(r"ActID=\d+", parsed.query):
        raise ValueError(f"Not an Official Gazette act URL: {url}")
    cache_name = config["cache_name"]
    if Path(cache_name).name != cache_name or not cache_name.endswith(".html"):
        raise ValueError(f"Unsafe cache name: {cache_name}")
    cached = cache_dir / cache_name
    if download:
        cache_dir.mkdir(parents=True, exist_ok=True)
        with urlopen(url, timeout=30) as response:
            cached.write_bytes(response.read())
    if not cached.is_file():
        raise FileNotFoundError(f"Gazette record not cached: {cached}. Run with --download.")
    fields = GazetteFields()
    fields.feed(cached.read_text(encoding="utf-8-sig"))
    act_number = fields.values.get("MainContent_lblDActNo", "").strip()
    published = fields.values.get("MainContent_lblDPubDate", "").strip()
    case_ids = candidate["case_ids"]
    if len(case_ids) != 1 or act_number != "GJK-" + case_ids[0] + "-AKGJ":
        raise ValueError(f"Gazette act number does not match local case ID: {rel}: {act_number}")
    publication_date = datetime.strptime(published, "%d.%m.%Y").date().isoformat()
    if publication_date != config["publication_date"]:
        raise ValueError(f"Gazette publication date differs from curated record: {rel}")
    operative_page = config["operative_page"]
    reader = PdfReader(str(safe_source_path(rel)))
    if not 1 <= operative_page <= len(reader.pages):
        raise ValueError(f"Operative page outside local PDF: {rel}")
    page_text = " ".join((reader.pages[operative_page - 1].extract_text() or "").split())
    decides = re.search(r"\bDECIDES\b", page_text, re.I)
    if not decides or config["decision_date_printed"] not in page_text[max(0, decides.start()-500):decides.start()]:
        raise ValueError(f"Decision date absent near operative DECIDES clause: {rel}")
    if date.fromisoformat(config["decision_date"]).isoformat() != config["decision_date"]:
        raise ValueError(f"Invalid decision date: {rel}")
    return {"path": rel, "case_ids": case_ids, "gazette_act_number": act_number,
            "record_url": url, "decision_date": config["decision_date"],
            "decision_date_pdf_page": operative_page,
            "publication_date": publication_date, "checked_on": date.today().isoformat(),
            "method": "gazette_act_number_and_date_plus_local_operative_clause"}


def apply_checks(review: dict, checks: list[dict]) -> None:
    by_path = {row["path"]: row for row in review["records"]}
    for check in checks:
        candidate = by_path[check["path"]]
        source = candidate["review"]["source"]
        if source.get("record_url") not in (None, check["record_url"]):
            raise ValueError(f"Conflicting Gazette URL: {check['path']}")
        dates = candidate["review"]["dates"]
        if dates.get("decision_date") not in (None, check["decision_date"]):
            raise ValueError(f"Conflicting decision date: {check['path']}")
        if dates.get("publication_date") not in (None, check["publication_date"]):
            raise ValueError(f"Conflicting publication date: {check['path']}")
        source["record_url"] = check["record_url"]
        candidate["review"]["identifiers_checked"] = True
        dates.update(decision_date=check["decision_date"], publication_date=check["publication_date"],
                     checked=True, evidence=f"Decision date: local PDF p.{check['decision_date_pdf_page']} immediately before DECIDES. Publication date and case ID: Official Gazette {check['record_url']}",
                     gazette_check={"method": check["method"], "record_url": check["record_url"],
                                    "decision_date": check["decision_date"],
                                    "publication_date": check["publication_date"],
                                    "operative_page": check["decision_date_pdf_page"],
                                    "checked_on": check["checked_on"]})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--records", type=Path, default=RECORDS)
    parser.add_argument("--review", type=Path, default=REVIEW)
    parser.add_argument("--cache-dir", type=Path, default=CACHE)
    parser.add_argument("--report", type=Path, default=REPORT)
    args = parser.parse_args()
    config = json.loads(args.records.read_text(encoding="utf-8"))
    review = json.loads(args.review.read_text(encoding="utf-8"))
    by_path = {row["path"]: row for row in review["records"]}
    checks = [check_one(row, by_path[row["path"]], args.cache_dir, args.download)
              for row in config["records"]]
    if len({row["path"] for row in checks}) != len(checks):
        raise ValueError("Duplicate Gazette path")
    if args.apply:
        apply_checks(review, checks)
        save_json(args.review, review)
    save_json(args.report, {"scope": "official_publication_checks", "records": checks})
    print(json.dumps({"checked": len(checks), "applied": args.apply, "report": str(args.report)}, indent=2))


if __name__ == "__main__":
    main()
