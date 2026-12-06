#!/usr/bin/env python3
"""
Validate an HWPX (OWPML) archive for Hancom Hangul compatibility,
optional modern typography & prose-consistency rules (--check-modern),
and optional 1:1 figure-count parity against a matched PPTX deck (--pptx).
"""
import argparse
import re
import sys
import zipfile
import xml.etree.ElementTree as ET

LEGACY_GOV_FONTS = ("HY헤드라인", "HY견고딕", "함초롬바탕", "한컴돋움")


def validate_hwpx(hwpx_path: str, pptx_path: str | None = None, check_modern: bool = False) -> None:
    with zipfile.ZipFile(hwpx_path, "r") as z:
        infos = z.infolist()
        if not infos or infos[0].filename != "mimetype":
            raise AssertionError(f"First ZIP entry must be 'mimetype', got {infos[0].filename if infos else None}")
        if infos[0].compress_type != zipfile.ZIP_STORED:
            raise AssertionError("mimetype entry must be stored uncompressed (ZIP_STORED)")
        if z.read("mimetype") != b"application/hwp+zip":
            raise AssertionError(f"Unexpected mimetype content: {z.read('mimetype')!r}")

        names = set(z.namelist())
        required = ["META-INF/container.xml", "Contents/content.hpf", "Contents/header.xml", "Contents/section0.xml"]
        for req in required:
            if req not in names:
                raise AssertionError(f"Missing required entry: {req}")

        header_raw = z.read("Contents/header.xml").decode("utf-8")
        hpf = ET.fromstring(z.read("Contents/content.hpf"))
        header = ET.fromstring(header_raw)
        sec = ET.fromstring(z.read("Contents/section0.xml"))
        ET.fromstring(z.read("META-INF/container.xml"))

        def collect_ids(root, suffix):
            return {el.attrib["id"] for el in root.iter() if el.tag.endswith(suffix) and "id" in el.attrib}

        valid_char = collect_ids(header, "}charPr")
        valid_para = collect_ids(header, "}paraPr")
        valid_bf = collect_ids(header, "}borderFill")
        valid_sty = collect_ids(header, "}style")

        for el in sec.iter():
            for attr, valid_set in [
                ("charPrIDRef", valid_char),
                ("paraPrIDRef", valid_para),
                ("borderFillIDRef", valid_bf),
                ("styleIDRef", valid_sty),
            ]:
                if attr in el.attrib and el.attrib[attr] not in valid_set:
                    raise AssertionError(f"Invalid {attr}={el.attrib[attr]} not defined in header.xml")

        manifest_imgs = {}
        for item in hpf.iter():
            if item.tag.endswith("}item") and item.attrib.get("media-type", "").startswith("image/"):
                href = item.attrib["href"]
                if href not in names:
                    raise AssertionError(f"Manifest image missing in ZIP: {href}")
                manifest_imgs[item.attrib["id"]] = href

        used_refs = []
        pic_ids = []
        tbl_ids = []
        for el in sec.iter():
            if el.tag.endswith("}img"):
                ref = el.attrib["binaryItemIDRef"]
                if ref not in manifest_imgs:
                    raise AssertionError(f"Unregistered binaryItemIDRef: {ref}")
                used_refs.append(ref)
            elif el.tag.endswith("}pic"):
                pic_ids.append(el.attrib["id"])
            elif el.tag.endswith("}tbl"):
                tbl_ids.append(el.attrib["id"])

        if len(pic_ids) != len(set(pic_ids)):
            raise AssertionError("Duplicate <hp:pic> id detected")
        if len(tbl_ids) != len(set(tbl_ids)):
            raise AssertionError("Duplicate <hp:tbl> id detected")
        unused = set(manifest_imgs.keys()) - set(used_refs)
        if unused:
            raise AssertionError(f"Unused manifest images: {sorted(unused)[:5]}")

        print(f"[PASS] HWPX valid: {hwpx_path}")
        print(f"       tables={len(tbl_ids)}, pictures={len(used_refs)} (unique={len(set(used_refs))}), style_refs=OK")

        if check_modern:
            for bad in LEGACY_GOV_FONTS:
                if bad in header_raw:
                    raise AssertionError(f"Legacy government font detected in header.xml: {bad}")
            paras = [
                "".join(t.text or "" for t in p.iter() if t.tag.endswith("}t")).strip()
                for p in sec.iter() if p.tag.endswith("}p")
            ]
            stray = [t for t in paras if re.search(r"[가-힣](함|임|됨)\.", t)]
            if stray:
                raise AssertionError(f"Mixed 개조식 endings found in HWPX ({len(stray)}): {stray[:3]}")
            print("[PASS] Modern typography (no legacy gov fonts) & consistent prose verified")

    if pptx_path:
        from pptx import Presentation
        prs = Presentation(pptx_path)
        pptx_pics = sum(1 for s in prs.slides for sh in s.shapes if sh.shape_type == 13)
        print(f"[INFO] PPTX: {pptx_path} -> slides={len(prs.slides)}, pictures={pptx_pics}")
        if pptx_pics != len(used_refs):
            raise AssertionError(f"Figure count mismatch: PPTX={pptx_pics} vs HWPX={len(used_refs)}")
        print(f"[PASS] 1:1 figure parity verified ({pptx_pics}/{len(used_refs)})")


def main():
    parser = argparse.ArgumentParser(description="Validate HWPX archive, modern style, and optional PPTX parity.")
    parser.add_argument("hwpx", help="Path to HWPX file")
    parser.add_argument("--pptx", default=None, help="Optional matched PPTX file for figure parity check")
    parser.add_argument("--check-modern", action="store_true",
                        help="Verify no legacy government fonts and consistent prose endings")
    args = parser.parse_args()
    try:
        validate_hwpx(args.hwpx, args.pptx, check_modern=args.check_modern)
    except Exception as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
