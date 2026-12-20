from game import *
import subprocess,numpy as np
from scipy.io.wavfile import read,write
length=18
audio=np.resize(read('audio/morning.wav')[1],44100*length).astype(float)*.45
def cue(key):
 rate,s=read('audio/'+key+'.wav')
 start=i*1470
 audio[start:start+len(s)]+=s[:len(audio)-start]
frame=p.Surface((960,948))
def label(t,x,y,sz,col='fff4d8'):
 im=font(sz).render(t,True,C(col))
 frame.blit(im,im.get_rect(center=(x,y)))
pipe=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 960x948 -r 30 -i - -c:v libx264 -threads 4 -preset veryfast -crf 21 -maxrate 3600k -bufsize 4M -pix_fmt yuv420p team-raw.mp4'.split(),stdin=subprocess.PIPE)
progress=Growth();progress.captured=True
g=Game(progress);g.audio=cue;g.hour=14;g.weather=Weather(10)
g.hero.facing=0;g.wild.facing=4;g.companion.facing=1;g.herd.depart=100;g.wait=30
commands={33:p.K_8,157:p.K_F2,201:p.K_2,294:p.K_F3,338:p.K_3,427:p.K_F1,469:p.K_8}
for i in range(length*30):
 if i in commands:
  g.keydown(commands[i])
  print(i,g.t,g.progress.form,g.hp,g.life,g.swapping,g.move.name,g.note)
  assert g.swapping or g.hit==g.t
 g.step(1/30,V());g.draw(False)
 frame.fill(C('091b27'))
 label('Equipe do Kaio',208,45,32)
 label('F1   •   F2   •   F3',751,46,24,'8df4db')
 frame.blit(p.transform.scale(ui.subsurface((464,113,554,338)),(960,552)),(0,90))
 cards=blank(256,222)
 party.cards(g,cards,font)
 for j in range(3):
  frame.blit(p.transform.smoothscale(cards.subsurface((0,j*74,256,70)),(304,84)),(16+312*j,672))
 note=next(s for t,s in reversed([(0,'Blastoise abre a batalha'),(157,'F2   •   Squirtle entra em campo'),(202,'Blastoise mantém a vida que tinha ao sair'),(294,'F3   •   Stantler assume o combate'),(338,'Stantler usa Confusion'),(427,'F1   •   Blastoise volta com 105 de vida'),(469,'Hydro Pump já está disponível de novo')]) if i>=t)
 label(note,480,812,27,'ffe6ac')
 skillbar(g)
 frame.blit(p.transform.smoothscale(ui.subsurface((150,588,800,70)),(900,79)),(30,850))
 pipe.stdin.write(p.image.tobytes(frame,'RGB'))
pipe.stdin.close()
assert pipe.wait()==0
write('team.wav',44100,np.clip(audio,-31000,31000).astype('int16'))
subprocess.run('ffmpeg -loglevel error -y -i team-raw.mp4 -i team.wav -c:v copy -c:a aac -b:a 144k -movflags +faststart equipe.mp4'.split(),check=True)
