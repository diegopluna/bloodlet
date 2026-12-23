"""Packs the renders into the art folder. usage: export.py DEST"""
import os, sys, shutil
import numpy as np
from PIL import Image
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out'); D = sys.argv[1]; os.makedirs(D, exist_ok=True)
Q = dict(quality=92, subsampling=0, optimize=True); done = []
from scipy.ndimage import gaussian_filter
def noise(seed, sizes=((90, 1.0), (34, 0.6), (11, 0.35), (4, 0.2))):
    r = np.random.default_rng(seed); out = 0
    for sig, k in sizes: n = gaussian_filter(r.standard_normal((920, 2944)), sig, mode='wrap'); out = out + n / n.std() * k
    return out / 1.23
# How much blood each kind is smeared with, and how dark it is printed.
SOAK = dict(muscle=0.45, fat=0.80, gut=0.45, rot=0.75, scab=0.75); DARK = dict(muscle=1.12, fat=1.22, gut=1.04, rot=1.30, scab=1.12)
def grade(im, n, wet):
    """Blood worked into the folds and smeared over patches, then a little more contrast in the shadows."""
    a = np.asarray(im).astype(np.float32) / 255; lin = a ** 2.2
    if not wet and os.path.exists(f'{O}/{n}_shape.png'):
        h = np.asarray(Image.open(f'{O}/{n}_shape.png').convert('RGB').resize((2944, 920)))[..., 0] / 255.0
        low = np.clip((0.62 - gaussian_filter(h, 3)) / 0.45, 0, 1); z = noise(len(n) * 7 + ord(n[0]))
        k = np.clip((z * 0.5 + low * 1.2 - 0.52) / 0.75, 0, 1); k = (k * k * (3 - 2 * k) * SOAK[n])[..., None]
        lin = lin * ((1 - k) + k * np.array([0.52, 0.065, 0.055]))
    if wet: lin = lin * np.array(dict(fat=(0.62, 0.20, 0.20), rot=(0.75, 0.30, 0.30), gut=(0.46, 0.045, 0.05), muscle=(0.80, 0.28, 0.30)).get(n, (0.9, 0.55, 0.55)))
    a = np.clip(lin, 0, 1) ** (DARK[n] / 2.2 if not wet else 1.05 / 2.2); return Image.fromarray((a * 255 + 0.5).astype(np.uint8))
def smooth(im):
    a = np.asarray(im).astype(np.float32); return Image.fromarray(np.dstack([gaussian_filter(a[..., 0], 0.8), gaussian_filter(a[..., 1], 1.6), gaussian_filter(a[..., 2], 1.6)]).round().astype(np.uint8))
for n in ('muscle', 'fat', 'gut', 'rot', 'scab'):
    for t in ('', '_flood', '_shape'):
        p = f'{O}/{n}{t}.png'
        if not os.path.exists(p): continue
        im = Image.open(p).convert('RGB')
        if im.size != (2944, 920): im = im.resize((2944, 920), Image.LANCZOS); done.append(n + t + ' (DRAFT)')
        (smooth(im) if t == '_shape' else grade(im, n, t == '_flood')).save(f'{D}/{n}{t}.jpg', **Q)
if os.path.exists(f'{O}/balls.png'):
    a = np.asarray(Image.open(f'{O}/balls.png')); Image.fromarray(a[..., :3]).save(f'{D}/balls.jpg', **Q); Image.fromarray(a[..., 3]).save(f'{D}/irises.jpg', quality=88)
for n in ('lids.png', 'splats.png', 'gobs.png', 'drips.png', 'smear.png', 'title.png', 'drips.txt'):
    if n in ('title.png', 'smear.png', 'splats.png', 'gobs.png', 'lids.png') and os.path.exists(f'{O}/{n}'):
        a = np.asarray(Image.open(f'{O}/{n}')).astype(np.float32) / 255; lin = a[..., :3] ** 2.2
        if n == 'title.png': lin = lin * np.array([5.6, 2.4, 2.6]) + np.array([0.10, 0.002, 0.004]); lin = lin / (1 + lin.max(-1, keepdims=True) * 0.35)
        elif n == 'lids.png':
            lin = lin - lin.min(-1, keepdims=True) * 0.65      # the grey sheen of the lamps, which reads as dust
            # The ball pokes through lids that are shut, so those two columns are patched from the skin around.
            for c in (0, 1):
                for q in range(4):
                    y0, x0 = q * 312, c * 374; A = a[y0:y0 + 312, x0:x0 + 374, 3]; L = lin[y0:y0 + 312, x0:x0 + 374]
                    Y, X = np.mgrid[0:312, 0:374]; box = (np.abs(X - 187) < 42) & (Y > 108) & (Y < (152 if c == 0 else 136)); hole = box & (A < 0.97)
                    fill = np.roll(L, -68, axis=1); m = np.clip(gaussian_filter(hole.astype(np.float32), 3.0) * 2.6, 0, 1)[..., None]
                    lin[y0:y0 + 312, x0:x0 + 374] = L * (1 - m) + fill * m; a[y0:y0 + 312, x0:x0 + 374, 3] = np.maximum(A, np.where(hole, 1.0, 0.0))
        elif n in ('splats.png', 'gobs.png'):
            W = lin.shape[1]; k = np.array([2.6, 1.0, 1.1]) * np.ones((1, W, 1))
            if n == 'gobs.png': k[:, W // 2:] = (1.5, 1.25, 1.25)
            lin = lin * k + np.array([0.022, 0.0, 0.0]); lin = lin / (1 + np.clip(lin.max(-1, keepdims=True) - 0.5, 0, 9))
        else: lin = lin * np.array([0.60, 0.16, 0.17]) / (1 + lin.max(-1, keepdims=True) * 4)
        a[..., :3] = np.clip(lin, 0, 1) ** (1 / 2.2); Image.fromarray((a * 255 + 0.5).astype(np.uint8)).save(f'{D}/{n}')
    elif os.path.exists(f'{O}/{n}'): shutil.copy(f'{O}/{n}', f'{D}/{n}')
    else: done.append(n + ' MISSING')
print(done, sum(os.path.getsize(f'{D}/{f}') for f in os.listdir(D)) // 1000, 'KB')
