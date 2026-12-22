"""Shared timings for simulation, sound and drawing. Times are in seconds."""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from vale.engine.forest import *
from vale.catalog import get_catalog
from vale.paths import audio_path

@dataclass(frozen=True)
class Move:
    name: str
    power: int
    release: float
    impact: float
    sustain: float
    recovery: float
    sound: str
    element: str = "neutral"
    vfx: str = ""
    large: bool = False

    @property
    def duration(self):
        return self.impact+self.sustain+self.recovery

def _build_moves():
    cat = get_catalog()
    return {
        mid: Move(
            m['name'], m['power'], m['release'], m['impact'],
            m['sustain'], m['recovery'], m['sound'], m['element'], m.get('vfx',''), m.get('large',False),
        )
        for mid, m in cat.moves.items()
    }

MOVES_BY_ID = _build_moves()
HYDRO = MOVES_BY_ID['hydro_pump']
BUBBLES = MOVES_BY_ID['bubbles']
HEAL = MOVES_BY_ID['heal']
PSY = MOVES_BY_ID['psy_wave']
WAVE = MOVES_BY_ID['surf']
SURGE = MOVES_BY_ID['water_pulse']
MOVES = (HYDRO, BUBBLES, HEAL, WAVE, SURGE)
WAVE_X, WAVE_Y = 234, 160

def inside_wave(pos,center):
    d=pos-center
    return (d.x/WAVE_X)**2+(d.y/WAVE_Y)**2<=1

@lru_cache(None)
def sound(key):
    return p.mixer.Sound(str(audio_path(key)))

REPEAT=70  # ms: sons iguais no mesmo instante viram um só, sem estourar
_played={}

def play(key,gain=1):
    if p.mixer.get_init():
        from vale.engine import music
        from vale.settings import VOLUME
        if VOLUME['sfx']<=0:return
        now=p.time.get_ticks()
        if now-_played.get(key,-REPEAT)<REPEAT:return
        _played[key]=now
        snd=sound(key);snd.set_volume(VOLUME['sfx']*gain);snd.play()
        music.jingle(key,snd.get_length())

def unit(x):
    return max(0,min(1,x))

def fade(t,start,end):
    k=unit((t-start)/(end-start))
    return k*k*(3-2*k)

def pulse(t,duration):
    return sin(m.pi*t/duration) if 0<t<duration else 0

def shake(t):
    if not 0<t<.3:return V()
    return V(sin(108*t)*6,cos(83*t)*4)*(1-t/.3)**2

def camera(g):
    if not g.active or g.caught or not g.effects:return V()
    delta=shake(g.t-g.pulse-g.foe_impact)*.7
    if g.attack==3:delta+=shake(g.t-g.hit-WAVE.impact)
    if g.attack==0:
        delta+=(g.move.power/28)**2*(shake(g.t-g.hit-g.move.impact)+.5*shake(g.t-g.hit-g.move.release))
    return V(round(delta.x),round(delta.y))

@lru_cache(80)
def halo(radius,color):
    img=p.Surface((2*radius,2*radius))
    for k in range(48,0,-1):
        c=tuple(int(i*(1-k/49)**2) for i in color)
        p.draw.circle(img,c,(radius,radius),max(1,round(radius*k/48)))
    return img

def light(s,q,radius,color,power=1):
    if power<=0:return
    glow=halo(radius,tuple(round(v*round(unit(power)*8)/8) for v in color))
    s.blit(glow,q-V(radius,radius),special_flags=p.BLEND_RGB_ADD)
AQUA=(0,122,222)
IRIS=(138,35,211)

def star(s,q,r,c):
    if r<1:return
    pts=[q+V(r if i%2==0 else r*.23,0).rotate(i*45) for i in range(8)]
    p.draw.polygon(s,C(c),pts)

def ripple(s,q,r,c,ratio=.35):
    if r<2:return
    rect=p.Rect(0,0,2*r,2*r*ratio)
    rect.center=q
    for a in [.3,3.45]:
        p.draw.arc(s,C(c),rect,a,a+2.4,2)

def charge(s,q,k,t,psy=False):
    color=IRIS if psy else AQUA
    light(s,q,85,color,k)
    for i in range(16):
        f=(i*.618+t*1.7)%1
        v=V(12+48*(1-f)**2,0).rotate(i*137+t*190)
        pt=q+v
        if i%3==0:star(s,pt,5*k*f,'fffbc7' if psy else 'cbffff')
        else:p.draw.line(s,C('ec96ff' if psy else '62eeff'),pt,q+v*.79,max(1,round(2*k)))
    dot(s,'9a4bfc' if psy else '31caff',*q,round(14*k))
    dot(s,'ffeaff' if psy else 'd0ffff',*q,round(10*k))
    star(s,q,22*k,white)

white='ffffff'
def jet(s,q,end,age,index):
    dt=HYDRO.impact-HYDRO.release
    tail=unit((age-HYDRO.release-HYDRO.sustain)/dt)
    tip=unit((age-HYDRO.release)/dt)
    if tail>=tip:return
    d=end-q
    normal=V(-d.y,d.x)
    if normal:normal.normalize_ip()
    bend=V(0,-54 if index==0 else -22)
    if abs(d.y)>abs(d.x):bend=V(28 if index==0 else -28,0)
    pts=[]
    for i in range(49):
        k=tail+(tip-tail)*i/48
        pts.append(q+k*d+sin(m.pi*k)*(bend+normal*(2*sin(22*k-37*age)+sin(40*k-61*age))))
    for j in range(4,49,9):light(s,pts[j],55,(0,35,79))
    for w,c in [(23,'134eac'),(20,'168bea'),(15,'22ddff'),(10,'a5ffff'),(5,'ffffff')]:
        p.draw.lines(s,C(c),False,pts,w)
    for i in range(40):
        k=(i*.618+age*3.3)%1
        a=int(k*48)
        offset=normal*((11+7*sin(i*8+age*19))*(1 if i%2 else -1))
        p.draw.line(s,C('eaffff' if i%3 else '46beff'),pts[a]+offset,pts[min(48,a+i%6)]+offset,2)
    light(s,pts[-1],72,AQUA,.65)
    star(s,pts[-1],18,white)

def impact(s,center,age,psy=False):
    if not 0<=age<1.05:return
    k=unit(age/.35)
    light(s,center,150,IRIS if psy else AQUA,1-k)
    if k<1:
        ripple(s,center,12+70*k,'ffc3ff' if psy else 'cbffff',.94)
        for j in range(12):
            d=V(1,0).rotate(j*30+12)
            p.draw.polygon(s,C('fbd6ff' if psy else 'ebffff'),[center+d*(14+30*k)+d.rotate(90)*v*(1-k) for v in (-7,7)]+[center+d*(42+42*k+14*sin(j))])
    for i in range(90 if not psy else 46):
        t=age-(i%29)*(.012 if not psy else .004)
        if not 0<t<.68:continue
        v=V(92+(i*47)%182,0).rotate(137.5*i)
        if psy:
            star(s,center+v*t,7*(1-t/.6),'ffcdff' if i%2 else 'df83ff')
        else:
            pt=center+V(v.x*t,(v.y*.52-160)*t+610*t*t)
            if pt.y>center.y+62:continue
            r=max(1,round((1-t)*((i%5)+2)))
            dot(s,'168aea',*pt,r+1);dot(s,'72efff',*pt,r)
            dot(s,white,pt.x-1,pt.y-1,max(1,r//2))

def water(s,ports,end,age):
    for i,q in enumerate(ports):
        if age<HYDRO.release:charge(s,q,fade(age,0,HYDRO.release),age)
        elif age<HYDRO.release+HYDRO.sustain:
            light(s,q,75,AQUA,.65)
            star(s,q,21+5*sin(age*65),white)
        jet(s,q,end,age,i)
    impact(s,end,age-HYDRO.impact)

def psychic(s,ports,end,age):
    if not 0<=age<1.55:return
    source=sum(ports,V())/len(ports)
    for pt in ports:
        charge(s,pt,fade(age,0,.39)*(1-fade(age,.42,.65)),age,True)
    if age<.42:
        for j in range(3):
            r=60*((age*2+j/3)%1)
            ripple(s,source,r,'e795ff',.8)
    travel=PSY.impact-PSY.release
    for j in range(6):
        k=(age-PSY.release-j*.035)/travel
        if not 0<k<1:continue
        pt=source.lerp(end,k)+V(0,-29*sin(k*m.pi))
        light(s,pt,78,IRIS,.65)
        r=18+17*k
        points=[pt+V(.48*r*cos(i*m.pi/24),r*sin(i*m.pi/24)).rotate(22*sin(12*k)) for i in range(48)]
        for w,c in [(8,'823acc'),(5,'db76ff'),(2,'fff2ff')]:
            p.draw.lines(s,C(c),True,points,w)
        star(s,points[int(age*140+j*8)%48],8,white)
    impact(s,end,age-PSY.impact,True)

def puddle(s,pos,age):
    if not 0<=age<4.5:return
    k=fade(age,0,.3)
    alpha=1-fade(age,1.4,4.5)
    surface=blank(260,114)
    for j in range(23):
        x=130+int(sin(j*27)*74*k);y=57+int(cos(j*43)*26*k)
        p.draw.ellipse(surface,(16,90,132,142),(x-32*k,y-10*k,64*k,20*k))
        if j%2:box(surface,'85dddd',x,y,4+j%10,1)
    for j in range(6):
        f=(age*1.5+j*.28)%1
        if age<1.6:ripple(surface,V(130+sin(j*9)*67,58+cos(j*37)*25),f*25,'91eaff')
    surface.set_alpha(int(255*alpha*k))
    s.blit(surface,pos-V(130,57))

def tide_floor(s,q,age):
    if not 0<=age<WAVE.duration:return
    layer=blank(WAVE_X*2+12,WAVE_Y*2+12)
    rect=layer.get_rect().inflate(-12,-12)
    k=fade(age,.0,.24)*(1-fade(age,WAVE.impact,WAVE.duration))
    p.draw.ellipse(layer,(18,120,202,59),rect)
    p.draw.ellipse(layer,(76,221,252,214),rect,2)
    for i in range(18):
        a=i*m.pi/9+age*.48
        p.draw.arc(layer,(210,255,255,250),rect.inflate(6,6),a,a+.15,3)
    if age>=WAVE.impact:
        for i in range(9):
            d=((age-WAVE.impact)*1.35+i/9)%1
            r=rect.scale_by(d)
            p.draw.ellipse(layer,(54,177,246,105),r,10)
            p.draw.ellipse(layer,(172,248,255,192),r,2)
    layer.set_alpha(round(k*255))
    s.blit(layer,q-V(rect.center))

def tide(s,ports,q,age,fx):
    if not 0<=age<WAVE.duration:return
    for j,src in enumerate(ports):
        power=fade(age,0,WAVE.release)*(1-fade(age,WAVE.release,.81))
        charge(s,src,power,age)
        for i in range(34):
            k=(age-WAVE.release-i*.006)/.54
            if not 0<k<1:continue
            pt=src.lerp(q,k)+V((j*2-1)*51,-105)*sin(k*m.pi)
            r=11-i//4
            for c,z in [('125bae',r+3),('2ab7fa',r),('d2ffff',r//2)]:dot(s,c,*pt,z)
    u=age-WAVE.impact
    if u<0:return
    if fx:light(s,q,270,AQUA,1-fade(u,0,.48))
    for i in range(96):
        k=unit((u-(i%7)*.027)/(.58+(i%5)*.064))
        if not 0<k<1:continue
        theta=i*2.39996
        d=V(WAVE_X*cos(theta),WAVE_Y*sin(theta))
        pos=q+d*(.17+.85*k**.55)-V(0,(65+i%6*15)*4*k*(1-k))
        r=round((1-k)*9)+1
        dot(s,'188bd5',*pos,r)
        dot(s,'8aebff',pos.x-1,pos.y-2,max(1,r-2))
        if i%3==0:star(s,pos,r+2,'f5ffff')

GUN = MOVES_BY_ID['water_gun']
BEAM = MOVES_BY_ID['bubble_beam']
PRIMARY = {
    sid: MOVES_BY_ID[sp['primary_move']]
    for sid, sp in get_catalog().species.items()
    if sp.get('primary_move') is not None
}

def pearl(s,q,r):
    p.draw.circle(s,C('2254ba'),q,r+1,3)
    p.draw.circle(s,C('5eeaff'),q,r,2)
    p.draw.circle(s,C('edfaff'),q-V(r*.37,r*.4),max(1,r//4))
    p.draw.arc(s,C('fabfff'),(q.x-r+2,q.y-r+2,2*r-4,2*r-4),3.95,5.78,2)

def primary_stream(s,move,q,end,age,fx):
    beam=move==BEAM
    if age<move.release:
        k=fade(age,0,move.release)
        charge(s,q,k*.75,age)
        if beam:
            for j in range(6):
                pearl(s,q+V(36-24*k,0).rotate(60*j+age*400),5)
        return
    dt=move.impact-move.release
    lo=unit((age-move.release-move.sustain)/dt)
    hi=unit((age-move.release)/dt)
    side=(end-q).rotate(90)
    if side:side.normalize_ip()
    def point(k):return q.lerp(end,unit(k))-V(0,14*sin(m.pi*k))
    if hi>lo:
        points=[point(lo+(hi-lo)*i/26) for i in range(27)]
        if fx:light(s,points[14],98,AQUA,.52)
        for color,w in [('2159be',10),('27c7ff',7),('e7ffff',3)]:
            p.draw.lines(s,C(color),False,points,w if not beam else max(1,w//2))
        for j in range(22):
            k=(age-move.release-j*move.sustain/22)/dt
            if not 0<=k<=1:continue
            loc=point(k)
            if beam:
                loc+=side*(18*sin(4*m.pi*k-age*27+j%2*m.pi)*sin(m.pi*k))
                pearl(s,loc,6+j%7)
                if j%4==0:star(s,loc-V(6,6),7,white)
            else:
                v=side*(11*sin(j*4)*sin(k*m.pi))
                p.draw.line(s,C('bfffff'),loc+v,point(max(0,k-.055))+v,2)
                dot(s,'7edcff',* (loc+v*1.5),2)
        star(s,points[-1],14,white)
    t=age-move.impact
    if not 0<=t<.68:return
    if fx:light(s,end,112,AQUA,1-t/.45)
    for j in range(3 if beam else 1):
        k=(t-j*.095)/.32
        if 0<=k<1:
            ripple(s,end,9+48*k,'c5ffff',.96)
            star(s,end,35*(1-k),white)
    for i in range(34):
        k=(t-.008*i)/.41
        if not 0<=k<1:continue
        v=V(42+i%7*6,0).rotate(i*137)
        pt=end+v*k+V(0,(-38 if beam else 65)*k*k-24*k)
        if beam and i%2:pearl(s,pt,round(4+7*(1-k)))
        else:
            dot(s,'2394ee',*pt,round(5-3*k))
            dot(s,'baffff',*pt,round(4-3*k))
