# Decomposing diagram elements into pptxgenjs shapes

Every element in a diagram/infographic is almost always one of these primitives.
Identify which one before writing code — don't jump straight to code and
improvise per-element, or you'll miss things.

| Visual element | pptxgenjs mapping |
|---|---|
| Rounded box / card | `ROUNDED_RECTANGLE`, set `rectRadius` to match corner curvature (measure radius in px, convert to inches) |
| Plain box | `RECTANGLE` |
| Circle / icon badge | `OVAL` with equal w/h |
| Straight arrow (process flow) | `addShape(pres.shapes.LINE, ...)` with `line.endArrowType: "triangle"` (or `"arrow"`) |
| Chevron / arrow-shaped box (e.g. process step) | `CHEVRON` or `PENTAGON` shape |
| Curved/elbow connector | Use `BENT_CONNECTOR` shapes or approximate with two straight `LINE` segments meeting at a right angle — don't attempt freeform bezier paths in pptxgenjs, they render unreliably |
| Cylinder (database icon) | `CAN` shape |
| Diamond (decision node) | `DIAMOND` |
| Numbered step circle | `OVAL` + centered text box on top |
| Dashed border | `line: { dashType: "dash" }` |
| Drop shadow on card | `shadow: { type: "outer", ... }` — match direction/blur loosely, exact shadow matching isn't worth chasing |
| Gradient fill | `fill: { type: "gradient", ... }` if pptxgenjs version supports it; otherwise pick the dominant/average color as a flat fill and note the approximation |
| Simple icon (single-color glyph: checkmark, arrow, gear outline) | Redraw with basic shapes (lines, circles, freeform if needed) sized to match the original's icon footprint |
| Complex icon / logo / photo | Crop the exact region from the source image (`Image.crop` in Python/Pillow) and place as a picture (`slide.addImage`) rather than trying to redraw it — this preserves visual fidelity and is still "editable" in the sense that everything else stays as live shapes/text |
| Color bar / legend gradient strip | Crop from source as an image UNLESS the user needs it editable/re-colorable, in which case build it as a row of thin rectangle shapes each filled with a sampled color — check the crop isn't clipped at either end (a known past failure mode: color bars getting cut off) |
| Multi-panel figure (e.g. subpanels A/B/C in a scientific figure) | Crop each panel individually with enough margin to avoid cutting labels/axes, verify each crop's edges against the panel's actual boundary in the source before placing — a panel crop that clips a boundary is a common, very visible defect |

## Text

- Every text block gets its own `addText` call — don't merge visually separate labels into one text box, even if they're short, or alignment/wrapping will drift from the original.
- Match alignment (`align`, `valign`) to what's visually apparent: centered labels inside shapes need `valign: "middle"`.
- Match weight/style (`bold`, `italic`) — infographics often use bold for headers/numbers and regular for body/captions; this contrast is usually load-bearing for the design and easy to miss if you're only matching color and position.
- Font size: measure the cap-height of the source text in pixels, convert using the same px→inch scale factor as everything else, then pick the closest standard point size (don't chase a fractional point size — round to the nearest 1-2pt).
- Font family: match to the closest **safe-list font** (Arial, Calibri, Cambria, Times New Roman) unless the user explicitly wants an exact font match. Note any substitution made.

## Arrows and connectors specifically

Arrows are the most common source of visible misalignment because both endpoints
must land correctly, not just the midpoint. For each arrow:
1. Read the pixel coordinates of both endpoints off the gridded image.
2. Convert both to inches with the scale factor.
3. Set the line's `x`, `y`, `w`, `h` from the bounding box of the two points, and use `flipV`/`flipH` as needed to get the direction right — don't just eyeball a diagonal line's box.
