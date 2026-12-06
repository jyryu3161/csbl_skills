---
name: csbl-handoff
version: "1.0"
updated_at: "2026-12-06"
disable-model-invocation: true
description: Compact the current session into a timestamped, PII-redacted handoff brief for another tool (Antigravity, Claude Code, or Codex).
---

# CSBL Cross-Tool Session Handoff (`csbl-handoff`)

Inspired by Matt Pocock's `handoff` primitive—tailored for seamless switching across **Antigravity (Gemini)**, **Claude Code**, and **OpenAI Codex** (e.g., grill and research in Antigravity → build in Codex → copyedit in Claude Code).

## Rules
1. **Save Location**: Write to `${TMPDIR:-/tmp}/csbl_handoff_YYYYMMDD_HHMM.md` (not inside the clean git repo workspace).
2. **Timestamp & Freshness Warning**: Open with exact date/time and remind the next agent that workspace state, `events.jsonl`, git branches, and files may have moved on—verify state before acting.
3. **Zero Duplication**: Never copy full specs, `facts.md`, CSVs, or diffs into the handoff; reference them by absolute file path or URL.
4. **Mandatory Sections**:
   - **Goal & Settled Decisions** (closed Frontier Grilling branches + target score/rounds)
   - **Verified Artifacts & Event Log Paths** (`facts.md`, `events.jsonl`, latest `_eval/summary.json`, `Peer-2` score)
   - **Open Blockers / Next Exact Step** (ready to execute immediately)
   - **Suggested `csbl-*` Skills & CLI Commands** (exact skill names and `csbl ... --resume` commands for the receiving agent)
5. **PII & Secret Redaction**: Strip all API keys, tokens, personal phone numbers, and student names before saving.
