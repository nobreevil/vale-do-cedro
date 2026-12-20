import _bootstrap  # noqa: F401
from vale.game import *
def setup():
 g=Game(legacy=True)
 g.pos=V(793,542);g.pet=V(697,558)
 g.goal=g.pet.copy()
 g.hero.facing=4;g.companion.facing=4
 g.hour=15.4;g.weather=Weather(8)
 return g
def play_frame(g,i):
 if i in (33,212,425):g.action(p.K_4)
 if i in (115,351):g.action(p.K_1)
 if i==182:g.action(p.K_3)
 if i==501:g.action(p.K_2)
 g.step(1/30,V())
if __name__=='__main__':
 g=setup()
 for i in range(570):
  play_frame(g,i)
  if i%15==0:
   print(i,g.life,g.hp,g.attack,g.last_hits,[(m.hp,int(m.pos.x),int(m.pos.y),m.state) for m in g.herd.members])
   g.draw()
