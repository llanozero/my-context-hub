#!/usr/bin/env python3
"""Minimal zero-API-key sync script: fetch source repos + local context/*.md -> render docs/index.html & docs/context.md."""

import argparse
from datetime import datetime, timezone
import html
import json
import os
from pathlib import Path
import sys
import urllib.error
import urllib.request

import yaml

ROOT = Path(__file__).resolve().parents[2]


def gh_get(url: str) -> dict | None:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "my-context-hub/0.1",
    }
    token = os.getenv("GITHUB_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        print(f"[WARN] Failed {url}: {exc}", file=sys.stderr)
        return None


def fetch_repo_snapshot(entry: dict, dry_run: bool) -> dict:
    full_name = entry["repo"].strip()
    if dry_run:
        return {
            "repo": full_name,
            "url": f"https://github.com/{full_name}",
            "tag": entry.get("tag", ""),
            "note": entry.get("note", ""),
            "stars": 1200,
            "language": "Go",
            "pushed_at": "2026-12-28",
            "latest_release": "v1.0.0 (mock)",
            "description": "Offline mock description for dry-run verification.",
        }

    meta = gh_get(f"https://api.github.com/repos/{full_name}") or {}
    rel = gh_get(f"https://api.github.com/repos/{full_name}/releases/latest") or {}
    pushed = (meta.get("pushed_at") or "")[:10]
    return {
        "repo": full_name,
        "url": meta.get("html_url") or f"https://github.com/{full_name}",
        "tag": entry.get("tag", ""),
        "note": entry.get("note", ""),
        "stars": int(meta.get("stargazers_count", 0)),
        "language": meta.get("language") or "",
        "pushed_at": pushed,
        "latest_release": rel.get("tag_name") or "",
        "description": meta.get("description") or "",
    }


def load_context_notes(context_dir: Path) -> list[dict]:
    notes = []
    if not context_dir.exists():
        return notes
    for md_file in sorted(context_dir.glob("*.md")):
        raw = md_file.read_text(encoding="utf-8").strip()
        first_line = raw.splitlines()[0].lstrip("# ").strip() if raw else md_file.stem
        notes.append({"filename": md_file.name, "title": first_line, "content": raw})
    return notes


def render_context_md(site_title: str, now_iso: str, repos: list[dict], notes: list[dict]) -> str:
    lines = [f"# {site_title} — 干净上下文汇总", f"更新时间：{now_iso}", "", "## 来源仓库最新状态", ""]
    for r in repos:
        rel_str = f" | Release: {r['latest_release']}" if r["latest_release"] else ""
        lines.append(
            f"- **{r['repo']}** ({r['stars']}★ | {r['language'] or 'N/A'} | 更新: {r['pushed_at'] or '未知'}{rel_str}) — {r['url']}"
        )
        if r["note"]:
            lines.append(f"  - 关注点：{r['note']}")
        if r["description"]:
            lines.append(f"  - 简介：{r['description']}")
    lines.extend(["", "## 已沉淀上下文（context/）", ""])
    for n in notes:
        lines.extend([f"### {n['filename']}", "", n["content"], ""])
    return "\n".join(lines).strip() + "\n"


def render_index_html(site_title: str, now_iso: str, repos: list[dict], notes: list[dict]) -> str:
    repo_cards = []
    for r in repos:
        tag_html = f'<span class="badge accent">{html.escape(r["tag"])}</span>' if r["tag"] else ""
        rel_html = f'<span class="badge">{html.escape(r["latest_release"])}</span>' if r["latest_release"] else ""
        repo_cards.append(
            f"""<article class="card">
  <div class="meta">
    {tag_html}
    <span class="badge">★ {r['stars']}</span>
    <span class="badge">{html.escape(r['language'] or 'Other')}</span>
    <span class="badge">更新 {html.escape(r['pushed_at'] or '-')}</span>
    {rel_html}
  </div>
  <h3><a href="{html.escape(r['url'])}" target="_blank" rel="noopener">{html.escape(r['repo'])}</a></h3>
  <p>{html.escape(r['description'])}</p>
  <p class="muted">关注点：{html.escape(r['note'] or '无')}</p>
</article>"""
        )

    note_cards = []
    for n in notes:
        preview = html.escape(n["content"][:400] + ("..." if len(n["content"]) > 400 else ""))
        note_cards.append(
            f"""<article class="card">
  <div class="meta"><span class="badge">{html.escape(n['filename'])}</span></div>
  <h3>{html.escape(n['title'])}</h3>
  <pre class="note">{preview}</pre>
</article>"""
        )

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width,initial-scale=1" />
  <title>{html.escape(site_title)}</title>
  <style>
    :root {{ --bg:#0f172a; --card:#1e293b; --text:#f1f5f9; --muted:#94a3b8; --accent:#38bdf8; --border:#334155; }}
    body {{ margin:0; font-family:system-ui,-apple-system,sans-serif; background:var(--bg); color:var(--text); line-height:1.6; }}
    main {{ max-width:920px; margin:0 auto; padding:28px 20px 56px; }}
    header {{ display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; border-bottom:1px solid var(--border); padding-bottom:16px; margin-bottom:24px; }}
    h1 {{ margin:0; font-size:1.5rem; }}
    h2 {{ margin:28px 0 12px; font-size:1.15rem; color:var(--accent); }}
    h3 {{ margin:8px 0 6px; font-size:1.05rem; }}
    a {{ color:var(--accent); text-decoration:none; }}
    a:hover {{ text-decoration:underline; }}
    .actions {{ display:flex; gap:10px; align-items:center; }}
    button {{ background:var(--accent); color:#0f172a; border:none; border-radius:8px; padding:8px 14px; font-weight:600; cursor:pointer; }}
    button:hover {{ opacity:0.9; }}
    .grid {{ display:grid; gap:14px; }}
    .card {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:16px 18px; }}
    .meta {{ display:flex; gap:8px; flex-wrap:wrap; }}
    .badge {{ font-size:0.78rem; padding:2px 8px; border-radius:999px; background:#0f172a; border:1px solid var(--border); color:var(--muted); }}
    .badge.accent {{ color:var(--accent); border-color:var(--accent); }}
    .muted {{ color:var(--muted); font-size:0.86rem; margin:6px 0 0; }}
    pre.note {{ white-space:pre-wrap; word-break:break-word; font-family:ui-monospace,SFMono-Regular,monospace; font-size:0.86rem; color:#cbd5e1; margin:8px 0 0; }}
  </style>
</head>
<body>
  <main>
    <header>
      <div>
        <h1>{html.escape(site_title)}</h1>
        <div class="muted">自动更新于 {now_iso}</div>
      </div>
      <div class="actions">
        <button id="copyBtn" onclick="copyContext()">一键复制干净上下文</button>
        <a href="context.md" target="_blank">查看 context.md</a>
      </div>
    </header>

    <h2>来源仓库动态（Actions 自动巡检）</h2>
    <section class="grid">{''.join(repo_cards) or '<p class="muted">暂未配置来源仓库。</p>'}</section>

    <h2>已沉淀上下文（context/）</h2>
    <section class="grid">{''.join(note_cards) or '<p class="muted">暂无上下文笔记。</p>'}</section>
  </main>
  <script>
    async function copyContext() {{
      const btn = document.getElementById('copyBtn');
      try {{
        const text = await (await fetch('context.md')).text();
        await navigator.clipboard.writeText(text);
        btn.textContent = '已复制，可直接粘贴给网页版模型';
        setTimeout(() => btn.textContent = '一键复制干净上下文', 2500);
      }} catch (e) {{
        window.open('context.md', '_blank');
      }}
    }}
  </script>
</body>
</html>
"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run-mock", action="store_true")
    args = parser.parse_args()

    cfg = yaml.safe_load((ROOT / "sources.yaml").read_text(encoding="utf-8"))
    site_title = cfg.get("site_title", "My Context Hub")
    repos = [fetch_repo_snapshot(item, args.dry_run_mock) for item in cfg.get("repos", [])]
    notes = load_context_notes(ROOT / "context")

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    docs_dir = ROOT / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    (docs_dir / "context.md").write_text(render_context_md(site_title, now_iso, repos, notes), encoding="utf-8")
    (docs_dir / "index.html").write_text(render_index_html(site_title, now_iso, repos, notes), encoding="utf-8")
    print(f"[OK] Synced {len(repos)} repos and {len(notes)} context notes -> docs/")


if __name__ == "__main__":
    main()
