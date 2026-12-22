# How the sun was made

The header is a small film: 168 frames of a sea, a sun and a name, ray traced by [one shader](scene.glsl). No stock pictures and no image generator.

- **The sea** adds thirty waves. Each one turns a whole number of times in ten seconds, so the last frame meets the first.
- **The sun** is a ball of layered noise. When it blows up, the noise becomes the threads of the cloud.
- **The name** is a distance field cut out of a font, so the light can touch its edges and the water can reflect it.
- **The websites** are real captures, standing in the same sea at other moments of the film.
- **The planets** are shaded in [Python](system.py). They move with CSS inside the SVG.
- **The stars** come from the contribution calendar. A [workflow](../.github/workflows/profile.yml) draws them again twice a day.

```sh
pip install numpy scipy pillow playwright resvg-py && playwright install chromium
python render/render.py Archivo.ttf wide frames/
python render/pack.py frames/ header.webp 1408 37
```

It takes about half a minute on an RTX 5070 Ti. The font is [Archivo](https://fonts.google.com/specimen/Archivo). Logos come from [Simple Icons](https://simpleicons.org) and [Devicon](https://devicon.dev), and belong to their owners.
