#!/usr/bin/env python3
"""Summarize a Cu-Ti literature/patent database.

Usage:
  python summarize_cuti_database.py <project_root> [--markdown OUT]
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Tuple


def read_csv(path: Path) -> List[Dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def num(value: Optional[str]) -> Optional[float]:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def elongation(row: Dict[str, str]) -> Optional[float]:
    for key in ("elongation_reported_pct", "total_elongation_pct", "uniform_elongation_pct"):
        value = num(row.get(key))
        if value is not None:
            return value
    return None


def nonempty(value: Optional[str]) -> bool:
    return bool(str(value or "").strip())


def fulltext_like_literature(rows: List[Dict[str, str]]) -> List[Dict[str, str]]:
    result = []
    for row in rows:
        status = (row.get("fulltext_status") or "").lower()
        has_access_token = any(
            token in status
            for token in ("available", "open", "public", "pdf", "html", "fulltext")
        )
        metadata_only = status.startswith("metadata_") or status == "metadata_only"
        if has_access_token and not metadata_only:
            result.append(row)
    return result


def count_duplicate_ids(rows: List[Dict[str, str]], key: str) -> Dict[str, int]:
    counts = Counter(row.get(key, "") for row in rows if nonempty(row.get(key)))
    return {item: count for item, count in counts.items() if count > 1}


def summarize(root: Path) -> Dict[str, object]:
    lit = read_csv(root / "database" / "literature_master.csv")
    patents = read_csv(root / "database" / "patent_candidates.csv")
    pending_lit = read_csv(root / "database" / "pending_fulltext.csv")
    pending_patents = read_csv(root / "database" / "pending_patent_fulltext.csv")
    mech = read_csv(root / "database" / "mechanical_properties.csv")
    ev = read_csv(root / "database" / "extraction_evidence.csv")

    complete: List[Dict[str, str]] = []
    target: List[Tuple[Dict[str, str], float, float, float]] = []
    el6: List[Dict[str, str]] = []
    pending_review: List[Dict[str, str]] = []

    for row in mech:
        ys = num(row.get("yield_strength_mpa"))
        uts = num(row.get("ultimate_tensile_strength_mpa"))
        el = elongation(row)
        if ys is not None and uts is not None and el is not None:
            complete.append(row)
            if ys >= 900 and uts >= 1000 and el >= 6:
                target.append((row, ys, uts, el))
        if el is not None and el >= 6:
            el6.append(row)

        review = (row.get("review_status") or "").lower()
        qa = row.get("qa_flags") or ""
        conf = (row.get("extraction_confidence") or "").lower()
        needs_manual = (row.get("needs_manual_review") or "").lower() == "true"
        if "review" in review or qa or conf == "medium" or needs_manual:
            pending_review.append(row)

    source_type_counts = Counter(row.get("data_source_type", "") or "<blank>" for row in mech)
    review_counts = Counter(row.get("review_status", "") or "<blank>" for row in mech)
    confidence_counts = Counter(row.get("extraction_confidence", "") or "<blank>" for row in mech)

    return {
        "literature_rows": len(lit),
        "patent_rows": len(patents),
        "pending_literature_rows": len(pending_lit),
        "pending_patent_rows": len(pending_patents),
        "mechanical_records": len(mech),
        "evidence_rows": len(ev),
        "complete_ys_uts_el": len(complete),
        "target_window_candidates": len(target),
        "el_ge_6": len(el6),
        "pending_or_manual_review": len(pending_review),
        "local_pdf_files": len(list(root.rglob("*.pdf"))),
        "available_open_public_fulltext_literature": len(fulltext_like_literature(lit)),
        "duplicate_record_ids": count_duplicate_ids(mech, "record_id"),
        "duplicate_literature_ids": count_duplicate_ids(lit, "paper_id"),
        "source_type_counts": dict(source_type_counts.most_common()),
        "review_status_counts": dict(review_counts.most_common()),
        "confidence_counts": dict(confidence_counts.most_common()),
        "target_candidates": [
            {
                "record_id": row.get("record_id", ""),
                "paper_id": row.get("paper_id", ""),
                "alloy_family": row.get("alloy_family", ""),
                "material_form": row.get("material_form", ""),
                "YS": ys,
                "UTS": uts,
                "EL": el,
                "EC_IACS": row.get("electrical_conductivity_iacs", ""),
                "confidence": row.get("extraction_confidence", ""),
                "qa_flags": row.get("qa_flags", ""),
            }
            for row, ys, uts, el in target
        ],
    }


def markdown(summary: Dict[str, object]) -> str:
    lines = [
        "# Cu-Ti Database Status",
        "",
        "| Metric | Count |",
        "|---|---:|",
        f"| Literature rows | {summary['literature_rows']} |",
        f"| Patent rows | {summary['patent_rows']} |",
        f"| Pending literature rows | {summary['pending_literature_rows']} |",
        f"| Pending patent rows | {summary['pending_patent_rows']} |",
        f"| Mechanical records | {summary['mechanical_records']} |",
        f"| Evidence rows | {summary['evidence_rows']} |",
        f"| Complete YS + UTS + EL | {summary['complete_ys_uts_el']} |",
        f"| Target-window candidates | {summary['target_window_candidates']} |",
        f"| EL >= 6% records | {summary['el_ge_6']} |",
        f"| Pending/manual-review records | {summary['pending_or_manual_review']} |",
        f"| Local PDF files | {summary['local_pdf_files']} |",
        f"| Available/open/public fulltext literature | {summary['available_open_public_fulltext_literature']} |",
        "",
        "## Target Candidates",
        "",
        "| Record | Source | Alloy | Form | YS | UTS | EL | EC %IACS | Confidence | QA |",
        "|---|---|---|---|---:|---:|---:|---:|---|---|",
    ]
    for item in summary["target_candidates"]:  # type: ignore[index]
        lines.append(
            "| {record_id} | {paper_id} | {alloy_family} | {material_form} | {YS:g} | {UTS:g} | {EL:g} | {EC_IACS} | {confidence} | {qa_flags} |".format(
                **item
            )
        )

    lines.extend(["", "## Counts By Source Type", "", "| Source type | Count |", "|---|---:|"])
    for key, count in summary["source_type_counts"].items():  # type: ignore[union-attr]
        lines.append(f"| {key} | {count} |")

    lines.extend(["", "## Review Status", "", "| Review status | Count |", "|---|---:|"])
    for key, count in summary["review_status_counts"].items():  # type: ignore[union-attr]
        lines.append(f"| {key} | {count} |")

    duplicate_record_ids = summary["duplicate_record_ids"]  # type: ignore[assignment]
    if duplicate_record_ids:
        lines.extend(["", "## Duplicate Record IDs", "", "| record_id | Count |", "|---|---:|"])
        for key, count in duplicate_record_ids.items():  # type: ignore[union-attr]
            lines.append(f"| {key} | {count} |")

    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("project_root", type=Path)
    parser.add_argument("--markdown", type=Path)
    args = parser.parse_args()

    summary = summarize(args.project_root)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.markdown:
        out = args.markdown
        if not out.is_absolute():
            out = args.project_root / out
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(markdown(summary), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
