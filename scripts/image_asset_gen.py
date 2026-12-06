#!/usr/bin/env python3
"""image_asset_gen — Unified .env-driven transparent biomedical illustration generator (OpenAI GPT-Image or Gemini Imagen).

Usage:
  python3 scripts/image_asset_gen.py --provider openai|gemini|auto \
      --prompt "human liver organoid cross-section" --out assets/organoid.png [--size 1024x1024]
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import env_loader  # noqa: E402

BIOMED_TEMPLATE = (
    "Isolated clean scientific illustration of {subject}, refined semi-flat biomedical infographic style "
    "with gentle 3D shading, palette harmonized with navy #1C5488, blue #2682BC, teal #157A6E, and neutral greys, "
    "consistent three-quarter view, centered with generous margin, NO text, NO labels, NO arrows, NO background."
)


def gen_openai(prompt: str, out_path: str, size: str = "1024x1024", transparent: bool = True) -> dict:
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set. Add it to `.env` (see `.env.example`).")
    model = os.environ.get("OPENAI_IMAGE_MODEL", "gpt-image-1").strip()
    payload = {
        "model": model,
        "prompt": prompt,
        "size": size,
        "n": 1,
    }
    if transparent:
        payload["background"] = "transparent"
        payload["output_format"] = "png"
    req = urllib.request.Request(
        "https://api.openai.com/v1/images/generations",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    b64 = data["data"][0].get("b64_json")
    if not b64:
        url = data["data"][0]["url"]
        img_bytes = urllib.request.urlopen(url, timeout=120).read()
    else:
        img_bytes = base64.b64decode(b64)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(img_bytes)
    return {"provider": "openai", "model": model, "out": out_path, "bytes": len(img_bytes)}


def gen_gemini(prompt: str, out_path: str) -> dict:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set. Add it to `.env` (see `.env.example`).")
    model = os.environ.get("GEMINI_IMAGE_MODEL", "imagen-3.0-generate-002").strip()
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:predict?key={api_key}"
    payload = {"instances": [{"prompt": prompt}], "parameters": {"sampleCount": 1, "aspectRatio": "1:1"}}
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    b64 = data["predictions"][0]["bytesBase64Encoded"]
    img_bytes = base64.b64decode(b64)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(img_bytes)
    return {"provider": "gemini", "model": model, "out": out_path, "bytes": len(img_bytes)}


def main():
    env_loader.load_csbl_env()
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", choices=["auto", "openai", "gemini"], default="auto")
    ap.add_argument("--prompt", required=True, help="Subject or full prompt")
    ap.add_argument("--raw-prompt", action="store_true", help="Do not wrap in BIOMED_TEMPLATE")
    ap.add_argument("--out", required=True)
    ap.add_argument("--size", default="1024x1024")
    ap.add_argument("--opaque", action="store_true")
    args = ap.parse_args()

    full_prompt = args.prompt if args.raw_prompt else BIOMED_TEMPLATE.format(subject=args.prompt)
    prov = args.provider
    if prov == "auto":
        prov = "openai" if os.environ.get("OPENAI_API_KEY") else ("gemini" if os.environ.get("GEMINI_API_KEY") else "openai")

    res = gen_openai(full_prompt, args.out, args.size, not args.opaque) if prov == "openai" else gen_gemini(full_prompt, args.out)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
