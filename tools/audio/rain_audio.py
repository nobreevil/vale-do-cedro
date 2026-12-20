import numpy as np
from scipy.signal import butter,sosfilt
from scipy.io.wavfile import write
rng=np.random.default_rng(49)
t=np.arange(441000)/44100
def band(a,b):
 n=sosfilt(butter(3,(a,b),fs=44100,btype='band',output='sos'),rng.normal(size=len(t)))
 return n/n.std()
rain=.048*band(500,5600)+.04*band(75,630)+.011*band(7000,10000)
for _ in range(290):
 i=rng.integers(0,len(t)-1400)
 rain[i:i+1400]+=np.sin(6.28*t[:1400]*rng.uniform(900,3300))*np.exp(-t[:1400]*135)*rng.uniform(.02,.1)
write('audio/rain.wav',44100,(rain*28000).astype('int16'))
rumble=band(35,127)*(.48+.19*np.sin(14*t)+.14*np.cos(9*t))
roll=(rumble+.16*band(160,550)+.2*band(500,3200)*np.exp(-17*t))*np.exp(-t*.95)
roll+=.14*band(55,100)*np.exp(-abs(t-1.45)*1.8)
write('audio/thunder.wav',44100,(np.tanh(roll[:176400])*26500).astype('int16'))
