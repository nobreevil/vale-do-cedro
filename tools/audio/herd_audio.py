import numpy as np
from scipy.io.wavfile import write
from scipy.signal import butter,sosfilt
rng=np.random.default_rng(7)
t=np.arange(44100)/44100
s=np.zeros_like(t)
for a,k in [(0,1),(.31,.56)]:
 u=np.clip(t-a,0,.27)
 phase=np.cumsum(2*np.pi*(420+300*np.sin(12*u)+17*np.sin(100*u))/44100)
 noise=sosfilt(butter(2,[500,3600],fs=44100,btype='band',output='sos'),rng.normal(size=len(t)))
 s+=k*np.sin(np.pi*u/.27)**2*(.46*np.sin(phase)+.23*np.sin(2*phase)+.12*np.sin(3*phase)+noise*.53)
write('audio/herd.wav',44100,(s*14500).astype('int16'))
