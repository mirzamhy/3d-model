r"""
UNAIR Kampus C — Director's Cut V2 Living Campus + Continuous 36.0s One-Take Drone Cinema (864 frames @ 24fps)

Upgrades layered cleanly on top of models/unair_kampus_c_drone.blend -> models/unair_kampus_c_drone_v2.blend:
  1. Living Campus:
     - 54 rigged, dressed & animated SEMI-REAL students from user's models/manekin/ (semi_pria P3/P12, semi_wanita W6/W11 + Hijab K1/K3)
       wearing UNAIR Navy Almamater & casual Indonesian student outfits + 3D backpacks, walking at exact zero-slide stride speed (Jalan)
       or chatting/waving (Diam/Melambai) across Danau Cinta bridge, Plaza Rektorat, Masjid Ulul 'Azmi, Malioboro sidewalks & NANI/NANO/ACC.
     - Living Indonesian Left-Hand Traffic: 2 iconic BUS FLASH UNAIR + 14 moving cars (MPV/SUV/City/Sedan) with warm headlights & ruby taillights
       cruising both lanes of Jalan Malioboro & ACC ring road + 38 parked cars & 28 parked motorcycles in real campus parking pockets.
     - Animated flock of 14 sunlit birds soaring over Danau Cinta & Rektorat.
  2. Dramatic Golden-Hour Clouds, Volumetric God Rays, Anamorphic Streak Glare & Enhanced Danau Cinta:
     - Full 3D panoramic backlit golden-hour cumulus & cirrus sky cloud dome (visible in sky AND reflected in Danau Cinta!).
     - Soft angled golden sun-shaft volumetric cards aligned to WNW 298 deg / 16.5 deg sun.
     - Concentric expanding ripples + backlit sunlit mist around Danau Cinta fountain.
  3. Complete Surabaya Background & East Campus:
     - Textured Surabaya urban city-block & road-grid horizon shader (zero flat grey slab behind ACC!).
     - Denser Mulyorejo perimeter housing & trees + finished East Campus (soccer pitch & athletics track, floodlights, East roads & groves).
  4. Upgraded OSM Faculty Buildings (FKM, FST, FKP, FPK, FKH):
     - Window mullion grid + ~28% warm golden interior-lit rooms + crisp Fresnel reflections + weathered plaster/terracotta variation.
  5. Director's Cut 36.0s Continuous One-Take Camera (864 frames @ 24fps, ZERO text, ZERO cuts!):
     - Dedicated full hero reveal of Masjid Ulul 'Azmi V5 + crisp ND16 shutter (0.26) eliminating corner smear!
     - Bespoke 36.0s soaring continuous orchestral soundtrack (AAC 256kbps stereo).

Modes:
  --build                Build models/unair_kampus_c_drone_v2.blend from unair_kampus_c_drone.blend
  --preview              Render 12 keyframe checks across the 36.0s flight into drone_video/v2_preview/
  --render START END     Render frame range [START..END] (inclusive, resumable) into drone_video/frames_v2/
  --master               Synthesize 36.0s orchestral score & encode clean 1920x1080 MP4 (ZERO text!)
"""
import math
import os
import random
import subprocess
import sys
import time
import wave

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
REPO_DIR = os.path.dirname(PROJECT_DIR)

V1_BLEND = os.path.join(SCRIPT_DIR, "unair_kampus_c_drone.blend")
V2_BLEND = os.path.join(SCRIPT_DIR, "unair_kampus_c_drone_v2.blend")
MANEKIN_DIR = os.path.join(REPO_DIR, "models", "manekin")
KENDARAAN_DIR = os.path.join(REPO_DIR, "models", "kota", "glb_v2", "kendaraan")
GLB_V2_ALAM = os.path.join(REPO_DIR, "models", "kota", "glb_v2", "alam")

VIDEO_DIR = os.path.join(SCRIPT_DIR, "drone_video")
PREVIEW_DIR = os.path.join(VIDEO_DIR, "v2_preview")
FRAMES_DIR = os.path.join(VIDEO_DIR, "frames_v2")
AUDIO_WAV = os.path.join(VIDEO_DIR, "soundtrack_unair_v2.wav")
OUT_MP4 = os.path.join(VIDEO_DIR, "UNAIR_Kampus_C_DirectorsCut_V2_OneTake.mp4")
QA_SHEET = os.path.join(VIDEO_DIR, "v2_qa_sheet.png")

FPS = 24
TOTAL_FRAMES = 864  # 36.00 seconds unbroken one-take!
TOTAL_DUR = TOTAL_FRAMES / float(FPS)

SUN_ELEV_DEG = 16.5
SUN_AZIMUTH_DEG = 298.0

# Exact Jalan Malioboro geometry (shared with unair_drone_cinema.py)
MAL_START = (-206.5, -138.0)
MAL_END   = (-169.5,  112.0)
MAL_MID   = (0.5 * (MAL_START[0] + MAL_END[0]), 0.5 * (MAL_START[1] + MAL_END[1]))
MAL_DX    = MAL_END[0] - MAL_START[0]
MAL_DY    = MAL_END[1] - MAL_START[1]
MAL_LEN   = math.hypot(MAL_DX, MAL_DY)
MAL_ANG   = math.atan2(MAL_DY, MAL_DX)  # 81.58 deg

# Exact Danau Cinta Bridge geometry
BR_SW_SHORE = (-351.3, -350.0)
BR_START    = (-320.9, -329.0)
BR_END      = (-294.3, -309.4)
BR_NE_SHORE = (-264.5, -286.0)
BR_MID      = (0.5 * (BR_START[0] + BR_END[0]), 0.5 * (BR_START[1] + BR_END[1]))
BR_ANG      = math.atan2(BR_END[1] - BR_START[1], BR_END[0] - BR_START[0])  # 36.4 deg


def mpt_xy(along, across):
    ca, sa = math.cos(MAL_ANG), math.sin(MAL_ANG)
    return (MAL_MID[0] + along * ca - across * sa, MAL_MID[1] + along * sa + across * ca)


def bridge_deck_pt(lx, ly):
    """Exact world (x, y, z) on Danau Cinta causeway + arched red-brick bridge for lx in [-54..+54]."""
    ca, sa = math.cos(BR_ANG), math.sin(BR_ANG)
    wx = BR_MID[0] + lx * ca - ly * sa
    wy = BR_MID[1] + lx * sa + ly * ca
    if abs(lx) <= 16.5:
        u = min(1.0, abs(lx) / 16.5)
        wz = 0.72 + 1.80 * (0.5 * (1.0 + math.cos(math.pi * u)))
    else:
        wz = 0.74
    return (wx, wy, wz)


# ============================================================================
# DIRECTOR'S CUT V2 — 36.0s CONTINUOUS ONE-TAKE WAYPOINTS (DEDICATED MASJID HERO!)
# ============================================================================
WAYPOINTS_V2 = [
    # (u_time, pos_xyz, tgt_xyz, lens_mm, fstop)
    # 0.00 - 0.21 (0..7.5s): Low mirror skim over Danau Cinta, red-brick bridge (students crossing!),
    # falling Tabebuya petals, golden cloud reflections & soaring birds toward Rektorat V3!
    (0.00, (-348.0, -376.0,  14.8), (-276.0, -298.0, 10.5), 24.0, 5.6),
    (0.10, (-306.0, -336.0,  19.0), (-230.0, -260.0, 16.0), 25.0, 5.6),
    (0.20, (-268.0, -298.0,  24.5), (-220.0, -250.0, 17.0), 26.0, 5.6),

    # 0.21 - 0.45 (7.5..16.2s): Graceful sweeping hero showcase of MASJID ULUL 'AZMI V5!
    # Glides West across the northern mirror of Danau Cinta (clean 55m clearance from minaret at -293,-220,Z=29m)
    # framing the full drum krawangan, twin Travertine portals, origami canopy, tall white minaret & strolling students!
    (0.29, (-322.0, -280.0,  24.5), (-306.0, -210.0, 12.5), 26.0, 5.6),
    (0.38, (-358.0, -238.0,  25.5), (-304.0, -200.0, 12.5), 26.0, 5.6),
    (0.46, (-264.0, -152.0,  27.0), (-200.0,  -88.0, 11.5), 24.0, 5.6),

    # 0.46 - 0.66 (16.6..23.8s): Exhilarating unbroken low-mid glide straight North down 2-sided Jalan Malioboro!
    # Right above the 17 glowing central lamp poles, with 2 BUS FLASH UNAIR crossing paths, moving cars & walking students!
    (0.53, (-201.0, -104.0,  13.5), (-186.0,    6.0,  9.5), 24.0, 5.6),
    (0.60, (-189.0,  -20.0,  16.5), (-164.0,   72.0, 20.0), 25.0, 5.6),
    (0.67, (-204.0,   52.0,  35.5), (-146.0,   86.0, 28.5), 24.0, 6.3),

    # 0.67 - 0.80 (24.1..28.8s): Ascending sweeping arc showcasing GKB NANO's crown & curving over ACC's
    # grand entrance staircase, storefronts, lively parking lot & 5-sided diamond pyramid!
    (0.73, (-216.0,  112.0,  41.5), (-228.0,  194.0, 14.0), 25.0, 6.3),
    (0.80, (-286.0,  118.0,  42.0), (-233.0,  200.0, 13.5), 26.0, 6.3),

    # 0.80 - 1.00 (28.8..36.0s): Majestic soaring West MERR panorama pullback revealing ALL of UNAIR Kampus C,
    # upgraded East Campus sports complex, endless Surabaya urban horizon & glowing golden sunset clouds!
    (0.87, (-350.0,   32.0,  76.0), (-202.0,    2.0, 15.0), 26.0, 8.0),
    (0.94, (-414.0, -175.0, 124.0), (-196.0,  -84.0, 13.0), 25.0, 8.0),
    (1.00, (-484.0, -462.0, 170.0), (-186.0,  -86.0, 10.0), 24.0, 8.0),
]


# ============================================================================
# HELPERS
# ============================================================================

def _ensure_col(name):
    import bpy
    col = bpy.data.collections.get(name)
    if not col:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def _ensure_bsdf(mat):
    if not mat or not mat.node_tree:
        return None, None
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    return mat.node_tree, bsdf


def _make_pbr(name, color, roughness=0.65, metallic=0.0, sss=0.0, emit=None, emit_str=0.0):
    import bpy
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    _, bsdf = _ensure_bsdf(m)
    bsdf.inputs["Base Color"].default_value = (*color[:3], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if sss > 0.0 and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = sss
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.04
    if emit and emit_str > 0.0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emit[:3], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    return m


def _ground_z(sc, dg, x, y, z_start=4.8, fallback=0.22):
    """Raycast downward from z_start to snap feet/tires cleanly onto real plaza/road surface (ignoring high canopies)."""
    from mathutils import Vector
    z_try = z_start
    for _ in range(5):
        hit, loc, norm, idx, ob, mat = sc.ray_cast(dg, Vector((x, y, z_try)), Vector((0.0, 0.0, -1.0)))
        if not hit:
            return fallback
        nm = (ob.name if ob else "").lower()
        # Skip trees, lamps, pergola roofs, canopies, flags, bushes, petals
        if any(k in nm for k in ("tree", "palm", "tabebuya", "leafy", "metal_silver", "metal_dark", "lamp", "petal", "kanopi", "canopy", "semak", "bendera")):
            z_try = loc.z - 0.12
            if z_try < -0.5:
                return fallback
            continue
        return float(loc.z)
    return fallback


# ============================================================================
# UPGRADE #1A: 54 SEMI-REAL RIGGED & DRESSED UNAIR STUDENTS (models/manekin/)
# ============================================================================

def _prepare_student_archetype(glb_path, arch_name, long_sleeve=False, decimate_body=0.22):
    """Import user's semi-real manekin GLB, dress its polygons cleanly by bone group with 4 outfit slots,
    decimate lightly preserving all 68+ vertex groups & animations, and return template (arm, meshes, actions)."""
    import bpy
    from mathutils import Vector

    before_objs = {o.name for o in bpy.data.objects}
    before_acts = {a.name for a in bpy.data.actions}
    bpy.ops.import_scene.gltf(filepath=glb_path)
    bpy.context.view_layer.update()

    new_objs = [o for o in bpy.data.objects if o.name not in before_objs]
    new_acts = [a for a in bpy.data.actions if a.name not in before_acts]

    # Remove glTF helper Icosphere & prune unused actions (keep ONLY Jalan, Diam, Melambai!)
    keep_acts = {}
    for a in new_acts:
        base_nm = a.name.split(".")[0]
        if base_nm in ("Jalan", "Diam", "Melambai") and base_nm not in keep_acts:
            a.name = f"Act_{arch_name}_{base_nm}"
            a.use_fake_user = True
            keep_acts[base_nm] = a
        else:
            bpy.data.actions.remove(a, do_unlink=True)

    arm = None
    body_o = None
    acc_objs = []  # Hair or Kerudung mesh(es)
    to_del = []
    for o in new_objs:
        if o.type == "ARMATURE":
            arm = o
        elif o.type == "MESH":
            if "icosphere" in o.name.lower():
                to_del.append(o)
            elif "semi_pria" in o.name.lower() or "semi_wanita" in o.name.lower():
                body_o = o
            else:
                acc_objs.append(o)
        elif o.type == "EMPTY":
            pass
    for o in to_del:
        bpy.data.objects.remove(o, do_unlink=True)

    # Unparent armature cleanly from glTF wrapper empty if present
    parent_empty = arm.parent if arm else None
    if arm and parent_empty:
        mw = arm.matrix_world.copy()
        arm.parent = None
        arm.matrix_world = mw
        if parent_empty.type == "EMPTY" and len(parent_empty.children) == 0:
            bpy.data.objects.remove(parent_empty, do_unlink=True)

    # Clear glTF's 19 NLA tracks from template armature so clones stay ultra-clean
    if arm and arm.animation_data:
        arm.animation_data.action = None
        for tr in list(arm.animation_data.nla_tracks):
            arm.animation_data.nla_tracks.remove(tr)

    # Dress body_o with 4 material slots: 0=Skin, 1=Top(Shirt/Almamater), 2=Bottom(Pants/Skirt), 3=Shoes
    if body_o and body_o.data:
        me = body_o.data
        m_skin = _make_pbr("M_Stu_Skin_Default", (0.64, 0.41, 0.27), roughness=0.52, sss=0.18)
        m_top  = _make_pbr("M_Stu_Top_Default",  (0.06, 0.13, 0.28), roughness=0.72)
        m_bot  = _make_pbr("M_Stu_Bot_Default",  (0.08, 0.09, 0.12), roughness=0.78)
        m_shoe = _make_pbr("M_Stu_Shoe_Default", (0.86, 0.86, 0.84), roughness=0.50)
        me.materials.clear()
        for m_s in (m_skin, m_top, m_bot, m_shoe):
            me.materials.append(m_s)

        vg_names = [vg.name for vg in body_o.vertex_groups]
        v_dom = []
        v_z = [v.co.z for v in me.vertices]
        z_max = max(v_z) if v_z else 1.72
        sh = z_max / 1.78  # scale ratio relative to 1.78m male height (0.933 for 1.66m female)

        for v in me.vertices:
            if v.groups:
                dom_g = max(v.groups, key=lambda g: g.weight).group
                v_dom.append(vg_names[dom_g] if dom_g < len(vg_names) else "")
            else:
                v_dom.append("")

        SHOE_VG = {"LeftFoot", "LeftToeBase", "RightFoot", "RightToeBase"}
        BOT_VG  = {"Hips", "LeftUpLeg", "LeftUpLegHalf", "LeftUpLegSwing", "LeftKnee", "LeftLeg",
                   "RightUpLeg", "RightUpLegHalf", "RightUpLegSwing", "RightKnee", "RightLeg"}
        TOP_VG  = {"Spine", "Spine1", "Spine2", "LeftShoulder", "RightShoulder",
                   "LeftArm", "LeftArmSwing", "LeftArmTwist", "RightArm", "RightArmSwing", "RightArmTwist"}
        if long_sleeve:
            TOP_VG |= {"LeftElbow", "LeftForeArm", "LeftForeArmTwist", "RightElbow", "RightForeArm", "RightForeArmTwist"}

        # Assign outfit slots per polygon + record per-vertex cloth thickness inflation
        v_inflate = [0.0] * len(me.vertices)
        for poly in me.polygons:
            cz = poly.center.z
            # Pick majority bone among polygon's vertices
            votes = {}
            for vi in poly.vertices:
                dn = v_dom[vi]
                votes[dn] = votes.get(dn, 0) + 1
            dom = max(votes.items(), key=lambda kv: kv[1])[0]

            if dom in SHOE_VG or cz < 0.112 * sh:
                slot_i = 3  # Shoes
                inf = 0.007
            elif (dom in BOT_VG and cz < 0.995 * sh) or (cz < 0.945 * sh and dom not in ("LeftHand", "RightHand", "LeftForeArm", "RightForeArm", "LeftWrist", "RightWrist") and "Hand" not in dom):
                slot_i = 2  # Pants / Long skirt
                inf = 0.005
            elif (dom in TOP_VG and cz < 1.495 * sh) or (dom == "Neck" and cz < 1.480 * sh):
                if (not long_sleeve) and ("Arm" in dom) and cz < 1.245 * sh:
                    slot_i = 0  # Short sleeve ends above elbow!
                    inf = 0.0
                else:
                    slot_i = 1  # Shirt / UNAIR Almamater
                    inf = 0.0055
            else:
                slot_i = 0  # Head, Neck, Hands, bare forearms
                inf = 0.0

            poly.material_index = slot_i
            if inf > 0.0:
                for vi in poly.vertices:
                    if inf > v_inflate[vi]:
                        v_inflate[vi] = inf

        # Subtle outward cloth offset along vertex normal for crisp garment silhouette
        for vi, inf in enumerate(v_inflate):
            if inf > 0.0:
                v = me.vertices[vi]
                v.co += v.normal * inf
        me.update()

        # Light clean decimation (preserves all vertex weights + 4 outfit material slots!)
        if decimate_body < 0.99:
            mod = body_o.modifiers.new("DecBody", "DECIMATE")
            mod.ratio = decimate_body
            with bpy.context.temp_override(object=body_o, active_object=body_o, selected_objects=[body_o]):
                bpy.ops.object.modifier_apply(modifier=mod.name)
        body_o.data.name = f"Mesh_{arch_name}_Body"

    # Light decimation on hair/kerudung for fast EEVEE rendering
    for ao in acc_objs:
        if ao.data and len(ao.data.polygons) > 10000:
            mod = ao.modifiers.new("DecAcc", "DECIMATE")
            mod.ratio = 0.55
            with bpy.context.temp_override(object=ao, active_object=ao, selected_objects=[ao]):
                bpy.ops.object.modifier_apply(modifier=mod.name)
        if ao.data:
            ao.data.name = f"Mesh_{arch_name}_{ao.name}"

    return arm, body_o, acc_objs, keep_acts


def _make_backpack_mesh():
    """Build a crisp stylized 3D student backpack mesh (local -Y=front, +Y=back of student!)."""
    import bpy, bmesh
    from mathutils import Matrix
    bm = bmesh.new()
    # Main canvas pack body
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.16, 0.0)) @ Matrix.Diagonal((0.30, 0.15, 0.42, 1.0)))
    # Lower front zippered pocket
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.24, -0.09)) @ Matrix.Diagonal((0.25, 0.06, 0.18, 1.0)))
    # Top rounded flap
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0.0, 0.14, 0.21)) @ Matrix.Diagonal((0.27, 0.13, 0.06, 1.0)))
    # Shoulder strap anchors wrapping forward toward shoulders
    for sx in (-0.11, 0.11):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((sx, 0.04, 0.08)) @ Matrix.Diagonal((0.045, 0.14, 0.26, 1.0)))
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.015, segments=2, affect="EDGES")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Mesh_Student_Backpack")
    bm.to_mesh(me); bm.free()
    me.materials.append(_make_pbr("M_Stu_Pack_Default", (0.07, 0.08, 0.10), roughness=0.78))
    return me


def build_semi_real_students(sc, dg):
    """Spawn 54 living, dressed, animated semi-real UNAIR students from user's models/manekin/!"""
    import bpy
    from mathutils import Vector

    col_stu = _ensure_col("09_V2_Mahasiswa_SemiReal")
    col_tpl = bpy.data.collections.new("99_Templates_Hidden")
    # Do NOT link template collection to scene so templates never render!

    # Outfit & skin & hijab material palettes (authentic Indonesian UNAIR campus look!)
    skins = [
        _make_pbr("M_Skin_ID_1", (0.68, 0.44, 0.30), roughness=0.50, sss=0.18),
        _make_pbr("M_Skin_ID_2", (0.58, 0.37, 0.24), roughness=0.52, sss=0.18),
        _make_pbr("M_Skin_ID_3", (0.74, 0.50, 0.36), roughness=0.48, sss=0.18),
    ]
    tops_alma = _make_pbr("M_Top_Almamater_UNAIR", (0.032, 0.082, 0.220), roughness=0.68)  # Iconic UNAIR Navy Blue!
    tops_casual = [
        _make_pbr("M_Top_White",  (0.84, 0.84, 0.82), roughness=0.72),
        _make_pbr("M_Top_Cream",  (0.76, 0.69, 0.56), roughness=0.74),
        _make_pbr("M_Top_Sage",   (0.24, 0.36, 0.28), roughness=0.74),
        _make_pbr("M_Top_Sky",    (0.32, 0.50, 0.72), roughness=0.70),
        _make_pbr("M_Top_Maroon", (0.34, 0.08, 0.11), roughness=0.72),
        _make_pbr("M_Top_Charc",  (0.10, 0.11, 0.13), roughness=0.76),
        _make_pbr("M_Top_Terrac", (0.58, 0.26, 0.16), roughness=0.74),
        _make_pbr("M_Top_Mustard",(0.72, 0.54, 0.14), roughness=0.74),
    ]
    bots = [
        _make_pbr("M_Bot_Black",  (0.05, 0.055, 0.065), roughness=0.78),
        _make_pbr("M_Bot_Denim",  (0.09, 0.16, 0.29), roughness=0.80),
        _make_pbr("M_Bot_Khaki",  (0.46, 0.39, 0.28), roughness=0.76),
        _make_pbr("M_Bot_Grey",   (0.20, 0.21, 0.23), roughness=0.78),
        _make_pbr("M_Bot_Navy",   (0.06, 0.09, 0.17), roughness=0.78),
    ]
    shoes = [
        _make_pbr("M_Shoe_White", (0.86, 0.86, 0.84), roughness=0.46),
        _make_pbr("M_Shoe_Black", (0.05, 0.05, 0.06), roughness=0.52),
        _make_pbr("M_Shoe_Navy",  (0.08, 0.11, 0.20), roughness=0.50),
    ]
    hijabs = [
        _make_pbr("M_Hijab_Cream",  (0.80, 0.72, 0.60), roughness=0.76),
        _make_pbr("M_Hijab_Maroon", (0.34, 0.07, 0.10), roughness=0.76),
        _make_pbr("M_Hijab_Navy",   (0.05, 0.09, 0.22), roughness=0.76),
        _make_pbr("M_Hijab_Dusty",  (0.56, 0.34, 0.40), roughness=0.76),
        _make_pbr("M_Hijab_Sage",   (0.32, 0.42, 0.34), roughness=0.76),
        _make_pbr("M_Hijab_Black",  (0.05, 0.05, 0.06), roughness=0.78),
        _make_pbr("M_Hijab_Coksu",  (0.46, 0.33, 0.24), roughness=0.76),
    ]
    hairs = [
        _make_pbr("M_Hair_Black",   (0.035, 0.032, 0.030), roughness=0.52),
        _make_pbr("M_Hair_DkBrown", (0.085, 0.055, 0.038), roughness=0.50),
    ]
    packs = [
        _make_pbr("M_Pack_Black",  (0.05, 0.055, 0.06), roughness=0.78),
        _make_pbr("M_Pack_Navy",   (0.06, 0.10, 0.22), roughness=0.78),
        _make_pbr("M_Pack_Olive",  (0.16, 0.22, 0.14), roughness=0.80),
        _make_pbr("M_Pack_Maroon", (0.28, 0.08, 0.10), roughness=0.78),
        _make_pbr("M_Pack_Grey",   (0.28, 0.30, 0.33), roughness=0.78),
    ]

    # Load 6 diverse semi-real student archetypes from user's models/manekin/
    arch_specs = [
        ("Pria_P3",   os.path.join(MANEKIN_DIR, "rambut", "sederhana", "semi_pria_P3.glb"),    False, 1.347),
        ("Pria_P12",  os.path.join(MANEKIN_DIR, "rambut", "sederhana", "semi_pria_P12.glb"),   True,  1.347),
        ("Wanita_W6", os.path.join(MANEKIN_DIR, "rambut", "sederhana", "semi_wanita_W6.glb"),  False, 1.233),
        ("Wanita_W11",os.path.join(MANEKIN_DIR, "rambut", "sederhana", "semi_wanita_W11.glb"), True,  1.233),
        ("Hijab_K1",  os.path.join(MANEKIN_DIR, "kerudung", "sederhana", "semi_wanita_K1.glb"),True,  1.233),
        ("Hijab_K3",  os.path.join(MANEKIN_DIR, "kerudung", "sederhana", "semi_wanita_K3.glb"),True,  1.233),
    ]
    archetypes = {}
    for nm, path, lslv, v_walk in arch_specs:
        arm, body_o, acc_objs, acts = _prepare_student_archetype(path, nm, long_sleeve=lslv, decimate_body=0.22)
        # Move template objects out of active scene into hidden template collection
        for o in [arm, body_o] + acc_objs:
            if not o:
                continue
            for c in list(o.users_collection):
                c.objects.unlink(o)
            col_tpl.objects.link(o)
        archetypes[nm] = {"arm": arm, "body": body_o, "acc": acc_objs, "acts": acts, "v_walk": v_walk, "is_hijab": nm.startswith("Hijab")}
        print(f"  [StudentArchetype] Loaded {nm}: body={len(body_o.data.polygons)} tris, acc={len(acc_objs)}, acts={list(acts.keys())}")

    me_pack = _make_backpack_mesh()
    rng = random.Random(202612282)
    arch_keys = list(archetypes.keys())
    spawned = 0

    def _spawn_student(idx, arch_key, mode, pos_fn, yaw_rad, alma=False, has_pack=True):
        """Instantiate 1 rigged, dressed semi-real student with independent animation phase & outfit colors!
        pos_fn(t_sec) -> (x, y, z)
        """
        nonlocal spawned
        at = archetypes[arch_key]
        arm_c = at["arm"].copy()
        arm_c.data = at["arm"].data  # share armature bone structure cleanly
        arm_c.name = f"Stu_{idx:02d}_{arch_key}"
        arm_c.animation_data_clear()
        col_stu.objects.link(arm_c)

        # Duplicate body mesh object (SHARING mesh data!) with per-object outfit materials
        body_c = at["body"].copy()
        body_c.name = f"Stu_{idx:02d}_Body"
        body_c.parent = arm_c
        body_c.matrix_parent_inverse = at["body"].matrix_parent_inverse.copy()
        for mod in body_c.modifiers:
            if mod.type == "ARMATURE":
                mod.object = arm_c
        col_stu.objects.link(body_c)

        m_sk = rng.choice(skins)
        m_tp = tops_alma if alma else rng.choice(tops_casual)
        m_bt = bots[0] if alma else rng.choice(bots)
        m_sh = rng.choice(shoes)
        for si, mat_s in enumerate((m_sk, m_tp, m_bt, m_sh)):
            if si < len(body_c.material_slots):
                body_c.material_slots[si].link = "OBJECT"
                body_c.material_slots[si].material = mat_s

        # Duplicate Hair / Kerudung mesh(es) sharing mesh data + custom hijab/hair color!
        m_hj = rng.choice(hijabs)
        m_hr = rng.choice(hairs)
        for ai, acc_tpl in enumerate(at["acc"]):
            acc_c = acc_tpl.copy()
            acc_c.name = f"Stu_{idx:02d}_Acc{ai}"
            acc_c.parent = arm_c
            acc_c.matrix_parent_inverse = acc_tpl.matrix_parent_inverse.copy()
            for mod in acc_c.modifiers:
                if mod.type == "ARMATURE":
                    mod.object = arm_c
            col_stu.objects.link(acc_c)
            for si in range(len(acc_c.material_slots)):
                acc_c.material_slots[si].link = "OBJECT"
                acc_c.material_slots[si].material = m_hj if at["is_hijab"] else m_hr

        # Optional 3D Student Backpack parented directly to Spine2 bone!
        if has_pack and "Spine2" in arm_c.data.bones:
            bp = bpy.data.objects.new(f"Stu_{idx:02d}_Pack", me_pack)
            bp.material_slots[0].link = "OBJECT"
            bp.material_slots[0].material = rng.choice(packs)
            bp.parent = arm_c
            bp.parent_type = "BONE"
            bp.parent_bone = "Spine2"
            # Place neatly behind upper back (local Spine2 bone frame: bone Y runs up, Z/X perpendicular;
            # let's align backpack cleanly relative to armature root by parenting to arm_c at Z=1.22m on +Y back
            # OR simple direct child of Spine2 with exact neutral bone-space transform!)
            bp.parent_type = "OBJECT"
            bp.parent_bone = ""
            z_bp = 1.24 if arch_key.startswith("Pria") else 1.15
            bp.location = (0.0, 0.06, z_bp)
            bp.scale = (0.94, 0.94, 0.94) if not arch_key.startswith("Pria") else (1.0, 1.0, 1.0)
            col_stu.objects.link(bp)

        # Assign looping NLA action (Jalan / Diam / Melambai) with randomized natural phase!
        act = at["acts"].get(mode) or at["acts"].get("Diam")
        if act:
            ad = arm_c.animation_data_create()
            tr = ad.nla_tracks.new()
            tr.name = mode
            act_len = max(1.0, act.frame_range[1] - act.frame_range[0])
            phase_f = rng.uniform(0.0, act_len)
            st = tr.strips.new(mode, int(1 - phase_f), act)
            if hasattr(st, "action_slot") and hasattr(act, "slots") and len(act.slots) > 0:
                st.action_slot = act.slots[0]
            st.repeat = math.ceil((TOTAL_FRAMES + act_len + 20) / act_len)
            st.extrapolation = "HOLD"

        # Animate world position & heading (face is -Y -> rot_z = yaw_rad + pi/2!)
        arm_c.rotation_euler = (0.0, 0.0, yaw_rad + math.pi * 0.5)
        if mode == "Jalan":
            step_f = 12
            for fr in range(0, TOTAL_FRAMES + step_f + 1, step_f):
                t_s = (fr - 1) / float(FPS)
                arm_c.location = pos_fn(t_s)
                arm_c.keyframe_insert("location", frame=fr)
        else:
            arm_c.location = pos_fn(0.0)
        spawned += 1

    idx = 1

    # --- ZONE 1: JEMBATAN DANAU CINTA & CAUSEWAYS (12 students — hero opening shot 0-7s!) ---
    # 8 students walking smoothly UP and OVER the curved red-brick bridge in both directions!
    bridge_walkers = [
        (-28.0, -1.10, +1.0, "Hijab_K3",   True,  True),
        (-24.5, -0.35, +1.0, "Pria_P3",    True,  True),
        (-10.0, -1.25, +1.0, "Wanita_W6",  False, True),
        ( -4.0,  1.15, -1.0, "Pria_P12",   False, True),
        (  5.0, -0.85, +1.0, "Hijab_K1",   False, True),
        ( 12.0,  1.20, -1.0, "Wanita_W11", True,  True),
        ( 22.0,  0.55, -1.0, "Pria_P3",    False, True),
        (-36.0,  1.05, +1.0, "Hijab_K3",   False, False),
    ]
    for lx0, ly, sgn, ak, alma, pk in bridge_walkers:
        vw = archetypes[ak]["v_walk"] * sgn
        yaw = BR_ANG if sgn > 0 else BR_ANG + math.pi
        def _mk_br_fn(lx_s=lx0, ly_s=ly, v_s=vw):
            return lambda ts: bridge_deck_pt(lx_s + v_s * ts, ly_s)
        _spawn_student(idx, ak, "Jalan", _mk_br_fn(), yaw, alma=alma, has_pack=pk)
        idx += 1

    # 4 students standing/chatting along bridge railing admiring Danau Cinta!
    for lx, ly, look_side, ak, mode in [
        (-18.5, -1.65, -math.pi * 0.5, "Wanita_W6", "Diam"),
        (-17.3, -1.62, -math.pi * 0.5, "Hijab_K1",  "Melambai"),
        ( 19.0,  1.62,  math.pi * 0.5, "Pria_P12",  "Diam"),
        ( 20.2,  1.58,  math.pi * 0.5, "Pria_P3",   "Diam"),
    ]:
        p = bridge_deck_pt(lx, ly)
        _spawn_student(idx, ak, mode, lambda ts, pt=p: pt, BR_ANG + look_side, alma=(idx % 3 == 0), has_pack=True)
        idx += 1

    # --- ZONE 2: PLAZA DEPAN REKTORAT & TABEBUYA GROVE (12 students — 4-10s!) ---
    # 6 walking across Plaza Depan Rektorat (NE-SW & NW-SE diagonals under Tabebuya!)
    rek_walks = [
        ((-254.0, -284.0), (-228.0, -256.0), "Pria_P3",    True),
        ((-252.5, -285.2), (-226.5, -257.2), "Hijab_K3",   True),
        ((-224.0, -278.0), (-254.0, -264.0), "Wanita_W6",  False),
        ((-238.0, -252.0), (-268.0, -278.0), "Pria_P12",   False),
        ((-260.0, -270.0), (-230.0, -296.0), "Hijab_K1",   False),
        ((-222.0, -294.0), (-248.0, -266.0), "Wanita_W11", True),
    ]
    for (x0, y0), (x1, y1), ak, alma in rek_walks:
        dx, dy = x1 - x0, y1 - y0
        dist = max(1.0, math.hypot(dx, dy))
        ux, uy = dx / dist, dy / dist
        vw = archetypes[ak]["v_walk"]
        yaw = math.atan2(dy, dx)
        z0 = _ground_z(sc, dg, x0, y0, z_start=3.2, fallback=0.32)
        def _mk_lin(ax=x0, ay=y0, vx=ux * vw, vy=uy * vw, az=z0):
            return lambda ts: (ax + vx * ts, ay + vy * ts, az)
        _spawn_student(idx, ak, "Jalan", _mk_lin(), yaw, alma=alma, has_pack=True)
        idx += 1

    # 6 standing in two friendly chatting trios near Rektorat flags & Tabebuya shade
    rek_groups = [
        (-244.0, -276.0, 0.3,  "Hijab_K3",   "Diam",     True),
        (-242.7, -275.4, 3.4,  "Wanita_W6",  "Melambai", True),
        (-243.4, -277.0, 1.5,  "Pria_P3",    "Diam",     True),
        (-230.5, -272.5, -0.4, "Pria_P12",   "Diam",     False),
        (-229.2, -273.2, 2.7,  "Hijab_K1",   "Diam",     False),
        (-230.0, -271.2, -1.6, "Wanita_W11", "Diam",     False),
    ]
    for gx, gy, gyaw, ak, md, alma in rek_groups:
        gz = _ground_z(sc, dg, gx, gy, z_start=3.2, fallback=0.32)
        _spawn_student(idx, ak, md, lambda ts, p=(gx, gy, gz): p, gyaw, alma=alma, has_pack=(idx % 2 == 0))
        idx += 1

    # --- ZONE 3: MASJID ULUL 'AZMI PLAZA (8 students — Hero Masjid Pass 10-16s!) ---
    masjid_spots = [
        ((-300.0, -238.0), (-294.0, -220.0), "Hijab_K3",  "Jalan"),
        ((-298.8, -237.4), (-292.8, -219.4), "Hijab_K1",  "Jalan"),
        ((-288.0, -225.0), (-304.0, -235.0), "Pria_P3",   "Jalan"),
        ((-316.0, -234.0), (-306.0, -218.0), "Pria_P12",  "Jalan"),
        ((-295.5, -228.0), None,             "Hijab_K3",  "Diam"),
        ((-294.3, -227.5), None,             "Wanita_W6", "Diam"),
        ((-310.0, -226.5), None,             "Pria_P3",   "Diam"),
        ((-308.8, -226.0), None,             "Pria_P12",  "Melambai"),
    ]
    for p0, p1, ak, md in masjid_spots:
        z_m = _ground_z(sc, dg, p0[0], p0[1], z_start=5.5, fallback=1.8)
        if md == "Jalan" and p1:
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            dist = max(1.0, math.hypot(dx, dy))
            ux, uy = dx / dist, dy / dist
            vw = archetypes[ak]["v_walk"]
            # Sample Z cleanly along sloped Masjid steps/plaza!
            def _mk_mas(ax=p0[0], ay=p0[1], vx=ux * vw, vy=uy * vw):
                def _fn(ts):
                    nx = ax + vx * min(ts, 22.0)
                    ny = ay + vy * min(ts, 22.0)
                    return (nx, ny, _ground_z(sc, dg, nx, ny, z_start=5.5, fallback=1.6))
                return _fn
            _spawn_student(idx, ak, "Jalan", _mk_mas(), math.atan2(dy, dx), alma=(idx % 4 == 0), has_pack=False)
        else:
            yaw = rng.uniform(0.0, math.tau)
            _spawn_student(idx, ak, md, lambda ts, pt=(p0[0], p0[1], z_m): pt, yaw, alma=False, has_pack=False)
        idx += 1

    # --- ZONE 4: JALAN MALIOBORO EAST & WEST SIDEWALKS + MEDIAN (14 students — 16-24s!) ---
    # Walk along both wide tiled sidewalks (across = +11.4 West, -11.4 East, Z = 0.34m exact!)
    mal_walks = [
        (-86.0,  11.4, +1.0, "Hijab_K1",   True),
        (-84.5,  10.7, +1.0, "Wanita_W6",  True),
        (-52.0, -11.3, +1.0, "Pria_P3",    False),
        (-34.0,  11.5, -1.0, "Pria_P12",   False),
        (-10.0, -11.4, +1.0, "Hijab_K3",   True),
        (  6.0,  11.2, +1.0, "Wanita_W11", False),
        ( 24.0, -11.5, -1.0, "Pria_P3",    False),
        ( 40.0,  11.4, +1.0, "Hijab_K1",   False),
        ( 56.0, -11.3, +1.0, "Pria_P12",   True),
        ( 78.0,  11.3, -1.0, "Wanita_W6",  False),
    ]
    for along0, acr, sgn, ak, alma in mal_walks:
        vw = archetypes[ak]["v_walk"] * sgn
        yaw = MAL_ANG if sgn > 0 else MAL_ANG + math.pi
        def _mk_mal(a0=along0, ac=acr, v=vw):
            def _fn(ts):
                wx, wy = mpt_xy(a0 + v * ts, ac)
                return (wx, wy, 0.34)
            return _fn
        _spawn_student(idx, ak, "Jalan", _mk_mal(), yaw, alma=alma, has_pack=True)
        idx += 1

    # 4 students chatting near Malioboro covered walkways & zebra crosswalks
    for along_s, acr_s, ak in [(-62.0, 11.8, "Hijab_K3"), (-60.8, 11.6, "Pria_P3"), (12.0, -11.6, "Wanita_W11"), (13.2, -11.4, "Hijab_K1")]:
        wx, wy = mpt_xy(along_s, acr_s)
        _spawn_student(idx, ak, "Diam", lambda ts, p=(wx, wy, 0.34): p, MAL_ANG + rng.uniform(-1.5, 1.5), alma=(idx % 2 == 0), has_pack=True)
        idx += 1

    # --- ZONE 5: GEDUNG NANI, GKB NANO & ACC PLAZAS (8 students — 23-29s!) ---
    north_spots = [
        # NANI front drop-off & plaza
        ((-170.0, -40.0), (-166.0, -15.0), "Hijab_K3",  "Jalan", True),
        ((-168.8, -39.2), (-164.8, -14.2), "Pria_P3",   "Jalan", True),
        # GKB NANO entrance plaza
        ((-148.0,  72.0), (-145.0,  96.0), "Wanita_W6", "Jalan", False),
        ((-146.5,  80.0), None,            "Pria_P12",  "Diam",  True),
        # ACC front plaza & grand entrance staircase apron
        ((-238.0, 152.0), (-212.0, 166.0), "Hijab_K1",  "Jalan", False),
        ((-236.5, 151.0), (-210.5, 165.0), "Wanita_W11","Jalan", False),
        ((-216.0, 160.0), None,            "Pria_P3",   "Diam",  True),
        ((-214.6, 160.8), None,            "Hijab_K3",  "Melambai", True),
    ]
    for p0, p1, ak, md, alma in north_spots:
        z_n = _ground_z(sc, dg, p0[0], p0[1], z_start=3.2, fallback=0.24)
        if md == "Jalan" and p1:
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            dist = max(1.0, math.hypot(dx, dy))
            ux, uy = dx / dist, dy / dist
            vw = archetypes[ak]["v_walk"]
            def _mk_n(ax=p0[0], ay=p0[1], vx=ux * vw, vy=uy * vw, az=z_n):
                return lambda ts: (ax + vx * ts, ay + vy * ts, az)
            _spawn_student(idx, ak, "Jalan", _mk_n(), math.atan2(dy, dx), alma=alma, has_pack=True)
        else:
            _spawn_student(idx, ak, md, lambda ts, p=(p0[0], p0[1], z_n): p, rng.uniform(0.0, math.tau), alma=alma, has_pack=True)
        idx += 1

    print(f"  [StudentsV2] Spawned {spawned} dressed & animated SEMI-REAL UNAIR students!")


# ============================================================================
# UPGRADE #1B: BUS FLASH UNAIR + MOVING INDONESIAN TRAFFIC + PARKED FLEET
# ============================================================================

def _load_vehicle_template(glb_path, name_prefix, is_bus_flash=False, lights_on=True):
    """Import a glb_v2/kendaraan/*_semi.glb, join into 1 GPU-instanced mesh grounded at Z=0 (front=+Y),
    optionally reskin into iconic BUS FLASH UNAIR, and enable glowing golden-hour headlights & ruby taillights!"""
    import bpy, bmesh

    before = {o.name for o in bpy.data.objects}
    bpy.ops.import_scene.gltf(filepath=glb_path)
    baru = [o for o in bpy.data.objects if o.name not in before]
    bpy.context.view_layer.update()

    bm_all = bmesh.new()
    mat_list = []
    mat_map = {}
    paint_slot = -1

    def _get_mat(orig_m):
        nonlocal paint_slot
        if orig_m is None:
            return 0
        key = orig_m.name
        if key in mat_map:
            return mat_map[key]
        mc = orig_m.copy()
        mc.name = f"{name_prefix}_{orig_m.name}"
        _, bsdf = _ensure_bsdf(mc)
        ln = orig_m.name.lower()
        idx = len(mat_list)
        if bsdf:
            # Reskin Bus Flash UNAIR!
            if is_bus_flash:
                if "kt_cat_dua" in ln:
                    bsdf.inputs["Base Color"].default_value = (0.94, 0.95, 0.97, 1.0)  # Crisp upper white
                    bsdf.inputs["Roughness"].default_value = 0.24
                elif "kt_cat" in ln:
                    bsdf.inputs["Base Color"].default_value = (0.025, 0.085, 0.260, 1.0)  # UNAIR Navy Blue!
                    bsdf.inputs["Roughness"].default_value = 0.22
                    bsdf.inputs["Metallic"].default_value = 0.25
                elif "kt_pita" in ln or "stiker" in ln:
                    bsdf.inputs["Base Color"].default_value = (0.96, 0.72, 0.04, 1.0)  # UNAIR Gold stripe!
                    bsdf.inputs["Roughness"].default_value = 0.28
            else:
                if ln.startswith("kt_cat") and "dua" not in ln and paint_slot < 0:
                    paint_slot = idx
                    bsdf.inputs["Roughness"].default_value = 0.18
                    bsdf.inputs["Metallic"].default_value = 0.35
                    if "Coat Weight" in bsdf.inputs:
                        bsdf.inputs["Coat Weight"].default_value = 0.90
                        bsdf.inputs["Coat Roughness"].default_value = 0.04
            # Headlights & taillights glow warmly at golden hour!
            if lights_on:
                if "lampu_merah" in ln or "rem" in ln:
                    if "Emission Color" in bsdf.inputs:
                        bsdf.inputs["Emission Color"].default_value = (1.0, 0.06, 0.03, 1.0)
                        bsdf.inputs["Emission Strength"].default_value = 6.5
                elif "kt_lampu" in ln and "mundur" not in ln and "sein" not in ln:
                    if "Emission Color" in bsdf.inputs:
                        bsdf.inputs["Emission Color"].default_value = (1.0, 0.92, 0.74, 1.0)
                        bsdf.inputs["Emission Strength"].default_value = 7.5
                elif "kt_led" in ln:
                    if "Emission Color" in bsdf.inputs:
                        bsdf.inputs["Emission Color"].default_value = (1.0, 0.75, 0.18, 1.0)
                        bsdf.inputs["Emission Strength"].default_value = 4.2
            # Crisp reflective car glass
            if "kaca" in ln:
                bsdf.inputs["Base Color"].default_value = (0.03, 0.05, 0.07, 1.0)
                bsdf.inputs["Roughness"].default_value = 0.05
                bsdf.inputs["Metallic"].default_value = 0.18
                if "Coat Weight" in bsdf.inputs:
                    bsdf.inputs["Coat Weight"].default_value = 1.0
        mat_list.append(mc)
        mat_map[key] = idx
        return idx

    for o in baru:
        if o.type != "MESH" or not o.data:
            continue
        me_t = o.data.copy()
        me_t.transform(o.matrix_world)
        remap = [_get_mat(m) for m in me_t.materials] if me_t.materials else [0]
        bm_p = bmesh.new()
        bm_p.from_mesh(me_t)
        v_map = [bm_all.verts.new(v.co) for v in bm_p.verts]
        for f in bm_p.faces:
            try:
                nf = bm_all.faces.new([v_map[v.index] for v in f.verts])
                nf.material_index = remap[min(f.material_index, len(remap) - 1)]
                nf.smooth = f.smooth
            except ValueError:
                pass
        bm_p.free()
        bpy.data.meshes.remove(me_t)

    for o in baru:
        bpy.data.objects.remove(o, do_unlink=True)

    if bm_all.verts:
        zmin = min(v.co.z for v in bm_all.verts)
        if abs(zmin) > 1e-4:
            for v in bm_all.verts:
                v.co.z -= zmin

    me_out = bpy.data.meshes.new(f"Mesh_{name_prefix}")
    bm_all.to_mesh(me_out); bm_all.free()
    for m in mat_list:
        me_out.materials.append(m)
    return me_out, paint_slot


def build_campus_traffic_and_parking(sc, dg):
    """Add 2 moving Bus Flash UNAIR + 14 moving Indonesian cars + 36 parked cars + 28 parked motorcycles!"""
    import bpy

    col_trf = _ensure_col("09b_V2_Traffic_And_Parking")
    rng = random.Random(202612283)

    # Moving vehicle templates (headlights & taillights ON!)
    me_bus, _          = _load_vehicle_template(os.path.join(KENDARAAN_DIR, "bus_kota_semi.glb"),   "BusFlash_UNAIR", is_bus_flash=True,  lights_on=True)
    me_mpv_m, ps_mpv_m = _load_vehicle_template(os.path.join(KENDARAAN_DIR, "mobil_mpv_semi.glb"),  "CarMove_MPV",    is_bus_flash=False, lights_on=True)
    me_suv_m, ps_suv_m = _load_vehicle_template(os.path.join(KENDARAAN_DIR, "mobil_suv_semi.glb"),  "CarMove_SUV",    is_bus_flash=False, lights_on=True)
    me_cty_m, ps_cty_m = _load_vehicle_template(os.path.join(KENDARAAN_DIR, "mobil_city_semi.glb"), "CarMove_City",   is_bus_flash=False, lights_on=True)
    me_sdn_m, ps_sdn_m = _load_vehicle_template(os.path.join(KENDARAAN_DIR, "mobil_sedan_semi.glb"),"CarMove_Sedan",  is_bus_flash=False, lights_on=True)

    # Parked vehicle templates (headlights OFF!)
    me_mpv_p, ps_mpv_p = _load_vehicle_template(os.path.join(KENDARAAN_DIR, "mobil_mpv_semi.glb"),  "CarPark_MPV",    is_bus_flash=False, lights_on=False)
    me_suv_p, ps_suv_p = _load_vehicle_template(os.path.join(KENDARAAN_DIR, "mobil_suv_semi.glb"),  "CarPark_SUV",    is_bus_flash=False, lights_on=False)
    me_cty_p, ps_cty_p = _load_vehicle_template(os.path.join(KENDARAAN_DIR, "mobil_city_semi.glb"), "CarPark_City",   is_bus_flash=False, lights_on=False)
    me_sdn_p, ps_sdn_p = _load_vehicle_template(os.path.join(KENDARAAN_DIR, "mobil_sedan_semi.glb"),"CarPark_Sedan",  is_bus_flash=False, lights_on=False)
    me_mtr_p, ps_mtr_p = _load_vehicle_template(os.path.join(KENDARAAN_DIR, "motor_matik_semi.glb"),"MotorPark_Matik",is_bus_flash=False, lights_on=False)

    car_paints = [
        _make_pbr("M_Car_PearlWhite", (0.86, 0.87, 0.88), roughness=0.16, metallic=0.22),
        _make_pbr("M_Car_Silver",     (0.56, 0.59, 0.62), roughness=0.18, metallic=0.58),
        _make_pbr("M_Car_Graphite",   (0.14, 0.15, 0.17), roughness=0.18, metallic=0.48),
        _make_pbr("M_Car_Obsidian",   (0.03, 0.035, 0.04), roughness=0.14, metallic=0.35),
        _make_pbr("M_Car_Maroon",     (0.32, 0.04, 0.05), roughness=0.18, metallic=0.45),
        _make_pbr("M_Car_Navy",       (0.04, 0.09, 0.22), roughness=0.18, metallic=0.45),
        _make_pbr("M_Car_Champagne",  (0.55, 0.49, 0.40), roughness=0.20, metallic=0.42),
    ]
    for mp in car_paints:
        _, b = _ensure_bsdf(mp)
        if b and "Coat Weight" in b.inputs:
            b.inputs["Coat Weight"].default_value = 0.92
            b.inputs["Coat Roughness"].default_value = 0.04

    move_cars = [(me_mpv_m, ps_mpv_m), (me_suv_m, ps_suv_m), (me_cty_m, ps_cty_m), (me_sdn_m, ps_sdn_m)]
    park_cars = [(me_mpv_p, ps_mpv_p), (me_suv_p, ps_suv_p), (me_cty_p, ps_cty_p), (me_sdn_p, ps_sdn_p)]

    def _paint_car(ob, ps, mat_paint):
        if ps >= 0 and ps < len(ob.material_slots):
            ob.material_slots[ps].link = "OBJECT"
            ob.material_slots[ps].material = mat_paint

    def _animate_malioboro_vehicle(name, me, ps, paint_m, across, along_at_t20, speed_mps, direction=+1):
        """Animate vehicle driving smoothly along Malioboro carriageway (Z=0.22m exact, Left-Hand Drive!).
        along_at_t20: exact 'along' coordinate at t = 20.0s (right when drone glides down Malioboro!).
        """
        ob = bpy.data.objects.new(name, me)
        col_trf.objects.link(ob)
        if paint_m:
            _paint_car(ob, ps, paint_m)
        heading = MAL_ANG if direction > 0 else MAL_ANG + math.pi
        ob.rotation_euler = (0.0, 0.0, heading - math.pi * 0.5)  # Front is +Y!

        # Wrap seamlessly along [-135 .. +135] (270m loop) so road stays lively for the entire 36s!
        span = 250.0
        a_min = -125.0
        # Compute continuous un-wrapped position OR clamp/wrap cleanly with zero mid-frame jump during 14..26s
        # Better: pick start so during t=0..36s vehicle stays cleanly inside road [-128..+128] or moves smoothly along extended axis!
        # Wait: at speed 5.5 m/s * 36s = 198m! Malioboro + South/North straight approaches is 260m long (-128..+132)!
        # So EVERY Malioboro vehicle fits cleanly inside the road without ANY teleport jump!
        v_signed = speed_mps * direction
        a0 = along_at_t20 - v_signed * 20.0
        for fr in (0, TOTAL_FRAMES + 2):
            t_s = (fr - 1) / float(FPS)
            a_cur = a0 + v_signed * t_s
            wx, wy = mpt_xy(a_cur, across)
            ob.location = (wx, wy, 0.22)
            ob.keyframe_insert("location", frame=fr)
        # Ensure linear interpolation on location F-curves (constant cruise speed!)
        if ob.animation_data and ob.animation_data.action:
            act = ob.animation_data.action
            fcs = []
            if hasattr(act, "fcurves"):
                fcs.extend(act.fcurves)
            for ly in getattr(act, "layers", []):
                for st in getattr(ly, "strips", []):
                    for cb in getattr(st, "channelbags", []):
                        fcs.extend(cb.fcurves)
            for fc in fcs:
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"

    # 1. TWO ICONIC BUS FLASH UNAIR crossing paths mid-Malioboro right during drone glide (t=18..22s)!
    # Left-Hand Drive: West carriageway (+across) goes NORTH (+1), East carriageway (-across) goes SOUTH (-1)!
    _animate_malioboro_vehicle("BusFlash_UNAIR_Northbound", me_bus, -1, None, across=+7.5, along_at_t20=-22.0, speed_mps=4.6, direction=+1)
    _animate_malioboro_vehicle("BusFlash_UNAIR_Southbound", me_bus, -1, None, across=-7.5, along_at_t20=+34.0, speed_mps=4.5, direction=-1)

    # 2. 10 MOVING INDONESIAN CARS on both carriageways of Jalan Malioboro (well-spaced, zero collisions!)
    mal_car_specs = [
        # West carriageway -> NORTH (+1)
        (+4.8, -66.0, 5.2, +1, 0),
        (+4.8, +14.0, 5.4, +1, 1),
        (+7.5, +54.0, 4.9, +1, 2),
        (+4.8, +86.0, 5.0, +1, 3),
        (+7.5, -92.0, 4.7, +1, 0),
        # East carriageway -> SOUTH (-1)
        (-4.8, +72.0, 5.3, -1, 1),
        (-4.8,  -8.0, 5.1, -1, 2),
        (-7.5, -48.0, 4.8, -1, 3),
        (-4.8, -80.0, 5.2, -1, 0),
        (-7.5, +96.0, 4.7, -1, 1),
    ]
    for ci, (acr, a20, spd, dr, ctype) in enumerate(mal_car_specs):
        me_c, ps_c = move_cars[ctype % len(move_cars)]
        _animate_malioboro_vehicle(f"Malioboro_Car_{ci:02d}", me_c, ps_c, car_paints[ci % len(car_paints)], acr, a20, spd, dr)

    # 3. 4 MOVING CARS along ACC South/West Ring Road & South Campus Entrance Road!
    extra_routes = [
        # ACC South boulevard heading West -> East
        ((-305.0, 134.0), (-175.0, 146.0), 4.2),
        ((-182.0, 141.0), (-310.0, 129.0), 4.0),
        # South approach road between Gerbang Utama & Danau Cinta/Rektorat
        ((-234.0, -405.0), (-212.0, -325.0), 3.6),
        ((-206.0, -328.0), (-228.0, -408.0), 3.5),
    ]
    for ri, (p0, p1, spd) in enumerate(extra_routes):
        me_c, ps_c = move_cars[(ri + 2) % len(move_cars)]
        ob = bpy.data.objects.new(f"CampusRoad_Car_{ri:02d}", me_c)
        col_trf.objects.link(ob)
        _paint_car(ob, ps_c, car_paints[(ri + 3) % len(car_paints)])
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        hdg = math.atan2(dy, dx)
        ob.rotation_euler = (0.0, 0.0, hdg - math.pi * 0.5)
        z_r = _ground_z(sc, dg, 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]), z_start=2.5, fallback=0.14)
        for fr, pt in [(0, p0), (TOTAL_FRAMES + 2, p1)]:
            ob.location = (pt[0], pt[1], z_r)
            ob.keyframe_insert("location", frame=fr)

    # 4. 36 NEATLY PARKED CARS + 28 PARKED MOTORCYCLES in real campus parking zones!
    parked_car_bays = [
        # ACC South-West parking bay (perpendicular parking rows, visible in ACC hero pass!)
        (-286.0, 166.0, math.radians(-30.0), 6, 3.2),
        (-278.0, 152.0, math.radians(-30.0), 5, 3.2),
        # ACC East/South bay
        (-196.0, 146.0, math.radians(15.0),  5, 3.3),
        # Rektorat South-East parking apron
        (-174.0, -296.0, math.radians(-55.0), 6, 3.2),
        (-164.0, -284.0, math.radians(-55.0), 5, 3.2),
        # FKM / FST West-side campus bay
        (-250.0, -110.0, MAL_ANG + math.pi * 0.5, 5, 3.2),
        # NANI / NANO East-side service bay
        (-95.0,  -30.0, MAL_ANG + math.pi * 0.5, 4, 3.4),
    ]
    n_pcar = 0
    for bx, by, ang_row, cnt, spacing in parked_car_bays:
        ca, sa = math.cos(ang_row), math.sin(ang_row)
        for k in range(cnt):
            if rng.random() < 0.14:
                continue  # Realistic occasional empty parking stall!
            px = bx + k * spacing * ca
            py = by + k * spacing * sa
            pz = _ground_z(sc, dg, px, py, z_start=2.5, fallback=0.14)
            me_c, ps_c = rng.choice(park_cars)
            ob = bpy.data.objects.new(f"ParkedCar_{n_pcar:02d}", me_c)
            col_trf.objects.link(ob)
            _paint_car(ob, ps_c, rng.choice(car_paints))
            # Park perpendicular to row (nose in/out cleanly)
            car_hdg = ang_row + math.pi * 0.5 + (math.pi if rng.random() < 0.35 else 0.0)
            ob.location = (px, py, pz)
            ob.rotation_euler = (0.0, 0.0, car_hdg - math.pi * 0.5 + rng.uniform(-0.04, 0.04))
            n_pcar += 1

    # 28 Parked Motorcycles neatly lined up in motorcycle parking pockets (FKM/FST, Rektorat side, ACC!)
    moto_rows = [
        (-242.0, -138.0, MAL_ANG, 10, 1.15),
        (-264.0,  156.0, math.radians(-30.0), 10, 1.15),
        (-182.0, -310.0, math.radians(-55.0), 8, 1.15),
    ]
    n_pmoto = 0
    for mx, my, ang_r, cnt, sp in moto_rows:
        ca, sa = math.cos(ang_r), math.sin(ang_r)
        for k in range(cnt):
            px = mx + k * sp * ca
            py = my + k * sp * sa
            pz = _ground_z(sc, dg, px, py, z_start=2.5, fallback=0.14)
            ob = bpy.data.objects.new(f"ParkedMoto_{n_pmoto:02d}", me_mtr_p)
            col_trf.objects.link(ob)
            _paint_car(ob, ps_mtr_p, rng.choice(car_paints))
            ob.location = (px, py, pz)
            ob.rotation_euler = (0.0, 0.0, ang_r + rng.uniform(-0.08, 0.08))
            n_pmoto += 1

    print(f"  [TrafficV2] Added 2 Bus Flash UNAIR + 14 moving cars + {n_pcar} parked cars + {n_pmoto} parked motorcycles!")


# ============================================================================
# UPGRADE #1C: ANIMATED FLOCK OF 14 SOARING GOLDEN-HOUR BIRDS
# ============================================================================

def build_soaring_birds():
    """Add 14 sleek flapping birds gliding across Danau Cinta & Rektorat in the opening golden-hour sky!"""
    import bpy, bmesh

    col_b = _ensure_col("09c_V2_Soaring_Birds")
    m_bird = _make_pbr("M_Bird_Silhouette", (0.14, 0.13, 0.12), roughness=0.65)
    rng = random.Random(202612284)

    # Create base sleek V-wing bird mesh + Shape Key for wing flap!
    bm = bmesh.new()
    # Body spine along +Y (forward)
    v_head = bm.verts.new((0.0,  0.34, 0.01))
    v_tail = bm.verts.new((0.0, -0.36, 0.00))
    v_lmid = bm.verts.new((-0.42, 0.06, 0.04))
    v_ltip = bm.verts.new((-0.95, -0.10, 0.12))
    v_rmid = bm.verts.new(( 0.42, 0.06, 0.04))
    v_rtip = bm.verts.new(( 0.95, -0.10, 0.12))
    bm.faces.new([v_head, v_lmid, v_tail])
    bm.faces.new([v_head, v_ltip, v_lmid])
    bm.faces.new([v_head, v_tail, v_rmid])
    bm.faces.new([v_head, v_rmid, v_rtip])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_base = bpy.data.meshes.new("Mesh_Soaring_Bird")
    bm.to_mesh(me_base); bm.free()
    me_base.materials.append(m_bird)

    for bi in range(14):
        me = me_base.copy()
        ob = bpy.data.objects.new(f"Bird_{bi:02d}", me)
        ob.visible_shadow = False
        col_b.objects.link(ob)

        # Flap shape key (wings up -> wings down cycle!)
        sk_b = ob.shape_key_add(name="Basis")
        sk_d = ob.shape_key_add(name="Downstroke")
        for vi, co in enumerate(sk_d.data):
            x = sk_b.data[vi].co.x
            if abs(x) > 0.7:
                co.co.z = -0.34
            elif abs(x) > 0.25:
                co.co.z = -0.12

        ph = rng.uniform(0.0, 14.0)
        per = rng.randint(12, 16)
        for fr in range(0, TOTAL_FRAMES + 20, per // 2):
            val = 0.5 + 0.5 * math.sin(math.tau * (fr + ph) / float(per))
            sk_d.value = val
            sk_d.keyframe_insert("value", frame=fr)

        # Gentle soaring arc from SW Danau Cinta across Rektorat roof toward NE sky!
        off_x = rng.uniform(-16.0, 16.0)
        off_y = rng.uniform(-14.0, 14.0)
        off_z = rng.uniform(-4.0, 6.0)
        sc_b = rng.uniform(0.75, 1.15)
        ob.scale = (sc_b, sc_b, sc_b)
        p_start = (-338.0 + off_x, -305.0 + off_y, 30.0 + off_z)
        p_end   = (-115.0 + off_x * 1.4, -135.0 + off_y * 1.4, 52.0 + off_z)
        hdg = math.atan2(p_end[1] - p_start[1], p_end[0] - p_start[0])
        ob.rotation_euler = (0.0, 0.0, hdg - math.pi * 0.5)
        for fr in range(0, TOTAL_FRAMES + 25, 24):
            u = fr / float(TOTAL_FRAMES)
            # Gentle thermal bobbing
            z_bob = 2.2 * math.sin(u * math.tau * 2.5 + ph)
            ob.location = (
                p_start[0] + (p_end[0] - p_start[0]) * u,
                p_start[1] + (p_end[1] - p_start[1]) * u,
                p_start[2] + (p_end[2] - p_start[2]) * u + z_bob,
            )
            ob.keyframe_insert("location", frame=fr)

    print("  [BirdsV2] Added 14 animated flapping golden-hour birds!")


# ============================================================================
# UPGRADE #2: DRAMATIC GOLDEN-HOUR SKY CLOUD DOME, GOD RAYS, RIPPLES & COMP
# ============================================================================

def upgrade_sky_clouds_water_and_comp(sc):
    """Build visible backlit golden-hour panoramic sky cloud dome, volumetric sun shafts, fountain ripples & anamorphic streak!"""
    import bpy, bmesh
    from mathutils import Matrix, Vector

    col_fx = _ensure_col("09d_V2_SkyClouds_GodRays")

    # 1. Remove old flat cloud plane that sat above camera pitch & build a TRUE 3D PANORAMIC GOLDEN CLOUD DOME!
    old_c = bpy.data.objects.get("Golden_Clouds_Deck")
    if old_c:
        bpy.data.objects.remove(old_c, do_unlink=True)

    # Panoramic backlit cumulus + wispy cirrus cloud dome (R = 3200m, Z = 80m..1400m)
    # Visible in EVERY horizontal & low-angle shot AND reflected cleanly in Danau Cinta!
    m_cdome = bpy.data.materials.new("M_Golden_Clouds_Dome_V2")
    m_cdome.use_nodes = True
    if hasattr(m_cdome, "blend_method"):
        m_cdome.blend_method = "BLEND"
    nt = m_cdome.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.96
    bsdf.inputs["Base Color"].default_value = (1.0, 0.88, 0.72, 1.0)

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.name = "CloudDomeDrift"
    mp.inputs["Scale"].default_value = (0.00055, 0.00055, 0.00145)

    # Layer A: Broad puffy golden-hour cumulus cloud banks
    n_cum = nt.nodes.new("ShaderNodeTexNoise")
    n_cum.inputs["Scale"].default_value = 1.65
    n_cum.inputs["Detail"].default_value = 9.0
    n_cum.inputs["Roughness"].default_value = 0.62

    # Layer B: Fine wispy high-altitude golden cirrus streaks
    n_cir = nt.nodes.new("ShaderNodeTexNoise")
    n_cir.inputs["Scale"].default_value = 3.8
    n_cir.inputs["Detail"].default_value = 7.0
    n_cir.inputs["Roughness"].default_value = 0.55

    # Combine cumulus + cirrus density
    add_c = nt.nodes.new("ShaderNodeMath")
    add_c.operation = "MULTIPLY_ADD"
    add_c.inputs[1].default_value = 0.72
    mul_b = nt.nodes.new("ShaderNodeMath")
    mul_b.operation = "MULTIPLY"
    mul_b.inputs[1].default_value = 0.28

    ramp_a = nt.nodes.new("ShaderNodeValToRGB")
    ramp_a.color_ramp.elements[0].position = 0.44
    ramp_a.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_a.color_ramp.elements[1].position = 0.70
    ramp_a.color_ramp.elements[1].color = (0.88, 0.88, 0.88, 1.0)

    # Fade clouds out softly near ground horizon (Z < 140m) so horizon melts seamlessly!
    sep_z = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr_z = nt.nodes.new("ShaderNodeMapRange")
    mr_z.inputs["From Min"].default_value = 120.0
    mr_z.inputs["From Max"].default_value = 420.0
    mr_z.inputs["To Min"].default_value = 0.0
    mr_z.inputs["To Max"].default_value = 1.0
    mr_z.clamp = True

    mul_alpha = nt.nodes.new("ShaderNodeMath")
    mul_alpha.operation = "MULTIPLY"

    # Cloud shading gradient: warm peach-amber sunlit rims -> soft lavender-gold cloud undersides!
    ramp_col = nt.nodes.new("ShaderNodeValToRGB")
    ramp_col.color_ramp.elements[0].position = 0.45
    ramp_col.color_ramp.elements[0].color = (1.00, 0.76, 0.48, 1.0)  # Radiant golden-peach sunlit edge!
    e_mid = ramp_col.color_ramp.elements.new(0.60)
    e_mid.color = (1.00, 0.91, 0.78, 1.0)  # Creamy ivory-gold highlight
    ramp_col.color_ramp.elements[2].position = 0.78
    ramp_col.color_ramp.elements[2].color = (0.76, 0.68, 0.66, 1.0)  # Soft warm slate-peach thick core

    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], sep_z.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], n_cum.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], n_cir.inputs["Vector"])
    nt.links.new(n_cir.outputs["Fac"], mul_b.inputs[0])
    nt.links.new(n_cum.outputs["Fac"], add_c.inputs[0])
    nt.links.new(mul_b.outputs["Value"], add_c.inputs[2])
    nt.links.new(add_c.outputs["Value"], ramp_a.inputs["Fac"])
    nt.links.new(add_c.outputs["Value"], ramp_col.inputs["Fac"])
    nt.links.new(sep_z.outputs["Z"], mr_z.inputs["Value"])
    nt.links.new(ramp_a.outputs["Color"], mul_alpha.inputs[0])
    nt.links.new(mr_z.outputs["Result"], mul_alpha.inputs[1])
    nt.links.new(mul_alpha.outputs["Value"], bsdf.inputs["Alpha"])
    nt.links.new(ramp_col.outputs["Color"], bsdf.inputs["Base Color"])
    if "Emission Color" in bsdf.inputs:
        nt.links.new(ramp_col.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = 0.95
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Build smooth open hemisphere sky dome (R=3100m, Z=80..1550m, faces pointing inward!)
    bm_d = bmesh.new()
    n_u, n_v = 48, 14
    rings = []
    for iv in range(n_v + 1):
        el_r = math.radians(2.0 + (iv / float(n_v)) * 68.0)
        r_ring = 3200.0 * math.cos(el_r)
        z_ring = 3200.0 * math.sin(el_r) * 0.55 + 40.0
        ring = []
        for iu in range(n_u):
            th = math.tau * (iu / float(n_u))
            ring.append(bm_d.verts.new((r_ring * math.cos(th) - 200.0, r_ring * math.sin(th) - 60.0, z_ring)))
        rings.append(ring)
    for iv in range(n_v):
        for iu in range(n_u):
            inext = (iu + 1) % n_u
            # Winding inward toward campus!
            bm_d.faces.new([rings[iv][iu], rings[iv + 1][iu], rings[iv + 1][inext], rings[iv][inext]])
    for f in bm_d.faces:
        f.smooth = True
    me_d = bpy.data.meshes.new("Golden_Clouds_Dome_V2")
    bm_d.to_mesh(me_d); bm_d.free()
    me_d.materials.append(m_cdome)
    ob_d = bpy.data.objects.new("Golden_Clouds_Dome_V2", me_d)
    ob_d.visible_shadow = False
    col_fx.objects.link(ob_d)

    # 2. SUBTLE VOLUMETRIC GOLDEN SUN SHAFTS (GOD RAYS) aligned along WNW 298 deg / 16.5 deg sun ray!
    m_ray = bpy.data.materials.new("M_Golden_GodRays")
    m_ray.use_nodes = True
    if hasattr(m_ray, "blend_method"):
        m_ray.blend_method = "BLEND"
    nt_r = m_ray.node_tree
    nt_r.nodes.clear()
    out_r = nt_r.nodes.new("ShaderNodeOutputMaterial")
    bsdf_r = nt_r.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf_r.inputs["Base Color"].default_value = (1.0, 0.84, 0.55, 1.0)
    if "Emission Color" in bsdf_r.inputs:
        bsdf_r.inputs["Emission Color"].default_value = (1.0, 0.82, 0.48, 1.0)
        bsdf_r.inputs["Emission Strength"].default_value = 0.85

    tc_r = nt_r.nodes.new("ShaderNodeTexCoord")
    grad_r = nt_r.nodes.new("ShaderNodeTexGradient")
    grad_r.gradient_type = "QUADRATIC_SPHERE"
    mp_gr = nt_r.nodes.new("ShaderNodeMapping")
    mp_gr.inputs["Location"].default_value = (-1.0, -1.0, 0.0)
    mp_gr.inputs["Scale"].default_value = (2.0, 2.0, 1.0)
    mul_r = nt_r.nodes.new("ShaderNodeMath")
    mul_r.operation = "MULTIPLY"
    mul_r.inputs[1].default_value = 0.042  # Ultra-delicate atmospheric sun beam!

    nt_r.links.new(tc_r.outputs["Generated"], mp_gr.inputs["Vector"])
    nt_r.links.new(mp_gr.outputs["Vector"], grad_r.inputs["Vector"])
    nt_r.links.new(grad_r.outputs["Fac"], mul_r.inputs[0])
    nt_r.links.new(mul_r.outputs["Value"], bsdf_r.inputs["Alpha"])
    nt_r.links.new(bsdf_r.outputs["BSDF"], out_r.inputs["Surface"])

    # Sun direction vector
    el = math.radians(SUN_ELEV_DEG)
    az = math.radians(SUN_AZIMUTH_DEG)
    ray_dir = Vector((-math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), -math.sin(el))).normalized()
    ray_q = ray_dir.to_track_quat("X", "Z")  # X axis runs along the sun ray!

    shaft_spots = [
        (-285.0, -305.0, 22.0, 110.0, 32.0),  # Across Danau Cinta & Tabebuya!
        (-242.0, -268.0, 26.0, 120.0, 36.0),  # Across Plaza Depan Rektorat!
        (-312.0, -214.0, 24.0, 105.0, 30.0),  # Across Masjid Ulul 'Azmi & Minaret!
        (-182.0,  -45.0, 26.0, 130.0, 38.0),  # Slicing across Malioboro & Gedung NANI!
        (-168.0,   55.0, 32.0, 130.0, 40.0),  # Slicing between NANI & GKB NANO!
        (-232.0,  188.0, 28.0, 125.0, 36.0),  # Grazing ACC 5-sided diamond crown!
    ]
    bm_sh = bmesh.new()
    bmesh.ops.create_grid(bm_sh, x_segments=1, y_segments=1, size=0.5)
    me_sh = bpy.data.meshes.new("Mesh_SunShaft_Card")
    bm_sh.to_mesh(me_sh); bm_sh.free()
    me_sh.materials.append(m_ray)

    for si, (sx, sy, sz, slen, sw) in enumerate(shaft_spots):
        ob_s = bpy.data.objects.new(f"SunShaft_{si:02d}", me_sh)
        ob_s.location = (sx, sy, sz)
        ob_s.rotation_mode = "QUATERNION"
        # Tilt card upright along the sun ray so camera sees soft translucent beam
        ob_s.rotation_quaternion = ray_q @ Matrix.Rotation(math.radians(72.0), 3, "X").to_quaternion()
        ob_s.scale = (slen, sw, 1.0)
        ob_s.visible_shadow = False
        col_fx.objects.link(ob_s)

    # 3. ENHANCED DANAU CINTA FOUNTAIN: Concentric expanding water ripples + sunlit backlit mist puff!
    w_mat = bpy.data.materials.get("M_Water_Danau")
    if w_mat and w_mat.node_tree:
        nt_w = w_mat.node_tree
        bump_w = next((n for n in nt_w.nodes if n.type == "BUMP"), None)
        if bump_w and bump_w.inputs["Height"].is_linked:
            orig_h = bump_w.inputs["Height"].links[0].from_socket
            tc_w = nt_w.nodes.new("ShaderNodeTexCoord")
            # Distance from fountain center (-274, -320, 0.12)
            v_sub = nt_w.nodes.new("ShaderNodeVectorMath")
            v_sub.operation = "DISTANCE"
            v_sub.inputs[1].default_value = (-274.0, -320.0, 0.12)
            # Radial decay (strong within 16m of fountain, 0 beyond 22m)
            mr_d = nt_w.nodes.new("ShaderNodeMapRange")
            mr_d.inputs["From Min"].default_value = 1.0
            mr_d.inputs["From Max"].default_value = 22.0
            mr_d.inputs["To Min"].default_value = 0.55
            mr_d.inputs["To Max"].default_value = 0.0
            mr_d.clamp = True
            # Concentric sine waves (animated phase node!)
            mul_f = nt_w.nodes.new("ShaderNodeMath")
            mul_f.operation = "MULTIPLY"
            mul_f.inputs[1].default_value = 3.2
            sub_p = nt_w.nodes.new("ShaderNodeMath")
            sub_p.name = "FountainRipplePhase"
            sub_p.operation = "SUBTRACT"
            sub_p.inputs[1].default_value = 0.0
            sin_r = nt_w.nodes.new("ShaderNodeMath")
            sin_r.operation = "SINE"
            mul_r = nt_w.nodes.new("ShaderNodeMath")
            mul_r.operation = "MULTIPLY"
            add_h = nt_w.nodes.new("ShaderNodeMath")
            add_h.operation = "ADD"

            nt_w.links.new(tc_w.outputs["Object"], v_sub.inputs[0])
            nt_w.links.new(v_sub.outputs["Value"], mr_d.inputs["Value"])
            nt_w.links.new(v_sub.outputs["Value"], mul_f.inputs[0])
            nt_w.links.new(mul_f.outputs["Value"], sub_p.inputs[0])
            nt_w.links.new(sub_p.outputs["Value"], sin_r.inputs[0])
            nt_w.links.new(sin_r.outputs["Value"], mul_r.inputs[0])
            nt_w.links.new(mr_d.outputs["Result"], mul_r.inputs[1])
            nt_w.links.new(orig_h, add_h.inputs[0])
            nt_w.links.new(mul_r.outputs["Value"], add_h.inputs[1])
            nt_w.links.new(add_h.outputs["Value"], bump_w.inputs["Height"])

    # Warm sparkling backlit spray mist halo around Danau_Fountain_Spray
    m_fmist = bpy.data.materials.new("M_Fountain_GoldenMist")
    m_fmist.use_nodes = True
    if hasattr(m_fmist, "blend_method"):
        m_fmist.blend_method = "BLEND"
    _, bf = _ensure_bsdf(m_fmist)
    bf.inputs["Base Color"].default_value = (1.0, 0.94, 0.84, 1.0)
    bf.inputs["Alpha"].default_value = 0.22
    if "Emission Color" in bf.inputs:
        bf.inputs["Emission Color"].default_value = (1.0, 0.88, 0.68, 1.0)
        bf.inputs["Emission Strength"].default_value = 1.15
    bm_fm = bmesh.new()
    bmesh.ops.create_icosphere(bm_fm, subdivisions=2, radius=1.0, matrix=Matrix.Diagonal((1.65, 1.65, 1.95, 1.0)))
    me_fm = bpy.data.meshes.new("Danau_Fountain_MistHalo")
    bm_fm.to_mesh(me_fm); bm_fm.free()
    me_fm.materials.append(m_fmist)
    ob_fm = bpy.data.objects.new("Danau_Fountain_MistHalo", me_fm)
    ob_fm.location = (-274.0, -320.0, 1.85)
    ob_fm.visible_shadow = False
    col_fx.objects.link(ob_fm)

    # 4. COMPOSITOR POLISH: Subtle Anamorphic Golden Streak Glare stacked gently after Bloom!
    ng = sc.compositing_node_group
    if ng:
        glare = next((n for n in ng.nodes if n.type == "GLARE"), None)
        cb = next((n for n in ng.nodes if n.type == "COLORBALANCE"), None)
        if glare and cb:
            streak = ng.nodes.new("CompositorNodeGlare")
            streak.name = "Anamorphic_Streak"
            streak.inputs["Type"].default_value = "Streaks"
            streak.inputs["Quality"].default_value = "High"
            streak.inputs["Threshold"].default_value = 2.15
            streak.inputs["Strength"].default_value = 0.14
            if "Streaks" in streak.inputs:
                streak.inputs["Streaks"].default_value = 2
            if "Streaks Angle" in streak.inputs:
                streak.inputs["Streaks Angle"].default_value = 0.0
            if "Fade" in streak.inputs:
                streak.inputs["Fade"].default_value = 0.86
            if "Tint" in streak.inputs:
                streak.inputs["Tint"].default_value = (1.0, 0.86, 0.62, 1.0)
            # Re-link glare -> streak -> cb
            ng.links.new(glare.outputs["Image"], streak.inputs["Image"])
            ng.links.new(streak.outputs["Image"], cb.inputs["Image"])

    # Push Mist slightly further so distant golden clouds & Surabaya horizon stay rich and legible!
    if sc.world:
        sc.world.mist_settings.start = 290.0
        sc.world.mist_settings.depth = 1750.0

    # Warmer glowing street lamps (Malioboro & Danau Cinta lanterns pop magically at golden hour!)
    m_lg = bpy.data.materials.get("M_Lamp_Globe")
    if m_lg:
        _, b_lg = _ensure_bsdf(m_lg)
        if b_lg and "Emission Strength" in b_lg.inputs:
            b_lg.inputs["Emission Color"].default_value = (1.0, 0.78, 0.38, 1.0)
            b_lg.inputs["Emission Strength"].default_value = 5.8

    print("  [AtmosphereV2] Upgraded panoramic golden cloud dome, 6 sun shafts, concentric fountain ripples & anamorphic streak!")


# ============================================================================
# UPGRADE #3 & #4: COMPLETE SURABAYA HORIZON, EAST CAMPUS & OSM FACULTY GLASS
# ============================================================================

def upgrade_background_and_faculties():
    """Eliminate bare grey perimeter ground, complete East Campus sports/parkland & upgrade OSM faculty windows!"""
    import bpy, bmesh
    from mathutils import Matrix, Vector

    col_bg = _ensure_col("09e_V2_Background_And_EastCampus")
    rng = random.Random(202612285)

    # 1. UPGRADE M_Surabaya_Horizon: Rich procedural Surabaya urban blocks + dark road grid + tropical greenery!
    m_hor = bpy.data.materials.get("M_Surabaya_Horizon")
    if m_hor and m_hor.node_tree:
        nt = m_hor.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = 0.90

        tc = nt.nodes.new("ShaderNodeTexCoord")
        # Urban block brick grid (Surabaya Mulyorejo / Sutorejo streets + dense housing blocks!)
        brick = nt.nodes.new("ShaderNodeTexBrick")
        brick.inputs["Scale"].default_value = 0.018
        brick.inputs["Mortar Size"].default_value = 0.085
        brick.inputs["Mortar Smooth"].default_value = 0.15
        brick.inputs["Color1"].default_value = (0.34, 0.24, 0.18, 1.0)  # Terracotta-roofed blocks
        brick.inputs["Color2"].default_value = (0.14, 0.24, 0.09, 1.0)  # Lush tropical kampung foliage
        brick.inputs["Mortar"].default_value = (0.12, 0.125, 0.135, 1.0)  # Dark asphalt urban street grid!

        # Macro neighborhood patch variation (green parks vs dense roof zones)
        n_mac = nt.nodes.new("ShaderNodeTexNoise")
        n_mac.inputs["Scale"].default_value = 0.0022
        n_mac.inputs["Detail"].default_value = 6.0
        mix_u = nt.nodes.new("ShaderNodeMix")
        mix_u.data_type = "RGBA"
        mix_u.inputs[7].default_value = (0.12, 0.21, 0.07, 1.0)
        mr_m = nt.nodes.new("ShaderNodeMapRange")
        mr_m.inputs["From Min"].default_value = 0.42
        mr_m.inputs["From Max"].default_value = 0.72
        mr_m.inputs["To Min"].default_value = 0.0
        mr_m.inputs["To Max"].default_value = 0.55
        mr_m.clamp = True

        nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
        nt.links.new(tc.outputs["Object"], n_mac.inputs["Vector"])
        nt.links.new(n_mac.outputs["Fac"], mr_m.inputs["Value"])
        nt.links.new(mr_m.outputs["Result"], mix_u.inputs[0])
        nt.links.new(brick.outputs["Color"], mix_u.inputs[6])
        nt.links.new(mix_u.outputs[2], bsdf.inputs["Base Color"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Also match M_Ground_Surabaya (inner 1050x1200 perimeter slab right outside campus grass!) so zero bare grey behind ACC!
    m_gnd = bpy.data.materials.get("M_Ground_Surabaya")
    if m_gnd and m_gnd.node_tree:
        nt_g = m_gnd.node_tree
        nt_g.nodes.clear()
        out_g = nt_g.nodes.new("ShaderNodeOutputMaterial")
        bsdf_g = nt_g.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf_g.inputs["Roughness"].default_value = 0.88
        tc_g = nt_g.nodes.new("ShaderNodeTexCoord")
        brk_g = nt_g.nodes.new("ShaderNodeTexBrick")
        brk_g.inputs["Scale"].default_value = 0.025
        brk_g.inputs["Mortar Size"].default_value = 0.07
        brk_g.inputs["Color1"].default_value = (0.28, 0.29, 0.26, 1.0)
        brk_g.inputs["Color2"].default_value = (0.15, 0.23, 0.10, 1.0)
        brk_g.inputs["Mortar"].default_value = (0.13, 0.14, 0.15, 1.0)
        nt_g.links.new(tc_g.outputs["Object"], brk_g.inputs["Vector"])
        nt_g.links.new(brk_g.outputs["Color"], bsdf_g.inputs["Base Color"])
        nt_g.links.new(bsdf_g.outputs["BSDF"], out_g.inputs["Surface"])

    # 2. DENSE MULYOREJO PERIMETER BUFFER BEHIND ACC (Y = +290..+560, X = -490..+240) — closes bare gap in f_0460/f_0510!
    m_cb = bpy.data.materials.get("M_Surabaya_City_Body") or _make_pbr("M_V2_CityBody", (0.70, 0.68, 0.64), 0.85)
    m_cr = bpy.data.materials.get("M_Surabaya_City_Roof") or _make_pbr("M_V2_CityRoof", (0.50, 0.26, 0.17), 0.78)
    m_cg = bpy.data.materials.get("M_Surabaya_City_Trees") or _make_pbr("M_V2_CityTree", (0.08, 0.19, 0.045), 0.88)

    bm_hb, bm_hr, bm_ht = bmesh.new(), bmesh.new(), bmesh.new()
    # Close gap on North & West-North perimeter beyond ACC (Y > 310 or X < -400 & Y > 120)
    for gx in range(-520, 460, 26):
        for gy in range(305, 560, 26):
            if rng.random() < 0.15:
                continue
            x = gx + rng.uniform(-7.0, 7.0)
            y = gy + rng.uniform(-7.0, 7.0)
            w = rng.uniform(9.5, 16.5)
            d = rng.uniform(8.5, 14.5)
            h = rng.uniform(4.2, 7.2)
            rz = rng.uniform(-0.10, 0.10)
            bmesh.ops.create_cube(bm_hb, size=1.0, matrix=Matrix.Translation((x, y, h * 0.5)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Diagonal((w, d, h, 1.0)))
            hw, hd = w * 0.54, d * 0.54
            tw, td = hw * 0.32, hd * 0.32
            rot = Matrix.Rotation(rz, 3, "Z")
            off = Vector((x, y, h))
            vb = [bm_hr.verts.new(off + rot @ Vector(p)) for p in ((-hw, -hd, 0), (hw, -hd, 0), (hw, hd, 0), (-hw, hd, 0))]
            vt = [bm_hr.verts.new(off + rot @ Vector(p)) for p in ((-tw, -td, 2.3), (tw, -td, 2.3), (tw, td, 2.3), (-tw, td, 2.3))]
            bm_hr.faces.new(vt)
            for i in range(4):
                bm_hr.faces.new([vb[i], vb[(i + 1) % 4], vt[(i + 1) % 4], vt[i]])
            if rng.random() < 0.70:
                rt = rng.uniform(3.8, 6.8)
                bmesh.ops.create_icosphere(bm_ht, subdivisions=1, radius=1.0, matrix=Matrix.Translation((x + rng.uniform(-9, 9), y + rng.uniform(-9, 9), rt * 0.78)) @ Matrix.Diagonal((rt, rt, rt * 0.72, 1.0)))

    for nm, bmx, matx in [("Mulyorejo_North_Houses", bm_hb, m_cb), ("Mulyorejo_North_Roofs", bm_hr, m_cr), ("Mulyorejo_North_Trees", bm_ht, m_cg)]:
        bmesh.ops.recalc_face_normals(bmx, faces=bmx.faces)
        me = bpy.data.meshes.new(nm)
        bmx.to_mesh(me); bmx.free()
        me.materials.append(matx)
        ob = bpy.data.objects.new(nm, me)
        ob.visible_shadow = False
        col_bg.objects.link(ob)

    # 3. EAST CAMPUS COMPLETION (Sports Stadium Pitch & Running Track + Floodlights + Service Roads + Lush Park Grove!)
    # Placed in the wide empty East grass (X = +120..+320, Y = -120..+140, clearly visible in finale panorama!)
    m_track = _make_pbr("M_East_RunTrack", (0.52, 0.18, 0.12), roughness=0.78)
    m_pitch = _make_pbr("M_East_SoccerTurf", (0.06, 0.24, 0.04), roughness=0.80)
    m_pitch2 = _make_pbr("M_East_SoccerStripe", (0.09, 0.30, 0.055), roughness=0.80)
    m_wline = _make_pbr("M_East_WhiteLine", (0.94, 0.94, 0.92), roughness=0.55)
    m_asph = bpy.data.materials.get("M_Asphalt_Road") or _make_pbr("M_East_Asphalt", (0.10, 0.105, 0.115), 0.72)
    m_metal = bpy.data.materials.get("M_Metal_Silver") or _make_pbr("M_East_Metal", (0.70, 0.72, 0.75), 0.35, 0.8)
    m_flood = _make_pbr("M_East_Floodlight", (1.0, 0.94, 0.82), roughness=0.2, emit=(1.0, 0.90, 0.70), emit_str=4.5)

    def _add_mesh(nm, bm, mat, cast_sh=True):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(nm)
        bm.to_mesh(me); bm.free()
        me.materials.append(mat)
        ob = bpy.data.objects.new(nm, me)
        ob.visible_shadow = cast_sh
        col_bg.objects.link(ob)

    # Athletics running track & mowed striped soccer pitch at (X=185, Y=15, rot=-8 deg)
    sx, sy, sang = 185.0, 18.0, math.radians(-8.2)
    srot = Matrix.Rotation(sang, 4, "Z")
    sbase = Matrix.Translation((sx, sy, 0.0)) @ srot

    bm_tr = bmesh.new()
    bmesh.ops.create_cube(bm_tr, size=1.0, matrix=sbase @ Matrix.Translation((0, 0, 0.13)) @ Matrix.Diagonal((78.0, 122.0, 0.10, 1.0)))
    _add_mesh("EastCampus_RunningTrack", bm_tr, m_track, False)

    bm_p1, bm_p2 = bmesh.new(), bmesh.new()
    bmesh.ops.create_cube(bm_p1, size=1.0, matrix=sbase @ Matrix.Translation((0, 0, 0.16)) @ Matrix.Diagonal((62.0, 102.0, 0.08, 1.0)))
    for st in range(-45, 50, 18):
        bmesh.ops.create_cube(bm_p2, size=1.0, matrix=sbase @ Matrix.Translation((0, st, 0.175)) @ Matrix.Diagonal((61.5, 8.8, 0.06, 1.0)))
    _add_mesh("EastCampus_PitchBase", bm_p1, m_pitch, False)
    _add_mesh("EastCampus_PitchStripes", bm_p2, m_pitch2, False)

    # Crisp white soccer field boundary & center lines
    bm_ln = bmesh.new()
    for lx in (-29.5, 29.5):
        bmesh.ops.create_cube(bm_ln, size=1.0, matrix=sbase @ Matrix.Translation((lx, 0, 0.21)) @ Matrix.Diagonal((0.35, 98.0, 0.02, 1.0)))
    for ly in (-49.0, 0.0, 49.0):
        bmesh.ops.create_cube(bm_ln, size=1.0, matrix=sbase @ Matrix.Translation((0, ly, 0.21)) @ Matrix.Diagonal((59.4, 0.35, 0.02, 1.0)))
    _add_mesh("EastCampus_PitchLines", bm_ln, m_wline, False)

    # 4 Tall Stadium Floodlight Towers + East Campus paved ring road
    bm_pl, bm_fl = bmesh.new(), bmesh.new()
    for fx in (-44.0, 44.0):
        for fy in (-56.0, 56.0):
            bmesh.ops.create_cone(bm_pl, cap_ends=True, cap_tris=False, segments=8, radius1=0.35, radius2=0.18, depth=22.0,
                                  matrix=sbase @ Matrix.Translation((fx, fy, 11.0)))
            bmesh.ops.create_cube(bm_fl, size=1.0, matrix=sbase @ Matrix.Translation((fx, fy, 22.4)) @ Matrix.Diagonal((3.2, 1.2, 1.6, 1.0)))
    _add_mesh("EastCampus_FloodPoles", bm_pl, m_metal, True)
    _add_mesh("EastCampus_FloodHeads", bm_fl, m_flood, False)

    # Paved East Campus avenue & courtyard walkway connecting NANI/NANO to East Sports Complex
    bm_er = bmesh.new()
    bmesh.ops.create_cube(bm_er, size=1.0, matrix=sbase @ Matrix.Translation((-58.0, 0.0, 0.13)) @ Matrix.Diagonal((9.0, 260.0, 0.08, 1.0)))
    bmesh.ops.create_cube(bm_er, size=1.0, matrix=sbase @ Matrix.Translation((0.0, -82.0, 0.13)) @ Matrix.Diagonal((130.0, 8.5, 0.08, 1.0)))
    bmesh.ops.create_cube(bm_er, size=1.0, matrix=sbase @ Matrix.Translation((0.0,  86.0, 0.13)) @ Matrix.Diagonal((130.0, 8.5, 0.08, 1.0)))
    _add_mesh("EastCampus_Roads", bm_er, m_asph, False)

    # Scatter 150 extra leafy trees (reusing existing TreeBg_Emerald / TreeBg_Olive meshes!) across East parkland
    me_t1 = bpy.data.meshes.get("Mesh_TreeBg_Emerald")
    me_t2 = bpy.data.meshes.get("Mesh_TreeBg_Olive")
    if me_t1 and me_t2:
        t_opts = [me_t1, me_t2]
        n_et = 0
        for _ in range(170):
            ex = rng.uniform(55.0, 390.0)
            ey = rng.uniform(-260.0, 270.0)
            # Keep soccer pitch & running track clear!
            if 132.0 <= ex <= 238.0 and -56.0 <= ey <= 92.0:
                continue
            ob_t = bpy.data.objects.new(f"EastParkTree_{n_et:03d}", rng.choice(t_opts))
            sc_t = rng.uniform(0.90, 1.48)
            ob_t.location = (ex, ey, 0.08)
            ob_t.rotation_euler = (0.0, 0.0, rng.uniform(0.0, math.tau))
            ob_t.scale = (sc_t, sc_t, sc_t * rng.uniform(0.92, 1.12))
            ob_t.visible_shadow = False
            col_bg.objects.link(ob_t)
            n_et += 1

    # 4. UPGRADE OSM FACULTY GLASS (FKM, FST, FKP, FPK, FKH) — Window Mullion Grid + Warm Lit Interior Rooms!
    m_gl = bpy.data.materials.get("M_Glass_Dark")
    if m_gl and m_gl.node_tree:
        nt_g = m_gl.node_tree
        nt_g.nodes.clear()
        out_g = nt_g.nodes.new("ShaderNodeOutputMaterial")
        bsdf_g = nt_g.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf_g.inputs["Roughness"].default_value = 0.048
        bsdf_g.inputs["Metallic"].default_value = 0.24
        if "Coat Weight" in bsdf_g.inputs:
            bsdf_g.inputs["Coat Weight"].default_value = 0.96
            bsdf_g.inputs["Coat Roughness"].default_value = 0.02

        tc_g = nt_g.nodes.new("ShaderNodeTexCoord")
        # Crisp architectural window-bay brick grid (3.2m bays x 1.6m vertical panes!)
        brk = nt_g.nodes.new("ShaderNodeTexBrick")
        brk.offset = 0.0
        brk.inputs["Scale"].default_value = 0.32
        brk.inputs["Mortar Size"].default_value = 0.045
        brk.inputs["Mortar Smooth"].default_value = 0.05
        brk.inputs["Brick Width"].default_value = 0.85
        brk.inputs["Row Height"].default_value = 0.55
        brk.inputs["Color1"].default_value = (0.028, 0.068, 0.115, 1.0)  # Deep architectural sky-blue glass
        brk.inputs["Color2"].default_value = (0.048, 0.095, 0.145, 1.0)  # Slight cool-glass variation
        brk.inputs["Mortar"].default_value = (0.14, 0.16, 0.19, 1.0)     # Aluminum window mullions!

        # Warm golden interior-lit rooms (~26% of office/classroom windows softly lit at late afternoon!)
        vor = nt_g.nodes.new("ShaderNodeTexVoronoi")
        vor.feature = "F1"
        vor.inputs["Scale"].default_value = 0.22
        vor.inputs["Randomness"].default_value = 0.15
        ramp_lit = nt_g.nodes.new("ShaderNodeValToRGB")
        ramp_lit.color_ramp.elements[0].position = 0.72
        ramp_lit.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        ramp_lit.color_ramp.elements[1].position = 0.76
        ramp_lit.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

        # Mask out mullions from emission so mullions stay crisp dark aluminum
        inv_m = nt_g.nodes.new("ShaderNodeMath")
        inv_m.operation = "SUBTRACT"
        inv_m.inputs[0].default_value = 1.0
        mul_em = nt_g.nodes.new("ShaderNodeMath")
        mul_em.operation = "MULTIPLY"
        mul_str = nt_g.nodes.new("ShaderNodeMath")
        mul_str.operation = "MULTIPLY"
        mul_str.inputs[1].default_value = 0.52  # Subtle realistic warm golden office interior glow!

        nt_g.links.new(tc_g.outputs["Object"], brk.inputs["Vector"])
        nt_g.links.new(tc_g.outputs["Object"], vor.inputs["Vector"])
        nt_g.links.new(brk.outputs["Color"], bsdf_g.inputs["Base Color"])
        nt_g.links.new(vor.outputs["Color"], ramp_lit.inputs["Fac"])
        nt_g.links.new(brk.outputs["Fac"], inv_m.inputs[1])
        nt_g.links.new(ramp_lit.outputs["Color"], mul_em.inputs[0])
        nt_g.links.new(inv_m.outputs["Value"], mul_em.inputs[1])
        nt_g.links.new(mul_em.outputs["Value"], mul_str.inputs[0])
        if "Emission Color" in bsdf_g.inputs:
            bsdf_g.inputs["Emission Color"].default_value = (1.0, 0.78, 0.44, 1.0)
            nt_g.links.new(mul_str.outputs["Value"], bsdf_g.inputs["Emission Strength"])
        nt_g.links.new(bsdf_g.outputs["BSDF"], out_g.inputs["Surface"])

    # Subtle weathered plaster & terracotta roof variation on OSM faculty buildings
    for m_nm, c_a, c_b, sc_n in [
        ("M_Wall_White",      (0.84, 0.84, 0.82, 1.0), (0.74, 0.73, 0.70, 1.0), 0.08),
        ("M_Wall_Cream",      (0.82, 0.76, 0.65, 1.0), (0.72, 0.65, 0.54, 1.0), 0.08),
        ("M_Roof_Terracotta", (0.48, 0.16, 0.08, 1.0), (0.34, 0.11, 0.05, 1.0), 0.15),
    ]:
        mat = bpy.data.materials.get(m_nm)
        nt_w, b_w = _ensure_bsdf(mat)
        if nt_w and b_w and not b_w.inputs["Base Color"].is_linked:
            tc_w = nt_w.nodes.new("ShaderNodeTexCoord")
            ns_w = nt_w.nodes.new("ShaderNodeTexNoise")
            ns_w.inputs["Scale"].default_value = sc_n
            ns_w.inputs["Detail"].default_value = 6.0
            mx_w = nt_w.nodes.new("ShaderNodeMix")
            mx_w.data_type = "RGBA"
            mx_w.inputs[6].default_value = c_a
            mx_w.inputs[7].default_value = c_b
            nt_w.links.new(tc_w.outputs["Object"], ns_w.inputs["Vector"])
            nt_w.links.new(ns_w.outputs["Fac"], mx_w.inputs[0])
            nt_w.links.new(mx_w.outputs[2], b_w.inputs["Base Color"])

    print("  [BackgroundV2] Upgraded Surabaya urban horizon, Mulyorejo buffer, East Campus sports complex & OSM faculty windows!")


# ============================================================================
# BUILD V2 BLEND FILE
# ============================================================================

def build_v2_blend():
    import bpy
    t0 = time.time()
    print("=== Building UNAIR Kampus C Director's Cut V2 Living Campus Scene ===")
    bpy.ops.wm.open_mainfile(filepath=V1_BLEND)
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.frame_start = 1
    sc.frame_end = TOTAL_FRAMES

    # Pre-upgrade background, sky, clouds, water, god rays & faculties
    upgrade_background_and_faculties()
    upgrade_sky_clouds_water_and_comp(sc)

    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()

    # Add Living Campus: 54 dressed semi-real students + Bus Flash & traffic + parked fleet + soaring birds!
    build_semi_real_students(sc, dg)
    build_campus_traffic_and_parking(sc, dg)
    build_soaring_birds()

    # Make sure all 21 existing hero flags repeat comfortably past 864 frames!
    for ob in bpy.data.objects:
        if ob.type == "MESH" and ob.data and ob.data.shape_keys and ob.data.shape_keys.animation_data:
            ad = ob.data.shape_keys.animation_data
            if ad.nla_tracks:
                for tr in ad.nla_tracks:
                    for st in tr.strips:
                        st.repeat = 100.0

    # Save V2 master blend!
    bpy.ops.wm.save_as_mainfile(filepath=V2_BLEND)
    print(f"=== Saved {V2_BLEND} in {time.time()-t0:.1f}s ({len(bpy.data.objects)} objects) ===")


# ============================================================================
# SMOOTH 36.0s ONE-TAKE CAMERA SPLINE + ENVIRONMENT ANIMATION
# ============================================================================

def _eval_piecewise_catmull(pts, ts, t):
    import numpy as np
    t = max(ts[0], min(ts[-1], t))
    n = len(ts) - 1
    i = 0
    for k in range(n):
        if ts[k] <= t <= ts[k + 1]:
            i = k
            break
    t0, t1 = ts[i], ts[i + 1]
    u = (t - t0) / max(1e-6, t1 - t0)
    _p = lambda idx: np.array(pts[max(0, min(n, idx))], dtype=float)
    p_m1, p0, p1, p2 = _p(i - 1), _p(i), _p(i + 1), _p(i + 2)
    dt0 = max(1e-4, ts[i] - ts[max(0, i - 1)]) if i > 0 else (t1 - t0)
    dt1 = max(1e-4, t1 - t0)
    dt2 = max(1e-4, ts[min(n, i + 2)] - ts[i + 1]) if i + 1 < n else (t1 - t0)
    m0 = 0.5 * ((p1 - p0) / dt1 + (p0 - p_m1) / dt0) * dt1 if i > 0 else (p1 - p0)
    m1 = 0.5 * ((p2 - p1) / dt2 + (p1 - p0) / dt1) * dt1 if i + 1 < n else (p1 - p0)
    u2, u3 = u * u, u * u * u
    return (2*u3 - 3*u2 + 1)*p0 + (u3 - 2*u2 + u)*m0 + (-2*u3 + 3*u2)*p1 + (u3 - u2)*m1


def _build_camera_track(n_frames):
    import numpy as np
    ts = [w[0] for w in WAYPOINTS_V2]
    pos_w = [w[1] for w in WAYPOINTS_V2]
    tgt_w = [w[2] for w in WAYPOINTS_V2]
    lens_w = [[w[3], w[4]] for w in WAYPOINTS_V2]

    nf_all = n_frames + 2
    raw_pos = np.zeros((nf_all, 3))
    raw_tgt = np.zeros((nf_all, 3))
    raw_cam = np.zeros((nf_all, 2))
    for k in range(nf_all):
        lin = max(0.0, min(1.0, (k - 1) / float(n_frames - 1)))
        s_curve = lin * lin * (3.0 - 2.0 * lin)
        t_u = lin * 0.84 + s_curve * 0.16
        raw_pos[k] = _eval_piecewise_catmull(pos_w, ts, t_u)
        raw_tgt[k] = _eval_piecewise_catmull(tgt_w, ts, t_u)
        raw_cam[k] = _eval_piecewise_catmull(lens_w, ts, t_u)

    def _smooth(arr, sigma):
        rad = int(sigma * 3)
        kx = np.arange(-rad, rad + 1, dtype=float)
        ker = np.exp(-0.5 * (kx / sigma) ** 2)
        ker /= ker.sum()
        out = np.zeros_like(arr)
        for col in range(arr.shape[1]):
            out[:, col] = np.convolve(np.pad(arr[:, col], rad, mode="edge"), ker, mode="valid")
        return out

    s_pos = _smooth(raw_pos, sigma=5.5)
    s_tgt = _smooth(raw_tgt, sigma=11.0)
    s_cam = _smooth(raw_cam, sigma=6.5)

    vel = np.gradient(s_pos[:, :2], axis=0)
    acc = np.gradient(vel, axis=0)
    spd = np.maximum(0.25, np.linalg.norm(vel, axis=1))
    turn_rate = (vel[:, 0] * acc[:, 1] - vel[:, 1] * acc[:, 0]) / (spd ** 2)
    raw_roll = np.clip(-turn_rate * 24.0, -3.2, 3.2)
    fade_r = np.sin(np.linspace(0.0, math.pi, nf_all)) ** 0.5
    roll_deg = _smooth((raw_roll * fade_r)[:, None], sigma=9.0)[:, 0]
    return s_pos, s_tgt, s_cam, roll_deg


def _setup_v2_render_scene():
    import bpy
    from mathutils import Matrix, Vector

    bpy.ops.wm.open_mainfile(filepath=V2_BLEND)
    sc = bpy.context.scene
    cam_o = sc.camera
    sc.render.fps = FPS
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 96

    # 1. Animate Danau Cinta water swells + concentric fountain ripples across 36s!
    w_mat = bpy.data.materials.get("M_Water_Danau")
    if w_mat and w_mat.node_tree:
        ma = w_mat.node_tree.nodes.get("WaterDriftA")
        mb = w_mat.node_tree.nodes.get("WaterDriftB")
        fp = w_mat.node_tree.nodes.get("FountainRipplePhase")
        if ma:
            ma.inputs["Location"].default_value = (0.0, 0.0, 0.0)
            ma.inputs["Location"].keyframe_insert("default_value", frame=1)
            ma.inputs["Location"].default_value = (21.6, 15.4, 1.7)
            ma.inputs["Location"].keyframe_insert("default_value", frame=TOTAL_FRAMES + 2)
        if mb:
            mb.inputs["Location"].default_value = (0.0, 0.0, 0.0)
            mb.inputs["Location"].keyframe_insert("default_value", frame=1)
            mb.inputs["Location"].default_value = (-36.0, 26.0, 4.3)
            mb.inputs["Location"].keyframe_insert("default_value", frame=TOTAL_FRAMES + 2)
        if fp:
            fp.inputs[1].default_value = 0.0
            fp.inputs[1].keyframe_insert("default_value", frame=1)
            fp.inputs[1].default_value = 180.0  # Radiating concentric waves outward!
            fp.inputs[1].keyframe_insert("default_value", frame=TOTAL_FRAMES + 2)

    # 2. Gentle world golden-hour sky cloud drift across 36s!
    if sc.world and sc.world.node_tree:
        mp_w = sc.world.node_tree.nodes.get("WorldCloudDrift")
        if mp_w:
            mp_w.inputs["Location"].default_value = (0.0, 0.0, 0.0)
            mp_w.inputs["Location"].keyframe_insert("default_value", frame=1)
            mp_w.inputs["Location"].default_value = (0.48, 0.22, 0.0)
            mp_w.inputs["Location"].keyframe_insert("default_value", frame=TOTAL_FRAMES + 2)

    # 3. Animated fountain spray & backlit mist pulse
    for fnm in ("Danau_Fountain_Spray", "Danau_Fountain_MistHalo"):
        ob_f = bpy.data.objects.get(fnm)
        if ob_f:
            ob_f.animation_data_clear()
            for f in range(1, TOTAL_FRAMES + 8, 8):
                sc_z = 0.92 + 0.14 * math.sin(f * 0.45)
                ob_f.scale = (1.0, 1.0, sc_z)
                ob_f.keyframe_insert("scale", frame=f)

    # 4. Animate all 240 Tabebuya petals continuously across 36s
    col_pet = bpy.data.collections.get("06b_Tabebuya_Falling_Petals")
    if col_pet:
        step = 6
        frames_k = list(range(0, TOTAL_FRAMES + step + 1, step))
        for ob in col_pet.objects:
            if "p_x0" not in ob:
                continue
            ob.animation_data_clear()
            x0, y0, z0 = ob["p_x0"], ob["p_y0"], ob["p_z0"]
            vz, vx, vy = ob["p_vz"], ob["p_vx"], ob["p_vy"]
            amp, freq, ph = ob["p_amp"], ob["p_freq"], ob["p_ph"]
            rx, ry, rz = ob["p_rx"], ob["p_ry"], ob["p_rz"]
            cycle_t = 12.0 + (ph / math.tau) * 5.0
            for f in frames_k:
                t_sec = (f - 1) / float(FPS)
                tc = (t_sec + ph * 2.0) % cycle_t
                z_cur = max(0.38, (z0 + 8.0) - vz * tc)
                sway = amp * math.sin(freq * t_sec + ph)
                sway_y = amp * 0.65 * math.cos(freq * 0.85 * t_sec + ph * 1.3)
                ob.location = (x0 + vx * tc + sway, y0 + vy * tc + sway_y, z_cur)
                ob.rotation_euler = (ph + rx * t_sec, ph * 0.7 + ry * t_sec, ph * 1.3 + rz * t_sec)
                ob.keyframe_insert("location", frame=f)
                ob.keyframe_insert("rotation_euler", frame=f)

    # 5. Bake ultra-silky 1-per-frame 36s camera track (zero quaternion flips!)
    s_pos, s_tgt, s_cam, roll_deg = _build_camera_track(TOTAL_FRAMES)
    cam_o.animation_data_clear()
    cam_o.data.animation_data_clear()
    cam_o.rotation_mode = "QUATERNION"
    cam_o.data.dof.use_dof = True
    prev_q = None
    for k in range(len(s_pos)):
        pos, tgt = Vector(s_pos[k]), Vector(s_tgt[k])
        dvec = tgt - pos
        q = dvec.to_track_quat("-Z", "Y")
        q_b = q @ Matrix.Rotation(math.radians(float(roll_deg[k])), 3, "Z").to_quaternion()
        if prev_q is not None and prev_q.dot(q_b) < 0.0:
            q_b = -q_b
        prev_q = q_b.copy()
        cam_o.location = pos
        cam_o.rotation_quaternion = q_b
        cam_o.data.lens = float(s_cam[k, 0])
        cam_o.data.dof.focus_distance = max(1.0, dvec.length)
        cam_o.data.dof.aperture_fstop = float(s_cam[k, 1])
        cam_o.keyframe_insert("location", frame=k)
        cam_o.keyframe_insert("rotation_quaternion", frame=k)
        cam_o.data.keyframe_insert("lens", frame=k)
        cam_o.data.dof.keyframe_insert("focus_distance", frame=k)
        cam_o.data.dof.keyframe_insert("aperture_fstop", frame=k)

    return sc


def run_preview():
    import bpy
    sc = _setup_v2_render_scene()
    sc.render.use_motion_blur = False
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    # 12 keyframes spanning all 36.0s (including Danau bridge students, Rektorat, FULL Masjid Hero, Malioboro Bus Flash + students, NANO, ACC & Grand Panorama!)
    sample_frames = [18, 96, 174, 252, 330, 408, 474, 540, 612, 684, 768, 852]
    t0 = time.time()
    for idx, fr in enumerate(sample_frames, start=1):
        sc.frame_set(fr)
        t_s = (fr - 1) / float(FPS)
        fn = f"v2_{idx:02d}_f{fr:03d}_{t_s:04.1f}s.jpg"
        sc.render.filepath = os.path.join(PREVIEW_DIR, fn)
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"  [V2 Preview] {fn} ({time.time()-t1:.2f}s)")
    print(f"=== V2 12-frame preview DONE in {time.time()-t0:.1f}s -> {PREVIEW_DIR} ===")


def run_render(f_start, f_end):
    import bpy
    sc = _setup_v2_render_scene()
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.26  # Crisp DJI ND16 cinema shutter — zero corner smear!
    # AMD GPU stability settings (prevents OpenGL TDR black frames on 80 rigged armatures!)
    sc.eevee.motion_blur_steps = 1
    sc.eevee.shadow_pool_size = "512"
    ng = sc.compositing_node_group
    if ng:
        for n in ng.nodes:
            if n.type == "GLARE":
                n.inputs["Quality"].default_value = "Medium"
    os.makedirs(FRAMES_DIR, exist_ok=True)

    todo = [f for f in range(f_start, f_end + 1) if not os.path.exists(os.path.join(FRAMES_DIR, f"f_{f:04d}.jpg"))]
    if not todo:
        print(f"[V2] Frames {f_start}..{f_end} already complete, skipping.")
        return

    t0 = time.time()
    print(f"=== Rendering V2 One-Take frames {min(todo)}..{max(todo)} ({len(todo)} frames, shutter=0.26, AMD-safe) ===")
    sc.frame_start = min(todo)
    sc.frame_end = max(todo)
    sc.render.filepath = os.path.join(FRAMES_DIR, "f_")
    bpy.ops.render.render(animation=True)
    dt = time.time() - t0
    print(f"=== V2 {min(todo)}..{max(todo)} DONE in {dt:.1f}s ({dt/max(1,len(todo)):.2f}s/frame) ===")


# ============================================================================
# 36.0s CONTINUOUS ORCHESTRAL SCORE + CLEAN ZERO-TEXT MASTER MP4 + QA SHEET
# ============================================================================

def run_master():
    import numpy as np
    from scipy.signal import butter, sosfilt

    missing = [f for f in range(1, TOTAL_FRAMES + 1) if not os.path.exists(os.path.join(FRAMES_DIR, f"f_{f:04d}.jpg"))]
    if missing:
        raise FileNotFoundError(f"Missing {len(missing)} V2 frames (first: {missing[0]}) in {FRAMES_DIR}")

    sr = 48000
    n = int(round(TOTAL_DUR * sr))
    t = np.linspace(0.0, TOTAL_DUR, n, endpoint=False)
    rng = np.random.default_rng(202612288)
    _hz = lambda m: 440.0 * (2.0 ** ((m - 69) / 12.0))

    def _str_voice(ts, freq, det=7.5, ph0=0.0):
        out = np.zeros_like(ts)
        for dc, ph in [(-det, ph0), (-det * 0.35, ph0 + 1.2), (det * 0.35, ph0 + 2.5), (det, ph0 + 3.9)]:
            f = freq * (2.0 ** (dc / 1200.0))
            vib = 0.0032 * np.sin(2.0 * np.pi * 4.7 * ts + ph)
            w = 2.0 * np.pi * f * ts + vib + ph
            out += (np.sin(w) + 0.50*np.sin(2*w) + 0.26*np.sin(3*w) + 0.13*np.sin(4*w) + 0.06*np.sin(5*w))
        return out * 0.14

    # 7-phase seamless harmonic journey matching the 36.0s Director's Cut flight arc!
    chords = [
        ( 0.0,  6.5, 35, [47, 54, 59, 62, 66], 0.54),  # Bm9  (Danau Cinta + Bridge students + Tabebuya)
        ( 6.5, 11.5, 31, [43, 50, 54, 59, 62], 0.68),  # Gmaj9 (Rektorat + 18 flags)
        (11.5, 17.0, 33, [45, 52, 57, 61, 64], 0.78),  # Aadd9 (Masjid Ulul 'Azmi full hero reveal!)
        (17.0, 23.0, 38, [50, 57, 62, 64, 66], 0.88),  # Dadd9 (Malioboro 2-sided + Bus Flash + students!)
        (23.0, 27.5, 33, [45, 52, 57, 61, 64], 0.95),  # A6/9  (NANI & GKB NANO climb)
        (27.5, 31.0, 31, [43, 50, 55, 59, 66], 0.98),  # Gmaj7#11 (ACC 5-sided diamond crest)
        (31.0, 36.0, 38, [50, 57, 62, 66, 69], 1.00),  # Dmaj9 (Grand golden panorama resolution!)
    ]
    pad_l, pad_r, bass_m = np.zeros(n), np.zeros(n), np.zeros(n)
    for idx, (t0, t1, bm, notes, gain) in enumerate(chords):
        ov = 1.25
        i0, i1 = max(0, int((t0 - ov) * sr)), min(n, int((t1 + ov) * sr))
        ts = t[i0:i1]
        env = np.ones_like(ts)
        fi = ts < (t0 + ov)
        if np.any(fi):
            u = np.clip((ts[fi] - (t0 - ov)) / (2.0 * ov), 0.0, 1.0)
            env[fi] *= 0.5 - 0.5 * np.cos(np.pi * u)
        fo = ts > (t1 - ov)
        if np.any(fo):
            u = np.clip(((t1 + ov) - ts[fo]) / (2.0 * ov), 0.0, 1.0)
            env[fo] *= 0.5 - 0.5 * np.cos(np.pi * u)
        fb = _hz(bm)
        sub = 0.60*np.sin(2*np.pi*fb*ts) + 0.30*np.sin(4*np.pi*fb*ts) + 0.14*np.sin(6*np.pi*fb*ts)
        bass_m[i0:i1] += sub * env * gain * 0.42
        for vi, nm in enumerate(notes):
            pan = (vi / max(1, len(notes) - 1)) * 0.72 + 0.14
            vs = _str_voice(ts, _hz(nm), ph0=idx * 1.1 + vi * 0.7) * env * gain
            pad_l[i0:i1] += vs * math.sqrt(1.0 - pan)
            pad_r[i0:i1] += vs * math.sqrt(pan)

    sos_d = butter(2, 700.0, btype="low", fs=sr, output="sos")
    sos_b = butter(2, 2900.0, btype="low", fs=sr, output="sos")
    open_c = np.clip((t - 1.5) / 24.0, 0.0, 1.0)
    open_c = open_c * open_c * (3.0 - 2.0 * open_c) * np.clip((TOTAL_DUR - t) / 4.8, 0.28, 1.0)
    str_l = sosfilt(sos_d, pad_l) * (1.0 - open_c) + sosfilt(sos_b, pad_l) * open_c
    str_r = sosfilt(sos_d, pad_r) * (1.0 - open_c) + sosfilt(sos_b, pad_r) * open_c

    # Soaring felt-piano aerial motif across 36s
    p_l, p_r = np.zeros(n), np.zeros(n)
    motif = [
        (1.0, 66), (2.2, 69), (3.5, 74), (4.9, 73),
        (6.8, 71), (8.0, 74), (9.4, 78), (10.7, 74),
        (12.2, 73), (13.4, 76), (14.6, 81), (15.8, 76),
        (17.4, 76), (18.5, 74), (19.6, 69), (20.8, 74), (21.9, 76),
        (23.4, 73), (24.5, 76), (25.6, 81), (26.8, 78),
        (28.0, 79), (29.2, 78), (30.4, 74),
        (31.6, 74), (32.8, 78), (34.1, 81),
    ]
    for k, (tp, mn) in enumerate(motif):
        i0, i1 = int(tp * sr), min(n, int((tp + 3.0) * sr))
        if i1 <= i0:
            continue
        tn = np.linspace(0.0, (i1 - i0) / sr, i1 - i0, endpoint=False)
        fp = _hz(mn)
        a_env = np.minimum(1.0, tn / 0.015) * np.exp(-tn * 1.38)
        tone = (np.sin(2*np.pi*fp*tn) + 0.25*np.sin(4*np.pi*fp*tn)*np.exp(-tn*2.3)) * a_env * 0.14
        pan = 0.34 if k % 2 == 0 else 0.66
        p_l[i0:i1] += tone * math.sqrt(1.0 - pan)
        p_r[i0:i1] += tone * math.sqrt(pan)

    sos_w = butter(2, [150.0, 520.0], btype="band", fs=sr, output="sos")
    w_l = sosfilt(sos_w, rng.standard_normal(n)) * 0.030 * (0.75 + 0.25 * np.sin(2*np.pi*0.09*t))
    w_r = sosfilt(sos_w, rng.standard_normal(n)) * 0.030 * (0.75 + 0.25 * np.cos(2*np.pi*0.08*t))

    fx = np.zeros(n)
    for bt, amp in [(1.2, 0.20), (11.5, 0.22), (17.0, 0.26), (23.0, 0.30), (30.5, 0.38)]:
        i0, i1 = max(0, int((bt - 0.6)*sr)), min(n, int((bt + 2.0)*sr))
        ts = t[i0:i1] - bt
        pre = np.exp(-((ts + 0.12)/0.30)**2) * 0.15
        post = np.where(ts >= 0.0, np.exp(-ts * 2.2), 0.0)
        ph = 2.0 * np.pi * np.cumsum(52.0*np.exp(-np.maximum(0.0, ts)*0.60) + 32.0) / sr
        fx[i0:i1] += (np.sin(ph)*post + np.sin(ph*1.5)*pre) * amp

    dry_l = str_l + p_l + bass_m * 0.72 + fx * 0.58 + w_l
    dry_r = str_r + p_r + bass_m * 0.72 + fx * 0.58 + w_r

    wet_l, wet_r = np.zeros(n), np.zeros(n)
    for d, g in [(int(0.031*sr), 0.38), (int(0.059*sr), 0.31), (int(0.097*sr), 0.24), (int(0.151*sr), 0.18), (int(0.227*sr), 0.13), (int(0.331*sr), 0.09)]:
        wet_l[d:] += dry_l[:-d]*g + dry_r[:-d]*(g*0.25)
    for d, g in [(int(0.037*sr), 0.38), (int(0.067*sr), 0.31), (int(0.109*sr), 0.24), (int(0.163*sr), 0.18), (int(0.241*sr), 0.13), (int(0.353*sr), 0.09)]:
        wet_r[d:] += dry_r[:-d]*g + dry_l[:-d]*(g*0.25)
    for d, g in [(int(0.419*sr), 0.28), (int(0.613*sr), 0.18), (int(0.857*sr), 0.11)]:
        wet_l[d:] += wet_r[:-d]*g
        wet_r[d:] += wet_l[:-d]*g
    sos_rlp = butter(2, 3400.0, btype="low", fs=sr, output="sos")
    out_l = dry_l * 0.68 + sosfilt(sos_rlp, wet_l) * 0.48
    out_r = dry_r * 0.68 + sosfilt(sos_rlp, wet_r) * 0.48

    fi_n, fo_n = int(0.8 * sr), int(2.2 * sr)
    out_l[:fi_n] *= np.linspace(0.0, 1.0, fi_n); out_r[:fi_n] *= np.linspace(0.0, 1.0, fi_n)
    out_l[-fo_n:] *= np.linspace(1.0, 0.0, fo_n); out_r[-fo_n:] *= np.linspace(1.0, 0.0, fo_n)

    stereo = np.stack([out_l, out_r], axis=1)
    peak = max(1e-6, float(np.max(np.abs(stereo))))
    stereo = np.tanh((stereo / peak) * 1.15) * 0.88
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(AUDIO_WAV, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    print(f"  [AudioV2] Synthesized {AUDIO_WAV} ({TOTAL_DUR:.2f}s stereo 48kHz)")

    # Encode ZERO-TEXT 1920x1080 Cinemascope Master MP4 (TV-range yuv420p BT.709, faststart!)
    vf = (
        "scale=in_range=full:out_range=tv,"
        "pad=1920:1080:0:132:black,"
        f"fade=t=in:st=0:d=0.80,fade=t=out:st={TOTAL_DUR - 1.40:.2f}:d=1.40,"
        "format=yuv420p"
    )
    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(FPS),
        "-i", os.path.join(FRAMES_DIR, "f_%04d.jpg"),
        "-i", AUDIO_WAV,
        "-vf", vf,
        "-c:v", "libx264", "-preset", "slow", "-crf", "16",
        "-profile:v", "high", "-level", "4.2",
        "-pix_fmt", "yuv420p", "-color_range", "tv",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart", "-shortest",
        OUT_MP4,
    ]
    subprocess.run(cmd, check=True)
    sz_mb = os.path.getsize(OUT_MP4) / (1024 * 1024)
    print(f"=== V2 MASTER MP4 DONE: {OUT_MP4} ({sz_mb:.2f} MB) ===")

    # Generate 6-panel QA sheet directly from final encoded MP4!
    cmd_qa = [
        "ffmpeg", "-y", "-i", OUT_MP4,
        "-vf", "select='eq(n,36)+eq(n,180)+eq(n,324)+eq(n,468)+eq(n,648)+eq(n,816)',scale=640:-1,tile=3x2",
        "-frames:v", "1", "-update", "1", QA_SHEET,
    ]
    subprocess.run(cmd_qa, check=True)
    print(f"  [QA V2] Contact sheet saved -> {QA_SHEET}")


def polish_v2_blend():
    """Fast 15s polish on existing unair_kampus_c_drone_v2.blend:
    1. True infinite perspective golden-hour clouds in World Shader + Mist sky-mask (so clouds shine vividly in sky & Danau Cinta!).
    2. Remove Danau_Fountain_MistHalo bubble so fountain jets & concentric ripples look crisp & photoreal.
    3. Refine student outfit tones (zero skin-like shirts/pants, crisp sneakers, sleeker backpack tuck).
    4. Reposition ACC SE parked cars neatly off the asphalt lane.
    """
    import bpy
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=V2_BLEND)
    sc = bpy.context.scene

    # 1. Remove old mesh cloud dome & fountain bubble
    for nm in ("Golden_Clouds_Dome_V2", "Danau_Fountain_MistHalo"):
        o = bpy.data.objects.get(nm)
        if o:
            bpy.data.objects.remove(o, do_unlink=True)

    # 2. Build TRUE INFINITE PERSPECTIVE GOLDEN-HOUR CLOUDS in World Shader!
    w = sc.world
    if w and w.node_tree:
        w.mist_settings.use_mist = True
        w.mist_settings.start = 320.0
        w.mist_settings.depth = 2600.0
        w.mist_settings.falloff = "QUADRATIC"

        nt = w.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputWorld")
        bg = nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Strength"].default_value = 0.30

        # Base physical golden-hour sky (MULTIPLE_SCATTERING)
        sky = nt.nodes.new("ShaderNodeTexSky")
        sky.sky_type = "MULTIPLE_SCATTERING"
        sky.sun_disc = False
        sky.sun_elevation = math.radians(SUN_ELEV_DEG)
        sky.sun_rotation = math.radians(360.0 - SUN_AZIMUTH_DEG)
        sky.air_density = 1.45
        sky.aerosol_density = 2.15
        sky.ozone_density = 2.45  # Rich golden-blue sunset sky contrast!

        # Perspective projection of ray direction (rx, ry, rz) onto virtual cloud deck: uv = (rx / max(0.08, rz), ry / max(0.08, rz))
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        max_z = nt.nodes.new("ShaderNodeMath")
        max_z.operation = "MAXIMUM"
        max_z.inputs[1].default_value = 0.085
        div_x = nt.nodes.new("ShaderNodeMath"); div_x.operation = "DIVIDE"
        div_y = nt.nodes.new("ShaderNodeMath"); div_y.operation = "DIVIDE"
        comb = nt.nodes.new("ShaderNodeCombineXYZ")

        mp = nt.nodes.new("ShaderNodeMapping")
        mp.name = "WorldCloudDrift"
        mp.inputs["Scale"].default_value = (0.34, 0.24, 1.0)

        # Layer A: Broad sculpted cumulus cloud banks
        n_a = nt.nodes.new("ShaderNodeTexNoise")
        n_a.inputs["Scale"].default_value = 1.25
        n_a.inputs["Detail"].default_value = 10.0
        n_a.inputs["Roughness"].default_value = 0.62
        # Layer B: Fine sunlit golden cirrus wisps
        n_b = nt.nodes.new("ShaderNodeTexNoise")
        n_b.inputs["Scale"].default_value = 3.10
        n_b.inputs["Detail"].default_value = 8.0
        n_b.inputs["Roughness"].default_value = 0.56

        mul_b = nt.nodes.new("ShaderNodeMath"); mul_b.operation = "MULTIPLY"; mul_b.inputs[1].default_value = 0.30
        add_c = nt.nodes.new("ShaderNodeMath"); add_c.operation = "MULTIPLY_ADD"; add_c.inputs[1].default_value = 0.70

        # Cloud density alpha mask (crisp sculpted sunset cloud streaks visible right above horizon!)
        ramp_den = nt.nodes.new("ShaderNodeValToRGB")
        ramp_den.color_ramp.elements[0].position = 0.49
        ramp_den.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        ramp_den.color_ramp.elements[1].position = 0.65
        ramp_den.color_ramp.elements[1].color = (0.94, 0.94, 0.94, 1.0)

        # Smooth elevation mask: fade clouds gently right above horizon (rz = 0.015..0.095) so low-angle shots see rich sunset clouds!
        mr_el = nt.nodes.new("ShaderNodeMapRange")
        mr_el.inputs["From Min"].default_value = 0.015
        mr_el.inputs["From Max"].default_value = 0.095
        mr_el.inputs["To Min"].default_value = 0.0
        mr_el.inputs["To Max"].default_value = 1.0
        mr_el.clamp = True

        mul_fac = nt.nodes.new("ShaderNodeMath"); mul_fac.operation = "MULTIPLY"

        # Radiant backlit Surabaya golden-hour cloud colors scaled into true TexSky HDR radiance (11.5x)!
        ramp_col = nt.nodes.new("ShaderNodeValToRGB")
        ramp_col.color_ramp.elements[0].position = 0.49
        ramp_col.color_ramp.elements[0].color = (1.00, 0.66, 0.30, 1.0)  # Radiant golden-amber sunset rim
        e1 = ramp_col.color_ramp.elements.new(0.58)
        e1.color = (1.00, 0.86, 0.66, 1.0)  # Luminous creamy gold cloud tops
        ramp_col.color_ramp.elements[2].position = 0.74
        ramp_col.color_ramp.elements[2].color = (0.44, 0.38, 0.48, 1.0)  # Soft atmospheric sunset cloud shadow

        # Scale cloud color cleanly into HDR radiance matching MULTIPLE_SCATTERING TexSky!
        cloud_hdr = nt.nodes.new("ShaderNodeVectorMath")
        cloud_hdr.operation = "SCALE"
        cloud_hdr.inputs["Scale"].default_value = 11.5

        # Blend sculpted golden clouds onto physical sky!
        mix_sky = nt.nodes.new("ShaderNodeMix")
        mix_sky.data_type = "RGBA"

        nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Z"], max_z.inputs[0])
        nt.links.new(sep.outputs["X"], div_x.inputs[0])
        nt.links.new(max_z.outputs["Value"], div_x.inputs[1])
        nt.links.new(sep.outputs["Y"], div_y.inputs[0])
        nt.links.new(max_z.outputs["Value"], div_y.inputs[1])
        nt.links.new(div_x.outputs["Value"], comb.inputs["X"])
        nt.links.new(div_y.outputs["Value"], comb.inputs["Y"])
        nt.links.new(comb.outputs["Vector"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], n_a.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], n_b.inputs["Vector"])
        nt.links.new(n_b.outputs["Fac"], mul_b.inputs[0])
        nt.links.new(n_a.outputs["Fac"], add_c.inputs[0])
        nt.links.new(mul_b.outputs["Value"], add_c.inputs[2])
        nt.links.new(add_c.outputs["Value"], ramp_den.inputs["Fac"])
        nt.links.new(add_c.outputs["Value"], ramp_col.inputs["Fac"])
        nt.links.new(sep.outputs["Z"], mr_el.inputs["Value"])
        nt.links.new(ramp_den.outputs["Color"], mul_fac.inputs[0])
        nt.links.new(mr_el.outputs["Result"], mul_fac.inputs[1])
        nt.links.new(ramp_col.outputs["Color"], cloud_hdr.inputs[0])
        nt.links.new(mul_fac.outputs["Value"], mix_sky.inputs[0])
        nt.links.new(sky.outputs["Color"], mix_sky.inputs[6])
        nt.links.new(cloud_hdr.outputs["Vector"], mix_sky.inputs[7])
        nt.links.new(mix_sky.outputs[2], bg.inputs["Color"])
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # 3. FIX COMPOSITOR MIST MASK: NEVER cover the sky (Mist >= 0.992) with flat beige haze!
    ng = sc.compositing_node_group
    if ng:
        rl = next((n for n in ng.nodes if n.type == "R_LAYERS"), None)
        mist_mul = next((n for n in ng.nodes if n.type == "MATH" and n.operation == "MULTIPLY"), None)
        mist_mix = next((n for n in ng.nodes if n.type == "MIX" and n.data_type == "RGBA" and n.blend_type == "MIX"), None)
        if rl and mist_mul and mist_mix and "Mist" in rl.outputs:
            # Sky has Mist == 1.0; mask it out cleanly with LessThan(Mist, 0.992) so clouds shine crystal-clear!
            lt_sky = ng.nodes.new("ShaderNodeMath")
            lt_sky.operation = "LESS_THAN"
            lt_sky.inputs[1].default_value = 0.992
            mul_gate = ng.nodes.new("ShaderNodeMath")
            mul_gate.operation = "MULTIPLY"
            mist_mul.inputs[1].default_value = 0.48  # Delicate golden aerial depth on far buildings only!
            mist_mix.inputs[7].default_value = (0.98, 0.84, 0.66, 1.0)
            ng.links.new(rl.outputs["Mist"], mist_mul.inputs[0])
            ng.links.new(rl.outputs["Mist"], lt_sky.inputs[0])
            ng.links.new(mist_mul.outputs["Value"], mul_gate.inputs[0])
            ng.links.new(lt_sky.outputs["Value"], mul_gate.inputs[1])
            ng.links.new(mul_gate.outputs["Value"], mist_mix.inputs[0])

    # 4. Polish student outfit colors & sleeker backpacks (zero skin-colored clothes!)
    for m_nm, col in [
        ("M_Top_Cream",  (0.24, 0.46, 0.72)),  # Crisp denim-sky shirt (never mistaken for skin!)
        ("M_Top_Terrac", (0.48, 0.14, 0.14)),  # Deep maroon-burgundy polo
        ("M_Bot_Khaki",  (0.14, 0.17, 0.22)),  # Crisp slate-navy trousers
        ("M_Shoe_Navy",  (0.88, 0.88, 0.86)),  # Clean white sneakers!
    ]:
        m = bpy.data.materials.get(m_nm)
        if m:
            _, b = _ensure_bsdf(m)
            if b:
                b.inputs["Base Color"].default_value = (*col, 1.0)

    for ob in bpy.data.objects:
        if ob.name.startswith("Stu_") and ob.name.endswith("_Pack"):
            ob.location.y = 0.015
            ob.scale = (0.84, 0.80, 0.86)

    # 5. Move the ACC SE parked cars that touched the driving lane cleanly 12m West onto ACC apron!
    dg = bpy.context.evaluated_depsgraph_get()
    moved = 0
    for ob in bpy.data.objects:
        if ob.name.startswith("ParkedCar_") and -204.0 <= ob.location.x <= -175.0 and 138.0 <= ob.location.y <= 162.0:
            ob.location.x -= 15.0
            ob.location.y += 4.5
            ob.location.z = _ground_z(sc, dg, ob.location.x, ob.location.y, z_start=2.5, fallback=0.14)
            moved += 1

    bpy.ops.wm.save_as_mainfile(filepath=V2_BLEND)
    print(f"=== V2 Polish DONE in {time.time()-t0:.1f}s (World clouds + Mist sky-mask + student polish + moved {moved} ACC cars) ===")


def fix_malioboro_pedestrian():
    """Convert Jalan Malioboro back to a 100% PEDESTRIAN 2-sided PAVING-MOTIF boulevard (ZERO asphalt, ZERO road lines, ZERO cars/buses!).
    - Strips asphalt & vehicle lane/zebra markings ONLY inside Malioboro promenade bounds.
    - Lays 2 wide textured wajik/diamond paving-motif promenades (1024px PBR paving_wajik + granite borders + diamond plaza crossings + anti-car stone bollards).
    - Relocates both Bus Flash UNAIR & all 10 Malioboro cars cleanly onto real outer asphalt roads (West MERR corridor & ACC ring road!).
    - Populates BOTH paving-motif promenades with +26 additional walking & strolling semi-real UNAIR students + parked campus bicycles!
    """
    import bpy, bmesh
    from mathutils import Matrix, Vector

    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=V2_BLEND)
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    rng = random.Random(202612289)

    ca, sa = math.cos(MAL_ANG), math.sin(MAL_ANG)

    def world_to_mal(wx, wy):
        dx, dy = wx - MAL_MID[0], wy - MAL_MID[1]
        along = dx * ca + dy * sa
        across = -dx * sa + dy * ca
        return along, across

    # 1. Surgically strip vehicle asphalt, solid/dashed lane lines, vehicle zebra crossings, AND old disconnected 4-patch canopy slabs!
    #    (Leaves central median |across|<=2.85, 17 double-arm lamps, outer blue-yellow curbs |across|>=9.70 & sidewalks 100% intact!)
    for ob_nm in ("Props_asphalt", "Props_curb_white", "Props_wall_darkgrey", "Props_metal_silver", "Props_metal_dark"):
        ob = bpy.data.objects.get(ob_nm)
        if not ob or ob.type != "MESH" or not ob.data:
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        mw = ob.matrix_world
        del_faces = []
        for f in bm.faces:
            wc = mw @ f.calc_center_median()
            al, ac = world_to_mal(wc.x, wc.y)
            # Strip old vehicle lanes & markings in Malioboro promenades
            if ob_nm in ("Props_asphalt", "Props_curb_white") and abs(al) <= 128.5 and 2.94 <= abs(ac) <= 9.64 and wc.z <= 0.30:
                del_faces.append(f)
            # Strip old 4 disconnected flat East-side canopy slabs & piers (across = -14.2..-9.85, Z > 0.36)
            elif ob_nm in ("Props_wall_darkgrey", "Props_metal_silver", "Props_curb_white", "Props_metal_dark") and abs(al) <= 125.0 and -14.2 <= ac <= -9.85 and wc.z > 0.36:
                del_faces.append(f)
        if del_faces:
            bmesh.ops.delete(bm, geom=del_faces, context="FACES")
            bm.to_mesh(ob.data)
            ob.data.update()
        bm.free()
        if del_faces:
            print(f"  [MalioboroPed] Stripped {len(del_faces)} old faces from {ob_nm}")

    # Remove previous V2 Malioboro paving collection if re-running
    col_mp = _ensure_col("09f_V2_Malioboro_Pedestrian_Paving")
    for o in list(col_mp.objects):
        bpy.data.objects.remove(o, do_unlink=True)

    # 2. Build 1024px PBR Pedestrian Paving-Motif Materials (paving_wajik + acc_paving_diamond + dark granite edge trim!)
    tex_dir = os.path.join(PROJECT_DIR, "textures")

    def _make_paving_pbr(name, d_rel, n_rel, r_rel, tint=(1.0, 1.0, 1.0), norm_str=0.82):
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = 0.62

        tc = nt.nodes.new("ShaderNodeTexCoord")
        dp = os.path.join(tex_dir, d_rel)
        np_ = os.path.join(tex_dir, n_rel)
        rp = os.path.join(tex_dir, r_rel)

        if os.path.exists(dp):
            td = nt.nodes.new("ShaderNodeTexImage")
            td.image = bpy.data.images.load(dp, check_existing=True)
            nt.links.new(tc.outputs["UV"], td.inputs["Vector"])
            # Subtle warm tint + macro weathering noise so stone paving feels alive in golden hour!
            mx = nt.nodes.new("ShaderNodeMix")
            mx.data_type = "RGBA"
            mx.blend_type = "MULTIPLY"
            mx.inputs[0].default_value = 1.0
            mx.inputs[7].default_value = (*tint, 1.0)
            nt.links.new(td.outputs["Color"], mx.inputs[6])
            nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])

        if os.path.exists(rp):
            tr = nt.nodes.new("ShaderNodeTexImage")
            tr.image = bpy.data.images.load(rp, check_existing=True)
            tr.image.colorspace_settings.name = "Non-Color"
            nt.links.new(tc.outputs["UV"], tr.inputs["Vector"])
            mr = nt.nodes.new("ShaderNodeMapRange")
            mr.inputs["From Min"].default_value = 0.0
            mr.inputs["From Max"].default_value = 1.0
            mr.inputs["To Min"].default_value = 0.42
            mr.inputs["To Max"].default_value = 0.78
            nt.links.new(tr.outputs["Color"], mr.inputs["Value"])
            nt.links.new(mr.outputs["Result"], bsdf.inputs["Roughness"])

        if os.path.exists(np_):
            tn = nt.nodes.new("ShaderNodeTexImage")
            tn.image = bpy.data.images.load(np_, check_existing=True)
            tn.image.colorspace_settings.name = "Non-Color"
            nt.links.new(tc.outputs["UV"], tn.inputs["Vector"])
            nm_n = nt.nodes.new("ShaderNodeNormalMap")
            nm_n.inputs["Strength"].default_value = norm_str
            nt.links.new(tn.outputs["Color"], nm_n.inputs["Color"])
            nt.links.new(nm_n.outputs["Normal"], bsdf.inputs["Normal"])

        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return m

    m_wajik = _make_paving_pbr(
        "M_Malioboro_Paving_Wajik",
        os.path.join("rektorat", "paving_wajik_d.png"),
        os.path.join("rektorat", "paving_wajik_n.png"),
        os.path.join("rektorat", "paving_wajik_r.png"),
        tint=(0.98, 0.96, 0.92),
        norm_str=0.85,
    )
    m_plaza_dia = _make_paving_pbr(
        "M_Malioboro_Paving_DiamondCross",
        os.path.join("acc", "acc_paving_diamond_d.png"),
        os.path.join("acc", "acc_paving_diamond_n.png"),
        os.path.join("acc", "acc_paving_diamond_r.png"),
        tint=(0.96, 0.94, 0.90),
        norm_str=0.80,
    )
    m_border = _make_pbr("M_Malioboro_Granite_Border", (0.26, 0.27, 0.29), roughness=0.58)
    m_bollard = _make_pbr("M_Malioboro_Bollard_Stone", (0.14, 0.16, 0.19), roughness=0.45, metallic=0.35)
    m_bol_ring = _make_pbr("M_Malioboro_Bollard_Gold", (0.94, 0.74, 0.14), roughness=0.28, metallic=0.65)

    def _add_uv_slab(bm, al0, al1, ac0, ac1, z0, z1, tile_u, tile_v):
        """Create a cleanly Malioboro-aligned paving slab with exact meter-scale UV projection!"""
        uv_lay = bm.loops.layers.uv.verify()
        pts_bot = [(*mpt_xy(al0, ac0), z0), (*mpt_xy(al1, ac0), z0), (*mpt_xy(al1, ac1), z0), (*mpt_xy(al0, ac1), z0)]
        pts_top = [(*mpt_xy(al0, ac0), z1), (*mpt_xy(al1, ac0), z1), (*mpt_xy(al1, ac1), z1), (*mpt_xy(al0, ac1), z1)]
        vb = [bm.verts.new(p) for p in pts_bot]
        vt = [bm.verts.new(p) for p in pts_top]
        # Top face with exact Malioboro-aligned (along/tile_u, across/tile_v) UVs!
        ft = bm.faces.new([vt[0], vt[1], vt[2], vt[3]])
        uvs = [(al0 / tile_u, ac0 / tile_v), (al1 / tile_u, ac0 / tile_v), (al1 / tile_u, ac1 / tile_v), (al0 / tile_u, ac1 / tile_v)]
        for lp, uv in zip(ft.loops, uvs):
            lp[uv_lay].uv = uv
        # 4 side faces
        for i in range(4):
            j = (i + 1) % 4
            fs = bm.faces.new([vb[i], vb[j], vt[j], vt[i]])
            for lp in fs.loops:
                lp[uv_lay].uv = (0.0, 0.0)

    # A. TWO WIDE PEDESTRIAN PAVING-MOTIF PROMENADES (Left & Right of Central Median: across = -9.60..-2.96 & +2.96..+9.60!)
    bm_wj = bmesh.new()
    bm_bd = bmesh.new()
    bm_cr = bmesh.new()

    for side in (-1.0, 1.0):
        # Inner & outer crisp dark-granite paving border trims framing the wajik motif tiles
        ac_in0, ac_in1 = (2.96, 3.44) if side > 0 else (-3.44, -2.96)
        ac_out0, ac_out1 = (9.12, 9.60) if side > 0 else (-9.60, -9.12)
        ac_mid0, ac_mid1 = (3.44, 9.12) if side > 0 else (-9.12, -3.44)
        _add_uv_slab(bm_bd, -126.2, 126.2, ac_in0, ac_in1, 0.10, 0.242, 2.0, 2.0)
        _add_uv_slab(bm_bd, -126.2, 126.2, ac_out0, ac_out1, 0.10, 0.242, 2.0, 2.0)
        # Main wajik-diamond motif pedestrian stone paving (tile_u=3.8m, tile_v=3.8m -> super crisp from eye-level & drone!)
        _add_uv_slab(bm_wj, -126.2, 126.2, ac_mid0, ac_mid1, 0.10, 0.240, 3.8, 3.8)
        # Subtle decorative dark-granite transverse bands every 14m (aligned with the 17 central Malioboro lamp poles!)
        for lp_s in range(-116, 118, 14):
            _add_uv_slab(bm_bd, lp_s - 0.28, lp_s + 0.28, ac_mid0, ac_mid1, 0.232, 0.245, 2.0, 2.0)

    # B. Decorative Diamond-Square Pedestrian Crossing Plazas at the 4 Median Breaks (instead of asphalt zebra stripes!)
    for cw_s in (-106.0, -18.0, 72.0, 114.0):
        _add_uv_slab(bm_cr, cw_s - 3.6, cw_s + 3.6, -9.55, 9.55, 0.230, 0.250, 3.6, 3.6)

    for nm, bmx, matx in [
        ("Malioboro_Pedestrian_Wajik", bm_wj, m_wajik),
        ("Malioboro_Pedestrian_Borders", bm_bd, m_border),
        ("Malioboro_Pedestrian_CrossPlazas", bm_cr, m_plaza_dia),
    ]:
        bmesh.ops.recalc_face_normals(bmx, faces=bmx.faces)
        me = bpy.data.meshes.new(nm)
        bmx.to_mesh(me); bmx.free()
        me.materials.append(matx)
        ob = bpy.data.objects.new(nm, me)
        col_mp.objects.link(ob)

    # C. Classic Pedestrian Anti-Vehicle Stone/Steel Bollards at South (-124) & North (+124) entrances of BOTH promenades!
    bm_bol, bm_br = bmesh.new(), bmesh.new()
    for end_s in (-124.5, 124.5):
        for side in (-1.0, 1.0):
            for ac_b in (4.0, 5.5, 7.0, 8.5):
                bx, by = mpt_xy(end_s, side * ac_b)
                bmesh.ops.create_cone(bm_bol, cap_ends=True, cap_tris=False, segments=10, radius1=0.14, radius2=0.12, depth=0.88,
                                      matrix=Matrix.Translation((bx, by, 0.68)))
                bmesh.ops.create_cone(bm_br, cap_ends=True, cap_tris=False, segments=10, radius1=0.135, radius2=0.135, depth=0.08,
                                      matrix=Matrix.Translation((bx, by, 0.96)))
    for nm, bmx, matx in [("Malioboro_Ped_Bollards", bm_bol, m_bollard), ("Malioboro_Ped_BollardRings", bm_br, m_bol_ring)]:
        bmesh.ops.recalc_face_normals(bmx, faces=bmx.faces)
        me = bpy.data.meshes.new(nm)
        bmx.to_mesh(me); bmx.free()
        me.materials.append(matx)
        ob = bpy.data.objects.new(nm, me)
        col_mp.objects.link(ob)

    # D. 1:1 CONTINUOUS COVERED PEDESTRIAN SELASAR PENEDUH ALONG ENTIRE WEST SIDE OF MALIOBORO (FKM/FST side, across = +10.25..+13.15!)
    #    Matches user's 2 red-annotated photos & masterplan_v3/06_malioboro_mata_orang.png 1:1:
    #    - 242m continuous covered walkway along WEST side (across = +10.25..+13.15), keeping EAST side (Gedung NANI & GKB NANO Pos Satpam, ramps & palms) 100% clear!
    #    - Paired rows of tapered dark-andesite natural stone pillars every 5.6m with 3 crisp white horizontal accent bands & light concrete capital!
    #    - Gently sloped steel-frame canopy roof (exposed transverse I-beam rafters + 5 continuous longitudinal purlins + ribbed silver-grey roof deck + fascia eaves)
    #    - Subtle raised arched-bridge canopy transition opposite Gedung NANI (-18m) & GKB NANO (+72m) + warm under-canopy ceiling lights!
    m_sel_stone = _make_pbr("M_Selasar_Stone_Dark", (0.19, 0.195, 0.185), roughness=0.78)
    m_sel_band  = _make_pbr("M_Selasar_White_Band", (0.90, 0.89, 0.85), roughness=0.52)
    m_sel_cap   = _make_pbr("M_Selasar_Concrete_Cap", (0.74, 0.74, 0.72), roughness=0.62)
    m_sel_steel = _make_pbr("M_Selasar_Steel_Frame", (0.52, 0.56, 0.58), roughness=0.38, metallic=0.65)
    m_sel_roof  = _make_pbr("M_Selasar_Canopy_Roof", (0.64, 0.69, 0.72), roughness=0.34, metallic=0.42)
    m_sel_led   = _make_pbr("M_Selasar_WarmLED", (1.0, 0.90, 0.68), roughness=0.20, emit=(1.0, 0.86, 0.58), emit_str=4.5)
    m_sel_planter = _make_pbr("M_Selasar_Planter_Grass", (0.08, 0.24, 0.045), roughness=0.84)

    # Smooth natural dark-andesite stone grain (zero vertical streaks on tapered columns!)
    nt_st, b_st = _ensure_bsdf(m_sel_stone)
    if nt_st and b_st:
        nt_st.nodes.clear()
        out_st = nt_st.nodes.new("ShaderNodeOutputMaterial")
        b_st = nt_st.nodes.new("ShaderNodeBsdfPrincipled")
        b_st.inputs["Roughness"].default_value = 0.78
        tc_s = nt_st.nodes.new("ShaderNodeTexCoord")
        n_s = nt_st.nodes.new("ShaderNodeTexNoise")
        n_s.inputs["Scale"].default_value = 9.5
        n_s.inputs["Detail"].default_value = 8.0
        n_s.inputs["Roughness"].default_value = 0.68
        mx_s = nt_st.nodes.new("ShaderNodeMix")
        mx_s.data_type = "RGBA"
        mx_s.inputs[6].default_value = (0.15, 0.155, 0.150, 1.0)
        mx_s.inputs[7].default_value = (0.25, 0.255, 0.245, 1.0)
        bmp_s = nt_st.nodes.new("ShaderNodeBump")
        bmp_s.inputs["Strength"].default_value = 0.28
        bmp_s.inputs["Distance"].default_value = 0.02
        nt_st.links.new(tc_s.outputs["Object"], n_s.inputs["Vector"])
        nt_st.links.new(n_s.outputs["Fac"], mx_s.inputs[0])
        nt_st.links.new(mx_s.outputs[2], b_st.inputs["Base Color"])
        nt_st.links.new(n_s.outputs["Fac"], bmp_s.inputs["Height"])
        nt_st.links.new(bmp_s.outputs["Normal"], b_st.inputs["Normal"])
        nt_st.links.new(b_st.outputs["BSDF"], out_st.inputs["Surface"])

    bm_st  = bmesh.new()  # Dark stone tapered pillar shafts
    bm_wb  = bmesh.new()  # 3 crisp white horizontal accent rings
    bm_cp  = bmesh.new()  # Light concrete neck capitals + planter curb
    bm_fr  = bmesh.new()  # Exposed transverse steel rafters + 5 longitudinal purlins + eaves fascia
    bm_rf  = bmesh.new()  # Sloped corrugated canopy roof deck
    bm_ld  = bmesh.new()  # Warm under-canopy LED downlight bars
    bm_gr  = bmesh.new()  # Lush planter strip right beside the selasar

    def _mal_mat(al, ac, z, rx=0.0, ry=0.0, rz_extra=0.0):
        wx, wy = mpt_xy(al, ac)
        return Matrix.Translation((wx, wy, z)) @ Matrix.Rotation(MAL_ANG + rz_extra, 4, "Z") @ Matrix.Rotation(ry, 4, "Y") @ Matrix.Rotation(rx, 4, "X")

    def _sel_z_boost(al):
        """Gentle graceful rise opposite Gedung NANI (-18m) & GKB NANO (+72m) crosswalk plazas!"""
        boost = 0.0
        for cen in (-18.0, 72.0):
            d = abs(al - cen)
            if d < 10.0:
                boost = max(boost, 0.55 * (0.5 * (1.0 + math.cos(math.pi * d / 10.0))))
        return boost

    # WEST SIDE geometry (across = +10.25..+13.15, center = +11.70, width = 4.10m!)
    # Local Y = +across, so front (Malioboro edge, +10.25) is -1.45 local, back (FKM/FST edge, +13.15) is +1.45 local!
    # ROOF_PITCH = -7.5 deg -> higher on Malioboro edge (3.67m), sloping cleanly down to outer garden edge (3.29m)!
    SEL_AC_FRONT = +10.25   # Front pillar row (Malioboro edge)
    SEL_AC_BACK  = +13.15   # Back pillar row (FKM/FST garden edge)
    SEL_AC_MID   = +11.70
    SEL_ROOF_W   = 4.10     # Full shaded roof width with graceful front & back overhang eaves!
    ROOF_PITCH   = math.radians(-7.5)

    # 1. Paired tapered stone pillars with 3 white bands every 5.6m along the ENTIRE 240m WEST boulevard (-120..+120)!
    pillar_alongs = [round(-120.0 + k * 5.6, 2) for k in range(44) if -120.0 + k * 5.6 <= 120.5]
    for al in pillar_alongs:
        zb = _sel_z_boost(al)
        for ac_p in (SEL_AC_FRONT, SEL_AC_BACK):
            z_top = (3.62 if ac_p == SEL_AC_FRONT else 3.24) + zb
            h_shaft = 1.68
            m_sh = _mal_mat(al, ac_p, 0.34 + h_shaft * 0.5)
            bmesh.ops.create_cone(
                bm_st, cap_ends=True, cap_tris=False, segments=4,
                radius1=0.39, radius2=0.34, depth=h_shaft,
                matrix=m_sh @ Matrix.Rotation(math.pi * 0.25, 4, "Z"),
            )
            # 3 CRISP WHITE HORIZONTAL ACCENT BANDS (exact signature detail in user's 2 photos!)
            for zr in (2.08, 2.24, 2.40):
                bmesh.ops.create_cube(bm_wb, size=1.0, matrix=_mal_mat(al, ac_p, zr) @ Matrix.Diagonal((0.55, 0.55, 0.085, 1.0)))
            for zs in (2.16, 2.32):
                bmesh.ops.create_cube(bm_st, size=1.0, matrix=_mal_mat(al, ac_p, zs) @ Matrix.Diagonal((0.46, 0.46, 0.08, 1.0)))
            h_cap = max(0.35, z_top - 2.44)
            bmesh.ops.create_cube(bm_cp, size=1.0, matrix=_mal_mat(al, ac_p, 2.44 + h_cap * 0.5) @ Matrix.Diagonal((0.42, 0.42, h_cap, 1.0)))
            bmesh.ops.create_cube(bm_wb, size=1.0, matrix=_mal_mat(al, ac_p, z_top - 0.06) @ Matrix.Diagonal((0.54, 0.54, 0.12, 1.0)))

        # Exposed transverse steel I-beam rafter spanning cleanly across both pillars + eaves overhang!
        z_rafter_mid = 3.48 + zb
        bmesh.ops.create_cube(
            bm_fr, size=1.0,
            matrix=_mal_mat(al, SEL_AC_MID, z_rafter_mid, rx=ROOF_PITCH) @ Matrix.Diagonal((0.14, SEL_ROOF_W + 0.10, 0.16, 1.0)),
        )
        # Warm recessed under-canopy linear LED light bar centered under every bay!
        bmesh.ops.create_cube(
            bm_ld, size=1.0,
            matrix=_mal_mat(al, SEL_AC_MID, z_rafter_mid - 0.10, rx=ROOF_PITCH) @ Matrix.Diagonal((1.4, 0.14, 0.04, 1.0)),
        )

    # 2. Continuous sloped corrugated roof deck + 5 exposed longitudinal steel purlins + front/back fascia eaves!
    for i in range(len(pillar_alongs) - 1):
        a0, a1 = pillar_alongs[i], pillar_alongs[i + 1]
        am = 0.5 * (a0 + a1)
        seg_l = a1 - a0 + 0.04
        z0, z1 = _sel_z_boost(a0), _sel_z_boost(a1)
        zm = 0.5 * (z0 + z1)
        slope_long = math.atan2(z1 - z0, a1 - a0)
        m_rf = _mal_mat(am, SEL_AC_MID, 3.63 + zm, rx=ROOF_PITCH, ry=-slope_long)
        bmesh.ops.create_cube(bm_rf, size=1.0, matrix=m_rf @ Matrix.Diagonal((seg_l, SEL_ROOF_W, 0.075, 1.0)))
        for p_off in (-1.75, -0.88, 0.0, 0.88, 1.75):
            dz_p = p_off * math.tan(ROOF_PITCH)
            m_pl = _mal_mat(am, SEL_AC_MID + p_off, 3.55 + zm + dz_p, rx=ROOF_PITCH, ry=-slope_long)
            bmesh.ops.create_cube(bm_fr, size=1.0, matrix=m_pl @ Matrix.Diagonal((seg_l, 0.08, 0.10, 1.0)))
        for e_off in (-SEL_ROOF_W * 0.5, SEL_ROOF_W * 0.5):
            dz_e = e_off * math.tan(ROOF_PITCH)
            m_ev = _mal_mat(am, SEL_AC_MID + e_off, 3.61 + zm + dz_e, ry=-slope_long)
            bmesh.ops.create_cube(bm_fr, size=1.0, matrix=m_ev @ Matrix.Diagonal((seg_l, 0.07, 0.22, 1.0)))

    # 3. Clean green planter garden bed running neatly between Malioboro outer curb (+9.72) & West selasar front pillars!
    for ga, gb in [(-122.0, -110.0), (-102.0, -22.5), (-13.5, 67.5), (76.5, 110.0)]:
        gm, gl = 0.5 * (ga + gb), gb - ga
        bmesh.ops.create_cube(bm_gr, size=1.0, matrix=_mal_mat(gm, +9.85, 0.34) @ Matrix.Diagonal((gl, 0.72, 0.14, 1.0)))
        bmesh.ops.create_cube(bm_cp, size=1.0, matrix=_mal_mat(gm, +13.60, 0.32) @ Matrix.Diagonal((gl, 0.24, 0.22, 1.0)))

    for nm, bmx, matx, cast_s in [
        ("Malioboro_Selasar_StonePillars", bm_st, m_sel_stone, True),
        ("Malioboro_Selasar_WhiteBands",   bm_wb, m_sel_band,  True),
        ("Malioboro_Selasar_Capitals",     bm_cp, m_sel_cap,   True),
        ("Malioboro_Selasar_SteelFrame",   bm_fr, m_sel_steel, True),
        ("Malioboro_Selasar_CanopyRoof",   bm_rf, m_sel_roof,  True),
        ("Malioboro_Selasar_WarmLEDs",     bm_ld, m_sel_led,   False),
        ("Malioboro_Selasar_GardenBed",    bm_gr, m_sel_planter, False),
    ]:
        bmesh.ops.recalc_face_normals(bmx, faces=bmx.faces)
        me = bpy.data.meshes.new(nm)
        bmx.to_mesh(me); bmx.free()
        me.materials.append(matx)
        ob = bpy.data.objects.new(nm, me)
        ob.visible_shadow = cast_s
        col_mp.objects.link(ob)

    # 4. Shift any WEST-side Malioboro trees whose trunks would poke through the West selasar roof (across +9.4..+14.8)!
    n_tshift = 0
    for ob in bpy.data.objects:
        if ob.name.startswith(("MalioboroTree_", "Tree_")):
            al, ac = world_to_mal(ob.location.x, ob.location.y)
            if abs(al) <= 124.0 and 9.4 <= ac <= 14.8:
                nx, ny = mpt_xy(al, +15.8)
                ob.location.x = nx
                ob.location.y = ny
                n_tshift += 1
    print(f"  [SelasarV2] Built 242m continuous 1:1 WEST Selasar Peneduh (FKM/FST side, {len(pillar_alongs)*2} stone pillars w/ 3 white bands + sloped purlin canopy; shifted {n_tshift} trees clear!)")

    # 3. RELOCATE BOTH BUS FLASH UNAIR & ALL 10 MALIOBORO CARS OFF MALIOBORO -> REAL ASPHALT CAMPUS ROADS!
    #    - West MERR Avenue (major asphalt boulevard along West edge of Kampus C, X ~ -378..-406, Y ~ -280..+180)
    #    - ACC South & North Asphalt Ring Roads
    #    - South Campus Main Gate Approach Road!
    reloc_routes = [
        # (object_name, p0_xy, p1_xy)
        # 2 BUS FLASH UNAIR cruising smoothly on the REAL asphalt roads (ACC ring road & West MERR boulevard)!
        ("BusFlash_UNAIR_Northbound", (-392.0, -255.0), (-356.0,  115.0)),  # West MERR corridor heading North!
        ("BusFlash_UNAIR_Southbound", (-320.0,  130.0), (-170.0,  144.0)),  # ACC South asphalt avenue heading East!
        # 10 Cars cleanly distributed on REAL outer asphalt roads (West MERR, ACC ring road, South Gate avenue)!
        ("Malioboro_Car_00", (-385.0,  125.0), (-412.0, -230.0)),  # West MERR Southbound
        ("Malioboro_Car_01", (-395.0, -140.0), (-362.0,  170.0)),  # West MERR Northbound
        ("Malioboro_Car_02", (-382.0,   20.0), (-408.0, -290.0)),  # West MERR Southbound
        ("Malioboro_Car_03", (-372.0, -320.0), (-340.0,  -40.0)),  # West MERR Northbound (near Masjid/Danau)
        ("Malioboro_Car_04", (-178.0,  139.0), (-318.0,  126.0)),  # ACC South road Westbound
        ("Malioboro_Car_05", (-298.0,  135.0), (-166.0,  148.0)),  # ACC South road Eastbound
        ("Malioboro_Car_06", (-318.0,  268.0), (-178.0,  274.0)),  # ACC North road Eastbound
        ("Malioboro_Car_07", (-184.0,  279.0), (-320.0,  272.0)),  # ACC North road Westbound
        ("Malioboro_Car_08", (-228.0, -398.0), (-202.0, -310.0)),  # Main Gate South approach Northbound
        ("Malioboro_Car_09", (-196.0, -312.0), (-222.0, -402.0)),  # Main Gate South approach Southbound
    ]
    n_reloc = 0
    for nm, p0, p1 in reloc_routes:
        ob = bpy.data.objects.get(nm)
        if not ob:
            continue
        ob.animation_data_clear()
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        hdg = math.atan2(dy, dx)
        ob.rotation_euler = (0.0, 0.0, hdg - math.pi * 0.5)  # Front is +Y
        z_r = _ground_z(sc, dg, 0.5 * (p0[0] + p1[0]), 0.5 * (p0[1] + p1[1]), z_start=2.5, fallback=0.14)
        for fr, pt in [(0, p0), (TOTAL_FRAMES + 2, p1)]:
            ob.location = (pt[0], pt[1], z_r)
            ob.keyframe_insert("location", frame=fr)
        if ob.animation_data and ob.animation_data.action:
            act = ob.animation_data.action
            fcs = list(getattr(act, "fcurves", []))
            for ly in getattr(act, "layers", []):
                for st in getattr(ly, "strips", []):
                    for cb in getattr(st, "channelbags", []):
                        fcs.extend(cb.fcurves)
            for fc in fcs:
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
        n_reloc += 1
    print(f"  [MalioboroPed] Relocated {n_reloc} vehicles (2 Bus Flash + 10 cars) off Malioboro onto real asphalt campus roads!")

    # 4. POPULATE BOTH WIDE PAVING-MOTIF PROMENADES WITH +26 WALKING & CHATTING SEMI-REAL UNAIR STUDENTS!
    #    Clone directly from existing rigged & dressed semi-real archetypes already inside the .blend (instant ~0.4s!)
    col_stu = _ensure_col("09_V2_Mahasiswa_SemiReal")
    # Remove previous extra Malioboro promenade clones if re-running
    for o in list(col_stu.objects):
        if o.name.startswith("StuMal_"):
            bpy.data.objects.remove(o, do_unlink=True)

    # Gather 6 existing rigged walking prototypes (Pria_P3, Pria_P12, Wanita_W6, Wanita_W11, Hijab_K1, Hijab_K3)
    proto_map = {}
    for o in col_stu.objects:
        if o.type == "ARMATURE" and o.name.startswith("Stu_"):
            for k in ("Pria_P3", "Pria_P12", "Wanita_W6", "Wanita_W11", "Hijab_K1", "Hijab_K3"):
                if k in o.name and k not in proto_map:
                    proto_map[k] = o

    # Material pools already inside the .blend
    skins = [bpy.data.materials.get(n) for n in ("M_Skin_ID_1", "M_Skin_ID_2", "M_Skin_ID_3") if bpy.data.materials.get(n)]
    tops = [bpy.data.materials.get(n) for n in (
        "M_Top_Almamater_UNAIR", "M_Top_Almamater_UNAIR", "M_Top_White", "M_Top_Cream",
        "M_Top_Sage", "M_Top_Sky", "M_Top_Maroon", "M_Top_Charc", "M_Top_Mustard",
    ) if bpy.data.materials.get(n)]
    bots = [bpy.data.materials.get(n) for n in ("M_Bot_Black", "M_Bot_Denim", "M_Bot_Khaki", "M_Bot_Grey", "M_Bot_Navy") if bpy.data.materials.get(n)]
    shoes = [bpy.data.materials.get(n) for n in ("M_Shoe_White", "M_Shoe_Black", "M_Shoe_Navy") if bpy.data.materials.get(n)]
    hijabs = [bpy.data.materials.get(n) for n in ("M_Hijab_Cream", "M_Hijab_Maroon", "M_Hijab_Navy", "M_Hijab_Dusty", "M_Hijab_Sage", "M_Hijab_Black", "M_Hijab_Coksu") if bpy.data.materials.get(n)]
    hairs = [bpy.data.materials.get(n) for n in ("M_Hair_Black", "M_Hair_DkBrown") if bpy.data.materials.get(n)]
    packs = [bpy.data.materials.get(n) for n in ("M_Pack_Black", "M_Pack_Navy", "M_Pack_Olive", "M_Pack_Maroon", "M_Pack_Grey") if bpy.data.materials.get(n)]

    # 26 lively students walking in pairs, trios & solo right on BOTH wajik paving-motif promenades (across +-4.6..+-7.8, Z=0.24m)!
    prom_students = [
        # (along_at_t20, across, dir_sgn, arch_key, mode)
        # West Paving Promenade (+across = +4.4..+8.2)
        (-74.0, +5.2, +1.0, "Hijab_K3",   "Jalan"),
        (-73.2, +6.2, +1.0, "Pria_P3",    "Jalan"),
        (-50.0, +7.2, -1.0, "Wanita_W6",  "Jalan"),
        (-49.2, +6.3, -1.0, "Hijab_K1",   "Jalan"),
        (-30.0, +5.0, +1.0, "Pria_P12",   "Jalan"),
        (-14.0, +6.8, +1.0, "Hijab_K3",   "Jalan"),
        (-13.1, +5.9, +1.0, "Wanita_W11", "Jalan"),
        (  8.0, +7.4, -1.0, "Pria_P3",    "Jalan"),
        ( 26.0, +5.4, +1.0, "Hijab_K1",   "Jalan"),
        ( 26.8, +6.3, +1.0, "Pria_P12",   "Jalan"),
        ( 48.0, +7.0, -1.0, "Wanita_W6",  "Jalan"),
        ( 70.0, +5.6, +1.0, "Hijab_K3",   "Jalan"),
        # East Paving Promenade (-across = -4.4..-8.2)
        (-82.0, -5.8, +1.0, "Pria_P12",   "Jalan"),
        (-62.0, -6.6, -1.0, "Hijab_K1",   "Jalan"),
        (-61.2, -5.7, -1.0, "Wanita_W6",  "Jalan"),
        (-38.0, -5.2, +1.0, "Pria_P3",    "Jalan"),
        (-37.2, -6.1, +1.0, "Hijab_K3",   "Jalan"),
        (-16.0, -7.2, -1.0, "Wanita_W11", "Jalan"),
        (  2.0, -5.5, +1.0, "Hijab_K3",   "Jalan"),
        (  2.8, -6.4, +1.0, "Pria_P3",    "Jalan"),
        ( 20.0, -7.0, -1.0, "Pria_P12",   "Jalan"),
        ( 42.0, -5.4, +1.0, "Hijab_K1",   "Jalan"),
        ( 60.0, -6.6, -1.0, "Wanita_W6",  "Jalan"),
        ( 84.0, -5.8, +1.0, "Pria_P3",    "Jalan"),
        # 2 friendly pairs chatting on the diamond crossing plaza at NANI (-18m) & NANO (+72m)
        (-18.0, +4.4,  0.0, "Hijab_K3",   "Melambai"),
        (-17.4, -4.4,  0.0, "Pria_P3",    "Diam"),
    ]

    n_added_stu = 0
    for si, (al20, acr, sgn, ak, md) in enumerate(prom_students):
        proto = proto_map.get(ak)
        if not proto:
            continue
        arm_c = proto.copy()
        arm_c.data = proto.data
        arm_c.name = f"StuMal_{si:02d}_{ak}"
        arm_c.animation_data_clear()
        col_stu.objects.link(arm_c)

        # Duplicate child body, acc (hair/hijab) & backpack sharing mesh data + fresh outfit colors!
        is_hijab = ak.startswith("Hijab")
        m_sk, m_tp, m_bt, m_sh = rng.choice(skins), rng.choice(tops), rng.choice(bots), rng.choice(shoes)
        m_ac = rng.choice(hijabs) if is_hijab else rng.choice(hairs)
        for ch in proto.children:
            ch_c = ch.copy()
            ch_c.name = f"StuMal_{si:02d}_{ch.name.split('_')[-1]}"
            ch_c.parent = arm_c
            ch_c.matrix_parent_inverse = ch.matrix_parent_inverse.copy()
            for mod in ch_c.modifiers:
                if mod.type == "ARMATURE":
                    mod.object = arm_c
            col_stu.objects.link(ch_c)
            if ch.name.endswith("_Body"):
                for k_s, ms in enumerate((m_sk, m_tp, m_bt, m_sh)):
                    if k_s < len(ch_c.material_slots):
                        ch_c.material_slots[k_s].link = "OBJECT"
                        ch_c.material_slots[k_s].material = ms
            elif "_Acc" in ch.name:
                for k_s in range(len(ch_c.material_slots)):
                    ch_c.material_slots[k_s].link = "OBJECT"
                    ch_c.material_slots[k_s].material = m_ac
            elif ch.name.endswith("_Pack"):
                if len(ch_c.material_slots):
                    ch_c.material_slots[0].link = "OBJECT"
                    ch_c.material_slots[0].material = rng.choice(packs)

        # Bind looping NLA action (Jalan / Diam / Melambai) with Blender 5.2 action_slot!
        act = bpy.data.actions.get(f"Act_{ak}_{md}") or bpy.data.actions.get(f"Act_{ak}_Jalan")
        if act:
            ad = arm_c.animation_data_create()
            tr = ad.nla_tracks.new()
            tr.name = md
            act_len = max(1.0, act.frame_range[1] - act.frame_range[0])
            st = tr.strips.new(md, int(1 - rng.uniform(0.0, act_len)), act)
            if hasattr(st, "action_slot") and hasattr(act, "slots") and len(act.slots) > 0:
                st.action_slot = act.slots[0]
            st.repeat = math.ceil((TOTAL_FRAMES + act_len + 20) / act_len)
            st.extrapolation = "HOLD"

        vw = (1.347 if ak.startswith("Pria") else 1.233) * sgn
        if md == "Jalan":
            yaw = MAL_ANG if sgn > 0 else MAL_ANG + math.pi
            arm_c.rotation_euler = (0.0, 0.0, yaw + math.pi * 0.5)
            al0 = al20 - vw * 20.0
            for fr in (0, TOTAL_FRAMES + 2):
                t_s = (fr - 1) / float(FPS)
                wx, wy = mpt_xy(al0 + vw * t_s, acr)
                arm_c.location = (wx, wy, 0.242)
                arm_c.keyframe_insert("location", frame=fr)
            if arm_c.animation_data and arm_c.animation_data.action:
                act_l = arm_c.animation_data.action
                fcs = list(getattr(act_l, "fcurves", []))
                for ly in getattr(act_l, "layers", []):
                    for st in getattr(ly, "strips", []):
                        for cb in getattr(st, "channelbags", []):
                            fcs.extend(cb.fcurves)
                for fc in fcs:
                    for kp in fc.keyframe_points:
                        kp.interpolation = "LINEAR"
        else:
            wx, wy = mpt_xy(al20, acr)
            arm_c.location = (wx, wy, 0.252)
            arm_c.rotation_euler = (0.0, 0.0, MAL_ANG + rng.uniform(-1.2, 1.2))
        n_added_stu += 1

    # 5. Add 10 sleek parked Campus Bicycles (sepeda_semi.glb) near Malioboro covered walkways & gazebos!
    bike_glb = os.path.join(KENDARAAN_DIR, "sepeda_semi.glb")
    if os.path.exists(bike_glb):
        me_bike, ps_bike = _load_vehicle_template(bike_glb, "CampusBike", is_bus_flash=False, lights_on=False)
        bike_cols = [
            _make_pbr("M_Bike_Yellow", (0.94, 0.72, 0.06), 0.30, 0.4),
            _make_pbr("M_Bike_Blue",   (0.06, 0.24, 0.62), 0.30, 0.4),
            _make_pbr("M_Bike_White",  (0.88, 0.88, 0.86), 0.30, 0.3),
        ]
        for bi, (al_b, ac_b) in enumerate([
            (-76.0, -11.0), (-74.6, -11.0), (-32.0, -11.0), (-30.6, -11.0),
            ( 32.0, -11.0), ( 33.4, -11.0), (-36.0, +10.4), (-34.6, +10.4),
            ( 22.0, +10.4), ( 23.4, +10.4),
        ]):
            bx, by = mpt_xy(al_b, ac_b)
            ob_b = bpy.data.objects.new(f"CampusBike_{bi:02d}", me_bike)
            ob_b.location = (bx, by, 0.34)
            ob_b.rotation_euler = (0.0, 0.0, MAL_ANG + (0.0 if ac_b < 0 else math.pi) + rng.uniform(-0.1, 0.1))
            if ps_bike >= 0 and ps_bike < len(ob_b.material_slots):
                ob_b.material_slots[ps_bike].link = "OBJECT"
                ob_b.material_slots[ps_bike].material = bike_cols[bi % len(bike_cols)]
            col_mp.objects.link(ob_b)

    bpy.ops.wm.save_as_mainfile(filepath=V2_BLEND)
    print(f"=== Malioboro Pedestrian Paving Fix DONE in {time.time()-t0:.1f}s (+{n_added_stu} students on paving motif, 0 cars on Malioboro!) ===")


def fix_student_draped_clothes():
    """Upgrade all 6 shared semi-real student body meshes from skin-tight paint to REAL LOOSE DRAPED CLOTHING!
    Inspired by user's models/manekin/petinju/buat_petinju.py drape() solver:
    - Loose draped shirts / UNAIR almamater / modest long-tunik blouses (bridging chest & waist hollows + crisp hem flare!)
    - Relaxed straight-leg trousers (male/casual) & wide-leg modest kulot/trousers (hijab) with ZERO legging taper!
    - Solid smoothed casual sneakers with flat Z>=0 soles (ZERO visible individual toes!)
    - Clean horizontal collar, sleeve-cuff & bottom-hem cut lines (eliminates jagged vertex-group boundary artifacts!)
    Instantly upgrades all 80 rigged & animated students in ~4 seconds while preserving 100% of bone weights & animations!
    """
    import bpy
    import numpy as np

    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=V2_BLEND)

    arch_clothes = [
        ("Mesh_Pria_P3_Body",    False, False),  # Relaxed casual short-sleeve tee/polo + straight trousers
        ("Mesh_Pria_P12_Body",   True,  False),  # Long-sleeve UNAIR almamater/shirt + straight trousers
        ("Mesh_Wanita_W6_Body",  False, False),  # Relaxed casual blouse/tee + straight trousers
        ("Mesh_Wanita_W11_Body", True,  False),  # Long-sleeve cardigan/almamater + straight trousers
        ("Mesh_Hijab_K1_Body",   True,  True),   # Modest loose long tunik + wide straight kulot trousers
        ("Mesh_Hijab_K3_Body",   True,  True),   # Modest loose UNAIR almamater/tunik + wide straight kulot trousers
    ]

    def _compute_normals(V, F):
        e1 = V[F[:, 1]] - V[F[:, 0]]
        e2 = V[F[:, 2]] - V[F[:, 0]]
        fn = np.cross(e1, e2)
        n = np.zeros_like(V)
        for k in range(3):
            np.add.at(n, F[:, k], fn)
        ln = np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        return n / ln

    def _build_edges(F, nv):
        e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], axis=0)
        e = np.unique(np.sort(e, axis=1), axis=0)
        u, v = e[:, 0], e[:, 1]
        deg = np.zeros(nv, dtype=np.float64)
        np.add.at(deg, u, 1.0)
        np.add.at(deg, v, 1.0)
        return u, v, np.maximum(deg, 1.0)

    def _avg_nb(X, u, v, deg):
        out = np.zeros_like(X)
        np.add.at(out, u, X[v])
        np.add.at(out, v, X[u])
        return out / deg[:, None]

    def _drape_subset(V0, N0, edges, mask, gap, rounds, z_floor=None, keep_crotch_gap=False):
        """User's buat_petinju.py cloth drape algorithm (pure numpy, zero scipy):
        bridges hollows (waist, chest, behind-knee, toe gaps) smoothly while staying >= gap above skin!
        """
        u, v, deg = edges
        Q = V0.copy()
        idx = np.where(mask)[0]
        if len(idx) == 0:
            return Q
        Q[idx] = V0[idx] + gap[idx, None] * N0[idx]
        if keep_crotch_gap:
            sgn_x = np.sign(V0[idx, 0])
            too_close = (sgn_x * Q[idx, 0]) < 0.012
            Q[idx[too_close], 0] = sgn_x[too_close] * 0.012

        for _ in range(rounds):
            Q_avg = _avg_nb(Q, u, v, deg)
            Q_new = Q[idx] + 0.64 * (Q_avg[idx] - Q[idx])
            near = ((Q_new - V0[idx]) * N0[idx]).sum(axis=1)
            push = np.maximum(gap[idx] - near, 0.0)
            Q_new += push[:, None] * N0[idx]
            if keep_crotch_gap:
                sgn_x = np.sign(V0[idx, 0])
                too_close = (sgn_x * Q_new[:, 0]) < 0.012
                Q_new[too_close, 0] = sgn_x[too_close] * 0.012
            if z_floor is not None:
                Q_new[:, 2] = np.maximum(Q_new[:, 2], z_floor)
            Q[idx] = Q_new
        return Q

    mesh_to_ob = {}
    for o in bpy.data.objects:
        if o.type == "MESH" and o.data and o.data.name not in mesh_to_ob:
            mesh_to_ob[o.data.name] = o

    SHOE_VG = {"LeftFoot", "LeftToeBase", "RightFoot", "RightToeBase"}
    BOT_VG  = {"Hips", "LeftUpLeg", "LeftUpLegHalf", "LeftUpLegSwing", "LeftKnee", "LeftLeg",
               "RightUpLeg", "RightUpLegHalf", "RightUpLegSwing", "RightKnee", "RightLeg"}
    ARM_UP  = {"LeftShoulder", "RightShoulder", "LeftArm", "LeftArmSwing", "LeftArmTwist",
               "RightArm", "RightArmSwing", "RightArmTwist"}
    ARM_LO  = {"LeftElbow", "LeftForeArm", "LeftForeArmTwist", "RightElbow", "RightForeArm", "RightForeArmTwist"}
    TORSO   = {"Spine", "Spine1", "Spine2"}

    for m_nm, long_slv, modest in arch_clothes:
        me = bpy.data.meshes.get(m_nm)
        ob = mesh_to_ob.get(m_nm)
        if not me or not ob:
            continue

        nv = len(me.vertices)
        V = np.empty(nv * 3, dtype=np.float64)
        me.vertices.foreach_get("co", V)
        V = V.reshape(nv, 3)

        polys = me.polygons
        tris = []
        for p in polys:
            vs = p.vertices
            for k in range(1, len(vs) - 1):
                tris.append((vs[0], vs[k], vs[k + 1]))
        F = np.asarray(tris, dtype=np.int32)
        edges = _build_edges(F, nv)

        N = _compute_normals(V, F)
        for _ in range(10):
            N = N + _avg_nb(N, *edges)
            N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)

        vg_names = [vg.name for vg in ob.vertex_groups]
        v_dom = []
        for v in me.vertices:
            if v.groups:
                dg_i = max(v.groups, key=lambda g: g.weight).group
                v_dom.append(vg_names[dg_i] if dg_i < len(vg_names) else "")
            else:
                v_dom.append("")

        z_max = float(V[:, 2].max())
        sh = z_max / 1.78

        z_collar = 1.465 * sh
        z_hem    = (0.865 if modest else 0.945) * sh
        z_shoe   = 0.118 * sh
        z_cuff_s = 1.255 * sh
        z_cuff_l = 1.035 * sh

        v_slot = np.zeros(nv, dtype=np.int32)
        for i in range(nv):
            dn = v_dom[i]
            zi = V[i, 2]
            is_hand = ("Hand" in dn) or ("Wrist" in dn)
            if dn in SHOE_VG or zi < z_shoe:
                v_slot[i] = 3
            elif not is_hand and (dn in TORSO or (dn == "Hips" and zi >= z_hem) or (dn == "Neck" and zi < z_collar)):
                v_slot[i] = 1 if zi < z_collar else 0
            elif not is_hand and (dn in ARM_UP or dn in ARM_LO):
                cuff_cut = z_cuff_l if long_slv else z_cuff_s
                v_slot[i] = 1 if zi >= cuff_cut else 0
            elif not is_hand and (dn in BOT_VG or zi < z_hem):
                v_slot[i] = 1 if (modest and zi >= z_hem and zi < z_collar) else 2
            else:
                v_slot[i] = 0

        for p in polys:
            sl = [v_slot[vi] for vi in p.vertices]
            best = max(set(sl), key=lambda s: (sl.count(s), s))
            p.material_index = int(best)

        # --- 1. DRAPE TOP (LOOSE SHIRT / UNAIR ALMAMATER / MODEST TUNIK!) ---
        mask_top = (v_slot == 1)
        gap_top = np.zeros(nv, dtype=np.float64)
        for i in range(nv):
            if not mask_top[i]:
                continue
            zi = V[i, 2]
            dn = v_dom[i]
            collar_t = min(1.0, max(0.25, (z_collar - zi) / (0.09 * sh)))
            if dn in ARM_UP or dn in ARM_LO:
                gap_top[i] = (0.024 if modest else 0.018) * collar_t
            else:
                waist_bell = math.exp(-((zi - 1.07 * sh) / (0.15 * sh)) ** 2)
                hem_flare  = max(0.0, 1.0 - abs(zi - z_hem) / (0.13 * sh))
                base_g = 0.026 if modest else 0.020
                gap_top[i] = (base_g + 0.022 * waist_bell + 0.014 * hem_flare) * collar_t

        V_draped = _drape_subset(V, N, edges, mask_top, gap_top, rounds=24)

        # --- 2. DRAPE BOTTOM (RELAXED STRAIGHT TROUSERS / WIDE MODEST KULOT — ZERO LEGGINGS!) ---
        mask_bot = (v_slot == 2)
        gap_bot = np.zeros(nv, dtype=np.float64)
        for i in range(nv):
            if not mask_bot[i]:
                continue
            zi = V[i, 2]
            ankle_straight = max(0.0, min(1.0, (0.64 * sh - zi) / (0.50 * sh)))
            if modest:
                gap_bot[i] = 0.028 + 0.020 * ankle_straight
            else:
                gap_bot[i] = 0.020 + 0.015 * ankle_straight

        V_draped = _drape_subset(V_draped, N, edges, mask_bot, gap_bot, rounds=22, z_floor=0.015, keep_crotch_gap=True)

        # --- 3. SOLID CASUAL SNEAKERS (BRIDGE & SMOOTH ALL INDIVIDUAL TOES + FLAT Z>=0 SOLE!) ---
        mask_shoe = (v_slot == 3)
        gap_shoe = np.zeros(nv, dtype=np.float64)
        for i in range(nv):
            if not mask_shoe[i]:
                continue
            forefoot = max(0.0, min(1.0, (-V[i, 1] - 0.02) / 0.14))
            gap_shoe[i] = 0.015 + 0.010 * forefoot
        V_draped = _drape_subset(V_draped, N, edges, mask_shoe, gap_shoe, rounds=32, z_floor=0.000)
        shoe_low = mask_shoe & (V_draped[:, 2] < 0.020)
        V_draped[shoe_low, 2] = 0.002

        me.vertices.foreach_set("co", V_draped.astype(np.float32).ravel())
        me.update()
        print(f"  [DrapeClothes] Upgraded {m_nm}: loose draped {'tunik+kulot' if modest else 'shirt+trousers'} + solid sneakers!")

    for ob in bpy.data.objects:
        if ob.name.startswith(("Stu_", "StuMal_")) and ob.name.endswith("_Pack"):
            ob.location.y = 0.055
            ob.scale = (0.88, 0.86, 0.88)

    bpy.ops.wm.save_as_mainfile(filepath=V2_BLEND)
    print(f"=== Student Loose Draped Clothes Upgrade DONE in {time.time()-t0:.1f}s (all 80 students upgraded!) ===")


def run_chunked_safe(f_start, f_end, chunk_size=72):
    """Pure-Python safe render orchestrator: launches 1 Blender process per chunk, verifies ZERO black frames
    (mean pixel brightness >= 15.0) after every chunk, and automatically cleans & retries any dark frame!
    """
    import numpy as np
    from PIL import Image

    blender_exe = r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
    script_path = os.path.abspath(__file__)
    os.makedirs(FRAMES_DIR, exist_ok=True)

    def _is_good(fr):
        p = os.path.join(FRAMES_DIR, f"f_{fr:04d}.jpg")
        if not os.path.exists(p) or os.path.getsize(p) < 110000:
            return False
        try:
            m = float(np.asarray(Image.open(p), dtype=np.float32).mean())
            return m >= 15.0
        except Exception:
            return False

    for attempt in range(4):
        missing = [f for f in range(f_start, f_end + 1) if not _is_good(f)]
        # Delete any corrupted/black frames before rendering
        for f in missing:
            p = os.path.join(FRAMES_DIR, f"f_{f:04d}.jpg")
            if os.path.exists(p):
                os.remove(p)
        if not missing:
            print(f"=== [SafeChunked] ALL frames {f_start}..{f_end} VERIFIED GOOD (0 black frames)! ===", flush=True)
            return

        # Group contiguous missing frames into chunks of at most chunk_size
        chunks = []
        cur = [missing[0], missing[0]]
        for f in missing[1:]:
            if f == cur[1] + 1 and (f - cur[0] + 1) <= chunk_size:
                cur[1] = f
            else:
                chunks.append(tuple(cur))
                cur = [f, f]
        chunks.append(tuple(cur))

        print(f"=== [SafeChunked] Pass {attempt+1}: {len(missing)} frames across {len(chunks)} chunks ===", flush=True)
        for ci, (cs, ce) in enumerate(chunks, start=1):
            t0 = time.time()
            print(f"  -> Chunk {ci}/{len(chunks)}: frames {cs}..{ce} ({ce-cs+1} frames)", flush=True)
            subprocess.run(
                [blender_exe, "--factory-startup", "-b", "--python-exit-code", "1",
                 "--python", script_path, "--", "--render", str(cs), str(ce)],
                check=True,
            )
            bad = [f for f in range(cs, ce + 1) if not _is_good(f)]
            print(f"  <- Chunk {ci}/{len(chunks)} done in {time.time()-t0:.1f}s (bad={len(bad)})", flush=True)
            for f in bad:
                p = os.path.join(FRAMES_DIR, f"f_{f:04d}.jpg")
                if os.path.exists(p):
                    os.remove(p)

    still_bad = [f for f in range(f_start, f_end + 1) if not _is_good(f)]
    if still_bad:
        raise RuntimeError(f"Still {len(still_bad)} bad frames after retries (first: {still_bad[0]})")


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if not args:
        args = ["--build", "--preview"]
    if "--build" in args:
        build_v2_blend()
    if "--polish-v2" in args:
        polish_v2_blend()
    if "--fix-malioboro" in args:
        fix_malioboro_pedestrian()
    if "--fix-clothes" in args:
        fix_student_draped_clothes()
    if "--preview" in args:
        run_preview()
    if "--render-safe" in args:
        idx = args.index("--render-safe")
        f_s = int(args[idx + 1]) if idx + 1 < len(args) else 1
        f_e = int(args[idx + 2]) if idx + 2 < len(args) else TOTAL_FRAMES
        ck = int(args[idx + 3]) if idx + 3 < len(args) and args[idx + 3].isdigit() else 72
        run_chunked_safe(f_s, f_e, ck)
    if "--render" in args:
        idx = args.index("--render")
        f_s = int(args[idx + 1]) if idx + 1 < len(args) else 1
        f_e = int(args[idx + 2]) if idx + 2 < len(args) else TOTAL_FRAMES
        run_render(f_s, f_e)
    if "--master" in args:
        run_master()


if __name__ == "__main__":
    main()
