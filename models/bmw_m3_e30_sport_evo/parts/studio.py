"""Studio render, kecocokan kamera foto, buka pintu/bagasi, laporan ukuran & ekspor GLB (1990 BMW M3 Sport Evolution)."""
import math, time
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Vector
from . import common
from .dasar import KAM, HALF_WB, UKURAN

AKAR = Path(__file__).resolve().parent.parent
OUT = AKAR / 'renders'
KOL = None
W_ = dict(UKURAN)

def _siap(sampel):
    global KOL
    sc = bpy.context.scene
    if KOL is None:
        KOL = bpy.data.collections.new('Studio')
        sc.collection.children.link(KOL)
        w = bpy.data.worlds.new('W')
        sc.world = w
        bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
        bg.inputs[0].default_value = (0.34, 0.36, 0.39, 1.0)
        bg.inputs[1].default_value = 0.60
        me = bpy.data.meshes.new('Lantai')
        pr = [(12, 0)] + [(12 + 2.5 * math.sin(a * math.pi / 20), 2.5 - 2.5 * math.cos(a * math.pi / 20)) for a in range(1, 11)] + [(14.5, 14)]
        n_ = 96
        vv = [(math.cos(k * math.tau / n_) * r, math.sin(k * math.tau / n_) * r, z) for r, z in pr for k in range(n_)]
        ff = [tuple(range(n_))] + [(i * n_ + k, (i + 1) * n_ + k, (i + 1) * n_ + (k + 1) % n_, i * n_ + (k + 1) % n_) for i in range(len(pr) - 1) for k in range(n_)]
        me.from_pydata(vv, [], ff)
        me.polygons.foreach_set('use_smooth', [False] * len(ff))
        fm = bpy.data.materials.new('Lantai')
        b = next(n for n in fm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = (0.20, 0.208, 0.222, 1.0)
        b.inputs['Roughness'].default_value = 0.55
        me.materials.append(fm)
        lo = bpy.data.objects.new('Lantai', me)
        KOL.objects.link(lo)
        def area(loc, tgt, p, sx, sy):
            l = bpy.data.lights.new('A', 'AREA')
            l.shape = 'RECTANGLE'
            l.size, l.size_y, l.energy = sx, sy, p
            o = bpy.data.objects.new('A', l)
            o.location = loc
            o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
            KOL.objects.link(o)
        area((0, 0, 5.2), (0, 0, 0.3), 460, 3.2, 7.5)
        area((-6.0, 0.6, 3.0), (0, 0, 0.7), 320, 7.5, 2.2)
        area((6.0, 0.6, 3.0), (0, 0, 0.7), 340, 7.5, 2.2)
        area((1.2, 7.0, 3.0), (0, 1.4, 0.7), 280, 5.0, 2.0)
        area((-1.2, -7.0, 3.0), (0, -1.4, 0.7), 280, 5.0, 2.0)
        cd = bpy.data.cameras.new('Kam')
        co = bpy.data.objects.new('Kam', cd)
        KOL.objects.link(co)
        sc.camera = co
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = sampel
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.render.use_persistent_data = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.035
    sc.cycles.device = 'CPU'
    sc.view_settings.view_transform = 'AgX'
    try:
        sc.view_settings.look = 'AgX - Medium High Contrast'
    except TypeError:
        pass
    sc.view_settings.exposure = 0.1
    return sc, sc.camera

def lampu_kabin(nyala):
    for n, loc, arah, p, sx, sy in (
        ('LK1', (0.0,  0.10, 1.24), (0, 0, -1), 36.0, 0.7, 0.7),
        ('LK2', (0.0, -0.58, 1.24), (0, 0, -1), 32.0, 0.7, 0.7),
        ('LK3', (-0.32, 0.42, 0.92), 0, 5.0, 0.10, 0.0),
        ('LK4', ( 0.32, 0.42, 0.92), 0, 5.0, 0.10, 0.0),
    ):
        o = bpy.data.objects.get(n)
        if o is None:
            l = bpy.data.lights.new(n, 'AREA' if arah else 'POINT')
            l.energy = p
            o = bpy.data.objects.new(n, l)
            o.location = loc
            if arah:
                l.shape = 'RECTANGLE'
                l.size, l.size_y = sx, sy
                o.rotation_euler = Vector(arah).to_track_quat('-Z', 'Y').to_euler()
            else:
                l.shadow_soft_size = sx
            o.visible_camera = False
            o.visible_glossy = False
            KOL.objects.link(o)
        o.hide_render = not nyala

def cocokkan(vs, sampel=16, awalan='', skala=1.0):
    sc, co = _siap(sampel)
    cd = co.data
    bpy.data.objects['Lantai'].hide_render = True
    sc.render.film_transparent = True
    OUT.mkdir(exist_ok=True)
    for w in vs:
        n, _, ptg = w.partition(':')
        v = KAM[n]
        lampu_kabin(False)
        sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0.65
        W, H = W_[n]
        x0, y0, x1, y1 = map(float, ptg.split('/')) if ptg else (0, 0, W, H)
        lb, tg = x1 - x0, y1 - y0
        R = v['R']
        M = Matrix.Identity(4)
        for a, c in ((R[0], 0), (-R[1], 1), (-R[2], 2)):
            for i in range(3):
                M[i][c] = a[i]
        M.translation = Vector((v['pos'][0], v['pos'][1] + HALF_WB, v['pos'][2]))
        co.matrix_world = M
        cd.type = 'PERSP'
        cd.sensor_fit = 'HORIZONTAL'
        cd.sensor_width = 36.0
        cd.lens = v['f'] * 36.0 / lb
        cd.clip_start = 0.05
        cd.shift_x = -(v['pp'][0] - (x0 + lb / 2)) / lb
        cd.shift_y = (v['pp'][1] - (y0 + tg / 2)) / lb
        k = min(1.0, 1200.0 / lb) if lb > 1200 else max(1.0, 1000.0 / lb)
        sc.render.resolution_x, sc.render.resolution_y = round(lb * k), round(tg * k)
        sc.render.filepath = str(OUT / f'{awalan}cocok_{n}{"_p" if ptg else ""}.png')
        bpy.ops.render.render(write_still=True)
    bpy.data.objects['Lantai'].hide_render = False
    sc.render.film_transparent = False
    cd.shift_x = cd.shift_y = 0.0

P_ = {
    'hero_kiri':      ((-4.8,  4.4, 1.42), (0.0,  0.00, 0.66), 60),
    'hero_kanan':     (( 4.4,  4.8, 1.50), (0.0, -0.02, 0.66), 60),
    'belakang34':     ((-4.4, -5.2, 1.55), (0.0, -0.15, 0.68), 58),
    'belakang_kanan': (( 4.5, -5.0, 1.48), (0.0, -0.15, 0.68), 58),
    'depan':          (( 0.0,  8.2, 1.05), (0.0,  0.00, 0.68), 72),
    'belakang':       (( 0.0, -8.2, 1.08), (0.0,  0.00, 0.68), 72),
    'samping_kiri':   ((-9.2,  0.0, 0.95), (0.0,  0.00, 0.68), 74),
    'atas':           ((0.001, 0.02, 9.2), (0.0,  0.00, 0.40), 74),
    'muka_dekat':     ((-1.3,  4.0, 0.88), (-0.20, 1.95, 0.48), 60),
    'lampu_b_dekat':  (( 1.5, -3.7, 1.02), ( 0.40, -2.10, 0.68), 68),
    'roda_d':         ((-2.6,  1.28, 0.45), (-0.80, 1.28, 0.34), 80),
    'kabin_buka':     ((-2.4,  1.4, 1.48), ( 0.05, 0.05, 0.78), 44),
    'dasbor_dekat':   ((-0.02, -0.52, 1.04), (-0.12, 0.52, 0.78), 32),
    'bagasi_buka':    ((-2.5, -4.4, 1.75), ( 0.00, -1.85, 0.85), 52),
}

def zebra():
    """Cat diganti garis zebra pantulan untuk memeriksa kontinuitas permukaan Class-A."""
    for m in bpy.data.materials:
        if m.name.startswith('Cat'):
            t = m.node_tree
            o = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL')
            c = t.nodes.new('ShaderNodeTexCoord')
            s = t.nodes.new('ShaderNodeSeparateXYZ')
            k = t.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = 24.0
            q = t.nodes.new('ShaderNodeMath'); q.operation = 'SINE'
            g = t.nodes.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = 0.0
            e = t.nodes.new('ShaderNodeEmission')
            t.links.new(c.outputs['Reflection'], s.inputs[0])
            t.links.new(s.outputs['Z'], k.inputs[0])
            t.links.new(k.outputs[0], q.inputs[0])
            t.links.new(q.outputs[0], g.inputs[0])
            t.links.new(g.outputs[0], e.inputs[0])
            t.links.new(e.outputs[0], o.inputs[0])

def buka(d):
    """Buka pintu/bagasi: 'Engsel_Pintu_L:58,Engsel_Pintu_R:-52,Engsel_Bagasi:55'."""
    for it in d.split(','):
        n, a = it.split(':')
        e = bpy.data.objects.get(n)
        if e is None:
            print('PERINGATAN buka: tidak ada objek', n)
            continue
        ax = 'X' if 'Bagasi' in n else 'Z'
        e.matrix_world = e.matrix_world @ Matrix.Rotation(math.radians(float(a)), 4, ax)
    bpy.context.view_layer.update()

def pandang(ns, sampel, res, awalan=''):
    sc, co = _siap(sampel)
    rw, rh = map(int, res.split('x'))
    sc.render.resolution_x, sc.render.resolution_y = rw, rh
    OUT.mkdir(exist_ok=True)
    co.data.sensor_fit = 'AUTO'
    for n in ns:
        loc, tgt, lens = P_[n]
        dl = any(k in n for k in ('buka', 'kabin', 'dasbor'))
        lampu_kabin(dl)
        co.data.lens = lens
        co.data.clip_start = 0.02
        co.location = loc
        co.rotation_euler = (0, 0, math.pi / 2) if n == 'atas' else (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0.85 if dl else 0.60
        sc.render.filepath = str(OUT / f'{awalan}{n}.png')
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print('render', n, round(time.time() - t, 1), 's')

def laporan():
    bpy.context.view_layer.update()
    lo, hi = [9.0] * 3, [-9.0] * 3
    tr = 0
    for o in common.STATE['ROOT_COL'].objects:
        if o.type != 'MESH' or not len(o.data.vertices):
            continue
        o.data.calc_loop_triangles()
        tr += len(o.data.loop_triangles)
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            for i in range(3):
                lo[i] = min(lo[i], p[i])
                hi[i] = max(hi[i], p[i])
    print(f'UKURAN P={hi[1]-lo[1]:.3f} L={hi[0]-lo[0]:.3f} T={hi[2]-lo[2]:.3f} zmin={lo[2]:.4f} segitiga={tr:,} objek={len(common.STATE["ROOT_COL"].objects)}')
    for o in common.STATE['ROOT_COL'].objects:
        if o.type == 'MESH' and len(o.data.edges) > 400:
            me = o.data
            v = np.empty(len(me.vertices) * 3)
            me.vertices.foreach_get('co', v)
            v = v.reshape(-1, 3)
            e = np.empty(len(me.edges) * 2, int)
            me.edges.foreach_get('vertices', e)
            e = e.reshape(-1, 2)
            L = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1)
            m = np.median(L)
            b = L > max(0.09, 12.0 * m)
            if b.any():
                print(f'  DURI {o.name}: {int(b.sum())} sisi > {max(0.09, 12*m):.3f}m (maks {L.max():.3f}m)')

def ekspor(fp):
    bpy.ops.object.select_all(action='DESELECT')
    for o in common.STATE['ROOT_COL'].objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(fp),
        export_format='GLB',
        use_selection=True,
        export_yup=True,
        export_apply=False,
    )
    print('ekspor', fp, round(Path(fp).stat().st_size / 1e6, 2), 'MB')
