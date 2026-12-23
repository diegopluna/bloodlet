"""The five kinds of flesh as real geometry. Usage: plates.py KIND SCALE SAMPLES [flood]"""
from lib import *
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates
import gut as G

W, H = 16.0, 5.0
PAD = 1.6
RNG = np.random.default_rng


def sheet_coords(n):
    w, h = W + PAD, H + PAD
    cols = int(n * w / h); return w, h, (n, cols), np.meshgrid(np.linspace(-w / 2, w / 2, cols), np.linspace(h / 2, -h / 2, n))


def cells2(X, Y, density, seed, jitter=1.0):
    """Distance to the nearest and second nearest of scattered points, and which one is nearest."""
    from scipy.spatial import cKDTree
    rng = RNG(seed); s = 1 / math.sqrt(density)
    gx, gy = np.meshgrid(np.arange(X.min() - 2 * s, X.max() + 2 * s, s), np.arange(Y.min() - 2 * s, Y.max() + 2 * s, s))
    p = np.stack([gx.ravel(), gy.ravel()], 1) + rng.uniform(-0.5, 0.5, (gx.size, 2)) * s * jitter
    d, i = cKDTree(p).query(np.stack([X.ravel(), Y.ravel()], 1), k=2)
    return d[:, 0].reshape(X.shape), d[:, 1].reshape(X.shape), i[:, 0].reshape(X.shape), len(p)


def wet(m, base, **kw):
    """Blood lying on the surface: a film in patches, thicker in the hollows, that turns the flesh glossy."""
    a = m.ramp(m.noise(0.9, 7, 0.62, 0.6), (0.47, 0.0), (0.60, 1.0))
    hollow = m.node('ShaderNodeNewGeometry').outputs['Pointiness']
    deep = m.ramp(hollow, (0.42, 1.0), (0.50, 0.0))
    k = m.math('MAXIMUM', m.math('MULTIPLY', a, kw.get('film', 0.8)), m.math('MULTIPLY', deep, 0.9))
    c = m.mix(k, base, (0.17, 0.0035, 0.004))
    return c, k


def muscle_mat():
    m = Mat('muscle')
    seam = m.attr('seam'); fat = m.attr('fat'); shade = m.attr('tone'); fibre = m.attr('fibre')
    fine = m.noise(7.0, 8, 0.72, 0.4, stretch=(0.30, 4.2, 4.2))
    c = m.ramp(m.math('ADD', m.math('MULTIPLY', shade, 0.55), m.math('MULTIPLY', fine, 0.55)), (0.30, (0.070, 0.0022, 0.004)), (0.52, (0.27, 0.010, 0.011)), (0.72, (0.46, 0.030, 0.024)), (0.92, (0.62, 0.115, 0.080)))
    web = m.ramp(m.math('ADD', seam, m.math('MULTIPLY', m.math('SUBTRACT', m.noise(3.0, 7, 0.68), 0.5), 0.9)), (0.52, 0.0), (0.80, 0.80))
    c = m.mix(web, c, m.ramp(m.noise(9, 6, 0.7), (0.35, (0.42, 0.13, 0.095)), (0.7, (0.74, 0.47, 0.36))))
    f2 = m.ramp(m.math('ADD', fat, m.math('MULTIPLY', m.math('SUBTRACT', m.noise(5, 8, 0.72), 0.5), 1.0)), (0.50, 0.0), (0.64, 1.0))
    c = m.mix(f2, c, m.ramp(m.noise(6, 6), (0.35, (0.70, 0.40, 0.24)), (0.7, (0.86, 0.66, 0.46))))
    c, k = wet(m, c, film=0.80)
    flesh_shell(m, 0.9, (1.0, 0.16, 0.10), 0.10, 0.3, 1.0, 0.04)
    m.set(Base_Color=c, Roughness=m.ramp(m.noise(5, 5), (0.3, 0.18), (0.7, 0.40)))
    n = m.bump(m.math('ADD', fine, m.math('MULTIPLY', fibre, 0.5)), 0.60, 0.040)
    n = m.bump(m.noise(26, 5, 0.65), 0.22, 0.012, n)
    m.set(Normal=n, Coat_Normal=m.bump(m.math('ADD', m.math('MULTIPLY', fine, 0.5), m.noise(3.4, 7, 0.62, 0.5)), 0.65, 0.06))
    return m


def muscle(sc):
    """A flayed slab: bundles of fibre stretched along the grain, split apart by white connective tissue, with tears."""
    w, h, sh, (X, Y) = sheet_coords(1500)
    bend = 0.42 * np.sin(X * 0.45 + 0.6 + Y * 0.25) + 0.16 * np.sin(X * 1.15 + Y * 0.7) + 0.55 * fbm(sh, 3, 4, 61)
    U = X + 0.4 * fbm(sh, 4, 3, 62); V = Y + bend + 0.035 * fbm(sh, 26, 4, 63)
    z = np.zeros(sh); seam = np.zeros(sh); tone = np.zeros(sh); fib = np.zeros(sh)
    for stretch, dens, amp, seed, p, s in ((0.24, 3.4, 0.34, 64, 0.60, 1.0), (0.15, 34.0, 0.125, 65, 0.62, 0.42), (0.10, 330.0, 0.036, 66, 0.8, 0.0)):
        a, b, i, n = cells2(U * stretch, V, dens, seed)
        e = np.clip(1 - (a / b) ** 2.6, 0, 1); size = RNG(seed + 50).uniform(0.5, 1.2, n)[i]
        z += e ** p * amp * size; seam = np.maximum(seam, np.exp(-(e / 0.10)) * s); tone += (RNG(seed + 60).uniform(0, 1, n)[i] - 0.5) * (0.65 if s else 0.35)
        if not s: fib = e
        V = V + 0.012 * fbm(sh, 40, 3, seed + 9)
    # Tears that open along the grain, down to blood.
    t = fbm(sh, 9, 5, 67, 0.55); aa, bb, ii, nn = cells2(U * 0.20, V, 1.1, 68)
    cut = (RNG(69).random(nn)[ii] < 0.30) * np.exp(-((aa * 5.0) ** 2) ** 0.9); z -= 0.55 * np.clip(cut * (1 + t), 0, 1)
    z += 0.22 * fbm(sh, 3, 4, 70) + 0.03 * fbm(sh, 30, 5, 71)
    fat = np.clip(np.maximum(fbm(sh, 5, 6, 72, 0.6) * 2.6 - 0.85, np.where(seam > 0.55, fbm(sh, 4, 5, 73) * 2.2 + 0.05, 0)), 0, 1)
    grid(sc, 'muscle', w, h, z + fat * 0.05, muscle_mat(), {'seam': seam, 'tone': np.clip(0.5 + tone, 0, 1), 'fat': fat, 'fibre': fib})
    # Strands pulled loose across the tears.
    rng = RNG(74); g = lambda px, py: map_coordinates(z, [(h / 2 - py) / h * sh[0], (px + w / 2) / w * sh[1]], order=1, mode='nearest')
    tm = Mat('strand'); tm.set(Base_Color=tm.ramp(tm.noise(3, 4), (0.4, (0.30, 0.012, 0.012)), (0.65, (0.58, 0.20, 0.15))), Roughness=0.2, Coat_Weight=1.0, Coat_Roughness=0.04, Subsurface_Weight=0.7, Subsurface_Radius=(1, 0.2, 0.12), Subsurface_Scale=0.04)
    ys, xs = np.where(cut > 0.55)
    for k in range(210):
        q = rng.integers(len(ys)); x, y = X[ys[q], xs[q]], Y[ys[q], xs[q]]; a = rng.normal(math.pi / 2, 0.5) if rng.random() < 0.5 else rng.normal(0, 0.4); L = rng.uniform(0.25, 0.9)
        u = np.linspace(-0.5, 0.5, 40); px = x + u * L * math.cos(a) + 0.03 * np.sin(u * 7 + k); py = y + u * L * math.sin(a) + 0.02 * np.sin(u * 9 + k)
        zz = g(px, py); ends = np.linspace(zz[0], zz[-1], 40); pz = np.maximum(ends - 0.12 * (0.25 - u ** 2) * 4 * L, zz) + 0.01
        tube(sc, 'str', np.stack([px, py, pz], 1), rng.uniform(0.004, 0.015) * (0.6 + 1.6 * u ** 2 * 4 * 0.5), tm, 8)
    return np.percentile(z, 4), np.percentile(z, 99.7)


def fat_mat():
    m = Mat('fat')
    c = m.ramp(m.noise(0.8, 5), (0.30, (0.70, 0.36, 0.085)), (0.55, (0.86, 0.56, 0.19)), (0.75, (0.93, 0.72, 0.36)))
    c = m.mix(m.ramp(m.noise(5, 6, 0.65), (0.45, 0.0), (0.75, 0.5)), c, (0.95, 0.78, 0.50))
    v = m.ramp(m.cells(1.1, 'DISTANCE_TO_EDGE', vec=m.mix(0.35, m.co, m.noise(1.3, 6, out=1))), (0.0, 1.0), (0.012, 0.7), (0.034, 0.0))
    v2 = m.ramp(m.cells(3.7, 'DISTANCE_TO_EDGE', vec=m.mix(0.22, m.co, m.noise(3.0, 6, out=1))), (0.0, 1.0), (0.028, 0.0))
    gate = m.ramp(m.noise(0.7, 3), (0.42, 0.0), (0.58, 1.0))
    c = m.mix(m.math('MULTIPLY', v, m.math('MULTIPLY', gate, 0.9)), c, (0.23, 0.006, 0.010))
    c = m.mix(m.math('MULTIPLY', v2, m.math('MULTIPLY', gate, 0.65)), c, (0.42, 0.030, 0.020))
    c, k = wet(m, c, film=0.92)
    flesh_shell(m, 1.0, (1.0, 0.42, 0.12), 0.20, 0.3, 1.0, 0.05)
    m.set(Base_Color=c, Roughness=m.ramp(m.noise(4, 5), (0.3, 0.24), (0.7, 0.46)))
    n = m.bump(m.math('ADD', m.noise(3.4, 7, 0.60, 0.4), m.math('MULTIPLY', v, 0.35)), 0.32, 0.05)
    n = m.bump(m.noise(22, 5, 0.6), 0.20, 0.012, n)
    m.set(Normal=n, Coat_Normal=m.bump(m.noise(3.0, 5), 0.42, 0.05))
    return m


def fat(sc):
    """Lobes of fat: squashed balls pressed together, big ones in clusters of small ones."""
    w, h, sh, (X, Y) = sheet_coords(1500)
    wx = X + 0.30 * fbm(sh, 4, 3, 1); wy = Y + 0.30 * fbm(sh, 4, 3, 2)
    z = np.zeros(sh)
    for dens, amp, seed, p in ((1.1, 0.50, 3, 0.50), (9.0, 0.26, 4, 0.50), (60.0, 0.040, 5, 0.8)):
        a, b, i, n = cells2(wx, wy, dens, seed)
        size = RNG(seed + 50).uniform(0.45, 1.25, n)[i]
        dome = np.clip(1 - (a / b) ** 2.4, 0, 1) ** p
        z += dome * amp * size
        wx = wx + 0.028 * fbm(sh, 18, 2, seed + 9); wy = wy + 0.028 * fbm(sh, 18, 2, seed + 19)
    z += 0.30 * fbm(sh, 3, 4, 8)
    grid(sc, 'fat', w, h, z, fat_mat())
    # Vessels crossing it, and strings of torn membrane.
    rng = RNG(9); vm = Mat('vessel')
    vm.set(Base_Color=vm.ramp(vm.noise(2, 4), (0.35, (0.10, 0.003, 0.012)), (0.7, (0.30, 0.010, 0.014))), Roughness=0.2, Coat_Weight=1.0, Coat_Roughness=0.04, Subsurface_Weight=0.5, Subsurface_Radius=(1, 0.1, 0.1), Subsurface_Scale=0.05)
    def ground(px, py): return map_coordinates(z, [(h / 2 - py) / h * sh[0], (px + w / 2) / w * sh[1]], order=1, mode='nearest')
    def vessel(x, y, a, r, depth):
        n = int(rng.uniform(70, 170)); px = [x]; py = [y]
        for i in range(n):
            a += rng.normal(0, 0.13); px.append(px[-1] + math.cos(a) * 0.035); py.append(py[-1] + math.sin(a) * 0.035)
            if depth < 3 and rng.random() < 0.016: vessel(px[-1], py[-1], a + rng.choice([-1, 1]) * rng.uniform(0.4, 0.9), r * 0.62, depth + 1)
        px, py = np.array(px), np.array(py); g = gaussian_filter1d(ground(px, py), 3)
        tube(sc, 'v', np.stack([px, py, g + r * 0.35], 1), r * np.linspace(1, 0.45, n + 1), vm, 12)
    for i in range(17): vessel(rng.uniform(-W / 2, W / 2), rng.uniform(-H / 2, H / 2), rng.uniform(0, 6.28), rng.uniform(0.022, 0.050), 0)
    return np.percentile(z, 12), np.percentile(z, 99.9)


def gut(sc):
    X, I, r = G.pack(3, 9, 0.42); m = G.gut_mat(); rng = RNG(5)
    for k in range(I.max() + 1):
        p = gaussian_filter1d(X[I == k], 1.6, axis=0); rr = r[I == k]; n = len(p); t = np.linspace(0, n - 1, n * 9)
        path = gaussian_filter1d(np.stack([np.interp(t, np.arange(n), p[:, j]) for j in range(3)], 1), 6, axis=0)
        pinch = np.sin(t * 0.95 + 2.2 * np.sin(t * 0.21 + k)) ** 8
        end = np.clip(np.minimum(t, n - 1 - t) / 2.5, 0.02, 1) ** 0.5
        rad = np.interp(t, np.arange(n), rr) * (1.03 - 0.10 * pinch + 0.075 * gaussian_filter1d(rng.standard_normal(len(t)), 5)) * end
        tube(sc, f'g{k}', path, rad, m, 64)
    return 0.15, 2.25


def rot_mat():
    m = Mat('rot')
    a = m.attr('sore'); slough = m.attr('edge')
    skin = m.ramp(m.noise(1.1, 7, 0.62, 0.8), (0.28, (0.060, 0.070, 0.036)), (0.46, (0.20, 0.20, 0.095)), (0.60, (0.34, 0.29, 0.16)), (0.76, (0.16, 0.075, 0.105)))
    skin = m.mix(m.ramp(m.noise(6, 7, 0.7), (0.50, 0.0), (0.68, 0.85)), skin, (0.030, 0.034, 0.024))
    web = m.ramp(m.cells(1.6, 'DISTANCE_TO_EDGE', vec=m.mix(0.3, m.co, m.noise(1.6, 6, out=1))), (0.0, 0.85), (0.045, 0.0))
    skin = m.mix(web, skin, (0.070, 0.020, 0.055))
    raw = m.ramp(m.noise(3.2, 8, 0.68), (0.32, (0.060, 0.003, 0.004)), (0.55, (0.30, 0.012, 0.010)), (0.75, (0.46, 0.060, 0.030)))
    pus = m.ramp(m.noise(5, 5), (0.35, (0.50, 0.37, 0.13)), (0.7, (0.74, 0.64, 0.34)))
    c = m.mix(a, skin, raw); c = m.mix(slough, c, pus)
    flesh_shell(m, 0.9, (1.0, 0.35, 0.16), 0.12, 0.3, 0.9, 0.09)
    m.set(Base_Color=c, Roughness=m.mix(a, m.ramp(m.noise(3, 5), (0.35, 0.30), (0.7, 0.62)), (0.2, 0.2, 0.2)))
    n = m.bump(m.noise(6, 9, 0.70, 0.3), 0.75, 0.045); n = m.bump(m.cells(16, 'F1'), 0.16, 0.012, n)
    m.set(Normal=n, Coat_Normal=m.bump(m.noise(5, 6, 0.6), 0.5, 0.035))
    return m


def rot(sc):
    """Dead skin with sores eaten into it, and maggots in the sores."""
    w, h, sh, (X, Y) = sheet_coords(1500)
    base = 0.26 * fbm(sh, 3, 5, 21) + 0.05 * fbm(sh, 22, 5, 22)
    f = fbm(sh, 5, 7, 23, 0.55) + 0.10
    hole = 1 / (1 + np.exp(-(f - 0.17) * 34))
    lip = np.exp(-((f - 0.115) / 0.050) ** 2)
    pits = np.abs(fbm(sh, 18, 5, 24)); z = base - hole * (0.26 + 0.22 * pits) + lip * 0.11 + (1 - hole) * 0.05 * np.abs(fbm(sh, 40, 4, 25))
    blister = np.zeros(sh); rng = RNG(26)
    for i in range(130):
        x, y, r = rng.uniform(-W / 2, W / 2), rng.uniform(-H / 2, H / 2), rng.uniform(0.03, 0.13)
        blister = np.maximum(blister, r * 0.75 * np.sqrt(np.clip(1 - ((X - x) ** 2 + (Y - y) ** 2) / r ** 2, 0, 1)))
    z = z + blister * (1 - hole)
    grid(sc, 'rot', w, h, z, rot_mat(), {'sore': hole, 'edge': np.clip(np.exp(-((f - 0.125) / 0.030) ** 2) * 1.0 + (blister > 0.012) * 0.75, 0, 1)})
    mm = Mat('maggot')
    mm.set(Base_Color=mm.ramp(mm.attr('along'), (0.0, (0.50, 0.30, 0.16)), (0.08, (0.80, 0.70, 0.50)), (0.36, (0.84, 0.76, 0.58))), Roughness=0.25, Coat_Weight=1.0, Coat_Roughness=0.06, Subsurface_Weight=1.0, Subsurface_Radius=(1, 0.7, 0.4), Subsurface_Scale=0.05)
    ys, xs = np.where(hole > 0.9); n = 0
    for c in range(26):
        j = rng.integers(len(ys)); cx, cy = X[ys[j], xs[j]], Y[ys[j], xs[j]]
        for i in range(rng.integers(4, 20)):
            x, y = cx + rng.normal(0, 0.15), cy + rng.normal(0, 0.12)
            iy, ix = int(np.clip((h / 2 - y) / h * sh[0], 0, sh[0] - 1)), int(np.clip((x + w / 2) / w * sh[1], 0, sh[1] - 1))
            if hole[iy, ix] < 0.5: continue
            L = rng.uniform(0.13, 0.22); t = np.linspace(-1, 1, 40); a = rng.uniform(0, 6.28); b = rng.uniform(-0.9, 0.9)
            u = t * L / 2; v = b * L * 0.25 * (t ** 2)
            path = np.stack([x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a), np.full(40, z[iy, ix] + 0.03 + rng.uniform(0, 0.05)) + 0.02 * t * rng.uniform(-1, 1)], 1)
            rad = L * 0.135 * np.sqrt(np.clip(1 - np.abs(t) ** 3.2, 0.01, 1)) * (0.80 + 0.2 * t) * (1 + 0.07 * np.sin(t * 34))
            tube(sc, 'mag', path, rad, mm, 16); n += 1
    print('maggots', n)
    return np.percentile(z, 6), np.percentile(z, 99.5)


def scab_mat():
    m = Mat('scab')
    crack = m.attr('crack')
    c = m.ramp(m.noise(2.6, 9, 0.72), (0.28, (0.030, 0.007, 0.005)), (0.46, (0.130, 0.026, 0.014)), (0.62, (0.27, 0.075, 0.032)), (0.80, (0.46, 0.22, 0.10)))
    raw = m.ramp(m.noise(4, 7, 0.65), (0.35, (0.24, 0.004, 0.004)), (0.65, (0.62, 0.045, 0.028)))
    c = m.mix(crack, c, raw)
    flesh_shell(m, 0.35, (1.0, 0.12, 0.08), 0.08, 0.5, 0.6, 0.18)
    m.set(Base_Color=c, Roughness=m.mix(crack, m.ramp(m.noise(4, 6), (0.35, 0.42), (0.7, 0.80)), (0.12, 0.12, 0.12)), Coat_Weight=m.math('ADD', m.math('MULTIPLY', crack, 0.8), 0.15))
    n = m.bump(m.noise(7, 11, 0.76), 1.0, 0.06); n = m.bump(m.noise(38, 6, 0.7), 0.35, 0.012, n)
    m.set(Normal=n, Coat_Normal=m.bump(m.noise(5, 6), 0.4, 0.04))
    return m


def scab(sc):
    """Dried crust, broken into plates that curl at the edges over raw flesh."""
    w, h, sh, (X, Y) = sheet_coords(1500)
    wx = X + 0.30 * fbm(sh, 6, 6, 31, 0.6); wy = Y + 0.30 * fbm(sh, 6, 6, 32, 0.6)
    a, b, i, n = cells2(wx, wy, 1.7, 33)
    e = (b - a); size = RNG(34).uniform(0.0, 0.30, n)[i]; tilt = RNG(35).normal(0, 0.16, (n, 2))
    gap = 0.075 + 0.10 * np.clip(fbm(sh, 5, 4, 36) + 0.2, 0, 1)
    plate = 1 / (1 + np.exp(-(e - gap) * 60))
    curl = np.exp(-((e - gap) / 0.13)) * (e > gap) * 0.13
    a2, b2, _, _ = cells2(wx + 0.06 * fbm(sh, 30, 4, 37), wy + 0.06 * fbm(sh, 30, 4, 38), 16, 39); hair = np.exp(-((b2 - a2) / 0.014) ** 1.2) * 0.07
    rough = 0.10 * np.abs(fbm(sh, 14, 6, 40, 0.55)) + 0.10 * fbm(sh, 5, 5, 41)
    crust = 0.26 + size + rough + curl - hair + (tilt[i, 0] * np.sin(X * 1.1) + tilt[i, 1] * np.cos(Y * 1.3)) * 0.8
    z = plate * crust + (1 - plate) * (0.02 + 0.10 * fbm(sh, 26, 5, 42))
    grid(sc, 'scab', w, h, z, scab_mat(), {'crack': np.clip(1 - plate + (hair > 0.03) * 0.35, 0, 1)})
    return -0.1, 0.8


KINDS = {'muscle': muscle, 'fat': fat, 'gut': gut, 'rot': rot, 'scab': scab}


def pool(sc, z):
    """Blood standing at level `z`: clear enough to see into for a little way."""
    m = Mat('blood'); t = m.t
    m.set(Base_Color=(1, 1, 1), Roughness=0.0, IOR=1.36, Transmission_Weight=1.0, Specular_IOR_Level=0.5)
    sh = (400, 1280)
    v = m.node('ShaderNodeVolumeAbsorption'); v.inputs['Color'].default_value = (0.62, 0.0015, 0.004, 1); v.inputs['Density'].default_value = 7.5
    s = m.node('ShaderNodeVolumeScatter'); s.inputs['Color'].default_value = (0.75, 0.004, 0.010, 1); s.inputs['Density'].default_value = 0.55
    a = m.node('ShaderNodeAddShader'); t.links.new(v.outputs[0], a.inputs[0]); t.links.new(s.outputs[0], a.inputs[1]); t.links.new(a.outputs[0], m.o.inputs['Volume'])
    w, h = W + 5, H + 5
    top = z + 0.060 * fbm(sh, 5, 3, 77) + 0.022 * fbm(sh, 14, 2, 78)
    grid(sc, 'pool', w, h, top, m)
    ob = sc.objects['pool']; md = ob.modifiers.new('s', 'SOLIDIFY'); md.thickness = 6; md.offset = -1
    # Light has to reach the bottom.
    ob.visible_shadow = False


LEVELS = {}


def main(kind, scale, samples, mode='dry', w=2944, h=920):
    sc = reset(w, h, scale, samples)
    lo, hi = KINDS[kind](sc); top = hi + 0.10
    low = lo + (hi - lo) * {'muscle': 0.20, 'fat': 0.10, 'gut': 0.24, 'rot': 0.16, 'scab': 0.16}[kind]
    if mode != 'shape': pool(sc, top if mode == 'flood' else low)
    camera(sc, W, 15.0, fstop=0.0 if mode == 'shape' else 1.4, focus=15.0 - (lo * 0.35 + hi * 0.65))
    rig(sc, 20, glints=mode == 'dry')
    LEVELS[kind] = (low, top)
    return sc


def shape(kind):
    """Height and slope for every pixel, for the app's own light and rising blood. Height is 0 at the blood that is
    always there and 1 where the block is full. Drawn as light: red is height, green and blue are the slope."""
    import OpenEXR
    from PIL import Image
    sc = main(kind, 1.0, 16, 'shape'); sc.cycles.use_denoising = False; sc.cycles.max_bounces = 0
    m = bpy.data.materials.new('shape'); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
    g = t.nodes.new('ShaderNodeNewGeometry'); p = t.nodes.new('ShaderNodeSeparateXYZ'); n = t.nodes.new('ShaderNodeSeparateXYZ'); c = t.nodes.new('ShaderNodeCombineXYZ')
    e = t.nodes.new('ShaderNodeEmission'); o = t.nodes.new('ShaderNodeOutputMaterial'); L = t.links.new
    L(g.outputs['Position'], p.inputs[0]); L(g.outputs['Normal'], n.inputs[0]); up = t.nodes.new('ShaderNodeVectorMath'); up.operation = 'ADD'; up.inputs[1].default_value = (4, 4, 4)
    L(p.outputs[2], c.inputs[0]); L(n.outputs[0], c.inputs[1]); L(n.outputs[1], c.inputs[2]); L(c.outputs[0], up.inputs[0]); L(up.outputs[0], e.inputs[0]); L(e.outputs[0], o.inputs[0])
    for ob in sc.objects:
        if ob.type == 'MESH': ob.data.materials[0] = m
        elif ob.type == 'LIGHT': ob.hide_render = True
    sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0
    f = sc.render.image_settings; f.file_format = 'OPEN_EXR'; f.color_depth = '32'
    path = os.path.join(OUT, kind + '_shape.exr'); sc.render.filepath = path; bpy.ops.render.render(write_still=True)
    a = np.array(OpenEXR.File(path).channels()['RGB'].pixels)[..., :3] - 4.0
    low, top = LEVELS[kind]; f = np.clip((a[..., 0] - low) / (top - low), 0, 1)
    out = np.stack([f * 255, a[..., 1] * 127 + 128, a[..., 2] * 127 + 128], -1)
    Image.fromarray(np.clip(np.nan_to_num(out), 0, 255).astype(np.uint8)).save(os.path.join(OUT, kind + '_shape.png'))
    print(kind, 'height', f.min(), f.max(), round(f.mean(), 3), 'slope', a[..., 1].std(), a[..., 2].std(), flush=True)


if __name__ == '__main__':
    kind, scale, samples = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]); mode = (sys.argv + ['dry'])[4]
    if mode == 'shape': shape(kind)
    else: render(main(kind, scale, samples, mode), f'{kind}{"_flood" if mode == "flood" else ""}{"" if scale == 1 else "_draft"}.png')
