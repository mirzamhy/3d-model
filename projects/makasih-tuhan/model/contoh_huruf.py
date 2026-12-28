"""Lembar contoh huruf: blender -b --factory-startup --python contoh_huruf.py -- <keluar.png>"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import huruf as H
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def mt(v):
    m = bpy.data.materials.new('m'); p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); p.inputs['Base Color'].default_value = (v, v, v, 1); p.inputs['Roughness'].default_value = .6; return m
W_, D_, K_ = mt(.8), mt(.3), mt(.02)
def taruh(o, x, z): o.location = (x, 0, z)
amp = lambda u: (0, 1.12-.42*math.sin(math.pi*u)**1.2+.12*u)
for i, (c, ko, cx, w) in enumerate(H.susun('TARUHAN', 8, 2.3, amp, ('sekop', 'hati', 'wajik'))):
    taruh(H.pahat(c, ko, .5, K_, empuk=.09, alur=0, seed=i), cx, 5.6); taruh(H.pahat(c, ko, .34, W_, lebih=.10, y=.22, bulat=.08, seed=i), cx, 5.6)
for i, (c, ko, cx, w) in enumerate(H.susun('UANG', 5, 2.2, None, ('wajik',))):
    for j in range(9): taruh(H.lembar(c, ko, .045, K_ if j in (1, 2) else (W_ if j % 2 else D_), lebih=.07 if j in (1, 2) else 0, y=-.25+j*.06), 9+cx+(.012*math.sin(j*5) if j else 0), 5.6)
    taruh(H.lembar(c, ko, .02, K_, lebih=-.07, y=-.285), 9+cx, 5.6); taruh(H.lembar(c, ko, .02, W_, lebih=-.095, y=-.30), 9+cx, 5.6)
R = {0: [[(-.1, 1.9), (.05, 1.6), (-.12, 1.35), (.02, 1.1)]], 3: [[(.3, .1), (.22, .5), (.36, .8), (.25, 1.1)]], 4: [[(.3, 1.9), (.42, 1.6), (.3, 1.3)]]}
for i, (c, ko, cx, w) in enumerate(H.susun('SUSAH', 6.4, 2.2, lambda u: (0, 1-.10*math.sin(9*u)), ('-',), goyang=[(1, 3), (.95, -2), (1.05, 4), (1, -3), (.98, 2)])):
    taruh(H.pahat(c, ko, .55, W_, empuk=.16, bulat=.17, penyok=.035, retak=R.get(i, ()), seed=i+9), cx, 2.4)
for t, x, z, l in (('aku', 8, 3, 2.6), ('tapi gak pake', 0, .3, 7), ('dulu hidup', 8.4, .3, 5.6)):
    for s in H.goresan(t, l): taruh(H.kuas('g', s, .155, K_), x, z)
for i, (l, e, r) in enumerate((((-4, -10, 12), 3.2, .15), ((14, -8, 4), .5, .5))):
    a = bpy.data.lights.new('s', 'SUN'); a.energy = e; a.angle = r; o = bpy.data.objects.new('s', a); sc.collection.objects.link(o); o.rotation_euler = (-H.Vector(l)).to_track_quat('-Z', 'Y').to_euler()
w = bpy.data.worlds.new('w'); sc.world = w; next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND').inputs[0].default_value = (.45, .45, .45, 1)
c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = 15.6; o = bpy.data.objects.new('c', c); sc.collection.objects.link(o); o.location = (7, -20, 5.6); o.rotation_euler = (math.radians(86), 0, 0); sc.camera = o
r = sc.render; r.engine = 'CYCLES'; sc.cycles.samples = 16; sc.cycles.use_denoising = True; r.resolution_x, r.resolution_y = 1280, 720; r.filepath = sys.argv[-1]
p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'HIP'; p.get_devices()
for d in p.devices: d.use = d.type == 'HIP'
sc.cycles.device = 'GPU'; bpy.ops.render.render(write_still=True)
