from vale.ui import interface as ux
from vale.world.village_art import plaza,bank
from vale.world import village,east,sectors,pallet,vale
from dataclasses import replace
from vale.gameplay import clinic, party, contracts
from vale.gameplay import bodies, breeding, flow, gear, mega, mob, peril, prize, records, rise, rules
from vale.ui import career as career_ui, evolve, focus, goals, nursery, osk, summary, tale, trophy
from vale.gameplay import stories
from vale.gameplay import career
from vale.ui import jobs, gym as gym_ui, duel as duel_ui
from vale.gameplay import session, tutorial
from vale import controls
from vale.engine import corpse, faint
from vale.engine.stage import FRAME, WORLD, Stage, give, raw, stretch
from vale.engine.faint import Fallen
from vale.ui import atlas, dock
from vale.ui import tutorial as tutor_ui
from vale.ui import chat, people, realm, trade
from vale.ui import versus as versus_ui
from vale.gameplay.progress import Growth
from vale.gameplay.skills import *
from vale.gameplay.growth_fx import growth_fx
from vale.gameplay.herd import DEER, Herd
from vale.gameplay.capture import Attempt, shell as ball_sprite
from vale.gameplay import instinct
from random import Random
from vale.gameplay.wildlife import Wildlife
from vale.engine.weather import Weather
from threading import Thread
from vale.engine import music
from vale.engine.lighting import DAY_SECONDS,LAMPS,mix_forest
from vale.engine.atmosphere import draw_butterfly, woodland
from vale.engine.behavior import butterfly
from vale.engine import alive
from vale.engine.motion import Motion
from vale.actors import looks
from vale.engine.render import *
from vale.catalog import get_catalog
from vale.paths import ROOT, map_path
import os
from pathlib import Path
from functools import lru_cache

W,H=1100,660
_MAP_TRAIL = get_catalog().maps['trilha_cedro']
_screen = None
_stage = None
_terrain = None
_floor = None

def _window():
 """A maior janela, até o tamanho do quadro, que cabe com folga na tela."""
 if p.display.get_driver()=='dummy':return W,H
 w,h=p.display.get_desktop_sizes()[0]
 k=max(.5,min(1,w*.94/FRAME[0],h*.86/FRAME[1]))
 return round(FRAME[0]*k),round(FRAME[1]*k)

def ensure_display():
 global _screen, _stage
 if _screen is None:
  # Sem isto o Windows amplia a janela por conta própria e borra tudo.
  os.environ.setdefault('SDL_WINDOWS_DPI_AWARENESS','permonitorv2')
  p.display.init()
  _screen = p.display.set_mode(_window(), p.RESIZABLE)
  p.display.set_caption('Vale do Cedro')
 if _stage is None:
  _stage = Stage()
 return _screen, _stage.target

def get_stage():
 ensure_display()
 return _stage

def set_fullscreen(on):
 """Switch between a resizable window and desktop fullscreen (present() letterboxes)."""
 global _screen
 ensure_display()
 try:
  _screen = p.display.set_mode((0,0), p.FULLSCREEN) if on else p.display.set_mode(_window(), p.RESIZABLE)
 except p.error:
  _screen = p.display.set_mode((W,H), p.RESIZABLE)
 return _screen

def get_screen():
 return ensure_display()[0]

def get_ui():
 return ensure_display()[1]

def get_terrain():
 global _terrain
 if _terrain is None:
  ensure_display()
  _terrain = p.image.load(map_path(_MAP_TRAIL['image'])).convert()
 return _terrain

def get_floor():
 global _floor
 if _floor is None:
  _floor = blank(*get_terrain().get_size())
  p.draw.polygon(_floor,'white',[tuple(pt) for pt in _MAP_TRAIL['walkable_polygon']])
  for x,y,w,h in _MAP_TRAIL['obstacles']:
   oval(_floor,'000000',x,y,w,h)
  for x,y in LAMPS:
   oval(_floor,'000000',x,y,14,9)
 return _floor

def source_walkable(q):
 if q.x<202 and pallet.allowed(q):return True
 if q.x<0:return False
 if east.inside(q):return east.allowed("gruta",q-east.CAVE)
 if abs(q.x-clinic.DOOR.x)<100 and q.y<=clinic.DOOR.y:return village.threshold(q) and q.y>clinic.DOOR.y-14
 if abs(q.x-east.DOOR.x)<30 and east.LIP<=q.y<=250:return True
 if q.x>=east.SEAM:return east.allowed("queda",q-east.ORIGIN)
 if q.y<101:return plaza(q)
 floor=get_floor()
 return floor.get_rect().collidepoint(q) and floor.get_at(q).r==255
def walkable(q):
 if vale.here(q):return vale.world().free(q)
 if q.x<202 and pallet.allowed(q):return True
 if q.x<0:return False
 if east.inside(q):return sectors.passable('cave','mine',q)
 if abs(q.x-clinic.DOOR.x)<100 and q.y<=clinic.DOOR.y:return village.threshold(q) and q.y>clinic.DOOR.y-14
 if abs(q.x-east.DOOR.x)<30 and east.LIP<=q.y<=250:return True
 if q.x>=east.SEAM:return sectors.passable('surface','falls',q)
 if q.y<101:return plaza(q)
 return sectors.passable('surface','trail',q)
def drift(q,d):
 for v in (V(d.x,0),V(0,d.y)):
  if walkable(q+v):q+=v
def snap(v):return tuple(map(round,v))
@lru_cache(None)
def font(size):return ux.face(size,True)
@lru_cache(300)
def letters(s,c,size,k=1):
 """Palavra com contorno fino, na nitidez pedida."""
 f=font(round(size*k));top=f.render(s,True,C(c));b=f.render(s,True,'black')
 pad=round(2*k);im=blank(top.get_width()+2*pad,top.get_height()+2*pad)
 for dx,dy in [(1,1),(-1,-1),(1,-1),(-1,1),(0,2)]:im.blit(b,(pad+round(dx*k),pad+round(dy*k)))
 im.blit(top,(pad,pad))
 return give(im,lambda n:letters(s,c,size,n)) if k==1 else im
@lru_cache(200)
def ghostly(s,c,size,step,k=1):
 im=raw(letters(s,c,size,k))[0].copy() if k>1 else letters(s,c,size).copy()
 im.fill((255,255,255,step*32),special_flags=p.BLEND_RGBA_MULT)
 return give(im,lambda n:ghostly(s,c,size,step,n)) if k==1 else im
def text(x,y,s,c='ffffff',size=14,center=True,alpha=1):
 im=letters(str(s),c,size) if alpha>.95 else ghostly(str(s),c,size,min(7,max(1,round(alpha*8))))
 get_ui().blit(im,(int(x-(im.get_width()-4)/2)-2 if center else int(x)-2,int(y)-2))
_HUD_RECTS=[]
def tag(q,ht,name,pct,named=True):
 # Skip world name tags that would slide underneath HUD panels (party bar, Battle List, hotbar).
 if _HUD_RECTS:
  r=p.Rect(0,0,max(60,9*len(name)),30);r.midbottom=(round(q.x),round(q.y-ht-2))
  if r.collidelist(_HUD_RECTS)!=-1:return
 ux.tag(get_ui(),q,ht,name,pct,named)
def panel(x,y,w,h,rad):
 ui=get_ui()
 surf=blank(w,h)
 for i,c in enumerate([(8,6,5,220),(81,77,68,210),(14,13,12,220)]):
  p.draw.rect(surf,c,(i,i,w-i*2,h-i*2),border_radius=rad)
 ui.blit(surf,(x,y))
def slot(x,y,w=38):
 ui=get_ui()
 p.draw.rect(ui,C('625e54'),(x,y,w,w),border_radius=5)
 p.draw.rect(ui,C('17191a'),(x+1,y+1,w-2,w-2),border_radius=5)
def icon(x,y,i):
 ui=get_ui()
 if i==0:
  for j,c in enumerate(["16457e","2999c5","baf9ff"]):
   for k in range(12):
    u=x+k*2-11;v=y+9-k*2
    dot(ui,c,u,v,6-j*2)
 elif i==1:
  for u,v,z in [(-6,5,7),(5,-5,8),(-8,-9,4),(9,8,4)]:
   dot(ui,'96eefa',x+u,y+v,z);dot(ui,'2469ae',x+u,y+v,z-2);dot(ui,white,x+u-2,y+v-2,2)
 elif i==2:
  for j,c in enumerate(['194e32','52d763','c9ffb6']):
   box(ui,c,x-12+j,y-5+j,24-j*2,10-j*2);box(ui,c,x-5+j,y-12+j,10-j*2,24-j*2)
 elif i==11:
  for r,c in [(13,'1d629b'),(10,'28c1e9'),(7,'7cffe0'),(4,'fffdd9')]:dot(ui,c,x,y,r)
  star(ui,V(x+7,y-8),6,'fffce3')
 elif i==10:
  for j,c in enumerate(('1c72c3','54d5fd','e3ffff')):
   p.draw.arc(ui,C(c),(x-13,y-9+j*5,27,12),.1,3.1,3)
 elif i==3:ui.blit(ball_sprite(),(x-10,y-10))
 elif i in (12,13,14,15):
  ui.blit(ball_sprite(0,('greatball','ultraball','safariball','masterball')[i-12]),(x-10,y-10))
 elif i==4:
  p.draw.polygon(ui,C('e3bd64'),[(x-8,y-13),(x+11,y+3),(x+2,y+4),(x-4,y+12)])
  p.draw.circle(ui,C(white),(x,y),14,1)
 elif i==5:
  oval(ui,'6e381f',x,y,13,15);oval(ui,'be7c3a',x-1,y-2,11,12)
  box(ui,'75421e',x-10,y,21,9);box(ui,'ffde84',x-3,y,5,6)
 elif i in (6,7):
  box(ui,'c5d3df',x-4,y-10,8,8);box(ui,'a87337',x-5,y-12,10,3)
  dot(ui,'c5d3df',x,y+3,9);dot(ui,'d93744' if i==6 else '2985df',x,y+4,7)
  dot(ui,white,x-4,y+1,2)
 elif i==8:
  for j in range(3):
   oval(ui,'b2721c',x,y+6-j*4,10,5);oval(ui,'ffdc56',x,y+4-j*4,10,4)
 else:
  for u,v in [(0,-4),(6,4),(-5,5)]:
   dot(ui,'982345',x+u,y+v,6);dot(ui,'ff5d68',x+u-1,y+v-2,3)
  oval(ui,'6da53f',x+4,y-9,6,3)
hot=[p.K_1,p.K_2,p.K_3,p.K_4,p.K_5,p.K_e,p.K_f,p.K_i]
names=['Hydro Pump','Bolhas','Cura','Maré Alta',SURGE.name,'Capturar','Seguir','Inventário']

def hud(g):
 """Legacy compact HUD retained strictly for Game(legacy=True) tests."""
 ui=get_ui()
 panel(20,18,120,41,13)
 panel(145,18,195,41,13)
 rain=g.weather.rain>=.32
 text(242,28,g.weather.name+('  +25% água' if rain else ''),'a3e6ff' if rain else white,15)
 minute=int(g.hour*60)
 text(95,28,f'{minute//60:02d}:{minute%60:02d}',white,17)
 if 6<=g.hour<19:
  for i in range(8):p.draw.line(ui,C('ffda73'),V(46,38)+V(9,0).rotate(i*45),V(46,38)+V(12,0).rotate(i*45),2)
  dot(ui,'ffda73',46,38,7)
 else:
  dot(ui,'cedbff',46,38,10);dot(ui,'151518',50,34,9)
 panel(366,592,414,58,23)
 for i,key in enumerate(['1','2','3','4','5','E','F','I']):
  x=382+i*49;slot(x,600,42);icon(x+21,620,[0,1,2,10,11,3,4,5][i]);text(x+35,626,key,white,12)
  if i==4 and i not in g.progress.skills:
   slot(x,600,42);text(x+21,611,'?','ffdd83',19)
  if i<5 and g.active and not g.caught:
   k=unit((g.t-g.hit)/g.move.duration)
   if k<1:box(ui,'80ebff',x,642,int(42*k),3)
  if p.Rect(x,600,42,42).collidepoint(g.cursor):text(x+20,569,g.primary.name if i==0 else names[i])
 if g.bag:
  panel(876,375,198,153,6)
  text(887,382,'Inventário','ece8d8',14,False);text(1059,381,'×','f3ebe5',16)
  for i in range(15):
   x=884+i%5*37;y=405+i//5*38;slot(x,y,35)
   if i<5:
    icon(x+17,y+17,[3,6,7,9,8][i]);text(x+26,y+21,str(g.progress.pack[i]),white,11)
   elif i==5 and "stantler" in party.roster(g):ui.blit(p.transform.smoothscale(get_deer(),(27,32)),(x+4,y+1))
 if g.paused:text(550,220,'Pausa   •   Esc para voltar',white,18)
 elif g.growing is not None:pass
 elif clinic.near(g) and g.expire<=g.t:text(550,554,"Enter   •   Centro Pokémon","ffdb88",18)
 elif g.caught or not g.hp or not g.life:
  text(550,548,'Stantler capturado!' if g.caught else 'Fim do combate','ffda54',18)
  text(550,571,'R para recomeçar')
 elif g.attempt:
  if g.attempt.age>=g.attempt.result:
   text(550,556,'Captura confirmada!' if g.attempt.success else 'A captura falhou','68ffac' if g.attempt.success else 'ff8677',18)
 elif g.expire>g.t:text(550,556,g.note)
 elif not g.active and not g.herd.selected:text(550,556,'P para alternar   •   F1 a F3 para escolher','ffdf72',16)
 elif g.hp<=30:text(550,556,'E para capturar','ffdf72',16)
RUN=1.6
class Game:
 def __init__(self,progress=None,*,legacy=False,tactical=False,settings=None):
  from vale.settings import Settings
  self.screen = get_screen()
  self.settings=settings or Settings(None)
  self.options=None;self.fps=0.0;self.target_locked=False
  self.progress=progress or Growth()
  self.dex=None;self.hidden=False;self.folded=not self.settings.panel_battle;self.journal=dock.Journal();self.menu_age=0.;self.last_overlay=None
  self.stream=sectors.Stream();self.observers=sectors.Observers()
  self.room=None
  village.init(self)
  from vale.gameplay.field import Field
  self.field=Field(self)
  self.footsteps=[];self.steps=music.Tread()
  self.care=None
  self.reserve={};self.swapping=None;self.swap_age=0;self.swap_ready=0
  self.support_ready=0;self.sleep_until=0;self.asleep=None;self.utility_at=-10
  self.guard_until=0;self.copy_until=0;self.status_due=False
  self.flow=[];self.queue=[];self.cast_at=-10;self.mark=self.where=None;self.damage=0;self.status_due=False
  self.foe_blows=[];self.foe_shots=[];self.foe_jab=0;self.sparks=[];self.auto_at=self.pet_struck=-10
  self.cooldowns={};self.cast_move=None;self.book_mode=not legacy
  self.growing=None;self.reward=-10;self.award=0;self.old_level=0;self.learned=[]
  self.evolving=False
  self.mega=None;self.mega_ready=0.
  self.primary_spec=get_catalog().maps['queda']['primary']
  if legacy:self.primary_spec=dict(self.primary_spec,species='stantler',level_range=[14,18],aggro=True)
  self.route=([V(pt) for pt in _MAP_TRAIL['training_route']] if legacy else
              [east.ORIGIN+V(pt) for pt in self.primary_spec['route']])
  self.pos=V(635,433);self.pet=V(767,457);self.foe=self.route[-1].copy()
  if self.progress.starter:
   self.pos=V(693,-298);self.pet=V(611,-265)
  self.attempt=None;self.roll=Random()
  from vale.gameplay.pokemon import roll_wild_traits
  from vale.gameplay.spawns import SpawnManager
  from vale.gameplay.tactics import StatusTracker
  self.legacy=legacy
  self.tactical=bool(tactical)
  self.statuses=StatusTracker()
  self.telegraphs=[]
  self.foe_move=PSY;self.foe_delay=0.;self.foe_aim=None;self.foe_sound=False
  self.pet_immune=0;self.calm_until=0
  self.net=None;self.look=tuple(self.settings.net['look']);self.wardrobe=None  # mundo online (vale.net.online.Online), ou None
  self.duel=None;self.trial=None;self.rival=None;self.last_scene=None;self.veil=0.
  self.tale=None;self.friend=None;self.extras={};self.story_next=0.;self.atlas=None;self.goals=None;self.career=None;self.summary=None;self.portal=None;self.dz=None;self.primers={};self.reaction_fx=[];self.juice_decals=[];self.juice_bursts=[];self.juice_ghosts=[];self.foe_struck=-10.;self.sight_wait=0.;self.trip=None;self.sprint=False;self.chasing=False
  self.lesson_time=0.;self.lesson_base=None;self.lesson_foe=None;self.lesson_path=None;self.tip=None;self.tip_time=0.
  self.popups=[]
  self.fallen=[];self.bodies=[];self.tossed=-9.;self.pet_down=None;self.rebound=None
  self.lensed=False;self.tally=None;self.preview=None;self.next=0.
  self.auto_attack=bool(self.settings.auto_attack)
  self.auto_ready=0.0
  self.auto_shots=[]
  self.dodge_ready=0.0
  self.vigor=career.vigor(self.progress.journal);self.hurt_at=self.roll_until=-99.;self.roll_ready=0.;self.roll_way=V();self.wish=V();self.loss=None
  self.dodge_invuln=0.0
  self.dodge_trail=[]
  self.hitstop=0.0
  self.whiteout_age=None
  self.last_result=None
  self.primary_max_hp=100
  self.primary_traits=roll_wild_traits(self.roll,self.primary_spec['level_range'],shiny_chance=0.0)
  self.primary_level=self.primary_traits['level']
  self.board=False;self.board_page=0
  self.primary_respawn_at=None
  self.spawns=SpawnManager([] if legacy else east.cave_specs()+_MAP_TRAIL['extra_spawns']+east.waterfall_specs()+east.MAPS["woodlands"]["extra_spawns"],self.roll)
  self.weather=Weather();self.flocks=alive.Flocks();self.damage=0
  self.impact_position=None;self.wave_center=V();self.last_hits=0
  self.pending=0;self.counter=False
  self.hour=11.0;self.day_seconds=DAY_SECONDS
  self.effects=bool(self.settings.effects);self.wet=[];self.audio=play;self.tread=music.tread
  self.hero=Motion(looks.rig(self.look),1,seed=11)
  self.companion=Motion(RIGS[self.progress.form],1,seed=23)
  self.wild=Motion(RIGS[self.primary_spec['species']],3,seed=47)
  self.ai=self.primary_ai(self.foe)
  self.herd=Herd(RIGS['stantler'],[tuple(pt) for pt in _MAP_TRAIL['herd_route']],profiles=DEER if legacy else ())
  self.initial_route=self.route.copy()
  self.waypoint=0;self.wait=2
  self.hp=100;self.life=self.progress.max_hp;self.t=0;self.hit=-10;self.pulse=-10;self.caught=False;self.active=False;self.note='';self.expire=0;self.attack=0;self.paused=False;self.left=False;self.moving=False
  self.crib=self.birth=self.aimed=self.evolution=self.cheer=self.trophy=self.prize=None;self.morphs=[];self.trophies=[];self.joy=-9.
  self.goal=None;self.posted=False;self.charge=None;self.bag=False;self.bag_tab=0;self.shop=None;self.loot=[];self.berry_buff=False;self.catch_chain=0;self.north=False;self.running=False;self.cursor=V()
  from vale.gameplay.fishing import Fishing
  from vale.gameplay.synchro import Synchro
  from vale.gameplay.duo import DuoSystem
  from vale.gameplay.stealth import StealthHunt
  from vale.gameplay.camp import CampSystem
  from vale.gameplay.ranch import RanchSystem
  self.fishing=Fishing()
  self.synchro=Synchro()
  self.duo=DuoSystem()
  self.stealth=StealthHunt()
  self.camp=CampSystem()
  self.ranch=RanchSystem()
  self._cam_pos=self._cam_target()
  self.spawns.restore(self)
  self.world_state=self.observers.snapshot(self)
  if self.progress.starter:self.msg("L    Contratos   •   J    Objetivos")
 def track(self):
  """Passo de Kaio que o parceiro persegue, ou None sem caminho livre."""
  steps=self.footsteps
  gaps=[q.distance_to(self.pet) for q in steps]
  # Kaio pode ter voltado pelo mesmo chão: vale a passagem mais recente.
  near=max(i for i,d in enumerate(gaps) if d<=min(gaps)+10)
  def clear(point,room):
   way=point-self.pet
   if way.length()<(8 if room else 6):return False
   n=int(way.length()/6)+1
   side=way.normalize().rotate(90)*room
   return all(walkable(q) and (not room or walkable(q+side) and walkable(q-side)) for q in (self.pet+way*(i/n) for i in range(1,n+1)))
  # O passo mais recente à vista, com folga dos lados para não raspar em cantos.
  for q in reversed(steps[near+1:]):
   if clear(q,8):return q
  # Em passagem estreita, pisa onde Kaio pisou, um ponto de cada vez.
  for q in reversed(steps[near:near+3]):
   if clear(q,0):return q
  if near+1<len(steps) and steps[near].distance_to(self.pet)<=6:return steps[near+1]
  return next((q for q in reversed(steps) if clear(q,0)),None)
 def objective(self):
  if vale.here(self.pos) and not self.progress.delivered:
   if self.progress.crystal_loot:return 'Leve o estojo à Lia no Centro de Pallet.'
   if vale.area(self.pos):return 'O estojo está no extremo norte da gruta.'
   return 'Atravesse a ponte de Pallet a leste. Procure a gruta ao fim da Rota 1.'
  if self.progress.delivered:
   goal=records.current(self)
   return f'{goal.title}   •   {goal.detail}' if goal else 'Todos os objetivos do Vale concluídos!'
  if self.progress.crystal_loot:
   if east.inside(self.pos):return 'Saia ao sul e leve o estojo à Lia no Centro Pokémon.'
   if self.pos.x>east.SEAM:return 'Volte pela ponte a oeste com o estojo da Lia.'
   return 'Siga ao norte e entregue o estojo à Lia no Centro Pokémon.'
  if east.inside(self.pos):return 'Procure o estojo no baú ao norte da gruta.'
  if self.pos.x>east.SEAM:return 'Passe pela cachoeira e siga ao norte até a gruta.'
  if self.pos.y>=0:return 'Siga a trilha a leste até a cachoeira.   •   J   Objetivo'
  return 'Lia precisa do estojo da gruta. Atravesse a ponte ao sul.   •   J   Objetivo'
 @property
 def primary(self):
  for form,move in PRIMARY.items():
   if self.companion.rig is RIGS[form]:return move
  return HYDRO
 @property
 def move(self):
  if self.cast_move:return self.cast_move
  return self.primary if self.attack==0 else MOVES[self.attack]
 @property
 def book(self):
  if self.t<self.copy_until:return BOOKS[self.copy_form]
  from vale.gameplay.tms import effective_book
  return effective_book(self.progress.instance(),self.progress.form)
 def primary_ai(self,pos):
  from vale.gameplay.wildlife import Territory
  return Wildlife(pos,Territory() if self.primary_spec['aggro'] else Territory(notice=0))
 @property
 def foe_impact(self):return self.foe_delay+self.foe_move.impact
 @property
 def foe_duration(self):return self.foe_delay+self.foe_move.duration
 @property
 def sheltered(self):return east.roofed(self.pos)
 def target_info(self):
  if hasattr(self,'spawns') and self.spawns.selected is not None:
   sp=self.spawns.selected
   return sp.species,sp.level,self.hp,sp.max_hp,sp.shiny,sp.traits
  return self.primary_spec['species'],self.primary_level,self.hp,self.primary_max_hp,self.primary_traits['shiny'],self.primary_traits
 @property
 def target_max_hp(self):
  return self.target_info()[3]
 @property
 def tempo(self):
  """Quanto a Velocidade do parceiro muda as recargas (menor é mais rápido)."""
  return self.progress.instance().tempo() if flow.on(self) else 1
 @property
 def foe_tempo(self):
  info=self.target_info()
  return rules.wild_body(info[5]).tempo() if flow.on(self) and info[5].get('ivs') else 1
 def ready_in(self,skill):
  return max(0,self.cooldowns.get((self.progress.key,skill.move),0)-self.t)
 @property
 def balls(self):return self.progress.ball_count()
 def open_options(self):
  from vale.ui.options import OptionsMenu
  self.options=OptionsMenu(self.settings,self.apply_setting,self.audio)
 def open_shop(self):
  from vale.ui.shop import PokeMart
  self.bag=False;self.paused=False;self.shop=PokeMart(self);self.audio('open')
 def find_shop(self):
  self.bag=False
  self.msg(vale.directions(self,True) if vale.here(self.pos) else 'Compre e venda no balcão do Poké Mart.')
 def apply_setting(self,key):
  if key=='effects':self.effects=bool(self.settings.effects)
  elif key=='auto_attack':self.auto_attack=self.settings.auto_attack
  elif key=='fullscreen':set_fullscreen(self.settings.fullscreen)
  elif key=='crisp':get_stage().sharpen(self.settings.crisp);get_stage().kept=True
  elif key=='music':mix_forest(self.hour,self.weather.rain)
 def pace(self):
  """Corrida fora do combate. Em luta o passo é sempre o mesmo, menos para fugir sem parceiro."""
  if self.t<self.roll_until:return peril.PACE
  if self.stealth.crouching:return self.stealth.speed_mult()
  base=RUN*career.pace(self.progress.journal) if self.sprint and not self.duel and (not self.active or self.exposed) else 1
  return base*self.camp.speed_mult(self.t)
 @property
 def exposed(self):
  """Sem Pokémon de pé: quem está em perigo é o próprio Kaio."""
  return peril.exposed(self)
 @property
 def standing(self):
  """Ainda há em quem o selvagem bater."""
  return self.life>0 or self.exposed
 @property
 def prey(self):
  """Posição de quem o selvagem ataca."""
  return self.pos if self.exposed else self.pet
 @property
 def bait(self):
  return (self.pos,) if self.exposed else (self.pet,self.pos)
 def modal(self):
  """Janelas que usam as teclas escritas nelas, sem as trocas do jogador."""
  return bool(self.tale or self.crib or self.birth or self.evolution or self.trophy or self.wardrobe is not None or self.career is not None or self.menu=='depot' or self.area or self.shop is not None or self.trial or self.options is not None or self.dex is not None or self.paused or self.summary is not None or self.net and (self.net.ties.deal or self.net.secret or self.net.realm.panel is not None or self.net.ties.panel is not None))
 def menus(self):
  """Telas em que o direcional do controle navega."""
  return bool(self.menu or self.bag or self.board or self.atlas is not None or self.goals is not None or self.career is not None or self.field.menu or self.modal() and not self.area or self.shop is not None)
 def front(self):
  """Qual janela está na frente. Quando muda, o controle recomeça no botão principal."""
  n=self.net
  flags=(self.tale and (self.tale.at,self.tale.deciding,self.tale.prize),self.crib,self.birth,self.evolution,self.trophy,self.bag,self.board,self.paused,self.field.menu,self.growing,self.shop,self.atlas,self.goals,self.career,self.dex,self.options,self.options and self.options.page,self.wardrobe,self.summary,self.summary and self.summary.pick)
  return (self.room,self.area,self.menu,self.trial,*(q is not None and q is not False for q in flags),*((n.ties.deal is not None,n.secret is not None,n.realm.panel,n.realm.form is not None,n.ties.panel,n.ties.more) if n else ()))
 def write(self,text):
  """Letra do teclado da tela, pelo mesmo caminho do teclado de verdade."""
  self.type(text)
 def note_key(self,k):
  """Tecla de edição para o campo de texto aberto."""
  if self.net and self.net.chat.typing:self.net.chat.key(self,k)
  else:self.keydown(k)
 def steer(self,k):
  """Entrada do controle. Devolve onde o cursor deve parar, ou None."""
  if self.front()!=self.aimed:self.aimed=self.front();focus.forget()
  if osk.on():osk.route(k,self.write,self.note_key);return
  if k==controls.DONE:k=p.K_ESCAPE
  if not self.menus():
   if k!=controls.ERASE:self.keydown(k)
   return
  if k==controls.ERASE:
   if focus.aimed():self.click(focus.center(focus.at),3) if self.net and self.net.ties.deal else None
   return
  if k in focus.WAY and (r:=focus.step(k)):
   self.audio('tick');self.cursor=focus.center(r);return self.cursor
  if k==p.K_RETURN and (r:=focus.aimed()) and not (self.options is not None and self.options.waiting):
   self.click(focus.center(r),1);return
  self.keydown(k)
 def press(self,k):
  """Entrada do teclado físico, com as teclas escolhidas nas configurações."""
  if self.net and self.net.chat.typing:self.net.chat.key(self,k);return
  k=k if self.modal() else controls.translate(k)
  if k is not None:self.keydown(k)
 def wear(self,look):
  """Aplica skin, tamanho e cores, guarda a escolha e avisa quem está no mundo online."""
  self.look=looks.fixed(look);self.hero.rig=looks.rig(self.look)
  if list(self.look)!=self.settings.net['look']:self.settings.identify(look=list(self.look))
  if self.net and self.net.look!=self.look:self.net.wear(self.look)
 def still(self):
  """Treinador parado, para retratos dos menus."""
  return Motion(self.hero.rig,2 if self.look[0] else 1,seed=3)
 def fitting(self):
  """Recebe a escolha quando a tela Aparência fecha."""
  if self.wardrobe.closed:
   if self.wardrobe.result:self.wear(self.wardrobe.result)
   self.wardrobe=None
 def window(self):
  """Janela que ocupa o jogador. No mundo online ela não para o mundo, só os passos."""
  return bool(self.tale or self.crib or self.birth or self.evolution or self.trophy or self.paused or self.board or self.trial or self.menu or any(q is not None for q in (self.shop,self.atlas,self.goals,self.career,self.summary,self.portal,self.dex,self.options,self.wardrobe)) or self.net and (self.net.ties.deal or self.net.secret or self.net.realm.panel is not None or self.net.ties.panel is not None))
 def talk(self):
  """Abre a conversa. Devolve False fora do mundo online."""
  if not self.net or self.window():return False
  self.net.chat.open(self)
  return True
 def type(self,text):
  """Texto digitado, só quando a ficha está pedindo um apelido."""
  if self.net and self.net.secret:self.net.secret.type(text)
  elif self.net and self.net.realm.panel is not None:self.net.realm.type(text)
  elif self.net and self.net.chat.typing:self.net.chat.type(text)
  elif self.summary is not None:summary.type_text(self,text)
 def keydown(self,k):
  if self.tale and not (self.net and (self.net.ties.deal or self.net.secret)):tale.key(self,k);return
  if self.birth:nursery.birth_key(self,k);return
  if self.evolution:evolve.key(self,k);return
  if self.trophy:trophy.key(self,k);return
  if self.crib and not (self.net and (self.net.ties.deal or self.net.secret)):nursery.key(self,k);return
  if self.net and self.net.ties.deal:trade.key(self,k);return
  if self.net and self.net.secret:self.net.secret.key(self,k);return
  if self.net and self.net.realm.panel is not None:realm.key(self,k);return
  if self.net and self.net.ties.panel is not None:people.key(self,k);return
  if k==p.K_F9 and not (self.legacy or self.window() or self.attempt or self.area or self.room or self.duel):career_ui.show(self);return
  if k==p.K_F10 and not (self.legacy or self.window() or self.attempt or self.area or self.room or self.duel):
   from vale.ui import portal as portal_ui
   portal_ui.show(self);return
  if k==p.K_F7 and self.net and not self.window() and not self.attempt:realm.show(self);return
  if self.portal is not None:
   from vale.ui import portal as portal_ui
   portal_ui.key(self,k);return
  if self.camp.active and self.camp.kitchen_open:
   from vale.gameplay import camp as camp_mod
   if camp_mod.handle_key(self,k):return
  if self.ranch.open:
   self.ranch.key(self,k);return
  if self.wardrobe is not None:self.wardrobe.key(k);self.fitting();return
  if self.summary is not None:summary.key(self,k);return
  if k==p.K_o and self.talk():return
  if k==p.K_r and self.net and not self.window() and not self.attempt:people.show(self);return
  if self.room and self.shop is None:pallet.room_key(self,k);return
  if self.shop is not None:
   self.shop.key(k)
   if self.shop.closed:self.shop=None
   return
  if self.board:jobs.key(self,k);return
  if self.atlas is not None:atlas.key(self,k);return
  if self.goals is not None:goals.key(self,k);return
  if self.career is not None:career_ui.key(self,k);return
  if self.trial:gym_ui.key(self,k);return
  if self.duel and self.duel.phase=='intro':return
  if self.options is not None:
   self.options.key(k)
   if self.options.closed:self.options=None
   return
  if self.paused and ux.pause_key(self,k):return
  if k==p.K_BACKSPACE and not self.paused and tutorial.skip(self):return
  if self.dex is not None:ux.dex_key(self,k);return
  if self.versus and self.versus.blocks(self,k):return
  if self.duel and k==p.K_x:self.msg('Termine o desafio antes de explorar.');return
  if self.duel and k in (p.K_l,p.K_m,p.K_k):return
  if self.field.key(k):return
  if k==p.K_TAB and not self.area and not self.paused and not self.attempt and not self.swapping and self.growing is None:
   self.hidden=self.bag=False
   ux.dex_select(self,tuple(ux.DEX).index(self.progress.form));return
  if self.area:self.action(k);return
  if k in KEYS:self.cast(KEYS.index(k))
  else:self.action(k)
 def cast(self,index):
  if self.field.busy:return
  if self.area or self.care is not None or self.swapping or self.paused or self.attempt or self.growing is not None or self.caught or not self.life or not self.hp:return
  if not 0<=index<len(self.book):return
  if self.versus and self.versus.phase!='fight':return
  skill=self.book[index];move=skill.move
  if self.progress.level<skill.level:
   self.msg(f'{skill.name}   •   Nível {skill.level}');return
  if not flow.on(self) and not flow.ready(self):return
  held=instinct.helpless(self)
  if held:
   self.msg(f'{self.progress.form.capitalize()} não consegue agir   •   {held.expires-self.t:.1f} s');return
  if self.ready_in(skill)>0:
   self.msg(f'{skill.name}   •   {self.ready_in(skill):.1f} s');return
  if self.synchro.active:
   if self.pet.distance_to(self.foe)>skill.reach or not self.hp:
    self.synchro.pick_aimed_target(self,max_range=max(skill.reach,260))
   if self.pet.distance_to(self.foe)>skill.reach:
    self.msg(f'Chegue mais perto   •   Alcance {skill.reach}');return
  elif self.pet.distance_to(self.foe)>skill.reach or self.pos.distance_to(self.foe)>405:
   self.msg(f'Chegue mais perto   •   Alcance {skill.reach}');return
  if not flow.ready(self):flow.wait(self,index);return
  self.book_mode=True
  flow.push(self)
  self.cast_move=move
  self.cooldowns[self.progress.key,move]=self.t+skill.cooldown*self.tempo
  if self.tactical and self.statuses.has('pet','confusion',self.t) and self.roll.random()<.25:
   self.life=max(1,self.life-6);self.cast_move=None
   self.popup(self.pet-V(0,self.companion.rig.tag+10),'CONFUSO! -6','ffe070',17,1.);return
  self.start_move(move,3 if move==WAVE else 0)
 def popup(self,pos,txt,color='ffffff',size=19,duration=0.95):
  from vale.gameplay.tactics import CombatPopup,float_text
  float_text(self.popups,CombatPopup(V(pos),str(txt),color,self.t,duration,size))
 def dodge(self):
  if self.synchro.active:
   return self.synchro.dash(self,self.wish if self.wish.length_squared()>1e-4 else None)
  if self.exposed and not (self.area or self.room or self.care is not None or self.paused or self.attempt or self.growing is not None):return peril.roll(self)
  if self.area or self.care is not None or self.swapping or self.paused or self.attempt or self.growing is not None or self.life<=0 or self.whiteout_age is not None or instinct.helpless(self):return False
  if self.t<self.dodge_ready:
   self.msg(f'Esquiva em {self.dodge_ready-self.t:.1f} s');return False
  ahead=[tg for tg in mob.warnings(self) if tg.impact>=self.t]
  if ahead:
   tg=next((q for q in ahead if not q.outside(self.pet)),ahead[0])
   away=tg.escape(self.pet) if hasattr(tg,'escape') else self.pet-tg.center if not hasattr(tg,'end') else (tg.end-tg.start_point).rotate(90)
   if away.length()<1:away=(self.pet-self.foe).rotate(90) if self.pet!=self.foe else V(-1,0)
  else:
   away=(self.pet-self.foe).rotate(90) if self.pet!=self.foe else V(-1,0)
  dir_v=away.normalize() if away.length()>1e-4 else V(-1,0)
  start=self.pet.copy()
  step_len=115.0
  # Try primary escape vector and angled fallbacks so dodge stays on walkable ground
  best_dir=dir_v
  for ang in (0,45,-45,90,-90,135,-135,180):
   cand=dir_v.rotate(ang)
   if walkable(start+cand*40):
    best_dir=cand;break
  for _ in range(23):
   nxt=self.pet+best_dir*(step_len/23)
   if walkable(nxt):self.pet=nxt
   else:break
  self.dodge_trail=[(start.lerp(self.pet,k/4),self.t+0.38) for k in range(4)]
  self.dodge_invuln=self.t+0.34
  self.dodge_ready=self.t+rules.SLIP*self.tempo
  if self.versus:self.net.link.send(dict(t='dodge'))
  self.goal=None
  self.companion.look(best_dir)
  self.audio('bubbles')
  return True
 @property
 def body_form(self):
  """Forma em cena: a Mega enquanto dura, ou a espécie."""
  return self.mega.form if self.mega and self.mega.uid==self.progress.key else self.progress.form
 def _tactical_stats(self,is_player=True):
  from vale.gameplay.pokemon import PokemonInstance,default_ivs
  sp_name,sp_lv,_,_,sp_shiny,sp_traits=self.target_info()
  if is_player:
   inst=self.progress.instance()
   return self.body_form,self.progress.level,inst.stat_block(self.progress.level,self.body_form)
  tmp=PokemonInstance('_wild',sp_name if sp_name in ('squirtle','stantler') else 'squirtle',0,sp_traits.get('ivs',default_ivs(15)),sp_traits.get('nature','Dócil'),sp_shiny)
  return sp_name,sp_lv,tmp.stat_block(sp_lv,sp_name)
 def down(self):
  """Selvagem ou Pokémon de líder derrotado: guarda a queda e encerra o encontro."""
  if not self.legacy:
   name,lv,_,_,shiny,_=self.target_info()
   is_boss=bool(self.spawns.selected is not None and (getattr(self.spawns.selected,'is_boss',False) or getattr(self.spawns.selected,'titan',False)))
   self.duo.charge(self,20.0 if is_boss else 6.0)
   if is_boss:
    from vale.gameplay import camp as camp_mod
    camp_mod.record_memory(self,'boss_wins',1)
   self.journal.add(f"{name.capitalize()}{' Shiny' if shiny else ''} Nv. {lv} derrotado",'fall')
   im,_=self.wild.pose(self.t,shock=.6)
   if shiny:
    from vale.engine.shiny import recolor_shiny
    im=recolor_shiny(im,name)
   self.fallen.append(Fallen(im,self.wild.rig.anchor,self.wild,self.foe.copy(),1 if self.foe.x>=self.pet.x else -1,self.t,bool(self.duel)))
   if not self.lensed:self.rebound=(lunge(self,self.t-self.hit),self.t)
   self.audio('faint')
   if bodies.on(self) and not self.duel and not self.herd.selected and not getattr(self.spawns.selected,'titan',False):
    state=self.statuses.get('foe',self.t);kind=state.kind if state else None
    if not self.judged:bodies.lay(self,self.fallen[-1],kind=kind)
    elif self.net.hunt.body:key,mine,kind=self.net.hunt.body;bodies.lay(self,self.fallen[-1],key,mine,kind=kind)
  self.statuses.clear('foe');self.telegraphs.clear()
  if self.lensed:
   self.spawns.bury(self,self.spawns.selected);return
  spot,hit=self.foe.copy(),self.hit
  if self.spawns.selected is not None:self.spawns.release(self,mark_defeated=True)
  elif not self.legacy:self.spawns.defer_primary(self)
  if self.tactical and mob.follow(self):
   # O resto do grupo continua a luta e o golpe em área termina de aparecer.
   self.hit=hit;self.impact_position=spot
 @property
 def versus(self):
  """Duelo com outro jogador (net/versus.py), ou None."""
  return self.duel if self.duel and self.duel.live else None
 def wound(self,amount,by):
  """Dano do golpe `by` no alvo do momento. No mundo online o servidor calcula o dano e confirma a queda depois."""
  if self.versus:return
  if not self.net or not self.net.hunt.hit(self,amount,by):self.hp=max(0,self.hp-amount)
 @property
 def judged(self):
  """O alvo do momento é de todos: números e efeitos vêm do servidor."""
  return bool(self.versus or self.net and self.net.hunt.target(self))
 def mend(self,amount):
  """O alvo do momento recupera vida."""
  gain=min(self.target_max_hp-self.hp,amount)
  self.hp+=gain
  if self.net:self.net.hunt.mend(self,gain)
  return gain
 def inflict(self,kind,duration=None,by=None):
  """Efeito de status do golpe `by` no alvo do momento."""
  effect=self.statuses.apply('foe',kind,self.t,duration)
  if self.net:self.net.hunt.inflict(self,effect,by)
  return effect
 def take_hit(self):
  """O golpe do selvagem alcança o parceiro."""
  if self.exposed:peril.hurt(self);return
  was_alive=self.life>0
  if instinct.land(self) and self.effects:self.hitstop=0.04
  from vale.gameplay import camp as camp_mod
  inst=self.progress.instance()
  if was_alive and self.life==0 and camp_mod.has_trait(inst,'unyielding') and self.roll.random()<0.15:
   self.life=1
   self.popup(self.pet+V(0,-self.companion.rig.tag-28),'INABALÁVEL! 1 HP','ff9457',20,1.35)
   self.audio('won')
   return
  if self.life>0 and self.life<=max(1,round(self.progress.max_hp*0.22)):
   camp_mod.record_memory(self,'close_calls',1)
  if self.life==0:peril.begin(self)
 def roll_damage(self,move):
  """Dano do golpe do parceiro contra o alvo do momento."""
  from vale.gameplay.tactics import compute_damage,move_category
  from vale.gameplay import camp as camp_mod
  af,al,ast=self._tactical_stats(True)
  df,dl,dst=self._tactical_stats(False)
  burned=self.statuses.has('pet','burn',self.t)
  has_st=bool(self.statuses.get('pet',self.t))
  torrent=(move.element=='water' and self.life*3<=self.progress.max_hp)
  intimidate=(df=='stantler' and move_category(move)=='physical')
  vuln=1.5 if (self.dz and self.dz.boss_spawn is self.spawns.selected and self.t<self.dz.vulnerable_until) else 1.0
  inst=self.progress.instance()
  from vale.gameplay import anomalies
  an=anomalies.get_anomaly(getattr(inst,'variant',None))
  an_mult=an.dmg_mult if (an is not None and move.element in an.types) else 1.0
  is_boss=bool(self.spawns.selected is not None and (getattr(self.spawns.selected,'is_boss',False) or getattr(self.spawns.selected,'titan',False)))
  mem_mult=(1.10 if is_boss and camp_mod.has_trait(inst,'boss_slayer') else 1.0)*(1.08 if move.element!='normal' and camp_mod.has_trait(inst,'elem_master') else 1.0)
  meal_mult=self.camp.dmg_mult(self.t)
  return compute_damage(
   move.power,move.element,move_category(move),af,al,ast,df,dst,
   weather_rain=0 if east.roofed(self.pos) else self.weather.rain,torrent=torrent,intimidate=intimidate,
   attacker_burned=burned,rng=self.roll,defender_level=dl,held=gear.both(inst),
   boost=career.power(self.progress.journal,move.element)*vuln*mem_mult*meal_mult*an_mult,
   attacker_hp_ratio=self.life/max(1,self.progress.max_hp),
   defender_hp_ratio=self.hp/max(1,self.target_max_hp),
   attacker_status=has_st,
  )
 def show_hit(self,res,move,sure=False):
  """Número, rótulos e efeito de status de um golpe que acertou o alvo do momento. `sure` é a resposta do servidor."""
  if self.judged and not sure:return
  from vale.gameplay.tactics import effectiveness_label,move_status_chance,STATUS_META
  strong=res.effectiveness>=1.5
  p_col='ffe259' if res.crit else '7aff92' if strong else '9fb6c8' if res.effectiveness<1 else '78eeff'
  size=36 if res.crit else 30 if strong else 18 if res.effectiveness<1 else 22
  self.popup(self.foe+V(44 if size>=30 else 38,-self.wild.rig.tag+10),str(res.amount),p_col,size,1. if size>=30 else .8)
  if res.crit and not self.lensed:
   self.popup(self.foe+V(0,-self.wild.rig.tag-52),'CRÍTICO!','ffe259',22,1.15)
  eff_lbl=effectiveness_label(res.effectiveness)
  if eff_lbl and not self.lensed:
   self.popup(self.foe+V(0,-self.wild.rig.tag-(76 if res.crit else 52)),eff_lbl[0],eff_lbl[1],19 if strong else 15,1.15)
  if res.crit or res.effectiveness>=1.5 or res.amount>=30:
   self.hitstop=0.055 if self.effects else 0.0
  self.foe_struck=self.t
  if self.effects and res.amount>0:
   from vale.engine import juice
   juice.on_impact(self,self.foe,move.element,power=move.power,crit=res.crit,strong=strong)
  if not sure and self.tactical and res.amount>0:
   self.duo.charge(self,9.0)
   from vale.gameplay import synergy
   rx=synergy.evaluate(self,move.element,res.amount,target_key='foe',target_pos=self.foe,target_spawn=self.spawns.selected,move_power=move.power)
   if rx is not None:
    self.duo.charge(self,14.0)
    from vale.gameplay import camp as camp_mod
    camp_mod.record_memory(self,'reactions',1)
    if self.hp>0:
     self.hp=max(0,self.hp-rx.bonus_dmg)
     if self.spawns.selected is not None:self.spawns.selected.hp=self.hp
    self.popup(self.foe+V(0,-self.wild.rig.tag-96),f'{rx.label} +{rx.bonus_dmg}',rx.color,21,1.35)
    self.audio('won' if rx.kind in ('shatter','toxic') else 'lock')
  st_info=None if sure else move_status_chance(move.name)
  if st_info and self.hp>0 and self.roll.random()<st_info[1]:
   eff=self.inflict(st_info[0],by=move)
   self.popup(self.foe+V(-38,-self.wild.rig.tag+10),STATUS_META[eff.kind][0],eff.color,15,1.1)
 def foe_strike(self):
  """Resolve o golpe do selvagem no instante do impacto."""
  self.counter=False
  foe_frozen=self.statuses.has('foe','freeze',self.t);foe_stunned=self.statuses.has('foe','stun',self.t)
  tg=instinct.mark_of(self)
  if tg:tg.resolved=True
  if foe_frozen or foe_stunned:
   self.popup(self.foe+V(0,-self.wild.rig.tag-52),'CONGELADO!' if foe_frozen else 'ATORDOADO!','78ecff' if foe_frozen else 'ffd95e',17,0.95)
  elif self.field.consume_blind():pass
  elif self.statuses.has('foe','confusion',self.t) and self.roll.random()<0.30:
   target=contracts.encounter(self)
   self.wound(10,'confusion_hit')
   self.popup(self.foe+V(0,-self.wild.rig.tag-52),'CONFUSO! -10','ffe070',17,1.0)
   if self.hp==0:
    self.down()
    contracts.victory(self,target)
  elif self.foe_move.name in instinct.SELF_MOVES:instinct.brace(self)
  elif self.t<self.dodge_invuln or (self.statuses.has("foe","paralysis",self.t) and self.roll.random()<.4) or (tg is not None and tg.outside(self.prey)):
   if not (self.t<self.dodge_invuln and self.synchro.on_perfect_dodge(self)):
    self.popup(self.pos-V(0,self.hero.rig.tag+34) if self.exposed else self.pet+V(0,-self.companion.rig.tag-52),'ESQUIVOU!','66f6ff',19,0.95)
    self.audio('clinic2')
  else:
   self.take_hit()
 def status_move(self):
  name=self.move.name
  status={'Poison Powder':'poison','Toxic Aura':'poison','Thunder Wave':'paralysis',
          'Sing':'sleep','Sleep Powder':'sleep','Hypnosis':'sleep','Psychokinesis Aura':'confusion'}
  if name in status:
   effect=self.inflict(status[name],by=self.move)
   self.popup(self.foe-V(0,self.wild.rig.tag),effect.label,effect.color)
   if effect.kind=='sleep':
    self.asleep=self.wild;self.sleep_until=self.t+3.5
    self.counter=False;self.pulse=-10;self.telegraphs.clear();self.foe_blows=[]
  elif name in ('Harden','Barrier'):
   self.guard_until=self.t+4
  elif name=='Soft-Boiled':
   self.life=min(self.progress.max_hp,self.life+round(.5*self.progress.max_hp))
  elif name=='Teleport':
   self.dodge_invuln=self.t+2.5
  elif name=='Transform':
   self.copy_form=self.target_info()[0];self.copy_until=self.t+15
  elif name in ('String Shot','Sand Attack'):
   self.next=max(self.next,self.t)+2
  self.msg(name)
 def start_move(self,move,index):
  self.status_due=bool(move.vfx and move.power==0)
  if not self.active:self.next=self.t+(1.2 if flow.on(self) else 2.5)
  self.impact_position=None
  self.active=True;self.attack=index;self.hit=self.cast_at=self.t
  self.mark,self.where=self.spawns.selected,self.foe.copy()
  if move==WAVE:self.wave_center=self.foe.copy();self.last_hits=0
  if self.effects and move.power>0:
   from vale.engine import juice
   juice.on_cast(self,self.pet,move.element)
  if not self.versus:self.audio(move.sound)
  if self.net:self.net.hunt.use(self,move,self.foe)
  if self.versus:self.versus.cast(self,move);return
  if self.status_due:
   self.pending=self.damage=0;self.last_result=None
  elif move==HEAL:
   self.life=min(self.progress.max_hp,self.life-move.power)
   self.last_result=None
   if self.tactical:self.popup(self.pet+V(0,-72),f'+{-move.power} HP','78ffaa',18)
  elif self.tactical:
   res=self.roll_damage(move)
   self.pending=res.amount
   self.damage=res.amount
   self.last_result=res
  else:
   self.pending=move.power if east.roofed(self.pos) else self.weather.damage(move)
   if move.element=='water' and self.life*3<=self.progress.max_hp:self.pending=round(self.pending*1.5)
   self.damage=self.pending
   self.last_result=None
 def resolve(self):
  """O golpe do parceiro que está nos campos de Game chega ao alvo, se já é a hora."""
  if not (self.active and self.hp and self.standing and not self.caught) or self.t-self.hit<self.move.impact:return
  straight=not flow.on(self) or self.mark is self.spawns.selected     # falso se o jogador já trocou de alvo
  if self.status_due:
   self.status_due=False
   if self.move.name in instinct.INFLICTS:mob.afflict(self,self.move)
   if straight or self.move.name not in instinct.INFLICTS:self.status_move()
  if not self.pending:return
  group=mob.victims(self,self.move)
  if not straight and self.mark is not None and self.mark.alive and self.mark not in group:group.append(self.mark)
  if self.attack==0 and self.move.element=="water":self.wet.append((V(mob.center(self)),self.t))
  target=contracts.encounter(self)
  defeated=0
  self.tally=[];others=0
  for sp in group:others+=mob.strike(self,sp,self.move)
  if self.move.name=='Absorb':
   self.life=min(self.progress.max_hp,self.life+min(self.hp,self.pending)//2)
  if self.herd.selected:
   alive=sum(m.hp>0 for m in self.herd.members)
   self.impact_position=self.foe.copy()
   self.herd.resolve(self)
   defeated=alive-sum(m.hp>0 for m in self.herd.members)
  elif straight and (self.attack!=3 or inside_wave(self.foe,self.wave_center)) or not straight and self.hp and mob.covers(self,self.move,self.foe,12):
   if self.tactical:
    self.pending=instinct.soften(self,self.pending)
    if self.last_result:self.last_result=replace(self.last_result,amount=self.pending)
   self.wound(self.pending,self.move);self.last_hits=1
   defeated=int(self.hp==0)
   if self.tactical and self.last_result is not None:self.show_hit(self.last_result,self.move)
   if self.spawns.selected is not None:
    self.spawns.selected.hp=self.hp
    if self.hp==0:
     self.down()
   elif self.hp==0 and not self.legacy:self.down()
  if defeated:contracts.victory(self,target,defeated)
  gained,self.tally=sum(self.tally),None
  if gained:self.earn(gained)
  if others+defeated>1 and not self.herd.selected:self.popup(self.pet-V(0,self.companion.rig.tag+44),f'{others+defeated} DERROTADOS!','ffe259',26,1.5)
  self.pending=0
  if self.attack==3:
   self.wet.append((self.wave_center.copy(),self.t))
   self.msg(f'{self.move.name}  •  {self.last_hits} '+('alvo atingido' if self.last_hits==1 else 'alvos atingidos'))
 def earn(self,amount):
  if self.tally is not None:self.tally.append(amount);return
  if self.versus:self.versus.owed+=amount;return
  if not self.legacy:
   before=self.progress.journal.level
   self.progress.journal.xp+=amount
   career.grow(self,before)
  before=rise.snapshot(self)
  known={s.name for s in self.book if self.progress.level>=s.level}
  from vale.gameplay import camp as camp_mod
  bond_xp=1.10 if camp_mod.has_trait(self.progress.instance(),'valley_bond') else 1.0
  amount=round(amount*gear.of(gear.both(self.progress.instance()),'xp')*self.camp.xp_mult(self.t)*bond_xp)
  old,self.old_level,skills,old_hp=self.progress.gain(amount)
  self.learned=[MOVES[i].name for i in sorted(self.progress.skills-skills)]
  if self.book_mode:self.learned=[s.name for s in self.book if self.progress.level>=s.level and s.name not in known]
  self.reward=self.t;self.award=amount
  self.journal.add(f'+{amount} XP para {self.progress.name()}','up')
  if self.progress.level>self.old_level:self.journal.add(f'{self.progress.name()} chegou ao nível {self.progress.level}','up')
  self.evolving=old!=self.progress.form
  up=self.progress.level>self.old_level
  if up:self.life+=self.progress.max_hp-old_hp
  if self.tactical and not self.legacy:
   if up:rise.celebrate(self,before)
   else:self.audio('xp')
   return
  self.audio('xp')
  if up:self.growing=-.95

 def grow(self,dt):
  age=self.growing
  self.growing+=dt
  if age<0<=self.growing:
   self.audio('evolve')
   self.companion.walking=False
   self.companion.facing=2
  if self.growing>=0:self.companion.react(dt,True)
  if age<2.2<=self.growing and self.evolving:
   self.companion=Motion(RIGS[self.progress.form],2,seed=23)
  if self.growing>=4.3:self.growing=None

 def use_stone(self,stone_id):
  if self.area or self.care is not None or self.swapping or self.paused or self.attempt or self.growing is not None or self.whiteout_age is not None:
   return False
  before=rise.snapshot(self)
  ok,info,new_form=self.progress.evolve_with_stone(stone_id)
  if not ok:
   self.msg(info);self.audio('dismiss');return False
  self.bag=False
  self.old_level=self.progress.level
  self.award=0
  self.learned=[]
  self.evolving=True
  if self.tactical and not self.legacy:
   self.life=min(self.progress.max_hp,self.life+max(0,self.progress.max_hp-before['stats']['hp']))
   rise.await_scene(self,before)
   return True
  self.growing=0.0
  self.companion.walking=False
  self.companion.facing=2
  self.audio('evolve')
  self.msg(f'{info.capitalize()} evoluiu para {new_form.capitalize()}!')
  return True

 def _cam_target(self):
  anchor=self.pet if self.synchro.active else self.pos
  if vale.here(anchor):
   lean=V()
   if self.near and self.tactical and not self.duel and not self.caught and self.hp and (self.active or self.target_locked):
    # Kaio, parceiro e alvo cabem juntos na tela.
    d=self.foe-anchor
    if d.length()<520:lean=V(max(-170,min(170,d.x*.42)),max(-140,min(140,d.y*.42)))
   elif self.synchro.active:
    lean=self.synchro.aim_dir(self)*34
   elif self.tactical and not self.duel and (spot:=bodies.watched(self)):
    lean=V(max(-170,min(170,spot.x)),max(-120,min(120,spot.y)))
   view=vale.camera(anchor,*self.view,lean)
   if self.duel and not self.duel.gym:
    if self.duel.spots:view.x+=max(-170,min(170,(self.duel.spots[0].x-anchor.x)*.5))
   elif self.duel:view.y=max(vale.point(0,-32.5).y,view.y+max(-72,min(55,(self.foe.y-anchor.y)*.4)) if self.active else view.y-72)
   return view
  x=max(sectors.LAYERS["surface"]["origin"][0] if anchor.y<0 or anchor.x<0 else 0,min(east.ORIGIN.x+1536-W,anchor.x-W/2))
  limit=sectors.LAYERS["surface"]["origin"][1] if -2850 < anchor.x < 10 else -923
  y=max(limit,min(1024-H,anchor.y-H/2-98*fade(-anchor.y,150,480)))
  if anchor.y < -1900:y=max(limit,y-98*fade(-anchor.y,1900,2470)+165*fade(-anchor.y,3350,4100)-139*fade(-anchor.y,7660,8080)-67*fade(-anchor.y,8220,8650))
  if anchor.x < -3000:y=max(-923,y-173*fade(-anchor.x,3000,3900))
  if self.pos.y<260 and self.pos.x<1450:x=min(x,1461-W)
  if x>1461-W:y=max(0,y)
  if self.area:
   return V(village.HALL.x,max(village.HALL.y,self.pos.y-428))
  x+=(village.HALL.x-x)*fade(self.pos.distance_to(clinic.DOOR),150,44)
  dist=east.approach(self.pos)
  if dist<440:
   x+=(east.CAVE.x-x)*fade(dist,440,130)
   if east.inside(self.pos):y=max(east.CAVE.y,(self.pos.y-east.LIP)*1.34)
  return V(round(x),round(y))
 @property
 def cam(self):
  if self._shot is not None:return self._shot.copy()
  base=self._cam_pos if self.tactical else self._cam_target()
  return camera(self)+V(round(base.x),round(base.y))
 def click(self,q,button):
  if self.net:
   ties=self.net.ties
   if ties.deal:
    if button in (1,3):trade.click(self,q,button)
    return
   if self.net.secret:
    if button==1:self.net.secret.click(self,q)
    return
   if self.net.realm.panel is not None:
    if button==1:realm.click(self,q)
    return
   if ties.panel is not None:
    if button==1:people.click(self,q)
    return
   if button==1 and people.prompt_click(self,q):return
   if button==1 and self.versus and not self.window() and versus_ui.click(self,q):return
   if button==1 and not self.hidden and not self.room and not self.window() and any(r.collidepoint(q) for _,r in people.rects(self)):people.show(self);return
  if self.wardrobe is not None:
   if button==1:self.wardrobe.click(q);self.fitting()
   return
  if self.portal is not None:
   from vale.ui import portal as portal_ui
   if button==1:portal_ui.click(self,q)
   return
  if self.ranch.open:
   self.ranch.click(self,q,button);return
  if self.summary is not None:
   if button==1:summary.click(self,q)
   return
  if self.tale:
   if button==1:tale.click(self,q)
   return
  if self.birth:
   if button==1:nursery.birth_click(self,q)
   return
  if self.evolution:
   if button==1:evolve.click(self,q)
   return
  if self.trophy:
   if button==1:trophy.click(self,q)
   return
  if self.crib:
   if button==1:nursery.click(self,q)
   return
  if self.room and self.menu=="depot":village.click(self,q,button);return
  if self.room and self.shop is None:return
  if self.shop is not None:
   self.shop.click(q,button)
   if self.shop.closed:self.shop=None
   return
  if self.board:jobs.click(self,q,button);return
  if self.atlas is not None:
   if button==1:atlas.click(self,q)
   return
  if self.goals is not None:
   if button==1:goals.click(self,q)
   return
  if self.career is not None:
   if button==1:career_ui.click(self,q)
   return
  if self.trial:gym_ui.click(self,q,button);return
  if self.duel and self.duel.phase=='intro':return
  if button==1 and self.options is None and tutor_ui.click(self,q):return
  if self.options is not None:
   if button==1:
    self.options.click(q)
    if self.options.closed:self.options=None
   return
  if self.dex is not None:
   if button==1:ux.dex_click(self,q)
   return
  if self.paused:
   if button==1:ux.pause_click(self,q)
   return
  if not self.area and self.field.click(q,button):return
  if self.area:village.click(self,q,button);return
  visible=self.book_mode and not self.hidden
  if visible and not self.bag and ux.COMPASS.collidepoint(q):
   if button==1 and vale.here(self.pos) and self.tactical and not self.active:self.keydown(p.K_m)
   return
  if visible and not self.bag and not self.legacy and button in (1,3):
   from vale.gameplay import synchro as syn_mod, duo as duo_mod, stealth as stealth_mod, camp as camp_mod, ranch as ranch_mod
   if camp_mod.handle_click(self,q,button):return
   if button==1 and ranch_mod.hud_button_rect(self).collidepoint(q):self.ranch.toggle(self);return
   if button==1 and syn_mod.button_rect(ux.places(self)).collidepoint(q):self.synchro.toggle(self);return
   if button==1 and duo_mod.panel_rect(self).collidepoint(q):self.duo.trigger(self);return
   srects=stealth_mod.hud_rects(self)
   if button==1 and srects['stealth'].collidepoint(q):self.stealth.toggle_crouch(self);return
   if srects['tool'].collidepoint(q):
    if button==3:self.stealth.cycle_tool(self)
    else:self.stealth.use_tool(self)
    return
   if button==1 and srects['track'].collidepoint(q):self.stealth.start_tracking(self);return
  if visible and (self.active or self.target_locked) and self.tactical and not self.bag and button==1:
   if ux.dodge_rect(ux.places(self)).collidepoint(q):self.action(p.K_SPACE);return
   if ux.auto_rect(ux.places(self)).collidepoint(q):self.action(p.K_v);return
  if visible and not self.bag and button==1:
   if ux.battle_button(self).collidepoint(q):self.action(p.K_b);return
   for r,entry in ux.battle_rows(self):
    if r.collidepoint(q):self.spawns.lock(self,entry);return
  if self.area or self.care is not None or self.swapping or self.paused or self.attempt or self.growing is not None:return
  if visible:
   for key,r in ux.team_rects(self):
    if r.collidepoint(q):
     if button==3 or key==self.progress.key:summary.show(self,key)
     elif button==1:party.choose(self,key)
     return
  if self.bag and ux.BAG.collidepoint(q):
   if button==1:ux.bag_click(self,q)
   return
  if visible and not self.bag:
   if dock.click(self,q,button):return
   for name,*_ in ux.TRAY:
    if ux.tray_rect(name).collidepoint(q):
     if button!=1:return
     self.keydown(ux.TRAY_KEYS[name])
     return
  if visible and not self.bag and mega.stone(self) and ux.mega_rect(ux.places(self)).collidepoint(q):self.action(p.K_LCTRL);return
  if visible and not self.bag and ux.BAR_Y-4<=q.y<656 and ux.move_rect(-1,ux.places(self)).x<=q.x<ux.action_rect(2,ux.places(self)).right:
   if button!=1:return
   n=ux.places(self)
   if ux.move_rect(-1,n).collidepoint(q):self.action(p.K_g);return
   for i in range(len(self.book)):
    if ux.move_rect(i,n).collidepoint(q):self.cast(i);return
   for i,k in enumerate((p.K_e,p.K_z,p.K_f)):
    if ux.action_rect(i,n).collidepoint(q):self.action(k);return
   return
  if not self.book_mode and button==1 and 382<=q.x<774 and 599<=q.y<643:
   self.action(hot[int((q.x-382)//49)]);return
  pt=self.cam+V(q)/self.zoom
  if button==1 and not self.active and (peer:=people.pick(self,pt)):people.show(self,peer.id);return
  if button==1 and self.fishing.phase=='bite':
   self.fishing.reel(self);return
  if button==1 and self.loot:
   from vale.gameplay.economy import collect_loot
   for drop in self.loot:
    if not drop.collected and pt.distance_to(drop.pos-V(0,10))<34:
     collect_loot(self,drop);return
  if button==1 and east.spot(self) and pt.distance_to(east.CAVE+east.CHEST)<48:east.interact(self);return
  if self.synchro.active:
   if button==3:
    self.synchro.dash(self,pt-self.pet);return
   if button==1:
    if bodies.on(self) and not self.duel and (found:=bodies.pick(self,pt)):bodies.toss(self,found);return
    self.synchro.use_cursor_aim=True
    self.synchro.fire_basic(self);return
  if button==3:
   if bodies.on(self) and self.spawns.command(self,pt):return
   if walkable(pt) and pt.distance_to(self.pos)<335:self.send(pt)
   else:self.msg('Escolha um local livre mais próximo.')
  elif button==1 and self.herd.challenge(self,pt):return
  elif button==1 and self.spawns.challenge(self,pt):return
  elif button==1 and bodies.on(self) and not self.duel and (found:=bodies.pick(self,pt)):bodies.toss(self,found)
  elif button==1 and self.wild.rig.contains(self.foe,pt):self.default_attack()
 def send(self,pt):
  """Ordem ao parceiro: vá até este ponto e fique nele, atacando de lá."""
  if not self.life:self.msg('Seu parceiro não pode lutar agora.');return
  self.goal=V(pt);self.posted=False;self.charge=None
  self.audio('tick')
 def order(self):
  """Uma tecla para as duas ordens: fique aqui, ou volte a me seguir."""
  if not bodies.on(self) or not self.life:self.goal=None;return
  self.charge=None
  if self.goal is None:self.goal=self.pet.copy();self.posted=True;self.msg(f'{self.progress.name()}, fique aí!')
  else:self.goal=None;self.msg(f'{self.progress.name()}, volte!')
  self.audio('tick')
 def support(self):
  if self.versus:self.versus.blocks(self,p.K_g);return
  if self.caught or not self.life or not self.hp or self.t<self.support_ready or not flow.ready(self):return
  if self.progress.form=='stantler':
   if self.pet.distance_to(self.foe)>300 or self.pos.distance_to(self.foe)>405:
    self.msg('Chegue mais perto');return
   self.asleep=self.wild
   self.sleep_until=self.t+3.5
   if self.net:self.net.hunt.use(self,'support',self.foe)
   if self.tactical:self.inflict('sleep',3.5,'support')
   self.counter=False;self.pulse=-10
   if self.herd.selected:
    self.herd.selected.casting=False;self.herd.selected.cast=-10
   if not self.active:self.next=self.sleep_until+.6
   self.active=True
   self.support_ready=self.t+14
   self.audio('hypnosis');self.msg('Hipnose   •   3,5 s')
  elif self.progress.form=='bulbasaur':
   amount=min(self.progress.max_hp-self.life,round(self.progress.max_hp*.30))
   if amount<=0:self.msg('Vida cheia');return
   self.life+=amount;self.support_ready=self.t+30
   self.audio('heal');self.msg(f'Synthesis   •   +{amount} de vida')
  elif self.progress.form not in ("squirtle","wartortle","blastoise"):
   self.guard_until=self.t+4;self.support_ready=self.t+20
   self.audio("tick");self.msg("Protect   •   Dano reduzido por 4 s")
  else:
   if self.net:self.net.hunt.use(self,'support',self.pet)
   self.weather.transition('Chuva',1.25)
   self.support_ready=self.t+45
   self.audio('dance');self.msg('Rain Dance   •   Água +25%')
  self.utility_at=self.t
 def sleeping(self,actor):
  return self.t<self.sleep_until and self.asleep is actor
 def default_attack(self):
  if self.book_mode or self.progress.form=='stantler':
   index=2 if self.progress.form=='stantler' else 1
   if index>=len(self.book) or not self.book[index].move.power:
    index=next((i for i,s in enumerate(self.book) if s.move.power and self.progress.level>=s.level),0)
   self.cast(index if self.progress.level>=self.book[index].level else 0)
  else:self.action(p.K_1)
 def msg(self,s):
  self.journal.tell(s)
  self.note=s;self.expire=self.t+(4 if len(s)>42 else 1.6)
 def action(self,k):
  if self.versus and not self.paused and self.versus.blocks(self,k):return
  if self.field.busy and k not in (p.K_ESCAPE,p.K_h,p.K_F8):return
  if k==p.K_F8 and self.area:self.effects=not self.effects;self.settings.set('effects',self.effects);return
  if k==p.K_ESCAPE and self.fishing.active and not self.paused:self.fishing.cancel(self,'Linha recolhida.');self.audio('dismiss');return
  if k==p.K_ESCAPE and self.bag and not self.paused:self.bag=False;self.audio('dismiss');return
  if k==p.K_h and not self.area and not self.paused:self.hidden=not self.hidden;self.bag=False;return
  if self.area:
   if self.care is None or k==p.K_ESCAPE:village.control(self,k)
   return
  if self.care is not None and k!=p.K_ESCAPE:return
  if k==p.K_r and not self.tactical and not self.swapping and not self.paused and self.growing is None and (self.caught or not self.life or not self.hp):
   if p.mixer.get_init():p.mixer.stop();p.mixer.unpause()
   new_world=vale.here(self.pos)
   books=self.book_mode;effects=self.effects;hour=self.hour;weather=self.weather;tact=self.tactical;self.__init__(self.progress,legacy=self.legacy,tactical=tact,settings=self.settings);self.book_mode=books;self.weather=weather;self.effects=effects;self.hour=hour
   if new_world:vale.start(self)
   return
  if k==p.K_ESCAPE:
   self.paused=not self.paused
   if p.mixer.get_init() and not self.net:
    for channel in (4,*range(music.RESERVED,p.mixer.get_num_channels())):
     ch=p.mixer.Channel(channel)
     (ch.pause if self.paused else ch.unpause)()
   self.audio('open' if self.paused else 'dismiss')
   return
  if k==p.K_F8:
   self.effects=not self.effects;self.settings.set('effects',self.effects)
   self.msg('Tremor e efeitos de luz '+('ativados' if self.effects else 'desativados'))
   return
  if self.area or self.care is not None or self.swapping or self.paused or self.attempt or self.growing is not None or self.whiteout_age is not None:return
  if k==p.K_RETURN and pallet.interact(self):return
  if k==p.K_RETURN and east.spot(self):east.interact(self);return
  if k==p.K_RETURN and self.talk():return
  if k==p.K_o:self.msg('A conversa funciona no mundo online.');return
  if k==p.K_l and not self.legacy:
   if (self.active and self.hp and not self.caught) or flow.loaded(self) or self.counter or self.auto_shots or not self.life:
    self.msg('Saia do combate para consultar o mural.');return
   self.bag=False;self.board=True;self.audio('open');return
  if k==p.K_j and self.progress.starter and self.tactical:goals.show(self);return
  if k==p.K_j and self.progress.starter:self.msg(self.objective());return
  if k==p.K_y and not self.legacy:summary.show(self);return
  if k==p.K_c and vale.here(self.pos):
   self.msg(vale.directions(self));return
  if k==p.K_c:self.msg('Siga a rua de pedra para leste até o Centro.' if self.pos.x<0 else 'Atravesse a ponte ao norte e caminhe até a porta do Centro');return
  if k==p.K_k and not self.legacy:
   self.fishing.toggle(self);return
  if k==p.K_u and not self.legacy:
   _,info=self.progress.cycle_bait();self.audio('tick')
   self.msg(info);return
  if k==p.K_n and not self.legacy:
   if not self.active and not self.attempt and self.life:
    from vale.gameplay.boss import track_alpha
    track_alpha(self)
   else:
    self.msg('Saia do combate para rastrear um Alfa.')
   return
  if k==p.K_SPACE and self.fishing.phase=='bite':
   self.fishing.reel(self);return
  if k==p.K_SPACE and self.tactical:
   self.dodge();return
  if k==p.K_z and not self.legacy:
   from vale.gameplay import economy
   ok,info=economy.use_item(self,economy.POTION_IDX)
   if info:self.msg(info)
   if not ok:self.audio('dismiss')
   return
  if k==p.K_v and self.tactical:
   self.auto_attack=not self.auto_attack;self.settings.set('auto_attack',self.auto_attack)
   self.msg('Auto-ataque ligado' if self.auto_attack else 'Auto-ataque desligado');return
  if self.book_mode and k in party.KEYS_PARTY:
   i=party.KEYS_PARTY.index(k)
   team=party.roster(self)
   if i<len(team):party.choose(self,team[i])
   else:self.msg(f'Slot F{i+1} vazio   •   Capture mais Pokémon')
   return
  if k==p.K_b and not self.legacy:self.folded=not self.folded;self.settings.set('panel_battle',not self.folded);self.audio('dismiss' if self.folded else 'open');return
  if k==p.K_t and not self.legacy:
   self.spawns.cycle_target(self);return
  if self.book_mode and k==p.K_p:party.choose(self,quick=True);return
  if k==p.K_g:self.support();return
  if k==p.K_LCTRL:mega.start(self);return
  if k in (p.K_LALT,p.K_F11) and not self.legacy:self.synchro.toggle(self);return
  if k in (p.K_CAPSLOCK,p.K_F12) and not self.legacy:self.duo.trigger(self);return
  if k==p.K_RCTRL and not self.legacy:self.stealth.toggle_crouch(self);return
  if k==p.K_RSHIFT and not self.legacy:self.stealth.use_tool(self);return
  if k==p.K_SLASH and not self.legacy:self.stealth.start_tracking(self);return
  if k==p.K_SEMICOLON and not self.legacy:self.camp.toggle(self);return
  if k==p.K_QUOTE and not self.legacy:self.ranch.toggle(self);return
  if k==p.K_p:
   if self.active or self.herd.selected or not self.life or self.caught or not self.hp:
    self.msg('Troque de parceiro fora do combate')
    return
   self.progress.switch();self.cast_move=None;self.hit=-10
   self.companion=Motion(RIGS[self.progress.form],self.companion.facing,seed=23)
   self.life=self.progress.max_hp
   self.goal=None
   self.msg(f'{self.progress.form.capitalize()}   •   Nível {self.progress.level}')
   return
  if k==p.K_i:self.hidden=False;self.bag=not self.bag;self.audio('bag' if self.bag else 'dismiss');return
  if k==p.K_m and not self.legacy:
   if vale.here(self.pos):atlas.show(self)
   else:self.find_shop()
   return
  if k==p.K_q and not self.legacy:
   from vale.gameplay.capture import BALL_NAMES
   bid=self.progress.cycle_ball();self.audio('tick')
   self.msg(f'{BALL_NAMES[bid]} equipada ({self.progress.ball_count(bid)})');return
  if k==p.K_f:self.order();return
  if k==p.K_e and self.tactical and self.duel:self.msg('Não se captura o Pokémon de outro treinador.');return
  if k==p.K_e and not self.legacy and self.stealth.try_stealth_capture(self):return
  if k==p.K_e and bodies.on(self):
   if getattr(self.spawns.selected,'titan',False) and self.active:self.msg('Chefes do mundo não podem ser capturados')
   else:bodies.toss(self)
   return
  if self.caught or not self.hp or not self.life:return
  if k not in hot[:6] and not (self.book_mode and k in KEYS):return
  if k in KEYS and self.book_mode:self.cast(KEYS.index(k));return
  if k in hot[:5] and (self.book_mode or self.progress.form=="stantler"):self.cast(KEYS.index(k));return
  if k==p.K_5 and 4 not in self.progress.skills:
   self.msg('Pulso d’Água no nível 37');return
  if k==p.K_4 and not self.active and not self.herd.selected:
   choices=[m for m in self.herd.members if m.hp and m.pos.distance_to(self.pet)<=310 and m.pos.distance_to(self.pos)<=405]
   if choices and (len(choices)>1 or self.pet.distance_to(self.foe)>310):
    best=max(choices,key=lambda m:sum(inside_wave(n.pos,m.pos) for n in self.herd.members if n.hp))
    self.herd.challenge(self,best.pos-V(0,70),p.K_4)
    return
  if self.pet.distance_to(self.foe)>310 or self.pos.distance_to(self.foe)>405:self.msg('Chegue mais perto');return
  if k==p.K_e and self.duel:self.msg('Não se captura o Pokémon de outro treinador.');return
  if k==p.K_e:
   if getattr(self.spawns.selected,'titan',False):self.msg('Chefes do mundo não podem ser capturados');return
   sp_name,_,cur_hp,max_hp,_,_=self.target_info()
   hp_pct=cur_hp*100/max(1,max_hp)
   ball=self.progress.selected_ball
   if self.progress.ball_count(ball)<=0:
    avail=self.progress.available_balls()
    if not avail:self.msg('Sem Pokébolas   •   Compre no Poké Mart   •   M   Mapa' if self.tactical else 'Sem Pokébolas');return
    ball=avail[0];self.progress.select_ball(ball)
   if ball!='masterball' and hp_pct>30:
    self.msg(f'Reduza a vida de {sp_name.capitalize()} para 30% ou menos');return
   self.throw(ball)
   return
  if not flow.ready(self):return
  self.cast_move=None
  index=k-p.K_1
  self.start_move(self.primary if not index else MOVES[index],index)
 def throw(self,ball,result=None):
   """Lança a Pokébola. `result` é o sorteio do servidor no mundo online."""
   from vale.gameplay.capture import BALL_NAMES,catch_chance
   _,_,cur_hp,max_hp,rare,_=self.target_info()
   hp_pct=cur_hp*100/max(1,max_hp)
   idx=self.progress.ball_indices()[ball]
   self.bag=False;self.progress.pack[idx]-=1;self.progress.save()
   use_berry=bool(self.berry_buff)
   self.berry_buff=False
   foe_st=self.statuses.get('foe',self.t) if self.tactical else None
   st_bonus=self.stealth.consume_capture_bonus()+self.camp.catch_bonus(self.t)
   self.attempt=Attempt(result if result is not None else self.roll.random()<catch_chance(ball,hp_pct,berry=use_berry,status=foe_st.kind if foe_st else None,shiny=rare,bonus=st_bonus),ball=ball)
   self.pending=0;self.counter=False;self.hit=self.pulse=-10
   self.hero.look(self.foe-self.pos)
   self.audio('toss')
   if ball!='pokeball':self.msg(f'{BALL_NAMES[ball]}!')
 def step(self,dt,d):
  self.veil=max(0.,self.veil-dt)
  if self.net:
   self.net.tick(self,dt)
   if self.window() or self.net.chat.typing:d=V()
  self._advance(dt,d)
  self.steps.tick(self)
  tutorial.tick(self,dt)
  records.tick(self,dt)
  dock.tick(self,dt)
  gear.feed(self,dt)
  mega.tick(self)
  breeding.tick(self,dt)
  self.ranch.tick(self,dt)
  rise.tick(self,dt)
  prize.tick(self,dt)
  atlas.step(self)
  self.world_state=self.observers.snapshot(self)
 def _advance(self,dt,d):
  live=self.net is not None
  if self.birth:
   nursery.birth_step(self,dt)
   if not live:return
  if self.evolution:
   evolve.step(self,dt)
   if not live:return
  if self.trophy:
   trophy.step(self,dt)
   if not live:return
  if self.wardrobe is not None:
   self.wardrobe.step(dt)
   if not live:return
  if self.tale:
   self.tale.age+=dt
   if not live:
    self.clock+=dt;self.menu_age+=dt
    if not self.room:stories.tick(self,dt)
    return
   self.calm_until=max(self.calm_until,self.t+1)
  if self.room and (live or self.shop is None):pallet.room_step(self,dt,d);return
  if live:
   if self.shop is not None or self.trial:self.clock+=dt
   if self.trial:self.calm_until=max(self.calm_until,self.t+1)
  else:
   if self.shop is not None:
    self.clock+=dt;self.t+=dt;return
   if self.board:return
   if self.atlas is not None or self.goals is not None or self.career is not None or self.summary is not None or self.ranch.open:self.menu_age+=dt;return
   if self.trial:self.clock+=dt;return
  overlay=(self.dex is not None,self.bag,self.paused,self.options is not None,self.menu)
  self.menu_age=self.menu_age+dt if self.last_overlay==overlay else 0.
  self.last_overlay=overlay
  if self.dex is not None:
   self.dex_time+=dt;self.specimen.react(dt)
   if not live:return
  if self.paused and not live:return
  if self.whiteout_age is not None:
   self.field.menu=self.field.aim=False
   self.field.casting=None
   self.whiteout_age+=dt
   if self.whiteout_age>=(2.6 if self.loss else 1.6):
    self.whiteout_age=None;self.vigor=career.vigor(self.progress.journal);loss,self.loss=self.loss,None
    self.statuses.clear_all()
    self.fishing.cancel();self.catch_chain=0
    self.telegraphs.clear();self.auto_shots.clear();self.dodge_trail.clear();self.popups.clear()
    self.active=self.caught=self.counter=False;self.pending=0;self.hit=self.pulse=-10
    beaten=self.duel
    if beaten:beaten.close(self)
    if vale.here(self.pos):
     vale.arrive(self,vale.door(vale.nearest(self.pos)[1]))
    else:
     mob.scatter(self)
     village.change(self,'hall',548,390,6)
     self.menu='done'
    for k in party.roster(self):
     pr,_,ready=party.stats(self,k)
     if k==self.progress.key:self.life=pr.max_hp
     else:self.reserve[k]=(pr.max_hp,ready)
    self.hp=self.primary_max_hp
    self.audio('clinic_ok')
    self.msg(f"{beaten.cfg['leader']} venceu desta vez. O Centro recuperou a sua equipe!" if beaten else peril.bill(loss or ())+'. O Centro recuperou a equipe.' if any(loss or ()) else 'Enfermeira Lia recuperou toda a sua equipe!')
   return
  if self.area:village.step(self,dt,d);return
  if self.swapping:party.advance(self,dt);return
  if self.duel and self.duel.phase=='intro':
   self.duel.step(self,dt)
   return
  if self.hitstop>0:
   self.hitstop=max(0.0,self.hitstop-dt)
   return
  if self.growing is not None and self.growing>=0:
   self.grow(dt)
   return
  if self.growing is not None:
   self.grow(dt)
   if self.growing>=0:return
  self.t+=dt
  peril.step(self,dt)
  self.fishing.step(self,self.t)
  if self.dz is not None:
   self.dz.step(self,self.t)
   if self.dz.completed or self.dz.failed:self.dz=None
  if self.tactical:
   self._cam_pos=self._cam_pos.lerp(self._cam_target(),min(1.0,dt*9.5))
  else:
   self._cam_pos=self._cam_target()
  self.weather.step(dt,self.audio,self.cam)
  self.flocks.step(self,dt)
  if not live or not self.net.on:self.hour=(self.hour+24*dt/self.day_seconds)%24
  self.wet=[item for item in self.wet if self.t-item[1]<4.5]
  self.popups=[pp for pp in self.popups if self.t-pp.born<pp.duration]
  self.fallen=[q for q in self.fallen if self.t-q.born<faint.END+q.stay]
  bodies.step(self)
  if self.life>0 or not self.tactical:self.pet_down=None
  elif self.pet_down is None and not self.swapping:
   self.pet_down=(self.t,-1 if self.foe.x>=self.pet.x else 1);self.audio('faint')
  if self.loot:
   from vale.gameplay.economy import collect_loot
   alive_loot=[]
   for drop in self.loot:
    if drop.collected or self.t-drop.born>drop.ttl:continue
    if self.pos.distance_to(drop.pos)<84 or self.pet.distance_to(drop.pos)<58:
     collect_loot(self,drop)
    else:
     alive_loot.append(drop)
   self.loot=alive_loot
  self.dodge_trail=[(pt,exp) for pt,exp in self.dodge_trail if self.t<exp]
  self.telegraphs=[tg for tg in self.telegraphs if not tg.resolved and self.t<=tg.impact+0.12]
  self.herd.step(self,dt,walkable)
  self.spawns.step(self,dt,walkable)
  if self.duel:self.duel.step(self,dt)
  if self.field.step(dt,d):return
  if self.attempt:
   for actor in (self.hero,self.companion,self.wild):
    actor.walking=False
    actor.react(dt,True)
   if self.attempt.advance(dt,self.audio):
    success=self.attempt.success
    self.attempt=None
    if success:
     sp_name,sp_lv,_,_,sp_shiny,sp_traits=self.target_info()
     uid,dest=self.progress.add_captured(
      sp_name,sp_lv,ivs=sp_traits['ivs'],nature=sp_traits['nature'],shiny=sp_shiny,rng=self.roll,location=east.region(self),variant=sp_traits.get('variant')
     )
     self.statuses.clear('foe');self.telegraphs.clear()
     if self.spawns.selected is not None:
      self.spawns.release(self,mark_defeated=True)
      self.caught=False
      mob.follow(self)
     else:
      self.caught=True
      if not self.legacy:self.spawns.defer_primary(self)
     from vale.gameplay.capture import chain_bonuses
     self.catch_chain+=1
     cap_xp=round(75*chain_bonuses(self.catch_chain)['xp_mult'])
     self.earn(cap_xp)
     ch_txt=f'   •   Chain ×{self.catch_chain}!' if self.catch_chain>=2 else ''
     if dest=='party':
      self.msg(f'{sp_name.capitalize()} Nv. {sp_lv} entrou na equipe (F{len(self.progress.party_uids)})!{ch_txt}')
     else:
      self.msg(f'Equipe cheia (6/6) • {sp_name.capitalize()} foi para {dest}!{ch_txt}')
    else:
     self.caught=False
     self.catch_chain=0
     if self.target_info()[4]:
      if not self.judged:self.mend(round(self.target_max_hp*rules.SHINY_REST))
      self.msg('O Shiny escapou e recuperou o fôlego!')
     else:self.msg('Escapou da Pokébola!')
     self.next=self.t+1.2
   return
  if self.field.menu or self.field.aim:d=V()
  previous=east.region(self)
  def permit(q):
   if vale.here(q) and vale.occupied(self,q):
    return False
   if village.threshold(q) or east.inside(q)!=east.inside(self.pos):
    if self.life and self.hp and not self.caught and (self.active or self.pending or self.herd.selected):
     self.msg('Afaste-se do combate para passar');return False
   return walkable(q) if village.threshold(q) else self.field.free(q)
  if d.length()>0 and self.fishing.active:self.fishing.cancel(self,'Linha recolhida.')
  self.wish=V(d)
  if self.synchro.step(self,dt,d,walkable):
   if vale.here(self.pos):vale.step_residents(self,dt);vale.moon.step(self,dt);stories.tick(self,dt)
   contracts.patrol(self)
   pallet.observe(self,dt)
  else:
   if self.t<self.roll_until:d=self.roll_way
   self.hero.move(self.pos,d,dt*self.pace(),permit)
   if self.hero.walking and self.pace()>1 or self.pos.distance_to(self.pet)>210:self.chasing=True
   if vale.here(self.pos):vale.step_residents(self,dt);vale.moon.step(self,dt);stories.tick(self,dt)
   contracts.patrol(self)
   pallet.observe(self,dt)
   if village.threshold(self.pos):
    self.fishing.cancel()
    self.companion.walking=False
    self.area='hall';self.local=self.pos-village.HALL;self.goal=None;self.bag=False;self.until=0
    self.audio('clinic_in');return
   if previous!=east.region(self):
    self.region_until=0 if self.duel else self.t+2.4

    if east.inside(self.foe)!=east.inside(self.pos):
     if self.spawns.selected:self.spawns.release(self)
     mob.scatter(self)
     self.target_locked=False;self.goal=None
   if self.pos.distance_to(self.pet)>(350 if not bodies.on(self) else 420):self.goal=None
   if self.goal is not None and self.pet.distance_to(self.goal)<4:self.posted=True
   delta=(self.goal if self.goal is not None else self.pos)-self.pet
   remaining=max(0,delta.length()-(0 if self.goal is not None else 142))
   flow.assault(self)
   hunt=flow.chase(self)
   if hunt:delta,remaining=hunt
   if remaining<.1 or (self.t-self.hit<(self.move.impact if flow.on(self) else self.move.duration-.18) and not self.caught):remaining=0
   # Keep a short history of safe steps for bends, bridge entrances and rocks.
   if not self.footsteps or self.footsteps[-1].distance_to(self.pos)>12:
    self.footsteps.append(self.pos.copy())
    self.footsteps=self.footsteps[-110:]
   if remaining and not hunt and self.goal is None and (self.pos.x>east.SEAM-200 or self.pos.x<300):
    point=self.track()
    if point is not None:
     delta=point-self.pet
     remaining=min(remaining,delta.length())
   if instinct.helpless(self):remaining=0
   numb=self.tactical and self.statuses.has('pet','paralysis',self.t)
   if self.active or self.goal is not None or not remaining:self.chasing=False
   self.running=self.companion.move(self.pet,delta,dt*(.55 if numb else 1.7*career.pace(self.progress.journal) if self.chasing else 1.45 if self.goal is not None and self.active and bodies.on(self) else 1),walkable,remaining)
   if remaining and not self.running:
    # Sem passagem, ele fica no ponto a que chegou. Nos roteiros antigos, volta a seguir Kaio.
    self.goal=self.pet.copy() if self.goal is not None and bodies.on(self) and self.active else None
  self.duo.step(self,dt,walkable)
  self.stealth.step(self,dt,walkable)
  self.camp.step(self,dt,walkable)
  foe_frozen=self.tactical and self.statuses.has('foe','freeze',self.t)
  foe_stunned=self.tactical and self.statuses.has('foe','stun',self.t)
  if self.sleeping(self.wild) or (self.tactical and self.statuses.has('foe','sleep',self.t)) or foe_frozen or foe_stunned:
   self.wild.walking=False
  elif self.versus:pass
  elif self.net and self.net.hunt.shadowed(self):self.net.hunt.shadow(self)
  elif not self.herd.selected:
   self.ai.step(self,dt,walkable)
  if self.foe_sound and self.t-self.pulse>=self.foe_delay:
   self.foe_sound=False
   if self.counter:self.audio(self.foe_move.sound)
  if self.active and self.hp and self.life and not self.caught:
   if not self.running and not self.synchro.active:
    aim=self.impact_position if self.impact_position is not None and self.t-self.hit<self.move.duration else self.foe
    self.companion.look(aim-self.pet)
   if self.t-self.hit<.65:self.hero.look(self.foe-self.pos)
  if self.active and self.hp and self.standing and not self.caught:
   flow.step(self)
   if self.active and self.hp:instinct.echoes(self)
   if self.counter and self.t-self.pulse>=self.foe_impact and self.hp:
    self.counter=False
    if self.tactical:
     self.foe_strike()
    else:
     damage=0 if self.field.consume_blind() else 12 if self.progress.form=="stantler" else PSY.power
     self.life=max(0,self.life-round(damage*(.5 if self.t<self.guard_until else 1)))
  # Status DoT ticks (burn / poison)
  if self.tactical and self.hp and self.life and not self.caught:
   for key,kind,dmg in self.statuses.step(self.t):
    target=contracts.encounter(self)
    col='ff7e4a' if kind=='burn' else 'c86eff'
    if key not in ('foe','pet'):mob.tick(self,key,kind,dmg)
    elif key=='foe':
     self.wound(dmg,kind)
     self.popup(self.foe+V(-38,-self.wild.rig.tag+10),f'-{dmg} {kind.upper()}',col,15,0.85)
     if self.hp==0:
      self.down()
      contracts.victory(self,target)
    elif key=='pet':
     self.life=max(0,self.life-dmg)
     self.popup(self.pet+V(-38,-self.companion.rig.tag+10),f'-{dmg}',col,15,0.85)
     if self.life==0:peril.begin(self)
  # PXG-style auto-attack bolts when engaged and idle between active skills
  if self.tactical and self.auto_attack and self.active and self.hp and self.life and not self.caught:
   if self.t>=self.auto_ready and (self.t-self.cast_at>=.5 if flow.on(self) else self.t-self.hit>=self.move.duration-0.1) and self.pet.distance_to(self.foe)<=250 and not instinct.helpless(self):
    from vale.gameplay.tactics import AutoShot,compute_damage
    af,al,ast=self._tactical_stats(True)
    df,dl,dst=self._tactical_stats(False)
    elem=get_catalog().body(af)['types'][0]
    res=compute_damage(rules.AUTO_POWER,elem,'special' if elem=='water' else 'physical',af,al,ast,df,dst,weather_rain=0 if east.roofed(self.pos) else self.weather.rain,rng=self.roll,held=gear.both(self.progress.instance()),boost=career.power(self.progress.journal,elem))
    col=COLORS.get(elem,'ffe6a0')
    src=self.pet+V(0,-self.companion.rig.tag*0.55)
    dst=self.foe+V(0,-self.wild.rig.tag*0.55)
    self.auto_shots.append(AutoShot(src,dst,self.t,0.24,col,res.amount,res,mark=self.spawns.selected))
    self.auto_at=self.t
    self.auto_ready=self.t+rules.AUTO*self.tempo
    if self.net:self.net.hunt.use(self,'shot',self.foe)
  if self.foe_shots:instinct.shots(self)
  if self.sparks:self.sparks=[q for q in self.sparks if self.t-q[2]<.3]
  if self.auto_shots:
   remaining_shots=[]
   for shot in self.auto_shots:
    if not shot.resolved and self.t-shot.born>=shot.duration:
     shot.resolved=True
     if shot.dmg<=0 or shot.result is None:
      self.sparks.append((shot.dst.copy(),shot.color,self.t))
     elif self.active and shot.mark is not self.spawns.selected and flow.on(self):mob.pelt(self,shot)
     elif self.hp and not self.caught and self.active:
      self.sparks.append((self.foe-V(0,self.wild.rig.tag*.55),shot.color,self.t))
      target=contracts.encounter(self)
      shot.dmg=instinct.soften(self,shot.dmg,True)
      self.wound(shot.dmg,'shot')
      if not self.judged:self.popup(self.foe+V(38,-self.wild.rig.tag+20),str(shot.dmg),'ffe259' if shot.result.crit else shot.color,20 if shot.result.crit else 15,0.65)
      if self.hp==0:
       self.down()
       contracts.victory(self,target)
    else:
     remaining_shots.append(shot)
   self.auto_shots=remaining_shots
  insect=butterfly(self.t) if 6<self.hour<19 and self.weather.rain<.15 else None
  engaged=bool(self.active and self.hp and self.life and not self.caught)
  for actor,pos,hp in [(self.hero,self.pos,1),(self.companion,self.pet,self.life/self.progress.max_hp),(self.wild,self.foe,self.hp/max(1,self.target_max_hp))]:
   focus=None if insect is None else insect-pos+V(0,actor.rig.tag*.7)
   if self.versus and actor is self.wild:continue
   actor.react(dt,engaged,hp,focus)
 _shot=None
 @property
 def ui(self):
  """O último quadro, em 1100 × 660."""
  return get_stage().still()
 @property
 def near(self):
  """No Vale a câmera fica mais perto. Interiores e mapas antigos mantêm o enquadramento."""
  return vale.here(self.pos) and not self.room
 @property
 def view(self):
  return WORLD if self.near else (W,H)
 @property
 def zoom(self):
  """Pontos da interface por unidade do mundo."""
  return W/self.view[0]
 @property
 def pointer(self):
  """O cursor em unidades do mundo, a partir do canto da câmera."""
  return V(self.cursor)/self.zoom
 def spot(self,q):
  """Onde um ponto do mundo aparece na interface."""
  return (V(q)-self.cam)*self.zoom
 def panels_below(self,rects):
  """Painéis da interface nas unidades da cena, para nada do mundo passar sob eles."""
  z=self.zoom
  return [p.Rect(round(r.x/z),round(r.y/z),round(r.w/z),round(r.h/z)) for r in rects]
 def draw(self,show_hud=True):
  # A câmera não muda durante o desenho de um quadro.
  self._shot=None;self._shot=self.cam;focus.begin()
  try:return self._draw(show_hud)
  finally:self._shot=None
 def _draw(self,show_hud):
  stage=get_stage()
  ui=stage.panels()
  controls.live=not self.modal()
  self.crossing()
  if self.room:
   pallet.room_draw(self,ui)
   if self.net and not self.window():self.net.chat.draw(self,ui,590,20);people.prompt(self,ui)
   if self.menu=="depot":ux.depot(ui,self,icon)
   if self.summary is not None:summary.draw(self,ui)
   if self.shop is not None:self.shop.draw(ui,icon,self.cursor)
   if self.crib:nursery.draw(self,ui)
   if self.tale:tale.draw(self,ui)
   if not self.crib:tutor_ui.draw(self,ui)
   self.meeting(ui)
   if osk.on():osk.draw(ui)
   return self.present()
  if (self.evolution or self.trophy) and show_hud:        # a cena cobre tudo: o mapa não precisa ser desenhado
   if not self.meeting(ui):(evolve if self.evolution else trophy).draw(self,ui)
   if osk.on():osk.draw(ui)
   return self.present()
  cam=self.cam
  ui=stage.floor(self.near)
  if vale.here(self.pos):vale.world().paint(self,ui,cam)
  else:
   self.stream.begin(ui.get_rect(topleft=cam),east.approach(self.pos)<330,self.area or self.pos.distance_to(clinic.DOOR)<285)
   ui.fill((17,16,22))
   self.stream.paint(ui,"surface",cam)
   bank(ui,cam,self.t)
   if self.area:
    village.draw(self,ui,font,icon)
    ui=stage.lift(ui)
    self.overlays(ui,show_hud)
    return self.present()
   east.draw(ui,cam,self.t)
   pallet.coast(ui,cam,self.t)
   if cam.y < -4100:pallet.viridian.woodlands.ripples(ui,cam,self.t)
   if cam.y < -2600:pallet.viridian.garden(ui,cam,self.progress)
  _HUD_RECTS[:]=self.panels_below(ux.hud_rects(self)) if show_hud and self.book_mode and not self.hidden and self.dex is None else []
  h,b,f=self.pos-cam,self.pet-cam,self.foe-cam
  t=self.t;age=t-self.hit
  if self.goal and (self.running or bodies.on(self)):
   x,y=self.goal-cam
   if bodies.on(self):ux.post(ui,V(x,y),t,self.posted)
   else:p.draw.ellipse(ui,C('f5d844'),(x-20,y-7,40,14),2)
  if not (vale.here(self.pos) and east.roofed(self.pos)):self.weather.ground(ui,cam)
  if not vale.here(self.pos):
   woodland(ui,cam,t)
   east.grotto(self,ui,cam)
   village.draw(self,ui,font,icon)

  if self.book_mode and not self.hidden and not self.legacy and self.hp and not self.caught and not self.attempt and (self.target_locked or self.active):
   ux.lock_reticle(ui,f+V(0,2),t,max(30,min(58,self.wild.rig.tag*.42)),max(11,min(19,self.wild.rig.tag*.14)))
  ui=render(ui,self,h,b,f)
  gym_ui.field(self,ui)
  if vale.here(self.pos) and vale.region(self.pos) in vale.life.OUTDOORS:
   vale.life.street(self,ui)
  if vale.here(self.pos):duel_ui.marks(self,ui);tale.marks(self,ui)
  if self.attempt:self.attempt.draw(ui,h,self.foe-cam,self.effects)
  corpse.draw(ui,self,cam)
  if not east.roofed(self.pos):self.weather.draw(ui,cam,self.effects,1-fade(self.hour,5,7)+fade(self.hour,17.8,19.6),self.flocks.mist if self.effects else 0)
  if not self.hidden:peril.bar(self,ui,h-V(0,self.hero.rig.tag+4))
  b+=lunge(self,age)
  label=b.copy()
  if abs(b.x-f.x)<48 and abs(b.y-self.companion.rig.tag-f.y+self.wild.rig.tag)<14:label.y+=14
  if self.net:chat.field(self,ui)
  elif not self.field.busy and not self.hidden and ux.hover_actor(self,h,self.hero):tag(h,self.hero.rig.tag,'Kaio',1)
  if not self.field.busy and not self.hidden and not peril.recalled(self) and (self.active or ux.hover_actor(self,b,self.companion)):tag(label,self.companion.rig.tag,self.progress.instance().nickname or (mega.name(self.body_form) if self.mega else self.body_form.capitalize()),self.life/self.progress.max_hp,ux.hover_actor(self,b,self.companion))
  for actor,q,mbr in self.herd.visible():
   pt=q-cam
   if not self.hidden and (ux.hover_actor(self,pt,actor) or (mbr and mbr.hp<100)):tag(pt,actor.rig.tag,'Stantler',mbr.hp/100 if mbr else 1)
   if mbr and mbr.state=='Alerta':text(pt.x,pt.y-184,'!','ffce5a',25)
   if mbr and mbr.state=='Investigando':text(pt.x,pt.y-184,'?','9aeaff',23)
  for actor,q,sp in self.spawns.visible(self):
   pt=q-cam
   if not self.hidden and (ux.hover_actor(self,pt,actor) or sp.shiny or sp.hp<sp.max_hp):
    lbl=f'{sp.species.capitalize()}{" [S]" if sp.shiny else ""} Nv.{sp.level}'
    tag(pt,actor.rig.tag,lbl,sp.hp/max(1,sp.max_hp),sp.shiny or ux.hover_actor(self,pt,actor))
  if self.hp and not self.caught and not self.attempt:
   sp_name,sp_lv,cur_hp,max_hp,sp_shiny,_=self.target_info()
   lbl=f'{sp_name.capitalize()}{" [S]" if sp_shiny else ""} Nv.{sp_lv}' if not self.legacy else 'Stantler'
   if not self.hidden and (self.active or self.target_locked or sp_shiny or ux.hover_actor(self,f,self.wild)):tag(f,self.wild.rig.tag,lbl,cur_hp/max(1,max_hp))
   if self.ai.state=='Alerta':text(f.x,f.y-self.wild.rig.tag-34,'!','ffdb56',28)
   elapsed=age-self.move.impact
   if (not self.tactical) and (not self.herd.selected) and 0<=elapsed<.78 and self.attack!=2 and (self.attack!=3 or self.last_hits):text(f.x+56,f.y-self.wild.rig.tag-elapsed*64,str(self.damage),'78eeff' if self.damage>self.move.power else 'ffbc46',24)
  if self.herd.selected and not self.attempt and not self.caught:
   for member in self.herd.members:
    pt=member.pos-cam
    elapsed=t-member.struck
    if 0<=elapsed<.83:text(pt.x+45,pt.y-132-62*elapsed,str(member.damage),'88faff',25)
    if member.hp and 0<t-member.cast<PSY.duration:text(pt.x,pt.y+24,PSY.name,'ffbcff',16)
    elif member.hp and member.state in ('Protegendo','Recuo'):text(pt.x,pt.y+24,member.state,'ffe6a7',15)
  elapsed=t-self.pulse-PSY.impact
  if (not self.tactical) and (not self.swapping) and 0<=elapsed<.7 and self.life and self.hp and not self.caught:text(b.x-65,b.y-128-elapsed*57,str(12 if self.progress.form=="stantler" else PSY.power),'ff96fc',24)
  insect=butterfly(t) if 6<self.hour<19 and self.weather.rain<.15 else None
  if insect is not None:draw_butterfly(ui,insect-cam,t)
  if self.asleep and self.sleeping(self.asleep) and not self.attempt and not self.caught:
   for actor,q in [(self.wild,f)]+[(m.actor,m.pos-cam) for m in self.herd.members if m.hp and m is not self.herd.selected]:
    if actor is self.asleep and self.hp:
     text(q.x+44,q.y-135+5*sin(t*5),'Z z z','ffc1ff',19)
     for j in range(3):ripple(ui,q-V(0,97),18+32*((t+j/3)%1),'eeb4ff')
  if 0<=t-self.utility_at<1 and self.progress.form!='stantler':
   for j in range(12):
    u=(t-self.utility_at+j/12)%1
    star(ui,b+V(57*cos(j*3),-140*u),8*sin(m.pi*u),'99edff')
  # Tactical floating combat popups (numbers, CRÍTICO!, SUPER EFETIVO!, ESQUIVOU!, status)
  for pp in () if self.tale else sorted(self.popups,key=lambda q:q.size):
   pt=pp.pos-cam-V(0,pp.lift(t));size=pp.scale(t)
   text(pt.x,pt.y-(size-pp.size)/2,pp.text,pp.color,size,alpha=pp.alpha(t))
  scene=ui;ui=stage.panels()
  if self.net:realm.banner(self,ui)
  reveal=show_hud and self.menu_age<.18 and self.effects and (self.dex is not None or self.bag or self.paused)
  if reveal:base=ui.copy()
  if show_hud and self.dex is not None:ux.pokedex(self,ui)
  elif show_hud and self.book_mode:ux.world(self,ui,icon)
  elif show_hud:hud(self)
  if show_hud and self.tactical:
   tutor_ui.draw(self,ui)
   if not(self.hidden or self.bag or self.paused or self.board or self.dex is not None or self.field.menu):atlas.field(self,ui)
  if show_hud and self.net and self.net.chat.typing:self.net.chat.draw(self,ui)
  if show_hud and self.book_mode and not (self.hidden or self.bag or self.paused or self.attempt or self.dex is not None or self.growing is not None):ux.field_panel(self,ui)
  if self.growing is not None and self.growing>=0:
   a=self.growing
   growth_fx(scene,b,a,self.evolving,self.effects)
   title='Evoluindo…' if self.evolving and a<2.2 else f'{self.progress.name()} chegou ao nível {self.progress.level}!'
   lead=f'+{self.award} XP' if self.award else 'Evolução por pedra'
   detail='Aprendeu '+', '.join(self.learned)+'!' if self.learned and a>2.2 else f'{lead}   •   Vida máxima {self.progress.max_hp}'
   if show_hud and not self.paused:ux.announce(ui,title,detail)
  elif 0<=t-self.reward<.94 and not evolve.card_rect(self) and not trophy.card_rect(self) and self.dex is None and not self.paused and not self.modal():
   q=self.spot(b+cam);text(q.x,q.y+22-(t-self.reward)*33,f'+{self.award} XP','ffeb72',24)
  if self.whiteout_age is not None:
   fade_a=round(255*unit(self.whiteout_age/1.3))
   curtain=blank(W,H);curtain.fill((8,10,18,fade_a));ui.blit(curtain,(0,0))
   ux.label(ui,550,300,'Equipe sem energia' if self.vigor else 'Você desmaiou',46,ux.PAPER,title=True,tall=True)
   bill=peril.bill(self.loss or ())
   if bill:ux.label(ui,550,346,bill,20,realm.WARM)
   ux.label(ui,550,378 if bill else 346,'Voltando ao Centro Pokémon…',18,ux.SOFT)
  self.overlays(ui,show_hud)
  if reveal:
   base.set_alpha(int(175*(1-self.menu_age/.18)**3))
   ui.blit(base,(0,0))
  if osk.on():osk.draw(ui)
  return self.present()
 def meeting(self,ui):
  """Janelas entre jogadores. Devolve True quando uma delas ocupa a tela."""
  if self.net and self.net.ties.deal:trade.draw(self,ui);return True
  if self.net and self.net.secret:self.net.secret.draw(self,ui);return True
  if self.net and self.net.realm.panel is not None:realm.draw(self,ui);return True
  if self.net and self.net.ties.panel is not None:people.draw(self,ui);return True
 def doorway(self):
  """Aviso do Enter para o lugar mais perto, ou None."""
  site=pallet.near(self)
  if site and self.expire<=self.t and not (self.tale or self.hidden or self.bag or self.paused or self.dex or self.board or self.area or self.field.menu or self.trial or self.options or self.atlas is not None or self.goals is not None or self.career is not None or self.summary is not None):
   return "Enter    "+(vale.title(site,self) if vale.here(self.pos) else pallet.SITES[site][1])
 def notices(self):
  """Lugar dos avisos do rodapé que estão na tela, para as falas dos moradores desviarem."""
  if self.hidden:return []
  engaged=bool(self.active and self.hp)
  return [ux.toast_rect(txt,y) for txt,y in ((self.doorway(),506),(ux.message(self,engaged,False),547)) if txt]
 def overlays(self,ui,show_hud=True):
  if self.wardrobe is not None:self.wardrobe.draw(ui,self.cursor);return
  if not show_hud:return
  if self.meeting(ui):return
  if self.tale:tale.draw(self,ui);return
  if self.birth:nursery.birth_draw(self,ui);return
  if self.evolution:evolve.draw(self,ui);return
  if self.trophy:trophy.draw(self,ui);return
  if self.crib:nursery.draw(self,ui);return
  versus_ui.draw(self,ui)
  people.prompt(self,ui)
  if site:=self.doorway():ux.toast(ui,site,506)
  if self.shop is not None:self.shop.draw(ui,icon,self.cursor);return
  if self.board:jobs.draw(self,ui);return
  if self.atlas is not None:atlas.draw(self,ui);return
  if self.goals is not None:goals.draw(self,ui);return
  if self.career is not None:career_ui.draw(self,ui);return
  if self.dz is not None:
   from vale.ui import portal as portal_ui
   portal_ui.draw_hud(self,ui)
  if self.portal is not None:
   from vale.ui import portal as portal_ui
   portal_ui.draw(self,ui);return
  if self.ranch.open:self.ranch.draw_screen(ui,self);return
  if self.summary is not None:summary.draw(self,ui);return
  if self.trial:gym_ui.draw(self,ui);return
  gym_ui.curtain(self,ui)
  if self.settings.show_fps:ux.chip(ui,890,24,f'{self.fps:.0f} FPS',ux.JADE)
  if self.options is not None:self.options.draw(ui,self.cursor)
 def crossing(self):
  """Clareia a cena depois de atravessar uma porta ou uma passagem."""
  scene=(self.room,self.area)
  if self.last_scene and self.effects and (self.last_scene[0]!=scene or self.last_scene[1].distance_to(self.pos)>420):self.veil=.42
  self.last_scene=(scene,self.pos.copy())
 def present(self):
  stage=get_stage()
  k=1-self.veil/.42
  if 0<=k<1:
   v=round(255*k);stage.frame.fill((v,v,v),special_flags=p.BLEND_RGB_MULT)
  stage.panels()
  return show(get_screen(),stage.frame)

def show(screen,frame):
 """Leva o quadro para a janela, do tamanho que ela estiver."""
 dst=frame.get_rect().fit(screen.get_rect())
 if dst.size==screen.get_size()==frame.get_size():screen.blit(frame,(0,0))
 else:
  if dst.size!=screen.get_size():screen.fill('black')
  if dst.size==screen.get_size() and screen.get_bitsize()==frame.get_bitsize():stretch(frame,screen)
  else:screen.blit(p.transform.smoothscale(frame,dst.size),dst)
 p.display.flip()
 return dst

def logical_pointer(pos,dst):
 return V((pos[0]-dst.left)*W/max(1,dst.width),(pos[1]-dst.top)*H/max(1,dst.height))

def warp(at,dst):
 """Leva o cursor do mouse ao alvo escolhido no controle."""
 if at:p.mouse.set_pos((dst.left+at.x*dst.width/W,dst.top+at.y*dst.height/H))

def nudge(v):
 """Move o cursor do mouse pela alavanca direita."""
 if v:focus.forget();p.mouse.set_pos(V(p.mouse.get_pos())+v)

def run_title(save_path,settings,clock,pad):
 """Start screen loop. Returns 'continue', 'new' or raises SystemExit on quit."""
 from vale.ui.title import TitleScreen
 ui=get_ui()
 def on_change(key):
  if key=='fullscreen':set_fullscreen(settings.fullscreen)
  if key=='crisp':get_stage().sharpen(settings.crisp);get_stage().kept=True
 title=TitleScreen(save_path,settings,on_change,play)
 dst=ui.get_rect().fit(get_screen().get_rect())
 while title.result is None:
  dt=min(.05,clock.tick(60)/1000)
  cursor=logical_pointer(p.mouse.get_pos(),dst)
  for e in p.event.get():
   if e.type==p.QUIT:raise SystemExit
   if e.type==p.KEYDOWN:focus.pad=False;title.key(e.key)
   if e.type==p.TEXTINPUT:title.type(e.text)
   for k in pad.event(e,True):
    focus.pad=True
    if k==controls.CLICK:title.click(cursor)
    else:warp(title.steer(k),dst)
   if e.type==p.MOUSEMOTION:title.pointer(logical_pointer(e.pos,dst))
   if e.type==p.MOUSEBUTTONDOWN and e.button==1:title.click(logical_pointer(e.pos,dst))
   if title.options:
    if e.type==p.MOUSEMOTION:title.options.drag((e.pos[0]-dst.left)*W/max(1,dst.width))
    if e.type==p.MOUSEBUTTONUP or e.type==p.WINDOWFOCUSLOST:title.options.drag_index=None
  mix_forest(16.5,0,dt=dt)
  nudge(pad.cursor(dt))
  title.step(dt);title.draw(ui,cursor)
  if osk.on():osk.draw(ui)
  if settings.show_fps:ux.chip(ui,1040,21,f'{clock.get_fps():.0f} FPS',ux.JADE)
  dst=show(get_screen(),get_stage().frame)
 if title.result=='quit':raise SystemExit
 return title

def main(save_path=None,profile=''):
 """`profile` separa progresso e preferências, para abrir dois jogos no mesmo computador."""
 from vale.settings import Settings
 tail='-'+profile if profile else ''
 save_path=Path(save_path or (ROOT/f'progresso{tail}.json'))
 settings=Settings(ROOT/f'configuracoes{tail}.json')
 ensure_display()
 if settings.fullscreen:set_fullscreen(True)
 get_stage().sharpen(settings.crisp)
 Thread(target=music.preload,daemon=True).start()
 clock=p.time.Clock()
 pad=controls.Pad()
 title=run_title(save_path,settings,clock,pad)
 if title.gate:  # o personagem online é outro e fica no servidor
  link=title.gate.link
  progress=Growth(data=link.progress,sink=link.save) if link.progress else Growth.begin(None,title.starter,link.save)
 else:progress=Growth(save_path) if title.summary and title.result!='new' else Growth.begin(save_path,title.starter)
 g=Game(progress,tactical=True,settings=settings);g.book_mode=True
 vale.start(g)
 session.restore(g)
 if title.gate:
  from vale.net.online import Online
  Online(title.gate.link,title.gate.name,title.gate.look,title.gate.note).start(g)
 session.store(g)
 dst=g.draw()
 if progress.error:g.msg('Falha ao ler o personagem' if title.gate else 'Falha ao salvar o progresso')
 while True:
  dt=min(.05,clock.tick(60)/1000)
  for e in p.event.get():
   if e.type==p.QUIT:
    session.store(g)
    if g.net:
     g.net.close()
     if title.gate.host:title.gate.host.stop()
    raise SystemExit
   if e.type==p.KEYDOWN:
    focus.pad=False
    paused=g.paused
    g.press(e.key)
    if g.paused and not paused:session.store(g)
   for k in pad.event(e,g.menus() or osk.on()):
    paused=g.paused;focus.pad=True
    if k==controls.CLICK:g.click(logical_pointer(p.mouse.get_pos(),dst),1)
    else:warp(g.steer(k),dst)
    if g.paused and not paused:session.store(g)
   if e.type==p.TEXTINPUT:g.type(e.text)
   if e.type==p.MOUSEBUTTONDOWN:g.click(logical_pointer(e.pos,dst),e.button)
   if g.options:
    if e.type==p.MOUSEMOTION:g.options.drag((e.pos[0]-dst.left)*W/max(1,dst.width))
    if e.type==p.MOUSEBUTTONUP or e.type==p.WINDOWFOCUSLOST:g.options.drag_index=None
  g.cursor=logical_pointer(p.mouse.get_pos(),dst)
  g.fps=clock.get_fps()
  if get_stage().watch(clock.get_rawtime(),dt):g.msg('Imagem leve ligada para o jogo ficar fluido. Troque em Configurações')
  music.deck.watch(g,dt)
  mix_forest(g.hour,g.weather.rain,0 if g.area or g.room else east.water_volume(g.pos),east.roofed(g.pos),dt,bool(g.area or g.room))
  keys=p.key.get_pressed()
  nudge(pad.cursor(dt))
  g.sprint=controls.sprint(keys,pad,settings.always_run)
  g.step(dt,controls.axis(keys) or pad.move());session.tick(g,dt);dst=g.draw()

if __name__=='__main__':
 main()
