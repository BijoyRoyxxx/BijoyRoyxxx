"""Playable Community Crimson Matrix (Tic-Tac-Toe vs BijoyAI) engine & SVG/README renderer."""

from __future__ import annotations

import argparse
import html
import json
import os
import random
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE_PATH = ROOT / "data" / "arena_state.json"
SVG_PATH = ROOT / "src" / "crimson-arena.svg"
README_PATH = ROOT / "README.md"

WIN_LINES: list[tuple[int, int, int]] = [
    (0, 1, 2),
    (3, 4, 5),
    (6, 7, 8),
    (0, 3, 6),
    (1, 4, 7),
    (2, 5, 8),
    (0, 4, 8),
    (2, 4, 6),
]

CELL_CENTERS: list[tuple[int, int]] = [
    (96, 128),
    (204, 128),
    (312, 128),
    (96, 224),
    (204, 224),
    (312, 224),
    (96, 320),
    (204, 320),
    (312, 320),
]


def load_state() -> dict:
    if STATE_PATH.exists():
        return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    return {
        "board": [""] * 9,
        "match_id": 1,
        "challenger_wins": 0,
        "ai_wins": 0,
        "draws": 0,
        "total_moves": 0,
        "status": "active",
        "winning_line": [],
        "last_event": "Match #1 open — Click any cell [1–9] below to challenge BijoyAI!",
        "history": [],
    }


def save_state(state: dict) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def find_winner(board: list[str]) -> tuple[str | None, list[int]]:
    for a, b, c in WIN_LINES:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a], [a, b, c]
    return None, []


def pick_ai_move(board: list[str]) -> int:
    empty = [i for i, v in enumerate(board) if not v]
    if not empty:
        return -1

    for idx in empty:
        probe = board[:]
        probe[idx] = "O"
        if find_winner(probe)[0] == "O":
            return idx

    for idx in empty:
        probe = board[:]
        probe[idx] = "X"
        if find_winner(probe)[0] == "X":
            return idx

    if not board[4] and random.random() < 0.8:
        return 4
    corners = [c for c in (0, 2, 6, 8) if not board[c]]
    if corners:
        return random.choice(corners)
    return random.choice(empty)


def post_issue_comment_and_close(comment: str) -> None:
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    repo = os.environ.get("GITHUB_REPOSITORY", "").strip()
    issue_num = os.environ.get("ISSUE_NUMBER", "").strip()
    if not (token and repo and issue_num):
        return

    base = f"https://api.github.com/repos/{repo}/issues/{issue_num}"
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "User-Agent": "BijoyRoyxxx-crimson-arena",
    }

    req_c = urllib.request.Request(
        f"{base}/comments",
        data=json.dumps({"body": comment}).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    urllib.request.urlopen(req_c, timeout=15).read()

    req_close = urllib.request.Request(
        base,
        data=json.dumps({"state": "closed"}).encode("utf-8"),
        headers=headers,
        method="PATCH",
    )
    urllib.request.urlopen(req_close, timeout=15).read()


def process_issue_action(state: dict, title: str, author: str) -> str:
    upper = title.strip().upper()
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    handle = f"@{author}" if author else "@challenger"

    if upper == "ARENA:RESET":
        state["board"] = [""] * 9
        state["match_id"] += 1
        state["status"] = "active"
        state["winning_line"] = []
        state["last_event"] = f"Match #{state['match_id']} reset by {handle} — Your move!"
        state["history"] = (
            [{"player": handle, "action": "Reset arena", "time": today}]
            + state["history"]
        )[:4]
        return (
            f"**[RESET] Match #{state['match_id']} initialized by {handle}.**\n\n"
            "Wait ~10 seconds and refresh your profile (`https://github.com/BijoyRoyxxx`) to see the fresh Crimson Matrix board."
        )

    if not upper.startswith("ARENA:MOVE:"):
        return "**[WARN]** Unrecognized arena command. Use `ARENA:MOVE:1`..`9` or `ARENA:RESET`."

    try:
        cell = int(upper.split(":")[-1])
    except ValueError:
        return "**[WARN]** Invalid cell number. Choose a cell from `1` to `9`."

    if not 1 <= cell <= 9:
        return "**[WARN]** Cell out of bounds. Choose a cell from `1` to `9`."

    if state["status"] != "active":
        state["board"] = [""] * 9
        state["match_id"] += 1
        state["status"] = "active"
        state["winning_line"] = []

    idx = cell - 1
    if state["board"][idx]:
        return f"**[WARN]** Cell **[{cell}]** is already occupied with `{state['board'][idx]}`. Pick another empty cell on the README."

    state["board"][idx] = "X"
    state["total_moves"] += 1
    reply_parts = [f"**{handle}** placed `X` on cell **[{cell}]**."]

    winner, line = find_winner(state["board"])
    if winner == "X":
        state["challenger_wins"] += 1
        state["status"] = "challenger_win"
        state["winning_line"] = line
        state["last_event"] = f"{handle} defeated BijoyAI on Match #{state['match_id']}."
        state["history"] = (
            [{"player": handle, "action": f"Won on [{cell}]!", "time": today}]
            + state["history"]
        )[:4]
        reply_parts.append("**[VICTORY]** You cracked the Crimson Matrix!")
        return " ".join(reply_parts) + "\n\n[Back to Profile](https://github.com/BijoyRoyxxx)"

    if all(state["board"]):
        state["draws"] += 1
        state["status"] = "draw"
        state["last_event"] = f"Match #{state['match_id']} ended in a draw ({handle})."
        state["history"] = (
            [{"player": handle, "action": f"Drew on [{cell}]", "time": today}]
            + state["history"]
        )[:4]
        reply_parts.append("**[DRAW]** Balanced standoff.")
        return " ".join(reply_parts) + "\n\n[Back to Profile](https://github.com/BijoyRoyxxx)"

    ai_idx = pick_ai_move(state["board"])
    state["board"][ai_idx] = "O"
    state["total_moves"] += 1
    ai_cell = ai_idx + 1
    reply_parts.append(f"**BijoyAI** countered with `O` on cell **[{ai_cell}]**.")

    winner, line = find_winner(state["board"])
    if winner == "O":
        state["ai_wins"] += 1
        state["status"] = "ai_win"
        state["winning_line"] = line
        state["last_event"] = f"BijoyAI defended Match #{state['match_id']} vs {handle}."
        state["history"] = (
            [
                {
                    "player": handle,
                    "action": f"X[{cell}] → AI O[{ai_cell}] (AI Win)",
                    "time": today,
                }
            ]
            + state["history"]
        )[:4]
        reply_parts.append("**[AI WIN]** BijoyAI wins this round. Click any cell to start the next match.")
    elif all(state["board"]):
        state["draws"] += 1
        state["status"] = "draw"
        state["last_event"] = f"Match #{state['match_id']} ended in a draw ({handle})."
        state["history"] = (
            [
                {
                    "player": handle,
                    "action": f"X[{cell}] → AI O[{ai_cell}] (Draw)",
                    "time": today,
                }
            ]
            + state["history"]
        )[:4]
        reply_parts.append("**[DRAW]** Click any cell to start a fresh match.")
    else:
        state["last_event"] = f"{handle} played [{cell}] • BijoyAI played [{ai_cell}] — Your move!"
        state["history"] = (
            [
                {
                    "player": handle,
                    "action": f"X[{cell}] → AI O[{ai_cell}]",
                    "time": today,
                }
            ]
            + state["history"]
        )[:4]
        reply_parts.append("Board updated on the profile README.")

    return " ".join(reply_parts) + "\n\n[Back to Profile](https://github.com/BijoyRoyxxx)"


def update_readme_controls(state: dict) -> None:
    if not README_PATH.exists():
        return
    content = README_PATH.read_text(encoding="utf-8")

    # Update cache-busted Arena SVG URL so GitHub Camo immediately shows every new move
    svg_pattern = re.compile(
        r"<!-- ARENA_SVG_START -->.*?<!-- ARENA_SVG_END -->",
        re.DOTALL,
    )
    if svg_pattern.search(content):
        cache_tag = f"{state.get('match_id', 1)}_{state.get('total_moves', 0)}"
        svg_block = (
            "<!-- ARENA_SVG_START -->\n"
            '<p align="center">\n'
            f'  <img src="https://raw.githubusercontent.com/BijoyRoyxxx/BijoyRoyxxx/main/src/crimson-arena.svg?v={cache_tag}" '
            'alt="Playable Crimson Matrix Arena Board" width="100%" />\n'
            "</p>\n"
            "<!-- ARENA_SVG_END -->"
        )
        content = svg_pattern.sub(svg_block, content)

    pattern = re.compile(
        r"<!-- ARENA_CONTROLS_START -->.*?<!-- ARENA_CONTROLS_END -->",
        re.DOTALL,
    )
    if not pattern.search(content):
        README_PATH.write_text(content, encoding="utf-8")
        return

    board: list[str] = state.get("board", [""] * 9)
    active = state.get("status", "active") == "active"

    def cell_md(idx: int) -> str:
        num = idx + 1
        val = board[idx]
        url = (
            f"https://github.com/BijoyRoyxxx/BijoyRoyxxx/issues/new"
            f"?title=ARENA%3AMOVE%3A{num}"
            f"&body=Playing+cell+%5B{num}%5D+in+Bijoy%27s+Crimson+Matrix+Arena!"
        )
        if active and val == "X":
            return f"![X {num}](https://img.shields.io/badge/X-CELL_{num}-B45309?style=for-the-badge&labelColor=18181B)"
        if active and val == "O":
            return f"![O {num}](https://img.shields.io/badge/O-CELL_{num}-9F1239?style=for-the-badge&labelColor=18181B)"
        color = "881337" if num == 5 else "4C0519"
        return f"[![Cell {num}](https://img.shields.io/badge/PLAY-CELL_{num}-{color}?style=for-the-badge&labelColor=18181B)]({url})"

    rows = []
    for r in range(3):
        c0, c1, c2 = cell_md(r * 3), cell_md(r * 3 + 1), cell_md(r * 3 + 2)
        rows.append(f"| **Row {r + 1}** | {c0} | {c1} | {c2} |")

    table = (
        "<!-- ARENA_CONTROLS_START -->\n"
        "| | Col 1 | Col 2 | Col 3 |\n"
        "| :---: | :---: | :---: | :---: |\n"
        + "\n".join(rows)
        + "\n<!-- ARENA_CONTROLS_END -->"
    )
    updated = pattern.sub(table, content)
    README_PATH.write_text(updated, encoding="utf-8")


def render_svg(state: dict) -> None:
    board: list[str] = state.get("board", [""] * 9)
    win_line: list[int] = state.get("winning_line", [])
    status = state.get("status", "active")

    cells_svg = []
    for i, val in enumerate(board):
        col = i % 3
        row = i // 3
        x = 48 + col * 108
        y = 86 + row * 96
        cx, cy = CELL_CENTERS[i]
        is_win = i in win_line
        stroke = "#FDE68A" if is_win else ("#FB7185" if val else "#522737")
        fill = "#28131B" if is_win else "#18151B"
        sw = "2.2" if is_win else "1.3"

        cells_svg.append(
            f'<rect x="{x}" y="{y}" width="96" height="84" rx="11" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
            f'<line x1="{x + 10}" y1="{y + 1.5}" x2="{x + 86}" y2="{y + 1.5}" stroke="#FFFFFF" stroke-opacity="0.08"/>'
        )
        if val == "X":
            cells_svg.append(
                f'<path d="M {cx - 18} {cy - 18} L {cx + 18} {cy + 18} M {cx + 18} {cy - 18} L {cx - 18} {cy + 18}" '
                f'stroke="#FDE68A" stroke-width="5.5" stroke-linecap="round"/>'
            )
        elif val == "O":
            cells_svg.append(
                f'<circle cx="{cx}" cy="{cy}" r="22" stroke="#9F1239" stroke-width="8" stroke-opacity="0.35" fill="none"/>'
                f'<circle cx="{cx}" cy="{cy}" r="20" stroke="#FB7185" stroke-width="5" fill="none"/>'
            )
        else:
            cells_svg.append(
                f'<text x="{cx}" y="{cy + 6}" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" '
                f'font-size="18" font-weight="700" fill="#D4D4D8">[{i + 1}]</text>'
            )

    win_beam = ""
    if len(win_line) == 3:
        x1, y1 = CELL_CENTERS[win_line[0]]
        x2, y2 = CELL_CENTERS[win_line[-1]]
        win_beam = (
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#FDE68A" '
            f'stroke-width="3.5" stroke-linecap="round"/>'
        )

    history = state.get("history", [])
    history_svg = []
    if not history:
        history_svg.append(
            '<rect x="424" y="246" width="632" height="36" rx="8" fill="#151217" stroke="#3B232D" stroke-width="1"/>'
            '<text x="740" y="268" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="12" fill="#D4D4D8">No moves yet — Click any cell [1–9] below to strike first!</text>'
        )
    else:
        for idx, entry in enumerate(history[:3]):
            hy = 242 + idx * 36
            p = html.escape(str(entry.get("player", "@user"))[:18])
            a = html.escape(str(entry.get("action", ""))[:32])
            t = html.escape(str(entry.get("time", ""))[:16])
            history_svg.append(
                f'<rect x="424" y="{hy}" width="632" height="30" rx="7" fill="#151217" stroke="#3B232D" stroke-width="1"/>'
                f'<text x="440" y="{hy + 19}" font-family="ui-monospace, Consolas, monospace" font-size="11.5" font-weight="700" fill="#FDE68A">{p}</text>'
                f'<text x="615" y="{hy + 19}" font-family="system-ui, sans-serif" font-size="11.5" fill="#E4E4E7">{a}</text>'
                f'<text x="1040" y="{hy + 19}" text-anchor="end" font-family="ui-monospace, Consolas, monospace" font-size="10.5" fill="#A1A1AA">{t}</text>'
            )

    status_bg = "#0F291E" if status == "active" else "#2E1C07"
    status_color = "#86EFAC" if status == "active" else "#FDE68A"
    status_dot = "#4ADE80" if status == "active" else "#FBBF24"
    status_badge = "LIVE TURN" if status == "active" else "MATCH COMPLETE"
    safe_event = html.escape(str(state.get("last_event", ""))[:72])

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 390" width="100%" fill="none">
  <defs>
    <linearGradient id="arenaBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0B0A0D"/>
      <stop offset="55%" stop-color="#110F14"/>
      <stop offset="100%" stop-color="#171115"/>
    </linearGradient>
    <linearGradient id="arenaBorder" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#522737"/>
      <stop offset="50%" stop-color="#9F1239"/>
      <stop offset="100%" stop-color="#3F232D"/>
    </linearGradient>
  </defs>

  <rect x="1" y="1" width="1098" height="388" rx="16" fill="url(#arenaBg)" stroke="url(#arenaBorder)" stroke-width="1.4"/>

  <!-- Header -->
  <path d="M 1 17 A 16 16 0 0 1 17 1 H 1083 A 16 16 0 0 1 1099 17 V 54 H 1 Z" fill="#161318"/>
  <line x1="1" y1="54" x2="1099" y2="54" stroke="#3B232D" stroke-width="1"/>
  <circle cx="28" cy="28" r="4.5" fill="{status_dot}">
    <animate attributeName="opacity" values="1;0.45;1" dur="1.8s" repeatCount="indefinite"/>
  </circle>
  <text x="45" y="32" font-family="ui-monospace, 'Cascadia Code', Consolas, monospace" font-size="12.5" font-weight="700" letter-spacing="1.2" fill="#FAFAFA">
    CRIMSON MATRIX ARENA // PLAYABLE COMMUNITY DUEL
  </text>
  <rect x="920" y="15" width="156" height="26" rx="13" fill="{status_bg}" stroke="{status_color}" stroke-opacity="0.5"/>
  <text x="998" y="32" text-anchor="middle" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="700" fill="{status_color}">{status_badge}</text>

  <!-- Left: 3x3 Matrix Board -->
  <rect x="28" y="70" width="352" height="302" rx="13" fill="#110F15" stroke="#3B232D" stroke-width="1.2"/>
  {''.join(cells_svg)}
  {win_beam}

  <!-- Right: Live Scoreboard & Feed -->
  <rect x="402" y="70" width="674" height="302" rx="13" fill="#110F15" stroke="#3B232D" stroke-width="1.2"/>

  <g transform="translate(424, 86)">
    <rect width="146" height="68" rx="10" fill="#151217" stroke="#3B232D" stroke-width="1.1"/>
    <text x="14" y="23" font-family="ui-monospace, Consolas, monospace" font-size="10.5" font-weight="600" fill="#A1A1AA">CHALLENGERS (X)</text>
    <text x="14" y="54" font-family="system-ui, sans-serif" font-size="25" font-weight="800" fill="#FAFAFA">{state.get('challenger_wins', 0)}</text>
  </g>
  <g transform="translate(586, 86)">
    <rect width="146" height="68" rx="10" fill="#151217" stroke="#3B232D" stroke-width="1.1"/>
    <text x="14" y="23" font-family="ui-monospace, Consolas, monospace" font-size="10.5" font-weight="600" fill="#FB7185">BIJOY AI (O)</text>
    <text x="14" y="54" font-family="system-ui, sans-serif" font-size="25" font-weight="800" fill="#FAFAFA">{state.get('ai_wins', 0)}</text>
  </g>
  <g transform="translate(748, 86)">
    <rect width="146" height="68" rx="10" fill="#151217" stroke="#3B232D" stroke-width="1.1"/>
    <text x="14" y="23" font-family="ui-monospace, Consolas, monospace" font-size="10.5" font-weight="600" fill="#A1A1AA">DRAWS</text>
    <text x="14" y="54" font-family="system-ui, sans-serif" font-size="25" font-weight="800" fill="#E4E4E7">{state.get('draws', 0)}</text>
  </g>
  <g transform="translate(910, 86)">
    <rect width="146" height="68" rx="10" fill="#151217" stroke="#3B232D" stroke-width="1.1"/>
    <text x="14" y="23" font-family="ui-monospace, Consolas, monospace" font-size="10.5" font-weight="600" fill="#A1A1AA">MATCH ID</text>
    <text x="14" y="54" font-family="system-ui, sans-serif" font-size="25" font-weight="800" fill="#FDE68A">#{state.get('match_id', 1)}</text>
  </g>

  <rect x="424" y="170" width="632" height="36" rx="8" fill="#181319" stroke="#6B2A3E" stroke-width="1.1"/>
  <text x="440" y="192" font-family="ui-monospace, Consolas, monospace" font-size="12" font-weight="600" fill="#FAFAFA">{safe_event}</text>

  <text x="424" y="229" font-family="ui-monospace, Consolas, monospace" font-size="11" font-weight="700" letter-spacing="1" fill="#A1A1AA">RECENT CHALLENGERS LOG</text>
  {''.join(history_svg)}

  <text x="424" y="360" font-family="system-ui, sans-serif" font-size="11.5" fill="#D4D4D8">
    Click cell [1–9] → Submit Issue → Wait ~10s &amp; refresh! (Or play 0ms instant 2D games in the Web Arcade)
  </text>
</svg>
"""
    SVG_PATH.parent.mkdir(parents=True, exist_ok=True)
    SVG_PATH.write_text(svg, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--render-only", action="store_true")
    args = parser.parse_args()

    state = load_state()
    if not args.render_only:
        title = os.environ.get("ISSUE_TITLE", "")
        author = os.environ.get("ISSUE_AUTHOR", "")
        reply = process_issue_action(state, title, author)
        save_state(state)
        render_svg(state)
        update_readme_controls(state)
        post_issue_comment_and_close(reply)
    else:
        save_state(state)
        render_svg(state)
        update_readme_controls(state)
    print(f"Arena SVG rendered (Match #{state['match_id']}, status={state['status']})")


if __name__ == "__main__":
    main()
