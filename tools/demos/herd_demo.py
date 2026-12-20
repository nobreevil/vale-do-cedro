from herd_scene import *
import subprocess,numpy as np
from scipy.io.wavfile import read,write
length=25
audio=np.resize(read('audio/morning.wav')[1],length*44100).astype(float)*.83
def cue(key):
 rate,s=read('audio/'+key+'.wav')
 start=i*1470
 audio[start:start+len(s)]+=s[:len(audio)-start]
class Observer(Game):
 @property
 def cam(self):return V(115,215)
g=setup()
g.__class__=Observer
g.audio=cue
pipe=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1100x660 -r 30 -i - -c:v libx264 -threads 5 -preset veryfast -crf 20 -pix_fmt yuv420p bando-raw.mp4'.split(),stdin=subprocess.PIPE)
for i in range(length*30):
 if i==540:g.click(V(869,681)-g.cam,3)
 if i==579:g.click(g.herd.members[2].pos-g.cam-V(0,72),1)
 advance(g,i)
 g.draw(show_hud=False)
 for mbr in g.herd.members:
  if mbr is g.herd.selected:continue
  x,y=mbr.pos-g.cam
  panel(round(x-46),round(y+14),92,29,12)
  text(x,y+18,mbr.profile.role,'ffdc92' if mbr.profile.role=='Guia' else 'a2eee2',16)
 q=ui.subsurface((45,20,960,576))
 pipe.stdin.write(p.image.tobytes(p.transform.smoothscale(q,(1100,660)),'RGB'))
pipe.stdin.close()
assert pipe.wait()==0 and g.hp==72
write('bando.wav',44100,np.clip(audio,-31000,31000).astype('int16'))
subprocess.run('ffmpeg -loglevel error -y -i bando-raw.mp4 -i bando.wav -c:v copy -c:a aac -b:a 128k -movflags +faststart bando.mp4'.split(),check=True)
