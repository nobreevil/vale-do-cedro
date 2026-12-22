"""North bank clinic, with encounter-safe treatment."""
from vale.gameplay.combat import *
from vale.gameplay.capture import shell
from vale.gameplay import party
from vale.catalog import get_catalog
DOOR=V(*get_catalog().maps['praca_cedro']['clinic_door'])
def near(g):return g.pos.distance_to(DOOR)<77
def needed(g):return any(party.stats(g,k)[1]<party.stats(g,k)[0].max_hp for k in party.roster(g))
def begin(g):
 if g.area!='hall' or g.menu!='talk' or abs(g.local.x-548)>104 or g.local.y>408:return
 if g.life and g.hp and not g.caught and (g.active or g.pending or g.herd.selected):
  g.msg('Afaste-se do combate antes de entrar');return
 shared=g.net and g.net.hunt.ready
 if not needed(g) and (g.hp or shared) and not g.caught:g.menu='healthy';return
 g.menu=None
 g.patients={key:party.Motion(party.RIGS[party.stats(g,key)[0].form],1,seed=19+i) for i,key in enumerate(party.roster(g))}
 g.care=0;g.hero.walking=g.companion.walking=False
 g.hero.facing=6;g.goal=None;g.audio('clinic_in')
def advance(g,dt):
 old=g.care;g.care+=dt
 for actor in g.patients.values():actor.react(dt)
 team=party.roster(g)
 step=1.95/max(1,len(team)-1) if len(team)>3 else .65
 for i,key in enumerate(team):
  chime_at=.95+i*step
  if old<chime_at<=g.care:g.audio('clinic'+str(i%3))
 if old<3.25<=g.care:
  g.audio('clinic_ok')
  # No mundo online os selvagens são de todos: a cura não os recomeça.
  ended=(not g.life or not g.hp or g.caught) and not (g.net and g.net.hunt.ready)
  g.restore_encounter=ended
  g.life=g.progress.max_hp
  for key in team:
   if key!=g.progress.key:
    profile,hp,ready=party.stats(g,key)
    g.reserve[key]=(profile.max_hp,ready)
 if g.care>=5.35:
  g.care=None;g.menu='done'
  if g.restore_encounter:
   from vale.gameplay.herd import Herd
   from vale.gameplay.wildlife import Wildlife
   from vale.engine.motion import Motion
   from vale.actors.actors import RIGS
   g.hp=100;g.active=g.caught=g.counter=False
   g.pending=0;g.hit=g.pulse=-10;g.impact_position=None
   g.route=g.initial_route.copy()
   g.foe=V(1005,496);g.wild=Motion(RIGS['stantler'],3,seed=47)
   g.ai=Wildlife(g.foe);g.waypoint=0;g.wait=g.t+2
   g.herd=Herd(RIGS['stantler'],[(470,568),(600,564),(545,598),(454,607)])
   if hasattr(g,'spawns'):g.spawns.reset_all(g)
  g.msg('Equipe recuperada!')
def mark(s,x,y,r):
 for z,c in [(r,'301c2b'),(r-2,'ffedc8'),(r-4,'de3938')]:dot(s,c,x,y,z)
 p.draw.circle(s,C('fff4df'),(x,y),r-4,draw_bottom_left=True,draw_bottom_right=True)
 box(s,'331f30',x-r+2,y-2,2*r-4,4)
 dot(s,'331f30',x,y,r//3+1);dot(s,'fff9dd',x,y,r//3-1)
