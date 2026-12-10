#!/usr/bin/env python3
"""image_asset_gen — Unified .env-driven latest-model biomedical illustration generator
(Gemini Nano Banana 3+ default: Pro / Flash with automatic white-bg flood-fill matting;
OpenAI GPT Image 2.6+ fallback: Sunburst / Flare).

Default provider resolution (`--provider auto` / `CSBL_IMAGE_PROVIDER=auto`):
  1. Gemini Nano Banana 3+ (`GEMINI_IMAGE_MODEL=auto`, default tier `pro` -> `gemini-nano-banana-3`
     with native RGBA transparency / 2K-8K `imageConfig` + automatic flood-fill fallback;
     `--tier flash` -> `gemini-3.1-flash-image-preview` or newer NB3+ flash), auto-discovering newer
     `gemini-nano-banana-3+` / `gemini-3+/4+` image models via `/v1beta/models` and auto-upgrading
     retired `imagen-3*` / `gemini-2.0-flash-exp-image*` IDs.
     (Inside Antigravity/agy, prefer invoking the built-in `image-generator` subagent directly!)
  2. OpenAI GPT Image 2.6+ (`OPENAI_IMAGE_MODEL=auto`, tier `sunburst` -> `gpt-image-2.6-sunburst`
     or `flare` -> `gpt-image-2.6-flare`) when `GEMINI_API_KEY` is unset or `--provider openai` is chosen.

Usage:
  python3 scripts/image_asset_gen.py --prompt "clean scientific laboratory instrument or conceptual module" \\
      --out assets/sprite.png [--provider auto|gemini|openai] [--tier pro|flash|sunburst|flare]
  python3 scripts/image_asset_gen.py --list-models
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable

SCRIPTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPTS_DIR.parent
sys.path.insert(0, str(SCRIPTS_DIR))
import env_loader  # noqa: E402

# --- Gemini Nano Banana 3+ Defaults (Primary Default Provider) ---
DEFAULT_GEMINI_MODELS: dict[str, str] = {
    "pro": "gemini-nano-banana-3",
    "flash": "gemini-3.1-flash-image-preview",
}
DEFAULT_GEMINI_TIER = "pro"

DEPRECATED_GEMINI_IMAGE_RE = re.compile(
    r"^(?:models/)?(?:imagen-[23](?:\.\d+)?(?:-generate-\d+|-fast-generate-\d+)?|gemini-2(?:\.\d+)?-flash(?:-exp)?-image(?:-generation)?)$",
    re.I,
)
GEMINI_NB_VER_RE = re.compile(
    r"^(?:models/)?gemini-nano-banana-(\d+)(?:\.(\d+))?(?:-(pro|flash))?(?:-(preview|exp))?(?:-(\d+))?$",
    re.I,
)
GEMINI_IMAGE_VER_RE = re.compile(
    r"^(?:models/)?gemini-(\d+)(?:\.(\d+))?-(pro|flash)-image(?:-generation)?(?:-(preview|exp))?(?:-(\d+))?$",
    re.I,
)

# --- OpenAI GPT Image 2.6+ Defaults (Secondary / Explicit Fallback) ---
DEFAULT_OPENAI_MODELS: dict[str, str] = {
    "sunburst": "gpt-image-2.6-sunburst",
    "flare": "gpt-image-2.6-flare",
}
DEFAULT_OPENAI_TIER = "sunburst"

DEPRECATED_OPENAI_IMAGE_RE = re.compile(
    r"^(?:gpt-image-1(?:\.\d+)?(?:-mini)?|chatgpt-image-latest|dall-e-[23])$",
    re.I,
)
GPT_IMAGE_VER_RE = re.compile(
    r"^gpt-image-(\d+)(?:\.(\d+))?(?:-(sunburst|flare))?(?:-(\d{4}-\d{2}-\d{2}))?$",
    re.I,
)

BIOMED_TEMPLATE_GEMINI = (
    "Clean publication-grade scientific illustration of {subject}, Nature/Cell semi-flat 3D editorial vector style "
    "with gentle soft shading, palette harmonized with navy #1A4F82, deep teal #146E75, soft coral #C95434, and neutral slates, "
    "centered with generous white margin on all 4 sides on a PURE SOLID WHITE (#FFFFFF) background, "
    "NO drop shadows on background, NO text, NO letters, NO numbers, NO labels, NO watermarks."
)

BIOMED_TEMPLATE = (
    "Isolated clean scientific illustration of {subject}, refined semi-flat biomedical infographic style "
    "with gentle 3D shading, palette harmonized with navy #1C5488, blue #2682BC, teal #157A6E, and neutral greys, "
    "consistent three-quarter view, centered with generous margin, NO text, NO labels, NO arrows, NO background."
)


def _strip_models_prefix(mid: str) -> str:
    return mid[7:] if mid.startswith("models/") else mid


def fetch_gemini_model_ids(api_key: str, timeout: float = 10.0) -> list[str]:
    """Query Gemini `/v1beta/models` to discover available Nano Banana 3+ image model IDs."""
    if not api_key:
        return []
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}",
        headers={"Accept": "application/json"},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return [
        _strip_models_prefix(str(item.get("name", "")).strip())
        for item in (data.get("models") or [])
        if item.get("name")
    ]


def _is_supported_gemini_image_model(mid: str) -> bool:
    return bool(GEMINI_NB_VER_RE.match(mid) or GEMINI_IMAGE_VER_RE.match(mid))


def select_latest_gemini_image_model(model_ids: list[str], tier: str = DEFAULT_GEMINI_TIER) -> str | None:
    """Pick the highest-version Gemini Nano Banana 3+ / Gemini 3+ image model matching `tier` (`pro` or `flash`)."""
    req_tier = (tier or DEFAULT_GEMINI_TIER).strip().lower()
    if req_tier not in DEFAULT_GEMINI_MODELS:
        req_tier = DEFAULT_GEMINI_TIER

    ranked: list[tuple[tuple[int, int, int, int, int, int], str]] = []
    for raw_mid in model_ids:
        mid = _strip_models_prefix(raw_mid.strip())
        m_nb = GEMINI_NB_VER_RE.match(mid)
        if m_nb:
            major = int(m_nb.group(1))
            minor = int(m_nb.group(2) or 0)
            if major < 3:
                continue
            mtier = (m_nb.group(3) or "pro").lower()
            is_preview = 1 if m_nb.group(4) else 0
            tier_match = 1 if mtier == req_tier else 0
            prefer_pro_tie = 1 if mtier == "pro" else 0
            key = (tier_match, major, 1, minor, 1 - is_preview, prefer_pro_tie)
            ranked.append((key, mid))
            continue

        m = GEMINI_IMAGE_VER_RE.match(mid)
        if not m:
            continue
        major = int(m.group(1))
        minor = int(m.group(2) or 0)
        if major < 3:
            continue
        mtier = (m.group(3) or "").lower()
        is_preview = 1 if m.group(4) else 0
        tier_match = 1 if mtier == req_tier else 0
        prefer_pro_tie = 1 if mtier == "pro" else 0
        key = (tier_match, major, 0, minor, 1 - is_preview, prefer_pro_tie)
        ranked.append((key, mid))

    if not ranked:
        return None
    ranked.sort(key=lambda x: x[0], reverse=True)
    return ranked[0][1]


def resolve_gemini_image_model(
    requested_model: str | None = None,
    tier: str | None = None,
    api_key: str = "",
    allow_legacy: bool = False,
    fetch_models_fn: Callable[[str], list[str]] | None = None,
) -> dict[str, Any]:
    """Resolve the active Gemini Nano Banana 3+ image model, upgrading retired `imagen-3*` / `gemini-2*` IDs."""
    req_tier = (tier or os.environ.get("GEMINI_IMAGE_TIER", DEFAULT_GEMINI_TIER)).strip().lower()
    if req_tier not in DEFAULT_GEMINI_MODELS:
        req_tier = DEFAULT_GEMINI_TIER

    raw_model = (
        requested_model if requested_model is not None else os.environ.get("GEMINI_IMAGE_MODEL", "auto")
    ).strip()
    upgraded_from = ""

    if raw_model and DEPRECATED_GEMINI_IMAGE_RE.match(raw_model):
        if not allow_legacy:
            upgraded_from = _strip_models_prefix(raw_model)
            raw_model = "auto"
        else:
            return {
                "model": _strip_models_prefix(raw_model),
                "tier": req_tier,
                "source": "explicit_legacy_override",
                "upgraded_from": "",
                "discovered_models": [],
            }

    if not raw_model or raw_model.lower() in {"auto", "latest", "nano-banana-3", "nanobanana3", "nb3"}:
        fetcher = fetch_models_fn or fetch_gemini_model_ids
        discovered: list[str] = []
        if api_key:
            try:
                all_ids = fetcher(api_key)
                discovered = sorted(
                    {
                        _strip_models_prefix(mid)
                        for mid in all_ids
                        if _is_supported_gemini_image_model(mid) and not DEPRECATED_GEMINI_IMAGE_RE.match(mid)
                    }
                )
                picked = select_latest_gemini_image_model(all_ids, tier=req_tier)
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
            "model": DEFAULT_GEMINI_MODELS[req_tier],
            "tier": req_tier,
            "source": "curated_nano_banana_3",
            "upgraded_from": upgraded_from,
            "discovered_models": discovered,
        }

    return {
        "model": _strip_models_prefix(raw_model),
        "tier": req_tier,
        "source": "explicit_model",
        "upgraded_from": upgraded_from,
        "discovered_models": [],
    }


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
            continue
        mtier = (m.group(3) or "").lower()
        is_snapshot = 1 if m.group(4) else 0
        tier_match = 1 if mtier == req_tier else 0
        prefer_sunburst_tie = 1 if mtier == "sunburst" else 0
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


def _get_gemini_api_key() -> str:
    return (os.environ.get("GEMINI_API_KEY", "") or os.environ.get("GOOGLE_API_KEY", "")).strip()


def resolve_default_provider(
    requested_provider: str = "auto",
    gemini_key: str | None = None,
    openai_key: str | None = None,
    env_provider: str | None = None,
) -> str:
    """Resolve image provider with Gemini Nano Banana 3 as the CSBL primary default."""
    req = (requested_provider or "auto").strip().lower()
    if req in {"gemini", "openai"}:
        return req
    cfg = (env_provider if env_provider is not None else os.environ.get("CSBL_IMAGE_PROVIDER", "auto")).strip().lower()
    if cfg in {"gemini", "openai"}:
        return cfg
    gk = (gemini_key if gemini_key is not None else _get_gemini_api_key()).strip()
    ok = (openai_key if openai_key is not None else os.environ.get("OPENAI_API_KEY", "")).strip()
    if gk:
        return "gemini"
    if ok:
        return "openai"
    return "gemini"


def _apply_flood_matte(raw_bytes: bytes, out_path: str) -> dict[str, Any]:
    """Run edge-connected white-background flood-fill transparency matting on raw PNG/JPEG bytes."""
    nb3_dir = REPO_ROOT / "skills" / "csbl-proposal-figures" / "scripts"
    if str(nb3_dir) not in sys.path:
        sys.path.insert(0, str(nb3_dir))
    import nb3_figure_tools as nb3  # noqa: E402

    with tempfile.NamedTemporaryFile(suffix=".img", delete=False) as tf:
        tf.write(raw_bytes)
        tmp_path = tf.name
    try:
        return nb3.flood_matte_rgba(tmp_path, out_path)
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass


def _has_transparent_outer_border(raw_bytes: bytes) -> bool:
    """Return True if raw PNG bytes already carry a clean transparent RGBA outer border."""
    try:
        from io import BytesIO
        import numpy as np
        from PIL import Image

        im = Image.open(BytesIO(raw_bytes))
        if im.mode != "RGBA":
            return False
        oa = np.array(im)[:, :, 3]
        return bool(oa[0, :].max() == 0 and oa[-1, :].max() == 0 and oa[:, 0].max() == 0 and oa[:, -1].max() == 0)
    except Exception:
        return False


def gen_gemini(
    prompt: str,
    out_path: str,
    model: str | None = None,
    tier: str | None = None,
    aspect_ratio: str = "4:3",
    image_size: str = "2K",
    transparent: bool = True,
    allow_legacy: bool = False,
) -> dict[str, Any]:
    api_key = _get_gemini_api_key()
    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is not set. Add it to `.env` (see `.env.example`), "
            "or inside Antigravity invoke the built-in `image-generator` subagent (Gemini Nano Banana 3) directly."
        )

    resolved = resolve_gemini_image_model(
        requested_model=model,
        tier=tier,
        api_key=api_key,
        allow_legacy=allow_legacy,
    )
    active_model = resolved["model"]
    if resolved["upgraded_from"]:
        print(
            f"WARN: Deprecated Gemini image model `{resolved['upgraded_from']}` auto-upgraded to "
            f"Nano Banana 3 `{active_model}` ({resolved['source']}). Update `GEMINI_IMAGE_MODEL=auto` in `.env`.",
            file=sys.stderr,
        )

    if active_model.lower().startswith("imagen-"):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{active_model}:predict?key={api_key}"
        payload: dict[str, Any] = {
            "instances": [{"prompt": prompt}],
            "parameters": {"sampleCount": 1, "aspectRatio": aspect_ratio},
        }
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
    else:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{active_model}:generateContent?key={api_key}"
        is_nb3 = bool(GEMINI_NB_VER_RE.match(active_model))
        img_cfg: dict[str, Any] = {"aspectRatio": aspect_ratio}
        if is_nb3 and image_size:
            img_cfg["imageSize"] = image_size
        if is_nb3 and transparent and out_path.lower().endswith(".png"):
            img_cfg["background"] = "TRANSPARENT"

        def _call_gen(cfg: dict[str, Any]) -> dict[str, Any]:
            pl = {
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {
                    "responseModalities": ["IMAGE"],
                    "imageConfig": cfg,
                },
            }
            req_i = urllib.request.Request(
                url,
                data=json.dumps(pl).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req_i, timeout=180) as resp:
                return json.loads(resp.read().decode("utf-8"))

        try:
            data = _call_gen(img_cfg)
        except urllib.error.HTTPError as e:
            if e.code == 400 and ("background" in img_cfg or "imageSize" in img_cfg):
                data = _call_gen({"aspectRatio": aspect_ratio})
            else:
                raise
        b64 = ""
        for cand in data.get("candidates") or []:
            for part in (cand.get("content") or {}).get("parts") or []:
                inline = part.get("inlineData") or part.get("inline_data")
                if inline and inline.get("data"):
                    b64 = inline["data"]
                    break
            if b64:
                break
        if not b64:
            raise RuntimeError(f"Gemini Nano Banana 3 response contained no inline image data: {json.dumps(data)[:400]}")
        img_bytes = base64.b64decode(b64)

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    matted_info: dict[str, Any] | None = None
    native_rgba = False
    if transparent and out_path.lower().endswith(".png"):
        if _has_transparent_outer_border(img_bytes):
            native_rgba = True
            with open(out_path, "wb") as f:
                f.write(img_bytes)
        else:
            matted_info = _apply_flood_matte(img_bytes, out_path)
    else:
        with open(out_path, "wb") as f:
            f.write(img_bytes)

    return {
        "provider": "gemini",
        "model": active_model,
        "tier": resolved["tier"],
        "model_source": resolved["source"],
        "aspect_ratio": aspect_ratio,
        "image_size": image_size,
        "native_transparent_rgba": native_rgba,
        "transparent_matted": bool(matted_info),
        "transparent_outer_border": True if native_rgba else (matted_info["transparent_outer_border"] if matted_info else False),
        "out": out_path,
        "bytes": os.path.getsize(out_path),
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


def main() -> int:
    env_loader.load_csbl_env()
    ap = argparse.ArgumentParser(
        description="Generate scientific illustrations via Gemini Nano Banana 3+ (default: pro/flash) or OpenAI GPT Image 2.6+ (fallback: sunburst/flare)."
    )
    ap.add_argument("--provider", choices=["auto", "gemini", "openai"], default="auto")
    ap.add_argument("--model", default=None, help="Override image model (default: GEMINI_IMAGE_MODEL=auto / OPENAI_IMAGE_MODEL=auto)")
    ap.add_argument("--tier", choices=["pro", "flash", "sunburst", "flare"], default=None, help="Gemini: `pro` (Nano Banana 3 Pro, default) / `flash`; OpenAI: `sunburst` / `flare`")
    ap.add_argument("--aspect-ratio", default="4:3", help="Gemini aspect ratio (default: 4:3; e.g. 1:1, 4:3, 16:9)")
    ap.add_argument("--image-size", choices=["1K", "2K", "4K", "8K"], default="2K", help="Gemini Nano Banana 3 resolution tier (default: 2K)")
    ap.add_argument("--quality", choices=["", "auto", "low", "medium", "high"], default="")
    ap.add_argument("--complexity", choices=["", "low", "medium", "high"], default="")
    ap.add_argument("--output-format", choices=["png", "svg", "webp", "jpeg", "gif"], default="png")
    ap.add_argument("--prompt", default="", help="Subject or full prompt")
    ap.add_argument("--raw-prompt", action="store_true", help="Do not wrap in BIOMED_TEMPLATE")
    ap.add_argument("--out", default="", help="Output file path")
    ap.add_argument("--size", default="1024x1024", help="OpenAI image size")
    ap.add_argument("--transparent", action="store_true", help="Transparent RGBA background (default ON for PNG; auto flood-matte on Gemini)")
    ap.add_argument("--opaque", action="store_true", help="Keep opaque white background instead of transparent matting")
    ap.add_argument("--allow-legacy", action="store_true", help="Allow deprecated imagen-3*/gpt-image-1*/dall-e-* models explicitly")
    ap.add_argument("--list-models", action="store_true", help="Resolve and print latest Gemini Nano Banana 3+ and OpenAI GPT Image models")
    args = ap.parse_args()

    if args.list_models:
        g_key = _get_gemini_api_key()
        o_key = os.environ.get("OPENAI_API_KEY", "").strip()
        g_pro = resolve_gemini_image_model(requested_model=args.model if args.provider == "gemini" else None, tier="pro", api_key=g_key, allow_legacy=args.allow_legacy)
        g_fl = resolve_gemini_image_model(requested_model=args.model if args.provider == "gemini" else None, tier="flash", api_key=g_key, allow_legacy=args.allow_legacy)
        o_sun = resolve_openai_image_model(requested_model=args.model if args.provider == "openai" else None, tier="sunburst", api_key=o_key, allow_legacy=args.allow_legacy)
        o_flr = resolve_openai_image_model(requested_model=args.model if args.provider == "openai" else None, tier="flare", api_key=o_key, allow_legacy=args.allow_legacy)
        active_prov = resolve_default_provider(args.provider, gemini_key=g_key, openai_key=o_key)
        active_model = g_pro if active_prov == "gemini" else o_sun
        print(
            json.dumps(
                {
                    "default_provider": active_prov,
                    "active": active_model,
                    "gemini_nano_banana_3": {
                        "pro": g_pro["model"],
                        "flash": g_fl["model"],
                        "source": g_pro["source"],
                        "gemini_api_key_set": bool(g_key),
                    },
                    "openai_gpt_image": {
                        "sunburst": o_sun["model"],
                        "flare": o_flr["model"],
                        "source": o_sun["source"],
                        "openai_api_key_set": bool(o_key),
                    },
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    if not args.prompt or not args.out:
        ap.error("--prompt and --out are required unless --list-models is set.")

    prov = resolve_default_provider(args.provider)
    if prov == "gemini":
        full_prompt = args.prompt if args.raw_prompt else BIOMED_TEMPLATE_GEMINI.format(subject=args.prompt)
        res = gen_gemini(
            full_prompt,
            args.out,
            model=args.model,
            tier=args.tier if args.tier in {"pro", "flash"} else None,
            aspect_ratio=args.aspect_ratio,
            image_size=args.image_size,
            transparent=not args.opaque,
            allow_legacy=args.allow_legacy,
        )
    else:
        full_prompt = args.prompt if args.raw_prompt else BIOMED_TEMPLATE.format(subject=args.prompt)
        res = gen_openai(
            full_prompt,
            args.out,
            size=args.size,
            transparent=not args.opaque,
            model=args.model,
            tier=args.tier if args.tier in {"sunburst", "flare"} else None,
            quality=args.quality,
            complexity=args.complexity,
            output_format=args.output_format,
            allow_legacy=args.allow_legacy,
        )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
