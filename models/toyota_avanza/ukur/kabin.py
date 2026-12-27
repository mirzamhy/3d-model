"""Kalibrasi kamera kabin (Kf Kl Kr Kb Kd satu pusat; I7 dan I4 bebas) dan titik dasbor lewat kesetaraan cermin + patokan bodi luar."""
import json,sys,numpy as np
from pathlib import Path
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Ro
A=Path(__file__).parent.parent/'data'
a7,a4=1/1.4864,1.00917
# nama: x-tanda, {foto:(u,v)}; pasangan cermin memakai titik yang sama
Q={}
def t(n,sx,**k):Q.setdefault(n,[]).append((sx,k))
s7=lambda u,v:(u*a7,v*a7);s4=lambda u,v:(u*a4,v*a4)
t('hu_a',-1,Kf=(522.3,537.3),I7=s7(776,323),I4=s4(981,408));t('hu_a',1,Kf=(695,538),I7=s7(1079,322),I4=s4(1390,399))
t('hu_b',-1,Kf=(522.3,640.4),I7=s7(778,503),I4=s4(985,635));t('hu_b',1,Kf=(696.3,641.7),I7=s7(1079,500),I4=s4(1391,634))
t('vt_a',-1,Kf=(482,660.2),I7=s7(733,531),I4=s4(918,675));t('vt_a',1,Kf=(742.1,662.2),I7=s7(1126,530),I4=s4(1465,664))
t('vt_b',-1,Kf=(522.3,703.2),I7=s7(800,588),I4=s4(990,757));t('vt_b',1,Kf=(699.8,702),I7=s7(1058,588),I4=s4(1385,752))
t('hz',0,Kf=(606.9,680.6),I7=s7(927,553),I4=s4(1190,709))
t('vs_u',-1,Kf=(92.8,634.9),I7=s7(106,488),I4=s4(78,650));t('vs_u',1,Kf=(1114.8,637),I7=s7(1743,480),I4=s4(2290,597))
t('vs_t',-1,Kf=(109.2,609.6),I7=s7(122,450),I4=s4(100,600));t('vs_t',1,Kf=(1099,611.3),I7=s7(1715,443),I4=s4(2255,550))
t('vs_l',-1,Kf=(112.6,658.8),I7=s7(140,520),I4=s4(122,693));t('vs_l',1,Kf=(1100.8,657),I7=s7(1712,510),I4=s4(2250,640))
t('vs_i',-1,Kf=(204.8,664.3),I7=s7(290,533),I4=s4(322,710));t('vs_i',1,Kf=(1015.6,661))
t('ws',-1,Kf=(300.4,531.1),I7=s7(340,275),I4=s4(400,403));t('ws',1,Kf=(920.5,535.2),I7=s7(1520,272),I4=s4(1985,372))
t('gr',-1,Kf=(219.8,539.3),I7=s7(238,316),I4=s4(255,432));t('gr',1,Kf=(1003.3,542.9),I7=s7(1630,316),I4=s4(2125,397))
t('ld_a',2,Kf=(290.1,626),I7=s7(412,478),I4=s4(492,620));t('ld_b',2,Kf=(404.1,629.4),I7=s7(590,482),I4=s4(735,622));t('ld_c',2,Kf=(332.5,568.7),I7=s7(468,365),I4=s4(565,492));t('ld_d',2,Kf=(440.3,565.3),I7=s7(633,362),I4=s4(792,480))
t('pl',-1,Kf=(503.8,720.2),I7=s7(769,613),I4=s4(977,800));t('pl',1,Kf=(710,723.7),I7=s7(1084,615),I4=s4(1413,793))
t('ac_a',-1,Kf=(531.1,747.5),I7=s7(817,647),I4=s4(1040,852));t('ac_a',1,Kf=(682.7,751),I7=s7(1037,648))
t('ac_b',-1,Kf=(532.5,795.3),I7=s7(820,712));t('ac_b',1,Kf=(682.7,798.7),I7=s7(1037,716))
t('start',2,Kf=(662.4,848.4),I7=s7(1002,773));t('emb',2,Kf=(972.9,765.6),I7=s7(1452,682))
t('spd',2,Kf=(913.8,653.7),I7=s7(1420,515),I4=s4(1866,650));t('bin',2,Kf=(727.5,575.3),I7=s7(1133,385),I4=s4(1467,490))
0 and t('sen',0,I7=s7(925,268),I4=s4(1188,375))
# patokan bodi luar (sudah terukur): titik tetap
T=[('Kl',(577,245),(-.634,1.477,1.494)),('Kl',(611,581),(-.763,1.437,1.108)),('Kl',(399,242),(-.631,1.636,1.493)),('Kl',(456,570),(-.761,1.612,1.110)),('Kl',(1037,501),(-1.012,.690,1.205)),
   ('Kr',(668,247),(.634,1.477,1.494)),('Kr',(627.6,583),(.763,1.437,1.108)),('Kr',(812,242),(.631,1.636,1.493)),('Kr',(772,577),(.761,1.612,1.110)),('Kr',(177,501),(1.012,.690,1.205)),
   ('Kb',(450,447),(.545,3.350,1.30)),('Kb',(776,447),(-.545,3.350,1.30)),('Kb',(615,394),(0,3.315,1.452))]
sys.path.insert(0,str(A.parent))
from scipy.interpolate import LinearNDInterpolator
_kd=np.load(sys.argv[1])['Kaca_Depan'];KD=LinearNDInterpolator(_kd[:,:2],_kd[:,2])
N=list(Q);KK=['Kf','Kl','Kr','Kb','I7','I4']
R0=np.array([[1,0,0],[0,0,-1],[0,1,0.]])                       # menghadap depan
yaw={'Kf':0,'Kl':90,'Kr':-90,'Kb':180,'I7':0,'I4':0}
def buka(p):
    K={};p=np.r_[[np.log(605.5)],p[1:7],p[4:7],p[4:7],p[4:7],p[7:]];f=np.exp(p[0]);C=p[1:4]
    i=4
    for k in KK:
        R=R0@Ro.from_euler('z',yaw[k],degrees=True).as_matrix().T@Ro.from_rotvec(p[i:i+3]).as_matrix();i+=3;K[k]=dict(f=f,pos=C,R=R,pp=np.array([605.5,454.]))
    K['I7'].update(f=np.exp(p[i]),pos=p[i+1:i+4]);i+=4;K['I4'].update(f=np.exp(p[i]),pos=p[i+1:i+4],pp=np.array([1211.,p[i+4]]));i+=5;K['I7']['k']=p[i];K['I4']['k']=p[i+1];i+=2
    return K,p[i:].reshape(-1,3)
def pr(v,P):q=v['R']@(np.array([P[0],-P[1],P[2]])-v['pos']);w=q[:2]/max(q[2],.05);return v['pp']+v['f']*w*(1+v.get('k',0)*(w@w))
def sisa(p,rinci=False):
    K,X=buka(p);r=[];L=[]
    for n,x in zip(N,X):
        for sx,d in Q[n]:
            P=x*[1,1,1] if sx==2 else np.array([sx*abs(x[0]) if sx else 0,x[1],x[2]])
            for k,uv in d.items():e=(pr(K[k],P)-uv)*(1 if k!='I4' else .6);r+=list(e);L.append((n,sx,k,e))
        if Q[n][0][0]==0:r.append(x[0]*100)
    for k,uv,P in T:e=(pr(K[k],np.array(P))-uv)*.35;r+=list(e);L.append(('T',0,k,e))
    r+=list((np.array(K['Kf']['pos'])[:1])*60);r+=[(np.linalg.norm(X[N.index('hu_a')][:1])*2-.228)*300]
    w=X[N.index('ws')];kz=KD(abs(w[0]),w[1]);r+=[float((w[2]-kz)*600) if np.isfinite(kz) else (w[1]-.3)*300,(p[13]-np.log(870))/.15*2,(p[17]-np.log(1615))/.2*2]
    i=N.index;r+=[(X[i('hu_b')][1]-X[i('hu_a')][1]-.012)*250,(X[i('ac_b')][1]-X[i('ac_a')][1]-.012)*250,(X[i('ld_b')][1]-X[i('ld_a')][1])*250,(X[i('ld_c')][1]-X[i('ld_d')][1])*200,(X[i('vt_b')][1]-X[i('hz')][1])*150,(X[i('vt_b')][2]-X[i('vt_a')][2]+.045)*0,(X[i('hu_a')][0]-X[i('hu_b')][0])*400,(p[18]-454)*.01,K['I7']['k']*20,K['I4']['k']*20]
    return L if rinci else np.array(r)
if __name__=='__main__':
    X0=[];SA=dict(hu_a=.60,hu_b=.62,vt_a=.62,vt_b=.64,hz=.64,vs_u=.62,vs_t=.60,vs_l=.62,vs_i=.60,ws=.30,gr=.42,ld_a=.55,ld_b=.55,ld_c=.45,ld_d=.45,pl=.68,ac_a=.68,ac_b=.70,start=.74,emb=.85,spd=.62,bin=.60,sen=.35)
    for n in N:
        u,v=Q[n][0][1].get('Kf',(606,531));d=1.411-SA[n];x=np.array([(u-605)/600*d,SA[n],1.294-(v-454)/600*d]);x[0]=abs(x[0]) if Q[n][0][0]in(-1,1) else x[0];X0.append(x)
    p0=np.r_[np.log(600),0,-1.411,1.294,np.zeros(9),np.log(870),0,-1.65,1.35,np.log(1615),0,-1.6,1.35,454,0,0,np.ravel(X0)]
    s=least_squares(sisa,p0,loss='soft_l1',f_scale=3,x_scale='jac',max_nfev=150);K,X=buka(s.x);print('biaya',s.cost,s.nfev)
    for k,v in K.items():print(k,'f',round(v['f'],1),'pos',v['pos'].round(3),'pp',v['pp'].round(0),'arah',(v['R'][2]).round(3))
    for n,x in zip(N,X):print(n,x.round(3))
    for l in sisa(s.x,True):
        if abs(l[3]).max()>4:print(l[0],l[1],l[2],l[3].round(1))
    D=json.load(open(A/'kamera.json'))
    for k,v in K.items():w=dict(k=float(v.get('k',0)),f=float(v['f']),pp=v['pp'].tolist(),pos=np.array(v['pos']).tolist(),R=v['R'].tolist());D['kamera'][k]=w
    if '--simpan' in sys.argv:json.dump(D,open(A/'kamera.json','w'));json.dump({n:x.tolist() for n,x in zip(N,X)},open(A/'kabin.json','w'),indent=0)
