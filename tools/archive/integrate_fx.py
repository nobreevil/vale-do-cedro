s=open('v10/render.py').read()
s='from combat import *\n'+s[:s.index('def splash')]+s[s.index('def ground'):]
start=s.index(' firing=')
stop=s.index(' if g.attack==2:',s.index('if g.active and age<1'))
s=s[:start]+''' move=MOVES[g.attack]
 firing=g.active and not g.caught and move!=HEAL
 brace=fade(age,0,move.release)*(1-fade(age,move.impact+move.sustain-.12,move.duration)) if firing else 0
 kick=pulse(age-move.release,.31)*1.35 if firing else 0
 shock=pulse(age-move.impact,.43) if firing else 0
 ram=pulse(counter-.25,.5)
 hurt=pulse(counter-PSY.impact,.37)
 facing=-1 if b.x>f.x else 1
 axis=(f-b).normalize() if f!=b else V(1,0)
 human,_=g.hero.pose(t,order=pulse(age,.83))
 b-=axis*(kick*6+hurt*13)
 turtle,muzzles=g.companion.pose(t,kick=kick,brace=brace,hurt=hurt)
 visible=g.hp and not g.caught
 if g.effects:
  focus=brace if move==HYDRO else 0
  focus=max(focus,pulse(counter,1.12) if visible else 0)
  if focus:
   s.fill((int(73*focus),int(65*focus),int(36*focus)),special_flags=p.BLEND_RGB_SUB)
 for pt,when in g.wet:puddle(s,pt-g.cam,t-when)
 if visible:
  if g.active:
   for w,c in [(49,'612711'),(47,'ff5026'),(45,'ffb440')]:ring(s,f-V(0,6),w,17,c)
  f+=axis*(shock*18-ram*15)+V(0,-ram*5-shock*7)
 images=[(h,human,g.hero),(b,turtle,g.companion)]
 if visible:
  target,orbs=g.wild.pose(t,shock=shock,ram=ram)
  images.append((f,target,g.wild))
 draw_group(s,images)
 if g.caught:return
 if visible and g.active:
  psychic(s,[f+pt for pt in orbs],b-V(0,61),counter)
 end=f+V(-12*facing,-61)
 if g.active and age<1.75:
  if move==HYDRO:
   water(s,[b+pt for pt in muzzles],end,age)
   if age<.6:
    ripple(s,b,78*unit(age/.6),'a6eaff')
 '''+s[stop:]
s=s.replace('  if g.attack==1:', '  if g.attack==1:').replace('k=(age-i*.026)/.33','k=(age-move.release-i*.022)/(move.impact-move.release)')
open('render.py','w').write(s)
s=open('v10/game.py').read().replace("'Jato de água'","'Hydro Pump'")
s=s.replace('  self.pending=0;self.counter=False\n','''  self.pending=0;self.counter=False
  self.effects=True;self.wet=[];self.audio=play
''')
s=s.replace('  return V(round(max(0,min(1536','  return camera(self)+V(round(max(0,min(1536')
s=s.replace('  if k==p.K_ESCAPE:self.paused=not self.paused;return','''  if k==p.K_ESCAPE:
   self.paused=not self.paused
   if p.mixer.get_init():(p.mixer.pause if self.paused else p.mixer.unpause)()
   return
  if k==p.K_F8:
   self.effects=not self.effects
   self.msg('Tremor e escurecimento '+('ativados' if self.effects else 'desativados'))
   return''')
s=s.replace('  if self.t-self.hit<.72:return','  if self.t-self.hit<MOVES[self.attack].duration:return')
s=s.replace('self.caught=True;self.hit=self.t;return','self.caught=True;self.hit=self.t;self.pending=0;self.counter=False;self.audio("catch");return')
s=s.replace('  if self.attack==2:self.life=min(120,self.life+25)\n  else:self.pending=[28,16][self.attack]','''  move=MOVES[self.attack]
  self.audio(move.sound)
  if move==HEAL:self.life=min(120,self.life-move.power)
  else:self.pending=move.power''')
s=s.replace('  self.t+=dt','  self.t+=dt\n  self.wet=[item for item in self.wet if self.t-item[1]<4.5]')
s=s.replace('self.t-self.hit<.7 and','self.t-self.hit<MOVES[self.attack].duration-.18 and')
s=s.replace('self.t-self.hit>=.26:', '''self.t-self.hit>=MOVES[self.attack].impact:
    if self.attack==0:self.wet.append((self.foe.copy(),self.t))''')
s=s.replace('self.t-self.pulse>=.22:', 'self.t-self.pulse>=PSY.impact and self.hp:').replace('self.life-15','self.life-PSY.power')
s=s.replace('elif self.t>=self.next:', 'elif self.t>=self.next and self.hp and self.life:').replace('self.counter=True;self.next=self.t+2.5;self.pulse=self.t','self.counter=True;self.next=self.t+3.4;self.pulse=self.t;self.audio(PSY.sound)')
s=s.replace("   if .26<age<.9 and self.attack!=2:text(f.x+49,f.y-self.wild.rig.tag-age*64,'28' if self.attack==0 else '16','ff6334',20)",'''   elapsed=age-MOVES[self.attack].impact
   if 0<=elapsed<.78 and self.attack!=2:text(f.x+56,f.y-self.wild.rig.tag-elapsed*64,str(MOVES[self.attack].power),'ffbc46',24)''')
s=s.replace("  if .22<t-self.pulse<.85:text(b.x+76,b.y-120,'15','ff5533',18)",'''  elapsed=t-self.pulse-PSY.impact
  if 0<=elapsed<.7 and self.life and self.hp and not self.caught:text(b.x-65,b.y-128-elapsed*57,str(PSY.power),'ff96fc',24)
  if self.active and not self.caught and self.hp and self.life:
   if age<MOVES[self.attack].duration:text(b.x,b.y+24,MOVES[self.attack].name,'a0faff',16)
   if 0<t-self.pulse<PSY.duration:text(f.x,f.y+25,PSY.name,'ffc1ff',16)''')
s=s.replace('  if p.Rect(x,600,42,42)', '''  if i<3 and g.active and not g.caught:
   k=unit((g.t-g.hit)/MOVES[g.attack].duration)
   if k<1:box(ui,'80ebff',x,642,int(42*k),3)
  if p.Rect(x,600,42,42)''')
open('game.py','w').write(s)
