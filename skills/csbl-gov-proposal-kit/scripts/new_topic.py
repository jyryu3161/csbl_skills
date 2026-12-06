#!/usr/bin/env python3
"""새 주제 폴더를 완성 예시에서 복사해 만든다. 어느 폴더에서든(다른 프로젝트 포함) 쓸 수 있다.

빌드 스크립트의 키트 경로를 이 키트의 실제 경로로 고정하므로, 새 폴더가 키트와 떨어져 있어도 빌드된다.
  python3 <키트>/scripts/new_topic.py <새 주제 폴더> [--from <예시 폴더>]
복사하지 않는 것: out/(산출물), 평가/(채점 기록), __pycache__
"""
import argparse
import os
import shutil
import sys

KIT = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
DEFAULT_SRC = os.path.join(os.path.dirname(KIT), "examples", "동물대체시험법_필요성")
REL_KIT = 'os.path.join(HERE, "..", "..", "gov-proposal-kit")'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dest", help="만들 주제 폴더(없어야 함)")
    ap.add_argument("--from", dest="src", default=DEFAULT_SRC, help="복사할 예시 폴더(기본: 동물대체시험법 예시)")
    a = ap.parse_args()

    src, dest = os.path.abspath(a.src), os.path.abspath(a.dest)
    if not os.path.isfile(os.path.join(src, "content.json")):
        sys.exit(f"예시 폴더를 찾지 못함: {src}")
    if os.path.exists(dest):
        sys.exit(f"이미 있는 폴더: {dest}")
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns("out", "평가", "__pycache__", ".DS_Store"))
    os.makedirs(os.path.join(dest, "out"))

    for name in sorted(os.listdir(dest)):
        if name.startswith("build_") and name.endswith(".py"):
            p = os.path.join(dest, name)
            s = open(p, encoding="utf-8").read()
            if REL_KIT in s:
                open(p, "w", encoding="utf-8").write(s.replace(REL_KIT, repr(KIT)))

    print(f"새 주제 폴더: {dest}\n키트: {KIT}\n다음 순서:")
    print("  1) facts.md에 수치·연도·제도명을 출처와 함께 적는다(확인 못 한 값은 ○○)")
    print("  2) content.json의 figure·figure_deck·document·deck 절을 고친다")
    print("     file_stem(파일 이름)을 바꾸면 eval.json의 out/ 경로도 같은 이름으로 바꾼다")
    print(f"  3) python3 {os.path.join(KIT, 'scripts', 'evaluate.py')} {dest} --round 1 --judges claude,codex")


if __name__ == "__main__":
    main()
