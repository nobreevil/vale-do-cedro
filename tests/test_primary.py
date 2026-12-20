import _bootstrap  # noqa: F401
from vale.game import *
for level,move in [(1,GUN),(16,BEAM),(36,HYDRO)]:
 for direction in range(8):
  prog=Growth();prog.switch();prog.gain(sum(100+20*i for i in range(level-1)))
  g=Game(prog,legacy=True);g.audio=lambda key:None
  g.foe=g.pet+V(180,0).rotate(45*direction)
  g.herd.depart=100
  g.action(p.K_1)
  assert g.move==move and g.pending==move.power
  for i in range(100):
   g.step(.01,V())
   assert g.hp==(100 if g.t<move.impact else 100-move.power)
   if i in (12,39,56,72):
    g.draw(False)
    assert g.companion.facing==direction
  assert g.weather.damage(move)==move.power
print('24 disparos OK')
