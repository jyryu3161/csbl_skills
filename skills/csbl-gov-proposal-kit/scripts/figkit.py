#!/usr/bin/env python3
"""figkit — 국가사업 사업계획서형 도식을 SVG로 조판하는 작은 라이브러리.

좌표 단위는 mm(viewBox = mm), 글자 크기는 pt. 글자는 폰트 메트릭으로 폭을 재서 배치하고,
모든 글자·도형을 layout.json 에 기록해 fig_audit.py 가 겹침·넘침·서식 일관성을 채점한다.

산출물 (save):
  <name>.svg          글자가 살아 있는 편집용 SVG (사용 글자만 부분 임베드한 NanumSquare_ac 포함)
  <name>_outline.svg  글자를 윤곽선으로 바꾼 배포용 SVG (어느 프로그램에서도 같은 모양)
  <name>.png          Chrome headless 렌더 (outline SVG 기준)
  <name>.layout.json  감사용 배치 기록
"""
from __future__ import annotations

import base64
import io
import json
import os
import re
from html import escape

from fontTools import subset as ft_subset
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

PT = 0.3527777778  # mm per pt
KIT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_TOKENS = os.path.join(KIT_DIR, "tokens", "style.json")
WEIGHT_CSS = {"regular": 400, "bold": 700, "extrabold": 800}


def load_tokens(path: str | None = None) -> dict:
    with open(path or DEFAULT_TOKENS, encoding="utf-8") as f:
        return json.load(f)


def _resolve_font(cands: list[str], env: str) -> str:
    if os.environ.get(env):
        return os.environ[env]
    for c in cands:
        p = os.path.expanduser(c)
        if os.path.exists(p):
            return p
    raise FileNotFoundError(f"font not found ({env}); tried {cands}")


class FontSet:
    """weight -> TTFont, 폭 측정과 윤곽선 추출."""

    def __init__(self, tokens: dict):
        files = tokens["font"]["files"]
        self.paths, self.fonts, self.cmaps, self.gsets, self.upem, self.vc = {}, {}, {}, {}, {}, {}
        for w in ("regular", "bold", "extrabold"):
            p = _resolve_font(files[w], f"GOVKIT_FONT_{w.upper()}")
            f = TTFont(p)
            self.paths[w], self.fonts[w] = p, f
            self.cmaps[w] = f.getBestCmap()
            self.gsets[w] = f.getGlyphSet()
            self.upem[w] = f["head"].unitsPerEm
            bp = BoundsPen(self.gsets[w])
            self.gsets[w][self.cmaps[w][ord("한")]].draw(bp)
            ymin, ymax = bp.bounds[1], bp.bounds[3]
            self.vc[w] = (ymin + ymax) / 2 / self.upem[w]  # 한글 시각 중심(기준선 위 비율)
        self.missing: set[str] = set()

    def _glyph(self, ch: str, w: str) -> str:
        g = self.cmaps[w].get(ord(ch))
        if g is None:
            self.missing.add(ch)
            g = self.cmaps[w].get(ord(" "))
        return g

    def width(self, s: str, w: str, pt: float) -> float:
        hm = self.fonts[w]["hmtx"]
        units = sum(hm[self._glyph(c, w)][0] for c in s)
        return units / self.upem[w] * pt * PT

    def outline(self, s: str, w: str, pt: float, x: float, baseline: float) -> str:
        size = pt * PT
        k = size / self.upem[w]
        hm = self.fonts[w]["hmtx"]
        d, cx = [], x
        for c in s:
            g = self._glyph(c, w)
            if c.strip():
                pen = SVGPathPen(self.gsets[w])
                tp = TransformPen(pen, (k, 0, 0, -k, cx, baseline))
                self.gsets[w][g].draw(tp)
                cmd = pen.getCommands()
                if cmd:
                    d.append(cmd)
            cx += hm[g][0] * k
        return " ".join(d)

    def subset_woff2_b64(self, w: str, chars: set[str]) -> str:
        opts = ft_subset.Options()
        opts.flavor = "woff2"
        opts.layout_features = []
        opts.name_IDs = ["*"]
        f = TTFont(self.paths[w])
        sub = ft_subset.Subsetter(options=opts)
        sub.populate(text="".join(sorted(chars | {" "})))
        sub.subset(f)
        buf = io.BytesIO()
        f.flavor = "woff2"
        f.save(buf)
        return base64.b64encode(buf.getvalue()).decode("ascii")


def _fmt(v: float) -> str:
    return f"{v:.3f}".rstrip("0").rstrip(".")


class Fig:
    def __init__(self, w_mm: float, h_mm: float, name: str = "figure", tokens: dict | None = None):
        self.w, self.h, self.name = w_mm, h_mm, name
        self.T = tokens or load_tokens()
        self.F = FontSet(self.T)
        self.P = self.T["palette"]
        self.TY = self.T["typography"]
        self.G = self.T["geometry"]
        self.defs: list[str] = []
        self.items: list[dict] = []  # z-order 순서의 도형·글자
        self.shapes: dict[str, dict] = {}
        self.texts: list[dict] = []
        self._grad: dict[tuple, str] = {}
        self._n = 0
        self.used_chars = {k: set() for k in WEIGHT_CSS}

    # ── 공통 ────────────────────────────────────────────────────────────────
    def _uid(self, prefix: str) -> str:
        self._n += 1
        return f"{prefix}{self._n}"

    def c(self, color: str | None) -> str | None:
        if color is None or color == "none":
            return color
        return self.P.get(color, color)

    def grad(self, key, vertical: bool = False) -> str:
        cols = self.T["gradients"][key] if isinstance(key, str) else list(key)
        cols = [self.c(x) for x in cols]
        k = (tuple(cols), vertical)
        if k not in self._grad:
            gid = self._uid("g")
            x2, y2 = ("0", "1") if vertical else ("1", "0")
            stops = "".join(
                f'<stop offset="{i / (len(cols) - 1):.2f}" stop-color="{col}"/>' for i, col in enumerate(cols))
            self.defs.append(f'<linearGradient id="{gid}" x1="0" y1="0" x2="{x2}" y2="{y2}">{stops}</linearGradient>')
            self._grad[k] = gid
        return f"url(#{self._grad[k]})"

    def _fill_attr(self, fill) -> tuple[str, list[str]]:
        """fill 값(팔레트 키, hex, ('grad', key[, vertical]))을 SVG 속성과 감사용 색 목록으로."""
        if isinstance(fill, tuple) and fill and fill[0] == "grad":
            key = fill[1]
            cols = self.T["gradients"][key] if isinstance(key, str) else list(key)
            return self.grad(key, len(fill) > 2 and fill[2]), [self.c(x) for x in cols]
        col = self.c(fill) if fill else "none"
        return col, ([col] if col not in (None, "none") else [])

    def _shape(self, sid, kind, bbox, fills, stroke, svg, parent=None):
        sid = sid or self._uid("s")
        rec = {"id": sid, "kind": kind, "bbox": [round(v, 3) for v in bbox],
               "fills": fills, "stroke": stroke, "parent": parent}
        self.shapes[sid] = rec
        self.items.append({"type": "shape", "svg": svg.replace("__ID__", sid)})
        return sid

    # ── 도형 ────────────────────────────────────────────────────────────────
    def rect(self, x, y, w, h, fill="white", stroke=None, sw=None, r=None, id=None, dash=None,
             kind="box", parent=None, opacity=None):
        r = self.G["corner_mm"] if r is None else r
        sw = self.G["stroke_mm"] if sw is None else sw
        f, fills = self._fill_attr(fill)
        st = self.c(stroke)
        attrs = f'x="{_fmt(x)}" y="{_fmt(y)}" width="{_fmt(w)}" height="{_fmt(h)}" rx="{_fmt(r)}" fill="{f}"'
        if st:
            attrs += f' stroke="{st}" stroke-width="{_fmt(sw)}"'
            if dash:
                attrs += f' stroke-dasharray="{dash}"'
        if opacity is not None:
            attrs += f' opacity="{opacity}"'
        return self._shape(id, kind, (x, y, x + w, y + h), fills, st, f'<rect id="__ID__" {attrs}/>', parent)

    def path(self, d, bbox, fill="none", stroke=None, sw=None, id=None, kind="path", parent=None,
             linecap="round", linejoin="round", dash=None):
        f, fills = self._fill_attr(fill)
        st = self.c(stroke)
        sw = self.G["stroke_mm"] if sw is None else sw
        attrs = f'd="{d}" fill="{f}"'
        if st:
            attrs += (f' stroke="{st}" stroke-width="{_fmt(sw)}" stroke-linecap="{linecap}"'
                      f' stroke-linejoin="{linejoin}"')
            if dash:
                attrs += f' stroke-dasharray="{dash}"'
        return self._shape(id, kind, bbox, fills, st, f'<path id="__ID__" {attrs}/>', parent)

    def circle(self, cx, cy, r, fill="white", stroke=None, sw=None, id=None, kind="circle", parent=None):
        f, fills = self._fill_attr(fill)
        st = self.c(stroke)
        sw = self.G["stroke_mm"] if sw is None else sw
        attrs = f'cx="{_fmt(cx)}" cy="{_fmt(cy)}" r="{_fmt(r)}" fill="{f}"'
        if st:
            attrs += f' stroke="{st}" stroke-width="{_fmt(sw)}"'
        return self._shape(id, kind, (cx - r, cy - r, cx + r, cy + r), fills, st,
                           f'<circle id="__ID__" {attrs}/>', parent)

    def line(self, x1, y1, x2, y2, color="line", sw=None, dash=None, id=None, parent=None):
        d = f"M{_fmt(x1)} {_fmt(y1)} L{_fmt(x2)} {_fmt(y2)}"
        bbox = (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
        return self.path(d, bbox, stroke=color, sw=sw, id=id, kind="line", parent=parent, dash=dash)

    def arrow(self, pts, color="blue", sw=0.6, head=1.8, id=None, parent=None, double=False):
        """꺾은선 화살표. pts=[(x,y),...] 마지막 점에 삼각 머리."""
        col = self.c(color)

        def head_at(p, q):
            import math
            ang = math.atan2(q[1] - p[1], q[0] - p[0])
            hx, hy = q
            a1 = (hx - head * math.cos(ang - 0.5), hy - head * math.sin(ang - 0.5))
            a2 = (hx - head * math.cos(ang + 0.5), hy - head * math.sin(ang + 0.5))
            bx, by = hx - head * 0.8 * math.cos(ang), hy - head * 0.8 * math.sin(ang)
            return (f'<path d="M{_fmt(hx)} {_fmt(hy)} L{_fmt(a1[0])} {_fmt(a1[1])} '
                    f'L{_fmt(a2[0])} {_fmt(a2[1])} Z" fill="{col}"/>'), (bx, by)

        h1, end = head_at(pts[-2], pts[-1])
        body = list(pts[:-1]) + [end]
        h0 = ""
        if double:
            h0, start = head_at(pts[1], pts[0])
            body[0] = start
        d = "M" + " L".join(f"{_fmt(x)} {_fmt(y)}" for x, y in body)
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        svg = (f'<g id="__ID__"><path d="{d}" fill="none" stroke="{col}" stroke-width="{_fmt(sw)}" '
               f'stroke-linecap="round" stroke-linejoin="round"/>{h1}{h0}</g>')
        return self._shape(id, "arrow", (min(xs), min(ys), max(xs), max(ys)), [col], col, svg, parent)

    def ribbon(self, x, y, w, h, fill=("grad", "banner"), tip=2.6, id=None):
        """양 끝이 화살촉 모양인 제목 리본(참고 양식 사업개요도 상단 띠)."""
        d = (f"M{_fmt(x)} {_fmt(y + h / 2)} L{_fmt(x + tip)} {_fmt(y)} L{_fmt(x + w - tip)} {_fmt(y)} "
             f"L{_fmt(x + w)} {_fmt(y + h / 2)} L{_fmt(x + w - tip)} {_fmt(y + h)} L{_fmt(x + tip)} {_fmt(y + h)} Z")
        return self.path(d, (x, y, x + w, y + h), fill=fill, id=id, kind="box")

    def chevron(self, x, y, w, h, fill, tip=2.0, notch=True, id=None, parent=None):
        """오른쪽으로 뾰족한 진행 화살 상자(타임라인·단계)."""
        n = tip if notch else 0
        d = (f"M{_fmt(x)} {_fmt(y)} L{_fmt(x + w - tip)} {_fmt(y)} L{_fmt(x + w)} {_fmt(y + h / 2)} "
             f"L{_fmt(x + w - tip)} {_fmt(y + h)} L{_fmt(x)} {_fmt(y + h)} L{_fmt(x + n)} {_fmt(y + h / 2)} Z")
        return self.path(d, (x, y, x + w, y + h), fill=fill, id=id, kind="box", parent=parent)

    def raw(self, svg: str, bbox, fills, kind="icon", id=None, parent=None):
        return self._shape(id, kind, bbox, fills, None, f'<g id="__ID__">{svg}</g>', parent)

    # ── 글자 ────────────────────────────────────────────────────────────────
    def style(self, role: str, **over) -> dict:
        st = dict(self.TY[role])
        st.update({k: v for k, v in over.items() if v is not None})
        return st

    def measure(self, s: str, role: str, **over) -> float:
        st = self.style(role, **over)
        return self.F.width(s, st["weight"], st["pt"])

    def text(self, x, y, s, role, anchor="start", box=None, color=None, weight=None, pt=None, id=None,
             italic=False):
        """y 는 글줄의 시각 중심선. anchor: start|middle|end. italic=True 는 12° 기울임(학명·라틴어용)."""
        st = self.style(role, color=color, weight=weight, pt=pt)
        w = self.F.width(s, st["weight"], st["pt"])
        size = st["pt"] * PT
        x0 = x - w / 2 if anchor == "middle" else (x - w if anchor == "end" else x)
        baseline = y + self.F.vc[st["weight"]] * size
        lean = 0.17 * size if italic else 0.0  # tan(12°)·글자 높이만큼 오른쪽 위가 기울어 나감
        bbox = (x0, y - 0.5 * size, x0 + w + lean, y + 0.5 * size)  # 한글 글자면 높이 ≈ 1em
        rec = {"id": id or self._uid("t"), "text": s, "role": role, "pt": st["pt"], "weight": st["weight"],
               "color": self.c(st["color"]), "bbox": [round(v, 3) for v in bbox], "box": box,
               "x": x0, "baseline": baseline, "size": size, "italic": bool(italic)}
        self.texts.append(rec)
        self.items.append({"type": "text", "rec": rec})
        self.used_chars[st["weight"]].update(s)
        return rec

    def wrap(self, s: str, role: str, max_w: float, **over) -> list[str]:
        """어절(공백) 단위 줄바꿈. 한 어절이 넘치면 글자 단위로 자른다."""
        st = self.style(role, **over)
        words, lines, cur = s.split(" "), [], ""
        for wd in words:
            trial = (cur + " " + wd).strip()
            if self.F.width(trial, st["weight"], st["pt"]) <= max_w:
                cur = trial
                continue
            if cur:
                lines.append(cur)
            cur = wd
            while self.F.width(cur, st["weight"], st["pt"]) > max_w:
                k = len(cur)
                while k > 1 and self.F.width(cur[:k], st["weight"], st["pt"]) > max_w:
                    k -= 1
                lines.append(cur[:k])
                cur = cur[k:]
        if cur:
            lines.append(cur)
        return lines

    def para(self, x, y_top, s, role, max_w=None, anchor="start", box=None, leading=1.32,
             color=None, weight=None, pt=None):
        """여러 줄 문단. s 가 list 면 그대로 줄로, str 이면 max_w 로 줄바꿈. 반환: (전체 bbox, 줄 수)."""
        st = self.style(role, color=color, weight=weight, pt=pt)
        lines = s if isinstance(s, list) else (self.wrap(s, role, max_w, color=color, weight=weight, pt=pt)
                                                if max_w else [s])
        lh = st["pt"] * PT * leading
        recs = [self.text(x, y_top + lh * (i + 0.5), ln, role, anchor, box, color, weight, pt)
                for i, ln in enumerate(lines)]
        x0 = min(r["bbox"][0] for r in recs)
        x1 = max(r["bbox"][2] for r in recs)
        return (x0, y_top, x1, y_top + lh * len(lines)), len(lines)

    def para_height(self, n_lines: int, role: str, leading=1.32, pt=None) -> float:
        p = pt or self.TY[role]["pt"]
        return p * PT * leading * n_lines

    def rich(self, x, y, parts, anchor="start", box=None):
        """한 줄 안에 역할이 다른 글자 조각을 잇는다. parts=[(글자, 역할, {덮어쓰기})...]"""
        widths = []
        for p in parts:
            over = p[2] if len(p) > 2 else {}
            widths.append(self.measure(p[0], p[1], **over))
        total = sum(widths)
        cx = x - total / 2 if anchor == "middle" else (x - total if anchor == "end" else x)
        out = []
        for p, wdt in zip(parts, widths):
            over = p[2] if len(p) > 2 else {}
            out.append(self.text(cx, y, p[0], p[1], "start", box, **over))
            cx += wdt
        return out, total

    def rich_md(self, x, y, s, role, anchor="start", box=None, color=None):
        """한 줄 글자에서 *기울임* 표기 구간만 기울여 쓴다(예: '오가노이드(*in vitro*)로')."""
        parts = []
        for k, seg in enumerate(s.split("*")):
            if seg:
                over = {"italic": True} if k % 2 else {}
                if color:
                    over["color"] = color
                parts.append((seg, role, over))
        return self.rich(x, y, parts, anchor, box)

    def vtext(self, cx, cy, s, role, box=None, gap=1.12, color=None):
        """세로 쌓기 라벨(한 글자씩). 공백은 반 칸."""
        st = self.style(role, color=color)
        size = st["pt"] * PT
        steps = [0.55 if ch == " " else 1.0 for ch in s]
        total = sum(steps) * size * gap
        y = cy - total / 2
        for ch, k in zip(s, steps):
            if ch != " ":
                self.text(cx, y + size * gap * 0.5, ch, role, "middle", box, color)
            y += size * gap * k

    # ── 저장 ────────────────────────────────────────────────────────────────
    def _text_svg(self, rec: dict, outline: bool) -> str:
        attrs = f'data-role="{rec["role"]}"'
        if outline:
            d = self.F.outline(rec["text"], rec["weight"], rec["pt"], rec["x"], rec["baseline"])
            skew = ""
            if rec.get("italic"):
                x, b = _fmt(rec["x"]), _fmt(rec["baseline"])
                skew = f' transform="translate({x} {b}) skewX(-12) translate(-{x} -{b})"'
            return f'<g aria-label="{escape(rec["text"])}" {attrs}{skew}><path d="{d}" fill="{rec["color"]}"/></g>'
        fam = self.T["font"]["css_fallback"].replace("'", "&apos;")
        return (f'<text x="{_fmt(rec["x"])}" y="{_fmt(rec["baseline"])}" font-family="{fam}" '
                f'font-size="{_fmt(rec["size"])}" font-weight="{WEIGHT_CSS[rec["weight"]]}" '
                + ('font-style="oblique" ' if rec.get("italic") else "") +
                f'fill="{rec["color"]}" {attrs}>{escape(rec["text"])}</text>')

    def to_svg(self, outline: bool = False) -> str:
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {_fmt(self.w)} {_fmt(self.h)}" '
                f'width="{_fmt(self.w)}mm" height="{_fmt(self.h)}mm">')
        style = ""
        if not outline:
            faces = []
            fam = self.T["font"]["family"]
            for wname, chars in self.used_chars.items():
                if chars:
                    b64 = self.F.subset_woff2_b64(wname, chars)
                    faces.append(f"@font-face{{font-family:'{fam}';font-weight:{WEIGHT_CSS[wname]};"
                                 f"src:url(data:font/woff2;base64,{b64}) format('woff2');}}")
            style = ("<style>" + "".join(faces) +
                     "text{font-kerning:none;letter-spacing:0;white-space:pre}</style>")
        body = []
        for it in self.items:
            body.append(it["svg"] if it["type"] == "shape" else self._text_svg(it["rec"], outline))
        return (head + "<title>" + escape(self.name) + "</title>" + style +
                "<defs>" + "".join(self.defs) + "</defs>" +
                f'<rect x="0" y="0" width="{_fmt(self.w)}" height="{_fmt(self.h)}" fill="#FFFFFF"/>' +
                "\n".join(body) + "</svg>")

    def save(self, out_base: str, png: bool = True, px_per_mm: float | None = None) -> dict:
        os.makedirs(os.path.dirname(os.path.abspath(out_base)), exist_ok=True)
        paths = {"svg": out_base + ".svg", "outline": out_base + "_outline.svg",
                 "layout": out_base + ".layout.json", "png": out_base + ".png"}
        with open(paths["svg"], "w", encoding="utf-8") as f:
            f.write(self.to_svg(outline=False))
        with open(paths["outline"], "w", encoding="utf-8") as f:
            f.write(self.to_svg(outline=True))
        layout = {"name": self.name, "canvas_mm": [self.w, self.h], "tokens": self.T["name"],
                  "palette": self.P, "gradients": self.T.get("gradients", {}), "typography": self.TY, "geometry": self.G,
                  "min_pt_at_insert": self.T.get("min_pt_at_insert", 6.3),
                  "max_distinct_sizes": self.T.get("max_distinct_sizes", 6),
                  "missing_glyphs": sorted(self.F.missing),
                  "shapes": list(self.shapes.values()), "texts": self.texts}
        with open(paths["layout"], "w", encoding="utf-8") as f:
            json.dump(layout, f, ensure_ascii=False, indent=1)
        if png:
            from render import svg_to_png
            ppm = px_per_mm or self.G.get("png_px_per_mm", 14)
            svg_to_png(paths["outline"], paths["png"], int(round(self.w * ppm)), int(round(self.h * ppm)))
        return paths
