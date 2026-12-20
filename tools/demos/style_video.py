from game import *
from lighting import soundscape
import subprocess,numpy as np
from scipy.io.wavfile import read,write
fps=30
length=24
audio=np.zeros(44100*length)
beds=[np.resize(read('audio/'+key+'.wav')[1],len(audio)) for key in ('morning','evening','rain')]
def cue(key):
 rate,sample=read('audio/'+key+'.wav')
 a=round(g.t*rate)
 audio[a:a+len(sample)]+=sample[:len(audio)-a]
g=Game();g.audio=cue;g.hour=14;g.weather=Weather(42)
g.pos=V(630,540);g.pet=V(802,511);g.foe=V(999,483)
g.companion.facing=1;g.wild.facing=4
g.roll.seed(15);g.hp=22;g.wait=30
g.goal=g.pet.copy()
pipe=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1100x660 -r 30 -i - -c:v libx264 -threads 5 -preset veryfast -crf 19 -pix_fmt yuv420p estilo-raw.mp4'.split(),stdin=subprocess.PIPE)
for i in range(length*fps):
 if i in (336,515):g.action(p.K_e)
 d=V()
 if i<300:
  j=i//50
  g.hero.facing=[5,6,7,1,2,3][j]
  g.companion.facing=[7,6,0,1,2,1][j]
  g.wild.facing=[3,4,5,6,2,3][j]
  if 11<=i%50<24:d=V(1,0).rotate(g.hero.facing*45)
 g.step(1/fps,d)
 g.draw(show_hud=False)
 sl=slice(i*1470,(i+1)*1470)
 for bed,k in zip(beds,soundscape(g.hour,g.weather.rain)):audio[sl]+=bed[sl]*k*.44
 t=g.t
 wide=fade(t,4.2,5.55)
 center=V(550,289).lerp((g.foe+g.pos)*.5-g.cam-V(0,60),wide)
 width=round(314+332*wide)
 region=p.Rect(0,0,width,round(width*.6))
 region.center=center
 region.clamp_ip(ui.get_rect())
 frame=p.transform.scale(ui.subsurface(region),ui.get_size())
 pipe.stdin.write(p.image.tobytes(frame,'RGB'))
pipe.stdin.close()
print(g.pos,g.foe,g.balls)
assert pipe.wait()==0 and g.caught and g.balls==7
write('estilo-mix.wav',44100,np.clip(audio,-31000,31000).astype('int16'))
subprocess.run('ffmpeg -loglevel error -y -i estilo-raw.mp4 -i estilo-mix.wav -c:v copy -c:a aac -b:a 128k -movflags +faststart vale-estilo.mp4'.split(),check=True)
