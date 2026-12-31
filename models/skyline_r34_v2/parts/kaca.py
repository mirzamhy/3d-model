"""Kaca depan, belakang, pintu, kuarter, karet jendela, spion OEM BNR34, dan wiper depan/belakang."""
import math
import bmesh, numpy as np
from mathutils import Vector
from . import bentuk as G
from .common import B, HALF_WB
from .dasar import jadi
from .bodi import _grid_mesh

def _kaca_depan_belakang():
    GH = G.kurva_greenhouse()
    ws_bot, atapD, pilarA = GH['ws_bot'], GH['atapD'], GH['pilarA']
    atapB, rw_bot, pilarC = GH['atapB'], GH['rw_bot'], GH['pilarC']

    # 1. Kaca Depan (Windshield) — sedikit masuk 6 mm dari permukaan luar pilar/atap
    nu, nv = 16, 18
    pts_ws = np.zeros((nu, nv, 3))
    for i, u in enumerate(np.linspace(0.0, 1.0, nu)):
        # Tepi luar kaca mengikuti pilarA (u=0 bawah, u=1 atas)
        p_out = pilarA[int(round(u * (len(pilarA) - 1)))]
        # Garis tengah kaca (x=0): sedikit cembung maju 18 mm
        s_c = ws_bot[0, 1] * (1.0 - u) + atapD[0, 1] * u - 0.018 * math.sin(math.pi * u)
        z_c = ws_bot[0, 2] * (1.0 - u) + atapD[0, 2] * u + 0.010 * math.sin(math.pi * u)
        for j, v in enumerate(np.linspace(0.0, 1.0, nv)):
            xv = p_out[0] * v
            sv = s_c + (p_out[1] - s_c) * (v ** 1.9) + 0.006
            zv = z_c + (p_out[2] - z_c) * (v ** 1.9) - 0.005
            pts_ws[i, j] = (xv, sv, zv)
    _grid_mesh('Kaca_Depan', pts_ws, 'Kaca', cermin=True, flip=True, rim_depth=0.0, rim_edges=(False, False, False, False))

    # Cowl wiper hitam di bawah kaca depan (s=0.46..0.66)
    nu_cw, nv_cw = 6, 18
    pts_cw = np.zeros((nu_cw, nv_cw, 3))
    K_kap = G.kurva_kap()
    kapB = K_kap['kapB']
    for j, v in enumerate(np.linspace(0.0, 1.0, nv_cw)):
        p_f = kapB[int(round(v * (len(kapB) - 1)))]
        p_r = ws_bot[int(round(v * (len(ws_bot) - 1)))]
        for i, u in enumerate(np.linspace(0.0, 1.0, nu_cw)):
            p = p_f * (1.0 - u) + p_r * u
            pts_cw[i, j] = (p[0], p[1], p[2] - 0.014 * math.sin(math.pi * u) - 0.006)
    _grid_mesh('Cowl_Wiper', pts_cw, 'Plastik_Hitam', cermin=True, flip=True, rim_depth=0.0, rim_edges=(False, False, False, False))

    # 2. Kaca Belakang (Rear Glass)
    pts_rw = np.zeros((nu, nv, 3))
    for i, u in enumerate(np.linspace(0.0, 1.0, nu)):
        p_out = pilarC[int(round(u * (len(pilarC) - 1)))]
        s_c = atapB[0, 1] * (1.0 - u) + rw_bot[0, 1] * u + 0.015 * math.sin(math.pi * u)
        z_c = atapB[0, 2] * (1.0 - u) + rw_bot[0, 2] * u + 0.012 * math.sin(math.pi * u)
        for j, v in enumerate(np.linspace(0.0, 1.0, nv)):
            xv = p_out[0] * v
            sv = s_c + (p_out[1] - s_c) * (v ** 1.9) - 0.005
            zv = z_c + (p_out[2] - z_c) * (v ** 1.9) - 0.004
            pts_rw[i, j] = (xv, sv, zv)
    _grid_mesh('Kaca_Belakang', pts_rw, 'Kaca', cermin=True, flip=False, rim_depth=0.0, rim_edges=(False, False, False, False))

def _kaca_samping():
    """Kaca pintu (s=0.76..1.90) & kaca kuarter belakang (s=1.96..2.38) + lis karet sabuk."""
    # Kaca Pintu
    nu, nv = 18, 10
    ss_d = np.linspace(0.780, 1.905, nu)
    pts_d = np.zeros((nu, nv, 3))
    for i, sv in enumerate(ss_d):
        t = (sv - 0.780) / (1.905 - 0.780)
        z_bot = 0.865 + 0.058 * t
        x_bot = 0.752 + 0.056 * t
        # Batas atas mengikuti pilar A lalu rel atap
        if sv < 1.310:
            ta = (sv - 0.780) / (1.310 - 0.780)
            z_top = 0.885 + (1.222 - 0.885) * ta
            x_top = 0.735 + (0.548 - 0.735) * ta
        else:
            tr = (sv - 1.310) / (1.905 - 1.310)
            z_top = 1.222 + 0.024 * math.sin(math.pi * min(tr * 0.85, 1.0)) + 0.012 * tr
            x_top = 0.548 + 0.025 * tr
        for j, v in enumerate(np.linspace(0.0, 1.0, nv)):
            zv = z_bot * (1.0 - v) + z_top * v
            xv = x_bot * (1.0 - v) + x_top * v + 0.018 * math.sin(math.pi * v)
            pts_d[i, j] = (xv, sv, zv)
    _grid_mesh('Kaca_Pintu', pts_d, 'Kaca', cermin=True, flip=True, rim_depth=0.0, rim_edges=(False, False, False, False))

    # Kaca Kuarter Belakang (s=1.965..2.380)
    nu_q, nv_q = 14, 10
    ss_q = np.linspace(1.965, 2.380, nu_q)
    pts_q = np.zeros((nu_q, nv_q, 3))
    for i, sv in enumerate(ss_q):
        t = (sv - 1.965) / (2.380 - 1.965)
        z_bot = 0.925 + (0.956 - 0.925) * t
        x_bot = 0.805 + (0.748 - 0.805) * t
        # Tepi atas turun melengkung ke sudut qwR (2.380, 0.956)
        z_top = 1.238 - 0.065 * (t ** 1.4) - 0.217 * (t ** 3.2)
        x_top = 0.575 + 0.173 * (t ** 1.8)
        for j, v in enumerate(np.linspace(0.0, 1.0, nv_q)):
            zv = z_bot * (1.0 - v) + z_top * v
            xv = x_bot * (1.0 - v) + x_top * v + 0.014 * math.sin(math.pi * v)
            pts_q[i, j] = (xv, sv, zv)
    _grid_mesh('Kaca_Kuarter', pts_q, 'Kaca_Gelap', cermin=True, flip=True, rim_depth=0.0, rim_edges=(False, False, False, False))

    # Lis karet sabuk kaca (window beltline weatherstrip)
    bm = bmesh.new()
    ss_w = np.linspace(0.750, 2.390, 24)
    rings = []
    for sv in ss_w:
        zv = float(G.z_belt(sv))
        xv = float(G.x_belt(sv)) + 0.008
        rings.append([
            bm.verts.new(B(xv, sv, zv + 0.012)),
            bm.verts.new(B(xv + 0.010, sv, zv + 0.010)),
            bm.verts.new(B(xv + 0.010, sv, zv - 0.010)),
            bm.verts.new(B(xv - 0.008, sv, zv - 0.010)),
        ])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    jadi('Lis_Kaca_Samping', bm, 'Karet_Hitam', cermin=True, sudut=40.0)

def _spion():
    """Spion OEM BNR34 tepat di posisi terukur BA mirO = (1.006, 1.010, 0.952)."""
    # Dudukan segitiga hitam di depan kaca pintu
    bm_d = bmesh.new()
    bmesh.ops.create_cube(bm_d, size=1.0)
    for v in bm_d.verts:
        v.co = Vector((0.785 + v.co.x * 0.065, HALF_WB - (0.915 + v.co.y * 0.125), 0.905 + v.co.z * 0.068))
    bmesh.ops.bevel(bm_d, geom=list(bm_d.edges), offset=0.008, segments=2, affect='EDGES', clamp_overlap=True)
    jadi('Spion_Dudukan', bm_d, 'Karet_Hitam', cermin=True, sudut=38.0)

    # Batok spion aerodinamis sewarna bodi membentang ke x = 1.005
    bm = bmesh.new()
    # Loft 7 irisan dari tangkai (x=0.81) ke ujung luar (x=1.005)
    xs = [0.805, 0.840, 0.885, 0.935, 0.975, 0.998, 1.006]
    sc = [0.45,  0.72,  0.95,  1.00,  0.92,  0.65,  0.18]
    sz_c = [0.918, 0.935, 0.948, 0.952, 0.952, 0.950, 0.948]
    ss_c = [0.955, 0.975, 0.992, 1.005, 1.012, 1.016, 1.018]
    n_seg = 16
    rings = []
    for k in range(len(xs)):
        ring = []
        ry = 0.062 * sc[k]; rz = 0.052 * sc[k]
        for j in range(n_seg):
            ang = j * math.tau / n_seg
            dy = math.cos(ang) * ry
            dz = math.sin(ang) * rz
            # Flat-ish di sisi belakang (kaca cermin)
            if dy > 0.025 * sc[k]:
                dy = 0.025 * sc[k] + (dy - 0.025 * sc[k]) * 0.35
            ring.append(bm.verts.new(B(xs[k], ss_c[k] + dy, sz_c[k] + dz)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_seg):
            jn = (j + 1) % n_seg
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    jadi('Spion_Batok', bm, 'Cat', cermin=True, sudut=45.0)

    # Kaca cermin spion di sisi belakang batok
    bm_g = bmesh.new()
    pts_g = [
        B(0.848, 1.032, 0.912), B(0.988, 1.044, 0.916),
        B(0.988, 1.044, 0.986), B(0.848, 1.032, 0.982),
    ]
    bm_g.faces.new([bm_g.verts.new(p) for p in pts_g])
    jadi('Spion_Cermin', bm_g, 'Krom', cermin=True, sudut=30.0)

def _wiper():
    """Twin front wipers + rear wiper (ciri khas JDM BNR34 yang terlihat di B1/RL1/S1)."""
    bm = bmesh.new()
    # 2 bilah wiper depan di dasar kaca depan
    for x0, x1, s0, s1 in ((-0.52, -0.02, 0.62, 0.56), (0.04, 0.55, 0.57, 0.63)):
        z0 = 0.892; z1 = 0.898
        v = [
            bm.verts.new(B(x0, s0, z0)), bm.verts.new(B(x1, s1, z1)),
            bm.verts.new(B(x1, s1 + 0.016, z1 + 0.014)), bm.verts.new(B(x0, s0 + 0.016, z0 + 0.014)),
            bm.verts.new(B(x0, s0, z0 + 0.018)), bm.verts.new(B(x1, s1, z1 + 0.018)),
        ]
        bm.faces.new((v[0], v[1], v[2], v[3]))
        bm.faces.new((v[0], v[1], v[5], v[4]))
        bm.faces.new((v[2], v[3], v[4], v[5]))
    # 1 bilah wiper belakang (B1)
    x0, x1, s0, s1, z0, z1 = (-0.02, 0.42, 2.885, 2.865, 1.005, 1.015)
    v = [
        bm.verts.new(B(x0, s0, z0)), bm.verts.new(B(x1, s1, z1)),
        bm.verts.new(B(x1, s1 + 0.014, z1 + 0.012)), bm.verts.new(B(x0, s0 + 0.014, z0 + 0.012)),
    ]
    bm.faces.new(v)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    jadi('Wiper', bm, 'Karet_Hitam', cermin=False, sudut=30.0)

def bangun():
    _kaca_depan_belakang()
    _kaca_samping()
    _spion()
    _wiper()
