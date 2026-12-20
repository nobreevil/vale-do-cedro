import numpy as np
from scipy.io.wavfile import write
def synth(name,dur,notes):
 out=np.zeros(round(44100*dur))
 for pos,hz,vol,decay,slope in notes:
  data=out[round(pos*44100):]
  t=np.arange(len(data))/44100
  phase=2*np.pi*t*(hz+slope*t*.5)
  data+=vol*(np.sin(phase)+.23*np.sin(2*phase)+.13*np.sin(3.01*phase))*np.minimum(1,t*100)*np.exp(-t*decay)
 out[-2205:]*=np.linspace(1,0,2205)
 write('audio/'+name+'.wav',44100,(np.tanh(out)*26600).astype('int16'))
synth('evolve',4.3,[(j*.18,f,.32,4,0) for j,f in enumerate([294,370,440,587,440,587,740,880,740,880,1175,1480])]+[(2.18+j*.084,f,.34,2,0) for j,f in enumerate([196,392,494,587,784,988,1175,1568])]+[(.1,88,.12,.6,65)])
synth('surge',1.8,[(0,280,.28,3,1000),(.41,820,.41,3,-920),(.87,155,.8,6,-200),(.87,900,.33,9,1100),(.92,432,.32,6,730)])
synth('xp',.7,[(0,740,.25,8,0),(.08,988,.3,8,0)])
