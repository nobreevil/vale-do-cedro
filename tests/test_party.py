import _bootstrap  # noqa: F401
from arena import arena
from vale.game import *
from tempfile import TemporaryDirectory
def run(g,n):
 for _ in range(n):g.step(1/30,V())
with TemporaryDirectory() as d:
 g=arena(Growth(Path(d)/'save.json'))
 g.audio=lambda key:None
 g.keydown(p.K_F3);assert not g.swapping
 g.keydown(p.K_8);g.keydown(p.K_F2)
 assert not g.swapping
 run(g,48)
 g.life=70;g.support_ready=22
 g.keydown(p.K_F2);assert g.swapping
 g.keydown(p.K_ESCAPE);run(g,30);assert g.swap_age==0
 g.keydown(p.K_ESCAPE)
 run(g,16);g.draw()
 assert g.progress.form=='blastoise'
 run(g,20);g.draw()
 assert g.progress.form=='squirtle' and g.support_ready==0
 assert party.stats(g,'blastoise')[1:]==(70,22)
 assert g.ready_in(g.book[1])==0
 g.keydown(p.K_F1);assert not g.swapping
 run(g,76)
 g.click(V(dict(ux.team_rects(g))['blastoise'].center),1)
 run(g,36);assert g.life==70 and g.support_ready==22 and g.ready_in(g.book[7])>0
 g.life=0;g.keydown(p.K_p);run(g,36)
 assert g.progress.key=='squirtle' and g.life>0
 assert Growth(g.progress.path).key=='squirtle'
 run(g,78);g.keydown(p.K_F1);assert not g.swapping
 g=arena();g.hp=18;g.roll.seed(1);g.action(p.K_e);g.action(p.K_F2);assert not g.swapping
 run(g,210);assert g.caught
 g.action(p.K_r);g.action(p.K_F3);run(g,36)
 assert g.progress.form=='stantler'
print('Trocas, captura, reservas, recargas, pausa e persistência OK')
