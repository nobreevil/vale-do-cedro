import tempfile
from test_clinic import *
g=setup();g.click(V(950,224),1);assert g.dex==2
for i in (3,4,5,0,1,2):
 g.keydown(p.K_RIGHT);assert g.dex==i
 for j in range(8):
  g.keydown(p.K_UP);walk(g,3);g.draw()
assert g.t==0 and g.hit<0
p.image.save(g.ui, str(Path(tempfile.gettempdir())/'dex.png'))
g.click(V(275,535),1);assert g.dex==0
g.keydown(p.K_ESCAPE);walk(g,1);assert g.t>0 and g.dex is None
g=setup();g.life=120;g.keydown(p.K_8);walk(g,5)
assert g.active
state=g.t,g.hp,g.life,g.ready_in(g.book[7])
g.keydown(p.K_TAB);g.keydown(p.K_2);walk(g,60)
assert state==(g.t,g.hp,g.life,g.ready_in(g.book[7]))
g.keydown(p.K_TAB);walk(g,26);assert g.hp==72
print('Pokédex e retomada do combate OK')
