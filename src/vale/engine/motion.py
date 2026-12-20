"""Distance-driven locomotion shared by players, companions and wild actors."""
from dataclasses import dataclass, field
from vale.engine.behavior import Behavior, Temperament
from math import atan2, floor, pi, tau
from pygame import Vector2 as V, transform

DIRECTIONS = ('L','SE','S','SO','O','NO','N','NE')
VIEWS = ('side','down','front','down','side','up','back','up')

@dataclass(frozen=True)
class Rig:
    draw: object
    speed: float
    stride: float
    anchor: int
    shadow: tuple
    tag: int
    temperament: Temperament = Temperament()
    pixel_step: int = 2

    def __post_init__(self):
        if min(self.speed,self.stride,self.anchor,self.tag,*self.shadow)<=0:
            raise ValueError('Invalid actor dimensions or gait')

@dataclass
class Motion:
    rig: Rig
    facing: int = 2
    phase: float = 0
    walking: bool = False

    seed: int | None = None
    behavior: Behavior = field(init=False)

    def __post_init__(self):
        self.behavior=Behavior(self.rig.temperament,self.seed)

    def react(self,dt,combat=False,health=1,focus=None):
        self.behavior.step(dt,self.walking,combat,health,focus)

    def look(self, vector):
        if vector.length_squared()>1e-8:
            self.facing=floor(atan2(vector.y,vector.x)*4/pi+.5)%8

    def move(self, pos, direction, dt, allowed, limit=float('inf')):
        before=pos.copy()
        if direction:
            delta=direction.normalize()*min(self.rig.speed*dt,limit)
            for part in (V(delta.x,0),V(0,delta.y)):
                if allowed(pos+part):
                    pos+=part
        moved=pos-before
        self.walking=moved.length_squared()>1e-8
        if self.walking:
            self.look(moved)
            self.phase=(self.phase+tau*moved.length()/self.rig.stride)%tau
        return self.walking

    def pose(self, t, **action):
        img, sockets=self.rig.draw(t,self.phase,self.walking,VIEWS[self.facing],mood=self.behavior.face,**action)
        if self.facing in (3,4,5):
            img=transform.flip(img,True,False)
            sockets=[V(-p.x,p.y) for p in sockets]
        from vale.engine.paint import finish
        return finish(img,self.rig.pixel_step),sockets
