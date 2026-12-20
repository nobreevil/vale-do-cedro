from game import *
from v8.actors import RIGS as previous
import subprocess
s=p.Surface((1120,1200))
for i,source in enumerate([previous,RIGS]):
 for j,key in enumerate(['stantler','blastoise']):
  actor=Motion(source[key],0)
  img,_=actor.rig.draw(1,0,False,'side')
  if i:img,_=actor.pose(1)
  ui.blit(terrain,(-376,-298))
  q=V(140,251)
  draw_group(ui,[(q,img,actor)])
  panel(87,20,106,30,8)
  text(140,26,['ANTES','AGORA'][i],'fff0bc',16)
  s.blit(p.transform.scale(ui.subsurface((0,0,280,300)),(560,600)),(560*i,600*j))
box(s,'171820',558,0,4,1200)
box(s,'171820',0,598,1120,4)
p.image.save(s,'estilo.png')
v=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1200x720 -r 30 -i - -c:v libx264 -threads 5 -preset veryfast -crf 16 -pix_fmt yuv420p -movflags +faststart estilo.mp4'.split(),stdin=subprocess.PIPE)
g=Game()
g.wild.facing=0;g.companion.facing=0
for i in range(401):
 if i==57:g.click(V(782,460)-g.cam,3)
 if i==163:g.click(V(757,480)-g.cam,3)
 if i==256 or i==370:g.action(p.K_1)
 g.step(1/30,V())
 g.draw()
 shot=p.transform.scale(ui.subsurface((405,98,600,360)) if i<295 else ui,(1200,720))
 if i==270:p.image.save(shot,'campo.png')
 v.stdin.write(p.image.tobytes(shot,'RGB'))
v.stdin.close()
assert v.wait()==0 and g.life==105 and g.hp==44
