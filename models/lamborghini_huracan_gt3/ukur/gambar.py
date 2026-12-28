"""gambar.py keluar.jpg "A2;C2;hero:x,s,z:tx,ts,tz:fokus" [lebar] [polos] [dekat=x0,y0,x1,y1] : bangun semua bagian tanpa Blender dan gambar ringan dari kamera foto (disandingkan) atau kamera bebas."""
import sys, re, math, traceback, numpy as np, tiruan; tiruan.pasang()
import parts.common as C, parts.kecil as Kc
from PIL import Image, ImageDraw
from tiruan import Vector, BM
S = 'C:/Users/mirza/AppData/Local/Temp/claude/s/763344579194/scratchpad/huracan/'; HW = C.HALF_WB; FACES = []
WR = {n: np.array([int(v) for v in c.split(',')], float) for n, c in re.findall(r"mm\('(\w+)', \(([\d, ]+)\)", open(tiruan.os.path.dirname(tiruan.os.path.abspath(__file__))+'/../parts/bahan.py', encoding='utf8').read())}
TEMBUS = {'Kaca', 'Kaca_Depan', 'Lensa', 'Lensa_Merah'}
def catat(nama, V, F, mat, cermin):
    m = mat if isinstance(mat, str) else mat[0]
    for sx in ((1, -1) if cermin else (1,)): FACES.append((nama, V*[sx, 1, 1], F if sx > 0 else [f[::-1] for f in F], m))
def jd(nama, bm, mat, cermin=False, sudut=38, uv=18., parent=None, pas=True, **k):
    J = {id(v): i for i, v in enumerate(bm.verts)}; V = np.array([v.co.v for v in bm.verts]).reshape(-1, 3); assert len(V) and np.isfinite(V).all(), nama+': titik kosong / NaN'; V = np.c_[V[:, 0], HW-V[:, 1], V[:, 2]]
    if mat != 'Dalam' and (np.abs(V[:, 0]).max() > 1.16 or V[:, 1].min() < -1.2 or V[:, 1].max() > 3.7 or V[:, 2].min() < .03 or V[:, 2].max() > 1.55): print('  JAUH', nama, V.min(0).round(2), V.max(0).round(2))
    catat(nama, V, [[J[id(v)] for v in f.verts] for f in bm.faces], mat, cermin); return FACES[-1]
def kotak_bm(bm, c, u, rot=(0, 0, 0), mat_idx=0, bev=0.):
    ax, ay, az = np.radians(rot); Rx = np.array([[1, 0, 0], [0, math.cos(ax), -math.sin(ax)], [0, math.sin(ax), math.cos(ax)]]); Ry = np.array([[math.cos(ay), 0, math.sin(ay)], [0, 1, 0], [-math.sin(ay), 0, math.cos(ay)]]); Rz = np.array([[math.cos(az), -math.sin(az), 0], [math.sin(az), math.cos(az), 0], [0, 0, 1]]); R = Rz@Ry@Rx
    v = [bm.verts.new(Vector(np.array(list(c))+R@(np.array(q)*u))) for q in [(a, b, d) for a in (-.5, .5) for b in (-.5, .5) for d in (-.5, .5)]]
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)): bm.faces.new([v[i] for i in f])
def kulit(nama, F, mat, h=.022, **k):
    from scipy.spatial import Delaunay; from parts.dasar import _dalam; from parts.kulit import bagi; h = .03
    for f in F:
        M = f['M']; L = [M.ke(np.vstack([bagi(c, h) for c in f['k']]))]+[M.ke(np.vstack([bagi(c, h) for c in q])) for q in f.get('lubang', [])]; E = np.vstack(L); lo, hi = E.min(0), E.max(0); g = np.stack(np.meshgrid(np.arange(lo[0], hi[0], h), np.arange(lo[1], hi[1], h), indexing='ij'), -1).reshape(-1, 2); g = g[_dalam(g, L)]; g = g[((g[:, None]-E)**2).sum(2).min(1) > (h*.45)**2] if len(g) else g
        Q = np.vstack([E, g]); Q = Q+np.random.default_rng(1).normal(0, 1e-7, Q.shape); T = Delaunay(Q).simplices; T = T[_dalam(Q[T].mean(1), L)]; catat(nama, M.X(Q), T.tolist(), mat, True)
def bangun(buang=()):
    import parts.kulit as Ku; Ku.kulit = kulit; Kc.jd = jd; C.add_box = kotak_bm; Kc.add_box = kotak_bm; Kc.new_obj = None
    from parts import bodi; F = dict(kap=bodi.kap, spatbor=bodi.spatbor, bumper=bodi.bumper, pintu=bodi.pintu, samping=bodi.samping, mesin=bodi.mesin, buritan=bodi.buritan, kaca=bodi.kaca); bodi.kulit = kulit
    for n in ('aero', 'muka', 'belakang', 'samping_', 'kolong', 'dekal'):
        m = __import__('parts.'+n, fromlist=['x']); F.update(m.BAGIAN); m.jd = jd; m.kulit = kulit
    for n, f in F.items():
        if n in buang: continue
        try: f()
        except Exception as e: b = [x for x in traceback.extract_tb(e.__traceback__) if 'parts' in x.filename or 'gambar' in x.filename]; print('GALAT', n, type(e).__name__, e, ' <- '.join(f'{x.name}:{x.lineno}' for x in b[::-1][:4]))
    for s0, z, R, w, xc in ((0., .340, .340, .310, .830), (C.WB, .3525, .3525, .325, .7775)):          # ban sebagai tabung
        t = np.linspace(0, math.tau, 40, endpoint=False); r = [(R, xc-w/2), (R, xc+w/2-.02), (R-.02, xc+w/2), (.235, xc+w/2), (.225, xc+w/2-.03), (.10, xc+.04), (.001, xc+.04)]; V = np.array([(x, s0+q*math.cos(a), z+q*math.sin(a)) for q, x in r for a in t]); catat('Ban', V, [[i*40+j, i*40+(j+1) % 40, (i+1)*40+(j+1) % 40, (i+1)*40+j] for i in range(6) for j in range(40)], 'Ban', True)
def kamera(k):
    from kurva import K
    if ':' not in k: c = K[k]; return np.array(c['pos']), np.array(c['R']), c['f'], np.array(c['pp']), c['k1'], c['ukuran']
    _, p, t, f = k.split(':'); p, t = (np.array([float(v) for v in q.split(',')])*[1, -1, 1] for q in (p, t)); d = t-p; d /= np.linalg.norm(d); r = np.cross(d, [0, 0, 1.]); r /= np.linalg.norm(r); return p, np.array([r, -np.cross(r, d), d]), float(f)*26, np.array([800., 500.]), 0., [1600, 1000]
def lukis(k, w, bb=None):
    from parts import corak
    pos, R, f, pp, k1, uk = kamera(k); bb = bb or [0, 0, *uk]; sk = w/(bb[2]-bb[0]); W, H = int(w), int((bb[3]-bb[1])*sk); Z = np.full((H, W), 1e9); I = np.full((H, W, 3), 150.); L = np.array([-.45, .55, .70]); L /= np.linalg.norm(L); lap = []
    for lewat_ in (0, 1):
        for nama, V, F, m in FACES:
            if (m in TEMBUS) != bool(lewat_): continue
            q = (V*[1, -1, 1]-pos)@R.T; h = q[:, :2]/np.maximum(q[:, 2:], .05); U = (pp+f*h*(1+k1*(h**2).sum(1))[:, None]-bb[:2])*sk; T = np.array([(g[0], g[i], g[i+1]) for g in F for i in range(1, len(g)-1)])
            if not len(T) or q[:, 2].min() < .1: continue
            P = V[T]*[1, -1, 1]; n = np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]; v = pos-P.mean(1); v /= np.linalg.norm(v, axis=1)[:, None]; n *= np.sign((n*v).sum(1))[:, None]
            c = corak.warna(V[T].mean(1), .004) if m == 'Cat' else np.broadcast_to(WR.get(m, np.array([255., 0, 255.])), (len(T), 3)); hv = v+L; hv /= np.linalg.norm(hv, axis=1)[:, None]; a = .38+.62*np.clip(n@L, 0, 1); c = np.clip(c*a[:, None]+26+90*np.clip((n*hv).sum(1), 0, 1)[:, None]**24, 0, 255)
            A = U[T]; lo = np.floor(A.min(1)).astype(int); hi = np.ceil(A.max(1)).astype(int); ok = np.where((hi[:, 0] >= 0) & (hi[:, 1] >= 0) & (lo[:, 0] < W) & (lo[:, 1] < H))[0]; D = q[T, 2]
            for i in ok:
                x0, y0 = max(lo[i, 0], 0), max(lo[i, 1], 0); x1, y1 = min(hi[i, 0]+1, W), min(hi[i, 1]+1, H); (ax, ay), (bx, by), (cx, cy) = A[i]; de = (by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
                if abs(de) < 1e-9 or x1 <= x0 or y1 <= y0: continue
                X = np.arange(x0, x1)[None]+.5; Y = np.arange(y0, y1)[:, None]+.5; l0 = ((by-cy)*(X-cx)+(cx-bx)*(Y-cy))/de; l1 = ((cy-ay)*(X-cx)+(ax-cx)*(Y-cy))/de; l2 = 1-l0-l1; z = 1/(l0/D[i, 0]+l1/D[i, 1]+l2/D[i, 2]); b = Z[y0:y1, x0:x1]; mk = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6) & (z < b)
                if lewat_: I[y0:y1, x0:x1][mk] = I[y0:y1, x0:x1][mk]*.62+c[i]*.38
                else: b[mk] = z[mk]; I[y0:y1, x0:x1][mk] = c[i]
    return Image.fromarray(np.uint8(I))
if __name__ == '__main__':
    import time, io, contextlib; t = time.time(); A = sys.argv; w = int(A[3]) if len(A) > 3 else 800; bb = next(([float(v) for v in a[6:].split(',')] for a in A if a.startswith('dekat=')), None); buf = io.StringIO()
    with contextlib.redirect_stdout(buf): bangun()
    print('\n'.join(l for l in buf.getvalue().splitlines() if not l.startswith(('alir', 'licin')))); print('bangun %.1fs, %d segitiga' % (time.time()-t, sum(len(f)-2 for x in FACES for f in x[2]))); O = []
    for k in A[2].split(';'):
        g = lukis(k, w, bb); r = [g]
        if ':' not in k and 'polos' not in A: p = Image.open(S+f'l/{k}.png').convert('RGB'); p = p.crop([int(v) for v in bb]) if bb else p; r = [p.resize(g.size, 3), g]
        O.append(r)
    Q = Image.new('RGB', (max(sum(i.width for i in r) for r in O), sum(r[0].height for r in O))); y = 0
    for r in O:
        x = 0
        for i in r: Q.paste(i, (x, y)); x += i.width
        y += r[0].height
    Q.save(S+A[1], quality=88); print(Q.size, 'total %.1fs' % (time.time()-t))
