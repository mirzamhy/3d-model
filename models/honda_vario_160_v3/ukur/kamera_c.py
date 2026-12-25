"""Kamera foto vario_abs_01 (ABS putih doff Indonesia, sisi kiri) dari titik yang sudah terukur."""
import json, math, numpy as np
from pathlib import Path
from scipy.optimize import least_squares
H = Path(__file__).resolve().parent; D = json.loads((H/'hasil.json').read_text()); T = D['titik']; k = 1280/1043
# piksel pada salinan lebar 1043
Pk = dict(uw_telinga=(537,468),drl_ats_luar=(447,507),drl_ujung=(262,590),sy_telinga=(542,605),sy_ujung_bwh=(300,793),sy_lampu_bwh=(170,742),lampu_luar=(286,638),pl_blk=(493,770),
 uc_bwh_dpn=(337,1015),uc_ats_blk=(430,905),kaca_ujung=(172,543),rs_ujung=(657,683),rs_takik=(833,695),hidung=(72,648),kaca_atas_t=(295,375))
Hk = dict(gagang_ujung=(708,465),spion_luar=(838,322),spion_dalam=(712,318),tuas_ujung=(697,530))
Rk = {('F',0,0,.2578):None}
W, Hh = 1280, 1473
cas = math.radians(26.5); axd = np.array([0, math.sin(cas), math.cos(cas)]); axp = np.array([0,-.085,0.])
def rod(r):
    t=np.linalg.norm(r); 
    if t<1e-12: return np.eye(3)
    q=r/t; K=np.array([[0,-q[2],q[1]],[q[2],0,-q[0]],[-q[1],q[0],0]]); return np.eye(3)+math.sin(t)*K+(1-math.cos(t))*K@K
def basis(p, tgt, roll):
    f=tgt-p; f/=np.linalg.norm(f); r=-np.cross(f,[0,0,1.]); r/=np.linalg.norm(r); d=-np.cross(r,f)*-1
    d=np.cross(f,r); d=-d if d[2]>0 else d
    c,s=math.cos(roll),math.sin(roll); return np.array([c*r+s*d, -s*r+c*d, f])
def proj(q, X, h=False):
    p=q[:3]; R=basis(p,q[3:6]*[1,1,1],q[6]); 
    if h: X=axp+rod(axd*q[8])@(X-axp)
    c=R@(X-p); return np.array([W/2+q[7]*1000*c[0]/c[2], Hh/2+q[7]*1000*c[1]/c[2]])
def res(q):
    o=[]
    for n,(u,v) in Pk.items(): o.append(proj(q,np.array(T[n]))-[W-u*k,v*k])
    for n,(u,v) in Hk.items(): o.append(proj(q,np.array(T[n]),True)-[W-u*k,v*k])
    return np.concatenate(o)
best=None
for az in (30,45):
  for ds in (2.0,2.8):
    for st in (-.5,.5):
      a=math.radians(az); q0=np.array([ds*math.sin(a),.3-ds*math.cos(a),1.5,0,.4,.6,0,1.5,st])
      r=least_squares(lambda q:np.r_[res(q),(q[4]-.4)*3],q0,loss='soft_l1',f_scale=6,max_nfev=200)
      if best is None or r.cost<best.cost: best=r
q=best.x; e=res(q).reshape(-1,2); print('biaya',round(best.cost,1),'pos',q[:3].round(2),'f',round(q[7]*1000),'setang',round(math.degrees(q[8]),1))
for n,x in zip(list(Pk)+list(Hk),e): print(n,x.round(0),end=' | ')
print('\nRMS',np.sqrt((e**2).mean()).round(1))
D['kamera']['C']=dict(pos=q[:3].tolist(),R=basis(q[:3],q[3:6],q[6]).tolist(),f=q[7]*1000,setang=q[8],ukuran=[W,Hh],cermin=True)
(H/'hasil.json').write_text(json.dumps(D,indent=1))
