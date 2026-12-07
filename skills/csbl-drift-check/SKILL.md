---
name: csbl-drift-check
version: "1.0"
updated_at: "2026-12-06"
disable-model-invocation: true
description: Compare manuscripts, proposals, HWPX, or PPTX against live facts.md and CSV data to generate a dated numeric/policy drift report.
---

# CSBL Data-to-Document Drift Checker (`csbl-drift-check`)

Inspired by Google EGM's `egm-drift-report`—prevents silent numerical, sample-size, or regulatory-status mismatches when lab data (`data/*.csv`, `facts.md`) updates after slides, HWPX reports, or manuscripts were drafted.

## Workflow
1. **Collect Ground Truth**: Read `facts.md`, `GLOSSARY.md`, and any referenced `data/*.csv` or `milestones.json` (recompute summary statistics in Python if raw CSVs are present—never eyeball).
2. **Extract Deliverable Claims**:
   - Markdown / LaTeX / HTML: extract all numbers, units, `n`, *P*-values, `R²`, AUROC, policy/legislation statements, and terminology.
   - PPTX / HWPX / DOCX: extract text from slides, tables, captions, and footnotes using Python (`python-pptx` / `zipfile` + `lxml`).
3. **Cross-Compare & Classify Drift**:
   - `CRITICAL (Fabricated / Mismatched Reference)`: run `csbl ref-check <deliverable_dir> --check-urls` whenever references, DOIs, PMIDs, arXiv IDs, or BibTeX entries exist; flag any `NOT_FOUND`, `METADATA_MISMATCH`, `RETRACTED`, `DANGLING_CITATION`, or unverified `INCOMPLETE` (exit code 2) reference.
   - `CRITICAL (Numeric / Sample-Size Drift)`: value in deliverable disagrees with `facts.md` or recomputed CSV.
   - `CRITICAL (Regulatory / Scope Drift)`: pending legislation stated as enacted, or caveat/limitation dropped.
   - `MAJOR (Cross-File Mismatch)`: HWPX vs PPTX vs Figure caption report different values for the same metric.
   - `MINOR (Terminology Drift)`: deviates from `GLOSSARY.md` canonical terms.
4. **Write Artifact**: Save `YYYY-MM-DD_DRIFT_REPORT.md` containing a concise Drift Matrix (`Severity | File & Location | Deliverable Value | Ground-Truth Source | Recommended Resolution`), and let the human decide whether to update the document or the source data.
