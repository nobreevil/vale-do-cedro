from test_clinic import *
import subprocess,numpy as np
from scipy.io.wavfile import read,write
script=[]
def shot(n,caption,key=None,d=V(),cursor=(0,0)):
 script.extend([(caption,d,key if i==0 else None,V(cursor)) for i in range(n)])
ok=p.K_RETURN
shot(65,'Trilha do Cedro   •   Equipe de Kaio')
shot(77,'Pokédex   •   Blastoise',p.K_TAB)
shot(19,'Pokédex   •   Girar com ↑ e ↓',p.K_UP)
shot(21,'Pokédex   •   Girar com ↑ e ↓',p.K_UP)
shot(22,'Pokédex   •   Girar com ↑ e ↓',p.K_UP)
shot(66,'Pokédex   •   Stantler',p.K_RIGHT)
shot(59,'Pokédex   •   Squirtle',p.K_RIGHT)
shot(67,'Pokédex   •   Wartortle',p.K_RIGHT)
shot(13,'Trilha do Cedro',p.K_ESCAPE)
shot(60,'Golpes de Blastoise',cursor=(607,610))
shot(91,'Blastoise   •   Hydro Pump','cast')
shot(52,'Mochila de Kaio',p.K_i)
shot(40,'Centro Pokémon','hall')
shot(92,'Enfermeira Lia',ok)
shot(169,'Recuperação da equipe',ok)
shot(10,'Recuperação da equipe',ok)
shot(51,'PC do Centro Pokémon',d=V(1,0))
shot(35,'PC de Kaio',ok)
shot(24,'PC de Kaio',p.K_DOWN)
shot(52,'PC de Kaio   •   Guardar Squirtle',p.K_RIGHT)
audio=np.resize(read('audio/morning.wav')[1],1470*len(script)).astype(float)*.36
def cue(key):
 rate,s=read('audio/'+key+'.wav')
 start=i*1470
 audio[start:start+len(s)]+=s[:len(audio)-start]
frame=p.Surface((1100,720))
def label(t,x,y,sz,col='fff4d8'):
 im=font(sz).render(t,True,C(col))
 frame.blit(im,im.get_rect(center=(x,y)))
pipe=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1100x720 -r 30 -i - -c:v libx264 -threads 5 -preset veryfast -crf 19 -maxrate 3600k -bufsize 4M -pix_fmt yuv420p dex-raw.mp4'.split(),stdin=subprocess.PIPE)
g=setup();g.hour=14;g.weather=Weather(10);g.reserve={};g.life=120;g.audio=cue
for i,(caption,d,key,cur) in enumerate(script):
 g.cursor=cur
 if key=='hall':
  assert g.hp<100 and g.bag
  g=setup();g.hour=14;g.weather=Weather(10);g.audio=lambda _:None;enter(g);g.audio=cue
 elif key=='cast':
  g.click(V(607,610),1);print('cast',g.hit,g.note,flush=True)
 elif key is not None:g.keydown(key)
 g.step(1/30,d);g.draw()
 frame.fill(C('11213c'));frame.blit(ui,(0,60))
 label(caption,550,29,24,'ffffff')
 pipe.stdin.write(p.image.tobytes(frame,'RGB'))
pipe.stdin.close()
assert pipe.wait()==0 and 'squirtle' in g.progress.stored
write('dex.wav',44100,np.clip(audio,-31000,31000).astype('int16'))
subprocess.run('ffmpeg -loglevel error -y -i dex-raw.mp4 -i dex.wav -c:v copy -c:a aac -b:a 144k -movflags +faststart pokedex-cedro.mp4'.split(),check=True)
