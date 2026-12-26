#!/usr/bin/env python3
"""Generate 3D isometric GitHub contribution terrain SVGs with a hopping voxel explorer."""
from __future__ import annotations

import json
import math
import os
import sys
import urllib.request
from pathlib import Path

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            contributionLevel
          }
        }
      }
    }
  }
}
"""

LEVEL_MAP = {
    "NONE": 0,
    "FIRST_QUARTILE": 1,
    "SECOND_QUARTILE": 2,
    "THIRD_QUARTILE": 3,
    "FOURTH_QUARTILE": 4,
}

THEMES = {
    "light": {
        "pal": [
            ("#eef2f6", "#dce3ec", "#cbd5e1"),
            ("#b7ebd0", "#86d9b0", "#5cc294"),
            ("#5fd3a4", "#3cb687", "#2c986f"),
            ("#289c78", "#1e7e60", "#16624a"),
            ("#136b54", "#0e5442", "#093e31"),
        ],
        "edge": "rgba(255,255,255,0.45)",
        "glow": "#ff8a5b",
        "bot_top": "#ff7e5f",
        "bot_left": "#ea583c",
        "bot_right": "#c94028",
        "bot_visor": "#1e293b",
        "bot_eye": "#fef08a",
        "bot_body": "#f8fafc",
        "bot_body_side": "#cbd5e1",
        "shadow": "rgba(15, 23, 42, 0.28)",
        "label": "#64748b",
    },
    "dark": {
        "pal": [
            ("#222b3a", "#1a222f", "#141a24"),
            ("#155e75", "#114c5f", "#0c3a49"),
            ("#0d9488", "#0a756c", "#075952"),
            ("#2dd4bf", "#1ea898", "#168276"),
            ("#99f6e4", "#5eead4", "#2dd4bf"),
        ],
        "edge": "rgba(255,255,255,0.12)",
        "glow": "#fb923c",
        "bot_top": "#fb923c",
        "bot_left": "#ea580c",
        "bot_right": "#c2410c",
        "bot_visor": "#0f172a",
        "bot_eye": "#fef08a",
        "bot_body": "#f1f5f9",
        "bot_body_side": "#94a3b8",
        "shadow": "rgba(0, 0, 0, 0.48)",
        "label": "#94a3b8",
    },
}


def fetch_calendar(username: str, token: str) -> tuple[int, list[list[dict]]]:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": username}}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "profile-3d-hopper",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [w["contributionDays"] for w in cal["weeks"]]
    return int(cal["totalContributions"]), weeks


def iso_project(col: float, row: float, z: float, ox: float, oy: float, dx: float, dy: float) -> tuple[float, float]:
    x = ox + (col - row) * dx
    y = oy + (col + row) * dy - z
    return x, y


def cube_height(count: int, max_count: int) -> float:
    if count <= 0:
        return 4.0
    ratio = math.sqrt(count / max(1, max_count))
    return 9.0 + 38.0 * ratio


def choose_hop_path(grid: list[list[tuple[int, int, float]]]) -> list[tuple[int, int]]:
    """Select an expressive closed tour of ~20 cells visiting real contribution pillars."""
    n_weeks = len(grid)
    bucket_picks: list[tuple[int, int]] = []
    stride = max(2, n_weeks // 12)
    for start in range(1, n_weeks - 1, stride):
        best = None
        best_score = -1
        for c in range(start, min(n_weeks, start + stride)):
            for r, (cnt, lvl, h) in enumerate(grid[c]):
                if cnt > best_score:
                    best_score = cnt
                    best = (c, r)
        if best is not None and best_score > 0:
            bucket_picks.append(best)

    if len(bucket_picks) < 8:
        bucket_picks = [(c, (c * 2) % 7) for c in range(3, n_weeks - 2, max(3, n_weeks // 10))]

    fwd = bucket_picks[:11]
    rev_candidates = []
    for c, r in reversed(fwd[1:-1]):
        alt_r = (r + 3) % 7
        best_r = alt_r
        best_c = -1
        for rr in range(len(grid[c])):
            if rr == r:
                continue
            cnt = grid[c][rr][0]
            if cnt > best_c:
                best_c = cnt
                best_r = rr
        rev_candidates.append((c, best_r))

    return fwd + rev_candidates


def render_svg(weeks: list[list[dict]], total_contribs: int, theme_name: str) -> str:
    th = THEMES[theme_name]
    n_weeks = len(weeks)
    max_count = max((d["contributionCount"] for w in weeks for d in w), default=1)

    grid: list[list[tuple[int, int, float]]] = []
    for w in weeks:
        col_data = []
        for d in w:
            cnt = int(d["contributionCount"])
            lvl = LEVEL_MAP.get(d["contributionLevel"], 0)
            col_data.append((cnt, lvl, cube_height(cnt, max_count)))
        grid.append(col_data)

    dx = 7.4
    dy = 3.7
    gap = 0.84
    s_dx = dx * gap
    s_dy = dy * gap

    width = 900
    height = 315
    oy = 96.0
    min_x = iso_project(0, 6, 0, 0, 0, dx, dy)[0]
    max_x = iso_project(n_weeks - 1, 0, 0, 0, 0, dx, dy)[0]
    ox = (width - (max_x - min_x)) / 2.0 - min_x

    tour = choose_hop_path(grid)
    n_hops = len(tour)
    dur_s = max(14.0, n_hops * 0.95)

    stop_xy: list[tuple[float, float]] = []
    for c, r in tour:
        _, _, h = grid[c][r]
        stop_xy.append(iso_project(c, r, h, ox, oy, dx, dy))

    land_times: dict[tuple[int, int], list[float]] = {}
    for idx, cell in enumerate(tour):
        land_times.setdefault(cell, []).append(idx / n_hops)

    hop_frames = []
    shadow_frames = []
    for i in range(n_hops):
        x0, y0 = stop_xy[i]
        x1, y1 = stop_xy[(i + 1) % n_hops]
        dist = math.hypot(x1 - x0, y1 - y0)
        arc = min(46.0, max(18.0, 14.0 + 0.34 * dist))

        t0 = 100.0 * i / n_hops
        dt = 100.0 / n_hops

        sub = [
            (0.00, 0.00, 0.00, 1.00, 1.00, 1.00, 1.00),
            (0.14, 0.00, 0.00, 1.12, 0.86, 1.06, 0.95),
            (0.36, 0.28, 0.78, 0.92, 1.08, 0.72, 0.55),
            (0.54, 0.52, 1.00, 0.94, 1.06, 0.52, 0.35),
            (0.78, 0.82, 0.62, 0.93, 1.07, 0.76, 0.60),
            (0.94, 1.00, 0.00, 1.15, 0.84, 1.12, 1.00),
        ]
        for frac_t, prog, lift, sx, sy, sh_s, sh_op in sub:
            pct = t0 + frac_t * dt
            if pct >= 99.99:
                continue
            bx = x0 + (x1 - x0) * prog
            by = y0 + (y1 - y0) * prog
            cy = by - arc * lift
            hop_frames.append(
                f"  {pct:.3f}% {{ transform: translate({bx:.2f}px, {cy:.2f}px) scale({sx:.2f}, {sy:.2f}); }}"
            )
            shadow_frames.append(
                f"  {pct:.3f}% {{ transform: translate({bx:.2f}px, {by:.2f}px) scale({sh_s:.2f}); opacity: {sh_op:.2f}; }}"
            )

    fx0, fy0 = stop_xy[0]
    hop_frames.append(f"  100.000% {{ transform: translate({fx0:.2f}px, {fy0:.2f}px) scale(1.00, 1.00); }}")
    shadow_frames.append(f"  100.000% {{ transform: translate({fx0:.2f}px, {fy0:.2f}px) scale(1.00); opacity: 1.00; }}")

    glow_css = []
    glow_elements = []
    for idx, ((c, r), t_list) in enumerate(land_times.items()):
        _, _, h = grid[c][r]
        cx, cy = iso_project(c, r, h, ox, oy, dx, dy)
        pts = (
            f"{cx:.2f},{cy - s_dy:.2f} "
            f"{cx + s_dx:.2f},{cy:.2f} "
            f"{cx:.2f},{cy + s_dy:.2f} "
            f"{cx - s_dx:.2f},{cy:.2f}"
        )
        kf_name = f"gl{idx}"
        kf_lines = ["  0%, 100% { opacity: 0; }"]
        for tf in t_list:
            p0 = max(0.01, tf * 100.0 - 0.3)
            p1 = min(99.5, tf * 100.0 + 0.5)
            p2 = min(99.9, tf * 100.0 + 4.2)
            kf_lines.append(f"  {p0:.2f}% {{ opacity: 0; }}")
            kf_lines.append(f"  {p1:.2f}% {{ opacity: 0.72; }}")
            kf_lines.append(f"  {p2:.2f}% {{ opacity: 0; }}")
        glow_css.append(f"@keyframes {kf_name} {{\n" + "\n".join(kf_lines) + "\n}")
        glow_elements.append(
            f'    <polygon points="{pts}" fill="{th["glow"]}" style="opacity:0;animation:{kf_name} {dur_s:.2f}s linear infinite"/>'
        )

    pillar_svg = []
    for c in range(n_weeks):
        for r in range(len(grid[c])):
            cnt, lvl, h = grid[c][r]
            top_c, left_c, right_c = th["pal"][lvl]
            cx, cy = iso_project(c, r, h, ox, oy, dx, dy)
            bx, by = iso_project(c, r, 0.0, ox, oy, dx, dy)

            t_n = (cx, cy - s_dy)
            t_e = (cx + s_dx, cy)
            t_s = (cx, cy + s_dy)
            t_w = (cx - s_dx, cy)
            b_e = (bx + s_dx, by)
            b_s = (bx, by + s_dy)
            b_w = (bx - s_dx, by)

            top_pts = f"{t_n[0]:.2f},{t_n[1]:.2f} {t_e[0]:.2f},{t_e[1]:.2f} {t_s[0]:.2f},{t_s[1]:.2f} {t_w[0]:.2f},{t_w[1]:.2f}"
            left_pts = f"{t_w[0]:.2f},{t_w[1]:.2f} {t_s[0]:.2f},{t_s[1]:.2f} {b_s[0]:.2f},{b_s[1]:.2f} {b_w[0]:.2f},{b_w[1]:.2f}"
            right_pts = f"{t_s[0]:.2f},{t_s[1]:.2f} {t_e[0]:.2f},{t_e[1]:.2f} {b_e[0]:.2f},{b_e[1]:.2f} {b_s[0]:.2f},{b_s[1]:.2f}"

            pillar_svg.append(
                f'    <g>'
                f'<polygon points="{left_pts}" fill="{left_c}"/>'
                f'<polygon points="{right_pts}" fill="{right_c}"/>'
                f'<polygon points="{top_pts}" fill="{top_c}" stroke="{th["edge"]}" stroke-width="0.45"/>'
                f'</g>'
            )

    character_svg = (
        f'    <g class="hopper">\n'
        f'      <rect x="-3.4" y="-4.5" width="2.4" height="4.5" rx="1.0" fill="{th["bot_visor"]}"/>\n'
        f'      <rect x="1.0" y="-4.5" width="2.4" height="4.5" rx="1.0" fill="{th["bot_visor"]}"/>\n'
        f'      <polygon points="0,-13.5 5.2,-10.8 0,-8.1 -5.2,-10.8" fill="{th["bot_body"]}"/>\n'
        f'      <polygon points="-5.2,-10.8 0,-8.1 0,-3.2 -5.2,-5.9" fill="{th["bot_body"]}"/>\n'
        f'      <polygon points="0,-8.1 5.2,-10.8 5.2,-5.9 0,-3.2" fill="{th["bot_body_side"]}"/>\n'
        f'      <polygon points="0,-24.2 6.8,-20.7 0,-17.2 -6.8,-20.7" fill="{th["bot_top"]}"/>\n'
        f'      <polygon points="-6.8,-20.7 0,-17.2 0,-10.6 -6.8,-14.1" fill="{th["bot_left"]}"/>\n'
        f'      <polygon points="0,-17.2 6.8,-20.7 6.8,-14.1 0,-10.6" fill="{th["bot_right"]}"/>\n'
        f'      <polygon points="1.0,-16.2 5.9,-18.7 5.9,-14.6 1.0,-12.1" fill="{th["bot_visor"]}"/>\n'
        f'      <circle cx="2.5" cy="-14.9" r="0.85" fill="{th["bot_eye"]}"/>\n'
        f'      <circle cx="4.6" cy="-16.0" r="0.85" fill="{th["bot_eye"]}"/>\n'
        f'      <line x1="0" y1="-24.2" x2="0" y2="-27.2" stroke="{th["bot_top"]}" stroke-width="1.2" stroke-linecap="round"/>\n'
        f'      <circle cx="0" cy="-27.8" r="1.4" fill="{th["bot_eye"]}"/>\n'
        f'    </g>'
    )

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
        f'role="img" aria-label="3D isometric contribution terrain with hopping voxel explorer">\n'
        f'  <style>\n'
        f'    .hopper {{ animation: hop {dur_s:.2f}s linear infinite; }}\n'
        f'    .hopper-shadow {{ animation: hopShadow {dur_s:.2f}s linear infinite; }}\n'
        f'    @keyframes hop {{\n' + "\n".join(hop_frames) + '\n    }\n'
        f'    @keyframes hopShadow {{\n' + "\n".join(shadow_frames) + '\n    }\n'
        + "\n".join(glow_css) + '\n'
        f'  </style>\n'
        f'  <g id="terrain">\n' + "\n".join(pillar_svg) + '\n  </g>\n'
        f'  <g id="landing-glows">\n' + "\n".join(glow_elements) + '\n  </g>\n'
        f'  <g id="actor">\n'
        f'    <ellipse class="hopper-shadow" cx="0" cy="0" rx="5.6" ry="2.8" fill="{th["shadow"]}"/>\n'
        + character_svg + '\n'
        f'  </g>\n'
        f'  <text x="{width - 18}" y="{height - 10}" text-anchor="end" '
        f'font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Helvetica, Arial, sans-serif" '
        f'font-size="11" fill="{th["label"]}" opacity="0.75">{total_contribs:,} contributions in the last year</text>\n'
        f'</svg>\n'
    )
    return svg


def main() -> None:
    username = os.environ.get("GITHUB_USERNAME") or os.environ.get("GITHUB_REPOSITORY_OWNER") or "wcycn"
    token = os.environ.get("GITHUB_TOKEN", "")
    if not token:
        raise SystemExit("GITHUB_TOKEN is required")

    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("assets")
    out_dir.mkdir(parents=True, exist_ok=True)

    total, weeks = fetch_calendar(username, token)
    for theme in ("light", "dark"):
        svg = render_svg(weeks, total, theme)
        dst = out_dir / f"contrib-3d-{theme}.svg"
        dst.write_text(svg, encoding="utf-8")
        print(f"Wrote {dst} ({len(svg):,} bytes, total={total})")


if __name__ == "__main__":
    main()
