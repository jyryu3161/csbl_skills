#!/usr/bin/env bash
# Render a PPTX file to PDF and per-slide PNGs using LibreOffice with macOS Korean fontconfig.
set -euo pipefail

if [ "$#" -lt 2 ]; then
  echo "Usage: $0 <input.pptx> <output_dir> [dpi]" >&2
  exit 1
fi

INPUT_PPTX="$1"
OUT_DIR="$2"
DPI="${3:-120}"

mkdir -p "$OUT_DIR"

# Create temporary fontconfig pointing to macOS system Korean fonts (Nanum Gothic, Apple SD Gothic Neo)
FC_CONF="/tmp/matched_report_fonts.conf"
cat << 'EOF' > "$FC_CONF"
<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "fonts.dtd">
<fontconfig>
  <dir>/System/Library/Fonts</dir>
  <dir>/Library/Fonts</dir>
  <dir>/System/Library/AssetsV2/com_apple_MobileAsset_Font7</dir>
  <cachedir>/tmp/fc-cache</cachedir>
</fontconfig>
EOF

FONTCONFIG_FILE="$FC_CONF" soffice \
  -env:UserInstallation=file:///tmp/lo_profile_matched_report \
  --headless --convert-to pdf --outdir "$OUT_DIR" "$INPUT_PPTX"

PDF_NAME="$(basename "${INPUT_PPTX%.*}").pdf"
PDF_PATH="$OUT_DIR/$PDF_NAME"

if command -v pdffonts >/dev/null 2>&1; then
  echo "=== Embedded PDF fonts ==="
  pdffonts "$PDF_PATH" | head -20
fi

rm -f "$OUT_DIR"/slide-*.png
pdftoppm -png -r "$DPI" "$PDF_PATH" "$OUT_DIR/slide"
COUNT=$(ls "$OUT_DIR"/slide-*.png | wc -l | tr -d ' ')
echo "Rendered $COUNT slide PNGs to $OUT_DIR"
