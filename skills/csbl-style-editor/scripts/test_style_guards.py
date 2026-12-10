#!/usr/bin/env python3
"""
Behavioral proof tests for `csbl-style-editor` (CSBL style 교정) style guards
(following `pstack /correct`: prove every check FAILS on a real past mistake
and PASSES on clean publication-grade academic English & allowlisted eponyms).

Run locally or via `scripts/verify_manifests.py --strict`:
  python3 skills/csbl-style-editor/scripts/test_style_guards.py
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
import exemplar_loader  # noqa: E402
import mechanical_guard  # noqa: E402

AUDIT_SCRIPT = SCRIPT_DIR / "audit_manuscript_style.py"


def _make_minimal_docx(path: Path, paragraphs: list[str], tracked_author: str | None = None, extra_human_author: str | None = None) -> None:
    """Create a valid minimal OOXML .docx (plain clean or with Track Changes)."""
    def esc(s: str) -> str:
        return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    if tracked_author is None:
        body_xml = "".join(f'<w:p><w:r><w:t xml:space="preserve">{esc(p)}</w:t></w:r></w:p>' for p in paragraphs)
        settings_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"/>'
        )
    else:
        p_xmls = []
        for idx, p in enumerate(paragraphs):
            if idx == 0:
                p_xmls.append(f'<w:p><w:r><w:t xml:space="preserve">{esc(p)}</w:t></w:r></w:p>')
            else:
                extra_del = (
                    f'<w:del w:id="2" w:author="{esc(extra_human_author)}" w:date="2026-12-08T00:00:00Z">'
                    f'<w:r><w:delText>old </w:delText></w:r></w:del>'
                    if extra_human_author else ""
                )
                p_xmls.append(
                    f'<w:p>{extra_del}'
                    f'<w:ins w:id="1" w:author="{esc(tracked_author)}" w:date="2026-12-08T00:00:00Z">'
                    f'<w:r><w:t xml:space="preserve">{esc(p)}</w:t></w:r></w:ins></w:p>'
                )
        body_xml = "".join(p_xmls)
        settings_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            "<w:trackRevisions/></w:settings>"
        )
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body_xml}</w:body></w:document>"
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

    # R15 Proof Test: Canonical Track Changes author identity ("CSBL Style Editor")
    def test_r15_canonical_tracked_author_enforcement(self):
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            clean_para = "Genome-scale metabolic models have been widely employed to elucidate cellular metabolism."
            clean_docx = tdp / "clean.docx"
            _make_minimal_docx(clean_docx, ["Introduction", clean_para])

            # Real past mistakes (including legacy "Academic Paper Style Editor"): ad-hoc author labels MUST FAIL --strict
            for bad_author in ("Academic Paper Style Editor", "CSBL Editorial Review", "English Proofreading", "Claude", "Style Editor"):
                bad_tracked = tdp / f"bad_{bad_author.replace(' ', '_')}.docx"
                _make_minimal_docx(bad_tracked, ["Introduction", clean_para], tracked_author=bad_author)
                res = subprocess.run(
                    [sys.executable, str(AUDIT_SCRIPT), str(clean_docx), "--tracked", str(bad_tracked), "--strict"],
                    capture_output=True, text=True, check=False,
                )
                self.assertNotEqual(res.returncode, 0, f"Expected FAIL for ad-hoc author '{bad_author}'")
                self.assertIn("CSBL Style Editor", res.stdout)

            # Canonical author (including alongside a human co-author) MUST PASS --strict
            good_tracked = tdp / "good_tracked.docx"
            _make_minimal_docx(
                good_tracked,
                ["Introduction", clean_para],
                tracked_author=style_rules.CANONICAL_TRACKED_AUTHOR,
                extra_human_author="Author Name",
            )
            res_ok = subprocess.run(
                [sys.executable, str(AUDIT_SCRIPT), str(clean_docx), "--tracked", str(good_tracked), "--strict"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(res_ok.returncode, 0, f"Expected PASS for canonical author:\n{res_ok.stdout}\n{res_ok.stderr}")

    # R16 Proof Test: Review full-body JATS XML exemplar mining + non-corpus essayistic cliché guard
    def test_r16_review_fullbody_exemplars_and_essayistic_cliche_guard(self):
        # 1. Past mistake: sparse Review/discussion.json (2 snippets) alongside full-body Review XML
        with tempfile.TemporaryDirectory() as td:
            corpus = Path(td)
            rev_dir = corpus / "exemplar_bank" / "Review"
            xml_dir = corpus / "xml_pmc"
            rev_dir.mkdir(parents=True)
            xml_dir.mkdir(parents=True)
            (rev_dir / "discussion.json").write_text(json.dumps([
                {"journal": "NAR", "year": "2016", "text": "Sparse placeholder exemplar one."},
            ]), encoding="utf-8")
            (corpus / "manifest_master.csv").write_text(
                "doc_id,year,genre_track,type,journal_tier,journal,professors\n"
                "rev001,2019,Review,Review,Tier1,Genome Biology,SangYupLee; HyunUkKim\n",
                encoding="utf-8",
            )
            para_template = (
                "Genome-scale metabolic models have been widely employed to elucidate cellular metabolic "
                "reprogramming across human tissues and disease states under steady-state constraints. "
                "To address the challenge of context specificity, multiple transcriptomic and proteomic "
                "integration algorithms have been developed to constrain reaction bounds and identify "
                "condition-specific therapeutic targets in diverse clinical applications across cohorts. "
            )
            body_secs = "".join(
                f"<sec><title>Applications of GEMs Part {i}</title><p>{para_template} Section detail {i} demonstrates systematic multi-omics integration and rigorous validation across independent benchmark datasets.</p></sec>"
                for i in range(1, 5)
            )
            (xml_dir / "rev001_PMC0001.xml").write_text(
                f"<article><body>{body_secs}</body></article>", encoding="utf-8"
            )
            # Without xml_pmc mining we would starve at 1 exemplar; with R16 fix we load full-body Review XML paragraphs!
            loaded = exemplar_loader.load_exemplars(corpus / "exemplar_bank", "Review", "discussion", k=3)
            self.assertGreaterEqual(len(loaded), 3, f"Expected >=3 exemplars via Review XML mining, got {len(loaded)}")
            self.assertTrue(any("Review/XML" in ex and "Genome Biology 2019" in ex for ex in loaded))

        # 2. Past mistake: essayistic/journalistic clichés surviving surface copyedit MUST FAIL --strict
        bad_sentences = [
            "Cancer has long served as the primary proving ground for human genome-scale metabolic models.",
            "This layer probes whether the predicted mechanism is right for the right reasons.",
            "Whole-body reconstructions occupy a different scale beyond single-tissue models.",
            "These governance requirements are not optional add-ons in clinical medicine.",
        ]
        for s in bad_sentences:
            hits = style_rules.find_essayistic_cliches(s)
            self.assertTrue(hits, f"Expected essayistic cliché failure for: {s}")
            self.assertTrue(hits[0]["advice"])

        # Clean KAIST/Nature academic rewrites MUST PASS --strict
        good_sentences = [
            "Cancer has been the most extensively investigated disease domain for human genome-scale metabolic models.",
            "Mechanistic fidelity evaluates whether model predictions reflect the underlying biochemical mechanism.",
            "Whole-body reconstructions operate at a systemic interorgan scale beyond single-tissue models.",
            "Addressing these governance requirements is essential for equitable clinical deployment.",
        ]
        for s in good_sentences:
            self.assertEqual(style_rules.find_essayistic_cliches(s), [], f"False positive cliché on: {s}")

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            bad_doc = tdp / "essayistic.docx"
            _make_minimal_docx(bad_doc, ["Introduction", bad_sentences[0]])
            r_bad = subprocess.run(
                [sys.executable, str(AUDIT_SCRIPT), str(bad_doc), "--strict"],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(r_bad.returncode, 0)
            self.assertIn("essayistic_cliche", r_bad.stdout)

    # R17 Proof Test: Baseline triage (LIGHT_TOUCH vs FULL_ALIGN) + over-editing retention guard
    def test_r17_baseline_triage_and_over_editing_retention_guard(self):
        clean_orig = (
            "The pharmacokinetic (PK) profile of a compound determines whether biological activity "
            "observed in vitro translates into activity in vivo. Although poor pharmacokinetics was "
            "historically a primary driver of clinical attrition, its contribution declined markedly "
            "by 2000 as ADMET screening became routine [1]. However, unfavorable ADMET properties "
            "remain a major cause of drug candidate failure [2]. Predicting in vivo PK endpoints "
            "directly from chemical structure enables early deprioritization before animal studies begin."
        )
        # 1. Clean draft triages to light_touch; rough draft with defects triages to full_align
        tri_clean = style_rules.triage_edit_mode(clean_orig)
        self.assertEqual(tri_clean["recommended_mode"], "light_touch")
        self.assertGreaterEqual(tri_clean["suggested_min_retention"], 0.85)

        rough_draft = (
            "A compound's PK profile—acting as a proving ground—roughly determines in vivo outcomes across >3,000 molecules."
        )
        tri_rough = style_rules.triage_edit_mode(rough_draft)
        self.assertEqual(tri_rough["recommended_mode"], "full_align")

        # 2. Heavily paraphrased (~60% retention) rewrite FAILS --min-retention 0.85 --strict
        over_edited = (
            "Pharmacokinetic behavior governs in vitro to in vivo translation for candidate drugs. "
            "Poor disposition once caused most clinical failures, yet routine screening lowered this "
            "burden around 2000 [1]. Still, adverse ADMET characteristics frequently halt development [2]. "
            "Structure-based modeling helps discard poor chemotypes prior to preclinical dosing."
        )
        # Surgical edit (~96% retention) PASSES --min-retention 0.85 --strict
        surgical_edit = clean_orig.replace("enables early deprioritization", "supports early deprioritization")

        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            orig_docx = tdp / "orig.docx"
            over_docx = tdp / "over.docx"
            surg_docx = tdp / "surg.docx"
            _make_minimal_docx(orig_docx, ["Introduction", clean_orig])
            _make_minimal_docx(over_docx, ["Introduction", over_edited])
            _make_minimal_docx(surg_docx, ["Introduction", surgical_edit])

            r_over = subprocess.run(
                [sys.executable, str(AUDIT_SCRIPT), str(over_docx), "--orig", str(orig_docx), "--min-retention", "0.85", "--strict"],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(r_over.returncode, 0, f"Expected over-edited DOCX to fail --min-retention:\n{r_over.stdout}")
            self.assertIn("Over-editing detected", r_over.stdout)

            r_surg = subprocess.run(
                [sys.executable, str(AUDIT_SCRIPT), str(surg_docx), "--orig", str(orig_docx), "--min-retention", "0.85", "--strict"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(r_surg.returncode, 0, f"Expected surgical edit DOCX to pass --min-retention:\n{r_surg.stdout}\n{r_surg.stderr}")

    # R18 Proof Test: Domain-alien NLP 'corpora' & pedantic Intro '"modality" denotes' guard
    def test_r18_domain_alien_corpora_and_intro_meta_definitions(self):
        bad_corpora = [
            "Six encoders were pre-trained on distinct auxiliary corpora via masked reconstruction.",
            "All auxiliary pre-training corpora are publicly available.",
            "Training schedules were scaled to corpus size on the four larger corpora.",
            "Duplicate structures were deduplicated using corpus-specific rules.",
            "Future work should explore metabolism-focused auxiliary corpora.",
        ]
        for s in bad_corpora:
            hits = style_rules.find_domain_alien_corpora(s)
            self.assertTrue(hits, f"Expected domain_alien_corpora failure for: {s}")
            self.assertIn("dataset", hits[0]["advice"])

        # Legitimate NLP / text / literature corpora and clean 'datasets' MUST PASS
        good_corpora = [
            "Six encoders were pre-trained on distinct auxiliary datasets via masked reconstruction.",
            "Named-entity recognition models were trained on a biomedical text corpus from PubMed.",
            "Style benchmarks were derived from a 111-paper reference corpus.",
            "The model incorporated nine in vitro ADME properties.",
        ]
        for s in good_corpora:
            self.assertEqual(style_rules.find_domain_alien_corpora(s), [], f"False positive corpora on: {s}")

        bad_meta = 'Throughout this study, "modality" denotes a distinct block of pre-training targets.'
        self.assertTrue(style_rules.find_intro_meta_definitions(bad_meta))

        # Mechanical guard flags both R18 patterns
        _, rep = mechanical_guard.guard_text(bad_corpora[0] + " " + bad_meta, apply_fixes=False)
        rules_hit = {r["rule"] for r in rep["residual_flags"]}
        self.assertIn("domain_alien_corpora", rules_hit)
        self.assertIn("intro_meta_definition", rules_hit)

        # CLI --strict catches BOTH in Introduction, while allowing clean datasets + no meta-definition
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            bad_docx = tdp / "r18_bad.docx"
            _make_minimal_docx(bad_docx, ["Introduction", bad_corpora[0] + " " + bad_meta])
            r_bad = subprocess.run(
                [sys.executable, str(AUDIT_SCRIPT), str(bad_docx), "--strict"],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(r_bad.returncode, 0)
            self.assertIn("domain_alien_corpora", r_bad.stdout)
            self.assertIn("intro_meta_definition", r_bad.stdout)

    # Regression Test: Standalone "—" N/A table cell in unstructured DOCX must NOT trigger em_dash error
    def test_standalone_em_dash_table_cell_does_not_false_positive(self):
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            tbl_docx = tdp / "table_na.docx"
            _make_minimal_docx(
                tbl_docx,
                ["Endpoint", "F", "—", "Table 3. Fold-error metrics are undefined for oral bioavailability (F)."],
            )
            r_ok = subprocess.run(
                [sys.executable, str(AUDIT_SCRIPT), str(tbl_docx), "--strict"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(r_ok.returncode, 0, f"Standalone N/A cell '—' falsely failed:\n{r_ok.stdout}")

    def test_exemplar_loader_lineage_priority_and_paper_diversity(self) -> None:
        """Verify exemplar_loader prioritizes core_5prof lineage and enforces multi-paper diversity."""
        with tempfile.TemporaryDirectory() as td:
            eb = Path(td) / "exemplar_bank" / "ML_AI"
            eb.mkdir(parents=True)
            entries = [
                {"doc_id": "aligned1", "year": 2026, "journal": "Nat Commun", "journal_tier": 1, "lineage": "aligned_tier1", "professors": [], "parse_source": "europepmc_jats_xml", "text": "Aligned paper paragraph A."},
                {"doc_id": "core1", "year": 2023, "journal": "Nat Commun", "journal_tier": 1, "lineage": "core_5prof", "professors": ["SangYupLee"], "parse_source": "europepmc_jats_xml", "text": "Core paper 1 paragraph A."},
                {"doc_id": "core1", "year": 2023, "journal": "Nat Commun", "journal_tier": 1, "lineage": "core_5prof", "professors": ["SangYupLee"], "parse_source": "europepmc_jats_xml", "text": "Core paper 1 paragraph B."},
                {"doc_id": "core2", "year": 2024, "journal": "PNAS", "journal_tier": 1, "lineage": "core_5prof", "professors": ["HyunUkKim"], "parse_source": "europepmc_jats_xml", "text": "Core paper 2 paragraph A."},
            ]
            (eb / "abstract.json").write_text(json.dumps(entries), encoding="utf-8")
            loaded = exemplar_loader.load_exemplars(Path(td) / "exemplar_bank", "ML_AI", "abstract", k=3)
            self.assertEqual(len(loaded), 3)
            self.assertIn("Core paper 2 paragraph A.", loaded[0])
            self.assertIn("Core paper 1 paragraph A.", loaded[1])
            self.assertIn("Aligned paper paragraph A.", loaded[2])

    def test_title_audit_catches_korean_and_hype_defects_and_passes_corpus_titles(self) -> None:
        """Verify CSBL title auditor catches Korean-translationese/hype/limit errors and passes real 377-paper titles."""
        bad = style_rules.audit_title(
            "A Study on the Novel Revolutionizing Machine Learning Based Drug Interaction Prediction Model Development.",
            journal="Nature",
        )
        self.assertFalse(bad["passed"])
        err_rules = {e["rule"] for e in bad["hard_errors"]}
        warn_rules = {w["rule"] for w in bad["warnings"]}
        self.assertIn("deadwood_opener", err_rules)
        self.assertIn("trailing_period", err_rules)
        self.assertIn("hype_or_ai_slop_title", err_rules)
        self.assertIn("journal_char_limit_exceeded", err_rules)
        self.assertIn("novel_filler", warn_rules)
        self.assertIn("korean_noun_stack", warn_rules)

        bad_poss = style_rules.audit_title("A Compound's Pharmacokinetics—Predicted by Deep Learning?")
        self.assertFalse(bad_poss["passed"])
        poss_rules = {e["rule"] for e in bad_poss["hard_errors"]}
        self.assertIn("inanimate_possessive_in_title", poss_rules)
        self.assertIn("em_dash_in_title", poss_rules)
        self.assertIn("interrogative_title", {w["rule"] for w in bad_poss["warnings"]})

        # Real 377-paper CSBL corpus titles MUST pass with 0 hard errors
        corpus_titles = [
            ("Functional annotation of enzyme-encoding genes using deep learning with transformer layers", "Nature Communications"),
            ("DeepTFactor: A deep learning-based tool for the prediction of transcription factors", "Briefings in Bioinformatics"),
            ("Metabolic engineering of Escherichia coli for the biosynthesis of nylon 6 and nylon 6,6 monomers", "Metabolic Engineering"),
            ("Artificial intelligence for natural product drug discovery", "Nature"),
        ]
        for title, venue in corpus_titles:
            res = style_rules.audit_title(title, journal=venue)
            self.assertTrue(res["passed"], f"Expected PASS for corpus title '{title}' ({venue}): {res['hard_errors']}")

    def test_title_abstract_alignment_and_cli_benchmark_offline(self) -> None:
        """Verify Title-Abstract Promise-Delivery check and benchmark_title_abstract.py CLI in offline mode."""
        bench_script = Path(__file__).resolve().parent / "benchmark_title_abstract.py"
        clean_title = "Pre-trained graph neural networks for in vivo pharmacokinetics prediction across species"
        clean_abs = (
            "Accurate prediction of in vivo pharmacokinetics across species remains a bottleneck in preclinical drug discovery. "
            "Here, we systematically evaluate pre-trained graph neural networks across 3,299 small-molecule compounds in rats and mice. "
            "Multi-modal pre-training improved external R2 from 0.28 to 0.41 compared with from-scratch baselines. "
            "Taken together, these findings provide a reproducible basis for preclinical pharmacokinetic screening."
        )
        mismatched_abs = (
            "Genome-scale metabolic modeling enables flux prediction in Escherichia coli. "
            "Here, we optimize amino acid production using constraint-based simulations [1]."
        )

        al_bad = style_rules.check_title_abstract_alignment(clean_title, mismatched_abs)
        self.assertFalse(al_bad["passed"])
        self.assertIn("title_abstract_promise_gap", {i["rule"] for i in al_bad["issues"]})
        self.assertIn("citation_in_abstract", {i["rule"] for i in al_bad["issues"]})

        al_ok = style_rules.check_title_abstract_alignment(clean_title, clean_abs, journal="Briefings in Bioinformatics")
        self.assertTrue(al_ok["passed"], f"Expected aligned Title+Abstract PASS: {al_ok['issues']}")
        self.assertGreaterEqual(al_ok["coverage_ratio"], 0.8)

        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td) / "bench_out"
            r_fail = subprocess.run(
                [sys.executable, str(bench_script), "--title", "A Study on Novel PK Prediction.", "--abstract", clean_abs, "--offline", "--strict"],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(r_fail.returncode, 0)

            r_pass = subprocess.run(
                [
                    sys.executable, str(bench_script),
                    "--title", clean_title, "--abstract", clean_abs,
                    "--journal", "Briefings in Bioinformatics", "--offline", "--strict",
                    "--out-dir", str(out_dir),
                ],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(r_pass.returncode, 0, f"Expected offline benchmark PASS:\n{r_pass.stdout}\n{r_pass.stderr}")
            self.assertTrue((out_dir / "title_abstract_benchmark.md").is_file())
            self.assertTrue((out_dir / "title_abstract_benchmark.json").is_file())

    def test_r19_cross_section_verbatim_overlap_and_section_role_guards(self) -> None:
        """Proof test for R19: catches Abstract<->Body verbatim copy-paste, Abstract citations/callouts,
        multiple Intro pivot paragraphs, and Intro result leaks while passing role-distinct manuscripts."""
        pasted_sent = (
            "On the scaffold-split rat benchmark, our pre-trained graph neural network improved "
            "pharmacokinetic prediction across 3,299 small-molecule compounds with clear gains over baselines."
        )
        bad_sections = {
            "abstract": [
                "Accurate pharmacokinetic prediction constrains early preclinical drug discovery. "
                + pasted_sent
                + " These trends are illustrated (Figure 1) and discussed previously [1].",
            ],
            "intro": [
                "Preclinical drug attrition frequently arises from poor in vivo pharmacokinetic profiles [1]. "
                "Previous models achieved an AUROC of 0.81 across small proprietary cohorts [2].",
                "Here, we present a multi-modal pre-training framework for pharmacokinetic prediction.",
                "In this study, we evaluated our model and achieved an R² = 0.41 and outperformed all baselines (p < 0.001).",
            ],
            "results": [
                pasted_sent + " Additional subgroup comparisons are summarized in the tables.",
            ],
        }

        ov = style_rules.find_cross_section_verbatim_overlap(bad_sections)
        high_ov = [h for h in ov if h["severity"] == "HIGH"]
        self.assertTrue(high_ov, "Expected HIGH cross-section verbatim overlap between Abstract and Results")
        self.assertEqual(high_ov[0]["source_section"], "abstract")
        self.assertEqual(high_ov[0]["target_section"], "results")

        role_issues = style_rules.audit_section_roles(bad_sections)
        high_roles = {r["rule"] for r in role_issues if r["severity"] == "HIGH"}
        self.assertIn("abstract_citation_leak", high_roles)
        self.assertIn("abstract_fig_table_callout", high_roles)
        self.assertIn("intro_multiple_pivot_paragraphs", high_roles)
        self.assertIn("intro_result_leak", high_roles)

        # Well-structured manuscript with distinct section altitudes MUST PASS --strict with 0 errors
        good_md = "\n\n".join([
            "# Abstract",
            (
                "Preclinical drug attrition frequently reflects unfavorable in vivo pharmacokinetics. "
                "However, data scarcity across animal species limits conventional predictive models. "
                "Here, we present a multi-modal transfer-learning strategy integrating molecular graphs and bioassay profiles. "
                "Across 3,299 compounds, pre-training raised rat clearance accuracy from 0.31 to 0.38 compared with training from scratch. "
                "Notably, chemical scaffold shift narrowed external generalization, highlighting applicability domain boundaries. "
                "Taken together, this framework offers a reproducible basis for preclinical pharmacokinetic prioritization."
            ),
            "# Introduction",
            (
                "Determining in vivo disposition properties early in development reduces costly late-stage clinical failures [1]. "
                "Traditional quantitative structure-property models rely on modest experimental panels and struggle on novel chemotypes [2]. "
                "Earlier neural networks achieved an AUROC of 0.81 on narrow in vitro endpoints [3], yet whole-animal extrapolation remains difficult."
            ),
            (
                "Here, we systematically examine multi-modal pre-training for rodent pharmacokinetic prediction under a unified scaffold-split protocol (Figure 1). "
                "First, we curate harmonized intravenous clearance datasets across rats and mice. "
                "Second, we compare single-modality and multi-modal pre-training objectives against from-scratch encoders. "
                "Finally, we test external generalization under temporal and scaffold shifts to define practical deployment limits."
            ),
            "# Results",
            (
                "To isolate the effect of auxiliary bioassay pre-training, we compared fine-tuned graph encoders with matched from-scratch models under identical scaffold splits (Table 1). "
                "In rats, the fine-tuned encoder yielded an R² of 0.38 ± 0.02 compared with 0.31 ± 0.02 for the from-scratch baseline."
            ),
        ])
        bad_md = "\n\n".join([
            "# Abstract",
            bad_sections["abstract"][0],
            "# Introduction",
            "\n\n".join(bad_sections["intro"]),
            "# Results",
            bad_sections["results"][0],
        ])
        with tempfile.TemporaryDirectory() as td:
            tdp = Path(td)
            good_f = tdp / "good.md"
            bad_f = tdp / "bad.md"
            good_f.write_text(good_md, encoding="utf-8")
            bad_f.write_text(bad_md, encoding="utf-8")

            r_bad = subprocess.run(
                [sys.executable, str(AUDIT_SCRIPT), str(bad_f), "--strict"],
                capture_output=True, text=True, check=False,
            )
            self.assertNotEqual(r_bad.returncode, 0, "Expected R19 violations to FAIL --strict")
            self.assertIn("cross_section_verbatim_overlap", r_bad.stdout)
            self.assertIn("intro_result_leak", r_bad.stdout)

            r_good = subprocess.run(
                [sys.executable, str(AUDIT_SCRIPT), str(good_f), "--strict"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(r_good.returncode, 0, f"Expected role-distinct manuscript to PASS --strict:\n{r_good.stdout}\n{r_good.stderr}")

    def test_r19_all_8_sections_role_boundaries_and_cross_copy_paste(self) -> None:
        """Proof test for expanded R19 across ALL 8 sections: Methods, Results, Discussion,
        Conclusion, Figure Legends, and Table Captions role guards + symmetric cross-section overlap."""
        res_dup_sent = (
            "The fine-tuned molecular graph encoder improved rat clearance accuracy across five scaffold folds "
            "with consistent gains over every baseline architecture."
        )
        disc_dup_sent = (
            "Representation transfer compensated for limited chemical coverage in the rodent cohort while "
            "scaffold shift governed out-of-distribution generalization across external compounds."
        )
        bad_all8 = {
            "methods": [
                "We retrieved 3,299 compounds from public databases. We filtered duplicate structures and trained our model on five folds. "
                "Our fine-tuned model achieved an R² = 0.89 and outperformed all baselines. "
                "One possible explanation is that pre-training improves generalization; future work should explore larger datasets."
            ],
            "results": [
                "Figure 2 shows that the fine-tuned encoder improved rat clearance prediction across scaffolds. "
                "Models were trained using the AdamW optimizer with a learning rate of 1e-4 and batch size of 64 in PyTorch 2.1. "
                + res_dup_sent
            ],
            "discussion": [
                res_dup_sent + " Training used the AdamW optimizer with a learning rate of 1e-4. " + disc_dup_sent
            ],
            "conclusion": [
                disc_dup_sent + " Summary metrics were 0.81, 0.82, 0.83, 0.84, 0.85, 0.86, 0.87, and 0.88 (Figure 2)."
            ],
            "figure_legends": [
                "Fig. 2 | Benchmark comparison. a, We evaluated our pre-trained encoder across scaffolds. "
                "These findings suggest that transfer learning drives performance. " + disc_dup_sent
            ],
            "table_captions": [
                "Table 1 | Summary of our benchmark metrics. One possible explanation for the variance is scaffold sparsity."
            ],
        }

        role_issues = style_rules.audit_section_roles(bad_all8)
        high_rules = {(r["section"], r["rule"]) for r in role_issues if r["severity"] == "HIGH"}
        for expected in [
            ("methods", "methods_first_person_bloat"),
            ("methods", "methods_result_or_ablation_leak"),
            ("methods", "methods_interpretive_speculation"),
            ("results", "results_subject_figure_callout"),
            ("results", "results_methods_procedural_dump"),
            ("discussion", "discussion_methods_procedural_dump"),
            ("conclusion", "conclusion_metric_laundry_list"),
            ("conclusion", "conclusion_fig_table_callout"),
            ("figure_legends", "figure_legend_first_person"),
            ("figure_legends", "figure_legend_discussion_overflow"),
            ("table_captions", "table_caption_first_person"),
            ("table_captions", "table_caption_discussion_overflow"),
        ]:
            self.assertIn(expected, high_rules, f"Missing expected HIGH R19 role failure: {expected}; got {sorted(high_rules)}")

        ov = style_rules.find_cross_section_verbatim_overlap(bad_all8)
        high_pairs = {(h["source_section"], h["target_section"]) for h in ov if h["severity"] == "HIGH"}
        self.assertIn(("discussion", "results"), high_pairs)
        self.assertIn(("conclusion", "discussion"), high_pairs)
        self.assertIn(("figure_legends", "discussion"), high_pairs)

        # Safe edge cases MUST NOT false-positive: statistical cutoff in Methods, 'US FDA' / '10 us' in Figure Legends
        safe_edge = {
            "methods": [
                "Pairwise differences were evaluated using two-sided Wilcoxon signed-rank tests, and p < 0.05 was considered statistically significant."
            ],
            "figure_legends": [
                "Fig. 1 | Approval overlap between US FDA and EMA cohorts sampled over 10 us pulse intervals (n = 500 compounds)."
            ],
            "table_captions": [
                "Table 1 | Predictive accuracy of US FDA reference compounds across five scaffold folds (n = 500)."
            ],
        }
        self.assertEqual(
            [r for r in style_rules.audit_section_roles(safe_edge) if r["severity"] == "HIGH"],
            [],
            f"Unexpected false positive on safe Methods cutoff or 'US'/'10 us': {style_rules.audit_section_roles(safe_edge)}",
        )

        # Complete, clean 8-section manuscript MUST PASS audit_manuscript_style.py --strict with 0 errors
        clean_full_md = "\n\n".join([
            "# Abstract",
            (
                "Preclinical drug attrition frequently reflects unfavorable in vivo pharmacokinetics. "
                "However, limited experimental measurements across animal species restrict standard predictive models. "
                "Here, we present a multi-modal pre-training strategy integrating molecular graphs with bioassay profiles. "
                "Across 3,299 compounds, representation transfer improved rat clearance accuracy over from-scratch models (R² = 0.38 compared with 0.31). "
                "Notably, chemical scaffold shift reduced external generalization, defining clear applicability boundaries. "
                "Taken together, this framework establishes a reproducible basis for early preclinical prioritization."
            ),
            "# Introduction",
            (
                "Estimating systemic clearance before animal dosing reduces late-stage attrition during preclinical development [1]. "
                "Conventional structure-property predictors rely on modest labeled cohorts and degrade on novel chemical series [2]. "
                "Previous deep-learning models reported an AUROC of 0.81 on narrow in vitro panels [3], whereas whole-animal disposition remains challenging."
            ),
            (
                "Here, we systematically evaluate multi-modal pre-training for rodent pharmacokinetic prediction under a harmonized scaffold-split design (Figure 1). "
                "First, we assemble curated intravenous clearance records across rats and mice. "
                "Second, we compare single-task and multi-task pre-training regimes against matched from-scratch baselines. "
                "Finally, we probe temporal and structural shifts to map practical deployment limits."
            ),
            "# Materials and Methods",
            (
                "Public pharmacokinetic records were retrieved from ChEMBL and filtered to remove duplicate salts and missing dosing routes [4]. "
                "Compounds were partitioned into five Bemis-Murcko scaffold folds to prevent structural leakage between training and test sets. "
                "Message-passing neural networks were implemented in PyTorch 2.1 and trained with the AdamW optimizer at a learning rate of 1e-4 and batch size of 64. "
                "Predictive performance was quantified by coefficient of determination (R²) and root-mean-square error across folds. "
                "Pairwise differences were assessed using two-sided Wilcoxon signed-rank tests, and p < 0.05 was considered statistically significant."
            ),
            "# Results",
            (
                "To isolate the contribution of bioassay pre-training, we compared fine-tuned graph encoders against matched from-scratch counterparts across identical scaffold folds (Table 1). "
                "In rats, the fine-tuned encoder yielded an R² of 0.38 ± 0.02 compared with 0.31 ± 0.02 for the baseline trained from scratch (Fig. 2a). "
                "However, predictive accuracy declined on chemically distant external compounds, where scaffold similarity fell below 0.30 (Fig. 2b). "
                "These outcomes indicate that pre-training primarily strengthens interpolation within densely sampled chemical space."
            ),
            "# Discussion",
            (
                "In this study, we examined whether auxiliary bioassay representations enhance whole-animal clearance prediction under controlled scaffold splits. "
                "Gains were clearest in the sparser rat cohort, where transfer from large-scale in vitro assays mitigated label scarcity."
            ),
            (
                "One possible explanation for the external drop is that novel scaffolds introduce metabolic soft spots absent from pre-training panels. "
                "Comparison with prior pharmacokinetic benchmarks [3] shows comparable internal accuracy, although differences in dataset curation preclude direct ranking."
            ),
            (
                "Several methodological limitations of this study should be noted. "
                "First, assay heterogeneity across literature sources introduces residual noise that future work should resolve using prospective standardized measurements."
            ),
            "# Conclusion",
            (
                "In this study, we established a controlled transfer-learning protocol for rodent pharmacokinetic modeling. "
                "Multi-modal pre-training consistently strengthened generalization when labeled in vivo coverage was limited. "
                "Because unfamiliar scaffolds still constrain reliability, applicability domain checks remain essential prior to prospective screening. "
                "Taken together, these principles offer practical guidance for deploying molecular foundation models in drug discovery."
            ),
            "# Figure Legends",
            (
                "Fig. 2 | Cross-model clearance accuracy across scaffold splits. "
                "a, Test R² distributions across five independent folds (n = 3,299 compounds). "
                "b, Prediction error stratified by maximum Tanimoto similarity to the training set. "
                "Center lines, box limits, and whiskers represent median, interquartile range, and 1.5x interquartile range, respectively."
            ),
            "# Table Captions",
            (
                "Table 1 | Cross-validation accuracy of pre-trained and from-scratch graph encoders on rat intravenous clearance. "
                "Values denote mean ± SD across five scaffold folds (n = 3,299 compounds). Bold entries indicate the highest score per column."
            ),
        ])
        with tempfile.TemporaryDirectory() as td:
            f8 = Path(td) / "clean_all8.md"
            f8.write_text(clean_full_md, encoding="utf-8")
            r8 = subprocess.run(
                [sys.executable, str(AUDIT_SCRIPT), str(f8), "--strict"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(r8.returncode, 0, f"Expected clean full 8-section manuscript to PASS --strict:\n{r8.stdout}\n{r8.stderr}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
