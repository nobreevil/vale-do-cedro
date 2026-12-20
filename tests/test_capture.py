import _bootstrap  # noqa: F401
from arena import arena
from vale.game import *
from vale.gameplay.capture import RADIUS,shell
assert shell().get_bounding_rect().width<=20
for rate in (24,30,60,120):
 for seed,success in [(15,False),(1,True)]:
  g=arena();g.hp=22;g.roll.seed(seed)
  events=[];g.audio=events.append
  g.action(p.K_e);a=g.attempt
  g.action(p.K_e);g.action(p.K_1)
  assert g.balls==8 and g.attempt is a
  g.action(p.K_ESCAPE);g.step(1,V());assert a.age==0
  g.action(p.K_ESCAPE)
  moving=False;rocks=0;seen=False
  while g.attempt:
   g.step(1/rate,V())
   if a.angle() and not moving:rocks+=1
   moving=bool(a.angle())
   if not seen and a.age>a.result+.1:
    g.draw(show_hud=False)
    color=g.ui.get_at(tuple(map(round,g.foe-g.cam-V(0,RADIUS))))
    assert (color.g>color.r)==success and not a.angle()
    seen=True
   assert a.age<7
  assert seen and rocks==events.count('rock')==2+success and g.caught==success
  assert [sound for sound in events if sound!='herd']==['toss','open','dismiss','beam','land']+['rock']*rocks+(['won','xp'] if success else ['lost','release'])
  if not success:
   g.action(p.K_e);assert g.attempt and g.balls==7
print('Captura OK')
