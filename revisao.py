from game import *
import subprocess
import v8.actors as old
from v8.motion import Motion as Previous
from motion import Motion
screening=p.Surface((720,1120))
def label(s,x,y,size,c='fff7df'):
 im=font(size).render(s,True,C(c))
 screening.blit(im,im.get_rect(center=(x,y)))
def stream(name,size):
 return subprocess.Popen(f'ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s {size} -r 24 -i - -c:v libx264 -threads 5 -preset veryfast -crf 16 -pix_fmt yuv420p -movflags +faststart {name}.mp4'.split(),stdin=subprocess.PIPE)
vid=stream('oito-angulos','720x1120')
for number,(direction,title) in enumerate([(2,'Frente'),(1,'Diagonal inferior direita'),(0,'Perfil direito'),(7,'Diagonal superior direita'),(6,'Costas'),(5,'Diagonal superior esquerda'),(4,'Perfil esquerdo'),(3,'Diagonal inferior esquerda')],1):
 screening.fill('#101d21')
 label(str(number).zfill(2),62,54,48,'ffd480')
 label(title,400,54,37)
 for i in range(8):
  box(screening,'ffd480' if i==number-1 else '385051',26+84*i,102,77,6)
 for j,title in enumerate(['A   ANTERIOR','B   ATUAL']):
  label(title,181+358*j,153,28,'fff2d2' if not j else '94efce')
 for frame in range(72):
  moving=frame>=36
  if frame==1:
   vid.stdin.write(raw*35)
  if 0<frame<36:continue
  for row,key in enumerate(['stantler','blastoise']):
   top=190+432*row
   label(key.capitalize(),360,top+23,28,'ffdf9d')
   for col,(rig,cls) in enumerate([(old.RIGS[key],Previous),(RIGS[key],Motion)]):
    actor=cls(rig,direction,phase=m.tau*(frame-36)/18,walking=moving,seed=9)
    img,_=actor.pose(1+max(0,frame-36)/24)
    tile=terrain.subsurface((395,355,178,184)).copy()
    draw_group(tile,[(V(89,166),img,actor)])
    screening.blit(p.transform.scale_by(tile,2),(2+col*360,top+52))
  box(screening,'101d21',0,1050,720,70)
  label('Caminhada' if moving else 'Em repouso',360,1082,24,'c6d6cb')
  raw=p.image.tobytes(screening,'RGB')
  vid.stdin.write(raw)
vid.stdin.close();assert not vid.wait()
vid=stream('detalhes','960x1024')
for filename in ('estilo.png','campo.png'):
 slide=p.Surface((960,1024));slide.fill('#101d21')
 im=p.image.load(filename)
 dst=im.get_rect().fit(slide.get_rect())
 slide.blit(p.transform.smoothscale(im,dst.size),dst)
 data=p.image.tobytes(slide,'RGB')
 for i in range(24*5):vid.stdin.write(data)
vid.stdin.close();assert not vid.wait()
