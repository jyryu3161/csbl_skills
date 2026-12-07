"""국가사업보고서형 무여백 Exact-Fit 도식 공용 컴포넌트 라이브러리 (v1.2 / Exact-Fit v3.2).

사방 외곽 여백 0.0 mm(L/T/R/B = 0/0/0/0 px, BBoxFill >= 99.5%)와
우측 강조 테두리 0.0 px 절삭 방지(X_CARD_R = 149.75 mm)를 내장한 공용 도형 10종을 제공한다.

사용 예:
    from figkit import Fig, load_tokens
    from components import (
        W, X0, CW, EXACT_FIT_TOKENS,
        draw_banner, draw_goal, draw_row_label, draw_down_cue,
        draw_bridge, draw_header_card, draw_accent_card,
        draw_timeline, draw_chevron_row, draw_feedback_loop, check_exact_fit,
    )
    f = Fig(W, 103.2, "figure_name", tokens=load_tokens(EXACT_FIT_TOKENS))
"""
from __future__ import annotations

import os
import re
from pathlib import Path

from figkit import Fig, PT
import icons_bio

KIT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXACT_FIT_TOKENS = os.path.join(KIT_DIR, "tokens", "style_exact_fit.json")

W = 150.0             # 마스터 폭 (A4 좌우 30 mm 여백 본문 폭과 1:1 일치)
X_L = 0.0             # 좌측 외곽 여백 0.0 mm (리본·라벨 기둥·결론 띠 밀착)
X_R = 150.0           # 우측 외곽 여백 0.0 mm (리본·결론 띠 밀착)
X_CARD_R = 149.75     # 외곽선(stroke 최대 0.45 mm) 카드 우측 끝 (0.0 px 반픽셀 절삭 방지)
INNER_W = W           # 150.0 mm
LABEL_W = 10.0        # 좌측 세로 행 라벨 기둥 폭
GAP = 2.0             # 행 간 기본 여백
X0 = LABEL_W + 1.8    # 11.8 mm (본문 카드 좌측 시작)
CW = X_CARD_R - X0    # 137.95 mm (본문 카드 유효 폭)
BADGE = "panel"


def draw_banner(f: Fig, tag: str, title: str, y: float = 0.0, h: float = 9.2) -> float:
    """상단 전폭 리본(y=0.0) + 좌측 흰 알약 태그 + 10.6 pt Extrabold 한 줄 결론 제목."""
    f.ribbon(0.0, y, W, h, id="banner")
    tag_w = f.measure(tag, "chip") + 6.0
    tx0 = 3.8
    f.rect(tx0, y + (h - 5.9) / 2, tag_w, 5.9, fill="white", r=2.95, id="banner_tag", kind="pill")
    f.text(tx0 + tag_w / 2, y + h / 2, tag, "chip", "middle", box="banner_tag")
    rem_x0 = tx0 + tag_w
    rem_cx = rem_x0 + (W - 2.4 - rem_x0) / 2
    f.text(rem_cx, y + h / 2, title, "banner", "middle", box="banner")
    return y + h


def draw_goal(f: Fig, y: float, tag: str, title: str, h: float = 9.8) -> float:
    """하단 전폭 결론 띠(y_end=H) + 좌측 흰 알약 태그 + 종합 메시지."""
    gid = f.rect(0.0, y, W, h, fill=("grad", "goal"), r=1.8, id="goal", kind="goal_bar")
    gt_w = f.measure(tag, "chip") + 6.0
    tx0 = 3.0
    f.rect(tx0, y + (h - 5.9) / 2, gt_w, 5.9, fill="white", r=2.95, id="goal_tag", kind="pill", parent=gid)
    f.text(tx0 + gt_w / 2, y + h / 2, tag, "chip", "middle", box="goal_tag")
    rem_x0 = tx0 + gt_w
    rem_cx = rem_x0 + (W - 1.6 - rem_x0) / 2
    f.text(rem_cx, y + h / 2, title, "goal", "middle", box=gid)
    return y + h


def draw_row_label(f: Fig, y: float, h: float, text: str, key: str) -> str:
    """좌측 x=0.0 슬레이트 세로 행 라벨 기둥(2~4자)."""
    sid = f.rect(0.0, y, LABEL_W, h, fill=("grad", "label", True), r=1.8, id=f"label_{key}", kind="label")
    f.vtext(LABEL_W / 2, y + h / 2, text, "row_label", box=sid)
    return sid


def draw_down_cue(f: Fig, y: float, cx: float | None = None, w: float = 5.6, h: float = 2.0) -> str:
    """행 간 수직 흐름을 유도하는 연한 회청 하향 삼각형."""
    cx = cx if cx is not None else (X0 + CW / 2)
    return f.path(
        f"M{cx - w / 2:.2f} {y - h * 0.45:.2f} L{cx + w / 2:.2f} {y - h * 0.45:.2f} L{cx:.2f} {y + h * 0.55:.2f} Z",
        (cx - w / 2, y - h * 0.45, cx + w / 2, y + h * 0.55),
        fill="line",
        kind="cue",
    )


def draw_bridge(f: Fig, y: float, text: str, id: str = "bridge") -> str:
    """행 사이 공통 원칙·연계 알약 띠."""
    bw = f.measure(text, "body_bold") + 6.2
    brid = f.rect(X0 + (CW - bw) / 2, y - 2.35, bw, 4.7, fill="white", stroke="sky", sw=0.35, r=2.35, id=id, kind="bridge")
    f.text(X0 + CW / 2, y, text, "body_bold", "middle", box=brid, color="navy")
    return brid


def draw_header_card(
    f: Fig,
    x: float,
    y: float,
    w: float,
    h: float,
    head: str,
    head_fill=("grad", "card_navy"),
    head_h: float = 6.0,
    id: str | None = None,
    kind: str = "box",
    parent: str | None = None,
) -> tuple[str, float]:
    """상단 둥근 색 헤더 띠 + 흰 본문 카드."""
    cid = f.rect(x, y, w, h, fill="white", stroke="line", r=1.6, id=id, kind=kind, parent=parent)
    r = 1.6
    d = (
        f"M{x:.3f} {y + head_h:.3f} L{x:.3f} {y + r:.3f} "
        f"Q{x:.3f} {y:.3f} {x + r:.3f} {y:.3f} "
        f"L{x + w - r:.3f} {y:.3f} Q{x + w:.3f} {y:.3f} {x + w:.3f} {y + r:.3f} "
        f"L{x + w:.3f} {y + head_h:.3f} Z"
    )
    hid = f.path(d, (x, y, x + w, y + head_h), fill=head_fill, kind="header", parent=cid)
    f.text(x + w / 2, y + head_h / 2, head, "card_header", "middle", box=hid)
    return cid, y + head_h


def draw_accent_card(
    f: Fig,
    x: float,
    y: float,
    w: float,
    h: float,
    grad_key: str | None,
    icon_name: str,
    field: str,
    field_color: str,
    title_lines: list[str],
    desc_lines: list[str],
    fill: str = "white",
    stroke: str = "line",
    id: str | None = None,
    kind: str = "box",
    parent: str | None = None,
    icon_size: float = 7.8,
    sw: float | None = None,
    bar_fill=None,
    field_pill_stroke: str | None = None,
    right_chips: list[tuple[str, str, str]] | None = None,
    icon_mod=icons_bio,
) -> str:
    """왼쪽 2.0 mm 색 막대 + 원 배지 아이콘 + 분야 꼬리표 + 굵은 제목 + 설명 (+ 선택적 우측 칩)."""
    bid = f.rect(x, y, w, h, fill=fill, stroke=stroke, sw=sw, r=1.6, id=id, kind=kind, parent=parent)
    r = 1.6
    bw = 2.0
    d = (
        f"M{x + bw:.3f} {y:.3f} L{x + r:.3f} {y:.3f} "
        f"Q{x:.3f} {y:.3f} {x:.3f} {y + r:.3f} "
        f"L{x:.3f} {y + h - r:.3f} Q{x:.3f} {y + h:.3f} {x + r:.3f} {y + h:.3f} "
        f"L{x + bw:.3f} {y + h:.3f} Z"
    )
    bf = bar_fill if bar_fill is not None else ("grad", grad_key, True)
    f.path(d, (x, y, x + bw, y + h), fill=bf, kind="accent_bar", parent=bid)

    icon_y = y + 2.0
    if icon_mod is icons_bio:
        icon_mod.place(f, icon_name, x + 3.0, icon_y, icon_size, parent=bid, badge=BADGE)
    else:
        icon_mod.place(f, icon_name, x + 3.0, icon_y, icon_size, parent=bid)
    tx = x + 3.0 + icon_size + 1.4
    lh_t = 8.6 * PT * 1.18
    if len(title_lines) == 1:
        ic_cy = icon_y + icon_size / 2
        if field_pill_stroke:
            pw = f.measure(field, "body_bold") + 4.0
            ph = 3.9
            pp = f.rect(tx, ic_cy - 3.8, pw, ph, fill="white", stroke=field_pill_stroke, sw=0.32, r=1.95, kind="pill", parent=bid)
            f.text(tx + pw / 2, ic_cy - 1.85, field, "body_bold", "middle", box=pp, color="navy")
            f.text(tx, ic_cy + 2.35, title_lines[0], "card_title", "start", box=bid)
        else:
            f.text(tx, ic_cy - 1.8, field, "body_bold", "start", box=bid, color=field_color)
            f.text(tx, ic_cy + 1.85, title_lines[0], "card_title", "start", box=bid)
        desc_y = icon_y + icon_size + 1.5
    else:
        f.text(tx, y + 3.8, field, "body_bold", "start", box=bid, color=field_color)
        t_start = y + 6.0
        for k, tln in enumerate(title_lines):
            f.text(tx, t_start + lh_t * (k + 0.5), tln, "card_title", "start", box=bid)
        desc_y = max(icon_y + icon_size + 1.5, t_start + lh_t * len(title_lines) + 1.2)

    if len(desc_lines) == 1:
        rem_top = desc_y - 0.5
        rem_cy = (rem_top + (y + h - 0.6)) / 2
        f.text(x + 3.2, rem_cy, desc_lines[0], "body", "start", box=bid)
    else:
        f.para(x + 3.2, desc_y, desc_lines, "body", anchor="start", box=bid, leading=1.24)

    if right_chips:
        chip_w = max(f.measure(c[0], "body_bold") for c in right_chips) + 4.4
        chip_h = 4.5
        chip_gap = 1.5
        cx_r = x + w - chip_w - 2.0
        tot_ch = len(right_chips) * chip_h + (len(right_chips) - 1) * chip_gap
        cy0 = y + (h - tot_ch) / 2
        for k, (clbl, cbg, cst) in enumerate(right_chips):
            cy_k = cy0 + k * (chip_h + chip_gap)
            cp = f.rect(cx_r, cy_k, chip_w, chip_h, fill=cbg, stroke=cst, sw=0.32, r=2.25, kind="pill", parent=bid)
            f.text(cx_r + chip_w / 2, cy_k + chip_h / 2, clbl, "body_bold", "middle", box=cp, color="navy")
    return bid


def draw_timeline(f: Fig, y: float, h: float, items: list[dict], panel_id: str = "tl_bg") -> str:
    """수평 타임라인 축·노드·단계 카드(normal / formative 점선 / highlight 청색 채움 지원)."""
    f.rect(X0, y, CW, h, fill="panel_alt", r=1.6, id=panel_id, kind="panel")
    line_y = y + 6.8
    f.arrow([(X0 + 2.4, line_y), (X_CARD_R - 1.4, line_y)], color="sky", sw=0.7, head=2.0, parent=panel_id)
    n = len(items)
    slot = (CW - 4.0) / n
    chip_w = slot - 1.5
    chip_y = y + 9.2
    chip_h = h - 10.4
    lh = 7.6 * PT * 1.22
    for i, ev in enumerate(items):
        cx = X0 + 2.0 + slot * (i + 0.5)
        mode = ev.get("mode", "normal")
        top_col = "navy" if mode == "highlight" else ("teal" if mode == "formative" else "blue")
        f.text(cx, y + 3.2, ev["top"], "year", "middle", box=panel_id, color=top_col)
        if mode == "highlight":
            f.circle(cx, line_y, 1.4, fill="navy", stroke="blue", sw=0.5, parent=panel_id)
            chip_id = f.rect(cx - chip_w / 2, chip_y, chip_w, chip_h, fill=("grad", "card_blue"), stroke=None, r=1.4, id=f"{panel_id}_c{i}", kind="tl_chip", parent=panel_id)
        elif mode == "formative":
            f.circle(cx, line_y, 1.4, fill="teal_light", stroke="teal", sw=0.5, parent=panel_id)
            chip_id = f.rect(cx - chip_w / 2, chip_y, chip_w, chip_h, fill="white", stroke="teal", sw=0.40, dash="1.4 1.0", r=1.4, id=f"{panel_id}_c{i}", kind="tl_chip", parent=panel_id)
        else:
            f.circle(cx, line_y, 1.4, fill="white", stroke="blue", sw=0.5, parent=panel_id)
            chip_id = f.rect(cx - chip_w / 2, chip_y, chip_w, chip_h, fill="white", stroke="line", r=1.4, id=f"{panel_id}_c{i}", kind="tl_chip", parent=panel_id)

        lines = ev["lines"]
        top_y = chip_y + (chip_h - lh * len(lines)) / 2
        for k, ln in enumerate(lines):
            role = "body_bold" if k == 0 else "body"
            if mode == "highlight":
                col = "white"
            elif mode == "formative":
                col = "teal" if k == 0 else "text"
            else:
                col = "navy" if k == 0 else "text"
            f.text(cx, top_y + lh * (k + 0.5), ln, role, "middle", box=chip_id, color=col)
    return panel_id


def draw_chevron_row(
    f: Fig,
    x: float,
    y: float,
    total_w: float,
    h: float,
    steps: list[tuple[str, list[str], object]],
    gap: float = 1.4,
    tip: float = 2.6,
    parent: str | None = None,
) -> list[tuple[float, float]]:
    """순차 진행 화살 상자(chevron) 행 — 노치 광학 중앙 보정 적용."""
    n = len(steps)
    cw = (total_w - (n - 1) * gap) / n
    centers = []
    lh = 7.6 * PT * 1.22
    for i, (head, subs, fill) in enumerate(steps):
        sx = x + i * (cw + gap)
        notch = (i > 0)
        cid = f.chevron(sx, y, cw, h, fill=fill, tip=tip, notch=notch, id=f"chev_{int(y)}_{i}", parent=parent)
        tx = (sx + cw / 2 + tip * 0.38) if notch else (sx + (cw - tip * 0.45) / 2)
        if subs:
            head_y = y + (h - (3.4 + lh * len(subs))) / 2 + 1.6
            f.text(tx, head_y, head, "card_header", "middle", box=cid, color="white")
            sub_top = head_y + 2.3
            for k, sln in enumerate(subs):
                f.text(tx, sub_top + lh * (k + 0.5), sln, "body", "middle", box=cid, color="white")
        else:
            f.text(tx, y + h / 2, head, "card_header", "middle", box=cid, color="white")
        centers.append((tx, y + h))
    return centers


def draw_feedback_loop(
    f: Fig,
    x_from: float,
    x_to: float,
    y_top: float,
    y_ret: float,
    label: str,
    pill_id: str,
    parent: str | None = None,
) -> str:
    """하단 직교 순환 복귀 화살표 + 중앙 흰 알약."""
    lbl_w = f.measure(label, "body_bold") + 5.6
    mid_x = (x_from + x_to) / 2
    f.line(x_from, y_top + 0.4, x_from, y_ret, color="blue", sw=0.55, parent=parent)
    f.line(x_from, y_ret, mid_x + lbl_w / 2 + 0.4, y_ret, color="blue", sw=0.55, parent=parent)
    f.line(mid_x - lbl_w / 2 - 0.4, y_ret, x_to, y_ret, color="blue", sw=0.55, parent=parent)
    f.arrow([(x_to, y_ret), (x_to, y_top + 0.6)], color="blue", sw=0.55, head=1.5, parent=parent)
    pill = f.rect(mid_x - lbl_w / 2, y_ret - 2.2, lbl_w, 4.4, fill="white", stroke="sky", sw=0.32, r=2.2, id=pill_id, kind="pill", parent=parent)
    f.text(mid_x, y_ret, label, "body_bold", "middle", box=pill, color="navy")
    return pill


def check_exact_fit(png_path: str | Path, svg_path: str | Path | None = None, master_w: float = W) -> dict:
    """PNG 사방 외곽 여백(px)·BBoxFill(%)·SVG 강조 테두리 우측 끝(mm)을 실측 검증."""
    import numpy as np
    from PIL import Image

    im = np.array(Image.open(png_path).convert("RGB"))
    ys, xs = np.where((im < 252).any(axis=2))
    h, w = im.shape[:2]
    L, T, R, B = int(xs.min()), int(ys.min()), int(w - 1 - xs.max()), int(h - 1 - ys.max())
    fill = round((xs.max() - xs.min() + 1) * (ys.max() - ys.min() + 1) / (w * h) * 100.0, 2)
    max_x2 = 0.0
    if svg_path and Path(svg_path).exists():
        svg_t = Path(svg_path).read_text(encoding="utf-8")
        for m in re.finditer(r'<rect [^>]*x="([0-9.]+)"[^>]*width="([0-9.]+)"[^>]*stroke-width="([0-9.]+)"', svg_t):
            if float(m.group(1)) > 5.0:
                max_x2 = max(max_x2, float(m.group(1)) + float(m.group(2)) + float(m.group(3)) / 2.0)
    passed = (max(L, T, R, B) <= 2) and (fill >= 99.5) and (max_x2 <= master_w + 1e-6)
    return {
        "passed": passed,
        "margins_px": {"L": L, "T": T, "R": R, "B": B},
        "bbox_fill_pct": fill,
        "max_card_stroke_x2_mm": round(max_x2, 3),
    }
