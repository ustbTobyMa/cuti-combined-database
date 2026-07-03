# Cu-Ti Combined Work Folder

This folder combines the two previous Cu-Ti workspaces into one auditable workspace.

Generated from:

- `cu-ti-mac`
- `CU-Ti-taishiji/CuTi_database`

## Main Merged Database

Use `database/` as the current merged working database.

Key merged tables:

- `database/source_master.csv`: canonical source table with global `source_id`.
- `database/source_map.csv`: mapping from old Mac/desktop IDs to global `source_id`.
- `database/literature_master.csv`: merged literature source table.
- `database/patent_candidates.csv`: merged patent source table.
- `database/mechanical_properties.csv`: merged mechanical-property records with new global `record_id`.
- `database/extraction_evidence.csv`: merged evidence rows with new global `evidence_id`.
- `database/records_requiring_manual_review.csv`: conservative review queue.

Current merged status:

- Canonical sources: 163
- Literature sources: 131
- Patent sources: 32
- Mechanical records: 436
- Evidence rows: 1820
- Complete YS + UTS + EL records: 158
- Target-window candidates: 52
- EL >= 6% records: 189

## Reports

- `reports/merge_report.md`: concise merge summary.
- `reports/status_from_skill.md`: database status and target-window candidates.
- `reports/merged_cuti_collection_workflow.md`: human-readable data collection workflow.

## Scripts And Skill

- `scripts/merge_cuti_databases.py`: regenerates this merged database from the two source workspaces.
- `scripts/summarize_cuti_database.py`: summarizes a Cu-Ti database folder.
- `skills/cuti-literature-database/`: merged Codex skill for continuing collection, audit, merge, and reporting work.

## Source Archives

Original workspaces are preserved under:

- `source_archives/mac/`
- `source_archives/desktop/`

These archives keep original reports, logs, scripts, PDFs/fulltext, tmp extraction files, and original databases. Use them for provenance checks. Do not edit archived originals unless intentionally repairing source history.

For public GitHub reuse, `source_archives/` is intentionally ignored by git because it contains third-party PDFs, HTML fulltext, rendered pages, and temporary extraction caches. The public repository should publish the structured database, scripts, reports, and skill only.

## Reuse Notes

The structured CSV files are intended for reuse and audit. The rows preserve source URLs, DOI/patent identifiers, source pages/tables/figures, evidence text, confidence, review status, and legacy IDs. Users who need to verify a value should consult `database/extraction_evidence.csv` and then retrieve the source from the public URL/DOI/patent page.

No license has been selected yet. Add an explicit `LICENSE` before treating the public repository as formally open licensed.

## Merge Policy

The merged database is a preview merge:

- Original workspaces were not modified.
- Global IDs were regenerated to avoid collisions.
- Legacy IDs are preserved in `legacy_*` columns.
- Literature was deduplicated by DOI first, then normalized title/year.
- Patent family and mechanical-record deduplication remains visible but not aggressively collapsed.

Recommended next step: review `source_map.csv` and high-value target-window records, then decide whether to collapse same-family patent records or keep them as separate experimental evidence.
