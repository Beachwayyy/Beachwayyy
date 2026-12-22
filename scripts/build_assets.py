"""Draws the banner and footer of the profile, in a night and a day version.

    python scripts/build_assets.py Archivo.ttf

Archivo is the variable font from Google Fonts (OFL). The text is written as
outlines, so the images need no font and no outside service.
"""

import math
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

OUT = Path(__file__).resolve().parent.parent / "assets"
W, H = 1200, 400
HORIZON = 262

THEMES = {
    # Night is aurelioharmsen.com's ground; lilac, violet, blue and cyan are ARC's.
    "dark": dict(sky=("#050A12", "#101425"), text="#F6F2EC", soft="#A9A6C9", sun=("#F6F2EC", "#A9A6C9", "#565B85"),
                 ring="#A9A6C9", waves=("#2B3157", "#46608C", "#565B85", "#101A2E"), alpha=(0.55, 0.42, 0.55, 1.0)),
    "light": dict(sky=("#F6F2EC", "#E8EAF3"), text="#1B1815", soft="#565B85", sun=("#FFFFFF", "#A9A6C9", "#7FA0B4"),
                  ring="#565B85", waves=("#C9C8DE", "#A9A6C9", "#7FA0B4", "#46608C"), alpha=(0.7, 0.6, 0.55, 0.9)),
}


def outline(font, text, size, x, y, tracking=0.0):
    glyphs, cmap, advance = font.getGlyphSet(), font.getBestCmap(), font["hmtx"]
    scale = size / font["head"].unitsPerEm
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    for char in text:
        name = cmap[ord(char)]
        glyphs[name].draw(TransformPen(pen, (scale, 0, 0, -scale, x, y)))
        x += advance[name][0] * scale + tracking * size
    return pen.getCommands(), x


def wave(period, height, y, bottom, phase):
    """A sine that repeats every `period`, one period wider than the image so it can slide without a seam."""
    points = []
    steps = 8
    count = math.ceil(W / period) + 1
    for i in range(count * steps + 1):
        x = i * period / steps
        points.append((x, y + height * math.sin(2 * math.pi * i / steps + phase)))
    d = f"M{points[0][0]:.0f} {points[0][1]:.1f}"
    slope = lambda i: height * 2 * math.pi / period * math.cos(2 * math.pi * i / steps + phase)
    third = period / steps / 3
    for i in range(1, len(points)):
        (x0, y0), (x1, y1) = points[i - 1], points[i]
        d += (f"C{x0 + third:.1f} {y0 + slope(i - 1) * third:.1f} "
              f"{x1 - third:.1f} {y1 - slope(i) * third:.1f} {x1:.1f} {y1:.1f}")
    return d + f"V{bottom}H0Z"


def sea(theme, top, bottom, name):
    layers = [(600, 7, 0, 26, 0.0), (400, 9, 26, 19, 1.7), (300, 8, 56, 14, 3.1), (600, 10, 92, 32, 4.4)]
    shapes, style = [], []
    for n, (period, height, drop, seconds, phase) in enumerate(layers):
        if top + drop > bottom:
            break
        shapes.append(f'<path class="{name}{n}" fill="{theme["waves"][n]}" fill-opacity="{theme["alpha"][n]}" '
                      f'd="{wave(period, height, top + drop, bottom + 20, phase)}"/>')
        style.append(f"@keyframes {name}{n}{{to{{transform:translateX(-{period}px)}}}}"
                     f".{name}{n}{{animation:{name}{n} {seconds}s linear infinite}}")
    return "".join(shapes), "".join(style)


def banner(theme, bold, regular):
    name, end = outline(bold, "Aurelio Harmsen", 96, 63, 168, -0.022)
    line, _ = outline(regular, "Software developer, founder of ARC", 34, 67, 222, 0)
    assert end < 830, f"the name runs into the sun: {end}"
    waves, motion = sea(theme, HORIZON, H, "w")
    cx, r = 1010, 98
    rings = "".join(f'<circle class="ring r{n}" cx="{cx}" cy="{HORIZON - 26}" r="{r}" fill="none" stroke="{theme["ring"]}" '
                    'stroke-width="1.5"/>' for n in range(3))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="Aurelio Harmsen, software developer, founder of ARC">
<style>{motion}.ring{{transform-origin:{cx}px {HORIZON - 26}px;opacity:0;animation:ring 12s ease-out infinite}}.r1{{animation-delay:4s}}.r2{{animation-delay:8s}}@keyframes ring{{0%{{transform:scale(1);opacity:.5}}100%{{transform:scale(2.2);opacity:0}}}}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{theme["sky"][0]}"/><stop offset="1" stop-color="{theme["sky"][1]}"/></linearGradient>
<linearGradient id="sun" x1="0" y1="0" x2="0" y2="1"><stop stop-color="{theme["sun"][0]}"/><stop offset=".45" stop-color="{theme["sun"][1]}"/><stop offset="1" stop-color="{theme["sun"][2]}"/></linearGradient>
<clipPath id="frame"><rect width="{W}" height="{H}" rx="20"/></clipPath></defs>
<g clip-path="url(#frame)"><rect width="{W}" height="{H}" fill="url(#sky)"/>{rings}<circle cx="{cx}" cy="{HORIZON - 26}" r="{r}" fill="url(#sun)"/>
{waves}<path fill="{theme["text"]}" d="{name}"/><path fill="{theme["soft"]}" d="{line}"/></g></svg>
'''


def footer(theme):
    waves, motion = sea(theme, 22, 120, "f")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} 120" aria-hidden="true">
<style>{motion}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<defs><clipPath id="frame"><path d="M0 0H{W}V100a20 20 0 0 1-20 20H20a20 20 0 0 1-20-20Z"/></clipPath></defs><g clip-path="url(#frame)">{waves}</g></svg>
'''


def main():
    load = lambda weight: instantiateVariableFont(TTFont(sys.argv[1]), {"wght": weight, "wdth": 100})
    bold, regular = load(650), load(450)
    OUT.mkdir(exist_ok=True)
    for name, theme in THEMES.items():
        (OUT / f"banner-{name}.svg").write_text(banner(theme, bold, regular), "utf-8", newline="\n")
        (OUT / f"footer-{name}.svg").write_text(footer(theme), "utf-8", newline="\n")


if __name__ == "__main__":
    main()
