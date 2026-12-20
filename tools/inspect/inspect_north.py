from game import *
g=Game();g.hour=14;g.herd.depart=100
for i in range(238):
 if i==182:g.keydown(p.K_RETURN)
 g.step(1/30,V(1,0) if i<9 else V(0,-1))
 if i in [78,143,181,225]:
  print(i,g.pos,g.pet,g.area,g.local)
  g.draw(False);p.image.save(ui,'n'+str(i)+'.png')
