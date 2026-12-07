---
name: csbl-goldfish-review
version: "1.0"
updated_at: "2026-12-06"
disable-model-invocation: true
description: Stateless fresh-context Goldfish review and PROPOSE FIX/CONTEST/DECLINE triage against docs/NEGATIVE_RULE_LEDGER.md.
---

# CSBL Stateless Goldfish Review & Triage (`csbl-goldfish-review`)

Inspired by Google's Elephant-Goldfish Model (EGM) and empirically verified in CSBL v2.3 (`+2.25` Peer-2 gain, `+13.50` swing vs raw multi-judge dump, `3.4x` faster apply).

## When to Use
Invoke `/csbl-goldfish-review <target_file> [facts.md]` **before** expensive final rendering/submission—or after Round 1 blind judging—to expose hidden assumptions without context pollution from the drafting conversation.

## Workflow
1. **Goldfish Isolation**: Spawn fresh, read-only reviewer context(s) receiving ONLY `<target_file>`, `<facts.md>`, and `docs/NEGATIVE_RULE_LEDGER.md` (zero drafting chat history).
   - Lenses:
     - **Zoom-Out**: macro framing, YAGNI/over-complexity, strategic alignment with audience/rubric
     - **Comprehension**: can a naive panelist or journal editor follow every claim without prior context?
     - **Scientific, Method & Reference Critic**: data leakage, numeric consistency vs `facts.md`, statistical tests, caveats/hedges, AND live reference existence check (`csbl ref-check <target_file>` — flag any `NOT_FOUND`, DOI hijack `METADATA_MISMATCH`, `RETRACTED`, or unverified `INCOMPLETE` citation)
     - **Style & Mechanical Check**: run `csbl guard <target_file>` first so mechanical defects never waste reviewer attention
2. **Synthesizer & Triage**: Deduplicate overlapping critiques and classify every unique finding strictly into:
   - `PROPOSE FIX (Primary Deliverable)` — high-signal, safe improvement to apply in-place
   - `PROPOSE FIX (Notes / Appendix Only)` — missing-metadata query or glossary update (never inject meta-audit commentary into manuscript prose!)
   - `CONTEST / DECLINE` — violates `docs/NEGATIVE_RULE_LEDGER.md`, false positive, or risky nit
3. **Artifact-First Delivery**: Write findings to `goldfish_review_report.md` (never dump giant reports in chat) and report the file path + severity counts (`Blocker / Major / Nit`) + top actions.
4. **Apply Safely**: Apply ONLY approved `PROPOSE FIX` items, run `csbl guard <file> --apply`, and verify with `csbl refine` (which enforces monotonic best-round rollback).
