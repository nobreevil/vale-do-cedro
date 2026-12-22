"""Distance-driven locomotion shared by players, companions and wild actors."""
from dataclasses import dataclass, field
from vale.engine.behavior import Behavior, Temperament
from vale.engine.stage import along
from math import atan2, floor, pi, tau
from pygame import Vector2 as V, transform

DIRECTIONS = ('L','SE','S','SO','O','NO','N','NE')
CARDINAL_VIEWS = ('east','east','south','west','west','west','north','east')
VIEWS = ('side','down','front','down','side','up','back','up')

_POSE_CACHE = {}
_POSE_CACHE_MAX = 2048


def clear_pose_cache():
    _POSE_CACHE.clear()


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
    pre_finished: bool = False
    hovering: bool = False
    cardinal: bool = False
    gait_frames: int = 4
    person: bool = False    # treinador com skin: pisca e respira como gente

    def contains(self, origin, point):
        return (abs(point.x-origin.x) <= max(26,self.shadow[0]*1.4)
                and origin.y-self.tag-6 <= point.y <= origin.y+10)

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
        face = self.behavior.face
        if self.rig.pre_finished:
            # Match the number of distinct stride poses in this rig.
            ph_b = int((self.phase % tau) * self.rig.gait_frames / tau) if self.walking else 0
            mood_key = (
                face.breath > 0.25,
                bool(face.blink),
                face.rest > 0.5,
                face.tired > 0.5,
            )
            if self.rig.person:
                from vale.actors.looks import rest
                mood_key = rest(face, self.walking)
            elif self.rig.cardinal:
                from vale.engine.spritesheet import idle_key
                mood_key = idle_key(face, self.walking, self.rig.hovering)
            act_key = tuple(sorted((k, round(float(v) * 4)) for k, v in action.items()))
            t_b = 0
            key = (id(self.rig), self.rig.draw, self.facing, self.walking, ph_b, mood_key, act_key, t_b)
        else:
            # Quantize procedural poses conservatively so tests & idle breathing stay accurate
            ph_b = round((self.phase % tau) * 4) if self.walking else 0
            mood_key = (
                round(face.breath * 4),
                bool(face.blink),
                round(face.rest * 4),
                round(face.tired * 4),
                round(face.notice * 2),
                round(face.gaze * 2),
            )
            act_key = tuple(sorted((k, round(float(v) * 8)) for k, v in action.items()))
            t_b = int(t * 10)
            key = (id(self.rig), self.rig.draw, self.facing, self.walking, ph_b, mood_key, act_key, t_b)

        cached = _POSE_CACHE.get(key)
        if cached is not None:
            return cached

        # These sheets supply both profiles. Preserve the artist's asymmetry.
        view = VIEWS[self.facing]
        if self.rig.cardinal:
            view = CARDINAL_VIEWS[self.facing]
        img, sockets = self.rig.draw(t, self.phase, self.walking, view, mood=face, **action)
        if not self.rig.cardinal and self.facing in (3, 4, 5):
            img = along(transform.flip(img, True, False), img, lambda im, k: transform.flip(im, True, False))
            sockets = [V(-pt.x, pt.y) for pt in sockets]
        if not self.rig.pre_finished:
            from vale.engine.paint import finish
            img = finish(img, self.rig.pixel_step)
        result = (img, sockets)
        if len(_POSE_CACHE) >= _POSE_CACHE_MAX:
            _POSE_CACHE.clear()
        _POSE_CACHE[key] = result
        return result
