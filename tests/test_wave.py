from wave_scene import *
from itertools import combinations
for fps in (24,30,60,120):
 g=setup();g.audio=lambda s:None
 g.action(p.K_4)
 assert g.attack==3 and g.herd.selected is g.herd.members[0]
 g.action(p.K_ESCAPE);g.step(2,V());assert g.t==0
 g.action(p.K_ESCAPE)
 for _ in range(fps):g.step(1/fps,V())
 assert all(m.hp==100 for m in g.herd.members)
 for _ in range(fps):g.step(1/fps,V())
 assert all(m.hp==76 for m in g.herd.members) and g.last_hits==3
g=setup()
events=[]
g.audio=events.append
for i in range(570):
 play_frame(g,i)
 assert all(walkable(m.pos) for m in g.herd.members)
 assert g.hp==(g.herd.selected.hp if g.herd.selected else 100)
 if i in (58,65,90,140,240,345,499):g.draw()
 if i==200:assert all(m.cast>0 for m in g.herd.members)
 if i==315:assert [m.state for m in g.herd.members]==['Recuo','Protegendo','Protegendo']
 if i==400:assert g.herd.selected.hp and g.herd.members[0].hp==0
 if i==470:assert g.last_hits==1
assert g.life<120 and events.count('wave')==3
g=setup();g.weather.rain=.65
from vale.ui.interface import move_rect
g.click(V(move_rect(6).center),1)
assert g.attack==3 and g.pending==30
for i in range(68):g.step(1/30,V())
assert g.hp==70
m=g.herd.members[2]
g.click(m.pos-g.cam-V(0,70),1)
assert g.herd.selected is m
print('Maré Alta OK')
g=setup()
for i in range(374):play_frame(g,i)
assert g.herd.selected is not g.herd.members[0] and g.impact_position==g.herd.members[0].pos
assert g.impact_position.distance_to(g.foe)>100
g.draw()
g=setup()
for i in range(273):play_frame(g,i)
g.roll.seed(1)
g.action(p.K_e)
assert g.attempt
for i in range(200):g.step(1/30,V())
assert g.caught
