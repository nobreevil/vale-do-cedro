import _bootstrap  # noqa: F401
from vale.game import *
from arena import arena
from tempfile import TemporaryDirectory
from vale.ui import box
def walk(g,n,d=V()):
 for _ in range(n):g.step(1/30,d)
def enter(g):
 walk(g,9,V(1,0));walk(g,171,V(0,-1))
 assert clinic.near(g),g.pos
 assert not g.area
 walk(g,13,V(0,-1));assert g.area=='hall'
 walk(g,41,V(0,-1));assert village.spot(g)=='talk'
def setup(path=None):
 g=arena(Growth(path));g.progress.captured=True;g.life=37;g.reserve={'squirtle':(0,14),'stantler':(26,8)}
 g.wait=100;g.herd.depart=100
 return g
if __name__=='__main__':
 with TemporaryDirectory() as d:
  path=Path(d)/'save.json'
  g=setup(path);g.action(p.K_c);assert not g.area
  enter(g);g.draw();p.image.save(g.ui, str(Path(d)/'hall.png'))
  confirm=lambda:g.keydown(p.K_RETURN)
  confirm();assert g.menu=='talk' and not g.care
  g.keydown(p.K_ESCAPE);assert g.life==37
  confirm();confirm();walk(g,45)
  g.keydown(p.K_ESCAPE);age=g.care;walk(g,30);assert g.care==age
  g.keydown(p.K_ESCAPE);walk(g,125);assert g.menu=='done' and not clinic.needed(g)
  confirm();walk(g,51,V(1,0));confirm();assert g.menu=='depot',g.local
  g.keydown(p.K_RIGHT);g.keydown(p.K_g);assert 'squirtle' not in party.roster(g)
  g.keydown(p.K_TAB);g.keydown(p.K_g);assert g.balls==8
  h=Game(Growth(path));assert h.balls==8 and h.progress.stored=={'squirtle'} and h.progress.vault[0]==1
  g.keydown(p.K_r);assert g.balls==9
  g.keydown(p.K_TAB);g.keydown(p.K_RIGHT);g.keydown(p.K_SPACE);assert len(party.roster(g))==3
  g.keydown(p.K_ESCAPE);walk(g,51,V(-1,0));walk(g,55,V(0,1))
  assert not g.area
  walk(g,114,V(0,1))
  walk(g,55,V(0,1));walk(g,51,V(1,0));g.action(p.K_8);walk(g,35);assert g.hp==72,(g.pos,g.pet,g.foe,g.note)
 print('Rota, diálogo, cura, depósito, persistência e volta ao combate OK')
 g=Game();enter(g)
 g.click(V(548,208),1);confirm();assert g.menu=='healthy'
 confirm();walk(g,51,V(1,0));confirm()
 tap=lambda *q:[g.click(V(r.center),1) for r in q]
 tap(box.cell(0),box.STORE);assert g.progress.key=='squirtle' and g.progress.stored=={'blastoise'}
 tap(box.cell(1),box.STORE);assert g.progress.stored=={'blastoise'}
 tap(box.cell(0),box.TAKE);assert not g.progress.stored
 g.keydown(p.K_TAB)
 for i in range(5):
  count=g.progress.pack[i]
  tap(box.cell(i),box.STORE);assert g.progress.pack[i]==count-1
  tap(box.TAKE);assert g.progress.pack[i]==count
 print('Depósito por mouse, parceiro ativo e proteção da equipe OK')
 g=Game();walk(g,9,V(1,0))
 for i in range(171):
  cam=g.cam
  walk(g,1,V(0,-1))
  assert (g.cam-cam).length()<10 and not g.area and walkable(g.pos)
  assert g.pet.distance_to(g.pos)<151
 assert clinic.near(g)
 assert not walkable(V(377-75,688-923))
 assert not walkable(V(1190-75,686-923))
 assert not walkable(V(525-75,386-923))
 print('Travessia contínua e colisões OK')
