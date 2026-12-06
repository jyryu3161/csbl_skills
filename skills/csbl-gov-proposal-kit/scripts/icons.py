"""국가사업형 평면 아이콘 (100×100 지역 좌표, 팔레트 색만 사용).

각 함수는 팔레트 dict P 를 받아 (svg 조각, 사용 색 목록)을 돌려준다.
Fig 에 넣을 때는 place(fig, name, x, y, size) 를 쓴다 → 도형으로 기록되어 감사 대상이 된다.
새 아이콘도 같은 규칙: 팔레트 색, 선 굵기 1.6~2.6(지역 단위), 둥근 끝, 글자 없음.
"""
from __future__ import annotations


def _mouse(P, dx=0, dy=0, body=None, line=None):
    b, l = body or P["line"], line or P["label_grey"]
    return (
        f'<g transform="translate({dx} {dy})">'
        f'<path d="M24 67 C10 71 6 82 14 87 C20 91 28 87 26 81" fill="none" stroke="{l}" stroke-width="2.6" stroke-linecap="round"/>'
        f'<ellipse cx="50" cy="65" rx="29" ry="18" fill="{b}" stroke="{l}" stroke-width="1.8"/>'
        f'<ellipse cx="38" cy="82" rx="5.5" ry="2.8" fill="{l}"/><ellipse cx="62" cy="82" rx="5.5" ry="2.8" fill="{l}"/>'
        f'<ellipse cx="76" cy="57" rx="17" ry="13" fill="{b}" stroke="{l}" stroke-width="1.8"/>'
        f'<circle cx="68" cy="43" r="9.5" fill="{b}" stroke="{l}" stroke-width="1.8"/>'
        f'<circle cx="68" cy="43" r="5.2" fill="{P["accent_light"]}"/>'
        f'<circle cx="82" cy="53" r="2.4" fill="{P["navy"]}"/>'
        f'<circle cx="92.5" cy="59" r="2.3" fill="{P["accent"]}"/>'
        f'<path d="M89 61 L98 58 M89 62.5 L98 64" stroke="{l}" stroke-width="1" stroke-linecap="round"/>'
        f'</g>'
    ), [b, l, P["accent_light"], P["navy"], P["accent"]]


def mouse(P):
    return _mouse(P)


def mice(P):
    back, _ = _mouse(P, dx=-14, dy=-12, body=P["panel"], line=P["line"])
    front, cols = _mouse(P, dx=4, dy=4)
    return f'<g transform="translate(8 6) scale(0.86)">{back}{front}</g>', cols + [P["panel"]]


def person(P, color=None):
    c = color or P["sky"]
    return (f'<circle cx="50" cy="27" r="14" fill="{c}"/>'
            f'<path d="M24 92 C24 63 36 50 50 50 C64 50 76 63 76 92 Z" fill="{c}"/>'), [c]


def people(P):
    side = P["sky"]
    mid = P["blue"]
    return (f'<g transform="translate(-20 14) scale(0.72)"><circle cx="50" cy="27" r="14" fill="{side}"/>'
            f'<path d="M24 92 C24 63 36 50 50 50 C64 50 76 63 76 92 Z" fill="{side}"/></g>'
            f'<g transform="translate(48 14) scale(0.72)"><circle cx="50" cy="27" r="14" fill="{side}"/>'
            f'<path d="M24 92 C24 63 36 50 50 50 C64 50 76 63 76 92 Z" fill="{side}"/></g>'
            f'<g transform="translate(10 2) scale(0.8)"><circle cx="50" cy="27" r="15" fill="{mid}"/>'
            f'<path d="M22 94 C22 63 35 50 50 50 C65 50 78 63 78 94 Z" fill="{mid}"/></g>'), [side, mid]


def funnel(P):
    return (f'<path d="M8 12 L92 12 L82 34 L18 34 Z" fill="{P["sky"]}"/>'
            f'<path d="M21 39 L79 39 L70 58 L30 58 Z" fill="{P["blue"]}"/>'
            f'<path d="M33 63 L67 63 L60 79 L40 79 Z" fill="{P["navy"]}"/>'
            f'<rect x="43" y="84" width="14" height="10" rx="2.5" fill="{P["navy"]}"/>'), \
        [P["sky"], P["blue"], P["navy"]]


def document(P):
    return (f'<path d="M20 8 L62 8 L80 26 L80 92 L20 92 Z" fill="#FFFFFF" stroke="{P["blue"]}" stroke-width="3" stroke-linejoin="round"/>'
            f'<path d="M62 8 L62 26 L80 26" fill="{P["panel"]}" stroke="{P["blue"]}" stroke-width="3" stroke-linejoin="round"/>'
            f'<path d="M30 38 L70 38 M30 50 L70 50 M30 62 L54 62" stroke="{P["line"]}" stroke-width="4" stroke-linecap="round"/>'
            f'<circle cx="68" cy="76" r="15" fill="{P["navy"]}"/>'
            f'<path d="M61 76 L66.5 81.5 L76 71" fill="none" stroke="#FFFFFF" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>'), \
        ["#FFFFFF", P["blue"], P["panel"], P["line"], P["navy"]]


def globe(P):
    return (f'<circle cx="50" cy="50" r="38" fill="{P["panel"]}" stroke="{P["blue"]}" stroke-width="3"/>'
            f'<ellipse cx="50" cy="50" rx="16" ry="38" fill="none" stroke="{P["blue"]}" stroke-width="2.4"/>'
            f'<path d="M12 50 L88 50 M18 30 L82 30 M18 70 L82 70" stroke="{P["blue"]}" stroke-width="2.2"/>'), \
        [P["panel"], P["blue"]]


def organoid(P, bg=True):
    import math
    cells = []
    for i in range(10):
        a = i * 2 * math.pi / 10
        cx, cy = 50 + 24 * math.cos(a), 50 + 24 * math.sin(a)
        cells.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="9" fill="{P["teal"]}" stroke="#FFFFFF" stroke-width="1.4"/>'
                     f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="3" fill="#FFFFFF"/>')
    back = f'<circle cx="50" cy="50" r="40" fill="{P["teal_light"]}"/>' if bg else ""
    return (back + "".join(cells) +
            f'<circle cx="50" cy="50" r="12" fill="#FFFFFF" stroke="{P["teal"]}" stroke-width="1.6"/>'), \
        [P["teal_light"], P["teal"], "#FFFFFF"]


def chip(P):
    return (f'<rect x="6" y="26" width="88" height="48" rx="9" fill="{P["panel"]}" stroke="{P["blue"]}" stroke-width="2.6"/>'
            f'<rect x="16" y="36" width="68" height="11" rx="5.5" fill="{P["sky"]}"/>'
            f'<rect x="16" y="53" width="68" height="11" rx="5.5" fill="{P["teal"]}"/>'
            f'<path d="M18 50 L82 50" stroke="{P["label_grey"]}" stroke-width="1.6" stroke-dasharray="3 2.4"/>'
            f'<circle cx="16" cy="41.5" r="4" fill="{P["navy"]}"/><circle cx="84" cy="41.5" r="4" fill="{P["navy"]}"/>'
            f'<circle cx="16" cy="58.5" r="4" fill="{P["navy"]}"/><circle cx="84" cy="58.5" r="4" fill="{P["navy"]}"/>'), \
        [P["panel"], P["blue"], P["sky"], P["teal"], P["label_grey"], P["navy"]]


def ai(P):
    nodes = [(28, 32), (28, 54), (50, 26), (50, 43), (50, 60), (72, 43)]
    edges = [(0, 2), (0, 3), (0, 4), (1, 2), (1, 3), (1, 4), (2, 5), (3, 5), (4, 5)]
    e = "".join(f'<path d="M{nodes[a][0]} {nodes[a][1]} L{nodes[b][0]} {nodes[b][1]}" stroke="{P["sky"]}" stroke-width="1.8"/>'
                for a, b in edges)
    n = "".join(f'<circle cx="{x}" cy="{y}" r="5" fill="{P["teal"] if x == 72 else P["blue"]}" stroke="#FFFFFF" stroke-width="1.2"/>'
                for x, y in nodes)
    return (f'<rect x="8" y="12" width="84" height="60" rx="6" fill="{P["navy"]}"/>'
            f'<rect x="13" y="17" width="74" height="50" rx="3" fill="{P["panel"]}"/>' + e + n +
            f'<rect x="44" y="72" width="12" height="9" fill="{P["label_grey"]}"/>'
            f'<rect x="30" y="81" width="40" height="6" rx="3" fill="{P["label_grey"]}"/>'), \
        [P["navy"], P["panel"], P["sky"], P["blue"], P["teal"], "#FFFFFF", P["label_grey"]]


def shield(P):
    return (f'<path d="M50 6 L86 18 L86 46 C86 70 70 86 50 94 C30 86 14 70 14 46 L14 18 Z" fill="{P["blue"]}"/>'
            f'<path d="M50 14 L78 23.5 L78 46 C78 65 66 78 50 85 Z" fill="{P["sky"]}" opacity="0.55"/>'
            f'<path d="M33 50 L45 62 L68 38" fill="none" stroke="#FFFFFF" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'), \
        [P["blue"], P["sky"], "#FFFFFF"]


def not_equal(P):
    return (f'<path d="M20 40 L80 40 M20 60 L80 60" stroke="{P["accent"]}" stroke-width="8" stroke-linecap="round"/>'
            f'<path d="M64 18 L36 82" stroke="{P["accent"]}" stroke-width="8" stroke-linecap="round"/>'), [P["accent"]]




# ── 평면 아이콘 세트(배지 위에 올림): 2~3색 면, 가는 선 최소화, 주황·분홍 세부 없음 ──────────────
def _flat_mouse(P, dx=0, dy=0, k=1.0, body=None):
    b = body or P["label_grey"]
    return (f'<g transform="translate({dx} {dy}) scale({k})">'
            f'<path d="M22 66 C10 70 8 80 15 84" fill="none" stroke="{b}" stroke-width="4" stroke-linecap="round"/>'
            f'<ellipse cx="48" cy="64" rx="28" ry="17" fill="{b}"/>'
            f'<ellipse cx="74" cy="56" rx="16" ry="12.5" fill="{b}"/>'
            f'<circle cx="66" cy="42" r="9" fill="{b}"/><circle cx="66" cy="42" r="4.6" fill="{P["line"]}"/>'
            f'<circle cx="80" cy="53" r="2.6" fill="#FFFFFF"/>'
            f'</g>')


def mouse_flat(P):
    return _flat_mouse(P), [P["label_grey"], P["line"], "#FFFFFF"]


def mouse_to_person(P):
    """동물 결과 → 사람 외삽: 생쥐 → 화살표 → 사람."""
    m = _flat_mouse(P, dx=-4, dy=14, k=0.58)
    person = (f'<g transform="translate(56 12) scale(0.56)"><circle cx="50" cy="27" r="15" fill="{P["blue"]}"/>'
              f'<path d="M22 94 C22 63 35 50 50 50 C65 50 78 63 78 94 Z" fill="{P["blue"]}"/></g>')
    arrow = (f'<path d="M50 54 L63 54" stroke="{P["navy"]}" stroke-width="4" stroke-linecap="round"/>'
             f'<path d="M58 47.5 L65 54 L58 60.5" fill="none" stroke="{P["navy"]}" stroke-width="4" '
             f'stroke-linecap="round" stroke-linejoin="round"/>')
    return m + arrow + person, [P["label_grey"], P["line"], "#FFFFFF", P["navy"], P["blue"]]


def mice_group(P):
    """사용 동물 수: 생쥐 세 마리."""
    g = (_flat_mouse(P, dx=-2, dy=6, k=0.56) + _flat_mouse(P, dx=48, dy=6, k=0.56) +
         _flat_mouse(P, dx=24, dy=38, k=0.56, body=P["navy"]))
    return g, [P["label_grey"], P["line"], "#FFFFFF", P["navy"]]


def monitor_ai(P):
    nodes = [(30, 34), (30, 54), (50, 28), (50, 44), (50, 60), (70, 44)]
    edges = [(0, 2), (0, 3), (0, 4), (1, 2), (1, 3), (1, 4), (2, 5), (3, 5), (4, 5)]
    e = "".join(f'<path d="M{nodes[a][0]} {nodes[a][1]} L{nodes[b][0]} {nodes[b][1]}" stroke="{P["sky"]}" stroke-width="2"/>'
                for a, b in edges)
    n = "".join(f'<circle cx="{x}" cy="{y}" r="5.2" fill="{P["blue"] if x < 70 else P["navy"]}"/>' for x, y in nodes)
    return (f'<rect x="10" y="14" width="80" height="58" rx="7" fill="{P["navy"]}"/>'
            f'<rect x="15" y="19" width="70" height="48" rx="3.5" fill="#FFFFFF"/>' + e + n +
            f'<path d="M42 72 L58 72 L61 84 L39 84 Z" fill="{P["navy"]}"/>'), \
        [P["navy"], "#FFFFFF", P["sky"], P["blue"]]


def doc_check(P):
    return (f'<path d="M22 8 L62 8 L80 26 L80 92 L22 92 Z" fill="#FFFFFF"/>'
            f'<path d="M62 8 L62 26 L80 26 Z" fill="{P["line"]}"/>'
            f'<path d="M32 38 L70 38 M32 50 L70 50 M32 62 L54 62" stroke="{P["line"]}" stroke-width="5" stroke-linecap="round"/>'
            f'<circle cx="68" cy="76" r="16" fill="{P["navy"]}"/>'
            f'<path d="M60.5 76 L66 81.5 L76 70.5" fill="none" stroke="#FFFFFF" stroke-width="4.2" '
            f'stroke-linecap="round" stroke-linejoin="round"/>'), ["#FFFFFF", P["line"], P["navy"]]


ICONS = {"mouse": mouse, "mice": mice, "person": person, "people": people, "funnel": funnel,
         "document": document, "globe": globe, "organoid": organoid, "chip": chip, "ai": ai,
         "shield": shield, "not_equal": not_equal, "mouse_flat": mouse_flat, "mouse_to_person": mouse_to_person,
         "mice_group": mice_group, "monitor_ai": monitor_ai, "doc_check": doc_check}


def place(fig, name, x, y, size, parent=None, badge=None, **kw):
    """아이콘을 (x, y)에 size mm 정사각으로 놓는다. badge='panel'|'teal_light' 이면 같은 크기의 원 배지 위에
    아이콘을 70 %로 올린다(한 그림 안의 아이콘 양식 통일용)."""
    svg, cols = ICONS[name](fig.P, **kw)
    if badge:
        bg = fig.P[badge]
        svg = f'<circle cx="50" cy="50" r="49" fill="{bg}"/><g transform="translate(12 12) scale(0.76)">{svg}</g>'
        cols = [bg] + list(cols)
    s = size / 100.0
    return fig.raw(f'<g transform="translate({x:.3f} {y:.3f}) scale({s:.5f})">{svg}</g>',
                   (x, y, x + size, y + size), cols, kind="icon", parent=parent)
