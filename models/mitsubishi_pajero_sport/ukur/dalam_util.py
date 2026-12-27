import numpy as np
def pad(P,n=60):
    L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];t=np.linspace(0,L[-1],n);return np.c_[np.interp(t,L,P[:,0]),np.interp(t,L,P[:,1])],t/L[-1]
