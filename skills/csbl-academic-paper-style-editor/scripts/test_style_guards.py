#!/usr/bin/env python3
"""
Behavioral proof tests for `csbl-academic-paper-style-editor` style guards
(following `pstack /correct`: prove every check FAILS on a real past mistake
and PASSES on clean publication-grade academic English & allowlisted eponyms).

Run locally or via `scripts/verify_manifests.py --strict`:
  python3 skills/csbl-academic-paper-style-editor/scripts/test_style_guards.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent.parent.parent
sys.path.insert(0, str(SCRIPT_DIR))
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import style_rules  # noqa: E402
import mechanical_guard  # noqa: E402

AUDIT_SCRIPT = SCRIPT_DIR / "audit_manuscript_style.py"


def _make_minimal_docx(path: Path, paragraphs: list[str]) -> None:
    """Create a valid minimal OOXML .docx containing the given plain paragraphs."""
    body_xml = "".join(
        f'<w:p><w:r><w:t xml:space="preserve">{p.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")}</w:t></w:r></w:p>'
        for p in paragraphs
    )
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body_xml}</w:body></w:document>"
    )
    settings_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"/>'
    )
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", doc_xml)
        z.writestr("word/settings.xml", settings_xml)


class TestStyleGuardsRealMistakes(unittest.TestCase):
    # Class 1: Inanimate possessives ('s / ’s)
    def test_inanimate_possessives_fail_on_real_mistakes(self):
        bad_samples = [
            "A compound's pharmacokinetic (PK) profile determines in vivo translation.",
            "Removing the noisy modality raised Mol-Desc's mean weight to 0.246.",
            "One explanation for BioAssay’s negative effect is label sparsity.",
            "Metrics were computed in each endpoint's transformed evaluation space.",
            "R² was referenced to each evaluated subset's own mean.",
        ]
        for s in bad_samples:
            hits = style_rules.find_inanimate_possessives(s)
            self.assertTrue(hits, f"Expected inanimate possessive failure for: {s}")
            self.assertIn("of", hits[0]["advice"])

    def test_eponym_and_animate_possessives_pass(self):
        good_samples = [
            "Significance was assessed using a two-sided Student's t-test.",
            "Cells were cultured in Dulbecco's modified Eagle medium per the manufacturer's instructions.",
            "Model parsimony was compared via Akaike's criterion and Gini's coefficient.",
            "The pharmacokinetic (PK) profile of a compound determines in vivo translation.",
            "Metrics were computed in the transformed space of each endpoint.",
        ]
        for s in good_samples:
            hits = style_rules.find_inanimate_possessives(s)
            self.assertEqual(hits, [], f"False positive possessive on: {s} -> {hits}")

    # Class 2: Telegraphic / clipped compression slips & informal verbs
    def test_telegraphic_and_informal_slips_fail(self):
        self.assertTrue(style_rules.find_telegraphic_slips("Masking ~15% of target entries per step."))
        self.assertTrue(style_rules.find_telegraphic_slips("Trained across >3,000 compounds."))
        self.assertTrue(style_rules.find_telegraphic_slips("Replacing the encoder reduced accuracy (0.3671 rat; 0.3850 mouse)."))
        self.assertTrue(style_rules.find_telegraphic_slips("Compressed embeddings via a multilayer perceptron (MLP [MLP])."))
        self.assertTrue(style_rules.find_telegraphic_slips("Compared with from-scratch Chemprop D-MPNN, fusion improved R²."))
        self.assertTrue(style_rules.find_telegraphic_slips("Optimization was executed once, so we emphasized broad trends."))
        for bad_verb in ("trailed", "trailing", "pinpoint", "roughly", "outpaced", "bolstered", "showcased"):
            self.assertTrue(
                style_rules.BANNED_AI_RE.search(f"The model {bad_verb} the baseline."),
                f"Expected banned informal verb match for '{bad_verb}'",
            )

    def test_clean_formal_prose_passes_telegraphic_check(self):
        good = (
            "Approximately 15% of entries entered the loss per step (p > 0.05; R² > 0.30). "
            "Models were trained across more than 3,000 compounds (0.3671 in rats and 0.3850 in mice). "
            "Compared with a from-scratch D-MPNN and from-scratch baselines, fusion improved accuracy "
            "so that the larger subset could not dominate selection."
        )
        self.assertEqual(style_rules.find_telegraphic_slips(good), [])
        self.assertIsNone(style_rules.BANNED_AI_RE.search(good))

    # Class 3: Fixed BANNED_AI_RE trailing-boundary bug for 'Critically,' / 'Nevertheless,'
    def test_comma_terminated_ai_openers_match(self):
        self.assertIsNotNone(style_rules.BANNED_AI_RE.search("Critically, this fusion step improved accuracy."))
        self.assertIsNotNone(style_rules.BANNED_AI_RE.search("Nevertheless, external accuracy dropped sharply."))
        self.assertIsNotNone(style_rules.SEMICOLON_CLAUSE_RE.search("Accuracy rose internally; however, it fell externally."))

    # Class 5: Leaked inline markdown markup in DOCX
    def test_docx_stray_markup_fails_and_clean_passes(self):
        self.assertTrue(style_rules.find_docx_stray_markup("Activity observed in vivo* PK models."))
        self.assertTrue(style_rules.find_docx_stray_markup("Activity observed *in vivo* PK models."))
        self.assertTrue(style_rules.find_docx_stray_markup("Mean **bold** text or t_{1/2,po} leaked."))
        self.assertEqual(
            style_rules.find_docx_stray_markup("Activity observed in vivo PK models (p < 0.05*)."),
            [],
        )

    # Class 6: extract_data_numbers preserves counts inside parentheticals containing years
    def test_extract_numbers_retains_counts_with_years(self):
        nums = style_rules.extract_data_numbers(
            "Patent queries retrieved (3,299 records, priority dates 1975–2022) following Smith et al. (2020)."
        )
        self.assertIn("3,299", nums)
        self.assertNotIn("1975", nums)
        self.assertNotIn("2022", nums)
        self.assertNotIn("2020", nums)

    # Mechanical guard integration
    def test_mechanical_guard_flags_inanimate_possessive_and_telegraphic(self):
        _, rep = mechanical_guard.guard_text(
            "A compound's PK profile across >3,000 molecules roughly matched the baseline.",
            apply_fixes=False,
        )
        rules_hit = {r["rule"] for r in rep["residual_flags"]}
        self.assertIn("inanimate_possessive", rules_hit)
        self.assertIn("telegraphic_slip", rules_hit)
        self.assertIn("en_ai_verb", rules_hit)

    # End-to-end CLI strict gate & Class 4 (--require-converged zero post-loop manual edits)
    def test_cli_strict_catches_possessive_stray_markup_and_post_loop_edit(self):
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            clean_para = "The pharmacokinetic profile of a compound determines in vivo activity."
            bad_poss_para = "A compound's pharmacokinetic profile determines in vivo activity."
            bad_markup_para = "The pharmacokinetic profile determines in vivo* activity."

            conv_json = tdp / "converged.json"
            conv_json.write_text(json.dumps({
                "units": [{
                    "id": "u02_intro",
                    "passed": True,
                    "best_scores": {"composite": 96},
                    "best_total_issues": 0,
                    "final_paragraphs": [clean_para],
                }]
            }), encoding="utf-8")

            # 1. Clean converged DOCX passes --strict --require-converged
            good_docx = tdp / "good.docx"
            _make_minimal_docx(good_docx, ["Introduction", clean_para])
            r_good = subprocess.run(
                [sys.executable, str(AUDIT_SCRIPT), str(good_docx), "--require-converged", str(conv_json), "--strict"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(r_good.returncode, 0, f"Expected clean converged DOCX to pass:\n{r_good.stdout}\n{r_good.stderr}")

            # 2. Post-loop manual edit introducing inanimate 's fails BOTH possessive AND converged lock
            edited_docx = tdp / "post_loop_edited.docx"
            _make_minimal_docx(edited_docx, ["Introduction", bad_poss_para])
            r_edit = subprocess.run(
                [sys.executable, str(AUDIT_SCRIPT), str(edited_docx), "--require-converged", str(conv_json), "--strict"],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(r_edit.returncode, 0)
            self.assertIn("inanimate_possessive", r_edit.stdout)
            self.assertIn("Post-loop manual edit detected", r_edit.stdout)

            # 3. Stray markdown asterisk in DOCX fails --strict
            stray_docx = tdp / "stray.docx"
            _make_minimal_docx(stray_docx, ["Introduction", bad_markup_para])
            r_stray = subprocess.run(
                [sys.executable, str(AUDIT_SCRIPT), str(stray_docx), "--strict"],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(r_stray.returncode, 0)
            self.assertIn("docx_stray_markup", r_stray.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
