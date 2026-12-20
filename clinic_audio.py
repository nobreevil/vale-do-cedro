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
for name,notes in [('in',[330,495]),('0',[523]),('1',[659]),('2',[784]),('ok',[659,880,988,1318])]:
 start(1.6)
 for i,hz in enumerate(notes):
  a=i*.14
  for ratio,gain in [(1,.26),(2,.08),(3,.03)]:
   layer(a,.93,pitch(a,hz*ratio,hz*ratio,.93),.016,3,gain)
 save('clinic'+(('_'+name) if len(name)>1 else name))
