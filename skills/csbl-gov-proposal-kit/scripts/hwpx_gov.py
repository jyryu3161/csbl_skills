#!/usr/bin/env python3
"""hwpx_gov — 국가사업 사업계획서형 HWPX(OWPML) 쪽을 만든다.

참고 양식(첨단산업 특성화대학 사업계획서)의 조판을 따른다:
  - 절 제목  "1-2. …"            HY헤드라인M 13pt
  - 상자 제목 "❑ …"              함초롬바탕 굵게 12pt, 내어쓰기
  - 본문     "• …" / "- …"       함초롬바탕 12pt 줄간격 160%, 내어쓰기, 핵심 구절 밑줄·굵게
  - 그림틀   1×2 표: 왼쪽 세로 라벨 칸(연하늘 채움) + 오른쪽 그림·출처 칸, 위·아래 남색 0.5 mm 선

글자 안 강조 표기:  **굵게**  __밑줄__  **__굵게+밑줄__**
기존 HWPX 기반 문서(resources 의 header.xml)를 읽어 글꼴·글자·문단·테두리 모양을 덧붙인다.
"""
from __future__ import annotations

import os
import re
import zipfile
from xml.sax.saxutils import escape

from PIL import Image

HU_PER_MM = 283.465
KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE_CANDIDATES = [
    os.path.join(KIT, "resources", "hwpx_base.hwpx"),
    os.path.join(os.path.dirname(KIT), "csbl-research-report", "resources", "hwpx_navy_base.hwpx"),
]
LANGS = ["HANGUL", "LATIN", "HANJA", "JAPANESE", "OTHER", "SYMBOL", "USER"]
FONTS = {  # 역할: (글꼴, 대체 글꼴, familyType)
    "body": ("휴먼명조", "함초롬바탕", "FCAT_MYUNGJO"),
    "head": ("HY헤드라인M", "함초롬돋움", "FCAT_GOTHIC"),
    "gothic": ("맑은 고딕", "함초롬돋움", "FCAT_GOTHIC"),
}
NAVY = "#1E3A6E"


def mm(v: float) -> int:
    return int(round(v * HU_PER_MM))


def _e(s: str) -> str:
    return escape(str(s), {'"': "&quot;"})


def parse_runs(s: str) -> list[tuple[str, str]]:
    """'**굵게**', '__밑줄__', '**__둘 다__**', '*기울임*'(학명·라틴어) 표기를 (글자, 스타일키) 목록으로."""
    out, pos = [], 0
    for m in re.finditer(r"\*\*__(.+?)__\*\*|\*\*(.+?)\*\*|__(.+?)__|(?<!\*)\*(?![\*\s])(.+?)(?<![\*\s])\*(?!\*)", s):
        if m.start() > pos:
            out.append((s[pos:m.start()], "n"))
        if m.group(1):
            out.append((m.group(1), "bu"))
        elif m.group(2):
            out.append((m.group(2), "b"))
        elif m.group(3):
            out.append((m.group(3), "u"))
        else:
            out.append((m.group(4), "i"))
        pos = m.end()
    if pos < len(s):
        out.append((s[pos:], "n"))
    return out


class GovHwpx:
    def __init__(self, title: str, base_hwpx: str | None = None, body_pt: float = 11.5, line_pct: int = 160,
                 margins_mm=(20, 20, 15, 10, 0, 7)):
        self.title = title
        self.base = base_hwpx or next((p for p in BASE_CANDIDATES if os.path.exists(p)), None)
        if not self.base:
            raise FileNotFoundError("HWPX base template not found")
        with zipfile.ZipFile(self.base) as z:
            self.header = z.read("Contents/header.xml").decode("utf-8")
            self.container = z.read("META-INF/container.xml")
        self.body_pt, self.line_pct = body_pt, line_pct
        self.left, self.right, self.top, self.bottom, self.hdr, self.ftr = margins_mm
        self.content_w = 59527 - mm(self.left) - mm(self.right)
        self.parts: list[str] = []
        self.prv: list[str] = []
        self.images: list[tuple[str, str, str]] = []
        self._cp: dict[tuple, int] = {}
        self._pp: dict[tuple, int] = {}
        self._bf: dict[tuple, int] = {}
        self._id = 7700000
        self._secpr_done = False
        self.font_id = self._add_fonts()

    # ── header.xml 확장 ─────────────────────────────────────────────────────
    def _next_ids(self, tag: str) -> int:
        ids = [int(x) for x in re.findall(rf'<hh:{tag} id="(\d+)"', self.header)]
        return max(ids) + 1 if ids else 0

    def _append(self, container: str, item_tag: str, xml: str):
        close = f"</hh:{container}>"
        i = self.header.index(close)
        self.header = self.header[:i] + xml + "\n" + self.header[i:]
        cnt = len(re.findall(rf"<hh:{item_tag} ", self.header))
        self.header = re.sub(rf'(<hh:{container} itemCnt=")\d+(")', rf"\g<1>{cnt}\g<2>", self.header, count=1)

    def _add_fonts(self) -> dict:
        ids = {}
        for lang in LANGS:
            m = re.search(rf'<hh:fontface lang="{lang}" fontCnt="(\d+)">(.*?)</hh:fontface>', self.header, re.S)
            n = int(m.group(1))
            add = ""
            for k, (face, sub, fam) in FONTS.items():
                add += (f'<hh:font id="{n}" face="{face}" type="TTF" isEmbedded="0">'
                        f'<hh:substFont face="{sub}" type="TTF" isEmbedded="0"/>'
                        f'<hh:typeInfo familyType="{fam}" weight="6" proportion="4" contrast="0" strokeVariation="1" '
                        f'armStyle="1" letterform="1" midline="1" xHeight="1"/></hh:font>')
                ids.setdefault(k, n)
                n += 1
            new = f'<hh:fontface lang="{lang}" fontCnt="{n}">' + m.group(2) + add + "</hh:fontface>"
            self.header = self.header[:m.start()] + new + self.header[m.end():]
        return ids

    def cp(self, font="body", pt=None, color="#000000", bold=False, underline=False, italic=False) -> int:
        pt = pt or self.body_pt
        key = (font, pt, color, bold, underline, italic)
        if key in self._cp:
            return self._cp[key]
        cid = self._next_ids("charPr")
        fid = self.font_id[font]
        refs = " ".join(f'{x}="{fid}"' for x in ("hangul", "latin", "hanja", "japanese", "other", "symbol", "user"))
        hund = " ".join(f'{x}="100"' for x in ("hangul", "latin", "hanja", "japanese", "other", "symbol", "user"))
        zero = " ".join(f'{x}="0"' for x in ("hangul", "latin", "hanja", "japanese", "other", "symbol", "user"))
        xml = (f'<hh:charPr id="{cid}" height="{int(round(pt * 100))}" textColor="{color}" shadeColor="none" '
               f'useFontSpace="0" useKerning="0" symMark="NONE" borderFillIDRef="1">'
               f'<hh:fontRef {refs}/><hh:ratio {hund}/><hh:spacing {zero}/><hh:relSz {hund}/><hh:offset {zero}/>'
               + ("<hh:italic/>" if italic else "")
               + ("<hh:bold/>" if bold else "")
               + (f'<hh:underline type="BOTTOM" shape="SOLID" color="{color}"/>' if underline else "")
               + "</hh:charPr>")
        self._append("charProperties", "charPr", xml)
        self._cp[key] = cid
        return cid

    def pp(self, align="JUSTIFY", intent=0.0, left=0.0, prev=0.0, nxt=0.0, line=None, keep_next=False) -> int:
        line = line or self.line_pct
        key = (align, intent, left, prev, nxt, line, keep_next)
        if key in self._pp:
            return self._pp[key]
        pid = self._next_ids("paraPr")
        # 한글 어절 단위 줄바꿈은 breakNonLatinWord="BREAK_WORD"다(이름이 거꾸로임: KEEP_WORD가 한컴 기본값인 글자 단위).
        # kordoc 4.24.1 text-metrics.ts 주석과 같은 규칙. 영문은 KEEP_WORD(낱말 유지)가 맞다.
        xml = (f'<hh:paraPr id="{pid}" tabPrIDRef="0" condense="0" fontLineHeight="0" snapToGrid="0" '
               f'suppressLineNumbers="0" checked="0" textDir="AUTO">'
               f'<hh:align horizontal="{align}" vertical="BASELINE"/><hh:heading type="NONE" idRef="0" level="0"/>'
               f'<hh:breakSetting breakLatinWord="KEEP_WORD" breakNonLatinWord="BREAK_WORD" widowOrphan="0" '
               f'keepWithNext="{1 if keep_next else 0}" keepLines="0" pageBreakBefore="0" lineWrap="BREAK"/>'
               f'<hh:autoSpacing eAsianEng="0" eAsianNum="0"/>'
               f'<hh:margin><hc:intent value="{mm(intent)}" unit="HWPUNIT"/><hc:left value="{mm(left)}" unit="HWPUNIT"/>'
               f'<hc:right value="0" unit="HWPUNIT"/><hc:prev value="{mm(prev)}" unit="HWPUNIT"/>'
               f'<hc:next value="{mm(nxt)}" unit="HWPUNIT"/></hh:margin>'
               f'<hh:lineSpacing type="PERCENT" value="{line}"/>'
               f'<hh:border borderFillIDRef="1" offsetLeft="0" offsetRight="0" offsetTop="0" offsetBottom="0" '
               f'connect="0" ignoreMargin="0"/></hh:paraPr>')
        self._append("paraProperties", "paraPr", xml)
        self._pp[key] = pid
        return pid

    def bf(self, fill=None, left=None, right=None, top=None, bottom=None) -> int:
        """테두리: 각 변 (굵기mm, 색) 또는 None."""
        key = (fill, left, right, top, bottom)
        if key in self._bf:
            return self._bf[key]
        bid = self._next_ids("borderFill")

        def side(tag, v):
            if not v:
                return f'<hh:{tag} type="NONE" width="0.1 mm" color="#000000"/>'
            return f'<hh:{tag} type="SOLID" width="{v[0]} mm" color="{v[1]}"/>'
        brush = (f'<hc:fillBrush><hc:winBrush faceColor="{fill}" hatchColor="#000000" alpha="0"/></hc:fillBrush>'
                 if fill else "")
        xml = (f'<hh:borderFill id="{bid}" threeD="0" shadow="0" centerLine="NONE" breakCellSeparateLine="0">'
               f'<hh:slash type="NONE" Crooked="0" isCounter="0"/><hh:backSlash type="NONE" Crooked="0" isCounter="0"/>'
               + side("leftBorder", left) + side("rightBorder", right) + side("topBorder", top)
               + side("bottomBorder", bottom) + '<hh:diagonal type="SOLID" width="0.1 mm" color="#000000"/>'
               + brush + "</hh:borderFill>")
        self._append("borderFills", "borderFill", xml)
        self._bf[key] = bid
        return bid

    # ── 문단 조립 ────────────────────────────────────────────────────────────
    def _secpr(self) -> str:
        if self._secpr_done:
            return ""
        self._secpr_done = True
        return (
            '<hp:secPr textDirection="HORIZONTAL" spaceColumns="1134" tabStop="8000" outlineShapeIDRef="1" '
            'memoShapeIDRef="0" textVerticalWidthHead="0" masterPageCnt="0">'
            '<hp:grid lineGrid="0" charGrid="0" wonggojiFormat="0"/>'
            '<hp:startNum pageStartsOn="BOTH" page="0" pic="0" tbl="0" equation="0"/>'
            '<hp:visibility hideFirstHeader="0" hideFirstFooter="0" hideFirstMasterPage="0" border="SHOW_ALL" '
            'fill="SHOW_ALL" hideFirstPageNum="0" hideFirstEmptyLine="0" showLineNumber="0"/>'
            f'<hp:pagePr landscape="WIDELY" width="59527" height="84188" gutterType="LEFT_ONLY">'
            f'<hp:margin header="{mm(self.hdr)}" footer="{mm(self.ftr)}" gutter="0" left="{mm(self.left)}" '
            f'right="{mm(self.right)}" top="{mm(self.top)}" bottom="{mm(self.bottom)}"/></hp:pagePr>'
            '<hp:footNotePr><hp:autoNumFormat type="DIGIT" userChar="" prefixChar="" suffixChar=")" supscript="0"/>'
            '<hp:noteLine length="-1" type="SOLID" width="0.12 mm" color="#000000"/>'
            '<hp:noteSpacing betweenNotes="283" belowLine="567" aboveLine="850"/>'
            '<hp:numbering type="CONTINUOUS" newNum="1"/><hp:placement place="EACH_COLUMN" beneathText="0"/></hp:footNotePr>'
            '<hp:endNotePr><hp:autoNumFormat type="DIGIT" userChar="" prefixChar="" suffixChar=")" supscript="0"/>'
            '<hp:noteLine length="14692344" type="SOLID" width="0.12 mm" color="#000000"/>'
            '<hp:noteSpacing betweenNotes="0" belowLine="567" aboveLine="850"/>'
            '<hp:numbering type="CONTINUOUS" newNum="1"/><hp:placement place="END_OF_DOCUMENT" beneathText="0"/></hp:endNotePr>'
            '</hp:secPr>'
            '<hp:ctrl><hp:colPr id="" type="NEWSPAPER" layout="LEFT" colCount="1" sameSz="1" sameGap="0"/></hp:ctrl>'
            '<hp:ctrl><hp:pageNum pos="BOTTOM_CENTER" formatType="DIGIT" sideChar="-"/></hp:ctrl>'
        )

    def _runs_xml(self, runs, font="body", pt=None, color="#000000", base_bold=False) -> str:
        out = []
        for txt, st in runs:
            cid = self.cp(font, pt, color, bold=base_bold or "b" in st, underline="u" in st, italic="i" in st)
            out.append(f'<hp:run charPrIDRef="{cid}"><hp:t>{_e(txt)}</hp:t></hp:run>')
        return "".join(out)

    def _para(self, ppid: int, runs_xml: str, plain: str):
        self.prv.append(plain)
        sec = self._secpr()
        if sec:
            first_cp = re.search(r'charPrIDRef="(\d+)"', runs_xml).group(1)
            runs_xml = f'<hp:run charPrIDRef="{first_cp}">{sec}</hp:run>' + runs_xml
        self.parts.append(f'<hp:p id="0" paraPrIDRef="{ppid}" styleIDRef="0" pageBreak="0" columnBreak="0" merged="0">'
                          f"{runs_xml}</hp:p>")

    # ── 공개 블록 ────────────────────────────────────────────────────────────
    def section(self, text: str, pt=13.0):
        """절 제목: '1-2. 사업의 추진 배경 및 필요성'"""
        ppid = self.pp("LEFT", prev=1.0, nxt=1.6, line=150, keep_next=True)
        self._para(ppid, self._runs_xml([(text, "n")], "head", pt, "#000000"), text)

    def box(self, text: str, pt=12.0, prev=2.2, nxt=1.4):
        """❑ 상자 제목 (굵게, 내어쓰기)."""
        lead = "❑ "
        ppid = self.pp("JUSTIFY", intent=-4.4, left=0, prev=prev, nxt=nxt, keep_next=True)
        runs = [(lead, "b")] + parse_runs(text)
        self._para(ppid, self._runs_xml(runs, "body", pt, "#000000", base_bold=True), lead + re.sub(r"[*_]", "", text))

    def bullet(self, text: str, level: int = 1, pt=None, nxt=0.9):
        """• (1단) / - (2단) 개조식 문단. 핵심 구절은 __밑줄__, **굵게**."""
        lead, left, ind = {1: ("• ", 3.0, -3.4), 2: ("- ", 7.0, -2.8)}[level]
        ppid = self.pp("JUSTIFY", intent=ind, left=left, nxt=nxt)
        runs = [(lead, "n")] + parse_runs(text)
        self._para(ppid, self._runs_xml(runs, "body", pt), lead + re.sub(r"\*\*|__", "", text))

    def note(self, text: str, pt=9.0, prev=0.0):
        """※ 참고·출처 줄 (작은 글씨, 내어쓰기). text 가 '※'나 '*'(용어 풀이)로 시작하면 그대로 쓴다."""
        lead = "" if text.startswith(("※", "*")) else "※ "
        ppid = self.pp("JUSTIFY", intent=-3.4, left=0.0, prev=prev, nxt=0.4, line=140)
        runs = ([(lead, "n")] if lead else []) + parse_runs(text)
        self._para(ppid, self._runs_xml(runs, "body", pt, "#333333"), lead + text)

    def spacer(self, pt=4.0):
        ppid = self.pp("LEFT", line=100)
        self._para(ppid, f'<hp:run charPrIDRef="{self.cp("body", pt)}"><hp:t></hp:t></hp:run>', "")

    def _register_image(self, path: str) -> tuple[str, int, int]:
        ap = os.path.abspath(path)
        idx = len(self.images) + 1
        item = f"image{idx}"
        href = f"BinData/{item}{os.path.splitext(ap)[1].lower()}"
        self.images.append((item, href, ap))
        w, h = Image.open(ap).size
        return item, w, h

    def _pic(self, item: str, w: int, h: int) -> str:
        self._id += 1
        pid = self._id
        return (
            f'<hp:pic id="{pid}" zOrder="0" numberingType="PICTURE" textWrap="TOP_AND_BOTTOM" textFlow="BOTH_SIDES" '
            f'lock="0" dropcapstyle="None" href="" groupLevel="0" instid="{pid}" reverse="0">'
            f'<hp:offset x="0" y="0"/><hp:orgSz width="{w}" height="{h}"/><hp:curSz width="{w}" height="{h}"/>'
            f'<hp:flip horizontal="0" vertical="0"/><hp:rotationInfo angle="0" centerX="{w // 2}" centerY="{h // 2}" rotateimage="1"/>'
            f'<hp:renderingInfo><hc:transMatrix e1="1" e2="0" e3="0" e4="0" e5="1" e6="0"/>'
            f'<hc:scaMatrix e1="1" e2="0" e3="0" e4="0" e5="1" e6="0"/><hc:rotMatrix e1="1" e2="0" e3="0" e4="0" e5="1" e6="0"/>'
            f'</hp:renderingInfo><hp:imgRect><hc:pt0 x="0" y="0"/><hc:pt1 x="{w}" y="0"/><hc:pt2 x="{w}" y="{h}"/>'
            f'<hc:pt3 x="0" y="{h}"/></hp:imgRect><hp:imgClip left="0" right="{w}" top="0" bottom="{h}"/>'
            f'<hp:inMargin left="0" right="0" top="0" bottom="0"/><hp:imgDim dimwidth="{w}" dimheight="{h}"/>'
            f'<hc:img binaryItemIDRef="{item}" bright="0" contrast="0" effect="REAL_PIC" alpha="0"/><hp:effects/>'
            f'<hp:sz width="{w}" widthRelTo="ABSOLUTE" height="{h}" heightRelTo="ABSOLUTE" protect="0"/>'
            f'<hp:pos treatAsChar="1" affectLSpacing="0" flowWithText="1" allowOverlap="0" holdAnchorAndSO="0" '
            f'vertRelTo="PARA" horzRelTo="PARA" vertAlign="TOP" horzAlign="CENTER" vertOffset="0" horzOffset="0"/>'
            f'<hp:outMargin left="0" right="0" top="0" bottom="0"/></hp:pic>'
        )

    def _cell(self, col, width, height, bfid, paras_xml, margin=(1.2, 1.2, 1.6, 1.4), valign="CENTER") -> str:
        l, r, t, b = (mm(x) for x in margin)
        return (f'<hp:tc name="" header="0" hasMargin="1" protect="0" editable="0" dirty="0" borderFillIDRef="{bfid}">'
                f'<hp:subList id="" textDirection="HORIZONTAL" lineWrap="BREAK" vertAlign="{valign}" linkListIDRef="0" '
                f'linkListNextIDRef="0" textWidth="0" textHeight="0" hasTextRef="0" hasNumRef="0">{paras_xml}</hp:subList>'
                f'<hp:cellAddr colAddr="{col}" rowAddr="0"/><hp:cellSpan colSpan="1" rowSpan="1"/>'
                f'<hp:cellSz width="{width}" height="{height}"/>'
                f'<hp:cellMargin left="{l}" right="{r}" top="{t}" bottom="{b}"/></hp:tc>')

    def frame_figure(self, label: str, img_path: str, img_w_mm: float, source: str | list | None = None,
                     caption: str | None = None, label_w_mm: float = 14.0, label_pt: float = 11.0):
        """참고 양식의 '그림틀': [세로 라벨 | 그림 + 출처] 1×2 표.
        source 를 list 로 주면 줄마다 문단을 나눈다(기관명 중간이 아니라 출처 항목 사이에서 줄을 바꾸려고)."""
        src_list = (source if isinstance(source, list) else [source]) if source else []
        item, pw, ph = self._register_image(img_path)
        w = mm(img_w_mm)
        h = int(round(w * ph / pw))
        lw = mm(label_w_mm)
        cw = self.content_w - lw
        line = (0.5, NAVY)
        thin = (0.12, "#9FB3CF")
        bf_label = self.bf(fill="#E9F1FA", left=None, right=thin, top=line, bottom=line)
        bf_body = self.bf(fill=None, left=thin, right=None, top=line, bottom=line)
        # 세로 라벨: 한 글자씩 문단
        lab_cp = self.cp("gothic", label_pt, NAVY, bold=True)
        lab_pp = self.pp("CENTER", line=125)
        lab = "".join(f'<hp:p id="0" paraPrIDRef="{lab_pp}" styleIDRef="0" pageBreak="0" columnBreak="0" merged="0">'
                      f'<hp:run charPrIDRef="{lab_cp}"><hp:t>{_e(ch if ch != " " else "")}</hp:t></hp:run></hp:p>'
                      for ch in label)
        pic_pp = self.pp("CENTER", line=100, prev=0.8, nxt=0.6)
        body = (f'<hp:p id="0" paraPrIDRef="{pic_pp}" styleIDRef="0" pageBreak="0" columnBreak="0" merged="0">'
                f'<hp:run charPrIDRef="{self.cp("body", 10)}">{self._pic(item, w, h)}</hp:run></hp:p>')
        if caption:
            cap_pp = self.pp("CENTER", line=135, nxt=0.2)
            body += (f'<hp:p id="0" paraPrIDRef="{cap_pp}" styleIDRef="0" pageBreak="0" columnBreak="0" merged="0">'
                     f'<hp:run charPrIDRef="{self.cp("gothic", 10, NAVY, bold=True)}"><hp:t>{_e(caption)}</hp:t></hp:run></hp:p>')
        for k, src in enumerate(src_list):
            src_pp = self.pp("CENTER", line=135, nxt=0.4 if k == len(src_list) - 1 else 0.0)
            body += (f'<hp:p id="0" paraPrIDRef="{src_pp}" styleIDRef="0" pageBreak="0" columnBreak="0" merged="0">'
                     f'<hp:run charPrIDRef="{self.cp("body", 9, "#333333")}"><hp:t>{_e(src)}</hp:t></hp:run></hp:p>')
        src_lines = sum(1 + len(src) // 95 for src in src_list) + (1 if caption else 0)
        cell_h = h + mm(4.0) + src_lines * mm(5.0)
        self._id += 1
        tid = self._id
        tbl = (f'<hp:tbl id="{tid}" zOrder="0" numberingType="TABLE" textWrap="TOP_AND_BOTTOM" textFlow="BOTH_SIDES" '
               f'lock="0" dropcapstyle="None" pageBreak="CELL" repeatHeader="0" rowCnt="1" colCnt="2" cellSpacing="0" '
               f'borderFillIDRef="{self.bf()}" noAdjust="0">'
               f'<hp:sz width="{self.content_w}" widthRelTo="ABSOLUTE" height="{cell_h}" heightRelTo="ABSOLUTE" protect="0"/>'
               f'<hp:pos treatAsChar="1" affectLSpacing="0" flowWithText="1" allowOverlap="0" holdAnchorAndSO="0" '
               f'vertRelTo="PARA" horzRelTo="PARA" vertAlign="TOP" horzAlign="LEFT" vertOffset="0" horzOffset="0"/>'
               f'<hp:outMargin left="0" right="0" top="0" bottom="0"/><hp:inMargin left="0" right="0" top="0" bottom="0"/>'
               f'<hp:tr>{self._cell(0, lw, cell_h, bf_label, lab)}'
               f'{self._cell(1, cw, cell_h, bf_body, body, margin=(1.5, 1.5, 1.2, 1.2))}</hp:tr></hp:tbl>')
        ppid = self.pp("CENTER", line=100, prev=1.0, nxt=1.6)
        self._para(ppid, f'<hp:run charPrIDRef="{self.cp("body", 10)}">{tbl}<hp:t></hp:t></hp:run>',
                   f"[그림] {caption or label} / {' '.join(src_list)}")

    # ── 저장 ────────────────────────────────────────────────────────────────
    def save(self, out_path: str) -> str:
        sec = ('<?xml version="1.0" encoding="UTF-8" standalone="yes" ?>\n'
               '<hs:sec xmlns:hs="http://www.hancom.co.kr/hwpml/2011/section" '
               'xmlns:hp="http://www.hancom.co.kr/hwpml/2011/paragraph" '
               'xmlns:hc="http://www.hancom.co.kr/hwpml/2011/core">\n' + "\n".join(self.parts) + "\n</hs:sec>\n")
        items = ['<opf:item id="header" href="Contents/header.xml" media-type="application/xml"/>',
                 '<opf:item id="section0" href="Contents/section0.xml" media-type="application/xml"/>']
        for item, href, _ in self.images:
            mt = "image/jpeg" if href.endswith((".jpg", ".jpeg")) else "image/png"
            items.append(f'<opf:item id="{item}" href="{href}" media-type="{mt}" isEmbeded="1"/>')
        hpf = ('<?xml version="1.0" encoding="UTF-8" standalone="yes" ?>\n'
               '<opf:package xmlns:opf="http://www.idpf.org/2007/opf/" '
               'xmlns:hpf="http://www.hancom.co.kr/schema/2011/hpf" xmlns:hh="http://www.hancom.co.kr/hwpml/2011/head">'
               f'<opf:metadata><opf:meta name="generator" content="gov-proposal-kit"/>'
               f'<opf:meta name="title" content="{_e(self.title)}"/></opf:metadata><opf:manifest>'
               + "".join(items) + '</opf:manifest><opf:spine><opf:itemref idref="header" linear="no"/>'
               '<opf:itemref idref="section0" linear="yes"/></opf:spine></opf:package>\n')
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        with zipfile.ZipFile(out_path, "w") as z:
            z.writestr("mimetype", b"application/hwp+zip", compress_type=zipfile.ZIP_STORED)
            z.writestr("META-INF/container.xml", self.container, compress_type=zipfile.ZIP_DEFLATED)
            z.writestr("Contents/content.hpf", hpf.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            z.writestr("Contents/header.xml", self.header.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            z.writestr("Contents/section0.xml", sec.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            z.writestr("Preview/PrvText.txt", "\n".join(self.prv).encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            for _, href, ap in self.images:
                z.write(ap, href, compress_type=zipfile.ZIP_STORED)
        return out_path
