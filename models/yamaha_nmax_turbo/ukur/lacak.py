"""Pelacak kedalaman: garis dibaca di SATU sudut foto putar, letak 3D-nya dicari dari kecocokan tekstur di sudut tetangga
(kamera terkalibrasi 0,4 piksel) dengan syarat kedalaman berubah mulus sepanjang garis. Satuan meter, (x kanan, s belakang, z atas)."""
import json, math
from pathlib import Path
import cv2, numpy as np
AKAR = Path(__file__).resolve().parent; H = json.loads((AKAR/'nm_kamera.json').read_text()); F, PP = H['f'], np.array(H['pp'])
CAM = {int(k[1:]): (np.array(c['pos']), np.array(c['R'])) for k, c in H['kamera'].items()}
import os
DF = Path(os.environ.get('FOTO_NMAX', 'foto_nmax')); _G = {}
def foto(k):
    if k not in _G: _G[k] = cv2.GaussianBlur(cv2.imread(str(DF/f'k{k:02d}.png'), 0), (0, 0), .7).astype(np.float32)
    return _G[k]
def proy(X, k): p, R = CAM[k]; q = (np.asarray(X)-p)@R.T; return PP+F*q[..., :2]/q[..., 2:]
def arah(uv, k): p, R = CAM[k]; uv = np.asarray(uv, float); d = np.concatenate([(uv-PP)/F, np.ones(uv.shape[:-1]+(1,))], -1)@R; return p, d/np.linalg.norm(d, axis=-1, keepdims=True)
def tri(**fo):
    """Titik dari beberapa sudut: f25=(u,v); akhiran m = bacaan pada sisi cermin (x dibalik)."""
    A = np.zeros((3, 3)); b = np.zeros(3); L = []
    for n, u in fo.items():
        m = n.endswith('m'); k = int(n.strip('fm')); p, d = arah(u, k); s = np.array([-1, 1, 1]) if m else np.ones(3); p, d = p*s, d*s; M = np.eye(3)-np.outer(d, d); A += M; b += M@p; L.append((k, s, u))
    X = np.linalg.solve(A, b); return X, max(np.linalg.norm(proy(X*s, k)-u) for k, s, u in L)
def padat(P, n):
    P = np.atleast_2d(np.array(P, float)); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, L[-1], n); return np.stack([np.interp(t, L, P[:, i]) for i in range(P.shape[1])], 1)
def lacak(k, P, x=(-.4, .4), s=None, tet=(-3, -2, -1, 1, 2, 3), n=None, w=6, halus=.6, langkah=.0024, normal=None, rinci=False):
    """P: titik layar di foto k. x/s: rentang kemungkinan (menentukan rentang kedalaman). -> titik 3D, nilai cocok 0..1"""
    P = np.array(P, float); L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum() if len(P) > 1 else 0; n = n or max(1, int(L/5)+1); Q = padat(P, n) if n > 1 else P[:1]; p, d = arah(Q, k)
    ax = 0 if s is None else 1; rg = x if s is None else s; T0 = [(rg[0]-p[ax])/d[:, ax], (rg[1]-p[ax])/d[:, ax]]; lo = np.minimum(*T0); hi = np.maximum(*T0); m = int(np.ceil((hi-lo).max()/langkah))+1; tt = lo[:, None]+(hi-lo)[:, None]*np.linspace(0, 1, m)[None]
    X = p+d[:, None]*tt[..., None]                       # n,m,3
    fw = CAM[k][1][2]; a = np.arange(-w, w+1, 2); gu, gv = np.meshgrid(a, a); G = np.stack([gu.ravel(), gv.ravel()], 1).astype(float); ref = foto(k); rp = Q[:, None]+G[None]; I0 = cv2.remap(ref, rp[..., 0].astype(np.float32), rp[..., 1].astype(np.float32), 1); wt = np.exp(-(G**2).sum(1)/(2*(w*.6)**2)); wt /= wt.sum()
    I0 = I0-(I0*wt).sum(1, keepdims=True); s0 = np.sqrt((I0**2*wt).sum(1)); _, dg = arah(rp, k); N = [fw]
    for q in ([[1, 0, 0], [0, 1, 0], [0, 0, 1], [.7, .7, 0], [.7, -.7, 0]] if normal is None else [normal]):
        q = np.array(q, float); q /= np.linalg.norm(q); c = q@fw
        if abs(c) > .3: N.append(q*np.sign(c))
    best = np.full((n, m), -1.); W, H_ = ref.shape[1], ref.shape[0]
    for nn in N:
        C = []
        for t in tet:
            j = (k-1+t) % 36+1; Y = p+dg[:, None]*(((X-p)@nn)[..., None]/(dg@nn)[:, None])[..., None]; uv = proy(Y, j).astype(np.float32); I = cv2.remap(foto(j), uv[..., 0].reshape(n*m, -1), uv[..., 1].reshape(n*m, -1), 1, borderMode=cv2.BORDER_CONSTANT, borderValue=255).reshape(n, m, -1)
            I = I-(I*wt).sum(-1, keepdims=True); si = np.sqrt((I**2*wt).sum(-1)); C.append((I*I0[:, None]*wt).sum(-1)/(si*s0[:, None]+2.))
        C = np.sort(np.array(C), 0)[::-1]; best = np.maximum(best, C[:max(2, int(len(tet)*.6))].mean(0))
    E = 1-best
    if n == 1: j = [int(E[0].argmin())]
    else:                                             # jalur kedalaman mulus
        S = E.copy(); B = np.zeros((n, m), int); st = np.arange(-14, 15); ds = np.linalg.norm(np.diff(Q, axis=0), axis=1)
        for i in range(1, n):
            K = np.full((len(st), m), 9e9)
            for q, h in enumerate(st): lo_, hi_ = max(0, h), min(m, m+h); K[q, lo_:hi_] = S[i-1, lo_-h:hi_-h]+halus*(h*langkah*1000/max(ds[i-1]*1.59, 2))**2*.05
            b = K.argmin(0); B[i] = b; S[i] = E[i]+K[b, np.arange(m)]
        j = [int(S[-1].argmin())]
        for i in range(n-1, 0, -1): j.append(int(j[-1]-st[B[i][j[-1]]]))
        j = j[::-1]
    j = np.array(j); o = j.astype(float); ii = np.arange(n); ok = (j > 0) & (j < m-1); e0, e1, e2 = E[ii, np.maximum(j-1, 0)], E[ii, j], E[ii, np.minimum(j+1, m-1)]; de = e0-2*e1+e2; o[ok] += np.clip(.5*(e0-e2)[ok]/np.maximum(de[ok], 1e-6), -.5, .5)
    tf = lo+(hi-lo)*o/(m-1); Y = p+d*tf[:, None]; c = best[ii, j]
    return (Y, c, Q) if rinci else (Y, c)
def jepit(k, P, r=4, pen=.35):
    """Tarik garis bacaan mata ke tepi (gradien terkuat) terdekat, paling jauh r piksel; ujung ikut."""
    P = np.array(P, float)
    if len(P) < 2 or r <= 0: return P
    L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum(); n = max(6, int(L/3)); Q = padat(P, n); T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)+1e-9; N = np.stack([-T[:, 1], T[:, 0]], 1); h = np.arange(-r, r+.01, .5); I = foto(k)
    S = lambda d: cv2.remap(I, (Q[:, None]+N[:, None]*(h[None, :, None]+d))[..., 0].astype(np.float32), (Q[:, None]+N[:, None]*(h[None, :, None]+d))[..., 1].astype(np.float32), 1)
    g = np.abs(S(1.)-S(-1.)); g = cv2.blur(g, (1, 5)); g = g/(g.max(1, keepdims=True)+4); E = -g+.12*(h/r)**2; m = len(h); C = E.copy(); B = np.zeros((n, m), int); K = pen*np.abs(h[:, None]-h[None])
    for i in range(1, n): X = C[i-1][:, None]+K; B[i] = X.argmin(0); C[i] = E[i]+X.min(0)
    j = [int(C[-1].argmin())]
    for i in range(n-1, 0, -1): j.append(int(B[i][j[-1]]))
    o = h[j[::-1]]; o = np.convolve(np.pad(o, 2, 'edge'), np.ones(5)/5, 'valid'); return Q+N*o[:, None]
def rapikan(Y, c, d=5):
    """Polinom berbobot terhadap panjang garis, buang yang meleset."""
    n = len(Y); 
    if n < 4: return Y
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Y, axis=0), axis=1))]; t = 2*L/L[-1]-1; w = np.clip(c, .05, 1)**2; d = min(d, n//3)
    for _ in range(5): V = np.polynomial.chebyshev.chebvander(t, d); K = np.linalg.lstsq(V*w[:, None], Y*w[:, None], rcond=None)[0]; e = np.linalg.norm(V@K-Y, axis=1); w = np.clip(c, .05, 1)**2/(1+(e/.002)**2)
    return V@K
