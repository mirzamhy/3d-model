"""Studio render, kecocokan dengan foto, laporan ukuran, ekspor."""
import math, time
from pathlib import Path
import bpy, numpy as np
from mathutils import Matrix, Vector
from . import common
from .dasar import KAM, HALF_WB
AKAR = Path(__file__).resolve().parent.parent; OUT = AKAR/'renders'
KOL = None
def _siap(sampel):
    global KOL
    sc = bpy.context.scene
    if KOL is None:
        KOL = bpy.data.collections.new('Studio'); sc.collection.children.link(KOL)
        w = bpy.data.worlds.new('W'); sc.world = w; bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
        bg.inputs[0].default_value = (.32, .34, .37, 1); bg.inputs[1].default_value = .55
        me = bpy.data.meshes.new('Lantai'); pr = [(12,0)]+[(12+2.5*math.sin(a*math.pi/20), 2.5-2.5*math.cos(a*math.pi/20)) for a in range(1,11)]+[(14.5,14)]; n_ = 96
        vv = [(math.cos(k*math.tau/n_)*r, math.sin(k*math.tau/n_)*r, z) for r, z in pr for k in range(n_)]; ff = [tuple(range(n_))]+[(i*n_+k, (i+1)*n_+k, (i+1)*n_+(k+1)%n_, i*n_+(k+1)%n_) for i in range(len(pr)-1) for k in range(n_)]
        me.from_pydata(vv, [], ff); me.polygons.foreach_set('use_smooth', [False]*len(ff))
        fm = bpy.data.materials.new('Lantai'); b = next(n for n in fm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = (.20,.208,.222,1); b.inputs['Roughness'].default_value = .55; me.materials.append(fm)
        lo = bpy.data.objects.new('Lantai', me); KOL.objects.link(lo)
        def area(loc, tgt, p, sx, sy):
            l = bpy.data.lights.new('A', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.energy = sx, sy, p
            o = bpy.data.objects.new('A', l); o.location = loc; o.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); KOL.objects.link(o)
        area((0,0,5.2),(0,0,.3),420,3.2,7.5); area((-6.2,.6,3.0),(0,0,.7),300,7.5,2.2); area((6.2,.6,3.0),(0,0,.7),330,7.5,2.2)
        area((1.2,7.2,3.0),(0,1.5,.7),260,5,2); area((-1.2,-7.2,3.0),(0,-1.5,.7),260,5,2)
        cd = bpy.data.cameras.new('Kam'); co = bpy.data.objects.new('Kam', cd); KOL.objects.link(co); sc.camera = co
    sc.render.engine = 'CYCLES'; sc.cycles.samples = sampel; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.render.use_persistent_data = True; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .04
    pf = bpy.context.preferences.addons['cycles'].preferences; pf.compute_device_type = 'HIP'; pf.get_devices(); ada = False
    for d in pf.devices: d.use = d.type == 'HIP'; ada |= d.type == 'HIP'
    sc.cycles.device = 'GPU' if ada else 'CPU'
    sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except TypeError: pass
    sc.view_settings.exposure = .1; return sc, sc.camera
from .dasar import UKURAN; W_ = dict(UKURAN); W_['e'] = (1090, 817)
def lampu_kabin(nyala):
    """Cahaya lembut di dalam kabin untuk tampilan interior; tidak terlihat kamera."""
    for n, loc, arah, p, sx, sy in (('LK1', (0, .15, 1.40), (0, 0, -1), 42., .8, .7), ('LK2', (0, -.72, 1.415), (0, 0, -1), 42., .8, .9), ('LK3', (0, -.10, .98), (0, 0, 1), 9., .6, .4), ('LK4', (0, -.02, 1.26), 0, 6., .1, 0), ('LK5', (0, -.75, 1.26), 0, 6., .1, 0), ('LK7', (0, .42, .56), 0, 2.4, .1, 0), ('LK6', (.33, .33, 1.10), 0, .12, .06, 0)):
        o = bpy.data.objects.get(n)
        if o is None: 
            l = bpy.data.lights.new(n, 'AREA' if arah else 'POINT'); l.energy = p; o = bpy.data.objects.new(n, l); o.location = loc
            if arah: l.shape = 'RECTANGLE'; l.size, l.size_y = sx, sy; o.rotation_euler = Vector(arah).to_track_quat('-Z', 'Y').to_euler()
            else: l.shadow_soft_size = sx
            o.visible_camera = False; o.visible_glossy = False; KOL.objects.link(o)
        o.hide_render = not nyala
def cocokkan(vs, sampel=16, awalan='', skala=1.):
    """Render dari kamera foto; '<foto>' utuh atau '<foto>:x0,y0,x1,y1' potongan (pakai titik koma antar tampilan)."""
    sc, co = _siap(sampel); cd = co.data; bpy.data.objects['Lantai'].hide_render = True; sc.render.film_transparent = True; OUT.mkdir(exist_ok=True)
    for w in vs:
        n, _, ptg = w.partition(':'); v = KAM[n]; dl = n[0] in 'KI'; lampu_kabin(dl); sc.world.node_tree.nodes['Background'].inputs[1].default_value = 1.3 if dl else .55; W, H = W_.get(n, W_['e']); x0, y0, x1, y1 = map(float, ptg.split('/')) if ptg else (0, 0, W, H); lb, tg = x1-x0, y1-y0
        R = v['R']; M = Matrix.Identity(4); ax = [(R[0], 0), (-R[1], 1), (-R[2], 2)]
        for a, c in ax:
            for i in range(3): M[i][c] = a[i]
        M.translation = Vector((v['pos'][0], v['pos'][1]+HALF_WB, v['pos'][2])); co.matrix_world = M; cd.type = 'PERSP'; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.lens = v['f']*36/lb; cd.clip_start = .05
        cd.shift_x = -(v['pp'][0]-(x0+lb/2))/lb; cd.shift_y = (v['pp'][1]-(y0+tg/2))/lb; k = min(1., 1211/lb) if lb > 1211 else max(1., 1000/lb)
        sc.render.resolution_x, sc.render.resolution_y = round(lb*k), round(tg*k); sc.render.filepath = str(OUT/f'{awalan}cocok_{n}{"_p" if ptg else ""}.png'); bpy.ops.render.render(write_still=True)
    bpy.data.objects['Lantai'].hide_render = False; sc.render.film_transparent = False; cd.shift_x = cd.shift_y = 0
P_ = {'sudut_c': ((1.9, -3.0, 1.15), (.82, -1.88, .74), 60), 'sudut_a': ((-1.75, 2.75, .95), (-.80, 1.80, .55), 60), 'sudut_b': ((-1.0, 3.2, .72), (-.62, 2.18, .44), 60), 'pinggul': ((-3.0, -.6, 1.1), (-.85, -.75, .68), 52), 'dek_dekat': ((0, -3.6, 1.95), (0, -.95, .86), 58), 'hero_kiri': ((-5.0, 5.6, 1.45), (0, .22, .60), 52), 'hero_kanan': ((4.3, 6.2, 1.6), (0, -.02, .62), 60), 'belakang34': ((-4.5, -6.2, 1.7), (0, -.15, .66), 58), 'belakang_kanan': ((4.8, -5.8, 1.5), (0, -.15, .66), 58), 'depan': ((0, 9.4, 1.15), (0, 0, .68), 72), 'belakang': ((0, -9.4, 1.15), (0, 0, .68), 72), 'samping_kiri': ((-10.2, 0, 1.0), (0, 0, .66), 74), 'atas': ((.001, .02, 10.2), (0, 0, .4), 74),
 'muka_dekat': ((-1.5, 4.6, .95), (-.38, 2.12, .46), 62), 'lampu_dekat': ((-1.75, 3.55, .85), (-.74, 2.05, .52), 75), 'roda_d': ((-3.4, 2.3, .55), (-.85, 1.42, .38), 85), 'roda_b': ((-3.6, -1.6, .60), (-.90, -1.20, .42), 75), 'sisi_dekat': ((-3.4, .2, 1.1), (-.85, -.85, .55), 62), 'saluran': ((-3.0, -.6, .8), (-.90, .80, .50), 80), 'jendela_dekat': ((-3.1, -.1, 1.6), (-.62, -.55, 1.02), 70), 'kap_dekat': ((-1.6, 3.6, 2.2), (-.30, 1.35, .82), 60), 'bagasi_dekat': ((-1.2, -4.4, 1.5), (-.15, -2.25, .80), 60), 'lampu_b_dekat': ((1.7, -3.9, 1.05), (.55, -2.25, .62), 70), 'sayap_dekat': ((-2.8, -3.9, 1.9), (-.55, -2.25, 1.12), 70), 'kabin_dekat': ((-1.9, 2.1, 1.75), (-.25, .35, .92), 60), 'kolong': ((-2.4, 3.9, -2.4), (0, .05, .22), 46)}
def zebra():
    """Cat diganti cermin bergaris untuk memeriksa kemulusan permukaan."""
    for m in bpy.data.materials:
        if m.name.startswith('Cat'):
            t = m.node_tree; o = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); c = t.nodes.new('ShaderNodeTexCoord'); s = t.nodes.new('ShaderNodeSeparateXYZ'); k = t.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = 26; q = t.nodes.new('ShaderNodeMath'); q.operation = 'SINE'; g = t.nodes.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = 0; e = t.nodes.new('ShaderNodeEmission')
            t.links.new(c.outputs['Reflection'], s.inputs[0]); t.links.new(s.outputs['Z'], k.inputs[0]); t.links.new(k.outputs[0], q.inputs[0]); t.links.new(q.outputs[0], g.inputs[0]); t.links.new(g.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], o.inputs[0])
def buka(d):
    """Buka bagian: 'Door_FL:-60,Tailgate:-75' (derajat pada poros masing-masing)."""
    for it in d.split(','):
        n, a = it.split(':'); e = bpy.data.objects[n]; e.matrix_world = e.matrix_world@Matrix.Rotation(math.radians(float(a)), 4, 'X' if n == 'Tailgate' else 'Z')
    bpy.context.view_layer.update()
def pandang(ns, sampel, res, awalan=''):
    sc, co = _siap(sampel); rw, rh = map(int, res.split('x')); sc.render.resolution_x, sc.render.resolution_y = rw, rh; OUT.mkdir(exist_ok=True); co.data.sensor_fit = 'AUTO'
    for n in ns:
        loc, tgt, lens = P_[n]; dl = False; lampu_kabin(dl or 'buka' in n or 'pintu' in n); co.data.lens = lens; co.data.clip_start = .02; co.location = loc
        co.rotation_euler = (0, 0, math.pi/2) if n == 'atas' else (Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
        bpy.data.objects['Lantai'].hide_render = n.startswith('kolong'); sc.world.node_tree.nodes['Background'].inputs[1].default_value = 1.6 if n.startswith('kolong') else 1.3 if dl else .55
        sc.render.filepath = str(OUT/f'{awalan}{n}.png'); t = time.time(); bpy.ops.render.render(write_still=True); print('render', n, round(time.time()-t, 1), 's')
def laporan():
    bpy.context.view_layer.update(); lo = [9]*3; hi = [-9]*3; tr = 0
    for o in common.STATE['ROOT_COL'].objects:
        if o.type != 'MESH': continue
        o.data.calc_loop_triangles(); tr += len(o.data.loop_triangles)
        for v in o.data.vertices:
            p = o.matrix_world@v.co
            for i in range(3): lo[i] = min(lo[i], p[i]); hi[i] = max(hi[i], p[i])
    for o in common.STATE['ROOT_COL'].objects:          # duri: sisi mesh yang panjangnya jauh di atas biasa
        if o.type == 'MESH' and len(o.data.edges) > 400:
            me = o.data; import numpy as np; v = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); e = np.empty(len(me.edges)*2, int); me.edges.foreach_get('vertices', e); e = e.reshape(-1, 2); L = np.linalg.norm(v[e[:, 0]]-v[e[:, 1]], axis=1); m = np.median(L); b = L > max(.09, 12*m)
            if b.any(): i = e[b][0]; print('DURI', o.name, int(b.sum()), 'terpanjang', round(float(L.max()), 3), 'di', np.round(v[i[0]], 3), np.round(v[i[1]], 3))
    for o in common.STATE['ROOT_COL'].objects:
        if o.type == 'MESH' and len(o.data.vertices):
            y = [(o.matrix_world@v.co).y for v in o.data.vertices]
            if max(y) > 2.2 or min(y) < -2.25: print('JAUH', o.name, round(min(y), 3), round(max(y), 3), 0)
    print(f'UKURAN P={hi[1]-lo[1]:.3f} L={hi[0]-lo[0]:.3f} T={hi[2]-lo[2]:.3f} zmin={lo[2]:.4f} segitiga={tr:,} objek={len(common.STATE["ROOT_COL"].objects)}')
def ekspor(fp):
    bpy.ops.object.select_all(action='DESELECT')
    for o in common.STATE['ROOT_COL'].objects: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(fp), export_format='GLB', use_selection=True, export_yup=True, export_apply=False); print('ekspor', fp, round(Path(fp).stat().st_size/1e6, 2), 'MB')

def tembak(daftar, res):
    """Sebut objek di piksel tertentu: 'roda_dpn:815,390;lampu:10,20' (dua lapis pertama)."""
    sc, co = _siap(4); W, H = map(int, res.split('x')); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    for it in daftar.split(';'):
        n, uv = it.split(':'); u, v = map(float, uv.split(',')); loc, tgt, lens = P_[n]; q = (Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y') if n != 'atas' else Matrix.Rotation(math.pi/2, 3, 'Z').to_quaternion()
        d = q@Vector(((u-W/2)/W*36/lens, -(v-H/2)/W*36/lens, -1)).normalized(); o = Vector(loc); out = []
        for _ in range(3):
            h = sc.ray_cast(dg, o, d)
            if not h[0]: break
            p = h[1]; out.append(f'{h[4].name} x={p.x:.3f} s={common.HALF_WB-p.y:.3f} z={p.z:.3f}'); o = p+d*.0008
        print('tembak', it, '|', ' || '.join(out))
