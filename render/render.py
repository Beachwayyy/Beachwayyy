"""Films the header: a sun over the sea that explodes and comes up again.

    python render/render.py Archivo.ttf wide frames/          every frame, about 20 seconds
    python render/render.py Archivo.ttf wide try/ 1,3.9,5     three moments
    python render/pack.py frames/ assets/header.webp 1408 37  the animation

Every frame is ray traced on the graphics card by a hidden browser. Nothing is generated and nothing is downloaded.
"""
import base64, sys, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
LOOP = 10
PACE = [(0, 2, 15), (2, 5.6, 20), (5.6, LOOP, 15)]  # from, to, frames per second: all the frames go to the explosion
ANGLE = "gl"  # Direct3D takes most of a minute to compile the scene, OpenGL a couple of seconds
VIEWS = {  # focal, horizon, left of the name, size of the name / sun x, height, radius / distance to the name, eye
    "wide": dict(w=1692, h=720, lens=[1.6, -.20, -.985, .250], star=[.70, .115, .262, 0], deep=[14, .42]),
    "tall": dict(w=1080, h=1080, lens=[1.6, -.27, -.437, .167], star=[.13, .335, .225, 0], deep=[20, .42]),
    # A web page standing in the water: middle, turn, width and height in metres
    "arc": dict(w=1692, h=846, lens=[1.6, -.285, 0, 0], star=[.71, .10, .24, 0], deep=[14, .42], panel=[-1.55, .20, 8.9, 5.5625]),
    "mamaqay": dict(w=1240, h=930, lens=[1.6, -.285, 0, 0], star=[.43, .06, .20, 0], deep=[14, .42], panel=[-.55, .20, 8.2, 5.125]),
    "qr": dict(w=1240, h=930, lens=[1.6, -.285, 0, 0], star=[.40, .20, .20, 0], deep=[14, .42], panel=[-.55, .20, 8.2, 5.125]),
    "sea": dict(w=1692, h=720, lens=[1.6, -.33, 0, 0], star=[.70, -.5, .2, 0], deep=[14, .42], panel=[0, 95, 0, 0]),
    "sun": dict(w=640, h=640, lens=[1.6, 0, 0, 0], star=[0, 0, .33, 0], deep=[14, .42], panel=[0, 99, 0, 0]),
}


def letters(path, text="I'm Aurelio", em=640, pad=.12):
    font = ImageFont.truetype(path, em); font.set_variation_by_axes([600, 100])
    text = text.replace("'", "\u2019")
    width, up, down = font.getlength(text), .80, .08
    w, h = int(width + 2 * pad * em), int((up + down + 2 * pad) * em)
    art = Image.new("L", (w, h)); draw = ImageDraw.Draw(art)
    base = h - int((down + pad) * em)
    draw.text((pad * em, base), text, font=font, fill=255, anchor="ls")
    on = np.asarray(art) > 127
    d = (distance_transform_edt(~on) - distance_transform_edt(on)) / em
    d = np.asarray(Image.fromarray(d.astype("f4")).resize((w // 2 // 4 * 4, h // 2), Image.BILINEAR))[::-1]
    return np.ascontiguousarray(d), [w / em, h / em, down + pad, pad]



def beats():
    """When every frame is taken and how long it stays."""
    out = []
    for start, end, fps in PACE:
        n = round((end - start) * fps); out += [(start + i * (end - start) / n, (end - start) / n) for i in range(n)]
    return out


def main():
    font, view, folder = sys.argv[1:4]
    which = sys.argv[4] if len(sys.argv) > 4 else "all"
    samples = int(sys.argv[5]) if len(sys.argv) > 5 else 40
    out = Path(folder); out.mkdir(parents=True, exist_ok=True)
    sdf, box = letters(font)
    cfg = dict(dict(panel=[0, 0, 0, 0]), **VIEWS[view], loop=LOOP, nameBox=box, sdf=[sdf.shape[1], sdf.shape[0]])
    times = beats() if which == "all" else [(float(x), .05) for x in which.split(",")]
    shot = HERE / "pages" / f"{view}.png"
    page_ = "data:image/png;base64," + base64.b64encode(shot.read_bytes()).decode() if shot.exists() else None
    with sync_playwright() as p:
        b = p.chromium.launch(args=[f"--use-angle={ANGLE}", "--enable-gpu", "--ignore-gpu-blocklist"])
        page = b.new_page(); page.goto((HERE / "page.html").as_uri())
        print(page.evaluate("a => start(...a)", [cfg, (HERE / "scene.glsl").read_text("utf-8"), (HERE / "post.glsl").read_text("utf-8"), base64.b64encode(sdf.tobytes()).decode(), page_]), flush=True)
        began = time.time()
        for i, (t, held) in enumerate(times):
            file = out / (f"{i:04d}.png" if which == "all" else f"t{t:05.2f}.png")
            if which == "all" and file.exists(): continue
            file.write_bytes(base64.b64decode(page.evaluate("a => frame(...a)", [t, samples, held * .6])))
        print(f"{len(times)} frames, {(time.time() - began) / len(times):.2f} s each")
        b.close()


if __name__ == "__main__":
    main()
