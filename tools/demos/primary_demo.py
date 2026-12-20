from game import *
import subprocess,numpy as np
from scipy.io.wavfile import read,write
audio=np.resize(read('audio/morning.wav')[1],18*44100).astype(float)*.48
def cue(key):
 rate,s=read('audio/'+key+'.wav')
 if slow:s=np.interp(np.arange(0,len(s),.5),np.arange(len(s)),s)
 start=i*1470
 audio[start:start+len(s)]+=s[:len(audio)-start]
frame=p.Surface((960,800))
def label(t,x,y,sz,col='fff4d8'):
 im=font(sz).render(t,True,C(col))
 frame.blit(im,im.get_rect(center=(x,y)))
pipe=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 960x800 -r 30 -i - -c:v libx264 -threads 5 -preset veryfast -crf 19 -maxrate 4200k -bufsize 6M -pix_fmt yuv420p primary-raw.mp4'.split(),stdin=subprocess.PIPE)
for i in range(540):
 n,j=divmod(i,180)
 slow=j>=75
 if j in (0,75):
  level=(1,16,36)[n]
  prog=Growth();prog.switch();prog.gain(sum(100+20*k for k in range(level-1)))
  g=Game(prog,legacy=True);g.audio=cue;g.weather=Weather(10);g.hour=14
  g.wait=30;g.herd.depart=100;g.hero.facing=0;g.wild.facing=4
  if slow:
   g.foe=V(951,556);g.wild.facing=5;g.pos=V(592,433)
  move=g.primary
 if j in (29,87):g.action(p.K_1)
 g.step(1/(60 if slow else 30),V())
 g.draw(False)
 center=V(747,270) if not slow else V(767,302)
 w=580 if not slow else 530
 rect=p.Rect(0,0,w,round(w*.625));rect.center=center
 rect.clamp_ip(ui.get_rect())
 frame.fill(C('0b1b25'))
 frame.blit(p.transform.scale(ui.subsurface(rect),(960,600)),(0,100))
 label(prog.form.capitalize(),185,46,35)
 label('Nv. '+str(level),358,48,25,'ffd077')
 label(move.name,710,46,34,'91ebff')
 for k in range(3):box(frame,'6beda9' if n==k else '2c4658',30+k*302,87,296,5)
 label('Câmera lenta   × 0,5' if slow else 'Velocidade normal',222,750,26,'ffd077')
 label('Dano   '+str(move.power),510,750,26)
 label('Stantler    '+str(g.hp)+' / 100',764,750,24,'97efcb')
 if j in (74,179):assert g.hp==100-move.power
 pipe.stdin.write(p.image.tobytes(frame,'RGB'))
pipe.stdin.close()
assert pipe.wait()==0
write('primary.wav',44100,np.clip(audio,-31000,31000).astype('int16'))
subprocess.run('ffmpeg -loglevel error -y -i primary-raw.mp4 -i primary.wav -c:v copy -c:a aac -b:a 144k -movflags +faststart ataques.mp4'.split(),check=True)
