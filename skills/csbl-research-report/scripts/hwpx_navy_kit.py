#!/usr/bin/env python3
"""
Reusable Modern Research-Report HWPX (OWPML) builder matched 1:1 to Navy Master PPTX.
Uses bundled resources/hwpx_navy_base.hwpx (나눔고딕/나눔스퀘어 + 맑은 고딕 fallback,
restrained heading hierarchy, soft #C9D3E3 borders, navy left-accent callouts).
"""
from __future__ import annotations

import os
import re
import zipfile
from typing import Sequence
from xml.sax.saxutils import escape
from PIL import Image

CONTENT_W = 49323  # A4 (59527) minus 2 * 5102 margins (~174mm)

DEFAULT_BASE_HWPX = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resources", "hwpx_navy_base.hwpx")
)


def _esc(s: str) -> str:
    return escape(str(s), {'"': "&quot;", "'": "&apos;"})


def _safe_id(stem: str, index: int) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_]", "_", stem)
    if not cleaned or not cleaned[0].isalpha():
        cleaned = f"img_{index}_{cleaned}"
    return cleaned


def _make_sec_pr() -> str:
    return (
        '<hp:secPr textDirection="HORIZONTAL" spaceColumns="1134" tabStop="8000" '
        'outlineShapeIDRef="1" memoShapeIDRef="0" textVerticalWidthHead="0" masterPageCnt="0">'
        '<hp:grid lineGrid="0" charGrid="0" wonggojiFormat="0"/>'
        '<hp:startNum pageStartsOn="BOTH" page="0" pic="0" tbl="0" equation="0"/>'
        '<hp:visibility hideFirstHeader="0" hideFirstFooter="0" hideFirstMasterPage="0" '
        'border="SHOW_ALL" fill="SHOW_ALL" hideFirstPageNum="0" hideFirstEmptyLine="0" showLineNumber="0"/>'
        '<hp:pagePr landscape="WIDELY" width="59527" height="84188" gutterType="LEFT_ONLY">'
        '<hp:margin header="3600" footer="3600" gutter="0" left="5102" right="5102" top="3685" bottom="3685"/>'
        '</hp:pagePr>'
        '<hp:footNotePr><hp:autoNumFormat type="DIGIT" userChar="" prefixChar="" suffixChar=")" supscript="0"/>'
        '<hp:noteLine length="-1" type="SOLID" width="0.12 mm" color="#C9D3E3"/>'
        '<hp:noteSpacing betweenNotes="283" belowLine="567" aboveLine="850"/>'
        '<hp:numbering type="CONTINUOUS" newNum="1"/><hp:placement place="EACH_COLUMN" beneathText="0"/></hp:footNotePr>'
        '<hp:endNotePr><hp:autoNumFormat type="DIGIT" userChar="" prefixChar="" suffixChar=")" supscript="0"/>'
        '<hp:noteLine length="14692344" type="SOLID" width="0.12 mm" color="#C9D3E3"/>'
        '<hp:noteSpacing betweenNotes="0" belowLine="567" aboveLine="850"/>'
        '<hp:numbering type="CONTINUOUS" newNum="1"/><hp:placement place="END_OF_DOCUMENT" beneathText="0"/></hp:endNotePr>'
        '</hp:secPr>'
        '<hp:ctrl><hp:colPr id="" type="NEWSPAPER" layout="LEFT" colCount="1" sameSz="1" sameGap="0"/></hp:ctrl>'
        '<hp:ctrl><hp:pageNum pos="BOTTOM_CENTER" formatType="DIGIT" sideChar="-"/></hp:ctrl>'
    )


class NavyHwpxReport:
    """Domain-agnostic modern Navy HWPX report builder."""

    def __init__(self, doc_title: str, base_hwpx: str = DEFAULT_BASE_HWPX):
        if not os.path.exists(base_hwpx):
            raise FileNotFoundError(f"Base HWPX template not found: {base_hwpx}")
        self.doc_title = doc_title
        self.base_hwpx = base_hwpx
        self._parts: list[str] = []
        self._prv_lines: list[str] = []
        self._tbl_id = 9500000
        self._pic_id = 9600000
        self._fig_counter = 0
        self._sec_pr_emitted = False
        self._img_by_path: dict[str, tuple[str, str, int, int]] = {}  # abspath -> (item_id, href, w, h)
        self._img_order: list[tuple[str, str, str]] = []  # (item_id, href, abspath)

    def _next_tbl(self) -> str:
        self._tbl_id += 1
        return str(self._tbl_id)

    def _next_pic(self) -> str:
        self._pic_id += 1
        return str(self._pic_id)

    def _consume_sec_pr(self) -> str:
        if not self._sec_pr_emitted:
            self._sec_pr_emitted = True
            return _make_sec_pr()
        return ""

    def _register_image(self, img_path: str) -> tuple[str, int, int]:
        ap = os.path.abspath(img_path)
        if not os.path.exists(ap):
            raise FileNotFoundError(f"Figure not found: {ap}")
        if ap in self._img_by_path:
            item_id, _, w, h = self._img_by_path[ap]
            return item_id, w, h
        idx = len(self._img_order) + 1
        ext = os.path.splitext(ap)[1].lower() or ".png"
        stem = os.path.splitext(os.path.basename(ap))[0]
        item_id = _safe_id(stem, idx)
        # Ensure unique item_id
        existing_ids = {x[0] for x in self._img_order}
        if item_id in existing_ids:
            item_id = f"{item_id}_{idx}"
        href = f"BinData/{item_id}{ext}"
        w, h = Image.open(ap).size
        self._img_by_path[ap] = (item_id, href, w, h)
        self._img_order.append((item_id, href, ap))
        return item_id, w, h

    def _pic_xml(self, item_id: str, w_hu: int, h_hu: int) -> str:
        pid = self._next_pic()
        cx, cy = w_hu // 2, h_hu // 2
        return (
            f'<hp:pic xmlns:hc="http://www.hancom.co.kr/hwpml/2011/core" id="{pid}" zOrder="0" '
            f'numberingType="PICTURE" textWrap="TOP_AND_BOTTOM" textFlow="BOTH_SIDES" lock="0" '
            f'dropcapstyle="None" href="" groupLevel="0" instid="{pid}" reverse="0">'
            f'<hp:offset x="0" y="0"/>'
            f'<hp:orgSz width="{w_hu}" height="{h_hu}"/>'
            f'<hp:curSz width="{w_hu}" height="{h_hu}"/>'
            f'<hp:flip horizontal="0" vertical="0"/>'
            f'<hp:rotationInfo angle="0" centerX="{cx}" centerY="{cy}" rotateimage="1"/>'
            f'<hp:renderingInfo>'
            f'<hc:transMatrix e1="1" e2="0" e3="0" e4="0" e5="1" e6="0"/>'
            f'<hc:scaMatrix e1="1" e2="0" e3="0" e4="0" e5="1" e6="0"/>'
            f'<hc:rotMatrix e1="1" e2="0" e3="0" e4="0" e5="1" e6="0"/>'
            f'</hp:renderingInfo>'
            f'<hp:imgRect><hc:pt0 x="0" y="0"/><hc:pt1 x="{w_hu}" y="0"/>'
            f'<hc:pt2 x="{w_hu}" y="{h_hu}"/><hc:pt3 x="0" y="{h_hu}"/></hp:imgRect>'
            f'<hp:imgClip left="0" right="{w_hu}" top="0" bottom="{h_hu}"/>'
            f'<hp:inMargin left="0" right="0" top="0" bottom="0"/>'
            f'<hp:imgDim dimwidth="{w_hu}" dimheight="{h_hu}"/>'
            f'<hc:img binaryItemIDRef="{item_id}" bright="0" contrast="0" effect="REAL_PIC" alpha="0"/>'
            f'<hp:effects/>'
            f'<hp:sz width="{w_hu}" widthRelTo="ABSOLUTE" height="{h_hu}" heightRelTo="ABSOLUTE" protect="0"/>'
            f'<hp:pos treatAsChar="1" affectLSpacing="0" flowWithText="1" allowOverlap="0" holdAnchorAndSO="0" '
            f'vertRelTo="PARA" horzRelTo="PARA" vertAlign="TOP" horzAlign="CENTER" vertOffset="0" horzOffset="0"/>'
            f'<hp:outMargin left="0" right="0" top="0" bottom="0"/>'
            f'</hp:pic>'
        )

    def _caption_para(self, fig_no: int, caption: str) -> str:
        prefix = f"그림 {fig_no}. "
        self._prv_lines.append(prefix + caption)
        return (
            f'<hp:p paraPrIDRef="9" styleIDRef="0">'
            f'<hp:run charPrIDRef="16"><hp:t>{_esc(prefix)}</hp:t></hp:run>'
            f'<hp:run charPrIDRef="14"><hp:t>{_esc(caption)}</hp:t></hp:run></hp:p>'
        )

    # ── Document building blocks ──────────────────────────────────────────────
    def add_title_banner(self, title: str, subtitle: str = "") -> None:
        self._prv_lines.append(title)
        if subtitle:
            self._prv_lines.append(subtitle)
        tid = self._next_tbl()
        sec_pr = self._consume_sec_pr()
        sub_xml = (
            f'<hp:p paraPrIDRef="10" styleIDRef="0"><hp:run charPrIDRef="20"><hp:t>{_esc(subtitle)}</hp:t></hp:run></hp:p>'
            if subtitle else ""
        )
        self._parts.append(
            f'  <hp:p paraPrIDRef="12" styleIDRef="0"><hp:run charPrIDRef="19">{sec_pr}'
            f'<hp:tbl id="{tid}" zOrder="0" numberingType="TABLE" textWrap="TOP_AND_BOTTOM" textFlow="BOTH_SIDES" '
            f'lock="0" dropcapstyle="None" pageBreak="CELL" repeatHeader="0" rowCnt="1" colCnt="1" cellSpacing="0" '
            f'borderFillIDRef="1" noAdjust="1">'
            f'<hp:sz width="{CONTENT_W}" widthRelTo="ABSOLUTE" height="4000" heightRelTo="ABSOLUTE" protect="0"/>'
            f'<hp:pos treatAsChar="1" affectLSpacing="0" flowWithText="1" allowOverlap="0" holdAnchorAndSO="0" '
            f'vertRelTo="PARA" horzRelTo="PARA" vertAlign="TOP" horzAlign="LEFT" vertOffset="0" horzOffset="0"/>'
            f'<hp:outMargin left="0" right="0" top="0" bottom="450"/>'
            f'<hp:inMargin left="140" right="140" top="140" bottom="140"/>'
            f'<hp:tr><hp:tc name="report_title" header="0" hasMargin="0" protect="0" editable="1" dirty="0" borderFillIDRef="5">'
            f'<hp:subList id="" textDirection="HORIZONTAL" lineWrap="BREAK" vertAlign="CENTER" linkListIDRef="0" '
            f'linkListNextIDRef="0" textWidth="0" textHeight="0" hasTextRef="0" hasNumRef="0">'
            f'<hp:p paraPrIDRef="10" styleIDRef="0"><hp:run charPrIDRef="19"><hp:t>{_esc(title)}</hp:t></hp:run></hp:p>'
            f'{sub_xml}'
            f'</hp:subList>'
            f'<hp:cellAddr colAddr="0" rowAddr="0"/><hp:cellSpan colSpan="1" rowSpan="1"/>'
            f'<hp:cellSz width="{CONTENT_W}" height="4000"/>'
            f'<hp:cellMargin left="240" right="240" top="260" bottom="240"/>'
            f'</hp:tc></hp:tr></hp:tbl></hp:run></hp:p>'
        )

    def add_callout(self, title: str, items: Sequence[str | tuple[str, str]]) -> None:
        self._prv_lines.append(title)
        tid = self._next_tbl()
        sec_pr = self._consume_sec_pr()
        p_xml = f'<hp:p paraPrIDRef="10" styleIDRef="0"><hp:run charPrIDRef="27"><hp:t>{_esc(title)}</hp:t></hp:run></hp:p>'
        for item in items:
            if isinstance(item, tuple):
                lead, rest = item
                self._prv_lines.append(lead + rest)
                p_xml += (
                    f'<hp:p paraPrIDRef="13" styleIDRef="0">'
                    f'<hp:run charPrIDRef="28"><hp:t>{_esc(lead)}</hp:t></hp:run>'
                    f'<hp:run charPrIDRef="26"><hp:t>{_esc(rest)}</hp:t></hp:run></hp:p>'
                )
            else:
                self._prv_lines.append(item)
                p_xml += f'<hp:p paraPrIDRef="13" styleIDRef="0"><hp:run charPrIDRef="26"><hp:t>{_esc(item)}</hp:t></hp:run></hp:p>'
        # v2.0 fix: compute realistic wrapped line count so callout NEVER overlaps Chapter 01 below
        import math
        wrapped_lines = 0
        for item in items:
            raw_txt = (item[0] + item[1]) if isinstance(item, tuple) else str(item)
            wrapped_lines += max(1, math.ceil(len(raw_txt) / 44.0))
        est_h = 1800 + wrapped_lines * 1450
        self._parts.append(
            f'  <hp:p paraPrIDRef="12" styleIDRef="0"><hp:run charPrIDRef="26">{sec_pr}'
            f'<hp:tbl id="{tid}" zOrder="0" numberingType="TABLE" textWrap="TOP_AND_BOTTOM" textFlow="BOTH_SIDES" '
            f'lock="0" dropcapstyle="None" pageBreak="CELL" repeatHeader="0" rowCnt="1" colCnt="1" cellSpacing="0" '
            f'borderFillIDRef="1" noAdjust="1">'
            f'<hp:sz width="{CONTENT_W}" widthRelTo="ABSOLUTE" height="{est_h}" heightRelTo="ABSOLUTE" protect="0"/>'
            f'<hp:pos treatAsChar="1" affectLSpacing="0" flowWithText="1" allowOverlap="0" holdAnchorAndSO="0" '
            f'vertRelTo="PARA" horzRelTo="PARA" vertAlign="TOP" horzAlign="LEFT" vertOffset="0" horzOffset="0"/>'
            f'<hp:outMargin left="0" right="0" top="120" bottom="520"/>'
            f'<hp:inMargin left="120" right="120" top="100" bottom="100"/>'
            f'<hp:tr><hp:tc name="callout_box" header="0" hasMargin="0" protect="0" editable="1" dirty="0" borderFillIDRef="6">'
            f'<hp:subList id="" textDirection="HORIZONTAL" lineWrap="BREAK" vertAlign="CENTER" linkListIDRef="0" '
            f'linkListNextIDRef="0" textWidth="0" textHeight="0" hasTextRef="0" hasNumRef="0">'
            f'{p_xml}'
            f'</hp:subList>'
            f'<hp:cellAddr colAddr="0" rowAddr="0"/><hp:cellSpan colSpan="1" rowSpan="1"/>'
            f'<hp:cellSz width="{CONTENT_W}" height="{est_h}"/>'
            f'<hp:cellMargin left="300" right="280" top="200" bottom="180"/>'
            f'</hp:tc></hp:tr></hp:tbl></hp:run></hp:p>'
        )

    def add_chapter(self, num_str: str, title: str) -> None:
        self._prv_lines.append(f"{num_str} {title}")
        tid = self._next_tbl()
        sec_pr = self._consume_sec_pr()
        w0, w1 = 2300, 320
        w2 = CONTENT_W - w0 - w1
        bar_h = 1800
        self._parts.append(
            f'  <hp:p paraPrIDRef="16" styleIDRef="0"><hp:run charPrIDRef="23">{sec_pr}'
            f'<hp:tbl id="{tid}" zOrder="0" numberingType="TABLE" textWrap="TOP_AND_BOTTOM" textFlow="BOTH_SIDES" '
            f'lock="0" dropcapstyle="None" pageBreak="CELL" repeatHeader="0" rowCnt="1" colCnt="3" cellSpacing="0" '
            f'borderFillIDRef="1" noAdjust="1">'
            f'<hp:sz width="{CONTENT_W}" widthRelTo="ABSOLUTE" height="{bar_h}" heightRelTo="ABSOLUTE" protect="0"/>'
            f'<hp:pos treatAsChar="1" affectLSpacing="0" flowWithText="1" allowOverlap="0" holdAnchorAndSO="0" '
            f'vertRelTo="PARA" horzRelTo="PARA" vertAlign="TOP" horzAlign="LEFT" vertOffset="0" horzOffset="0"/>'
            f'<hp:outMargin left="0" right="0" top="550" bottom="320"/>'
            f'<hp:inMargin left="80" right="80" top="80" bottom="80"/>'
            f'<hp:tr>'
            f'<hp:tc name="" header="0" hasMargin="0" protect="0" editable="1" dirty="0" borderFillIDRef="7">'
            f'<hp:subList id="" textDirection="HORIZONTAL" lineWrap="BREAK" vertAlign="CENTER" linkListIDRef="0" '
            f'linkListNextIDRef="0" textWidth="0" textHeight="0" hasTextRef="0" hasNumRef="0">'
            f'<hp:p paraPrIDRef="9" styleIDRef="0"><hp:run charPrIDRef="22"><hp:t>{_esc(num_str)}</hp:t></hp:run></hp:p>'
            f'</hp:subList><hp:cellAddr colAddr="0" rowAddr="0"/><hp:cellSpan colSpan="1" rowSpan="1"/>'
            f'<hp:cellSz width="{w0}" height="{bar_h}"/><hp:cellMargin left="60" right="60" top="60" bottom="60"/></hp:tc>'
            f'<hp:tc name="" header="0" hasMargin="0" protect="0" editable="1" dirty="0" borderFillIDRef="8">'
            f'<hp:subList id="" textDirection="HORIZONTAL" lineWrap="BREAK" vertAlign="CENTER" linkListIDRef="0" '
            f'linkListNextIDRef="0" textWidth="0" textHeight="0" hasTextRef="0" hasNumRef="0">'
            f'<hp:p paraPrIDRef="9" styleIDRef="0"><hp:run charPrIDRef="22"><hp:t></hp:t></hp:run></hp:p>'
            f'</hp:subList><hp:cellAddr colAddr="1" rowAddr="0"/><hp:cellSpan colSpan="1" rowSpan="1"/>'
            f'<hp:cellSz width="{w1}" height="{bar_h}"/><hp:cellMargin left="0" right="0" top="0" bottom="0"/></hp:tc>'
            f'<hp:tc name="chapter_title" header="0" hasMargin="0" protect="0" editable="1" dirty="0" borderFillIDRef="9">'
            f'<hp:subList id="" textDirection="HORIZONTAL" lineWrap="BREAK" vertAlign="CENTER" linkListIDRef="0" '
            f'linkListNextIDRef="0" textWidth="0" textHeight="0" hasTextRef="0" hasNumRef="0">'
            f'<hp:p paraPrIDRef="15" styleIDRef="0"><hp:run charPrIDRef="23"><hp:t>{_esc(title)}</hp:t></hp:run></hp:p>'
            f'</hp:subList><hp:cellAddr colAddr="2" rowAddr="0"/><hp:cellSpan colSpan="1" rowSpan="1"/>'
            f'<hp:cellSz width="{w2}" height="{bar_h}"/><hp:cellMargin left="100" right="100" top="60" bottom="60"/></hp:tc>'
            f'</hp:tr></hp:tbl></hp:run></hp:p>'
        )

    def add_section(self, title: str) -> None:
        self._prv_lines.append(title)
        sec_pr = self._consume_sec_pr()
        self._parts.append(
            f'  <hp:p paraPrIDRef="3" styleIDRef="0"><hp:run charPrIDRef="8">{sec_pr}<hp:t>{_esc(title)}</hp:t></hp:run></hp:p>'
        )

    def add_subsection(self, title: str) -> None:
        self._prv_lines.append(title)
        sec_pr = self._consume_sec_pr()
        self._parts.append(
            f'  <hp:p paraPrIDRef="4" styleIDRef="0"><hp:run charPrIDRef="27">{sec_pr}<hp:t>{_esc(title)}</hp:t></hp:run></hp:p>'
        )

    def add_paragraph(self, text: str) -> None:
        self._prv_lines.append(text)
        sec_pr = self._consume_sec_pr()
        self._parts.append(
            f'  <hp:p paraPrIDRef="0" styleIDRef="0"><hp:run charPrIDRef="26">{sec_pr}<hp:t>{_esc(text)}</hp:t></hp:run></hp:p>'
        )

    def add_table(self, headers: Sequence[str], rows: Sequence[Sequence[str]],
                  col_ratios: Sequence[float], hl_row: int | None = None,
                  aligns: Sequence[str] | None = None) -> None:
        tid = self._next_tbl()
        sec_pr = self._consume_sec_pr()
        ncols = len(headers)
        nrows = len(rows) + 1
        col_ws = [int(CONTENT_W * r) for r in col_ratios]
        col_ws[-1] += CONTENT_W - sum(col_ws)
        head_h, row_h = 1450, 1320
        tot_h = head_h + row_h * len(rows)

        tr_xmls = []
        tcs = []
        for j, htxt in enumerate(headers):
            al_pr = {"L": "10", "C": "9", "R": "11"}.get(aligns[j], "9") if aligns else "9"
            tcs.append(
                f'<hp:tc name="" header="1" hasMargin="0" protect="0" editable="1" dirty="0" borderFillIDRef="11">'
                f'<hp:subList id="" textDirection="HORIZONTAL" lineWrap="BREAK" vertAlign="CENTER" linkListIDRef="0" '
                f'linkListNextIDRef="0" textWidth="0" textHeight="0" hasTextRef="0" hasNumRef="0">'
                f'<hp:p paraPrIDRef="{al_pr}" styleIDRef="0"><hp:run charPrIDRef="18"><hp:t>{_esc(htxt)}</hp:t></hp:run></hp:p>'
                f'</hp:subList><hp:cellAddr colAddr="{j}" rowAddr="0"/><hp:cellSpan colSpan="1" rowSpan="1"/>'
                f'<hp:cellSz width="{col_ws[j]}" height="{head_h}"/><hp:cellMargin left="110" right="110" top="85" bottom="85"/></hp:tc>'
            )
        tr_xmls.append("<hp:tr>" + "".join(tcs) + "</hp:tr>")

        for i, row in enumerate(rows):
            is_hl = (hl_row is not None and i == hl_row)
            bf = "4" if is_hl else ("2" if i % 2 == 0 else "3")
            tcs = []
            for j, val in enumerate(row):
                cp = "30" if (is_hl or j == 0) else "29"
                al_pr = {"L": "10", "C": "9", "R": "11"}.get(aligns[j], "9") if aligns else "9"
                tcs.append(
                    f'<hp:tc name="" header="0" hasMargin="0" protect="0" editable="1" dirty="0" borderFillIDRef="{bf}">'
                    f'<hp:subList id="" textDirection="HORIZONTAL" lineWrap="BREAK" vertAlign="CENTER" linkListIDRef="0" '
                    f'linkListNextIDRef="0" textWidth="0" textHeight="0" hasTextRef="0" hasNumRef="0">'
                    f'<hp:p paraPrIDRef="{al_pr}" styleIDRef="0"><hp:run charPrIDRef="{cp}"><hp:t>{_esc(val)}</hp:t></hp:run></hp:p>'
                    f'</hp:subList><hp:cellAddr colAddr="{j}" rowAddr="{i+1}"/><hp:cellSpan colSpan="1" rowSpan="1"/>'
                    f'<hp:cellSz width="{col_ws[j]}" height="{row_h}"/><hp:cellMargin left="110" right="110" top="75" bottom="75"/></hp:tc>'
                )
            tr_xmls.append("<hp:tr>" + "".join(tcs) + "</hp:tr>")

        self._parts.append(
            f'  <hp:p paraPrIDRef="12" styleIDRef="0"><hp:run charPrIDRef="29">{sec_pr}'
            f'<hp:tbl id="{tid}" zOrder="0" numberingType="TABLE" textWrap="TOP_AND_BOTTOM" textFlow="BOTH_SIDES" '
            f'lock="0" dropcapstyle="None" pageBreak="CELL" repeatHeader="1" rowCnt="{nrows}" colCnt="{ncols}" cellSpacing="0" '
            f'borderFillIDRef="1" noAdjust="1">'
            f'<hp:sz width="{CONTENT_W}" widthRelTo="ABSOLUTE" height="{tot_h}" heightRelTo="ABSOLUTE" protect="0"/>'
            f'<hp:pos treatAsChar="1" affectLSpacing="0" flowWithText="1" allowOverlap="0" holdAnchorAndSO="0" '
            f'vertRelTo="PARA" horzRelTo="PARA" vertAlign="TOP" horzAlign="LEFT" vertOffset="0" horzOffset="0"/>'
            f'<hp:outMargin left="0" right="0" top="120" bottom="280"/>'
            f'<hp:inMargin left="80" right="80" top="60" bottom="60"/>'
            + "".join(tr_xmls) +
            f'</hp:tbl></hp:run></hp:p>'
        )

    def add_figure(self, img_path: str, caption: str, target_w: int = 44000, max_h: int = 29000) -> None:
        import re as _re
        caption = _re.sub(r"^그림\s*\d+\.\s*", "", caption.strip())
        self._fig_counter += 1
        item_id, iw, ih = self._register_image(img_path)
        w_hu = target_w
        h_hu = int(w_hu * ih / iw)
        if h_hu > max_h:
            h_hu = max_h
            w_hu = int(h_hu * iw / ih)
        tid = self._next_tbl()
        sec_pr = self._consume_sec_pr()
        cell_h = h_hu + 2000
        self._parts.append(
            f'  <hp:p paraPrIDRef="12" styleIDRef="0"><hp:run charPrIDRef="14">{sec_pr}'
            f'<hp:tbl id="{tid}" zOrder="0" numberingType="TABLE" textWrap="TOP_AND_BOTTOM" textFlow="BOTH_SIDES" '
            f'lock="0" dropcapstyle="None" pageBreak="CELL" repeatHeader="0" rowCnt="1" colCnt="1" cellSpacing="0" '
            f'borderFillIDRef="1" noAdjust="1">'
            f'<hp:sz width="{CONTENT_W}" widthRelTo="ABSOLUTE" height="{cell_h}" heightRelTo="ABSOLUTE" protect="0"/>'
            f'<hp:pos treatAsChar="1" affectLSpacing="0" flowWithText="1" allowOverlap="0" holdAnchorAndSO="0" '
            f'vertRelTo="PARA" horzRelTo="PARA" vertAlign="TOP" horzAlign="LEFT" vertOffset="0" horzOffset="0"/>'
            f'<hp:outMargin left="0" right="0" top="80" bottom="220"/>'
            f'<hp:inMargin left="80" right="80" top="80" bottom="80"/>'
            f'<hp:tr><hp:tc name="" header="0" hasMargin="0" protect="0" editable="1" dirty="0" borderFillIDRef="13">'
            f'<hp:subList id="" textDirection="HORIZONTAL" lineWrap="BREAK" vertAlign="CENTER" linkListIDRef="0" '
            f'linkListNextIDRef="0" textWidth="0" textHeight="0" hasTextRef="0" hasNumRef="0">'
            f'<hp:p paraPrIDRef="9" styleIDRef="0"><hp:run charPrIDRef="14">{self._pic_xml(item_id, w_hu, h_hu)}</hp:run></hp:p>'
            f'{self._caption_para(self._fig_counter, caption)}'
            f'</hp:subList><hp:cellAddr colAddr="0" rowAddr="0"/><hp:cellSpan colSpan="1" rowSpan="1"/>'
            f'<hp:cellSz width="{CONTENT_W}" height="{cell_h}"/>'
            f'<hp:cellMargin left="200" right="200" top="160" bottom="150"/></hp:tc></hp:tr></hp:tbl></hp:run></hp:p>'
        )

    def add_figure_grid(self, items: Sequence[tuple[str, str]], cols: int = 2) -> None:
        import re as _re
        if cols == 1:
            for fpath, cap in items:
                self.add_figure(fpath, cap, target_w=CONTENT_W - 600, max_h=30000)
            return
        for row_start in range(0, len(items), cols):
            chunk = items[row_start:row_start + cols]
            if len(chunk) == 1 and cols == 2:
                self.add_figure(chunk[0][0], chunk[0][1], target_w=34000, max_h=22000)
                continue
            tid = self._next_tbl()
            sec_pr = self._consume_sec_pr()
            cell_w = CONTENT_W // cols
            col_ws = [cell_w] * cols
            col_ws[-1] += CONTENT_W - sum(col_ws)
            img_max_w = col_ws[0] - 800
            img_max_h = 16000
            tcs = []
            max_cell_h = 0
            for j, (fpath, cap) in enumerate(chunk):
                self._fig_counter += 1
                item_id, iw, ih = self._register_image(fpath)
                w_hu = img_max_w
                h_hu = int(w_hu * ih / iw)
                if h_hu > img_max_h:
                    h_hu = img_max_h
                    w_hu = int(h_hu * iw / ih)
                cell_h = h_hu + 2100
                if cell_h > max_cell_h:
                    max_cell_h = cell_h
                clean_cap = _re.sub(r"^그림\s*\d+\.\s*", "", cap.strip())
                tcs.append(
                    f'<hp:tc name="" header="0" hasMargin="0" protect="0" editable="1" dirty="0" borderFillIDRef="13">'
                    f'<hp:subList id="" textDirection="HORIZONTAL" lineWrap="BREAK" vertAlign="CENTER" linkListIDRef="0" '
                    f'linkListNextIDRef="0" textWidth="0" textHeight="0" hasTextRef="0" hasNumRef="0">'
                    f'<hp:p paraPrIDRef="9" styleIDRef="0"><hp:run charPrIDRef="14">{self._pic_xml(item_id, w_hu, h_hu)}</hp:run></hp:p>'
                    f'{self._caption_para(self._fig_counter, clean_cap)}'
                    f'</hp:subList><hp:cellAddr colAddr="{j}" rowAddr="0"/><hp:cellSpan colSpan="1" rowSpan="1"/>'
                    f'<hp:cellSz width="{col_ws[j]}" height="{cell_h}"/>'
                    f'<hp:cellMargin left="200" right="200" top="150" bottom="150"/></hp:tc>'
                )
            self._parts.append(
                f'  <hp:p paraPrIDRef="12" styleIDRef="0"><hp:run charPrIDRef="14">{sec_pr}'
                f'<hp:tbl id="{tid}" zOrder="0" numberingType="TABLE" textWrap="TOP_AND_BOTTOM" textFlow="BOTH_SIDES" '
                f'lock="0" dropcapstyle="None" pageBreak="CELL" repeatHeader="0" rowCnt="1" colCnt="{cols}" cellSpacing="0" '
                f'borderFillIDRef="1" noAdjust="1">'
                f'<hp:sz width="{CONTENT_W}" widthRelTo="ABSOLUTE" height="{max_cell_h}" heightRelTo="ABSOLUTE" protect="0"/>'
                f'<hp:pos treatAsChar="1" affectLSpacing="0" flowWithText="1" allowOverlap="0" holdAnchorAndSO="0" '
                f'vertRelTo="PARA" horzRelTo="PARA" vertAlign="TOP" horzAlign="LEFT" vertOffset="0" horzOffset="0"/>'
                f'<hp:outMargin left="0" right="0" top="70" bottom="200"/>'
                f'<hp:inMargin left="60" right="60" top="60" bottom="60"/>'
                f'<hp:tr>{"".join(tcs)}</hp:tr></hp:tbl></hp:run></hp:p>'
            )

    def save(self, out_path: str) -> None:
        section0_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes" ?>\n'
            '<hs:sec xmlns:hs="http://www.hancom.co.kr/hwpml/2011/section" '
            'xmlns:hp="http://www.hancom.co.kr/hwpml/2011/paragraph">\n'
            + "\n".join(self._parts)
            + "\n</hs:sec>\n"
        )
        manifest_items = [
            '    <opf:item id="header" href="Contents/header.xml" media-type="application/xml"/>',
            '    <opf:item id="section0" href="Contents/section0.xml" media-type="application/xml"/>',
        ]
        for item_id, href, _ in self._img_order:
            ext = os.path.splitext(href)[1].lower()
            mtype = "image/jpeg" if ext in (".jpg", ".jpeg") else "image/png"
            manifest_items.append(
                f'    <opf:item id="{_esc(item_id)}" href="{_esc(href)}" media-type="{mtype}" isEmbeded="1"/>'
            )
        content_hpf = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes" ?>\n'
            '<opf:package xmlns:opf="http://www.idpf.org/2007/opf/" '
            'xmlns:hpf="http://www.hancom.co.kr/schema/2011/hpf" '
            'xmlns:hh="http://www.hancom.co.kr/hwpml/2011/head">\n'
            '  <opf:metadata>\n'
            '    <opf:meta name="generator" content="csbl-matched-report-pptx-hwpx"/>\n'
            f'    <opf:meta name="title" content="{_esc(self.doc_title)}"/>\n'
            '  </opf:metadata>\n'
            '  <opf:manifest>\n'
            + "\n".join(manifest_items) + "\n"
            '  </opf:manifest>\n'
            '  <opf:spine>\n'
            '    <opf:itemref idref="header" linear="no"/>\n'
            '    <opf:itemref idref="section0" linear="yes"/>\n'
            '  </opf:spine>\n'
            '</opf:package>\n'
        )
        with zipfile.ZipFile(self.base_hwpx, "r") as tz:
            header_xml = tz.read("Contents/header.xml")
            container_xml = tz.read("META-INF/container.xml")

        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        with zipfile.ZipFile(out_path, "w") as zout:
            zout.writestr("mimetype", b"application/hwp+zip", compress_type=zipfile.ZIP_STORED)
            zout.writestr("META-INF/container.xml", container_xml, compress_type=zipfile.ZIP_DEFLATED)
            zout.writestr("Contents/content.hpf", content_hpf.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            zout.writestr("Contents/header.xml", header_xml, compress_type=zipfile.ZIP_DEFLATED)
            zout.writestr("Contents/section0.xml", section0_xml.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            zout.writestr("Preview/PrvText.txt", "\n".join(self._prv_lines).encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            for _, href, fpath in self._img_order:
                zout.write(fpath, href, compress_type=zipfile.ZIP_STORED)
