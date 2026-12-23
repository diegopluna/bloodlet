"""The app icon: one eye in raw lids, with blood pouring over it from the top edge.
usage: icon.py [SIZE] [SAMPLES]     writes out/icon.png, the finished 1024 pixel icon"""
from eye import *
import drip as D
from PIL import Image, ImageFilter

WIDE = 2.95      # how much of the scene the tile shows; the eye's opening is 2


def tint(ob, color, gain):
    """Colours the iris and leaves the white alone."""
    m = Mat.__new__(Mat); m.m = ob.data.materials[0]; m.t = m.m.node_tree
    m.b = m.t.nodes['Principled BSDF']; m.o = m.t.nodes['Material Output']; m.co = m.node('ShaderNodeTexCoord').outputs['Object']
    sp = m.node('ShaderNodeSeparateXYZ'); m.t.links.new(m.co, sp.inputs[0])
    r = m.math('SQRT', m.math('ADD', m.math('POWER', sp.outputs[0], 2.0), m.math('POWER', sp.outputs[1], 2.0)))
    k = m.math('MULTIPLY', m.ramp(r, (IR * 0.96, 1.0), (IR * 1.02, 0.0)), m.math('GREATER_THAN', sp.outputs[2], 0.0))
    old = m.b.inputs['Base Color'].links[0].from_socket
    n = m.node('ShaderNodeVectorMath', operation='MULTIPLY'); m.put(n.inputs[0], old); n.inputs[1].default_value = [c * gain for c in color]
    m.set(Base_Color=m.mix(k, old, n.outputs[0]))


def curtain(sc, px=260):
    """A sheet of blood over the top edge, running down in thick drops."""
    w, h = 3.6, 3.6; W = int(w * px); Y, X = np.mgrid[0:W, 0:W]; X = (X + 0.5) / px - w / 2; Y = h / 2 - (Y + 0.5) / px
    top = WIDE / 2; wave = 0.05 * np.sin(X * 3.1 + 0.5) + 0.03 * np.sin(X * 7.3 + 2)
    d = Y - (top - 0.20 + wave)
    # Where, how wide, how far down.
    for x, r, L in ((-1.27, 0.060, 0.62), (-0.98, 0.105, 1.18), (-0.66, 0.050, 0.40), (-0.30, 0.075, 0.62), (0.10, 0.048, 0.36), (0.46, 0.120, 0.92), (0.80, 0.055, 0.50), (1.10, 0.095, 1.62), (1.36, 0.050, 0.55)):
        end = top - 0.2 - L; yy = np.maximum(Y, end); near = np.clip(1 - (yy - end) / (r * 4.6), 0, 1)
        th = r * (0.52 + 0.05 * np.sin(yy * 9 + x * 5) + 0.60 * near ** 2)
        e = th - np.hypot(X - x - 0.012 * np.sin(yy * 6 + x * 7), Y - yy); k = 0.20; m = np.clip(k - np.abs(d - e), 0, None) / k
        d = np.maximum(d, e) + m * m * k * 0.25
    ob = D.liquid(sc, d, px, D.blood(dark=2.2), 0.13, 2.0, 0.42)
    # A back, so light can't leak in along the edges.
    me = ob.data; n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    q = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', q); q = q.reshape(-1, 4)
    q = q[(co[q, 2] > 0.455).all(1)]      # the thin lip around the shape catches light and looks like skin
    back = co.copy(); back[:, 2] = 0.42 - (co[:, 2] - 0.42) * 0.5; mat = Mat.__new__(Mat); mat.m = me.materials[0]
    e = np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 3]], q[:, [3, 0]]]); key = np.sort(e, 1); u, ix, cnt = np.unique(key, axis=0, return_index=True, return_counts=True)
    rim = e[ix[cnt == 1]]; wall = np.stack([rim[:, 1], rim[:, 0], rim[:, 0] + n, rim[:, 1] + n], 1)
    bpy.data.objects.remove(ob); return mesh(sc, 'curtain', np.concatenate([co, back]), np.concatenate([q, q[:, ::-1] + n, wall]), mat)


def tile(art, size=1024, side=824):
    """Cuts the picture to the shape macOS icons have, with a lip of light and a shadow."""
    s = 2; n = side * s; a = np.abs(np.arange(n) + 0.5 - n / 2); X, Y = np.meshgrid(a, a)
    R = n * 0.275; p = 2.55; qx, qy = np.clip(X - (n / 2 - R), 0, None), np.clip(Y - (n / 2 - R), 0, None)
    px = np.where((qx > 0) & (qy > 0), R - (qx ** p + qy ** p) ** (1 / p), n / 2 - np.maximum(X, Y))      # about how far inside the edge
    mask = np.clip(px + 0.5, 0, 1); f = np.asarray(art.resize((n, n), Image.LANCZOS), float) / 255
    f = f * f * (3 - 2 * f) * 0.45 + f * 0.55; g = f.mean(-1, keepdims=True); f = (g + (f - g) * 1.12).clip(0, 1)
    dark = np.exp(-px.clip(0) / (20 * s)); f = f * (1 - 0.62 * dark[..., None])
    yy = np.linspace(1, 0, n)[:, None]; lip = np.exp(-((px - 2.0 * s) / (1.6 * s)) ** 2) * (0.10 + 0.50 * yy ** 2)
    f = 1 - (1 - f) * (1 - lip[..., None] * np.array([1.0, 0.62, 0.56]))
    t = Image.fromarray((np.dstack([f.clip(0, 1), mask]) * 255).round().astype(np.uint8)).resize((side, side), Image.LANCZOS)
    o = (size - side) // 2; out = Image.new('RGBA', (size, size)); sh = Image.new('RGBA', (size, size))
    sh.paste((0, 0, 0, 120), (o, o + 12), t.getchannel('A')); out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14))); out.alpha_composite(t, (o, o)); return out


if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1648; samples = int(sys.argv[2]) if len(sys.argv) > 2 else 400
    sc = reset(n, n, 1.0, samples); camera(sc, WIDE, 9.0); sc.view_settings.exposure = 0.38
    area(sc, (-1.4, 3.6, 4.2), 2.4, 400, (1.0, 0.88, 0.78), (0, 0, -0.2), 0.7)
    area(sc, (0.8, -4.0, 2.4), 3.0, 75, (0.46, 0.66, 1.0), (0, 0, 0), 0.5)
    area(sc, (0, -1.5, 7.0), 4.0, 70, (1.0, 0.72, 0.62)).visible_glossy = False
    area(sc, (-1.6, 2.1, 6.0), 0.9, 90, (1.0, 0.97, 0.94), (0, 0, 0), 0.9).data.shape = 'DISK'
    lids(sc, 1.22, 'muscle'); a, b = ball(sc, 0.0, 0.02); tint(a, (1.0, 0.50, 0.035), 1.9); curtain(sc)
    render(sc, 'icon_raw.png')
    tile(Image.open(os.path.join(OUT, 'icon_raw.png')).convert('RGB')).save(os.path.join(OUT, 'icon.png'))
