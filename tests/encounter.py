import _bootstrap  # noqa: F401
from vale.game import *
def setup():
 g=Game(legacy=True)
 g.pos=V(650,545);g.pet=V(760,545)
 g.companion.facing=0;g.wild.facing=4
 g.wait=.45;g.hour=16
 return g
def play_frame(g,i):
 if i==105:g.click(V(925,545)-g.cam,3)
 if i==150:g.action(p.K_f)
 if i==337:g.click(V(824,545)-g.cam,3)
 if i==535:g.click(V(926,530)-g.cam,3)
 if i in (365,420,475):g.action(p.K_1)
 if i==584:g.action(p.K_e)
 g.step(1/30,V(-1 if 151<=i<192 else 1 if 291<=i<335 or 527<=i<558 else 0,-1 if 527<=i<558 else 0))
if __name__=='__main__':
 g=setup()
 for i in range(660):
  play_frame(g,i)
  if not i%15:print(i,g.ai.state,round(g.pos.x),round(g.pet.x),g.foe,g.hp,g.life,g.caught)
