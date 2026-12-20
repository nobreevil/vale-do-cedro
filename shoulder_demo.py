from game import *
from v18.actors import RIGS as previous
import subprocess,numpy as np
from scipy.io.wavfile import read,write
out=p.Surface((960,640))
def label(s,x,y,col,pt):
 im=font(pt).render(s,True,C(col))
 out.blit(im,im.get_rect(center=(x,y)))
bg=terrain.subsurface((875,425,240,220)).copy()
actors=[Motion(r['blastoise'],2,seed=43) for r in (previous,RIGS)]
pipe=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 960x640 -r 30 -i - -c:v libx264 -threads 5 -preset veryfast -crf 18 -pix_fmt yuv420p ombros-raw.mp4'.split(),stdin=subprocess.PIPE)
audio=np.resize(read('audio/morning.wav')[1],21*44100).astype(float)*.65
def cue(key):
 rate,s=read('audio/'+key+'.wav')
 n=i*1470
 audio[n:n+len(s)]+=s[:len(audio)-n]
g=Game();g.weather=Weather(11);g.audio=cue
g.pos=V(623,422);g.pet=V(756,398);g.foe=V(790,609);g.wait=10;g.companion.facing=2;g.hero.facing=1
for i in range(630):
 if i<450:
  j=min(7,max(0,(i-66)//48))
  facing=(2+j)%8
  title=['Frente','Diagonal inferior esquerda','Perfil esquerdo','Diagonal superior esquerda','Costas','Diagonal superior direita','Perfil direito','Diagonal inferior direita'][j]
  out.fill(C('0d1d24'))
  label(title,480,48,'fff4dc',34)
  for k in range(8):box(out,'ffc46d' if j==k else '30474a',76+102*k,90,94,6)
  for n,h in enumerate(actors):
   h.facing=facing
   h.walking=i>=54 and (i-66)%48<37
   if h.walking:h.phase+=m.tau/23
   h.react(1/30,True)
   s=bg.copy()
   im=h.pose(i/30)[0]
   draw_group(s,[(V(120,173),im,h)])
   out.blit(p.transform.scale_by(s,2),(n*480,112))
   label(['ANTES','ATUAL'][n],240+n*480,593,['c4ced4','84e5c0'][n],26)
  box(out,'0d1d24',478,112,4,440)
 else:
  if i==486:g.action(p.K_1)
  if i==576:g.action(p.K_2)
  g.step(1/30,V())
  g.draw(show_hud=False)
  out.blit(p.transform.scale(ui.subsurface((350,92,750,500)),out.get_size()),(0,0))
 pipe.stdin.write(p.image.tobytes(out,'RGB'))
pipe.stdin.close()
assert pipe.wait()==0 and g.hp==56
write('ombros.wav',44100,np.clip(audio,-31000,31000).astype('int16'))
subprocess.run('ffmpeg -loglevel error -y -i ombros-raw.mp4 -i ombros.wav -c:v copy -c:a aac -b:a 128k -movflags +faststart blastoise-ombros.mp4'.split(),check=True)
