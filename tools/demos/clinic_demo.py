from test_clinic import *
import subprocess,numpy as np
from scipy.io.wavfile import read,write
script=[]
def shot(n,caption,move=V(),key=None):
 script.extend([(caption,move,key)]+[(caption,move,None)]*(n-1))
ok=p.K_RETURN
shot(9,'Trilha do Cedro',V(1,0))
shot(90,'Trilha do Cedro',V(0,-1))
shot(81,'Praça do Cedro',V(0,-1))
shot(53,'Praça do Cedro')
shot(30,'Centro Pokémon',key=ok)
shot(41,'Centro Pokémon',V(0,-1))
shot(66,'Recepção',key=ok)
shot(169,'Atendimento da equipe',key=ok)
shot(12,'Atendimento da equipe',key=ok)
shot(41,'Saída para a praça',V(0,1))
shot(63,'Praça do Cedro ao anoitecer',key=ok)
shot(155,'Caminho de volta',V(0,1))
shot(25,'Trilha do Cedro')
audio=np.resize(read('audio/morning.wav')[1],1470*len(script)).astype(float)*.36
def cue(key):
 rate,s=read('audio/'+key+'.wav')
 start=i*1470
 audio[start:start+len(s)]+=s[:len(audio)-start]
frame=p.Surface((1000,760))
def label(t,x,y,sz,col='fff4d8'):
 im=font(sz).render(t,True,C(col))
 frame.blit(im,im.get_rect(center=(x,y)))
pipe=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1000x760 -r 30 -i - -c:v libx264 -threads 5 -preset veryfast -crf 19 -maxrate 3600k -bufsize 4M -pix_fmt yuv420p vila-raw.mp4'.split(),stdin=subprocess.PIPE)
g=setup();g.audio=cue;g.hour=14.5;g.weather=Weather(10)
for i,(caption,d,key) in enumerate(script):
 if key is not None:
  g.keydown(key)
  print(i,g.area,g.menu,g.local,g.progress.stored,g.balls,flush=True)
 if g.area:g.hour=19.15
 g.step(1/30,d);g.draw(False)
 frame.fill(C('091b27'))
 label(caption,500,41,29,'ffe4ab')
 frame.blit(p.transform.smoothscale(ui,(1000,600)),(0,80))
 label('Vale do Cedro',500,718,23,'93e6c9')
 pipe.stdin.write(p.image.tobytes(frame,'RGB'))
pipe.stdin.close()
assert pipe.wait()==0 and not g.area and g.pos.y>390 and not clinic.needed(g) and g.balls==9 and not g.progress.stored
write('vila.wav',44100,np.clip(audio,-31000,31000).astype('int16'))
subprocess.run('ffmpeg -loglevel error -y -i vila-raw.mp4 -i vila.wav -c:v copy -c:a aac -b:a 144k -movflags +faststart cedro-norte.mp4'.split(),check=True)
