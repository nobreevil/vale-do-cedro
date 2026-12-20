import numpy as np
from scipy.signal import butter,sosfilt
from scipy.io.wavfile import write
rng=np.random.default_rng(91)
rate=44100
def start(d):
 global t,mix
 t=np.arange(int(d*rate))/rate;mix=np.zeros_like(t)
def layer(at,d,wave,attack=.014,decay=2,gain=.3):
 u=np.clip(t-at,0,d)
 mix[:]+=wave*np.minimum(u/attack,1)*(1-u/d)**decay*gain
def pitch(at,hz,end,d):
 u=t-at
 return np.sin(np.pi*2*(u*hz+.5*(end-hz)/d*u**2))
def noise(low,high):
 n=sosfilt(butter(3,[low,high],fs=rate,btype='bandpass',output='sos'),rng.normal(size=len(t)))
 return n/n.std()
def save(name):
 y=mix.copy()
 for j in range(1,6):y+=np.roll(mix,int(rate*.073*j))*.26**j
 write('audio/'+name+'.wav',rate,(np.tanh(y)*27000).astype('int16'))
start(2.3)
layer(0,.54,noise(230,1750),.46,.2,.13)
layer(0,.52,pitch(0,140,730,.52),.42,.36,.18)
layer(.46,.47,pitch(.46,152,31,.47),.004,2,.7)
layer(.46,.8,noise(100,650),.006,1,.26)
layer(.48,.74,noise(900,6200),.08,1,.13)
layer(.66,.49,pitch(.66,110,35,.49),.002,2,.8)
layer(.66,1.28,noise(300,6100),.015,2,.2)
for at in rng.uniform(.74,1.67,36):
 layer(at,.068,pitch(at,650,1800,.068),.006,4,.042)
save('water')
start(1.9)
for base in (330,494,659):
 layer(0,.64,pitch(0,base,base*1.4,.64),.32,.7,.12)
layer(.42,.56,pitch(.42,820,130,.56)*(.5+.5*np.sin(89*t)),.03,.65,.45)
layer(.74,.44,pitch(.74,184,28,.44),.003,2,.7)
layer(.74,.7,noise(270,3300),.008,3,.2)
save('psy')
for key,hz in [('heal',[440,554,659,880]),('catch',[659,784,988,1318]),('bubbles',[270,380,220,410,330,440])]:
 start(1.6)
 for i,f in enumerate(hz):
  a=.09*i+(.47 if key=='catch' else 0)
  layer(a,.48,pitch(a,f,f if key!='bubbles' else f*6,.48),.007,3,.24)
 save(key)
