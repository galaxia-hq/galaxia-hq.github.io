"""Makes content/assets/hero.svg, the home page's mark: Galaxia's logo (content/assets/logo.svg) without its square,
glowing in a band of night sky as wide as the home page's column, full of stars, some of which twinkle. The sky is
dark in the light theme too. On a narrower screen the page crops the band's sides rather than shrinking the logo, and
rounds its corners (style.css, .hero-mark).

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
# The stars' colours: mostly white, with the logo's own light tints.
COLOURS = ["#ffffff", "#ffffff", "#ffffff", "#fde68a", "#fbcfe8", "#bae6fd", "#c4b5fd", "#99f6e4"]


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
        x, y = rnd.uniform(5, W - 5), rnd.uniform(5, H - 5)
        # A little denser near the nebula, and never on the logo itself.
        d = math.hypot((x - CX) / NEBULA, (y - CY) / (NEBULA * 0.92))
        if d < 0.62 or rnd.random() > max(0.45, 1.05 - 0.15 * d):
            continue
        if any(math.hypot(x - a, y - b) < 9 for a, b in placed):
            continue  # don't let stars touch
        placed.append((x, y))
        alpha = rnd.uniform(0.45, 1.0) * max(0.55, min(1.0, 1.15 - 0.12 * d))
        colour = rnd.choice(COLOURS)
        attrs = f'fill="{colour}" fill-opacity="{alpha:.2f}"'
        if rnd.random() < 0.45:
            attrs += f' class="t" style="animation-delay:-{rnd.uniform(0, 4):.1f}s;animation-duration:{rnd.uniform(2.6, 4.8):.1f}s"'
        if rnd.random() < 0.16:
            out.append(f'<path d="{sparkle(x, y, rnd.uniform(2.4, 4.6))}" {attrs}/>')
        else:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rnd.uniform(0.5, 1.4):.2f}" {attrs}/>')
    return out


def main() -> None:
    defs, inside, agents = logo_parts()
    sky = (  # the logo's own night, spread across the band and darkening towards its ends
        f'<radialGradient id="hero-sky" gradientUnits="userSpaceOnUse" cx="{CX}" cy="{CY}" r="{W * 0.55:.0f}"'
        f' gradientTransform="translate({CX} {CY}) scale(1 0.6) translate({-CX} {-CY})">'
        '<stop offset="0" stop-color="#2d2a6e"/><stop offset=".45" stop-color="#1c1c4f"/><stop offset="1" stop-color="#0d0e26"/>'
        "</radialGradient>"
    )
    nebula = (  # a violet glow around the logo
        '<radialGradient id="hero-nebula" cx=".5" cy=".5" r=".5">'
        '<stop offset="0" stop-color="#6d5fd6" stop-opacity=".55"/><stop offset=".5" stop-color="#4c43a8" stop-opacity=".3"/>'
        '<stop offset="1" stop-color="#2d2a6e" stop-opacity="0"/>'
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
        f"{style}<defs>{defs}{sky}{nebula}</defs>"
        f'<rect width="{W}" height="{H}" fill="url(#hero-sky)"/>'
        f'<circle cx="{CX}" cy="{CY}" r="{NEBULA}" fill="url(#hero-nebula)"/>'
        f'{"".join(stars())}{logo}</svg>\n'
    )
    HERO.write_text(svg, encoding="utf-8")
    print(f"{HERO.relative_to(ROOT)}: {len(svg) // 1024} KB")


if __name__ == "__main__":
    main()
