---
name: csbl-image-to-pptx
description: "Reconstructs a given image (infographic, flowchart, diagram, concept map, screenshot of a slide, or scientific figure) as a fully editable PowerPoint slide that matches it as closely as possible — matching exact positions, colors, fonts, shapes, and arrows rather than just producing a similar-looking slide from scratch. Use this whenever the user uploads or references an image and asks to recreate it, copy it, replicate it, reproduce it, or turn it into an editable pptx/slide — phrases like '이 그림이랑 똑같이', '이 이미지 pptx로 만들어줘', '이 다이어그램 재현해줘', '이 스크린샷 편집 가능하게', 'recreate this image as a slide', 'make this editable in PowerPoint'. This is distinct from general presentation creation (the pptx skill's design guidance) — here fidelity to the source image is the goal, not new visual design. Always use this instead of freehand pptxgenjs/python-pptx generation when a reference image needs to be matched, even if the user doesn't mention measurement or precision explicitly."
---

# Image → PPTX Replica

Reconstruct a source image as a native, editable PowerPoint slide that
matches it as closely as possible: same layout, same colors, same fonts
(closest safe match), same shapes and arrows — built from real shapes and
text boxes, not a screenshot pasted into a slide.

The core discipline here is **measure, don't eyeball**. Every visible
mismatch in this kind of task — a box in the wrong place, a color slightly
off, an arrow that doesn't quite connect — comes from skipping measurement
and guessing instead. The scripts in this skill exist to remove guessing
from positions and colors; use them rather than estimating from the image
description.

## Workflow

1. **Get the source image** and note its pixel dimensions (`PIL.Image.open(path).size`).
2. **Grid it** for coordinate reading:
   ```bash
   python scripts/grid_overlay.py source.png --step 100
   ```
   View the resulting gridded image and use it for every position you read — don't estimate from the ungridded original.
3. **Build a full element inventory** before writing any generation code. See `references/measurement_workflow.md` §2 for the table format. Every element gets a row: text blocks, boxes, arrows, icons, images. This step is what prevents dropped elements, which is the single biggest source of incomplete reconstructions.
4. **Sample colors** for every distinct fill/text/border color:
   ```bash
   python scripts/color_sample.py source.png 120,340 500,80
   ```
   Reuse the exact hex values across matching elements rather than re-eyeballing.
5. **Decide the editable-vs-image boundary** for each element using `references/shape_mapping.md`. Default policy (unless the user says otherwise): text, boxes, arrows, and simple icons become real pptxgenjs shapes/text; complex icons, logos, photos, and color-gradient bars become cropped image placements. This keeps the deliverable genuinely editable where it matters (the content) without wasting time trying to redraw things that only look right as pixels.
6. **Generate** the pptx with pptxgenjs, using a single px→inch scale factor derived from matching the slide canvas to the source's aspect ratio (`references/measurement_workflow.md` §1). One shape/text call per inventory row.
7. **Correct obvious typos only** while transcribing text — clear misspellings or spacing errors, not wording choices. Track every correction made; report the list to the user at the end. See `references/measurement_workflow.md` §4 for the exact policy and how to handle ambiguous cases (leave as-is).
8. **Render and diff against the source**:
   ```bash
   python /mnt/skills/public/pptx/scripts/rezip.py output.pptx   # if using pptxgenjs — it ships uncompressed
   python /mnt/skills/public/pptx/scripts/office/soffice.py --headless --convert-to pdf output.pptx
   pdftoppm -jpeg -r 150 output.pdf rendered
   python scripts/diff_overlay.py source.png rendered-1.jpg --out-prefix qa/round1
   ```
   View both the side-by-side and the blended overlay images.
9. **Fix and re-diff** using the QA checklist below, highest-impact issues first. Stop once the overlay shows no visible ghosting and the checklist passes — don't chase sub-pixel alignment.

## QA checklist (check every round)

These are drawn from patterns that actually show up as visible defects in this kind of reconstruction — check all of them, not just the ones that seem likely for this particular image:

- [ ] Every row in the element inventory is present in the render — nothing silently dropped
- [ ] No leftover debug/log/pipeline text on any slide (e.g. stray print-statement output, placeholder coordinates, script variable names) — a known failure mode when generation code has print/debug statements that accidentally get treated as content
- [ ] Cropped images (icons, panels, color bars, legends) are not clipped at their edges — the crop boundary matches the element's actual boundary in the source, with a small margin, not a boundary that cuts into the element itself
- [ ] Multi-panel figures: each panel's crop includes its full axis/label area, and panels align with each other the same way they do in the source
- [ ] Color bars/legends are not truncated at either end
- [ ] Arrow endpoints connect to the shapes they're supposed to connect to, not floating near them
- [ ] Text doesn't overflow its shape or get cut off
- [ ] Bold/regular contrast matches the source (don't lose emphasis that was load-bearing in the original design)
- [ ] Overlay diff shows no visible ghosting/doubling on major elements
- [ ] No unintended wording changes — only the tracked, reported typo fixes differ from the source text

## What "as close as possible" does NOT mean

- It doesn't mean pasting the whole image as one picture — the point is a genuinely editable slide.
- It doesn't mean chasing pixel-perfect anti-aliasing or exact non-safe-list fonts unless the user asks — note substitutions instead of silently guessing or silently ignoring them.
- It doesn't mean reproducing an image's own defects if they're clearly unintentional rendering artifacts of the source (e.g. a JPEG compression smear) — but it does mean reproducing everything that's part of the actual design, oddities included.

## Reference files

- `references/measurement_workflow.md` — scale factor derivation, inventory table format, typo policy, full generate→render→diff→fix loop
- `references/shape_mapping.md` — how to decompose specific diagram elements (rounded boxes, arrows, chevrons, icons, color bars, multi-panel figures) into pptxgenjs constructs

## Scripts

- `scripts/grid_overlay.py` — labeled coordinate grid overlay for reading pixel positions
- `scripts/color_sample.py` — exact hex color sampling at pixel coordinates
- `scripts/diff_overlay.py` — side-by-side and blended overlay comparison for QA rounds

This skill produces the shapes/text/layout; for the actual pptxgenjs syntax
(shape types, text options, gradients, connectors) and for output QA
mechanics (soffice conversion, thumbnailing), see the `pptx` skill —
use both together.

## Pre-Flight Scoping, Domain Research & Quality Gate (공통 프로토콜)

작업 착수 전 요청이 불명확하거나 핵심 조건이 빠져 있으면 바로 작성하지 말고 **1회의 간결한 사전 확인**을 수행한다(상세 규격: `docs/PREFLIGHT_PROTOCOL.md`, 통합 지휘: `csbl-workflow-orchestrator`):
1. **도메인 지식·최신 자료 조사**: 제공 원자료만 쓸지, 최신 문헌·규제(FDA/OECD/식약처·법안 계류 현황)·경쟁 기술을 사전 조사해 출처 기반 `facts.md`를 먼저 확정할지 확인한다.
2. **실행 엔진 선택**: 현재 툴 단독 실행(`single`) vs Claude·Codex·Gemini 3-LLM 동시 비교 후 Peer-2 우승안 선택(`csbl run --mode compare`).
3. **반복 라운드 & 목표 점수**: 1회 초안 vs 2–3라운드 자동 체크리스트 고도화(`csbl refine --max-rounds 3 --target 95.0`, `Auto High = 0`).
4. **템플릿 추출 & 저장소 진화**: 95점+ 달성 결과물·프롬프트를 `csbl distill`로 템플릿화하고, 재사용 가치가 높으면 `csbl evolve --skill csbl-image-to-pptx --from-template <dir> --apply`로 `csbl_skills`에 반영한다.
