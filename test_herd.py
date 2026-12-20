from herd_scene import *
from itertools import combinations
g=setup()
events=[];g.audio=events.append
phases=set()
for i in range(630):
 advance(g,i)
 phases.add(g.herd.phase)
 members=g.herd.members
 assert all(walkable(m.pos) for m in members)
 assert all(m.pos.distance_to(n.pos)>=115 for m,n in combinations(members,2))
 if i==120:assert members[0].actor.walking and not members[2].actor.walking
 if i==450:assert g.herd.phase=='Pasto'
print(phases,events)
assert {'Pasto','Alerta','Fuga','Trilha','Reagrupando'}<=phases and events.count('herd')==1
for idx in range(3):
 g=setup();m=g.herd.members[idx]
 g.pos=m.pos+V(128,0);g.pet=m.pos+V(148,0)
 g.click(m.pos-g.cam-V(0,70),1)
 assert g.active and g.wild==m.actor and len(list(g.herd.visible()))==3
 for i in range(36):g.step(1/30,V())
 assert g.hp==72
 g.draw()
 g.action(p.K_ESCAPE)
 old=[v.pos.copy() for v in g.herd.members]
 g.step(1,V())
 assert old==[v.pos for v in g.herd.members]
print('Bando OK')
g=setup()
g.click(g.herd.members[2].pos-g.cam-V(0,70),1)
if not g.active:
 g.pet=V(810,701)
 g.click(g.herd.members[2].pos-g.cam-V(0,70),1)
assert g.herd.selected
g.pos=V(1110,415);g.pet=V(1150,420)
for _ in range(200):g.step(1/30,V())
assert not g.herd.selected and g.herd.saved is None
