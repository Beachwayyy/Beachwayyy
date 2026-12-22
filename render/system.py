"""Draws the solar system of tools: every tool is a planet, and the lit side always faces the sun.

    python render/system.py <sun.png> assets/

The planets are shaded here, pixel by pixel. The orbits are plain CSS inside the SVG, so they never repeat a frame and weigh nothing.
Logos: Simple Icons (CC0) and Devicon (MIT).
"""
import base64, io, math, re, sys
from pathlib import Path
import numpy as np
import resvg_py
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

HERE = Path(__file__).resolve().parent
DARK = "#14171c"
ORBITS = [  # logo, name, planet, ink, ring around it
    [("typescript", "TypeScript", "#2f74c0"), ("javascript", "JavaScript", "#f3d51f", DARK), ("python", "Python", "#356f9f"),
     ("java", "Java", "#d9541e"), ("html5", "HTML", "#e34f26"), ("css", "CSS", "#663399")],
    [("react", "React", "#1b2a38", "#61dafb"), ("nextdotjs", "Next.js", "#26292f"), ("tailwindcss", "Tailwind CSS", "#0aa5c4"),
     ("nodedotjs", "Node.js", "#4c9040"), ("postgresql", "PostgreSQL", "#3f63d0"), ("redis", "Redis", "#e23a2e"), ("claude", "Claude", "#d97757")],
    [("cloudflare", "Cloudflare", "#f38020"), ("linux", "Linux", "#f2c12e", DARK), ("figma", "Figma", "#8b4be0"), ("whatsapp", "WhatsApp", "#1fb858"),
     ("nginx", "Nginx", "#0b8a43"), ("git", "Git", "#e84d31"), ("telegram", "Telegram", "#2a9bd8"), ("photoshop", "Photoshop", "#0b2a42", "#4db2ff"),
     ("github", "GitHub", "#2b3038"), ("meta", "Meta", "#0a66dd"), ("vscode", "VS Code", "#1a80c4")],
]
VIEWS = {  # size, sun, planet, orbits, how flat they look, how much nearer the front is
    "": dict(size=(846, 488), sun=52, planet=24, across=(165, 277, 389), flat=.5, near=.17),
    "-narrow": dict(size=(420, 440), sun=37, planet=21.5, across=(78, 133, 188), flat=1, near=0),
}
SECONDS = (64, 100, 150)
rgb = lambda h: (np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255) ** 2.2


def clouds(p, seed, octaves=5):
    rng = np.random.default_rng(seed); out = 0; size = 1.
    for _ in range(octaves):
        grid = rng.random((24, 24, 24)); q = p * size + rng.random(3)[:, None, None] * 9
        out = out + map_coordinates(grid, q % 23, order=1, mode="wrap") / size; size *= 2
    return out / 1.94 - .5


def planet(logo, colour, ink="#ffffff", seed=0, px=132, ss=3):
    n = px * ss; r = n * .47; y, x = np.mgrid[0:n, 0:n]; x, y = (x + .5 - n / 2) / r, (y + .5 - n / 2) / r
    d = np.hypot(x, y); z = np.sqrt(np.clip(1 - d * d, 0, 1)); base, mark = rgb(colour), rgb(ink)
    tilt = .35 + seed % 5 * .12; u = x * math.cos(tilt) + y * math.sin(tilt); v = -x * math.sin(tilt) + y * math.cos(tilt)
    # A gas planet: bands, bent by the weather
    p = np.stack([u * 2.2, v * 2.2, z * 2.2]); storm = clouds(p * .9, seed + 40)
    bands = np.sin((v + storm * .55) * (7 + seed % 4 * 2)) * .5 + clouds(np.stack([u * 1.3, v * 6, z * 1.3]) + storm, seed) * 1.3
    skin = base[None, None] * (1 + .20 * bands[..., None]) + np.clip(bands, 0, 1)[..., None] * .025
    # The logo is printed on the ball, so it bends with it
    svg = re.sub(r'\sfill="[^"]*"', "", (HERE / "logos" / f"{logo}.svg").read_text("utf-8"))
    art = Image.open(io.BytesIO(bytes(resvg_py.svg_to_bytes(svg_string=svg, width=600)))).split()[-1]
    box = Image.new("L", (720, 720)); box.paste(art, (360 - art.width // 2, 360 - art.height // 2)); art = np.asarray(box) / 255.
    bend = np.arcsin(np.clip(d, 0, .999)) / np.maximum(d, 1e-6); half = .66
    at = lambda s: map_coordinates(s, [(y * bend / half + 1) * 360, (x * bend / half + 1) * 360], order=1)
    print_ = at(art)[..., None]
    skin = skin * (1 - print_) + mark[None, None] * print_
    # Soft light from above and a small highlight; the sun's own light is added in the SVG, where it can turn
    L = np.array([-.32, -.62, .72]); L /= np.linalg.norm(L); N = np.stack([x, y, z], -1); k = N @ L
    light = .44 + .66 * np.clip(k * .75 + .25, 0, 1); shine = np.clip((N @ ((L + [0, 0, 1]) / np.linalg.norm(L + [0, 0, 1]))), 0, 1) ** 60
    rim = (1 - z) ** 3
    c = skin * light[..., None] * (1 - .35 * rim[..., None]) + shine[..., None] * .30 + rim[..., None] * base * .5 + rim[..., None] * .05
    a = np.clip((1 - d) * r / ss + .5, 0, 1)
    out = np.dstack([np.clip(c, 0, 1) ** (1 / 2.2), a]); im = Image.fromarray((out * 255).astype("u1"), "RGBA").resize((px, px), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, "WEBP", quality=88, method=6); return base64.b64encode(b.getvalue()).decode()


def sun(path):
    c = np.asarray(Image.open(path).convert("RGB")) / 255.; n = c.shape[0]; y, x = np.mgrid[0:n, 0:n]; d = np.hypot(x - n / 2, y - n / 2) / (n * .33)
    a = np.where(d < 1, 1, np.clip(c.max(-1) * 1.15 - .03, 0, 1)) * np.clip((1.5 - d) / .3, 0, 1); a = np.where(d < 1, 1, a)
    c = np.where((d < 1)[..., None], c, np.clip(c / np.maximum(c.max(-1, keepdims=True), .02), 0, 1))
    b = io.BytesIO(); Image.fromarray((np.dstack([c, a]) * 255).astype("u1"), "RGBA").resize((360, 360), Image.LANCZOS).save(b, "WEBP", quality=90, method=6)
    return base64.b64encode(b.getvalue()).decode()


def picture(v, star, balls):
    (W, H), R, flat, near = v["size"], v["planet"], v["flat"], v["near"]; cx, cy = W / 2, H / 2; css, body, rings = [], [], []
    for o, across in enumerate(v["across"]):
        steps, move, turn = 48, [], []
        for i in range(steps + 1):
            a = 2 * math.pi * i / steps; x, y = across * math.cos(a), across * flat * math.sin(a)
            move.append(f"{100 * i / steps:.4g}%{{transform:translate({x:.1f}px,{y:.1f}px) scale({1 + near * math.sin(a):.3f})}}")
            face = math.degrees(math.atan2(-y, -x)); face += 360 * round((180 + 360 * i / steps - face) / 360)
            turn.append(f"{100 * i / steps:.4g}%{{transform:rotate({face:.1f}deg)}}")
        css += [f"@keyframes m{o}{{{''.join(move)}}}@keyframes t{o}{{{''.join(turn)}}}.m{o}{{animation:m{o} {SECONDS[o]}s linear infinite}}.t{o}{{animation:t{o} {SECONDS[o]}s linear infinite}}"]
        rings.append(f'<ellipse rx="{across}" ry="{across * flat:g}"/>')
        for i, (key, name, *_) in enumerate(ORBITS[o]):
            late = -SECONDS[o] * (i / len(ORBITS[o]) + (.06, .02, .035)[o]); s = f'style="animation-delay:{late:.2f}s"'
            body.append(f'<g class="m{o}" {s}><title>{name}</title><image href="data:image/webp;base64,{balls[key]}" x="{-R / .94:.1f}" y="{-R / .94:.1f}" width="{2 * R / .94:.1f}" height="{2 * R / .94:.1f}"/><circle class="t{o}" {s} r="{R}" fill="url(#l)"/></g>')
    k = R * 0 + v["sun"] / .33
    names = ", ".join(n for ring in ORBITS for _, n, *_ in ring)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="Tools orbiting a sun: {names}">
<style>{"".join(css)}.s{{animation:s 9s ease-in-out infinite alternate}}@keyframes s{{from{{transform:rotate(-5deg)}}to{{transform:rotate(7deg)}}}}@media(prefers-reduced-motion:reduce){{*{{animation-play-state:paused!important}}}}</style>
<defs><linearGradient id="l"><stop stop-color="#000" stop-opacity=".62"/><stop offset=".48" stop-color="#000" stop-opacity=".08"/><stop offset=".62" stop-color="#ffb35c" stop-opacity="0"/><stop offset="1" stop-color="#ffb35c" stop-opacity=".62"/></linearGradient>
<radialGradient id="h"><stop offset=".3" stop-color="#ff7a1a" stop-opacity=".34"/><stop offset="1" stop-color="#ff7a1a" stop-opacity="0"/></radialGradient></defs>
<g transform="translate({cx:g} {cy:g})"><g fill="none" stroke="#8b949e" stroke-opacity=".3">{"".join(rings)}</g><circle r="{v["sun"] * 2.5:g}" fill="url(#h)"/><image class="s" href="data:image/webp;base64,{star}" x="{-k / 2:.1f}" y="{-k / 2:.1f}" width="{k:.1f}" height="{k:.1f}"/>{"".join(body)}</g></svg>
'''


def main():
    star, out = sun(sys.argv[1]), Path(sys.argv[2])
    balls = {key: planet(key, *look, seed=3 + i * 7 + o) for o, ring in enumerate(ORBITS) for i, (key, _, *look) in enumerate(ring)}
    for name, v in VIEWS.items():
        f = out / f"stack{name}.svg"; f.write_text(picture(v, star, balls), "utf-8", newline="\n"); print(f.name, f.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
