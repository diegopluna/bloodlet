"""An eye in raw lids. Ball frames carry the gaze; lid frames, with a hole, carry how far it is open.
Units: the opening is 2 wide (half width 1), as in the app. usage: eye.py test|ball|lids ..."""
from lib import *
from scipy.ndimage import gaussian_filter, gaussian_filter1d
import plates as P

BR = 1.32   # radius of the ball
CZ = -BR * 0.86


def iris_mat():
    m = Mat('ball')
    # Object space, looking along +Z. Everything depends on the distance from that axis.
    sp = m.node('ShaderNodeSeparateXYZ'); m.t.links.new(m.co, sp.inputs[0])
    r = m.math('SQRT', m.math('ADD', m.math('POWER', sp.outputs[0], 2.0), m.math('POWER', sp.outputs[1], 2.0)))
    front = m.math('GREATER_THAN', sp.outputs[2], 0.0)
    ang = m.math('ARCTAN2', sp.outputs[1], sp.outputs[0])
    ca, sa = m.math('COSINE', ang), m.math('SINE', ang)
    v = m.node('ShaderNodeCombineXYZ'); m.put(v.inputs[0], ca); m.put(v.inputs[1], sa); m.put(v.inputs[2], m.math('MULTIPLY', r, 0.55))
    rays = m.noise(5.5, 8, 0.72, 0.8, vec=v.outputs[0]); rays2 = m.noise(16, 6, 0.65, 0.4, vec=v.outputs[0])
    f = m.math('ADD', m.math('MULTIPLY', rays, 0.65), m.math('MULTIPLY', rays2, 0.45))
    iris = m.ramp(f, (0.36, (0.020, 0.018, 0.014)), (0.52, (0.20, 0.18, 0.14)), (0.68, (0.58, 0.54, 0.46)))
    k = m.math('DIVIDE', r, IR)
    iris = m.mix(m.ramp(k, (0.40, 1.0), (0.62, 0.0)), iris, m.mix(rays, (0.10, 0.055, 0.018), (0.55, 0.36, 0.17)))
    iris = m.mix(m.ramp(k, (0.80, 0.0), (0.98, 0.94)), iris, (0.010, 0.010, 0.012))
    iris = m.mix(m.ramp(m.math('DIVIDE', r, 1.0), (PU - 0.012, 1.0), (PU + 0.010, 0.0)), iris, (0, 0, 0))
    vein_v = m.mix(0.22, m.co, m.noise(1.7, 7, 0.65, out=1))
    v1 = m.ramp(m.cells(1.35, 'DISTANCE_TO_EDGE', vec=vein_v), (0.0, 1.0), (0.020, 0.7), (0.050, 0.0))
    v2 = m.ramp(m.cells(3.6, 'DISTANCE_TO_EDGE', vec=vein_v), (0.0, 1.0), (0.050, 0.0))
    out = m.ramp(r, (0.50, 0.0), (1.15, 1.0))
    white = m.mix(m.ramp(r, (0.50, 0.0), (1.10, 0.90)), m.mix(m.noise(2, 4), (0.74, 0.66, 0.56), (0.68, 0.52, 0.40)), (0.50, 0.12, 0.085))
    white = m.mix(m.math('MULTIPLY', v2, m.math('MULTIPLY', out, 0.75)), white, (0.48, 0.030, 0.022))
    white = m.mix(m.math('MULTIPLY', v1, m.ramp(r, (0.46, 0.0), (0.74, 0.95))), white, (0.34, 0.010, 0.012))
    inside = m.math('MULTIPLY', m.ramp(k, (0.97, 1.0), (1.05, 0.0)), front)
    c = m.mix(inside, white, iris)
    m.set(Base_Color=c, Roughness=0.35, Subsurface_Weight=m.math('MULTIPLY', m.math('SUBTRACT', 1.0, inside), 0.75), Subsurface_Radius=(1.0, 0.35, 0.22), Subsurface_Scale=0.10,
          Coat_Weight=m.math('SUBTRACT', 1.0, inside), Coat_Roughness=0.03)
    hole = m.ramp(r, (PU - 0.004, 0.0), (PU + 0.012, 1.0))
    m.set(Specular_IOR_Level=m.math('MULTIPLY', hole, 0.5))
    m.set(Normal=m.bump(m.math('ADD', m.math('MULTIPLY', m.math('MULTIPLY', f, hole), inside), m.math('MULTIPLY', v1, 0.3)), 0.35, 0.03))
    return m


IR = 0.47; PU = 0.165


def ball(sc, gx=0.0, gy=0.0, dead=0.0):
    """White with a sunken iris, under a clear cornea that bulges."""
    n = 220
    th = np.linspace(0, math.pi, n); ph = np.linspace(0, 2 * math.pi, 2 * n, endpoint=False)
    T, F = np.meshgrid(th, ph, indexing='ij'); s = np.sin(T) * BR
    X, Y, Z = s * np.cos(F), s * np.sin(F), np.cos(T) * BR
    rr = s; flat = math.sqrt(BR ** 2 - IR ** 2)
    front = Z > 0
    dish = np.where(front & (rr < IR), flat - 0.035 - 0.05 * (1 - (rr / IR) ** 2), Z)
    dish = np.where(front & (rr < PU), dish - 0.05, dish)
    i = np.arange(n * 2 * n).reshape(n, 2 * n); j = np.roll(i, -1, 1)
    q = np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4)
    a = mesh(sc, 'white', np.stack([X, Y, dish], -1).reshape(-1, 3), q, iris_mat())
    g = Mat('cornea')
    g.set(Base_Color=(1, 1, 1), Roughness=0.0 + dead * 0.35, IOR=1.376, Transmission_Weight=1.0)
    CR = IR * 1.10; bul = 0.12
    Zc = np.where(front & (rr < CR), Z + bul * (1 - (rr / CR) ** 2) ** 1.5 + 0.004, Z + 0.004 - 0.05 * ((rr - CR) > 0) * front)
    b = mesh(sc, 'cornea', np.stack([X, Y, Zc], -1).reshape(-1, 3), q, g)
    b.visible_shadow = False
    for o in (a, b):
        o.location = (0, 0.02, CZ); o.rotation_euler = (gy, gx, 0)
    return a, b


def lid_mat(kind='muscle', sewn=False):
    m = Mat('lid')
    rim = m.attr('rim'); far = m.attr('far')
    base = {'muscle': ((0.13, 0.006, 0.007), (0.40, 0.045, 0.036), (0.60, 0.16, 0.12)), 'fat': ((0.30, 0.050, 0.022), (0.60, 0.24, 0.10), (0.80, 0.48, 0.20)),
            'gut': ((0.20, 0.022, 0.035), (0.48, 0.12, 0.11), (0.66, 0.27, 0.22)), 'rot': ((0.045, 0.040, 0.025), (0.19, 0.12, 0.070), (0.34, 0.24, 0.13)),
            'scab': ((0.025, 0.006, 0.005), (0.13, 0.026, 0.016), (0.28, 0.080, 0.040))}[kind]
    n0 = m.noise(3.2, 9, 0.70, 0.6)
    c = m.ramp(n0, (0.30, base[0]), (0.52, base[1]), (0.74, base[2]))
    v = m.ramp(m.cells(3.0, 'DISTANCE_TO_EDGE', vec=m.mix(0.25, m.co, m.noise(2.5, 6, out=1))), (0.0, 1.0), (0.05, 0.0))
    c = m.mix(m.math('MULTIPLY', v, 0.65), c, (0.12, 0.005, 0.018))
    c = m.mix(m.ramp(m.noise(2.0, 6, 0.6), (0.46, 0.0), (0.62, 0.75)), c, (0.15, 0.003, 0.005))
    c = m.mix(rim, c, (0.50, 0.050, 0.040))
    flesh_shell(m, 1.0, (1.0, 0.20, 0.12), 0.09, 0.3, 1.0, 0.05)
    m.set(Base_Color=c, Roughness=m.ramp(m.noise(5, 5), (0.3, 0.22), (0.7, 0.48)))
    h = m.math('ADD', m.noise(7, 9, 0.68, 0.4), m.math('MULTIPLY', m.cells(20, 'F1'), 0.35))
    n = m.bump(h, 0.55, 0.045); m.set(Normal=n, Coat_Normal=m.bump(m.noise(6, 6, 0.6), 0.55, 0.045))
    return m


def curves(u, o):
    """Upper and lower lid edges at `u`, for openness `o`."""
    bow = np.clip(1 - u * u, 0, None); arch = bow * (1 - 0.14 * u) * (0.70 + 0.30 * bow)
    return 0.06 * u - 0.10 * bow + 0.70 * arch * o, 0.06 * u - 0.10 * bow - 0.33 * bow * min(o, 1.1)


def lids(sc, o, kind, sewn=False):
    """One sheet stretched over the ball with a slit in it, swollen along the edges and folded behind them."""
    rows, cols = 420, 640; U = np.linspace(-1.9, 1.9, cols)
    objs = []; mat = lid_mat(kind, sewn)
    up, dn = curves(U, max(o, 0.0)); up = np.where(np.abs(U) > 1, 0.06 * U, up); dn = np.where(np.abs(U) > 1, 0.06 * U, dn)
    from scipy.ndimage import map_coordinates
    field = fbm((560, 640), 6, 6, 3)
    ss = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    for side, edge in ((1, up), (-1, dn)):
        s = np.linspace(0, 1, rows)[:, None] ** 1.35 * 1.55       # how far from the edge
        Y = edge[None] + side * s
        X = np.repeat(U[None], rows, 0)
        d2 = X ** 2 + (Y - 0.02) ** 2
        ballz = CZ + np.sqrt(np.clip((BR + 0.035) ** 2 - d2, 0.02, None))
        fall = ss((np.sqrt(d2) - 0.35) / 1.15)
        Z = ballz * (1 - fall) - 0.05 * fall
        deep = 0.42 if side > 0 else 0.34
        puff = 0.115 * np.exp(-((s - 0.10) / 0.10) ** 2) + 0.13 * np.exp(-((s - deep - 0.26) / 0.20) ** 2)
        fold = 0.12 * np.exp(-((s - deep) / 0.045) ** 2) + 0.05 * np.exp(-((s - deep * 0.62) / 0.022) ** 2)
        taper = ss((1.40 - np.abs(X)) / 0.75)
        nz = map_coordinates(field, [(Y + 1.75) / 3.5 * 559, (X + 1.9) / 3.8 * 639], order=1, mode='nearest')
        Z = Z + (puff - fold) * taper + 0.055 * nz
        inner = ss((1.02 - np.abs(X)) / 0.10)
        Z = np.maximum(Z, np.where(d2 < 1.6, CZ + np.sqrt(np.clip((BR + 0.045) ** 2 - d2, 0.0, None)), -9) )
        # The edge turns in and down to meet the ball.
        Z = Z - 0.10 * np.exp(-s / 0.022) * inner
        rim = np.exp(-(s / 0.055) ** 2) * inner
        i = np.arange(rows * cols).reshape(rows, cols)
        q = np.stack([i[1:, :-1], i[1:, 1:], i[:-1, 1:], i[:-1, :-1]], -1).reshape(-1, 4)
        if side > 0: q = q[:, ::-1]
        objs.append(mesh(sc, 'lid', np.stack([X, Y, Z], -1).reshape(-1, 3), q, mat, {'rim': rim, 'far': np.sqrt(d2)}))
        top = Z[2]
        if not sewn: objs += lashes(sc, U, edge, top, side, o)
        if side < 0: objs += tears(sc, U, edge, s[:, 0], Z, sewn)
    if sewn: objs += stitches(sc, U, up)
    return objs


def lashes(sc, U, edge, top, side, o):
    rng = np.random.default_rng(8 + side); m = Mat('lash')
    m.set(Base_Color=(0.006, 0.004, 0.004), Roughness=0.25, Coat_Weight=0.6)
    out = []; count = 74 if side > 0 else 46
    for i in range(count):
        u = -0.93 + 1.86 * (i + rng.uniform(-0.3, 0.3)) / count
        if rng.random() < 0.14: continue
        c = round(u * 11) / 11; lean = u * 0.55 + (c - u) * 2.2 + rng.normal(0, 0.06)     # wet lashes clump
        L = (0.40 if side > 0 else 0.20) * rng.uniform(0.65, 1.1) * (1 - 0.35 * u * u); t = np.linspace(0, 1, 18)
        y0 = np.interp(u, U, edge); z0 = np.interp(u, U, top) + 0.05
        x = u + lean * L * t ** 1.2; y = y0 + side * (0.02 + L * (0.35 * t + 0.65 * t ** 2) * 1.0); z = z0 + L * 0.95 * np.sin(t * 1.5)
        out.append(tube(sc, 'lash', np.stack([x, y, z], 1), 0.0105 * (1 - t * 0.88), m, 6))
    return out


def tears(sc, U, edge, s, Z, sewn):
    """Blood that wells up along the lower lid and runs down from it."""
    m = Mat('tear'); out = []; rng = np.random.default_rng(14)
    m.set(Base_Color=(0.13, 0.0012, 0.0016), Roughness=0.07, IOR=1.38, Coat_Weight=1.0, Coat_Roughness=0.015, Subsurface_Weight=0.5, Subsurface_Radius=(1, 0.05, 0.04), Subsurface_Scale=0.05)
    def lie(u, d):
        j = np.interp(u, U, np.arange(len(U))).astype(int); i = np.interp(d, s, np.arange(len(s))).astype(int); return Z[i, j]
    def run(u0, L, r, seed):
        t = np.linspace(0, 1, 110); d = 0.004 + t * L; u = u0 + 0.05 * np.sin(t * 5 + seed) * t + 0.02 * np.sin(t * 13 + seed)
        z = gaussian_filter(lie(u, d), 3); y = np.interp(u, U, edge) - d
        rad = r * (0.62 + 0.10 * np.sin(t * 17 + seed) + 0.75 * np.exp(-((t - 0.955) / 0.050) ** 2) + 0.5 * np.exp(-t / 0.03)); rad[-3:] *= (0.85, 0.55, 0.1)
        return tube(sc, 'tear', np.stack([u, y, z + rad * 0.25], 1), rad, m, 20)
    if sewn: runs = ((-0.52, 0.42, 0.018), (-0.08, 0.75, 0.024), (0.44, 0.30, 0.016))
    else: runs = ((-0.30, 1.05, 0.034), (0.16, 0.55, 0.024), (0.52, 0.80, 0.020), (-0.66, 0.35, 0.016))
    for k, (u, L, r) in enumerate(runs): out.append(run(u, L, r, k * 2.1))
    if not sewn:
        u = np.linspace(-0.97, 0.97, 200); y = np.interp(u, U, edge) + 0.004; z = lie(u, np.full(200, 0.02)) - 0.012
        out.append(tube(sc, 'brim', np.stack([u, y, z], 1), 0.020 * np.clip(1 - np.abs(u) ** 6, 0.1, 1) * (1 + 0.5 * gaussian_filter1d(rng.standard_normal(200), 5) * 2), m, 14))
    return out


def stitches(sc, U, edge):
    rng = np.random.default_rng(4); m = Mat('thread')
    m.set(Base_Color=(0.030, 0.022, 0.016), Roughness=0.5, Coat_Weight=0.5, Coat_Roughness=0.2)
    m.set(Normal=m.bump(m.noise(30, 4, stretch=(1, 1, 1)), 0.6, 0.02)); out = []
    for i in range(9):
        u = -0.82 + 1.64 * i / 8 + rng.normal(0, 0.02); lean = rng.normal(0, 0.10); r = rng.uniform(0.17, 0.25); t = np.linspace(-1, 1, 50)
        y0 = np.interp(u, U, edge); arch = np.clip(1 - np.abs(t) ** 3, 0, 1)
        x = u + lean * t; y = y0 + r * t; z = 0.10 + 0.17 * arch + 0.10 * (1 - u * u)
        for h in (-1, 1):
            a = t * 9 + (0 if h > 0 else math.pi)
            out.append(tube(sc, 'thread', np.stack([x + 0.017 * np.cos(a), y, z + 0.017 * np.sin(a)], 1), 0.021, m, 10))
    return out


def stage(w, h, scale, samples, width=3.7):
    sc = reset(w, h, scale, samples); camera(sc, width, 9.0)
    area(sc, (-1.4, 3.6, 4.2), 2.4, 330, (1.0, 0.88, 0.78), (0, 0, -0.2), 0.7)
    area(sc, (0.8, -4.0, 2.4), 3.0, 60, (0.46, 0.66, 1.0), (0, 0, 0), 0.5)
    area(sc, (-0.9, 1.5, 6.0), 0.55, 55, (1.0, 0.96, 0.92), (0, 0, 0), 0.75)
    return sc


PX = 104                      # pixels per half opening
BALL = (2.30, 1.62); LID = (3.60, 3.00)
YAW = np.linspace(-0.62, 0.62, 17); PITCH = np.linspace(-0.72, 0.42, 11)     # negative pitch looks up
OPEN = (0.0, 0.2, 0.4, 0.6, 0.76, 0.86, 0.96, 1.06, 1.18)


def size(c): return int(c[0] * PX), int(c[1] * PX)


def load(p): return np.array(__import__('PIL.Image', fromlist=['Image']).open(os.path.join(OUT, p)))


def save(a, p, **k): __import__('PIL.Image', fromlist=['Image']).fromarray(a).save(os.path.join(OUT, p), **k)


def balls(samples):
    """Every gaze, in one sheet: yaw across, pitch down. The lids only cast their shadow here."""
    w, h = size(BALL); sc = stage(w, h, 1.0, samples, BALL[0]); sc.render.use_persistent_data = True
    for o in lids(sc, 0.92, 'muscle'): o.visible_camera = False
    a, b = ball(sc); sheet = np.zeros((h * len(PITCH), w * len(YAW), 3), np.uint8); mask = np.zeros(sheet.shape[:2], np.uint8)
    xs = (np.arange(w) + 0.5 - w / 2) / PX; ys = -(np.arange(h) + 0.5 - h / 2) / PX; X, Y = np.meshgrid(xs, ys)
    d = np.stack([X, Y, np.full_like(X, -9.0)], -1); d /= np.linalg.norm(d, axis=-1, keepdims=True)
    o = np.array([0, -0.02, 9.0 - CZ]); B = (d * o).sum(-1); D = np.clip(B * B - (o @ o - BR * BR), 0, None); P3 = o + d * (-B - np.sqrt(D))[..., None]
    from mathutils import Euler
    t = time.time()
    for r, gy in enumerate(PITCH):
        for c, gx in enumerate(YAW):
            for ob in (a, b): ob.rotation_euler = (gy, gx, 0)
            sc.render.filepath = os.path.join(OUT, 'f.png'); bpy.ops.render.render(write_still=True)
            sheet[r * h:(r + 1) * h, c * w:(c + 1) * w] = load('f.png')[..., :3]
            M = np.array(Euler((gy, gx, 0)).to_matrix()); q = P3 @ M; rr = np.hypot(q[..., 0], q[..., 1])
            mask[r * h:(r + 1) * h, c * w:(c + 1) * w] = np.clip((IR * 1.045 - rr) / 0.035 + 0.5, 0, 1) * (q[..., 2] > 0) * 255
        print('pitch', r, round(time.time() - t), 's', flush=True)
    save(np.dstack([sheet, mask]), 'balls.png'); save(sheet, 'balls_look.png')


def lid_sheet(samples):
    """Openness across, kind down. The last row is the scab, sewn shut."""
    w, h = size(LID); kinds = ('muscle', 'fat', 'gut', 'rot'); sheet = np.zeros((h * 5, w * len(OPEN), 4), np.uint8)
    xs = (np.arange(w) + 0.5 - w / 2) / PX; ys = -(np.arange(h) + 0.5 - h / 2) / PX; X, Y = np.meshgrid(xs, ys)
    rag = fbm((h, w), 6, 6, 91)
    far = np.sqrt((X / 1.62) ** 2 + ((Y + 0.02) / 1.18) ** 2) + rag * 0.30
    fade = 1 - np.clip((far - 0.70) / 0.30, 0, 1); fade = fade * fade * (3 - 2 * fade)
    for r, k in enumerate(kinds + ('scab',)):
        for c, o in enumerate(OPEN if k != 'scab' else (0.0,)):
            sc = stage(w, h, 1.0, samples, LID[0]); sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'
            lids(sc, o, k, k == 'scab')
            if k != 'scab':
                for b in ball(sc): b.is_holdout = True
            sc.render.filepath = os.path.join(OUT, 'l.png'); bpy.ops.render.render(write_still=True)
            f = load('l.png'); a = f[..., 3] / 255.0
            f[..., 3] = (a * fade * 255).astype(np.uint8); sheet[r * h:(r + 1) * h, c * w:(c + 1) * w] = f
        print('lids', k, flush=True)
    save(sheet, 'lids.png')


if __name__ == '__main__':
    if sys.argv[1] == 'test':
        for i, (k, o, g) in enumerate((('muscle', 0.95, (0, 0)), ('gut', 1.15, (0.35, 0.10)), ('fat', 0.5, (-0.3, 0.0)), ('scab', 0.0, (0, 0)))):
            sc = stage(640, 500, 1.0, 48); lids(sc, o, k, k == 'scab')
            if k != 'scab': ball(sc, *g)
            render(sc, f'eye{i}.png')
    elif sys.argv[1] == 'balls': balls(int(sys.argv[2]))
    elif sys.argv[1] == 'lids': lid_sheet(int(sys.argv[2]))
