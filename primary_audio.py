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
from combat import GUN,BEAM
for move in (GUN,BEAM):
 start(1.6)
 a,b=move.release,move.impact
 layer(0,a,pitch(0,250,1000,a),a*.8,.25,.16)
 layer(a,move.sustain+.23,noise(440,5300),.012,1,.18)
 layer(a,.19,pitch(a,580,92,.19),.003,2,.38)
 if move==BEAM:
  for i in range(16):
   at=a+i*.022
   hz=390+100*(i%5)
   layer(at,.11,pitch(at,hz,hz*2.8,.11),.004,3,.19)
 layer(b,.4,pitch(b,154,43,.4),.005,3,.56)
 layer(b,.68,noise(250,5400),.01,2,.19)
 for at in rng.uniform(b,b+.42,21):
  layer(at,.084,pitch(at,510,1600,.084),.006,3,.07)
 save(move.sound)
