from test_clinic import *
g=setup();g.life=120
def snap(n):
 g.draw()
 p.image.save(ui,n+'.png')
snap('out')
g.cursor=V(295,601);g.keydown(p.K_i);snap('bag')
g=setup();enter(g);snap('lia1');g.action(p.K_RETURN);snap('lia2');g.action(p.K_ESCAPE);walk(g,51,V(1,0));g.action(p.K_RETURN);snap('dep')
