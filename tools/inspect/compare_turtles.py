from game import *
from previous_turtles import turtle as old
from dataclasses import replace
from functools import partial
import subprocess
frame=p.Surface((800,1120))
def label(t,x,y,sz,col='fff3d9'):
 im=font(sz).render(t,True,C(col))
 frame.blit(im,im.get_rect(center=(x,y)))
pipe=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 800x1120 -r 30 -i - -stream_loop -1 -i audio/morning.wav -t 24 -af volume=0.55 -c:a aac -c:v libx264 -threads 5 -preset veryfast -crf 20 -maxrate 4400k -bufsize 6M -pix_fmt yuv420p -movflags +faststart angulos.mp4'.split(),stdin=subprocess.PIPE)
groups=[]
for before in [True,False]:
 group=[]
 for j,key in enumerate(['squirtle','wartortle']):
  rig=RIGS[key]
  if before:rig=replace(rig,draw=partial(old,adult=bool(j)))
  group.append(Motion(rig,seed=22+j))
 groups.append(group)
offset=V(355,488)
for i in range(720):
 n,j=divmod(i,90)
 direction=[6,7,0,1,2,3,4,5][n]
 title=['Costas','Diagonal superior direita','Perfil direito','Diagonal inferior direita','Frente','Diagonal inferior esquerda','Perfil esquerdo','Diagonal superior esquerda'][n]
 frame.fill(C('0b1b25'))
 label(title,400,39,32)
 for k in range(8):box(frame,'ffd071' if k==n else '324c58',58+k*86,78,80,5)
 walking=23<=j<83
 if walking:offset+=V(1.85,0).rotate(direction*45)
 for row,group in enumerate(groups):
  bg=terrain.subsurface((round(offset.x),round(offset.y),320,152)).copy()
  poses=[]
  for k,actor in enumerate(group):
   actor.walking=walking;actor.facing=direction
   if walking:actor.phase+=m.tau*1.85/actor.rig.stride
   else:actor.phase=0
   actor.react(1/30)
   poses.append((V(83+k*149,125),actor.pose(i/30)[0],actor))
  draw_group(bg,poses)
  frame.blit(p.transform.scale(bg,(800,380)),(0,162+row*452))
  label(['ANTERIOR','ATUAL'][row],400,128+row*452,25,['d2dbe0','7df4d3'][row])
 label('Squirtle',206,1052,31);label('Wartortle',580,1052,31)
 pipe.stdin.write(p.image.tobytes(frame,'RGB'))
pipe.stdin.close()
assert pipe.wait()==0
