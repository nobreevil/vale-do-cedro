import _bootstrap  # noqa: F401
from vale.game import *
g=Game(legacy=True)
def run(n):
 for i in range(n):g.step(1/60,V())
g.action(p.K_1)
run(39);assert g.hp==100
run(1);assert g.hp==72 and len(g.wet)==1
g.action(p.K_2);assert g.attack==0
g.action(p.K_ESCAPE);t=g.t;run(60);assert g.t==t
g.action(p.K_ESCAPE)
run(157);assert g.life==105
g.action(p.K_1);run(96);assert g.hp==44
g.action(p.K_1);run(96);assert g.hp==16
g.roll.seed(1);g.action(p.K_e);run(37);assert g.attempt and not g.caught;run(360);assert g.caught
g.draw()
g.action(p.K_r);g.action(p.K_2);run(21);assert g.hp==84
g.life=81;run(40);g.action(p.K_3);assert g.life==106
