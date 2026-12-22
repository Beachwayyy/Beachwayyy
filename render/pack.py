"""Joins the frames in an animated WebP with round corners.

    python render/pack.py <frames> <file.webp> <width> <quality>
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
from render import beats


def main():
    folder, out, width, quality = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    files = sorted(folder.glob("[0-9]*.png")); first = Image.open(files[0])
    size = (width, round(first.height * width / first.width))
    mask = Image.new("L", (size[0] * 4, size[1] * 4)); r = 4 * width // 58
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] * 4 - 1, size[1] * 4 - 1), r, 255); mask = mask.resize(size, Image.LANCZOS)
    pictures = []
    for f in files:
        im = Image.open(f).convert("RGB").resize(size, Image.LANCZOS); im.putalpha(mask); pictures.append(im)
    marks = [round(t * 1000) for t, _ in beats()] + [round(sum(beats()[-1]) * 1000)]
    assert len(marks) == len(files) + 1, "frames missing"
    pictures[0].save(out, save_all=True, append_images=pictures[1:], duration=[b - a for a, b in zip(marks, marks[1:])], loop=0, quality=quality, alpha_quality=80, method=4,
                     kmin=0, kmax=1)  # every frame whole: reusing the one before leaves boxes in a sky that changes slowly
    pictures[0].save(str(out).replace(".webp", "-still.webp"), quality=86, method=6)
    print(out, len(files), "frames", round(Path(out).stat().st_size / 2 ** 20, 2), "MB")


if __name__ == "__main__":
    main()
