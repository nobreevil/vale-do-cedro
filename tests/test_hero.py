import _bootstrap  # noqa: F401
from vale.game import *
from vale.engine.behavior import Expression
for i in range(8):
 h=Motion(RIGS['trainer'],i)
 for n in range(24):
  h.phase=n*m.pi/12
  for h.walking,k,rest in [(True,0,0),(True,1,0),(False,0,1),(False,.5,0)]:
   h.behavior.face=Expression(breath=1,rest=rest,notice=1-rest,blink=n%2)
   img,_=h.pose(n/24,order=k)
   r=img.get_bounding_rect()
   assert img.get_rect().inflate(-2,-2).contains(r),(i,n,k,r)
print('8 direções, 768 poses OK')
