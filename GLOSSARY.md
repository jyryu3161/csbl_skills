# CSBL Canonical Glossary (`GLOSSARY.md`)

Pure domain and harness vocabulary shared across all `csbl-*` skills and team members. Keep implementation details out of this file; update inline whenever a canonical term crystallizes.

## Harness & Quality Engineering Terms
| Term | Canonical Meaning |
|---|---|
| **Frontier Grilling** | Design-tree scoping interview in rounds asking only decisions whose prerequisites are settled (`Q1, Q2...` with `➡️` recommended answers). Agent looks up facts; human makes decisions. |
| **Elephant** | The context-rich primary session that holds project history, domain goals, and drafts the deliverable. |
| **Goldfish** | A stateless, fresh-context reviewer with zero prior brainstorming chat, evaluating only the artifact and source `facts.md` to expose blind spots. |
| **Goldfish Triage** | Stateless synthesizer step classifying deduplicated multi-judge critiques into `PROPOSE FIX (Primary)`, `PROPOSE FIX (Notes Only)`, or `CONTEST / DECLINE` against the Negative-Rule Ledger. |
| **Negative-Rule Ledger** | Explicit registry (`docs/NEGATIVE_RULE_LEDGER.md`) of intentional conventions and anti-overcorrection boundaries reviewers must not flag or inject. |
| **Mechanical Pre-Guard** | Zero-LLM deterministic fixer/linter (`scripts/mechanical_guard.py`) resolving syntactic/stylometric defects (`µ→μ`, em-dash, safe AI phrases) before expensive LLM judging. |
| **Peer-2 Score** | Mean 60-pt blind judge score from the **two non-generator LLMs** plus the 40-pt deterministic Auto score (`max 100`), eliminating single-model self-bias. |
| **Self-Bias Δ** | `self_score - peer_mean`. Positive means lenient self-grading (e.g., Gemini `+5.0` to `+8.75`); negative means strict self-grading (e.g., Codex `-1.8` to `-3.25`). |
| **Event Log (`events.jsonl`)** | Append-only JSONL provenance ledger (`scripts/run_log.py`) enabling zero-cost `--resume` and What-If `csbl fork`. |
| **Golden Template** | Reusable distilled package (`golden_prompt.md`, `learned_rules.md`, `winning_checklist.md`, `provenance.json`, assets) extracted via `csbl distill` and promoted via `csbl evolve`. |
| **CSBL style 교정** | Canonical cross-LLM name for `csbl-style-editor` (formerly `csbl-academic-paper-style-editor` / "이상엽 교수님 스타일 논문 교정·번역"): 377-paper high-impact scientific English editing, zero-translationese KO→EN translation, 1-page cover letters, and Track Changes attributed to `w:author="CSBL Style Editor"`. |

## CSBL Scientific Domain Terms (Default Lab Conventions)
| Term | Canonical Meaning |
|---|---|
| **NAMs** | New Approach Methodologies — human-relevant non-animal experimental/computational methods (in vitro organoids, Cell Painting, omics, in silico AI/PBPK). Never frame as "100% immediate replacement" without regulatory caveats. |
| **QIVIVE** | Quantitative In Vitro to In Vivo Extrapolation — translating in vitro `EC50`/`IC50`/`CL_int` to human Oral Equivalent Dose (`OED`) via PBPK modeling. |
| **DILI** | Drug-Induced Liver Injury. |
| **GEM** | Genome-Scale Metabolic Model (e.g., Recon3D, Human-GEM, HepaRG-GEM). |
| **Conformal Prediction (CP)** | Distribution-free uncertainty calibration guaranteeing empirical coverage near nominal `1 - α` within an Applicability Domain (`AD`). |
| **OECD QAF / TG 497** | OECD QSAR Assessment Framework and Defined Approaches for Skin Sensitisation guideline — international regulatory benchmarks for NAMs validation. |
