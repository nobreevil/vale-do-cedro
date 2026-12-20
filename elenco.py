from game import *
import v4.actors as old
import render
sheet=p.Surface((1000,1520))
for i,cast in enumerate([old,__import__('actors')]):
 render.trainer=cast.trainer
 render.stantler=cast.stantler
 g=Game();g.pet.x+=20;g.goal=g.pet.copy();g.step(1,V());g.draw()
 for j,x in enumerate([550,918]):
  text(x,382 if not j else 416,['ANTES','AGORA'][i],white,13)
  area=ui.subsurface((x-62,212 if not j else 240,125,190))
  sheet.blit(p.transform.scale_by(area,4),(500*i,760*j))
p.draw.line(sheet,'black',(500,0),(500,1520),4)
p.draw.line(sheet,'black',(0,760),(1000,760),4)
p.image.save(sheet,'elenco.png')
