"""Generate a live GitHub telemetry HUD SVG from the GitHub REST API."""

from __future__ import annotations

import html
import json
import os
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

OWNER = os.environ.get("GITHUB_OWNER", "BijoyRoyxxx")
OUT_PATH = Path(__file__).resolve().parent.parent / "src" / "live-telemetry.svg"

LANG_COLORS: dict[str, str] = {
    "Python": "#38BDF8",
    "Jupyter Notebook": "#F97316",
    "TypeScript": "#3B82F6",
    "JavaScript": "#FACC15",
    "CSS": "#A855F7",
    "HTML": "#FB7185",
    "C++": "#EC4899",
    "C": "#94A3B8",
    "PLpgSQL": "#22C55E",
    "Solidity": "#6366F1",
    "Dockerfile": "#0EA5E9",
    "Batchfile": "#64748B",
    "PowerShell": "#0284C7",
    "Other": "#475569",
}


def github_get(url: str) -> object:
    """Fetch JSON from the GitHub REST API with optional token auth."""
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{OWNER}-profile-telemetry",
    }
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def truncate(text: str, limit: int) -> str:
    """Truncate text cleanly with an ellipsis if it exceeds limit."""
    return text if len(text) <= limit else text[: limit - 1] + "…"


def main() -> None:
    user = github_get(f"https://api.github.com/users/{OWNER}")
    repos = github_get(
        f"https://api.github.com/users/{OWNER}/repos?per_page=100&sort=pushed"
    )
    if not isinstance(user, dict) or not isinstance(repos, list):
        raise RuntimeError("Unexpected GitHub API response format")

    own_repos = [r for r in repos if not r.get("fork")]
    total_stars = sum(int(r.get("stargazers_count", 0)) for r in own_repos)
    live_apps = sum(1 for r in own_repos if (r.get("homepage") or "").strip())

    lang_bytes: dict[str, int] = defaultdict(int)
    for repo in own_repos:
        lang_url = repo.get("languages_url")
        if not lang_url:
            continue
        data = github_get(lang_url)
        if isinstance(data, dict):
            for lang, count in data.items():
                lang_bytes[lang] += int(count)

    total_bytes = max(sum(lang_bytes.values()), 1)
    sorted_langs = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)
    top_langs = sorted_langs[:6]
    other_bytes = sum(v for _, v in sorted_langs[6:])
    if other_bytes > 0:
        top_langs.append(("Other", other_bytes))

    recent_projects = [
        r for r in own_repos if r.get("name", "").lower() != OWNER.lower()
    ][:4]

    # Build stacked bar segments (total width = 472px)
    bar_x = 42.0
    bar_w = 472.0
    bar_rects = []
    for idx, (lang, count) in enumerate(top_langs):
        seg_w = (count / total_bytes) * bar_w
        if idx == len(top_langs) - 1:
            seg_w = (42.0 + bar_w) - bar_x
        color = LANG_COLORS.get(lang, "#64748B")
        bar_rects.append(
            f'<rect x="{bar_x:.2f}" y="220" width="{max(seg_w, 1.5):.2f}" height="12" fill="{color}"/>'
        )
        bar_x += seg_w

    # Build 2-column legend for top languages (up to 7 items)
    legend_svg = []
    for idx, (lang, count) in enumerate(top_langs):
        col = idx % 2
        row = idx // 2
        lx = 42 + col * 242
        ly = 258 + row * 24
        pct = (count / total_bytes) * 100.0
        color = LANG_COLORS.get(lang, "#64748B")
        safe_lang = html.escape(truncate(lang, 17))
        legend_svg.append(
            f'<circle cx="{lx + 5}" cy="{ly - 4}" r="4.5" fill="{color}"/>'
            f'<text x="{lx + 16}" y="{ly}" font-family="system-ui, -apple-system, sans-serif" font-size="12" fill="#E2E8F0">{safe_lang}</text>'
            f'<text x="{lx + 220}" y="{ly}" text-anchor="end" font-family="ui-monospace, Consolas, monospace" font-size="11.5" fill="#94A3B8">{pct:.1f}%</text>'
        )

    # Build right panel recent projects list
    recent_svg = []
    for idx, repo in enumerate(recent_projects):
        ry = 202 + idx * 34
        name = html.escape(truncate(str(repo.get("name", "")), 24))
        lang = str(repo.get("language") or "Code")
        color = LANG_COLORS.get(lang, "#94A3B8")
        stars = int(repo.get("stargazers_count", 0))
        pushed = str(repo.get("pushed_at", ""))[:10]
        recent_svg.append(
            f'<rect x="564" y="{ry - 18}" width="494" height="28" rx="7" fill="#0F172A" stroke="#1E293B" stroke-width="1"/>'
            f'<circle cx="580" cy="{ry - 4}" r="4" fill="{color}"/>'
            f'<text x="592" y="{ry}" font-family="ui-monospace, Consolas, monospace" font-size="12" font-weight="700" fill="#F8FAFC">{name}</text>'
            f'<text x="872" y="{ry}" text-anchor="end" font-family="system-ui, sans-serif" font-size="11" fill="#94A3B8">{html.escape(lang)}</text>'
            f'<text x="955" y="{ry}" text-anchor="end" font-family="ui-monospace, Consolas, monospace" font-size="11" fill="#FACC15">★ {stars}</text>'
            f'<text x="1044" y="{ry}" text-anchor="end" font-family="ui-monospace, Consolas, monospace" font-size="11" fill="#64748B">{pushed}</text>'
        )

    synced_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    public_repos_count = int(user.get("public_repos", len(own_repos)))
    lang_count = len(lang_bytes)

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 390" width="100%" fill="none">
  <defs>
    <linearGradient id="hudBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#080C15"/>
      <stop offset="55%" stop-color="#0D1117"/>
      <stop offset="100%" stop-color="#0A1628"/>
    </linearGradient>
    <linearGradient id="hudBorder" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.5"/>
      <stop offset="50%" stop-color="#2563EB" stop-opacity="0.35"/>
      <stop offset="100%" stop-color="#FACC15" stop-opacity="0.5"/>
    </linearGradient>
    <clipPath id="barClip">
      <rect x="42" y="220" width="472" height="12" rx="6"/>
    </clipPath>
    <linearGradient id="shimmer" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    <filter id="pulseGlow" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="2.5" result="b"/>
      <feMerge>
        <feMergeNode in="b"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
  </defs>

  <rect x="1" y="1" width="1098" height="388" rx="18" fill="url(#hudBg)" stroke="url(#hudBorder)" stroke-width="1.5"/>

  <!-- Header Strip -->
  <path d="M 1 19 A 18 18 0 0 1 19 1 H 1081 A 18 18 0 0 1 1099 19 V 50 H 1 Z" fill="#111827" fill-opacity="0.85"/>
  <line x1="1" y1="50" x2="1099" y2="50" stroke="#1E293B" stroke-width="1"/>
  <circle cx="26" cy="26" r="5" fill="#22C55E" filter="url(#pulseGlow)">
    <animate attributeName="opacity" values="1;0.35;1" dur="1.7s" repeatCount="indefinite"/>
  </circle>
  <text x="42" y="30" font-family="ui-monospace, 'Cascadia Code', Consolas, monospace" font-size="13" font-weight="700" letter-spacing="1.4" fill="#F8FAFC">{html.escape(OWNER.upper())} // LIVE GITHUB TELEMETRY HUD</text>
  <text x="1076" y="30" text-anchor="end" font-family="ui-monospace, Consolas, monospace" font-size="11.5" fill="#64748B">AUTO-SYNCED: <tspan fill="#7DD3FC">{synced_at}</tspan></text>

  <!-- 4 KPI Cards -->
  <g transform="translate(22, 68)">
    <rect width="248" height="74" rx="12" fill="#0F172A" stroke="#1E293B" stroke-width="1.2"/>
    <text x="18" y="25" font-family="ui-monospace, Consolas, monospace" font-size="11" letter-spacing="1" fill="#94A3B8">PUBLIC REPOSITORIES</text>
    <text x="18" y="57" font-family="system-ui, sans-serif" font-size="28" font-weight="800" fill="#38BDF8">{public_repos_count}</text>
    <text x="230" y="55" text-anchor="end" font-family="ui-monospace, Consolas, monospace" font-size="11" fill="#4ADE80">ACTIVE</text>
  </g>
  <g transform="translate(290, 68)">
    <rect width="248" height="74" rx="12" fill="#0F172A" stroke="#1E293B" stroke-width="1.2"/>
    <text x="18" y="25" font-family="ui-monospace, Consolas, monospace" font-size="11" letter-spacing="1" fill="#94A3B8">STARS EARNED</text>
    <text x="18" y="57" font-family="system-ui, sans-serif" font-size="28" font-weight="800" fill="#FACC15">{total_stars}</text>
    <text x="230" y="55" text-anchor="end" font-family="ui-monospace, Consolas, monospace" font-size="11" fill="#FDE047">★ REPOS</text>
  </g>
  <g transform="translate(558, 68)">
    <rect width="248" height="74" rx="12" fill="#0F172A" stroke="#1E293B" stroke-width="1.2"/>
    <text x="18" y="25" font-family="ui-monospace, Consolas, monospace" font-size="11" letter-spacing="1" fill="#94A3B8">LANGUAGES DETECTED</text>
    <text x="18" y="57" font-family="system-ui, sans-serif" font-size="28" font-weight="800" fill="#C084FC">{lang_count}</text>
    <text x="230" y="55" text-anchor="end" font-family="ui-monospace, Consolas, monospace" font-size="11" fill="#D8B4FE">POLYGLOT</text>
  </g>
  <g transform="translate(826, 68)">
    <rect width="252" height="74" rx="12" fill="#0F172A" stroke="#1E293B" stroke-width="1.2"/>
    <text x="18" y="25" font-family="ui-monospace, Consolas, monospace" font-size="11" letter-spacing="1" fill="#94A3B8">LIVE WEB DEPLOYMENTS</text>
    <text x="18" y="57" font-family="system-ui, sans-serif" font-size="28" font-weight="800" fill="#4ADE80">{live_apps}</text>
    <text x="234" y="55" text-anchor="end" font-family="ui-monospace, Consolas, monospace" font-size="11" fill="#7DD3FC">VERCEL / RENDER</text>
  </g>

  <!-- Left Panel: Code DNA -->
  <rect x="22" y="158" width="516" height="178" rx="12" fill="#0B111D" stroke="#1E293B" stroke-width="1.2"/>
  <text x="42" y="185" font-family="ui-monospace, Consolas, monospace" font-size="12" font-weight="700" letter-spacing="1" fill="#E2E8F0">CODE DNA // ALL REPOSITORIES</text>
  <text x="514" y="185" text-anchor="end" font-family="ui-monospace, Consolas, monospace" font-size="11" fill="#64748B">{total_bytes // 1024:,} KB INDEXED</text>

  <g clip-path="url(#barClip)">
    {''.join(bar_rects)}
    <rect x="-120" y="220" width="120" height="12" fill="url(#shimmer)">
      <animate attributeName="x" values="-120;560" dur="3.4s" repeatCount="indefinite"/>
    </rect>
  </g>
  {''.join(legend_svg)}

  <!-- Right Panel: Recently Shipped -->
  <rect x="550" y="158" width="528" height="178" rx="12" fill="#0B111D" stroke="#1E293B" stroke-width="1.2"/>
  <text x="568" y="181" font-family="ui-monospace, Consolas, monospace" font-size="12" font-weight="700" letter-spacing="1" fill="#E2E8F0">RECENTLY SHIPPED SYSTEMS</text>
  <text x="1058" y="181" text-anchor="end" font-family="ui-monospace, Consolas, monospace" font-size="11" fill="#64748B">LAST PUSHED</text>
  {''.join(recent_svg)}

  <!-- Bottom Pulse & Engineering Milestones -->
  <g transform="translate(22, 348)">
    <rect width="1056" height="28" rx="8" fill="#0F172A" stroke="#1E293B" stroke-width="1"/>
    <path d="M 14 14 H 54 L 62 6 L 70 22 L 78 9 L 86 19 L 94 14 H 140" stroke="#38BDF8" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M 14 14 H 54 L 62 6 L 70 22 L 78 9 L 86 19 L 94 14 H 140" stroke="#FACC15" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="28 140" filter="url(#pulseGlow)">
      <animate attributeName="stroke-dashoffset" values="168;0" dur="2.2s" repeatCount="indefinite"/>
    </path>
    <text x="156" y="18" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="700" fill="#94A3B8">MILESTONES:</text>
    <text x="248" y="18" font-family="ui-monospace, Consolas, monospace" font-size="11" fill="#7DD3FC">Multi-Agent AI  •  Full-Stack TS/React  •  FastAPI + WebSockets  •  RAG / pgvector  •  C/C++ Systems</text>
  </g>
</svg>
"""

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(svg, encoding="utf-8")
    print(f"Wrote {OUT_PATH} ({public_repos_count} repos, {total_stars} stars, {lang_count} langs)")


if __name__ == "__main__":
    main()
