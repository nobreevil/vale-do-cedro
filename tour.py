from game import *
import subprocess
fps=30
v=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1280x720 -r 30 -i - -c:v libx264 -threads 5 -preset veryfast -crf 16 -pix_fmt yuv420p -movflags +faststart caminhada.mp4'.split(),stdin=subprocess.PIPE)
def emit(area):
 frame=p.transform.scale(ui.subsurface(area),(1280,720))
 v.stdin.write(p.image.tobytes(frame,'RGB'))
actors=[Motion(RIGS[k]) for k in ('trainer','blastoise','stantler')]
names=['Kaio','Blastoise','Stantler']
origin=V(670,490)
pos=[origin.copy() for _ in actors]
for n,name in enumerate(['Norte','Nordeste','Leste','Sudeste','Sul','Sudoeste','Oeste','Noroeste']):
 direction=V(0,-1).rotate(45*n)
 for frame in range(39):
  t=(n*39+frame)/fps
  cam=V(338,327)+(pos[0]-origin)*.24
  ui.blit(terrain,-cam)
  woodland(ui,cam,t)
  images=[]
  for j,mover in enumerate(actors):
   mover.move(pos[j],direction,1/fps,lambda q:True)
   q=V(116+202*j,240)
   img,_=mover.pose(t)
   images.append((q,img,mover))
   tag(q,mover.rig.tag,names[j],1)
  draw_group(ui,images)
  panel(202,13,236,44,12)
  text(320,22,name.upper(),'ffdf8a',19)
  for i in range(8):dot(ui,'ffdf8a' if i==n else '343433',250+i*20,309,5)
  emit((0,0,640,360))
g=Game()
g.wait=.3
for i in range(246):
 if i==3:g.click(V(814,398)-g.cam,3)
 if i==37:g.click(V(754,482)-g.cam,3)
 if i==128:g.action(p.K_1)
 if i==182:g.action(p.K_2)
 g.step(1/fps,V(1,1) if i<13 else V(-1,0) if 42<i<57 else V())
 g.draw()
 emit((380,65,640,360))
v.stdin.close()
assert v.wait()==0
