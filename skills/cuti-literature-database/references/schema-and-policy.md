# Cu-Ti Database Schema And Policy

Use this reference when creating, merging, or auditing Cu-Ti literature/patent database files.

## Required Files

Expected project files:

- `progress.json`
- `database/literature_master.csv`
- `database/mechanical_properties.csv`
- `database/extraction_evidence.csv`
- `database/CuTi_mechanical_database.xlsx` after export
- `reports/`
- `logs/`
- `papers/pdf/` and/or `papers/fulltext/`

Patent-focused projects should also include:

- `database/patent_candidates.csv`
- `database/pending_patent_fulltext.csv`

## Literature Master

Important fields:

- Identity: `paper_id`, `title`, `authors`, `year`, `journal`, `doi`, `url`
- Scope: `alloy_family`, `material_form`, `keywords`, `relevance_level`, `include_status`
- Source state: `fulltext_status`, `pdf_local_path`, `open_access_status`
- Deduplication: DOI, normalized title, `duplicate_of`
- Traceability: `search_query`, `search_source`, `discovery_date`, `notes`

Use metadata-only rows for high-value candidates when full text is unavailable. Do not add numeric mechanical records from metadata unless exact values are visible and DOI/title matched.

## Patent Candidates

Important fields:

- Identity: `patent_id`, `title`, `publication_number`, `application_number`, `family_id`
- People/orgs: `inventors`, `assignee`
- Dates: `priority_date`, `publication_date`
- Scope: `jurisdiction`, `alloy_family`, `material_form`, `likely_data_types`
- State: `relevance_level`, `include_status`, `fulltext_status`, `duplicate_of`, `notes`

Patent extraction is allowed only from embodiments, examples, comparative examples, tables, or explicit measured values. Claim ranges and preferred ranges are metadata only.

## Mechanical Properties

Core fields:

- Identity: `record_id`, `paper_id`, optional `patent_id`/`source_id`, `alloy_id`, `condition_id`
- Composition: element wt.% fields, `composition_basis`, `composition_sum_wt`, `balance_element`, `composition_notes`
- Processing: casting, homogenization, rolling, solution, preaging, aging, anneal, final state, `processing_route_text`
- Test method: `test_orientation`, `test_temperature_c`, `strain_rate_s_1`, `crosshead_speed_mm_min`, `gauge_length_mm`, `gauge_width_mm`, `specimen_thickness_mm`, `test_standard`, `number_of_replicates`
- Mechanics: `yield_strength_mpa`, `yield_definition`, `ultimate_tensile_strength_mpa`, `uniform_elongation_pct`, `total_elongation_pct`, `elongation_reported_pct`, `elongation_definition`
- Support properties: hardness, conductivity, bendability
- Provenance: `data_source_type`, `source_page`, `source_table`, `source_figure`, `source_sentence`
- QA: `digitized`, `digitization_method`, `digitization_uncertainty`, `extraction_confidence`, `review_status`, `qa_flags`, `extractor_notes`, optional `needs_manual_review`

Prefer `elongation_reported_pct` for generic filtering. If blank, use `total_elongation_pct` only when the source clearly reports total elongation.

## Evidence Rows

Each structured property or method field should be supported by evidence connecting:

- `record_id`
- `paper_id`, `patent_id`, or canonical `source_id`
- field name or data group
- source type, page/table/figure/sentence
- exact value and unit
- confidence/review status

Evidence is more important than a complete-looking CSV. If evidence is weak, mark the record for review.

## Relevance Levels

- A: composition + processing + tensile properties
- B: composition + processing + hardness or partial properties
- C: composition/microstructure/processing relevant, but performance incomplete or lower priority
- D: weak relevance, non-Cu-Ti matrix system, or excluded comparator

## Review Status

Suggested statuses:

- `reviewed`
- `manual_review_required`
- `reviewed_no_elongation_reported`
- `reviewed_no_uts_elongation_reported`
- `reviewed_no_yield_elongation_reported`

Manual review is expected for preview/abstract-derived records, patent records missing test orientation, records missing per-example process data, and records with incomplete method context.

## QA Flags

Common flags:

- `MISSING_COMPOSITION`
- `MISSING_PROCESS_ROUTE`
- `MISSING_TEST_DIRECTION`
- `MISSING_SPECIMEN_GEOMETRY`
- `MISSING_YIELD_DEFINITION`
- `UNKNOWN_ELONGATION_DEFINITION`
- `UNKNOWN_HARDNESS_SCALE`
- `PREVIEW_ONLY`
- `SECONDARY_SOURCE`
- `FIGURE_DIGITIZED`
- `FIGURE_ONLY_NOT_DIGITIZED`
- `POSSIBLE_DUPLICATE`
- `SCOPE_COMPARATOR`
- `UNIT_CONVERSION`
- `LOW_CONFIDENCE`
- `MISSING_EVIDENCE`

## High-Value Review Priorities

Prioritize:

1. Records satisfying YS >= 900 MPa, UTS >= 1000 MPa, EL >= 6%.
2. Records with UTS >= 1000 MPa and EL >= 6% but missing YS.
3. Records with YS + UTS but missing EL.
4. High-strength records from open full text where methods can be completed.
5. Patent examples with complete YS + UTS + EL but missing test direction or per-example route.
6. Figure-only records only after deliberate digitization is approved.

## Merge Policy

Do not directly concatenate independent databases. Independent runs may reuse IDs.

When merging:

1. Build a canonical source map.
2. Match literature by DOI first, then normalized title + year + authors.
3. Match patents by publication number, application number, family ID, priority date, and table/example overlap.
4. Generate new global `source_id` values.
5. Generate new global `record_id` values.
6. Preserve legacy IDs in separate fields or notes.
7. Run validation and duplicate checks after merge.

Known caution pattern: if two databases share `paper_id` or `record_id`, treat it as a possible collision until DOI/title/source evidence proves it is the same source.

## Default Clean-Data Filters

For a conservative ML-ready subset, start with:

- `extraction_confidence == high`
- `review_status == reviewed`
- no critical `qa_flags`
- non-empty composition and `processing_route_text`
- target field present
- source-group split by source or patent family, not random row split

For complete tensile:

- `yield_strength_mpa` present
- `ultimate_tensile_strength_mpa` present
- at least one elongation field present
- yield and elongation definitions retained
