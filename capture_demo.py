from game import *
from lighting import soundscape
import subprocess,numpy as np
from scipy.io.wavfile import read,write
fps=30
length=20
audio=np.zeros(44100*length)
beds=[np.resize(read('audio/'+key+'.wav')[1],len(audio)) for key in ('morning','evening','rain')]
def cue(key):
 rate,sample=read('audio/'+key+'.wav')
 a=round(g.t*rate)
 audio[a:a+len(sample)]+=sample[:len(audio)-a]
g=Game();g.audio=cue;g.hour=14;g.weather=Weather(42)
g.pos=V(635,440);g.hero.facing=2;g.pet=V(766,476)
g.companion.facing=0;g.wild.facing=4
g.click(V(790,470)-g.cam,3)
g.roll.seed(15);g.hp=22;g.wait=30
pipe=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1100x660 -r 30 -i - -c:v libx264 -threads 5 -preset veryfast -crf 17 -pix_fmt yuv420p pokebola-video.mp4'.split(),stdin=subprocess.PIPE)
for i in range(length*fps):
 if i==175:g.click(V(780,465)-g.cam,3)
 if i in (201,386):g.action(p.K_e)
 d=V()
 for frame_index,angle in enumerate([3,4,5,6,7,0,1,2]):
  if 40+frame_index*18<=i<47+frame_index*18:d=V(1,0).rotate(angle*45)
 g.step(1/fps,d)
 g.draw(show_hud=False)
 sl=slice(i*1470,(i+1)*1470)
 for bed,k in zip(beds,soundscape(g.hour,g.weather.rain)):audio[sl]+=bed[sl]*k*.44
 t=g.t
 wide=fade(t,5.3,6.5)
 z=0
 for throw,duration in [(6.7,4.38),(386/30,5.85)]:
  z+=fade(t-throw,.23,1.66)*(1-fade(t-throw,duration,duration+.73))
 focus=g.foe-g.cam-V(0,45)
 center=V(550,284).lerp(V(702,268),wide).lerp(focus,z)
 width=round(300+450*wide-492*z)
 region=p.Rect(0,0,width,round(width*.6))
 region.center=center
 region.clamp_ip(ui.get_rect())
 frame=p.transform.scale(ui.subsurface(region),ui.get_size())
 pipe.stdin.write(p.image.tobytes(frame,'RGB'))
pipe.stdin.close()
assert pipe.wait()==0 and g.caught and g.balls==7
write('pokebola-mix.wav',44100,np.clip(audio,-31000,31000).astype('int16'))
subprocess.run('ffmpeg -loglevel error -y -i pokebola-video.mp4 -i pokebola-mix.wav -c:v copy -c:a aac -b:a 128k -movflags +faststart pokebola.mp4'.split(),check=True)
