from game import *
from motion import DIRECTIONS
out=p.Surface((680,8*165))
for i,k in enumerate([6,7,0,1,2,3,4,5]):
 ui.blit(terrain,(-380,-355))
 for j,(key,rig) in enumerate((k,RIGS[k]) for k in ('trainer','blastoise','stantler')):
  motion=Motion(rig,k,1,True)
  img,_=motion.pose(1)
  q=V(185+195*j,150)
  ground(ui,q,*rig.shadow)
  ui.blit(img,img.get_rect(midbottom=(q.x,q.y+img.get_height()-rig.anchor)))
 text(53,71,DIRECTIONS[k],'ffe393',24)
 box(ui,'17221e',0,163,680,2)
 out.blit(ui,(0,i*165),(0,0,680,165))
p.image.save(out,'direcoes.png')
