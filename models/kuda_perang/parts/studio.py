"""Studio foto: lantai lengkung, tiga lampu lembut, dan daftar kamera."""
import math
import bpy
from mathutils import Vector

# nama: posisi, sasaran, panjang lensa
PANDANG = {
    "hero": ((3.3, -5.2, 1.35), (0, .02, 1.08), 72), "kanan": ((-3.6, -4.9, 1.6), (0, .02, 1.08), 74),
    "samping": ((8.5, .02, 1.25), (0, -.02, 1.12), 92), "depan": ((.0, -7.5, 1.5), (0, 0, 1.10), 80),
    "belakang": ((3.4, 5.0, 1.7), (0, .0, 1.02), 64), "atas": ((2.6, -2.4, 4.6), (0, .05, 1.1), 50),
    "kepala": ((1.65, -2.75, 1.95), (0, -1.0, 1.74), 85), "kepala_samping": ((3.0, -1.02, 1.85), (0, -1.0, 1.74), 95),
    "dada": ((1.4, -3.0, 1.2), (.05, -.45, 1.12), 70), "pelana": ((2.8, -.3, 2.1), (0, .1, 1.38), 70),
    "pinggul": ((2.6, 2.4, 1.9), (.1, .75, 1.28), 70), "kaki": ((1.6, -1.9, .55), (.05, -.42, .28), 60),
    "ekor": ((1.9, 3.4, 1.4), (0, 1.0, .95), 60), "rendah": ((2.5, -4.6, .45), (0, -.15, 1.15), 45),
}


def lampu(nama, pos, ke, ukuran, daya, warna):
    d = bpy.data.lights.new(nama, "AREA")
    d.size, d.energy, d.color = ukuran, daya, warna
    o = bpy.data.objects.new(nama, d)
    bpy.context.scene.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (Vector(ke) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()


def pasang(sampel=48, res=(1200, 1000), gelap=True):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = sampel
    sc.cycles.use_denoising = True
    try:
        p = bpy.context.preferences.addons["cycles"].preferences
        p.compute_device_type = "HIP"
        p.get_devices()
        for d in p.devices:
            d.use = d.type == "HIP"
        sc.cycles.device = "GPU" if any(d.use for d in p.devices) else "CPU"
    except Exception as e:
        print("GPU tidak dipakai:", e)
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    n = 40
    prof = [(-14, 0), (6, 0)] + [(6 + 4 * math.sin(a * math.pi / 2 / n), 4 - 4 * math.cos(a * math.pi / 2 / n)) for a in range(1, n + 1)] + [(10, 14)]
    # lantai menghadap kamera mana pun: cakram besar dengan dinding melingkar
    V, F, m = [], [], 96
    prof = [(0.001, 0), (9, 0)] + [(9 + 5 * math.sin(a * math.pi / 2 / 16), 5 - 5 * math.cos(a * math.pi / 2 / 16)) for a in range(1, 17)] + [(14, 16)]
    for r, z in prof:
        V += [(r * math.cos(2 * math.pi * k / m), r * math.sin(2 * math.pi * k / m), z) for k in range(m)]
    for i in range(len(prof) - 1):
        F += [(i * m + k, i * m + (k + 1) % m, (i + 1) * m + (k + 1) % m, (i + 1) * m + k) for k in range(m)]
    me = bpy.data.meshes.new("Studio_Lantai")
    me.from_pydata(V, [], F)
    me.shade_smooth()
    o = bpy.data.objects.new("Studio_Lantai", me)
    sc.collection.objects.link(o)
    mt = bpy.data.materials.new("Studio_Lantai")
    if mt.node_tree is None:
        mt.use_nodes = True
    b = next(x for x in mt.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (.060, .055, .052, 1) if gelap else (.55, .55, .55, 1)
    b.inputs["Roughness"].default_value = .75
    me.materials.append(mt)
    w = bpy.data.worlds.new("Studio")
    sc.world = w
    if w.node_tree is None:
        w.use_nodes = True
    bg = next(x for x in w.node_tree.nodes if x.type == "BACKGROUND")
    bg.inputs[0].default_value = (.55, .62, .75, 1)
    bg.inputs[1].default_value = .14
    lampu("Studio_Utama", (4.6, -4.6, 4.8), (0, -.1, 1.1), 2.6, 600, (1, .95, .88))
    lampu("Studio_Isi", (-5.5, -3.2, 2.4), (0, 0, 1.0), 3.5, 130, (.80, .88, 1))
    lampu("Studio_Tepi", (-3.0, 5.5, 4.2), (0, .1, 1.3), 1.8, 520, (1, .90, .78))
    lampu("Studio_Tepi2", (4.8, 4.6, 3.2), (0, .1, 1.2), 1.6, 240, (.75, .86, 1))
    c = bpy.data.objects.new("Studio_Kamera", bpy.data.cameras.new("Studio_Kamera"))
    sc.collection.objects.link(c)
    sc.camera = c


def jepret(nama, keluar):
    sc = bpy.context.scene
    p, t, mm = PANDANG[nama]
    c = sc.camera
    c.location = p
    c.data.lens = mm
    c.data.clip_start = .05
    c.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = keluar
    bpy.ops.render.render(write_still=True)
