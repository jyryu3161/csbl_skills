# CSBL Structural Rule Enforcement Table (`pstack /correct` Ledger)

Single source of truth pairing every recurring agent mistake class in `csbl_skills` with its **highest practical structural enforcer** and **executable proof test** (inspired by Lauren Tan's [`pstack /correct`](https://github.com/cursor/plugins) methodology).

> **Core Invariant (Verified Automatically by `csbl correct audit` & `csbl verify --strict`)**:
> 1. Fix every recurring mistake class at the highest structural layer: **Tier 1 (Architecture / Single Source of Truth) → Tier 2 (Schema / Config Contract) → Tier 3 (Lint / Guard / CI Check whose error names the exact fix) → Tier 4 (Behavioral Proof Test) → Tier 5 (Docs / SKILL.md, last resort)**.
> 2. **No Repeated Docs-Only Rules**: Any `Tier 5` rule with `Recurrences >= 2` FAILS `csbl verify --strict` and MUST be escalated to Tier 1–4 with a proof test that fails on a real reproduction of the past mistake.
> 3. **Time-Bounded Exceptions**: Any inline override MUST declare `# csbl-ignore: Rxx reason="..." expires=YYYY-MM-DD approved=<owner>`. Expired exceptions FAIL `csbl verify --strict`.
> 4. **Drop Obsolete Rules**: When a mistake becomes structurally impossible (deleted legacy path / unrepresentable state), mark `Retired` and remove doc bloat.

## Active Rule Enforcement Table

| ID | Mistake Class | Tier | Enforcing Mechanism | Proof Test | Recurrences | Status | Exception / Expiry |
|---|---|---|---|---|---:|---|---|
| `R01` | Fabricated, DOI-hijacked, or retracted references & citations | `Tier 3 (Lint/CI)` | `scripts/verify_references.py` | `scripts/test_verify_references.py` | 3 | `Enforced` | None |
| `R02` | Ignored reference template layout or leftover placeholders (`작성요령`, `○○○`, `[입력]`) | `Tier 3 (Lint/Render)` | `scripts/template_fidelity.py` | `scripts/test_korean_report_guards.py` | 2 | `Enforced` | None |
| `R03` | Korean AI-slop (`됐다/했다`, compressed prefixes, ending echoes, double passive, inline `pp.`, micro-minute slicing, unnatural AI/consulting jargon, em-dash, dangling `§N`) | `Tier 3 (Lint/Auto-Fix)` | `scripts/ko_report_guard.py` | `scripts/test_korean_report_guards.py` | 5 | `Enforced` | None |
| `R04` | English manuscript AI-diction, inanimate `'s`, telegraphic compression, `versus`, `Fig X shows` | `Tier 3 (Lint/Strict)` | `skills/csbl-academic-paper-style-editor/scripts/audit_manuscript_style.py` | `skills/csbl-academic-paper-style-editor/scripts/test_style_guards.py` | 4 | `Enforced` | None |
| `R05` | Diagram outer white margins (>2 px), right-border stroke clipping, or visual AI-slop (`feDropShadow`, emojis, `M1~M5`, `snake_case`) | `Tier 1+3 (Builder+Lint)` | `skills/csbl-gov-proposal-kit/scripts/fig_audit.py` | `scripts/test_correct_engine.py` | 3 | `Enforced` | None |
| `R06` | Hancom HWPX ghost gap (30–60 mm below inline figures) or broken OWPML `<hp:pic>` 6-tag sync | `Tier 1 (Architecture)` | `skills/csbl-research-report/scripts/hwpx_navy_kit.py` | `skills/csbl-research-report/scripts/validate_hwpx.py` | 2 | `Enforced` | None |
| `R07` | Multi-manifest version drift, invalid `SKILL.md` YAML frontmatter, or verbose always-loaded descriptions (>360 chars) | `Tier 2+3 (Schema+CI)` | `scripts/verify_manifests.py` | `scripts/test_correct_engine.py` | 3 | `Enforced` | None |
| `R08` | Private PII, API keys, or hardcoded local user paths leaking into public `csbl_skills` | `Tier 3 (Lint/Gate)` | `scripts/sync_skills.py` | `scripts/test_correct_engine.py` | 2 | `Enforced` | None |
| `R09` | Multi-round refinement over-correction regression (Round N worse than best prior round) | `Tier 1 (Architecture)` | `scripts/refine_loop.py` | `scripts/test_correct_engine.py` | 2 | `Enforced` | None |
| `R10` | Unicode micro-sign (`µ` U+00B5 vs Greek `μ` U+03BC) and stray em-dash leaks across deliverables | `Tier 3 (Auto-Fix)` | `scripts/mechanical_guard.py` | `scripts/test_korean_report_guards.py` | 2 | `Enforced` | None |
| `R11` | Claude CLI `xhigh` effort timeouts and Opus `[bio]` false-positive safety blocks | `Tier 2 (Config Contract)` | `.env.example` | `scripts/test_correct_engine.py` | 2 | `Enforced` | None |
| `R12` | Recurring `Tier 5` docs-only rule repeated >= 2 times without structural enforcement (`pstack /correct` invariant) | `Tier 3 (Meta-Lint/CI)` | `scripts/correct_engine.py` | `scripts/test_correct_engine.py` | 2 | `Enforced` | None |
| `R13` | Drafting course proposals/reports/syllabi without pre-flight intake survey locking opening semester, target grade/semester, and grading criteria/percentages summing to 100% | `Tier 2+3 (Schema+Lint)` | `scripts/course_spec_guard.py` | `scripts/test_korean_report_guards.py` | 2 | `Enforced` | None |
| `R14` | Hardcoded or deprecated OpenAI image model ID (gpt-image-1/1.5/dall-e) instead of latest GPT Image 2.6+ auto-discovery | `Tier 3 (Lint/CI)` | `scripts/image_asset_gen.py` | `scripts/test_correct_engine.py` | 2 | `Enforced` | None |
| `R15` | English manuscript Track Changes using ad-hoc author labels instead of canonical 'Academic Paper Style Editor' or bypassing csbl-academic-paper-style-editor | `Tier 3 (Lint/CI)` | `skills/csbl-academic-paper-style-editor/scripts/audit_manuscript_style.py` | `skills/csbl-academic-paper-style-editor/scripts/test_style_guards.py` | 2 | `Enforced` | None |
| `R16` | Review-track manuscript editing starved by sparse IMRaD-only Review/discussion.json and superficial copyedits leaving journalistic/essayistic clichés instead of full-body Sang Yup Lee academic voice | `Tier 1 (Architecture)` | `skills/csbl-academic-paper-style-editor/scripts/exemplar_loader.py` | `skills/csbl-academic-paper-style-editor/scripts/test_style_guards.py` | 2 | `Enforced` | None |
| `R17` | Over-editing already-clean English manuscripts instead of baseline --triage light-touch copyediting with --min-retention 0.85 | `Tier 1 (Architecture)` | `skills/csbl-academic-paper-style-editor/scripts/audit_manuscript_style.py` | `skills/csbl-academic-paper-style-editor/scripts/test_style_guards.py` | 2 | `Enforced` | None |
| `R18` | Domain-alien NLP jargon (auxiliary corpora) and pedantic Introduction meta-definitions (Throughout this study, X denotes ...) in biomedical/ML manuscripts | `Tier 3 (Lint/CI)` | `skills/csbl-academic-paper-style-editor/scripts/style_rules.py` | `skills/csbl-academic-paper-style-editor/scripts/test_style_guards.py` | 2 | `Enforced` | None |
