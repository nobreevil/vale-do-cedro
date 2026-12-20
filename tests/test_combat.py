import _bootstrap  # noqa: F401
from vale.game import *
for angle in range(0,360,45):
 g=Game(legacy=True)
 g.pet=V(730,451)
 g.foe=g.pet+V(185,0).rotate(angle)
 g.action(p.K_1)
 assert g.active
 for i in range(114):
  g.step(1/30,V())
  if i in (9,16,21,24,91,97):g.draw()
 assert g.hp==72 and g.life==105
 g.action(p.K_F8)
 assert not g.effects and camera(g)==V()
for rate in (24,40,60,120):
 g=Game(legacy=True)
 for _ in range(4):
  g.action(p.K_1)
  for i in range(int(rate*1.6)):g.step(1/rate,V())
 assert g.hp==0
 g.draw()
print('OK')
