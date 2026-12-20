"""Generate compact seamless sound beds for the two times of day."""
import numpy as np
from scipy.signal import butter,sosfilt
from scipy.io.wavfile import write
rate=44100
rng=np.random.default_rng(234)
t=np.arange(10*rate)/rate
def air(a,b):
 w=sosfilt(butter(3,[a,b],fs=rate,btype='band',output='sos'),rng.standard_normal(len(t)))
 return w/np.std(w)
def note(x,d,f,slope):
 u=t-x
 k=np.clip(u/d,0,1)
 return np.sin(np.pi*k)**2*np.sin(2*np.pi*(f*u+slope*u*u))
for name in ('morning','evening'):
 wave=.008*air(180,580)+.005*air(800,5200)
 if name=='morning':
  for start in (.22,2.2,5.75,8.1):
   pitch=rng.uniform(1750,2400)
   for j in range(3):
    wave+=.039*note(start+.2*j,.17,pitch+190*j,2600 if j<2 else -1800)
 else:
  for start in np.arange(.3,9.7,.9):
   for j in range(5):wave+=.013*note(start+j*.064,.061,3540,2700)
 wave*=np.clip(t*8,0,1)*np.clip((10-t)*8,0,1)
 write('audio/'+name+'.wav',rate,(32767*wave).astype('int16'))
