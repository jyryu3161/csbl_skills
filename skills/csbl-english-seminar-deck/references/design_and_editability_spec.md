# CSBL English Academic Seminar — Design, Editability & 100-Point QA Spec

## 1. Slide Master & Named Layouts (`CSBL_Seminar_Master`, 16:9 `13.333 × 7.500 in`)

| Master / Layout | Chrome Owned on Master/Layout (NOT on Slide) | Native Placeholders (`<p:ph hasCustomPrompt="1">`) | Auto Slide Number |
|---|---|---|---|
| **Slide Master** | White canvas `#FFFFFF`, `Arial` theme fontScheme, top Navy/Blue bar, reusable lab footer (`CSBL, Soongsil University`), live `<a:fld type="slidenum">` | — | Live automatic |
| **`Seminar_Cover`** (`showMasterSp="0"`) | Left Navy (`0.44in`) + Blue/Teal (`0.06in`) spine, right tint edge (`0.18in`), centered short Blue+Teal accent bar (`y=3.55`) | `ctrTitle` (Title), `subTitle` (Presenter/Affiliation), `body idx=11` (Top-right Venue), `body idx=12` (Bottom-right Date) | Hidden |
| **`Seminar_Content`** (`showMasterSp="1"`) | Inherits Master + header hairline (`y=1.28`) & footer hairline (`y=6.92`) | `title` (1-line Assertion Headline), `body idx=10` (Uppercase Kicker) | Shown (automatic) |
| **`Seminar_Divider`** (`showMasterSp="1"`) | Inherits Master + right tint band (`x=11.78`), blue rule, teal accent bar (`y=3.02`), live `DividerAutoSlideNumber` | `body idx=10` (Section No.), `title` (Section Title), `subTitle` (Section Overview) | Shown (automatic) |
| **`Seminar_Closing`** (`showMasterSp="0"`) | Symmetrical bookend to `Seminar_Cover` (left spine, right edge, centered accent bar `y=3.04`) | `ctrTitle` (`Thank You`), `subTitle` (Subtitle), `body idx=11` (Badge), `body idx=12` (Date), `body idx=13` (Contact) | Hidden |

---

## 2. Human-Editable Flat-Object Rules (`D7`)

| Anti-Pattern (FORBIDDEN) | Flat Single-Object Replacement (REQUIRED) | Objects Saved |
|---|---|---|
| Empty bg rect + left accent sliver + heading textbox + body textbox (4 stacked layers) | `add_note_block()` — **1 filled shape** (`MSO_SHAPE.RECTANGLE`, soft tint + `0.75pt #D5DEE6` border, `▪ HEADING` + body inside same `text_frame`) | `4 → 1` (-75%) |
| Bg rect + top/bottom rules + N-1 dividers + N overlaid textboxes (10–15 shapes) | `add_metric_strip()` — **1 native `1×N` table** with top Navy `1.5pt` rule & internal cell dividers | `10 → 1` (-90%) |
| 4×(bg rect + top bar + oval + title tb + body tb) + 3 arrows (23 shapes) | `add_step_flow()` — **1 self-contained card shape per step** (`01 Title` + desc) + 3 arrows | `23 → 7` (-70%) |
| 9 textboxes + 2 horizontal line rects (11 shapes) | `add_outline_table()` — **1 native 3-column table** | `11 → 1` (-91%) |
| Tiny vertical accent rect + separate heading textbox (2 shapes) | `add_section_label()` — **1 single textbox** (`▪  Heading`) | `2 → 1` (-50%) |
| Decorative cover/divider accent bars added onto individual slides | Placed once on `Seminar_Cover`, `Seminar_Divider`, `Seminar_Closing` **Slide Layouts** | `1–2 → 0` |

**Quantitative Editability Guard (`D7`, 5.0 pts)**:
- Target: **4–10 objects/slide** (`<= 14` pass ceiling; `15–22` triggers `MED`, `> 22` triggers `HIGH` FAIL).
- Zero `text-on-rect` stacked overlaps (`>= 80%` of textbox inside empty decorative background rect).
- Zero loose decorative sliver rectangles (`min(w, h) < 0.08 in`, `max(w, h) >= 0.15 in`) placed on individual slides.

---

## 3. Strict Okabe-Ito Colorblind-Safe Palette & Typography

- **Font**: `Arial` exclusively (regular, bold, italic, bold italic; verified 0 missing glyphs across `²½ρ→↑↓−–≥×·%`; written into `theme1.xml` so newly added shapes default to `Arial`).
- **Minimum font sizes**: Tables `>= 10.0 pt`, captions/footnotes `>= 9.5–10.0 pt`, body `>= 11.5–12.5 pt`, assertion titles `18.0–20.5 pt`.
- **Palette Hex Tokens**:
  - Primary Ink / Navy: `#13294B` (titles, table rules), `#1B2430` (body text), `#5A6776` (captions/footer)
  - Accents (Okabe-Ito): `#0072B2` (Science Blue), `#009E73` (Academic Teal / gains), `#B45309` (Academic Amber / caveats)
  - Surfaces & Hairlines: `#FFFFFF` (canvas), `#F5F8FC` (ice-gray wash), `#EEF8F5` (soft teal), `#FDF6EE` (soft amber), `#E6F1FA` (winning table row), `#D5DEE6` / `#E5EBF1` (borders)

---

## 4. 100-Point QA Gate Rubric (`deck_quality_gate.py`)

PASS requires **Total >= 95.0 / 100**, **Every Axis >= 85%**, and **`0 HIGH` defects**:
- **Axis 1 — Design, Slide Master & Editability (30 pts)**: `D1` Master & Auto SlideNum (5), `D2` Native Title Placeholders (5), `D3` Bounds & Font Floor (4), `D4` PIL Overflow Check (5), `D5` Palette & Single Font (4), `D6` Keynote Safety & Zero Shadows (2), `D7` Flat-Object Editability (5).
- **Axis 2 — Language & Style (25 pts)**: `L1` Punctuation Purity (6), `L2` 111-Paper Academic Diction & Anti-AI-Slop (7), `L3` Scientific Grammar — Zero Inanimate `'s` / Telegraphic Slips (5), `L4` Zero Hangul & Italicized Latin Terms (4), `L5` Assertion-Headline Conciseness (3).
- **Axis 3 — Content Integrity & Factual Fidelity (25 pts)**: `C1` Source Numerical Fidelity `--orig` (10), `C2` Complete Presentation Arc (5), `C3` Methodological Caveats & Transparency (5), `C4` Figure Aspect Ratio & Native Tables (5).
- **Axis 4 — Visual Rendering & Inspection (20 pts)**: `V1` PDF Font Embedding via `pdffonts` (5), `V2` Rendered PNG Edge/Margin Safety (4.5), `V3` Whitespace & Ink-Density Balance (4.5), `V4` Visual PNG Inspection Sign-Off `--visual-checked` (6 — mathematically required for `>= 95.0`).
