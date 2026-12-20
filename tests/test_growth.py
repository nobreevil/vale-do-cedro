import _bootstrap  # noqa: F401
from vale.game import *
from tempfile import TemporaryDirectory
from vale.gameplay.progress import stage_for
assert [stage_for(n) for n in (1,15,16,35,36,100)]==['squirtle']*2+['wartortle']*2+['blastoise']*2
def step(g,n):
 for i in range(n):g.step(1/30,V())
with TemporaryDirectory(dir='.') as folder:
 path=Path(folder)/'progress.json'
 g=Game(Growth(path),legacy=True)
 assert g.progress.form=='blastoise' and g.progress.level==36
 g.action(p.K_5);assert not g.active
 for battle in range(2):
  for i in range(4):
   g.action(p.K_1)
   step(g,47)
  assert not g.hp
  if not battle:
   assert g.progress.xp==60 and g.growing is None
   g.action(p.K_r)
 assert g.progress.xp==20 and g.progress.level==37
 step(g,17)
 g.action(p.K_ESCAPE);age=g.growing;step(g,45);assert g.growing==age
 g.action(p.K_ESCAPE);step(g,160);g.draw()
 assert g.companion.rig==RIGS['blastoise'] and g.growing is None
 g=Game(Growth(path),legacy=True)
 assert g.life==126 and g.progress.form=='blastoise'
 g.action(p.K_5);step(g,30);g.draw()
 assert g.hp==64
 assert g.progress.level==37 and 4 in g.progress.skills
print('Níveis, persistência e golpe OK')
with TemporaryDirectory(dir='.') as folder:
 path=Path(folder)/'progress.json'
 path.write_text('{"partner":"blastoise","xp":{"blastoise":120}}')
 g=Game(Growth(path),legacy=True)
 g.action(p.K_p)
 assert g.progress.level==1 and g.progress.form=='squirtle'
 for level,form in [(15,'wartortle'),(35,'blastoise')]:
  g.progress.total['squirtle']=sum(100+20*i for i in range(level))-40
  g.progress.refresh()
  g=Game(g.progress,legacy=True)
  g.earn(60)
  step(g,180)
  assert g.life==g.progress.max_hp and g.companion.rig==RIGS[form]
  g=Game(Growth(path),legacy=True)
  assert g.progress.level==level+1 and g.progress.form==form and g.progress.xp==20
  g.action(p.K_p)
  assert g.progress.level==37
  g.action(p.K_p)
  assert g.progress.level==level+1
print('Duas evoluções e migração OK')
for level in (1,16):
 for key in (p.K_1,p.K_2,p.K_4):
  partner=Growth()
  partner.switch()
  partner.gain(sum(100+20*i for i in range(level-1)))
  g=Game(partner,legacy=True)
  g.action(key)
  g.action(p.K_p)
  assert g.progress.key=='squirtle'
  for frame in range(50):
   g.step(1/30,V())
   if frame%6==0:g.draw()
  assert g.hp<100
print('Combate dos dois parceiros OK')
