"""Social grazing and escape for a group of wild actors."""
import pygame as pg
from dataclasses import dataclass, replace
from vale.engine.motion import Motion,V
from vale.gameplay.combat import MOVES,PSY,inside_wave
from vale.gameplay.wildlife import Wildlife,Territory

@dataclass(frozen=True)
class Disposition:
    role:str
    offset:tuple
    speed:float
    alert:float
    lag:float
    graze:float

DEER=(
 Disposition('Guia',(0,0),85,156,.16,.1),
 Disposition('Vigia',(-151,-56),101,206,0,1.55),
 Disposition('Curioso',(124,134),93,121,.45,.62),
)
class Member:
    def __init__(self,rig,profile,center,seed):
        self.hp=100
        self.cast=self.struck=-10
        self.casting=False
        self.damage=0
        self.profile=profile
        self.pos=center+V(profile.offset)
        temperament=replace(rig.temperament,first_rest=profile.graze,duration=2.65)
        self.actor=Motion(replace(rig,speed=profile.speed,temperament=temperament),1,seed=seed)
        self.state='Pastando'
        self.dest=self.pos.copy()
        self.start=0

class Herd:
    def __init__(self,rig,route,profiles=DEER):
        self.route=list(map(V,route))
        self.members=[Member(rig,p,self.route[0],74+i) for i,p in enumerate(profiles)]
        self.waypoint=0
        self.depart=3.25
        self.phase='Pasto'
        self.calm=0
        self.alarm=-10
        self.source=None
        self.danger=V()
        self.selected=None
        self.saved=None

    def focus(self,g,member):
        self.selected=member
        g.wild,g.foe,g.hp=member.actor,member.pos,member.hp
        g.ai=Wildlife(member.pos,Territory(notice=member.profile.alert))
        g.route,g.waypoint,g.wait=[member.pos.copy()],0,g.t+5

    def challenge(self,g,pt,key=pg.K_1):
        if (g.active and not self.selected) or not g.hp or not g.life or g.caught:return False
        member=min((m for m in self.members if m.hp),key=lambda m:pt.distance_to(m.pos-V(0,70)),default=None)
        if member is None:return False
        pos=member.pos
        if pt.distance_to(pos-V(0,70))>64:return False
        if g.pos.distance_to(pos)>405 or g.pet.distance_to(pos)>310:
            g.msg('Chegue mais perto')
            return True
        if self.selected:
            if g.t-g.hit<g.move.duration:return True
            if member is self.selected:g.default_attack()
            else:self.focus(g,member)
            return True
        self.saved=(g.wild,g.foe,g.ai,g.route,g.waypoint,g.wait)
        self.origin=member.pos.copy()
        self.phase='Defesa'
        self.alarm=g.t
        for i,m in enumerate(self.members):
            m.next=g.t+2.1+1.18*i
            m.state='Alerta'
        self.focus(g,member)
        if key==pg.K_1:g.default_attack()
        else:g.action(key)
        g.audio('herd')
        return True

    def resolve(self,g):
        victims=[self.selected] if g.attack!=3 else [
            m for m in self.members if m.hp and inside_wave(m.pos,g.wave_center)]
        g.last_hits=len(victims)
        for m in victims:
            m.damage=min(m.hp,g.pending)
            m.hp-=m.damage
            m.struck=g.t
            if not m.hp:m.casting=False
        g.hp=self.selected.hp
        if not g.hp:
            alive=[m for m in self.members if m.hp]
            if alive:self.focus(g,min(alive,key=lambda m:m.pos.distance_to(g.pet)))

    def defend(self,g,dt,allowed):
        t=g.t
        if g.attempt or g.caught or not g.life or not g.hp:
            for m in self.members:
                m.actor.walking=False
                m.casting=False
                m.cast=-10
                m.next=t+2
            return
        active=[m for m in self.members if m.hp]
        if not g.pending and (min(self.origin.distance_to(g.pet),self.origin.distance_to(g.pos))>410 or
                              all(m.pos.distance_to(g.pet)>365 for m in active)):
            g.active=False
            g.hp=100
            g.hit=g.pulse=-10
            self.phase='Reagrupando'
            for m in self.members:
                m.hp=100;m.cast=m.struck=-10;m.casting=False;m.start=t
            g.wild,g.foe,g.ai,g.route,g.waypoint,g.wait=self.saved
            self.selected=self.saved=None
            return
        # Form a screen facing the attacker. Each defender has a separate cast clock.
        front=g.pet-self.origin
        if not front:front=V(1,0)
        direction=front.normalize()
        weak=min(active,key=lambda m:m.hp)
        covering=weak.hp<=45 and len(active)>1
        allies=[m for m in active if m is not weak]
        for m in active:
            a=m.actor;a.walking=False
            dist=m.pos.distance_to(g.pet)
            if m is not self.selected:a.react(dt,True,m.hp/100)
            if g.sleeping(a):continue
            if m.casting and t-m.cast>=PSY.impact:
                m.casting=False
                g.life=max(0,g.life-(12 if g.progress.form=="stantler" else PSY.power))
                g.pulse=m.cast
                if not g.life:return
            if t-self.alarm<.78:
                a.look(g.pet-m.pos)
                continue
            m.state='Defesa'
            m.dest=self.origin+V(m.profile.offset)*.88
            if covering:
                if m is weak:
                    m.state='Recuo'
                    m.dest=self.origin-direction*60
                else:
                    m.state='Protegendo'
                    sign=-1 if allies.index(m)==0 else 1
                    m.dest=self.origin+direction*88+direction.rotate(90)*sign*118
            if dist>355 and m.state!='Recuo':
                m.dest=m.pos+(g.pet-m.pos)*.6
            if m.state!='Recuo' and dist<356 and t>=m.next and t-m.struck>.38:
                m.cast=t;m.next=t+5.4;m.casting=True
                g.audio(PSY.sound)
            if t-m.cast>=PSY.duration and t-m.struck>.4 and not (m is self.selected and g.pending):
                if m.dest.distance_to(m.pos)>9:self.travel(m,dt,allowed,1.08)
            if not a.walking:a.look(g.pet-m.pos)

    def visible(self):
        for m in self.members:
            if m.hp and m is not self.selected:yield m.actor,m.pos,m
        if self.saved:yield self.saved[0],self.saved[1],None

    def travel(self,m,dt,allowed,speed):
        delta=m.dest-m.pos
        if delta.length()<3:return
        # Use an open direction around occupied ground. Never step through a neighbour.
        def clear(q):
            return allowed(q) and all(q.distance_to(n.pos)>=min(119,m.pos.distance_to(n.pos))
                                      for n in self.members if n is not m and n.hp)
        for turn in (0,32,-32,60,-60,85,-85):
            d=delta.rotate(turn)
            if clear(m.pos+d.normalize()*min(8,delta.length())):
                if m.actor.move(m.pos,d,dt*speed,clear,delta.length()):return

    def step(self,g,dt,allowed):
        t=g.t
        if self.saved:
            self.saved[0].walking=False
            self.saved[0].react(dt)
            self.defend(g,dt,allowed)
            return
        group=self.members
        if not group:return
        leader=group[0]
        threats=[g.pos,g.pet]
        def closest(m):return min(threats,key=m.pos.distance_to)
        def risk(m):return m.pos.distance_to(closest(m))-m.profile.alert
        watcher=min(group,key=risk)
        if risk(watcher)<0:self.calm=t+3.1
        if self.phase not in ('Alerta','Fuga') and (risk(watcher)<0):
            self.alarm=t
            self.source=watcher
            self.danger=closest(watcher).copy()
            self.phase='Alerta'
            if watcher.pos.distance_to(g.pos)<550:g.audio('herd')
        if self.phase=='Alerta' and t-self.alarm>=.94:
            self.phase='Fuga'
            safe=max(self.route,key=lambda q:min((q+V(m.profile.offset)).distance_to(v) for m in group for v in threats))
            for m in group:
                m.dest=safe+V(m.profile.offset)
                # Spread out at the refuge, then gather around the guide.
                spread=V(m.profile.offset)
                if spread:
                    for angle in (0,-50,50,90,-90):
                        q=m.dest+spread.normalize().rotate(angle)*54
                        if 275<q.x<850 and 390<q.y<750 and allowed(q):
                            m.dest=q
                            break
                m.start=t+m.profile.lag
        if self.phase=='Fuga' and t>self.calm and t-self.alarm>3.3:
            self.phase='Reagrupando'
            self.waypoint=min(range(len(self.route)),key=lambda j:self.route[j].distance_to(leader.pos))
            for m in group:m.start=t+m.profile.lag
        if self.phase=='Pasto' and t>=self.depart:
            self.phase='Trilha'
            self.waypoint=(self.waypoint+1)%len(self.route)
            for m in group:m.start=t+m.profile.lag*1.8
        if self.phase in ('Trilha','Reagrupando') and all(m.pos.distance_to(self.route[self.waypoint]+V(m.profile.offset))<9 for m in group):
            self.phase='Pasto'
            self.depart=t+4.4
        for m in group:
            a=m.actor
            a.walking=False
            prev=m.state
            m.state=self.phase
            focus=None
            if self.phase=='Alerta':
                if m is self.source or t-self.alarm>m.profile.lag+.12:
                    a.look(self.danger-m.pos)
                    focus=(self.danger-m.pos)*.22
                else:m.state='Pasto'
            elif self.phase=='Fuga':
                if t>=m.start:
                    if m.pos.distance_to(closest(m))<135 and m.pos.distance_to(m.dest)<8:
                        away=m.pos-closest(m)
                        for turn in (0,45,-45,90,-90):
                            q=m.pos+V(85,0).rotate(away.as_polar()[1]+turn)
                            if 255<q.x<850 and 370<q.y<764 and allowed(q):
                                m.dest=q
                                break
                    self.travel(m,dt,allowed,1.75)
                    if not a.walking:a.look(closest(m)-m.pos)
            elif self.phase in ('Trilha','Reagrupando'):
                m.dest=self.route[self.waypoint]+V(m.profile.offset)
                if m is not leader and self.phase=='Trilha':
                    m.dest=leader.pos+V(m.profile.offset)-V(leader.profile.offset)
                if t>=m.start:self.travel(m,dt,allowed,.83 if m is leader else 1)
            else:
                near=closest(m)
                dist=m.pos.distance_to(near)
                if m.profile.role=='Curioso' and 139<dist<265:
                    m.state='Investigando'
                    m.dest=m.pos+(near-m.pos)*(1-136/dist)
                    self.travel(m,dt,allowed,.48)
                elif m.profile.role=='Curioso' and dist<=139:
                    m.state='Observando'
                    a.look(near-m.pos)
                    focus=(near-m.pos)*.45
                else:
                    m.state='Pastando'
                    if prev!='Pastando':
                        a.facing=3 if m.pos.x>leader.pos.x else 1
                        a.behavior.idle=-m.profile.graze
            a.react(dt,self.phase=='Fuga',1,focus)
