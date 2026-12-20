from pathlib import Path
def edit(file,*pairs):
 p=Path(file+'.py');s=p.read_text()
 for a,b in pairs:
  assert a in s,a
  s=s.replace(a,b)
 p.write_text(s)
edit('progress',("LINES={'squirtle'","LINES={'stantler':Line(16,((1,'stantler'),),()),'squirtle'"),('self.error=False','self.error=False;self.captured=False'),('self.key=data','self.captured=data.get("captured",False) or data["partner"]=="stantler"\n    self.key=data'),('partner=self.key,xp=self.total','partner=self.key,xp=self.total,captured=self.captured'),("self.key='squirtle' if self.key=='blastoise' else 'blastoise'","order=['blastoise','squirtle']+(['stantler'] if self.captured else [])\n  self.key=order[(order.index(self.key)+1)%len(order)]"))
edit('game',('from progress import Growth','from progress import Growth\nfrom skills import *'),
 ('self.progress=progress or Growth()',"""self.progress=progress or Growth()
  self.cooldowns={};self.cast_move=None;self.book_mode=False"""),
 ('  return self.primary if','  if self.cast_move:return self.cast_move\n  return self.primary if'),
 (' def earn(self,amount):',''' @property
 def book(self):return BOOKS[self.progress.form]
 def ready_in(self,skill):
  return max(0,self.cooldowns.get((self.progress.key,skill.move),0)-self.t)
 def keydown(self,k):
  if k in KEYS:self.cast(KEYS.index(k))
  else:self.action(k)
 def cast(self,index):
  if self.paused or self.attempt or self.growing is not None or self.caught or not self.life or not self.hp:return
  if not 0<=index<len(self.book):return
  skill=self.book[index];move=skill.move
  if self.progress.level<skill.level:
   self.msg(f'{skill.name}   •   Nível {skill.level}');return
  if self.t-self.hit<self.move.duration:return
  if self.ready_in(skill)>0:
   self.msg(f'{skill.name}   •   {self.ready_in(skill):.1f} s');return
  if self.pet.distance_to(self.foe)>skill.reach or self.pos.distance_to(self.foe)>405:
   self.msg(f'Chegue mais perto   •   Alcance {skill.reach}');return
  self.book_mode=True
  self.cast_move=move
  self.cooldowns[self.progress.key,move]=self.t+skill.cooldown
  self.start_move(move,3 if move==WAVE else 0)
 def start_move(self,move,index):
  if not self.active:self.next=self.t+2.5
  self.impact_position=None
  self.active=True;self.attack=index;self.hit=self.t
  if move==WAVE:self.wave_center=self.foe.copy();self.last_hits=0
  self.audio(move.sound)
  if move==HEAL:self.life=min(self.progress.max_hp,self.life-move.power)
  else:
   self.pending=self.weather.damage(move)
   if move.element=='water' and self.life*3<=self.progress.max_hp:self.pending=round(self.pending*1.5)
   self.damage=self.pending
 def earn(self,amount):'''),
 ('  old,self.old_level','  known={s.name for s in self.book if self.progress.level>=s.level}\n  old,self.old_level'),
 ('  self.reward=self.t',"""  if self.book_mode:self.learned=[s.name for s in self.book if self.progress.level>=s.level and s.name not in known]
  self.reward=self.t"""),
 ('   self.progress.switch()','   self.progress.switch();self.cast_move=None;self.hit=-10'),
 ('    if self.caught:self.earn(75)','    if self.caught:self.progress.captured=True;self.earn(75)'),
 ('    if self.attack==0:self.wet','    if self.attack==0 and self.move.element=="water":self.wet'),
 ('self.life-PSY.power','self.life-(12 if self.progress.form=="stantler" else PSY.power)'),
 ('str(PSY.power)','str(12 if self.progress.form=="stantler" else PSY.power)'),
 ('g.action(e.key)','g.keydown(e.key)'),
 ('  if button==1 and 382<=q.x<774 and 599<=q.y<643:',"""  if button==1 and self.book_mode and 592<=q.y<650:
   idx=int((q.x-160)//60)
   if 0<=idx<10:self.cast(idx)
   elif 10<=idx<13:self.action(hot[idx-5])
   return
  if button==1 and 382<=q.x<774 and 599<=q.y<643:"""),
 ('<81:self.action(p.K_1)','<81:self.default_attack()'),
 (' def msg(self,s):',""" def default_attack(self):
  if self.book_mode or self.progress.form=='stantler':self.cast(1 if self.progress.form!='stantler' else 2)
  else:self.action(p.K_1)
 def msg(self,s):"""),
 ('  if k not in hot[:6]:return','  if k not in hot[:6]:return\n  if k in hot[:5] and (self.book_mode or self.progress.form=="stantler"):self.cast(KEYS.index(k));return'),
 ('''  if not self.active:self.next=self.t+2.5
  self.impact_position=None
  self.active=True;self.attack=k-p.K_1;self.hit=self.t
  move=self.move
  if move==WAVE:self.wave_center=self.foe.copy();self.last_hits=0
  self.audio(move.sound)
  if move==HEAL:self.life=min(self.progress.max_hp,self.life-move.power)
  else:self.pending=self.weather.damage(move);self.damage=self.pending''','''  self.cast_move=None
  index=k-p.K_1
  self.start_move(self.primary if not index else MOVES[index],index)'''),
 ('effects=self.effects;hour=', 'books=self.book_mode;effects=self.effects;hour='),('self.weather=weather;self.effects','self.book_mode=books;self.weather=weather;self.effects'),
 ("g=Game(Growth(Path(__file__).with_name('progresso.json')));clock","g=Game(Growth(Path(__file__).with_name('progresso.json')));g.book_mode=True;clock"),
 ('  tag(h,self.hero','  b+=lunge(self,age)\n  tag(h,self.hero'),
 ("self.msg(f'Maré Alta", "self.msg(f'{self.move.name}"))
edit('herd',('g.action(pg.K_1)','g.default_attack()'),('        g.action(key)','        if key==pg.K_1:g.default_attack()\n        else:g.action(key)'),('g.life-PSY.power','g.life-(12 if g.progress.form=="stantler" else PSY.power)'))
edit('render',('from combat import *','from combat import *\nfrom skills import *'),(' b-=axis*(kick*6+hurt*13)\n turtle,muzzles=g.companion.pose(t,kick=kick,brace=brace,hurt=hurt)',''' b+=lunge(g,age)-axis*(kick*6+hurt*13)
 if g.companion.rig is RIGS['stantler']:
  turtle,muzzles=g.companion.pose(t,ram=brace,shock=hurt)
 else:
  actor=g.companion
  if move==SPIN and firing and 0<age<move.duration:
   from copy import copy
   actor=copy(actor);actor.facing=(actor.facing+round(16*fade(age,0,move.duration)))%8
  turtle,muzzles=actor.pose(t,kick=kick,brace=brace,hurt=hurt)'''),
 (' if g.active and move==SURGE:',""" if g.active and (move in CONTACT or move in (CANNON,RAY,CONFUSE,MIND)):
  special(s,move,[b+pt for pt in muzzles],b-V(0,g.companion.rig.tag*.45),end,age,g.effects)
 if g.active and move==SURGE:"""))
