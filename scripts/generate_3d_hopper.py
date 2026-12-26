#!/usr/bin/env python3
"""Generate an art-directed 3D isometric GitHub contribution diorama with a 4-frame animated DeepSeek-chan chibi."""
from __future__ import annotations

import base64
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
        "bg0": "#f8fbff",
        "bg1": "#edf4ff",
        "border": "#d6e4f7",
        "grid_line": "rgba(77, 107, 254, 0.055)",
        "pal": [
            ("#eef3fa", "#dde6f4", "#ccd9ec"),
            ("#bfdbfe", "#93c5fd", "#60a5fa"),
            ("#7ea5ff", "#5c85f7", "#436be3"),
            ("#4d6bfe", "#3854e8", "#2740c7"),
            ("#283fb8", "#1d3096", "#142270"),
        ],
        "edge": "rgba(255,255,255,0.62)",
        "glow": "#60a5fa",
        "shadow": "rgba(30, 58, 138, 0.28)",
        "title": "#0f172a",
        "subtitle": "#475569",
        "muted": "#64748b",
        "pill_bg": "rgba(77, 107, 254, 0.09)",
        "pill_stroke": "rgba(77, 107, 254, 0.24)",
        "pill_text": "#2c46c7",
        "accent": "#4d6bfe",
        "accent_soft": "#93c5fd",
        "wave": "rgba(77, 107, 254, 0.14)",
        "wave2": "rgba(96, 165, 250, 0.10)",
        "bowl_fill": "#ffffff",
        "bowl_stroke": "#3b56e6",
        "rice": "#f8fafc",
        "steam": "#60a5fa",
    },
    "dark": {
        "bg0": "#0e1629",
        "bg1": "#090f1d",
        "border": "#1e3050",
        "grid_line": "rgba(147, 197, 253, 0.05)",
        "pal": [
            ("#1d273b", "#161e2f", "#101624"),
            ("#1e3a8a", "#172d6e", "#112154"),
            ("#2563eb", "#1d4ed8", "#173db0"),
            ("#4d6bfe", "#3b56e6", "#2c43c7"),
            ("#93c5fd", "#60a5fa", "#3b82f6"),
        ],
        "edge": "rgba(255,255,255,0.16)",
        "glow": "#93c5fd",
        "shadow": "rgba(0, 0, 0, 0.56)",
        "title": "#f1f5f9",
        "subtitle": "#94a3b8",
        "muted": "#64748b",
        "pill_bg": "rgba(96, 165, 250, 0.12)",
        "pill_stroke": "rgba(147, 197, 253, 0.25)",
        "pill_text": "#bfdbfe",
        "accent": "#60a5fa",
        "accent_soft": "#93c5fd",
        "wave": "rgba(96, 165, 250, 0.16)",
        "wave2": "rgba(77, 107, 254, 0.10)",
        "bowl_fill": "#1e293b",
        "bowl_stroke": "#60a5fa",
        "rice": "#f1f5f9",
        "steam": "#93c5fd",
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
    return ox + (col - row) * dx, oy + (col + row) * dy - z


def cube_height(count: int, max_count: int) -> float:
    if count <= 0:
        return 5.0
    ratio = math.sqrt(count / max(1, max_count))
    return 11.0 + 44.0 * ratio


def choose_hop_path(grid: list[list[tuple[int, int, float]]]) -> list[tuple[int, int]]:
    """Select an expressive closed tour of ~18 cells across real contribution pillars."""
    n_weeks = len(grid)
    bucket_picks: list[tuple[int, int]] = []
    stride = max(3, n_weeks // 10)
    for start in range(2, n_weeks - 1, stride):
        best = None
        best_score = -1
        for c in range(start, min(n_weeks, start + stride)):
            for r, (cnt, lvl, h) in enumerate(grid[c]):
                if cnt > best_score:
                    best_score = cnt
                    best = (c, r)
        if best is not None and best_score > 0:
            bucket_picks.append(best)

    if len(bucket_picks) < 7:
        bucket_picks = [(c, (c * 2) % 7) for c in range(4, n_weeks - 2, max(4, n_weeks // 9))]

    fwd = bucket_picks[:10]
    rev_candidates = []
    for c, r in reversed(fwd[1:-1]):
        best_r = (r + 3) % 7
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


def load_sprite_data_uris(sprites_dir: Path) -> list[str]:
    uris = []
    for i in range(4):
        p = sprites_dir / f"frame_{i}.png"
        b64 = base64.b64encode(p.read_bytes()).decode("ascii")
        uris.append(f"data:image/png;base64,{b64}")
    return uris


def render_floating_cube(cx: float, cy: float, r: float, c_top: str, c_left: str, c_right: str, cls: str) -> str:
    dx, dy, h = r, r * 0.5, r * 1.05
    top = f"{cx:.1f},{cy - dy:.1f} {cx + dx:.1f},{cy:.1f} {cx:.1f},{cy + dy:.1f} {cx - dx:.1f},{cy:.1f}"
    left = f"{cx - dx:.1f},{cy:.1f} {cx:.1f},{cy + dy:.1f} {cx:.1f},{cy + dy + h:.1f} {cx - dx:.1f},{cy + h:.1f}"
    right = f"{cx:.1f},{cy + dy:.1f} {cx + dx:.1f},{cy:.1f} {cx + dx:.1f},{cy + h:.1f} {cx:.1f},{cy + dy + h:.1f}"
    return (
        f'    <g class="{cls}" opacity="0.82">'
        f'<polygon points="{left}" fill="{c_left}"/>'
        f'<polygon points="{right}" fill="{c_right}"/>'
        f'<polygon points="{top}" fill="{c_top}"/>'
        f'</g>'
    )


def render_svg(weeks: list[list[dict]], total_contribs: int, theme_name: str, sprite_uris: list[str]) -> str:
    th = THEMES[theme_name]
    n_weeks = len(weeks)
    max_count = max((d["contributionCount"] for w in weeks for d in w), default=1)

    grid: list[list[tuple[int, int, float]]] = []
    for w in weeks:
        grid.append([
            (int(d["contributionCount"]), LEVEL_MAP.get(d["contributionLevel"], 0), cube_height(int(d["contributionCount"]), max_count))
            for d in w
        ])

    # Art-directed 900x400 card with balanced diagonal composition
    width = 900
    height = 400
    dx = 12.6
    dy = 5.4
    gap = 0.85
    s_dx = dx * gap
    s_dy = dy * gap

    # Position the 53x7 diagonal island snugly across the card (leaving crisp balanced top-right & bottom-left areas!)
    raw_min_x = iso_project(0, 6, 0, 0, 0, dx, dy)[0]
    raw_max_x = iso_project(n_weeks - 1, 0, 0, 0, 0, dx, dy)[0]
    raw_max_y = iso_project(n_weeks - 1, 6, 0, 0, 0, dx, dy)[1]
    ox = (width - (raw_max_x - raw_min_x)) / 2.0 - raw_min_x + 4.0
    oy = height - 26.0 - raw_max_y

    tour = choose_hop_path(grid)
    n_hops = len(tour)
    hop_dur = 1.15  # seconds per hop
    dur_s = n_hops * hop_dur

    stop_xy = [iso_project(c, r, grid[c][r][2], ox, oy, dx, dy) for c, r in tour]
    land_times: dict[tuple[int, int], list[float]] = {}
    for idx, cell in enumerate(tour):
        land_times.setdefault(cell, []).append(idx / n_hops)

    # Smooth parabolic hop trajectory synchronized with 4-frame sprite cycle:
    # 0.00..0.14: Frame 0 (Stand/Wave)
    # 0.14..0.28: Frame 1 (Crouch)
    # 0.28..0.82: Frame 2 (Midair Leap along true parabola!)
    # 0.82..1.00: Frame 3 (Soft Landing)
    hop_frames = []
    shadow_frames = []
    for i in range(n_hops):
        x0, y0 = stop_xy[i]
        x1, y1 = stop_xy[(i + 1) % n_hops]
        dist = math.hypot(x1 - x0, y1 - y0)
        arc = min(54.0, max(24.0, 16.0 + 0.30 * dist))
        facing = -1.0 if x1 < x0 - 1.0 else 1.0

        t0 = 100.0 * i / n_hops
        dt = 100.0 / n_hops

        # Dense parabolic samples during flight (0.28 -> 0.82) for silky motion!
        samples = [
            (0.00, 0.00, 0.00, 1.00, 1.00),
            (0.14, 0.00, 0.00, 1.00, 1.00),
            (0.28, 0.00, 0.00, 1.04, 0.96),
            (0.415, 0.25, 0.75, 0.72, 0.56),
            (0.55, 0.50, 1.00, 0.50, 0.34),
            (0.685, 0.75, 0.75, 0.72, 0.56),
            (0.82, 1.00, 0.00, 1.08, 1.00),
            (0.96, 1.00, 0.00, 1.00, 1.00),
        ]
        for u, prog, lift, sh_s, sh_op in samples:
            pct = t0 + u * dt
            if pct >= 99.99:
                continue
            bx = x0 + (x1 - x0) * prog
            by = y0 + (y1 - y0) * prog
            cy = by - arc * lift
            hop_frames.append(
                f"  {pct:.3f}% {{ transform: translate({bx:.2f}px, {cy:.2f}px) scaleX({facing:.0f}); }}"
            )
            shadow_frames.append(
                f"  {pct:.3f}% {{ transform: translate({bx:.2f}px, {by:.2f}px) scale({sh_s:.2f}); opacity: {sh_op:.2f}; }}"
            )

    fx0, fy0 = stop_xy[0]
    first_facing = -1.0 if stop_xy[1][0] < fx0 - 1.0 else 1.0
    hop_frames.append(f"  100.000% {{ transform: translate({fx0:.2f}px, {fy0:.2f}px) scaleX({first_facing:.0f}); }}")
    shadow_frames.append(f"  100.000% {{ transform: translate({fx0:.2f}px, {fy0:.2f}px) scale(1.00); opacity: 1.00; }}")

    # Synchronized landing tile glow
    glow_css = []
    glow_elements = []
    for idx, ((c, r), t_list) in enumerate(land_times.items()):
        _, _, h = grid[c][r]
        cx, cy = iso_project(c, r, h, ox, oy, dx, dy)
        pts = f"{cx:.2f},{cy - s_dy:.2f} {cx + s_dx:.2f},{cy:.2f} {cx:.2f},{cy + s_dy:.2f} {cx - s_dx:.2f},{cy:.2f}"
        kf_name = f"gl{idx}"
        kf_lines = ["  0%, 100% { opacity: 0; }"]
        for tf in t_list:
            # Glow peaks at landing (u=0.82 of previous hop -> right at tf!)
            p0 = max(0.01, tf * 100.0 - 0.8)
            p1 = min(99.5, tf * 100.0 + 0.3)
            p2 = min(99.9, tf * 100.0 + 4.5)
            kf_lines.append(f"  {p0:.2f}% {{ opacity: 0; }}")
            kf_lines.append(f"  {p1:.2f}% {{ opacity: 0.72; }}")
            kf_lines.append(f"  {p2:.2f}% {{ opacity: 0; }}")
        glow_css.append(f"@keyframes {kf_name} {{\n" + "\n".join(kf_lines) + "\n}")
        glow_elements.append(
            f'    <polygon points="{pts}" fill="{th["glow"]}" style="opacity:0;animation:{kf_name} {dur_s:.2f}s linear infinite"/>'
        )

    # Render isometric voxel pillars
    pillar_svg = []
    for c in range(n_weeks):
        for r in range(len(grid[c])):
            _, lvl, h = grid[c][r]
            top_c, left_c, right_c = th["pal"][lvl]
            cx, cy = iso_project(c, r, h, ox, oy, dx, dy)
            bx, by = iso_project(c, r, 0.0, ox, oy, dx, dy)

            t_n, t_e, t_s, t_w = (cx, cy - s_dy), (cx + s_dx, cy), (cx, cy + s_dy), (cx - s_dx, cy)
            b_e, b_s, b_w = (bx + s_dx, by), (bx, by + s_dy), (bx - s_dx, by)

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

    # Subtle decorative isometric blueprint grid lines across the background
    bg_grid = []
    for k in range(-6, 18):
        x_a, y_a = k * 64.0, 0.0
        bg_grid.append(f'    <line x1="{x_a:.0f}" y1="0" x2="{x_a + 900:.0f}" y2="386" stroke="{th["grid_line"]}" stroke-width="1"/>')
        bg_grid.append(f'    <line x1="{x_a:.0f}" y1="400" x2="{x_a + 900:.0f}" y2="14" stroke="{th["grid_line"]}" stroke-width="1"/>')

    # Decorative floating 3D cubes & twinkling stars in the upper-right sky
    floaters = "\n".join([
        render_floating_cube(535, 76, 11, *th["pal"][2], "fl1"),
        render_floating_cube(612, 118, 8, *th["pal"][3], "fl2"),
        render_floating_cube(466, 48, 7, *th["pal"][1], "fl3"),
        render_floating_cube(118, 286, 9, *th["pal"][2], "fl2"),
        render_floating_cube(248, 336, 7, *th["pal"][1], "fl1"),
    ])

    # Legend mini-cubes (bottom-left)
    legend_cubes = []
    for li in range(5):
        lx = 98 + li * 16
        ly = 362
        top_c, left_c, right_c = th["pal"][li]
        legend_cubes.append(f'    <rect x="{lx}" y="{ly}" width="11" height="11" rx="2.5" fill="{top_c}" stroke="{left_c}" stroke-width="0.7"/>')

    # 4-frame retina sprite layers anchored at feet (0, 0)
    # Source canvas is 128x122 with foot anchor at (68, 119). Rendered at 0.62x -> 79.4 x 75.6 SVG px (super crisp & adorable!)
    sw, sh = 79.4, 75.6
    sx_off = -68.0 * (sw / 128.0)
    sy_off = -119.0 * (sh / 122.0)

    sprite_imgs = "\n".join([
        f'      <image class="sp{idx}" href="{uri}" x="{sx_off:.2f}" y="{sy_off:.2f}" width="{sw:.2f}" height="{sh:.2f}"/>'
        for idx, uri in enumerate(sprite_uris)
    ])

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="Chenyu Wang 3D contribution diorama with animated DeepSeek-chan">
  <defs>
    <linearGradient id="cardBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{th["bg0"]}"/>
      <stop offset="100%" stop-color="{th["bg1"]}"/>
    </linearGradient>
    <clipPath id="cardClip">
      <rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="16"/>
    </clipPath>
  </defs>
  <style>
    .t-title {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; font-weight: 700; font-size: 22px; fill: {th["title"]}; letter-spacing: -0.3px; }}
    .t-sub {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; font-weight: 500; font-size: 12.5px; fill: {th["subtitle"]}; }}
    .t-pill {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; font-weight: 600; font-size: 10.5px; fill: {th["pill_text"]}; }}
    .t-muted {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; font-weight: 500; font-size: 11px; fill: {th["muted"]}; }}
    .hopper {{ animation: hop {dur_s:.2f}s linear infinite; }}
    .hopper-shadow {{ animation: hopShadow {dur_s:.2f}s linear infinite; }}
    .sp0 {{ animation: f0 {hop_dur:.2f}s step-end infinite; }}
    .sp1 {{ animation: f1 {hop_dur:.2f}s step-end infinite; }}
    .sp2 {{ animation: f2 {hop_dur:.2f}s step-end infinite; }}
    .sp3 {{ animation: f3 {hop_dur:.2f}s step-end infinite; }}
    .fl1 {{ animation: bob1 4.2s ease-in-out infinite; }}
    .fl2 {{ animation: bob2 5.4s ease-in-out infinite; }}
    .fl3 {{ animation: bob1 3.6s ease-in-out infinite reverse; }}
    .twk {{ animation: twinkle 3.2s ease-in-out infinite; }}
    .twk2 {{ animation: twinkle 4.4s ease-in-out infinite 1.2s; }}
    @keyframes f0 {{ 0% {{ opacity: 1; }} 14% {{ opacity: 0; }} 100% {{ opacity: 0; }} }}
    @keyframes f1 {{ 0% {{ opacity: 0; }} 14% {{ opacity: 1; }} 28% {{ opacity: 0; }} 100% {{ opacity: 0; }} }}
    @keyframes f2 {{ 0% {{ opacity: 0; }} 28% {{ opacity: 1; }} 82% {{ opacity: 0; }} 100% {{ opacity: 0; }} }}
    @keyframes f3 {{ 0% {{ opacity: 0; }} 82% {{ opacity: 1; }} 100% {{ opacity: 1; }} }}
    @keyframes bob1 {{ 0%, 100% {{ transform: translateY(0px); }} 50% {{ transform: translateY(-7px); }} }}
    @keyframes bob2 {{ 0%, 100% {{ transform: translateY(0px); }} 50% {{ transform: translateY(-10px); }} }}
    @keyframes twinkle {{ 0%, 100% {{ opacity: 0.25; }} 50% {{ opacity: 0.95; }} }}
    @keyframes hop {{
{chr(10).join(hop_frames)}
    }}
    @keyframes hopShadow {{
{chr(10).join(shadow_frames)}
    }}
{chr(10).join(glow_css)}
  </style>

  <g clip-path="url(#cardClip)">
    <!-- Soft atmospheric card backdrop -->
    <rect x="0" y="0" width="{width}" height="{height}" fill="url(#cardBg)"/>
    <!-- Subtle isometric blueprint grid -->
    <g id="iso-grid">
{chr(10).join(bg_grid)}
    </g>
    <!-- Soft ocean wave ribbons in bottom-left corner -->
    <path d="M-10,330 Q110,295 230,335 T460,360 L460,410 L-10,410 Z" fill="{th["wave2"]}"/>
    <path d="M-10,358 Q100,328 210,362 T410,388 L410,410 L-10,410 Z" fill="{th["wave"]}"/>

    <!-- Floating decorative 3D voxel cubes & sparkles -->
    <g id="decor-floaters">
{floaters}
      <path class="twk" d="M582,42 L584.5,48 L590.5,50.5 L584.5,53 L582,59 L579.5,53 L573.5,50.5 L579.5,48 Z" fill="{th["accent_soft"]}"/>
      <path class="twk2" d="M498,108 L499.6,112 L503.6,113.6 L499.6,115.2 L498,119.2 L496.4,115.2 L492.4,113.6 L496.4,112 Z" fill="{th["accent"]}"/>
      <path class="twk" d="M188,266 L189.8,270.2 L194,272 L189.8,273.8 L188,278 L186.2,273.8 L182,272 L186.2,270.2 Z" fill="{th["accent_soft"]}"/>
      <circle class="twk2" cx="425" cy="70" r="2.2" fill="{th["accent_soft"]}"/>
      <circle class="twk" cx="556" cy="134" r="1.8" fill="{th["accent"]}"/>
    </g>

    <!-- Top-right editorial profile info block (fills upper-right whitespace cleanly) -->
    <g id="profile-info" transform="translate(866, 46)" text-anchor="end">
      <text x="0" y="0" class="t-title">Chenyu Wang</text>
      <text x="0" y="21" class="t-sub">Zhejiang University  ·  wcylab.cn</text>
      <!-- Research direction pills -->
      <g transform="translate(0, 36)">
        <rect x="-288" y="0" width="102" height="22" rx="11" fill="{th["pill_bg"]}" stroke="{th["pill_stroke"]}" stroke-width="0.9"/>
        <text x="-237" y="14.5" text-anchor="middle" class="t-pill">4D World Models</text>
        <rect x="-178" y="0" width="90" height="22" rx="11" fill="{th["pill_bg"]}" stroke="{th["pill_stroke"]}" stroke-width="0.9"/>
        <text x="-133" y="14.5" text-anchor="middle" class="t-pill">3D Perception</text>
        <rect x="-80" y="0" width="80" height="22" rx="11" fill="{th["pill_bg"]}" stroke="{th["pill_stroke"]}" stroke-width="0.9"/>
        <text x="-40" y="14.5" text-anchor="middle" class="t-pill">AI Systems</text>
      </g>
    </g>

    <!-- Bottom-left decorative corner: origami whale + rice bowl easter egg + legend -->
    <g id="bottom-left-decor">
      <!-- Minimalist geometric whale silhouette + tiny steaming rice bowl (DeepSeek whale-girl meme!) -->
      <g transform="translate(38, 250)">
        <path d="M8,36 C8,18 24,8 44,11 C59,13 67,24 65,36 C56,42 18,44 8,36 Z" fill="{th["accent"]}" opacity="0.22"/>
        <path d="M9,33 C-2,28 -6,18 1,14 C5,18 7,25 10,28 C3,24 -4,29 -2,36 C3,38 7,37 11,35 Z" fill="{th["accent"]}" opacity="0.28"/>
        <circle cx="52" cy="24" r="2.2" fill="{th["bg0"]}"/>
      </g>
      <!-- Cute steaming rice bowl icon next to contribution count -->
      <g transform="translate(36, 316)">
        <path d="M7,-2 Q5,-7 8,-11 M13,-3 Q11,-8 14,-12 M19,-2 Q17,-7 20,-11" fill="none" stroke="{th["steam"]}" stroke-width="1.2" stroke-linecap="round" opacity="0.7"/>
        <path d="M3,8 C4,1 22,1 23,8 Z" fill="{th["rice"]}" stroke="{th["bowl_stroke"]}" stroke-width="1.1"/>
        <path d="M1,8 L25,8 C24,17 19,21 13,21 C7,21 2,17 1,8 Z" fill="{th["bowl_fill"]}" stroke="{th["bowl_stroke"]}" stroke-width="1.2"/>
        <line x1="8" y1="21" x2="18" y2="21" stroke="{th["bowl_stroke"]}" stroke-width="1.8" stroke-linecap="round"/>
      </g>
      <text x="70" y="331" class="t-sub" font-weight="600">{total_contribs:,} contributions</text>
      <text x="70" y="346" class="t-muted">in the last year</text>
      <text x="66" y="371" class="t-muted">Less</text>
{chr(10).join(legend_cubes)}
      <text x="182" y="371" class="t-muted">More</text>
    </g>

    <!-- 3D Isometric Contribution Terrain -->
    <g id="terrain">
{chr(10).join(pillar_svg)}
    </g>
    <g id="landing-glows">
{chr(10).join(glow_elements)}
    </g>

    <!-- 4-Frame Animated Chibi DeepSeek-chan Explorer -->
    <g id="actor">
      <ellipse class="hopper-shadow" cx="0" cy="0" rx="12.5" ry="5.5" fill="{th["shadow"]}"/>
      <g class="hopper">
{sprite_imgs}
      </g>
    </g>
  </g>
  <rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="16" fill="none" stroke="{th["border"]}" stroke-width="1.2"/>
</svg>
'''
    return svg


def main() -> None:
    username = os.environ.get("GITHUB_USERNAME") or os.environ.get("GITHUB_REPOSITORY_OWNER") or "wcycn"
    token = os.environ.get("GITHUB_TOKEN", "")
    if not token:
        raise SystemExit("GITHUB_TOKEN is required")

    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("assets")
    sprites_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("assets/sprites")
    out_dir.mkdir(parents=True, exist_ok=True)

    sprite_uris = load_sprite_data_uris(sprites_dir)
    total, weeks = fetch_calendar(username, token)
    for theme in ("light", "dark"):
        svg = render_svg(weeks, total, theme, sprite_uris)
        dst = out_dir / f"contrib-3d-{theme}.svg"
        dst.write_text(svg, encoding="utf-8")
        print(f"Wrote {dst} ({len(svg):,} bytes, total={total})")


if __name__ == "__main__":
    main()
