"""Luxury Procedural PBR Material, Lighting & Audio-Sync Remapping Engine for
'Makasih Tuhan — The Dealer's Snap' (Colored PBR Lookdev + Real Chorus 2 Audio Sync).

Strictly Blender 5.2 safe (zero mat.use_nodes, layered action F-curve support, Cycles HIP + EEVEE Next compatible).
Upgrades the existing verified clay .blend scenes cleanly in-memory without touching any clay v1/v2 files.
"""
import os
import math
import random
import bpy
import bmesh
from mathutils import Vector, Quaternion

import tipografi as TG


# ==============================================================================
# HELPER: BLENDER 5.2 LAYERED ACTION F-CURVE ITERATOR & WORLD/MATERIAL HELPERS
# ==============================================================================
def iter_action_fcurves(act):
    """Yield each F-curve exactly once (Blender 5.2 layered actions preferred; legacy fallback)."""
    if act is None:
        return
    seen = set()
    if hasattr(act, 'layers') and len(act.layers) > 0:
        for lay in act.layers:
            for strip in lay.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        ptr = fc.as_pointer()
                        if ptr not in seen:
                            seen.add(ptr)
                            yield fc
    elif hasattr(act, 'fcurves'):
        for fc in act.fcurves:
            ptr = fc.as_pointer()
            if ptr not in seen:
                seen.add(ptr)
                yield fc


def iter_all_fcurves():
    """Yield every F-curve across all actions in bpy.data.actions."""
    for act in bpy.data.actions:
        for fc in iter_action_fcurves(act):
            yield act, fc


def _lin_map(knots, x):
    if x <= knots[0][0]:
        (x0, y0), (x1, y1) = knots[0], knots[1]
        return y0 + (x - x0) * (y1 - y0) / max(1e-6, x1 - x0)
    if x >= knots[-1][0]:
        (x0, y0), (x1, y1) = knots[-2], knots[-1]
        return y1 + (x - x1) * (y1 - y0) / max(1e-6, x1 - x0)
    for i in range(len(knots) - 1):
        (x0, y0), (x1, y1) = knots[i], knots[i + 1]
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / max(1e-6, x1 - x0)
    return x


def build_cut_safe_knots(knot_pairs, cut_guards=()):
    """Insert 1:1 (slope=1) windows [cm-0.5, cm+0.5] around every hidden teleport cut so the old integer
    frames bracketing the cut land EXACTLY on new integer frames (zero in-between teleport garbage frames,
    sub-frame N.35/N.65 motion-blur guards preserved verbatim)."""
    base = sorted(knot_pairs, key=lambda p: p[0])
    knots = list(base)
    windows = []
    for cm in cut_guards:
        nm = math.floor(_lin_map(base, cm)) + 0.5
        knots = [k for k in knots if not (cm - 0.5 - 1e-6 < k[0] < cm + 0.5 + 1e-6)]
        knots += [(cm - 0.5, nm - 0.5), (cm + 0.5, nm + 0.5)]
        windows.append((nm - 0.5, nm + 0.5))
    knots.sort(key=lambda p: p[0])
    return knots, windows


def remap_scene_timeline(knot_pairs, new_frame_end, cut_guards=()):
    """Cut-safe piecewise-linear retime of ALL baked F-curves (objects, cameras, lights, world, RevealUV sockets).

    - Discrete visibility channels become CONSTANT (state holds until the next key).
    - Keys inside cut windows become LINEAR (zero motion-blur streak across hidden teleports).
    - All remaining BEZIER keys get AUTO_CLAMPED handles recomputed for the stretched timing (silky, no overshoot).
    """
    knots, windows = build_cut_safe_knots(knot_pairs, cut_guards)
    seen = set()
    for act in bpy.data.actions:
        for fc in iter_action_fcurves(act):
            ptr = fc.as_pointer()
            if ptr in seen:
                continue
            seen.add(ptr)
            is_disc = ('hide_render' in fc.data_path) or ('hide_viewport' in fc.data_path)
            for kp in fc.keyframe_points:
                nx = _lin_map(knots, kp.co.x)
                kp.co.x = nx
                if is_disc:
                    kp.interpolation = 'CONSTANT'
                elif any(a - 1e-4 <= nx <= b + 1e-4 for a, b in windows):
                    kp.interpolation = 'LINEAR'
                if kp.interpolation == 'BEZIER':
                    kp.handle_left_type = 'AUTO_CLAMPED'
                    kp.handle_right_type = 'AUTO_CLAMPED'
            fc.update()

    sc = bpy.context.scene
    sc.frame_start = 0
    sc.frame_end = int(new_frame_end)
    return knots, windows


def set_world_day_color(sc, day_rgb=(1.58, 1.54, 1.46), dark_rgb=(0.0012, 0.0012, 0.0018)):
    """Replace cold hospital white in World Background F-curves / default with warm gallery alabaster."""
    w = sc.world
    if not w or not w.node_tree:
        return
    bg = next((n for n in w.node_tree.nodes if n.type == 'BACKGROUND'), None)
    if bg is None:
        return
    col_in = bg.inputs[0]
    if col_in.default_value[0] > 0.5:
        col_in.default_value = (*day_rgb, 1.0)
    else:
        col_in.default_value = (*dark_rgb, 1.0)

    if w.node_tree.animation_data and w.node_tree.animation_data.action:
        for fc in iter_action_fcurves(w.node_tree.animation_data.action):
            if 'Background' in fc.data_path and 'default_value' in fc.data_path:
                idx = fc.array_index
                if 0 <= idx < 3:
                    for kp in fc.keyframe_points:
                        if kp.co.y > 0.5:
                            kp.co.y = day_rgb[idx]
                            kp.handle_left.y = day_rgb[idx]
                            kp.handle_right.y = day_rgb[idx]
                        else:
                            kp.co.y = dark_rgb[idx]
                            kp.handle_left.y = dark_rgb[idx]
                            kp.handle_right.y = dark_rgb[idx]
                    fc.update()


def set_obj_mat(obj, mat):
    if obj and obj.type == 'MESH':
        obj.data.materials.clear()
        obj.data.materials.append(mat)


def update_reveal_mat(mat, base_rgb, rough=0.46, coat=0.0, coat_rough=0.20, spec_ior=None, metallic=0.0, bump_str=None, emit=0.0):
    """Upgrade a fixed-topology RevealUV material IN-PLACE so ALL RevealUV shader keyframes remain intact!"""
    if not mat or not mat.node_tree:
        return
    bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf:
        bsdf.inputs['Base Color'].default_value = (*base_rgb, 1.0)
        bsdf.inputs['Roughness'].default_value = rough
        bsdf.inputs['Metallic'].default_value = metallic
        if spec_ior is not None and 'Specular IOR Level' in bsdf.inputs:
            bsdf.inputs['Specular IOR Level'].default_value = spec_ior
        if 'Coat Weight' in bsdf.inputs:
            bsdf.inputs['Coat Weight'].default_value = coat
            bsdf.inputs['Coat Roughness'].default_value = coat_rough
        if 'Emission Color' in bsdf.inputs and 'Emission Strength' in bsdf.inputs:
            bsdf.inputs['Emission Color'].default_value = (*base_rgb, 1.0)
            bsdf.inputs['Emission Strength'].default_value = emit
    if bump_str is not None:
        for n in mat.node_tree.nodes:
            if n.type == 'BUMP':
                n.inputs['Strength'].default_value = bump_str
    if hasattr(mat, 'surface_render_method'):
        mat.surface_render_method = 'DITHERED'


def upgrade_flat_script(obj, pitch_deg=24.0, scale_x=1.04, scale_y=1.26, scale_z=1.35, dz=0.07):
    """Tilt and foreshorten-compensate a flat=True floor/table brush script so low-angle cameras read it crisply."""
    if obj is None:
        return
    obj.rotation_euler = (
        obj.rotation_euler.x + math.radians(pitch_deg),
        obj.rotation_euler.y,
        obj.rotation_euler.z,
    )
    obj.scale = (
        obj.scale.x * scale_x,
        obj.scale.y * scale_y,
        obj.scale.z * scale_z,
    )
    obj.location.z += dz


def add_ambient_dust_motes(sc, prefix, center, span_xyz, count, f_vis_start, f_vis_end,
                           color_rgb=(0.95, 0.93, 0.88), emit_str=1.6, radius_range=(0.010, 0.024),
                           drift_vec=(0.18, 0.0, 0.45), seed=42, basis_right=None, basis_fwd=None):
    """Spawn subtle glowing floating bokeh dust motes inside a 3D volume for cinematic depth & ambience."""
    if f'{prefix}_Mote_0' in bpy.data.objects:
        return []
    rng = random.Random(seed)
    br = basis_right if basis_right is not None else Vector((1.0, 0.0, 0.0))
    bf = basis_fwd if basis_fwd is not None else Vector((0.0, 1.0, 0.0))
    bu = Vector((0.0, 0.0, 1.0))

    mat = bpy.data.materials.new(f'Mat_{prefix}_Dust')
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (*color_rgb, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.8
    bsdf.inputs['Emission Color'].default_value = (*color_rgb, 1.0)
    bsdf.inputs['Emission Strength'].default_value = emit_str

    # Shared low-poly smooth icosphere mesh
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new(f'{prefix}_DustMesh')
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)

    objs = []
    sx, sy, sz = span_xyz
    dv = Vector(drift_vec)
    for i in range(count):
        lx = rng.uniform(-0.5 * sx, 0.5 * sx)
        ly = rng.uniform(-0.5 * sy, 0.5 * sy)
        lz = rng.uniform(-0.5 * sz, 0.5 * sz)
        p0 = center + br * lx + bf * ly + bu * lz
        rad = rng.uniform(radius_range[0], radius_range[1])
        o = bpy.data.objects.new(f'{prefix}_Mote_{i}', me)
        sc.collection.objects.link(o)
        o.scale = (rad, rad, rad)
        o.visible_shadow = False

        # Sparse visibility isolation strictly inside [f_vis_start, f_vis_end]
        for fh, hv in ((-3.0, True), (f_vis_start - 0.15, True), (f_vis_start, False),
                       (f_vis_end, False), (f_vis_end + 0.15, True), (122.0, True)):
            o.hide_render = hv
            o.keyframe_insert('hide_render', frame=fh)

        # Gentle organic floating drift across stage duration
        d_scale = rng.uniform(0.65, 1.35)
        wob = br * rng.uniform(-0.18, 0.18) + bf * rng.uniform(-0.12, 0.12)
        o.location = p0
        o.keyframe_insert('location', frame=f_vis_start)
        o.location = p0 + (dv * d_scale + wob)
        o.keyframe_insert('location', frame=f_vis_end)
        objs.append(o)
    return objs


def build_bokeh_feminine_silhouette_stage1(sc):
    """Build Stage 1 'KERJA / bukan perempuan' focus ambience:
    1. High-fashion gen-image crimson backlit feminine silhouette (assets/crimson_silhouette.jpg)
       floating in real 3D space 4.4m behind KERJA (natural f/1.05 shallow-DOF cinema bokeh!),
       unmistakably feminine & editorial, snapping 100% DEAD OFF to pitch-black on the card slash!
    2. Subtle overhead volumetric spotlight shaft (S1_VolBeam) that surges crisp cool titanium-white
       the exact moment the crimson silhouette extinguishes -> locking ruthless focus onto KERJA!
    3. 42 floating bokeh ambient dust motes around KERJA & overhead beam!"""
    if 'S1_FemSilhCard' in bpy.data.objects:
        return

    STAGE_1 = Vector((0.0, 90.0, 0.0))
    B3_ANG = math.radians(38.0)
    B3_BACK = Vector((math.sin(B3_ANG), -math.cos(B3_ANG), 0.0)).normalized()
    B3_FWD = -B3_BACK
    B3_RIGHT = Vector((math.cos(B3_ANG), math.sin(B3_ANG), 0.0)).normalized()
    KERJA_CENTER = STAGE_1 + B3_RIGHT * 0.68 + B3_FWD * 0.25

    # ---- 1. PURE BOKEH CRIMSON FEMININE SILHOUETTE CARD (Zero sharp photo detail, 100% dreamy silhouette!) ----
    img_path = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'crimson_silhouette_bokeh.png'))
    img = bpy.data.images.load(img_path, check_existing=True)
    img.colorspace_settings.name = 'sRGB'

    # Positioned at B3_FWD * 4.85m (strictly IN FRONT of S1_GalleryHalo at 5.3m, yet 4.85m behind KERJA
    # for natural f/1.05 optical shallow-DOF bokeh + clean headroom above crown!)
    bpy.ops.mesh.primitive_plane_add(
        size=1.0,
        location=STAGE_1 + B3_RIGHT * 0.68 + B3_FWD * 4.85 + Vector((0.0, 0.0, 1.74)),
        rotation=(math.pi * 0.5, 0.0, B3_ANG),
    )
    card = bpy.context.object
    card.name = 'S1_FemSilhCard'
    card.scale = (8.70, 4.894, 1.0)
    card.visible_shadow = False

    mat = bpy.data.materials.new('Mat_FemSilhImage')
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    # Pure unlit pitch-black velvet base -> blends 100% seamlessly into pitch-black Stage 1 void!
    bsdf.inputs['Base Color'].default_value = (0.0, 0.0, 0.0, 1.0)
    bsdf.inputs['Roughness'].default_value = 1.0
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.0
    if 'Coat Weight' in bsdf.inputs:
        bsdf.inputs['Coat Weight'].default_value = 0.0

    tex_coord = nt.nodes.new('ShaderNodeTexCoord')
    img_node = nt.nodes.new('ShaderNodeTexImage')
    img_node.image = img
    img_node.extension = 'CLIP'

    # Foolproof centered radial UV edge fade: dist from (0.5, 0.5) in [0.36..0.49] -> [1.0..0.0]
    v_sub = nt.nodes.new('ShaderNodeVectorMath')
    v_sub.operation = 'SUBTRACT'
    v_sub.inputs[1].default_value = (0.5, 0.5, 0.0)
    v_len = nt.nodes.new('ShaderNodeVectorMath')
    v_len.operation = 'LENGTH'
    mr_vig = nt.nodes.new('ShaderNodeMapRange')
    mr_vig.clamp = True
    mr_vig.interpolation_type = 'SMOOTHSTEP'
    mr_vig.inputs['From Min'].default_value = 0.36
    mr_vig.inputs['From Max'].default_value = 0.49
    mr_vig.inputs['To Min'].default_value = 1.0
    mr_vig.inputs['To Max'].default_value = 0.0

    val_amt = nt.nodes.new('ShaderNodeValue')
    val_amt.name = 'Silh_Amt'
    val_amt.outputs[0].default_value = 0.0

    mul_amt = nt.nodes.new('ShaderNodeMath')
    mul_amt.operation = 'MULTIPLY'

    nt.links.new(tex_coord.outputs['UV'], img_node.inputs['Vector'])
    nt.links.new(tex_coord.outputs['UV'], v_sub.inputs[0])
    nt.links.new(v_sub.outputs['Vector'], v_len.inputs[0])
    nt.links.new(v_len.outputs['Value'], mr_vig.inputs['Value'])
    nt.links.new(mr_vig.outputs['Result'], mul_amt.inputs[0])
    nt.links.new(val_amt.outputs[0], mul_amt.inputs[1])
    nt.links.new(img_node.outputs['Color'], bsdf.inputs['Emission Color'])
    nt.links.new(mul_amt.outputs['Value'], bsdf.inputs['Emission Strength'])
    card.data.materials.append(mat)

    # Subtle crimson atmospheric accent rim light grazing coupe stem & rear KERJA edge -> snaps DEAD OFF on slash!
    ld = bpy.data.lights.new('Silh_RedRim', 'AREA')
    ld.shape = 'RECTANGLE'
    ld.size = 3.2
    ld.size_y = 2.6
    ld.spread = math.radians(34.0)
    ld.color = (1.0, 0.022, 0.032)
    ld.energy = 0.0
    lo = bpy.data.objects.new('Silh_RedRim', ld)
    sc.collection.objects.link(lo)
    lo.location = STAGE_1 + B3_RIGHT * 0.72 + B3_FWD * 3.2 + Vector((0.0, 0.0, 2.6))
    lo.rotation_euler = (KERJA_CENTER + Vector((0.0, 0.0, 0.9)) - lo.location).to_track_quat('-Z', 'Y').to_euler()

    # Keyframe in ORIGINAL Part 3 frame space (remap_scene_timeline retimes automatically in lockstep!):
    for f_h, hv in ((-2.0, True), (16.2, True), (16.5, False), (31.3, False), (31.5, True), (42.35, True), (121.0, True)):
        card.hide_render = hv
        card.keyframe_insert('hide_render', frame=f_h)

    # Subtle living film breath (slow dolly-scale 0.96 -> 1.03 & gentle sway while glowing!)
    base_loc = STAGE_1 + B3_RIGHT * 0.68 + B3_FWD * 4.85 + Vector((0.0, 0.0, 1.74))
    for f_p, sc_m, dx_r, dz_r in (
        (16.5, 0.96, -0.06, -0.04),
        (23.5, 1.00,  0.00,  0.00),
        (29.8, 1.03,  0.05,  0.03),
        (31.5, 1.03,  0.05,  0.03),
    ):
        card.location = base_loc + B3_RIGHT * dx_r + Vector((0.0, 0.0, dz_r))
        card.scale = (8.70 * sc_m, 4.894 * sc_m, 1.0)
        card.keyframe_insert('location', frame=f_p)
        card.keyframe_insert('scale', frame=f_p)

    silh_keys = [
        (-2.0, 0.0), (16.4, 0.0), (19.5, 2.0), (22.5, 3.4),
        (29.7, 3.6), (30.1, 1.2), (31.2, 0.0), (42.35, 0.0), (121.0, 0.0),
    ]
    for f_r, rv in silh_keys:
        val_amt.outputs[0].default_value = rv
        val_amt.outputs[0].keyframe_insert('default_value', frame=f_r)
        ld.energy = rv * 165.0
        ld.keyframe_insert('energy', frame=f_r)

    # ---- 2. VOLUMETRIC OVERHEAD FOCUS SPOTLIGHT BEAM (S1_VolBeam) — NOISE-FREE BLENDED ADDITIVE! ----
    bm_c = bmesh.new()
    segs_c = 64
    r_top, r_bot = 0.75, 3.20
    z_top, z_bot = 6.60, 0.05
    ring_t = [bm_c.verts.new((r_top * math.cos(2.0 * math.pi * k / segs_c), r_top * math.sin(2.0 * math.pi * k / segs_c), z_top)) for k in range(segs_c)]
    ring_b = [bm_c.verts.new((r_bot * math.cos(2.0 * math.pi * k / segs_c), r_bot * math.sin(2.0 * math.pi * k / segs_c), z_bot)) for k in range(segs_c)]
    for k in range(segs_c):
        kn = (k + 1) % segs_c
        f = bm_c.faces.new((ring_b[k], ring_b[kn], ring_t[kn], ring_t[k]))
        f.smooth = True
    bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
    me_c = bpy.data.meshes.new('S1_VolBeam_Mesh')
    bm_c.to_mesh(me_c)
    bm_c.free()

    m_beam = bpy.data.materials.new('Mat_S1_VolBeam')
    # CRITICAL: BLENDED + AddShader(Transparent, Emission) -> 100% buttery noise-free cinema haze, ZERO dither snow!
    m_beam.surface_render_method = 'BLENDED'
    nt_b = m_beam.node_tree
    nt_b.nodes.clear()
    n_out = nt_b.nodes.new('ShaderNodeOutputMaterial')
    n_add = nt_b.nodes.new('ShaderNodeAddShader')
    n_tr = nt_b.nodes.new('ShaderNodeBsdfTransparent')
    n_em = nt_b.nodes.new('ShaderNodeEmission')
    n_em.inputs['Color'].default_value = (0.82, 0.91, 1.0, 1.0)

    # Soft facing falloff (smooth cone edges)
    n_lw = nt_b.nodes.new('ShaderNodeLayerWeight')
    n_lw.inputs['Blend'].default_value = 0.35
    n_inv = nt_b.nodes.new('ShaderNodeMath')
    n_inv.operation = 'SUBTRACT'
    n_inv.inputs[0].default_value = 1.0
    n_pw = nt_b.nodes.new('ShaderNodeMath')
    n_pw.operation = 'POWER'
    n_pw.inputs[1].default_value = 2.8

    # Vertical gradient (luminous near top spotlight, softly wraps down onto KERJA)
    n_tc = nt_b.nodes.new('ShaderNodeTexCoord')
    n_sep = nt_b.nodes.new('ShaderNodeSeparateXYZ')
    n_mr = nt_b.nodes.new('ShaderNodeMapRange')
    n_mr.clamp = True
    n_mr.inputs['From Min'].default_value = 0.0
    n_mr.inputs['From Max'].default_value = 1.0
    n_mr.inputs['To Min'].default_value = 0.05
    n_mr.inputs['To Max'].default_value = 0.95

    val_beam = nt_b.nodes.new('ShaderNodeValue')
    val_beam.name = 'VolBeam_Amt'
    val_beam.outputs[0].default_value = 0.0

    m1 = nt_b.nodes.new('ShaderNodeMath'); m1.operation = 'MULTIPLY'
    m2 = nt_b.nodes.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'

    nt_b.links.new(n_lw.outputs['Facing'], n_inv.inputs[1])
    nt_b.links.new(n_inv.outputs['Value'], n_pw.inputs[0])
    nt_b.links.new(n_tc.outputs['Generated'], n_sep.inputs['Vector'])
    nt_b.links.new(n_sep.outputs['Z'], n_mr.inputs['Value'])
    nt_b.links.new(n_pw.outputs['Value'], m1.inputs[0])
    nt_b.links.new(n_mr.outputs['Result'], m1.inputs[1])
    nt_b.links.new(m1.outputs['Value'], m2.inputs[0])
    nt_b.links.new(val_beam.outputs[0], m2.inputs[1])
    nt_b.links.new(m2.outputs['Value'], n_em.inputs['Strength'])
    nt_b.links.new(n_tr.outputs['BSDF'], n_add.inputs[0])
    nt_b.links.new(n_em.outputs['Emission'], n_add.inputs[1])
    nt_b.links.new(n_add.outputs['Shader'], n_out.inputs['Surface'])

    beam_obj = bpy.data.objects.new('S1_VolBeam', me_c)
    sc.collection.objects.link(beam_obj)
    beam_obj.data.materials.append(m_beam)
    beam_obj.location = KERJA_CENTER + B3_FWD * 0.35
    beam_obj.visible_shadow = False

    for f_h, hv in ((-2.0, True), (7.5, True), (8.0, False), (42.35, False), (42.65, True), (121.0, True)):
        beam_obj.hide_render = hv
        beam_obj.keyframe_insert('hide_render', frame=f_h)

    # Beam glows softly on KERJA lock -> dims cleanly during crimson silhouette -> SURGES crisp titanium focus on slash!
    for f_b, bv in (
        (-2.0, 0.0), (8.0, 0.0), (14.0, 0.085), (18.5, 0.032),
        (29.7, 0.030), (31.5, 0.145), (39.5, 0.130), (42.35, 0.0), (121.0, 0.0),
    ):
        val_beam.outputs[0].default_value = bv
        val_beam.outputs[0].keyframe_insert('default_value', frame=f_b)

    # ---- 3. DELICATE MICRO-BOKEH AMBIENT DUST MOTES AROUND KERJA (24 fine motes, NOT snow!) ----
    add_ambient_dust_motes(
        sc, 'S1_Focus', KERJA_CENTER + Vector((0.0, 0.0, 1.55)),
        span_xyz=(6.0, 4.8, 2.8), count=24, f_vis_start=5.0, f_vis_end=42.35,
        color_rgb=(0.90, 0.94, 1.0), emit_str=0.85, radius_range=(0.004, 0.0095),
        drift_vec=(0.14, 0.0, 0.36), seed=301, basis_right=B3_RIGHT, basis_fwd=B3_FWD,
    )


def tint_halo_mat(mat, mid_rgb, peak_rgb, emit_rgb=None):
    """Tint a radial gallery/skylight halo material in-place preserving its Emission Strength animation."""
    if not mat or not mat.node_tree:
        return
    nt = mat.node_tree
    for n in nt.nodes:
        if n.type == 'VALTORGB':
            els = n.color_ramp.elements
            if len(els) >= 3:
                els[1].color = (*mid_rgb, 1.0)
                els[-1].color = (*peak_rgb, 1.0)
            elif len(els) == 2:
                els[-1].color = (*peak_rgb, 1.0)
        elif n.type == 'BSDF_PRINCIPLED' and emit_rgb is not None:
            if not n.inputs['Emission Color'].is_linked:
                n.inputs['Emission Color'].default_value = (*emit_rgb, 1.0)


# ==============================================================================
# PROCEDURAL LUXURY PBR SHADER LIBRARY (AgX High Contrast Calibrated)
# ==============================================================================
def _new_pbr(name):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    return m, nt, bsdf


def build_pbr_palette():
    """Create the complete Monte-Carlo x Pleix x Celine x Virgil Abloh procedural PBR shader palette."""
    P = {}

    # 1. Brushed 24K Champagne Gold (pale refined champagne-brass, NEVER harsh orange!)
    m, nt, b = _new_pbr('PBR_Gold24K')
    b.inputs['Base Color'].default_value = (0.86, 0.68, 0.34, 1.0)
    b.inputs['Metallic'].default_value = 0.96
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (4.0, 26.0, 4.0)
    ns = nt.nodes.new('ShaderNodeTexNoise')
    ns.inputs['Scale'].default_value = 18.0
    ns.inputs['Detail'].default_value = 6.0
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.25
    mr.inputs['From Max'].default_value = 0.75
    mr.inputs['To Min'].default_value = 0.19
    mr.inputs['To Max'].default_value = 0.28
    bmp = nt.nodes.new('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.03
    bmp.inputs['Distance'].default_value = 0.015
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], ns.inputs['Vector'])
    nt.links.new(ns.outputs['Fac'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], b.inputs['Roughness'])
    nt.links.new(ns.outputs['Fac'], bmp.inputs['Height'])
    nt.links.new(bmp.outputs['Normal'], b.inputs['Normal'])
    P['GOLD'] = m

    # 2. Monte-Carlo Deep Emerald Velvet Felt (aristocratic dark racing-emerald, NEVER Kermit!)
    m, nt, b = _new_pbr('PBR_EmeraldVelvet')
    b.inputs['Roughness'].default_value = 0.94
    if 'Specular IOR Level' in b.inputs:
        b.inputs['Specular IOR Level'].default_value = 0.06
    if 'Sheen Weight' in b.inputs:
        b.inputs['Sheen Weight'].default_value = 0.45
        b.inputs['Sheen Roughness'].default_value = 0.55
        if 'Sheen Tint' in b.inputs:
            try:
                b.inputs['Sheen Tint'].default_value = (0.32, 0.68, 0.48, 1.0)
            except TypeError:
                pass
    tc = nt.nodes.new('ShaderNodeTexCoord')
    ns_col = nt.nodes.new('ShaderNodeTexNoise')
    ns_col.inputs['Scale'].default_value = 2.8
    ns_col.inputs['Detail'].default_value = 5.0
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[0].color = (0.0055, 0.035, 0.022, 1.0)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = (0.011, 0.054, 0.034, 1.0)
    ns_b = nt.nodes.new('ShaderNodeTexNoise')
    ns_b.inputs['Scale'].default_value = 44.0
    ns_b.inputs['Detail'].default_value = 6.0
    bmp = nt.nodes.new('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.14
    bmp.inputs['Distance'].default_value = 0.02
    nt.links.new(tc.outputs['Object'], ns_col.inputs['Vector'])
    nt.links.new(ns_col.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(tc.outputs['Object'], ns_b.inputs['Vector'])
    nt.links.new(ns_b.outputs['Fac'], bmp.inputs['Height'])
    nt.links.new(bmp.outputs['Normal'], b.inputs['Normal'])
    P['FELT'] = m

    # 3. Smoked Espresso Walnut (Table Bolster Rail & Apron)
    m, nt, b = _new_pbr('PBR_SmokedWalnut')
    b.inputs['Roughness'].default_value = 0.30
    if 'Coat Weight' in b.inputs:
        b.inputs['Coat Weight'].default_value = 0.32
        b.inputs['Coat Roughness'].default_value = 0.16
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.4, 1.4, 9.5)
    wv = nt.nodes.new('ShaderNodeTexWave')
    wv.wave_type = 'RINGS'
    wv.rings_direction = 'Z'
    wv.inputs['Scale'].default_value = 2.6
    wv.inputs['Distortion'].default_value = 6.5
    wv.inputs['Detail'].default_value = 4.0
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.024, 0.012, 0.007, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.058, 0.029, 0.016, 1.0)
    bmp = nt.nodes.new('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.06
    bmp.inputs['Distance'].default_value = 0.02
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
    nt.links.new(wv.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(wv.outputs['Fac'], bmp.inputs['Height'])
    nt.links.new(bmp.outputs['Normal'], b.inputs['Normal'])
    P['WALNUT'] = m

    # 4. Casino Chips (Deep Oxblood-Crimson & Warm Bone-Ivory Ceramic)
    def simple_clay(nm, rgb, rough=0.45, coat=0.0, coat_r=0.18, spec_ior=None, metal=0.0, b_str=0.06, b_sc=10.0):
        mm, ntt, bb = _new_pbr(nm)
        bb.inputs['Base Color'].default_value = (*rgb, 1.0)
        bb.inputs['Roughness'].default_value = rough
        bb.inputs['Metallic'].default_value = metal
        if spec_ior is not None and 'Specular IOR Level' in bb.inputs:
            bb.inputs['Specular IOR Level'].default_value = spec_ior
        if coat > 0.0 and 'Coat Weight' in bb.inputs:
            bb.inputs['Coat Weight'].default_value = coat
            bb.inputs['Coat Roughness'].default_value = coat_r
        if b_str > 0.0:
            tcc = ntt.nodes.new('ShaderNodeTexCoord')
            nss = ntt.nodes.new('ShaderNodeTexNoise')
            nss.inputs['Scale'].default_value = b_sc
            nss.inputs['Detail'].default_value = 4.0
            bmpp = ntt.nodes.new('ShaderNodeBump')
            bmpp.inputs['Strength'].default_value = b_str
            bmpp.inputs['Distance'].default_value = 0.03
            ntt.links.new(tcc.outputs['Object'], nss.inputs['Vector'])
            ntt.links.new(nss.outputs['Fac'], bmpp.inputs['Height'])
            ntt.links.new(bmpp.outputs['Normal'], bb.inputs['Normal'])
        return mm

    P['CHIP_OXBLOOD'] = simple_clay('PBR_ChipOxblood', (0.28, 0.014, 0.022), rough=0.36, coat=0.22, b_str=0.05, b_sc=14.0)
    P['CHIP_IVORY'] = simple_clay('PBR_ChipIvory', (0.84, 0.79, 0.71), rough=0.38, coat=0.14, b_str=0.05, b_sc=14.0)
    P['CARD_BODY'] = simple_clay('PBR_CardObsidian', (0.015, 0.015, 0.018), rough=0.34, coat=0.25, coat_r=0.18, b_str=0.04, b_sc=14.0)
    P['OBSIDIAN_BLK'] = simple_clay('PBR_ObsidianSolid', (0.016, 0.016, 0.019), rough=0.38, coat=0.20, b_str=0.05, b_sc=10.0)
    P['WARM_IVORY'] = simple_clay('PBR_WarmIvory', (0.90, 0.86, 0.79), rough=0.40, coat=0.20, b_str=0.04, b_sc=8.0)

    # 5. Banknote Sage-Celadon & Deep Forest Ink (Part 1 UANG)
    P['SAGE_BANKNOTE'] = simple_clay('PBR_SageBanknote', (0.56, 0.64, 0.54), rough=0.56, coat=0.06, b_str=0.06, b_sc=26.0)
    P['FOREST_INK'] = simple_clay('PBR_ForestInk', (0.020, 0.048, 0.030), rough=0.52, coat=0.08, b_str=0.04, b_sc=18.0)

    # 6. Midnight Steel-Blue Vise & Cracked Concrete-Ivory (Part 1 Act II & Part 2 Stage A SUSAH)
    P['STEEL_SLATE'] = simple_clay('PBR_SteelSlate', (0.022, 0.032, 0.048), rough=0.50, coat=0.14, b_str=0.07, b_sc=9.0)
    P['STEEL_SLAB'] = simple_clay('PBR_SteelSlab', (0.030, 0.040, 0.058), rough=0.40, metal=0.24, coat=0.18, b_str=0.06, b_sc=10.0)
    P['STEEL_TRIM'] = simple_clay('PBR_SteelTrim', (0.075, 0.095, 0.128), rough=0.28, metal=0.48, coat=0.22, b_str=0.04, b_sc=14.0)
    P['CONCRETE_IVORY'] = simple_clay('PBR_ConcreteIvory', (0.78, 0.76, 0.73), rough=0.68, coat=0.0, b_str=0.10, b_sc=14.0)

    # 7. Charcoal-Bronze Gates (Part 2 PELUANG)
    P['BRONZE_GATE'] = simple_clay('PBR_BronzeGate', (0.032, 0.026, 0.022), rough=0.38, metal=0.28, coat=0.18, b_str=0.05, b_sc=10.0)
    P['BRONZE_DARK'] = simple_clay('PBR_BronzeDark', (0.18, 0.14, 0.09), rough=0.42, metal=0.72, b_str=0.04, b_sc=16.0)

    # 8. Nero Marquina Velvet Obsidian Marble Plinth (ultra-subtle luxury hairline veins, NEVER zebra stripes!)
    m, nt, b = _new_pbr('PBR_ObsidianMarble')
    b.inputs['Roughness'].default_value = 0.78
    if 'Specular IOR Level' in b.inputs:
        b.inputs['Specular IOR Level'].default_value = 0.06
    tc = nt.nodes.new('ShaderNodeTexCoord')
    wv = nt.nodes.new('ShaderNodeTexWave')
    wv.wave_type = 'BANDS'
    wv.bands_direction = 'DIAGONAL'
    wv.inputs['Scale'].default_value = 0.85
    wv.inputs['Distortion'].default_value = 14.0
    wv.inputs['Detail'].default_value = 8.0
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.90
    ramp.color_ramp.elements[0].color = (0.010, 0.011, 0.013, 1.0)
    ramp.color_ramp.elements[1].position = 0.985
    ramp.color_ramp.elements[1].color = (0.022, 0.020, 0.019, 1.0)
    ns_b = nt.nodes.new('ShaderNodeTexNoise')
    ns_b.inputs['Scale'].default_value = 18.0
    ns_b.inputs['Detail'].default_value = 4.0
    bmp = nt.nodes.new('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.05
    bmp.inputs['Distance'].default_value = 0.02
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
    nt.links.new(wv.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(tc.outputs['Object'], ns_b.inputs['Vector'])
    nt.links.new(ns_b.outputs['Fac'], bmp.inputs['Height'])
    nt.links.new(bmp.outputs['Normal'], b.inputs['Normal'])
    P['OBSIDIAN_MARBLE'] = m

    # 9. Satin Bone-Porcelain Coupe + Smoked Bordeaux Glass Bottle + Deep Jewel-Ruby Bordeaux Wine!
    P['BONE_PORCELAIN'] = simple_clay('PBR_BonePorcelain', (0.82, 0.78, 0.72), rough=0.28, coat=0.45, coat_r=0.12, b_str=0.02, b_sc=16.0)
    P['BORDEAUX_BOTTLE'] = simple_clay('PBR_BordeauxBottle', (0.010, 0.018, 0.012), rough=0.08, coat=1.0, coat_r=0.04, b_str=0.02, b_sc=12.0)
    P['TEASE_GLASS'] = simple_clay('PBR_TeaseGlass', (0.036, 0.032, 0.030), rough=0.22, coat=0.65, coat_r=0.12, b_str=0.02, b_sc=12.0)

    # Ruby-Burgundy Bordeaux Wine (Deep mirror-gloss crimson, zero pink shift under AgX!)
    m, nt, b = _new_pbr('PBR_RubyWine')
    b.inputs['Base Color'].default_value = (0.11, 0.002, 0.006, 1.0)
    b.inputs['Roughness'].default_value = 0.03
    if 'Coat Weight' in b.inputs:
        b.inputs['Coat Weight'].default_value = 1.0
        b.inputs['Coat Roughness'].default_value = 0.02
    if 'Specular IOR Level' in b.inputs:
        b.inputs['Specular IOR Level'].default_value = 0.90
    lw = nt.nodes.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.35
    mr_e = nt.nodes.new('ShaderNodeMapRange')
    mr_e.inputs['From Min'].default_value = 0.25
    mr_e.inputs['From Max'].default_value = 0.95
    mr_e.inputs['To Min'].default_value = 0.015
    mr_e.inputs['To Max'].default_value = 0.09
    b.inputs['Emission Color'].default_value = (0.28, 0.003, 0.009, 1.0)
    nt.links.new(lw.outputs['Facing'], mr_e.inputs['Value'])
    nt.links.new(mr_e.outputs['Result'], b.inputs['Emission Strength'])
    P['WINE_RUBY'] = m

    # 10. Brushed Titanium-Ivory (Part 3 KERJA) & Deep Virgil Abloh Safety-Red (Zero coral-pink under AgX!)
    P['TITANIUM_IVORY'] = simple_clay('PBR_TitaniumIvory', (0.86, 0.86, 0.85), rough=0.38, metal=0.14, coat=0.18, b_str=0.05, b_sc=16.0)
    P['SAFETY_RED'] = simple_clay('PBR_SafetyRed', (0.56, 0.010, 0.012), rough=0.32, coat=0.22, coat_r=0.18, b_str=0.03, b_sc=18.0)
    P['SAFETY_RED_RIB'] = simple_clay('PBR_SafetyRedRib', (0.30, 0.006, 0.008), rough=0.42, coat=0.15, b_str=0.03, b_sc=18.0)

    # 11. Honed Warm Carrara / Travertine Architectural Stone (Part 4B MAKASIH TUHAN Monolith & Part 3 ONE)
    m, nt, b = _new_pbr('PBR_Travertine')
    b.inputs['Roughness'].default_value = 0.56
    if 'Specular IOR Level' in b.inputs:
        b.inputs['Specular IOR Level'].default_value = 0.08
    if 'Coat Weight' in b.inputs:
        b.inputs['Coat Weight'].default_value = 0.12
        b.inputs['Coat Roughness'].default_value = 0.34
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (0.55, 0.55, 2.8)
    wv = nt.nodes.new('ShaderNodeTexWave')
    wv.wave_type = 'BANDS'
    wv.bands_direction = 'Z'
    wv.inputs['Scale'].default_value = 2.4
    wv.inputs['Distortion'].default_value = 5.5
    wv.inputs['Detail'].default_value = 5.0
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.20
    ramp.color_ramp.elements[0].color = (0.63, 0.60, 0.54, 1.0)
    e_m = ramp.color_ramp.elements.new(0.55)
    e_m.color = (0.76, 0.73, 0.67, 1.0)
    ramp.color_ramp.elements[-1].position = 0.90
    ramp.color_ramp.elements[-1].color = (0.83, 0.80, 0.75, 1.0)
    ns_p = nt.nodes.new('ShaderNodeTexNoise')
    ns_p.inputs['Scale'].default_value = 24.0
    ns_p.inputs['Detail'].default_value = 6.0
    bmp = nt.nodes.new('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.075
    bmp.inputs['Distance'].default_value = 0.025
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])
    nt.links.new(wv.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    nt.links.new(tc.outputs['Object'], ns_p.inputs['Vector'])
    nt.links.new(ns_p.outputs['Fac'], bmp.inputs['Height'])
    nt.links.new(bmp.outputs['Normal'], b.inputs['Normal'])
    P['TRAVERTINE'] = m

    P['STONE_CARVE_BLK'] = simple_clay('PBR_StoneCarveBronzeBlk', (0.014, 0.012, 0.011), rough=0.88, spec_ior=0.02, b_str=0.04, b_sc=20.0)
    P['TAG_JET_BLK'] = simple_clay('PBR_TagJetBlack', (0.010, 0.010, 0.012), rough=0.82, spec_ior=0.03, b_str=0.04, b_sc=22.0)
    P['TAG_IVORY_INK'] = simple_clay('PBR_TagIvoryInk', (0.90, 0.88, 0.84), rough=0.56, spec_ior=0.08, b_str=0.02, b_sc=16.0)

    return P


def _upgrade_hero_cards(P):
    """Apply consistent Jet Satin-Obsidian + Brushed 24K Champagne Gold trim to EVERY hero playing card."""
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        nm = o.name
        if 'Card_' in nm or 'HeroCard' in nm or 'LeanCard' in nm or 'WedgedCard' in nm or 'SurvivorCard' in nm or 'WipeCard' in nm:
            if nm.endswith('_Body'):
                set_obj_mat(o, P['CARD_BODY'])
            elif nm.endswith(('_Border', '_DiamondRim', '_Pip0', '_Pip1')):
                set_obj_mat(o, P['GOLD'])


def _upgrade_poker_chips(P, prefixes):
    """Upgrade poker chip stacks into Oxblood-Crimson & Warm Bone-Ivory ceramic with Brushed 24K Gold trim."""
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        nm = o.name
        if not any(nm.startswith(pref) for pref in prefixes):
            continue
        cur_m = o.data.materials[0].name if o.data.materials else ''
        if nm.endswith('_body'):
            if 'Black' in cur_m:
                set_obj_mat(o, P['CHIP_OXBLOOD'])
            else:
                set_obj_mat(o, P['CHIP_IVORY'])
        elif nm.endswith('_ring') or '_n' in nm:
            if 'Black' in cur_m:
                set_obj_mat(o, P['GOLD'])
            else:
                set_obj_mat(o, P['GOLD'])


# ==============================================================================
# PART-SPECIFIC LUXURY PBR LOOKDEV UPGRADERS (EXACT COLOR BIBLE COMPLIANCE!)
# ==============================================================================
def apply_color_part1(sc):
    P = build_pbr_palette()
    set_world_day_color(sc, day_rgb=(1.58, 1.54, 1.46))

    # Lights: warm golden-hour key + cool sky fill (Act I) | cold 6500K steel-blue vs blazing 2900K amber-gold slit (Act II)!
    if 'Sun_Act1' in bpy.data.lights:
        bpy.data.lights['Sun_Act1'].color = (1.0, 0.955, 0.89)
    if 'Rim_Act1' in bpy.data.lights:
        bpy.data.lights['Rim_Act1'].color = (0.88, 0.94, 1.0)
    if 'Spot_Act2' in bpy.data.lights:
        sp2 = bpy.data.lights['Spot_Act2']
        sp2.color = (0.74, 0.86, 1.0)
        # Soften post-card-wipe awakening (orig f64.65..67.5) so Act II never slams into a dead-black frame!
        if sp2.animation_data and sp2.animation_data.action:
            for fc in iter_action_fcurves(sp2.animation_data.action):
                if fc.data_path == 'energy':
                    for kp in fc.keyframe_points:
                        if 64.6 <= kp.co.x <= 68.2:
                            nv = max(kp.co.y, 780.0 + (kp.co.x - 64.6) * 280.0)
                            kp.co.y = nv
                            kp.handle_left.y = nv
                            kp.handle_right.y = nv
                    fc.update()
    if 'Area_SlabRim' in bpy.data.lights:
        bpy.data.lights['Area_SlabRim'].color = (0.66, 0.82, 1.0)
        bpy.data.lights['Area_SlabRim'].energy = 420.0
    if 'Area_Slit' in bpy.data.lights:
        bpy.data.lights['Area_Slit'].color = (1.0, 0.56, 0.14)
    if 'Glow_Slit' in bpy.data.materials:
        b = next(n for n in bpy.data.materials['Glow_Slit'].node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Emission Color'].default_value = (1.0, 0.62, 0.18, 1.0)
    if 'Glow_Seam' in bpy.data.materials:
        b = next(n for n in bpy.data.materials['Glow_Seam'].node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Emission Color'].default_value = (0.68, 0.84, 1.0, 1.0)

    # RevealUV scripts (subtle self-emission lift + tilt/stretch on flat scripts for crisp readability!)
    update_reveal_mat(bpy.data.materials.get('Rev_Aku'), (0.95, 0.92, 0.84), rough=0.44, emit=0.06)
    update_reveal_mat(bpy.data.materials.get('Rev_Tapi'), (0.97, 0.94, 0.86), rough=0.44, emit=0.10)
    update_reveal_mat(bpy.data.materials.get('Rev_Dulu'), (0.90, 0.94, 1.00), rough=0.42, emit=0.14)

    if 'Word_tapi' in bpy.data.objects:
        bpy.data.objects['Word_tapi'].scale.z *= 1.35
    dulu_obj = bpy.data.objects.get('Word_dulu')
    upgrade_flat_script(dulu_obj, pitch_deg=16.0, scale_x=1.02, scale_y=1.18, scale_z=1.35, dz=0.045)
    # Hide 'dulu hidup' cleanly once camera pushes past into SUSAH clamp (orig f93) so zero white tips peek at bottom edge!
    if dulu_obj is not None:
        dulu_obj.hide_render = True
        dulu_obj.keyframe_insert('hide_render', frame=93.0)
        dulu_obj.hide_render = True
        dulu_obj.keyframe_insert('hide_render', frame=122.0)

    # Act II subtle ambient floating bokeh dust motes inside cold spotlight & amber slit!
    add_ambient_dust_motes(
        sc, 'P1_Act2', Vector((0.0, -52.0, 1.45)),
        span_xyz=(6.2, 7.5, 2.8), count=20, f_vis_start=64.65, f_vis_end=121.0,
        color_rgb=(0.82, 0.90, 1.0), emit_str=0.80, radius_range=(0.004, 0.009),
        drift_vec=(0.12, 0.10, 0.30), seed=101,
    )

    _upgrade_hero_cards(P)
    _upgrade_poker_chips(P, ('FG_Pillar_', 'Accent_Chips_'))

    # @taste-critic #42 tweak: tighten Act I DoF (fstop >= 2.2) so TARUHAN & aku read razor-crisp (Act II untouched!)
    cam = sc.camera
    if cam is not None:
        cam_fc_found = False
        if cam.data.animation_data and cam.data.animation_data.action:
            for fc in iter_action_fcurves(cam.data.animation_data.action):
                if fc.data_path == 'dof.aperture_fstop':
                    cam_fc_found = True
                    for kp in fc.keyframe_points:
                        if kp.co.x < 64.0:
                            boost = max(kp.co.y, 2.2) - kp.co.y
                            kp.co.y += boost
                            kp.handle_left.y += boost
                            kp.handle_right.y += boost
                    fc.update()
        if not cam_fc_found:
            cam.data.dof.aperture_fstop = max(cam.data.dof.aperture_fstop, 2.2)

    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        nm = o.name
        if nm == 'Table_Felt':
            set_obj_mat(o, P['FELT'])
        elif nm in ('Table_Bolster', 'Table_Apron'):
            set_obj_mat(o, P['WALNUT'])
        elif nm in ('Line_Inner', 'Line_Outer', 'Line_RailTrim', 'Bet_Circle_UANG', 'Bet_Circle_Inner') or nm.startswith('Tick_'):
            set_obj_mat(o, P['GOLD'])
        elif nm == 'HeroChip_White_body':
            set_obj_mat(o, P['CHIP_IVORY'])
        elif nm.startswith('HeroChip_White_') or nm == 'HeroChip_Diamond':
            set_obj_mat(o, P['GOLD'])
        elif nm.startswith('TAR_'):
            if nm.endswith('_rim'):
                set_obj_mat(o, P['GOLD'])
            else:
                set_obj_mat(o, P['OBSIDIAN_BLK'])
        elif nm.startswith('UANG_'):
            if nm.endswith('_bk'):
                set_obj_mat(o, P['FOREST_INK'])
            elif nm.endswith('_in'):
                set_obj_mat(o, P['FOREST_INK'])
            elif nm.endswith('_inw'):
                set_obj_mat(o, P['SAGE_BANKNOTE'])
            else:
                set_obj_mat(o, P['SAGE_BANKNOTE'])
        elif nm.startswith('SUSAH_'):
            set_obj_mat(o, P['CONCRETE_IVORY'])
        elif nm.startswith('Slate_') and nm != 'Slate_SeamGlow':
            set_obj_mat(o, P['STEEL_SLATE'])
        elif nm.startswith('Vise_'):
            set_obj_mat(o, P['STEEL_TRIM'] if 'Trim' in nm else P['STEEL_SLAB'])


def apply_color_part2(sc):
    P = build_pbr_palette()
    set_world_day_color(sc, day_rgb=(1.58, 1.54, 1.46))

    # Stage A lights (1:1 pixel match to Part 1 Act II!)
    if 'Spot_A' in bpy.data.lights:
        bpy.data.lights['Spot_A'].color = (0.74, 0.86, 1.0)
    if 'Area_SlabRim_A' in bpy.data.lights:
        bpy.data.lights['Area_SlabRim_A'].color = (0.66, 0.82, 1.0)
    if 'Area_Slit_A' in bpy.data.lights:
        bpy.data.lights['Area_Slit_A'].color = (1.0, 0.56, 0.14)
    if 'Glow_Slit' in bpy.data.materials:
        b = next(n for n in bpy.data.materials['Glow_Slit'].node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Emission Color'].default_value = (1.0, 0.62, 0.18, 1.0)
    if 'Glow_Seam' in bpy.data.materials:
        b = next(n for n in bpy.data.materials['Glow_Seam'].node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Emission Color'].default_value = (0.68, 0.84, 1.0, 1.0)

    # Stage B sunlit museum gallery lights
    if 'Sun_B' in bpy.data.lights:
        bpy.data.lights['Sun_B'].color = (1.0, 0.955, 0.89)
    if 'Rim_B' in bpy.data.lights:
        bpy.data.lights['Rim_B'].color = (0.88, 0.94, 1.0)

    # Stage C luxury champagne-amber club lighting + jewel-ruby wine pour!
    if 'Spot_C' in bpy.data.lights:
        bpy.data.lights['Spot_C'].color = (1.0, 0.96, 0.90)
    if 'Rim_C_L' in bpy.data.lights:
        bpy.data.lights['Rim_C_L'].color = (1.0, 0.86, 0.68)
    if 'Rim_C_R' in bpy.data.lights:
        bpy.data.lights['Rim_C_R'].color = (1.0, 0.82, 0.64)
    if 'Fill_C' in bpy.data.lights:
        bpy.data.lights['Fill_C'].color = (1.0, 0.95, 0.88)

    tint_halo_mat(bpy.data.materials.get('Mat_GalleryHalo'), mid_rgb=(0.20, 0.14, 0.08), peak_rgb=(0.95, 0.78, 0.52))

    # Upgrade Mat_PourLiquid IN-PLACE to deep mirror-gloss ruby Bordeaux wine (zero pink shift!)
    mp_liq = bpy.data.materials.get('Mat_PourLiquid')
    if mp_liq and mp_liq.node_tree:
        nt = mp_liq.node_tree
        b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if b:
            b.inputs['Base Color'].default_value = (0.11, 0.002, 0.006, 1.0)
            b.inputs['Roughness'].default_value = 0.03
            if 'Coat Weight' in b.inputs:
                b.inputs['Coat Weight'].default_value = 1.0
                b.inputs['Coat Roughness'].default_value = 0.02
            lw = nt.nodes.new('ShaderNodeLayerWeight')
            lw.inputs['Blend'].default_value = 0.35
            mr_e = nt.nodes.new('ShaderNodeMapRange')
            mr_e.inputs['From Min'].default_value = 0.25
            mr_e.inputs['From Max'].default_value = 0.95
            mr_e.inputs['To Min'].default_value = 0.02
            mr_e.inputs['To Max'].default_value = 0.10
            b.inputs['Emission Color'].default_value = (0.30, 0.003, 0.009, 1.0)
            nt.links.new(lw.outputs['Facing'], mr_e.inputs['Value'])
            nt.links.new(mr_e.outputs['Result'], b.inputs['Emission Strength'])
        if hasattr(mp_liq, 'surface_render_method'):
            mp_liq.surface_render_method = 'DITHERED'

    update_reveal_mat(bpy.data.materials.get('Rev_Kejar'), (0.96, 0.93, 0.85), rough=0.44, emit=0.11)
    update_reveal_mat(bpy.data.materials.get('Rev_Sekarang'), (0.96, 0.93, 0.85), rough=0.44, emit=0.11)
    update_reveal_mat(bpy.data.materials.get('Rev_Ambil'), (0.96, 0.93, 0.85), rough=0.44, emit=0.11)

    # Readability upgrade on low-angle flat floor scripts (C_Word_ambil matches Part 3 S1_Word_ambil 1:1!)
    upgrade_flat_script(bpy.data.objects.get('B_Word_kejar'), pitch_deg=28.0, scale_x=1.06, scale_y=1.30, scale_z=1.35, dz=0.080)
    upgrade_flat_script(bpy.data.objects.get('C_Word_sekarang'), pitch_deg=24.0, scale_x=1.04, scale_y=1.25, scale_z=1.35, dz=0.070)
    upgrade_flat_script(bpy.data.objects.get('C_Word_ambil'), pitch_deg=22.0, scale_x=1.03, scale_y=1.24, scale_z=1.35, dz=0.070)

    # ---- V3 SILKY SMOOTH STAGE B ('kejar semua PELUANG') FLOW UPGRADE! ----
    # 1. Remove cramped first gate (B_Gate0) so emerging from the amber slit opens immediately into an airy gallery!
    for side_s in ('L', 'R'):
        g0 = bpy.data.objects.get(f'B_Gate0_{side_s}')
        if g0 is not None:
            for o_h in [g0] + list(g0.children_recursive):
                o_h.hide_render = True
                if o_h.animation_data and o_h.animation_data.action:
                    for fc in iter_action_fcurves(o_h.animation_data.action):
                        if 'hide_render' in fc.data_path:
                            for kp in fc.keyframe_points:
                                kp.co.y = 1.0
                            fc.update()
                o_h.keyframe_insert('hide_render', frame=-2.0)
                o_h.keyframe_insert('hide_render', frame=121.0)

    # 2. Part remaining two bronze portal gates (B_Gate1 & B_Gate2) 4.0f earlier & +0.75m wider -> effortless grand reveal!
    for g_idx in (1, 2):
        for side_s, sign in (('L', -1.0), ('R', +1.0)):
            g_obj = bpy.data.objects.get(f'B_Gate{g_idx}_{side_s}')
            if g_obj and g_obj.animation_data and g_obj.animation_data.action:
                for fc in iter_action_fcurves(g_obj.animation_data.action):
                    if fc.data_path == 'location' and fc.array_index == 0:
                        for kp in fc.keyframe_points:
                            if kp.co.x >= 9.65:
                                kp.co.x = max(9.65, kp.co.x - 4.0)
                            kp.co.y += sign * 0.75
                            kp.handle_left.y += sign * 0.75
                            kp.handle_right.y += sign * 0.75
                        fc.update()

    # 3. Bring PELUANG rise 4.2f earlier & 'kejar semua' reveal 2.2f earlier so both bloom gracefully during the glide!
    for o in bpy.data.objects:
        if o.name.startswith('B_PEL_') and o.animation_data and o.animation_data.action:
            for fc in iter_action_fcurves(o.animation_data.action):
                if fc.data_path == 'location':
                    for kp in fc.keyframe_points:
                        if 10.0 <= kp.co.x <= 32.0:
                            kp.co.x = max(9.8, kp.co.x - 4.2)
                    fc.update()
    rev_kejar = bpy.data.materials.get('Rev_Kejar')
    if rev_kejar and rev_kejar.node_tree and rev_kejar.node_tree.animation_data and rev_kejar.node_tree.animation_data.action:
        for fc in iter_action_fcurves(rev_kejar.node_tree.animation_data.action):
            for kp in fc.keyframe_points:
                if 10.0 <= kp.co.x <= 26.0:
                    kp.co.x = max(9.7, kp.co.x - 2.2)
            fc.update()

    # 4. De-jitter Stage B camera (orig f10.5..35.0): eliminate hectic left-right weave & smooth crane glide!
    cam = sc.camera
    if cam and cam.animation_data and cam.animation_data.action:
        for fc in iter_action_fcurves(cam.animation_data.action):
            if fc.data_path == 'location' and fc.array_index == 0:
                # Dampen lateral X weave by 88% inside Stage B corridor
                for kp in fc.keyframe_points:
                    if 10.2 <= kp.co.x <= 35.5:
                        kp.co.y *= 0.12
                        kp.handle_left.y *= 0.12
                        kp.handle_right.y *= 0.12
                fc.update()
            elif fc.data_path == 'location' and fc.array_index in (1, 2):
                # 5-point Gaussian temporal smoothing on Y/Z crane motion inside f11..34 (leaves cuts untouched!)
                pts = [kp for kp in fc.keyframe_points if 10.5 <= kp.co.x <= 34.5]
                if len(pts) >= 7:
                    ys = [kp.co.y for kp in pts]
                    sm = list(ys)
                    for i in range(2, len(ys) - 2):
                        sm[i] = 0.10 * ys[i - 2] + 0.22 * ys[i - 1] + 0.36 * ys[i] + 0.22 * ys[i + 1] + 0.10 * ys[i + 2]
                    for kp, ny in zip(pts, sm):
                        dy = ny - kp.co.y
                        kp.co.y = ny
                        kp.handle_left.y += dy
                        kp.handle_right.y += dy
                    fc.update()
        # Smoothly reduce aggressive Dutch roll oscillations in Stage B (f10.5..24.5) while preserving exact orientation continuity!
        q_fcs = [fc for fc in iter_action_fcurves(cam.animation_data.action) if fc.data_path == 'rotation_quaternion']
        if len(q_fcs) == 4:
            q_fcs.sort(key=lambda c: c.array_index)
            # Sample keys strictly inside f11..24 and apply 5-point smooth across quaternion components
            idxs = [i for i, kp in enumerate(q_fcs[0].keyframe_points) if 10.5 <= kp.co.x <= 25.0]
            if len(idxs) >= 7:
                qs = [Quaternion((q_fcs[0].keyframe_points[i].co.y, q_fcs[1].keyframe_points[i].co.y,
                                  q_fcs[2].keyframe_points[i].co.y, q_fcs[3].keyframe_points[i].co.y)).normalized() for i in idxs]
                # Blend 55% toward the calm level-horizon target orientation at f24
                q_calm = qs[-1]
                for pass_i in range(2):
                    nq = list(qs)
                    for k in range(2, len(qs) - 2):
                        q_avg = qs[k - 1].slerp(qs[k + 1], 0.5).slerp(qs[k], 0.45)
                        # Gently calm Dutch banking while keeping exact pitch/yaw glide
                        w_calm = 0.45 * math.sin(math.pi * (k / max(1, len(qs) - 1)))
                        nq[k] = q_avg.slerp(q_calm, w_calm * 0.22).normalized()
                    qs = nq
                for idx_k, qv in zip(idxs, qs):
                    for ci in range(4):
                        kp = q_fcs[ci].keyframe_points[idx_k]
                        kp.co.y = qv[ci]
                        kp.handle_left_type = 'AUTO_CLAMPED'
                        kp.handle_right_type = 'AUTO_CLAMPED'
                for fc in q_fcs:
                    fc.update()

    # 5. Add delicate atmospheric floating dust motes in Stage B (around PELUANG) & Stage C (champagne wine club)!
    add_ambient_dust_motes(
        sc, 'P2_StageB', Vector((0.0, 21.0, 1.45)),
        span_xyz=(5.4, 11.0, 2.4), count=18, f_vis_start=12.0, f_vis_end=43.35,
        color_rgb=(0.95, 0.84, 0.58), emit_str=0.65, radius_range=(0.004, 0.009),
        drift_vec=(0.12, -0.25, 0.24), seed=201,
    )
    add_ambient_dust_motes(
        sc, 'P2_StageC', Vector((0.0, 90.0, 1.65)),
        span_xyz=(6.5, 5.5, 2.8), count=20, f_vis_start=45.0, f_vis_end=121.0,
        color_rgb=(1.0, 0.90, 0.72), emit_str=0.75, radius_range=(0.004, 0.009),
        drift_vec=(0.12, 0.08, 0.32), seed=202,
    )

    _upgrade_hero_cards(P)

    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        nm = o.name
        # Stage A (exact Part 1 Act II match!)
        if nm.startswith('A_SUSAH_'):
            set_obj_mat(o, P['CONCRETE_IVORY'])
        elif nm.startswith('A_Slate_') and nm != 'A_Slate_SeamGlow':
            set_obj_mat(o, P['STEEL_SLATE'])
        elif nm.startswith('A_Vise_'):
            set_obj_mat(o, P['STEEL_TRIM'] if 'Trim' in nm else P['STEEL_SLAB'])
        # Stage B (PELUANG)
        elif nm in ('B_Runway', 'B_ChipPad'):
            set_obj_mat(o, P['OBSIDIAN_MARBLE'])
        elif nm in ('B_Line_L', 'B_Line_R', 'B_ChipRingOuter'):
            set_obj_mat(o, P['GOLD'])
        elif nm == 'B_CenterLine':
            set_obj_mat(o, P['BRONZE_DARK'])
        elif nm.startswith('B_G'):
            set_obj_mat(o, P['GOLD'] if nm.endswith(('LT', 'RT')) else P['BRONZE_GATE'])
        elif nm.startswith('B_PEL_'):
            if nm.endswith('_in'):
                set_obj_mat(o, P['GOLD'])
            elif nm.endswith('_rim'):
                set_obj_mat(o, P['CHIP_IVORY'])
            else:
                set_obj_mat(o, P['OBSIDIAN_BLK'])
        elif nm == 'B_SpinChip_body':
            set_obj_mat(o, P['CHIP_IVORY'])
        elif nm.startswith('B_SpinChip_'):
            set_obj_mat(o, P['GOLD'])
        # Stage C (MENANG & TUANG Ruby Wine Pour!)
        elif nm == 'C_Plinth':
            set_obj_mat(o, P['OBSIDIAN_MARBLE'])
        elif nm == 'C_PlinthRingOut':
            set_obj_mat(o, P['GOLD'])
        elif nm == 'C_PlinthRingMid':
            set_obj_mat(o, P['BRONZE_DARK'])
        elif nm == 'C_CoupeGlass':
            set_obj_mat(o, P['BONE_PORCELAIN'])
        elif nm == 'C_CoupeGlass_RimLine':
            set_obj_mat(o, P['GOLD'])
        elif nm.startswith(('C_Drop_', 'C_Ripple_', 'C_LiquidPool')):
            set_obj_mat(o, P['WINE_RUBY'])
        elif nm.startswith('C_TeaseGlass_'):
            set_obj_mat(o, P['TEASE_GLASS'])
        elif nm == 'C_WineBottle_Body':
            set_obj_mat(o, P['BORDEAUX_BOTTLE'])
        elif nm == 'C_WineBottle_Label':
            set_obj_mat(o, P['CHIP_IVORY'])
        elif nm == 'C_WineBottle_LabelLine':
            set_obj_mat(o, P['OBSIDIAN_BLK'])
        elif nm == 'C_WineBottle_NeckCollar':
            set_obj_mat(o, P['GOLD'])
        elif nm.startswith(('C_MEN_', 'C_TUA_')):
            set_obj_mat(o, P['OBSIDIAN_BLK'] if nm.endswith('_bk') else P['WARM_IVORY'])


def apply_color_part3(sc, add_kaya_puan=True):
    P = build_pbr_palette()
    set_world_day_color(sc, day_rgb=(1.58, 1.54, 1.46))

    # Stage 1 lights (1:1 Part 2 Stage C handoff -> crisp cool 5800K Found-Studio KERJA blade!)
    if 'Spot_1' in bpy.data.lights:
        bpy.data.lights['Spot_1'].color = (1.0, 0.96, 0.90)
    if 'Rim_1_L' in bpy.data.lights:
        bpy.data.lights['Rim_1_L'].color = (1.0, 0.86, 0.68)
    if 'Rim_1_R' in bpy.data.lights:
        bpy.data.lights['Rim_1_R'].color = (1.0, 0.82, 0.64)
    if 'Fill_1' in bpy.data.lights:
        bpy.data.lights['Fill_1'].color = (1.0, 0.95, 0.88)
    if 'Area_Blade1' in bpy.data.lights:
        bpy.data.lights['Area_Blade1'].color = (0.90, 0.95, 1.0)  # Cool 5800K Found-Studio titanium blade!

    # Stage 2 sunlit Monte-Carlo emerald felt lights
    if 'Sun_2' in bpy.data.lights:
        bpy.data.lights['Sun_2'].color = (1.0, 0.955, 0.89)
    if 'Rim_2' in bpy.data.lights:
        bpy.data.lights['Rim_2'].color = (0.88, 0.94, 1.0)

    # Stage 3 stark Nero Marquina arena + warm golden-rimmed ONE (exact Part 4B f0 handoff!)
    if 'Spot_3' in bpy.data.lights:
        bpy.data.lights['Spot_3'].color = (1.0, 0.97, 0.92)
    if 'Rim_3' in bpy.data.lights:
        bpy.data.lights['Rim_3'].color = (1.0, 0.88, 0.70)
    if 'Front_3' in bpy.data.lights:
        bpy.data.lights['Front_3'].color = (1.0, 0.96, 0.92)

    tint_halo_mat(bpy.data.materials.get('Mat_GalleryHalo'), mid_rgb=(0.20, 0.14, 0.08), peak_rgb=(0.95, 0.78, 0.52))

    # RevealUV upgrades IN-PLACE! (Higher contrast + subtle emission lift for low-angle legibility)
    update_reveal_mat(bpy.data.materials.get('Rev_Ambil'), (0.96, 0.93, 0.85), rough=0.44, emit=0.11)
    update_reveal_mat(bpy.data.materials.get('Rev_Fokus'), (0.96, 0.95, 0.93), rough=0.40, emit=0.14)
    update_reveal_mat(bpy.data.materials.get('Rev_Bukan'), (0.78, 0.80, 0.85), rough=0.46, emit=0.11)
    # SIGNATURE VIRGIL ABLOH SAFETY-RED STRIKE-THROUGH BAR!
    update_reveal_mat(bpy.data.materials.get('Rev_Strike'), (0.64, 0.012, 0.014), rough=0.30, coat=0.22, coat_rough=0.18, emit=0.22)
    update_reveal_mat(bpy.data.materials.get('Rev_Cuman'), (0.96, 0.93, 0.85), rough=0.44, emit=0.10)
    update_reveal_mat(bpy.data.materials.get('Rev_ImThe'), (0.96, 0.93, 0.85), rough=0.44, emit=0.08)
    update_reveal_mat(bpy.data.materials.get('Rev_Gaada'), (0.96, 0.93, 0.85), rough=0.44, emit=0.11)

    # Readability tilt/stretch on low-angle flat floor scripts (keep S3_Word_gaada flat for 1:1 Part 4B handoff!)
    # Clean editorial spacing between KERJA -> fokus ku -> bukan perempuan (zero letter kissing!)
    B3_ANG_3 = math.radians(38.0)
    B3_BACK_3 = Vector((math.sin(B3_ANG_3), -math.cos(B3_ANG_3), 0.0)).normalized()
    upgrade_flat_script(bpy.data.objects.get('S1_Word_ambil'), pitch_deg=22.0, scale_x=1.03, scale_y=1.24, scale_z=1.35, dz=0.070)
    s1_fokus = bpy.data.objects.get('S1_Word_fokus')
    upgrade_flat_script(s1_fokus, pitch_deg=18.0, scale_x=0.96, scale_y=1.10, scale_z=1.30, dz=0.042)
    if s1_fokus is not None:
        s1_fokus.location += B3_BACK_3 * 0.06
    s1_bukan = bpy.data.objects.get('S1_Word_bukan')
    upgrade_flat_script(s1_bukan, pitch_deg=20.0, scale_x=0.98, scale_y=1.14, scale_z=1.32, dz=0.046)
    if s1_bukan is not None:
        s1_bukan.location += B3_BACK_3 * 0.24
    upgrade_flat_script(bpy.data.objects.get('S2_Word_cuman'), pitch_deg=18.0, scale_x=1.03, scale_y=1.20, scale_z=1.35, dz=0.045)

    # Lift & match-tilt S1_StrikeBar so Safety-Red slash slices dead-center through the tilted 'bukan perempuan'!
    s1_strike = bpy.data.objects.get('S1_StrikeBar')
    if s1_strike is not None:
        s1_strike.rotation_euler = (math.radians(20.0), 0.0, s1_strike.rotation_euler.z)
        s1_strike.scale = (0.98, 1.25, 1.35)
        s1_strike.location += B3_BACK_3 * 0.24
        s1_strike.location.z += 0.078

    # PILIHAN 1 + FOCUS AMBIENCE: Gen-image crimson feminine silhouette + overhead volumetric beam + 42 bokeh dust motes!
    build_bokeh_feminine_silhouette_stage1(sc)

    # Stage 3 ('ONE') delicate ambient floating alabaster dust motes inside the stark obsidian spotlight cone!
    add_ambient_dust_motes(
        sc, 'P3_Stage3', Vector((0.0, 150.0, 1.65)),
        span_xyz=(7.2, 6.0, 3.2), count=22, f_vis_start=76.65, f_vis_end=121.0,
        color_rgb=(0.98, 0.92, 0.80), emit_str=0.75, radius_range=(0.004, 0.009),
        drift_vec=(0.10, 0.0, 0.35), seed=303,
    )

    _upgrade_hero_cards(P)
    _upgrade_poker_chips(P, ('S2_Chip_',))

    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        nm = o.name
        # Stage 1 (Part 2 handoff + KERJA)
        if nm in ('S1_Plinth', 'S3_Plinth'):
            set_obj_mat(o, P['OBSIDIAN_MARBLE'])
        elif nm in ('S1_PlinthRingOut', 'S3_RingOuter'):
            set_obj_mat(o, P['GOLD'])
        elif nm in ('S1_PlinthRingMid', 'S3_RingInner'):
            set_obj_mat(o, P['BRONZE_DARK'])
        elif nm == 'S1_CoupeFilled_Body':
            set_obj_mat(o, P['BONE_PORCELAIN'])
        elif nm == 'S1_CoupeFilled_RimLine':
            set_obj_mat(o, P['GOLD'])
        elif nm in ('S1_CoupeFilled_Pool', 'S1_CoupeFilled_Rip'):
            set_obj_mat(o, P['WINE_RUBY'])
        elif nm == 'S1_FlankStem_R_Body':
            set_obj_mat(o, P['TEASE_GLASS'])
        elif nm.startswith('S1_TUA_'):
            set_obj_mat(o, P['OBSIDIAN_BLK'] if nm.endswith('_bk') else P['WARM_IVORY'])
        elif nm.startswith('S1_KER_'):
            set_obj_mat(o, P['OBSIDIAN_BLK'] if nm.endswith('_bk') else P['TITANIUM_IVORY'])
        # Stage 2 (Monte-Carlo Emerald Felt + Obsidian & 24K Gold CUAN!)
        elif nm == 'S2_Table_Felt':
            set_obj_mat(o, P['FELT'])
        elif nm in ('S2_Table_Bolster', 'S2_Table_Apron'):
            set_obj_mat(o, P['WALNUT'])
        elif nm in ('S2_Line_Inner', 'S2_Line_Outer', 'S2_Line_RailTrim'):
            set_obj_mat(o, P['GOLD'])
        elif nm.startswith('S2_CUAN_'):
            if nm.endswith('_inw'):
                set_obj_mat(o, P['GOLD'])
            elif nm.endswith('_hl'):
                set_obj_mat(o, P['CHIP_IVORY'])
            else:
                set_obj_mat(o, P['OBSIDIAN_BLK'])
        # Stage 3 (Stark Obsidian Arena + Alabaster-Ivory ONE!)
        elif nm.startswith('S3_ONE_'):
            set_obj_mat(o, P['OBSIDIAN_BLK'] if nm.endswith('_bk') else P['WARM_IVORY'])

    # Add crisp warm-ivory "kaya Puan" on foreground-right emerald felt (Stage 2 only, zero overlap with cuman or CUAN!)
    if add_kaya_puan and 'S2_Word_kaya' not in bpy.data.objects:
        m_kaya, sock_kaya = TG.make_reveal_material('Rev_KayaPuan', base_val=0.96, rough=0.44, tint=(1.0, 0.96, 0.88), edge_soft=0.015)
        update_reveal_mat(m_kaya, (0.96, 0.93, 0.85), rough=0.44, emit=0.10)
        kaya = TG.build_brush_word(
            'S2_Word_kaya', 'kaya Puan', width=2.25, thickness=0.140, mat=m_kaya,
            flat=True, flatten=0.18, reveal_mode='stroke', slant=0.11, wobble=0.035
        )
        # ARC_C = (0, -8.5); cuman sits at arc_pt(7.85, -15.5, 0.016) -> kaya Puan nudged ~0.2m left & ~0.13m forward
        # (@taste-critic #42) so the gliding obsidian/gold card never kisses the 'n'!
        phi_k = math.radians(0.8)
        kaya.location = Vector((0.0 + 7.84 * math.sin(phi_k), -8.5 + 7.84 * math.cos(phi_k), 0.016))
        kaya.rotation_euler = (0.0, 0.0, math.radians(-10.0))
        upgrade_flat_script(kaya, pitch_deg=18.0, scale_x=1.02, scale_y=1.18, scale_z=1.35, dz=0.045)
        # Match Stage 2 sparse visibility isolation (visible ONLY in Stage 2: 42.65..76.35)
        for f_h, hv in ((-2.0, True), (42.35, True), (42.65, False), (76.35, False), (76.65, True), (121.0, True)):
            kaya.hide_render = hv
            kaya.keyframe_insert('hide_render', frame=f_h)
        # Reveal cleanly during second half of Beat 2 (orig f58..f68 -> remaps cleanly to 161.46s..163.44s!)
        for f_r, rv in ((42.65, -0.02), (57.0, -0.02), (66.0, 1.05), (76.35, 1.05)):
            sock_kaya.default_value = rv
            sock_kaya.keyframe_insert('default_value', frame=f_r)


def apply_color_part4b(sc):
    P = build_pbr_palette()
    set_world_day_color(sc, day_rgb=(1.58, 1.54, 1.46))

    # Lights: 1:1 Part 3 Stage 3 handoff -> warm golden-alabaster cathedral monolith -> crisp rim on Safety-Red zip-tie & jet-black tag!
    if 'Spot_Main' in bpy.data.lights:
        bpy.data.lights['Spot_Main'].color = (1.0, 0.97, 0.92)
    if 'Rim_Main' in bpy.data.lights:
        bpy.data.lights['Rim_Main'].color = (1.0, 0.88, 0.70)
    if 'Front_Main' in bpy.data.lights:
        bpy.data.lights['Front_Main'].color = (1.0, 0.96, 0.92)
    if 'Tag_EdgeRim' in bpy.data.lights:
        bpy.data.lights['Tag_EdgeRim'].color = (1.0, 0.96, 0.90)
    if 'Tag_FrontKey' in bpy.data.lights:
        bpy.data.lights['Tag_FrontKey'].color = (1.0, 0.98, 0.95)

    # Warm golden-alabaster cathedral skylight column behind Travertine monolith!
    tint_halo_mat(
        bpy.data.materials.get('Mat_SkylightHalo'),
        mid_rgb=(0.30, 0.25, 0.18),
        peak_rgb=(0.98, 0.88, 0.72),
        emit_rgb=(1.0, 0.91, 0.76),
    )

    # RevealUV upgrades IN-PLACE!
    update_reveal_mat(bpy.data.materials.get('Rev_ImThe'), (0.94, 0.90, 0.82), rough=0.44)
    update_reveal_mat(bpy.data.materials.get('Rev_Gaada'), (0.94, 0.90, 0.82), rough=0.44)
    update_reveal_mat(bpy.data.materials.get('Rev_Sekarang'), (0.94, 0.90, 0.82), rough=0.44)
    update_reveal_mat(bpy.data.materials.get('Rev_Udah'), (0.94, 0.90, 0.82), rough=0.44)
    # ICONIC VIRGIL ABLOH SAFETY-RED OFF-WHITE ZIP-TIE LOOP (deep crimson-red, zero coral-pink shift under AgX!)
    update_reveal_mat(bpy.data.materials.get('Rev_ZipTieLoop'), (0.56, 0.010, 0.012), rough=0.32, coat=0.22, coat_rough=0.18)

    _upgrade_hero_cards(P)

    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        nm = o.name
        if nm == 'S4B_Plinth':
            set_obj_mat(o, P['OBSIDIAN_MARBLE'])
        elif nm == 'S4B_RingOuter':
            set_obj_mat(o, P['GOLD'])
        elif nm == 'S4B_RingInner':
            set_obj_mat(o, P['BRONZE_DARK'])
        elif nm.startswith('S4B_ONE_'):
            set_obj_mat(o, P['OBSIDIAN_BLK'] if nm.endswith('_bk') else P['WARM_IVORY'])
        elif nm == 'S4B_MonolithBody':
            set_obj_mat(o, P['TRAVERTINE'])
        elif nm in ('S4B_EyeGromFront', 'S4B_EyeGromBack', 'S4B_EyeGromSleeve'):
            set_obj_mat(o, P['GOLD'])
        elif nm == 'S4B_MonolithFoot':
            set_obj_mat(o, P['BRONZE_GATE'])
        elif nm.startswith(('S4B_MAK_', 'S4B_TUH_')):
            set_obj_mat(o, P['STONE_CARVE_BLK'])
        elif nm in ('S4B_RatchetBox', 'S4B_ZipTail'):
            set_obj_mat(o, P['SAFETY_RED'])
        elif nm.startswith('S4B_ZipRib'):
            set_obj_mat(o, P['SAFETY_RED_RIB'])
        elif nm == 'S4B_RatchetSlot':
            set_obj_mat(o, P['TAG_IVORY_INK'])
        elif nm == 'S4B_TagBody':
            set_obj_mat(o, P['TAG_JET_BLK'])
        elif nm == 'S4B_TagGrommet':
            set_obj_mat(o, P['GOLD'])
        elif nm == 'S4B_TagRegBar':
            set_obj_mat(o, P['GOLD'])
        elif nm.startswith(('S4B_TagBorder', 'S4B_TagTick', 'S4B_TagTxt_')):
            set_obj_mat(o, P['TAG_IVORY_INK'])


# ==============================================================================
# ENGINE CONFIGURATION (CYCLES HIP GPU vs BLENDER 5.2 EEVEE NEXT RAYTRACED)
# ==============================================================================
def setup_cinematic_compositor(sc):
    """Blender 5.2 Compositor Node Tree: tasteful anamorphic Fog Glow bloom on highlights
    (amber slit, crimson silhouette, Safety-Red slash, gold trim, volumetric KERJA beam)."""
    ng = bpy.data.node_groups.get('CinematicComp')
    if ng is None:
        ng = bpy.data.node_groups.new('CinematicComp', 'CompositorNodeTree')
    ng.nodes.clear()
    # Ensure single Image output socket on group interface
    has_out = any(getattr(it, 'in_out', '') == 'OUTPUT' and it.name == 'Image' for it in ng.interface.items_tree)
    if not has_out:
        ng.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    sc.compositing_node_group = ng
    sc.render.use_compositing = True

    rl = ng.nodes.new('CompositorNodeRLayers')
    gl = ng.nodes.new('CompositorNodeGlare')
    gl.inputs['Type'].default_value = 'Fog Glow'
    gl.inputs['Quality'].default_value = 'High'
    gl.inputs['Threshold'].default_value = 1.38
    gl.inputs['Strength'].default_value = 0.24
    gl.inputs['Size'].default_value = 0.65
    out = ng.nodes.new('NodeGroupOutput')

    ng.links.new(rl.outputs['Image'], gl.inputs['Image'])
    ng.links.new(gl.outputs['Image'], out.inputs['Image'])


def configure_render_engine(sc, engine='CYCLES', res_w=1280, res_h=720, spp=8, thresh=0.05):
    r = sc.render
    r.resolution_x = res_w
    r.resolution_y = res_h
    r.image_settings.file_format = 'PNG'
    r.use_motion_blur = True
    # V3 Film-Grade 180-degree shutter (silky cinematic blur on cards, whip-pans, and crane glides!)
    r.motion_blur_shutter = 0.48
    r.motion_blur_position = 'CENTER'
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - High Contrast'

    if engine.upper().startswith('EEVEE'):
        for eid in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
            try:
                r.engine = eid
                break
            except TypeError:
                pass
        ee = sc.eevee
        ee.taa_render_samples = max(16, spp * 4)
        if hasattr(ee, 'motion_blur_steps'):
            ee.motion_blur_steps = 4
        if hasattr(ee, 'bokeh_overblur'):
            ee.bokeh_overblur = 10.0
        if hasattr(ee, 'use_raytracing'):
            ee.use_raytracing = True
        if hasattr(ee, 'use_shadows'):
            ee.use_shadows = True
        if hasattr(ee, 'shadow_ray_count'):
            ee.shadow_ray_count = 2
        if hasattr(ee, 'shadow_step_count'):
            ee.shadow_step_count = 6
        if hasattr(ee, 'use_shadow_jitter_viewport'):
            ee.use_shadow_jitter_viewport = False
        # Ensure all RevealUV & emissive transparency mats use DITHERED in EEVEE (EXCEPT noise-free BLENDED volumetric beams!)
        for m in bpy.data.materials:
            if hasattr(m, 'surface_render_method') and m.name != 'Mat_S1_VolBeam':
                m.surface_render_method = 'DITHERED'
    else:
        r.engine = 'CYCLES'
        cy = sc.cycles
        cy.samples = spp
        cy.use_adaptive_sampling = True
        cy.adaptive_threshold = thresh
        cy.use_denoising = True
        cy.max_bounces = 4
        cy.diffuse_bounces = 3
        cy.glossy_bounces = 2
        cy.transmission_bounces = 0
        cy.transparent_max_bounces = 48
        r.use_persistent_data = True
        prefs = bpy.context.preferences.addons['cycles'].preferences
        try:
            prefs.compute_device_type = 'HIP'
            prefs.get_devices()
            for dev in prefs.devices:
                dev.use = (dev.type == 'HIP')
            if any(dev.type == 'HIP' for dev in prefs.devices):
                cy.device = 'GPU'
        except Exception as exc:
            print('HIP setup note:', exc)

    # Attach subtle anamorphic Fog Glow bloom compositor
    setup_cinematic_compositor(sc)


# ==============================================================================
# EXACT CHORUS 2 AUDIO-SYNC TIMELINE KNOTS (t0 = 145.75s -> 175.35s, 710 frames)
# ==============================================================================
# V3 REVISED TIMING (smooth UANG, silky 22-frame crane glide on 'kejar semua PELUANG',
# unmistakable gen-image crimson feminine silhouette + volumetric focus beam on KERJA!
# Total P1+P2 stays EXACTLY 121+126 = 247 so P3 (247..507) & P4B (508..709) stay 100% intact!)
AUDIO_SYNC_MAP = {
    # Part 1: 0.00s -> 5.04s (121 frames: global 0..120, local 0..120)
    1: {
        'frames': 121,
        'cut_guards': [64.5],
        'knots': [
            (0.0, 0.0), (10.0, 12.0), (22.0, 27.0), (43.0, 50.0),
            (54.0, 65.0), (64.5, 75.5), (78.5, 94.0), (87.0, 103.0),
            (106.0, 115.5), (119.0, 120.0),
        ],
    },
    # Part 2: 5.04s -> 10.29s (126 frames: global 121..246, local 0..125)
    #   orig f0 -> 0 (1:1 P1 handoff, global 121), orig f9.5 (slit flood) -> 8.5 (global 129.5),
    #   orig f18 (corridor open + kejar semua PELUANG already blooming!) -> 20.5 (global 141.5),
    #   orig f34.5 (22 FULL FRAMES of ultra-silky crane glide on kejar semua PELUANG!) -> 42.5 (global 163.5),
    #   orig f43.5 (Chip->Coupe match-cut) -> 51.5 (global 172.5 = "Sekarang"),
    #   orig f56 (MENANG) -> 68.0 (global 189), orig f75 (ambil gelas) -> 83.0 (global 204),
    #   orig f90 (TUANG wine pour) -> 112.0 (global 233), orig f119 -> 125.0 (global 246!)
    2: {
        'frames': 126,
        'cut_guards': [9.5, 43.5],
        'knots': [
            (0.0, 0.0), (9.5, 8.5), (18.0, 20.5), (34.5, 42.5),
            (43.5, 51.5), (56.0, 68.0), (75.0, 83.0), (90.0, 112.0),
            (119.0, 125.0),
        ],
    },
    # Part 3: 10.29s -> 21.17s (261 frames: global 247..507, local 0..260)
    #   orig f0 -> 0 (1:1 P2 handoff, "Fokus" 156.02s),
    #   orig f14 (KERJA lock) -> 27 ("kerja" 157.15s),
    #   orig f22 (bukan perempuan starts + red silhouette fades in) -> 38,
    #   orig f29 (bukan perempuan 100% readable) -> 49 -> holds cleanly until 59 (10f breathing room!),
    #   orig f30 (Safety-Red slash + crimson silhouette SNAPS OFF!) -> 60 ("perempuan" punch 158.52s!),
    #   orig f35.2 (slash completes) -> 69, orig f42.5 (card wipe -> Stage 2) -> 83.5 ("Cuman" 159.50s),
    #   Stage 2 & Stage 3 knots unchanged -> 100% 1:1 Part 4B f0 handoff!
    3: {
        'frames': 261,
        'cut_guards': [42.5, 76.5],
        'knots': [
            (0.0, 0.0), (14.0, 27.0), (22.0, 38.0), (29.0, 49.0),
            (29.5, 59.0), (30.0, 60.0), (35.2, 69.0),
            (42.5, 83.5), (52.0, 116.0), (57.0, 131.0), (66.0, 170.0),
            (76.5, 179.5), (86.0, 207.0), (92.0, 221.0), (119.0, 260.0),
        ],
    },
    # Part 4B: 21.17s -> 29.60s (202 frames: global 508..709, local 0..201)
    #   orig f0 -> 0 (1:1 P3 handoff, "Makasih" 166.92s),
    #   orig f22 (Monolith settle) -> 25 ("Tuhan" 167.96s),
    #   orig f46 (orbit begin) -> 50 ("sekarang" 169.02s),
    #   orig f72 (sekarang ku have fun end + zip-tie) -> 82 ("udah" 170.32s),
    #   orig f88 (udah kebeli, ku gak mau complete) -> 158 (172.38s..173.38s),
    #   orig f92 (NO REFUND Safety-Red zip-tie cinch SLAM!) -> 183 ("REFUND" 173.38s!),
    #   orig f106 (damped settle) -> 195, orig f119 -> 201 (175.35s tail!)
    # Exact sung timestamps (Part 4 local = (t - 166.917s) * 24): 'Udah' 170.32s -> 82, 'mau' ends 173.38s -> 155,
    # 'REFUND' 173.38s -> local 155 (global 663 = 27.625s). Zip-tie cinch (orig f92) lands DEAD-ON 'REFUND'!
    4: {
        'frames': 202,
        'cut_guards': [],
        'knots': [
            (0.0, 0.0), (22.0, 25.0), (46.0, 50.0), (72.0, 82.0), (78.0, 92.0),
            (89.0, 148.0), (92.0, 155.0), (106.0, 175.0), (119.0, 201.0),
        ],
    },
}
