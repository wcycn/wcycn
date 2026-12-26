#!/usr/bin/env python3
"""Generate tightly-cropped 3D isometric GitHub contribution terrain SVGs with a hopping DeepSeek-chan chibi."""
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
        # Crisp porcelain-white empty tiles -> DeepSeek ocean-sapphire & sky-cyan pillars
        "pal": [
            ("#eef2f8", "#dce4f0", "#cad6e8"),
            ("#bfdbfe", "#93c5fd", "#60a5fa"),
            ("#7aa2ff", "#5b84f7", "#436be3"),
            ("#4d6bfe", "#3854e8", "#2740c7"),
            ("#283fb8", "#1d3096", "#142270"),
        ],
        "edge": "rgba(255,255,255,0.55)",
        "glow": "#60a5fa",
        "shadow": "rgba(30, 58, 138, 0.28)",
        "outline": "#1e293b",
    },
    "dark": {
        # Deep midnight-slate empty tiles -> luminous DeepSeek sapphire & ice-cyan pillars
        "pal": [
            ("#1e2636", "#161d2b", "#101622"),
            ("#1e3a8a", "#172d6e", "#112154"),
            ("#2563eb", "#1d4ed8", "#173db0"),
            ("#4d6bfe", "#3b56e6", "#2c43c7"),
            ("#93c5fd", "#60a5fa", "#3b82f6"),
        ],
        "edge": "rgba(255,255,255,0.16)",
        "glow": "#93c5fd",
        "shadow": "rgba(0, 0, 0, 0.52)",
        "outline": "#0f172a",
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
        return 5.5
    ratio = math.sqrt(count / max(1, max_count))
    return 12.0 + 48.0 * ratio


def choose_hop_path(grid: list[list[tuple[int, int, float]]]) -> list[tuple[int, int]]:
    """Select an expressive closed tour across real contribution pillars."""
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


def deepseek_chan_svg(outline: str) -> str:
    """Adorable chibi DeepSeek-chan (blue whale girl) anchored at feet (0, 0), ~36x46 px."""
    return (
        f'    <g class="hopper">\n'
        # Back twin-tails (DeepSeek cobalt blue with glossy flow)
        f'      <path d="M-9.5,-24 C-16,-22 -18.5,-13 -15,-7.5 C-12.5,-9 -11,-13 -9,-16 Z" fill="#3b56e6" stroke="{outline}" stroke-width="0.9" stroke-linejoin="round"/>\n'
        f'      <path d="M9.5,-24 C16,-22 18.5,-13 15,-7.5 C12.5,-9 11,-13 9,-16 Z" fill="#3b56e6" stroke="{outline}" stroke-width="0.9" stroke-linejoin="round"/>\n'
        # Little cute boots / feet
        f'      <ellipse cx="-3.3" cy="-1.6" rx="2.7" ry="1.8" fill="#1e3a8a" stroke="{outline}" stroke-width="0.8"/>\n'
        f'      <ellipse cx="3.3" cy="-1.6" rx="2.7" ry="1.8" fill="#1e3a8a" stroke="{outline}" stroke-width="0.8"/>\n'
        # White & sapphire tech sailor dress + capelet
        f'      <path d="M-6.8,-13.5 L6.8,-13.5 L9.2,-3.2 C4,-1.8 -4,-1.8 -9.2,-3.2 Z" fill="#f8fafc" stroke="{outline}" stroke-width="0.95" stroke-linejoin="round"/>\n'
        f'      <path d="M-8.6,-5.2 C-3.5,-3.8 3.5,-3.8 8.6,-5.2 L9.2,-3.2 C4,-1.8 -4,-1.8 -9.2,-3.2 Z" fill="#4d6bfe"/>\n'
        # Blue sailor collar + cute ribbon bow
        f'      <path d="M-6.6,-13.5 L0,-9.2 L6.6,-13.5 Z" fill="#4d6bfe" stroke="{outline}" stroke-width="0.8" stroke-linejoin="round"/>\n'
        f'      <path d="M-2.6,-10.2 L0,-9.0 L2.6,-10.2 L1.8,-7.8 L0,-8.8 L-1.8,-7.8 Z" fill="#93c5fd" stroke="{outline}" stroke-width="0.6"/>\n'
        # Tiny arms lifted happily for jumping
        f'      <path d="M-6.6,-12.5 C-10.5,-11.5 -11.5,-8.5 -9.6,-7.5 C-8.2,-7.0 -6.8,-8.8 -6.2,-10.4" fill="#ffe4d6" stroke="{outline}" stroke-width="0.8" stroke-linecap="round"/>\n'
        f'      <path d="M6.6,-12.5 C10.5,-11.5 11.5,-8.5 9.6,-7.5 C8.2,-7.0 6.8,-8.8 6.2,-10.4" fill="#ffe4d6" stroke="{outline}" stroke-width="0.8" stroke-linecap="round"/>\n'
        # Soft chibi face
        f'      <ellipse cx="0" cy="-21.5" rx="9.2" ry="8.4" fill="#ffe8dc" stroke="{outline}" stroke-width="0.95"/>\n'
        # Rosy blush cheeks
        f'      <ellipse cx="-5.3" cy="-19.0" rx="1.9" ry="1.0" fill="#fda4af" opacity="0.72"/>\n'
        f'      <ellipse cx="5.3" cy="-19.0" rx="1.9" ry="1.0" fill="#fda4af" opacity="0.72"/>\n'
        # Sparkling sapphire anime eyes + catchlights
        f'      <ellipse cx="-3.6" cy="-20.8" rx="1.85" ry="2.25" fill="#1d4ed8"/>\n'
        f'      <ellipse cx="3.6" cy="-20.8" rx="1.85" ry="2.25" fill="#1d4ed8"/>\n'
        f'      <circle cx="-4.1" cy="-21.6" r="0.75" fill="#ffffff"/>\n'
        f'      <circle cx="3.1" cy="-21.6" r="0.75" fill="#ffffff"/>\n'
        f'      <circle cx="-3.1" cy="-19.8" r="0.45" fill="#93c5fd"/>\n'
        f'      <circle cx="4.1" cy="-19.8" r="0.45" fill="#93c5fd"/>\n'
        # Happy chibi smile
        f'      <path d="M-1.5,-17.5 Q0,-16.1 1.5,-17.5" fill="none" stroke="#9f1239" stroke-width="0.95" stroke-linecap="round"/>\n'
        # Front bangs & DeepSeek cobalt hair crown
        f'      <path d="M-10.2,-21.8 C-10.8,-29.2 -5.5,-32.2 0,-32.2 C5.5,-32.2 10.8,-29.2 10.2,-21.8 C8.5,-24.5 6.8,-25.2 5.2,-22.4 C3.8,-25.0 1.8,-25.6 0,-22.2 C-1.8,-25.6 -3.8,-25.0 -5.2,-22.4 C-6.8,-25.2 -8.5,-24.5 -10.2,-21.8 Z" fill="#4d6bfe" stroke="{outline}" stroke-width="0.95" stroke-linejoin="round"/>\n'
        # Glossy anime hair highlight arc
        f'      <path d="M-5.8,-28.2 Q0,-30.2 5.8,-28.2" fill="none" stroke="#bfdbfe" stroke-width="1.4" stroke-linecap="round" opacity="0.85"/>\n'
        # Iconic DeepSeek little blue whale perched as a cute headpiece/beret on top!
        f'      <g transform="translate(2.5, -33.2) rotate(-8)">\n'
        f'        <path d="M-6.2,1.2 C-6.2,-3.2 -2.0,-5.4 2.6,-4.4 C6.0,-3.6 7.4,-0.8 6.8,1.6 C5.2,2.4 -4.0,2.6 -6.2,1.2 Z" fill="#4d6bfe" stroke="{outline}" stroke-width="0.85"/>\n'
        f'        <path d="M-6.0,0.4 C-8.8,-0.8 -9.6,-3.2 -8.2,-4.0 C-7.2,-3.2 -6.6,-1.6 -5.8,-0.8 C-7.6,-1.8 -9.4,-0.6 -9.0,1.0 C-7.8,1.4 -6.6,1.2 -5.6,0.9 Z" fill="#3b56e6" stroke="{outline}" stroke-width="0.75" stroke-linejoin="round"/>\n'
        f'        <path d="M-3.5,1.4 C-0.5,2.2 3.8,2.1 6.2,1.2 C4.6,0.2 -1.2,0.2 -3.5,1.4 Z" fill="#dbeafe"/>\n'
        f'        <circle cx="3.6" cy="-1.2" r="0.8" fill="#ffffff"/>\n'
        f'        <circle cx="3.8" cy="-1.2" r="0.4" fill="#0f172a"/>\n'
        # Little water-spout heart/droplet above whale
        f'        <path d="M0.5,-5.0 Q-0.8,-7.4 -2.2,-6.8 M0.5,-5.0 Q1.8,-7.4 3.2,-6.8" fill="none" stroke="#60a5fa" stroke-width="0.9" stroke-linecap="round"/>\n'
        f'      </g>\n'
        # Twin-tail ribbons
        f'      <circle cx="-9.8" cy="-23.8" r="1.7" fill="#93c5fd" stroke="{outline}" stroke-width="0.7"/>\n'
        f'      <circle cx="9.8" cy="-23.8" r="1.7" fill="#93c5fd" stroke="{outline}" stroke-width="0.7"/>\n'
        f'    </g>'
    )


def render_svg(weeks: list[list[dict]], theme_name: str) -> str:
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

    # Larger, bolder isometric scale so terrain fills almost the entire card width!
    dx = 12.2
    dy = 5.4
    gap = 0.86
    s_dx = dx * gap
    s_dy = dy * gap

    # First pass at (ox=0, oy=0) to compute exact tight bounding box
    all_x, all_y = [], []
    for c in range(n_weeks):
        for r in range(len(grid[c])):
            _, _, h = grid[c][r]
            tx, ty = iso_project(c, r, h, 0.0, 0.0, dx, dy)
            bx, by = iso_project(c, r, 0.0, 0.0, 0.0, dx, dy)
            all_x.extend([tx - s_dx, tx + s_dx])
            all_y.extend([ty - s_dy, by + s_dy])

    tour = choose_hop_path(grid)
    n_hops = len(tour)
    dur_s = max(14.5, n_hops * 0.95)

    # Account for DeepSeek-chan height (~44px) + max jump arc (~44px) above visited pillars
    top_actor_y = min(
        iso_project(c, r, grid[c][r][2], 0.0, 0.0, dx, dy)[1] - 82.0
        for c, r in tour
    )
    min_x = min(all_x) - 18.0
    max_x = max(all_x) + 18.0
    min_y = min(min(all_y) - 14.0, top_actor_y)
    max_y = max(all_y) + 14.0

    ox = -min_x
    oy = -min_y
    width = math.ceil(max_x - min_x)
    height = math.ceil(max_y - min_y)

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
        arc = min(48.0, max(20.0, 14.0 + 0.28 * dist))
        facing = -1.0 if x1 < x0 - 1.0 else 1.0

        t0 = 100.0 * i / n_hops
        dt = 100.0 / n_hops

        sub = [
            (0.00, 0.00, 0.00, 1.00, 1.00, 1.00, 1.00),
            (0.14, 0.00, 0.00, 1.12, 0.86, 1.08, 0.95),
            (0.36, 0.28, 0.78, 0.93, 1.08, 0.70, 0.55),
            (0.54, 0.52, 1.00, 0.95, 1.06, 0.50, 0.35),
            (0.78, 0.82, 0.62, 0.94, 1.07, 0.74, 0.60),
            (0.94, 1.00, 0.00, 1.14, 0.85, 1.12, 1.00),
        ]
        for frac_t, prog, lift, sx, sy, sh_s, sh_op in sub:
            pct = t0 + frac_t * dt
            if pct >= 99.99:
                continue
            bx = x0 + (x1 - x0) * prog
            by = y0 + (y1 - y0) * prog
            cy = by - arc * lift
            hop_frames.append(
                f"  {pct:.3f}% {{ transform: translate({bx:.2f}px, {cy:.2f}px) scale({facing * sx:.2f}, {sy:.2f}); }}"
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
                f'<polygon points="{top_pts}" fill="{top_c}" stroke="{th["edge"]}" stroke-width="0.5"/>'
                f'</g>'
            )

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
        f'role="img" aria-label="3D contribution diorama">\n'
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
        f'    <ellipse class="hopper-shadow" cx="0" cy="0" rx="8.0" ry="3.8" fill="{th["shadow"]}"/>\n'
        + deepseek_chan_svg(th["outline"]) + '\n'
        f'  </g>\n'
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
        svg = render_svg(weeks, theme)
        dst = out_dir / f"contrib-3d-{theme}.svg"
        dst.write_text(svg, encoding="utf-8")
        print(f"Wrote {dst} ({len(svg):,} bytes, total={total})")


if __name__ == "__main__":
    main()
