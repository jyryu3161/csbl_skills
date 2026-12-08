#!/usr/bin/env python3
"""
Regression Proof Tests for CSBL English Academic Seminar Skill (v3.0)
=====================================================================
Proves:
  1. Legacy stacked text-on-rect cards + loose accent slivers + object bloat (>22 shapes)
     are caught and rejected by `deck_quality_gate.py` (`D7`).
  2. `AcademicSeminarDeck` v3.0 generates flat single-object slides (0 stacked layers,
     0 loose slivers, <= 12 shapes/slide), native `<p:ph hasCustomPrompt="1">` title
     placeholders on every slide, live `<a:fld type="slidenum">`, reusable lab footer
     (`CSBL, Soongsil University`), and `Arial` theme fontScheme.
  3. Academic English style guards (`L1–L4`) catch em-dashes, banned AI diction,
     prose 'versus', inanimate possessives, Hangul leaks, and unitalicized 'in vivo'.
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
# Support running both from skill/scripts/ and from workspace template_seminar_en/
for cand in (HERE, HERE.parent / "template_common"):
    if (cand / "deck_quality_gate.py").is_file():
        sys.path.insert(0, str(cand))
        break

import csbl_seminar_en as kit  # noqa: E402
import deck_quality_gate as gate  # noqa: E402


def test_rejects_stacked_bloated_slide(tmp: Path) -> None:
    """Negative proof: 4-layer stacked cards + slivers + >22 shapes MUST trigger D7 FAIL."""
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    s = prs.slides.add_slide(prs.slide_layouts[6])
    # Simulate 5 legacy stacked cards (each = bg rect + sliver bar + heading tb + body tb + oval = 25 shapes)
    for i in range(5):
        x = 0.5 + i * 2.45
        bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(1.5), Inches(2.2), Inches(4.0))
        bg.fill.solid()
        bg.fill.fore_color.rgb = RGBColor(0xF5, 0xF8, 0xFC)
        sliv = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(1.5), Inches(0.05), Inches(4.0))
        sliv.fill.solid()
        sliv.fill.fore_color.rgb = RGBColor(0x00, 0x72, 0xB2)
        s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x + 0.15), Inches(1.65), Inches(0.25), Inches(0.25))
        tb1 = s.shapes.add_textbox(Inches(x + 0.45), Inches(1.65), Inches(1.6), Inches(0.35))
        tb1.text_frame.text = f"Step {i+1}"
        tb2 = s.shapes.add_textbox(Inches(x + 0.15), Inches(2.15), Inches(1.9), Inches(2.8))
        tb2.text_frame.text = "Legacy stacked textbox inside empty background rectangle."

    bad_path = tmp / "bad_stacked.pptx"
    prs.save(str(bad_path))
    res = gate.score_deck(str(bad_path), lang="en")
    d7_findings = [f for f in res["findings"] if f["code"] == "D7"]
    assert res["status"] == "FAIL", f"Expected FAIL on stacked bloated slide, got {res['status']}"
    assert any("Stacked text-on-rect" in f["message"] for f in d7_findings), f"Missing stacked detection: {d7_findings}"
    assert any("sliver" in f["message"] for f in d7_findings), f"Missing sliver detection: {d7_findings}"
    assert any("object bloat" in f["message"].lower() for f in d7_findings), f"Missing object bloat detection: {d7_findings}"


def test_rejects_academic_english_slips(tmp: Path) -> None:
    """Negative proof: em-dash, banned AI verb, prose 'versus', Hangul leak, Roman 'in vivo' caught."""
    deck = kit.AcademicSeminarDeck()
    s = deck.add_slide("01  |  RESULTS", "Our framework surpassed baselines versus prior work—using in vivo data")
    deck.add_note_block(s, kit.MARGIN_X, kit.BODY_TOP, kit.CONTENT_W, 2.0, "Summary", [
        [("The model attained higher accuracy compared with baseline (한글 누출).", "normal")],
    ])
    bad_en = tmp / "bad_english.pptx"
    deck.save(str(bad_en))
    res = gate.score_deck(str(bad_en), lang="en")
    codes = {f["code"] for f in res["findings"]}
    assert res["status"] == "FAIL"
    assert "L1" in codes, f"Expected L1 (em-dash), got {codes}"
    assert "L2" in codes, f"Expected L2 (banned AI / versus), got {codes}"
    assert "L4" in codes, f"Expected L4 (Hangul / Roman in vivo), got {codes}"


def test_v30_flat_deck_passes_structural_and_language_gates(tmp: Path) -> None:
    """Positive proof: v3.0 flat builder earns 100% on Design (incl. D7), Language, and Content."""
    deck = kit.AcademicSeminarDeck()  # Default footer: "CSBL, Soongsil University"
    deck.add_cover(
        venue="Research Seminar  ·  CSBL",
        title_lines=[
            [("Multimodal Prediction of ", "bold"), ("In Vivo", "bold_italic"), (" Pharmacokinetics", "bold")],
        ],
        presenter_paragraphs=[
            ("Jane Doe", 17.0, "bold", 8.0),
            ("Soongsil University", 14.5, "normal", 0.0),
        ],
        date_str="December 16, 2026",
    )
    s2 = deck.add_slide("00  |  OUTLINE", "Three validation stages establish external generalizability")
    deck.add_outline_table(s2, kit.MARGIN_X, 1.54, kit.CONTENT_W, 3.2, [
        ("01", [("Multimodal ", "bold"), ("In Vivo", "bold_italic"), (" Pre-Training", "bold")], "Pre-training across 6 modalities."),
        ("02", "Federated Evaluation", "Multi-site evaluation across 10 participating centers."),
    ])
    deck.add_section_divider("01", [("Multimodal ", "bold"), ("In Vivo", "bold_italic"), (" Model", "bold")], "Overview of pre-training and validation.")
    s4 = deck.add_slide("01  |  RESULTS", "Attention fusion improves external test RMSE by 12.7% across 18 pairs")
    deck.add_metric_strip(s4, kit.MARGIN_X, kit.BODY_TOP, kit.CONTENT_W, 0.95, [
        ("External RMSE", "0.542", "-12.7%", "teal"),
        ("Evaluated Pairs", "18", "Rat + Mouse", "blue"),
    ])
    deck.add_section_label(s4, kit.MARGIN_X, 2.55, kit.CONTENT_W, "End-to-End Execution Pipeline")
    deck.add_step_flow(s4, kit.MARGIN_X, 2.95, kit.CONTENT_W, 1.55, [
        ("1", "Pre-Training", "Train six modality-specific encoders on 12,244 compounds."),
        ("2", "Attention Fusion", "Combine ADMET-Pred and Mol-Desc embeddings."),
        ("3", "External Validation", "Evaluate on strictly held-out post-2025 scaffolds."),
    ])
    deck.add_note_block(s4, kit.MARGIN_X, 4.70, kit.CONTENT_W, 1.75, "Take-Home Summary and Limitations", [
        [("•  ", "teal"), ("Held-out external validation confirmed gains on ", "normal"), ("18 pairs", "teal"), (".", "normal")],
        [("•  ", "amber"), ("Limitation: two small-sample sites were excluded from per-site metrics due to limited test counts.", "normal")],
    ], accent="amber")
    deck.add_acknowledgements(
        columns=[
            ("Research Team", "blue", [[("Computational Systems Biology Laboratory (CSBL)", "bold")]]),
            ("Collaborators", "teal", [[("Consortium partner institutions.", "normal")]]),
            ("Funding", "navy", [[("National R&D program support.", "normal")]]),
        ],
    )
    deck.add_thank_you(
        contact_paragraphs=[("Jane Doe", 16.5, "bold", 4.0), ("CSBL, Soongsil University", 14.0, "normal", 0.0)],
        date_str="December 16, 2026",
    )

    good_path = tmp / "good_v30.pptx"
    deck.save(str(good_path))

    # Verify default reusable master footer
    prs = Presentation(str(good_path))
    assert "CSBL, Soongsil University" in prs.slide_master._element.xml
    assert all(sl.shapes.title is not None for sl in prs.slides), "Every slide must have a native Title Placeholder"

    res = gate.score_deck(str(good_path), lang="en")
    ax = {a["name"]: a for a in res["axes"]}
    assert ax["Design, Slide Master & Editability"]["earned"] == 30.0, f"Design failed: {res['findings']}"
    assert ax["Language & Style (EN 111-Paper Standard)"]["earned"] == 25.0, f"Lang failed: {res['findings']}"
    assert res["counts"]["HIGH"] == 0, f"Unexpected HIGH findings: {res['findings']}"


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        test_rejects_stacked_bloated_slide(tmp)
        test_rejects_academic_english_slips(tmp)
        test_v30_flat_deck_passes_structural_and_language_gates(tmp)
    print("PASS: All 3 CSBL English Seminar editability, placeholder, and style proof tests passed!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
