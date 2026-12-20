"""Move books follow each supplied species-specific slot order."""
from vale.gameplay.combat import *
from vale.catalog import get_catalog, type_bar_colors

@dataclass(frozen=True)
class Skill:
 move:Move
 level:int
 reach:int
 cooldown:float
 @property
 def name(self):return self.move.name
 @property
 def summary(self):
  return STATUS_HINTS.get(self.name,f"Dano {self.move.power}")

STATUS_HINTS={
 "Poison Powder":"Envenena", "Toxic Aura":"Envenena", "Thunder Wave":"Paralisa",
 "Sing":"Induz sono", "Sleep Powder":"Induz sono", "Hypnosis":"Induz sono",
 "Psychokinesis Aura":"Confunde", "Harden":"Defesa por 4 s", "Barrier":"Defesa por 4 s",
 "Soft-Boiled":"Cura 50% da vida", "Teleport":"Esquiva por 2,5 s",
 "Transform":"Copia golpes por 15 s", "Splash":"Sem dano",
 "String Shot":"Atrasa ataque em 2 s", "Sand Attack":"Atrasa ataque em 2 s",
}

def attack(name,power,delay,travel,element='normal'):
 return Move(name,power,delay,delay+travel,.16,.39,'m_'+name.lower().replace(' ','_'),element)

_cat = get_catalog()
TACKLE = MOVES_BY_ID['tackle']
BITE = MOVES_BY_ID['bite']
SPIN = MOVES_BY_ID['rapid_spin']
TAIL = MOVES_BY_ID['aqua_tail']
SKULL = MOVES_BY_ID['skull_bash']
CANNON = MOVES_BY_ID['hydro_cannon']
STOMP = MOVES_BY_ID['stomp']
CONFUSE = MOVES_BY_ID['confusion']
DOWN = MOVES_BY_ID['take_down']
RAY = MOVES_BY_ID['psybeam']
ZEN = MOVES_BY_ID['zen_headbutt']
MIND = MOVES_BY_ID['psychic']
HORN = MOVES_BY_ID['megahorn']
CONTACT = tuple(MOVES_BY_ID[mid] for mid, mdata in _cat.moves.items() if mdata.get('contact'))
BOOKS = {
 sid: tuple(
  Skill(MOVES_BY_ID[entry['move']], entry['level'], entry['reach'], entry['cooldown'])
  for entry in sp['learnset']
 )
 for sid, sp in _cat.species.items()
}
KEYS=[getattr(p,'K_'+str(i%10)) for i in range(1,11)]
COLORS = type_bar_colors()

def lunge(g,age):
 move=g.move
 if move not in CONTACT or not g.active or g.attempt or g.caught or not 0<=age<move.duration:return V()
 dst=g.impact_position if g.impact_position is not None else g.foe
 v=dst-g.pet
 if v.length()<1:return V()
 k=fade(age,move.release,move.impact)*(1-fade(age,move.impact+.07,move.duration))
 leap=38 if move==STOMP else 12 if move in (SKULL,ZEN,HORN) else 4
 return v.normalize()*max(0,v.length()-g.companion.rig.shadow[0]-17)*k-V(0,leap*sin(k*m.pi))

def special(s,move,ports,body,end,age,fx):
 if not 0<=age<move.duration:return
 c=COLORS.get(move.element,'ffe9ab')
 q=sum(ports,V())/len(ports)
 u=fade(age,move.release,move.impact)
 dt=age-move.impact
 k=fade(dt,0,.44)
 if move in CONTACT:
  if age<move.impact:
   v=end-body
   v=v.normalize() if v else V(1,0)
   for j in range(7):
    a=body+v.rotate(90)*(j-3)*8
    p.draw.line(s,C(c),a-v*22,a-v*(24+u*(25+j%3*12)),2)
   if move in (SKULL,ZEN,HORN):
    star(s,q,24*fade(age,0,move.release),c)
    if fx:light(s,q,95,IRIS if move==ZEN else (80,94,23),.5)
  if move in (SPIN,TAIL):
   for j in range(4):
    r=35+9*j
    rect=p.Rect(0,0,2*r,r);rect.center=body
    a=age*18+j*1.8
    p.draw.arc(s,C(c if j%2 else white),rect,a,a+3,4)
    if move==TAIL:
     dot(s,'59daff',body.x+r*cos(a),body.y-r*.5*sin(a),6)
  if move==BITE and -.19<dt<.15:
   for side in (-1,1):
    for j in range(-2,3):
     tip=end+V(13*j,side*(3+abs(dt)*145+abs(j)*3))
     p.draw.polygon(s,C('741839'),[tip+V(-8,side*20),tip+V(8,side*20),tip])
     p.draw.polygon(s,C('fff4df'),[tip+V(-5,side*17),tip+V(5,side*17),tip])
  if move==STOMP and 0<=dt<.42:
   for j in range(3):ripple(s,end+V(0,54),100*k-j*12,c)
  if move==HORN and -.25<dt<.2:
   for sign in (-1,1):
    p.draw.line(s,C(c),end-V(36,sign*42),end+V(36,sign*42),7)
  if move==TAIL:impact(s,end,dt)
 elif move==CANNON:
  for port in ports:
   if age<move.release:charge(s,port,age/move.release,age)
   elif dt<.17:
    dest=q.lerp(end,u)
    for color,w in [('2437ad',33),('159eff',26),('67ffff',17),('ffffff',9)]:
     p.draw.line(s,C(color),port,dest,w)
     dot(s,color,*dest,w//2+6)
    for j in range(7):
     pt=port.lerp(dest,(j/7+age*3)%1)
     ripple(s,pt,22,'dfffff',1)
  impact(s,end,dt)
  if 0<=dt<.5:ripple(s,end,120*k,white,.88)
 elif move in (CONFUSE,RAY,MIND):
  if age<move.release:
   for port in ports:charge(s,port,age/move.release,age,True)
  elif dt<.14:
   if move==RAY:
    for j,color in enumerate(['fb76ec','94caff','fff6ba']):
     p.draw.lines(s,C(color),False,[q.lerp(end,u*i/30)+V(0,9*sin(j*2+i*.5+age*21)*sin(i*m.pi/30)) for i in range(31)],5)
   else:
    for j in range(6):
     pt=q.lerp(end,max(0,u-j*.09))
     ripple(s,pt,21-j*2,c,.94)
     star(s,pt,9,white)
  if move==MIND:
   for j in range(10):
    v=V(63-32*u+54*k,0).rotate(age*270+j*36)
    star(s,end+v,10*(1-k),c)
  impact(s,end,dt,True)
 if 0<=dt<.44:
  if fx:light(s,end,105,tuple(v//2 for v in C(c)[:3]),1-k)
  for j in range(12):
   v=V(1,0).rotate(j*30+15)
   p.draw.line(s,C(c),end+v*(10+48*k),end+v*(38+24*k+10*sin(j)),max(1,int(6*(1-k))))
  star(s,end,46*(1-k),white)
