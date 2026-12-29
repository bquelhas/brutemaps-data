#!/usr/bin/env python3
"""Crop the two vertical stop-label rows around the route diagram bar of each
raster PDF, rotate them 90 deg clockwise and OCR them with tesseract."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

BASE = Path(__file__).resolve().parent.parent
PREV = BASE / 'out' / 'preview'
OCR = BASE / 'out' / 'ocr'
OUT = BASE / 'out' / 'diagram'
OUT.mkdir(parents=True, exist_ok=True)

def find_bar(n):
    im = np.array(Image.open(PREV / f'm{n}.png').convert('RGB'))
    h, w, _ = im.shape
    mx = im.max(axis=2).astype(int); mn = im.min(axis=2).astype(int)
    sat = (mx - mn) > 45
    best = None
    for y in range(int(h * 0.60), int(h * 0.85)):
        xs = np.where(sat[y])[0]
        if len(xs) < 100:
            continue
        splits = np.where(np.diff(xs) > 5)[0]
        starts = np.r_[xs[0], xs[splits + 1]]; ends = np.r_[xs[splits], xs[-1]]
        for a, b in zip(starts, ends):
            if b - a > 800:
                if best is None or (b - a) > best[2]:
                    best = (int(y), int(y), int(b - a), int(a), int(b))
    if best is None:
        raise RuntimeError(f'bar not found m{n}')
    ymid = best[0]
    # expand y span
    y0 = ymid
    while y0 - 1 >= 0 and sat[y0 - 1].sum() > 100:
        y0 -= 1
    y1 = ymid
    while y1 + 1 < h and sat[y1 + 1].sum() > 100:
        y1 += 1
    return y0, y1, best[3], best[4], (h, w)

def main(pages):
    for n in pages:
        y0, y1, x0, x1, (h, w) = find_bar(n)
        png = OCR / f'm{n}_300.png'
        if not png.exists():
            print('missing png', n); continue
        im = Image.open(png)
        s = im.size[0] / w
        # preview coords -> 300dpi coords
        xa, xb = int((x0 - 10) * s), int((x1 + 15) * s)
        xa = max(0, xa); xb = min(im.size[0], xb)
        boxes = {
            'above': (xa, max(0, int((y0 - 470) * s)), xb, int((y0 - 2) * s)),
            'below': (xa, int((y1 + 3) * s), xb, min(im.size[1], int((y1 + 390) * s))),
        }
        for side, box in boxes.items():
            c = im.crop(box)
            r = c.rotate(-90, expand=True)
            outp = OUT / f'm{n}_{side}_rot.png'
            r.save(outp)
            print(n, side, 'bar', y0, y1, 'box', box, 'rot', r.size)

if __name__ == '__main__':
    pages = [int(x) for x in sys.argv[1:]] if len(sys.argv) > 1 else [6,7,8,9,10,11,12,13,14,16]
    main(pages)
