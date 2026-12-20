from game import *
from behavior import Expression
s=p.Surface((1000,800));s.fill('#737954')
for row in range(5):
 for col,f in enumerate([2,1,0,7,6]):
  h=Motion(RIGS['blastoise'],f,[0,1.57,4.71,0,0][row],row in (1,2))
  h.behavior.face=Expression(rest=int(row==4))
  im=h.pose(1,kick=.95*int(row==3),brace=int(row==3))[0]
  s.blit(im,(100+col*200-im.get_width()//2,row*160-5))
p.image.save(s,'arm_grid.png')
