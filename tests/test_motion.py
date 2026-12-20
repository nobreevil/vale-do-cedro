import _bootstrap  # noqa: F401
from vale.game import *
from vale.engine.motion import DIRECTIONS, Rig
def check(rig):
 for i in range(8):
  m=Motion(rig)
  q=V()
  d=V(1,0).rotate(i*45)
  m.move(q,d,.1,lambda pos:True)
  assert m.facing==i and abs(q.length()-rig.speed*.1)<1e-5
  assert m.pose(1)[0].get_bounding_rect().width
  phase=m.phase
  m.move(q,-d,.1,lambda pos:False)
  assert not m.walking and m.phase==phase and m.facing==i
  m.pose(1)
for rig in RIGS.values():check(rig)
check(Rig(walker,121,70,82,(31,10),84))
g=Game()
seen=set()
for i in range(350):
 g.step(1/50,V())
 if g.wild.walking:seen.add(g.wild.facing)
assert len(seen)==8,seen
print('OK',seen)
