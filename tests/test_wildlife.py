from encounter import *
for rate in (30,60,120):
 g=Game(legacy=True)
 g.pos=V(903,530)
 g.step(1/rate,V())
 assert g.ai.state=='Alerta' and not g.active
 g.paused=True
 g.step(2,V())
 assert not g.active
 g.paused=False
 g.pos=V(620,530)
 g.step(1/rate,V())
 assert g.ai.state=='Patrulha'
 g.pos=V(890,530)
 for _ in range(rate):g.step(1/rate,V())
 assert g.active
g=setup();g.roll.seed(1)
states=[]
for i in range(800):
 play_frame(g,i)
 assert walkable(g.foe)
 if not states or states[-1]!=g.ai.state:states.append(g.ai.state)
 if i==270:assert not g.active and g.foe.distance_to(g.ai.home)<4
 if i==510:before=g.foe.copy()
 if i==575:assert g.foe.distance_to(before)>120
assert g.caught and g.life<120 and g.hp==16
assert {'Alerta','Defesa','Perseguição','Retorno','Patrulha','Fuga'}<=set(states)
print(states)
