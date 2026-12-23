"""Shared set-up for the path-traced plates. One unit is 100 points in the app's window."""
import bpy, numpy as np, math, sys, os, time
from mathutils import Vector

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
os.makedirs(OUT, exist_ok=True)


def reset(w, h, scale=1.0, samples=128):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'METAL'
    p.get_devices()
    for d in p.devices: d.use = d.type == 'METAL'
    sc.cycles.device = 'GPU'
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    sc.cycles.max_bounces = 10
    sc.cycles.transmission_bounces = 8
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.sample_clamp_indirect = 4.0
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = int(100 * scale)
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Punchy'
    sc.view_settings.exposure = 0.0
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    w_ = bpy.data.worlds.new('w'); sc.world = w_
    w_.use_nodes = True
    w_.node_tree.nodes['Background'].inputs[0].default_value = (0.010, 0.008, 0.010, 1)
    return sc


def camera(sc, width, height=12.0, lens=None, fstop=0.0, focus=None):
    """Looks straight down; `width` units fill the picture. A real lens, so relief gets true parallax."""
    cam = bpy.data.cameras.new('c'); ob = bpy.data.objects.new('c', cam)
    sc.collection.objects.link(ob); sc.camera = ob
    ob.location = (0, 0, height)
    cam.type = 'PERSP'
    cam.sensor_width = 36
    cam.lens = 36 * height / width
    if fstop:
        cam.dof.use_dof = True
        cam.dof.focus_distance = focus or height
        cam.dof.aperture_fstop = fstop
    return ob


def area(sc, loc, size, power, color, target=(0, 0, 0), size_y=None):
    l = bpy.data.lights.new('l', 'AREA'); ob = bpy.data.objects.new('l', l)
    sc.collection.objects.link(ob)
    l.energy = power; l.color = color; l.size = size
    if size_y: l.shape = 'RECTANGLE'; l.size_y = size_y
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return ob


def rig(sc, w=20.0, k=1.0, glints=True):
    """A dark operating room: a long warm key raking in from the top, hard little lamps for the wet glints, a cold rim
    from below and a red bounce. The long lights keep it even from end to end, so any crop of a plate is well lit."""
    area(sc, (-3, 9.0, 6.6), w * 1.25, 3600 * k, (1.0, 0.87, 0.76), (0, -0.4, 0), 1.0)
    area(sc, (2, -9.5, 3.6), w * 1.2, 620 * k, (0.46, 0.66, 1.0), (0, 0.5, 0), 0.6)
    area(sc, (0, -7.0, 6.0), w, 200 * k, (1.0, 0.20, 0.12), (0, 0, 0), 2.0)
    for x in (-9.5, -5.7, -1.9, 1.9, 5.7, 9.5):
        area(sc, (x - 1.0, 7.6, 12.0), 0.95, 520 * k, (1.0, 0.95, 0.90), (x, 0, 0), 0.6).visible_glossy = glints


class Mat:
    """A tiny helper to write node graphs in a few lines."""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True
        s.t = s.m.node_tree
        s.b = s.t.nodes['Principled BSDF']; s.o = s.t.nodes['Material Output']
        s.co = s.node('ShaderNodeTexCoord').outputs['Object']

    def node(s, kind, **kw):
        n = s.t.nodes.new(kind)
        for k, v in kw.items(): setattr(n, k, v)
        return n

    def put(s, sock, v):
        if hasattr(v, 'links'): s.t.links.new(v, sock)
        elif isinstance(v, (tuple, list)) and len(v) == 3 and sock.type == 'RGBA': sock.default_value = (*v, 1)
        else: sock.default_value = v

    def set(s, **kw):
        for k, v in kw.items(): s.put(s.b.inputs[k.replace('_', ' ')], v)

    def math(s, op, a, b=0.0, clamp=False):
        n = s.node('ShaderNodeMath', operation=op, use_clamp=clamp)
        s.put(n.inputs[0], a); s.put(n.inputs[1], b); return n.outputs[0]

    def noise(s, scale, detail=6.0, rough=0.55, dist=0.0, vec=None, stretch=None, kind='FBM', out=0):
        v = vec or s.co
        if stretch:
            m = s.node('ShaderNodeMapping'); s.put(m.inputs['Vector'], v); m.inputs['Scale'].default_value = stretch; v = m.outputs[0]
        n = s.node('ShaderNodeTexNoise', noise_type=kind)
        s.put(n.inputs['Vector'], v)
        n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = rough; n.inputs['Distortion'].default_value = dist
        return n.outputs[out]

    def cells(s, scale, feature='F1', vec=None, rnd=1.0, out='Distance'):
        n = s.node('ShaderNodeTexVoronoi', feature=feature)
        s.put(n.inputs['Vector'], vec or s.co)
        n.inputs['Scale'].default_value = scale; n.inputs['Randomness'].default_value = rnd
        return n.outputs[out]

    def ramp(s, fac, *stops):
        n = s.node('ShaderNodeValToRGB'); s.put(n.inputs[0], fac)
        e = n.color_ramp.elements
        while len(e) < len(stops): e.new(0.5)
        for el, (p, c) in zip(e, stops):
            el.position = p; el.color = (*c, 1) if isinstance(c, (tuple, list)) else (c, c, c, 1)
        return n.outputs[0]

    def mix(s, fac, a, b, mode='MIX'):
        n = s.node('ShaderNodeMix', data_type='RGBA', blend_type=mode)
        s.put(n.inputs[0], fac); s.put(n.inputs[6], a); s.put(n.inputs[7], b); return n.outputs[2]

    def bump(s, h, strength=0.5, dist=0.02, normal=None):
        n = s.node('ShaderNodeBump'); s.put(n.inputs['Height'], h)
        n.inputs['Strength'].default_value = strength; n.inputs['Distance'].default_value = dist
        if normal: s.put(n.inputs['Normal'], normal)
        return n.outputs[0]

    def attr(s, name):
        n = s.node('ShaderNodeAttribute'); n.attribute_name = name; return n.outputs['Fac']

    def displace(s, h, scale=0.1, mid=0.5):
        n = s.node('ShaderNodeDisplacement'); s.put(n.inputs['Height'], h)
        n.inputs['Scale'].default_value = scale; n.inputs['Midlevel'].default_value = mid
        s.t.links.new(n.outputs[0], s.o.inputs['Displacement'])
        s.m.displacement_method = 'BOTH'


def flesh_shell(m, weight=1.0, radius=(1.0, 0.22, 0.12), scale=0.12, rough=0.28, coat=1.0, coat_rough=0.05, ior=1.4):
    m.set(Subsurface_Weight=weight, Subsurface_Radius=radius, Subsurface_Scale=scale, Roughness=rough, IOR=ior,
          Coat_Weight=coat, Coat_Roughness=coat_rough, Coat_IOR=1.45)


def grid(sc, name, w, h, z, mat, attrs=None):
    """A sheet from a height array `z[rows][cols]`, row 0 at the top."""
    rows, cols = z.shape
    x = np.linspace(-w / 2, w / 2, cols); y = np.linspace(h / 2, -h / 2, rows)
    X, Y = np.meshgrid(x, y)
    co = np.stack([X, Y, z], -1).reshape(-1, 3).astype(np.float32)
    i = np.arange(rows * cols).reshape(rows, cols)
    q = np.stack([i[1:, :-1], i[1:, 1:], i[:-1, 1:], i[:-1, :-1]], -1).reshape(-1, 4)
    return mesh(sc, name, co, q, mat, attrs)


def mesh(sc, name, co, q, mat, attrs=None):
    me = bpy.data.meshes.new(name)
    n = len(q); k = q.shape[1]
    me.vertices.add(len(co)); me.vertices.foreach_set('co', co.astype(np.float32).ravel())
    me.loops.add(n * k); me.loops.foreach_set('vertex_index', q.astype(np.int32).ravel())
    me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n * k, k, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.ones(n, dtype=bool))
    for a, v in (attrs or {}).items():
        me.attributes.new(a, 'FLOAT', 'POINT').data.foreach_set('value', v.astype(np.float32).ravel())
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    me.materials.append(mat.m)
    return ob


def tube(sc, name, path, radius, mat, sides=48, attrs=None):
    """A tube along `path` (n,3) with a radius per point, using a twist-free frame."""
    p = np.asarray(path, float); n = len(p)
    r = np.broadcast_to(np.asarray(radius, float), (n,))
    t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
    u = np.zeros_like(p); a = np.array([0, 0, 1.0]); a = a - t[0] * a.dot(t[0])
    if np.linalg.norm(a) < 1e-3: a = np.array([1.0, 0, 0])
    u[0] = a / np.linalg.norm(a)
    for i in range(1, n):
        v = u[i - 1] - t[i] * u[i - 1].dot(t[i]); u[i] = v / (np.linalg.norm(v) + 1e-9)
    w = np.cross(t, u)
    an = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    ring = u[:, None] * np.cos(an)[None, :, None] + w[:, None] * np.sin(an)[None, :, None]
    co = (p[:, None] + ring * r[:, None, None]).reshape(-1, 3)
    i = np.arange(n * sides).reshape(n, sides); j = np.roll(i, -1, 1)
    q = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    at = {'along': np.repeat(s, sides), 'round': np.tile(an / (2 * np.pi), n)}
    at.update(attrs or {})
    return mesh(sc, name, co, q, mat, at)


def fbm(shape, base, octaves=5, seed=0, gain=0.5, aspect=1.0):
    """Smooth noise by resizing random grids; about -1 to 1."""
    from scipy.ndimage import zoom
    rng = np.random.default_rng(seed); out = np.zeros(shape); amp = 1.0; tot = 0
    for o in range(octaves):
        ny = max(2, int(base * 2 ** o)); nx = max(2, int(base * 2 ** o * shape[1] / shape[0] / aspect))
        g = rng.standard_normal((ny + 3, nx + 3))
        z = zoom(g, (shape[0] / ny, shape[1] / nx), order=3)[:shape[0], :shape[1]]
        out += z * amp; tot += amp; amp *= gain
    return out / tot


def render(sc, name):
    t = time.time(); sc.render.filepath = os.path.join(OUT, name); bpy.ops.render.render(write_still=True)
    print(name, 'rendered in', round(time.time() - t, 1), 's', flush=True)
