# Merged Cu-Ti Database Preview Report

Generated: 2026-07-03T04:22:21.275090+00:00

## Counts

| Metric | Count |
|---|---:|
| Canonical sources | 163 |
| Literature sources | 131 |
| Patent sources | 32 |
| Mechanical records | 436 |
| Evidence rows | 1820 |
| Complete YS + UTS + EL records | 158 |
| Target-window candidates | 52 |
| EL >= 6% records | 189 |
| Deduplicated/shared literature source groups | 6 |

## Records By Original Database

| Source database | Mechanical records |
|---|---:|
| desktop | 162 |
| mac | 274 |

## Records By Source Category

| Category | Mechanical records |
|---|---:|
| literature | 165 |
| patent | 271 |

## Review Status

| Status | Count |
|---|---:|
| manual_review_required | 325 |
| reviewed | 12 |
| reviewed_no_elongation_reported | 11 |
| reviewed_no_uts_elongation_reported | 62 |
| reviewed_no_yield_elongation_reported | 26 |

## Merge Notes

- Original source databases were not modified.
- `record_id`, `alloy_id`, `condition_id`, and `evidence_id` were regenerated globally.
- Legacy IDs are preserved in `legacy_*` columns.
- Literature sources were deduplicated by DOI first, then normalized title/year.
- Patent sources were preserved with global source IDs; family-level duplicates remain visible through legacy `duplicate_of` fields.
- This is a preview merge: mechanical records are not deduplicated across equivalent sources or patent families.
