---
name: cuti-literature-database
description: Use when collecting, merging, continuing, auditing, deduplicating, extracting, validating, or reporting Cu-Ti and Cu-Ti-X literature or patent data into a traceable composition-processing-property-source database, including updating literature_master.csv, patent_candidates.csv, mechanical_properties.csv, extraction_evidence.csv, Excel exports, batch reports, phase summaries, target-window candidate lists, and manual-review queues.
---

# Cu-Ti Literature And Patent Database

## Core Rule

Build a traceable Cu-Ti database whose primary record meaning is:

**composition -> ordered processing route -> final state/test condition -> mechanical properties -> source evidence**

Never infer numeric values from titles, broad abstracts, patent claims, invention summaries, preferred ranges, or performance thresholds. Extract only from full text, patent examples, tables, figures with approved digitization, or explicit source sentences.

## Start Every Run

1. Read `progress.json`.
2. Read existing database CSVs before searching or extracting.
3. Read the latest `reports/batch_*.md`, phase/status report, and latest log.
4. Build duplicate guards from DOI, normalized title, patent publication number, patent family, local PDF/fulltext paths, `paper_id`, `patent_id`, and `record_id`.
5. Continue `progress.json.next_topic` unless the user specifies another target.

If combining databases from multiple machines, do not directly concatenate CSV files. First create a canonical source map because independent runs may reuse the same `paper_id` or `record_id` for different sources.

## Expected Layout

Use the current project root unless the user specifies another path.

```text
papers/
  pdf/
  fulltext/
  unavailable/
database/
  literature_master.csv
  patent_candidates.csv
  pending_fulltext.csv
  pending_patent_fulltext.csv
  mechanical_properties.csv
  compositions.csv
  processing_routes.csv
  extraction_evidence.csv
  CuTi_mechanical_database.xlsx
reports/
logs/
progress.json
```

Read `references/schema-and-policy.md` when modifying CSV structure, interpreting QA flags, handling patent records, merging databases, or deciding whether a value is allowed.

Use `scripts/summarize_cuti_database.py <project_root> --markdown reports/status_from_skill.md` for quick status counts when available.

## Priorities

Prioritize records in this order:

1. Complete YS + UTS + EL records.
2. Target-window candidates: YS >= 900 MPa, UTS >= 1000 MPa, EL >= 6%.
3. UTS + EL or YS + UTS records with strong process evidence.
4. Records with hardness, conductivity, bendability, test geometry, strain rate, standard, or orientation that improve an existing source.
5. Metadata-only candidates that are high value but need full text.

Electrical conductivity is optional enrichment. Save it when visible, but do not spend search budget on conductivity instead of mechanics unless the user asks.

## Source Collection

### Literature

Use legal public metadata/fulltext sources first:

- Crossref, OpenAlex, Semantic Scholar.
- Publisher pages, J-STAGE, PMC, MDPI, institutional repositories, OA versions.
- Local PDFs under `papers/pdf/`.

Useful queries:

- `Cu-Ti alloy cold rolling aging tensile strength elongation`
- `Cu-3Ti tensile properties aging`
- `Cu-4Ti aging hardness tensile`
- `Cu-Ti-Fe alloy tensile aging`
- `Cu-Ti-Cr alloy mechanical properties`
- `Cu-Ti 0.2% proof stress elongation IACS`
- `copper titanium alloy thermomechanical treatment`

Save high-value unavailable literature in `pending_fulltext.csv` with DOI, URL, relevance, and exact reason extraction is blocked.

### Patents

Patents are first-class sources only when they contain public experimental examples or tables.

Search:

- Google Patents, Espacenet, WIPO/PCT, USPTO.
- J-PlatPat, CN/KR/TW public pages, and family equivalents.

Useful terms:

- `C1990`, `C19900`, `NKT322`
- `titanium copper`, `copper titanium`
- `Cu-Ti based copper alloy sheet`
- `high strength titanium copper strip foil`
- `0.2% proof stress elongation IACS`
- `JX Nippon`, `DOWA`, `NGK`, `Mitsubishi`, `Kobe`, `Furukawa`, `Boway`
- `钛铜`, `铜钛合金`, `钛铜带材`, `弹性铜合金`, `连接器`

Patent extraction rules:

- Extract from embodiments, examples, comparative examples, tables, or explicit measured values.
- Do not extract from claims, preferred ranges, invention summaries, or thresholds.
- Confirm example IDs align when composition and properties appear in separate tables.
- Record same-family duplicates using `duplicate_of`; prefer the clearest public page/PDF.
- Save high-value unprocessed patents in `pending_patent_fulltext.csv`.

## Extraction Grain

Create one mechanical row per:

**one composition + one ordered processing route + one final condition + one test orientation/condition + one property set**

Split rows when alloy, aging condition, rolling reduction, anneal/solution condition, thickness, material form, test orientation, example number, or comparative example changes.

## Unit And Semantics

Normalize:

- composition: wt.% only when source reports wt.% or a deliberate conversion is approved and marked.
- temperature: C
- time: min
- thickness: mm
- strength: MPa
- elongation: %
- conductivity: %IACS or MS/m

Rules:

- Leave missing values blank; never fill with `0`.
- Do not convert at.% to wt.% unless the source explicitly gives enough information and the conversion is marked.
- Do not back-calculate absolute values from percentage increases or decreases.
- Do not store inequality/trend values such as `>10%` or `>=16 %IACS` as exact values.
- Distinguish YS, Rp0.2, Rp0.1, 0.2% proof stress, total elongation, uniform elongation, elongation at break, A50, and A5.
- Do not set `test_temperature_c=25` from "room temperature" unless exact Celsius is reported.
- Keep hardness scale as reported; do not mix HV/HRB/HB.

## Evidence

Every populated key property or method field should have evidence:

- source ID (`paper_id`, `patent_id`, or canonical `source_id`)
- `record_id`
- field name and value
- unit
- page, table, figure, or source sentence
- source type
- digitized flag and method if applicable
- confidence and verification status

Use source types such as `fulltext_pdf_table`, `fulltext_pdf`, `open_fulltext_html`, `patent_table`, `patent_text`, `abstract_preview`, `publisher_preview_snippet`, `figure_digitized`, and `secondary_source`.

## QA Before Reporting

Run available project scripts:

```bash
python scripts/validate_records.py
python scripts/export_excel.py
```

or the local equivalents used by the project.

Check at least:

- YS <= UTS.
- elongation not accidentally entered as a decimal fraction.
- cold reduction in 0-100%.
- composition and Cu balance are reasonable.
- processing route order is coherent.
- evidence exists for populated key fields.
- test direction, yield definition, elongation definition, specimen geometry, and test standard gaps are flagged.
- patent family duplicates and reused experimental tables are marked.

Use conservative QA flags and `manual_review_required` when context is incomplete.

## Reporting At End Of Run

Update:

- `progress.json`
- `reports/batch_YYYYMMDD_NNN.md`
- `logs/batch_YYYYMMDD_NNN.json` or `logs/run_YYYYMMDD_NNN.log`
- `database/CuTi_mechanical_database.xlsx`

Report:

- sources searched
- literature/patents discovered and added
- records and evidence rows added
- complete YS + UTS + EL count
- target-window candidate count
- hardness/electrical rows if relevant
- duplicates and patent-family duplicates
- manual-review issues
- next recommended topic

If blocked by access, parsing, ambiguous tables, or missing per-example process data, save partial results and explain the blocker. Do not claim the database is complete.
