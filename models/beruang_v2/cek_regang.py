"""Seberapa jauh kulit meregang di tiap klip (panjang tepi dibanding pose dasar) dan di mana. blender -b --factory-startup --python cek_regang.py"""
import os, sys
A = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(A, "parts")]
sys.path.append(os.path.join(A, "..", "kuda_perang", "parts"))
os.chdir(A)
import bpy, numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
import kerangka, susun
R = susun.semua(bulu=False)
o = next(q for q in bpy.data.objects if q.type == "MESH")
nb = len(np.load("data/badan.npz")["V"])
e = np.empty(len(o.data.edges) * 2, int); o.data.edges.foreach_get("vertices", e); e = e.reshape(-1, 2); e = e[(e < nb).all(1)]
V0 = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", V0); V0 = V0.reshape(-1, 3)
L0 = np.linalg.norm(V0[e[:, 0]] - V0[e[:, 1]], axis=1); M = V0[e].mean(1)
nama = [g.name for g in o.vertex_groups]
for klip, ts in (("Jalan", (0, .25, .5, .75)), ("Mengaum", (.5,)), ("Berdiri", (.2, .3, .55))):
    for t in ts:
        kerangka.pose(R, kerangka.KLIP[klip][0](t)); bpy.context.view_layer.update()
        m = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        V = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", V); V = V.reshape(-1, 3)
        r = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1) / L0
        w = np.argsort(-r)[:400]
        kotak = {}
        for i in w:
            kunci = tuple(np.round(M[i] / .15).astype(int)); kotak[kunci] = kotak.get(kunci, 0) + 1
        b = sorted(kotak, key=kotak.get)[::-1][:3]
        print(f"REGANG {klip}:{t} p99 {np.percentile(r, 99):.2f} p99,9 {np.percentile(r, 99.9):.2f} maks {r.max():.2f} | >1,6: {(r > 1.6).mean() * 100:.2f}% | <0,5: {(r < .5).mean() * 100:.2f}% | terparah di (x,y,z) "
              + ", ".join(str(tuple(round(float(c) * .15, 2) for c in k)) for k in b))
