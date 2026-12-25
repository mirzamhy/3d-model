import cv2,numpy as np,os
D='foto_nmax/';N=36
OFF={k:(395,110 if k<=12 else 180) for k in range(1,37)}
s=cv2.SIFT_create(nfeatures=9000,contrastThreshold=.012,edgeThreshold=14)
F={}
for k in range(1,N+1):
    g=cv2.imread(f'{D}f{k:02d}.jpg',0);kp,d=s.detectAndCompute(g,None);p=np.array([a.pt for a in kp],np.float32)
    d=np.sqrt(d/(d.sum(1,keepdims=True)+1e-9));F[k]=(p,d.astype(np.float32))
bf=cv2.BFMatcher(cv2.NORM_L2);M=[]
for k in range(1,N+1):
    for st in (1,2):
        j=(k-1+st)%N+1;m=bf.knnMatch(F[k][1],F[j][1],2);g=[(a.queryIdx,a.trainIdx) for a,b in m if a.distance<.78*b.distance]
        g=np.array(g);a=F[k][0][g[:,0]]+OFF[k];b=F[j][0][g[:,1]]+OFF[j]
        ok=np.abs(a[:,1]-b[:,1])<45*st
        g,a,b=g[ok],a[ok],b[ok]
        E,msk=cv2.findFundamentalMat(a,b,cv2.USAC_MAGSAC,1.0,.999,20000)
        i=msk.ravel()>0;M.append((k,j,g[i]));
        if st==1:print(k,j,len(g),int(i.sum()),end=' | ')
import pickle;pickle.dump(dict(p={k:F[k][0]+OFF[k] for k in F},M=M),open('nm_m.pkl','wb'))
