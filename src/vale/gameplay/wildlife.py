"""One territorial controller per wild actor. Distances in world pixels."""
from dataclasses import dataclass
from pygame import Vector2 as V
from vale.gameplay.combat import PSY, MOVES
from vale.gameplay import flow, peril, roam
from vale.gameplay.instinct import jab, launch, on_trail

@dataclass(frozen=True)
class Territory:
    notice: float = 155
    warning: float = .85
    radius: float = 230
    reach: float = 265
    hold: float = 125
    flee_health: float = .30
    escape: float = 270
    cadence: float = 3.4
    leash: bool = True

def mob_left(g):
    """Ainda há outro selvagem na luta."""
    from vale.gameplay import mob
    return bool(mob.fighting(g))


def mates(g,q):
    """Posição dos outros selvagens da mesma luta."""
    from vale.gameplay import mob
    spots=[sp.pos for sp in mob.fighting(g) if sp.pos is not q]
    return [o for o in spots if 1<o.distance_to(q)<130]


class Wildlife:
    def __init__(self,home,profile=Territory()):
        self.home=home.copy()
        self.profile=profile
        self.state='Patrulha'
        self.until=0
        self.ready={}
        self.guard_until=0
        self.trail=[home.copy()]
        self.roam=None
        self.dash=self.turned=0     # fim da arrancada de fuga e da parada para encarar
        self.side=1 if int(home.x+home.y)%2 else -1

    def step(self,g,dt,allowed):
        actor,q,t,c=g.wild,g.foe,g.t,self.profile
        chase=peril.CHASE if g.exposed else 0
        actor.walking=False
        if g.tactical and g.active and not g.life and c.leash and q.distance_to(g.pos)>365+chase*.5:
            # O parceiro desmaiou e Kaio se afastou: o encontro termina.
            g.active=False
            self.state='Retorno'
            if not mob_left(g):peril.escaped(g)
            return
        if g.caught or not g.hp or not g.standing:return
        target=min(g.bait,key=q.distance_to)
        dist=q.distance_to(target)
        def move(dest,speed=1,stop=0):
            delta=dest-q
            return actor.move(q,delta,dt*speed,allowed,max(0,delta.length()-stop))
        if not g.active:
            if self.state=='Retorno':
                # Prefer a direct route home when the path is clear.
                n=int(q.distance_to(self.home)/3)+1
                if all(allowed(q.lerp(self.home,i/n)) for i in range(1,n+1)):
                    self.trail=[self.home.copy()]
                while len(self.trail)>1 and q.distance_to(self.trail[-1])<3:self.trail.pop()
                move(self.trail[-1],1.35)
                if q.distance_to(self.home)<3:
                    self.state='Patrulha'
                    self.trail=[self.home.copy()]
                    if not (g.net and g.net.hunt.target(g)):g.hp=g.target_info()[3]  # online o servidor devolve a vida
                    g.wait=t+1.5
                    g.waypoint=0
                return
            notice=0 if c.notice and g.tactical and on_trail(g) else c.notice
            if dist<notice:
                if self.state!='Alerta':
                    self.state='Alerta'
                    self.until=t+c.warning
                actor.look(target-q)
                if t<self.until:return
                g.active=True
                g.next=t+1.3
            elif self.state=='Alerta' and dist<notice+25 and (not g.tactical or t<self.until+1.5):
                actor.look(target-q)
                return
            else:
                self.state='Patrulha'
                if roam.active(g,q):
                    chosen=g.spawns.selected
                    if chosen is None or chosen.dance is None:
                        g.wait=roam.step(g,self,actor,q,dt,allowed,g.wait,g.route,chosen.id if chosen else 'primary')
                    self.record(q)
                    return
                if t>=g.wait:
                    dest=g.route[g.waypoint]
                    if not move(dest) or q.distance_to(dest)<.1:
                        g.waypoint=(g.waypoint+1)%len(g.route)
                        if not g.waypoint:
                            g.wait=t+6
                            actor.facing=3
                            self.trail=[self.home.copy()]
                    self.record(q)
                return
        if c.leash and not flow.loaded(g) and not g.counter and (dist>365+chase*.5 or
                min(self.home.distance_to(pt) for pt in g.bait)>c.radius+135+chase):
            g.active=False
            self.state='Retorno'
            if not mob_left(g):peril.escaped(g)
            return
        scared=0<c.flee_health and g.hp/g.target_max_hp<=c.flee_health
        # No combate contínuo o selvagem só para enquanto prepara o próprio golpe.
        locked=g.counter if flow.on(g) else t-g.pulse<g.foe_duration or g.pending or t-g.hit<g.move.impact+.36
        fluid=flow.on(g) and not g.duel
        others=mates(g,q) if fluid else ()
        def pace():
            # Passos em volta do alvo, com pausas curtas. Sem espaço, vira para o outro lado.
            if (t*.6+self.home.x*.013+self.home.y*.007)%1>.62:return
            arm=q-target
            if arm.length()<60:arm=(arm or V(1,0)).normalize()*70
            for turn,far in ((24,0),(-24,0),(20,45),(-20,45),(8,-35),(-8,-35)):
                dest=target+arm.rotate(turn*self.side)*(1+far/arm.length())
                step=q+(dest-q).normalize()*10
                # Um companheiro no caminho empurraria de volta.
                if any(step.distance_to(o)<min(64,q.distance_to(o)) for o in others):continue
                if self.home.distance_to(dest)<c.radius+60 and move(dest,.85):
                    if turn<0:self.side=-self.side
                    return
            move(self.home,.85)
        if scared and fluid:
            # Foge em arrancadas. Sem saída ou já longe, encara, luta e tenta de novo.
            self.state='Fuga'
            if t>=self.turned and t>=self.dash:self.dash=t+2
            if not locked:
                ran=False
                if t<self.dash and dist<c.escape:
                    away=(q-target).normalize() if dist else V(1,0)
                    for a in (0,30,-30,60,-60,90,-90):
                        d=away.rotate(a*self.side)
                        if self.home.distance_to(q+d*8)<=c.radius and allowed(q+d*8) and move(q+d*8,1.65):
                            ran=True
                            break
                if not ran:
                    if t<self.dash or t>=self.turned:self.dash,self.turned=t,t+2.6
                    if dist>c.hold+1:move(target,1.45,c.hold)
                    else:pace()
            if not actor.walking:actor.look(g.prey-q)
            if t<self.turned and t>=g.next:
                actor.look(g.prey-q)
                launch(g,q.distance_to(g.prey))
            jab(g,q.distance_to(g.prey))
        elif scared:
            self.state='Fuga'
            if not locked and dist<c.escape:
                away=(q-target).normalize() if dist else V(1,0)
                for a in (0,30,-30,60,-60,90,-90):
                    d=away.rotate(a)
                    if self.home.distance_to(q+d*8)<=c.radius and allowed(q+d*8):
                        if move(q+d*8,1.65):break
                # Sem saída, até o mais arisco se defende.
                if g.tactical and not actor.walking and t>=g.next:
                    actor.look(g.prey-q)
                    launch(g,q.distance_to(g.prey))
                if flow.on(g):jab(g,q.distance_to(g.prey))
        else:
            self.state='Perseguição' if dist>c.hold+1 else 'Defesa'
            if not locked and dist>c.hold+(3 if fluid else 0) and (q.distance_to(self.home)<c.radius+chase or target.distance_to(self.home)<c.radius+chase):
                move(target,1.45,c.hold)
            elif not locked and fluid:pace()
            if not actor.walking:actor.look(g.prey-q)
            if g.tactical:
                if t>=g.next:launch(g,q.distance_to(g.prey))
                if flow.on(g):jab(g,q.distance_to(g.prey))
            elif t>=g.next and q.distance_to(g.pet)<=c.reach:
                g.counter=True
                g.next=t+3.4
                g.pulse=t
                g.audio(PSY.sound)
        self.record(q)

    def record(self,q):
        if q.distance_to(self.trail[-1])<=10:return
        for i,point in enumerate(self.trail):
            if q.distance_to(point)<5:
                del self.trail[i+1:]
                return
        self.trail.append(q.copy())
