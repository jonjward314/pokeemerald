#!/usr/bin/env python3
"""Writes the battle sprites, palettes, menu icon and footprint of the five
new android Pokemon (Verdagale, Cinderfist, Glacilance, Duskunai, Replix).

Usage: python3 tools/mmz_team/build.py --force [preview.png]
The game now uses Astra's hand-drawn sprites (2026-12-18), so this
placeholder generator refuses to run without --force, which would
overwrite them.
Writes graphics/pokemon/<name>/{front,anim_front,back,icon,footprint}.png
and normal.pal/shiny.pal, and prints the icon palette each one uses.
Hand-drawn replacements can be dropped in later with tools/zeroid/convert.py.
"""
import os, sys
from collections import Counter
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pixelart import Canvas, pal_file
from chars import DESIGNS

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))


def render(fn, f=0, back=False):
    cv = Canvas(scale=1.25, ox=-8, oy=4, mirror=True) if back else Canvas()
    fn(cv, f, back)
    return cv.finish()


def save(a, path, pal):
    im = Image.fromarray(a.astype(np.uint8), 'P')
    flat = [c for rgb in pal for c in rgb]
    im.putpalette(flat + [0] * (768 - len(flat)))
    im.save(path)


def read_pal(path):
    return [tuple(map(int, l.split())) for l in open(path).read().split('\n')[3:19]]


def shrink(px):
    """Halve a sprite for the 32x32 menu icon, keeping the outline readable."""
    ys, xs = np.nonzero(px)
    a = px[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = a.shape
    r = np.zeros(((h + 1) // 2, (w + 1) // 2), int)
    for y in range(r.shape[0]):
        for x in range(r.shape[1]):
            blk = a[y * 2:y * 2 + 2, x * 2:x * 2 + 2].flatten()
            empty = sum(1 for v in blk if v == 0)
            nz = [v for v in blk if v not in (0, 1)]
            if empty >= 3 or (not nz and empty >= 2):
                r[y, x] = 0
            elif nz:
                r[y, x] = Counter(nz).most_common(1)[0][0]
            else:
                r[y, x] = 1
    return r


def place(r, dy):
    c = np.zeros((32, 32), int)
    h, w = r.shape
    h, w = min(h, 30), min(w, 32)
    ox = (32 - w) // 2
    oy = 31 - h - dy
    c[oy:oy + h, ox:ox + w] = r[:h, :w]
    o = c.copy()
    for y in range(32):
        for x in range(32):
            if c[y, x] and any(not (0 <= x + a < 32 and 0 <= y + b < 32) or c[y + b, x + a] == 0
                               for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                o[y, x] = 1
    return o


def icon(fn, pal):
    frames = [place(shrink(render(fn, 0)), 0), place(shrink(render(fn, 1)), 1)]
    best = None
    for n in range(3):
        ipal = read_pal(f'{ROOT}/graphics/pokemon/icon_palettes/icon_palette_{n}.pal')
        m, err = {0: 0}, 0
        for i in range(1, 16):
            c = np.array(pal[i])
            d = [int(np.sum((c - np.array(ipal[j])) ** 2)) for j in range(1, 16)]
            j = int(np.argmin(d)) + 1
            m[i] = j
            err += d[j - 1] * sum(int(np.sum(fr == i)) for fr in frames)
        # the outline must be the darkest icon colour
        dark = min(range(1, 16), key=lambda j: sum(ipal[j]))
        m[1] = dark
        if best is None or err < best[0]:
            best = (err, n, m, ipal)
    _, n, m, ipal = best
    a = np.vectorize(m.get)(np.vstack(frames))
    return a, ipal, n


def footprint(name):
    """16x16 1bpp boot print."""
    fp = np.zeros((16, 16), int)
    for y in range(16):
        for x in range(16):
            if ((x - 7.5) / 4.2) ** 2 + ((y - 5.5) / 4.5) ** 2 <= 1: fp[y, x] = 1
            if 4 <= x <= 11 and 10 <= y <= 14: fp[y, x] = 1
    if name == 'duskunai':  # a wisp, not a boot
        fp[:] = 0
        for y in range(16):
            for x in range(16):
                if ((x - 7.5) / 5) ** 2 + ((y - 6) / 5) ** 2 <= 1 or (abs(x - 7.5 - (y - 10) * 0.6) < 2 and y > 9):
                    fp[y, x] = 1
    return fp


def main():
    if '--force' not in sys.argv:
        sys.exit('graphics/pokemon/* now holds hand-drawn art; pass --force to overwrite it with placeholders')
    sys.argv.remove('--force')
    previews = []
    for name, (fn, d) in DESIGNS.items():
        out = f'{ROOT}/graphics/pokemon/{name}'
        os.makedirs(out, exist_ok=True)
        normal = d['normal']
        shiny = list(normal)
        for i, c in d['shiny'].items():
            shiny[i] = c
        f0, f1, bk = render(fn, 0), render(fn, 1), render(fn, 0, True)
        save(f0, f'{out}/front.png', normal)
        save(np.vstack([f0, f1]), f'{out}/anim_front.png', normal)
        save(bk, f'{out}/back.png', normal)
        pal_file(f'{out}/normal.pal', normal)
        pal_file(f'{out}/shiny.pal', shiny)
        ic, ipal, n = icon(fn, normal)
        save(ic, f'{out}/icon.png', ipal)
        fp = footprint(name)
        fim = Image.fromarray(fp.astype(np.uint8), 'P')
        fim.putpalette([255, 255, 255, 0, 0, 0] + [0] * 762)
        fim.save(f'{out}/footprint.png')
        print(name, 'icon palette', n)
        # preview strip: front, frame 2, back, shiny front, icon (x4 scale)
        def rgb(a, pal):
            return np.array(pal, np.uint8)[a]
        ic_rgb = np.zeros((64, 64, 3), np.uint8) + np.array(normal[0], np.uint8)
        icr = rgb(ic[:32], ipal); icr[ic[:32] == 0] = normal[0]
        ic_rgb[16:48, 16:48] = icr
        previews.append(np.hstack([rgb(f0, normal), rgb(f1, normal), rgb(bk, normal), rgb(f0, shiny), ic_rgb]))
    if len(sys.argv) > 1:
        img = np.vstack(previews)
        Image.fromarray(img).resize((img.shape[1] * 3, img.shape[0] * 3), Image.NEAREST).save(sys.argv[1])


if __name__ == '__main__':
    main()
