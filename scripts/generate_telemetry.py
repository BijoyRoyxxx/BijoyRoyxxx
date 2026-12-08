"""Generate a Wine-Red live GitHub telemetry HUD SVG from the GitHub REST API."""

from __future__ import annotations

import html
import json
import os
import time
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

OWNER = os.environ.get("GITHUB_OWNER", "BijoyRoyxxx")
OUT_PATH = Path(__file__).resolve().parent.parent / "src" / "live-telemetry.svg"
UPTIME_OUT_PATH = Path(__file__).resolve().parent.parent / "src" / "uptime-monitor.svg"

LIVE_ENDPOINTS: list[tuple[str, str, str]] = [
    ("ShadowPulse", "https://shadowpulse.in.net", "Flagship API Observability"),
    ("2D / 3D Cyber Arcade", "https://bijoyroyxxx.github.io/BijoyRoyxxx/", "17 Live Canvas Games"),
    ("Dev Utility Toolbox", "https://bijoyroyxxx.github.io/BijoyRoyxxx/tools.html", "6 Client-Side Tools"),
    ("GEO-SHIELD", "https://ai-enabled-low-cost-real-time-mine.vercel.app/", "Mine Subsidence AI"),
    ("Email Dashboard", "https://professional-email-dashboard.vercel.app/", "Campaign Mail Suite"),
    ("RESQNET", "https://resqnet-7w72.onrender.com/", "Disaster Coordination"),
]

LANG_COLORS: dict[str, str] = {
    "Python": "#FB7185",
    "Jupyter Notebook": "#F59E0B",
    "TypeScript": "#E11D48",
    "JavaScript": "#FDE68A",
    "CSS": "#C084FC",
    "HTML": "#FDA4AF",
    "C++": "#F43F5E",
    "C": "#D4D4D8",
    "PLpgSQL": "#4ADE80",
    "Solidity": "#FBBF24",
    "Dockerfile": "#FB7185",
    "Batchfile": "#A1A1AA",
    "PowerShell": "#F472B6",
    "Other": "#71717A",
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

    bar_x = 42.0
    bar_w = 472.0
    bar_rects = []
    for idx, (lang, count) in enumerate(top_langs):
        seg_w = (count / total_bytes) * bar_w
        if idx == len(top_langs) - 1:
            seg_w = (42.0 + bar_w) - bar_x
        color = LANG_COLORS.get(lang, "#9F6B7A")
        bar_rects.append(
            f'<rect x="{bar_x:.2f}" y="220" width="{max(seg_w, 1.5):.2f}" height="12" fill="{color}"/>'
        )
        bar_x += seg_w

    legend_svg = []
    for idx, (lang, count) in enumerate(top_langs):
        col = idx % 2
        row = idx // 2
        lx = 42 + col * 242
        ly = 258 + row * 24
        pct = (count / total_bytes) * 100.0
        color = LANG_COLORS.get(lang, "#9F6B7A")
        safe_lang = html.escape(truncate(lang, 17))
        legend_svg.append(
            f'<circle cx="{lx + 5}" cy="{ly - 4}" r="4.5" fill="{color}"/>'
            f'<text x="{lx + 16}" y="{ly}" font-family="system-ui, -apple-system, sans-serif" font-size="12" fill="#E4E4E7">{safe_lang}</text>'
            f'<text x="{lx + 220}" y="{ly}" text-anchor="end" font-family="ui-monospace, Consolas, monospace" font-size="11.5" fill="#A1A1AA">{pct:.1f}%</text>'
        )

    recent_svg = []
    for idx, repo in enumerate(recent_projects):
        ry = 202 + idx * 34
        name = html.escape(truncate(str(repo.get("name", "")), 24))
        lang = str(repo.get("language") or "Code")
        color = LANG_COLORS.get(lang, "#D4D4D8")
        stars = int(repo.get("stargazers_count", 0))
        pushed = str(repo.get("pushed_at", ""))[:10]
        recent_svg.append(
            f'<rect x="564" y="{ry - 18}" width="494" height="28" rx="7" fill="#171419" stroke="#3B232D" stroke-width="1"/>'
            f'<circle cx="580" cy="{ry - 4}" r="4" fill="{color}"/>'
            f'<text x="592" y="{ry}" font-family="ui-monospace, Consolas, monospace" font-size="12" font-weight="700" fill="#FAFAFA">{name}</text>'
            f'<text x="872" y="{ry}" text-anchor="end" font-family="system-ui, sans-serif" font-size="11" fill="#D4D4D8">{html.escape(lang)}</text>'
            f'<text x="955" y="{ry}" text-anchor="end" font-family="ui-monospace, Consolas, monospace" font-size="11" fill="#FDE68A">★ {stars}</text>'
            f'<text x="1044" y="{ry}" text-anchor="end" font-family="ui-monospace, Consolas, monospace" font-size="11" fill="#A1A1AA">{pushed}</text>'
        )

    synced_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    public_repos_count = int(user.get("public_repos", len(own_repos)))
    lang_count = len(lang_bytes)

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 390" width="100%" fill="none">
  <defs>
    <linearGradient id="hudBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0B0A0D"/>
      <stop offset="55%" stop-color="#110F14"/>
      <stop offset="100%" stop-color="#171115"/>
    </linearGradient>
    <linearGradient id="hudBorder" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#522737"/>
      <stop offset="50%" stop-color="#9F1239"/>
      <stop offset="100%" stop-color="#3F232D"/>
    </linearGradient>
    <clipPath id="barClip">
      <rect x="42" y="220" width="472" height="12" rx="6"/>
    </clipPath>
    <linearGradient id="shimmer" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
  </defs>

  <rect x="1" y="1" width="1098" height="388" rx="16" fill="url(#hudBg)" stroke="url(#hudBorder)" stroke-width="1.4"/>

  <!-- Header Strip -->
  <path d="M 1 17 A 16 16 0 0 1 17 1 H 1083 A 16 16 0 0 1 1099 17 V 50 H 1 Z" fill="#161318"/>
  <line x1="1" y1="50" x2="1099" y2="50" stroke="#3B232D" stroke-width="1"/>
  <circle cx="26" cy="26" r="4.5" fill="#FB7185">
    <animate attributeName="opacity" values="1;0.45;1" dur="1.8s" repeatCount="indefinite"/>
  </circle>
  <text x="42" y="30" font-family="ui-monospace, 'Cascadia Code', Consolas, monospace" font-size="12.5" font-weight="700" letter-spacing="1.2" fill="#FAFAFA">{html.escape(OWNER.upper())} // LIVE GITHUB TELEMETRY HUD</text>
  <text x="1076" y="30" text-anchor="end" font-family="ui-monospace, Consolas, monospace" font-size="11.5" fill="#A1A1AA">AUTO-SYNCED: <tspan fill="#E4E4E7">{synced_at}</tspan></text>

  <!-- 4 KPI Cards -->
  <g transform="translate(22, 68)">
    <rect width="248" height="74" rx="11" fill="#151217" stroke="#3B232D" stroke-width="1.2"/>
    <line x1="10" y1="1" x2="238" y2="1" stroke="#FFFFFF" stroke-opacity="0.09"/>
    <text x="18" y="25" font-family="ui-monospace, Consolas, monospace" font-size="11" letter-spacing="0.8" fill="#A1A1AA">PUBLIC REPOSITORIES</text>
    <text x="18" y="57" font-family="system-ui, sans-serif" font-size="28" font-weight="800" fill="#FAFAFA">{public_repos_count}</text>
    <rect x="148" y="42" width="4" height="14" rx="1.5" fill="#522737"/><rect x="155" y="36" width="4" height="20" rx="1.5" fill="#9F1239"/><rect x="162" y="39" width="4" height="17" rx="1.5" fill="#86EFAC"/>
    <text x="230" y="55" text-anchor="end" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="700" fill="#86EFAC">ACTIVE</text>
  </g>
  <g transform="translate(290, 68)">
    <rect width="248" height="74" rx="11" fill="#151217" stroke="#3B232D" stroke-width="1.2"/>
    <line x1="10" y1="1" x2="238" y2="1" stroke="#FFFFFF" stroke-opacity="0.09"/>
    <text x="18" y="25" font-family="ui-monospace, Consolas, monospace" font-size="11" letter-spacing="0.8" fill="#A1A1AA">STARS EARNED</text>
    <text x="18" y="57" font-family="system-ui, sans-serif" font-size="28" font-weight="800" fill="#FAFAFA">{total_stars}</text>
    <text x="230" y="55" text-anchor="end" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="700" fill="#FDE68A">★ REPOS</text>
  </g>
  <g transform="translate(558, 68)">
    <rect width="248" height="74" rx="11" fill="#151217" stroke="#3B232D" stroke-width="1.2"/>
    <line x1="10" y1="1" x2="238" y2="1" stroke="#FFFFFF" stroke-opacity="0.09"/>
    <text x="18" y="25" font-family="ui-monospace, Consolas, monospace" font-size="11" letter-spacing="0.8" fill="#A1A1AA">LANGUAGES DETECTED</text>
    <text x="18" y="57" font-family="system-ui, sans-serif" font-size="28" font-weight="800" fill="#FB7185">{lang_count}</text>
    <text x="230" y="55" text-anchor="end" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="700" fill="#D4D4D8">POLYGLOT</text>
  </g>
  <g transform="translate(826, 68)">
    <rect width="252" height="74" rx="11" fill="#151217" stroke="#522737" stroke-width="1.2"/>
    <line x1="10" y1="1" x2="242" y2="1" stroke="#FFFFFF" stroke-opacity="0.09"/>
    <text x="18" y="25" font-family="ui-monospace, Consolas, monospace" font-size="11" letter-spacing="0.8" fill="#A1A1AA">REPO HOMEPAGES</text>
    <text x="18" y="57" font-family="system-ui, sans-serif" font-size="28" font-weight="800" fill="#86EFAC">{live_apps}</text>
    <text x="234" y="55" text-anchor="end" font-family="ui-monospace, Consolas, monospace" font-size="10.5" fill="#D4D4D8">+ shadowpulse.in.net</text>
  </g>

  <!-- Left Panel: Code DNA -->
  <rect x="22" y="158" width="516" height="178" rx="11" fill="#121015" stroke="#3B232D" stroke-width="1.2"/>
  <line x1="34" y1="159" x2="526" y2="159" stroke="#FFFFFF" stroke-opacity="0.07"/>
  <text x="42" y="185" font-family="ui-monospace, Consolas, monospace" font-size="12" font-weight="700" letter-spacing="1" fill="#FAFAFA">CODE DNA // PUBLIC REPOSITORIES</text>
  <text x="514" y="185" text-anchor="end" font-family="ui-monospace, Consolas, monospace" font-size="11" fill="#A1A1AA">{total_bytes // 1024:,} KB INDEXED</text>

  <rect x="42" y="220" width="472" height="12" rx="6" fill="#231D26"/>
  <g clip-path="url(#barClip)">
    {''.join(bar_rects)}
    <rect x="-120" y="220" width="120" height="12" fill="url(#shimmer)">
      <animate attributeName="x" values="-120;560" dur="3.6s" repeatCount="indefinite"/>
    </rect>
  </g>
  {''.join(legend_svg)}

  <!-- Right Panel: Recently Shipped -->
  <rect x="550" y="158" width="528" height="178" rx="11" fill="#121015" stroke="#3B232D" stroke-width="1.2"/>
  <line x1="562" y1="159" x2="1066" y2="159" stroke="#FFFFFF" stroke-opacity="0.07"/>
  <text x="568" y="181" font-family="ui-monospace, Consolas, monospace" font-size="12" font-weight="700" letter-spacing="1" fill="#FAFAFA">RECENTLY PUSHED PUBLIC REPOS</text>
  <text x="1058" y="181" text-anchor="end" font-family="ui-monospace, Consolas, monospace" font-size="11" fill="#A1A1AA">LAST PUSHED</text>
  {''.join(recent_svg)}

  <!-- Bottom Pulse & Engineering Milestones -->
  <g transform="translate(22, 348)">
    <rect width="1056" height="28" rx="8" fill="#151217" stroke="#3B232D" stroke-width="1"/>
    <path stroke="#9F1239" stroke-opacity="0.45" stroke-width="4.2" stroke-linecap="round" fill="none">
      <animate attributeName="d" dur="3.6s" repeatCount="indefinite" values="
        M 14 14 C 42 5, 68 23, 94 14 C 112 8, 126 20, 140 14;
        M 14 14 C 42 23, 68 5, 94 14 C 112 20, 126 8, 140 14;
        M 14 14 C 42 5, 68 23, 94 14 C 112 8, 126 20, 140 14"/>
    </path>
    <path stroke="#FB7185" stroke-width="2" stroke-linecap="round" fill="none">
      <animate attributeName="d" dur="3.6s" repeatCount="indefinite" values="
        M 14 14 C 42 5, 68 23, 94 14 C 112 8, 126 20, 140 14;
        M 14 14 C 42 23, 68 5, 94 14 C 112 20, 126 8, 140 14;
        M 14 14 C 42 5, 68 23, 94 14 C 112 8, 126 20, 140 14"/>
    </path>
    <path stroke="#FDE68A" stroke-width="1.1" stroke-linecap="round" fill="none">
      <animate attributeName="d" dur="4.0s" repeatCount="indefinite" values="
        M 14 14 C 45 7, 70 21, 94 14 C 112 10, 126 18, 140 14;
        M 14 14 C 45 21, 70 7, 94 14 C 112 18, 126 10, 140 14;
        M 14 14 C 45 7, 70 21, 94 14 C 112 10, 126 18, 140 14"/>
    </path>
    <text x="156" y="18" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="700" fill="#FB7185">FLAGSHIP:</text>
    <text x="234" y="18" font-family="ui-monospace, Consolas, monospace" font-size="11" fill="#E4E4E7">ShadowPulse (shadowpulse.in.net)  •  Multi-Agent AI  •  Full-Stack TS/React  •  FastAPI + pgvector</text>
  </g>
</svg>
"""

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(svg, encoding="utf-8")
    print(f"Wrote {OUT_PATH} ({public_repos_count} repos, {total_stars} stars, {lang_count} langs)")
    render_uptime_svg(synced_at)


def probe_url(url: str) -> tuple[int, int]:
    """Probe a live URL and return (http_status, latency_ms)."""
    req = urllib.request.Request(url, headers={"User-Agent": f"{OWNER}-uptime-probe"})
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            ms = int((time.perf_counter() - t0) * 1000)
            return int(resp.status), ms
    except urllib.error.HTTPError as err:
        ms = int((time.perf_counter() - t0) * 1000)
        return int(err.code), ms
    except Exception:
        ms = int((time.perf_counter() - t0) * 1000)
        return 0, ms


def render_uptime_svg(synced_at: str) -> None:
    cards = []
    online_count = 0
    for idx, (name, url, subtitle) in enumerate(LIVE_ENDPOINTS):
        code, ms = probe_url(url)
        col = idx % 3
        row = idx // 3
        x = 24 + col * 356
        y = 70 + row * 92
        bar_w = max(24, min(304, int((1.0 - min(ms, 3000) / 3500.0) * 304)))
        if 200 <= code < 400:
            online_count += 1
            badge_bg, badge_fg, badge_txt = "#0F291E", "#86EFAC", f"{code} OK • {ms}ms"
            dot_col, bar_col = "#4ADE80", "#34D399"
        elif code == 503:
            badge_bg, badge_fg, badge_txt = "#2E1C07", "#FDE68A", f"SLEEP 503 • {ms}ms"
            dot_col, bar_col, bar_w = "#FBBF24", "#FBBF24", 120
        else:
            badge_bg, badge_fg, badge_txt = "#3A0B19", "#FDA4AF", f"STATUS {code or 'ERR'}"
            dot_col, bar_col, bar_w = "#FB7185", "#9F1239", 44

        cards.append(
            f'<g transform="translate({x}, {y})">'
            f'<rect width="340" height="78" rx="11" fill="#151217" stroke="#3B232D" stroke-width="1.2"/>'
            f'<line x1="10" y1="1" x2="330" y2="1" stroke="#FFFFFF" stroke-opacity="0.08"/>'
            f'<circle cx="18" cy="24" r="4.5" fill="{dot_col}"/>'
            f'<text x="31" y="28" font-family="system-ui, sans-serif" font-size="13.5" font-weight="700" fill="#FAFAFA">{html.escape(name)}</text>'
            f'<text x="18" y="51" font-family="ui-monospace, Consolas, monospace" font-size="11" fill="#A1A1AA">{html.escape(subtitle)}</text>'
            f'<rect x="18" y="62" width="304" height="4" rx="2" fill="#231D26"/>'
            f'<rect x="18" y="62" width="{bar_w}" height="4" rx="2" fill="{bar_col}"/>'
            f'<rect x="206" y="13" width="122" height="22" rx="11" fill="{badge_bg}" stroke="{badge_fg}" stroke-opacity="0.45"/>'
            f'<text x="267" y="28" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="10.5" font-weight="700" fill="{badge_fg}">{badge_txt}</text>'
            f"</g>"
        )

    uptime_svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 268" width="100%" fill="none">
  <defs>
    <linearGradient id="upBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0B0A0D"/>
      <stop offset="55%" stop-color="#110F14"/>
      <stop offset="100%" stop-color="#171115"/>
    </linearGradient>
    <linearGradient id="upBorder" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#3B232D"/>
      <stop offset="50%" stop-color="#9F1239"/>
      <stop offset="100%" stop-color="#3F232D"/>
    </linearGradient>
  </defs>
  <rect x="1" y="1" width="1098" height="266" rx="16" fill="url(#upBg)" stroke="url(#upBorder)" stroke-width="1.4"/>
  <path d="M 1 17 A 16 16 0 0 1 17 1 H 1083 A 16 16 0 0 1 1099 17 V 50 H 1 Z" fill="#161318"/>
  <line x1="1" y1="50" x2="1099" y2="50" stroke="#3B232D" stroke-width="1"/>
  <circle cx="26" cy="26" r="4.5" fill="#4ADE80">
    <animate attributeName="opacity" values="1;0.45;1" dur="1.8s" repeatCount="indefinite"/>
  </circle>
  <text x="42" y="30" font-family="ui-monospace, Consolas, monospace" font-size="12.5" font-weight="700" letter-spacing="1.2" fill="#FAFAFA">
    LIVE DEPLOYMENT HEALTH &amp; LATENCY MONITOR ({online_count}/{len(LIVE_ENDPOINTS)} ONLINE)
  </text>
  <text x="1076" y="30" text-anchor="end" font-family="ui-monospace, Consolas, monospace" font-size="11.5" fill="#A1A1AA">PROBED: <tspan fill="#E4E4E7">{synced_at}</tspan></text>
  {''.join(cards)}
</svg>
"""
    UPTIME_OUT_PATH.write_text(uptime_svg, encoding="utf-8")
    print(f"Wrote {UPTIME_OUT_PATH} ({online_count}/{len(LIVE_ENDPOINTS)} online)")


if __name__ == "__main__":
    main()
