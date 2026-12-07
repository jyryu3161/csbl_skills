---
description: "pstack /correct workflow: turn recurring agent mistakes into structural enforcers (Architecture -> Schema -> Lint -> Proof Test) and register in RULE_ENFORCEMENT_TABLE.md"
---

Eliminate the recurring mistake class described in `$ARGUMENTS` using `csbl-correct` (`pstack /correct`):

1. Run `csbl correct mine` (and inspect the user's latest correction) to classify the recurring mistake class and generalize away any private project names, PII, or local paths.
2. Fix it at the **highest practical structural tier**:
   - **Tier 1 (Architecture / SSOT)** -> **Tier 2 (Schema / Contract)** -> **Tier 3 (Lint / Guard whose error names the exact fix)** -> **Tier 4 (Proof Test)** -> **Tier 5 (Docs, last resort; forbidden if `Recurrences >= 2`)**.
3. Prove the new check **FAILS** on an isolated reproduction of the real past mistake and **PASSES** on valid output (wire the regression test into `csbl verify --strict`).
4. Register the rule in `docs/RULE_ENFORCEMENT_TABLE.md` via `csbl correct record ... --verify-proof` and confirm `csbl correct audit` + `csbl verify --strict` pass with 0 errors / 0 warnings.
5. When requested, sync safely to GitHub via `csbl sync --push`.
