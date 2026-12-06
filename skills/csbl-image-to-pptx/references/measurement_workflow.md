# Measurement workflow

## 1. Establish the scale factor

```python
from PIL import Image
img = Image.open("source.png")
w_px, h_px = img.size
```

Pick a slide size matching the source's aspect ratio (from the pptx skill's
standard layouts): 13.33x7.5in (16:9 wide), 10x5.625in (16:9), 10x7.5in (4:3).
If the source is an odd aspect ratio (e.g. a cropped infographic, not a full
slide), use a custom `pres.defineLayout` sized to match the source ratio
exactly rather than forcing it into 16:9 — cramming a non-16:9 source into a
16:9 canvas is what causes cropped color bars and clipped panels.

```
scale = slide_width_in / w_px   # inches per pixel
```

Use this single scale factor for every x, y, width, and height conversion.
Using different scale factors for different elements (or eyeballing some and
computing others) is the single most common cause of elements that look
individually fine but don't line up with each other once assembled.

## 2. Build an element inventory before writing any generation code

Run `grid_overlay.py` on the source, view the gridded output, and list every
element in a table like this — resist the urge to start writing pptxgenjs
code until the inventory is complete:

| # | Element | Type | px bbox (x,y,w,h) | Color(s) | Text (if any) | Notes |
|---|---|---|---|---|---|---|
| 1 | Title | text | 40,20,800,50 | #1A1A2E | "Process Overview" | bold, 28pt equiv |
| 2 | Step 1 box | rounded rect | 40,120,220,140 | fill #EAF2FF border #4B7BEC | "Data Collection" | radius ~12px |
| 3 | Arrow 1→2 | line+arrowhead | 260,190 → 340,190 | #4B7BEC | — | horizontal |
| ... | | | | | | |

Missing an element in the inventory means it silently gets dropped from the
output — this is the most common cause of incomplete reconstructions, more
so than any positioning error.

## 3. Sample colors, don't guess them

For every distinct fill/text/border color, run `color_sample.py` at a
representative interior point (avoid edges/anti-aliasing). Build a small
palette list up front and reuse the exact hex values — don't re-eyeball the
same color for different elements, or supposedly-matching elements will
drift apart visually.

## 4. Typo and wording policy

Transcribe text exactly as it appears, with one exception: correct
unambiguous typos (misspellings, obviously wrong particles/spacing in
Korean, duplicated words) — not stylistic or wording choices, only clear
errors. Keep a running list of what was corrected and report it in the
final summary so the user can see exactly what changed versus the source.
When genuinely unsure whether something is a typo or an intentional term
(e.g. an abbreviation, a gene/drug name, jargon), leave it as-is rather
than guessing.

## 5. Generate, render, diff, fix

1. Write the pptxgenjs script using the inventory as the spec — one shape/text call per inventory row.
2. `python scripts/rezip.py output.pptx` (pptxgenjs writes uncompressed).
3. Render to image using the pptx skill's conversion scripts:
   ```bash
   python /mnt/skills/public/pptx/scripts/office/soffice.py --headless --convert-to pdf output.pptx
   pdftoppm -jpeg -r 150 output.pdf rendered
   ```
4. `python scripts/diff_overlay.py source.png rendered-1.jpg --out-prefix qa/round1`
5. View both the side-by-side and the blended overlay. Check against the QA checklist in SKILL.md.
6. Fix the highest-impact issues first (missing elements, gross position/color mismatches, clipped crops), regenerate, re-diff.
7. Stop once the overlay shows no visible ghosting/doubling and the checklist passes — don't chase sub-pixel alignment or exact anti-aliasing match, that's not visible to a human viewer and not worth the iteration cost.
