"""Corak cat: warna dihitung dari letak 3D tiap titik panel lalu dibakar ke satu gambar, jadi garisnya sambung lintas panel."""
import bpy, numpy as np
from . import common
from .common import HALF_WB
from .kulit import bagi
MB, MT, MM, PU, HI = [np.array(c, float) for c in ((22, 136, 205), (22, 40, 96), (214, 24, 42), (234, 236, 239), (13, 14, 16))]
U = 4096                                                                           # ukuran gambar
_L = []
def warna(P, e):
    x, s, z = np.abs(P[..., 0]), P[..., 1], P[..., 2]; C = np.broadcast_to(PU, P.shape).copy(); a = lambda d: np.clip(d/e+.5, 0, 1)[..., None]      # a = 1 bila d > 0
    def isi(d, c): nonlocal C; k = a(d); C = C*(1-k)+c*k
    d = s+.9*z+.5*(.9-x)-2.44
    for t, c in ((0, MB), (.17, MT), (.34, MM), (.51, HI)): isi(d-t, c)
    w = .17+.33*np.clip((s+.72)/1.2, 0, 1); atas = np.minimum(np.minimum(z-.60, .80-s), .5)
    for t, c in ((.084, MM), (.056, MT), (.028, MB), (0, HI)): isi(np.minimum(w+t-x, atas+(s < -.70)*0), c)
    isi(np.minimum(.205-z, s-.6), HI)
    for i, c in enumerate((MB, MT, MM)): isi(np.minimum(np.minimum(z-(.470+.017*i), .487+.017*i-z), s-3.6), c)
    return C
def pasang(ob, F):
    """Catat bidang objek ini; UV diisi saat bakar() setelah semua petak disusun (sisi kiri dan kanan memakai petak yang sama)."""
    me = ob.data; pan = np.empty(len(me.polygons), int); me.attributes['pan'].data.foreach_get('value', pan); me.attributes.remove(me.attributes['pan'])
    for i, f in enumerate(F):
        M = f['M']; q = M.ke(np.vstack([bagi(c, .02) for c in f['k']])); _L.append(dict(M=M, lo=q.min(0)-.012, hi=q.max(0)+.012, ob=ob, pan=pan == i))
def susun():
    """Rak dari yang tertinggi; skala (piksel per meter) terbesar yang masih muat."""
    L = sorted(_L, key=lambda d: -(d['hi']-d['lo'])[1])
    for T in np.arange(1500, 300, -10.):
        x = y = r = 0; ok = True
        for d in L:
            w, h = np.ceil((d['hi']-d['lo'])*T).astype(int)
            if x+w > U: x = 0; y += r+4; r = 0
            d.update(o=(x, y), w=w, h=h); x += w+4; r = max(r, h); ok &= w <= U and y+h <= U
        if ok: return T
    raise RuntimeError('corak tidak muat')
def isi_uv(T):
    for ob in {id(d['ob']): d['ob'] for d in _L}.values():
        me = ob.data; uv = me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap'); n = len(me.loops); vi = np.empty(n, int); me.loops.foreach_get('vertex_index', vi); co = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); W = np.c_[np.abs(co[:, 0]), HALF_WB-co[:, 1], co[:, 2]]; lt = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_total', lt); o = np.zeros((n, 2))
        for d in _L:
            if d['ob'] is ob: k = np.repeat(d['pan'], lt); o[k] = ((d['M'].ke(W[vi[k]])-d['lo'])*T+d['o'])/U
        uv.data.foreach_set('uv', o.ravel())
def bakar():
    if not _L: return
    T = susun(); isi_uv(T); I = np.zeros((U, U, 4), np.float32); I[..., 3] = 1; I[..., :3] = PU/255
    for d in _L:
        M, lo, o, w, h = (d[k] for k in ('M', 'lo', 'o', 'w', 'h')); g = 14; gx, gy = np.arange(0, w+g, g), np.arange(0, h+g, g); A, B = np.meshgrid(gx, gy, indexing='ij'); P = M.X(np.c_[A.ravel(), B.ravel()]/T+lo).reshape(len(gx), len(gy), 3)      # letak 3D di kisi kasar, lalu dihaluskan
        i, j = np.arange(w)/g, np.arange(h)/g; a, b = i.astype(int), j.astype(int); fa, fb = (i-a)[:, None, None], (j-b)[None, :, None]; Q = (P[a][:, b]*(1-fb)+P[a][:, b+1]*fb)*(1-fa)+(P[a+1][:, b]*(1-fb)+P[a+1][:, b+1]*fb)*fa
        I[o[1]:o[1]+h, o[0]:o[0]+w, :3] = warna(Q, 1.2/T).transpose(1, 0, 2)/255
    im = bpy.data.images.new('corak', U, U, alpha=False); im.pixels.foreach_set(I.ravel()); im.filepath_raw = str(common.TEX/'corak.png'); im.file_format = 'PNG'; im.save(); print('corak dibakar, %.0f piksel per meter' % T)
    m = common.STATE['MATS']['Cat']; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; im.pack()
    if not common.STATE['CLAY']: nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
