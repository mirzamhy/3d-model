"""Behel, spakbor belakang, rumah pelat, reflektor, pelat, kait jok. Titik dari pasangan foto B+S dan R."""
import math
import bmesh, numpy as np
from mathutils import Vector
from .common import B, new_obj, add_box, add_tube, catmull, ellipse_2d, rounded_rect_2d
from .alat import bulat, baut, putar, _geser
from .bantu import baca, sisi, cor, cekung, papan
def cincin(bm, R, tutup=True):
    V = [[bm.verts.new(p) for p in r] for r in R]; n = len(R[0])
    for a, b in zip(V, V[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i+1) % n], b[(i+1) % n], b[i]))
    if tutup: bm.faces.new(V[0]); bm.faces.new(V[-1])
def behel():
    """Penampang (atas-dalam, atas-luar, bawah-luar, bawah-dalam) dihaluskan sepanjang jalur, dicerminkan."""
    b = lambda q, x: baca('SB', q, x); T = []
    #        titik atas foto, titik bawah foto, x atas luar, x bawah luar, tebal
    for t, w, xa, xb, th in (((157,236),(161,262),.1465,.1475,.012), ((176,222),(178,284),.1480,.1505,.019), ((235,204),(235,291),.1480,.1525,.022), ((325,176),(325,294),.1430,.1515,.023), ((420,143),(420,247),.1330,.1450,.024), ((505,113),(505,203),.1190,.1335,.025)):
        (s0, z0), (s1, z1) = b(t, xa), b(w, xb); T.append([(xa, s0, z0), (xb, s1, z1), th, 0.])
    T += [[(.0990, 1.3870, .7820), (.1080, 1.3890, .7570), .026, .35], [(.0740, 1.4080, .7895), (.0790, 1.4060, .7690), .027, .7], [(.0400, 1.4210, .7950), (.0420, 1.4185, .7780), .028, .93], [(.0, 1.4265, .7975), (.0, 1.4240, .7820), .028, 1.]]
    A = np.array([[*a, *c, d, e] for a, c, d, e in T]); A = np.array(catmull_nd(A, 6)); A = np.vstack([A, (A[:-1]*[-1, 1, 1, -1, 1, 1, 1, 1])[::-1]]); G = np.gradient(.5*(A[:, :3]+A[:, 3:6]), axis=0); R = []
    for r, g in zip(A, G):
        a, c = r[:3], r[3:6]; n = np.array([-g[1], g[0], 0.]); n /= np.linalg.norm(n); n = -n if n[0]*(a[0]+1e-9)+n[1]*(a[1]-1.20) < 0 else n; th = r[6]; up = np.array([0, 0, .0075*r[7]]); q = [a-n*th+up, a, c, c-n*th*.80]; o = []
        for i in range(4):             # sudut dibulatkan 4 mm
            p, u, v = q[i], q[i-1], q[(i+1) % 4]; du, dv = u-p, v-p; k = min(.0045, .42*np.linalg.norm(du), .42*np.linalg.norm(dv)); du, dv = p+du/np.linalg.norm(du)*k, p+dv/np.linalg.norm(dv)*k
            o += [du*(1-t)**2+p*2*t*(1-t)+dv*t*t for t in (0, .25, .5, .75, 1)]
        R.append(o)
    # ujung depan membulat
    def tumpul(r, d): m = np.mean(r, 0); return [[m+(p-m)*k+np.array([0, -1, 0])*e for p in r] for k, e in ((.45, .0052), (.72, .0042), (.90, .0022))]
    R = tumpul(R[0], 1)+R+tumpul(R[-1], -1)[::-1]; bm = bmesh.new(); cincin(bm, [[B(*p) for p in r] for r in R]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); new_obj('Behel', bm, 'Satin_Hitam', sharp_angle=50)
    h = bmesh.new(); bt = bmesh.new(); add_box(h, B(0, 1.285, .7220), (.200, .130, .0120), (0, 0, 0), bev=.005); add_tube(h, catmull([B(0, 1.325, .726), B(0, 1.360, .752), B(0, 1.396, .784)], 5), rounded_rect_2d(.110, .012, .004, 3), up_hint=Vector((0, 0, 1)))
    for sx in (1, -1):
        for s, z in ((1.245, .7250),): add_box(h, B(sx*.106, s, z-.004), (.046, .034, .016), (0, 0, 0), bev=.004); baut(bt, B(sx*.104, s, z+.004), Vector((0, 0, 1)), .0068, .0050, 'hex')
    new_obj('Dudukan_Behel', h, 'Plastik', sharp_angle=36); new_obj('Baut_Behel', bt, 'Baut_Seng', sharp_angle=30)
def catmull_nd(P, n):
    O = []; m = len(P)
    for i in range(m-1):
        a, b, c, d = P[max(i-1, 0)], P[i], P[i+1], P[min(i+2, m-1)]
        for k in range(n): t = k/n; O.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
    return O+[P[-1]]
def spakbor():
    """Lidah berpenampang U: punggung (garis rusuk belakang) dan bibir depan terbaca di foto R."""
    S = [(1.300,.590,1.230,.556,.130),(1.385,.585,1.300,.543,.129),(1.432,.5565,1.340,.5235,.124),(1.4567,.5165,1.376,.499,.116),(1.4850,.4740,1.412,.4665,.108),(1.5170,.4300,1.451,.4285,.100),(1.5605,.3870,1.515,.3640,.090),(1.5923,.3480,1.565,.3200,.083),(1.6130,.3040,1.604,.2965,.074)]
    A = np.array(catmull_nd(np.array(S), 6)); L = []
    for s0, z0, s1, z1, w in A:
        q = [np.array(p) for p in ((w*1.00, s1, z1), (w*1.0, s0*.80+s1*.20, z0*.80+z1*.20), (w*.90, s0, z0), (w*.45, s0+.006, z0+.004), (0, s0+.008, z0+.005))]; q = catmull_nd(np.array(q), 5); q = q+[p*[-1, 1, 1] for p in q[:-1]][::-1]; L.append(q)
    L = np.array(L); gu = np.gradient(L, axis=0); gv = np.gradient(L, axis=1); N = np.cross(gu, gv); N /= np.maximum(np.linalg.norm(N, axis=2), 1e-9)[..., None]; N *= np.sign(N[len(N)//2, N.shape[1]//2, 1]); I = L-N*.0030; bm = bmesh.new(); a = [[bm.verts.new(B(*p)) for p in r] for r in L]; b = [[bm.verts.new(B(*p)) for p in r] for r in I]; m, n = len(a), len(a[0])
    for i in range(m-1):
        for j in range(n-1): bm.faces.new((a[i][j], a[i][j+1], a[i+1][j+1], a[i+1][j])); bm.faces.new((b[i][j], b[i+1][j], b[i+1][j+1], b[i][j+1]))
    kl = [(i, 0) for i in range(m)]+[(m-1, j) for j in range(1, n)]+[(i, n-1) for i in range(m-2, -1, -1)]+[(0, j) for j in range(n-2, 0, -1)]
    for (i, j), (k, l) in zip(kl, kl[1:]+kl[:1]): bm.faces.new((a[i][j], b[i][j], b[k][l], a[k][l]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); new_obj('Spakbor_Belakang', bm, 'Plastik', sharp_angle=36)
    # rumah lampu pelat: leher, badan, topi dengan celah dan sekrup
    h = bmesh.new(); g = bmesh.new(); bt = bmesh.new(); f = sisi(0, 1); b1 = lambda q, x=.055: baca('SB', q, x)
    tb = lambda P, w0, w1, r=.0022: [cor(h, f, bulat(b1(P), r, 4), (), -w0, w0, .0014, .0014)]
    tb([(700,585),(770,590),(845,596),(882,608),(886,668),(850,682),(745,692),(700,640)], .0560, 0); tb([(889,609),(925,612),(937,624),(937,656),(924,665),(889,668)], .0590, 0); cor(g, f, bulat(b1([(870,609),(895,609),(895,667),(870,667)]), .001, 2), (), -.0545, .0545, .001, .001)
    tb([(725,660),(850,680),(852,764),(832,788),(812,812),(757,775),(735,705)], .0480, 0)
    s, z = b1((912,611)); [baut(bt, B(sx*.047, s, z-.001), Vector((0, 0, 1)), .0034, .0016, 'plus') for sx in (1, -1)]
    new_obj('Rumah_Lampu_Pelat', h, 'Plastik', sharp_angle=36); new_obj('Celah_Rumah_Pelat', g, 'Gelap', sharp_angle=36)
    r = bmesh.new(); cor(r, f, bulat(b1([(856,694),(869,696),(867,759),(854,762)], .036), .0012, 3), (), -.0370, .0370, .0012, .0012); new_obj('Reflektor_Belakang', r, 'Reflektor_Merah', sharp_angle=36)
    # pelat pajangan HONDA di dudukannya: tepi atas dan bawah dari foto
    p0, p1 = np.array((1.5637, .4465)), np.array((1.5870, .3945)); d = p1-p0; l = np.linalg.norm(d); d /= l; n = np.array((-d[1], d[0])); c = (p0+p1)/2; X = lambda a, v, k=0.: B(-a*-1, c[0]-d[0]*v+n[0]*k, c[1]-d[1]*v+n[1]*k); q = bmesh.new()
    cor(q, X, bulat([(-.095, -l/2), (.095, -l/2), (.095, l/2), (-.095, l/2)], .003, 4), (), -.0024, 0, .0006, .0006); new_obj('Pelat_Dasar', q, 'Hitam_Kilap', sharp_angle=36); papan('Pelat_Honda', lambda a, v, k=0.: X(a, v, .0006+k), .188, l-.002, 'Pelat_Honda')
    u = bmesh.new(); cor(u, f, bulat([(1.492, .456), (1.561, .445), (1.584, .396), (1.566, .376), (1.535, .400)], .004, 3), (), -.030, .030, .002, .002); new_obj('Dudukan_Pelat', u, 'Plastik', sharp_angle=36)
    for sx in (1, -1): baut(bt, X(sx*.086, 0, .0006), X(0, 0, 1)-X(0, 0, 0), .0040, .0022, 'plus')
    new_obj('Baut_Pelat', bt, 'Baut_Seng', sharp_angle=30)
def kait():
    """Kait jok di bawah moncong jok (foto G3): rumah hitam persegi, kait krom, tombol bulat di bawahnya."""
    from .panel import tri
    from .bantu import px
    h = bmesh.new(); k = bmesh.new(); v, q = px('G3', 340, 579); c = tri(G=q, x=0.); f = lambda a, v, n=0.: B(a, .6010-n, .5575+v)
    cor(h, f, bulat([(-.034, -.0185), (.034, -.0185), (.036, .0165), (-.036, .0165)], .004, 4), [bulat([(-.026, -.0050), (.026, -.0050), (.026, .0120), (-.026, .0120)], .002, 3)], -.0220, .0075, .001, .0016); cor(h, f, bulat([(-.030, -.012), (.030, -.012), (.030, .013), (-.030, .013)], .002, 3), (), -.0220, -.0110, 0, 0)
    add_tube(k, catmull([f(-.020, .012, -.004), f(-.019, .001, .001), f(-.010, -.0005, .002), f(.010, -.0005, .002), f(.019, .001, .001), f(.020, .012, -.004)], 6), ellipse_2d(.0030, .0030, 12)); putar(h, B(0, c[1]+.010, c[2]), B(0, -1, 0)-B(0, 0, 0), [(0, .0052), (.0110, .0052), (.0122, .0040), (.0112, .0030)], 24)
    new_obj('Kait_Jok', h, 'Plastik', sharp_angle=36); new_obj('Kait_Jok_Krom', k, 'Krom', sharp_angle=50)
def bibir():
    """Bibir bodi yang melipat ke bawah jok + bak hitam penutup rongga (di foto S tampak sebagai jalur gelap di bawah jok)."""
    from . import bodi_belakang as bb
    from .permukaan import objek
    kb, kk = bb.K['blk'], bb.K['kolom']; u = np.linspace(0, 1, 400); a = kb.p(np.stack([u, u*0], 1)); c = kk.p(np.stack([u, u*0], 1)); s = np.linspace(.618, 1.335, 92); a = a[np.argsort(a[:, 1])]; c = c[np.argsort(c[:, 1])]
    g = lambda K_, j, s: np.interp(s, K_[:, 1], K_[:, j]); w = np.clip((s-a[:, 1].min()-.002)/.02, 0, 1); lx, lz = (g(c, j, s)*(1-w)+g(a, j, s)*w for j in (0, 2)); bw = np.array(bb.BW); dx, dz = np.interp(s, bw[:, 1], bw[:, 0])-.012, np.interp(s, bw[:, 1], bw[:, 2])+.004; dx = np.minimum(dx, lx-.003)
    P = []
    for t in np.linspace(0, 1, 7): k = math.sin(t*math.pi/2); m = 1-math.cos(t*math.pi/2); P.append(np.stack([(lx-.0012)*(1-m)+dx*m, s, (lz-.0012)*(1-k)+dz*k], 1))
    P = np.array(P); bm = bmesh.new()
    for sx in (1, -1):
        V = [[bm.verts.new(B(x*sx, y, z)) for x, y, z in r] for r in P]
        for i in range(6):
            for j in range(len(s)-1): bm.faces.new((V[i][j], V[i][j+1], V[i+1][j+1], V[i+1][j]))
    bm.normal_update(); bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.normal.z < 0]); new_obj('Bibir_Jok', bm, 'Cat', sharp_angle=50)
    h = bmesh.new(); L = P[-1]; V = [[h.verts.new(B(x*k, y, z-.002-.03*(1-abs(k)**4))) for k in np.linspace(-1, 1, 9)] for x, y, z in L]
    for r, q in zip(V, V[1:]):
        for i in range(8): h.faces.new((r[i], r[i+1], q[i+1], q[i]))
    h.normal_update(); bmesh.ops.reverse_faces(h, faces=[f for f in h.faces if f.normal.z < 0]); new_obj('Bak_Jok', h, 'Plastik', sharp_angle=60)
def spakbor_dalam():
    """Lembar hitam di atas ban belakang: dinding depan, atap, dan sayap samping. Menutup pandangan tembus ke sisi lain."""
    from .common import catmull
    P = catmull([Vector((0, *q)) for q in ((.948,.372),(.946,.440),(.962,.520),(1.010,.566),(1.090,.582),(1.200,.588),(1.310,.588),(1.400,.578))], 8); bm = bmesh.new(); R = []; w = .132
    for p in P:
        s, z = p.y, p.z; w = .132-.047*max(0., min(1., (s-1.14)/.20)); t_ = .012+.080*max(0., min(1., (1.17-s)/.10))*max(0., min(1., (z-.44)/.08)); o = []
        for x, dz in ((-w-.006, -t_), (-w-.004, -.010), (-w+.004, 0), (-w*.5, .002), (0, .003), (w*.5, .002), (w-.004, 0), (w+.004, -.010), (w+.006, -t_)): o.append(B(x, s, z+dz))
        R.append(o)
    V = [[bm.verts.new(p) for p in o] for o in R]
    for a, c in zip(V, V[1:]):
        for j in range(8): bm.faces.new((a[j], a[j+1], c[j+1], c[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); new_obj('Spakbor_Dalam', bm, 'Gelap', solidify=.0020, sharp_angle=40)
def bangun(): behel(); spakbor(); kait(); bibir(); spakbor_dalam()
