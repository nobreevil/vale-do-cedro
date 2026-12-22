import tempfile
from test_clinic import *
from vale.ui import dex,interface as ux
g=setup();g.click(V(ux.tray_rect('dex').center),1);assert g.dex==8
for i in (9,10,11,12,13,14):
 g.keydown(p.K_RIGHT);assert g.dex==i
 for j in range(8):
  g.keydown(p.K_UP);walk(g,3);g.draw()
assert g.t==0 and g.hit<0
p.image.save(g.ui, str(Path(tempfile.gettempdir())/'dex.png'))
g.click(V(dex.dex_cell(0).center),1);assert g.dex==13
g.keydown(p.K_ESCAPE);walk(g,1);assert g.t>0 and g.dex is None
g=setup();g.life=120;g.keydown(p.K_8);walk(g,5)
assert g.active
state=g.t,g.hp,g.life,g.ready_in(g.book[7])
g.keydown(p.K_TAB);g.keydown(p.K_2);walk(g,60)
assert state==(g.t,g.hp,g.life,g.ready_in(g.book[7]))
g.keydown(p.K_TAB);walk(g,26);assert g.hp==72
print('Pokédex e retomada do combate OK')
