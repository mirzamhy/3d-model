"""Studio render, kecocokan dengan foto asli (tindih), zebra, laporan, dan ekspor."""
import math, time
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Vector
from . import common
from .dasar import KAM, UKURAN, HALF_WB

AKAR = Path(__file__).resolve().parent.parent
OUT = AKAR / 'renders'
KOL = None

def _siap(sampel):
    global KOL
    sc = bpy.context.scene
    if KOL is None:
        KOL = bpy.data.collections.new('Studio'); sc.collection.children.link(KOL)
        w = bpy.data.worlds.new('W'); sc.world = w
        bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
        bg.inputs[0].default_value = (.34, .36, .40, 1); bg.inputs[1].default_value = .65
        me = bpy.data.meshes.new('Lantai')
        pr = [(10, 0)] + [(10 + 2.5*math.sin(a*math.pi/20), 2.5 - 2.5*math.cos(a*math.pi/20)) for a in range(1, 11)] + [(12.5, 12)]
        n_ = 72
        vv = [(math.cos(k*math.tau/n_)*r, math.sin(k*math.tau/n_)*r, z) for r, z in pr for k in range(n_)]
        ff = [tuple(range(n_))] + [(i*n_+k, (i+1)*n_+k, (i+1)*n_+(k+1)%n_, i*n_+(k+1)%n_) for i in range(len(pr)-1) for k in range(n_)]
        me.from_pydata(vv, [], ff); me.polygons.foreach_set('use_smooth', [False]*len(ff))
        fm = bpy.data.materials.new('Lantai'); b = next(n for n in fm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = (.18, .19, .21, 1); b.inputs['Roughness'].default_value = .55
        me.materials.append(fm)
        lo = bpy.data.objects.new('Lantai', me); KOL.objects.link(lo)
        def area(loc, tgt, p, sx, sy):
            l = bpy.data.lights.new('A', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.energy = sx, sy, p
            o = bpy.data.objects.new('A', l); o.location = loc
            o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
            KOL.objects.link(o)
        area((0, 0.5, 4.8), (0, 0.5, 0.5), 460, 3.2, 6.5)
        area((-5.5, 1.5, 2.8), (0, 1.0, 0.7), 320, 6.5, 2.2)
        area((5.5, 1.5, 2.8), (0, 1.0, 0.7), 340, 6.5, 2.2)
        area((1.2, 6.5, 2.6), (0, 1.5, 0.7), 280, 5.0, 2.0)
        cd = bpy.data.cameras.new('Kam'); co = bpy.data.objects.new('Kam', cd); KOL.objects.link(co); sc.camera = co
    sc.render.engine = 'CYCLES'; sc.cycles.samples = sampel; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4; sc.render.use_persistent_data = True
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .04
    # Gunakan HIP jika tersedia, selain itu CPU (OptiX/CUDA driver lokal bermasalah di Blender 5.2)
    pf = bpy.context.preferences.addons['cycles'].preferences
    ada = False
    try:
        pf.compute_device_type = 'HIP'
        pf.get_devices()
        for d in pf.devices:
            if d.type == 'HIP':
                d.use = True; ada = True
    except Exception:
        pass
    sc.cycles.device = 'GPU' if ada else 'CPU'
    sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except TypeError: pass
    sc.view_settings.exposure = .1
    return sc, sc.camera

def cocokkan(vs, sampel=16, awalan=''):
    """Render objek tepat dari kamera foto terkalibrasi (latar transparan untuk tindih.py)."""
    sc, co = _siap(sampel); cd = co.data
    bpy.data.objects['Lantai'].hide_render = True
    sc.render.film_transparent = True
    OUT.mkdir(exist_ok=True)
    for n in vs:
        v = KAM[n]; W, H = UKURAN[n]
        R = v['R']; M = Matrix.Identity(4)
        for a, c in [(R[0], 0), (-R[1], 1), (-R[2], 2)]:
            for i in range(3): M[i][c] = a[i]
        M.translation = Vector((v['pos'][0], v['pos'][1] + HALF_WB, v['pos'][2]))
        co.matrix_world = M; cd.type = 'PERSP'; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0
        cd.lens = float(v['f']) * 36.0 / W; cd.clip_start = .05
        cd.shift_x = -(float(v['pp'][0]) - W / 2.0) / W
        cd.shift_y = (float(v['pp'][1]) - H / 2.0) / W
        k = min(1.0, 1280.0 / W)
        sc.render.resolution_x, sc.render.resolution_y = round(W * k), round(H * k)
        sc.render.filepath = str(OUT / f'{awalan}cocok_{n}.png')
        t = time.time(); bpy.ops.render.render(write_still=True)
        print('cocok', n, round(time.time() - t, 1), 's ->', sc.render.filepath)
    bpy.data.objects['Lantai'].hide_render = False
    sc.render.film_transparent = False
    cd.shift_x = cd.shift_y = 0.0

P_ = {
    'hero_kiri':    ((-5.7, 5.4, 1.44), (0.0, 0.02, 0.64), 58),
    'hero_kanan':   (( 5.7, 5.4, 1.44), (0.0, 0.02, 0.64), 58),
    'belakang34':   (( 5.5,-5.9, 1.50), (0.0,-0.08, 0.66), 56),
    'depan':        (( 0.0, 8.6, 0.92), (0.0, 0.0,  0.64), 70),
    'belakang':     (( 0.0,-8.6, 0.96), (0.0, 0.0,  0.66), 70),
    'samping_kiri': ((-10.8, 0.0, 0.88), (0.0, 0.0, 0.64), 72),
    'atas':         ((0.001, 0.0, 9.6), (0.0, 0.0,  0.40), 72),
    'kap_dekat':    ((-1.55, 3.35, 1.85), (0.0, 1.45, 0.78), 55),
}

def ekspor(fp):
    bpy.ops.object.select_all(action='DESELECT')
    for o in common.STATE['ROOT_COL'].objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(fp), export_format='GLB',
        use_selection=True, export_yup=True, export_apply=False,
    )
    print('ekspor', fp, round(Path(fp).stat().st_size / 1e6, 2), 'MB')

def zebra():
    for m in bpy.data.materials:
        if m.name.startswith('Cat'):
            t = m.node_tree; o = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL')
            c = t.nodes.new('ShaderNodeTexCoord'); s = t.nodes.new('ShaderNodeSeparateXYZ')
            k = t.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = 26
            q = t.nodes.new('ShaderNodeMath'); q.operation = 'SINE'
            g = t.nodes.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = 0
            e = t.nodes.new('ShaderNodeEmission')
            t.links.new(c.outputs['Reflection'], s.inputs[0])
            t.links.new(s.outputs['Z'], k.inputs[0])
            t.links.new(k.outputs[0], q.inputs[0])
            t.links.new(q.outputs[0], g.inputs[0])
            t.links.new(g.outputs[0], e.inputs[0])
            t.links.new(e.outputs[0], o.inputs[0])

def pandang(ns, sampel, res, awalan=''):
    sc, co = _siap(sampel); rw, rh = map(int, res.split('x'))
    sc.render.resolution_x, sc.render.resolution_y = rw, rh
    OUT.mkdir(exist_ok=True); co.data.sensor_fit = 'AUTO'
    for n in ns:
        loc, tgt, lens = P_[n]; co.data.lens = lens; co.data.clip_start = .02; co.location = loc
        co.rotation_euler = (0, 0, math.pi / 2) if n == 'atas' else (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = str(OUT / f'{awalan}{n}.png')
        t = time.time(); bpy.ops.render.render(write_still=True)
        print('render', n, round(time.time() - t, 1), 's')

def laporan():
    bpy.context.view_layer.update(); lo = [9]*3; hi = [-9]*3; tr = 0
    for o in common.STATE['ROOT_COL'].objects:
        if o.type != 'MESH': continue
        o.data.calc_loop_triangles(); tr += len(o.data.loop_triangles)
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            for i in range(3): lo[i] = min(lo[i], p[i]); hi[i] = max(hi[i], p[i])
    print(f'UKURAN P={hi[1]-lo[1]:.3f}m L={hi[0]-lo[0]:.3f}m T={hi[2]-lo[2]:.3f}m zmin={lo[2]:.4f}m segitiga={tr:,} objek={len(common.STATE["ROOT_COL"].objects)}')
