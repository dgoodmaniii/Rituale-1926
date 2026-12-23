#!/usr/bin/env python3
"""Cut the staves called for by "!m a-b" lines out of 300 dpi page images.

  tools/staves.py PAGE_IMAGES_DIR [--check]     (PAGE_IMAGES_DIR/0157.png = PDF page 157)

The staves of a page are found as groups of four long, equally spaced dark lines and
numbered from the top.  Each cutting holds the staves with the words under them.
"""
import sys, os, re, subprocess
import numpy as np
from scipy import ndimage
from PIL import Image
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(__file__))
from assemble import A, ROOT
SRC = sys.argv[1] if len(sys.argv) > 1 else '.'

def staves(a):
    h, w, _ = a.shape
    a = a.astype(int)
    dark = (a.max(2) < 150)                       # black ink, not red
    d = dark.copy(); d[1:] |= dark[:-1]; d[:-1] |= dark[1:]   # tolerate a slight slope
    # keep horizontal runs of at least 90 px
    n = 90
    c = np.cumsum(np.pad(d.astype(int), ((0, 0), (1, 0))), 1)
    full = (c[:, n:] - c[:, :-n]) >= n - 3
    row = full[:, 60:].sum(1)
    # a row belongs to a line where many windows are full
    cand = []; y = 0
    while y < h:
        if row[y] > 60:
            y0 = y
            while y < h and row[y] > 60: y += 1
            if y - y0 < 22: cand.append(((y0 + y - 1) / 2, row[y0:y].max()))
        y += 1
    ys = [c[0] for c in cand]; out = []; i = 0
    while i + 3 < len(ys) + 0:
        g = np.diff(ys[i:i+4])
        if g.min() > 24 and g.max() < 40 and g.max() - g.min() < 9: out.append((ys[i], ys[i+3])); i += 4
        else: i += 1
    return out, dark, cand

def straight(im):
    """Turn the page so that its lines run level."""
    g = im.convert('L').point(lambda v: 255 if v < 150 else 0).resize((im.width//2, im.height//2))
    f = lambda d: (np.asarray(g.rotate(d)).astype(float).sum(1) ** 2).sum()
    b = max((x * .1 for x in range(-15, 16)), key=f)
    return im.rotate(b, Image.BICUBIC, fillcolor=(240, 220, 188)) if abs(b) > .05 else im

PAPER, BLACK, RED = (255, 255, 255), (45, 45, 42), (205, 60, 40)
PAL = Image.new('P', (1, 1))
_c = [tuple(int(p + (q - p) * i / 7) for p, q in zip(PAPER, k)) for k in (BLACK, RED) for i in range(8)]
PAL.putpalette([v for c in (_c + [_c[0]] * 240) for v in c])

def clean(im, top):
    """Whiten the paper and what shows through it; drop scraps of the line of text above."""
    a = np.asarray(im).astype(float)
    paper = np.array([np.percentile(a[:, :, i], 80) for i in range(3)])
    a = np.clip((a - (45, 45, 42)) / (paper * .93 - (45, 45, 42)), 0, 1)
    red = a[:, :, 0] - a[:, :, 1]
    # faint red letters: weakly red pixels count where they join clearly red ones
    weak = ndimage.binary_dilation(red > .17, iterations=2)
    lab, n = ndimage.label(weak)
    seed = np.bincount(lab[red > .3], minlength=n + 1); seed[0] = 0
    isred = (seed >= 6)[lab] & (red > .1)
    # the border of the page
    for k, s in enumerate(ndimage.find_objects(lab), 1):
        if s and (s[0].stop - s[0].start > 170 or s[1].stop - s[1].start > 500):
            a[lab == k] = np.where((a[lab == k].max(1) < .45)[:, None], a[lab == k], 1); isred[lab == k] = False
        # where the border, or red in the next line, touches the last line of words
        elif s and s[0].stop == lab.shape[0] and s[0].stop - s[0].start < 25: isred[lab == k] = False
    g = np.clip((a.min(2) - .25) / .5, 0, 1)
    a = np.where(isred[..., None], np.dstack([np.ones_like(g), *[np.clip((a[:, :, 1] - .35) / .5, 0, 1)] * 2]), g[..., None])
    a[:max(top - 34, 0)] = 1
    s = a[:max(top - 14, 0), 110:]; s[isred[:max(top - 14, 0), 110:]] = 1
    return Image.fromarray((np.where(isred[..., None], a * (50, 195, 215) + (205, 60, 40), a * 210 + 45)).astype('uint8'))

def frame(a):
    """Inner edges of the red border."""
    red = ((a[:, :, 0] - a[:, :, 1] > 60) & (a[:, :, 1] < 150)).sum(0); w = len(red)
    l = [x for x in range(0, 130) if red[x] > 400]; r = [x for x in range(w-130, w) if red[x] > 400]
    return (max(l) + 5 if l else 60), (min(r) - 5 if r else w - 40)

def cut(job):
    p, want = job
    im = straight(Image.open(f'{SRC}/{p:04d}.png').convert('RGB')); a = np.asarray(im)
    st, dark, cand = staves(a); ink = (a.astype(int).min(2) < 140)[:, 95:-95].sum(1); x0, x1 = frame(a.astype(int))
    top = max(int(m.split('-')[-1]) for m in want)
    msg = f'{p}: {len(st)} staves found, {top} called for' + ('' if len(st) == top else '  <<<')
    if '--check' in sys.argv or len(st) < top: return msg
    for m in want:
        b = [int(x) for x in m.split('-')]; f, l = b[0]-1, b[-1]-1
        y0 = int(st[f][0]); y0 = y0 - 46 + int(np.argmin(ink[y0-46:y0-26][::1] + np.arange(20)[::-1] * .01))
        # the end of the words under the last staff: the first empty rows after them
        y1 = int(st[l][1]) + 30; end = min([y1 + 90] + [int(s[0]) - 14 for s in st[l+1:l+2]])
        base = max(range(y1, min(y1 + 45, end)), key=lambda y: ink[y:y+8].sum())
        y1 = next((y for y in range(base + 8, end) if ink[y:y+3].max() <= 4), base + 8 + int(np.argmin(ink[base+8:max(end, base+20)]))) + 2
        o = f'{ROOT}/text/images/chant/{p:04d}-{m}.png'
        os.makedirs(os.path.dirname(o), exist_ok=True)
        clean(im.crop((x0, y0, x1, y1)), int(st[f][0]) - y0).quantize(palette=PAL, dither=0).save(o, optimize=True)
    return msg

if __name__ == '__main__':
    x = A(); import glob
    x.run(''.join(open(f).read().rstrip('\n') for f in sorted(glob.glob(ROOT+'/work/src/*.txt'))))
    jobs = {}
    for p, m in x.staves: jobs.setdefault(p, []).append(m)
    with Pool() as pool: print('\n'.join(pool.map(cut, sorted(jobs.items()))))
