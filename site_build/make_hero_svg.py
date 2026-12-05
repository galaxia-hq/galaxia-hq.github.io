"""Makes content/assets/hero.svg, the home page's mark: Galaxia's logo (content/assets/logo.svg) without its square,
on a round nebula that fades into the page, in a field of stars as wide as the home page's column, some of which
twinkle. On a narrower screen the page crops the field's sides rather than shrinking the logo.

    python3 site_build/make_hero_svg.py    # from the repository's root; rerun after changing the logo

The stars are placed by a fixed seed, so rerunning it gives the same picture.
"""

from __future__ import annotations

import math
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOGO = ROOT / "content/assets/logo.svg"
HERO = ROOT / "content/assets/hero.svg"

W, H = 720, 190                # the picture, in CSS pixels: the home page's column (main.home) is 720 px wide
CX, CY = W / 2, H / 2          # the logo's centre
SCALE = 1.55                   # the logo's 64 units, drawn at 99 px
NEBULA = 92                    # the nebula's radius, past which it has faded out
STARS = 210
SEED = 7
# Colours for the stars outside the nebula, from the logo's own, deep enough to show on the light page too.
COLOURS = ["#f59e0b", "#ec4899", "#0ea5e9", "#8b5cf6", "#14b8a6", "#f59e0b", "#0ea5e9"]


def logo_parts() -> tuple[str, str, str]:
    """The logo's gradients, what its square shows (without the square itself), and its three agents."""
    svg = LOGO.read_text(encoding="utf-8")
    defs = re.search(r"<defs>(.*?)</defs>", svg, re.S).group(1)
    defs = re.sub(r'<clipPath id="galaxia-ground">.*?</clipPath>', "", defs, flags=re.S)
    defs = re.sub(r'<radialGradient id="galaxia-night".*?</radialGradient>', "", defs, flags=re.S)
    ground = re.search(r'<g clip-path="url\(#galaxia-ground\)">(.*?)</g>', svg, re.S)
    inside = re.sub(r'^<rect [^>]*fill="url\(#galaxia-night\)"/>', "", ground.group(1))
    agents = svg[ground.end():svg.rindex("</svg>")]
    return defs, inside, agents


def sparkle(x: float, y: float, r: float) -> str:
    """A four-pointed star, the logo's own shape."""
    q = r * 0.18
    return (f"M{x:.1f} {y - r:.1f} Q{x + q:.2f} {y - q:.2f} {x + r:.1f} {y:.1f} Q{x + q:.2f} {y + q:.2f} {x:.1f} {y + r:.1f} "
            f"Q{x - q:.2f} {y + q:.2f} {x - r:.1f} {y:.1f} Q{x - q:.2f} {y - q:.2f} {x:.1f} {y - r:.1f}Z")


def stars() -> list[str]:
    rnd = random.Random(SEED)
    out = []
    placed: list[tuple[float, float]] = []
    while len(out) < STARS:
        x, y = rnd.uniform(6, W - 6), rnd.uniform(6, H - 6)
        # Denser near the nebula, sparser towards the picture's ends.
        d = math.hypot((x - CX) / NEBULA, (y - CY) / (NEBULA * 0.92))
        if rnd.random() > max(0.28, 1.1 - 0.2 * d):
            continue
        if d < 0.62 or any(math.hypot(x - a, y - b) < 9 for a, b in placed):
            continue  # leave the logo itself clear, and don't let stars touch
        placed.append((x, y))
        # Fade with distance, and fade out entirely at the picture's left and right ends.
        edge = min(x, W - x) / 70
        alpha = max(0.22, min(0.95, 1.05 - 0.2 * (d - 0.6))) * min(1, edge)
        inside = d < 0.95
        colour = "#ffffff" if inside else rnd.choice(COLOURS)
        twinkle = rnd.random() < 0.45
        attrs = f'fill="{colour}" fill-opacity="{alpha:.2f}"'
        if twinkle:
            attrs += f' class="t" style="animation-delay:-{rnd.uniform(0, 4):.1f}s;animation-duration:{rnd.uniform(2.6, 4.8):.1f}s"'
        if rnd.random() < 0.2:
            out.append(f'<path d="{sparkle(x, y, rnd.uniform(2.4, 4.6))}" {attrs}/>')
        else:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rnd.uniform(0.6, 1.5):.2f}" {attrs}/>')
    return out


def main() -> None:
    defs, inside, agents = logo_parts()
    nebula = (
        '<radialGradient id="hero-nebula" cx=".5" cy=".5" r=".5">'
        '<stop offset="0" stop-color="#2d2a6e"/><stop offset=".45" stop-color="#242163"/>'
        '<stop offset=".66" stop-color="#363188" stop-opacity=".78"/><stop offset=".84" stop-color="#7c6fe0" stop-opacity=".22"/>'
        '<stop offset="1" stop-color="#a5b4fc" stop-opacity="0"/>'
        "</radialGradient>"
    )
    style = (
        "<style>.t{animation:twinkle 3.4s ease-in-out infinite}"
        "@keyframes twinkle{0%,100%{opacity:1}50%{opacity:.2}}"
        "@media (prefers-reduced-motion:reduce){.t{animation:none}}</style>"
    )
    logo = f'<g transform="translate({CX - 32 * SCALE:.1f} {CY - 32 * SCALE:.1f}) scale({SCALE})">{inside}{agents}</g>'
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
        f"{style}<defs>{defs}{nebula}</defs>"
        f'<circle cx="{CX}" cy="{CY}" r="{NEBULA}" fill="url(#hero-nebula)"/>'
        f'{"".join(stars())}{logo}</svg>\n'
    )
    HERO.write_text(svg, encoding="utf-8")
    print(f"{HERO.relative_to(ROOT)}: {len(svg) // 1024} KB")


if __name__ == "__main__":
    main()
