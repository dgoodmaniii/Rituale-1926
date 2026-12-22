#!/usr/bin/env python3
"""Cut plates, headpieces, tailpiece and arms out of 300 dpi page images (see staves.py).

  tools/plates.py PAGE_IMAGES_DIR
"""
import sys, re, glob, os
import numpy as np
from PIL import Image
from multiprocessing import Pool
from staves import straight, frame, ROOT, SRC
FIX = {'insigne-pii-xi': (3, (.42, .60, .70, .81)), 'insigne-antonii-ep-ratisbonensis': (5, (.36, .08, .64, .26)),
       'tail-0600': (600, (.12, .53, .80, .68))}

def trim(im, box=None):
    a = np.asarray(im).astype(int); d = (a.max(2) < 150)
    r = np.where(d.sum(1) > 2)[0]; c = np.where(d.sum(0) > 2)[0]
    return im.crop((max(c[0]-8, 0), max(r[0]-8, 0), c[-1]+9, r[-1]+9))

def one(name):
    if name in FIX:
        p, f = FIX[name]; im = Image.open(f'{SRC}/{p:04d}.png').convert('RGB'); w, h = im.size
        im = trim(im.crop((int(f[0]*w), int(f[1]*h), int(f[2]*w), int(f[3]*h))))
    else:
        im = straight(Image.open(f'{SRC}/{name[-4:]}.png').convert('RGB'))
        a = np.asarray(im).astype(int); x0, x1 = frame(a)
        d = (a.max(2) < 150)[:, x0+4:x1-4]; w = d.shape[1]
        if x1 - x0 < 700: return f'{name}: frame? {x0} {x1}'
        y = np.where(d.sum(1) > w * .12)[0]; y = y[y > 30]
        if name.startswith('head'):              # up to the first real gap under the engraving
            t = y[0]; e = t
            for v in y:
                if v - e > 26: break
                e = v
            t, b = t, e
        else: t, b = y[0], y[-1]
        q = np.where(d[t:b].sum(0) > (b-t) * .12)[0]
        im = im.crop((x0+4+q[0]-6, t-6, x0+4+q[-1]+7, b+7))
    im.save(f'{ROOT}/text/images/{name}.jpg', quality=88, optimize=True)
    return f'{name}: {im.size}'

if __name__ == '__main__':
    names = sorted({m for f in glob.glob(ROOT+'/text/*.md') for m in re.findall(r'images/([a-z][\w-]*)\.jpg', open(f).read())})
    with Pool() as pool: print('\n'.join(pool.map(one, names)))
