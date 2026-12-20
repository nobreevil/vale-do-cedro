"""Synthesize dry mechanical transients and resonant cues with short room tails."""
import numpy as np
from scipy.io.wavfile import write
from scipy.signal import butter,sosfilt
rng=np.random.default_rng(31)
rate=44100
def make(name,tones,noises,level=.7):
 y=np.zeros(int(2.1*rate))
 for start,dur,f,g,amp,dec in tones:
  t=np.arange(int(rate*dur))/rate
  z=amp*np.sin(2*np.pi*t*(f+(g-f)*t/(2*dur)))*np.exp(-t*dec)*np.minimum(1,t*600)*np.minimum(1,(dur-t)*120)
  i=int(start*rate);y[i:i+len(z)]+=z
 for start,dur,f,amp in noises:
  t=np.arange(int(rate*dur))/rate
  z=sosfilt(butter(2,[f,f*2],fs=rate,btype='band',output='sos'),rng.normal(size=len(t)))
  z*=amp*np.sin(np.pi*(t/dur)**.52)**2
  i=int(start*rate);y[i:i+len(z)]+=z
 for d,v in [(.047,.12),(.073,.1),(.135,.08),(.19,.05)]:
  n=int(rate*d);y[n:]+=y[:-n]*v
 y=y[:np.where(abs(y)>.0001)[0][-1]+100]
 write('audio/'+name+'.wav',rate,(y/np.max(abs(y))*level*30000).astype('int16'))
make('toss',[(0,.32,310,100,.5,14),(.05,.44,1200,470,.11,4)],[(0,.42,680,1),(.02,.28,1700,.55)])
make('beam',[(0,.45,420*i,1830*i,.34/i,3) for i in (1,2,3)]+[(.42,.2,1750,250,.5,24)],[(0,.44,1700,.65),(.43,.045,4100,.95)])
make('land',[(0,.19,370,50,1,21),(0,.13,1340,1020,.5,39)],[(0,.06,890,1),(.015,.1,2700,.36)])
make('rock',[(0,.17,205,88,.5,24),(.04,.21,830,690,.23,14),(.32,.15,1300,800,.5,42),(.59,.18,460,260,.45,29),(.594,.09,2270,1820,.32,38)],[(0,.2,720,.54),(.28,.07,2450,.52),(.56,.065,3600,.7)],.63)
make('lost',[(0,.48,330,175,.6,5),(.16,.56,246,98,.7,5),(0,.44,660,350,.25,6),(.16,.5,493,196,.25,6)],[(0,.09,1700,.72)])
make('release',[(0,.46,1920,320,.38,6),(0,.34,290,45,.64,9)],[(0,.34,980,.9)])
make('won',[(j*.126,1.24,f*i,f*i,.52/i,3.8+i*.6) for j,f in enumerate([523.25,659.25,784,1046.5,1568]) for i in (1,2,3)]+[(0,.83,262,262,.4,4),(.38,.94,523,523,.28,4)],[(0,.05,2600,.66),(.36,.25,5200,.11)],.78)
