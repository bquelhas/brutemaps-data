#!/usr/bin/env python3
"""Collect suspicious raster timetable cells, OCR each cell crop, and render
annotated montages for manual verification."""
import json, re, subprocess, tempfile, os
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from statistics import median

BASE = Path(__file__).resolve().parent.parent
OCR = BASE / 'out' / 'ocr'
OUT = BASE / 'out' / 'review'
OUT.mkdir(parents=True, exist_ok=True)
TMP = Path('/tmp/opencode/aveirobus_cells')
TMP.mkdir(parents=True, exist_ok=True)

def to_min(t):
    h, m = map(int, t.split(':'))
    return h * 60 + m

def ocr_crop(crop):
    dark = crop < 110
    ys, xs = np.where(dark)
    if len(xs) == 0:
        return ''
    sub = dark[max(0, ys.min()-2):ys.max()+3, max(0, xs.min()-2):xs.max()+3]
    im = Image.fromarray(np.where(sub, 0, 255).astype(np.uint8))
    im = im.resize((im.width * 4, im.height * 4), Image.LANCZOS)
    fd, path = tempfile.mkstemp(suffix='.png', dir=TMP)
    os.close(fd)
    im.save(path)
    try:
        out = subprocess.run(
            ['tesseract', path, 'stdout', '--psm', '7', '-l', 'eng',
             '-c', 'tessedit_char_whitelist=0123456789'],
            capture_output=True, text=True, timeout=20).stdout
    finally:
        try: os.unlink(path)
        except OSError: pass
    digits = re.sub(r'\D', '', out)
    return digits

def main():
    raw = json.loads((BASE / 'out' / 'raster_raw.json').read_text())
    flags = []
    seen = set()
    def add(pg, bi, ri, j, reasons):
        key = (pg, bi, ri, j)
        if key in seen:
            return
        seen.add(key)
        b = raw[pg]['blocks'][bi]
        row = b['rows'][ri]
        flags.append({'page': pg, 'block': bi, 'row': ri, 'col': j,
                      'stop': row['stop'], 'old': row['cells'][j],
                      'yc': row['yc'], 'xc': b['col_centers'][j],
                      'reasons': reasons})
    for pg, r in raw.items():
        im = np.array(Image.open(OCR / f'm{pg}_300.png').convert('L'))
        for bi, b in enumerate(r['blocks']):
            centers = b['col_centers']
            halfws = []
            for j, c in enumerate(centers):
                diffs = []
                if j > 0: diffs.append(c - centers[j-1])
                if j + 1 < len(centers): diffs.append(centers[j+1] - c)
                hw = min(diffs) / 2 - 2 if diffs else 38
                halfws.append(min(40, max(22, hw)))
            # pixel check
            for ri, row in enumerate(b['rows']):
                yc = row['yc']
                for j, c in enumerate(centers):
                    parsed = row['cells'][j]
                    conf = row['confs'][j]
                    y0 = max(0, int(yc - 20)); y1 = min(im.shape[0], int(yc + 20))
                    x0 = max(0, int(c - halfws[j])); x1 = min(im.shape[1], int(c + halfws[j]))
                    dark = im[y0:y1, x0:x1] < 110
                    ys, xs = np.where(dark)
                    vext = int(ys.max() - ys.min() + 1) if len(xs) else 0
                    has_time_px = vext >= 9 and len(xs) >= 40
                    reasons = []
                    if has_time_px and parsed is None:
                        reasons.append('missed_time')
                    if (not has_time_px) and parsed is not None and len(xs) < 40:
                        # time parsed but only a tiny dash/blank visible
                        reasons.append('spurious_vext%d_n%d' % (vext, len(xs)))
                    if parsed is not None and conf is not None and conf < 65:
                        reasons.append('conf%d' % conf)
                    if reasons:
                        add(pg, bi, ri, j, reasons)
            # anomaly check per column pairs
            deltas = {}
            for j in range(len(centers)):
                vals = [(ri, b['rows'][ri]['cells'][j]) for ri in range(len(b['rows']))
                        if b['rows'][ri]['cells'][j] is not None]
                for (ri1, t1), (ri2, t2) in zip(vals, vals[1:]):
                    d = to_min(t2) - to_min(t1)
                    if d < -600: d += 1440
                    deltas.setdefault((ri1, ri2), []).append((d, j))
                    if d < 0 and d > -600:
                        add(pg, bi, ri2, j, ['nonmonotonic_%s_%s' % (t1, t2)])
                    if d == 0:
                        add(pg, bi, ri2, j, ['equal_%s' % t2])
            for pair, lst in deltas.items():
                if len(lst) < 3: continue
                md = median(x[0] for x in lst)
                for d, j in lst:
                    if abs(d - md) >= 4:
                        add(pg, bi, pair[1], j, ['segdev_%d_med%d' % (d, md)])
    # crop and OCR each flagged cell
    bypg = {}
    for f in flags:
        bypg.setdefault(f['page'], []).append(f)
    imgs_cache = {}
    for f in flags:
        pg = f['page']
        if pg not in imgs_cache:
            imgs_cache[pg] = np.array(Image.open(OCR / f'm{pg}_300.png').convert('L'))
        im = imgs_cache[pg]
        xc, yc = f['xc'], f['yc']
        crop = im[max(0,int(yc-20)):int(yc+20), max(0,int(xc-34)):int(xc+34)]
        f['ocr_digits'] = ocr_crop(crop)
        f['crop'] = crop
    # assign ids
    for i, f in enumerate(flags):
        f['id'] = i
    meta = [{k: v for k, v in f.items() if k != 'crop'} for f in flags]
    (BASE / 'out' / 'cell_flags.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    # montage
    try:
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', 15)
    except Exception:
        font = ImageFont.load_default()
    per_img = 18
    cols = 3
    for gi in range(0, len(flags), per_img):
        chunk = flags[gi:gi+per_img]
        rows = (len(chunk) + cols - 1) // cols
        cw, ch = 560, 130
        M = Image.new('RGB', (cols*cw, rows*ch), (255, 255, 255))
        dr = ImageDraw.Draw(M)
        for k, f in enumerate(chunk):
            cx = (k % cols) * cw; cy = (k // cols) * ch
            # cell crop enlarged 3x
            crop = f['crop']
            binimg = np.where(crop < 140, 0, 255).astype(np.uint8)
            ci = Image.fromarray(binimg).convert('RGB')
            ci = ci.resize((ci.width*3, ci.height*3), Image.NEAREST)
            M.paste(ci, (cx + 10, cy + 25))
            cap = f"#{f['id']} p{f['page']}b{f['block']}r{f['row']}c{f['col']} old={f['old']} ocr={f['ocr_digits']}"
            dr.text((cx+10, cy+5), cap, fill=(0,0,0), font=font)
            cap2 = f"{f['stop'][:38]} | {','.join(f['reasons'])[:42]}"
            dr.text((cx+260, cy+30), cap2, fill=(0,0,180), font=font)
        outp = OUT / f'review_{gi//per_img}.png'
        M.save(outp)
        print('montage', outp, len(chunk))
    print('total flagged cells', len(flags))

if __name__ == '__main__':
    main()
