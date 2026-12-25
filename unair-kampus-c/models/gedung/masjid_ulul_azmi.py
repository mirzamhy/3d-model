r"""
Masjid Ulul 'Azmi Universitas Airlangga (Kampus MERR-C, Surabaya) — VERSI V3 (1:1 SATELLITE Z=20 ©2026 + OSM + DRONE)
Seluruh posisi, proporsi, kanopi, menara, dan bangunan samping kiri & kanan dikalibrasi 1:1 terhadap:
  - Google Satellite Zoom 20 ©2026 (`sat_z20_zoom.jpg`, 14 cm/px)
  - Koordinat poligon OSM exact (`way 435198451` & `way 1372589507`)
  - 11 frame drone & ground close-up (`drone_01`..`drone_11`, `sv_01`)

Koreksi struktural utama V3:
  1. POSISI 2 PAVILIUN TRAVERTINE (EXACT OSM):
     - Kiri (SW): X = -16.4..-9.2, Y = -13.4..-6.4 | Kanan (NE): X = +9.3..+16.2, Y = -13.3..-6.2
     - Terbenam rapi di sudut drum (moncong drum Y = -16.25 menjorok 2.85 m di depan paviliun — tidak lagi terlalu maju!)
  2. KANOPI DEPAN ORIGAMI BERLIAN:
     - Melengkung mengikuti busur drum X = -9.4..+9.4, menjorok hingga Y = -23.0 m dengan pola rangka berlian/layang-layang,
       1 puncak berlian putih menonjol di tengah + 2 sayap polikarbonat bergerigi, 2 pasang kolom cabang-3 (tulip/Y-tree),
       & 6 kabel tarik baja + braket ke parapet drum!
  3. MENARA PUTIH MINIMALIS (EXACT OSM X=-5.5, Y=-26.5):
     - Muka depan & kanan putih bersih mulus (tanpa garis hitam melintang), alur celah vertikal recessed HANYA di sisi -X
       dengan tie-beam tipis, plinth granit abu + pintu servis bawah, puncak datar + bola beacon + penangkal petir!
  4. SISI KIRI (SW / MERR):
     - Sayap/annex lantai 1 & teras tangga luar Barat-SW menempel tangensial di sisi SW drum + kanopi miring pelindung
     - Selasar koridor putih berbentuk huruf L (turun di kiri menara, lalu berbelok 90° sepanjang tepi bawah plaza!)
  5. SISI KANAN (NE / FKM — KOMPLEKS LENGKAP ©2026):
     - Kanopi membran lengkung raksasa 4-bay di sisi NNE drum (X = +11.5..+23.8, Y = -5.5..+8.5)
     - Sayap bangunan datar putih bertingkat (Tempat Wudhu / Sekretariat / Serbaguna) dengan courtyard tangga samping
     - Kompleks selasar & bangunan paviliun putih kanan bertingkat memanjang (X = +13.5..+24.5, Y = -32.0..-17.5)
       + gazebo atap gelap di samping taman air mancur + patio payung merah/biru + rotunda terbuka bundar kanan-bawah!
  6. ATAP DATAR DRUM ©2026:
     - 4 kanopi tudung putih pelindung bank AC outdoor (SSW, W, NW, NE) + tangki air (hitam & kuning) sesuai satelit 2026!
"""
import math
import sys
from pathlib import Path
import numpy as np

THIS_FILE = Path(__file__).resolve()
OUT_DIR = THIS_FILE.parent
UNAIR_DIR = THIS_FILE.parents[2]
TEX_DIR = UNAIR_DIR / "textures" / "masjid"
REK_TEX_DIR = UNAIR_DIR / "textures" / "rektorat"
REPO_DIR = THIS_FILE.parents[3]
KOTA_LIB = REPO_DIR / "models" / "kota" / "lib"
GLB_V2_DIR = REPO_DIR / "models" / "kota" / "glb_v2"
sys.path.insert(0, str(KOTA_LIB))

import bpy  # noqa: E402
import bmesh  # noqa: E402
import kit  # noqa: E402
from bangunan import *  # noqa: E402,F403


def _srgb_to_lin(hx: str):
    r = int(hx[1:3], 16) / 255.0
    g = int(hx[3:5], 16) / 255.0
    b = int(hx[5:7], 16) / 255.0
    f = lambda c: ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92
    return (f(r), f(g), f(b), 1.0)


def buat_pbr(
    nama: str,
    diff_path: Path = None,
    norm_path: Path = None,
    rough_path: Path = None,
    tint_hex: str = "#ffffff",
    rough_val: float = 0.55,
    metallic: float = 0.0,
    coat: float = 0.0,
    norm_strength: float = 0.60,
    ubin: float = 2.5,
    ao_mix: float = 0.0,
    ao_dist: float = 0.65,
    alpha_cutout: bool = False,
    alpha_val: float = 1.0,
    dua_sisi: bool = False,
):
    mat = bpy.data.materials.get(nama) or bpy.data.materials.new(nama)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = rough_val
    bsdf.inputs["Alpha"].default_value = alpha_val
    if coat > 0.0 and "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    mat.use_backface_culling = not dua_sisi

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    sc = 1.0 / max(ubin, 1e-4)
    mp.inputs["Scale"].default_value = (sc, sc, sc)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    if diff_path and diff_path.exists():
        img_d = bpy.data.images.load(str(diff_path), check_existing=True)
        img_d.pack()
        tex_d = nt.nodes.new("ShaderNodeTexImage")
        tex_d.image = img_d
        nt.links.new(mp.outputs["Vector"], tex_d.inputs["Vector"])
        col_out = tex_d.outputs["Color"]
        if alpha_cutout:
            nt.links.new(tex_d.outputs["Alpha"], bsdf.inputs["Alpha"])
        if tint_hex.lower() != "#ffffff":
            mul = nt.nodes.new("ShaderNodeMix")
            mul.data_type = 'RGBA'
            mul.blend_type = 'MULTIPLY'
            mul.inputs["Factor"].default_value = 1.0
            mul.inputs["B"].default_value = _srgb_to_lin(tint_hex)
            nt.links.new(col_out, mul.inputs["A"])
            col_out = mul.outputs["Result"]
    else:
        cn = nt.nodes.new("ShaderNodeRGB")
        cn.outputs["Color"].default_value = _srgb_to_lin(tint_hex)
        col_out = cn.outputs["Color"]

    if ao_mix > 0.0:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = ao_dist
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.25
        ramp.color_ramp.elements[0].color = (0.48, 0.47, 0.45, 1.0)
        ramp.color_ramp.elements[1].position = 0.92
        ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        nt.links.new(ao.outputs["AO"], ramp.inputs["Fac"])
        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = 'RGBA'
        mix_ao.blend_type = 'MULTIPLY'
        mix_ao.inputs["Factor"].default_value = ao_mix
        nt.links.new(col_out, mix_ao.inputs["A"])
        nt.links.new(ramp.outputs["Color"], mix_ao.inputs["B"])
        col_out = mix_ao.outputs["Result"]

    nt.links.new(col_out, bsdf.inputs["Base Color"])

    if rough_path and rough_path.exists():
        img_r = bpy.data.images.load(str(rough_path), check_existing=True)
        img_r.colorspace_settings.name = 'Non-Color'
        img_r.pack()
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = img_r
        nt.links.new(mp.outputs["Vector"], tex_r.inputs["Vector"])
        nt.links.new(tex_r.outputs["Color"], bsdf.inputs["Roughness"])

    if norm_path and norm_path.exists():
        img_n = bpy.data.images.load(str(norm_path), check_existing=True)
        img_n.colorspace_settings.name = 'Non-Color'
        img_n.pack()
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = img_n
        nt.links.new(mp.outputs["Vector"], tex_n.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = norm_strength
        nt.links.new(tex_n.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])

    if hasattr(kit, "_MAT"):
        kit._MAT[nama] = mat
    return mat


def daftar_material_masjid():
    for nm, hx, rgh in [
        ("MSJ_Putih", "#f4f5f6", 0.72),
        ("MSJ_Putih_Krem", "#eeeae0", 0.74),
        ("MSJ_Krem_Dalam", "#ddd4c4", 0.76),
        ("MSJ_Travertine", "#d8cebc", 0.48),
        ("MSJ_Slate_Gelap", "#424549", 0.80),
        ("MSJ_Plinth_Abu", "#9a9da2", 0.68),
        ("MSJ_Recess_Abu", "#b5bac0", 0.78),
        ("MSJ_Beton_Atap", "#b5b9be", 0.86),
        ("MSJ_Plaza_Krem", "#e4dfd2", 0.48),
        ("MSJ_Tangga_Abu", "#686c70", 0.65),
        ("MSJ_Aspal", "#35383d", 0.86),
        ("MSJ_Rumput", "#2b6b38", 0.88),
        ("MSJ_Kaca_Gelap", "#14222c", 0.05),
        ("MSJ_Interior_Gelap", "#101418", 0.92),
        ("MSJ_Plafon_Kayu", "#3c2a1e", 0.62),
        ("MSJ_Kanopi_PTFE", "#eef3f8", 0.22),
        ("MSJ_Kanopi_Kaca", "#d4e3f0", 0.16),
        ("MSJ_Atap_Gelap", "#464a50", 0.65),
        ("MSJ_Baja_Putih", "#eceff3", 0.32),
        ("MSJ_Stainless", "#c8cdd2", 0.22),
        ("MSJ_Kusen_Gelap", "#202428", 0.36),
        ("MSJ_Air", "#2e6d82", 0.06),
        ("MSJ_Batu_Mancur", "#555a52", 0.72),
        ("MSJ_Pot_Keramik", "#ebe8e0", 0.36),
        ("MSJ_Toren_Kuning", "#d8b448", 0.36),
        ("MSJ_Toren_Hitam", "#232528", 0.42),
        ("MSJ_AC_Tudung", "#f0f1ee", 0.44),
        ("MSJ_Payung_Merah", "#b8322a", 0.68),
        ("MSJ_Payung_Biru", "#1c72b8", 0.68),
        ("MSJ_Daun_Hijau", "#2b632d", 0.58),
        ("MSJ_Daun_Hijau_2", "#3e7d38", 0.56),
        ("MSJ_Daun_Merah", "#8e2622", 0.54),
    ]:
        bahan(nm, hx, rgh)

    buat_pbr("MSJ_Putih", TEX_DIR / "plester_masjid_d.png", TEX_DIR / "plester_masjid_n.png", TEX_DIR / "plester_masjid_r.png",
             norm_strength=0.30, ubin=3.5, ao_mix=0.26, ao_dist=0.70)
    buat_pbr("MSJ_Putih_Krem", TEX_DIR / "plester_masjid_d.png", TEX_DIR / "plester_masjid_n.png", TEX_DIR / "plester_masjid_r.png",
             tint_hex="#efeae0", norm_strength=0.35, ubin=3.2, ao_mix=0.30)
    buat_pbr("MSJ_Krem_Dalam", TEX_DIR / "plester_masjid_d.png", TEX_DIR / "plester_masjid_n.png", None,
             tint_hex="#dcd3c2", rough_val=0.76, norm_strength=0.35, ubin=3.0, ao_mix=0.32)
    buat_pbr("MSJ_Travertine", TEX_DIR / "travertine_cream_d.png", TEX_DIR / "travertine_cream_n.png", TEX_DIR / "travertine_cream_r.png",
             norm_strength=0.55, ubin=2.8, ao_mix=0.26, coat=0.12)
    buat_pbr("MSJ_Slate_Gelap", TEX_DIR / "batu_slate_gelap_d.png", TEX_DIR / "batu_slate_gelap_n.png", TEX_DIR / "batu_slate_gelap_r.png",
             norm_strength=0.72, ubin=2.2, ao_mix=0.25)
    buat_pbr("MSJ_Plinth_Abu", TEX_DIR / "plester_masjid_d.png", TEX_DIR / "plester_masjid_n.png", None,
             tint_hex="#9c9fa4", rough_val=0.66, norm_strength=0.35, ubin=2.5, ao_mix=0.28)
    buat_pbr("MSJ_Recess_Abu", tint_hex="#b2b7be", rough_val=0.80, ao_mix=0.50)
    buat_pbr("MSJ_Beton_Atap", TEX_DIR / "beton_atap_d.png", TEX_DIR / "beton_atap_n.png", TEX_DIR / "beton_atap_r.png",
             norm_strength=0.50, ubin=12.0, ao_mix=0.25)
    buat_pbr("MSJ_Plaza_Krem", REK_TEX_DIR / "plaza_granit_krem_d.png", REK_TEX_DIR / "plaza_granit_krem_n.png", REK_TEX_DIR / "plaza_granit_krem_r.png",
             tint_hex="#f2eee4", norm_strength=0.42, ubin=3.0, ao_mix=0.20, coat=0.12)
    buat_pbr("MSJ_Tangga_Abu", TEX_DIR / "granit_tangga_abu_d.png", TEX_DIR / "granit_tangga_abu_n.png", None,
             rough_val=0.62, norm_strength=0.48, ubin=2.4, ao_mix=0.22)
    buat_pbr("MSJ_Rumput", REK_TEX_DIR / "rumput_emerald_d.png", REK_TEX_DIR / "rumput_emerald_n.png", None,
             rough_val=0.88, norm_strength=0.52, ubin=3.2, ao_mix=0.18)
    buat_pbr("MSJ_Aspal", tint_hex="#36393e", rough_val=0.86)
    buat_pbr("MSJ_Kaca_Gelap", tint_hex="#0e1c26", rough_val=0.05, metallic=0.14, coat=0.65)
    buat_pbr("MSJ_Interior_Gelap", tint_hex="#101318", rough_val=0.92)
    buat_pbr("MSJ_Plafon_Kayu", tint_hex="#3a281c", rough_val=0.58, ao_mix=0.35)
    buat_pbr("MSJ_Kanopi_PTFE", tint_hex="#f0f4f8", rough_val=0.24, metallic=0.04, coat=0.40, alpha_val=0.90, dua_sisi=True)
    buat_pbr("MSJ_Kanopi_Kaca", tint_hex="#d4e4f2", rough_val=0.14, metallic=0.08, coat=0.60, alpha_val=0.72, dua_sisi=True)
    buat_pbr("MSJ_Atap_Gelap", tint_hex="#464b52", rough_val=0.65, ao_mix=0.30, dua_sisi=True)
    buat_pbr("MSJ_Baja_Putih", tint_hex="#edf0f4", rough_val=0.32, metallic=0.35)
    buat_pbr("MSJ_Stainless", tint_hex="#cfd4da", rough_val=0.22, metallic=0.90)
    buat_pbr("MSJ_Kusen_Gelap", tint_hex="#1c2024", rough_val=0.36, metallic=0.50)
    buat_pbr("MSJ_Air", tint_hex="#2e7388", rough_val=0.05, coat=0.80)
    buat_pbr("MSJ_Batu_Mancur", tint_hex="#555a52", rough_val=0.70, ao_mix=0.40)
    buat_pbr("MSJ_Pot_Keramik", tint_hex="#eceae2", rough_val=0.36, coat=0.25, ao_mix=0.20)
    buat_pbr("MSJ_Toren_Kuning", tint_hex="#d8b245", rough_val=0.36, coat=0.20)
    buat_pbr("MSJ_Toren_Hitam", tint_hex="#22252a", rough_val=0.40)
    buat_pbr("MSJ_AC_Tudung", tint_hex="#eff0ec", rough_val=0.42, ao_mix=0.22)
    buat_pbr("MSJ_Payung_Merah", tint_hex="#b8322a", rough_val=0.68, dua_sisi=True)
    buat_pbr("MSJ_Payung_Biru", tint_hex="#1c72b8", rough_val=0.68, dua_sisi=True)
    buat_pbr("MSJ_Daun_Hijau", tint_hex="#285f2b", rough_val=0.58, dua_sisi=True)
    buat_pbr("MSJ_Daun_Hijau_2", tint_hex="#3d7a36", rough_val=0.55, dua_sisi=True)
    buat_pbr("MSJ_Daun_Merah", tint_hex="#922620", rough_val=0.54, dua_sisi=True)


def buat_mat_krawangan(nama="MSJ_Krawangan_GRC"):
    return buat_pbr(
        nama,
        TEX_DIR / "krawangan_star_rgba.png",
        TEX_DIR / "krawangan_star_n.png",
        None,
        rough_val=0.68,
        norm_strength=0.72,
        ubin=1.0,
        ao_mix=0.25,
        alpha_cutout=True,
        dua_sisi=True,
    )


def horseshoe_arch_pts(cx, cy, z_base, w_neck, w_belly, h_arch, n_side=16):
    pts = []
    for k in range(n_side + 1):
        t = k / n_side
        if t < 0.38:
            u = t / 0.38
            r_x = (w_neck * 0.5) + ((w_belly - w_neck) * 0.5) * math.sin(u * math.pi * 0.5)
            z = z_base + h_arch * 0.36 * u
        else:
            u = (t - 0.38) / 0.62
            r_x = (w_belly * 0.5) * ((1.0 - u) ** 0.72) * math.cos(u * math.pi * 0.5 * 0.45)
            z = z_base + h_arch * (0.36 + 0.64 * math.sin(u * math.pi * 0.5) ** 0.92)
        pts.append((cx - r_x, cy, z))
    for k in range(1, n_side + 1):
        px_l, py_l, pz_l = pts[n_side - k]
        pts.append((2.0 * cx - px_l, py_l, pz_l))
    return pts


def buat_silinder_krawangan(nama, induk, radius, z0, z1, segs=64, u_reps=16.0, v_reps=0.85):
    me = bpy.data.meshes.new(nama)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    bot = [bm.verts.new((radius * math.cos(2 * math.pi * i / segs), radius * math.sin(2 * math.pi * i / segs), z0)) for i in range(segs)]
    top = [bm.verts.new((radius * math.cos(2 * math.pi * i / segs), radius * math.sin(2 * math.pi * i / segs), z1)) for i in range(segs)]
    for i in range(segs):
        j = (i + 1) % segs
        f = bm.faces.new((bot[i], bot[j], top[j], top[i]))
        f.smooth = True
        u0, u1 = (i / segs) * u_reps, ((i + 1) / segs) * u_reps
        for loop, uv in zip(f.loops, ((u0, 0.0), (u1, 0.0), (u1, v_reps), (u0, v_reps))):
            loop[uv_layer].uv = uv
    bm.to_mesh(me)
    bm.free()
    me.materials.append(buat_mat_krawangan("MSJ_Krawangan_GRC"))
    ob = bpy.data.objects.new(nama, me)
    ob.parent = induk
    bpy.context.scene.collection.objects.link(ob)
    return ob


def buat_tympanum_horseshoe(nama, induk, cx, cy, z_base, arc_pts, y_dir=-1):
    me = bpy.data.meshes.new(nama)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    center_v = bm.verts.new((cx, cy, z_base + 0.95))
    ring_v = [bm.verts.new((p[0], cy, p[2])) for p in arc_pts]
    for i in range(len(ring_v)):
        j = (i + 1) % len(ring_v)
        verts = (center_v, ring_v[i], ring_v[j]) if y_dir < 0 else (center_v, ring_v[j], ring_v[i])
        f = bm.faces.new(verts)
        for loop in f.loops:
            vx, _, vz = loop.vert.co
            loop[uv_layer].uv = ((vx - (cx - 2.0)) / 3.4, (vz - z_base) / 3.4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(buat_mat_krawangan("MSJ_Krawangan_GRC"))
    ob = bpy.data.objects.new(nama, me)
    ob.parent = induk
    bpy.context.scene.collection.objects.link(ob)
    return ob


def railing_stainless_3bar(g: Geo, x0, y0, z0, x1, y1, z1, h=0.95):
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    L = math.hypot(dx, dy)
    n_post = max(2, int(round(L / 1.6)) + 1)
    for i in range(n_post):
        t = i / (n_post - 1)
        px, py, pz = x0 + dx * t, y0 + dy * t, z0 + dz * t
        g.silinder((px, py, pz), (px, py, pz + h), 0.024, "MSJ_Stainless", 8)
    for hz, rad in [(h, 0.028), (h * 0.68, 0.015), (h * 0.44, 0.015), (h * 0.22, 0.015)]:
        g.batang((x0, y0, z0 + hz), (x1, y1, z1 + hz), rad, rad, "MSJ_Stainless")


def semak_tropis_halus(g: Geo, pos, radius=0.42, tinggi=0.46, mat_a="MSJ_Daun_Hijau", mat_b="MSJ_Daun_Hijau_2", seed=1):
    rng = np.random.default_rng(seed)
    cx, cy, cz = pos
    for i in range(58):
        th = rng.uniform(0, 2 * math.pi)
        u = (i / 58.0) ** 0.7
        rr = u * radius * rng.uniform(0.75, 1.05)
        h_env = math.sqrt(max(0.05, 1.0 - (rr / max(radius * 1.1, 0.1)) ** 2))
        lz = cz + (0.14 + 0.86 * h_env * rng.uniform(0.55, 1.0)) * tinggi
        lx = cx + math.cos(th) * rr * 0.82
        ly = cy + math.sin(th) * rr * 0.82
        w = rng.uniform(0.10, 0.18)
        g.kotak(
            (lx, ly, lz), (w, w * 0.60, 0.016),
            mat_a if i % 2 == 0 else mat_b,
            R=(rng.uniform(-45, 45), rng.uniform(-45, 45), math.degrees(th)),
        )


def pot_keramik_semak(g: Geo, x, y, z0, seed=1):
    g.bubut([(0.22, 0.0), (0.34, 0.22), (0.36, 0.42), (0.30, 0.52), (0.28, 0.54)], "MSJ_Pot_Keramik", 16, (x, y, z0))
    semak_tropis_halus(g, (x, y, z0 + 0.48), 0.44, 0.48, "MSJ_Daun_Hijau", "MSJ_Daun_Hijau_2", seed=seed)


def payung_taman(g: Geo, x, y, z0, mat="MSJ_Payung_Merah", r=1.35):
    """Payung kafe/taman outdoor (terlihat di patio kanan sat_z20_zoom.jpg & drone_01!)."""
    g.silinder((x, y, z0), (x, y, z0 + 2.45), 0.04, "MSJ_Stainless", 8)
    g.bubut([(r, 0.0), (r * 0.65, 0.34), (0.10, 0.52), (0.0, 0.56)], mat, 8, (x, y, z0 + 2.08))


def instance_glb_prop(glb_path: Path, induk, placements):
    if not glb_path.exists():
        return
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(glb_path))
    imported = [o for o in bpy.data.objects if o not in before]
    mesh_obs = [o for o in imported if o.type == 'MESH']
    if not mesh_obs:
        return
    for img in bpy.data.images:
        if not img.packed_file and img.filepath:
            try:
                img.pack()
            except Exception:
                pass
    templates = [(o.data, o.matrix_world.copy()) for o in mesh_obs]
    for o in imported:
        bpy.data.objects.remove(o, do_unlink=True)
    from mathutils import Matrix
    for idx, (px, py, pz, rdeg, sc) in enumerate(placements):
        root_m = Matrix.Translation((px, py, pz)) @ Matrix.Rotation(math.radians(rdeg), 4, 'Z') @ Matrix.Scale(sc, 4)
        for m_i, (me, rel_m) in enumerate(templates):
            ob = bpy.data.objects.new(f"{glb_path.stem}_{idx}_{m_i}", me)
            ob.matrix_world = root_m @ rel_m
            ob.parent = induk
            bpy.context.scene.collection.objects.link(ob)


def buat_masjid_ulul_azmi_v3(t=DETAIL):
    """Masjid Ulul 'Azmi UNAIR Kampus C V3 — 1:1 Google Satellite z=20 ©2026 + OSM + Drone."""
    daftar_material_masjid()
    akar = akar_bangunan("Masjid_Ulul_Azmi_UNAIR", lantai=3, tinggi_lantai=4.2)
    g = Geo()

    R_drum = 16.25
    z_l2 = 4.00

    # ================================================================== 1. TAPAK & PLAZA BERTINGKAT ESE (-Y)
    tapak(g, t, persegi(-34.0, -44.0, 34.0, 24.0), 0.08, "MSJ_Aspal", "BG_Beton", z0=0.0)
    tapak(g, t, persegi(-27.0, -42.0, 29.0, 20.0), 0.14, "MSJ_Plaza_Krem", "BG_Beton", z0=0.06)

    # Plaza bertingkat ESE (3 teras: Z=1.45 -> 2.75 -> 4.00)
    tapak(g, t, persegi(-15.5, -36.5, 16.5, -18.0), 1.45, "MSJ_Plaza_Krem", "MSJ_Slate_Gelap", z0=0.14)
    tangga(g, (0.5, -38.9, 0.14), (0, 1), 28.0, 8, "MSJ_Tangga_Abu", tanjak=0.164, injak=0.30)

    tapak(g, t, persegi(-15.5, -29.5, 16.5, -16.0), 2.75, "MSJ_Plaza_Krem", "MSJ_Slate_Gelap", z0=1.45)
    tangga(g, (0.5, -31.9, 1.45), (0, 1), 28.0, 8, "MSJ_Tangga_Abu", tanjak=0.162, injak=0.30)

    # Serambi L2 utama (Y = -22.5..-10.0, tepat di bawah kanopi depan!)
    tapak(g, t, persegi(-16.5, -22.5, 16.5, -8.0), z_l2, "MSJ_Plaza_Krem", "MSJ_Slate_Gelap", z0=2.75)
    tangga(g, (-0.5, -24.8, 2.75), (0, 1), 16.0, 8, "MSJ_Tangga_Abu", tanjak=0.156, injak=0.29)

    # Terowongan akses bawah-plaza ke Aula/Wudhu di sisi kiri tangga atas (drone_11)
    g.balok((-11.6, -22.8, 1.45), (-8.8, -22.4, 3.85), "MSJ_Slate_Gelap")
    g.balok((-11.3, -22.85, 1.45), (-9.1, -22.35, 3.45), "MSJ_Interior_Gelap")

    # Strip batu abu aksen di lantai plaza
    for sy_b, sz_b in [(-34.6, 1.46), (-32.6, 1.46), (-27.8, 2.76), (-25.6, 2.76), (-20.4, 4.01)]:
        g.kotak((0.5, sy_b, sz_b), (30.0, 0.50, 0.02), "MSJ_Tangga_Abu")

    # Railing stainless 3-bar + pot keramik putih di tangga
    for rx_r in (-8.6, 7.6):
        railing_stainless_3bar(g, rx_r, -24.9, 2.75, rx_r, -22.5, z_l2, h=0.95)
    for rx_r in (-13.6, -2.2, 14.5):
        railing_stainless_3bar(g, rx_r, -32.0, 1.45, rx_r, -29.5, 2.75, h=0.95)
        railing_stainless_3bar(g, rx_r, -39.0, 0.14, rx_r, -36.5, 1.45, h=0.95)
    for px_c, py_c, pz_c, sd in [(-8.2, -25.3, 2.75, 501), (7.2, -25.3, 2.75, 502), (-3.0, -32.4, 1.45, 503), (3.0, -32.4, 1.45, 504)]:
        pot_keramik_semak(g, px_c, py_c, pz_c, seed=sd)

    # ================================================================== 2. DRUM SILINDER UTAMA Ø 32.50 m (R=16.25 m, ATAP DATAR ©2026)
    g.silinder((0.0, 0.0, 0.12), (0.0, 0.0, z_l2), 13.8, "MSJ_Krem_Dalam", 48)
    for i in range(16):
        ang = 2.0 * math.pi * i / 16.0
        px, py = 13.85 * math.cos(ang), 13.85 * math.sin(ang)
        rdeg = math.degrees(ang) + 90.0
        g.kotak((px, py, 1.65), (2.30, 0.22, 2.90), "MSJ_Kaca_Gelap", R=(0, 0, rdeg))
        g.kotak((px, py, 3.12), (2.46, 0.28, 0.14), "MSJ_Putih", R=(0, 0, rdeg))
        g.kotak((px, py, 1.65), (0.08, 0.28, 2.90), "MSJ_Putih", R=(0, 0, rdeg))
        g.kotak((px, py, 1.65), (2.36, 0.26, 0.07), "MSJ_Putih", R=(0, 0, rdeg))

    # 24 kolom silinder putih keliling lantai 1 + pier batu slate sisi belakang/barat
    for i in range(24):
        ang = 2.0 * math.pi * i / 24.0
        cx, cy = 15.60 * math.cos(ang), 15.60 * math.sin(ang)
        if not (-13.4 < cy < -6.3 and abs(cx) > 9.0):
            g.silinder((cx, cy, 0.12), (cx, cy, z_l2), 0.30, "MSJ_Putih", 16)
            g.kotak((cx, cy, 3.85), (0.76, 0.76, 0.24), "MSJ_Putih_Krem", R=(0, 0, math.degrees(ang)))
            if cy > 4.0 and i % 2 == 0:
                g.kotak((cx, cy, 2.0), (0.95, 0.95, 3.85), "MSJ_Slate_Gelap", R=(0, 0, math.degrees(ang)))

    # Lantai 2 Serambi Depan & Samping (NE & SW tempat sholat): pintu kaca ganda terbuka ke serambi L2!
    g.silinder((0.0, 0.0, 4.00), (0.0, 0.0, 7.45), 14.35, "MSJ_Krem_Dalam", 56)
    # Pintu kaca ganda + transom di busur Depan (-118°..-62°), Samping Kanan NE (-12°..+28°), & Samping Kiri SW (172°..205°)
    door_arcs = list(np.linspace(-118, -62, 5)) + list(np.linspace(-8, 28, 3)) + list(np.linspace(174, 206, 3))
    for ang_deg in door_arcs:
        ang = math.radians(ang_deg)
        px, py = 14.42 * math.cos(ang), 14.42 * math.sin(ang)
        rdeg = ang_deg + 90.0
        g.kotak((px, py, 5.25), (2.20, 0.22, 2.40), "MSJ_Kaca_Gelap", R=(0, 0, rdeg))
        g.kotak((px, py, 5.25), (0.08, 0.28, 2.40), "MSJ_Putih", R=(0, 0, rdeg))
        g.kotak((px, py, 6.48), (2.36, 0.28, 0.10), "MSJ_Putih", R=(0, 0, rdeg))
        g.kotak((px, py, 6.88), (1.70, 0.22, 0.72), "MSJ_Kaca_Gelap", R=(0, 0, rdeg))
        g.kotak((px, py, 7.26), (1.85, 0.28, 0.10), "MSJ_Putih", R=(0, 0, rdeg))
        if -120 <= ang_deg <= -60:
            ang_sp = math.radians(ang_deg + 7.0)
            g.kotak((14.55 * math.cos(ang_sp), 14.55 * math.sin(ang_sp), 6.85), (0.34, 0.24, 0.48), "MSJ_Kusen_Gelap", R=(0, 0, ang_deg + 97.0))
    g.silinder((0.0, 0.0, 7.38), (0.0, 0.0, 7.48), 16.05, "MSJ_Plafon_Kayu", 56)

    # Sabuk lantai 2 & 3 + interior backing + kaca reflektif (buka busur depan, NE kanan, & SW kiri di L2 tempat sholat!)
    def _is_l2_open_arc(ang_d):
        a = ang_d % 360.0
        return (235.0 <= a <= 305.0) or (a <= 36.0 or a >= 342.0) or (158.0 <= a <= 218.0)

    g.silinder((0.0, 0.0, 3.82), (0.0, 0.0, 4.35), R_drum + 0.18, "MSJ_Putih", 64)
    g.silinder((0.0, 0.0, 7.35), (0.0, 0.0, 7.80), R_drum + 0.08, "MSJ_Putih", 64)
    g.silinder((0.0, 0.0, 7.45), (0.0, 0.0, 12.00), 15.35, "MSJ_Interior_Gelap", 56)
    g.silinder((0.0, 0.0, 7.45), (0.0, 0.0, 11.55), 15.80, "MSJ_Kaca_Gelap", 56)
    for i in range(48):
        ang_mid = math.degrees(2 * math.pi * (i + 0.5) / 48)
        if _is_l2_open_arc(ang_mid):
            continue
        a0, a1 = 2 * math.pi * i / 48, 2 * math.pi * (i + 1) / 48
        r_gk = 15.80
        g.bidang(
            (r_gk * math.cos(a0), r_gk * math.sin(a0), 4.35),
            (r_gk * math.cos(a1), r_gk * math.sin(a1), 4.35),
            (r_gk * math.cos(a1), r_gk * math.sin(a1), 7.55),
            (r_gk * math.cos(a0), r_gk * math.sin(a0), 7.55),
            "MSJ_Kaca_Gelap",
        )

    # 24 pilaster vertikal pemisah Krawangan (mulai Z=7.45 di atas akses serambi L2 depan/NE/SW!)
    for i in range(24):
        ang = 2.0 * math.pi * i / 24.0
        px, py = (R_drum + 0.04) * math.cos(ang), (R_drum + 0.04) * math.sin(ang)
        ang_d = math.degrees(ang)
        z_bot_p = 7.45 if _is_l2_open_arc(ang_d) else 4.35
        g.kotak((px, py, (z_bot_p + 11.50) * 0.5), (0.22, 0.30, 11.50 - z_bot_p), "MSJ_Putih", R=(0, 0, ang_d))

    # Ring parapet silinder putih berongga (Z = 11.40..12.80) + Atap Beton Datar (Z = 12.08 m, ZERO DOME!)
    g.silinder((0.0, 0.0, 11.40), (0.0, 0.0, 12.05), R_drum + 0.14, "MSJ_Putih", 64)
    n_par = 48
    r_mid = R_drum - 0.12
    seg_w = 2.0 * math.pi * r_mid / n_par + 0.06
    for i in range(n_par):
        ang = 2.0 * math.pi * (i + 0.5) / n_par
        px, py = r_mid * math.cos(ang), r_mid * math.sin(ang)
        g.kotak((px, py, 12.42), (0.42, seg_w, 0.78), "MSJ_Putih", R=(0, 0, math.degrees(ang)))
        g.kotak((px, py, 12.83), (0.50, seg_w, 0.08), "MSJ_Putih_Krem", R=(0, 0, math.degrees(ang)))
    g.silinder((0.0, 0.0, 11.95), (0.0, 0.0, 12.08), R_drum - 0.32, "MSJ_Beton_Atap", 64)

    # MEP Atap Datar persis satelit ©2026 (`sat_z20_zoom.jpg`):
    # 4 kanopi tudung putih pelindung bank AC outdoor (masing-masing ~4.4x1.6m) + 2 tangki air (hitam & kuning)!
    ac_sheds = [
        (-11.2, -7.8, 32.0),   # SSW
        (-9.6,   4.8, 62.0),   # W
        (-3.6,  10.8, 48.0),   # NW
        ( 7.6,  -7.2, 58.0),   # NE-SE
    ]
    for sx_a, sy_a, rot_a in ac_sheds:
        # 4 unit AC di bawah + atap tudung putih pelindung hujan
        g.kotak((sx_a, sy_a, 12.45), (3.8, 1.15, 0.75), "MSJ_Putih_Krem", R=(0, 0, rot_a))
        g.kotak((sx_a, sy_a, 13.05), (4.4, 1.70, 0.14), "MSJ_AC_Tudung", R=(0, 0, rot_a))
    # Tangki air hitam dekat tengah-timur laut + tangki kuning kecil di utara (persis sat_z20_zoom!)
    g.silinder((2.2, 2.8, 12.08), (2.2, 2.8, 13.95), 0.92, "MSJ_Toren_Hitam", 20)
    g.silinder((7.6, 8.2, 12.08), (7.6, 8.2, 13.45), 0.72, "MSJ_Toren_Kuning", 18)

    # Krawangan GRC halus melingkar
    buat_silinder_krawangan("Drum_Krawangan_GRC", akar, R_drum + 0.01, 7.52, 11.42, segs=64, u_reps=16.0, v_reps=0.85)
    me_kb = bpy.data.meshes.new("Drum_Krawangan_SideBack")
    bm_kb = bmesh.new()
    uv_kb = bm_kb.loops.layers.uv.new("UVMap")
    for i in range(64):
        ang_mid = math.degrees(2 * math.pi * (i + 0.5) / 64)
        if _is_l2_open_arc(ang_mid):
            continue
        a0, a1 = 2 * math.pi * i / 64, 2 * math.pi * (i + 1) / 64
        r_kb = R_drum + 0.01
        v0 = bm_kb.verts.new((r_kb * math.cos(a0), r_kb * math.sin(a0), 4.40))
        v1 = bm_kb.verts.new((r_kb * math.cos(a1), r_kb * math.sin(a1), 4.40))
        v2 = bm_kb.verts.new((r_kb * math.cos(a1), r_kb * math.sin(a1), 7.52))
        v3 = bm_kb.verts.new((r_kb * math.cos(a0), r_kb * math.sin(a0), 7.52))
        f = bm_kb.faces.new((v0, v1, v2, v3))
        f.smooth = True
        u0, u1 = (i / 64) * 16.0, ((i + 1) / 64) * 16.0
        for loop, uv in zip(f.loops, ((u0, 0.0), (u1, 0.0), (u1, 0.68), (u0, 0.68))):
            loop[uv_kb].uv = uv
    bm_kb.to_mesh(me_kb)
    bm_kb.free()
    me_kb.materials.append(buat_mat_krawangan("MSJ_Krawangan_GRC"))
    ob_kb = bpy.data.objects.new("Drum_Krawangan_SideBack", me_kb)
    ob_kb.parent = akar
    bpy.context.scene.collection.objects.link(ob_kb)

    # ================================================================== 3. 2 PAVILIUN TRAVERTINE — EXACT OSM POSITION!
    # OSM way 435198451: Left (-16.4..-9.2, -13.4..-6.4), Right (+9.3..+16.2, -13.3..-6.2) -> recessed 2.85 m behind drum nose!
    for side, px0, px1, py_front, py_back in [
        (-1, -16.45, -9.20, -13.40, -6.40),
        ( 1,   9.25, 16.30, -13.35, -6.30),
    ]:
        px_c = (px0 + px1) * 0.5
        z_pav_top = 11.40

        g.balok((px0, py_front, 0.14), (px1, py_back, z_pav_top), "MSJ_Travertine")
        g.lempeng(persegi(px0 - 0.10, py_front - 0.10, px1 + 0.10, py_back + 0.10), z_pav_top - 0.12, z_pav_top + 0.12, "MSJ_Putih")
        g.lempeng(persegi(px0 + 0.30, py_front + 0.30, px1 - 0.30, py_back - 0.30), z_pav_top - 0.28, z_pav_top - 0.14, "MSJ_Beton_Atap")

        y_f = py_front - 0.04
        # Bingkai putih + 2 kolom + lengkung Horseshoe runcing + jendela 3x3
        g.balok((px_c - 2.65, y_f - 0.16, z_l2), (px_c - 2.25, y_f + 0.06, 10.75), "MSJ_Putih")
        g.balok((px_c + 2.25, y_f - 0.16, z_l2), (px_c + 2.65, y_f + 0.06, 10.75), "MSJ_Putih")
        g.balok((px_c - 2.65, y_f - 0.16, 10.35), (px_c + 2.65, y_f + 0.06, 10.75), "MSJ_Putih")
        for kx in (-2.04, 2.04):
            g.silinder((px_c + kx, y_f - 0.12, z_l2), (px_c + kx, y_f - 0.12, 7.15), 0.19, "MSJ_Putih", 16)
            g.bubut([(0.20, 0.0), (0.26, 0.10), (0.22, 0.18), (0.28, 0.28)], "MSJ_Putih_Krem", 14, (px_c + kx, y_f - 0.12, 7.12))
            g.kotak((px_c + kx, y_f - 0.12, 7.45), (0.50, 0.44, 0.12), "MSJ_Putih")

        z_ab = 7.48
        arc_pts = horseshoe_arch_pts(px_c, y_f - 0.14, z_ab, w_neck=2.88, w_belly=4.02, h_arch=2.78, n_side=16)
        for k in range(len(arc_pts) - 1):
            p0, p1 = arc_pts[k], arc_pts[k + 1]
            g.batang(p0, p1, 0.16, 0.16, "MSJ_Putih")
            cx_sp = px_c - 2.28 if k < 16 else px_c + 2.28
            cz_sp = 10.38 if (p0[2] + p1[2]) * 0.5 > z_ab + 0.70 else z_ab
            g.bidang((p0[0], y_f - 0.03, p0[2]), (p1[0], y_f - 0.03, p1[2]), (cx_sp, y_f - 0.03, cz_sp), (cx_sp, y_f - 0.03, cz_sp), "MSJ_Putih_Krem")
        g.balok((px_c - 2.28, y_f - 0.16, z_ab - 0.10), (px_c - 1.40, y_f + 0.04, z_ab + 0.08), "MSJ_Putih")
        g.balok((px_c + 1.40, y_f - 0.16, z_ab - 0.10), (px_c + 2.28, y_f + 0.04, z_ab + 0.08), "MSJ_Putih")
        g.balok((px_c - 2.28, y_f - 0.04, z_ab), (px_c - 1.98, y_f + 0.02, 10.38), "MSJ_Putih_Krem")
        g.balok((px_c + 1.98, y_f - 0.04, z_ab), (px_c + 2.28, y_f + 0.02, 10.38), "MSJ_Putih_Krem")

        g.balok((px_c - 2.02, y_f + 0.02, z_l2 + 0.35), (px_c + 2.02, y_f + 0.18, 10.22), "MSJ_Kaca_Gelap")
        w_w, z_wb, z_wt = 3.52, 4.65, 7.38
        g.balok((px_c - w_w / 2, y_f - 0.08, z_wb), (px_c + w_w / 2, y_f + 0.02, z_wb + 0.10), "MSJ_Putih")
        g.balok((px_c - w_w / 2, y_f - 0.08, z_wt - 0.10), (px_c + w_w / 2, y_f + 0.02, z_wt), "MSJ_Putih")
        for i in range(4):
            xm = px_c - w_w / 2 + w_w * i / 3.0
            g.balok((xm - 0.045, y_f - 0.08, z_wb), (xm + 0.045, y_f + 0.02, z_wt), "MSJ_Putih")
        for j in range(1, 3):
            zm = z_wb + (z_wt - z_wb) * j / 3.0
            g.balok((px_c - w_w / 2, y_f - 0.08, zm - 0.04), (px_c + w_w / 2, y_f + 0.02, zm + 0.04), "MSJ_Putih")

        buat_tympanum_horseshoe(f"Tympanum_Krawangan_{'L' if side < 0 else 'R'}", akar, px_c, y_f - 0.06, z_ab, arc_pts, y_dir=-1)

        # Planter rendah batu slate di depan paviliun
        g.balok((px0 + 0.25, py_front - 1.35, z_l2), (px1 - 0.25, py_front - 0.05, z_l2 + 0.62), "MSJ_Slate_Gelap")
        for s_i, sx in enumerate(np.linspace(px0 + 1.0, px1 - 1.0, 5)):
            ma, mb = ("MSJ_Daun_Merah", "MSJ_Daun_Hijau") if s_i % 2 == 1 else ("MSJ_Daun_Hijau", "MSJ_Daun_Hijau_2")
            semak_tropis_halus(g, (sx, py_front - 0.72, z_l2 + 0.62), 0.42, 0.46, ma, mb, seed=200 + s_i + int(side > 0) * 30)

    # ================================================================== 4. KANOPI DEPAN ORIGAMI BERLIAN + TULIP TREE-COLUMNS + 6 KABEL BAJA (1:1 sat_z20_zoom & drone_08!)
    z_kan = 7.42
    # Sayap kiri & kanan polikarbonat translucent radial + mahkota berlian origami putih di tengah!
    xs_v = [-9.4, -7.0, -4.4, -2.2, 0.0, 2.2, 4.4, 7.0, 9.4]
    proj_v = [5.2, 6.2, 5.4, 6.4, 7.2, 6.4, 5.4, 6.2, 5.2]
    pts_b, pts_m, pts_f = [], [], []
    for xv, pv in zip(xs_v, proj_v):
        yb = -math.sqrt(max(1.0, (R_drum - 0.08) ** 2 - xv ** 2))
        yf = yb - pv
        is_diamond = abs(xv) <= 4.4
        zf = z_kan + (0.42 if xv == 0.0 else (0.20 if pv >= 6.0 else -0.04))
        zm = z_kan + (0.65 if abs(xv) <= 2.2 else 0.30)
        pts_b.append((xv, yb, z_kan + 0.55))
        pts_m.append((xv, (yb + yf) * 0.52, zm))
        pts_f.append((xv, yf, zf))

    for i in range(len(xs_v) - 1):
        # Panel tengah origami berlian lebih putih terang (PTFE), sayap kiri-kanan kaca polikarbonat biru es translucent!
        xm_seg = (xs_v[i] + xs_v[i + 1]) * 0.5
        m_pan = "MSJ_Kanopi_PTFE" if abs(xm_seg) < 4.5 else "MSJ_Kanopi_Kaca"
        g.bidang(pts_f[i], pts_f[i + 1], pts_m[i + 1], pts_m[i], m_pan)
        g.bidang(pts_m[i], pts_m[i + 1], pts_b[i + 1], pts_b[i], "MSJ_Kanopi_Kaca")
        # Rangka baja berlian criss-cross
        g.batang(pts_f[i], pts_f[i + 1], 0.085, 0.085, "MSJ_Baja_Putih")
        g.batang(pts_m[i], pts_m[i + 1], 0.070, 0.070, "MSJ_Baja_Putih")
        g.batang(pts_b[i], pts_f[i], 0.075, 0.075, "MSJ_Baja_Putih")
        g.batang(pts_f[i], pts_m[i + 1], 0.055, 0.055, "MSJ_Baja_Putih")
        g.batang(pts_m[i], pts_f[i + 1], 0.055, 0.055, "MSJ_Baja_Putih")
    g.batang(pts_b[-1], pts_f[-1], 0.075, 0.075, "MSJ_Baja_Putih")

    # 6 kabel tarik baja diagonal (3 kiri, 3 kanan) menancap dengan braket ke ring parapet drum Z = 12.20 m!
    for idx_k in (0, 1, 2, 6, 7, 8):
        pf, pb = pts_f[idx_k], pts_b[idx_k]
        p_att = (pf[0], pf[1] * 0.78 + pb[1] * 0.22, pf[2] * 0.78 + pb[2] * 0.22)
        p_top = (pb[0], pb[1] - 0.12, 12.20)
        g.batang(p_att, p_top, 0.036, 0.036, "MSJ_Baja_Putih")
        g.kotak(p_top, (0.22, 0.22, 0.22), "MSJ_Baja_Putih")

    # 2 pasang kolom tulip / pohon bercabang 3 putih mengapit tangga utama (persis drone_07 & drone_11!)
    for cx_t in (-4.4, 4.4):
        yb_t = -math.sqrt(max(1.0, R_drum ** 2 - cx_t ** 2))
        cy_t = yb_t - 4.2
        g.silinder((cx_t, cy_t, z_l2), (cx_t, cy_t, z_l2 + 1.45), 0.14, "MSJ_Baja_Putih", 12)
        for dx_b, dy_b in [(-0.75, -0.85), (0.75, -0.85), (0.0, 0.95)]:
            g.batang((cx_t, cy_t, z_l2 + 1.38), (cx_t + dx_b, cy_t + dy_b, z_kan + 0.15), 0.055, 0.055, "MSJ_Baja_Putih")

    # ================================================================== 5. MENARA PUTIH MINIMALIS (EXACT OSM X=-5.5, Y=-26.5, H=26.5 m)
    mx, my = -5.5, -26.5
    mw, md = 2.60, 3.20  # Lebih ramping di depan (2.6m), lebih dalam ke samping (3.2m) persis drone_05!
    # Plinth dasar granit abu + pintu servis kecil di bawah
    g.balok((mx - mw / 2 - 0.08, my - md / 2 - 0.08, 0.0), (mx + mw / 2 + 0.08, my + md / 2 + 0.08, 6.40), "MSJ_Plinth_Abu")
    g.kotak((mx, my - md / 2 - 0.09, 3.75), (0.95, 0.06, 1.95), "MSJ_Interior_Gelap")
    # Batang utama menara putih mulus (muka depan & kanan bersih tanpa garis hitam!)
    # Sisi kiri (-X) memiliki ceruk celah vertikal dalam dengan tie-beam putih tipis (persis drone_05!)
    g.balok((mx - mw / 2 + 0.35, my - md / 2, 6.40), (mx + mw / 2, my + md / 2, 26.20), "MSJ_Putih")
    # 2 pilar sudut kiri (-X) membentuk celah vertikal recessed U-shape di sisi kiri menara!
    g.balok((mx - mw / 2, my - md / 2, 6.40), (mx - mw / 2 + 0.36, my - md / 2 + 0.72, 26.20), "MSJ_Putih")
    g.balok((mx - mw / 2, my + md / 2 - 0.72, 6.40), (mx - mw / 2 + 0.36, my + md / 2, 26.20), "MSJ_Putih")
    g.balok((mx - mw / 2 + 0.32, my - md / 2 + 0.70, 6.40), (mx - mw / 2 + 0.38, my + md / 2 - 0.70, 26.00), "MSJ_Recess_Abu")
    for hz_t in np.linspace(9.5, 24.5, 6):
        g.balok((mx - mw / 2, my - md / 2 + 0.68, hz_t), (mx - mw / 2 + 0.35, my + md / 2 - 0.68, hz_t + 0.22), "MSJ_Putih")
    # Puncak datar bersih + parapet tipis + bola beacon puncak + penangkal petir (persis drone_08!)
    g.lempeng(persegi(mx - mw / 2 - 0.08, my - md / 2 - 0.08, mx + mw / 2 + 0.08, my + md / 2 + 0.08), 26.12, 26.34, "MSJ_Putih_Krem")
    g.bola((mx + 0.75, my - 0.85, 26.64), 0.26, "MSJ_Putih", 14, 10)
    g.kotak((mx - 0.75, my - 0.85, 26.56), (0.24, 0.24, 0.44), "MSJ_Putih")
    g.silinder((mx, my, 26.34), (mx, my, 28.40), 0.032, "MSJ_Stainless", 8, 0.012)

    # ================================================================== 6. SISI KIRI (SW / MERR — SERAMBI SHOLAT L2 + KANOPI PELINDUNG + TANGGA LUAR + KORIDOR L!)
    # Podium L1 (ruang wudhu/servis) & teras serambi sholat L2 (Z = 4.00 m) tangensial di sisi SW drum!
    tapak(g, t, persegi(-21.2, -11.5, -14.8, 1.8), z_l2, "MSJ_Plaza_Krem", "MSJ_Slate_Gelap", z0=0.14)
    # Kolom & dinding lantai dasar di bawah podium serambi SW
    g.balok((-20.4, -10.8, 0.14), (-15.0, -1.0, z_l2 - 0.18), "MSJ_Putih_Krem")
    g.kotak((-20.45, -6.0, 2.0), (0.12, 6.5, 2.2), "MSJ_Kaca_Gelap")
    # Garis shaf halus pada lantai teras sholat SW (Z = 4.01 m) + railing stainless keliling tepi luar!
    for gx_sh in (-19.8, -18.5, -17.2):
        g.kotak((gx_sh, -5.0, z_l2 + 0.012), (0.07, 11.6, 0.01), "MSJ_Tangga_Abu")
    railing_stainless_3bar(g, -21.1, -11.4, z_l2, -21.1, 1.7, z_l2, h=0.98)
    railing_stainless_3bar(g, -21.1, -11.4, z_l2, -16.4, -11.4, z_l2, h=0.98)
    # Kanopi pelindung serambi sholat SW di ketinggian plafon L2 (winding +Z ke atas & dua sisi, 100% solid dari atas & bawah!)
    g.bidang((-21.4, 1.8, 6.98), (-21.4, -11.4, 6.98), (-15.6, -11.4, 7.48), (-15.6, 1.8, 7.48), "MSJ_Atap_Gelap")
    g.bidang((-21.4, -11.4, 6.92), (-21.4, 1.8, 6.92), (-15.6, 1.8, 7.42), (-15.6, -11.4, 7.42), "MSJ_Baja_Putih")
    g.kotak((-21.4, -4.8, 6.94), (0.14, 13.3, 0.14), "MSJ_Baja_Putih")
    g.kotak((-18.5, 1.8, 7.20), (5.8, 0.14, 0.14), "MSJ_Baja_Putih", R=(0, -4.9, 0))
    g.kotak((-18.5, -11.4, 7.20), (5.8, 0.14, 0.14), "MSJ_Baja_Putih", R=(0, -4.9, 0))
    for py_sw in (-11.0, -6.8, -2.5, 1.5):
        g.silinder((-21.1, py_sw, z_l2), (-21.1, py_sw, 6.95), 0.085, "MSJ_Baja_Putih", 10)
        g.batang((-21.1, py_sw, 6.92), (-15.8, py_sw, 7.42), 0.06, 0.06, "MSJ_Baja_Putih")
    # Tangga lurus lebar naik dari parkir barat MERR ke serambi sholat SW L2 (18 anak tangga, sv_01!)
    tangga(g, (-18.8, 7.4, 0.14), (0, -1), 4.8, 18, "MSJ_Tangga_Abu", tanjak=0.214, injak=0.31)
    railing_stainless_3bar(g, -21.2, 7.4, 0.14, -21.2, 1.8, z_l2, h=0.95)
    railing_stainless_3bar(g, -16.4, 7.4, 0.14, -16.4, 1.8, z_l2, h=0.95)

    # Koridor beratap putih KIRI berbentuk huruf L (persis sat_z20_zoom & drone_03!):
    # Bagian 1: turun dari depan paviliun kiri (-15.2, tidak menabrak planter) melewati kiri menara ke tepi bawah (-36.5)
    for sy0, sy1, z_fl in [(-36.5, -29.8, 1.45), (-29.8, -22.6, 2.75), (-22.6, -15.2, 4.00)]:
        sz_r = z_fl + 2.85
        wx, ww = -11.4, 3.0
        g.lempeng(persegi(wx - ww / 2, sy0, wx + ww / 2, sy1), sz_r, sz_r + 0.16, "MSJ_Putih")
        for py_p in (sy0 + 0.35, sy1 - 0.35):
            for px_p in (wx - ww / 2 + 0.14, wx + ww / 2 - 0.14):
                g.silinder((px_p, py_p, z_fl), (px_p, py_p, sz_r), 0.065, "MSJ_Baja_Putih", 8)
    # Bagian 2: belok 90° memanjang tepat di depan tepi bawah tangga (Y = -42.0..-39.2, bersih tanpa menabrak tangga!)
    g.lempeng(persegi(-14.5, -42.0, 2.5, -39.2), 3.05, 3.22, "MSJ_Putih")
    for px_b in np.linspace(-14.0, 2.0, 5):
        for py_b in (-41.8, -39.4):
            g.silinder((px_b, py_b, 0.14), (px_b, py_b, 3.05), 0.065, "MSJ_Baja_Putih", 8)

    # ================================================================== 7. SISI KANAN (NE / FKM — SERAMBI SHOLAT SAMPING L2 + KANOPI 4-BAY + KOMPLEKS KANAN!)
    # 7A. Podium Lantai 1 + SERAMBI SHOLAT SAMPING LANTAI 2 (Z = 4.00 m) di bawah kanopi 4-bay (persis drone_08 & drone_09!)
    # Podium/teras lantai 2 datar & bersih setinggi ruang sholat utama (Z = 4.00 m, X = +14.0..+24.2, Y = -6.0..+9.0)
    tapak(g, t, persegi(14.5, -6.0, 24.2, 9.0), z_l2, "MSJ_Plaza_Krem", "MSJ_Slate_Gelap", z0=0.14)
    # Ruang wudhu/aula lantai 1 & kolonade putih di bawah podium serambi sholat NE (Z = 0.14..4.00 m)
    g.balok((15.0, -5.4, 0.14), (22.6, 8.2, z_l2 - 0.18), "MSJ_Putih_Krem")
    for py_c1 in np.linspace(-4.5, 7.8, 5):
        g.silinder((23.8, py_c1, 0.14), (23.8, py_c1, z_l2), 0.24, "MSJ_Putih", 14)
        g.kotak((22.65, py_c1, 1.95), (0.12, 2.0, 2.3), "MSJ_Kaca_Gelap")
    # Garis shaf sholat di lantai teras sholat NE (Z = 4.01 m) + railing stainless 3-bar keliling tepi luar!
    for gx_sh in (17.6, 19.0, 20.4, 21.8, 23.0):
        g.kotak((gx_sh, 1.5, z_l2 + 0.012), (0.07, 13.8, 0.01), "MSJ_Tangga_Abu")
    railing_stainless_3bar(g, 24.1, -5.8, z_l2, 24.1, 8.9, z_l2, h=0.98)
    railing_stainless_3bar(g, 14.8, 8.9, z_l2, 24.1, 8.9, z_l2, h=0.98)

    # Kanopi membran lengkung 4-bay menaungi serambi sholat L2 — kolom berdiri di LANTAI 2 (Z = 4.00 -> 7.05 m, bukan tiang jangkung ke tanah!)
    n_vault = 4
    n_arc_v = 10
    for vb in range(n_vault):
        y0_v = -5.6 + vb * 3.6
        y1_v = y0_v + 3.55
        ym_v = (y0_v + y1_v) * 0.5
        ry_v = (y1_v - y0_v) * 0.5
        for k in range(n_arc_v):
            a0 = math.pi * k / n_arc_v
            a1 = math.pi * (k + 1) / n_arc_v
            ya, za = ym_v - ry_v * math.cos(a0), 7.05 + 0.95 * math.sin(a0)
            yb, zb = ym_v - ry_v * math.cos(a1), 7.05 + 0.95 * math.sin(a1)
            x_in_a = max(11.5, math.sqrt(max(0.0, R_drum ** 2 - ya ** 2)) - 0.5)
            x_in_b = max(11.5, math.sqrt(max(0.0, R_drum ** 2 - yb ** 2)) - 0.5)
            g.bidang((x_in_a, ya, za + 0.20), (24.2, ya, za), (24.2, yb, zb), (x_in_b, yb, zb + 0.20), "MSJ_Kanopi_PTFE")
            g.batang((24.2, ya, za), (24.2, yb, zb), 0.055, 0.055, "MSJ_Baja_Putih")
        # Kolom baja putih pendek bertumpu di lantai 2 (Z = 4.00 -> 7.05 m) + balok tepi
        g.silinder((24.0, y0_v, z_l2), (24.0, y0_v, 7.08), 0.11, "MSJ_Baja_Putih", 10)
        g.batang((16.2, y0_v, 7.25), (24.0, y0_v, 7.05), 0.07, 0.07, "MSJ_Baja_Putih")
    g.silinder((24.0, -5.6 + n_vault * 3.6, z_l2), (24.0, -5.6 + n_vault * 3.6, 7.08), 0.11, "MSJ_Baja_Putih", 10)

    # 7B. Tangga Lebar Depan Serambi Sholat NE & Sayap Gedung Putih Kanan (persis drone_08 & sat_z20_zoom!)
    # Tangga lebar turun dari teras sholat NE (Y = -6.0..-10.5, Z = 4.00 -> 2.75 m) di kanan paviliun NE
    tapak(g, t, persegi(16.2, -16.5, 24.5, -5.8), 2.75, "MSJ_Plaza_Krem", "MSJ_Putih_Krem", z0=0.14)
    tangga(g, (20.3, -8.4, 2.75), (0, 1), 7.6, 8, "MSJ_Plaza_Krem", tanjak=0.156, injak=0.30)
    # Sayap bangunan putih L-shape beratap datar bertingkat (Wudhu Wanita / Sekretariat / Ruang Serbaguna)
    g.balok((17.0, -17.8, 0.14), (25.2, -11.5, 7.20), "MSJ_Putih")
    g.lempeng(persegi(16.85, -17.95, 25.35, -11.35), 7.12, 7.36, "MSJ_Putih_Krem")
    g.lempeng(persegi(17.3, -17.5, 24.9, -11.8), 7.05, 7.14, "MSJ_Beton_Atap")
    # Jendela pita kaca gelap di sayap kanan
    g.kotak((25.25, -14.6, 5.4), (0.14, 4.8, 1.9), "MSJ_Kaca_Gelap")
    g.kotak((21.1, -17.85, 5.4), (5.2, 0.14, 1.9), "MSJ_Kaca_Gelap")

    # 7C. Kompleks Bangunan & Selasar Kanan Bertingkat memanjang sepanjang plaza (X = +14.8..+25.5, Y = -32.5..-17.5, persis sat_z20_zoom!)
    # Blok selasar/kantin bertingkat putih 2-trap + patio payung taman merah & biru di pojok kanan!
    g.balok((15.8, -26.8, 0.14), (24.8, -17.8, 5.65), "MSJ_Putih")
    g.lempeng(persegi(15.65, -26.95, 24.95, -17.65), 5.58, 5.80, "MSJ_Putih_Krem")
    g.balok((15.8, -33.2, 0.14), (22.6, -26.8, 4.45), "MSJ_Putih")
    g.lempeng(persegi(15.65, -33.35, 22.75, -26.65), 4.38, 4.58, "MSJ_Putih_Krem")
    # Bukaan lengkung/kaca selasar menghadap taman plaza (-X)
    for ky_r in (-20.2, -23.6, -29.8):
        g.kotak((15.75, ky_r, 3.65), (0.14, 2.4, 2.3), "MSJ_Kaca_Gelap")
    # Gazebo atap gelap persegi di antara paviliun kanan & taman air mancur (terlihat jelas di sat_z20_zoom!)
    g.balok((11.5, -19.2, 4.00), (15.2, -15.4, 4.18), "MSJ_Plaza_Krem")
    g.lempeng(persegi(11.3, -19.4, 15.4, -15.2), 6.75, 6.95, "MSJ_Atap_Gelap")
    for gx_p in (11.6, 15.1):
        for gy_p in (-19.1, -15.5):
            g.silinder((gx_p, gy_p, 4.00), (gx_p, gy_p, 6.78), 0.08, "MSJ_Baja_Putih", 8)

    # 7D. Rotunda / Gazebo Terbuka Bundar Putih + Payung Biru/Merah di Pojok Kanan Bawah (terpisah bersih dari sayap kanan!)
    rx_rot, ry_rot = 26.5, -30.8
    g.silinder((rx_rot, ry_rot, 0.14), (rx_rot, ry_rot, 3.15), 2.95, "MSJ_Putih", 28)
    g.silinder((rx_rot, ry_rot, 0.30), (rx_rot, ry_rot, 3.25), 2.58, "MSJ_Plaza_Krem", 28)
    g.kotak((rx_rot, ry_rot, 3.22), (5.7, 0.30, 0.24), "MSJ_Putih", R=(0, 0, 45))
    g.kotak((rx_rot, ry_rot, 3.22), (5.7, 0.30, 0.24), "MSJ_Putih", R=(0, 0, -45))
    payung_taman(g, 26.6, -21.5, 0.14, "MSJ_Payung_Merah", 1.40)
    payung_taman(g, 27.2, -24.5, 0.14, "MSJ_Payung_Merah", 1.35)
    payung_taman(g, 29.8, -28.8, 0.14, "MSJ_Payung_Biru", 1.35)
    payung_taman(g, 28.4, -34.2, 0.14, "MSJ_Payung_Biru", 1.35)

    # Koridor tengah-kanan (jalur pejalan kaki di antara palem & taman air mancur)
    for sy0, sy1, z_fl in [(-36.5, -29.8, 1.45), (-29.8, -23.0, 2.75)]:
        sz_r = z_fl + 2.85
        wx, ww = 6.2, 2.5
        g.lempeng(persegi(wx - ww / 2 + 0.08, sy0 + 0.06, wx + ww / 2 - 0.08, sy1 - 0.06), sz_r + 0.08, sz_r + 0.14, "MSJ_Kanopi_Kaca")
        g.kotak((wx - ww / 2 + 0.05, (sy0 + sy1) * 0.5, sz_r + 0.05), (0.10, sy1 - sy0, 0.12), "MSJ_Baja_Putih")
        g.kotak((wx + ww / 2 - 0.05, (sy0 + sy1) * 0.5, sz_r + 0.05), (0.10, sy1 - sy0, 0.12), "MSJ_Baja_Putih")
        for py_p in (sy0 + 0.35, sy1 - 0.35):
            for px_p in (wx - ww / 2 + 0.12, wx + ww / 2 - 0.12):
                g.silinder((px_p, py_p, z_fl), (px_p, py_p, sz_r), 0.06, "MSJ_Baja_Putih", 8)

    # Taman & Air Mancur Klasik KOLAM BUNDAR di sisi kanan tangga atas (X = 11.4, Y = -23.0, persis drone_04 & drone_08!)
    fx, fy, fz = 11.4, -23.0, 2.75
    tapak(g, t, persegi(8.4, -26.2, 14.8, -19.8), fz + 0.12, "MSJ_Rumput", "MSJ_Slate_Gelap", z0=fz)
    g.silinder((fx, fy, fz + 0.10), (fx, fy, fz + 0.62), 1.65, "MSJ_Batu_Mancur", 28)
    g.silinder((fx, fy, fz + 0.45), (fx, fy, fz + 0.66), 1.42, "MSJ_Air", 28)
    g.bubut([
        (0.46, 0.0), (0.36, 0.24), (0.24, 0.92), (0.88, 1.18), (0.98, 1.38),
        (0.86, 1.46), (0.22, 1.42), (0.20, 2.18), (0.50, 2.38), (0.56, 2.54),
        (0.42, 2.60), (0.14, 2.68), (0.05, 2.92)
    ], "MSJ_Batu_Mancur", 24, (fx, fy, fz + 0.56))

    # Monumen Dinding Batu Slate "MASJID ULUL 'AZMI" + Menara Lampu 6-Bintang (drone_10!)
    sx_m, sy_m, sz_m = -16.8, -39.5, 0.14
    g.balok((sx_m - 3.2, sy_m, sz_m), (sx_m + 3.2, sy_m + 0.45, sz_m + 2.35), "MSJ_Slate_Gelap")
    m_sign = Muka(g, t, (sx_m - 3.2, sy_m), (sx_m + 3.2, sy_m), sz_m)
    m_sign.tulis("MASJID ULUL 'AZMI", 3.2, 1.55, 0.46, "MSJ_Stainless", tebal=0.06, n=0.04, lebar_maks=5.6)
    lx_t, ly_t = sx_m - 3.65, sy_m + 0.12
    g.balok((lx_t - 0.32, ly_t - 0.32, sz_m), (lx_t + 0.32, ly_t + 0.32, sz_m + 2.65), "MSJ_Putih")
    g.kotak((lx_t, ly_t - 0.33, sz_m + 1.32), (0.48, 0.04, 2.45), "MSJ_Interior_Gelap")
    for s_k in range(6):
        g.kotak((lx_t, ly_t - 0.35, sz_m + 0.28 + s_k * 0.40), (0.36, 0.04, 0.30), "MSJ_Putih", R=(0, 45, 0))
    for s_i, rx_s in enumerate(np.linspace(sx_m - 2.4, sx_m + 2.4, 5)):
        semak_tropis_halus(g, (rx_s, sy_m - 0.45, sz_m), 0.38, 0.38, "MSJ_Daun_Hijau", "MSJ_Daun_Hijau_2", seed=350 + s_i)

    # 6 Planter palem di klaster tengah-kanan plaza (persis pola klaster palem di sat_z20_zoom!)
    palm_spots = [
        (-4.0, -33.2, 1.45), ( 1.8, -33.6, 1.45), ( 9.8, -33.6, 1.45),
        (-1.4, -27.2, 2.75), ( 4.2, -27.4, 2.75), (10.5, -28.8, 2.75),
    ]
    for px_p, py_p, pz_p in palm_spots:
        g.balok((px_p - 0.90, py_p - 0.90, pz_p), (px_p + 0.90, py_p + 0.90, pz_p + 0.45), "MSJ_Slate_Gelap")
        g.balok((px_p - 0.78, py_p - 0.78, pz_p + 0.40), (px_p + 0.78, py_p + 0.78, pz_p + 0.48), "MSJ_Rumput")

    objek("Masjid_Ulul_Azmi_Mesh", g, akar)

    # ================================================================== 8. VEGETASI DETAIL `models/kota/glb_v2/`
    palem_glb = GLB_V2_DIR / "alam" / "palem_raja_detail.glb"
    instance_glb_prop(
        palem_glb, akar,
        [(px, py, pz + 0.40, (idx * 67) % 360, 0.62) for idx, (px, py, pz) in enumerate(palm_spots)],
    )
    pohon_glb = GLB_V2_DIR / "alam" / "pohon_peneduh_detail.glb"
    instance_glb_prop(
        pohon_glb, akar,
        [
            (-24.5, -23.0, 0.10, 30.0, 1.05),
            (-26.0, -10.0, 0.10, 140.0, 1.08),
            (-22.5,  16.5, 0.10, 210.0, 1.05),
            ( 28.5, -18.0, 0.10, 85.0, 1.05),
            ( 27.5,  14.0, 0.10, 290.0, 1.08),
        ],
    )

    return akar


def export_and_render():
    kit.bersih()
    kit.AKTIF["t"] = DETAIL
    buat_masjid_ulul_azmi_v3(DETAIL)

    out_glb = OUT_DIR / "masjid_ulul_azmi_detail.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(out_glb),
        export_format='GLB',
        export_yup=True,
        export_materials='EXPORT',
        export_texcoords=True,
        export_normals=True,
    )
    print(f"[UNAIR] Exported {out_glb} ({out_glb.stat().st_size / 1024:.0f} KB)")
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT_DIR / "masjid_ulul_azmi_detail.blend"))

    render_dir = OUT_DIR / "renders" / "masjid"
    render_dir.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.exposure = -0.45
    try:
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass

    world = bpy.data.worlds.new("Sky_Masjid")
    scene.world = world
    wnt = world.node_tree
    wnt.nodes.clear()
    wout = wnt.nodes.new("ShaderNodeOutputWorld")
    wbg = wnt.nodes.new("ShaderNodeBackground")
    wbg.inputs["Strength"].default_value = 0.24
    sky = wnt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_disc = False
    sky.sun_elevation = math.radians(42)
    sky.sun_rotation = math.radians(35)
    wnt.links.new(sky.outputs["Color"], wbg.inputs["Color"])
    wnt.links.new(wbg.outputs["Background"], wout.inputs["Surface"])

    sun = bpy.data.lights.new("Sun", type='SUN')
    sun.energy = 3.0
    sun.angle = math.radians(1.2)
    sun_o = bpy.data.objects.new("Sun", sun)
    sun_o.rotation_euler = (math.radians(42), math.radians(15), math.radians(-32))
    scene.collection.objects.link(sun_o)

    cam = bpy.data.cameras.new("Cam")
    cam.lens = 28
    cam.clip_end = 1000
    cam_o = bpy.data.objects.new("Cam", cam)
    scene.collection.objects.link(cam_o)
    scene.camera = cam_o

    from mathutils import Vector
    def shoot(pos, tgt, name, lens=28):
        cam.lens = lens
        cam_o.location = Vector(pos)
        cam_o.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = str(render_dir / name)
        bpy.ops.render.render(write_still=True)
        print(f"[UNAIR] Rendered {scene.render.filepath}")

    shoot((0.0, -56.0, 5.5), (0.0, -8.0, 9.5), "01_front_plaza.png", lens=28)
    shoot((-38.0, -54.0, 28.0), (2.0, -10.0, 7.5), "02_aerial_34_hero.png", lens=28)
    shoot((12.5, -24.5, 6.2), (12.8, -13.4, 7.2), "03_closeup_arch_krawangan.png", lens=34)
    shoot((46.0, -34.0, 24.0), (8.0, -12.0, 6.0), "05_east_right_complex.png", lens=26)
    shoot((-46.0, -6.0, 18.0), (-4.0, -6.0, 7.0), "06_west_left_side.png", lens=26)
    shoot((0.0, 44.0, 24.0), (0.0, 0.0, 9.0), "07_rear_roof_top_check.png", lens=26)
    shoot((4.0, -12.0, 88.0), (4.0, -11.9, 0.0), "08_topdown_satellite_match.png", lens=32)
    shoot((34.0, 16.0, 12.5), (17.0, 1.0, 5.8), "09_closeup_ne_prayer_terrace.png", lens=32)
    shoot((-32.0, 12.0, 9.5), (-17.0, -4.0, 5.5), "10_closeup_sw_prayer_terrace.png", lens=32)


if __name__ == "__main__":
    export_and_render()
