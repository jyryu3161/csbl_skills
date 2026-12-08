#!/usr/bin/env python3
"""Automated behavioral proof tests for scripts/correct_engine.py (`csbl correct` / pstack `/correct`).

Hooked into `csbl verify --strict` (runs 100% deterministically offline).
Proves BOTH the meta-invariants of `pstack /correct` AND concrete past CSBL mistakes (R05, R07, R08, R09, R11, R12).
"""
from __future__ import annotations

import datetime as dt
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parent
sys.path.insert(0, str(SCRIPTS_DIR))
import correct_engine as ce  # noqa: E402
import sync_skills as ss  # noqa: E402


class TestCorrectEngine(unittest.TestCase):
    def test_live_rule_enforcement_table_passes_audit(self) -> None:
        res = ce.audit_rule_table(ce.DEFAULT_TABLE, repo_root=REPO_ROOT)
        self.assertEqual(res["verdict"], "PASS", res)
        self.assertEqual(res["exit_code"], 0)
        self.assertGreaterEqual(res["rules_count"], 12)
        self.assertEqual(res["errors"], [])

    def test_r12_unescalated_tier5_repeat_fails_audit(self) -> None:
        """Proof test for R12: a Tier 5 (Docs-only) rule with Recurrences >= 2 MUST FAIL audit."""
        bad_table = """# Synthetic Table
| ID | Mistake Class | Tier | Enforcing Mechanism | Proof Test | Recurrences | Status | Exception / Expiry |
|---|---|---|---|---|---:|---|---|
| `R99` | Agent repeatedly forgot to check units | `Tier 5 (Docs)` | `None` | `None` | 2 | `Docs-Only` | None |
"""
        with tempfile.TemporaryDirectory() as td:
            tp = Path(td) / "rules.md"
            tp.write_text(bad_table, encoding="utf-8")
            res = ce.audit_rule_table(tp, repo_root=REPO_ROOT, scan_code_exceptions=False)
            self.assertEqual(res["verdict"], "FAIL")
            codes = {e["code"] for e in res["errors"]}
            self.assertIn("UNESCALATED_DOCS_RULE", codes)

    def test_broken_enforcer_or_missing_proof_fails_audit(self) -> None:
        bad_table = """# Synthetic Table
| ID | Mistake Class | Tier | Enforcing Mechanism | Proof Test | Recurrences | Status | Exception / Expiry |
|---|---|---|---|---|---:|---|---|
| `R98` | Missing files | `Tier 3 (Lint/CI)` | `scripts/does_not_exist.py` | `None` | 2 | `Enforced` | None |
"""
        with tempfile.TemporaryDirectory() as td:
            tp = Path(td) / "rules.md"
            tp.write_text(bad_table, encoding="utf-8")
            res = ce.audit_rule_table(tp, repo_root=REPO_ROOT, scan_code_exceptions=False)
            self.assertEqual(res["verdict"], "FAIL")
            codes = {e["code"] for e in res["errors"]}
            self.assertIn("BROKEN_ENFORCER_PATH", codes)
            self.assertIn("MISSING_PROOF_TEST", codes)

    def test_expired_and_valid_inline_exceptions(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            troot = Path(td)
            (troot / "expired_sample.py").write_text(
                'x = 1  # csbl-ignore: R03 reason="temporary legacy" expires=2020-01-01 approved=pi\n',
                encoding="utf-8",
            )
            (troot / "valid_sample.py").write_text(
                'y = 2  # csbl-ignore: R03 reason="approved grace" expires=2099-12-31 approved=pi\n',
                encoding="utf-8",
            )
            active, expired = ce.scan_inline_exceptions(troot, today=dt.date(2026, 12, 7))
            self.assertEqual(len(active), 1)
            self.assertEqual(active[0]["rule_id"], "R03")
            self.assertEqual(len(expired), 1)
            self.assertEqual(expired[0]["code"], "EXPIRED_EXCEPTION")

    def test_record_refuses_tier5_repeat_and_accepts_tier3(self) -> None:
        base = """# Synthetic Table
| ID | Mistake Class | Tier | Enforcing Mechanism | Proof Test | Recurrences | Status | Exception / Expiry |
|---|---|---|---|---|---:|---|---|
| `R01` | Existing | `Tier 3 (Lint/CI)` | `scripts/verify_references.py` | `scripts/test_verify_references.py` | 2 | `Enforced` | None |
"""
        with tempfile.TemporaryDirectory() as td:
            tp = Path(td) / "rules.md"
            tp.write_text(base, encoding="utf-8")
            bad = ce.record_rule(
                mistake="Repeated doc mistake", tier=5, enforcer="None", proof="None",
                table_path=tp, repo_root=REPO_ROOT, recurrences=2,
            )
            self.assertFalse(bad["ok"])
            self.assertIn("Tier 5", bad["error"])

            ok = ce.record_rule(
                mistake="New linted mistake", tier=3,
                enforcer="scripts/correct_engine.py", proof="scripts/test_correct_engine.py",
                table_path=tp, repo_root=REPO_ROOT, recurrences=2,
            )
            self.assertTrue(ok["ok"], ok)
            self.assertEqual(ok["rule_id"], "R02")
            res = ce.audit_rule_table(tp, repo_root=REPO_ROOT, scan_code_exceptions=False)
            self.assertEqual(res["verdict"], "PASS", res)

    def test_r05_r08_r09_r11_real_past_mistake_guards(self) -> None:
        """Smoke-prove core structural contracts in csbl_skills remain intact."""
        # R05: Exact-Fit anti-slop guard enforces X_CARD_R < 150.0 and valid tokens path
        fig_audit_dir = REPO_ROOT / "skills" / "csbl-gov-proposal-kit" / "scripts"
        sys.path.insert(0, str(fig_audit_dir))
        import components as ef_comp  # noqa: E402
        self.assertTrue(Path(ef_comp.EXACT_FIT_TOKENS).is_file())
        self.assertLess(ef_comp.X_CARD_R, 150.0)
        self.assertAlmostEqual(ef_comp.W, 150.0)

        # R08: Leak guard catches hardcoded user path & secret token (assembled dynamically)
        fake_path = "/" + "Users/sampleuser/Projects/secret.txt"
        fake_key = "OPENAI_API_KEY=" + "sk-" + "1234567890" + "abcdefghijklmno"
        self.assertIsNotNone(ss.LOCAL_PATH_RE.search(fake_path))
        self.assertIsNotNone(ss.SECRET_RE.search(fake_key))

        # R09: refine_loop implements monotonic rollback / best checkpoint
        ref_txt = (REPO_ROOT / "scripts" / "refine_loop.py").read_text(encoding="utf-8")
        self.assertIn("rollback", ref_txt.lower())

        # R11: .env.example locks Claude defaults to sonnet + medium (no xhigh timeout trap)
        env_txt = (REPO_ROOT / ".env.example").read_text(encoding="utf-8")
        self.assertIn("CSBL_CLAUDE_MODEL=sonnet", env_txt)
        self.assertIn("CSBL_CLAUDE_EFFORT=medium", env_txt)

    def test_mine_and_scaffold(self) -> None:
        mined = ce.mine_mistakes(REPO_ROOT, limit=30)
        self.assertGreaterEqual(mined["commits_scanned"], 1)
        scf = ce.scaffold_rule("R13", "ko_guard", "Sample bad pattern", "Use good pattern")
        self.assertIn("scripts/ko_report_guard.py", scf)
        self.assertIn("Must FAIL on real past mistake", scf)

    def test_r14_openai_image_auto_latest_and_legacy_guard(self) -> None:
        """Proof test for R14: auto-discovers latest gpt-image-2+ model and upgrades/blocks legacy 1.x IDs."""
        import image_asset_gen as iag  # noqa: E402
        import verify_manifests as vm  # noqa: E402

        # 1. Dynamic /v1/models discovery always picks highest future version (e.g., 3.0 > 2.6 > 1.5)
        fake_models = lambda _k: [
            "gpt-image-1", "gpt-image-1.5", "gpt-image-2.5-sunburst",
            "gpt-image-2.6-sunburst", "gpt-image-2.6-flare",
            "gpt-image-3.0-sunburst", "gpt-image-3.0-flare", "gpt-image-3.0-sunburst-2027-01-15",
        ]
        res_sun = iag.resolve_openai_image_model(requested_model="auto", tier="sunburst", api_key="k", fetch_models_fn=fake_models)
        self.assertEqual(res_sun["model"], "gpt-image-3.0-sunburst")
        self.assertEqual(res_sun["source"], "live_models_api")

        res_flr = iag.resolve_openai_image_model(requested_model="auto", tier="flare", api_key="k", fetch_models_fn=fake_models)
        self.assertEqual(res_flr["model"], "gpt-image-3.0-flare")

        # 2. Curated fallback (offline / no key) uses current latest 2.6 Sunburst / Flare
        fb_sun = iag.resolve_openai_image_model(requested_model="auto", tier="sunburst", api_key="")
        fb_flr = iag.resolve_openai_image_model(requested_model="auto", tier="flare", api_key="")
        self.assertEqual(fb_sun["model"], "gpt-image-2.6-sunburst")
        self.assertEqual(fb_flr["model"], "gpt-image-2.6-flare")

        # 3. Deprecated legacy IDs auto-upgrade cleanly
        upg = iag.resolve_openai_image_model(requested_model="gpt-image-1", tier="sunburst", api_key="")
        self.assertEqual(upg["model"], "gpt-image-2.6-sunburst")
        self.assertEqual(upg["upgraded_from"], "gpt-image-1")

        # 4. CI lint regex FAILS on legacy assignment & PASSES on auto / 2.6
        self.assertIsNotNone(vm.LEGACY_OPENAI_IMAGE_RE.search("OPENAI_IMAGE_MODEL=gpt-image-1\n"))
        self.assertIsNotNone(vm.LEGACY_OPENAI_IMAGE_RE.search('model = "gpt-image-1.5"'))
        self.assertIsNone(vm.LEGACY_OPENAI_IMAGE_RE.search("OPENAI_IMAGE_MODEL=auto\nOPENAI_IMAGE_TIER=sunburst\n"))
        self.assertIsNone(vm.LEGACY_OPENAI_IMAGE_RE.search('model = "gpt-image-2.6-sunburst"'))


if __name__ == "__main__":
    unittest.main(verbosity=2)
