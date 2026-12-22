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
from vale.gameplay.progress import LINES
from vale.catalog import get_catalog
ITEMS=get_catalog().item_names
ACCEPT=(p.K_RETURN,p.K_c,p.K_SPACE,p.K_e)
def init(g):
 g.area=None;g.menu=None;g.local=V();g.clock=0;g.message='';g.until=0;g.entered=-10
 g.box_index=0;g.page=0;g.pc_sort=g.pc_filter=0;g.freeing=None
 g.nurse=Motion(RIGS['attendant'],2,seed=17)
def change(g,area,x,y,facing):
 g.area=area;g.local=V(x,y);g.menu=None;g.goal=None;g.bag=False
 g.hero.facing=facing;g.hero.walking=False;g.entered=g.clock;g.until=0
 if area=='hall':
  g.pos=HALL+g.local;g._cam_pos=g._cam_target()
  g.pet=clinic.DOOR+V(0,98);g.footsteps=[]
 g.audio('clinic_in')
HALL=clinic.DOOR-V(550,660)
def threshold(q):
 return abs(q.x-clinic.DOOR.x)<42 and q.y<=clinic.DOOR.y
def allowed(area,q):
 x,y=q
 return (508<x<592 and 590<y<670) or (249<x<850 and 332<y<614) or (111<x<967 and 299<y<354 and (x<260 or x>837))
def spot(g):
 x,y=g.local
 if x>794 and y<412:return 'depot'
 if x<307 and y<412:return 'guide'
 if 330<=x<=430 and y<408:return 'mart'
 if abs(x-548)<=104 and y<=408:return 'talk'
def tell(g,message):
 g.message=message;g.until=g.clock+1.6
def owned(g):
 return party.owned(g)
SORTS=('Captura','Nível','Nome','Espécie','Potencial')
FILTERS=('Todos','Equipe','Esta Box','Shiny','Repetidos')
SORT_BOX=p.Rect(434,62,196,36)
FILTER_BOX=p.Rect(638,62,214,36)
ACTIONS=(('left',p.Rect(204,535,132,39),'←   Retirar'),('right',p.Rect(344,535,132,39),'Guardar   →'),
         ('sheet',p.Rect(484,535,132,39),'Enter   Ficha'),('free',p.Rect(624,535,120,39),'S   Soltar'),
         ('tab',p.Rect(752,535,143,39),'Tab   Trocar aba'))
FREE_YES=p.Rect(362,386,180,44)
FREE_NO=p.Rect(558,386,180,44)
def _depot_list(g):
 """Linhas da aba aberta, com o filtro e a ordem escolhidos."""
 if g.tab:return list(ITEMS)
 pr=g.progress;uids=list(owned(g));mode=FILTERS[g.pc_filter]
 info={u:pr.instances[u].compute(LINES) for u in uids}
 if mode=='Equipe':uids=[u for u in uids if u not in pr.stored]
 elif mode=='Esta Box':uids=[u for u in uids if u in pr.stored and pr.instance(u).box==g.box_index]
 elif mode=='Shiny':uids=[u for u in uids if pr.instance(u).shiny]
 elif mode=='Repetidos':
  forms=[info[u][3] for u in uids]
  uids=[u for u in uids if forms.count(info[u][3])>1]
 order=SORTS[g.pc_sort]
 number=lambda u:get_catalog().species[info[u][3]]['dex_number']
 if order=='Nível':uids.sort(key=lambda u:-info[u][0])
 elif order=='Nome':uids.sort(key=lambda u:pr.name(u).casefold())
 elif order=='Espécie':uids.sort(key=lambda u:(number(u),-info[u][0]))
 elif order=='Potencial':uids.sort(key=lambda u:-pr.instance(u).iv_pct)
 return uids
def arrange(g,what):
 """Próxima ordem ou próximo filtro, com a lista de volta ao começo."""
 if g.tab:return
 if what=='sort':g.pc_sort=(g.pc_sort+1)%len(SORTS)
 else:g.pc_filter=(g.pc_filter+1)%len(FILTERS)
 g.row=g.page=0;g.until=0;g.audio('tick')
def selected(g):
 items=_depot_list(g)
 return items[g.row] if not g.tab and g.row<len(items) else None
def open_sheet(g):
 from vale.ui import summary
 key=selected(g)
 if key:summary.show(g,key,_depot_list(g))
def ask_release(g):
 key=selected(g)
 if not key:return
 pr=g.progress
 if key==pr.starter:tell(g,'Seu primeiro parceiro fica com você.');return
 if key not in pr.stored:tell(g,'Guarde no PC antes de soltar.');return
 g.freeing=key;g.audio('open')
def release(g):
 key,g.freeing=g.freeing,None
 name=g.progress.name(key)
 ok,info=g.progress.release(key)
 if not ok:tell(g,info);return
 g.reserve.pop(key,None)
 for k in [k for k in g.cooldowns if k[0]==key]:del g.cooldowns[k]
 _sync_page(g);g.audio('release')
 tell(g,f'{name} voltou para a natureza. Até logo!' if not g.progress.error else 'Falha ao salvar o progresso')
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
   name=pr.name(key)
   dest_lbl=f'Box {g.box_index+1}'
  else:
   ok,info=pr.withdraw_from_box(key)
   if not ok:tell(g,info);return
   name=pr.name(key)
   dest_lbl='Com Kaio'
  g.audio('store' if put else 'withdraw');_sync_page(g)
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
 if g.menu=='depot' and g.freeing:
  if FREE_YES.collidepoint(q):release(g)
  elif FREE_NO.collidepoint(q):control(g,p.K_ESCAPE)
  return
 if g.menu=='depot':
  if not g.tab and SORT_BOX.collidepoint(q):arrange(g,'sort');return
  if not g.tab and FILTER_BOX.collidepoint(q):arrange(g,'filter');return
  if p.Rect(862,60,42,38).collidepoint(q):control(g,p.K_ESCAPE)
  elif 118<=q.y<165 and (204<=q.x<546 or 553<=q.x<895):
   g.tab=int(q.x>550);g.row=0;g.page=0;g.until=0
  elif 171<=q.y<197:
   if g.tab==0:
    for b in range(4):
     if p.Rect(204+b*116,171,110,25).collidepoint(q):
      g.box_index=b;_sync_page(g);tell(g,f'Box {b+1} selecionada');return
   total=len(_depot_list(g));max_page=max(0,(total-1)//5)
   if p.Rect(744,171,40,25).collidepoint(q) and g.page>0:
    g.page-=1;g.row=g.page*5;g.until=0
   elif p.Rect(855,171,40,25).collidepoint(q) and g.page<max_page:
    g.page+=1;g.row=g.page*5;g.until=0
  elif 212<=q.y<497:
   vis=int((q.y-212)//57)
   abs_row=g.page*5+vis
   items=_depot_list(g)
   if 0<=abs_row<len(items) and 203<=q.x<=896:
    g.row=abs_row
    if p.Rect(550,219+57*vis,134,38).collidepoint(q):transfer(g,False)
    elif p.Rect(732,219+57*vis,134,38).collidepoint(q):transfer(g,True)
  elif 535<=q.y<575:
   for name,r,_ in ACTIONS:
    if r.collidepoint(q):
     if name=='tab':control(g,p.K_TAB)
     elif name=='sheet':open_sheet(g)
     elif name=='free':ask_release(g)
     else:transfer(g,name=='right')
  elif 490<=q.x<=610 and 577<=q.y<=612:control(g,p.K_ESCAPE)
 elif g.menu=='talk':
  if p.Rect(702,559,271,54).collidepoint(q):control(g,p.K_ESCAPE)
  elif p.Rect(388,559,288,54).collidepoint(q):control(g,p.K_RETURN)
 else:control(g,p.K_RETURN)
def control(g,k):
 if g.menu=='depot' and g.freeing:
  if k in (p.K_RETURN,p.K_KP_ENTER):release(g)
  elif k==p.K_ESCAPE:g.freeing=None;g.audio('dismiss')
  return
 if k==p.K_ESCAPE:
  if g.menu:g.menu=None;g.until=0
  else:g.paused=not g.paused
  return
 if g.paused:return
 if g.menu=='depot':
  if k==p.K_TAB:g.audio('page');g.tab=1-g.tab;g.row=0;g.page=0;g.until=0
  elif k==p.K_o:arrange(g,'sort')
  elif k==p.K_f:arrange(g,'filter')
  elif k==p.K_s:ask_release(g)
  elif k in (p.K_RETURN,p.K_KP_ENTER,p.K_y):open_sheet(g)
  elif k in (p.K_q,p.K_PAGEUP) and g.tab==0:g.box_index=(g.box_index-1)%4;_sync_page(g);tell(g,f'Box {g.box_index+1} selecionada')
  elif k in (p.K_e,p.K_PAGEDOWN) and g.tab==0:g.box_index=(g.box_index+1)%4;_sync_page(g);tell(g,f'Box {g.box_index+1} selecionada')
  elif k in (p.K_UP,p.K_DOWN):
   n=len(_depot_list(g))
   if n:
    g.row=(g.row+(1 if k==p.K_DOWN else -1))%n
    g.page=g.row//5;g.until=0
  elif k in (p.K_LEFT,p.K_RIGHT):transfer(g,k==p.K_RIGHT)
  return
 if k==p.K_m and not g.menu:g.open_shop();return
 if k not in ACCEPT:return
 if g.menu=='delivery':g.menu='talk';return
 if g.menu=='talk':clinic.begin(g);return
 if g.menu:g.menu=None;return
 here=spot(g)
 if here=='mart':g.open_shop();return
 if here:
  if here=='talk' and g.progress.starter and g.progress.crystal_loot and not g.progress.delivered:
   g.progress.delivered=True;g.progress.pack[2]+=1;g.progress.save()
   here='delivery';g.audio('won')
  g.menu=here;g.hero.facing=6;g.hero.walking=False;g.row=g.tab=g.page=0;g.audio('accept')
 else:tell(g,'Aproxime-se do balcão ou de uma saída.')
def step(g,dt,d):
 g.clock+=dt
 g._cam_pos=g._cam_pos.lerp(g._cam_target(),min(1,dt*9.5))
 g.nurse.react(dt)
 if g.care is not None:clinic.advance(g,dt);return
 if not g.menu:
  g.hero.move(g.local,d,dt,lambda q:allowed(g.area,q))
  g.hero.react(dt)
  g.pos=HALL+g.local
  if g.local.y>=660:
   g.area=None;g.footsteps=[];g.audio('clinic_in')
def draw(g,screen,font,icon):
 hall=g.area=='hall'
 alpha=1 if hall else fade(g.pos.distance_to(clinic.DOOR),163,43)
 if not alpha:return
 t=g.clock if hall else g.t
 s=g.stream.interior("clinic")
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
 ux.chip(s,380,164,'Loja (M)',ux.GOLD)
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
 actors=[(V(550,248),a,g.nurse)]
 if hall:actors.append((g.local,hero_img,g.hero))
 draw_group(s,actors,props=props)
 east.reveal(screen,s,HALL-g.cam,alpha)
 if hall:
  draw_group(screen,[(g.pet-g.cam,g.companion.pose(g.t+t)[0],g.companion)])
  ux.hall(g,screen,spot(g),icon)
