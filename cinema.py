from game import *
import subprocess,numpy as np
from scipy.io.wavfile import read,write
fps=40
length=18
audio=np.zeros(44100*length)
def cue(key):
 rate,sample=read('audio/'+key+'.wav')
 a=round(g.t*rate)
 audio[a:a+len(sample)]+=sample[:len(audio)-a]
g=Game();g.roll.seed(1);g.audio=cue
g.pos=V(639,455);g.pet=V(766,476)
g.companion.facing=0;g.wild.facing=4
pipe=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1200x720 -r 40 -i - -c:v libx264 -threads 5 -preset veryfast -crf 19 -pix_fmt yuv420p silent.mp4'.split(),stdin=subprocess.PIPE)
for i in range(length*fps):
 if i in [65,228,350]:g.action(p.K_1)
 if i==421:g.action(p.K_e)
 g.step(1/fps,V())
 g.draw()
 zoom=fade(g.t,0,1.65)*(1-fade(g.t,9.3,11.0))
 w=round(1100-530*zoom)
 h=round(w*.6)
 region=p.Rect(round(435*zoom),round(136*zoom),w,h)
 frame=p.transform.smoothscale(ui.subsurface(region),(1200,720))
 pipe.stdin.write(p.image.tobytes(frame,'RGB'))
pipe.stdin.close()
assert pipe.wait()==0 and g.caught
write('mix.wav',44100,np.clip(audio,-31000,31000).astype('int16'))
subprocess.run('ffmpeg -loglevel error -y -i silent.mp4 -i mix.wav -c:v copy -c:a aac -b:a 160k -movflags +faststart combate.mp4'.split(),check=True)
