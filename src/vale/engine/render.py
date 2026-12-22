from vale.gameplay import flow, party, peril
from vale.engine import faint, field_fx, foe_fx, nightlife
from vale.gameplay.growth_fx import pulse_attack
from vale.engine.lighting import Lighting
from vale.gameplay.combat import *
from vale.gameplay.skills import *
from vale.actors.actors import *
from vale.engine.atmosphere import shade,glimmer
from vale.world.depth import load_map_props
from vale.world import water as surface
def envelope(t,length):
 return sin(m.pi*t/length) if 0<t<length else 0

@lru_cache(64)
def _contact_shadow(w,h):
 layer=blank(2*w,2*h)
 for j,col in enumerate([(14,18,12,48),(12,14,10,64),(10,12,10,96)]):
  p.draw.ellipse(layer,col,layer.get_rect().inflate(-w*j*.28,-h*j*.30))
 return layer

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
 human,_=g.hero.pose(t,order=pulse(g.attempt.age,.5) if g.attempt else pulse(age,.83))
 b=b+lunge(g,age)-axis*(kick*6+hurt*13)+axis*7*pulse(t-g.auto_at,.24)
 if g.rebound:
  back,when=g.rebound
  b+=back*(1-fade(t,when,when+.3))
 if g.companion.rig is RIGS['stantler']:
  turtle,muzzles=g.companion.pose(t,ram=brace,shock=hurt)
 else:
  actor=g.companion
  if move==SPIN and firing and 0<age<move.duration:
   from copy import copy
   actor=copy(actor);actor.facing=(actor.facing+round(16*fade(age,0,move.duration)))%8
  turtle,muzzles=actor.pose(t,kick=kick,brace=brace,hurt=hurt)
 if g.growing is not None and g.effects and g.growing>0:
  flash=pulse(g.growing-1.5,1.4)
  if flash:
   turtle=turtle.copy()  # a pose fica em cache e não pode ser pintada
   turtle.fill((int(255*flash),)*3,special_flags=p.BLEND_RGB_ADD)
 if g.swapping:turtle=party.returning(turtle,g.companion.rig.anchor,g.swap_age)
 visible=g.hp and not g.caught
 scene=Lighting(g,s)
 if g.effects:
  focus=brace*min(1,move.power/28) if g.attack==0 else 0
  focus=max(focus,pulse(counter,1.12)*(1 if own else .45) if visible else 0)
  focus*=1-.8*scene.night
  if focus:
   s.fill((int(73*focus),int(65*focus),int(36*focus)),special_flags=p.BLEND_RGB_SUB)
 for q in g.flow:
  if q.cast_move==WAVE and g.active:tide_floor(s,q.wave_center-g.cam,t-q.hit)
 for pt,when in g.wet:puddle(s,pt-g.cam,t-when)
 if g.active and move==WAVE:tide_floor(s,g.wave_center-g.cam,age)
 if visible:
  if g.active and not g.attempt and not g.telegraphs:
   for w,c in [(49,'612711'),(47,'ff5026'),(45,'ffb440')]:ring(s,f-V(0,6),w,17,c)
  f+=axis*(shock*18-ram*15)+V(0,-ram*5-shock*7)+foe_fx.lunge(g)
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
 if getattr(g,'dodge_trail',None):
  for pt_w,exp in g.dodge_trail:
   k=unit((exp-t)/0.38)
   if k>0.05:
    sc=pt_w-g.cam
    ghost=blank(44,24)
    p.draw.ellipse(ghost,(102,246,255,round(125*k)),(4,4,36,16))
    s.blit(ghost,(round(sc.x-22),round(sc.y-16)))
 # Preserve the trainer's position when a tall companion walks in front.
 if not g.field.busy and b.y>h.y and g.companion.rig.tag>125:
  head=h-V(0,g.hero.rig.tag*.65)
  x,y=round(head.x-b.x+turtle.get_width()/2),round(head.y-b.y+g.companion.rig.anchor)
  if turtle.get_rect().collidepoint(x,y) and turtle.get_at((x,y)).a>100:
   turtle=turtle.copy();turtle.set_alpha(155)
 from vale.engine import shiny as shiny_fx
 pet_shiny=bool(g.progress.instance().shiny)
 if pet_shiny:
  turtle=shiny_fx.recolor_shiny(turtle,g.progress.form)
 images=field_fx.actors(g,s,h,b,human,turtle)
 if t-g.hurt_at<.22 or g.whiteout_age is not None and not g.vigor:
  now,base=human.copy(),g.hero.rig.anchor
  if t-g.hurt_at<.22:now.fill((150,20,20),special_flags=p.BLEND_RGB_ADD)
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
 for q in g.fallen:
  now=faint.frame(q,t)
  if now:
   images.append((q.pos-g.cam,now[0],q.actor,now[1]))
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
 if hasattr(g,'route_guide'):
  pt=g.guide_pos-g.cam
  if s.get_rect().inflate(100,160).collidepoint(pt):
   images.append((pt,g.route_guide.pose(t)[0],g.route_guide))
 shiny_auras=[]
 mobs=[];splash=[]
 boss_auras=[]
 if pet_shiny:
  shiny_auras.append((b,g.companion.rig.tag))
 if hasattr(g,'spawns'):
  for actor,q,sp in g.spawns.visible(g):
   pt=q-g.cam
   if -150<pt.x<s.get_width()+150 and -30<pt.y<s.get_height()+actor.rig.tag+16:
    struck=t-getattr(sp,'struck',-10)
    sp_im,ports=actor.pose(t,shock=pulse(struck,.43)) if 0<struck<.43 else actor.pose(t)
    if getattr(sp,'fight',None):
     with mob.lens(g,sp):pt=pt+foe_fx.lunge(g)
     mobs.append((sp,pt,ports))
    if 0<struck<.5:splash.append((pt-V(0,actor.rig.tag*.5),struck,getattr(sp,'struck_by',move)))
    if sp.shiny:
     sp_im=shiny_fx.recolor_shiny(sp_im,sp.species)
     shiny_auras.append((pt,sp.actor.rig.tag))
    if getattr(sp,'is_boss',False) or getattr(sp,'titan',False):
     boss_auras.append((pt,sp.actor.rig.tag))
    images.append((pt,sp_im,actor))
 if visible:
  target,orbs=g.wild.pose(t,shock=shock,ram=ram)
  sp_name,_,_,_,foe_shiny,_=g.target_info()
  if foe_shiny:
   target=shiny_fx.recolor_shiny(target,sp_name)
   if not g.attempt:
    shiny_auras.append((f,g.wild.rig.tag))
  if hasattr(g,'spawns') and g.spawns.selected is not None and (getattr(g.spawns.selected,'is_boss',False) or getattr(g.spawns.selected,'titan',False)) and not g.attempt:
   boss_auras.append((f,g.wild.rig.tag))
  if g.attempt:
   pose=g.attempt.absorb(target,g.wild.rig.anchor)
   if pose:images.append((f,pose[0],g.wild,pose[1]))
  else:images.append((f,target,g.wild))
 aim=f
 if g.impact_position is not None and age<move.duration:aim=g.impact_position-g.cam
 scene.combat(g,b,f,muzzles,orbs if visible else [],aim)
 scene.ground(s)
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
 lamps=[q[3] for q in getattr(g,'vale_lights',()) if q[0]==nightlife.LAMP]
 surface.reflect(s,g,images,props,lamps,scene.night)
 drawn=draw_group(s,images,scene,props,(human,turtle,*((target,) if visible and g.active else ())))
 scene.apply(s)
 nightlife.windows(s,scene,g,drawn)
 if g.effects:nightlife.fireflies(s,scene,g)
 if g.effects:
  for spt,sht in shiny_auras:
   shiny_fx.draw_shiny_aura(s,spt,sht,t)
 for q in g.fallen:faint.effects(s,q,t,g.cam,g.effects)
 if boss_auras:
  from vale.gameplay.boss import draw_boss_aura
  for bpt,bht in boss_auras:
   draw_boss_aura(s,bpt,bht,t)
 if getattr(g,'fishing',None) and g.fishing.active:
  g.fishing.draw(s,g,g.cam,t)
 field_fx.overlay(g,s,h,b,f)
 for shot in (*g.auto_shots,*g.foe_shots):bolt(s,g,shot,unit((t-shot.born)/max(.05,shot.duration)))
 for at,color,when in g.sparks:
  k=unit((t-when)/.28);pt=at-g.cam
  star(s,pt,17*(1-k),white)
  for i in range(6):
   v=V(1,0).rotate(i*60+20)
   p.draw.line(s,C(color),pt+v*(6+15*k),pt+v*(12+19*k),max(1,round(3*(1-k))))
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
  return
 if g.caught or g.attempt:return
 for ports,stamp in extra:psychic(s,ports,b-V(0,61),stamp)
 for sp,pt,ports in mobs:
  with mob.lens(g,sp):foe_fx.echoes(s,g,pt,ports);foe_fx.draw(s,g,pt,ports)
 for pt,struck,by in splash:
  from vale.engine.kanto import effect
  effect(s,by,pt,(struck+.05)/.48,94)
  light(s,pt,70,C('6a5a3a')[:3],1-struck/.5)
 if visible and g.active:
  if own:psychic(s,[f+pt for pt in orbs],b-V(0,61),counter)
  else:foe_fx.echoes(s,g,f,orbs);foe_fx.draw(s,g,f,orbs)
 for q in g.flow:
  if q.cast_move:
   with flow.lens(g,q):strike_fx(s,g,b,g.impact_position-g.cam if g.impact_position is not None else f,muzzles,facing)
 strike_fx(s,g,b,aim,muzzles,facing)

def bolt(s,g,shot,k):
 """Ataque básico: um disparo curto com rastro."""
 a,z=shot.src-g.cam,shot.dst-g.cam
 for j in range(5,0,-1):
  pt=a.lerp(z,max(0,k-j*.075));dot(s,shot.color,pt.x,pt.y,max(1,6-j))
 pt=a.lerp(z,k)
 dot(s,shot.color,pt.x,pt.y,7);dot(s,white,pt.x,pt.y,4)
 if g.effects:light(s,pt,26,C(shot.color)[:3],.55)

def strike_fx(s,g,b,aim,muzzles,facing):
 """Desenha o golpe do parceiro que está nos campos de Game."""
 t=g.t;age=t-g.hit;move=g.move
 if move==WAVE and g.active and age<WAVE.duration:
  tide(s,[b+pt for pt in muzzles],g.wave_center-g.cam,age,g.effects)
 end=aim+V(-12 if aim.x>b.x else 12,-61)
 if move.vfx and g.active:
  from vale.engine.kanto import effect
  own=move.name in ("Harden","Barrier","Teleport","Soft-Boiled","Transform","Splash")
  center=b-V(0,g.companion.rig.tag*.5) if own else aim-V(0,g.wild.rig.tag*.5)
  if not own and move not in CONTACT and move not in (GUN,BEAM,HYDRO,WAVE) and move.release<=age<move.impact:
   pos=(b+muzzles[0]).lerp(center,(age-move.release)/(move.impact-move.release))
   effect(s,move,pos,0,48)
  effect(s,move,center,(age-move.impact+.05)/.48,166 if move.large else 94)
 if g.active and (move in CONTACT or move in (CANNON,RAY,CONFUSE,MIND)):
  special(s,move,[b+pt for pt in muzzles],b-V(0,g.companion.rig.tag*.45),end,age,g.effects)
 if g.active and move==SURGE:pulse_attack(s,[b+pt for pt in muzzles],end,age,g.effects)
 if g.active and age<1.75:
  if move in (GUN,BEAM):
   primary_stream(s,move,b+muzzles[0],end,age,g.effects)
  if move==HYDRO:
   water(s,[b+pt for pt in muzzles],end,age)
   if age<.6:
    ripple(s,b,78*unit(age/.6),'a6eaff')
  if g.attack==2:
   for i in range(12):
    q=b+V(0,-30-age*90)+V(55,0).rotate(i*30+t*90)
    box(s,'93ffab',q.x-4,q.y-1,9,3);box(s,'93ffab',q.x-1,q.y-4,3,9)
  if g.attack==1:
   for i in range(16):
    k=(age-move.release-i*.022)/(move.impact-move.release)
    if 0<k<1:
     pt=(b+(muzzles[0] if len(muzzles)==1 else V(52*facing,-67))).lerp(end,k)+V(0,20*sin(i*44+k*4)*sin(m.pi*k))
     z=6+i%7
     p.draw.circle(s,C('3471b1'),pt,z+1,3)
     p.draw.circle(s,C('82f3ff'),pt,z,2)
     dot(s,white,pt.x-3,pt.y-3,2)

def behind(images,later,shown):
 """Contorno translúcido de quem está encoberto, só onde o cenário cobre.

 O cenário continua inteiro: nada é apagado. A força cresce com a parte coberta,
 para um arbusto nos pés não mudar nada e um telhado mostrar o personagem."""
 out=[]
 for y,img,dest in later:
  if not any(img is im for im in shown):continue
  box=img.get_rect(topleft=dest);cover=None
  for z,prop,at in images:
   if z<y or prop.get_width()<COVER or not box.colliderect(prop.get_rect(topleft=at)):continue
   if cover is None:cover=p.Surface(box.size,p.SRCALPHA)
   cover.blit(prop,(at[0]-box.x,at[1]-box.y))
  if cover is None:continue
  body=p.mask.from_surface(img,100)
  part=body.overlap_area(p.mask.from_surface(cover,100),(0,0))/max(1,body.count())
  k=unit((part-.18)/.4);k*=k*(3-2*k)
  if not k:continue
  cover.fill((255,255,255,0),special_flags=p.BLEND_RGBA_MAX)
  cover.blit(img,(0,0),special_flags=p.BLEND_RGBA_MULT)
  cover.set_alpha(round(GHOST*k))
  out.append((cover,dest))
 return out

COVER=48;GHOST=150

def draw_group(s,images,scene=None,props=(),shown=()):
 drawables=[]
 for q,img,motion,*override in images:
  anchor=override[0] if override else motion.rig.anchor
  if not override or anchor==motion.rig.anchor:ground(s,q,*motion.rig.shadow)
  if scene:scene.add(q-V(0,anchor*.4),135,(67,61,50),scene.night,casts=False)
  if motion.walking and not motion.rig.hovering:dust(s,q,motion.phase,motion.rig.shadow[0]/71,nightlife.footing(q+scene.cam) if scene else None)
  if not override:
   if scene:scene.shadow(s,q,img,anchor)
   else:shade(s,q,img,anchor)
  drawables.append((q.y,img,(round(q.x-img.get_width()/2),round(q.y-anchor))))
 for prop_img,prop_pos,sort_y in props:
  drawables.append((sort_y,prop_img,(round(prop_pos.x),round(prop_pos.y))))
 drawables.sort(key=lambda item:item[0])
 for _,img,dest in drawables:
  s.blit(img,dest)
 if shown and props:
  tall=[(z,im,(round(at.x),round(at.y))) for im,at,z in props]
  for ghost,dest in behind(tall,drawables,shown):s.blit(ghost,dest)
 return drawables
