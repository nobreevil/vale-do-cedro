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
from skills import *
for j,move in enumerate(dict.fromkeys(s.move for book in BOOKS.values() for s in book)):
 if not move.sound.startswith('m_'):continue
 start(1.72)
 a,b=move.release,move.impact
 hz=150+j*29
 layer(0,a,pitch(0,hz,hz*2,a),a*.75,.3,.1)
 layer(a,b-a+.16,noise(270,2200+j*190),.04,1,.17)
 if move.element=='psychic':
  for n in (1,1.5,2):layer(a,.48,pitch(a,hz*n,hz*n*.32,.48)*np.sin(54*t),.02,1,.22)
 if move in (TAIL,CANNON):
  layer(a,.73,noise(400,6000),.07,.8,.24)
  for at in rng.uniform(b,b+.49,20):layer(at,.08,pitch(at,740,2200,.08),.01,2,.09)
 if move==SPIN:
  for at in np.arange(a,b+.2,.09):layer(at,.12,noise(310,1900),.04,1,.18)
 if move==BITE:layer(b-.085,.13,noise(600,3700),.004,3,.45)
 layer(b,.46,pitch(b,210-j*4,38,.46),.002,3,.72)
 layer(b,.39,noise(120,800+j*140),.003,2,.28)
 save(move.sound)
for key,notes in [('dance',[523,659,784,1046]),('hypnosis',[660,494,440,330])]:
 start(2)
 for i,hz in enumerate(notes):
  at=.12*i
  layer(at,1,pitch(at,hz,hz*.97,1),.04,2,.26)
  layer(at,.55,pitch(at,hz*2,hz*2,.55),.01,2,.07)
 if key=='dance':layer(.18,1.8,noise(1500,7600),.52,1,.12)
 save(key)
