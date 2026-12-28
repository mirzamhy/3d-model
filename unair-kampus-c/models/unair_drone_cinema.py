r"""
UNAIR Kampus C — Epic Golden-Hour Cinematic Drone Production Pipeline (Blender 5.2 LTS)

Modes:
  --build              Build upgraded AAA PBR cinematic masterplan -> models/unair_kampus_c_drone.blend
  --preview            Render 12 keyframe storyboard checks (start + mid of all 6 shots, 1920x816)
  --render [1,2,...]   Render full 24 fps Cinemascope (1920x816) drone animation frames (resumable)

Example:
  & "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --factory-startup -b --python "C:\Mirza Personal\3d-studio-lab\unair-kampus-c\models\unair_drone_cinema.py" -- --build --preview
"""
import json
import math
import os
import random
import sys
import time
import bpy
import bmesh
from mathutils import Matrix, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import build_unair_kampus_c as base

PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
REPO_DIR = os.path.dirname(PROJECT_DIR)
GLB_V2_ALAM = os.path.join(REPO_DIR, "models", "kota", "glb_v2", "alam")
GEDUNG_DIR = os.path.join(SCRIPT_DIR, "gedung")
DRONE_BLEND = os.path.join(SCRIPT_DIR, "unair_kampus_c_drone.blend")
VIDEO_DIR = os.path.join(SCRIPT_DIR, "drone_video")
PREVIEW_DIR = os.path.join(VIDEO_DIR, "storyboard_preview")
FRAMES_DIR = os.path.join(VIDEO_DIR, "frames")

FPS = 24
RES_X = 1920
RES_Y = 816  # 2.35:1 Anamorphic Cinemascope (cleanly letterboxed into 1920x1080 Full HD in ffmpeg)

# Updated exact clip bounds accommodating V3/V4/V5 wings (Rektorat Balairung, Masjid NE rotunda, NANO south annex, NANI east skylight)
GEDUNG_DETAIL_CINEMA = [
    ("Rektorat",         "rektorat_unair_detail.glb",   -212.0, -249.2, -55.0, (-42.0, -56.0, 42.0, 88.0)),
    ("Masjid_Ulul_Azmi", "masjid_ulul_azmi_detail.glb", -314.6, -203.7,  64.0, (-26.0, -46.0, 30.5, 22.0)),
    ("GKB_NANO",         "gkb_nano_detail.glb",         -117.9,   77.1, -98.2, (-30.0, -40.0, 48.0, 37.5)),
    ("Gedung_NANI",      "gedung_nani_detail.glb",      -142.7,  -44.4, -98.2, (-30.0, -40.0, 30.0, 37.0)),
    ("ACC",              "acc_unair_detail.glb",        -232.98, 202.45,  0.0, (-78.0, -70.0, 76.0, 44.0)),
]

# Golden Hour Sun Direction: Late-Afternoon Surabaya WNW Cross-Light (elevation 16.5 deg, azimuth 298 deg)
# Throws dramatic 60-degree sculptural shadows across Danau Cinta, Rektorat plaza, Masjid lattice, Malioboro, NANI/NANO & ACC!
SUN_ELEV_DEG = 16.5
SUN_AZIMUTH_DEG = 298.0  # Compass bearing from North clockwise (298 deg = WNW dramatic golden cross-light!)


# ============================================================================
# 1. AAA PBR MATERIAL ENHANCEMENT (WATER, GLASS, ROADS, ROOFS, FOLIAGE, LAMPS)
# ============================================================================

def _ensure_bsdf(mat):
    if not mat or not mat.node_tree:
        return None, None
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    return mat.node_tree, bsdf


def upgrade_campus_pbr_materials(mats):
    """Elevate every masterplan material to film-grade PBR with roughness breakup, specular reflections & SSS."""

    # 1. DANAU CINTA WATER: Deep emerald-navy Fresnel mirror with DUAL-LAYER ANIMATED RIPPLES!
    w_mat = mats["water"]
    nt, bsdf = _ensure_bsdf(w_mat)
    if nt and bsdf:
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (0.008, 0.036, 0.034, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.038
        bsdf.inputs["IOR"].default_value = 1.333
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.85
            bsdf.inputs["Coat Roughness"].default_value = 0.018
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.72

        tc = nt.nodes.new("ShaderNodeTexCoord")
        # Layer A: Broad wind swells drifting NE
        map_a = nt.nodes.new("ShaderNodeMapping")
        map_a.name = "WaterDriftA"
        n_a = nt.nodes.new("ShaderNodeTexNoise")
        n_a.inputs["Scale"].default_value = 0.14
        n_a.inputs["Detail"].default_value = 6.0
        n_a.inputs["Roughness"].default_value = 0.52
        # Layer B: Fine sunlit capillary ripples drifting SE
        map_b = nt.nodes.new("ShaderNodeMapping")
        map_b.name = "WaterDriftB"
        n_b = nt.nodes.new("ShaderNodeTexNoise")
        n_b.inputs["Scale"].default_value = 1.45
        n_b.inputs["Detail"].default_value = 9.0
        n_b.inputs["Roughness"].default_value = 0.62

        add_n = nt.nodes.new("ShaderNodeMath")
        add_n.operation = "MULTIPLY_ADD"
        add_n.inputs[1].default_value = 0.58
        add_b = nt.nodes.new("ShaderNodeMath")
        add_b.operation = "MULTIPLY"
        add_b.inputs[1].default_value = 0.42

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.115
        bump.inputs["Distance"].default_value = 0.045

        nt.links.new(tc.outputs["Object"], map_a.inputs["Vector"])
        nt.links.new(tc.outputs["Object"], map_b.inputs["Vector"])
        nt.links.new(map_a.outputs["Vector"], n_a.inputs["Vector"])
        nt.links.new(map_b.outputs["Vector"], n_b.inputs["Vector"])
        nt.links.new(n_b.outputs["Fac"], add_b.inputs[0])
        nt.links.new(n_a.outputs["Fac"], add_n.inputs[0])
        nt.links.new(add_b.outputs["Value"], add_n.inputs[2])
        nt.links.new(add_n.outputs["Value"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # 2. ARCHITECTURAL GLASS (OSM faculties & skylights): Crisp sky-reflecting tinted glazing
    for gk, col, rough, met in [
        ("glass",    (0.032, 0.072, 0.115, 1.0), 0.045, 0.22),
        ("skylight", (0.055, 0.135, 0.220, 1.0), 0.035, 0.30),
    ]:
        nt, bsdf = _ensure_bsdf(mats[gk])
        if bsdf:
            bsdf.inputs["Base Color"].default_value = col
            bsdf.inputs["Roughness"].default_value = rough
            bsdf.inputs["Metallic"].default_value = met
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.95
                bsdf.inputs["Coat Roughness"].default_value = 0.02

    # 3. ASPHALT & MALIOBORO PAVING: Macro roughness breakup so low sun glints naturally off roads/tiles
    for rk, r_lo, r_hi, sc_n in [
        ("asphalt",          0.46, 0.84, 0.09),
        ("paving_malioboro", 0.36, 0.72, 0.14),
        ("paving_light",     0.48, 0.80, 0.12),
        ("paving_dark",      0.44, 0.78, 0.11),
    ]:
        nt, bsdf = _ensure_bsdf(mats[rk])
        if nt and bsdf:
            tc = nt.nodes.new("ShaderNodeTexCoord")
            ns = nt.nodes.new("ShaderNodeTexNoise")
            ns.inputs["Scale"].default_value = sc_n
            ns.inputs["Detail"].default_value = 5.0
            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.inputs["From Min"].default_value = 0.25
            mr.inputs["From Max"].default_value = 0.75
            mr.inputs["To Min"].default_value = r_lo
            mr.inputs["To Max"].default_value = r_hi
            nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
            nt.links.new(ns.outputs["Fac"], mr.inputs["Value"])
            nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

    # 4. TERRACOTTA ROOFS: Rich weathered tile sheen & warm hue variation
    for tk in ("terracotta", "rektorat_roof"):
        nt, bsdf = _ensure_bsdf(mats[tk])
        if nt and bsdf:
            bsdf.inputs["Roughness"].default_value = 0.56
            if "Coat Weight" in bsdf.inputs:
                bsdf.inputs["Coat Weight"].default_value = 0.12
                bsdf.inputs["Coat Roughness"].default_value = 0.45

    # 5. TROPICAL GRASS & TREE CANOPIES: Multi-tone organic color breakup + golden backlit SSS!
    for gk, c_a, c_b, sc_g, sss in [
        ("grass",    (0.055, 0.145, 0.018, 1.0), (0.115, 0.225, 0.032, 1.0), 0.022, 0.0),
        ("turf",     (0.085, 0.265, 0.045, 1.0), (0.145, 0.340, 0.068, 1.0), 0.045, 0.0),
        ("canopy1",  (0.028, 0.095, 0.018, 1.0), (0.072, 0.175, 0.034, 1.0), 0.32,  0.24),
        ("canopy2",  (0.058, 0.165, 0.028, 1.0), (0.135, 0.255, 0.052, 1.0), 0.36,  0.28),
        ("tabebuya", (0.760, 0.360, 0.520, 1.0), (0.940, 0.640, 0.760, 1.0), 0.45,  0.30),
    ]:
        nt, bsdf = _ensure_bsdf(mats[gk])
        if nt and bsdf:
            tc = nt.nodes.new("ShaderNodeTexCoord")
            n1 = nt.nodes.new("ShaderNodeTexNoise")
            n1.inputs["Scale"].default_value = sc_g
            n1.inputs["Detail"].default_value = 7.0
            n1.inputs["Roughness"].default_value = 0.65
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.inputs[6].default_value = c_a
            mix.inputs[7].default_value = c_b
            nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
            nt.links.new(n1.outputs["Fac"], mix.inputs[0])
            # For grass/turf that already has diffuse texture, multiply tint gently; for canopies add crisp leafy micro-detail!
            if gk in ("canopy1", "canopy2", "tabebuya"):
                n_leaf = nt.nodes.new("ShaderNodeTexNoise")
                n_leaf.inputs["Scale"].default_value = 3.6
                n_leaf.inputs["Detail"].default_value = 12.0
                n_leaf.inputs["Roughness"].default_value = 0.78
                mix_l = nt.nodes.new("ShaderNodeMix")
                mix_l.data_type = "RGBA"
                mix_l.blend_type = "MULTIPLY"
                mix_l.inputs[0].default_value = 0.42
                nt.links.new(tc.outputs["Object"], n_leaf.inputs["Vector"])
                nt.links.new(mix.outputs[2], mix_l.inputs[6])
                nt.links.new(n_leaf.outputs["Color"], mix_l.inputs[7])
                nt.links.new(mix_l.outputs[2], bsdf.inputs["Base Color"])
                bsdf.inputs["Roughness"].default_value = 0.62
                if "Subsurface Weight" in bsdf.inputs:
                    bsdf.inputs["Subsurface Weight"].default_value = sss
                if "Subsurface Scale" in bsdf.inputs:
                    bsdf.inputs["Subsurface Scale"].default_value = 0.18
                bump = nt.nodes.new("ShaderNodeBump")
                bump.inputs["Strength"].default_value = 0.82
                bump.inputs["Distance"].default_value = 0.32
                nt.links.new(n_leaf.outputs["Fac"], bump.inputs["Height"])
                nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
            else:
                # Blend procedural macro turf breakup with existing grass image texture
                bc = bsdf.inputs["Base Color"]
                if bc.is_linked:
                    orig_sock = bc.links[0].from_socket
                    mul = nt.nodes.new("ShaderNodeMix")
                    mul.data_type = "RGBA"
                    mul.blend_type = "MULTIPLY"
                    mul.inputs[0].default_value = 0.65
                    nt.links.new(orig_sock, mul.inputs[6])
                    nt.links.new(mix.outputs[2], mul.inputs[7])
                    nt.links.new(mul.outputs[2], bc)
                else:
                    nt.links.new(mix.outputs[2], bc)

    # 6. WARM AMBER STREET LAMP GLOBES (Danau Cinta bridge + Malioboro promenade sparkle!)
    nt, bsdf = _ensure_bsdf(mats["lamp_globe"])
    if bsdf and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.80, 0.45, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 3.2


# ============================================================================
# 2. FULL-QUALITY HERO MOUNTING (1024px PBR + PERABOT + 21 ANIMATED FLAGS!)
# ============================================================================

def _iter_action_fcurves(action):
    """Blender 5.2 layered-action compatible F-curve iterator."""
    if not action:
        return
    if hasattr(action, "fcurves") and action.fcurves:
        for fc in action.fcurves:
            yield fc
    if hasattr(action, "layers"):
        for layer in action.layers:
            for strip in getattr(layer, "strips", []):
                for cb in getattr(strip, "channelbags", []):
                    for fc in getattr(cb, "fcurves", []):
                        yield fc


def _loop_flag_animations(objs):
    """Preserve and infinitely loop all Shape Key wave animations (18 Rektorat + 3 NANI)."""
    n_looped = 0
    for ob in objs:
        if ob.type != "MESH" or not ob.data or not ob.data.shape_keys:
            continue
        sk = ob.data.shape_keys
        ad = sk.animation_data
        if not ad:
            continue
        # Ensure NLA strips (if glTF importer pushed action to NLA) are active & repeating, or direct action cycles
        if ad.action:
            for fc in _iter_action_fcurves(ad.action):
                has_cyc = any(m.type == "CYCLES" for m in fc.modifiers)
                if not has_cyc:
                    mod = fc.modifiers.new(type="CYCLES")
                    mod.mode_before = "REPEAT"
                    mod.mode_after = "REPEAT"
            n_looped += 1
        elif ad.nla_tracks:
            for tr in ad.nla_tracks:
                for st in tr.strips:
                    st.repeat = 60.0
            n_looped += 1
    return n_looped


def mount_hero_cinema(col, d, g_site):
    """Import upgraded V3/V4/V5 hero GLB at FULL 1024px PBR quality with furniture, trees & live waving flags!"""
    nama, berkas, x, y, rot, (x0, y0, x1, y1) = d
    obj_lama_names = {o.name for o in bpy.data.objects}
    bpy.ops.import_scene.gltf(filepath=os.path.join(GEDUNG_DIR, berkas))
    baru_names = [o.name for o in bpy.data.objects if o.name not in obj_lama_names]
    bpy.context.view_layer.update()

    def top_part(o):
        while o.parent and o.parent.parent:
            o = o.parent
        return o

    # Find original GLB root names BEFORE removing anything
    root_names = [nm for nm in baru_names if bpy.data.objects[nm].parent is None]
    hero_root = bpy.data.objects.new(f"HeroCinema_{nama}", None)
    hero_root.location = (x, y, base.NAIK_TAPAK)
    hero_root.rotation_euler = (0.0, 0.0, math.radians(rot))
    col.objects.link(hero_root)

    # First collect names to prune (never remove while still iterating RNA refs)
    to_remove = []
    tapak_names = []
    for nm in baru_names:
        o = bpy.data.objects.get(nm)
        if not o or o.type != "MESH" or not o.data:
            continue
        part = top_part(o)
        if any(k in part.name for k in ("Vegetasi", "Perabot")):
            pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
            cx = 0.5 * (min(p.x for p in pts) + max(p.x for p in pts))
            cy = 0.5 * (min(p.y for p in pts) + max(p.y for p in pts))
            if not (x0 - 1.5 <= cx <= x1 + 1.5 and y0 - 1.5 <= cy <= y1 + 1.5):
                to_remove.append(nm)
                continue
        if "Tapak" in part.name:
            tapak_names.append(nm)

    # Clip 01_Tapak_* cleanly to masterplan footprint
    for nm in tapak_names:
        o = bpy.data.objects.get(nm)
        if not o or not o.data:
            continue
        me = o.data.copy()
        o.data = me
        inv_m = o.matrix_world.inverted()
        bm = bmesh.new()
        bm.from_mesh(me)
        for co, no in (
            ((x0, 0, 0), (-1, 0, 0)), ((x1, 0, 0), (1, 0, 0)),
            ((0, y0, 0), (0, -1, 0)), ((0, y1, 0), (0, 1, 0)),
        ):
            co_l = inv_m @ Vector(co)
            no_l = (inv_m.to_3x3().transposed().inverted() @ Vector(no)).normalized()
            bmesh.ops.bisect_plane(
                bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
                plane_co=co_l, plane_no=no_l, clear_outer=True,
            )
        bm.to_mesh(me)
        bm.free()

    # Now safely remove pruned outer props by name lookup
    for nm in to_remove:
        o = bpy.data.objects.get(nm)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)

    # Re-parent original roots under world-placed hero_root (preserving all local transforms & flag Shape Keys!)
    alive = [bpy.data.objects[nm] for nm in baru_names if nm in bpy.data.objects]
    for rnm in root_names:
        r = bpy.data.objects.get(rnm)
        if r:
            r.parent = hero_root
    # Relink into hero collection
    for o in alive:
        for old_c in list(o.users_collection):
            if old_c != col:
                old_c.objects.unlink(o)
        if col not in o.users_collection:
            col.objects.link(o)

    n_flags = _loop_flag_animations(alive)
    # Clean white perimeter curb matching NAIK_TAPAK
    g_site.b("curb_white").add_poly_extrude(
        [base.ke_dunia(d, *p) for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))],
        0.0, base.NAIK_TAPAK + 0.02,
    )
    print(f"  [HeroCinema] {nama}: {len(alive)} objs kept (pruned {len(to_remove)} outer props), {n_flags} live animated flags!")
    return hero_root


# ============================================================================
# 2b. REAL LEAFY TROPICAL FOREST (ZERO ROUND BLOB TREES!)
# ============================================================================

def _load_joined_tree_mesh(glb_path, name_prefix, tint_leaf_mult=None, tabebuya_mode=False, decimate_leaf_ratio=None):
    """Import a real leafy GLB_V2 tree, optionally decimate Tajuk cleanly, and join Batang+Tajuk into 1 GPU-instanced mesh.
    tabebuya_mode: False | 'pink' | 'white_pink'
    """
    before = {o.name for o in bpy.data.objects}
    bpy.ops.import_scene.gltf(filepath=glb_path)
    baru = [bpy.data.objects[nm] for nm in [o.name for o in bpy.data.objects] if nm not in before]
    bpy.context.view_layer.update()

    # Optional clean collapse decimation on high-res leafy Tajuk (preserves individual 3D leaf silhouettes!)
    if decimate_leaf_ratio is not None and decimate_leaf_ratio < 0.99:
        for o in baru:
            if o.type == "MESH" and o.data and "tajuk" in o.name.lower() and len(o.data.polygons) > 3500:
                mod = o.modifiers.new("DecLeaf", "DECIMATE")
                mod.ratio = decimate_leaf_ratio
                with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
                    bpy.ops.object.modifier_apply(modifier=mod.name)

    # Collect mesh objects and bake their world transforms into a single combined mesh
    bm_all = bmesh.new()
    mat_list = []
    mat_map = {}

    def _get_mat(orig_m):
        if orig_m is None:
            return 0
        key = orig_m.name
        if key in mat_map:
            return mat_map[key]
        m_copy = orig_m.copy()
        m_copy.name = f"{name_prefix}_{orig_m.name}"
        nt, bsdf = _ensure_bsdf(m_copy)
        if bsdf:
            is_leaf = any(k in orig_m.name.lower() for k in ("daun", "palem", "pelepah"))
            if is_leaf:
                if "Subsurface Weight" in bsdf.inputs:
                    bsdf.inputs["Subsurface Weight"].default_value = 0.34 if tabebuya_mode else 0.22
                if "Subsurface Scale" in bsdf.inputs:
                    bsdf.inputs["Subsurface Scale"].default_value = 0.16
                bsdf.inputs["Roughness"].default_value = 0.54 if tabebuya_mode else 0.58
                if tabebuya_mode:
                    # Gorgeous Surabaya blooming Tabebuya (rose-pink OR soft ivory-blush sakura variety!)
                    if tabebuya_mode == "white_pink":
                        c_map = {
                            "daun_a": (0.94, 0.72, 0.80, 1.0),
                            "daun_b": (0.99, 0.86, 0.90, 1.0),
                            "daun_c": (1.00, 0.95, 0.96, 1.0),
                        }
                        col = (0.98, 0.85, 0.89, 1.0)
                    else:
                        c_map = {
                            "daun_a": (0.84, 0.34, 0.54, 1.0),
                            "daun_b": (0.94, 0.56, 0.72, 1.0),
                            "daun_c": (0.98, 0.78, 0.86, 1.0),
                        }
                        col = (0.92, 0.50, 0.68, 1.0)
                    for ck, cv in c_map.items():
                        if ck in orig_m.name.lower():
                            col = cv
                            break
                    bc = bsdf.inputs["Base Color"]
                    for lk in list(bc.links):
                        nt.links.remove(lk)
                    bc.default_value = col
                elif tint_leaf_mult:
                    bc = bsdf.inputs["Base Color"]
                    if not bc.is_linked:
                        c0 = bc.default_value
                        bc.default_value = (
                            min(1.0, c0[0] * tint_leaf_mult[0]),
                            min(1.0, c0[1] * tint_leaf_mult[1]),
                            min(1.0, c0[2] * tint_leaf_mult[2]),
                            1.0,
                        )
                    else:
                        orig_s = bc.links[0].from_socket
                        mx = nt.nodes.new("ShaderNodeMix")
                        mx.data_type = "RGBA"
                        mx.blend_type = "MULTIPLY"
                        mx.inputs[0].default_value = 1.0
                        mx.inputs[7].default_value = (*tint_leaf_mult, 1.0)
                        nt.links.new(orig_s, mx.inputs[6])
                        nt.links.new(mx.outputs[2], bc)
        idx = len(mat_list)
        mat_list.append(m_copy)
        mat_map[key] = idx
        return idx

    for o in baru:
        if o.type != "MESH" or not o.data:
            continue
        me_tmp = o.data.copy()
        me_tmp.transform(o.matrix_world)
        slot_remap = [_get_mat(m) for m in me_tmp.materials] if me_tmp.materials else [0]
        bm_part = bmesh.new()
        bm_part.from_mesh(me_tmp)
        for f in bm_part.faces:
            f.material_index = slot_remap[min(f.material_index, len(slot_remap) - 1)]
        # Append into bm_all preserving vertices, faces & material indices
        v_map = [bm_all.verts.new(v.co) for v in bm_part.verts]
        uv_src = bm_part.loops.layers.uv.active
        uv_dst = bm_all.loops.layers.uv.verify()
        for f in bm_part.faces:
            try:
                nf = bm_all.faces.new([v_map[v.index] for v in f.verts])
                nf.material_index = f.material_index
                nf.smooth = f.smooth
                if uv_src:
                    for ls, ld in zip(f.loops, nf.loops):
                        ld[uv_dst].uv = ls[uv_src].uv
            except ValueError:
                pass
        bm_part.free()
        bpy.data.meshes.remove(me_tmp)

    for o in baru:
        bpy.data.objects.remove(o, do_unlink=True)

    # Ground mesh cleanly at Z = 0.00
    if bm_all.verts:
        z_min = min(v.co.z for v in bm_all.verts)
        if abs(z_min) > 1e-4:
            for v in bm_all.verts:
                v.co.z -= z_min

    me_out = bpy.data.meshes.new(f"Mesh_{name_prefix}")
    bm_all.to_mesh(me_out)
    bm_all.free()
    for m in mat_list:
        me_out.materials.append(m)
    return me_out


def build_leafy_campus_forest(col_forest, olah, tepi_danau, m_mid, mrot, m_len, mats):
    """Replace 100% of blobby/chunky trees with REAL individual-leaf pohon_peneduh_detail.glb (decimated) + Tabebuya + Royal Palms!"""
    p_det = os.path.join(GLB_V2_ALAM, "pohon_peneduh_detail.glb")
    p_low = os.path.join(GLB_V2_ALAM, "pohon_peneduh_semi.glb")
    p_palm = os.path.join(GLB_V2_ALAM, "palem_raja_semi.glb")

    # Real individual-leaf 3D foliage cards (identical species/realism to our 5 hero buildings, tuned for fast GPU animation!)
    me_leaf_emerald = _load_joined_tree_mesh(p_det, "TreeLeaf_Emerald", tint_leaf_mult=(0.90, 0.98, 0.86), decimate_leaf_ratio=0.14)
    me_leaf_olive   = _load_joined_tree_mesh(p_det, "TreeLeaf_Olive",   tint_leaf_mult=(1.08, 1.04, 0.78), decimate_leaf_ratio=0.14)
    me_leaf_deep    = _load_joined_tree_mesh(p_det, "TreeLeaf_Deep",    tint_leaf_mult=(0.76, 0.88, 0.76), decimate_leaf_ratio=0.14)
    me_leaf_tabeb_p = _load_joined_tree_mesh(p_det, "TreeLeaf_TabebuyaPink",  tabebuya_mode="pink",       decimate_leaf_ratio=0.14)
    me_leaf_tabeb_w = _load_joined_tree_mesh(p_det, "TreeLeaf_TabebuyaBlush", tabebuya_mode="white_pink", decimate_leaf_ratio=0.14)
    me_bg_emerald   = _load_joined_tree_mesh(p_low, "TreeBg_Emerald",   tint_leaf_mult=(0.86, 0.94, 0.82), decimate_leaf_ratio=0.32)
    me_bg_olive     = _load_joined_tree_mesh(p_low, "TreeBg_Olive",     tint_leaf_mult=(1.04, 1.00, 0.78), decimate_leaf_ratio=0.32)
    me_palm         = _load_joined_tree_mesh(p_palm, "PalmRaja_Semi",   tint_leaf_mult=(0.95, 1.00, 0.88))

    rng = random.Random(20261228)
    counts = {"hero_leaf": 0, "tabebuya": 0, "palm": 0, "bg_leaf": 0, "bush": 0}
    hero_choices = [me_leaf_emerald, me_leaf_olive, me_leaf_deep]
    bg_choices = [me_bg_emerald, me_bg_olive]
    tabeb_choices = [me_leaf_tabeb_p, me_leaf_tabeb_p, me_leaf_tabeb_w]
    tabeb_centers = []  # Track exact blooming Tabebuya positions for fallen petals & falling-petal emitter zones!

    for n, (tx, ty, r) in enumerate(olah["pohon"]):
        if base.di_lahan_detail(tx, ty, 0.65 * r):
            continue
        u, v = (mrot.transposed() @ Vector((tx - m_mid.x, ty - m_mid.y, 0.0))).xy
        if abs(u) < m_len * 0.5 + 4.0 and abs(v) < 13.8:
            continue  # Keep BOTH Malioboro asphalt lanes, center lamp colonnade & sidewalks 100% clear!
        # Keep camera sightline over Danau Cinta bridge & causeways unobstructed
        if -354.0 <= tx <= -262.0 and -354.0 <= ty <= -284.0:
            ax, ay = 86.8, 64.0
            alen = math.hypot(ax, ay)
            perp = abs((tx + 351.3) * (-ay / alen) + (ty + 350.0) * (ax / alen))
            if perp < 7.2:
                continue

        dekat_danau = any(math.hypot(tx - p[0], ty - p[1]) < 24.0 for p in tepi_danau)
        dekat_rektorat_danau = (math.hypot(tx - (-252.0), ty - (-285.0)) < 68.0)
        in_core_campus = (tx < 110.0 and -470.0 < ty < 350.0)

        # Native canopy radius of pohon_peneduh_detail is ~4.45 m
        sc_min = 0.62 if in_core_campus else 0.78
        sc_base = max(sc_min, min(1.42, (r / 4.25) * rng.uniform(0.92, 1.14)))
        sx = sc_base * rng.uniform(0.92, 1.08)
        sy = sc_base * rng.uniform(0.92, 1.08)
        sz = sc_base * rng.uniform(0.90, 1.14)
        rz = rng.uniform(0.0, math.tau)

        if (dekat_rektorat_danau and n % 2 == 0) or (dekat_danau and n % 3 == 0):
            me = rng.choice(tabeb_choices)
            counts["tabebuya"] += 1
            tabeb_centers.append((tx, ty, 5.5 * sz))
        elif dekat_danau and n % 5 == 0:
            me = me_palm
            sx = sy = sz = rng.uniform(0.78, 1.05)
            counts["palm"] += 1
        elif in_core_campus:
            me = rng.choice(hero_choices)
            counts["hero_leaf"] += 1
        else:
            me = rng.choice(bg_choices)
            counts["bg_leaf"] += 1

        ob = bpy.data.objects.new(f"Tree_{n:04d}", me)
        ob.location = (tx, ty, 0.06)
        ob.rotation_euler = (rng.uniform(-0.04, 0.04), rng.uniform(-0.04, 0.04), rz)
        ob.scale = (sx, sy, sz)
        if not in_core_campus:
            ob.visible_shadow = False
        col_forest.objects.link(ob)

    # CURATED BLOOMING TABEBUYA GROVE ALONG DANAU CINTA & DEPAN REKTORAT!
    # Carefully frames left/right flanks of Plaza Depan Rektorat & lakeside walk without blocking flags, signage or bridge axis!
    d_rek = GEDUNG_DETAIL_CINEMA[0]
    curated_tabebuya = [
        # Depan Rektorat & NE Danau Cinta shoreline (symmetrically framing central plaza & bridge approach!)
        (*base.ke_dunia(d_rek, -35.5, -52.0), 0.90, me_leaf_tabeb_p),
        (*base.ke_dunia(d_rek, -22.5, -55.0), 0.72, me_leaf_tabeb_w),
        (*base.ke_dunia(d_rek, -37.5, -33.5), 0.96, me_leaf_tabeb_p),
        (*base.ke_dunia(d_rek, -35.0, -16.0), 0.88, me_leaf_tabeb_w),
        (*base.ke_dunia(d_rek,  23.5, -55.0), 0.74, me_leaf_tabeb_p),
        (*base.ke_dunia(d_rek,  35.5, -51.0), 0.92, me_leaf_tabeb_w),
        (*base.ke_dunia(d_rek,  37.5, -33.0), 0.95, me_leaf_tabeb_p),
        (*base.ke_dunia(d_rek,  36.0, -15.0), 0.86, me_leaf_tabeb_p),
        # Lakeside Danau Cinta perimeter (Masjid shore, NW corner & Garuda Mukti approach!)
        (-298.0, -252.0, 0.92, me_leaf_tabeb_p),
        (-322.0, -250.0, 0.84, me_leaf_tabeb_w),
        (-346.0, -258.0, 0.90, me_leaf_tabeb_p),
        (-356.0, -328.0, 0.88, me_leaf_tabeb_p),
        (-342.0, -366.0, 0.86, me_leaf_tabeb_w),
        (-250.0, -338.0, 0.94, me_leaf_tabeb_p),
        (-236.0, -318.0, 0.82, me_leaf_tabeb_w),
    ]
    for idx_t, (tx, ty, sc_t, me_t) in enumerate(curated_tabebuya):
        ob_t = bpy.data.objects.new(f"Tabebuya_Hero_{idx_t:02d}", me_t)
        ob_t.location = (tx, ty, 0.16)
        ob_t.rotation_euler = (rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), rng.uniform(0.0, math.tau))
        ob_t.scale = (sc_t, sc_t, sc_t * rng.uniform(0.94, 1.08))
        col_forest.objects.link(ob_t)
        tabeb_centers.append((tx, ty, 6.2 * sc_t))
        counts["tabebuya"] += 1

    # BUILD FALLEN GROUND/WATER PETALS + 220 LIVE ANIMATED FALLING & SWIRLING 3D TABEBUYA PETALS!
    build_tabebuya_falling_petals(col_forest, tabeb_centers, d_rek)

    # Extra lush background tree grove in the East campus lawn so it feels like real green Mulyorejo parkland!
    for k in range(140):
        ex = rng.uniform(95.0, 420.0)
        ey = rng.uniform(-280.0, 290.0)
        if 150.0 <= ex <= 270.0 and -40.0 <= ey <= 90.0:
            continue
        ob = bpy.data.objects.new(f"EastGrove_{k:03d}", rng.choice(bg_choices))
        sc_e = rng.uniform(0.85, 1.38)
        ob.location = (ex, ey, 0.06)
        ob.rotation_euler = (0.0, 0.0, rng.uniform(0.0, math.tau))
        ob.scale = (sc_e, sc_e, sc_e * rng.uniform(0.92, 1.12))
        ob.visible_shadow = False
        col_forest.objects.link(ob)
        counts["bg_leaf"] += 1

    # Add sleek alternating shade trees neatly on the outer borders of the Malioboro boulevard (framing both asphalt lanes cleanly!)
    for m_ts in range(-108, 108, 22):
        if any(abs(m_ts - cw) < 6.0 for cw in (-106.0, -18.0, 72.0, 114.0)):
            continue
        for side_v in (-13.8, 13.8):
            wx, wy, _ = (m_mid + mrot @ Vector((m_ts, side_v, 0.0)))[:]
            if base.di_lahan_detail(wx, wy, 2.0):
                continue
            ob = bpy.data.objects.new(f"MalioboroTree_{m_ts}_{int(side_v)}", rng.choice(hero_choices))
            sc_m = rng.uniform(0.74, 0.96)
            ob.location = (wx, wy, 0.10)
            ob.rotation_euler = (0.0, 0.0, rng.uniform(0.0, math.tau))
            ob.scale = (sc_m, sc_m, sc_m * rng.uniform(0.95, 1.10))
            col_forest.objects.link(ob)
            counts["hero_leaf"] += 1

    # Crisp 3D angular leafy bushes ONLY in active foreground zones (avoid dark speckles across far-East grass!)
    bm_b1, bm_b2 = bmesh.new(), bmesh.new()
    for tx, ty, r in olah["semak"]:
        if tx > 95.0:
            continue
        if base.di_lahan_detail(tx, ty, 1.0):
            continue
        if -335.0 <= tx <= -285.0 and -342.0 <= ty <= -300.0:
            continue
        bm_t = bm_b1 if rng.random() < 0.55 else bm_b2
        rad = max(0.45, min(1.30, r * rng.uniform(0.65, 1.10)))
        h_b = rad * rng.uniform(0.65, 0.95)
        for li in range(7):
            ang = li * (math.tau / 7.0) + rng.uniform(-0.25, 0.25)
            tilt = rng.uniform(0.28, 0.62)
            lw = rad * rng.uniform(0.45, 0.72)
            ll = h_b * rng.uniform(0.85, 1.25)
            ca, sa = math.cos(ang), math.sin(ang)
            cx_l = tx + ca * rad * 0.22
            cy_l = ty + sa * rad * 0.22
            p0 = Vector((cx_l, cy_l, 0.08))
            p1 = Vector((cx_l + ca * ll * 0.45 - sa * lw * 0.5, cy_l + sa * ll * 0.45 + ca * lw * 0.5, 0.08 + ll * math.cos(tilt) * 0.55))
            p2 = Vector((cx_l + ca * ll * 0.95,                 cy_l + sa * ll * 0.95,                 0.08 + ll * math.cos(tilt)))
            p3 = Vector((cx_l + ca * ll * 0.45 + sa * lw * 0.5, cy_l + sa * ll * 0.45 - ca * lw * 0.5, 0.08 + ll * math.cos(tilt) * 0.55))
            try:
                bm_t.faces.new([bm_t.verts.new(p) for p in (p0, p1, p2, p3)])
            except ValueError:
                pass
        counts["bush"] += 1

    for nm, bm_x, mat_k in [("Leafy_Bushes_Dark", bm_b1, "canopy1"), ("Leafy_Bushes_Light", bm_b2, "canopy2")]:
        if len(bm_x.faces):
            bmesh.ops.recalc_face_normals(bm_x, faces=bm_x.faces)
            me_x = bpy.data.meshes.new(nm)
            bm_x.to_mesh(me_x)
            me_x.materials.append(mats[mat_k])
            ob_x = bpy.data.objects.new(nm, me_x)
            col_forest.objects.link(ob_x)
        bm_x.free()

    print(f"  [LeafyForest] Built 100% real-leaf 3D forest: {counts}")


def build_tabebuya_falling_petals(col_parent, tabeb_centers, d_rek):
    """Create fallen Tabebuya petal carpets around Plaza Rektorat & Danau Cinta + 220 sunlit 3D falling/swirling petals!"""
    col_pet = base.ensure_collection("06b_Tabebuya_Falling_Petals")
    rng = random.Random(202612281)

    def _make_petal_mat(name, col_rgba, emit_rgba, emit_str):
        m = bpy.data.materials.new(name)
        nt, bsdf = _ensure_bsdf(m)
        bsdf.inputs["Base Color"].default_value = col_rgba
        bsdf.inputs["Roughness"].default_value = 0.42
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = 0.48
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emit_rgba
            bsdf.inputs["Emission Strength"].default_value = emit_str
        return m

    m_pet_rose  = _make_petal_mat("M_Petal_Tabebuya_Rose",  (0.95, 0.46, 0.68, 1.0), (1.0, 0.65, 0.80, 1.0), 0.28)
    m_pet_blush = _make_petal_mat("M_Petal_Tabebuya_Blush", (0.99, 0.78, 0.86, 1.0), (1.0, 0.88, 0.92, 1.0), 0.30)
    m_pet_white = _make_petal_mat("M_Petal_Tabebuya_White", (1.00, 0.93, 0.96, 1.0), (1.0, 0.95, 0.96, 1.0), 0.26)
    pet_mats = [m_pet_rose, m_pet_blush, m_pet_white]

    # 1. Ground & water fallen petal scatter beneath every Tabebuya tree & across front Rektorat plaza / bridge edges!
    bm_g = [bmesh.new(), bmesh.new(), bmesh.new()]
    for cx, cy, _ in tabeb_centers:
        for _ in range(38):
            ang = rng.uniform(0.0, math.tau)
            dist = rng.uniform(0.8, 7.8)
            px = cx + math.cos(ang) * dist
            py = cy + math.sin(ang) * dist
            # Sit just above plaza/ground/water (avoiding z-fighting)
            pz = 0.24 if base.di_lahan_detail(px, py, 0.0) else 0.145
            s = rng.uniform(0.11, 0.24)
            ca, sa = math.cos(ang), math.sin(ang)
            bmt = bm_g[rng.randrange(3)]
            pts = [
                Vector((px - ca * s, py - sa * s, pz)),
                Vector((px - sa * s * 0.65, py + ca * s * 0.65, pz + 0.015)),
                Vector((px + ca * s, py + sa * s, pz)),
                Vector((px + sa * s * 0.65, py - ca * s * 0.65, pz + 0.015)),
            ]
            try:
                bmt.faces.new([bmt.verts.new(p) for p in pts])
            except ValueError:
                pass
    # Delicate fallen petals drifting along Plaza Depan Rektorat & Danau Cinta bridge deck
    for _ in range(180):
        u_r = rng.uniform(-34.0, 34.0)
        v_r = rng.uniform(-55.0, -32.0)
        px, py = base.ke_dunia(d_rek, u_r, v_r)
        s = rng.uniform(0.10, 0.22)
        a = rng.uniform(0.0, math.tau)
        ca, sa = math.cos(a), math.sin(a)
        pz = 0.24
        bmt = bm_g[rng.randrange(3)]
        pts = [
            Vector((px - ca * s, py - sa * s, pz)),
            Vector((px - sa * s * 0.6, py + ca * s * 0.6, pz + 0.012)),
            Vector((px + ca * s, py + sa * s, pz)),
            Vector((px + sa * s * 0.6, py - ca * s * 0.6, pz + 0.012)),
        ]
        try:
            bmt.faces.new([bmt.verts.new(p) for p in pts])
        except ValueError:
            pass

    for idx_m, (bmt, mat_p) in enumerate(zip(bm_g, pet_mats)):
        if len(bmt.faces):
            bmesh.ops.recalc_face_normals(bmt, faces=bmt.faces)
            me_g = bpy.data.meshes.new(f"Tabebuya_Fallen_Carpet_{idx_m}")
            bmt.to_mesh(me_g)
            me_g.materials.append(mat_p)
            ob_g = bpy.data.objects.new(f"Tabebuya_Fallen_Carpet_{idx_m}", me_g)
            ob_g.visible_shadow = False
            col_pet.objects.link(ob_g)
        bmt.free()

    # 2. Shared curved 3D petal/blossom-cluster mesh templates (crisp cupped petal + tiny 2-petal flutter duo!)
    petal_meshes = []
    for idx_m, mat_p in enumerate(pet_mats):
        bm = bmesh.new()
        # Curved diamond petal blade (4 tris, softly cupped so sunlight glints as it tumbles!)
        v0 = bm.verts.new((-0.18,  0.00,  0.03))
        v1 = bm.verts.new(( 0.00,  0.12, -0.02))
        v2 = bm.verts.new(( 0.18,  0.00,  0.03))
        v3 = bm.verts.new(( 0.00, -0.12, -0.02))
        vc = bm.verts.new(( 0.00,  0.00, -0.04))
        bm.faces.new([v0, v1, vc])
        bm.faces.new([v1, v2, vc])
        bm.faces.new([v2, v3, vc])
        bm.faces.new([v3, v0, vc])
        # Second tiny companion petal offset nearby for richer mid-air blossom flutter readability at drone scale!
        off = Vector((0.36, 0.22, -0.18))
        s2 = 0.72
        w0 = bm.verts.new(off + Vector((-0.18 * s2,  0.00,       0.04 * s2)))
        w1 = bm.verts.new(off + Vector(( 0.00,       0.12 * s2, -0.02 * s2)))
        w2 = bm.verts.new(off + Vector(( 0.18 * s2,  0.00,       0.04 * s2)))
        w3 = bm.verts.new(off + Vector(( 0.00,      -0.12 * s2, -0.02 * s2)))
        bm.faces.new([w0, w1, w2, w3])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(f"Mesh_FlyingPetal_{idx_m}")
        bm.to_mesh(me); bm.free()
        me.materials.append(mat_p)
        petal_meshes.append(me)

    # Spawn 240 live animated falling/swirling petals concentrated over Danau Cinta, Bridge, Depan Rektorat & Masjid!
    n_petals = 240
    for i in range(n_petals):
        if i < 90:
            # Zone A: Foreground-to-midground golden airspace right along Shot 1 & Shot 2 flight path (Danau Bridge -> Plaza Rektorat!)
            u_p = rng.uniform(0.0, 1.0)
            x0 = -340.0 + u_p * 125.0 + rng.uniform(-34.0, 34.0)
            y0 = -362.0 + u_p * 115.0 + rng.uniform(-34.0, 34.0)
            z0 = rng.uniform(6.0, 33.0)
            sc = rng.uniform(0.85, 1.55)
        elif i < 190:
            # Zone B: Shedding directly out of our blooming Tabebuya canopies around Depan Rektorat & Danau Cinta!
            cx, cy, cz = rng.choice(tabeb_centers)
            x0 = cx + rng.uniform(-12.0, 16.0)
            y0 = cy + rng.uniform(-12.0, 16.0)
            z0 = rng.uniform(4.5, cz + 8.5)
            sc = rng.uniform(0.90, 1.65)
        else:
            # Zone C: High sunlit breeze stream drifting gently across Shot 2 Masjid/Rektorat orbit
            x0 = rng.uniform(-365.0, -215.0)
            y0 = rng.uniform(-315.0, -205.0)
            z0 = rng.uniform(14.0, 42.0)
            sc = rng.uniform(0.95, 1.70)

        ob = bpy.data.objects.new(f"Tabebuya_Petal_{i:03d}", petal_meshes[i % 3])
        ob.location = (x0, y0, z0)
        ob.scale = (sc, sc, sc)
        ob.visible_shadow = False  # Zero shadow-pool cost, crisp sunlit translucent look!
        # Store deterministic wind & flutter physics parameters on custom props for clean per-shot animation!
        ob["p_x0"] = float(x0)
        ob["p_y0"] = float(y0)
        ob["p_z0"] = float(z0)
        ob["p_vz"] = float(rng.uniform(1.15, 2.35))      # gentle downward fall (m/s)
        ob["p_vx"] = float(rng.uniform(2.20, 4.10))      # golden afternoon breeze blowing ESE/ENE!
        ob["p_vy"] = float(rng.uniform(-1.10, 1.65))
        ob["p_amp"] = float(rng.uniform(0.85, 2.40))     # lateral sinusoidal leaf flutter amplitude (m)
        ob["p_freq"] = float(rng.uniform(1.20, 2.60))    # flutter frequency (rad/s)
        ob["p_ph"] = float(rng.uniform(0.0, math.tau))
        ob["p_rx"] = float(rng.uniform(1.5, 4.2))        # 3-axis tumbling spin (rad/s)
        ob["p_ry"] = float(rng.uniform(1.8, 4.8))
        ob["p_rz"] = float(rng.uniform(1.2, 3.6))
        col_pet.objects.link(ob)

    print(f"  [TabebuyaVFX] Created fallen petal carpets + {n_petals} animated 3D falling Tabebuya petals!")


# ============================================================================
# 3. SURABAYA INFINITE HORIZON, DISTANT CITYSCAPE SILHOUETTES & GOLDEN CLOUDS
# ============================================================================

def build_surabaya_horizon_and_clouds(mats):
    """Seamless 14km Surabaya urban-tropical horizon, dense residential perimeter & subtle golden skyline + clouds."""
    col_env = base.ensure_collection("08_Surabaya_Horizon_And_Clouds")

    # A. 14 km x 14 km horizon plane seamlessly color-matched to M_Ground_Surabaya & green Surabaya lowlands!
    m_hor = bpy.data.materials.new("M_Surabaya_Horizon")
    nt, bsdf = _ensure_bsdf(m_hor)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 0.0045
    ns.inputs["Detail"].default_value = 7.0
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    # Matches perimeter concrete/road tone seamlessly -> eliminates harsh slab contrast!
    mix.inputs[6].default_value = (0.28, 0.30, 0.25, 1.0)
    mix.inputs[7].default_value = (0.38, 0.38, 0.34, 1.0)
    nt.links.new(tc.outputs["Object"], ns.inputs["Vector"])
    nt.links.new(ns.outputs["Fac"], mix.inputs[0])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.92

    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=7000.0, matrix=Matrix.Translation((0.0, -20.0, -0.04)))
    me = bpy.data.meshes.new("Surabaya_Horizon_Plane")
    bm.to_mesh(me); bm.free()
    me.materials.append(m_hor)
    ob_hor = bpy.data.objects.new("Surabaya_Horizon_Plane", me)
    col_env.objects.link(ob_hor)

    # B. Dense low-rise Surabaya residential neighborhoods (Mulyorejo / Sutorejo / Dharmahusada) hugging right outside campus!
    m_city_body = bpy.data.materials.new("M_Surabaya_City_Body")
    _, b_cb = _ensure_bsdf(m_city_body)
    b_cb.inputs["Base Color"].default_value = (0.70, 0.68, 0.64, 1.0)
    b_cb.inputs["Roughness"].default_value = 0.85

    m_city_roof = bpy.data.materials.new("M_Surabaya_City_Roof")
    _, b_cr = _ensure_bsdf(m_city_roof)
    b_cr.inputs["Base Color"].default_value = (0.50, 0.26, 0.17, 1.0)
    b_cr.inputs["Roughness"].default_value = 0.78

    m_city_green = bpy.data.materials.new("M_Surabaya_City_Trees")
    _, b_cg = _ensure_bsdf(m_city_green)
    b_cg.inputs["Base Color"].default_value = (0.09, 0.19, 0.05, 1.0)
    b_cg.inputs["Roughness"].default_value = 0.88

    m_city_tower = bpy.data.materials.new("M_Surabaya_Skyline_Tower")
    _, b_ct = _ensure_bsdf(m_city_tower)
    b_ct.inputs["Base Color"].default_value = (0.56, 0.61, 0.66, 1.0)
    b_ct.inputs["Roughness"].default_value = 0.30
    b_ct.inputs["Metallic"].default_value = 0.22

    bm_body = bmesh.new()
    bm_roof = bmesh.new()
    bm_veg  = bmesh.new()
    bm_twr  = bmesh.new()
    rng = random.Random(20261228)

    # Tight, realistic grid-aligned Surabaya kampung/perumahan clusters immediately bordering the campus edge!
    for gx in range(-1250, 1250, 42):
        for gy in range(-1250, 1250, 42):
            if -505 <= gx <= 505 and -595 <= gy <= 565:
                continue
            if math.hypot(gx, gy) > 1420:
                continue
            if rng.random() < 0.18:
                continue  # streets / open pockets
            # 2-3 small pitched-roof houses + neighborhood tree per block
            for _ in range(rng.randint(1, 2)):
                x = gx + rng.uniform(-14.0, 14.0)
                y = gy + rng.uniform(-14.0, 14.0)
                if -510 <= x <= 510 and -600 <= y <= 570:
                    continue
                w = rng.uniform(9.0, 20.0)
                d = rng.uniform(8.0, 17.0)
                h = rng.uniform(4.2, 7.5)
                rz = rng.uniform(-0.12, 0.12)
                mat_b = Matrix.Translation((x, y, h * 0.5 - 0.04)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Diagonal((w, d, h, 1.0))
                bmesh.ops.create_cube(bm_body, size=1.0, matrix=mat_b)
                # Proper hip roof prism (not flat slab!)
                hw, hd = w * 0.54, d * 0.54
                tw, td = hw * 0.35, hd * 0.35
                rot = Matrix.Rotation(rz, 3, "Z")
                off = Vector((x, y, h - 0.04))
                vb = [bm_roof.verts.new(off + rot @ Vector(p)) for p in ((-hw, -hd, 0), (hw, -hd, 0), (hw, hd, 0), (-hw, hd, 0))]
                vt = [bm_roof.verts.new(off + rot @ Vector(p)) for p in ((-tw, -td, 2.4), (tw, -td, 2.4), (tw, td, 2.4), (-tw, td, 2.4))]
                bm_roof.faces.new(vt)
                for i in range(4):
                    bm_roof.faces.new([vb[i], vb[(i + 1) % 4], vt[(i + 1) % 4], vt[i]])
            if rng.random() < 0.65:
                tx, ty = gx + rng.uniform(-16, 16), gy + rng.uniform(-16, 16)
                if not (-510 <= tx <= 510 and -600 <= ty <= 570):
                    r_t = rng.uniform(4.0, 7.5)
                    bmesh.ops.create_icosphere(bm_veg, subdivisions=1, radius=1.0, matrix=Matrix.Translation((tx, ty, r_t * 0.8)) @ Matrix.Diagonal((r_t, r_t, r_t * 0.72, 1.0)))

    # Subtle slender Surabaya East/CBD skyline silhouettes far in the golden haze (1350m..2000m out!)
    skyline_clusters = [
        (-1500, -350, 9),   # West Kertajaya / Galaxy Mall
        (-1250,  550, 7),   # NW Mulyosari corridor
        ( 1450,  150, 8),   # East Pakuwon City distant towers
    ]
    for cx, cy, cnt in skyline_clusters:
        for _ in range(cnt):
            tx = cx + rng.uniform(-260, 260)
            ty = cy + rng.uniform(-260, 260)
            tw = rng.uniform(18.0, 32.0)
            td = rng.uniform(16.0, 26.0)
            th = rng.uniform(45.0, 95.0)
            rz = rng.uniform(-0.20, 0.20)
            mat_t = Matrix.Translation((tx, ty, th * 0.5 - 0.04)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Diagonal((tw, td, th, 1.0))
            bmesh.ops.create_cube(bm_twr, size=1.0, matrix=mat_t)

    for nm, bm_x, mat_x in [
        ("Surabaya_Outer_Houses", bm_body, m_city_body),
        ("Surabaya_Outer_Roofs", bm_roof, m_city_roof),
        ("Surabaya_Outer_Trees", bm_veg, m_city_green),
        ("Surabaya_Distant_Skyline", bm_twr, m_city_tower),
    ]:
        bmesh.ops.recalc_face_normals(bm_x, faces=bm_x.faces)
        me_x = bpy.data.meshes.new(nm)
        bm_x.to_mesh(me_x); bm_x.free()
        me_x.materials.append(mat_x)
        ob_x = bpy.data.objects.new(nm, me_x)
        ob_x.visible_shadow = False
        col_env.objects.link(ob_x)

    # C. Soft High-Altitude Golden-Hour Cloud Deck (Z = 420m, zero harsh cast shadows, gentle slow drift!)
    m_cloud = bpy.data.materials.new("M_Golden_Clouds")
    m_cloud.blend_method = "BLEND" if hasattr(m_cloud, "blend_method") else "HASHED"
    nt, bsdf = _ensure_bsdf(m_cloud)
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (1.0, 0.90, 0.78, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.95
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.84, 0.64, 1.0)
        bsdf.inputs["Emission Strength"].default_value = 0.42

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.name = "CloudDrift"
    mp.inputs["Scale"].default_value = (1.0, 1.4, 1.0)
    n_c = nt.nodes.new("ShaderNodeTexNoise")
    n_c.inputs["Scale"].default_value = 0.00065
    n_c.inputs["Detail"].default_value = 8.0
    n_c.inputs["Roughness"].default_value = 0.62
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.45
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (0.78, 0.78, 0.78, 1.0)

    # Radial fade so cloud plane edges never show
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "QUADRATIC_SPHERE"
    mp_g = nt.nodes.new("ShaderNodeMapping")
    mp_g.inputs["Location"].default_value = (-1.0, -1.0, 0.0)
    mp_g.inputs["Scale"].default_value = (2.0, 2.0, 1.0)
    mul_a = nt.nodes.new("ShaderNodeMath")
    mul_a.operation = "MULTIPLY"

    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], n_c.inputs["Vector"])
    nt.links.new(n_c.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(tc.outputs["Generated"], mp_g.inputs["Vector"])
    nt.links.new(mp_g.outputs["Vector"], grad.inputs["Vector"])
    nt.links.new(ramp.outputs["Color"], mul_a.inputs[0])
    nt.links.new(grad.outputs["Fac"], mul_a.inputs[1])
    nt.links.new(mul_a.outputs["Value"], bsdf.inputs["Alpha"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bm_c = bmesh.new()
    bmesh.ops.create_grid(bm_c, x_segments=1, y_segments=1, size=5500.0, matrix=Matrix.Translation((0.0, 0.0, 440.0)))
    me_c = bpy.data.meshes.new("Golden_Clouds_Deck")
    bm_c.to_mesh(me_c); bm_c.free()
    me_c.materials.append(m_cloud)
    ob_c = bpy.data.objects.new("Golden_Clouds_Deck", me_c)
    ob_c.visible_shadow = False
    col_env.objects.link(ob_c)


# ============================================================================
# 4. GOLDEN-HOUR SKY, SUN, EEVEE RAYTRACING & BLENDER 5.2 COMPOSITOR
# ============================================================================

def setup_cinema_lighting_and_compositor(sc):
    """Golden-hour atmospheric lighting + crisp architectural shadows + mist depth + bloom + color grading."""
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.fps = FPS
    sc.render.resolution_x = RES_X
    sc.render.resolution_y = RES_Y
    sc.render.resolution_percentage = 100
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.45

    # EEVEE 5.2 quality: crisp shadow pool, raytraced lake/glass reflections, denoised Fast GI contact AO!
    sc.eevee.taa_render_samples = 8
    sc.eevee.use_shadows = True
    sc.eevee.shadow_pool_size = "1024"
    sc.eevee.shadow_ray_count = 2
    sc.eevee.shadow_step_count = 6
    sc.eevee.use_raytracing = True
    sc.eevee.ray_tracing_method = "SCREEN"
    sc.eevee.use_fast_gi = True
    if hasattr(sc.eevee, "ray_tracing_options"):
        rto = sc.eevee.ray_tracing_options
        rto.resolution_scale = "4"
        rto.screen_trace_quality = 0.30
        rto.use_denoise = True
        rto.denoise_spatial = True
        rto.denoise_bilateral = True

    # AgX Cinema Color Management (radiant warm golden afternoon, rich deep shadows, zero clipped whites!)
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    sc.view_settings.exposure = -0.46

    # Atmospheric Golden-Hour Sky (MULTIPLE_SCATTERING)
    w = bpy.data.worlds.new("UNAIR_GoldenHour_Sky")
    sc.world = w
    w.mist_settings.use_mist = True
    w.mist_settings.start = 240.0
    w.mist_settings.depth = 1450.0
    w.mist_settings.falloff = "QUADRATIC"

    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = False  # Dedicated Cinema Sun Lamp casts single razor-crisp architectural shadow!
    sky.sun_elevation = math.radians(SUN_ELEV_DEG)
    sky.sun_rotation = math.radians(360.0 - SUN_AZIMUTH_DEG)
    sky.air_density = 1.55
    sky.aerosol_density = 2.65
    sky.ozone_density = 2.10
    bg.inputs["Strength"].default_value = 0.20
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Dedicated Synced Golden-Hour Cinema Sun Lamp (WNW dramatic cross-light casting sculptural long shadows!)
    el = math.radians(SUN_ELEV_DEG)
    az = math.radians(SUN_AZIMUTH_DEG)
    sun_from = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
    sun_dir = (-sun_from).normalized()

    sun = bpy.data.lights.new("Cinema_Golden_Sun", "SUN")
    sun.energy = 6.8
    sun.color = (1.0, 0.80, 0.52)
    sun.angle = math.radians(1.05)
    sun.use_shadow = True
    if hasattr(sun, "shadow_maximum_resolution"):
        sun.shadow_maximum_resolution = 0.04
    so = bpy.data.objects.new("Cinema_Golden_Sun", sun)
    so.rotation_euler = sun_dir.to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(so)

    # Subtle cool sky-blue bounce fill (no shadows) from opposite ESE so shadows hold cool cobalt cinematic depth!
    fill = bpy.data.lights.new("Cinema_Sky_Fill", "SUN")
    fill.energy = 0.35
    fill.color = (0.58, 0.78, 1.0)
    fill.use_shadow = False
    fo = bpy.data.objects.new("Cinema_Sky_Fill", fill)
    fo.rotation_euler = Vector((-sun_dir.x, -sun_dir.y, -0.55)).normalized().to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(fo)

    # Enable Mist Pass on active View Layer
    bpy.context.view_layer.use_pass_mist = True

    # Blender 5.2 Compositor: Golden Aerial Perspective Mist -> Warm Bloom Glare -> Teal/Gold Color Balance -> Subtle Vignette
    ng = bpy.data.node_groups.new("UNAIR_Cinema_Comp", "CompositorNodeTree")
    ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    sc.compositing_node_group = ng
    sc.use_nodes = True

    rl = ng.nodes.new("CompositorNodeRLayers")
    out_n = ng.nodes.new("NodeGroupOutput")

    # 1. Golden-hour atmospheric depth mist (dreamy warm golden-peach tropical Surabaya aerial perspective!)
    mist_mul = ng.nodes.new("ShaderNodeMath")
    mist_mul.operation = "MULTIPLY"
    mist_mul.inputs[1].default_value = 0.62
    mist_mix = ng.nodes.new("ShaderNodeMix")
    mist_mix.data_type = "RGBA"
    mist_mix.inputs[7].default_value = (0.96, 0.85, 0.72, 1.0)

    # 2. Subtle warm filmic Bloom Glare (catches lake shimmer, glass highlights & golden lamps)
    glare = ng.nodes.new("CompositorNodeGlare")
    glare.inputs["Type"].default_value = "Bloom"
    glare.inputs["Quality"].default_value = "High"
    glare.inputs["Threshold"].default_value = 1.45
    glare.inputs["Smoothness"].default_value = 0.25
    glare.inputs["Strength"].default_value = 0.22
    glare.inputs["Tint"].default_value = (1.0, 0.88, 0.70, 1.0)
    glare.inputs["Size"].default_value = 0.60

    # 3. Subtle Filmic Color Balance (cool crisp shadow lift + warm sunlit highlights)
    cb = ng.nodes.new("CompositorNodeColorBalance")
    cb.inputs["Factor"].default_value = 0.75
    cb.inputs["Type"].default_value = "Lift/Gamma/Gain"
    cb.inputs[4].default_value = (0.97, 0.985, 1.02, 1.0)   # Lift RGBA
    cb.inputs[6].default_value = (1.01, 1.00, 0.985, 1.0)   # Gamma RGBA
    cb.inputs[8].default_value = (1.045, 1.005, 0.945, 1.0) # Gain RGBA

    # 4. Gentle optical lens vignette (subtle 10% corner darkening for focus & cinema depth)
    emask = ng.nodes.new("CompositorNodeEllipseMask")
    emask.inputs["Size"].default_value = (0.92, 0.88)
    eb = ng.nodes.new("CompositorNodeBlur")
    eb.inputs["Size"].default_value = (360.0, 220.0)
    eb.inputs["Type"].default_value = "Fast Gaussian"
    vig_mix = ng.nodes.new("ShaderNodeMix")
    vig_mix.data_type = "RGBA"
    vig_mix.blend_type = "MULTIPLY"
    vig_mix.inputs[0].default_value = 0.14

    if "Mist" in rl.outputs:
        ng.links.new(rl.outputs["Mist"], mist_mul.inputs[0])
        ng.links.new(mist_mul.outputs["Value"], mist_mix.inputs[0])
        ng.links.new(rl.outputs["Image"], mist_mix.inputs[6])
        ng.links.new(mist_mix.outputs[2], glare.inputs["Image"])
    else:
        ng.links.new(rl.outputs["Image"], glare.inputs["Image"])

    ng.links.new(glare.outputs["Image"], cb.inputs["Image"])
    ng.links.new(emask.outputs["Mask"], eb.inputs["Image"])
    ng.links.new(cb.outputs["Image"], vig_mix.inputs[6])
    ng.links.new(eb.outputs["Image"], vig_mix.inputs[7])
    ng.links.new(vig_mix.outputs[2], out_n.inputs[0])


# ============================================================================
# 5. BUILD FULL CINEMATIC DRONE SCENE (.blend)
# ============================================================================

def build_drone_blend():
    t0 = time.time()
    print("=== Building UNAIR Kampus C AAA Cinematic Drone Scene ===")
    base.clear_scene()
    mats = base.init_materials()
    upgrade_campus_pbr_materials(mats)
    for m_k in mats.values():
        m_k.use_fake_user = True

    with open(base.OSM_JSON, "r", encoding="utf-8") as f:
        osm = json.load(f)
    elements = osm.get("elements", [])

    col_site = base.ensure_collection("01_Site_Terrain_Roads_Water")
    col_hero = base.ensure_collection("02_Hero_Landmarks_Cinema")
    col_fac = base.ensure_collection("03_Faculties_And_Campus_Buildings")
    col_props = base.ensure_collection("04_Malioboro_Danau_Props_Vegetation")

    g_site = base.BuilderGroup("Site", col_site, mats)
    g_hero = base.BuilderGroup("Hero", col_hero, mats)
    g_fac = base.BuilderGroup("Campus", col_fac, mats)
    g_props = base.BuilderGroup("Props", col_props, mats)

    # Override base module's GEDUNG_DETAIL bounds so di_lahan_detail uses our expanded V3/V4/V5 bounds!
    base.GEDUNG_DETAIL[:] = GEDUNG_DETAIL_CINEMA

    # 1. Ground base & campus grass polygon
    g_site.b("ground").add_box((0.0, -20.0, 0.02), (1050.0, 1200.0, 0.04))
    campus_poly = None
    for el in elements:
        tags = el.get("tags", {})
        if tags.get("amenity") == "university" and "airlangga" in (tags.get("name") or "").lower() and el.get("geometry"):
            pts = [base.latlon_to_xy(p["lat"], p["lon"]) for p in el["geometry"]]
            if campus_poly is None or len(pts) > len(campus_poly):
                campus_poly = pts
    if campus_poly:
        g_site.b("grass").add_poly_extrude(campus_poly, 0.02, 0.08)

    def pt_in_campus(x, y):
        if not campus_poly:
            return (-430 <= x <= 430) and (-520 <= y <= 520)
        inside = False
        n = len(campus_poly)
        j = n - 1
        for i in range(n):
            xi, yi = campus_poly[i]
            xj, yj = campus_poly[j]
            if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-12) + xi):
                inside = not inside
            j = i
        return inside

    # 2. Roads, Parking, Parks, Water
    road_widths = {
        "trunk": 16.0, "primary": 14.0, "secondary": 10.5, "tertiary": 8.5,
        "unclassified": 7.0, "residential": 6.5, "service": 5.5,
        "pedestrian": 5.5, "footway": 2.4, "path": 2.0,
    }
    danau_pts = None
    for el in elements:
        tags = el.get("tags", {})
        geom = el.get("geometry")
        if not geom:
            continue
        pts = [base.latlon_to_xy(p["lat"], p["lon"]) for p in geom]
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        if abs(cx) > 510 or abs(cy) > 580:
            continue
        hw, nat, am, leis, nm = tags.get("highway"), tags.get("natural"), tags.get("amenity"), tags.get("leisure"), tags.get("name") or ""
        if hw and len(pts) >= 2:
            if tags.get("bridge") == "yes" and -350 <= cx <= -270 and -360 <= cy <= -280:
                continue
            w = road_widths.get(hw, 5.0)
            mkey = "paving_light" if hw in ("pedestrian", "footway", "path") else "asphalt"
            g_site.b(mkey).add_ribbon(pts, w, 0.06, 0.14 if mkey == "asphalt" else 0.16)
        elif nat == "water" and len(pts) >= 3 and pt_in_campus(cx, cy):
            g_site.b("water").add_poly_extrude(pts, 0.04, 0.12)
            if "danau" in nm.lower() or len(pts) > 20:
                danau_pts = pts
        elif am == "parking" and len(pts) >= 3 and pt_in_campus(cx, cy):
            g_site.b("paving_dark").add_poly_extrude(pts, 0.06, 0.12)
        elif leis in ("park", "garden", "pitch") and len(pts) >= 3 and pt_in_campus(cx, cy):
            g_site.b("turf").add_poly_extrude(pts, 0.07, 0.13)

    # 3. Mount ALL 5 V3/V4/V5 Hero Landmarks at FULL 1024px PBR + Perabot + Trees + 21 Live Animated Flags!
    hero_ids = {119517919, 435198451, 1018163516, 637955485, 119517918, 307257841, 257897278}
    olah = json.load(open(base.OLAH_JSON, encoding="utf-8"))
    for d in GEDUNG_DETAIL_CINEMA:
        mount_hero_cinema(col_hero, d, g_site)

    base.build_gor(g_hero, -120.6, 135.5, rot_z=math.radians(-8.0))
    base.tambah_muka_itd(g_hero)
    base.build_rsua(g_hero, -108.3, -382.5, rot_z=math.radians(-7.0))
    base.tambah_muka_fkp(g_hero, -102.7, -349.6, rot_z=math.radians(-7.0))

    # 4. Remaining OSM Campus Buildings & Surrounding Context
    modern_flat_ids = {320182744, 1018163517, 684891932, 1372589516, 320182740, 684891922, 1372589506}
    g_osm = base.GedungOSM(mats, base.ensure_collection("07_Gedung_OSM"))
    for el in elements:
        tags = el.get("tags", {})
        eid = el["id"]
        if not tags.get("building") or eid in hero_ids:
            continue
        olahan = olah["gedung"].get(str(eid))
        if not el.get("geometry"):
            if olahan:
                g_osm.gedung(
                    olahan, int(olahan["lantai"] or 3),
                    dinding="wall_grey" if eid == 6675953 else "wall_white",
                    tritisan=eid == 6675953,
                    aksen="orange" if "Kahuripan" in olahan["nama"] or "Hewan" in olahan["nama"] else None,
                )
            continue
        pts = [base.latlon_to_xy(p["lat"], p["lon"]) for p in el["geometry"]]
        if len(pts) < 3:
            continue
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        if base.di_lahan_detail(cx, cy):
            continue
        if not pt_in_campus(cx, cy):
            if abs(cx) > 460 or abs(cy) > 540:
                continue
            if olahan and olahan["warna"] == "genteng":
                g_osm.gedung(olahan, 1, dinding="wall_grey")
                continue
            g_fac.b("wall_grey").add_poly_extrude(pts, 0.0, 5.0)
            if eid % 5 < 3 and len(pts) <= 9:
                g_fac.b("terracotta").add_poly_hip_cap(pts, 5.0, 1.9, shrink=0.30)
            continue
        nm = tags.get("name") or ""
        try:
            lvl_i = int(tags.get("building:levels")) if tags.get("building:levels") else 2
        except ValueError:
            lvl_i = 2
        if eid == 320182744:
            base.build_osm_courtyard_building(g_fac, pts, 7, mat_wall="acp_silver", has_terracotta=False, accent_mat="maroon")
        elif eid in (1018163517, 684891932):
            base.build_osm_courtyard_building(g_fac, pts, 10, mat_wall="wall_white", has_terracotta=False, accent_mat="unair_blue")
        elif eid == 1372589516:
            g_osm.gedung(olahan, 2, dinding="wall_grey")
        elif eid == 320182740:
            base.build_osm_courtyard_building(g_fac, pts, 9, mat_wall="wall_white", has_terracotta=False, accent_mat="maroon")
        elif eid == 309150873:
            base.build_osm_courtyard_building(g_fac, pts, 5, mat_wall="wall_cream", has_terracotta=True)
            g_props.b("metal_silver").add_cyl((345.0, -455.0, 27.0), 0.18, 12.0, segs=6)
            g_props.b("metal_silver").add_cyl((351.0, -462.0, 26.0), 0.15, 10.0, segs=6)
        elif eid == 1018163501:
            g_fac.b("wall_darkgrey").add_box((-110.1, -231.7, 4.4), (30.4, 26.8, 0.8))
            for ox in (-12.0, 0.0, 12.0):
                for oy in (-10.0, 10.0):
                    g_fac.b("terracotta").add_cyl((-110.1 + ox, -231.7 + oy, 2.1), 0.45, 4.2, segs=10)
            g_fac.b("unair_yellow").add_box((-110.1, -231.7, 2.0), (20.0, 18.0, 3.8))
        elif eid in modern_flat_ids:
            base.build_osm_courtyard_building(g_fac, pts, lvl_i, mat_wall="wall_white", has_terracotta=False)
        elif olahan:
            acc = "orange" if ("hewan" in nm.lower() or "kahuripan" in nm.lower()) else None
            g_osm.gedung(olahan, max(2, lvl_i) if nm or olahan["warna"] == "genteng" else 1, aksen=acc)
        else:
            acc = "orange" if ("hewan" in nm.lower() or "kahuripan" in nm.lower()) else None
            base.build_osm_courtyard_building(g_fac, pts, max(2, lvl_i), mat_wall="wall_white", has_terracotta=True, accent_mat=acc)

    # 5a. DANAU CINTA — 1:1 SLEEK CAUSEWAY APPROACHES + GRACEFUL SINGLE-ARCH RED-BRICK FOOTBRIDGE (ZERO HUMP BUG!)
    # Exact OSM shore-to-shore axis: SW shore (-351.3,-350.0) -> Bridge (-320.9,-329.0)..(-294.3,-309.4) -> NE shore (-264.5,-286.0)
    p_sw_shore = Vector((-351.3, -350.0, 0.0))
    p_br_start = Vector((-320.9, -329.0, 0.0))
    p_br_end   = Vector((-294.3, -309.4, 0.0))
    p_ne_shore = Vector((-264.5, -286.0, 0.0))

    b_vec = p_br_end - p_br_start
    b_len = b_vec.length  # 33.04 m
    b_mid = (p_br_start + p_br_end) * 0.5
    b_ang = math.atan2(b_vec.y, b_vec.x)  # 36.5 deg
    brot = Matrix.Rotation(b_ang, 3, "Z")

    def bpt(lx, ly, lz):
        v = brot @ Vector((lx, ly, lz))
        return (b_mid.x + v.x, b_mid.y + v.y, v.z)

    # Helper: smooth parabolic bridge deck height (Z = 0.68m at causeway ends |lx|>=16.5m -> 2.48m graceful crown at lx=0!)
    def bridge_z(lx):
        u = min(1.0, abs(lx) / 16.5)
        # Smooth cosine bell: zero slope at both ends & crown!
        return 0.68 + 1.80 * (0.5 * (1.0 + math.cos(math.pi * u)))

    # A. SW & NE straight concrete lakeside causeways (matching sv02_danau_cinta.jpg!)
    for c_p0, c_p1 in [(p_sw_shore, p_br_start), (p_br_end, p_ne_shore)]:
        cv = c_p1 - c_p0
        clen = cv.length
        cmid = (c_p0 + c_p1) * 0.5
        cang = math.atan2(cv.y, cv.x)
        crot = Matrix.Rotation(cang, 3, "Z")
        def cpt(lx, ly, lz):
            v = crot @ Vector((lx, ly, lz))
            return (cmid.x + v.x, cmid.y + v.y, v.z)
        # Retaining concrete embankment + crisp light-grey walkway deck + white coping edges
        g_props.b("wall_grey").add_box(cpt(0, 0, 0.34), (clen + 0.6, 5.2, 0.68), cang)
        g_props.b("paving_light").add_box(cpt(0, 0, 0.70), (clen + 0.4, 4.4, 0.08), cang)
        g_props.b("curb_white").add_box(cpt(0, -2.35, 0.72), (clen + 0.4, 0.38, 0.14), cang)
        g_props.b("curb_white").add_box(cpt(0,  2.35, 0.72), (clen + 0.4, 0.38, 0.14), cang)
        # Sleek continuous 3-bar dark-charcoal horizontal iron railings (1:1 sv02!)
        for sy in (-2.38, 2.38):
            for rz in (1.02, 1.32, 1.62):
                g_props.b("metal_dark").add_box(cpt(0, sy, rz), (clen, 0.065, 0.065), cang)
            n_posts = max(4, int(clen // 2.8))
            for pi in range(n_posts + 1):
                px = -clen * 0.5 + (clen * pi / n_posts)
                g_props.b("metal_dark").add_box(cpt(px, sy, 1.22), (0.09, 0.09, 0.94), cang)
            # Sleek lakeside lamp poles spaced cleanly along causeway
            for lp in (-clen * 0.32, clen * 0.18):
                g_props.b("metal_silver").add_cyl(cpt(lp, sy * 0.96, 2.25), 0.055, 3.10, segs=8)
                g_props.b("lamp_globe").add_sphere(cpt(lp, sy * 0.96, 3.88), 0.20, segs=10, rings=8)

    # B. Graceful Single-Arch Red-Brick Central Footbridge (33.0m total; smooth curved deck + true UNDER-DECK masonry arch!)
    n_seg = 24
    seg_dx = 33.0 / n_seg
    for i in range(n_seg):
        x0 = -16.5 + i * seg_dx
        x1 = x0 + seg_dx
        xm = 0.5 * (x0 + x1)
        z0, z1 = bridge_z(x0), bridge_z(x1)
        zm = 0.5 * (z0 + z1)
        slope = math.atan2(z1 - z0, seg_dx)
        seg_len = math.hypot(seg_dx, z1 - z0)
        # Smooth paved curved walking deck (zero protrusion!)
        g_props.b("paving_light").add_box_euler(bpt(xm, 0, zm - 0.10), (seg_len + 0.08, 4.4, 0.24), (0.0, -slope, b_ang))
        # Crisp curved white deck fascia edge & low red-brick curb coping along both sides
        for sy in (-2.28, 2.28):
            g_props.b("curb_white").add_box_euler(bpt(xm, sy, zm - 0.12), (seg_len + 0.08, 0.24, 0.34), (0.0, -slope, b_ang))
            g_props.b("brick").add_box_euler(bpt(xm, sy, zm + 0.14), (seg_len + 0.08, 0.28, 0.22), (0.0, -slope, b_ang))
            # Continuous 3-bar dark iron railing following the exact arch slope!
            for r_off in (0.48, 0.78, 1.08):
                g_props.b("metal_dark").add_box_euler(bpt(xm, sy, zm + r_off), (seg_len + 0.06, 0.06, 0.06), (0.0, -slope, b_ang))
            if i % 2 == 0:
                g_props.b("metal_dark").add_box(bpt(x0, sy, z0 + 0.68), (0.09, 0.09, 0.92), b_ang)
        # Underneath masonry spandrel fill STRICTLY BELOW deck bottom (zm - 0.22), carving ONE open water arch for |xm| < 6.8m!
        z_bot_deck = zm - 0.22
        if abs(xm) < 6.6:
            # Elliptical clear water arch soffit peaking at Z = 2.02m (cleanly 24cm BELOW deck bottom!)
            arch_z = 2.02 * math.sqrt(max(0.0, 1.0 - (xm / 6.75) ** 2))
            fill_h = max(0.0, z_bot_deck - arch_z)
            if fill_h > 0.05:
                g_props.b("brick").add_box(bpt(xm, 0, arch_z + fill_h * 0.5), (seg_dx + 0.06, 4.56, fill_h), b_ang)
            # Crisp stone arch voussoir ring tracing the underside curve
            for sy in (-2.26, 2.26):
                g_props.b("curb_white").add_box(bpt(xm, sy, arch_z + 0.12), (seg_dx + 0.08, 0.16, 0.22), b_ang)
        else:
            # Solid brick abutment & embankment cheek walls cleanly below sloped approach deck
            fill_h = max(0.15, z_bot_deck)
            g_props.b("brick").add_box(bpt(xm, 0, fill_h * 0.5), (seg_dx + 0.06, 4.56, fill_h), b_ang)

    # 4 Stone-capped brick bridge piers at abutment shoulders (x = +-7.4m & +-16.2m) + warm classical bridge globe lamps!
    for px in (-16.2, -7.4, 7.4, 16.2):
        zp = bridge_z(px)
        for sy in (-2.34, 2.34):
            g_props.b("brick").add_box(bpt(px, sy, (zp + 0.42) * 0.5), (0.85, 0.72, zp + 0.42), b_ang)
            g_props.b("curb_white").add_box(bpt(px, sy, zp + 0.48), (0.98, 0.84, 0.14), b_ang)
            g_props.b("lamp_green").add_cyl(bpt(px, sy, zp + 1.55), 0.065, 2.05, segs=8)
            g_props.b("lamp_globe").add_sphere(bpt(px, sy, zp + 2.66), 0.24, segs=10, rings=8)

    # Sleek architectural curved steel pergola archway ribs + longitudinal purlins over central bridge crown (crisp & clean!)
    for tx in (-3.6, 0.0, 3.6):
        zt = bridge_z(tx)
        for s_a in range(10):
            a0 = math.pi * (s_a / 10.0)
            a1 = math.pi * ((s_a + 1) / 10.0)
            y0, z_r0 = -math.cos(a0) * 2.34, zt + 1.05 + math.sin(a0) * 2.15
            y1, z_r1 = -math.cos(a1) * 2.34, zt + 1.05 + math.sin(a1) * 2.15
            g_props.b("metal_dark").add_branch(bpt(tx, y0, z_r0), bpt(tx, y1, z_r1), 0.052, 0.052, segs=6)
    for a_p in (0.45, 0.95, 1.57, 2.19, 2.69):
        yp = -math.cos(a_p) * 2.34
        zp0 = bridge_z(-3.6) + 1.05 + math.sin(a_p) * 2.15
        zp1 = bridge_z(0.0)  + 1.05 + math.sin(a_p) * 2.15
        zp2 = bridge_z(3.6)  + 1.05 + math.sin(a_p) * 2.15
        g_props.b("metal_dark").add_branch(bpt(-3.6, yp, zp0), bpt(0.0, yp, zp1), 0.032, 0.032, segs=6)
        g_props.b("metal_dark").add_branch(bpt(0.0, yp, zp1), bpt(3.6, yp, zp2), 0.032, 0.032, segs=6)

    if danau_pts and len(danau_pts) >= 4:
        for i in range(len(danau_pts) - 1):
            x1, y1 = danau_pts[i]
            x2, y2 = danau_pts[i + 1]
            seg = math.hypot(x2 - x1, y2 - y1)
            if seg < 0.5:
                continue
            ang = math.atan2(y2 - y1, x2 - x1)
            mx, my = (x1 + x2) * 0.5, (y1 + y2) * 0.5
            g_props.b("wall_grey").add_box((mx, my, 0.32), (seg + 0.2, 0.55, 0.52), rot_z=ang)
            g_props.b("curb_white").add_box((mx, my, 0.60), (seg + 0.2, 0.62, 0.08), rot_z=ang)
            for rz in (0.94, 1.24, 1.54):
                g_props.b("metal_dark").add_box((mx, my, rz), (seg, 0.06, 0.06), rot_z=ang)
            g_props.b("metal_dark").add_box((x1, y1, 1.08), (0.09, 0.09, 0.96))

    # Danau Cinta Fountain Spray (separate object so we can animate gentle sparkling pulse!)
    g_props.b("metal_dark").add_cyl((-274.0, -320.0, 0.18), 1.1, 0.16, segs=12)
    bm_f = bmesh.new()
    for fi in range(10):
        fa = fi * (math.tau / 10.0)
        bmesh.ops.create_cone(
            bm_f, cap_ends=True, cap_tris=False, segments=8, radius1=0.05, radius2=0.18, depth=2.3,
            matrix=Matrix.Translation((math.cos(fa) * 0.48, math.sin(fa) * 0.48, 1.15)),
        )
    bmesh.ops.create_cone(bm_f, cap_ends=True, cap_tris=False, segments=10, radius1=0.08, radius2=0.22, depth=3.4, matrix=Matrix.Translation((0, 0, 1.7)))
    me_f = bpy.data.meshes.new("Danau_Fountain_Spray")
    bm_f.to_mesh(me_f); bm_f.free()
    m_spray = bpy.data.materials.new("M_Fountain_Spray")
    _, b_sp = _ensure_bsdf(m_spray)
    b_sp.inputs["Base Color"].default_value = (0.95, 0.97, 1.0, 1.0)
    b_sp.inputs["Roughness"].default_value = 0.15
    if "Emission Color" in b_sp.inputs:
        b_sp.inputs["Emission Color"].default_value = (1.0, 0.93, 0.82, 1.0)
        b_sp.inputs["Emission Strength"].default_value = 0.45
    me_f.materials.append(m_spray)
    ob_f = bpy.data.objects.new("Danau_Fountain_Spray", me_f)
    ob_f.location = (-274.0, -320.0, 0.16)
    col_props.objects.link(ob_f)

    # 5b. Plaza Garuda Mukti
    gx, gy, g_ang = -364.5, -361.5, math.radians(-53.3)
    g_rot = Matrix.Rotation(g_ang, 3, "Z")
    def gmpt(lx, ly, lz):
        v = g_rot @ Vector((lx, ly, 0.0))
        return (gx + v.x, gy + v.y, lz)
    g_props.b("paving_light").add_box(gmpt(0, 0, 0.18), (28.0, 28.0, 0.36), g_ang)
    g_props.b("paving_malioboro").add_box(gmpt(0, -4.5, 0.20), (14.2, 17.2, 0.36), g_ang)
    for sx in (-10.4, 10.4):
        g_props.b("curb_white").add_box(gmpt(sx, -1.5, 0.48), (3.6, 14.0, 0.28), g_ang)
        g_props.b("turf").add_box(gmpt(sx, -1.5, 0.52), (3.1, 13.5, 0.28), g_ang)
    g_props.b("wall_cream").add_box(gmpt(0, 8.4, 1.4), (9.5, 4.4, 2.4), g_ang)
    g_props.b("wall_grey").add_cyl(gmpt(0, 8.4, 4.6), 1.5, 4.2, segs=12, radius_top=0.85)
    g_props.b("gold_fascia").add_box(gmpt(0, 8.4, 5.0), (5.0, 0.65, 1.7), g_ang)
    for fi in range(16):
        fx = -11.6 + fi * 1.55
        g_props.b("metal_silver").add_cyl(gmpt(fx, 12.6, 4.5), 0.06, 9.0, segs=6)
        g_props.b("unair_blue" if fi % 2 == 0 else "unair_yellow").add_box(gmpt(fx + 0.55, 12.6, 8.2), (1.1, 0.06, 0.8), g_ang)
    g_props.b("brick").add_box((-346.6, -350.4, 1.3), (6.0, 0.55, 2.5), math.radians(36.7))

    # 5c. Gerbang Utama
    gpx, gpy, gang = -222.3, -417.4, math.radians(-8.2)
    grot = Matrix.Rotation(gang, 3, "Z")
    def gpt(lx, ly, lz):
        v = grot @ Vector((lx, ly, lz))
        return (gpx + v.x, gpy + v.y, v.z)
    for dx in (-11.0, -8.6, -1.4, 2.6, 10.0):
        for dy in (-2.2, 2.2):
            g_props.b("unair_blue").add_cyl(gpt(dx, dy, 2.6), 0.42, 5.2, segs=12)
            g_props.b("wall_cream").add_box(gpt(dx, dy, 5.05), (1.15, 1.15, 0.5), gang)
    g_props.b("wall_cream").add_box(gpt(-0.3, 0, 5.9), (23.0, 6.2, 1.3), gang)
    g_props.b("wall_cream").add_box(gpt(0.6, 0, 2.6), (2.6, 3.8, 5.2), gang)
    g_props.b("glass").add_box(gpt(0.6, 0, 2.1), (2.7, 2.6, 1.1), gang)
    g_props.b("wall_cream").add_box(gpt(-4.4, 0, 7.5), (8.6, 4.6, 2.2), gang)
    g_props.b("terracotta").add_pyramid_roof(gpt(-4.4, 0, 8.5), 12.4, 7.8, 2.6, top_scale=0.25, rot_z=gang)
    g_props.b("terracotta").add_pyramid_roof(gpt(6.4, 0, 6.5), 9.8, 7.0, 1.9, top_scale=0.25, rot_z=gang)

    # 5d. JALAN MALIOBORO / BOULEVARD KAMPUS C — 1:1 DIVIDED DUAL-CARRIAGEWAY + CENTRAL LAMP COLONNADE!
    # Verified from sv06, sv07, sv08 & user_refs 05: TWO asphalt carriageways (West + East) separated by a
    # raised lush central median island lined dead-center with tall ornate dual-arm Malioboro street lamps!
    m_start = Vector((-206.5, -138.0, 0.0))
    m_end = Vector((-169.5, 112.0, 0.0))
    m_vec = m_end - m_start
    m_len = m_vec.length  # 252.7 m
    m_mid = (m_start + m_end) * 0.5
    m_ang = math.atan2(m_vec.y, m_vec.x)  # 81.6 deg
    mrot = Matrix.Rotation(m_ang, 3, "Z")

    def mpt(along, across, lz):
        v = mrot @ Vector((along, across, lz))
        return (m_mid.x + v.x, m_mid.y + v.y, v.z)

    # 1. TWO dark asphalt carriageways (West: across -9.6..-3.0, East: across +3.0..+9.6, width 6.6 m each!)
    for lane_c in (-6.3, 6.3):
        g_props.b("asphalt").add_box(mpt(0, lane_c, 0.16), (m_len, 6.6, 0.12), m_ang)
        # Solid white edge lines flanking each carriageway
        for edge_off in (-2.95, 2.95):
            g_props.b("curb_white").add_box(mpt(0, lane_c + edge_off, 0.228), (m_len - 4.0, 0.14, 0.014), m_ang)
        # Crisp white dashed center lane divider every 8 m
        for ds in range(-118, 119, 8):
            g_props.b("curb_white").add_box(mpt(ds, lane_c, 0.228), (3.4, 0.16, 0.014), m_ang)
        # White zebra crosswalks at South (-106), Gedung NANI (-18), GKB NANO (+72), and North (+114)
        for cw_s in (-106.0, -18.0, 72.0, 114.0):
            for z_off in (-2.4, -1.6, -0.8, 0.0, 0.8, 1.6, 2.4):
                g_props.b("curb_white").add_box(mpt(cw_s, lane_c + z_off, 0.230), (3.6, 0.42, 0.016), m_ang)

    # 2. Raised Central Median Island (across -2.85..+2.85, width 5.7 m!) split cleanly at pedestrian crosswalks!
    median_segments = [(-122.0, -110.0), (-102.0, -22.5), (-13.5, 67.5), (76.5, 110.0)]
    for sa, sb in median_segments:
        sl = sb - sa
        sm = 0.5 * (sa + sb)
        # Raised stone-paved median island deck + green planted garden strips on both sides of the central walkway!
        g_props.b("paving_malioboro").add_box(mpt(sm, 0.0, 0.28), (sl, 5.5, 0.26), m_ang)
        g_props.b("turf").add_box(mpt(sm, -1.65, 0.42), (sl - 1.2, 1.35, 0.08), m_ang)
        g_props.b("turf").add_box(mpt(sm,  1.65, 0.42), (sl - 1.2, 1.35, 0.08), m_ang)
        # Center dark-granite paving spine running straight between the lush median garden beds
        g_props.b("paving_light").add_box(mpt(sm, 0.0, 0.42), (sl - 0.6, 1.85, 0.06), m_ang)
        # Alternating UNAIR Blue-Yellow painted median curbstones (kanstin biru-kuning!)
        n_k = max(2, int(sl // 2.4))
        dk = sl / n_k
        for ki in range(n_k):
            ks = sa + (ki + 0.5) * dk
            kmat = "unair_blue" if ki % 2 == 0 else "unair_yellow"
            g_props.b(kmat).add_box(mpt(ks, -2.82, 0.30), (dk - 0.04, 0.24, 0.26), m_ang)
            g_props.b(kmat).add_box(mpt(ks,  2.82, 0.30), (dk - 0.04, 0.24, 0.26), m_ang)
        # Bullnose end caps + blue directional sign at each median nose (visible in user_refs 05!)
        for end_s in (sa, sb):
            g_props.b("curb_white").add_cyl(mpt(end_s, 0.0, 0.29), 2.82, 0.26, segs=14)
            g_props.b("metal_silver").add_cyl(mpt(end_s, 0.0, 1.15), 0.045, 1.45, segs=8)
            g_props.b("unair_blue").add_cyl(mpt(end_s, 0.0, 1.85), 0.28, 0.06, segs=12)

    # 3. ICONIC STRAIGHT COLONNADE OF TALL MALIOBORO DUAL-ARM LAMP POLES DOWN THE CENTER MEDIAN (jejeran tiang & lampu!)
    # 17 ornate tall poles spaced cleanly every 14 m along across = 0.0 (avoiding crosswalk gaps!)
    for lp_s in range(-116, 112, 14):
        if any(abs(lp_s - cw) < 5.0 for cw in (-106.0, -18.0, 72.0, 114.0)):
            continue
        # Ornate square concrete/stone pedestal + flared dark-green cast-iron base
        g_props.b("wall_grey").add_box(mpt(lp_s, 0.0, 0.72), (0.68, 0.68, 0.64), m_ang)
        g_props.b("curb_white").add_box(mpt(lp_s, 0.0, 1.07), (0.76, 0.76, 0.10), m_ang)
        g_props.b("lamp_green").add_cyl(mpt(lp_s, 0.0, 1.45), 0.20, 0.70, segs=10, radius_top=0.13)
        # Tall tapered dark-green Malioboro pole rising to Z = 7.0 m!
        g_props.b("lamp_green").add_cyl(mpt(lp_s, 0.0, 4.35), 0.12, 5.20, segs=10, radius_top=0.075)
        # Decorative collar rings + finial spear tip
        g_props.b("gold_fascia").add_cyl(mpt(lp_s, 0.0, 3.60), 0.145, 0.14, segs=10)
        g_props.b("gold_fascia").add_cyl(mpt(lp_s, 0.0, 6.25), 0.125, 0.14, segs=10)
        g_props.b("lamp_green").add_cyl(mpt(lp_s, 0.0, 7.25), 0.075, 0.65, segs=8, radius_top=0.015)
        # Graceful DOUBLE CURVED LANTERN ARMS extending left (-Y across) & right (+Y across) over BOTH asphalt lanes!
        for side_s in (-1.0, 1.0):
            g_props.b("lamp_green").add_branch(mpt(lp_s, 0.0, 5.85), mpt(lp_s, side_s * 0.95, 6.55), 0.048, 0.040, segs=7)
            g_props.b("lamp_green").add_branch(mpt(lp_s, side_s * 0.95, 6.55), mpt(lp_s, side_s * 1.55, 6.65), 0.040, 0.036, segs=7)
            # Scroll brace strut under arm
            g_props.b("gold_fascia").add_branch(mpt(lp_s, 0.0, 5.25), mpt(lp_s, side_s * 0.85, 6.38), 0.025, 0.025, segs=6)
            # Warm glowing golden Malioboro lantern globe + classic dark-green conical hat!
            g_props.b("lamp_globe").add_sphere(mpt(lp_s, side_s * 1.55, 6.32), 0.30, segs=12, rings=8)
            g_props.b("lamp_green").add_cyl(mpt(lp_s, side_s * 1.55, 6.66), 0.36, 0.24, segs=10, radius_top=0.05)
        # Crisp UNAIR vertical blue/gold street banners on alternating poles (adds grand campus rhythm!)
        if (lp_s // 14) % 2 == 0:
            for side_b, b_mat in [(-0.55, "unair_blue"), (0.55, "unair_yellow")]:
                g_props.b("metal_dark").add_box(mpt(lp_s, side_b, 4.90), (0.04, 0.72, 0.04), m_ang)
                g_props.b("metal_dark").add_box(mpt(lp_s, side_b, 3.65), (0.04, 0.72, 0.04), m_ang)
                g_props.b(b_mat).add_box(mpt(lp_s, side_b, 4.28), (0.04, 0.64, 1.22), m_ang)
        # Decorative ornamental diamond hedge beds on the median between poles
        g_props.b("canopy2").add_box(mpt(lp_s + 7.0, -1.65, 0.64), (3.8, 0.85, 0.42), m_ang)
        g_props.b("canopy2").add_box(mpt(lp_s + 7.0,  1.65, 0.64), (3.8, 0.85, 0.42), m_ang)

    # 4. Outer West & East Sidewalks with UNAIR Blue-Yellow Curbs + sv08 Covered Pedestrian Walkways (Selasar)!
    for sw_side in (-1.0, 1.0):
        # Wide tiled pedestrian sidewalk (across +-9.8..+-13.2)
        g_props.b("paving_light").add_box(mpt(0, sw_side * 11.4, 0.24), (m_len, 3.2, 0.20), m_ang)
        # UNAIR blue-yellow outer kerb stripes (visible in sv08_farmasi_nani.jpg!)
        for ks in range(-124, 124, 3):
            kmat = "unair_blue" if (ks // 3) % 2 == 0 else "unair_yellow"
            g_props.b(kmat).add_box(mpt(ks, sw_side * 9.72, 0.25), (2.92, 0.24, 0.22), m_ang)

    # Covered pedestrian walkway canopies along East sidewalk (across=-11.8, NANI/NANO side per sv06/sv08: dark stone pedestals with 3 white bands!)
    for canopy_s in (-78, -32, 34, 90):
        g_props.b("wall_darkgrey").add_box(mpt(canopy_s, -11.8, 3.45), (24.0, 3.4, 0.16), m_ang)
        g_props.b("metal_silver").add_box(mpt(canopy_s, -11.8, 3.56), (24.2, 3.5, 0.08), m_ang)
        for pi in (-10.0, -3.3, 3.3, 10.0):
            # Stone-clad base pier with 3 crisp white horizontal accent rings (exact sv08 detail!)
            g_props.b("wall_darkgrey").add_box(mpt(canopy_s + pi, -10.45, 0.85), (0.52, 0.52, 1.45), m_ang)
            for zr in (1.15, 1.32, 1.49):
                g_props.b("curb_white").add_box(mpt(canopy_s + pi, -10.45, zr), (0.56, 0.56, 0.06), m_ang)
            g_props.b("metal_dark").add_cyl(mpt(canopy_s + pi, -10.45, 2.50), 0.085, 1.85, segs=8)
            g_props.b("metal_dark").add_branch(mpt(canopy_s + pi, -10.45, 3.15), mpt(canopy_s + pi, -13.15, 3.45), 0.06, 0.06, segs=6)

    # Wooden terracotta gazebos tucked cleanly on outer West garden verge (across=+15.2, FKM/FST side)
    for gz_s in (-88, -34, 24, 78):
        g_props.b("trunk").add_box(mpt(gz_s, 15.2, 0.35), (4.6, 4.6, 0.7), m_ang)
        for gx_p in (-1.9, 1.9):
            for gy_p in (-1.9, 1.9):
                g_props.b("trunk").add_cyl(mpt(gz_s + gx_p, 15.2 + gy_p, 1.65), 0.13, 2.7, segs=8)
        g_props.b("terracotta").add_pyramid_roof(mpt(gz_s, 15.2, 3.0), 5.6, 5.6, 1.7, top_scale=0.1, rot_z=m_ang)

    # 5e. Sports Courts & FPK Canopies
    for lx_c, ly_c, lw, lp, tepi_l, isi_l in (
        (1.5, -225.3, 17.0, 28.0, "unair_yellow", "turf"), (24.0, -230.3, 14.0, 28.0, "court_orange", "turf"),
        (48.7, -236.0, 20.0, 32.0, "paving_light", "court_blue"), (73.0, -244.5, 15.0, 23.0, "paving_dark", "court_orange"),
    ):
        la_c = math.radians(-9.0)
        g_props.b(tepi_l).add_box((lx_c, ly_c, 0.16), (lw, lp, 0.12), la_c)
        g_props.b(isi_l).add_box((lx_c, ly_c, 0.18), (lw - 3.0, lp - 3.0, 0.12), la_c)
        g_props.b("curb_white").add_box((lx_c, ly_c, 0.245), (lw - 3.0, 0.12, 0.012), la_c)
    for px_a, py_a in ((339.3, -375.0), (353.8, -378.4), (366.9, -381.7)):
        g_props.b("blue_canopy").add_box((px_a, py_a, 3.2), (13.5, 13.5, 0.25))

    # 5f. Logical Shaded Benches along outer Malioboro sidewalks (backs to outer garden, facing INWARD toward boulevard!)
    col_inst = base.ensure_collection("05_HighDetail_Kota_Assets")
    kota_lib = base.KotaAssetLibrary(col_inst)
    has_bangku = kota_lib.load("bangku", os.path.join("perabot", "bangku_sederhana.glb"))
    for along_t in range(-100, 104, 34):
        if has_bangku:
            # West sidewalk bench (across=-12.2, faces +across toward road); East sidewalk bench (across=+12.2, faces -across toward road)
            kota_lib.place("bangku", *mpt(along_t, -12.2, 0.34), rot_z=m_ang, scale=1.0)
            kota_lib.place("bangku", *mpt(along_t,  12.2, 0.34), rot_z=m_ang + math.pi, scale=1.0)

    tepi_danau = danau_pts or []
    col_forest = base.ensure_collection("06_Hutan_Daun_3D_Leafy")
    build_leafy_campus_forest(col_forest, olah, tepi_danau, m_mid, mrot, m_len, mats)
    g_osm.selesai()
    g_site.finalize_all()
    g_hero.finalize_all()
    g_fac.finalize_all()
    g_props.finalize_all()

    # 6. Infinite Surabaya Horizon, Distant Cityscape & Drifting Golden Clouds
    build_surabaya_horizon_and_clouds(mats)

    # 7. Golden-Hour Sky, Sun, EEVEE Raytracing & Blender 5.2 Compositor
    setup_cinema_lighting_and_compositor(bpy.context.scene)

    # 8. Add Cinema Drone Camera
    cam_d = bpy.data.cameras.new("DroneCam")
    cam_d.clip_start = 0.5
    cam_d.clip_end = 15000.0
    cam_d.sensor_width = 36.0
    cam_o = bpy.data.objects.new("DroneCam", cam_d)
    bpy.context.scene.collection.objects.link(cam_o)
    bpy.context.scene.camera = cam_o

    bpy.ops.wm.save_as_mainfile(filepath=DRONE_BLEND)
    print(f"=== Saved {DRONE_BLEND} in {time.time()-t0:.1f}s ({len(bpy.data.objects)} objects) ===")


# ============================================================================
# 6. SILKY CATMULL-ROM SPLINE DRONE CHOREOGRAPHY (6 EPIC SHOTS = 34s @ 24FPS)
# ============================================================================

def _catmull_rom(pts, t):
    """Evaluate uniform Catmull-Rom spline through 3D points for t in [0, 1]."""
    n = len(pts) - 1
    if n <= 0:
        return Vector(pts[0])
    s = max(0.0, min(1.0, t)) * n
    i = min(int(s), n - 1)
    u = s - i
    p0 = Vector(pts[max(0, i - 1)])
    p1 = Vector(pts[i])
    p2 = Vector(pts[min(n, i + 1)])
    p3 = Vector(pts[min(n, i + 2)])
    u2, u3 = u * u, u * u * u
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * u
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * u2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * u3
    )


def _ease_cinema(t, strength=0.45):
    """Silky DJI gimbal easing: blends linear cruise with smooth S-curve launch & settle."""
    t = max(0.0, min(1.0, t))
    smooth = t * t * (3.0 - 2.0 * t)
    return t * (1.0 - strength) + smooth * strength


# 6 Choreographed Epic Shots — Total 684 frames (28.5s raw -> 26.00s tight cinema reel @ 24 fps with 0.50s dissolves)
SHOTS = [
    {
        "id": 1,
        "slug": "shot_01_danau_rektorat_reveal",
        "frames": 120,  # 5.0 s
        "ease": 0.50,
        "lens": (24.0, 26.0),
        "bank_deg": 1.8,
        "fstop": 5.6,
        # Low-altitude skim across Danau Cinta's 3-arch brick bridge & mirror reflections, rising smoothly to reveal Rektorat UNAIR + 18 waving flags with full sky headroom!
        "pos": [
            (-336.0, -370.0, 16.5),
            (-308.0, -342.0, 21.0),
            (-286.0, -320.0, 27.5),
            (-274.0, -308.0, 34.0),
        ],
        "tgt": [
            (-278.0, -296.0, 11.5),
            (-246.0, -270.0, 16.5),
            (-222.0, -254.0, 20.5),
            (-212.0, -249.0, 23.0),
        ],
    },
    {
        "id": 2,
        "slug": "shot_02_rektorat_masjid_orbit",
        "frames": 108,  # 4.5 s
        "ease": 0.40,
        "lens": (26.0, 30.0),
        "bank_deg": -2.4,
        "fstop": 5.6,
        # Sweeping hero parallax orbit across Rektorat's full roof & 18 waving flags -> Masjid Ulul 'Azmi V5 & soaring minaret over Danau Cinta!
        "pos": [
            (-274.0, -330.0, 29.0),
            (-318.0, -322.0, 33.0),
            (-362.0, -290.0, 37.0),
            (-388.0, -244.0, 41.0),
        ],
        "tgt": [
            (-216.0, -249.0, 18.0),
            (-254.0, -234.0, 16.0),
            (-294.0, -214.0, 14.5),
            (-312.0, -203.0, 14.0),
        ],
    },
    {
        "id": 3,
        "slug": "shot_03_malioboro_fpv_glide",
        "frames": 120,  # 5.0 s
        "ease": 0.35,
        "lens": (24.0, 26.0),
        "bank_deg": 1.6,
        "fstop": 5.6,
        # Dynamic FPV boulevard glide right down the dead-center axis of 2-sided Jalan Malioboro Kampus C!
        # Showcases BOTH asphalt carriageways, the glowing straight colonnade of 17 double-arm Malioboro lamp poles in the center median,
        # blue-yellow curbs, leafy shade trees, FKM/FST on left, and towering Gedung NANI & GKB NANO ahead!
        "pos": [
            (-204.5, -124.0, 11.2),
            (-197.5,  -72.0, 13.5),
            (-189.0,  -14.0, 17.5),
            (-179.5,   42.0, 23.5),
        ],
        "tgt": [
            (-186.5,  -10.0,  7.5),
            (-176.5,   52.0, 12.0),
            (-156.0,   78.0, 18.0),
            (-128.0,   82.0, 24.0),
        ],
    },
    {
        "id": 4,
        "slug": "shot_04_twin_towers_nano_nani_crane",
        "frames": 108,  # 4.5 s
        "ease": 0.45,
        "lens": (28.0, 32.0),
        "bank_deg": -2.2,
        "fstop": 6.3,
        # Epic West-side helical climb showcasing BOTH 10-story towers together in golden sunlight: Gedung NANI's dark pyramid & GKB NANO's blue UNAIR crown & space-truss!
        "pos": [
            (-232.0,  -82.0, 26.0),
            (-242.0,    8.0, 44.0),
            (-224.0,  102.0, 58.0),
            (-182.0,  148.0, 68.0),
        ],
        "tgt": [
            (-138.0,  -22.0, 24.0),
            (-130.0,   18.0, 27.0),
            (-124.0,   58.0, 28.0),
            (-126.0,   42.0, 24.0),
        ],
    },
    {
        "id": 5,
        "slug": "shot_05_acc_pentagon_crown",
        "frames": 108,  # 4.5 s
        "ease": 0.45,
        "lens": (26.0, 28.0),
        "bank_deg": -2.0,
        "fstop": 6.3,
        # Hero curved sweep from SW MERR past ACC's UNAIR STORE/BSI/FamilyMart & SE Amphitheater, banking upward to reveal the full 5-sided silver-blue pyramid roof!
        "pos": [
            (-318.0,  126.0, 24.0),
            (-286.0,  104.0, 33.0),
            (-232.0,   92.0, 44.0),
            (-164.0,  120.0, 54.0),
        ],
        "tgt": [
            (-236.0,  196.0, 12.5),
            (-234.0,  198.0, 14.0),
            (-233.0,  201.0, 15.0),
            (-233.0,  202.0, 14.5),
        ],
    },
    {
        "id": 6,
        "slug": "shot_06_grand_kampus_c_finale",
        "frames": 120,  # 5.0 s
        "ease": 0.55,
        "lens": (28.0, 24.0),
        "bank_deg": 1.2,
        "fstop": 8.0,
        # Iconic golden-hour crane-out pullback over Danau Cinta keeping the entire lush campus framed edge-to-edge melting into golden Surabaya mist!
        "pos": [
            (-352.0, -356.0,  78.0),
            (-398.0, -412.0, 108.0),
            (-446.0, -468.0, 138.0),
            (-492.0, -516.0, 166.0),
        ],
        "tgt": [
            (-212.0, -165.0, 14.0),
            (-198.0, -118.0, 12.0),
            (-188.0,  -80.0, 10.0),
            (-182.0,  -55.0,  8.0),
        ],
    },
]


def _animate_living_environment(sc, total_frames):
    """Animate drifting Danau Cinta water ripples, fountain shimmer & golden-hour cloud drift."""
    w_mat = bpy.data.materials.get("M_Water_Danau")
    if w_mat and w_mat.node_tree:
        ma = w_mat.node_tree.nodes.get("WaterDriftA")
        mb = w_mat.node_tree.nodes.get("WaterDriftB")
        if ma:
            ma.inputs["Location"].default_value = (0.0, 0.0, 0.0)
            ma.inputs["Location"].keyframe_insert("default_value", frame=1)
            ma.inputs["Location"].default_value = (4.5, 3.2, 0.35)
            ma.inputs["Location"].keyframe_insert("default_value", frame=total_frames)
        if mb:
            mb.inputs["Location"].default_value = (0.0, 0.0, 0.0)
            mb.inputs["Location"].keyframe_insert("default_value", frame=1)
            mb.inputs["Location"].default_value = (-7.5, 5.4, 0.90)
            mb.inputs["Location"].keyframe_insert("default_value", frame=total_frames)

    c_mat = bpy.data.materials.get("M_Golden_Clouds")
    if c_mat and c_mat.node_tree:
        mp = c_mat.node_tree.nodes.get("CloudDrift")
        if mp:
            mp.inputs["Location"].default_value = (0.0, 0.0, 0.0)
            mp.inputs["Location"].keyframe_insert("default_value", frame=1)
            mp.inputs["Location"].default_value = (0.28, 0.14, 0.0)
            mp.inputs["Location"].keyframe_insert("default_value", frame=total_frames)

    ob_f = bpy.data.objects.get("Danau_Fountain_Spray")
    if ob_f:
        for f in range(1, total_frames + 1, 8):
            sc_z = 0.92 + 0.14 * math.sin(f * 0.45)
            ob_f.scale = (1.0, 1.0, sc_z)
            ob_f.keyframe_insert("scale", frame=f)

    # Animate all 240 falling, fluttering & tumbling 3D Tabebuya petals smoothly across the shot timeline!
    col_pet = bpy.data.collections.get("06b_Tabebuya_Falling_Petals")
    if col_pet:
        step = 6
        frames_k = list(range(0, total_frames + step + 1, step))
        for ob in col_pet.objects:
            if "p_x0" not in ob:
                continue
            ob.animation_data_clear()
            x0, y0, z0 = ob["p_x0"], ob["p_y0"], ob["p_z0"]
            vz, vx, vy = ob["p_vz"], ob["p_vx"], ob["p_vy"]
            amp, freq, ph = ob["p_amp"], ob["p_freq"], ob["p_ph"]
            rx, ry, rz = ob["p_rx"], ob["p_ry"], ob["p_rz"]
            for f in frames_k:
                t_sec = (f - 1) / float(FPS)
                # Gentle continuous falling + ENE breeze drift + sinusoidal leaf sway + 3-axis flutter tumble!
                z_cur = z0 - vz * t_sec
                if z_cur < 0.35:
                    z_cur = 0.35 + (0.05 * math.sin(t_sec + ph))
                sway = amp * math.sin(freq * t_sec + ph)
                sway_y = amp * 0.65 * math.cos(freq * 0.85 * t_sec + ph * 1.3)
                ob.location = (x0 + vx * t_sec + sway, y0 + vy * t_sec + sway_y, z_cur)
                ob.rotation_euler = (ph + rx * t_sec, ph * 0.7 + ry * t_sec, ph * 1.3 + rz * t_sec)
                ob.keyframe_insert("location", frame=f)
                ob.keyframe_insert("rotation_euler", frame=f)


def _apply_shot_camera(cam_o, shot, t_norm):
    """Set camera position, aim, DJI gentle banking roll, focal length & DoF focus for normalized t in [0,1]."""
    te = _ease_cinema(t_norm, shot["ease"])
    pos = _catmull_rom(shot["pos"], te)
    tgt = _catmull_rom(shot["tgt"], te)
    direction = (tgt - pos)
    dist = max(1.0, direction.length)

    cam_o.location = pos
    # Track toward target with subtle DJI gimbal banking roll (peaking smoothly mid-maneuver!)
    q = direction.to_track_quat("-Z", "Y")
    bank = math.radians(shot["bank_deg"]) * math.sin(math.pi * t_norm)
    q_bank = q @ Matrix.Rotation(bank, 3, "Z").to_quaternion()
    cam_o.rotation_mode = "QUATERNION"
    cam_o.rotation_quaternion = q_bank

    l0, l1 = shot["lens"]
    cam_o.data.lens = l0 + (l1 - l0) * te
    # Subtle cinema shallow DoF focused sharply on hero landmark!
    cam_o.data.dof.use_dof = True
    cam_o.data.dof.focus_distance = dist
    cam_o.data.dof.aperture_fstop = shot.get("fstop", 6.3)


def render_storyboard_preview(only_shots=None):
    """Render keyframe checks (start + mid of requested shots) for fast visual QA."""
    bpy.ops.wm.open_mainfile(filepath=DRONE_BLEND)
    sc = bpy.context.scene
    cam_o = sc.camera
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    sc.render.use_motion_blur = False
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 94

    _animate_living_environment(sc, 140)
    t_all = time.time()
    for shot in SHOTS:
        if only_shots and shot["id"] not in only_shots:
            continue
        for tag, tn, fr in [("A_start", 0.08, 18), ("B_mid", 0.55, 54), ("C_end", 0.92, 90)]:
            if tag == "C_end" and shot["id"] not in (1, 6):
                continue
            sc.frame_set(fr)
            _apply_shot_camera(cam_o, shot, tn)
            fn = f"{shot['slug']}_{tag}.jpg"
            sc.render.filepath = os.path.join(PREVIEW_DIR, fn)
            t1 = time.time()
            bpy.ops.render.render(write_still=True)
            print(f"  [Preview] {fn} ({time.time()-t1:.2f}s)")
    print(f"=== Storyboard preview complete in {time.time()-t_all:.1f}s -> {PREVIEW_DIR} ===")


def render_shots(shot_ids):
    """Render full 24fps Cinemascope frame sequences per shot with true 3D motion blur (resumable)."""
    bpy.ops.wm.open_mainfile(filepath=DRONE_BLEND)
    sc = bpy.context.scene
    cam_o = sc.camera
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 96
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.45

    os.makedirs(FRAMES_DIR, exist_ok=True)
    for shot in SHOTS:
        if shot["id"] not in shot_ids:
            continue
        nf = shot["frames"]
        out_dir = os.path.join(FRAMES_DIR, f"shot_{shot['id']:02d}")
        os.makedirs(out_dir, exist_ok=True)

        # Clear old camera keyframes and bake smooth 1-per-frame spline keys so Blender motion blur is 100% accurate!
        cam_o.animation_data_clear()
        cam_o.data.animation_data_clear()
        _animate_living_environment(sc, nf + 4)

        for f in range(0, nf + 2):
            tn = max(0.0, min(1.0, (f - 1) / float(nf - 1)))
            _apply_shot_camera(cam_o, shot, tn)
            cam_o.keyframe_insert("location", frame=f)
            cam_o.keyframe_insert("rotation_quaternion", frame=f)
            cam_o.data.keyframe_insert("lens", frame=f)
            cam_o.data.dof.keyframe_insert("focus_distance", frame=f)

        # Check which frames still need rendering (full crash-safe resumability!)
        todo = [f for f in range(1, nf + 1) if not os.path.exists(os.path.join(out_dir, f"f_{f:04d}.jpg"))]
        if not todo:
            print(f"[Shot {shot['id']:02d}] Already complete ({nf} frames), skipping.")
            continue

        t0 = time.time()
        print(f"=== Rendering Shot {shot['id']:02d} ({shot['slug']}): {len(todo)}/{nf} frames ===")
        if len(todo) == nf:
            # Fast continuous animation render pipeline (persistent GPU shaders & shadows!)
            sc.frame_start = 1
            sc.frame_end = nf
            sc.render.filepath = os.path.join(out_dir, "f_")
            bpy.ops.render.render(animation=True)
        else:
            # Resume missing contiguous ranges
            sc.frame_start = min(todo)
            sc.frame_end = max(todo)
            sc.render.filepath = os.path.join(out_dir, "f_")
            bpy.ops.render.render(animation=True)
        dt = time.time() - t0
        print(f"=== Shot {shot['id']:02d} DONE in {dt:.1f}s ({dt/max(1,len(todo)):.2f}s/frame) ===")


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["--build", "--preview"]
    if "--build" in args:
        build_drone_blend()
    if "--preview" in args:
        idx = args.index("--preview")
        if idx + 1 < len(args) and not args[idx + 1].startswith("--"):
            only = {int(x) for x in args[idx + 1].split(",") if x.strip().isdigit()}
        else:
            only = None
        render_storyboard_preview(only)
    if "--render" in args:
        idx = args.index("--render")
        if idx + 1 < len(args) and not args[idx + 1].startswith("--"):
            raw = args[idx + 1]
            if raw.lower() == "all":
                sids = [s["id"] for s in SHOTS]
            else:
                sids = [int(x) for x in raw.split(",") if x.strip().isdigit()]
        else:
            sids = [s["id"] for s in SHOTS]
        render_shots(sids)


if __name__ == "__main__":
    main()
