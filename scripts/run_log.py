#!/usr/bin/env python3
"""run_log — Append-only JSONL event log (`events.jsonl`) inspired by DeepSeek Harness.

Provides single-source-of-truth execution provenance, zero-cost crash resumability (`--resume`),
and "What-If" run forking (`csbl fork`) from any completed stage or round.
"""
from __future__ import annotations

import datetime as dt
import json
import shutil
from pathlib import Path


class EventLog:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, event_type: str, payload: dict) -> dict:
        ev = {
            "ts": dt.datetime.now().isoformat(timespec="seconds"),
            "type": event_type,
            **payload,
        }
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(ev, ensure_ascii=False) + "\n")
        return ev

    def read_all(self) -> list[dict]:
        if not self.path.is_file():
            return []
        out = []
        for raw in self.path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except Exception:
                continue
        return out

    def find_completed(self, event_type: str, **match) -> dict | None:
        for ev in reversed(self.read_all()):
            if ev.get("type") != event_type or ev.get("status") != "ok":
                continue
            if all(ev.get(k) == v for k, v in match.items()):
                return ev
        return None


def fork_run(src_dir: str | Path, dst_dir: str | Path, label: str = "what_if") -> dict:
    """Fork an existing run directory (deliverables + events.jsonl) into an isolated branch."""
    src = Path(src_dir).resolve()
    dst = Path(dst_dir).resolve()
    if not src.is_dir():
        raise FileNotFoundError(f"Source run directory not found: {src}")
    if dst.exists():
        raise FileExistsError(f"Destination branch directory already exists: {dst}")
    shutil.copytree(src, dst)
    log = EventLog(dst / "events.jsonl")
    ev = log.append("run/forked", {
        "from_dir": str(src),
        "branch_label": label,
        "status": "ok",
    })
    return {"forked_from": str(src), "branch_dir": str(dst), "event": ev}
