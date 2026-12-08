#!/usr/bin/env bash
# Render an English Academic Seminar PPTX to PDF and per-slide PNGs via LibreOffice.
set -euo pipefail

if [ "$#" -lt 2 ]; then
  echo "Usage: $0 <input.pptx> <output_dir> [dpi]" >&2
  exit 1
fi

INPUT_PPTX="$1"
OUT_DIR="$2"
DPI="${3:-130}"

mkdir -p "$OUT_DIR"

FC_CONF="/tmp/csbl_seminar_en_fonts.conf"
cat << EOF > "$FC_CONF"
<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "fonts.dtd">
<fontconfig>
  <dir>/System/Library/Fonts</dir>
  <dir>/System/Library/Fonts/Supplemental</dir>
  <dir>/Library/Fonts</dir>
  <cachedir>/tmp/fc-cache-csbl-en</cachedir>
</fontconfig>
EOF

FONTCONFIG_FILE="$FC_CONF" soffice \
  -env:UserInstallation=file:///tmp/lo_profile_csbl_seminar_en \
  --headless --convert-to pdf --outdir "$OUT_DIR" "$INPUT_PPTX"

PDF_NAME="$(basename "${INPUT_PPTX%.*}").pdf"
PDF_PATH="$OUT_DIR/$PDF_NAME"

if command -v pdffonts >/dev/null 2>&1; then
  echo "=== Embedded PDF fonts ==="
  pdffonts "$PDF_PATH" | head -25
fi

rm -f "$OUT_DIR"/slide-*.png
pdftoppm -png -r "$DPI" "$PDF_PATH" "$OUT_DIR/slide"
COUNT=$(ls "$OUT_DIR"/slide-*.png | wc -l | tr -d ' ')
echo "Rendered $COUNT slide PNGs to $OUT_DIR"
