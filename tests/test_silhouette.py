"""Check every registered rig, including alternate skins, in all orientations."""
import _bootstrap  # noqa: F401
from vale.game import *
from vale.engine.behavior import Expression
from math import tau
def verify(name,rig):
 count=0
 for facing in range(8):
  actor=Motion(rig,facing,seed=11)
  for n in range(16):
   actor.phase=n*tau/16
   actions={'bulbasaur':[dict(brace=1),dict(hurt=1)],'geodude':[dict(ram=1),dict(shock=1)],'turtle':[dict(brace=1,kick=1.35),dict(hurt=1)],'blastoise':[dict(brace=1,kick=1.35),dict(hurt=1)],'stantler':[dict(shock=1),dict(ram=1)],'trainer':[dict(order=1)]}
   base=next((key for key,r in RIGS.items() if r.draw==getattr(rig.draw,"func",rig.draw)),getattr(getattr(rig.draw,'func',None),'__name__',name))
   for state,kwargs in enumerate([{}, {}, {},*actions.get(base,[])]):
    actor.walking=state==1
    actor.behavior.face=Expression(breath=sin(actor.phase),rest=float(state==2),blink=n==3)
    img,sockets=actor.pose(n/16,**kwargs)
    rect=img.get_bounding_rect()
    assert img.get_rect().inflate(-2,-2).contains(rect),(name,facing,n,state,rect)
    mask=p.mask.from_surface(img,80)
    parts=mask.connected_components(10)
    # Detached gas clouds, water droplets and a small magnet tip in the source sheets.
    limit={'magneton':14,'gastly':70,'koffing':59,'weezing':153,'lapras':82}.get(name,0)
    # Compare the area of detached effects in source pixels across field scales.
    if limit:limit *= get_catalog().species[name]['field']['factor']**2
    assert parts and all(a.count()<=limit for a in sorted(parts,key=lambda a:-a.count())[1:]),(name,facing,n,state,[x.count() for x in parts])
    for point in sockets:
     x,y=point+V(img.get_width()/2,rig.anchor)
     assert any(mask.get_at((round(x)+dx,round(y)+dy)) for dx in range(-3,4) for dy in range(-3,4)),(name,facing,n,state,point)
    count+=1
 print(name,count)
if __name__=='__main__':
 for name,rig in RIGS.items():verify(name,rig)
