from test_clinic import *
if __name__=='__main__':
 g=setup()
 def click(x,y):g.click(V(x,y),1)
 click(907,613);assert g.bag
 g.draw();click(1046,232);assert not g.bag
 g.keydown(p.K_i);g.keydown(p.K_ESCAPE);assert not g.bag and not g.paused
 click(970,612);assert g.paused
 old=g.effects;g.draw();click(500,430);assert g.effects!=old
 click(550,510);assert not g.paused
 g.keydown(p.K_h);g.draw();click(907,613);assert not g.bag
 g.click(g.pos-g.cam,3);assert g.goal==g.pos
 g.keydown(p.K_h);click(127,613);assert g.support_ready>0
 g=setup();enter(g);click(550,200);click(801,582);assert not g.menu
 click(550,200);click(521,582);assert g.care is not None
 walk(g,170);assert not clinic.needed(g)
 g.keydown(p.K_RETURN);walk(g,51,V(1,0));g.keydown(p.K_RETURN)
 click(700,140);assert g.tab==1
 click(883,78);assert not g.menu
 print('Interface OK')
