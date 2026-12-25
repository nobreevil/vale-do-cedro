from vale.gameplay import flow, party, peril, prize
from vale.engine import mega_fx, rise_fx
from vale.engine import alive, body, faint, field_fx, foe_fx, nightlife, strikes
from vale.engine.lighting import Lighting
from vale.gameplay.combat import *
from vale.gameplay.skills import *
from vale.actors.actors import *
from vale.engine.atmosphere import shade,glimmer
from vale.world.depth import load_map_props
from vale.world import travelers,water as surface
from vale.gameplay import stories
from vale.engine.stage import along,at as fine,give
def envelope(t,length):
 return sin(m.pi*t/length) if 0<t<length else 0

@lru_cache(64)
def _contact_shadow(w,h):
 # Escura sob os pés e macia na borda.
 n=48;disc=blank(n,n)
 for r in range(n//2,0,-1):
  k=1-r/(n/2);p.draw.circle(disc,(12,15,12,round(168*min(1,k*1.75)**1.4)),(n/2,n/2),r)
 return p.transform.smoothscale(disc,(max(2,2*w),max(2,2*h)))

def ground(s,q,w,h):
 s.blit(_contact_shadow(int(w),int(h)),(round(q.x-w),round(q.y-h-1)))
TRAIL={'grass':('4f7d2c','7fb044','b6d873'),'stone':('8d8271','b3a995','d2c9b6')}
def dust(s,q,phase,scale,floor=None):
 tones=TRAIL.get(floor,('b28e5a','dec08a','e9ca92'))
 count=2 if floor=='stone' else 4
 for i in [-1,1]:
  k=(phase/(2*m.pi)+(i+1)*.25)%1
  if k<.42:
   for j in range(count):
    loc=q+V(scale*(i*(23+38*k+j*2)),scale*(-3-k*(24+j*7)))
    dot(s,tones[j%3],*loc,max(1,int(scale*(4-8*k))))
def ring(s,q,w,h,c):
 p.draw.ellipse(s,C(c),(q.x-w,q.y-h,w*2,h*2),2)
def render(s,g,h,b,f):
 t=g.t;age=t-g.hit;counter=t-g.pulse
 move=g.move
 firing=g.active and not g.caught and move!=HEAL
 brace=fade(age,0,move.release)*(1-fade(age,move.impact+move.sustain-.12,move.duration)) if firing else 0
 kick=pulse(age-move.release,.31)*1.35 if firing else 0
 shock=pulse(age-move.impact,.43) if firing and (move!=WAVE or g.last_hits) else 0
 if g.herd.selected:
  counter=t-g.herd.selected.cast
  shock=pulse(t-g.herd.selected.struck,.43)
 own=g.foe_move is PSY
 ram=pulse(counter-(.25 if own else max(0,g.foe_impact-.4)),.5)
 hurt=pulse(t-g.pulse-g.foe_impact,.37) if own or g.foe_move.power else 0
 if g.dodge_invuln>g.pulse+g.foe_impact:hurt=0
 if g.net and g.net.hunt.shadowed(g) and not g.spawns.selected.landed:hurt=0  # o golpe era para o parceiro de outro jogador
 smooth=flow.on(g) and not g.versus
 if smooth:
  # Vários golpes ao mesmo tempo: o tranco segue o que de fato acertou.
  hurt=pulse(t-g.pet_struck,.37)
  shock=max([shock]+[pulse(t-q.hit-q.cast_move.impact,.43) for q in g.flow if q.cast_move and q.cast_move.power>0 and q.mark is g.spawns.selected])
 facing=-1 if b.x>f.x else 1
 axis=(f-b).normalize() if f!=b else V(1,0)
 human,_=g.hero.pose(t,order=pulse(g.attempt.age,.5) if g.attempt else max(pulse(age,.83),pulse(t-g.tossed,.5)))
 lean=body.Stance()
 if firing and not g.pet_down and not g.swapping:
  aimed=g.impact_position if g.impact_position is not None else g.foe
  lean=body.of(move,move in CONTACT,age,g.pet.distance_to(aimed),g.companion.rig.hovering)
 if g.active and not g.pet_down and not g.swapping and not g.legacy:lean=lean+body.jab(t-g.auto_at)
 b=b+lunge(g,age)-axis*(kick*6+hurt*13)+axis*9*pulse(t-g.auto_at,.3)
 if g.rebound:
  back,when=g.rebound
  b+=back*(1-fade(t,when,when+.3))
  if back.length()>12:lean=lean+body.hop(t-when)
 if 0<=t-g.joy<2*prize.HOP and not firing and not g.pet_down:lean=lean+body.hop((t-g.joy)%prize.HOP,prize.HOP)
 if g.companion.rig is RIGS['stantler']:
  turtle,muzzles=body.pose(g.companion,t,lean,ram=brace,shock=hurt)
 else:
  actor=g.companion
  turtle,muzzles=body.pose(actor,t,lean+(body.struck(t-g.pet_struck,g.companion.rig.hovering) if smooth and hurt else body.Stance()),kick=kick,brace=brace,hurt=hurt)
 if g.growing is not None and g.effects and g.growing>0:
  flash=pulse(g.growing-1.5,1.4)
  if flash:
   turtle=tinted(turtle,(int(255*flash),)*3)  # a pose fica em cache e não pode ser pintada
 if g.effects and 0<=t-g.pet_struck<0.13:
  from vale.engine import juice
  turtle=juice.hit_flash(turtle,1-(t-g.pet_struck)/0.13)
 if g.effects and g.active and not g.attempt and move in CONTACT and move.release*.6<=age<move.impact:
  from vale.engine import juice
  juice.spawn_afterimage(g,turtle,g.pet+lunge(g,age),g.companion.rig.anchor,move.element,t)
 if g.cheer and g.cheer.uid==g.progress.key and g.effects:turtle=rise_fx.glow(turtle,t-g.cheer.born)
 if g.swapping:turtle=party.returning(turtle,g.companion.rig.anchor,g.swap_age)
 visible=g.hp and not g.caught
 scene=Lighting(g,s)
 for q in g.flow:
  if q.cast_move==WAVE and g.active:strikes.sea(s,t,q.wave_center-g.cam,t-q.hit,WAVE_X,WAVE_Y)
 for pt,when in g.wet:puddle(s,pt-g.cam,t-when)
 if getattr(g,'juice_decals',None):
  from vale.engine import juice
  juice.draw_decals(s,g,g.cam,t)
 if g.active and move==WAVE:strikes.sea(s,t,g.wave_center-g.cam,age,WAVE_X,WAVE_Y)
 if visible:
  f+=axis*(shock*18-ram*15)+V(0,-ram*5-shock*7)+foe_fx.lunge(g)
  poise=(foe_fx.stance(g,g.spawns.selected) if g.foe_move is not PSY else body.Stance())+(body.struck(min(q for q in (age-move.impact,*(t-b_.hit-b_.cast_move.impact for b_ in g.flow if b_.cast_move)) if 0<q<.43),g.wild.rig.hovering) if shock and not g.herd.selected else body.Stance())
 if getattr(g,'loot',None):
  from vale.gameplay.economy import draw_loot
  for drop in g.loot:
   if not drop.collected:draw_loot(s,drop,g.cam,t)
 if getattr(g,'telegraphs',None):
  from vale.gameplay.tactics import draw_telegraph
  for tg in g.telegraphs:
   if not tg.resolved:draw_telegraph(s,tg,g.cam,t)
 if g.tactical and not g.legacy:
  from vale.gameplay import mob
  from vale.gameplay.tactics import draw_telegraph
  for tg in mob.warnings(g):
   if tg not in g.telegraphs:draw_telegraph(s,tg,g.cam,t)
  for q in g.flow:
   if q.cast_move and q.cast_move.power>=0 and g.active and not g.attempt and t-q.hit<q.cast_move.impact+.3:
    with flow.lens(g,q):mob.floor(s,g,g.move,(t-g.hit)/max(.05,g.move.impact),1-unit((t-g.hit-g.move.impact)/.3))
  if g.active and not g.attempt and 0<=age<move.impact+.3 and move.power>=0:mob.floor(s,g,move,age/max(.05,move.impact),1-unit((age-move.impact)/.3))
  elif visible and (g.active or g.target_locked) and g.preview:mob.floor(s,g,g.preview,0,.8)
 if getattr(g,'dz',None) and g.dz.hazards:
  from vale.gameplay.dungeon import draw_hazards
  draw_hazards(s,g.dz,g.cam,t)
 if getattr(g,'dodge_trail',None):
  for pt_w,exp in g.dodge_trail:
   k=unit((exp-t)/0.38)
   if k>0.05:
    sc=pt_w-g.cam
    ghost=blank(44,24)
    p.draw.ellipse(ghost,(102,246,255,round(125*k)),(4,4,36,16))
    s.blit(ghost,(round(sc.x-22),round(sc.y-16)))
 # Preserve the trainer's position when a tall companion walks in front.
 if not g.field.busy and b.y>h.y and g.companion.rig.tag>90:
  head=h-V(0,g.hero.rig.tag*.65)
  x,y=round(head.x-b.x+turtle.get_width()/2),round(head.y-b.y+g.companion.rig.anchor)
  if turtle.get_rect().collidepoint(x,y) and turtle.get_at((x,y)).a>100:
   turtle=tinted(turtle);turtle.set_alpha(155)
 from vale.engine import shiny as shiny_fx
 pet_shiny=bool(g.progress.instance().shiny)
 if pet_shiny:
  turtle=shiny_fx.recolor_shiny(turtle,g.body_form)
 pet_var=getattr(g.progress.instance(),'variant',None)
 if pet_var:
  from vale.gameplay import anomalies
  turtle=anomalies.recolor_anomaly(turtle,pet_var)
 if g.mega:turtle=mega_fx.glow(turtle,g.mega.form,t-g.mega.start)
 images=field_fx.actors(g,s,h,b,human,turtle)
 if not g.field.busy:images=[body.entry(q,im,a,lean) if im is turtle and not o else (q,im,a,*o) for q,im,a,*o in images]
 if t-g.hurt_at<.22 or g.whiteout_age is not None and not g.vigor:
  now,base=tinted(human,(150,20,20) if t-g.hurt_at<.22 else None),g.hero.rig.anchor
  if g.whiteout_age is not None and not g.vigor:now,base=faint.topple(now,base,g.whiteout_age,1 if g.foe.x<h.x+g.cam.x else -1)
  images=[(q,now,a,base) if im is human else (q,im,a,*o) for q,im,a,*o in images]
 if g.pet_down and not g.swapping:
  if peril.recalled(g)<1:ground(s,b,*g.companion.rig.shadow)
  born,side=g.pet_down
  images=[(q,*((lambda r:(r[0],a,r[1]))(faint.topple(im,g.companion.rig.anchor,t-born,side)))) if im is turtle else (q,im,a,*o) for q,im,a,*o in images]
  home=peril.recalled(g)
  if home:
   images=[q for q in images if q[2] is not g.companion]
   if home<1:dot(s,'ff9aa4',b.x,b.y-20,round(26*(1-home)));dot(s,white,b.x,b.y-20,round(13*(1-home)))
 lying=[]        # corpos também aparecem atrás das árvores
 for q in g.fallen:
  now=faint.frame(q,t)
  if now:
   images.append((q.pos-g.cam,now[0],q.actor,now[1]))
   if q.stay:lying.append(now[0])
   if t-q.born<.9:ground(s,q.pos-g.cam,*q.actor.rig.shadow)
 extra=[]
 for actor,q,member in g.herd.visible():
  pt=q-g.cam
  if -150<pt.x<s.get_width()+150 and -30<pt.y<s.get_height()+actor.rig.tag+16:
   if member and g.herd.selected:
    hit=pulse(t-member.struck,.43)
    stamp=t-member.cast
    im,ports=actor.pose(t,shock=hit,ram=pulse(stamp-.25,.5))
    images.append((pt,im,actor))
    if 0<=stamp<1.55:extra.append(([pt+v for v in ports],stamp))
    if hit:light(s,pt-V(0,55),92,AQUA,hit)
   else:images.append((pt,actor.pose(t)[0],actor))
 if g.net:images.extend(g.net.images(g,s))
 for key,(actor,pos) in getattr(g,'residents',{}).items():
  pt=pos-g.cam
  if s.get_rect().inflate(120,190).collidepoint(pt):
   from vale.world import pallet_life
   cast=pallet_life.rod_angle(pallet_life.fishing(g)) if key=="angler" else 0
   images.append((pt,actor.pose(t,attention=actor.behavior.face.notice,cast=cast,work=pallet_life.work_pose(g,key))[0],actor))
 if getattr(g,'residents',None):images.extend(travelers.images(g,s,t))
 for pos,actor in stories.visible(g) if getattr(g,'extras',None) is not None and hasattr(g,'residents') else ():
  pt=pos-g.cam
  if s.get_rect().inflate(160,220).collidepoint(pt):images.append((pt,actor.pose(t)[0],actor))
 if hasattr(g,'route_guide'):
  pt=g.guide_pos-g.cam
  if s.get_rect().inflate(100,160).collidepoint(pt):
   images.append((pt,g.route_guide.pose(t)[0],g.route_guide))
 shiny_auras=[]
 anomaly_auras=[]
 mobs=[];splash=[];comers=[]
 boss_auras=[]
 if pet_shiny:
  shiny_auras.append((b,g.companion.rig.tag))
 if pet_var:
  anomaly_auras.append((b,g.companion.rig.tag,pet_var))
 if hasattr(g,'spawns'):
  for actor,q,sp in g.spawns.visible(g):
   pt=q-g.cam
   if -150<pt.x<s.get_width()+150 and -30<pt.y<s.get_height()+actor.rig.tag+16:
    struck=t-getattr(sp,'struck',-10)
    held=body.struck(struck,actor.rig.hovering) if 0<struck<.43 else body.Stance()
    if getattr(sp,'fight',None):
     with mob.lens(g,sp):pt=pt+foe_fx.lunge(g);held=foe_fx.stance(g,sp)+held
    sp_im,ports=body.pose(actor,t,held,**(dict(shock=pulse(struck,.43)) if 0<struck<.43 else {}))
    if getattr(sp,'fight',None):
     mobs.append((sp,pt,ports))
    if 0<struck<.5:splash.append((pt-V(0,actor.rig.tag*.5),pt,struck,getattr(sp,'struck_by',move)))
    if sp.shiny:
     sp_im=shiny_fx.recolor_shiny(sp_im,sp.species)
     shiny_auras.append((pt,sp.actor.rig.tag))
    sp_var=getattr(sp,'variant',None)
    if sp_var:
     from vale.gameplay import anomalies
     sp_im=anomalies.recolor_anomaly(sp_im,sp_var)
     anomaly_auras.append((pt,sp.actor.rig.tag,sp_var))
    if getattr(sp,'is_boss',False) or getattr(sp,'titan',False):
     boss_auras.append((pt,sp.actor.rig.tag))
    back=t-getattr(sp,'back_at',-9)
    if back<.8:
     sp_im=tinted(sp_im);sp_im.set_alpha(round(255*unit(back/.6)));comers.append((pt,actor.rig.tag,back))
    images.append(body.entry(pt,sp_im,actor,held))
 if visible:
  target,orbs=body.pose(g.wild,t,poise,shock=shock,ram=ram)
  sp_name,_,_,_,foe_shiny,foe_traits=g.target_info()
  if foe_shiny:
   target=shiny_fx.recolor_shiny(target,sp_name)
   if not g.attempt:
    shiny_auras.append((f,g.wild.rig.tag))
  foe_var=foe_traits.get('variant') if isinstance(foe_traits,dict) else None
  if foe_var:
   from vale.gameplay import anomalies
   target=anomalies.recolor_anomaly(target,foe_var)
   if not g.attempt:
    anomaly_auras.append((f,g.wild.rig.tag,foe_var))
  if g.effects and not g.attempt and 0<=t-getattr(g,'foe_struck',-10.)<0.13:
   from vale.engine import juice
   target=juice.hit_flash(target,1-(t-g.foe_struck)/0.13)
  if hasattr(g,'spawns') and g.spawns.selected is not None and (getattr(g.spawns.selected,'is_boss',False) or getattr(g.spawns.selected,'titan',False)) and not g.attempt:
   boss_auras.append((f,g.wild.rig.tag))
  if g.attempt:
   pose=g.attempt.absorb(target,g.wild.rig.anchor)
   if pose:images.append((f,pose[0],g.wild,pose[1]))
  else:images.append(body.entry(f,target,g.wild,poise))
 aim=f
 if g.impact_position is not None and age<move.duration:aim=g.impact_position-g.cam
 if g.mega and not g.field.busy and not g.swapping:mega_fx.ground(s,b,g.mega.form,t-g.mega.start,g.companion.rig.shadow[0],g.mega.until-t)
 scene.combat(g,b,f,muzzles,orbs if visible else [],aim)
 scene.ground(s)
 rise_fx.ground(s,scene,g,b)
 props=list(getattr(g,'vale_props',()))
 for map_id in (() if hasattr(g,'vale_props') else ('trilha_cedro','praca_cedro')):
  for pr in load_map_props(map_id):
   pt=pr.pos-g.cam
   if pt.x+pr.image.get_width()>-20 and pt.x<s.get_width()+20 and pt.y+pr.image.get_height()>-20 and pt.y<s.get_height()+20:
    props.append((pr.image,pt,pr.sort_y-g.cam.y))
 field_fx.props(g,s,props)
 if g.field.flash_until>t:scene.add(h,285,(213,187,116),.77*max(.1,scene.night),casts=False)
 if g.effects:
  for spt,sht in shiny_auras:
   scene.add(spt-V(0,sht*0.35),88,(255,222,96),0.38,casts=False)
 if getattr(g,'tactical',False) and hasattr(g,'statuses') and g.effects:
  from vale.engine import status_vfx
  for key,pos_sc,ht in (('foe',f,g.wild.rig.tag),('pet',b,g.companion.rig.tag)):
   if key=='foe' and not visible:continue
   eff=g.statuses.get(key,t)
   if eff is None:continue
   ls=status_vfx.light_spec(eff.kind,t)
   if ls:scene.add(pos_sc-V(0,ht*0.35),ls[0],ls[1],ls[2],casts=False)
 lamps=[q[3] for q in getattr(g,'vale_lights',()) if q[0] in nightlife.LAMPS]
 surface.reflect(s,g,images,props,lamps,scene.night)
 if getattr(g,'juice_ghosts',None):
  from vale.engine import juice
  juice.draw_ghosts(s,g,g.cam,t)
 if getattr(g,'synchro',None) and g.synchro.active:
  g.synchro.draw_world(s,g,g.cam,t)
 duo_boost=None
 if getattr(g,'duo',None) is not None:
  g.duo.draw_world_ground(s,g,g.cam,t)
  de=g.duo.render_entry(g,t)
  if de is not None:
   dpt,dim,dact,dsh,dbst=de
   images.append((dpt,dim,dact))
   if dsh:shiny_auras.append((dpt,dact.rig.tag))
   if dbst>0:duo_boost=(dpt,dact.rig.tag,dbst)
 if getattr(g,'stealth',None) is not None:
  g.stealth.draw_world_ground(s,g,g.cam,t)
 camp_boosts=[]
 if getattr(g,'camp',None) is not None and g.camp.active:
  g.camp.draw_world_ground(s,g,g.cam,t)
  for cpt,cim,cact,csh,cbst in g.camp.render_entries(g,t):
   images.append((cpt,cim,cact))
   if csh:shiny_auras.append((cpt,cact.rig.tag))
   if cbst>0:camp_boosts.append((cpt,cact.rig.tag,cbst))
 if anomaly_auras:
  from vale.gameplay import anomalies
  for apt,aht,avar in anomaly_auras:
   anomalies.draw_anomaly_aura(s,apt,aht,avar,t)
 drawn=draw_group(s,images,scene,props,(human,turtle,*lying,*((target,) if visible and g.active else ())))
 s=lift(s)
 scene.apply(s)
 nightlife.windows(s,scene,g,drawn)
 if g.effects:nightlife.fireflies(s,scene,g);alive.air(s,scene,g)
 if g.effects:
  for spt,sht in shiny_auras:
   shiny_fx.draw_shiny_aura(s,spt,sht,t)
  pet_boost=int(getattr(g.progress.instance(),'boost',0))
  if pet_boost>0:
   from vale.gameplay.boost import draw_boost_aura
   draw_boost_aura(s,b,g.companion.rig.tag,pet_boost,t)
  if duo_boost is not None:
   from vale.gameplay.boost import draw_boost_aura
   draw_boost_aura(s,duo_boost[0],duo_boost[1],duo_boost[2],t)
  for cbt in camp_boosts:
   from vale.gameplay.boost import draw_boost_aura
   draw_boost_aura(s,cbt[0],cbt[1],cbt[2],t)
 if getattr(g,'reaction_fx',None):
  from vale.gameplay.synergy import draw_fx as draw_synergy
  draw_synergy(s,g,g.cam,t)
 if getattr(g,'duo',None) is not None and g.duo.ult_fx is not None:
  g.duo.draw_world_over(s,g,g.cam,t)
 if getattr(g,'stealth',None) is not None:
  g.stealth.draw_world_over(s,g,g.cam,t)
 if getattr(g,'camp',None) is not None and g.camp.active:
  g.camp.draw_world_over(s,g,g.cam,t)
 if getattr(g,'juice_bursts',None):
  from vale.engine import juice
  juice.draw_bursts(s,g,g.cam,t)
 if g.mega and g.effects and not g.field.busy and not g.swapping:mega_fx.sparks(s,b,g.mega.form,t,t-g.mega.start,g.companion.rig.shadow[0],g.companion.rig.tag)
 rise_fx.over(s,g,b)
 for pt,tag,when in comers:strikes.arrive(s,t,pt,tag,when)
 for q in g.fallen:faint.effects(s,q,t,g.cam,g.effects)
 if boss_auras:
  from vale.gameplay.boss import draw_boss_aura
  for bpt,bht in boss_auras:
   draw_boss_aura(s,bpt,bht,t)
 if getattr(g,'fishing',None) and g.fishing.active:
  g.fishing.draw(s,g,g.cam,t)
 field_fx.overlay(g,s,h,b,f)
 for shot in (*g.auto_shots,*g.foe_shots):strikes.bolt(s,t,shot,g.cam,unit((t-shot.born)/max(.05,shot.duration)))
 for at,color,when in g.sparks:
  strikes.tap(s,t,at-g.cam,color,(t-when)/.28)
 if getattr(g,'tactical',False) and hasattr(g,'statuses'):
  from vale.engine import status_vfx
  for key,pos_sc,ht in (('foe',f,g.wild.rig.tag),('pet',b,g.companion.rig.tag)):
   if key=='foe' and not visible:continue
   eff=g.statuses.get(key,t)
   if eff is None:continue
   status_vfx.draw(s,eff.kind,pos_sc,ht,t)
  if g.active and getattr(g,'move',None) is not None and g.move.power<0 and 0<=age<1.1:
   status_vfx.draw(s,'heal_buff',b,g.companion.rig.tag,age)
 if g.net:g.net.fights(g,s)
 if g.swapping:
  party.flash(s,g,h,b)
  return s
 if g.caught or g.attempt:return s
 for ports,stamp in extra:strikes.draw(s,t,PSY,ports,ports[0],b-V(0,g.companion.rig.tag*.5),b,stamp,g.effects)
 for sp,pt,ports in mobs:
  with mob.lens(g,sp):foe_fx.echoes(s,g,pt,ports);foe_fx.draw(s,g,pt,ports)
 for pt,foot,struck,by in splash:strikes.hit(s,t,by,pt,foot,struck)
 if visible and g.active:
  if own:strikes.draw(s,t,PSY,[f+pt for pt in orbs],f-V(0,g.wild.rig.tag*.5),b-V(0,g.companion.rig.tag*.5),b,counter,g.effects)
  else:foe_fx.echoes(s,g,f,orbs);foe_fx.draw(s,g,f,orbs)
 for q in g.flow:
  if q.cast_move:
   with flow.lens(g,q):strike_fx(s,g,b,g.impact_position-g.cam if g.impact_position is not None else f,muzzles)
 strike_fx(s,g,b,aim,muzzles)
 return s

def tinted(image,add=None):
 """Cópia que pode ser clareada ou ficar translúcida, com a versão nítida junto."""
 def change(im,k):
  im=im.copy()
  if add:im.fill(add,special_flags=p.BLEND_RGB_ADD)
  return im
 return along(change(image,1),image,change)

def lift(s):
 from vale.game import get_stage
 return get_stage().lift(s)

def strike_fx(s,g,b,aim,muzzles):
 """Desenha o golpe do parceiro que está nos campos de Game."""
 age=g.t-g.hit;move=g.move
 if not g.active and g.impact_position is None:return
 ports=[b+pt for pt in muzzles]
 if move==WAVE:strikes.surge(s,g.t,ports,g.wave_center-g.cam,age,WAVE_X,WAVE_Y);return
 strikes.draw(s,g.t,move,ports,b-V(0,g.companion.rig.tag*.5),aim-V(0,max(20,g.wild.rig.tag*.5)),aim,age,g.effects)
 if g.tactical and not g.legacy:wide(s,g.t,move,aim,age,g.effects)

def wide(s,t,move,foot,age,fx):
 from vale.gameplay import mob
 area=mob.reach_of(move)
 if area and area[0]=='burst':strikes.spread(s,t,move,foot,age,area[1],fx)

def behind(images,later,shown):
 """Contorno translúcido de quem está encoberto, só onde o cenário cobre.

 O cenário continua inteiro: nada é apagado. A força cresce com a parte coberta,
 para um arbusto nos pés não mudar nada e um telhado mostrar o personagem."""
 out=[]
 for y,img,dest in later:
  if not any(img is im for im in shown):continue
  box=img.get_rect(topleft=dest);cover=None;over=[]
  for z,prop,at in images:
   if z<y or prop.get_width()<COVER or not box.colliderect(prop.get_rect(topleft=at)):continue
   if cover is None:cover=p.Surface(box.size,p.SRCALPHA)
   over.append((prop,(at[0]-box.x,at[1]-box.y)))
   cover.blit(*over[-1])
  if cover is None:continue
  body=p.mask.from_surface(img,100)
  part=body.overlap_area(p.mask.from_surface(cover,100),(0,0))/max(1,body.count())
  k=unit((part-.18)/.4);k*=k*(3-2*k)
  if not k:continue
  def ghost(n,img=img,over=over,size=box.size):
   sheet=p.Surface((round(size[0]*n),round(size[1]*n)),p.SRCALPHA)
   for prop,(u,v) in over:sheet.blit(fine(prop,n),(round(u*n),round(v*n)))
   sheet.fill((255,255,255,0),special_flags=p.BLEND_RGBA_MAX)
   sheet.blit(fine(img,n),(0,0),special_flags=p.BLEND_RGBA_MULT)
   return sheet
  cover=give(ghost(1),ghost)
  cover.set_alpha(round(GHOST*k))
  out.append((cover,dest))
 return out

COVER=48;GHOST=150

def draw_group(s,images,scene=None,props=(),shown=()):
 drawables=[]
 for q,img,motion,*override in images:
  anchor=override[0] if override else motion.rig.anchor
  air=override[1] if len(override)>1 else None
  if not override or air or anchor==motion.rig.anchor:ground(s,q,*motion.rig.shadow)
  if scene:scene.add(q-V(0,anchor*.4),135,(67,61,50),scene.night,casts=False)
  if motion.walking and not motion.rig.hovering:dust(s,q,motion.phase,motion.rig.shadow[0]/71,nightlife.footing(q+scene.cam) if scene else None)
  if air and air.dust is not None and not motion.rig.hovering:dust(s,q,air.dust,motion.rig.shadow[0]/60,nightlife.footing(q+scene.cam) if scene else None)
  if not override or air:
   on=motion.rig.anchor if air else anchor
   if scene:scene.shadow(s,q,img,on)
   else:shade(s,q,img,on)
  drawables.append((q.y,img,(round(q.x-img.get_width()/2),round(q.y-anchor))))
 for prop_img,prop_pos,sort_y in props:
  drawables.append((sort_y,prop_img,(round(prop_pos.x),round(prop_pos.y))))
 drawables.sort(key=lambda item:item[0])
 s=lift(s)
 if scene:scene.begin(s)
 for _,img,dest in drawables:
  s.blit(img,dest)
 if shown and props:
  tall=[(z,im,(round(at.x),round(at.y))) for im,at,z in props]
  for ghost,dest in behind(tall,drawables,shown):s.blit(ghost,dest)
 return drawables
