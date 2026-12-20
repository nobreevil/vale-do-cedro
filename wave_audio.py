import numpy as np
from scipy.signal import butter,sosfilt
from scipy.io.wavfile import write
t=np.arange(44100*2.2)/44100
noise=np.random.default_rng(7).normal(size=len(t))
s=np.zeros_like(t)
for start,dur,lo,hi,amp in [(0,.55,350,2400,.32),(.43,.59,200,4500,.65),(.98,1.18,110,1100,1.6),(1,1,2200,8600,.58)]:
 k=np.clip((t-start)/dur,0,1)
 s+=amp*sosfilt(butter(3,[lo,hi],fs=44100,btype='band',output='sos'),noise)*np.sin(np.pi*k**(.34 if start>.9 else 1))
s+=.14*np.sin(6.28*t*(144+346*t))*np.sin(np.pi*np.minimum(1,t/.65))
u=np.maximum(0,t-1.02)
s+=.93*np.sin(6.28*(56*u+2*(1-np.exp(-29*u))))*np.exp(-8*u)
write('audio/wave.wav',44100,(np.tanh(s)*24300).astype('int16'))
