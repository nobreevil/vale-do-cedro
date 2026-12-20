import _bootstrap  # noqa: F401
from arena import arena
from vale.game import *
from dataclasses import replace
for rig in RIGS.values():
 actor=Motion(rig,seed=12)
 for i in range(round((rig.temperament.first_rest+rig.temperament.duration*.5)*60)):
  actor.react(1/60)
 assert actor.behavior.face.rest>.95
 for direction in range(8):
  actor.facing=direction
  actor.pose(1)
 actor.walking=True
 actor.react(1/60)
 assert not actor.behavior.face.rest
 actor.walking=False
 for _ in range(30):actor.react(1/60,focus=V(20,0))
 assert actor.behavior.face.notice>.9
 for _ in range(60):actor.react(1/60,True,.1,V(20,0))
 e=actor.behavior.face
 assert e.tired>.95 and not e.notice and not e.rest
g=arena()
seen=[0]*3
for _ in range(360):
 g.step(1/30,V())
 for j,actor in enumerate([g.hero,g.companion,g.wild]):
  seen[j]=max(seen[j],actor.behavior.face.notice)
assert min(seen)>.85,seen
g.action(p.K_ESCAPE)
before=replace(g.companion.behavior.face)
g.step(.1,V(1,0));g.draw()
assert g.companion.behavior.face==before
print('OK',seen)
