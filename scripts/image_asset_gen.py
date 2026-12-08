#!/usr/bin/env python3
"""image_asset_gen — Unified .env-driven latest-model biomedical illustration generator
(OpenAI GPT Image 2.6+ auto-discovery: Sunburst / Flare, or Gemini Imagen).

Always resolves the latest OpenAI GPT Image model dynamically via `/v1/models` when
`OPENAI_IMAGE_MODEL=auto` (default), falling back to curated `gpt-image-2.6-sunburst`
(flagship detail/consistency) or `gpt-image-2.6-flare` (fast iteration).
Legacy deprecated IDs (`gpt-image-1`, `gpt-image-1.5`, `gpt-image-1-mini`, `dall-e-*`)
are automatically upgraded unless `--allow-legacy` is explicitly passed.

Usage:
  python3 scripts/image_asset_gen.py --prompt "human liver organoid cross-section" \\
      --out assets/organoid.png [--tier sunburst|flare] [--quality high|medium|low]
  python3 scripts/image_asset_gen.py --list-models [--tier sunburst|flare]
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

sys.path.insert(0, str(Path(__file__).resolve().parent))
import env_loader  # noqa: E402

DEFAULT_OPENAI_MODELS: dict[str, str] = {
    "sunburst": "gpt-image-2.6-sunburst",
    "flare": "gpt-image-2.6-flare",
}
DEFAULT_OPENAI_TIER = "sunburst"

# Retired / legacy OpenAI image model IDs that must not be used silently
DEPRECATED_OPENAI_IMAGE_RE = re.compile(
    r"^(?:gpt-image-1(?:\.\d+)?(?:-mini)?|chatgpt-image-latest|dall-e-[23])$",
    re.I,
)
GPT_IMAGE_VER_RE = re.compile(
    r"^gpt-image-(\d+)(?:\.(\d+))?(?:-(sunburst|flare))?(?:-(\d{4}-\d{2}-\d{2}))?$",
    re.I,
)

BIOMED_TEMPLATE = (
    "Isolated clean scientific illustration of {subject}, refined semi-flat biomedical infographic style "
    "with gentle 3D shading, palette harmonized with navy #1C5488, blue #2682BC, teal #157A6E, and neutral greys, "
    "consistent three-quarter view, centered with generous margin, NO text, NO labels, NO arrows, NO background."
)


def fetch_openai_model_ids(api_key: str, timeout: float = 10.0) -> list[str]:
    """Query OpenAI `/v1/models` to discover available GPT Image model IDs."""
    if not api_key:
        return []
    req = urllib.request.Request(
        "https://api.openai.com/v1/models",
        headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return [str(item.get("id", "")).strip() for item in (data.get("data") or []) if item.get("id")]


def select_latest_openai_image_model(model_ids: list[str], tier: str = DEFAULT_OPENAI_TIER) -> str | None:
    """Pick the highest-version `gpt-image-2+` model matching `tier` (`sunburst` or `flare`)."""
    req_tier = (tier or DEFAULT_OPENAI_TIER).strip().lower()
    if req_tier not in DEFAULT_OPENAI_MODELS:
        req_tier = DEFAULT_OPENAI_TIER

    ranked: list[tuple[tuple[int, int, int, int, int], str]] = []
    for mid in model_ids:
        m = GPT_IMAGE_VER_RE.match(mid.strip())
        if not m:
            continue
        major = int(m.group(1))
        minor = int(m.group(2) or 0)
        if major < 2:
            # Skip deprecated 1.x series
            continue
        mtier = (m.group(3) or "").lower()
        is_snapshot = 1 if m.group(4) else 0
        tier_match = 1 if mtier == req_tier else 0
        prefer_sunburst_tie = 1 if mtier == "sunburst" else 0
        # Sort key: highest (major, minor), matching tier, rolling alias over dated snapshot, sunburst tie-break
        key = (major, minor, tier_match, 1 - is_snapshot, prefer_sunburst_tie)
        ranked.append((key, mid.strip()))

    if not ranked:
        return None
    ranked.sort(key=lambda x: x[0], reverse=True)
    return ranked[0][1]


def resolve_openai_image_model(
    requested_model: str | None = None,
    tier: str | None = None,
    api_key: str = "",
    allow_legacy: bool = False,
    fetch_models_fn: Callable[[str], list[str]] | None = None,
) -> dict[str, Any]:
    """Resolve the active OpenAI image model, auto-discovering latest `gpt-image-2+` and upgrading legacy IDs."""
    req_tier = (tier or os.environ.get("OPENAI_IMAGE_TIER", DEFAULT_OPENAI_TIER)).strip().lower()
    if req_tier not in DEFAULT_OPENAI_MODELS:
        req_tier = DEFAULT_OPENAI_TIER

    raw_model = (requested_model if requested_model is not None else os.environ.get("OPENAI_IMAGE_MODEL", "auto")).strip()
    upgraded_from = ""

    if raw_model and DEPRECATED_OPENAI_IMAGE_RE.match(raw_model):
        if not allow_legacy:
            upgraded_from = raw_model
            raw_model = "auto"
        else:
            return {
                "model": raw_model,
                "tier": req_tier,
                "source": "explicit_legacy_override",
                "upgraded_from": "",
                "discovered_models": [],
            }

    if not raw_model or raw_model.lower() in {"auto", "latest"}:
        fetcher = fetch_models_fn or fetch_openai_model_ids
        discovered: list[str] = []
        if api_key:
            try:
                all_ids = fetcher(api_key)
                discovered = sorted({mid for mid in all_ids if GPT_IMAGE_VER_RE.match(mid) and not DEPRECATED_OPENAI_IMAGE_RE.match(mid)})
                picked = select_latest_openai_image_model(all_ids, tier=req_tier)
                if picked:
                    return {
                        "model": picked,
                        "tier": req_tier,
                        "source": "live_models_api",
                        "upgraded_from": upgraded_from,
                        "discovered_models": discovered,
                    }
            except Exception:
                pass
        return {
            "model": DEFAULT_OPENAI_MODELS[req_tier],
            "tier": req_tier,
            "source": "curated_latest_2.6",
            "upgraded_from": upgraded_from,
            "discovered_models": discovered,
        }

    return {
        "model": raw_model,
        "tier": req_tier,
        "source": "explicit_model",
        "upgraded_from": upgraded_from,
        "discovered_models": [],
    }


def gen_openai(
    prompt: str,
    out_path: str,
    size: str = "1024x1024",
    transparent: bool = True,
    model: str | None = None,
    tier: str | None = None,
    quality: str = "",
    complexity: str = "",
    output_format: str = "png",
    allow_legacy: bool = False,
) -> dict[str, Any]:
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set. Add it to `.env` (see `.env.example`).")

    resolved = resolve_openai_image_model(
        requested_model=model,
        tier=tier,
        api_key=api_key,
        allow_legacy=allow_legacy,
    )
    active_model = resolved["model"]
    if resolved["upgraded_from"]:
        print(
            f"WARN: Deprecated OpenAI image model `{resolved['upgraded_from']}` auto-upgraded to "
            f"`{active_model}` ({resolved['source']}). Update `OPENAI_IMAGE_MODEL=auto` in `.env`.",
            file=sys.stderr,
        )

    fmt = (output_format or "png").strip().lower()
    if out_path.lower().endswith(".svg") and fmt == "png":
        fmt = "svg"
    elif out_path.lower().endswith(".gif") and fmt == "png":
        fmt = "gif"

    eff_quality = quality.strip().lower() if quality else ("high" if "sunburst" in active_model else "medium")
    payload: dict[str, Any] = {
        "model": active_model,
        "prompt": prompt,
        "size": size,
        "n": 1,
        "quality": eff_quality,
        "output_format": fmt,
    }
    if transparent and fmt in {"png", "webp"}:
        payload["background"] = "transparent"
    if complexity:
        payload["complexity"] = complexity.strip().lower()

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
    return {
        "provider": "openai",
        "model": active_model,
        "tier": resolved["tier"],
        "model_source": resolved["source"],
        "quality": eff_quality,
        "output_format": fmt,
        "out": out_path,
        "bytes": len(img_bytes),
    }


def gen_gemini(prompt: str, out_path: str) -> dict[str, Any]:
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


def main() -> int:
    env_loader.load_csbl_env()
    ap = argparse.ArgumentParser(description="Generate scientific illustrations via latest OpenAI GPT Image 2.6+ (Sunburst/Flare) or Gemini Imagen.")
    ap.add_argument("--provider", choices=["auto", "openai", "gemini"], default="auto")
    ap.add_argument("--model", default=None, help="Override image model (default: env OPENAI_IMAGE_MODEL or `auto`)")
    ap.add_argument("--tier", choices=["sunburst", "flare"], default=None, help="OpenAI GPT Image tier: `sunburst` (flagship detail, default) or `flare` (fast)")
    ap.add_argument("--quality", choices=["", "auto", "low", "medium", "high"], default="")
    ap.add_argument("--complexity", choices=["", "low", "medium", "high"], default="")
    ap.add_argument("--output-format", choices=["png", "svg", "webp", "jpeg", "gif"], default="png")
    ap.add_argument("--prompt", default="", help="Subject or full prompt")
    ap.add_argument("--raw-prompt", action="store_true", help="Do not wrap in BIOMED_TEMPLATE")
    ap.add_argument("--out", default="", help="Output file path")
    ap.add_argument("--size", default="1024x1024")
    ap.add_argument("--transparent", action="store_true", help="Transparent background (default for png/webp)")
    ap.add_argument("--opaque", action="store_true", help="Use opaque background instead of transparent")
    ap.add_argument("--allow-legacy", action="store_true", help="Allow deprecated gpt-image-1*/dall-e-* models explicitly")
    ap.add_argument("--list-models", action="store_true", help="Resolve and print latest OpenAI GPT Image models without generating")
    args = ap.parse_args()

    if args.list_models:
        api_key = os.environ.get("OPENAI_API_KEY", "").strip()
        sun = resolve_openai_image_model(requested_model=args.model, tier="sunburst", api_key=api_key, allow_legacy=args.allow_legacy)
        flr = resolve_openai_image_model(requested_model=args.model, tier="flare", api_key=api_key, allow_legacy=args.allow_legacy)
        active = resolve_openai_image_model(requested_model=args.model, tier=args.tier, api_key=api_key, allow_legacy=args.allow_legacy)
        print(json.dumps({
            "active": active,
            "tiers": {"sunburst": sun["model"], "flare": flr["model"]},
            "openai_api_key_set": bool(api_key),
        }, ensure_ascii=False, indent=2))
        return 0

    if not args.prompt or not args.out:
        ap.error("--prompt and --out are required unless --list-models is set.")

    full_prompt = args.prompt if args.raw_prompt else BIOMED_TEMPLATE.format(subject=args.prompt)
    prov = args.provider
    if prov == "auto":
        prov = "openai" if os.environ.get("OPENAI_API_KEY") else ("gemini" if os.environ.get("GEMINI_API_KEY") else "openai")

    if prov == "openai":
        res = gen_openai(
            full_prompt,
            args.out,
            size=args.size,
            transparent=not args.opaque,
            model=args.model,
            tier=args.tier,
            quality=args.quality,
            complexity=args.complexity,
            output_format=args.output_format,
            allow_legacy=args.allow_legacy,
        )
    else:
        res = gen_gemini(full_prompt, args.out)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
