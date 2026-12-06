# CSBL Repository Review Style Guide (`.gemini/styleguide.md`)

Review pull requests only for high-severity correctness, packaging, security, or specification defects in changed lines. Refer to `docs/NEGATIVE_RULE_LEDGER.md` for all intentional repository conventions that must not be flagged.

## Repository Invariants
- Every `skills/<dir>/SKILL.md` must have YAML frontmatter with `name` equal to `<dir>`, prefixed with `csbl-`, and a non-empty `description`.
- Version numbers across `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.codex-plugin/plugin.json`, `.agents/plugins/marketplace.json`, `plugin.json`, and `pyproject.toml` must match (`csbl verify --strict`).
- Zero hardcoded local user paths, zero PII, zero secrets/API keys, and zero copyrighted full-text PDFs.
