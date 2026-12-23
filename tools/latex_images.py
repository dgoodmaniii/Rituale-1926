#!/usr/bin/env python3
"""Make the images of the LaTeX edition (latex/images/) from those of text/images/.

  *.jpg   plates and headpieces in grey, the tone of the paper taken out.

The chant is not an image: see latex/chant/*.gabc.
"""
import glob, os
import numpy as np
from PIL import Image
from multiprocessing import Pool
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN, OUT = ROOT + '/text/images', ROOT + '/latex/images'

def grey(f):
    a = np.asarray(Image.open(f).convert('L')).astype(float)
    p, k = np.percentile(a, 92) - 8, np.percentile(a, 3)
    Image.fromarray((np.clip((a - k) / (p - k), 0, 1) * 255).astype('uint8')).save(f'{OUT}/{os.path.basename(f)}', quality=90, dpi=(300, 300))

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    with Pool() as pool: pool.map(grey, glob.glob(IN + '/*.jpg'))
