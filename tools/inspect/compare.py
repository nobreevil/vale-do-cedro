from game import *
import v3.actors as old
import render
s=p.Surface((1080,612))
for i,actor in enumerate([old.blastoise,blastoise]):
 render.blastoise=actor
 g=Game();g.step(.8,V());g.draw()
 print(actor(.8,0,False,0,0,0)[0].get_bounding_rect())
 text(682,377,['ANTES','AGORA'][i],'fff3c7',14)
 s.blit(p.transform.scale_by(ui.subsurface((592,191,180,204)),3),(540*i,0))
p.draw.line(s,'black',(540,0),(540,612),4)
p.image.save(s,'comparativo.png')
import subprocess
v=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1080x612 -r 30 -i - -c:v libx264 -threads 4 -preset veryfast -crf 16 -pix_fmt yuv420p -movflags +faststart comparacao.mp4'.split(),stdin=subprocess.PIPE)
g=Game()
g.pet=V(555,460)
g.pos=V(412,406)
g.goal=g.pet.copy()
for frame in range(240):
 if frame==36:g.click(V(732,450)-g.cam,3)
 if frame==119 or frame==185:g.action(p.K_1)
 g.step(1/30,V(36<=frame<74,0))
 q=g.pet-g.cam
 for i,actor in enumerate([old.blastoise,blastoise]):
  render.blastoise=actor
  g.draw()
  text(q.x,q.y+18,['ANTES','AGORA'][i],'fff3c7',14)
  s.blit(p.transform.scale_by(ui.subsurface((round(q.x)-90,round(q.y)-166,180,204)),3),(540*i,0))
 p.draw.line(s,'black',(540,0),(540,612),4)
 v.stdin.write(p.image.tobytes(s,'RGB'))
v.stdin.close()
assert v.wait()==0 and g.hp==44
