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
P_ = {'ekor':((.75,-3.9,1.15),(.20,-1.70,.78),70),'ekor_dekat':((1.35,-3.0,1.05),(.55,-1.62,.86),95),'muka':((1.0,3.7,.95),(.05,1.75,.55),70),'muka_dekat':((-1.15,3.1,.72),(-.47,1.80,.62),90),'hero_kiri':((-5.4,4.5,1.35),(0,.08,.66),62),'hero_kanan':((4.2,5.7,1.55),(0,.10,.63),60),'belakang34':((-4.5,-5.7,1.6),(0,-.15,.66),58),'depan':((0,8.5,1.15),(0,0,.70),72),'belakang':((0,-8.5,1.15),(0,0,.70),72),'samping_kiri':((-9.5,0,1.0),(0,0,.70),78),'atas':((.001,.05,9.5),(0,0,.4),78),'roda_l':((-3.4,1.2025,.40),(-.75,1.2025,.287),130),'roda_d':((-1.95,2.35,.58),(-.76,1.2025,.29),85),'kolong':((-2.4,3.6,-2.4),(0,.05,.22),46),'roda_b':((-2.1,-2.3,.55),(-.75,-1.2025,.29),85)}
P_.update({'pilar_c': ((-3.3, -2.9, 1.55), (-.66, -1.20, 1.17), 190), 'rel_atap': ((-3.6, .6, 2.1), (-.60, -.35, 1.38), 110), 'sudut_belakang': ((-2.5, -3.7, 1.15), (-.55, -1.62, .72), 85), 'pintu_kiri': ((-3.9, 2.5, 1.45), (-.30, .0, .74), 50), 'pintu_kanan': ((3.7, 2.2, 1.45), (.30, .15, .76), 50), 'bagasi_buka': ((-.8, -4.4, 1.35), (0, -1.45, .98), 50), 'kabin_depan': ((.02, -.42, 1.24), (.03, .62, .92), 17), 'jok_depan': ((0, .52, 1.24), (0, -.40, .82), 18), 'dasbor_dekat': ((.05, -.02, 1.20), (.05, .68, .92), 21), 'setir_dekat': ((.36, -.12, 1.20), (.372, .52, .95), 27), 'pintu_dalam': ((.10, .05, 1.06), (-.80, .30, .74), 19), 'baris_belakang': ((0, -.02, 1.32), (0, -1.00, .80), 18), 'bagasi_dalam': ((.0, -1.17, 1.34), (.05, -2.0, 1.10), 15), 'pintu_bl': ((.05, -.42, 1.16), (-.80, -.72, .84), 19), 'konsol_dekat': ((.10, -.10, 1.10), (.035, .42, .60), 26)})
P_.update({'tiang_a': ((-2.1, -.35, 1.15), (-.78, .72, .70), 60)})
_dalam_ = ('tiang_a', 'kabin_depan', 'jok_depan', 'dasbor_dekat', 'setir_dekat', 'pintu_dalam', 'baris_belakang', 'konsol_dekat', 'bagasi_dalam', 'pintu_bl')
P_ = {k: (v if k in _dalam_ or k == 'atas' else (tuple(a*b for a, b in zip(v[0], (1.06, 1.085, 1.05))), tuple(a*b for a, b in zip(v[1], (1.06, 1.085, 1.05))), v[2]*(1. if v[2] > 80 else .96))) for k, v in P_.items()}     # SKALA HR-V: bingkai kamera ikut ukuran mobil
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
        loc, tgt, lens = P_[n]; dl = n in ('kabin_depan', 'jok_depan', 'dasbor_dekat', 'setir_dekat', 'pintu_dalam', 'baris_belakang', 'konsol_dekat', 'bagasi_dalam', 'pintu_bl'); lampu_kabin(dl or 'buka' in n or 'pintu' in n); co.data.lens = lens; co.data.clip_start = .02; co.location = loc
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
