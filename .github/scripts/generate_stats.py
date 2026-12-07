#!/usr/bin/env python3
"""Generate a dark-mode SVG engineering telemetry card for @vinaykrofficial."""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USER", "vinaykrofficial")
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
OUT_PATH = Path(__file__).resolve().parents[2] / "assets" / "stats.svg"

LANG_COLORS = {
    "Go": "#00ADD8",
    "TypeScript": "#3178C6",
    "HTML": "#E34C26",
    "JavaScript": "#F1E05A",
    "Kotlin": "#A97BFF",
    "CSS": "#663399",
    "Lua": "#4E8CFF",
    "Python": "#3572A5",
    "Shell": "#89E051",
    "Dart": "#00B4AB",
    "Makefile": "#427819",
    "Rust": "#DEA584",
    "C": "#555555",
    "C++": "#F34B7D",
}


def api_get(path: str) -> object:
    url = f"https://api.github.com/{path.lstrip('/')}"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-generator",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_profile_data() -> dict:
    user = api_get(f"users/{USERNAME}")
    repos = api_get(f"users/{USERNAME}/repos?per_page=100&type=owner&sort=pushed")

    original_repos = [
        r for r in repos
        if not r.get("fork") and not r.get("private") and r.get("name") != USERNAME
    ]

    lang_totals: dict[str, int] = {}
    for repo in original_repos:
        langs = api_get(f"repos/{USERNAME}/{repo['name']}/languages")
        for lang, size in langs.items():
            lang_totals[lang] = lang_totals.get(lang, 0) + int(size)

    sorted_langs = sorted(lang_totals.items(), key=lambda x: x[1], reverse=True)
    total_bytes = sum(v for _, v in sorted_langs) or 1

    top_langs = sorted_langs[:5]
    other_bytes = sum(v for _, v in sorted_langs[5:])
    if other_bytes > 0:
        top_langs.append(("Other", other_bytes))

    latest_repo = original_repos[0]["name"] if original_repos else USERNAME
    created_year = (user.get("created_at") or "2016")[:4]

    return {
        "public_repos": user.get("public_repos", len(repos)),
        "original_count": len(original_repos),
        "created_year": created_year,
        "latest_repo": latest_repo,
        "top_langs": [
            (name, size, (size / total_bytes) * 100.0, LANG_COLORS.get(name, "#8B949E"))
            for name, size in top_langs
        ],
    }


def render_svg(data: dict) -> str:
    bar_x = 32
    bar_y = 78
    bar_w = 376
    bar_h = 10

    segments = []
    cur_x = float(bar_x)
    for idx, (name, _size, pct, color) in enumerate(data["top_langs"]):
        seg_w = (bar_w - (cur_x - bar_x)) if idx == len(data["top_langs"]) - 1 else (pct / 100.0) * bar_w
        if seg_w < 1.5 and idx < len(data["top_langs"]) - 1:
            seg_w = 1.5
        segments.append(
            f'<rect x="{cur_x:.2f}" y="{bar_y}" width="{max(seg_w, 0):.2f}" height="{bar_h}" fill="{color}"/>'
        )
        cur_x += seg_w

    legend_items = []
    for idx, (name, _size, pct, color) in enumerate(data["top_langs"]):
        col = idx % 2
        row = idx // 2
        lx = 32 + col * 195
        ly = 114 + row * 26
        safe_name = html.escape(name)
        legend_items.append(
            f'<g transform="translate({lx}, {ly})">'
            f'<circle cx="5" cy="-4" r="4.5" fill="{color}"/>'
            f'<text x="16" y="0" font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Helvetica, Arial, sans-serif" font-size="12.5" font-weight="500" fill="#C9D1D9">{safe_name}</text>'
            f'<text x="178" y="0" text-anchor="end" font-family="\'SFMono-Regular\', Consolas, monospace" font-size="12" fill="#8B949E">{pct:.1f}%</text>'
            f'</g>'
        )

    today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    latest_repo = html.escape(data["latest_repo"])
    created_year = html.escape(str(data["created_year"]))

    rows = [
        ("Member Since", f"{created_year}", "#C9D1D9"),
        ("Public Repos", f"{data['public_repos']} ({data['original_count']} original)", "#58A6FF"),
        ("Latest Ship", latest_repo, "#3FB950"),
        ("Core Domains", "OpenWrt · Go · Android · Desktop", "#A371F7"),
    ]

    telemetry_rows = []
    for idx, (label, val, val_color) in enumerate(rows):
        ry = 76 + idx * 29
        safe_val = html.escape(val).replace("·", "&#183;")
        telemetry_rows.append(
            f'<text x="466" y="{ry}" font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Helvetica, Arial, sans-serif" font-size="12.5" fill="#8B949E">{html.escape(label)}</text>'
            f'<text x="826" y="{ry}" text-anchor="end" font-family="\'SFMono-Regular\', Consolas, monospace" font-size="11.5" font-weight="600" fill="{val_color}">{safe_val}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="206" viewBox="0 0 860 206" fill="none">
  <defs>
    <clipPath id="bar-clip">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5"/>
    </clipPath>
  </defs>

  <rect x="0.75" y="0.75" width="858.5" height="204.5" rx="14" fill="#0D1117" stroke="#30363D" stroke-width="1.5"/>

  <!-- Left Panel: Language Footprint -->
  <text x="32" y="38" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="14" font-weight="600" fill="#F0F6FC">
    Codebase Language Footprint
  </text>
  <text x="32" y="56" font-family="'SFMono-Regular', Consolas, monospace" font-size="11" fill="#6E7681">
    Aggregated across original public repositories
  </text>

  <g clip-path="url(#bar-clip)">
    <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" fill="#21262D"/>
    {''.join(segments)}
  </g>

  {''.join(legend_items)}

  <!-- Center Divider -->
  <line x1="436" y1="24" x2="436" y2="182" stroke="#21262D" stroke-width="1.5"/>

  <!-- Right Panel: Engineering Telemetry -->
  <text x="466" y="38" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="14" font-weight="600" fill="#F0F6FC">
    Engineering Snapshot
  </text>
  <text x="826" y="38" text-anchor="end" font-family="'SFMono-Regular', Consolas, monospace" font-size="10.5" fill="#6E7681">
    synced {today}
  </text>

  {''.join(telemetry_rows)}
</svg>
"""


def main() -> None:
    data = fetch_profile_data()
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(render_svg(data), encoding="utf-8")
    print(f"Wrote {OUT_PATH}")


if __name__ == "__main__":
    main()
