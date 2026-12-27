"""Tepi belakang spoiler: untuk tiap |x| cari (s,z) yang jatuh di garis F8, F5, F4. Simpan data/spoiler.json."""
import json,numpy as np
from kam import *
G=dict(F8=[(238,112),(252,99),(270,90),(285,84),(300,80),(350,78),(400,76),(500,75),(600,75)],F5=[(300,49),(380,50),(450,54),(505,59),(560,66),(620,86),(665,108),(685,130)],F4=[(598,127),(625,110),(650,102),(672,96),(760,89),(870,92)])
S=dict(F8=-1,F5=1,F4=-1);G={k:np.array(v,float) for k,v in G.items()}
def e(k,p):
    q=proy(k,[p[0]*S[k],p[1],p[2]])[0];L=G[k];return q[1]-np.interp(q[0],L[:,0],L[:,1]) if L[0,0]-3<=q[0]<=L[-1,0]+3 else None
O=[]
for x in np.arange(0,.56,.04):
    b=None
    for s in np.arange(2.60,2.95,.0025):
        for z in np.arange(1.25,1.44,.0025):
            r=[v for v in(e(k,(x,s,z)) for k in G) if v is not None]
            if len(r)>1:
                c=np.mean(np.square(r))-.0
                if b is None or c<b[0]:b=(c,s,z,len(r))
    print(round(x,2),b and np.round(b,3).tolist());O.append((x,*b[1:3])) if b else None
json.dump(np.array(O).tolist(),open('../data/spoiler.json','w'))
def tri(*L):
    A=np.zeros((3,3));b=np.zeros(3)
    for f,uv,k in L:
        p=di(f,[uv],s=.2)[0]*[k,1,1];q=di(f,[uv],s=1.2)[0]*[k,1,1];d=(q-p)/np.linalg.norm(q-p);M=np.eye(3)-np.outer(d,d);A+=M;b+=M@p
    return np.linalg.solve(A,b).round(3)
print('takik',tri(('F8',(300,81),-1),('F5',(509,59),1),('F4',(671,95),-1)))
print('ujung F9+F8',tri(('F9',(1664,36),-1),('F8',(241,108),-1)),tri(('F9',(1650,60),-1),('F8',(234,128),-1)))
print('skirt depan bawah',tri(('F9',(838,652),-1),('F3',(1742,1163),-1)),'atas',tri(('F9',(836,590),-1),('F3',(1745,1063),-1)))
print('skirt belakang',di('F9',[(1535,516),(1527,554),(1200,592),(1200,561)],x=-.83).round(3).tolist())
print('antena',di('F8',[(590,25)],x=0),di('F4',[(701,30),(701,55)],x=0).round(3).tolist())
