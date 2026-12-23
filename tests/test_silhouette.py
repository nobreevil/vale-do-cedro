"""Check every registered rig, including alternate skins, in all orientations."""
import _bootstrap  # noqa: F401
from vale.game import *
from vale.engine.behavior import Expression
from math import tau
from vale.engine.motion import CARDINAL_VIEWS
from vale.engine.spritesheet import _metadata
from vale.paths import sprite_dir


def check_source_effects(name, facing, n, state, parts):
    """Allow only the original sparks and Haunter hands at their drawn positions."""
    meta = _metadata(name)
    view = CARDINAL_VIEWS[facing]
    row = meta["views"].index(view)
    col = (1,0,2,0)[n//4] if state == 1 else 0
    src = p.image.load(sprite_dir(name)/"sheet.png").subsurface((64*col,64*row,64,64))
    raw = p.mask.from_surface(src,80).connected_components()
    scale = meta["factor"]
    dx,dy = meta.get("offsets", {}).get(view, [(0,0)]*3)[col]
    left = 12 + round(dx*scale)
    top = meta["anchor"] - (9 if meta.get("hovering") else 0) - round((meta["bottoms"][row]-dy)*round(scale*64)/64)
    remaining = sorted(raw,key=lambda a:-a.count())[1:]
    for piece in sorted(parts,key=lambda a:-a.count())[1:]:
        rect = piece.get_bounding_rects()[0]
        for effect in remaining:
            b = effect.get_bounding_rects()[0]
            target = p.Rect(left+round(b.x*scale),top+round(b.y*scale),round(b.w*scale),round(b.h*scale))
            # A folga vertical cobre a respiração e a flutuação do repouso.
            if target.inflate(8,14).contains(rect) and rect.colliderect(target):
                break       # na escala menor, uma faísca pode sair em dois pedaços
        else:
            # Uma ponta de faísca presa por um fio na folha pode se soltar na escala do campo.
            x,y = round((rect.centerx-left)/scale),round((rect.centery-top)/scale)
            drawn = any(src.get_at((x+i,y+j)).a > 80 for i in (-1,0,1) for j in (-1,0,1))
            if not (name == "zapdos" and piece.count() <= 16 and drawn):
                raise AssertionError((name,view,col,rect))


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
    # Colheres, filhote e pontas da chama que já vêm soltos nas folhas das Megas.
    drift={'mega_alakazam':185,'mega_kangaskhan':1100,'mega_charizard_x':25,'mega_charizard_y':25}.get(name,0)
    if drift:limit=drift*_metadata(name)['factor']**2
    if name in ("rapidash","zapdos","moltres","haunter") and len(parts)>1:
     check_source_effects(name,facing,n,state,parts)
    else:
     assert parts and all(a.count()<=limit for a in sorted(parts,key=lambda a:-a.count())[1:]),(name,facing,n,state,[x.count() for x in parts])
    for point in sockets:
     x,y=point+V(img.get_width()/2,rig.anchor)
     assert any(mask.get_at((round(x)+dx,round(y)+dy)) for dx in range(-3,4) for dy in range(-3,4)),(name,facing,n,state,point)
    count+=1
 print(name,count)
if __name__=='__main__':
 for name,rig in RIGS.items():verify(name,rig)
