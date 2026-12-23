"""Blood hanging from the top edge, splats, gobs and the title: thick liquid shapes grown from a distance field."""
from lib import *
from scipy.ndimage import gaussian_filter, distance_transform_edt


def blood(name='blood', dark=1.0):
    m = Mat(name)
    c = m.mix(m.ramp(m.noise(1.3, 5), (0.4, 0.0), (0.65, 1.0)), (0.150 * dark, 0.0012, 0.0020), (0.055 * dark, 0.0008, 0.0014))
    m.set(Base_Color=c, Roughness=0.08, IOR=1.38, Coat_Weight=1.0, Coat_Roughness=0.015, Subsurface_Weight=0.65, Subsurface_Radius=(1.0, 0.05, 0.035), Subsurface_Scale=0.07)
    n = m.bump(m.noise(3.0, 4, 0.5), 0.22, 0.05); m.set(Normal=n, Coat_Normal=m.bump(m.noise(2.2, 3), 0.18, 0.05))
    return m


def liquid(sc, d, px, mat, fat=0.10, soft=1.2, z0=0.0):
    """`d` is how deep inside the shape each point is, in units (negative outside); `px` is points per unit."""
    rows, cols = d.shape
    k = np.clip(d / fat, 0, 1); z = fat * np.sqrt(np.clip(1 - (1 - k) ** 2, 0, 1)) + np.clip(d - fat, 0, None) * 0.10
    z = gaussian_filter(z, soft)
    x = (np.arange(cols) + 0.5 - cols / 2) / px; y = -(np.arange(rows) + 0.5 - rows / 2) / px; X, Y = np.meshgrid(x, y)
    i = np.arange(rows * cols).reshape(rows, cols)
    q = np.stack([i[1:, :-1], i[1:, 1:], i[:-1, 1:], i[:-1, :-1]], -1).reshape(-1, 4)
    keep = (d.ravel()[q] > -0.6 / px).all(1); q = q[keep]
    used, inv = np.unique(q, return_inverse=True); co = np.stack([X, Y, z + z0], -1).reshape(-1, 3)[used]
    return mesh(sc, 'liquid', co, inv.reshape(-1, 4), mat)


def lamps(sc, w):
    area(sc, (-w * 0.10, 5.0, 4.6), w * 1.3, 95 * w, (1.0, 0.88, 0.78), (0, 0, 0), 0.8)
    area(sc, (0, -5.0, 2.6), w * 1.2, 26 * w, (0.46, 0.66, 1.0), (0, 0, 0), 0.4)
    n = max(1, int(w / 1.5))
    for i in range(n):
        x = (i + 0.5) / n * w - w / 2; area(sc, (x - 0.8, 2.2, 6.0), 0.42, 40, (1, 0.96, 0.92), (x, 0, 0), 0.7)


def drips():
    """1 unit is 100 points. Writes the strip and a table of where each run is."""
    w, h, px = 18.0, 1.60, 200; W, H = int(w * px), int(h * px); rng = np.random.default_rng(12)
    ss = 1; Y, X = np.mgrid[0:H, 0:W]; X = (X + 0.5) / px; Y = (Y + 0.5) / px
    n1 = np.interp(np.arange(W), np.arange(0, W, 40), rng.standard_normal(len(np.arange(0, W, 40)))); n1 = gaussian_filter(n1, 24)
    d = 0.062 + 0.030 * n1[None] - Y
    table = []; x = 0.97      # clear of the window buttons
    while x < w - 0.05:
        big = rng.random(); r = 0.011 + big ** 3 * 0.058; L = min(0.16 + rng.random() ** 1.6 * 0.80 + big * 0.42, h - 0.10 - r)
        table.append((x * 100, r * 100, L * 100))
        c0, c1 = int(max(0, (x - 0.35) * px)), int(min(W, (x + 0.35) * px)); xx = X[:, c0:c1]; yy = Y[:, c0:c1]
        up = np.minimum(yy, L); wob = 0.006 * np.sin(yy * 9 + x * 7); near = np.clip(1 - (L - up) / (r * 4.2 + 0.03), 0, 1)
        th = r * (0.44 + 0.07 * np.sin(yy * 21 + x * 5) + 0.62 * near ** 2)
        e = th - np.hypot(xx - x - wob, yy - up); a = d[:, c0:c1]; k = 0.085; mm = np.clip(k - np.abs(a - e), 0, None) / k
        d[:, c0:c1] = np.maximum(a, e) + mm * mm * k * 0.25; x += 0.08 + rng.random() ** 1.5 * 0.42 + r
    sc = reset(W, H, 1.0, 160); sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'; camera(sc, w, 14.0); lamps(sc, w)
    liquid(sc, d, px, blood(), 0.075, 1.0); render(sc, 'drips.png')
    open(os.path.join(OUT, 'drips.txt'), 'w').write('\n'.join('%d %d %d' % tuple(round(v * 100) for v in t) for t in table)); print(len(table), 'drips')


def splats(n=8, s=256):
    """Splashes as they look on glass: a thick rim, rays and flecks."""
    from PIL import Image
    out = np.zeros((s, s * n, 4), np.uint8)
    for k in range(n):
        rng = np.random.default_rng(40 + k); Y, X = np.mgrid[0:s, 0:s]; X = (X + 0.5) / s * 2 - 1; Y = 1 - (Y + 0.5) / s * 2
        d = np.full((s, s), -9.0)
        def add(x, y, r):
            nonlocal d
            e = r - np.hypot(X - x, Y - y); kk = 0.10; m = np.clip(kk - np.abs(d - e), 0, None) / kk; d = np.maximum(d, e) + m * m * kk * 0.25
        for i in range(9): a = rng.uniform(0, 6.28); q = rng.uniform(0, 0.20); add(q * math.cos(a), q * math.sin(a), rng.uniform(0.12, 0.27))
        for i in range(rng.integers(14, 26)):
            a = rng.uniform(0, 6.28); L = rng.uniform(0.35, 0.92); r0 = rng.uniform(0.015, 0.045); steps = int(L * 60)
            stop = rng.uniform(0.5, 0.95)
            for t in np.linspace(0.2, 1, steps):
                if t < stop: add(L * t * math.cos(a), L * t * math.sin(a), r0 * (1.25 - t))
            add(L * math.cos(a), L * math.sin(a), r0 * rng.uniform(0.9, 1.7))
        for i in range(26): a = rng.uniform(0, 6.28); q = rng.uniform(0.45, 0.94); add(q * math.cos(a), q * math.sin(a), rng.uniform(0.008, 0.026))
        sc = reset(s, s, 1.0, 96); sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'; camera(sc, 2.0, 8.0); lamps(sc, 2.0)
        liquid(sc, d, s / 2, blood(), 0.085, 1.2); render(sc, 's.png'); out[:, k * s:(k + 1) * s] = np.array(Image.open(os.path.join(OUT, 's.png')))
    Image.fromarray(out).save(os.path.join(OUT, 'splats.png'))


def gobs(n=24, s=96):
    """Drops, strings and torn scraps in mid-air. The first half is liquid, the second half is meat."""
    from PIL import Image
    from skimage.measure import marching_cubes
    import plates as P
    out = np.zeros((s, s * n, 4), np.uint8); g = 72; ax = np.linspace(-1, 1, g); X, Y, Z = np.meshgrid(ax, ax, ax, indexing='ij')
    for k in range(n):
        rng = np.random.default_rng(90 + k); meat = k >= n // 2; f = np.zeros((g,) * 3)
        def add(p, r): 
            nonlocal f
            f = f + np.exp(-(((X - p[0]) ** 2 + (Y - p[1]) ** 2 + (Z - p[2]) ** 2) / (r * r)) * 1.4)
        a = rng.uniform(-0.4, 0.4); m = rng.integers(3, 8); L = rng.uniform(0.15, 0.62)
        for i in range(m):
            t = (i / (m - 1) - 0.5) * 2; add((t * L * math.cos(a) + rng.normal(0, 0.05), t * L * math.sin(a) + rng.normal(0, 0.07), rng.normal(0, 0.05)), rng.uniform(0.13, 0.30) * (1 if meat else 1 - 0.45 * abs(t)))
        if not meat:
            for i in range(rng.integers(0, 4)): add(rng.uniform(-0.75, 0.75, 3) * (1, 0.8, 0.3), rng.uniform(0.045, 0.09))
        else:
            q = rng.uniform(4, 7, 3); f = f + 0.16 * np.sin(X * q[0] * 2 + k) * np.sin(Y * q[1] * 2.6 + 1) * np.sin(Z * q[2] * 2 + 2) * (f > 0.1) + 0.05 * np.sin(Y * 38 + 4 * np.sin(X * 4)) * (f > 0.1)
        v, t, _, _ = marching_cubes(f, 0.5); v = v / (g - 1) * 2 - 1
        sc = reset(s, s, 1.0, 96); sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'; camera(sc, 2.0, 8.0); lamps(sc, 2.0)
        if meat:
            mt = Mat('scrap'); fb = mt.noise(3.0, 7, 0.7, 0.4, stretch=(0.7, 5, 5))
            c = mt.ramp(fb, (0.32, (0.09, 0.003, 0.004)), (0.52, (0.33, 0.016, 0.014)), (0.70, (0.58, 0.12, 0.08)), (0.80, (0.80, 0.52, 0.32))); c, _ = P.wet(mt, c, film=0.8)
            flesh_shell(mt, 0.9, (1, 0.16, 0.1), 0.10, 0.2, 1.0, 0.04); mt.set(Base_Color=c, Normal=mt.bump(fb, 0.6, 0.06))
        else: mt = blood()
        mesh(sc, 'gob', v[:, [0, 1, 2]], t[:, ::-1], mt); sc.render.filepath = os.path.join(OUT, 'g.png'); bpy.ops.render.render(write_still=True)
        out[:, k * s:(k + 1) * s] = np.array(Image.open(os.path.join(OUT, 'g.png')))
    Image.fromarray(out).save(os.path.join(OUT, 'gobs.png')); print('gobs')


def title():
    """The name, written in blood that is still running."""
    from PIL import Image, ImageDraw, ImageFont
    w, h, px = 2.0, 0.86, 600; W, H = int(w * px), int(h * px)
    im = Image.new('L', (W, H)); f = ImageFont.truetype('/System/Library/Fonts/Supplemental/Luminari.ttf', 270)
    dr = ImageDraw.Draw(im); b = dr.textbbox((0, 0), 'Bloodlet', font=f); dr.text(((W - b[2] - b[0]) / 2, 40 - b[1] + 30), 'Bloodlet', font=f, fill=255); base = 40 + 30 + b[3] - b[1]
    a = np.array(im) > 128; d = (distance_transform_edt(a) - distance_transform_edt(~a)) / px + 0.004
    rng = np.random.default_rng(6); Y, X = np.mgrid[0:H, 0:W]; X = (X + 0.5) / px; Y = (Y + 0.5) / px
    cols = [c for c in range(30, W - 30) if a[int(base - 26):int(base - 4), c].any()]
    for i in range(15):
        c = cols[rng.integers(len(cols))]; x = c / px; y0 = np.where(a[:, c])[0].max() / px - 0.02; r = rng.uniform(0.0065, 0.0135); L = rng.uniform(0.04, 0.30)
        up = np.clip(Y, y0, y0 + L); near = np.clip(1 - (y0 + L - up) / (r * 5), 0, 1); e = r * (0.6 + 0.75 * near ** 2) - np.hypot(X - x, Y - up); k = 0.022; m = np.clip(k - np.abs(d - e), 0, None) / k; d = np.maximum(d, e) + m * m * k * 0.25
    sc = reset(W, H, 0.5, 200); sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'; camera(sc, w, 8.0); lamps(sc, 2.4)
    liquid(sc, d, px, blood(dark=2.6), 0.030, 1.6); render(sc, 'title.png'); print('ink box', b, 'base', base / px)


def smear():
    """Blood dragged along by a hand: four fingers of it, heavy at the left and running dry."""
    w, h, px = 15.0, 0.46, 200; W, H = int(w * px), int(h * px); rng = np.random.default_rng(31); Y, X = np.mgrid[0:H, 0:W]; u = X / W; v = Y / H
    def streak(ny, nx, seed, blur):
        g = np.random.default_rng(seed).standard_normal((ny, nx)); from scipy.ndimage import zoom
        return gaussian_filter(zoom(g, (H / ny, W / nx), order=1)[:H, :W], blur)
    sway = streak(3, 9, 1, (6, 90)) * 0.05
    vv = v + sway; hair = streak(46, 16, 2, (0.8, 60)); wide = streak(10, 9, 3, (3, 100)); dry = streak(30, 120, 4, (1.0, 14))
    finger = 0.5 + 0.5 * np.cos((vv * 4 - 0.5) * 2 * np.pi)
    d = 0.030 + 0.020 * finger + 0.026 * wide + 0.022 * hair - 0.050 * u ** 1.3 + 0.014 * dry * (0.3 + u)
    edge = np.minimum(vv - 0.03, 0.97 - vv) * h; d = np.minimum(d, edge * 0.8 + 0.010 * hair)
    sc = reset(W, H, 1.0, 128); sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'; camera(sc, w, 14.0); lamps(sc, w)
    liquid(sc, d, px, blood(dark=1.3), 0.030, 0.8); render(sc, 'smear.png')


if __name__ == '__main__':
    for n in sys.argv[1:]: globals()[n]()
