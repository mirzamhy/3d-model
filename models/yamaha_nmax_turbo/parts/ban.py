"""Ban tubeless: dinding samping bertekstur + telapak beralur sungguhan."""
import math
import bmesh, bpy, numpy as np
from mathutils import Vector
from . import common
from .common import new_obj, add_tube, lathe_uv, ellipse_2d, RIM_R
def telapak(bm, R, W, pitch, dalam=.0046, lebar=.0056, maju=.30):
    """Telapak ban: kisi mengikuti arah alur, jadi tepi alur tajam. Tiap pitch: panjang kanan, panjang kiri, pendek kanan, pendek kiri."""
    hw = W/2; pr = [(R-.034, hw*.990), (R-.026, hw*.975), (R-.016, hw*.872), (R-.0085, hw*.705), (R-.0035, hw*.485), (R-.0008, hw*.24)]; P = np.array([(r, -x) for r, x in pr]+[(R, 0)]+[(r, x) for r, x in pr[::-1]])
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; c = s[-1]/2; v = np.unique(np.r_[np.linspace(-1, 1, 41), 0]); q = common.pchip(list(s), P, (v+1)*c); q2 = common.pchip(list(s), P, np.clip((v+1)*c+1e-4, 0, s[-1])); q1 = common.pchip(list(s), P, np.clip((v+1)*c-1e-4, 0, s[-1])); tg = q2-q1; nr = np.stack([tg[:, 1], -tg[:, 0]], 1); nr /= np.linalg.norm(nr, axis=1)[:, None]
    if nr[len(v)//2, 0] < 0: nr = -nr
    S = 4*pitch; dq = math.tau/S; G = []
    def prof(k, a):          # (kedalaman, setengah lebar) nisbi pada |v|=a
        lo, hi = ((.10, .90), (.10, .90), (.46, .97), (.46, .97))[k]
        if a <= lo or a >= hi: return 0., .25
        f = (a-lo)/(hi-lo); e = min(1, f/.30)*min(1, (1-f)/.12); return min(1., e*1.4), .25+.75*e
    for j, vj in enumerate(v):
        a = abs(vj); br = []; geser = -maju*(1-a)**1.55
        for k in range(S):
            sisi = 1 if k%2 == 0 else -1; d, w = prof(k%4, a) if vj*sisi > 0 else (0., .25); t = k*dq+geser; hwid = lebar/2*w/R
            for dt, dd in ((-hwid, 0), (-hwid*.55, d), (hwid*.55, d), (hwid, 0)):
                rr, x = q[j]-nr[j]*dd*dalam; br.append(bm.verts.new((x, math.cos(t+dt)*rr, math.sin(t+dt)*rr)))
        G.append(br)
    M = len(G[0])
    for a, b in zip(G, G[1:]):
        for i in range(M): bm.faces.new((a[i], b[i], b[(i+1)%M], a[(i+1)%M]))
def ban(nama, R, W, pitch, mat, induk=None, lokal=None):
    hw, rr = W/2, RIM_R; h = R-rr; bm = bmesh.new()
    pr = [(rr-.005, hw*.52), (rr-.002, hw*.68), (rr+h*.05, hw*.78), (rr+h*.16, hw*.905), (rr+h*.36, hw*1.0), (rr+h*.52, hw*1.0), (R-.034, hw*.990)]
    lathe_uv(bm, pr, seg=144, mat_idx=1, uv_mode='side'); lathe_uv(bm, [(r, -x) for r, x in reversed(pr)], seg=144, mat_idx=1, uv_mode='side', flip_u=True); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); n0 = len(bm.faces)
    telapak(bm, R, W, pitch, .0052, .0062, .36); bm.faces.ensure_lookup_table()
    for sx in (1, -1):
        for fr, fx, t in ((.115, .845, .0012), (.60, .995, .0008), (.52, 1.0, .0007)): add_tube(bm, [Vector((sx*hw*fx, math.cos(a)*(rr+h*fr), math.sin(a)*(rr+h*fr))) for a in np.linspace(0, math.tau, 120, endpoint=False)], ellipse_2d(t, t, 6), closed=True, up_hint=Vector((1, 0, 0)))
    for f in list(bm.faces)[n0:]: f.material_index = 0; f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces)[n0:]); bm.normal_update()
    ob = new_obj(nama, bm, ['Ban_Karet', mat], parent=induk, local_mat=lokal, sharp_angle=28); return ob
