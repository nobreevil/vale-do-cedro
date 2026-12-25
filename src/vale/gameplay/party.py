"""Encounter state keyed by individual, even for two partners of one species."""
from copy import copy
from functools import lru_cache
from vale.engine.stage import along
from vale.actors.actors import RIGS
from vale.engine.motion import Motion
from vale.gameplay.combat import *
from vale.gameplay import flow,mega
from vale.gameplay.capture import shell
from vale.catalog import get_catalog
from vale.gameplay.skills import BOOKS
KEYS_PARTY=(p.K_F1,p.K_F2,p.K_F3,p.K_F4,p.K_F5,p.K_F6)
def owned(g):
 return tuple(g.progress.owned_uids())
def roster(g):
 g.progress._sync_storage()
 return tuple(g.progress.party_uids)
def stats(g,key):
 if key==g.progress.key:
  return g.progress,g.life,g.support_ready
 profile=copy(g.progress)
 profile.key=key
 inst=g.progress.instances[key]
 from vale.gameplay.progress import LINES
 profile.level,profile.xp,profile.need,profile.form,profile.skills,profile.max_hp=inst.compute(LINES)
 profile.max_hp=g.progress.tops.get(key,profile.max_hp)
 hp,ready=g.reserve.get(key,(profile.max_hp,0))
 return profile,hp,ready
def deploy(g,key):
 mega.finish(g)
 old_key=g.progress.key
 g.reserve[old_key]=(g.life,g.support_ready)
 profile,hp,ready=stats(g,key)
 g.progress.key=key;g.progress.refresh();g.progress.save()
 if getattr(g,'duo',None) is not None:g.duo.on_partner_swap(g,key,old_key)
 g.statuses.clear('pet');g.pet_immune=0
 g.guard_until=g.copy_until=0;g.status_due=False;g.pending=0
 g.life=hp;g.support_ready=ready
 g.companion=Motion(RIGS[profile.form],g.companion.facing,seed=23)
 if g.active:g.companion.look(g.foe-g.pet)
 g.cast_move=None;g.attack=0;g.hit=-10;g.goal=None;g.utility_at=-10
 g.impact_position=None;g.running=False;flow.clear(g)
 shiny=' (Shiny)' if g.progress.instance(key).shiny else ''
 g.msg(f'{profile.name()}{shiny}   •   Nível {profile.level}')
def choose(g,key=None,quick=False):
 if g.swapping or g.attempt or g.paused or g.growing is not None or ((g.caught or not g.hp) and not g.primary_respawn_at):return
 order=roster(g)
 if key is None:
  i=order.index(g.progress.key)
  key=next((k for k in order[i+1:]+order[:i] if stats(g,k)[1]),None)
 if key not in order or key==g.progress.key:return
 if not stats(g,key)[1]:g.msg('Parceiro sem energia');return
 if g.life and (flow.loaded(g) or not flow.ready(g)):
  g.msg('Aguarde o fim do golpe');return
 if g.life and g.t<g.swap_ready:
  g.msg(f'Nova troca em {g.swap_ready-g.t:.1f} s');return
 if not g.life:g.pending=0
 if g.duel and g.duel.live:g.duel.pick(g,key);return
 if quick and not g.active and not g.herd.selected:
  deploy(g,key);return
 g.swapping=key;g.swap_age=0
 g.audio('beam')
def advance(g,dt):
 before=g.swap_age
 g.swap_age+=dt
 if before<.54<=g.swap_age:
  deploy(g,g.swapping)
  g.audio('release')
 if g.swap_age>=1.16:
  g.swapping=None;g.swap_ready=g.t+2.5 if g.active else g.t
def returning(img,anchor,age):
 k=1-fade(age,.04,.44) if age<.54 else fade(age,.59,.99)
 def change(img,n):
  result=blank(*img.get_size())
  if k>.01:
   sprite=p.transform.scale_by(img,k)
   sprite.fill(tuple(round(x*(1-k)) for x in ((255,144,149) if age<.54 else (140,241,255))),special_flags=p.BLEND_RGB_ADD)
   result.blit(sprite,(img.get_width()//2-sprite.get_width()//2,round(anchor*n)-round((anchor*k+25*(1-k))*n)))
  return result
 return along(change(img,1),img,change)
def flash(s,g,h,b):
 age=g.swap_age
 point=b-V(0,25)
 src=h+V(13,-45)
 energy=pulse(age,.52) if age<.54 else pulse(age-.54,.62)
 red=age<.54
 c='ff7489' if red else '65f5ff'
 if g.effects:light(s,point,130,(202,37,61) if red else AQUA,energy)
 if red:
  for w,col in [(6,c),(2,white)]:p.draw.line(s,C(col),src,point,w)
 s.blit(shell(),point-V(9,9))
 k=1-fade(age,0,.5) if red else fade(age,.55,1.15)
 for j in range(16):
  d=V((32+6*(j%5))*k,0).rotate(22.5*j+age*154)
  star(s,point+d,energy*(4+j%6),c if j%2 else white)
 ripple(s,b,78*k,c)
 star(s,point,22*energy,white)
@lru_cache(None)
def portrait(form, style='circle', size=48, shiny=False):
 from vale.engine.portraits import get_portrait
 framed=get_portrait(form, style, size)
 if framed is None:
  from vale.engine.spritesheet import gallery
  if form in get_catalog().megas:
   inner=round(size*.72)
   art=gallery(form,2,inner,inner)
   framed=blank(size,size)
   framed.blit(art,art.get_rect(center=(size//2,size//2)))
   return framed
  framed=gallery(form,2,size,size)
 if shiny:
  from vale.engine.shiny import recolor_shiny
  return recolor_shiny(framed, form, get_portrait(form, style, size) is not None)
 return framed
def cards(g,s,font):
 def label(x,y,t,size,c):
  s.blit(font(size).render(t,True,C(c)),(x,y))
 for i,key in enumerate(roster(g)):
  profile,hp,ready=stats(g,key)
  active=g.progress.key==key
  y=i*74
  rect=p.Rect(0,y,256,70)
  p.draw.rect(s,C('103132' if active else '102330'),rect,border_radius=9)
  p.draw.rect(s,C('65e6bc' if active else '385263'),rect,2,border_radius=9)
  pic=portrait(profile.form)
  s.blit(pic,pic.get_rect(center=(30,y+34)))
  label(60,y+6,f'F{i+1}   {profile.form.capitalize()}',16,'86ffdb' if active else 'f3f3e9')
  label(203,y+8,f'Nv. {profile.level}',13,'ffda86')
  box(s,'334651',61,y+30,122,6)
  if hp:box(s,'6ce69a' if hp*3>profile.max_hp else 'ff875b',61,y+30,max(1,122*hp//profile.max_hp),6)
  label(189,y+24,f'{hp}/{profile.max_hp}',13,'f5edd9')
  pending=[f'M{j+1} {until-g.t:.1f}s' for j,skill in enumerate(BOOKS[profile.form]) if (until:=g.cooldowns.get((key,skill.move),0))>g.t]
  if ready>g.t:pending.append(f'G {ready-g.t:.1f}s')
  info='   '.join(pending[:2])+('  +'+str(len(pending)-2) if len(pending)>2 else '')
  label(61,y+45,(info or ('Em campo' if active else 'Disponível')) if hp else 'Sem energia',13,'ffc880' if pending or not hp else 'a9ccdc')
