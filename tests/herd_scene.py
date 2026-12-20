import _bootstrap  # noqa: F401
from vale.game import *
def setup():
 g=Game(legacy=True);g.pos=V(805,592);g.pet=V(913,693)
 g.hero.facing=4;g.companion.facing=4;g.weather=Weather(8)
 g.hour=15.65;g.goal=g.pet.copy()
 return g
def advance(g,i):
 d=V(-1 if 230<=i<250 else 1 if 323<=i<343 else 0,0)
 g.step(1/30,d)
if __name__=='__main__':
 g=setup()
 for i in range(721):
  advance(g,i)
  if not i%30:print(i,int(g.pos.x),int(g.pet.x),g.herd.phase,[(m.state,round(m.pos.x),round(m.pos.y)) for m in g.herd.members])
