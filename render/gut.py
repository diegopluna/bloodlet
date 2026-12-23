"""Intestines: long tubes that are packed by simulation until they press against each other."""
from lib import *

W, H = 16.0, 5.0


def pack(seed=3, tubes=7, R=0.44):
    """Ropes of beads: springs along each, repulsion between all, gravity, and a tray to lie in."""
    from scipy.spatial import cKDTree
    rng = np.random.default_rng(seed)
    P = []; ids = []
    step = R * 0.55
    for k in range(tubes):
        n = 250
        a = rng.uniform(0, 6.28); d = 0
        p = [np.array([rng.uniform(-W / 2, W / 2), rng.uniform(-H / 2, H / 2), 0.5 + k * 0.45])]
        for i in range(n - 1):
            d = d * 0.90 + rng.normal(0, 0.11); a += d
            q = p[-1] + np.array([math.cos(a) * step, math.sin(a) * step, rng.normal(0, 0.02)])
            # Turn back at the edges, which makes the loops.
            if abs(q[0]) > W / 2 + 0.4 or abs(q[1]) > H / 2 + 0.4: a += 0.42 * (1 if k % 2 else -1); d = 0; q = p[-1] + np.array([math.cos(a) * step, math.sin(a) * step, 0])
            p.append(q)
        P.append(np.array(p)); ids.append(np.full(n, k))
    X = np.concatenate(P); I = np.concatenate(ids); N = np.arange(len(X))
    r = R * (1 + 0.16 * np.sin(N * 0.13 + I * 2) + 0.07 * np.sin(N * 0.41))
    V = np.zeros_like(X)
    link = np.where(I[:-1] == I[1:])[0]
    for it in range(420):
        V *= 0.86; V[:, 2] -= 0.0045
        X = X + V; X0 = X.copy()
        for _ in range(3):
            for g, rest, stiff in ((1, step, 0.5), (4, step * 3.72, 0.10)):
                a = np.where(I[:-g] == I[g:])[0]; b = a + g
                d = X[b] - X[a]; L = np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
                c = d * (1 - rest / L) * stiff * (0.5 if g == 1 else 0.5)
                if g == 4: c *= (L < rest)
                np.add.at(X, a, c); np.add.at(X, b, -c)
            t = cKDTree(X); pr = t.query_pairs(R * 2.15, output_type='ndarray')
            far = (I[pr[:, 0]] != I[pr[:, 1]]) | (np.abs(pr[:, 0] - pr[:, 1]) > 5)
            pr = pr[far]
            d = X[pr[:, 1]] - X[pr[:, 0]]; L = np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
            need = (r[pr[:, 0]] + r[pr[:, 1]])[:, None] * 0.93
            c = d / L * np.clip(need - L, 0, None) * 0.35
            np.add.at(X, pr[:, 0], -c); np.add.at(X, pr[:, 1], c)
            X[:, 0] = np.clip(X[:, 0], -W / 2 - 1.0, W / 2 + 1.0); X[:, 1] = np.clip(X[:, 1], -H / 2 - 0.8, H / 2 + 0.8)
            X[:, 2] = np.maximum(X[:, 2], 0.0)
        V = V + (X - X0) * 0.5
        V = np.clip(V, -0.05, 0.05)
    return X, I, r


def gut_mat():
    m = Mat('gut')
    veins = m.ramp(m.cells(1.9, 'DISTANCE_TO_EDGE', vec=m.mix(0.16, m.co, m.noise(1.8, 5, out=1))), (0.0, 1.0), (0.030, 0.55), (0.075, 0.0))
    fine = m.ramp(m.cells(6.5, 'DISTANCE_TO_EDGE', vec=m.mix(0.12, m.co, m.noise(5, 5, out=1))), (0.0, 1.0), (0.05, 0.0))
    patch = m.ramp(m.noise(0.75, 5), (0.38, 0.0), (0.62, 1.0))
    bruise = m.ramp(m.noise(0.42, 4, vec=m.co), (0.50, 0.0), (0.66, 1.0))
    c = m.mix(patch, (0.60, 0.215, 0.175), (0.50, 0.115, 0.105))
    c = m.mix(m.ramp(m.noise(9, 6, 0.65), (0.45, 0.0), (0.75, 0.55)), c, (0.70, 0.36, 0.28))
    c = m.mix(m.math('MULTIPLY', bruise, 0.75), c, (0.17, 0.028, 0.055))
    c = m.mix(m.math('MULTIPLY', veins, 0.70), c, (0.19, 0.012, 0.030))
    c = m.mix(m.math('MULTIPLY', fine, m.math('MULTIPLY', patch, 0.60)), c, (0.32, 0.012, 0.014))
    from plates import wet
    c, _ = wet(m, c, film=0.85)
    flesh_shell(m, 1.0, (1.0, 0.25, 0.14), 0.16, 0.30, 1.0, 0.045)
    m.set(Base_Color=c, Roughness=m.ramp(m.noise(4, 5), (0.3, 0.22), (0.7, 0.46)))
    folds = m.noise(3.2, 7, 0.60, 0.5)
    n = m.bump(m.math('ADD', m.math('MULTIPLY', veins, 0.35), folds), 0.55, 0.055)
    n = m.bump(m.noise(26, 5, 0.6), 0.22, 0.012, n)
    m.set(Normal=n, Coat_Normal=m.bump(m.noise(2.6, 4), 0.35, 0.05))
    return m


def blood_mat(name='blood', deep=0.0):
    m = Mat(name)
    m.set(Base_Color=(0.16, 0.0018, 0.0022), Roughness=0.06, IOR=1.38, Coat_Weight=1.0, Coat_Roughness=0.02,
          Subsurface_Weight=0.6, Subsurface_Radius=(1.0, 0.06, 0.04), Subsurface_Scale=0.10)
    m.set(Normal=m.bump(m.noise(1.6, 3), 0.25, 0.05))
    return m


def build(scale, samples, name='gut'):
    sc = reset(int(W * 200), int(H * 200), scale, samples)
    X, I, r = pack()
    m = gut_mat()
    from scipy.interpolate import splprep, splev
    from scipy.ndimage import gaussian_filter1d
    rng = np.random.default_rng(5)
    for k in range(I.max() + 1):
        p = gaussian_filter1d(X[I == k], 1.6, axis=0); rr = r[I == k]
        n = len(p); t = np.linspace(0, n - 1, n * 9)
        path = np.stack([np.interp(t, np.arange(n), p[:, j]) for j in range(3)], 1)
        path = gaussian_filter1d(path, 6, axis=0)
        # Pinches where the wall gathers, the way real gut puckers.
        pinch = np.sin(t * 0.95 + 2.2 * np.sin(t * 0.21 + k)) ** 8
        rad = np.interp(t, np.arange(n), rr) * (1.03 - 0.10 * pinch + 0.025 * gaussian_filter1d(rng.standard_normal(len(t)), 5) * 3)
        tube(sc, f'g{k}', path, rad, m, 64)
    # Blood standing in the gaps.
    z = 0.18 + 0.05 * fbm((120, 380), 3, 3, 9)
    grid(sc, 'pool', W + 4, H + 4, z, blood_mat())
    camera(sc, W, 14.0, fstop=0.9, focus=13.0)
    rig(sc, 20)
    render(sc, name + '.png')


if __name__ == '__main__':
    build(float(sys.argv[1]), int(sys.argv[2]))
