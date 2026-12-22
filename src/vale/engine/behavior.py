"""Per-individual clocks. Only simulation steps advance them."""
from dataclasses import dataclass
from math import sin, tau, pi
from random import Random
from itertools import count
from pygame import Vector2 as V

@dataclass(frozen=True)
class Temperament:
    breaths: float = 18
    first_rest: float = 1
    duration: float = 1.7
    curiosity: float = 100
    blink: float = 3.3

@dataclass
class Expression:
    breath: float = 0
    blink: bool = False
    rest: float = 0
    notice: float = 0
    tired: float = 0
    gaze: float = 0
    sway: float = 0     # transferência de peso no gesto de descanso, de -1 a 1
    wing: float = 0     # batida de asa de quem flutua, em radianos

seeds=count(500)

class Behavior:
    def __init__(self, profile, seed=None):
        self.profile=profile
        self.random=Random(next(seeds) if seed is None else seed)
        self.phase=self.random.random()*tau
        self.blink_in=self.random.uniform(.6,3.2)
        self.idle=-profile.first_rest
        self.face=Expression(wing=self.phase)

    def step(self,dt,walking,combat,health,focus=None):
        e=self.face
        p=self.profile
        target=max(0,min(1,(.45-health)/.3))
        e.tired+=(target-e.tired)*min(1,dt*4)
        self.phase+=dt*tau*p.breaths/60*(1+.36*combat+.5*walking+.6*e.tired)
        e.breath=sin(self.phase)*(1+.65*e.tired)
        e.wing=(e.wing+dt*tau*1.7*(1+.35*(combat or walking)))%tau
        self.blink_in-=dt
        if self.blink_in<-.115:
            self.blink_in=self.random.uniform(.62,1.42)*p.blink
        e.blink=self.blink_in<=0
        distracted=focus is not None and focus.length()<p.curiosity and not (combat or walking)
        e.notice+=(float(distracted)-e.notice)*min(1,dt*7)
        if distracted:
            e.gaze=max(-1,min(1,focus.x/46))
        if combat or walking or distracted:
            if self.idle>=0:self.idle=-self.random.uniform(.7,1.6)
            e.rest=max(0,e.rest-dt*5)
            if combat or walking:e.rest=e.notice=0
            e.sway=0
        else:
            self.idle+=dt
            e.rest=sin(pi*max(0,self.idle)/p.duration)**2
            if self.idle>=p.duration:
                self.idle=-self.random.uniform(2.2,5.1)
                e.rest=0
            e.sway=sin(tau*max(0,self.idle)/p.duration)

def butterfly(t):
    k=t%17
    if k<4 or k>13:return None
    return V(445+(k-4)*80+16*sin(k*3),343+20*sin(k*3.5)+12*sin(k*6))
