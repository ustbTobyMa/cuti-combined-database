#!/usr/bin/env python3
"""Merge the Mac and desktop Cu-Ti databases into an auditable preview database.

This script does not overwrite either source database. It creates:
  merged_cuti_database/database/*.csv
  merged_cuti_database/reports/merge_report.md
  merged_cuti_database/progress.json
"""

from __future__ import annotations

import csv
import json
import re
import shutil
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple


ROOT = Path(__file__).resolve().parents[1]
MAC_ROOT = ROOT / "cu-ti-mac"
DESK_ROOT = ROOT / "CU-Ti-taishiji" / "CuTi_database"
OUT_ROOT = ROOT / "merged_cuti_database"
OUT_DB = OUT_ROOT / "database"
OUT_REPORTS = OUT_ROOT / "reports"
OUT_LOGS = OUT_ROOT / "logs"


def read_csv(path: Path) -> List[Dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: List[Dict[str, str]], fieldnames: Iterable[str]) -> None:
    field_list = list(fieldnames)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=field_list, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in field_list})


def union_fields(rows: Iterable[Dict[str, str]], preferred: Iterable[str] = ()) -> List[str]:
    fields: List[str] = []
    seen = set()
    for key in preferred:
        if key not in seen:
            fields.append(key)
            seen.add(key)
    for row in rows:
        for key in row.keys():
            if key not in seen:
                fields.append(key)
                seen.add(key)
    return fields


def clean(value: Optional[str]) -> str:
    return str(value or "").strip()


def norm_text(value: Optional[str]) -> str:
    text = clean(value).lower()
    text = re.sub(r"[^0-9a-z\u4e00-\u9fff]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def source_score(row: Dict[str, str], origin: str) -> int:
    status = (row.get("fulltext_status") or "").lower()
    score = sum(1 for value in row.values() if clean(value))
    if origin == "desktop":
        score += 5
    if any(token in status for token in ("open", "available", "fulltext", "pdf", "html")):
        score += 8
    if "metadata_only" in status:
        score -= 5
    return score


def first_nonempty(rows: Iterable[Dict[str, str]], key: str) -> str:
    for row in rows:
        value = clean(row.get(key))
        if value:
            return value
    return ""


def num(value: Optional[str]) -> Optional[float]:
    text = clean(value)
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


def literature_key(row: Dict[str, str], origin: str) -> str:
    doi = clean(row.get("doi")).lower()
    if doi:
        return f"lit:doi:{doi}"
    title = norm_text(row.get("title"))
    year = clean(row.get("year"))
    if title:
        return f"lit:title-year:{title}|{year}"
    return f"lit:legacy:{origin}:{clean(row.get('paper_id'))}"


def patent_key(row: Dict[str, str], origin: str) -> str:
    pub = norm_text(row.get("publication_number"))
    app = norm_text(row.get("application_number"))
    family = norm_text(row.get("family_id"))
    if pub:
        return f"pat:publication:{pub}"
    if app:
        return f"pat:application:{app}"
    if family:
        return f"pat:family:{family}"
    return f"pat:legacy:{origin}:{clean(row.get('patent_id'))}"


def load_sources() -> Tuple[
    List[Dict[str, str]],
    List[Dict[str, str]],
    Dict[Tuple[str, str], Dict[str, str]],
    Dict[str, str],
]:
    literature_inputs: List[Tuple[str, Dict[str, str]]] = []
    patent_inputs: List[Tuple[str, Dict[str, str]]] = []

    for origin, root in (("mac", MAC_ROOT), ("desktop", DESK_ROOT)):
        for row in read_csv(root / "database" / "literature_master.csv"):
            literature_inputs.append((origin, row))
        for row in read_csv(root / "database" / "patent_candidates.csv"):
            patent_inputs.append((origin, row))

    lit_groups: Dict[str, List[Tuple[str, Dict[str, str]]]] = defaultdict(list)
    for origin, row in literature_inputs:
        lit_groups[literature_key(row, origin)].append((origin, row))

    source_map_rows: List[Dict[str, str]] = []
    source_master_rows: List[Dict[str, str]] = []
    source_lookup: Dict[Tuple[str, str], Dict[str, str]] = {}
    key_to_source_id: Dict[str, str] = {}

    for idx, key in enumerate(sorted(lit_groups), start=1):
        source_id = f"SRC_LIT_{idx:05d}"
        key_to_source_id[key] = source_id
        group = lit_groups[key]
        best_origin, best = max(group, key=lambda item: source_score(item[1], item[0]))
        ordered_rows = [best] + [row for origin, row in group if row is not best]
        source_master = {
            "source_id": source_id,
            "source_category": "literature",
            "canonical_key": key,
            "preferred_source_database": best_origin,
            "merged_from_count": str(len(group)),
            "legacy_source_ids": ";".join(f"{origin}:{clean(row.get('paper_id'))}" for origin, row in group),
            "title": first_nonempty(ordered_rows, "title"),
            "authors": first_nonempty(ordered_rows, "authors"),
            "year": first_nonempty(ordered_rows, "year"),
            "journal_or_assignee": first_nonempty(ordered_rows, "journal"),
            "doi": first_nonempty(ordered_rows, "doi"),
            "publication_number": "",
            "url": first_nonempty(ordered_rows, "url"),
            "relevance_level": first_nonempty(ordered_rows, "relevance_level"),
            "include_status": first_nonempty(ordered_rows, "include_status"),
            "fulltext_status": first_nonempty(ordered_rows, "fulltext_status"),
            "duplicate_of": first_nonempty(ordered_rows, "duplicate_of"),
            "notes": first_nonempty(ordered_rows, "notes"),
        }
        source_master_rows.append(source_master)
        for origin, row in group:
            old_id = clean(row.get("paper_id"))
            source_lookup[(origin, old_id)] = {
                "source_id": source_id,
                "source_category": "literature",
                "canonical_key": key,
            }
            source_map_rows.append(
                {
                    "source_database": origin,
                    "source_category": "literature",
                    "legacy_source_id": old_id,
                    "source_id": source_id,
                    "canonical_key": key,
                    "title": clean(row.get("title")),
                    "doi": clean(row.get("doi")),
                    "publication_number": "",
                    "duplicate_of": clean(row.get("duplicate_of")),
                }
            )

    patent_groups: Dict[str, List[Tuple[str, Dict[str, str]]]] = defaultdict(list)
    for origin, row in patent_inputs:
        patent_groups[patent_key(row, origin)].append((origin, row))

    patent_key_to_source: Dict[str, str] = {}
    for idx, key in enumerate(sorted(patent_groups), start=1):
        source_id = f"SRC_PAT_{idx:05d}"
        patent_key_to_source[key] = source_id
        group = patent_groups[key]
        best_origin, best = max(group, key=lambda item: source_score(item[1], item[0]))
        ordered_rows = [best] + [row for origin, row in group if row is not best]
        source_master_rows.append(
            {
                "source_id": source_id,
                "source_category": "patent",
                "canonical_key": key,
                "preferred_source_database": best_origin,
                "merged_from_count": str(len(group)),
                "legacy_source_ids": ";".join(f"{origin}:{clean(row.get('patent_id'))}" for origin, row in group),
                "title": first_nonempty(ordered_rows, "title"),
                "authors": first_nonempty(ordered_rows, "inventors"),
                "year": first_nonempty(ordered_rows, "publication_date")[:4],
                "journal_or_assignee": first_nonempty(ordered_rows, "assignee"),
                "doi": "",
                "publication_number": first_nonempty(ordered_rows, "publication_number"),
                "url": first_nonempty(ordered_rows, "url"),
                "relevance_level": first_nonempty(ordered_rows, "relevance_level"),
                "include_status": first_nonempty(ordered_rows, "include_status"),
                "fulltext_status": first_nonempty(ordered_rows, "fulltext_status"),
                "duplicate_of": first_nonempty(ordered_rows, "duplicate_of"),
                "notes": first_nonempty(ordered_rows, "notes"),
            }
        )
        for origin, row in group:
            old_id = clean(row.get("patent_id"))
            source_lookup[(origin, old_id)] = {
                "source_id": source_id,
                "source_category": "patent",
                "canonical_key": key,
            }
            source_map_rows.append(
                {
                    "source_database": origin,
                    "source_category": "patent",
                    "legacy_source_id": old_id,
                    "source_id": source_id,
                    "canonical_key": key,
                    "title": clean(row.get("title")),
                    "doi": "",
                    "publication_number": clean(row.get("publication_number")),
                    "duplicate_of": clean(row.get("duplicate_of")),
                }
            )

    return source_master_rows, source_map_rows, source_lookup, patent_key_to_source


def rewrite_literature(source_map: Dict[Tuple[str, str], Dict[str, str]]) -> List[Dict[str, str]]:
    grouped: Dict[str, List[Tuple[str, Dict[str, str]]]] = defaultdict(list)
    for origin, root in (("mac", MAC_ROOT), ("desktop", DESK_ROOT)):
        for row in read_csv(root / "database" / "literature_master.csv"):
            mapping = source_map.get((origin, clean(row.get("paper_id"))))
            if mapping:
                grouped[mapping["source_id"]].append((origin, row))

    rows: List[Dict[str, str]] = []
    for source_id, group in sorted(grouped.items()):
        best_origin, best = max(group, key=lambda item: source_score(item[1], item[0]))
        merged = dict(best)
        for _, row in group:
            for key, value in row.items():
                if not clean(merged.get(key)) and clean(value):
                    merged[key] = value
        merged.update(
            {
                "source_id": source_id,
                "source_database": best_origin,
                "legacy_paper_ids": ";".join(f"{origin}:{clean(row.get('paper_id'))}" for origin, row in group),
                "merged_from_count": str(len(group)),
                "paper_id": source_id,
            }
        )
        rows.append(merged)
    return rows


def rewrite_patents(
    source_map: Dict[Tuple[str, str], Dict[str, str]]
) -> List[Dict[str, str]]:
    rows: List[Dict[str, str]] = []
    for origin, root in (("mac", MAC_ROOT), ("desktop", DESK_ROOT)):
        for row in read_csv(root / "database" / "patent_candidates.csv"):
            old_id = clean(row.get("patent_id"))
            mapping = source_map.get((origin, old_id), {})
            source_id = mapping.get("source_id", "")
            out = dict(row)
            out.update(
                {
                    "source_id": source_id,
                    "source_database": origin,
                    "legacy_patent_id": old_id,
                    "duplicate_of_legacy": clean(row.get("duplicate_of")),
                    "patent_id": source_id or old_id,
                }
            )
            rows.append(out)
    return rows


def build_id_maps() -> Tuple[Dict[Tuple[str, str], str], Dict[Tuple[str, str], str]]:
    alloy_ids: Dict[Tuple[str, str], str] = {}
    condition_ids: Dict[Tuple[str, str], str] = {}

    for origin, root in (("mac", MAC_ROOT), ("desktop", DESK_ROOT)):
        for row in read_csv(root / "database" / "mechanical_properties.csv"):
            legacy_alloy = clean(row.get("alloy_id"))
            legacy_condition = clean(row.get("condition_id"))
            if legacy_alloy and (origin, legacy_alloy) not in alloy_ids:
                alloy_ids[(origin, legacy_alloy)] = f"ALLOY_MERGED_{len(alloy_ids) + 1:06d}"
            if legacy_condition and (origin, legacy_condition) not in condition_ids:
                condition_ids[(origin, legacy_condition)] = f"COND_MERGED_{len(condition_ids) + 1:06d}"

    for origin, root in (("mac", MAC_ROOT), ("desktop", DESK_ROOT)):
        for row in read_csv(root / "database" / "compositions.csv"):
            legacy_alloy = clean(row.get("alloy_id"))
            if legacy_alloy and (origin, legacy_alloy) not in alloy_ids:
                alloy_ids[(origin, legacy_alloy)] = f"ALLOY_MERGED_{len(alloy_ids) + 1:06d}"
        for row in read_csv(root / "database" / "processing_routes.csv"):
            legacy_condition = clean(row.get("condition_id"))
            if legacy_condition and (origin, legacy_condition) not in condition_ids:
                condition_ids[(origin, legacy_condition)] = f"COND_MERGED_{len(condition_ids) + 1:06d}"

    return alloy_ids, condition_ids


def rewrite_mechanical(
    source_map: Dict[Tuple[str, str], Dict[str, str]],
    alloy_ids: Dict[Tuple[str, str], str],
    condition_ids: Dict[Tuple[str, str], str],
) -> Tuple[List[Dict[str, str]], Dict[Tuple[str, str], str], List[Dict[str, str]]]:
    rows: List[Dict[str, str]] = []
    record_map: Dict[Tuple[str, str], str] = {}
    orphan_sources: List[Dict[str, str]] = []

    counter = 0
    for origin, root in (("mac", MAC_ROOT), ("desktop", DESK_ROOT)):
        for row in read_csv(root / "database" / "mechanical_properties.csv"):
            counter += 1
            legacy_record_id = clean(row.get("record_id"))
            legacy_source_id = clean(row.get("paper_id"))
            mapping = source_map.get((origin, legacy_source_id))
            if not mapping:
                orphan_sources.append(
                    {
                        "source_database": origin,
                        "legacy_source_id": legacy_source_id,
                        "legacy_record_id": legacy_record_id,
                    }
                )
                source_id = f"ORPHAN_{origin}_{legacy_source_id}"
                source_category = "unknown"
            else:
                source_id = mapping["source_id"]
                source_category = mapping["source_category"]
            new_record_id = f"REC_MERGED_{counter:06d}"
            record_map[(origin, legacy_record_id)] = new_record_id
            out = dict(row)
            legacy_alloy = clean(row.get("alloy_id"))
            legacy_condition = clean(row.get("condition_id"))
            out.update(
                {
                    "record_id": new_record_id,
                    "source_id": source_id,
                    "source_category": source_category,
                    "source_database": origin,
                    "legacy_record_id": legacy_record_id,
                    "legacy_paper_id": legacy_source_id,
                    "legacy_alloy_id": legacy_alloy,
                    "legacy_condition_id": legacy_condition,
                    "paper_id": source_id,
                    "alloy_id": alloy_ids.get((origin, legacy_alloy), ""),
                    "condition_id": condition_ids.get((origin, legacy_condition), ""),
                }
            )
            if "needs_manual_review" not in out:
                review = clean(row.get("review_status")).lower()
                out["needs_manual_review"] = "true" if "manual" in review or clean(row.get("qa_flags")) else ""
            rows.append(out)
    return rows, record_map, orphan_sources


def rewrite_evidence(
    source_map: Dict[Tuple[str, str], Dict[str, str]],
    record_map: Dict[Tuple[str, str], str],
) -> List[Dict[str, str]]:
    rows: List[Dict[str, str]] = []
    counter = 0
    for origin, root in (("mac", MAC_ROOT), ("desktop", DESK_ROOT)):
        for row in read_csv(root / "database" / "extraction_evidence.csv"):
            counter += 1
            legacy_record_id = clean(row.get("record_id"))
            legacy_source_id = clean(row.get("paper_id"))
            mapping = source_map.get((origin, legacy_source_id), {})
            source_id = mapping.get("source_id", "")
            out = dict(row)
            out.update(
                {
                    "evidence_id": f"EVID_MERGED_{counter:07d}",
                    "record_id": record_map.get((origin, legacy_record_id), ""),
                    "source_id": source_id,
                    "source_category": mapping.get("source_category", ""),
                    "source_database": origin,
                    "legacy_evidence_id": clean(row.get("evidence_id")),
                    "legacy_record_id": legacy_record_id,
                    "legacy_paper_id": legacy_source_id,
                    "paper_id": source_id or legacy_source_id,
                }
            )
            rows.append(out)
    return rows


def rewrite_simple_table(
    filename: str,
    source_map: Dict[Tuple[str, str], Dict[str, str]],
    alloy_ids: Dict[Tuple[str, str], str],
    condition_ids: Dict[Tuple[str, str], str],
) -> List[Dict[str, str]]:
    rows: List[Dict[str, str]] = []
    for origin, root in (("mac", MAC_ROOT), ("desktop", DESK_ROOT)):
        for row in read_csv(root / "database" / filename):
            legacy_source_id = clean(row.get("paper_id") or row.get("patent_id"))
            mapping = source_map.get((origin, legacy_source_id), {})
            source_id = mapping.get("source_id", "")
            out = dict(row)
            out.update(
                {
                    "source_id": source_id,
                    "source_category": mapping.get("source_category", ""),
                    "source_database": origin,
                    "legacy_paper_id": clean(row.get("paper_id")),
                    "legacy_patent_id": clean(row.get("patent_id")),
                    "paper_id": source_id or clean(row.get("paper_id")),
                }
            )
            if clean(row.get("alloy_id")):
                out["legacy_alloy_id"] = clean(row.get("alloy_id"))
                out["alloy_id"] = alloy_ids.get((origin, clean(row.get("alloy_id"))), clean(row.get("alloy_id")))
            if clean(row.get("condition_id")):
                out["legacy_condition_id"] = clean(row.get("condition_id"))
                out["condition_id"] = condition_ids.get(
                    (origin, clean(row.get("condition_id"))), clean(row.get("condition_id"))
                )
            rows.append(out)
    return rows


def status_summary(
    source_master: List[Dict[str, str]],
    literature: List[Dict[str, str]],
    patents: List[Dict[str, str]],
    mechanical: List[Dict[str, str]],
    evidence: List[Dict[str, str]],
) -> Dict[str, object]:
    complete = []
    target = []
    el6 = []
    for row in mechanical:
        ys = num(row.get("yield_strength_mpa"))
        uts = num(row.get("ultimate_tensile_strength_mpa"))
        el = elongation(row)
        if ys is not None and uts is not None and el is not None:
            complete.append(row)
            if ys >= 900 and uts >= 1000 and el >= 6:
                target.append(row)
        if el is not None and el >= 6:
            el6.append(row)

    shared_source_groups = [row for row in source_master if int(row.get("merged_from_count") or "0") > 1]

    return {
        "source_rows": len(source_master),
        "literature_rows": len(literature),
        "patent_rows": len(patents),
        "mechanical_records": len(mechanical),
        "evidence_rows": len(evidence),
        "complete_ys_uts_el": len(complete),
        "target_window_candidates": len(target),
        "el_ge_6": len(el6),
        "shared_source_groups": len(shared_source_groups),
        "records_by_source_database": dict(Counter(row.get("source_database", "") for row in mechanical)),
        "records_by_source_category": dict(Counter(row.get("source_category", "") for row in mechanical)),
        "source_types": dict(Counter(row.get("data_source_type", "") or "<blank>" for row in mechanical)),
        "review_status": dict(Counter(row.get("review_status", "") or "<blank>" for row in mechanical)),
    }


def write_report(summary: Dict[str, object], orphan_sources: List[Dict[str, str]]) -> None:
    lines = [
        "# Merged Cu-Ti Database Preview Report",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        "## Counts",
        "",
        "| Metric | Count |",
        "|---|---:|",
        f"| Canonical sources | {summary['source_rows']} |",
        f"| Literature sources | {summary['literature_rows']} |",
        f"| Patent sources | {summary['patent_rows']} |",
        f"| Mechanical records | {summary['mechanical_records']} |",
        f"| Evidence rows | {summary['evidence_rows']} |",
        f"| Complete YS + UTS + EL records | {summary['complete_ys_uts_el']} |",
        f"| Target-window candidates | {summary['target_window_candidates']} |",
        f"| EL >= 6% records | {summary['el_ge_6']} |",
        f"| Deduplicated/shared literature source groups | {summary['shared_source_groups']} |",
        "",
        "## Records By Original Database",
        "",
        "| Source database | Mechanical records |",
        "|---|---:|",
    ]
    for key, value in sorted(summary["records_by_source_database"].items()):
        lines.append(f"| {key} | {value} |")

    lines.extend(["", "## Records By Source Category", "", "| Category | Mechanical records |", "|---|---:|"])
    for key, value in sorted(summary["records_by_source_category"].items()):
        lines.append(f"| {key} | {value} |")

    lines.extend(["", "## Review Status", "", "| Status | Count |", "|---|---:|"])
    for key, value in sorted(summary["review_status"].items()):
        lines.append(f"| {key} | {value} |")

    lines.extend(
        [
            "",
            "## Merge Notes",
            "",
            "- Original source databases were not modified.",
            "- `record_id`, `alloy_id`, `condition_id`, and `evidence_id` were regenerated globally.",
            "- Legacy IDs are preserved in `legacy_*` columns.",
            "- Literature sources were deduplicated by DOI first, then normalized title/year.",
            "- Patent sources were preserved with global source IDs; family-level duplicates remain visible through legacy `duplicate_of` fields.",
            "- This is a preview merge: mechanical records are not deduplicated across equivalent sources or patent families.",
        ]
    )
    if orphan_sources:
        lines.extend(["", "## Orphan Source References", "", "| Database | Legacy source | Legacy record |", "|---|---|---|"])
        for item in orphan_sources:
            lines.append(
                f"| {item.get('source_database','')} | {item.get('legacy_source_id','')} | {item.get('legacy_record_id','')} |"
            )

    OUT_REPORTS.mkdir(parents=True, exist_ok=True)
    (OUT_REPORTS / "merge_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    if OUT_ROOT.exists():
        shutil.rmtree(OUT_ROOT)
    OUT_DB.mkdir(parents=True)
    OUT_REPORTS.mkdir(parents=True)
    OUT_LOGS.mkdir(parents=True)

    source_master, source_map_rows, source_lookup, _ = load_sources()
    literature = rewrite_literature(source_lookup)
    patents = rewrite_patents(source_lookup)
    alloy_ids, condition_ids = build_id_maps()
    mechanical, record_map, orphan_sources = rewrite_mechanical(source_lookup, alloy_ids, condition_ids)
    evidence = rewrite_evidence(source_lookup, record_map)
    compositions = rewrite_simple_table("compositions.csv", source_lookup, alloy_ids, condition_ids)
    processing = rewrite_simple_table("processing_routes.csv", source_lookup, alloy_ids, condition_ids)
    pending_lit = rewrite_simple_table("pending_fulltext.csv", source_lookup, alloy_ids, condition_ids)
    pending_pat = rewrite_simple_table("pending_patent_fulltext.csv", source_lookup, alloy_ids, condition_ids)

    write_csv(OUT_DB / "source_master.csv", source_master, union_fields(source_master))
    write_csv(OUT_DB / "source_map.csv", source_map_rows, union_fields(source_map_rows))
    write_csv(
        OUT_DB / "literature_master.csv",
        literature,
        union_fields(
            literature,
            ("source_id", "source_database", "legacy_paper_ids", "merged_from_count", "paper_id"),
        ),
    )
    write_csv(
        OUT_DB / "patent_candidates.csv",
        patents,
        union_fields(patents, ("source_id", "source_database", "legacy_patent_id", "patent_id")),
    )
    write_csv(
        OUT_DB / "mechanical_properties.csv",
        mechanical,
        union_fields(
            mechanical,
            (
                "record_id",
                "source_id",
                "source_category",
                "source_database",
                "legacy_record_id",
                "legacy_paper_id",
                "legacy_alloy_id",
                "legacy_condition_id",
            ),
        ),
    )
    write_csv(
        OUT_DB / "extraction_evidence.csv",
        evidence,
        union_fields(
            evidence,
            (
                "evidence_id",
                "record_id",
                "source_id",
                "source_category",
                "source_database",
                "legacy_evidence_id",
                "legacy_record_id",
                "legacy_paper_id",
            ),
        ),
    )
    write_csv(
        OUT_DB / "compositions.csv",
        compositions,
        union_fields(
            compositions,
            ("source_id", "source_category", "source_database", "legacy_paper_id", "legacy_alloy_id", "alloy_id"),
        ),
    )
    write_csv(
        OUT_DB / "processing_routes.csv",
        processing,
        union_fields(
            processing,
            (
                "source_id",
                "source_category",
                "source_database",
                "legacy_paper_id",
                "legacy_alloy_id",
                "legacy_condition_id",
                "condition_id",
            ),
        ),
    )
    write_csv(OUT_DB / "pending_fulltext.csv", pending_lit, union_fields(pending_lit))
    write_csv(OUT_DB / "pending_patent_fulltext.csv", pending_pat, union_fields(pending_pat))

    manual_review = [
        row
        for row in mechanical
        if "manual" in clean(row.get("review_status")).lower()
        or clean(row.get("qa_flags"))
        or clean(row.get("needs_manual_review")).lower() == "true"
        or clean(row.get("extraction_confidence")).lower() == "medium"
    ]
    write_csv(OUT_DB / "records_requiring_manual_review.csv", manual_review, union_fields(manual_review))

    summary = status_summary(source_master, literature, patents, mechanical, evidence)
    write_report(summary, orphan_sources)
    (OUT_LOGS / "merge_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT_ROOT / "progress.json").write_text(
        json.dumps(
            {
                "last_run_date": datetime.now(timezone.utc).isoformat(),
                "current_topic": "Merged preview database created from cu-ti-mac and CU-Ti-taishiji/CuTi_database.",
                "next_topic": "Review source_map.csv for DOI/title/patent family duplicates, then decide whether to deduplicate mechanical records across patent families.",
                "summary": summary,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if orphan_sources:
        print(f"WARNING: {len(orphan_sources)} mechanical rows referenced sources not found in source map.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
