from game import *
import v7.actors as previous
import subprocess
out=p.Surface((1200,720))
def pair(t):
 for i,source in enumerate([previous,RIGS]):
  actor=Motion((source.RIGS if i==0 else source)['stantler'],3)
  img,_=actor.pose(t)
  ui.blit(terrain,(-700,-350))
  q=V(120,201)
  draw_group(ui,[(q,img,actor)])
  panel(63,8,114,26,9)
  text(120,13,'ANTES' if not i else 'AGORA','fff0c4')
  out.blit(p.transform.scale(ui.subsurface((20,0,200,240)),(600,720)),(600*i,0))
 box(out,'131d25',598,0,4,720)
pair(1)
p.image.save(out,'stantler.png')
v=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1200x720 -r 30 -i - -c:v libx264 -threads 5 -preset veryfast -crf 16 -pix_fmt yuv420p -movflags +faststart stantler.mp4'.split(),stdin=subprocess.PIPE)
g=Game()
for i in range(405):
 if i<60:pair(i/30)
 else:
  if i==286:g.action(p.K_1)
  g.step(1/30,V());g.draw()
  if i<248:
   q=g.foe-g.cam
   out=p.transform.scale(ui.subsurface((round(q.x)-234,round(q.y)-212,400,240)),(1200,720))
  else:out=p.transform.scale(ui.subsurface((410,80,640,384)),(1200,720))
  if i==274:p.image.save(out,'encontro.png')
 v.stdin.write(p.image.tobytes(out,'RGB'))
v.stdin.close()
assert v.wait()==0 and g.life==105
