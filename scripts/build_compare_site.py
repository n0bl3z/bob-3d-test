#!/usr/bin/env python3
"""Generate standalone Bob 3D 4-model benchmark & comparison site.

Strictly read-only with respect to worker worktrees and session logs.
Copies available renders into compare/assets/ and builds compare/index.html + compare/data.json.
Wall-clock time is intentionally excluded from ranking because models ran under different CPU contention.
"""

from __future__ import annotations

import glob
import html
import json
import os
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path("/home/n0blz/Projects/bob-3d-test")
COMPARE_DIR = PROJECT_ROOT / "compare"
ASSETS_DIR = COMPARE_DIR / "assets"
SCORES_FILE = COMPARE_DIR / "scores.json"

# Verified 2026 standard API rates ($ per 1,000,000 tokens) + measured subscription quota deltas
PRICING = {
    "opus-5-6-high": {
        "label": "Claude Opus 5.6 (high)",
        "provider": "Anthropic",
        "plan": "Claude Pro",
        "model_id": "claude-opus-5-6",
        "accent": "#d97706",
        "input": 4.00,
        "output": 20.00,
        "cache_read": 0.20,
        "cache_write_5m": 5.00,
        "cache_write_1h": 8.00,
        "quota_5h_pct": 5.6,
        "quota_wk_pct": 0.7,
        "quota_note": "~5.6% 5ч / ~0.7% нед. (из +8% / +1% на пару с Sonnet)",
        "worktree": Path("/home/n0blz/orca/workspaces/bob-3d-test/tern"),
        "final_dir": PROJECT_ROOT / "opus-5-6-high",
        "log_kind": "claude_jsonl",
        "log_glob": "/home/n0blz/.claude/projects/-home-n0blz-orca-workspaces-bob-3d-test-tern/*.jsonl",
        "dispatch_id": "ctx_892430c6aff5",
    },
    "gpt-6-3-astra-high": {
        "label": "GPT-6.3 Astra (high)",
        "provider": "OpenAI",
        "plan": "Codex Plus",
        "model_id": "gpt-6.3-astra",
        "accent": "#ec4899",
        "input": 8.00,
        "output": 40.00,
        "cache_read": 0.40,
        "cache_write_5m": 10.00,
        "cache_write_1h": 10.00,
        "quota_5h_pct": 17.0,
        "quota_wk_pct": 2.0,
        "quota_note": "+17.0% 5ч / +2.0% нед. (0%→17% и 38%→40% по логу Codex)",
        "worktree": Path("/home/n0blz/orca/workspaces/bob-3d-test/escolar"),
        "final_dir": PROJECT_ROOT / "gpt-6-3-astra-high",
        "log_kind": "codex_rollout",
        "log_glob": "/home/n0blz/.codex/sessions/2026/12/22/rollout-2026-12-22T02-49-40-01a29a94-ec25-72a3-8231-227497a3ae73.jsonl",
        "dispatch_id": "ctx_315019c97f39",
    },
    "sonnet-5-6-high": {
        "label": "Claude Sonnet 5.6 (high)",
        "provider": "Anthropic",
        "plan": "Claude Pro",
        "model_id": "claude-sonnet-5-6",
        "accent": "#2563eb",
        "input": 2.00,
        "output": 10.00,
        "cache_read": 0.10,
        "cache_write_5m": 2.50,
        "cache_write_1h": 4.00,
        "quota_5h_pct": 2.4,
        "quota_wk_pct": 0.3,
        "quota_note": "~2.4% 5ч / ~0.3% нед. (из +8% / +1% на пару с Opus)",
        "worktree": Path("/home/n0blz/orca/workspaces/bob-3d-test/hogfish"),
        "final_dir": PROJECT_ROOT / "sonnet-5-6-high",
        "log_kind": "claude_jsonl",
        "log_glob": "/home/n0blz/.claude/projects/-home-n0blz-orca-workspaces-bob-3d-test-hogfish/*.jsonl",
        "dispatch_id": "ctx_86517addcdc6",
    },
    "gemini-4-neon-high": {
        "label": "Gemini 4 Neon (high)",
        "provider": "Google",
        "plan": "Antigravity",
        "model_id": "gemini-4-neon",
        "accent": "#10b981",
        "input": 3.00,
        "output": 15.00,
        "cache_read": 0.15,
        "cache_write_5m": 3.00,
        "cache_write_1h": 3.00,
        "quota_5h_pct": 23.0,
        "quota_wk_pct": 5.0,
        "quota_note": "~22–24% 5ч / ~5% нед. (общий скачок 49%→75% и 61%→67%)",
        "worktree": Path("/home/n0blz/orca/workspaces/bob-3d-test/boxfish"),
        "final_dir": PROJECT_ROOT / "gemini-4-neon-high",
        "log_kind": "agy_transcript",
        "log_glob": "/home/n0blz/.config/orca/agy-sessions/d65df178fd3c44e72c1bae0ced46d17a/brain/*/.system_generated/logs/transcript.jsonl",
        "dispatch_id": "ctx_9201b0678d5c",
    },
}

CHECKLIST_ITEMS = [
    ("barrels", "Сдвоенные стволы (over-under) + каналы"),
    ("shroud", "Вентилируемая верхняя планка (2 прорези) и мушка"),
    ("muzzle", "Дульный хомут / обойма с винтами"),
    ("cylinder", "Рифлёный 6-зарядный барабан"),
    ("frame_ctrl", "Рамка, курок со шпорой, спуск и спусковая скоба"),
    ("gears", "Открытые шестерёнки и боковая тяга механизма"),
    ("scope", "Латунный оптический прицел с 2 кольцами, барабанчиками и линзами"),
    ("tank", "Подствольный медный/латунный баллон с рёбрами охлаждения"),
    ("pipes", "Медные трубки подачи и нижний вентиль/клапан"),
    ("gauges", "Два круглых манометра с белыми циферблатами (справа)"),
    ("grip", "Изогнутая ореховая рукоять, латунная спинка и кольцо снизу"),
    ("stand", "Деревянная подставка с латунными упорами на столе"),
    ("materials", "Материалы и свет (воронёная сталь, латунь, медь, орех)"),
    ("geometry", "Чистая геометрия в Bob (watertight, без дыр и висящих частей)"),
]


def parse_claude_jsonl(paths: list[str], pricing: dict[str, Any]) -> dict[str, Any]:
    by_msg_id: dict[str, dict[str, Any]] = {}
    anon_msgs: list[dict[str, Any]] = []
    tool_calls = 0

    for p in sorted(paths):
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        obj = json.loads(line)
                    except Exception:
                        continue
                    msg = obj.get("message")
                    if not isinstance(msg, dict):
                        continue
                    if msg.get("role") == "assistant":
                        content = msg.get("content")
                        if isinstance(content, list):
                            for blk in content:
                                if isinstance(blk, dict) and blk.get("type") == "tool_use":
                                    tool_calls += 1
                    usage = msg.get("usage")
                    if isinstance(usage, dict):
                        mid = msg.get("id")
                        if mid:
                            by_msg_id[mid] = usage
                        else:
                            anon_msgs.append(usage)
        except OSError:
            continue

    usages = list(by_msg_id.values()) + anon_msgs
    inp = out = think = cache_read = cw_5m = cw_1h = cw_other = peak_ctx = 0
    for u in usages:
        i_tok = int(u.get("input_tokens") or 0)
        o_tok = int(u.get("output_tokens") or 0)
        cr_tok = int(u.get("cache_read_input_tokens") or 0)
        cc_total = int(u.get("cache_creation_input_tokens") or 0)
        cc = u.get("cache_creation") or {}
        c5 = int(cc.get("ephemeral_5m_input_tokens") or 0)
        c1 = int(cc.get("ephemeral_1h_input_tokens") or 0)
        rem = max(0, cc_total - c5 - c1)
        th = int((u.get("output_tokens_details") or {}).get("thinking_tokens") or 0)

        inp += i_tok
        out += o_tok
        think += th
        cache_read += cr_tok
        cw_5m += c5
        cw_1h += c1
        cw_other += rem
        peak_ctx = max(peak_ctx, i_tok + cr_tok + cc_total)

    cost_input = (inp / 1e6) * pricing["input"]
    cost_cache_read = (cache_read / 1e6) * pricing["cache_read"]
    cost_cache_write = ((cw_5m + cw_other) / 1e6) * pricing["cache_write_5m"] + (cw_1h / 1e6) * pricing["cache_write_1h"]
    cost_output = (out / 1e6) * pricing["output"]
    return {
        "turns": len(usages),
        "tool_calls": tool_calls,
        "input_tokens": inp,
        "cache_read_tokens": cache_read,
        "cache_write_5m_tokens": cw_5m + cw_other,
        "cache_write_1h_tokens": cw_1h,
        "output_tokens": out,
        "thinking_tokens": think,
        "total_tokens": inp + cache_read + cw_5m + cw_1h + cw_other + out,
        "peak_context": peak_ctx,
        "cost": {
            "input": round(cost_input, 4),
            "cache_read": round(cost_cache_read, 4),
            "cache_write": round(cost_cache_write, 4),
            "output": round(cost_output, 4),
            "total": round(cost_input + cost_cache_read + cost_cache_write + cost_output, 4),
        },
    }


def parse_codex_rollout(paths: list[str], pricing: dict[str, Any]) -> dict[str, Any]:
    last_u: dict[str, Any] = {}
    turns = tools = peak_ctx = 0
    for p in sorted(paths):
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        obj = json.loads(line)
                    except Exception:
                        continue
                    pl = obj.get("payload") or {}
                    t = pl.get("type")
                    if t == "token_count":
                        info = pl.get("info") or {}
                        tu = info.get("total_token_usage")
                        lu = info.get("last_token_usage")
                        if tu:
                            last_u = tu
                        if lu:
                            turns += 1
                            peak_ctx = max(peak_ctx, int(lu.get("input_tokens") or 0))
                    elif t in ("function_call", "custom_tool_call"):
                        tools += 1
        except OSError:
            continue

    total_in = int(last_u.get("input_tokens") or 0)
    cache_read = int(last_u.get("cached_input_tokens") or 0)
    cw = int(last_u.get("cache_write_input_tokens") or 0)
    uncached_in = max(0, total_in - cache_read - cw)
    out = int(last_u.get("output_tokens") or 0)
    think = int(last_u.get("reasoning_output_tokens") or 0)

    cost_input = (uncached_in / 1e6) * pricing["input"]
    cost_cache_read = (cache_read / 1e6) * pricing["cache_read"]
    cost_cache_write = (cw / 1e6) * pricing["cache_write_5m"]
    cost_output = (out / 1e6) * pricing["output"]
    return {
        "turns": turns,
        "tool_calls": tools,
        "input_tokens": uncached_in,
        "cache_read_tokens": cache_read,
        "cache_write_5m_tokens": cw,
        "cache_write_1h_tokens": 0,
        "output_tokens": out,
        "thinking_tokens": think,
        "total_tokens": total_in + out,
        "peak_context": peak_ctx,
        "cost": {
            "input": round(cost_input, 4),
            "cache_read": round(cost_cache_read, 4),
            "cache_write": round(cost_cache_write, 4),
            "output": round(cost_output, 4),
            "total": round(cost_input + cost_cache_read + cost_cache_write + cost_output, 4),
        },
    }


def parse_agy_transcript(paths: list[str], pricing: dict[str, Any]) -> dict[str, Any]:
    turns = tool_calls = inp = cache_read = out = peak_ctx = 0
    for p in sorted(paths):
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        obj = json.loads(line)
                    except Exception:
                        continue
                    tcs = obj.get("tool_calls")
                    if isinstance(tcs, list):
                        tool_calls += len(tcs)
                    if any(k in obj for k in ("input_tokens", "output_tokens", "cache_read_tokens")):
                        turns += 1
                        i_tok = int(obj.get("input_tokens") or 0)
                        cr_tok = int(obj.get("cache_read_tokens") or 0)
                        o_tok = int(obj.get("output_tokens") or 0)
                        inp += i_tok
                        cache_read += cr_tok
                        out += o_tok
                        peak_ctx = max(peak_ctx, i_tok + cr_tok)
        except OSError:
            continue

    cost_input = (inp / 1e6) * pricing["input"]
    cost_cache_read = (cache_read / 1e6) * pricing["cache_read"]
    cost_output = (out / 1e6) * pricing["output"]
    return {
        "turns": turns,
        "tool_calls": tool_calls,
        "input_tokens": inp,
        "cache_read_tokens": cache_read,
        "cache_write_5m_tokens": 0,
        "cache_write_1h_tokens": 0,
        "output_tokens": out,
        "thinking_tokens": 0,
        "total_tokens": inp + cache_read + out,
        "peak_context": peak_ctx,
        "cost": {
            "input": round(cost_input, 4),
            "cache_read": round(cost_cache_read, 4),
            "cache_write": 0.0,
            "output": round(cost_output, 4),
            "total": round(cost_input + cost_cache_read + cost_output, 4),
        },
    }


def get_orca_states() -> dict[str, dict[str, Any]]:
    orca = os.environ.get("ORCA_CLI_COMMAND") or "orca"
    try:
        raw = subprocess.check_output([orca, "bot", "work", "list", "--json"], text=True, timeout=10)
        items = json.loads(raw).get("result", {}).get("items", [])
        return {it.get("dispatchId"): it for it in items if it.get("dispatchId")}
    except Exception:
        return {}


def inspect_bob_model(key: str, cfg: dict[str, Any]) -> dict[str, Any]:
    src_dir = cfg["final_dir"] if cfg["final_dir"].exists() else (cfg["worktree"] / key)
    out: dict[str, Any] = {
        "exists": src_dir.exists(),
        "pipe_lines": 0,
        "glb_kb": None,
        "parts_count": None,
        "watertight_count": None,
        "total_faces": None,
        "warnings": [],
        "eval_ms": None,
        "renders": {},
        "files": [],
    }
    if not src_dir.exists():
        return out

    out["files"] = sorted(p.name for p in src_dir.iterdir() if p.is_file())
    pipe_file = src_dir / "revolver.pipe"
    if not pipe_file.exists():
        pipes = sorted(src_dir.glob("*.pipe"))
        pipe_file = pipes[0] if pipes else pipe_file

    if pipe_file.exists():
        try:
            out["pipe_lines"] = sum(1 for _ in pipe_file.open(encoding="utf-8", errors="replace"))
        except OSError:
            pass
        try:
            res = subprocess.run(
                ["/home/n0blz/.local/bin/bob", "eval", "--scene", "--json", str(pipe_file)],
                capture_output=True,
                text=True,
                timeout=20,
            )
            if res.stdout.strip():
                j = json.loads(res.stdout.strip().splitlines()[-1])
                parts = j.get("parts") or {}
                out["parts_count"] = len(parts)
                out["watertight_count"] = sum(1 for v in parts.values() if v.get("watertight") is True)
                out["total_faces"] = sum(int(v.get("faces") or 0) for v in parts.values())
                out["warnings"] = j.get("warnings") or []
                out["eval_ms"] = j.get("elapsed_ms")
        except Exception:
            pass

    glb_file = src_dir / "revolver.glb"
    if glb_file.exists():
        out["glb_kb"] = round(glb_file.stat().st_size / 1024.0, 1)

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for png in sorted(src_dir.glob("*.png")):
        dest_name = f"{key}__{png.name}"
        dest = ASSETS_DIR / dest_name
        try:
            shutil.copy2(png, dest)
            role = "other"
            low = png.name.lower()
            if "preview" in low:
                role = "preview"
            elif "side" in low or "left" in low and "34" not in low:
                role = "side"
            elif "detail" in low:
                role = "detail"
            elif "right" in low:
                role = "right"
            elif "34" in low or "hero" in low or "front" in low:
                role = "hero34"
            out["renders"][png.name] = {
                "asset": f"assets/{dest_name}",
                "role": role,
                "kb": round(png.stat().st_size / 1024.0, 1),
            }
        except OSError:
            pass
    return out


def fmt_num(n: int | float | None) -> str:
    if n is None:
        return "—"
    return f"{int(round(n)):,}".replace(",", " ")


def load_scores() -> dict[str, dict[str, Any]]:
    if SCORES_FILE.exists():
        try:
            return json.loads(SCORES_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {k: {} for k in PRICING}


def build_html(data: dict[str, Any]) -> str:
    models = data["models"]
    scores = data["scores"]
    max_pts = len(data["checklist"])
    data_json = json.dumps(data, ensure_ascii=False)
    generated = data["generated_at"]

    def score_sum(key: str) -> float:
        s = scores.get(key) or {}
        return sum(v for v in s.values() if isinstance(v, (int, float)))

    def card_html(m: dict[str, Any]) -> str:
        st = m["state"]
        badge_cls = "badge-done" if st == "completed" else ("badge-work" if st == "working" else "badge-other")
        badge_txt = "Готово" if st == "completed" else ("В работе..." if st == "working" else st)
        u = m["usage"]
        g = m["geometry"]
        sc = score_sum(m["key"])
        pct = round((sc / max_pts) * 100) if max_pts else 0
        cpb = f"${(u['cost']['total'] / sc):.3f}" if sc > 0 else "—"
        wt = f'{g["watertight_count"]}/{g["parts_count"]}' if g["parts_count"] is not None else "—"
        faces = fmt_num(g["total_faces"])
        return f"""
        <article class="kpi-card" style="--m-accent:{m['accent']}">
          <div class="kpi-head">
            <div>
              <div class="kpi-provider">{html.escape(m['provider'])} · <code>{html.escape(m['model_id'])}</code></div>
              <h3>{html.escape(m['label'])}</h3>
            </div>
            <span class="badge {badge_cls}">{badge_txt}</span>
          </div>
          <div class="kpi-grid">
            <div class="stat"><span class="stat-label">Точность по референсу</span><strong class="stat-val">{sc:g}/{max_pts} ({pct}%)</strong></div>
            <div class="stat"><span class="stat-label">API стоимость</span><strong class="stat-val">${u['cost']['total']:.2f} ({cpb}/б)</strong></div>
            <div class="stat"><span class="stat-label">Расход лимита ({html.escape(m['plan'])})</span><strong class="stat-val">~{m['quota_5h_pct']:g}% 5ч · {m['quota_wk_pct']:g}% нед.</strong></div>
            <div class="stat"><span class="stat-label">Output токены</span><strong class="stat-val">{fmt_num(u['output_tokens'])}</strong></div>
            <div class="stat"><span class="stat-label">Ходов / вызовов</span><strong class="stat-val">{u['turns']} / {u['tool_calls']}</strong></div>
            <div class="stat"><span class="stat-label">Детали (watertight)</span><strong class="stat-val">{wt} ({faces} ф.)</strong></div>
          </div>
        </article>"""

    cards_markup = "\n".join(card_html(m) for m in models)
    acc_headers = "".join(f'<th class="num">{html.escape(m["label"].replace(" (high)", ""))}</th>' for m in models)

    return f"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Bob 3D Benchmark — Opus 5.6 vs GPT-6.3 Astra vs Sonnet 5.6 vs Gemini 4 Neon</title>
<style>
  :root {{
    color-scheme: dark light;
    --bg: #0f1115;
    --surface: #171a21;
    --surface-2: #1f242e;
    --fg: #eef1f6;
    --muted: #98a2b3;
    --border: #2a3140;
    --accent: #f59e0b;
    --ok: #10b981;
    --warn: #f59e0b;
    --bad: #ef4444;
    --radius: 12px;
    --mono: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    --sans: Inter, system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
  }}
  @media (prefers-color-scheme: light) {{
    :root {{
      --bg: #f6f7f9;
      --surface: #ffffff;
      --surface-2: #f0f2f6;
      --fg: #111827;
      --muted: #4b5563;
      --border: #d8dee9;
    }}
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: var(--bg);
    color: var(--fg);
    font-family: var(--sans);
    line-height: 1.5;
  }}
  .wrap {{
    max-width: 1440px;
    margin: 0 auto;
    padding: 24px 20px 64px;
  }}
  header.hero {{
    display: grid;
    grid-template-columns: 1.25fr 1fr;
    gap: 20px;
    align-items: center;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 22px;
    margin-bottom: 24px;
  }}
  @media (max-width: 900px) {{
    header.hero {{ grid-template-columns: 1fr; }}
  }}
  .eyebrow {{
    font-size: 0.78rem;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--accent);
    font-weight: 700;
  }}
  h1 {{ margin: 6px 0 10px; font-size: clamp(1.35rem, 2.4vw, 1.95rem); line-height: 1.2; }}
  h2 {{ margin: 32px 0 14px; font-size: 1.22rem; display: flex; align-items: center; gap: 10px; }}
  p.sub {{ margin: 0 0 12px; color: var(--muted); font-size: 0.94rem; }}
  .meta-row {{ display: flex; flex-wrap: wrap; gap: 8px; font-size: 0.8rem; color: var(--muted); }}
  .pill {{
    background: var(--surface-2);
    border: 1px solid var(--border);
    padding: 4px 10px;
    border-radius: 999px;
  }}
  .ref-box {{
    position: relative;
    border-radius: 10px;
    overflow: hidden;
    border: 1px solid var(--border);
    cursor: zoom-in;
    background: #000;
  }}
  .ref-box img {{ display: block; width: 100%; height: auto; }}
  .ref-cap {{
    position: absolute; bottom: 8px; right: 8px;
    background: rgba(0,0,0,0.74); color: #fff;
    padding: 4px 10px; border-radius: 999px; font-size: 0.78rem;
  }}

  .cards {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
    gap: 14px;
  }}
  .kpi-card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-top: 3px solid var(--m-accent);
    border-radius: var(--radius);
    padding: 16px;
  }}
  .kpi-head {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; margin-bottom: 12px; }}
  .kpi-head h3 {{ margin: 2px 0 0; font-size: 1.04rem; }}
  .kpi-provider {{ font-size: 0.76rem; color: var(--muted); }}
  .kpi-provider code {{ font-family: var(--mono); }}
  .badge {{ font-size: 0.74rem; font-weight: 600; padding: 3px 9px; border-radius: 999px; white-space: nowrap; }}
  .badge-done {{ background: rgba(16,185,129,0.16); color: #34d399; border: 1px solid rgba(16,185,129,0.4); }}
  .badge-work {{ background: rgba(245,158,11,0.16); color: #fbbf24; border: 1px solid rgba(245,158,11,0.4); }}
  .badge-other {{ background: var(--surface-2); color: var(--muted); border: 1px solid var(--border); }}
  .kpi-grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; }}
  .stat {{ background: var(--surface-2); border-radius: 8px; padding: 8px 10px; }}
  .stat-label {{ display: block; font-size: 0.72rem; color: var(--muted); }}
  .stat-val {{ font-size: 0.94rem; font-family: var(--mono); }}

  .tabs {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 14px; }}
  .tab-btn {{
    background: var(--surface);
    color: var(--fg);
    border: 1px solid var(--border);
    padding: 7px 14px;
    border-radius: 8px;
    cursor: pointer;
    font-size: 0.88rem;
    font-weight: 500;
  }}
  .tab-btn[aria-pressed="true"] {{
    background: var(--accent);
    color: #111;
    border-color: var(--accent);
    font-weight: 700;
  }}
  .gallery-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(310px, 1fr));
    gap: 14px;
  }}
  .render-card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    overflow: hidden;
    display: flex;
    flex-direction: column;
  }}
  .render-head {{
    padding: 10px 14px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 1px solid var(--border);
    font-size: 0.88rem;
    font-weight: 600;
  }}
  .render-stage {{
    aspect-ratio: 16 / 9;
    background: #090b0e;
    display: flex;
    align-items: center;
    justify-content: center;
    color: var(--muted);
    font-size: 0.88rem;
    overflow: hidden;
  }}
  .render-stage img {{ width: 100%; height: 100%; object-fit: contain; cursor: zoom-in; display: block; }}
  .render-thumbs {{
    display: flex; flex-wrap: wrap; gap: 6px; padding: 8px 12px;
    border-top: 1px solid var(--border); background: var(--surface-2);
  }}
  .thumb-btn {{
    font-size: 0.75rem; padding: 3px 8px; border-radius: 6px;
    border: 1px solid var(--border); background: var(--surface); color: var(--fg); cursor: pointer;
  }}
  .thumb-btn.active {{ border-color: var(--accent); color: var(--accent); font-weight: 600; }}

  .compare-panel {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 16px;
  }}
  .compare-controls {{ display: flex; flex-wrap: wrap; gap: 12px; align-items: center; margin-bottom: 12px; }}
  .compare-controls select {{
    background: var(--surface-2); color: var(--fg); border: 1px solid var(--border);
    border-radius: 8px; padding: 6px 10px; font-size: 0.88rem;
  }}
  .slider-stage {{
    position: relative; width: 100%; max-width: 960px; aspect-ratio: 16 / 9;
    margin: 0 auto; background: #090b0e; border-radius: 10px; overflow: hidden;
    border: 1px solid var(--border); user-select: none;
  }}
  .slider-stage img {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain; pointer-events: none; }}
  .slider-top {{ clip-path: inset(0 50% 0 0); }}
  .slider-line {{ position: absolute; top: 0; bottom: 0; left: 50%; width: 2px; background: var(--accent); pointer-events: none; }}
  .slider-range {{ width: 100%; max-width: 960px; display: block; margin: 10px auto 0; accent-color: var(--accent); }}

  .charts-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
    gap: 16px;
  }}
  .chart-box {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 18px;
  }}
  .chart-box h3 {{ margin: 0 0 12px; font-size: 1rem; }}
  .bar-row {{ margin-bottom: 12px; }}
  .bar-meta {{ display: flex; justify-content: space-between; font-size: 0.84rem; margin-bottom: 4px; gap: 8px; }}
  .bar-track {{ height: 22px; background: var(--surface-2); border-radius: 6px; overflow: hidden; display: flex; }}
  .bar-seg {{ height: 100%; transition: width 0.25s ease; }}
  .legend {{ display: flex; flex-wrap: wrap; gap: 12px; margin-top: 10px; font-size: 0.78rem; color: var(--muted); }}
  .dot {{ display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 5px; vertical-align: middle; }}

  .table-wrapper {{
    overflow: auto; max-inline-size: 100%; border: 1px solid var(--border);
    border-radius: var(--radius); background: var(--surface); container-type: inline-size;
  }}
  table {{ width: 100%; border-collapse: separate; border-spacing: 0; font-size: 0.86rem; }}
  caption {{ text-align: left; padding: 12px 14px; font-weight: 600; color: var(--muted); border-bottom: 1px solid var(--border); }}
  thead th {{
    position: sticky; inset-block-start: 0; z-index: 1; background: var(--surface-2);
    padding: 10px 12px; text-align: left; border-bottom: 1px solid var(--border); white-space: nowrap;
  }}
  tbody th, tbody td {{ padding: 9px 12px; border-bottom: 1px solid var(--border); vertical-align: middle; }}
  tbody th {{ position: sticky; inset-inline-start: 0; background: var(--surface); text-align: left; font-weight: 600; }}
  td.num, th.num {{ text-align: right; font-family: var(--mono); }}
  .score-btn {{
    min-width: 56px; padding: 4px 10px; border-radius: 6px; border: 1px solid var(--border);
    background: var(--surface-2); color: var(--fg); font-family: var(--mono); font-weight: 700; cursor: pointer;
  }}
  .score-btn[data-v="1"] {{ background: rgba(16,185,129,0.2); border-color: #10b981; color: #34d399; }}
  .score-btn[data-v="0.5"] {{ background: rgba(245,158,11,0.2); border-color: #f59e0b; color: #fbbf24; }}
  .score-btn[data-v="0"] {{ background: rgba(239,68,68,0.18); border-color: #ef4444; color: #f87171; }}
  .score-actions {{ display: flex; gap: 10px; margin-top: 10px; flex-wrap: wrap; }}

  @container (width < 680px) {{
    table.responsive-cards, .responsive-cards thead, .responsive-cards tbody,
    .responsive-cards tr, .responsive-cards th, .responsive-cards td {{ display: block; }}
    .responsive-cards thead {{ display: none; }}
    .responsive-cards tr {{ margin: 10px; border: 1px solid var(--border); border-radius: 8px; overflow: hidden; }}
    .responsive-cards tbody th {{ position: sticky; inset-block-start: 0; z-index: 2; background: var(--surface-2); }}
    .responsive-cards td {{ display: flex; justify-content: space-between; text-align: right; }}
    .responsive-cards td::before {{ content: attr(data-label); color: var(--muted); font-family: var(--sans); text-align: left; }}
  }}

  dialog.lightbox {{
    padding: 0; border: 1px solid var(--border); border-radius: var(--radius);
    background: var(--surface); color: var(--fg); max-width: min(94vw, 1320px); max-height: 92vh; overflow: hidden;
  }}
  dialog.lightbox::backdrop {{ background: rgba(0, 0, 0, 0.78); backdrop-filter: blur(4px); }}
  .lb-bar {{ display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 10px 14px; border-bottom: 1px solid var(--border); background: var(--surface-2); }}
  .lb-body {{ padding: 12px; background: #090b0e; display: flex; justify-content: center; }}
  .lb-body img {{ max-width: 100%; max-height: 78vh; object-fit: contain; display: block; }}
  .btn-close {{ background: var(--surface); color: var(--fg); border: 1px solid var(--border); border-radius: 6px; padding: 5px 11px; cursor: pointer; }}
</style>
</head>
<body>
<div class="wrap">
  <header class="hero">
    <div>
      <div class="eyebrow">Слепой тест 3D-моделирования в Bob v1.0.3 · 4 модели</div>
      <h1>Стимпанк-револьвер: Opus 5.6 vs GPT-6.3 Astra vs Sonnet 5.6 vs Gemini 4 Neon</h1>
      <p class="sub">
        Все 4 модели получили одинаковое задание по 4-ракурсному референсу в чистых изолированных ворктри без упоминания теста.
        Время выполнения намеренно исключено из сравнения (первые 3 модели делили CPU при параллельном рендеринге, а Astra запускалась отдельно) — сравниваем <strong>точность</strong>, <strong>перерасчёт по API ($)</strong>, <strong>расход лимитов подписок (%)</strong> и <strong>геометрию Bob</strong>.
      </p>
      <div class="meta-row">
        <span class="pill">Обновлено: {html.escape(generated)}</span>
        <span class="pill">Opus 5.6: $4/$20 · кэш $0.20</span>
        <span class="pill">GPT-6.3 Astra: $8/$40 · кэш $0.40</span>
        <span class="pill">Sonnet 5.6: $2/$10 · кэш $0.10</span>
        <span class="pill">Gemini 4 Neon: $3/$15 · кэш $0.15</span>
      </div>
    </div>
    <div class="ref-box" onclick="openLightbox('assets/reference.jpg', 'Референс (4 ракурса)')">
      <img src="assets/reference.jpg" alt="Референс стимпанк-револьвера (4 ракурса)" />
      <span class="ref-cap">Референс · клик для зума</span>
    </div>
  </header>

  <section class="cards">
    {cards_markup}
  </section>

  <h2>1. Визуальное сравнение рендеров</h2>
  <div class="tabs" id="viewTabs">
    <button class="tab-btn" data-view="hero34" aria-pressed="true">Ракурс 3/4 (главный)</button>
    <button class="tab-btn" data-view="side" aria-pressed="false">Профиль</button>
    <button class="tab-btn" data-view="right" aria-pressed="false">Правая сторона</button>
    <button class="tab-btn" data-view="detail" aria-pressed="false">Крупный план</button>
  </div>
  <div class="gallery-grid" id="galleryGrid"></div>

  <h2>2. Интерактивная шторка «До / После» (Референс ↔ Модель или Модель ↔ Модель)</h2>
  <div class="compare-panel">
    <div class="compare-controls">
      <label>Слева: <select id="cmpLeft"></select></label>
      <label>Справа: <select id="cmpRight"></select></label>
    </div>
    <div class="slider-stage" id="sliderStage">
      <img id="cmpImgRight" alt="Правое изображение" />
      <img id="cmpImgLeft" class="slider-top" alt="Левое изображение" />
      <div class="slider-line" id="sliderLine"></div>
    </div>
    <input type="range" min="0" max="100" value="50" id="sliderRange" class="slider-range" aria-label="Позиция шторки сравнения" />
  </div>

  <h2>3. Стоимость по API ($), расход лимита подписки (%) и точность</h2>
  <div class="charts-grid">
    <div class="chart-box">
      <h3>Перерасчёт стоимости по API ($)</h3>
      <div id="costChart"></div>
      <div class="legend">
        <span><i class="dot" style="background:#f59e0b"></i>Output (вкл. thinking)</span>
        <span><i class="dot" style="background:#3b82f6"></i>Input (новый)</span>
        <span><i class="dot" style="background:#a855f7"></i>Cache Write</span>
        <span><i class="dot" style="background:#10b981"></i>Cache Read</span>
      </div>
    </div>
    <div class="chart-box">
      <h3>Расход 5-часового лимита подписки (%)</h3>
      <div id="quotaChart"></div>
      <p style="font-size:0.78rem;color:var(--muted);margin:10px 0 0">
        Claude Pro: Opus+Sonnet вместе съели +8% (разделено 70/30 по API-стоимости). Codex Plus: точная дельта 0%→17% из лога. Antigravity: ~22–24% из 49%→75%.
      </p>
    </div>
  </div>

  <h2>4. Детальная таблица метрик (токены, API $, лимиты, геометрия Bob)</h2>
  <div tabindex="0" role="region" aria-labelledby="metrics-cap" class="table-wrapper">
    <table class="responsive-cards">
      <caption id="metrics-cap">Точные замеры из read-only логов сессий и bob eval --scene --json (время исключено из-за разной загрузки CPU)</caption>
      <thead>
        <tr>
          <th>Модель</th>
          <th class="num">Точность</th>
          <th class="num">Лимит 5ч / нед.</th>
          <th class="num">Ходы / Tools</th>
          <th class="num">Input (нов.)</th>
          <th class="num">Cache Write</th>
          <th class="num">Cache Read</th>
          <th class="num">Output</th>
          <th class="num">Пик контекста</th>
          <th class="num">API $</th>
          <th class="num">Детали / WT</th>
          <th class="num">Фейсы / GLB</th>
        </tr>
      </thead>
      <tbody id="metricsBody"></tbody>
    </table>
  </div>

  <h2>5. Чеклист точности по референсу (14 пунктов — кликабельно: — / 0 / 0.5 / 1)</h2>
  <div tabindex="0" role="region" aria-labelledby="acc-cap" class="table-wrapper">
    <table class="responsive-cards">
      <caption id="acc-cap">Оценка соответствия каждому элементу референса (автосохранение в браузере + scores.json)</caption>
      <thead>
        <tr>
          <th>Элемент стимпанк-револьвера</th>
          {acc_headers}
        </tr>
      </thead>
      <tbody id="accuracyBody"></tbody>
    </table>
  </div>
  <div class="score-actions">
    <button class="tab-btn" id="exportScoresBtn">Скопировать оценки в JSON</button>
    <button class="tab-btn" id="resetScoresBtn">Сбросить локальные правки</button>
    <span id="scoreToast" class="pill" style="display:none"></span>
  </div>
</div>

<dialog id="lightbox" class="lightbox" closedby="any" aria-labelledby="lbTitle">
  <div class="lb-bar">
    <strong id="lbTitle">Просмотр</strong>
    <form method="dialog"><button type="submit" class="btn-close">Закрыть (Esc)</button></form>
  </div>
  <div class="lb-body"><img id="lbImg" alt="" /></div>
</dialog>

<script>
const DATA = {data_json};
const STORAGE_KEY = 'bob3d_revolver_scores_v2';

function fmt(n) {{
  if (n === null || n === undefined) return '—';
  return Math.round(n).toLocaleString('ru-RU');
}}

function openLightbox(src, title) {{
  const dlg = document.getElementById('lightbox');
  document.getElementById('lbImg').src = src;
  document.getElementById('lbImg').alt = title;
  document.getElementById('lbTitle').textContent = title;
  dlg.showModal();
}}

let currentView = 'hero34';
function pickRender(model, role) {{
  const entries = Object.entries(model.geometry.renders || {{}});
  if (!entries.length) return null;
  const exact = entries.find(([, v]) => v.role === role);
  if (exact) return {{ name: exact[0], ...exact[1] }};
  const nonPrev = entries.find(([, v]) => v.role !== 'preview');
  const first = nonPrev || entries[0];
  return {{ name: first[0], ...first[1] }};
}}

function renderGallery() {{
  const grid = document.getElementById('galleryGrid');
  grid.innerHTML = '';
  for (const m of DATA.models) {{
    const card = document.createElement('div');
    card.className = 'render-card';
    const picked = pickRender(m, currentView);
    const entries = Object.entries(m.geometry.renders || {{}});
    card.innerHTML = `
      <div class="render-head" style="border-top: 3px solid ${{m.accent}}">
        <span>${{m.label}}</span>
        <span style="color:var(--muted);font-size:0.78rem">${{picked ? picked.name : 'нет'}}</span>
      </div>
      <div class="render-stage">
        ${{picked
          ? `<img src="${{picked.asset}}" alt="${{m.label}} — ${{picked.name}}" onclick="openLightbox('${{picked.asset}}', '${{m.label}} · ${{picked.name}}')" />`
          : '<span>Рендер не найден</span>'
        }}
      </div>
      <div class="render-thumbs">
        ${{entries.map(([name, info]) =>
          `<button class="thumb-btn ${{picked && picked.name === name ? 'active' : ''}}"
            onclick="setCardImg(this, '${{info.asset}}', '${{m.label}} · ${{name}}', '${{name}}')">${{name}} (${{info.kb}} KB)</button>`
        ).join('')}}
      </div>
    `;
    grid.appendChild(card);
  }}
}}
window.setCardImg = function(btn, src, title, fname) {{
  const card = btn.closest('.render-card');
  card.querySelector('.render-stage').innerHTML = `<img src="${{src}}" alt="${{title}}" onclick="openLightbox('${{src}}', '${{title}}')" />`;
  card.querySelector('.render-head span:last-child').textContent = fname;
  card.querySelectorAll('.thumb-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
}};
document.getElementById('viewTabs').addEventListener('click', (e) => {{
  const btn = e.target.closest('.tab-btn');
  if (!btn) return;
  currentView = btn.dataset.view;
  document.querySelectorAll('#viewTabs .tab-btn').forEach(b => b.setAttribute('aria-pressed', String(b === btn)));
  renderGallery();
}});

function initCompare() {{
  const opts = [{{ label: 'Референс (4 ракурса)', src: 'assets/reference.jpg' }}];
  for (const m of DATA.models) {{
    for (const [name, info] of Object.entries(m.geometry.renders || {{}})) {{
      opts.push({{ label: `${{m.label}} — ${{name}}`, src: info.asset }});
    }}
  }}
  const selL = document.getElementById('cmpLeft');
  const selR = document.getElementById('cmpRight');
  selL.innerHTML = opts.map((o, i) => `<option value="${{i}}">${{o.label}}</option>`).join('');
  selR.innerHTML = selL.innerHTML;
  selL.value = '0';
  selR.value = String(Math.min(1, opts.length - 1));
  const update = () => {{
    document.getElementById('cmpImgLeft').src = opts[+selL.value]?.src || '';
    document.getElementById('cmpImgRight').src = opts[+selR.value]?.src || '';
  }};
  selL.onchange = update;
  selR.onchange = update;
  update();

  const rng = document.getElementById('sliderRange');
  const setPos = (v) => {{
    document.getElementById('cmpImgLeft').style.clipPath = `inset(0 ${{100 - v}}% 0 0)`;
    document.getElementById('sliderLine').style.left = `${{v}}%`;
  }};
  rng.addEventListener('input', () => setPos(rng.value));
  setPos(50);
}}

function renderCharts() {{
  const maxCost = Math.max(0.01, ...DATA.models.map(m => m.usage.cost.total));
  document.getElementById('costChart').innerHTML = DATA.models.map(m => {{
    const c = m.usage.cost;
    return `
      <div class="bar-row">
        <div class="bar-meta"><strong>${{m.label}}</strong><code>$${{c.total.toFixed(4)}}</code></div>
        <div class="bar-track" title="Output $${{c.output}} | Input $${{c.input}} | CacheWrite $${{c.cache_write}} | CacheRead $${{c.cache_read}}">
          <div class="bar-seg" style="width:${{(c.output/maxCost)*100}}%;background:#f59e0b"></div>
          <div class="bar-seg" style="width:${{(c.input/maxCost)*100}}%;background:#3b82f6"></div>
          <div class="bar-seg" style="width:${{(c.cache_write/maxCost)*100}}%;background:#a855f7"></div>
          <div class="bar-seg" style="width:${{(c.cache_read/maxCost)*100}}%;background:#10b981"></div>
        </div>
      </div>`;
  }}).join('');

  const maxQ = Math.max(1, ...DATA.models.map(m => m.quota_5h_pct || 0));
  document.getElementById('quotaChart').innerHTML = DATA.models.map(m => `
    <div class="bar-row">
      <div class="bar-meta"><strong>${{m.label}}</strong><code>~${{m.quota_5h_pct}}% 5ч · ${{m.quota_wk_pct}}% нед. (${{m.plan}})</code></div>
      <div class="bar-track" title="${{m.quota_note}}">
        <div class="bar-seg" style="width:${{(m.quota_5h_pct/maxQ)*100}}%;background:${{m.accent}}"></div>
      </div>
    </div>`).join('');
}}

function loadLocalScores() {{
  let merged = JSON.parse(JSON.stringify(DATA.scores || {{}}));
  try {{
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || 'null');
    if (saved) {{
      for (const k of Object.keys(saved)) {{
        merged[k] = Object.assign({{}}, merged[k] || {{}}, saved[k]);
      }}
    }}
  }} catch {{}}
  return merged;
}}
let scores = loadLocalScores();
const cycleOrder = [null, 1, 0.5, 0];

function renderMetricsTable() {{
  const maxPts = DATA.checklist.length;
  document.getElementById('metricsBody').innerHTML = DATA.models.map(m => {{
    const u = m.usage, g = m.geometry;
    const cw = u.cache_write_5m_tokens + u.cache_write_1h_tokens;
    const wt = g.parts_count !== null ? `${{g.parts_count}} / ${{g.watertight_count}} WT` : '—';
    const fg = g.total_faces !== null ? `${{fmt(g.total_faces)}} · ${{g.glb_kb ?? '—'}} KB` : '—';
    let sc = 0;
    for (const [id] of DATA.checklist) {{ const v = (scores[m.key] || {{}})[id]; if (typeof v === 'number') sc += v; }}
    return `<tr>
      <th>${{m.label}}</th>
      <td class="num" data-label="Точность"><strong>${{sc}}/${{maxPts}} (${{Math.round(sc/maxPts*100)}}%)</strong></td>
      <td class="num" data-label="Лимит 5ч / нед." title="${{m.quota_note}}">~${{m.quota_5h_pct}}% / ${{m.quota_wk_pct}}%</td>
      <td class="num" data-label="Ходы / Tools">${{u.turns}} / ${{u.tool_calls}}</td>
      <td class="num" data-label="Input (нов.)">${{fmt(u.input_tokens)}}</td>
      <td class="num" data-label="Cache Write">${{fmt(cw)}}</td>
      <td class="num" data-label="Cache Read">${{fmt(u.cache_read_tokens)}}</td>
      <td class="num" data-label="Output">${{fmt(u.output_tokens)}}</td>
      <td class="num" data-label="Пик контекста">${{fmt(u.peak_context)}}</td>
      <td class="num" data-label="API $"><strong>$${{u.cost.total.toFixed(4)}}</strong></td>
      <td class="num" data-label="Детали / WT">${{wt}}</td>
      <td class="num" data-label="Фейсы / GLB">${{fg}}</td>
    </tr>`;
  }}).join('');
}}

function renderAccuracy() {{
  const tbody = document.getElementById('accuracyBody');
  const keys = DATA.models.map(m => m.key);
  let rows = DATA.checklist.map(([id, title]) => {{
    const tds = keys.map(mk => {{
      const v = (scores[mk] || {{}})[id] ?? null;
      const lbl = v === null ? '—' : String(v);
      return `<td class="num" data-label="${{mk}}"><button class="score-btn" data-m="${{mk}}" data-id="${{id}}" data-v="${{v === null ? '' : v}}">${{lbl}}</button></td>`;
    }}).join('');
    return `<tr><th>${{title}}</th>${{tds}}</tr>`;
  }}).join('');

  const totals = keys.map(mk => {{
    let sum = 0, rated = 0;
    for (const [id] of DATA.checklist) {{
      const v = (scores[mk] || {{}})[id];
      if (typeof v === 'number') {{ sum += v; rated++; }}
    }}
    const maxPts = DATA.checklist.length;
    const pct = rated ? Math.round((sum / maxPts) * 100) : null;
    const cost = (DATA.models.find(m => m.key === mk)?.usage.cost.total) || 0;
    const cpb = sum > 0 ? `$${{(cost / sum).toFixed(3)}}/балл` : '—';
    return `<td class="num" data-label="${{mk}}"><strong>${{rated ? `${{sum}} / ${{maxPts}} (${{pct}}%)` : '—'}}</strong><br><span style="color:var(--muted);font-size:0.78rem">${{cpb}}</span></td>`;
  }}).join('');
  rows += `<tr style="background:var(--surface-2)"><th>Итоговая точность & цена за балл</th>${{totals}}</tr>`;
  tbody.innerHTML = rows;
}}

document.getElementById('accuracyBody').addEventListener('click', (e) => {{
  const btn = e.target.closest('.score-btn');
  if (!btn) return;
  const mk = btn.dataset.m, id = btn.dataset.id;
  scores[mk] = scores[mk] || {{}};
  const cur = scores[mk][id] ?? null;
  const next = cycleOrder[(cycleOrder.indexOf(cur) + 1) % cycleOrder.length];
  if (next === null) delete scores[mk][id]; else scores[mk][id] = next;
  localStorage.setItem(STORAGE_KEY, JSON.stringify(scores));
  renderAccuracy();
  renderMetricsTable();
}});
document.getElementById('exportScoresBtn').addEventListener('click', async () => {{
  const txt = JSON.stringify(scores, null, 2);
  try {{ await navigator.clipboard.writeText(txt); }} catch {{}}
  const t = document.getElementById('scoreToast');
  t.textContent = 'JSON оценок скопирован в буфер';
  t.style.display = 'inline-block';
}});
document.getElementById('resetScoresBtn').addEventListener('click', () => {{
  localStorage.removeItem(STORAGE_KEY);
  scores = loadLocalScores();
  renderAccuracy();
  renderMetricsTable();
}});

renderGallery();
initCompare();
renderCharts();
renderMetricsTable();
renderAccuracy();
</script>
</body>
</html>
"""


def main() -> None:
    COMPARE_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    ref_src = PROJECT_ROOT / "ref" / "steampunk_revolver_ref.jpg"
    if ref_src.exists():
        shutil.copy2(ref_src, ASSETS_DIR / "reference.jpg")

    orca_states = get_orca_states()
    models_data = []

    for key, cfg in PRICING.items():
        log_paths = glob.glob(cfg["log_glob"])
        if cfg["log_kind"] == "claude_jsonl":
            usage = parse_claude_jsonl(log_paths, cfg)
        elif cfg["log_kind"] == "codex_rollout":
            usage = parse_codex_rollout(log_paths, cfg)
        else:
            usage = parse_agy_transcript(log_paths, cfg)

        st_entry = orca_states.get(cfg["dispatch_id"]) or {}
        state = st_entry.get("state") or ("completed" if cfg["final_dir"].exists() else "unknown")
        geom = inspect_bob_model(key, cfg)
        models_data.append({
            "key": key,
            "label": cfg["label"],
            "provider": cfg["provider"],
            "plan": cfg["plan"],
            "model_id": cfg["model_id"],
            "accent": cfg["accent"],
            "state": state,
            "quota_5h_pct": cfg["quota_5h_pct"],
            "quota_wk_pct": cfg["quota_wk_pct"],
            "quota_note": cfg["quota_note"],
            "pricing": {k: cfg[k] for k in ("input", "output", "cache_read", "cache_write_5m", "cache_write_1h")},
            "usage": usage,
            "geometry": geom,
        })

    payload = {
        "generated_at": datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S"),
        "checklist": CHECKLIST_ITEMS,
        "scores": load_scores(),
        "models": models_data,
    }

    (COMPARE_DIR / "data.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    (COMPARE_DIR / "index.html").write_text(build_html(payload), encoding="utf-8")

    print(f"Generated: {COMPARE_DIR / 'index.html'}")
    for m in models_data:
        u = m["usage"]
        g = m["geometry"]
        print(
            f"  {m['key']:20s} [{m['state']:9s}] turns={u['turns']:2d} tools={u['tool_calls']:3d} "
            f"in={u['input_tokens']:6d} cw={u['cache_write_5m_tokens']+u['cache_write_1h_tokens']:6d} "
            f"cr={u['cache_read_tokens']:7d} out={u['output_tokens']:6d} "
            f"cost=${u['cost']['total']:.4f} q5h={m['quota_5h_pct']}% parts={g['parts_count']} renders={len(g['renders'])}"
        )


if __name__ == "__main__":
    main()
