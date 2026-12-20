from test_clinic import *
import subprocess,numpy as np
from scipy.io.wavfile import read,write
script=[]
def shot(n,caption,key=None,d=V(),cursor=(0,0)):
 script.extend([(caption,d,key if i==0 else None,V(cursor)) for i in range(n)])
ok=p.K_RETURN
shot(57,'Centro Pokémon   •   Recepção')
shot(92,'Enfermeira Lia   •   Atendimento',ok)
shot(169,'Recuperação da equipe',ok)
shot(10,'Recuperação da equipe',ok)
shot(51,'Terminal de depósito',d=V(1,0))
shot(50,'Depósito   •   Pokémon',ok)
shot(26,'Depósito   •   Pokémon',p.K_DOWN)
shot(46,'Depósito   •   Pokémon',p.K_RIGHT)
shot(38,'Depósito   •   Itens',p.K_TAB)
shot(49,'Depósito   •   Itens',p.K_RIGHT)
shot(56,'Trilha do Cedro   •   Equipe e minimapa','field')
shot(74,'Barra de golpes   •   Detalhes ao passar o mouse',cursor=(607,610))
shot(114,'Combate   •   Vida do alvo e recarga','cast')
shot(71,'Mochila   •   Inventário',p.K_i)
shot(9,'Trilha do Cedro',p.K_ESCAPE)
shot(72,'Pausa   •   Controles e efeitos',p.K_ESCAPE)
audio=np.resize(read('audio/morning.wav')[1],1470*len(script)).astype(float)*.36
def cue(key):
 rate,s=read('audio/'+key+'.wav')
 start=i*1470
 audio[start:start+len(s)]+=s[:len(audio)-start]
frame=p.Surface((1100,720))
def label(t,x,y,sz,col='fff4d8'):
 im=font(sz).render(t,True,C(col))
 frame.blit(im,im.get_rect(center=(x,y)))
pipe=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1100x720 -r 30 -i - -c:v libx264 -threads 5 -preset veryfast -crf 19 -maxrate 3600k -bufsize 4M -pix_fmt yuv420p inter-raw.mp4'.split(),stdin=subprocess.PIPE)
g=setup();g.hour=14;g.weather=Weather(10);g.audio=lambda _:None;enter(g);g.audio=cue
for i,(caption,d,key,cur) in enumerate(script):
 g.cursor=cur
 if key=='field':
  assert g.balls==8 and not clinic.needed(g) and g.progress.stored=={'squirtle'}
  g=setup();g.reserve={};g.life=120;g.hour=14;g.weather=Weather(10);g.audio=cue
 elif key=='cast':
  g.click(V(607,610),1);print('cast',g.hit,g.note,flush=True)
 elif key is not None:g.keydown(key)
 g.step(1/30,d);g.draw()
 frame.fill(C('10191d'));frame.blit(ui,(0,60))
 label(caption,550,29,24,'ffe4ab')
 pipe.stdin.write(p.image.tobytes(frame,'RGB'))
pipe.stdin.close()
assert pipe.wait()==0 and g.paused
write('inter.wav',44100,np.clip(audio,-31000,31000).astype('int16'))
subprocess.run('ffmpeg -loglevel error -y -i inter-raw.mp4 -i inter.wav -c:v copy -c:a aac -b:a 144k -movflags +faststart interface.mp4'.split(),check=True)
