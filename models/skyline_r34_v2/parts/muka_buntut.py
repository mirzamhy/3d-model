"""Bumper depan & belakang OEM BNR34 V-Spec, grille GT-R + intercooler asli,
diffuser karbon V-Spec bersirip, plat nomor JDM, dan knalpot titanium besar."""
import math
import bmesh, bpy, numpy as np
from mathutils import Vector
from . import common, bentuk as G
from .common import B, HALF_WB, WB
from .dasar import jadi
from .bodi import _grid_mesh

def _box_work(bm, x0, x1, s0, s1, z0, z1, bevel=0.0):
    res = bmesh.ops.create_cube(bm, size=1.0)
    verts = res['verts']
    cx, sx = 0.5*(x0+x1), abs(x1-x0)
    cs, ss = 0.5*(s0+s1), abs(s1-s0)
    cz, sz = 0.5*(z0+z1), abs(z1-z0)
    for v in verts:
        v.co = B(cx + v.co.x * sx, cs + v.co.y * ss, cz + v.co.z * sz)
    if bevel > 0:
        edges = list({e for v in verts for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=2, affect='EDGES', clamp_overlap=True)
    return verts

def _bumper_depan():
    """Bumper depan OEM BNR34 V-Spec dengan bukaan grille GT-R, intercooler tengah,
    saluran samping bertingkat ganda, serta bibir depan matte-grey OEM."""
    # 1. Kulit bumper depan bawah (z=0.165..0.548, membungkus dari tengah x=0 sampai tepi roda depan s=-0.355!)
    # Dibangun dengan lubang asli (cutout) untuk bukaan intercooler tengah (x<0.335, z=0.228..0.435)
    # dan saluran samping atas (x=0.48..0.72, z=0.28..0.35) & bawah (x=0.50..0.70, z=0.20..0.245)
    nu, nv = 48, 22
    # Parameter t sepanjang setengah keliling depan (x=0 -> sudut depan -> lengkung roda s=-0.355)
    ts = np.linspace(0.0, 1.0, nu)
    zs = np.linspace(0.546, 0.165, nv)

    def bumper_pt(t, zv):
        if t <= 0.72:
            # Wajah depan (x=0 .. 0.795)
            u = t / 0.72
            xv = 0.795 * u
            sv = float(G.s_muka_depan(xv, zv))
        else:
            # Sisi samping bumper menyapu ke tepi depan lengkung roda (s=-0.355)
            u = (t - 0.72) / 0.28
            s_start = float(G.s_muka_depan(0.795, zv))
            s_end = -0.355 if zv > 0.32 else -0.355 + 0.04 * ((0.32 - zv) / 0.16)
            sv = s_start * (1.0 - u) + s_end * u
            xv = float(G.x_sisi_r34(sv, zv))
        return xv, sv, zv

    bm = bmesh.new()
    nl = bm.verts.layers.float_vector.new('nf')
    P = np.zeros((nu, nv, 3))
    for i, t in enumerate(ts):
        for j, zv in enumerate(zs):
            P[i, j] = bumper_pt(t, zv)

    du = np.zeros_like(P); dv = np.zeros_like(P)
    du[1:-1] = P[2:] - P[:-2]; du[0] = P[1] - P[0]; du[-1] = P[-1] - P[-2]
    dv[:, 1:-1] = P[:, 2:] - P[:, :-2]; dv[:, 0] = P[:, 1] - P[:, 0]; dv[:, -1] = P[:, -1] - P[:, -2]
    N = np.cross(dv, du)
    N = N / np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9)

    V = [[None]*nv for _ in range(nu)]
    for i in range(nu):
        for j in range(nv):
            x, s, z = P[i, j]; nx, ns, nz = N[i, j]
            if abs(x) < 1e-4: x = 0.0; nx = 0.0
            v = bm.verts.new(B(x, s, z))
            v[nl] = Vector((nx, -ns, nz)).normalized()
            V[i][j] = v

    def is_cutout(x, z):
        # Bukaan intercooler tengah (diukur BA: icU x=0.333 z=0.432, icB x=0.324 z=0.230)
        if x < 0.332 and 0.232 < z < 0.432:
            return True
        # Saluran udara samping atas & bawah khas OEM BNR34
        if 0.465 < x < 0.705 and 0.285 < z < 0.352:
            return True
        if 0.485 < x < 0.685 and 0.195 < z < 0.245:
            return True
        return False

    for i in range(nu - 1):
        for j in range(nv - 1):
            xm = 0.25*(P[i,j,0]+P[i+1,j,0]+P[i+1,j+1,0]+P[i,j+1,0])
            zm = 0.25*(P[i,j,2]+P[i+1,j,2]+P[i+1,j+1,2]+P[i,j+1,2])
            if is_cutout(xm, zm):
                continue
            bm.faces.new((V[i][j], V[i][j+1], V[i+1][j+1], V[i+1][j]))

    # Lipat hanya tepi LUBANG (intercooler & saluran udara) masuk 35 mm; tepi luar bumper tidak ditarik keluar!
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    bnd = [
        e for e in bm.edges
        if e.is_boundary
        and not (abs(e.verts[0].co.x) < 1e-4 and abs(e.verts[1].co.x) < 1e-4)
        and (e.verts[0].co.x < 0.73 and e.verts[1].co.x < 0.73)
        and (0.18 < e.verts[0].co.z < 0.52 and 0.18 < e.verts[1].co.z < 0.52)
    ]
    extr = bmesh.ops.extrude_edge_only(bm, edges=bnd)
    for g in extr['geom']:
        if isinstance(g, bmesh.types.BMVert):
            g.co = Vector((g.co.x * 0.99, g.co.y - 0.042, g.co.z))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    jadi('Bumper_Depan', bm, 'Cat', cermin=True, sudut=42.0)

    # 2. Palang hidung atas di sekitar grille GT-R (antara kap mesin z=0.652 & bumper z=0.546)
    # Palang tipis di atas grille (z=0.616..0.648, x=0..0.405) + pilar samping grille (x=0.326..0.405, z=0.535..0.635)
    bm_g = bmesh.new()
    # Palang atas grille
    nu_u, nv_u = 16, 4
    pts_u = np.zeros((nu_u, nv_u, 3))
    for i, xv in enumerate(np.linspace(0.0, 0.405, nu_u)):
        for j, zv in enumerate(np.linspace(0.648, 0.614, nv_u)):
            sv = float(G.s_muka_depan(xv, zv)) - 0.015
            pts_u[i, j] = (xv, sv, zv)
    _grid_mesh('Bumper_Palang_Atas', pts_u, 'Cat', cermin=True, flip=False, rim_depth=0.025, rim_in=0.002)

    # Pilar samping grille (mengapit lubang grille GT-R & lampu depan, x=0.326..0.402, z=0.536..0.630)
    pts_p = np.zeros((6, 8, 3))
    for i, xv in enumerate(np.linspace(0.326, 0.402, 6)):
        for j, zv in enumerate(np.linspace(0.630, 0.536, 8)):
            sv = float(G.s_muka_depan(xv, zv)) - 0.010
            pts_p[i, j] = (xv, sv, zv)
    _grid_mesh('Bumper_Pilar_Grille', pts_p, 'Cat', cermin=True, flip=False, rim_depth=0.028, rim_in=0.002)

    # 3. OEM V-Spec Front Diffuser Lip (matte dark grey, z=0.112..0.168)
    nu_l, nv_l = 42, 8
    pts_lip = np.zeros((nu_l, nv_l, 3))
    for i, t in enumerate(np.linspace(0.0, 1.0, nu_l)):
        x0, s0, _ = bumper_pt(t, 0.166)
        # Bibir depan OEM meluas maju 18 mm & membentuk bibir datar bawah
        prof = [
            (x0, s0, 0.168),
            (x0 * 1.005, s0 - 0.006, 0.155),
            (x0 * 1.008, s0 - 0.016, 0.132),
            (x0 * 1.010, s0 - 0.022, 0.118),
            (x0 * 1.005, s0 - 0.014, 0.112),
            (x0 * 0.96,  s0 + 0.060, 0.114),
            (x0 * 0.90,  s0 + 0.180, 0.118),
            (x0 * 0.85,  s0 + 0.280, 0.125),
        ]
        for j, p in enumerate(prof):
            pts_lip[i, j] = p
    _grid_mesh('Front_Lip_OEM', pts_lip, 'Splitter_Abu', cermin=True, flip=True, rim_depth=0.0, rim_edges=(False, False, False, False))

def _grille_dan_intercooler():
    """Grille atas GT-R berlubang + sirip kisi 3D + Intercooler aluminium FMIC + pipa + plat JDM."""
    # 1. Backing gelap di belakang grille & saluran samping (cukup sempit & mundur agar tidak tembus sudut lengkung bumper!)
    bm_bk = bmesh.new()
    _box_work(bm_bk, -0.63, 0.63, -0.74, -0.68, 0.19, 0.60)
    jadi('Radiator_Backing', bm_bk, 'Hitam', cermin=False, sudut=30.0)

    # 2. Kisi mesh 3D grille atas (x=-0.33..0.33, z=0.538..0.616, s=-0.89)
    bm_gm = bmesh.new()
    for zv in np.linspace(0.544, 0.610, 6):
        _box_work(bm_gm, -0.330, 0.330, -0.902, -0.878, zv - 0.0022, zv + 0.0022)
    for xv in np.linspace(-0.315, 0.315, 21):
        _box_work(bm_gm, xv - 0.002, xv + 0.002, -0.900, -0.878, 0.538, 0.615)
    # 2 sirip hidung kecil miring di bawah grille atas (ciri khas BNR34!)
    for sx in (-1.0, 1.0):
        _box_work(bm_gm, sx*0.145 - 0.014, sx*0.145 + 0.014, -0.925, -0.880, 0.528, 0.546)
    jadi('Grille_Atas_Mesh', bm_gm, 'Plastik_Hitam', cermin=False, sudut=35.0)

    # 3. Intercooler FMIC Aluminium asli (18 baris sirip horizontal + end-tank kiri/kanan!)
    bm_ic = bmesh.new()
    # Core intercooler (x=-0.34..0.34, s=-0.87..-0.80, z=0.225..0.440)
    _box_work(bm_ic, -0.325, 0.325, -0.845, -0.795, 0.228, 0.436)
    for zv in np.linspace(0.236, 0.428, 16):
        _box_work(bm_ic, -0.330, 0.330, -0.862, -0.840, zv - 0.0032, zv + 0.0032)
    # End-tanks kiri & kanan terlihat mengintip di balik bukaan samping!
    for sx in (-1.0, 1.0):
        _box_work(bm_ic, sx*0.330, sx*0.415, -0.865, -0.795, 0.230, 0.434, bevel=0.010)
    jadi('Intercooler_FMIC', bm_ic, 'Alu_Radiator', cermin=False, sudut=38.0)

    # 4. Kisi hitam saluran samping bumper (mengikuti kelengkungan s_muka_depan + 28 mm di dalam agar tidak tembus!)
    bm_sd = bmesh.new()
    for z0, z1, x0, x1 in ((0.285, 0.352, 0.468, 0.695), (0.195, 0.245, 0.488, 0.675)):
        for zv in np.linspace(z0 + 0.008, z1 - 0.008, 4):
            xs_seg = np.linspace(x0, x1, 6)
            for k in range(len(xs_seg) - 1):
                xm = 0.5*(xs_seg[k] + xs_seg[k+1])
                s_in = float(G.s_muka_depan(xm, zv)) + 0.028
                _box_work(bm_sd, xs_seg[k], xs_seg[k+1], s_in, s_in + 0.018, zv - 0.0022, zv + 0.0022)
        for xv in np.linspace(x0 + 0.015, x1 - 0.015, 8):
            s_in = float(G.s_muka_depan(xv, 0.5*(z0+z1))) + 0.028
            _box_work(bm_sd, xv - 0.002, xv + 0.002, s_in, s_in + 0.018, z0, z1)
    jadi('Grille_Samping_Mesh', bm_sd, 'Plastik_Hitam', cermin=True, sudut=35.0)

    # 5. Emblem GT-R depan bertekstur `badge_gtr.png` tepat di gtrF = (0.0, -0.913, 0.574)
    _badge_uv('Emblem_GTR_Depan', x0=-0.042, x1=0.042, s=-0.922, z0=0.546, z1=0.608, flip_back=False)

def _bumper_belakang_dan_diffuser():
    """Bumper belakang OEM BNR34 V-Spec dengan rak atas datar, ceruk plat nomor,
    potongan diffuser lengkung ganda, diffuser karbon V-Spec bersirip 4, & knalpot titanium."""
    nu, nv = 48, 20
    ts = np.linspace(0.0, 1.0, nu)
    zs = np.linspace(0.618, 0.182, nv)

    def rear_pt(t, zv):
        if t <= 0.74:
            u = t / 0.74
            xv = 0.805 * u
            sv = float(G.s_muka_belakang(xv, zv))
            # Ceruk plat nomor tengah belakang (x < 0.22, z = 0.37..0.56) masuk 44 mm agar plat terlihat penuh!
            rec = G._sm((0.235 - xv) / 0.030) * G._sm((0.562 - zv) / 0.018) * G._sm((zv - 0.365) / 0.018)
            sv -= 0.044 * rec
        else:
            u = (t - 0.74) / 0.26
            s_start = float(G.s_muka_belakang(0.805, zv))
            # Sisi samping bumper menyapu ke belakang lengkung roda (s=3.025)
            s_end = WB + G.ARCH_R_R + 0.005
            sv = s_start * (1.0 - u) + s_end * u
            xv = float(G.x_sisi_r34(sv, zv))
            # Sedikit spat kecil di tepi bawah samping bumper belakang (z < 0.22)
            if zv < 0.22:
                xv += 0.012 * G._sm((0.22 - zv) / 0.03)
        return xv, sv, zv

    bm = bmesh.new()
    nl = bm.verts.layers.float_vector.new('nf')
    P = np.zeros((nu, nv, 3))
    for i, t in enumerate(ts):
        for j, zv in enumerate(zs):
            P[i, j] = rear_pt(t, zv)

    du = np.zeros_like(P); dv = np.zeros_like(P)
    du[1:-1] = P[2:] - P[:-2]; du[0] = P[1] - P[0]; du[-1] = P[-1] - P[-2]
    dv[:, 1:-1] = P[:, 2:] - P[:, :-2]; dv[:, 0] = P[:, 1] - P[:, 0]; dv[:, -1] = P[:, -1] - P[:, -2]
    N = np.cross(du, dv)
    N = N / np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9)

    V = [[None]*nv for _ in range(nu)]
    for i in range(nu):
        for j in range(nv):
            x, s, z = P[i, j]; nx, ns, nz = N[i, j]
            if abs(x) < 1e-4: x = 0.0; nx = 0.0
            v = bm.verts.new(B(x, s, z))
            v[nl] = Vector((nx, -ns, nz)).normalized()
            V[i][j] = v

    for i in range(nu - 1):
        for j in range(nv - 1):
            xm = 0.25*(P[i,j,0]+P[i+1,j,0]+P[i+1,j+1,0]+P[i,j+1,0])
            zm = 0.25*(P[i,j,2]+P[i+1,j,2]+P[i+1,j+1,2]+P[i,j+1,2])
            # Potongan lengkung diffuser tengah bawah (x < 0.642 = difO, z < 0.348)
            if xm < 0.642 and zm < 0.345:
                continue
            bm.faces.new((V[i][j], V[i+1][j], V[i+1][j+1], V[i][j+1]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    bnd = [e for e in bm.edges if e.is_boundary and not (abs(e.verts[0].co.x) < 1e-4 and abs(e.verts[1].co.x) < 1e-4)]
    extr = bmesh.ops.extrude_edge_only(bm, edges=bnd)
    for g in extr['geom']:
        if isinstance(g, bmesh.types.BMVert):
            g.co = Vector((g.co.x * 0.988, g.co.y + 0.036, g.co.z))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    jadi('Bumper_Belakang', bm, 'Cat', cermin=True, sudut=42.0)

    # 2. Rak atas datar bumper belakang (menghubungkan bawah panel lampu s=3.535 ke bibir bumper s=3.600 di z=0.618!)
    pts_sh = np.zeros((32, 6, 3))
    for i, t in enumerate(np.linspace(0.0, 0.74, 32)):
        xo, so, _ = rear_pt(t, 0.618)
        for j, v in enumerate(np.linspace(0.0, 1.0, 6)):
            pts_sh[i, j] = (xo, so - 0.078 * v, 0.618 + 0.004 * v)
    _grid_mesh('Bumper_Belakang_Rak', pts_sh, 'Cat', cermin=True, flip=False, rim_depth=0.0, rim_edges=(False, False, False, False))

    # 3. 2 pilar vertikal bumper yang mengapit lubang diffuser tengah (x=±0.265, z=0.22..0.355 — ciri khas B1/RL1!)
    bm_st = bmesh.new()
    _box_work(bm_st, 0.245, 0.285, 3.505, 3.555, 0.225, 0.355, bevel=0.005)
    jadi('Bumper_Strake_Belakang', bm_st, 'Cat', cermin=True, sudut=38.0)

    # 4. OEM V-Spec Carbon Fiber Rear Under-Diffuser (terlihat di bawah bumper pada B1, RL1, RR1!)
    bm_df = bmesh.new()
    # Pelat diffuser karbon bawah menanjak halus ke belakang (s=2.95..3.52, z=0.145..0.245, x=-0.62..0.62)
    nu_d, nv_d = 12, 16
    pts_df = np.zeros((nu_d, nv_d, 3))
    for i, sv in enumerate(np.linspace(2.96, 3.52, nu_d)):
        u = (sv - 2.96) / (3.52 - 2.96)
        zv = 0.142 + 0.088 * (u ** 1.45)
        for j, xv in enumerate(np.linspace(0.0, 0.615, nv_d)):
            pts_df[i, j] = (xv, sv, zv)
    _grid_mesh('Diffuser_Karbon_VSpec', pts_df, 'Karbon', cermin=True, flip=False, rim_depth=0.008, rim_in=0.001)

    # 4 sirip vertikal aero diffuser karbon + bingkai dalam gelap
    for fx in (0.145, 0.420):
        _box_work(bm_df, fx - 0.007, fx + 0.007, 3.08, 3.515, 0.158, 0.248, bevel=0.002)
    _box_work(bm_df, 0.0, 0.645, 3.43, 3.47, 0.22, 0.36)
    jadi('Diffuser_Sirip', bm_df, 'Karbon', cermin=True, sudut=35.0)

    # 5. Knalpot tunggal besar sisi KIRI khas BNR34 (x=-0.435, z=0.238, s=3.40..3.615, diameter 112 mm!)
    bm_ex = bmesh.new()
    n_seg = 28
    r_out, r_in = 0.056, 0.050
    s_a, s_b = 3.36, 3.615
    cx, cz = -0.435, 0.238
    ring_a = [bm_ex.verts.new(B(cx + math.cos(k*math.tau/n_seg)*r_out, s_a, cz + math.sin(k*math.tau/n_seg)*r_out)) for k in range(n_seg)]
    ring_b = [bm_ex.verts.new(B(cx + math.cos(k*math.tau/n_seg)*r_out, s_b, cz + math.sin(k*math.tau/n_seg)*r_out)) for k in range(n_seg)]
    ring_i = [bm_ex.verts.new(B(cx + math.cos(k*math.tau/n_seg)*r_in,  s_b, cz + math.sin(k*math.tau/n_seg)*r_in))  for k in range(n_seg)]
    ring_d = [bm_ex.verts.new(B(cx + math.cos(k*math.tau/n_seg)*r_in,  s_a, cz + math.sin(k*math.tau/n_seg)*r_in))  for k in range(n_seg)]
    for k in range(n_seg):
        kn = (k + 1) % n_seg
        bm_ex.faces.new((ring_a[k], ring_a[kn], ring_b[kn], ring_b[k]))
        bm_ex.faces.new((ring_b[k], ring_b[kn], ring_i[kn], ring_i[k]))
        bm_ex.faces.new((ring_i[k], ring_i[kn], ring_d[kn], ring_d[k]))
    bm_ex.faces.new(ring_d[::-1])
    bmesh.ops.recalc_face_normals(bm_ex, faces=bm_ex.faces)
    jadi('Knalpot_Titanium', bm_ex, 'Titanium_Bakar', cermin=False, sudut=45.0)

    # 6. Plat Nomor JDM depan & belakang bertekstur (`plate_r34.png`)
    _plat_nomor('Plat_Depan', s=-0.978, z=0.338, tilt_x=0.04, flip_back=False)
    _plat_nomor('Plat_Belakang', s=3.584, z=0.464, tilt_x=0.01, flip_back=True)

    # 7. Emblem belakang: NISSAN tengah (`emR = 0, 3.533, 0.790`), GT-R kanan (`badge_gtr.png`), lubang kunci bagasi
    bm_em = bmesh.new()
    r1, r2 = 0.046, 0.037
    s_em = 3.538; z_em = 0.790
    ro = [bm_em.verts.new(B(math.cos(k*math.tau/24)*r1, s_em + 0.008, z_em + math.sin(k*math.tau/24)*r1)) for k in range(24)]
    ri = [bm_em.verts.new(B(math.cos(k*math.tau/24)*r2, s_em + 0.008, z_em + math.sin(k*math.tau/24)*r2)) for k in range(24)]
    for k in range(24):
        kn = (k + 1) % 24
        bm_em.faces.new((ro[k], ro[kn], ri[kn], ri[k]))
    _box_work(bm_em, -0.052, 0.052, s_em, s_em + 0.010, z_em - 0.011, z_em + 0.011, bevel=0.002)
    _box_work(bm_em, 0.248, 0.278, 3.525, 3.538, 0.798, 0.824, bevel=0.005)
    bmesh.ops.recalc_face_normals(bm_em, faces=bm_em.faces)
    jadi('Emblem_Belakang_Krom', bm_em, 'Krom', cermin=False, sudut=38.0)

    _badge_uv('Emblem_Belakang_GTR', x0=0.232, x1=0.296, s=3.542, z0=0.712, z1=0.772, flip_back=True)

def _badge_uv(nama, x0, x1, s, z0, z1, flip_back=False):
    bm = bmesh.new()
    ul = bm.loops.layers.uv.new('UVMap')
    v0 = bm.verts.new(B(x0, s, z0)); v1 = bm.verts.new(B(x1, s, z0))
    v2 = bm.verts.new(B(x1, s, z1)); v3 = bm.verts.new(B(x0, s, z1))
    f = bm.faces.new((v1, v0, v3, v2) if not flip_back else (v0, v1, v2, v3))
    for loop, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop[ul].uv = uv
    m_name = f"Mat_{nama}"
    m = common.make_mat(m_name, col=(220, 224, 230), rough=0.24, metal=0.65, coat=0.6)
    if not common.STATE["CLAY"]:
        nt = m.node_tree; bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        tex_p = common.TEX / "badge_gtr.png"
        if tex_p.exists():
            t = nt.nodes.new("ShaderNodeTexImage")
            im = bpy.data.images.load(str(tex_p), check_existing=True)
            try: im.pack()
            except Exception: pass
            t.image = im
            nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    jadi(nama, bm, m_name, cermin=False, sudut=30.0)

def _plat_nomor(nama, s, z, tilt_x=0.0, flip_back=False):
    w, h = 0.330, 0.165
    bm = bmesh.new()
    ul = bm.loops.layers.uv.new('UVMap')
    v0 = bm.verts.new(B(-w/2, s, z - h/2))
    v1 = bm.verts.new(B( w/2, s, z - h/2))
    v2 = bm.verts.new(B( w/2, s + tilt_x*h, z + h/2))
    v3 = bm.verts.new(B(-w/2, s + tilt_x*h, z + h/2))
    f = bm.faces.new((v1, v0, v3, v2) if not flip_back else (v0, v1, v2, v3))
    uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for loop, uv in zip(f.loops, uvs):
        loop[ul].uv = uv
    # Bahan plat dengan tekstur plate_r34.png
    m_name = f"Mat_{nama}"
    m = common.make_mat(m_name, col=(240, 242, 238), rough=0.35, metal=0.10, coat=0.25)
    if not common.STATE["CLAY"]:
        nt = m.node_tree
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        tex_p = common.TEX / "plate_r34.png"
        if tex_p.exists():
            t = nt.nodes.new("ShaderNodeTexImage")
            im = bpy.data.images.load(str(tex_p), check_existing=True)
            try: im.pack()
            except Exception: pass
            t.image = im
            nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    jadi(nama, bm, m_name, cermin=False, sudut=30.0)

def bangun():
    _bumper_depan()
    _grille_dan_intercooler()
    _bumper_belakang_dan_diffuser()
