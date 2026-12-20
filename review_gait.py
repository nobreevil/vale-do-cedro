"""Eight directions with eight samples per stride for any registered actor."""
from game import *
import sys
directions=(2,1,0,7,6,5,4,3)
def review(name):
 rig=RIGS[name]
 actor=Motion(rig,seed=25)
 side=max(144,rig.anchor+30,rig.shadow[0]*3)
 sheet=p.Surface((side*8,side*8))
 for row,d in enumerate(directions):
  actor.facing=d
  for col in range(8):
   actor.walking=True
   actor.phase=col*m.tau/8
   actor.react(1/30)
   tile=sheet.subsurface((side*col,side*row,side,side))
   tile.fill(C('68794b' if (row+col)%2 else '607245'))
   draw_group(tile,[(V(side/2,side-20),actor.pose(col/8)[0],actor)])
 p.image.save(sheet,'gait-'+name+'.png')
if __name__=='__main__':
 for name in sys.argv[1:] or RIGS:review(name)
