import _bootstrap  # noqa: F401
from arena import arena
from vale.game import *
from tempfile import TemporaryDirectory
def setup(form,level):
 progress=Growth()
 progress.key='stantler' if form=='stantler' else 'squirtle'
 progress.captured=True
 progress.gain(sum(100+20*i for i in range(level-(16 if form=='stantler' else 1))))
 g=arena(progress)
 g.book_mode=True
 g.foe=V(949,479);g.wait=20;g.herd.depart=100
 assert g.progress.form==form
 return g
levels=dict(squirtle=15,wartortle=35,blastoise=42,stantler=28)
if __name__=='__main__':
 for form,level in levels.items():
  for i,s in enumerate(BOOKS[form]):
   g=setup(form,level)
   g.keydown(KEYS[i])
   assert g.pending==s.move.power and g.move==s.move,(form,i)
   for frame in range(1,round(s.move.duration*30)+3):
    g.step(1/30,V())
    assert g.hp==(100 if g.t<s.move.impact else 100-s.move.power),(form,i,g.t)
    if frame%6==0:g.draw()
   old=g.hit
   g.keydown(KEYS[i]);assert g.hit==old
   g.click(V(ux.move_rect(0 if i else 1,ux.places(g)).center),1);assert g.hit>old
   print(form,i+1,s.name)
 with TemporaryDirectory() as d:
  path=Path(d)/'save.json'
  g=arena(Growth(path));g.book_mode=True
  g.keydown(p.K_0);assert not g.active
  g.hp=20;g.roll.seed(1);g.action(p.K_e)
  for _ in range(210):g.step(1/30,V())
  g=arena(Growth(path));g.action(p.K_p);g.action(p.K_p)
  assert g.progress.form=='stantler'
  assert 5<=g.progress.level<=7
  g.keydown(p.K_3);assert not g.active
  g.keydown(p.K_1);assert g.move==BOOKS['stantler'][0].move
 g=setup('stantler',28);g.keydown(p.K_g)
 assert g.sleeping(g.wild)
 for _ in range(60):g.step(1/30,V())
 g.draw();assert g.sleeping(g.wild)
 for _ in range(60):g.step(1/30,V())
 assert not g.sleeping(g.wild)
 g=setup('squirtle',15);g.life=15;g.keydown(p.K_g)
 for _ in range(45):g.step(1/30,V())
 g.keydown(p.K_3)
 assert g.pending==round(round(18*1.25)*1.5)
 g=setup('blastoise',42);g.keydown(p.K_8);g.step(.22,V())
 g.keydown(p.K_ESCAPE);remaining=g.ready_in(g.book[-1])
 g.step(3,V());assert remaining==g.ready_in(g.book[-1])
