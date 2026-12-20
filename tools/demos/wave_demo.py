from wave_scene import *
import subprocess,numpy as np
from scipy.io.wavfile import read,write
length=19
audio=np.resize(read('audio/morning.wav')[1],length*44100).astype(float)*.55
def cue(key):
 rate,s=read('audio/'+key+'.wav')
 start=i*1470
 audio[start:start+len(s)]+=s[:len(audio)-start]
class Observer(Game):
 @property
 def cam(self):return V(130,215)+camera(self)
g=setup();g.__class__=Observer;g.audio=cue
pipe=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1000x900 -r 30 -i - -c:v libx264 -threads 5 -preset veryfast -crf 20 -pix_fmt yuv420p mare-raw.mp4'.split(),stdin=subprocess.PIPE)
for i in range(length*30):
 play_frame(g,i)
 g.draw(show_hud=False)
 q=ui.subsurface((24,0,800,660))
 frame=p.Surface((1000,900));frame.fill(C("0c1b24"));frame.blit(p.transform.smoothscale(q,(1000,825)),(0,0))
 label=next(msg for start,msg in reversed([
  (0,'Maré Alta   •   Tecla 4'),(64,'3 Stantler atingidos'),(104,'O bando contra-ataca'),
  (182,'Blastoise usa Cura'),(212,'Maré Alta   •   Tecla 4'),(245,'Os aliados protegem o ferido'),
  (351,'Hydro Pump   •   Alvo único'),(395,'Troca automática de alvo'),(425,'Maré Alta   •   Tecla 4'),
  (456,'Só 1 Stantler dentro da área'),(501,'Bolhas   •   Alvo único')]) if i>=start)
 textimg=font(27).render(label,True,C('fff5cd'))
 plate=blank(textimg.get_width()+52,48)
 p.draw.rect(plate,(9,22,29,236),plate.get_rect(),border_radius=20)
 plate.blit(textimg,textimg.get_rect(center=plate.get_rect().center))
 frame.blit(plate,plate.get_rect(center=(500,862)))
 pipe.stdin.write(p.image.tobytes(frame,'RGB'))
pipe.stdin.close()
assert pipe.wait()==0
write('mare.wav',44100,np.clip(audio,-31000,31000).astype('int16'))
subprocess.run('ffmpeg -loglevel error -y -i mare-raw.mp4 -i mare.wav -c:v copy -c:a aac -b:a 128k -movflags +faststart mare-alta.mp4'.split(),check=True)
