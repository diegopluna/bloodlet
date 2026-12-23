"""The background of the Mac disk image: blood running down over skin, and an arrow drawn in it. usage: dmg.py OUTDIR"""
from lib import *
import drip as D
from PIL import Image, ImageFilter
from scipy.ndimage import distance_transform_edt, gaussian_filter
ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'art')
w, h = 640, 420       # points


def arrow(px=400):
    """A finger-painted arrow, 1.5 by 0.7 units, with a few runs."""
    W, H = int(1.5 * px), int(0.9 * px); Y, X = np.mgrid[0:H, 0:W]; X = X / px; Y = Y / px
    d = np.full((H, W), -9.0); rng = np.random.default_rng(3)
    def add(x, y, r, k=0.05):
        nonlocal d
        e = r - np.hypot(X - x, Y - y); m = np.clip(k - np.abs(d - e), 0, None) / k; d = np.maximum(d, e) + m * m * k * 0.25
    for t in np.linspace(0, 1, 70): add(0.13 + 1.18 * t, 0.36 + 0.035 * math.sin(t * 5), 0.058 + 0.012 * math.sin(t * 17) + 0.02 * (1 - t))
    for s in (-1, 1):
        for t in np.linspace(0, 1, 40): add(1.33 - 0.30 * t, 0.355 + s * 0.24 * t, 0.056 - 0.012 * t)
    for x, L, r in ((0.26, 0.26, 0.022), (0.58, 0.40, 0.028), (0.80, 0.18, 0.018)):
        for t in np.linspace(0, 1, 50): add(x, 0.40 + L * t, r * (0.62 + 0.6 * max(0, t - 0.8) / 0.2), 0.03)
    sc = reset(W, H, 1.0, 200); sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'; camera(sc, 1.5, 8.0); D.lamps(sc, 1.6)
    D.liquid(sc, d, px, D.blood(dark=6.5), 0.055, 1.6); render(sc, 'arrow.png'); return Image.open(os.path.join(OUT, 'arrow.png'))


def backdrop(ar):
    s = 2; W, H = w * s, h * s
    skin = Image.open(os.path.join(ART, 'fat.jpg')).convert('RGB').crop((300, 40, 300 + 1280, 40 + 840)).resize((W, H), Image.LANCZOS)
    f = np.asarray(skin.filter(ImageFilter.GaussianBlur(5)), float) / 255; g = f.mean(-1, keepdims=True); f = g + (f - g) * 0.55
    f = 0.53 + (f / f.mean() * 0.5 - 0.5) * 0.42 * np.array([1, 1, 1]); f = f * np.array([1.12, 0.93, 0.86])      # mid-tone, so black and white labels both read
    y, x = np.mgrid[-1:1:H * 1j, -1:1:W * 1j]; f = f * (1 - 0.42 * np.clip(np.hypot(x * 0.9, y) - 0.55, 0, 1))[..., None]
    b = Image.fromarray((f.clip(0, 1) * 255).astype(np.uint8)).convert('RGBA')
    def lay(im, at, blur=7, dark=130):
        sh = Image.new('RGBA', b.size); sh.paste((20, 0, 0, dark), (at[0] + 4, at[1] + 9), im.getchannel('A')); b.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))
        t = Image.new('RGBA', b.size); t.paste(im, at); b.alpha_composite(t)
    dr = Image.open(os.path.join(ART, 'drips.png')).convert('RGBA'); lay(dr.crop((900, 0, 900 + W, 320)), (0, 0))
    ar = ar.resize((300, 180), Image.LANCZOS); lay(ar, (W // 2 - 150, 205 * s - 72)); return b.convert('RGB')


if __name__ == '__main__':
    b = backdrop(arrow()); b.save(os.path.join(sys.argv[1], 'dmg@2x.png')); b.resize((w, h), Image.LANCZOS).save(os.path.join(sys.argv[1], 'dmg.png'))
