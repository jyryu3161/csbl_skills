"""국가사업형 평면 아이콘 확장 세트 (100x100 지역 좌표, 토큰 팔레트 색만 사용).

csbl-gov-proposal-kit Exact-Fit v3.2 표준 준수: 팔레트 색, 선 굵기 2~7.5, 둥근 끝, 글자 없음.
AI 에이전트·생물정보학·보안·데이터·교육 도메인 전용 19종 평면 벡터 아이콘과 원형 파스텔 배지를 제공한다.
"""
from __future__ import annotations


def people(P):
    side, mid = P["sky"], P["blue"]
    return (
        f'<g transform="translate(-18 14) scale(0.72)"><circle cx="50" cy="27" r="14" fill="{side}"/>'
        f'<path d="M24 92 C24 63 36 50 50 50 C64 50 76 63 76 92 Z" fill="{side}"/></g>'
        f'<g transform="translate(46 14) scale(0.72)"><circle cx="50" cy="27" r="14" fill="{side}"/>'
        f'<path d="M24 92 C24 63 36 50 50 50 C64 50 76 63 76 92 Z" fill="{side}"/></g>'
        f'<g transform="translate(10 2) scale(0.8)"><circle cx="50" cy="27" r="15" fill="{mid}"/>'
        f'<path d="M22 94 C22 63 35 50 50 50 C65 50 78 63 78 94 Z" fill="{mid}"/></g>'
    ), [side, mid]


def person(P, color=None):
    c = color or P["navy"]
    return (
        f'<circle cx="50" cy="27" r="15" fill="{c}"/>'
        f'<path d="M22 90 C22 62 35 49 50 49 C65 49 78 62 78 90 Z" fill="{c}"/>'
    ), [c]


def shield(P, color=None):
    c = color or P["blue"]
    return (
        f'<path d="M50 8 L85 20 L85 48 C85 71 70 86 50 94 C30 86 15 71 15 48 L15 20 Z" fill="{c}"/>'
        f'<path d="M33 51 L45 63 L68 39" fill="none" stroke="#FFFFFF" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>'
    ), [c, "#FFFFFF"]


def shield_warn(P):
    return (
        f'<path d="M50 8 L85 20 L85 48 C85 71 70 86 50 94 C30 86 15 71 15 48 L15 20 Z" fill="{P["accent"]}"/>'
        f'<path d="M50 32 L50 56" stroke="#FFFFFF" stroke-width="7.5" stroke-linecap="round"/>'
        f'<circle cx="50" cy="70" r="4.5" fill="#FFFFFF"/>'
    ), [P["accent"], "#FFFFFF"]


def dna(P, color=None):
    c1 = color or P["teal"]
    c2 = P["blue"]
    return (
        f'<path d="M26 12 C26 34 74 36 74 50 C74 64 26 66 26 88" fill="none" stroke="{c1}" stroke-width="6.5" stroke-linecap="round"/>'
        f'<path d="M74 12 C74 34 26 36 26 50 C26 64 74 66 74 88" fill="none" stroke="{c2}" stroke-width="6.5" stroke-linecap="round"/>'
        f'<path d="M33 22 L67 22 M39 34 L61 34 M39 66 L61 66 M33 78 L67 78" stroke="{P["sky"]}" stroke-width="4" stroke-linecap="round"/>'
    ), [c1, c2, P["sky"]]


def terminal(P, color=None):
    c = color or P["navy"]
    return (
        f'<rect x="10" y="16" width="80" height="68" rx="9" fill="{c}"/>'
        f'<rect x="16" y="30" width="68" height="48" rx="4" fill="#FFFFFF"/>'
        f'<circle cx="22" cy="23" r="3" fill="{P["sky"]}"/><circle cx="32" cy="23" r="3" fill="{P["teal_light"]}"/>'
        f'<path d="M26 44 L40 54 L26 64" fill="none" stroke="{P["blue"]}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="M46 64 L68 64" stroke="{P["teal"]}" stroke-width="6" stroke-linecap="round"/>'
    ), [c, "#FFFFFF", P["sky"], P["teal_light"], P["blue"], P["teal"]]


def agent_loop(P, color=None):
    c = color or P["blue"]
    return (
        f'<path d="M76 46 A26 26 0 1 0 68 70" fill="none" stroke="{c}" stroke-width="7" stroke-linecap="round"/>'
        f'<path d="M70 28 L79 47 L60 44 Z" fill="{c}"/>'
        f'<circle cx="50" cy="50" r="11" fill="{P["teal"]}"/>'
        f'<circle cx="50" cy="50" r="4.5" fill="#FFFFFF"/>'
    ), [c, P["teal"], "#FFFFFF"]


def database(P, color=None):
    c = color or P["teal"]
    return (
        f'<path d="M20 26 L20 74 C20 82 33 88 50 88 C67 88 80 82 80 74 L80 26 Z" fill="{c}"/>'
        f'<ellipse cx="50" cy="26" rx="30" ry="11" fill="{P["sky"]}"/>'
        f'<path d="M20 44 C20 52 33 58 50 58 C67 58 80 52 80 44" fill="none" stroke="#FFFFFF" stroke-width="3.5"/>'
        f'<path d="M20 60 C20 68 33 74 50 74 C67 74 80 68 80 60" fill="none" stroke="#FFFFFF" stroke-width="3.5"/>'
    ), [c, P["sky"], "#FFFFFF"]


def doc_check(P, color=None):
    c = color or P["navy"]
    return (
        f'<path d="M20 10 L62 10 L78 26 L78 90 L20 90 Z" fill="#FFFFFF" stroke="{P["blue"]}" stroke-width="3.5" stroke-linejoin="round"/>'
        f'<path d="M62 10 L62 26 L78 26 Z" fill="{P["line"]}"/>'
        f'<path d="M30 40 L68 40 M30 52 L68 52 M30 64 L50 64" stroke="{P["line"]}" stroke-width="4.5" stroke-linecap="round"/>'
        f'<circle cx="68" cy="74" r="15" fill="{c}"/>'
        f'<path d="M61 74 L66 79 L75.5 69" fill="none" stroke="#FFFFFF" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'
    ), ["#FFFFFF", P["blue"], P["line"], c]


def target_gap(P):
    return (
        f'<circle cx="50" cy="50" r="38" fill="none" stroke="{P["line"]}" stroke-width="6"/>'
        f'<circle cx="50" cy="50" r="24" fill="none" stroke="{P["sky"]}" stroke-width="6"/>'
        f'<circle cx="50" cy="50" r="10" fill="{P["accent"]}"/>'
        f'<path d="M64 36 L86 14" stroke="{P["navy"]}" stroke-width="5" stroke-linecap="round"/>'
    ), [P["line"], P["sky"], P["accent"], P["navy"]]


def graph_wiki(P, color=None):
    c = color or P["blue"]
    return (
        f'<path d="M50 50 L22 28 M50 50 L78 28 M50 50 L24 76 M50 50 L76 76 M22 28 L78 28" stroke="{P["sky"]}" stroke-width="4"/>'
        f'<circle cx="22" cy="28" r="10" fill="{P["teal"]}"/>'
        f'<circle cx="78" cy="28" r="10" fill="{P["teal"]}"/>'
        f'<circle cx="24" cy="76" r="10" fill="{c}"/>'
        f'<circle cx="76" cy="76" r="10" fill="{c}"/>'
        f'<circle cx="50" cy="50" r="14" fill="{P["navy"]}"/>'
    ), [P["sky"], P["teal"], c, P["navy"]]


def monitor_ai(P):
    nodes = [(30, 34), (30, 54), (50, 28), (50, 44), (50, 60), (70, 44)]
    edges = [(0, 2), (0, 3), (0, 4), (1, 2), (1, 3), (1, 4), (2, 5), (3, 5), (4, 5)]
    e = "".join(
        f'<path d="M{nodes[a][0]} {nodes[a][1]} L{nodes[b][0]} {nodes[b][1]}" stroke="{P["sky"]}" stroke-width="2.2"/>'
        for a, b in edges
    )
    n = "".join(
        f'<circle cx="{x}" cy="{y}" r="5.2" fill="{P["blue"] if x < 70 else P["teal"]}"/>'
        for x, y in nodes
    )
    return (
        f'<rect x="10" y="14" width="80" height="58" rx="7" fill="{P["navy"]}"/>'
        f'<rect x="15" y="19" width="70" height="48" rx="3.5" fill="#FFFFFF"/>' + e + n
        + f'<path d="M42 72 L58 72 L61 84 L39 84 Z" fill="{P["navy"]}"/>'
    ), [P["navy"], "#FFFFFF", P["sky"], P["blue"], P["teal"]]


def plug_mcp(P):
    return (
        f'<rect x="26" y="34" width="48" height="34" rx="8" fill="{P["navy"]}"/>'
        f'<path d="M38 14 L38 34 M62 14 L62 34" stroke="{P["blue"]}" stroke-width="7" stroke-linecap="round"/>'
        f'<path d="M50 68 L50 86" stroke="{P["teal"]}" stroke-width="7" stroke-linecap="round"/>'
        f'<circle cx="42" cy="51" r="4" fill="#FFFFFF"/><circle cx="58" cy="51" r="4" fill="#FFFFFF"/>'
    ), [P["navy"], P["blue"], P["teal"], "#FFFFFF"]


def book_code(P):
    return (
        f'<path d="M12 22 C24 18 38 20 50 28 C62 20 76 18 88 22 L88 78 C76 74 62 76 50 84 C38 76 24 74 12 78 Z" fill="{P["navy"]}"/>'
        f'<path d="M18 27 C28 24 38 26 48 32 L48 76 C38 71 28 69 18 72 Z" fill="#FFFFFF"/>'
        f'<path d="M82 27 C72 24 62 26 52 32 L52 76 C62 71 72 69 82 72 Z" fill="{P["panel"]}"/>'
        f'<path d="M25 40 L41 42 M25 50 L41 52 M25 60 L37 62" stroke="{P["blue"]}" stroke-width="4" stroke-linecap="round"/>'
        f'<path d="M59 42 L75 40 M59 52 L75 50 M59 62 L71 60" stroke="{P["teal"]}" stroke-width="4" stroke-linecap="round"/>'
    ), [P["navy"], "#FFFFFF", P["panel"], P["blue"], P["teal"]]


def chart_bars(P):
    return (
        f'<rect x="16" y="54" width="16" height="30" rx="3.5" fill="{P["sky"]}"/>'
        f'<rect x="42" y="36" width="16" height="48" rx="3.5" fill="{P["blue"]}"/>'
        f'<rect x="68" y="18" width="16" height="66" rx="3.5" fill="{P["teal"]}"/>'
        f'<path d="M12 86 L88 86" stroke="{P["navy"]}" stroke-width="5" stroke-linecap="round"/>'
        f'<path d="M22 44 L48 26 L74 12" fill="none" stroke="{P["navy"]}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<circle cx="74" cy="12" r="4.5" fill="{P["navy"]}"/>'
    ), [P["sky"], P["blue"], P["teal"], P["navy"]]


def container_box(P):
    return (
        f'<path d="M50 12 L86 28 L50 44 L14 28 Z" fill="{P["sky"]}"/>'
        f'<path d="M14 28 L50 44 L50 86 L14 70 Z" fill="{P["navy"]}"/>'
        f'<path d="M86 28 L50 44 L50 86 L86 70 Z" fill="{P["blue"]}"/>'
        f'<path d="M26 42 L26 66 M38 47 L38 71" stroke="#FFFFFF" stroke-width="3.5" stroke-linecap="round"/>'
        f'<path d="M62 47 L62 71 M74 42 L74 66" stroke="{P["teal_light"]}" stroke-width="3.5" stroke-linecap="round"/>'
    ), [P["sky"], P["navy"], P["blue"], "#FFFFFF", P["teal_light"]]


def search_doc(P):
    return (
        f'<path d="M16 10 L58 10 L74 26 L74 86 L16 86 Z" fill="#FFFFFF" stroke="{P["blue"]}" stroke-width="3.5" stroke-linejoin="round"/>'
        f'<path d="M58 10 L58 26 L74 26 Z" fill="{P["line"]}"/>'
        f'<path d="M26 36 L60 36 M26 48 L52 48 M26 60 L44 60" stroke="{P["line"]}" stroke-width="4.5" stroke-linecap="round"/>'
        f'<circle cx="64" cy="64" r="16" fill="{P["panel"]}" stroke="{P["navy"]}" stroke-width="5.5"/>'
        f'<path d="M76 76 L89 89" stroke="{P["navy"]}" stroke-width="7" stroke-linecap="round"/>'
    ), ["#FFFFFF", P["blue"], P["line"], P["panel"], P["navy"]]


def grad_cap(P):
    return (
        f'<path d="M50 18 L92 38 L50 58 L8 38 Z" fill="{P["navy"]}"/>'
        f'<path d="M24 48 L24 68 C24 76 36 82 50 82 C64 82 76 76 76 68 L76 48 L50 61 Z" fill="{P["blue"]}"/>'
        f'<path d="M84 42 L84 68" stroke="{P["teal"]}" stroke-width="4.5" stroke-linecap="round"/>'
        f'<circle cx="84" cy="72" r="5" fill="{P["teal"]}"/>'
    ), [P["navy"], P["blue"], P["teal"]]


def layers(P):
    return (
        f'<path d="M50 14 L88 30 L50 46 L12 30 Z" fill="{P["navy"]}"/>'
        f'<path d="M12 50 L50 66 L88 50" fill="none" stroke="{P["blue"]}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="M12 68 L50 84 L88 68" fill="none" stroke="{P["teal"]}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
    ), [P["navy"], P["blue"], P["teal"]]


ICONS = {
    "people": people,
    "person": person,
    "shield": shield,
    "shield_warn": shield_warn,
    "dna": dna,
    "terminal": terminal,
    "agent_loop": agent_loop,
    "database": database,
    "doc_check": doc_check,
    "target_gap": target_gap,
    "graph_wiki": graph_wiki,
    "monitor_ai": monitor_ai,
    "plug_mcp": plug_mcp,
    "book_code": book_code,
    "chart_bars": chart_bars,
    "container_box": container_box,
    "search_doc": search_doc,
    "grad_cap": grad_cap,
    "layers": layers,
}


def place(fig, name: str, x: float, y: float, size: float, parent=None, badge: str | None = None, **kw):
    svg, cols = ICONS[name](fig.P, **kw)
    if badge:
        bg = fig.P[badge]
        svg = f'<circle cx="50" cy="50" r="49" fill="{bg}"/><g transform="translate(12 12) scale(0.76)">{svg}</g>'
        cols = [bg] + list(cols)
    s = size / 100.0
    return fig.raw(
        f'<g transform="translate({x:.3f} {y:.3f}) scale({s:.5f})">{svg}</g>',
        (x, y, x + size, y + size),
        cols,
        kind="icon",
        parent=parent,
    )
