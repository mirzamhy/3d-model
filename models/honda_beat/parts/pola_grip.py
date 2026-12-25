"""Pola grip K2S (53140/53166-K2S-N00), dipakai mesh dan tekstur normal. Satuan mm, t = jarak dari flens dalam."""
import numpy as np
PANJANG, KELILING, AWAL_TITIK = 120., 104., 10.5
LENGKUNG = ((26., 55.), (50.5, 80.), (74., 104.))        # (pangkal, pucuk) tiga alur melengkung
def alur(k, phi): a, b = LENGKUNG[k]; e = .05; f = lambda c: (c+e)**.62; return a+(b-a)*(f(.5+.5*np.cos(2*phi))-f(0))/(f(1)-f(0))
