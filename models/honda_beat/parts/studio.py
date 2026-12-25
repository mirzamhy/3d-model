"""Studio render, kecocokan dengan foto, laporan ukuran, ekspor."""
import math, time
from pathlib import Path
import bpy
from mathutils import Matrix, Vector
from . import common
from .panel import kamera_blender, setang_blender
AKAR = Path(__file__).resolve().parent.parent; OUT = AKAR/'renders'
KOL = None
def _siap(sampel):
    global KOL
    sc = bpy.context.scene
    if KOL is None:
        KOL = bpy.data.collections.new('Studio'); sc.collection.children.link(KOL)
        w = bpy.data.worlds.new('W'); sc.world = w; bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
        bg.inputs[0].default_value = (.32, .34, .37, 1); bg.inputs[1].default_value = .55
        me = bpy.data.meshes.new('Lantai'); pr = [(6.5,0)]+[(6.5+2.5*math.sin(a*math.pi/20), 2.5-2.5*math.cos(a*math.pi/20)) for a in range(1,11)]+[(9,9)]; n_ = 96
        vv = [(math.cos(k*math.tau/n_)*r, math.sin(k*math.tau/n_)*r, z) for r, z in pr for k in range(n_)]; ff = [tuple(range(n_))]+[(i*n_+k, (i+1)*n_+k, (i+1)*n_+(k+1)%n_, i*n_+(k+1)%n_) for i in range(len(pr)-1) for k in range(n_)]
        me.from_pydata(vv, [], ff); me.polygons.foreach_set('use_smooth', [False]*len(ff))
        fm = bpy.data.materials.new('Lantai'); b = next(n for n in fm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = (.20,.208,.222,1); b.inputs['Roughness'].default_value = .55; me.materials.append(fm)
        lo = bpy.data.objects.new('Lantai', me); KOL.objects.link(lo)
        def area(loc, tgt, p, sx, sy):
            l = bpy.data.lights.new('A', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.energy = sx, sy, p
            o = bpy.data.objects.new('A', l); o.location = loc; o.rotation_euler = (Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); KOL.objects.link(o)
        area((0,0,3.4),(0,0,.3),95,1.6,4.6); area((-3.2,.6,1.7),(0,0,.55),75,3.6,1.3); area((3.2,.6,1.7),(0,0,.55),105,3.6,1.3)
        area((.8,3.6,1.7),(0,.5,.6),70,2.6,1.2); area((-.8,-3.6,1.8),(0,-.4,.6),75,2.8,1.2)
        cd = bpy.data.cameras.new('Kam'); co = bpy.data.objects.new('Kam', cd); KOL.objects.link(co); sc.camera = co
    sc.render.engine = 'CYCLES'; sc.cycles.samples = sampel; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.render.use_persistent_data = True; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .04
    pf = bpy.context.preferences.addons['cycles'].preferences; pf.compute_device_type = 'HIP'; pf.get_devices(); ada = False
    for d in pf.devices: d.use = d.type == 'HIP'; ada |= d.type == 'HIP'
    sc.cycles.device = 'GPU' if ada else 'CPU'
    sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except TypeError: pass
    sc.view_settings.exposure = .1; return sc, sc.camera
def cocokkan(vs, sampel=16, awalan=''):
    """Render dari kamera foto pada potongan jendela (lihat jendela.py); foto cermin dibalik lagi supaya bisa ditumpuk."""
    from .jendela import J
    sc, co = _siap(sampel); st = common.STATE['STEER_EMPTY']; dasar = st.matrix_basis.copy(); cd = co.data
    bpy.data.objects['Lantai'].hide_render = True; sc.render.film_transparent = True; OUT.mkdir(exist_ok=True)
    for w in vs:
        v, x, y, lb = J[w]; m, f, (W, H), (px, py), cer = kamera_blender(v); co.matrix_world = m; cd.type = 'PERSP'; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.lens = f*36/lb; cd.clip_start = .05
        tg = lb*908/1211; x = W-x-lb if cer else x; cd.shift_x = -(px-(x+lb/2))/lb; cd.shift_y = (py-(y+tg/2))/lb
        st.matrix_basis = setang_blender(v)@dasar
        sc.render.resolution_x, sc.render.resolution_y = 1211, 908; fp = str(OUT/f'{awalan}cocok_{w}.png'); sc.render.filepath = fp; bpy.ops.render.render(write_still=True)
        if cer:
            im = bpy.data.images.load(fp); import numpy as np; a = np.empty(1211*908*4, 'f'); im.pixels.foreach_get(a); im.pixels.foreach_set(a.reshape(908, 1211, 4)[:, ::-1].ravel()); im.save(); bpy.data.images.remove(im)
    st.matrix_basis = dasar; bpy.data.objects['Lantai'].hide_render = False; sc.render.film_transparent = False; cd.shift_x = cd.shift_y = 0
P_ = {  # (kamera, sasaran, lensa) dalam meter Blender; +x kanan motor, +y depan
 'hero_kiri':((-2.05,2.42,1.02),(0,.0,.60),49),'hero_kanan':((2.05,2.42,1.02),(0,.0,.60),49),'depan':((0,3.4,.85),(0,.1,.60),54),
 'samping':((4.2,.0,.62),(0,0,.56),62),'samping_kiri':((-4.2,.0,.62),(0,0,.56),62),'belakang34':((2.0,-2.55,1.08),(0,-.05,.57),50),'atas':((.001,.05,4.2),(0,.0,.4),60),
 'lampu':((.85,1.75,.86),(.02,.60,.70),62),'lampu_dpn':((0,2.2,.80),(0,.6,.72),62),'kokpit':((.0,-.62,1.55),(0,.33,.93),44),'speedo':((.0,-.075,1.387),(0,.2645,1.003),92),'speedo_ahm':((-.011,-.6334,1.4038),(0,.2486,1.0374),150),'kokpit_ahm':((-.011,-.6334,1.4038),(0,.2486,1.0374),62),'speedo_miring':((-.275,-.2393,1.3347),(-.004,.262,1.018),78),'speedo_dkt':((-.150,-.030,1.170),(-.045,.262,1.026),120),'speedo_atas':((.058,-.0111,1.2283),(.0,.262,1.022),34),
 'kunci':((-.10,-.35,1.02),(.06,.40,.74),58),'saklar_kr':((-.30,-.16,1.24),(-.205,.275,.995),80),'saklar_kn':((.30,-.16,1.24),(.205,.275,.985),80),'saklar_bwh':((.34,-.16,.93),(.20,.28,.985),85),'grip_kr':((-.40,-.10,1.22),(-.275,.262,.985),90),
 'meter_lurus':((0,-.08,1.461),(0,.2315,1.008),56),'kokpit_c1':((-.13,-.20,1.42),(.012,.245,1.005),50),'konsol_lurus':((.32,-.02,.98),(.095,.325,.80),110),'lengan_kr':((-.42,.62,1.42),(-.215,.27,1.02),62),
 'cakram':((-.75,.80,.40),(-.05,.60,.27),72),'roda_kn':((1.05,1.45,.42),(0,.6385,.27),66),'sok':((-1.25,-1.45,.62),(-.12,-.55,.42),80),'sok_blk':((-.62,-1.75,.95),(-.10,-.58,.47),85),'radiator':((1.35,-.62,.42),(.14,-.36,.31),80),'knalpot':((1.55,-1.05,.55),(.17,-.72,.35),64),
 'roda_blk':((1.0,-1.35,.45),(0,-.62,.30),62),
 'konsol':((.62,-.55,.98),(.10,.27,.74),70),'dek_foto':((2.519,-3.09,.57),(.050,.3085,.715),205),'dek_blk':((.0,-.42,1.33),(0,.30,.72),62),'dek_kiri':((-.75,-.95,1.10),(-.02,.29,.70),85),'dek_sudut':((.62,-.55,1.02),(.215,.35,.775),200),'dek_lidah':((.75,-.95,.72),(.02,.235,.52),230),'dek_dkt':((.42,-.35,1.12),(.08,.30,.76),75),
 'telinga':((.62,.10,1.20),(.12,.27,1.03),75),'kaki':((-1.0,.75,.12),(-.12,.30,.20),70),'plat':((.9,-1.7,.75),(0,-.95,.55),70),
 'buntut':((1.0,-1.9,1.0),(0,-.62,.72),62),'buntut_blk':((0,-2.4,.80),(0,-.7,.66),60),'kolong_dpn':((.55,1.75,.12),(0,.55,.55),52),'roda_dpn':((-1.3,1.25,.42),(0,.6385,.27),62),'mesin_kn':((1.7,-.55,.45),(.1,-.3,.36),58),'filter':((-1.75,.35,.62),(-.12,-.50,.36),70),'mesin_kr':((-1.7,-.55,.45),(-.1,-.35,.36),58)}
def pandang(ns, sampel, res, awalan=''):
    sc, co = _siap(sampel); rw, rh = map(int, res.split('x')); sc.render.resolution_x, sc.render.resolution_y = rw, rh; OUT.mkdir(exist_ok=True); co.data.sensor_fit = 'AUTO'
    for n in ns:
        loc, tgt, lens = P_[n]; co.data.lens = lens; co.data.clip_start = .02; co.location = loc
        co.rotation_euler = (0, 0, math.pi/2) if n == 'atas' else (Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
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
            me = o.data; import numpy as np; v = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); e = np.empty(len(me.edges)*2, int); me.edges.foreach_get('vertices', e); e = e.reshape(-1, 2); L = np.linalg.norm(v[e[:, 0]]-v[e[:, 1]], axis=1); m = np.median(L); b = L > max(.035, 9*m)
            if b.any(): i = e[b][0]; print('DURI', o.name, int(b.sum()), 'terpanjang', round(float(L.max()), 3), 'di', np.round(v[i[0]], 3), np.round(v[i[1]], 3))
    for o in common.STATE['ROOT_COL'].objects:
        if o.type == 'MESH' and len(o.data.vertices):
            y = [(o.matrix_world@v.co).y for v in o.data.vertices]
            if max(y) > .97 or min(y) < -.97: print('JAUH', o.name, round(min(y), 3), round(max(y), 3), sum(abs(a) > .97 for a in y))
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
