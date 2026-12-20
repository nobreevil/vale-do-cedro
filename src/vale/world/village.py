from vale.ui import interface as ux
from vale.world import east
"""North bridge, plaza, clinic and persistent depot."""
from vale.gameplay.combat import *
from vale.world.village_art import scenery
from vale.engine.motion import Motion
from vale.actors.actors import RIGS
from vale.engine.lighting import sky
from vale.gameplay.capture import shell
from vale.gameplay import party,clinic
from vale.catalog import get_catalog
ITEMS=get_catalog().item_names
ACCEPT=(p.K_RETURN,p.K_c,p.K_SPACE,p.K_e)
def init(g):
 g.area=None;g.menu=None;g.local=V();g.clock=0;g.message='';g.until=0;g.entered=-10
 g.box_index=0;g.page=0
 g.nurse=Motion(RIGS['attendant'],2,seed=17)
def change(g,area,x,y,facing):
 g.area=area;g.local=V(x,y);g.menu=None;g.goal=None;g.bag=False
 g.hero.facing=facing;g.hero.walking=False;g.entered=g.clock;g.until=0
 g.audio('clinic_in')
def cross(g):
 if not clinic.near(g):g.msg('Siga para o norte e atravesse a ponte');return
 if g.life and g.hp and not g.caught and (g.active or g.pending or g.herd.selected):
  g.msg('Afaste-se do combate antes de atravessar');return
 change(g,'hall',550,598,6)
def allowed(area,q):
 if area=="grotto":return east.allowed("gruta",q)
 x,y=q
 return (249<x<850 and 332<y<614) or (111<x<967 and 299<y<354 and (x<260 or x>837))
def spot(g):
 x,y=g.local
 if y>566 and abs(x-550)<98:return 'exit'
 if x>794 and y<412:return 'depot'
 if x<307 and y<412:return 'guide'
 if abs(x-548)<=104 and y<=408:return 'talk'
def tell(g,message):
 g.message=message;g.until=g.clock+1.6
def owned(g):
 return party.owned(g)
def _depot_list(g):
 return list(ITEMS) if g.tab else list(owned(g))
def _sync_page(g):
 total=len(_depot_list(g))
 max_page=max(0,(total-1)//5)
 g.page=max(0,min(max_page,g.page))
 g.row=max(0,min(max(0,total-1),g.row))
 g.page=g.row//5
def transfer(g,put):
 pr=g.progress;items=_depot_list(g)
 if not items:return
 i=max(0,min(len(items)-1,g.row))
 if g.tab==0:
  key=items[i]
  inst=pr.instance(key)
  if put:
   if key in pr.stored and inst.box==g.box_index:tell(g,'Já está nessa Box.');return
   others=[k for k in party.roster(g) if k!=key]
   if key not in pr.stored and not others:tell(g,'Mantenha um parceiro na equipe.');return
   if key==pr.key and others:
    nextkey=max(others,key=lambda k:party.stats(g,k)[1])
    if not party.stats(g,nextkey)[1]:tell(g,'Cure a equipe antes de trocar.');return
    party.deploy(g,nextkey)
   ok,info=pr.store_to_box(key,g.box_index)
   if not ok:tell(g,info);return
   name=party.stats(g,key)[0].form.capitalize()
   dest_lbl=f'Box {g.box_index+1}'
  else:
   ok,info=pr.withdraw_from_box(key)
   if not ok:tell(g,info);return
   name=party.stats(g,key)[0].form.capitalize()
   dest_lbl='Com Kaio'
  g.audio('store' if put else 'withdraw')
  tell(g,f'{dest_lbl}   •   {name}' if not pr.error else 'Falha ao salvar o progresso')
 else:
  source,dest=(pr.pack,pr.vault) if put else (pr.vault,pr.pack)
  if not source[i]:tell(g,'Não há unidades disponíveis.');return
  source[i]-=1;dest[i]+=1;name=ITEMS[i]
  pr.save();g.audio('store' if put else 'withdraw')
  tell(g,('No depósito   •   ' if put else 'Com Kaio   •   ')+name if not pr.error else 'Falha ao salvar o progresso')
def click(g,q,button):
 if g.paused:ux.pause_click(g,q);return
 if g.care is not None:return
 if button==3:control(g,p.K_ESCAPE);return
 if button!=1:return
 if g.area=="grotto":
  if q.distance_to(east.CHEST)<60 or q.y>555:control(g,p.K_RETURN)
  return
 if g.menu=='depot':
  if p.Rect(862,60,42,38).collidepoint(q):control(g,p.K_ESCAPE)
  elif 118<=q.y<165 and (204<=q.x<546 or 553<=q.x<895):
   g.tab=int(q.x>550);g.row=0;g.page=0;g.until=0
  elif g.tab==0 and 171<=q.y<197:
   for b in range(4):
    if p.Rect(204+b*116,171,110,25).collidepoint(q):
     g.box_index=b;tell(g,f'Box {b+1} selecionada');return
   total=len(owned(g));max_page=max(0,(total-1)//5)
   if p.Rect(744,171,40,25).collidepoint(q) and g.page>0:
    g.page-=1;g.row=g.page*5;g.until=0
   elif p.Rect(855,171,40,25).collidepoint(q) and g.page<max_page:
    g.page+=1;g.row=g.page*5;g.until=0
  elif 212<=q.y<497:
   vis=int((q.y-212)//57)
   abs_row=(g.page*5 if g.tab==0 else 0)+vis
   items=_depot_list(g)
   if 0<=abs_row<len(items) and 203<=q.x<=896:
    g.row=abs_row
    if p.Rect(550,219+57*vis,134,38).collidepoint(q):transfer(g,False)
    elif p.Rect(732,219+57*vis,134,38).collidepoint(q):transfer(g,True)
  elif 535<=q.y<575:
   if 648<=q.x<=866:control(g,p.K_TAB)
   elif 233<=q.x<=428:transfer(g,False)
   elif 452<=q.x<=621:transfer(g,True)
  elif 490<=q.x<=610 and 577<=q.y<=612:control(g,p.K_ESCAPE)
 elif g.menu=='talk':
  if p.Rect(702,559,271,54).collidepoint(q):control(g,p.K_ESCAPE)
  elif p.Rect(388,559,288,54).collidepoint(q):control(g,p.K_RETURN)
 else:control(g,p.K_RETURN)
def control(g,k):
 if k==p.K_ESCAPE:
  if g.menu:g.menu=None;g.until=0
  else:g.paused=not g.paused
  return
 if g.paused:return
 if g.area=="grotto":
  if k in ACCEPT:east.interact(g)
  return
 if g.menu=='depot':
  if k==p.K_TAB:g.audio('page');g.tab=1-g.tab;g.row=0;g.page=0;g.until=0
  elif k in (p.K_q,p.K_PAGEUP) and g.tab==0:g.box_index=(g.box_index-1)%4;tell(g,f'Box {g.box_index+1} selecionada')
  elif k in (p.K_e,p.K_PAGEDOWN) and g.tab==0:g.box_index=(g.box_index+1)%4;tell(g,f'Box {g.box_index+1} selecionada')
  elif k in (p.K_UP,p.K_DOWN):
   n=len(_depot_list(g))
   if n:
    g.row=(g.row+(1 if k==p.K_DOWN else -1))%n
    g.page=g.row//5;g.until=0
  elif k in (p.K_LEFT,p.K_RIGHT):transfer(g,k==p.K_RIGHT)
  return
 if k not in ACCEPT:return
 if g.menu=='talk':clinic.begin(g);return
 if g.menu:g.menu=None;return
 here=spot(g)
 if here=='exit':
  change(g,None,0,0,2);g.pos=V(692,-387);g.pet=V(693,-504);g.companion.facing=2
  if hasattr(g,'_cam_target'):g._cam_pos=g._cam_target()
 elif here:
  g.menu=here;g.hero.facing=6;g.hero.walking=False;g.row=g.tab=g.page=0;g.audio('accept')
 else:tell(g,'Aproxime-se do balcão ou de uma saída.')
def step(g,dt,d):
 g.clock+=dt
 if g.area=="grotto":g.cave_spawns.patrol(g,dt,lambda q:allowed(g.area,q),g.clock)
 g.nurse.react(dt)
 if g.care is not None:clinic.advance(g,dt);return
 if not g.menu:
  g.hero.move(g.local,d,dt,lambda q:allowed(g.area,q))
  g.hero.react(dt)
def draw(g,s,font,icon):
 if g.area=="grotto":return east.grotto(g,s)
 hall=g.area=='hall';t=g.clock
 s.blit(scenery(hall),(0,-27))
 for x,y in ((165,77),(424,77),(672,77),(936,77),(314,209),(785,209),(186,422),(909,422)):
  light(s,V(x,y),69,(218,112,25),.27+.055*sin(t*5+x))
 greeting=1.0 if (g.menu in ('talk','done','healthy') or g.care is not None) else 0.0
 def warm_indoor(surf):
  out=surf.copy()
  out.fill((248,224,192),special_flags=p.BLEND_RGB_MULT)
  return out
 a=warm_indoor(g.nurse.pose(t,order=greeting)[0])
 hero_img=warm_indoor(g.hero.pose(t)[0])
 ux.chip(s,550,164,'Lia')
 ux.chip(s,167,138,'Guia');ux.chip(s,933,138,'Depósito')
 for x in (167,933):light(s,V(x,189),61,AQUA,.24+.1*sin(t*4))
 if g.care is not None:
  team=party.roster(g)
  step=14 if len(team)>3 else 20
  x0=688 if len(team)>3 else 700
  for j,key in enumerate(team):
   q=V(x0+j*step,215)
   k=fade(g.care,.95+j*(1.95/max(1,len(team)-1) if len(team)>3 else .65),1.4+j*(1.95/max(1,len(team)-1) if len(team)>3 else .65))
   if k:
    light(s,q,43,(35,227,146),k)
    star(s,q,7+sin(t*10)*3,white)
  for j in range(16):
   k=(t*.8+j*.13)%1
   star(s,V(720+37*sin(j*9),205-65*k),7*sin(k*m.pi),'86ffe5')
 from vale.engine.render import draw_group
 from vale.world.depth import load_map_props
 props=[(pr.image,pr.pos,pr.sort_y) for pr in load_map_props('centro_pokemon')]
 draw_group(s,[(V(550,248),a,g.nurse),(g.local,hero_img,g.hero)],props=props)
 ux.hall(g,s,spot(g),icon)
 if t-g.entered<.28:
  layer=blank(1100,660);layer.fill((5,12,19,round(255*(1-fade(t-g.entered,0,.28)))));s.blit(layer,(0,0))
