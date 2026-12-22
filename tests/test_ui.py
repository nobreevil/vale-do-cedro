from test_clinic import *
from vale.ui import box,hub,interface as ux
if __name__=='__main__':
 g=setup()
 def click(r):g.click(V(r.center),1)
 row=lambda name:hub.row([q[0] for q in hub.items(g)].index(name))
 click(ux.tray_rect('bag'));assert g.bag
 g.draw();click(ux.BAG_CLOSE);assert not g.bag
 g.keydown(p.K_i);g.keydown(p.K_ESCAPE);assert not g.bag and not g.paused
 click(ux.tray_rect('menu'));assert g.paused
 old=g.effects;g.draw();g.keydown(p.K_F8);assert g.effects!=old
 click(row('back'));assert not g.paused
 # Pausa: as setas escolhem, Enter abre a tela e tira da pausa.
 g.keydown(p.K_ESCAPE);g.draw();g.keydown(p.K_DOWN);g.keydown(p.K_DOWN);g.keydown(p.K_RETURN);assert g.bag and not g.paused
 g.keydown(p.K_ESCAPE);g.keydown(p.K_ESCAPE);click(row('dex'));assert g.dex is not None and not g.paused
 g.draw();g.keydown(p.K_ESCAPE);g.keydown(p.K_ESCAPE);click(row('keys'));assert g.options.page==0
 g.draw();g.keydown(p.K_ESCAPE);g.keydown(p.K_ESCAPE);g.keydown(p.K_ESCAPE);assert g.options is None and not g.paused
 g.keydown(p.K_h);g.draw();click(ux.tray_rect('bag'));assert not g.bag
 g.click(g.pos-g.cam,3);assert g.goal==g.pos
 g.keydown(p.K_h);click(ux.tray_rect('moves'));assert g.bar_time>0 and g.hit<0;click(ux.move_rect(-1));assert g.support_ready>0
 # Poção pela barra e pela tecla Z.
 g.bar_time=2.;g.life=10;n=g.progress.pack[1];click(ux.action_rect(1));assert g.life>10 and g.progress.pack[1]==n-1
 g.life=10;g.keydown(p.K_z);assert g.progress.pack[1]==n-2
 # Nenhum painel do campo cobre outro.
 rects=ux.hud_rects(g);assert all(not a.colliderect(b) for i,a in enumerate(rects) for b in rects[i+1:])
 g=setup();enter(g);g.click(V(550,200),1);click(ux.NO);assert not g.menu
 g.click(V(550,200),1);click(ux.YES);assert g.care is not None
 walk(g,170);assert not clinic.needed(g)
 g.keydown(p.K_RETURN);walk(g,51,V(1,0));g.keydown(p.K_RETURN)
 click(box.TABS[1]);assert g.tab==1
 click(box.CLOSE);assert not g.menu
 print('Interface OK')
