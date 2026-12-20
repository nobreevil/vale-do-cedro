import _bootstrap  # noqa: F401
from vale.game import *
from vale.engine.weather import Weather
w=Weather(8)
for i in range(4):
 w.step(100,lambda k:None,V())
 assert w.target in ('Limpo','Chuva','Neblina','Tempestade')
g=Game(legacy=True)
events=[]
g.audio=events.append
def run(n):
 for _ in range(n):g.step(1/30,V())
g.action(p.K_1)
g.weather.transition('Chuva',.3)
run(60)
assert g.hp==72 and g.damage==28
g.action(p.K_1);run(60)
assert g.hp==37 and g.damage==35
assert g.weather.damage(BUBBLES)==20 and g.weather.damage(PSY)==15
g.weather.transition('Tempestade',1);run(41);g.draw()
assert g.weather.flash>.8
g.action(p.K_ESCAPE)
t=g.weather.t;run(20);assert g.weather.t==t
g.action(p.K_ESCAPE);g.action(p.K_F8);g.draw()
run(40)
assert events.count('thunder')==1
g.weather.transition('Neblina',1);run(40);g.draw()
assert g.weather.damage(HYDRO)==28 and g.weather.fog==1
print(events)
