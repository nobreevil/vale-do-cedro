"""Kaio's eight-way outfit. All coordinates relative to the animated pose."""
from forest import *
from behavior import Expression
from dataclasses import dataclass

@dataclass(frozen=True)
class Outfit:
    jacket:tuple=('132247','194380','226cc1','39a1ed','91edff')
    scarf:tuple=('59182b','a21733','e72a35','ff6037','ffae62')
    pack:tuple=('42212b','7c3523','b55a29','ec913c','ffda7a')

ink='160f20'
snow='fff6da'
hair='431d26'
def draw_trainer(t,phase,walking,view,order=0,mood=None,outfit=Outfit()):
    mood=mood or Expression()
    a=blank(160,124)
    def rect(c,x,y,w,h):box(a,c,x,y,w,h)
    def oval_(c,x,y,w,h):oval(a,c,x,y,w,h)
    def line_(c,w,*pts):p.draw.lines(a,C(c),False,pts,w)
    def face(c,*pts):
        p.draw.polygon(a,C(c),pts)
    def cut(c,*pts):
        face(c,*pts);p.draw.lines(a,C(ink),True,pts)
    def panel(c,x,y,w,h,r=2):
        p.draw.rect(a,C(c),(x,y,w,h),border_radius=r)
    B,R,L=outfit.jacket,outfit.scarf,outfit.pack
    back=view in ('back','up')
    side=view=='side'
    axial=view in ('front','back')
    dx=0 if axial else 1 if side else .71
    dy=round(10*(1-dx*dx)**.5)*(-1 if back else 1)
    step=sin(phase)*walking
    sway=round(step*dy*.17)
    x=80+sway+round(dx*(walking*3+order*4))
    y=65-round(2.6*abs(step)+1.2*mood.breath)+round(2*mood.rest)
    # Trailing folds follow the gait with a phase lag.
    length=20+round(18*dx)+walking*7
    edge=x-length
    h=y-11+round(3*sin(5*t)+walking*(3*sin(phase*2)-5))
    cut(R[1],(x,y-18),(x-13,y-16),(edge+10,h-3),(edge-5,h-8),(edge,h),(edge-6,h+4),(edge+9,h+6),(x,y-10))
    face(R[2],(x-8,y-16),(edge+10,h-2),(edge-3,h-6),(edge+4,h+2),(edge+12,h+3))
    line_(R[3],2,(edge-1,h-5),(edge+10,h-1),(x-14,y-15))
    line_(R[4],1,(edge+5,h-3),(edge+9,h+3))
    # Far and near legs exchange depth when walking toward the camera.
    feet=[]
    for i in (-1,1):
        lift=round(8*max(0,i*cos(phase))*walking)
        u=80+round(i*(dy*.85+dx*4+step*dx*13))
        v=98+round(i*step*dy*.42-i*dx*3)-lift
        feet.append((v,i,u,lift))
    for v,i,u,lift in sorted(feet):
        k=round((x+u)/2+dx*(lift+.34*i*step*12))
        leg=[(x+round(i*dy*.6),y+5),(k,v-15),(u,v-4)]
        for c,w,d in [(ink,15,0),('18213d',12,0),('2c4163',9,-1),('43638b',5,-3)]:
            line_(c,w,*[(xx+d,yy) for xx,yy in leg])
        line_('799ec2',1,(k-5,v-19),(k-4,v-15),(k,v-14))
        line_('121935',2,(k+4,v-16),(k-3,v-12),(u,v-10))
        b=u+round(dx*3)
        panel(ink,b-9,v-8,18,13,4)
        panel('364363',b-8,v-7,16,10,3)
        panel(R[2],b-7,v-6,13,5)
        line_(R[4],1,(b-5,v-5),(b-1,v-4),(b+4,v-5))
        panel('17213b',b-6,v-3,14,5)
        if not back:
            rect(snow,b-2,v-4,6,1);rect('9fc8dc',b-1,v-2,5,1)
        line_('e6e1cb',2,(b-7,v),(b-4,v+2),(b+5,v+2),(b+7,v))
    def bag(u,v,w):
        panel(ink,u-w-1,v-2,2*w+3,32,6)
        panel(L[1],u-w,v,2*w+1,28,5)
        panel(L[2],u-w+1,v,2*w-3,25,4)
        panel(L[0],u-w+2,v+10,2*w-4,15,3)
        panel(L[3],u-w+3,v+12,2*w-6,10,2)
        rect(L[2],u-w+4,v+16,2*w-8,6)
        line_(L[4],1,(u-w+3,v+13),(u,v+15),(u+w-4,v+13))
        panel(L[0],u-2,v+11,5,9);rect('ffcc50',u-1,v+14,3,3)
        line_(L[3],2,(u-w+1,v+4),(u-w+3,v+7),(u+w-3,v+7))
        if w>9:
            for j in (-1,1):
                rect(L[0],u+j*7-1,v+2,3,9);rect(snow,u+j*7-1,v+7,3,2)
            panel('164269',u+w-2,v+12,6,13)
            rect('63d7ed',u+w-1,v+13,3,8);rect(snow,u+w-1,v+10,3,2)
    def arm(i):
        cmd=order if i==-1 else 0
        rest=mood.rest if i==-1 and not back else 0
        ang=-i*abs(dy)
        sx=x+round(ang*1.27)
        sy=y-9-i*round(4*dx)
        wx=x+round(ang*1.8-i*step*dx*15+cmd*38*dx+rest*(dx*20-ang*.35))
        wy=y+12-round(3*i*dx+i*step*dy*.45+cmd*(26-dy)+rest*46+abs(step)*4)
        ex=round((sx+wx)/2+ang*.48-dx*5+rest*13)
        ey=round((sy+wy)/2+3+rest*11)
        for col,w in [(ink,11),('9f4833',9),('ffb56c',6)]:
            line_(col,w,(ex,ey-2),(wx,wy))
        for col,w in [(ink,15),(B[1],13),(B[2],10),(B[3],6)]:
            line_(col,w,(sx,sy),(ex,ey))
        oval_(B[2],sx,sy,7,6);oval_(B[3],sx-1,sy-2,5,3)
        line_(B[4],1,(sx-5,sy-1),(sx-3,sy-4),(sx+1,sy-4))
        line_(snow,2,(ex-5,ey-2),(ex,ey),(ex+4,ey-2))
        if cmd>.55 and not axial:
            line_(ink,5,(wx,wy),(wx+8,wy-2));line_('ffbc78',3,(wx,wy),(wx+8,wy-2))
        panel(ink,wx-6,wy-6,13,13,4);panel('35415b',wx-5,wy-5,10,9,3)
        rect('657690',wx-3,wy,6,1)
        for j in (-3,0,3):rect('f5a966',wx+j,wy+3,2,2)
        panel('e9942d',wx-4,wy-6,8,5)
        rect('153353',wx-3,wy-5,6,3);rect('65fff9',wx-2,wy-5,4,2)
    if not axial:arm(1)
    if not axial and not back:bag(x-14,y-14,10)
    cut(B[0],(x-14,y-10),(x,y-19),(x+13,y-11),(x+14,y+10),(x,y+14),(x-14,y+11))
    panel(B[2],x-12,y-11,24,19,3)
    z=x+round(dx*9)
    if not back:
        face('ddebf2',(z-6,y-11),(z+4,y-10),(z+2,y+8),(z-3,y+8))
        line_(B[4],2,(z-7,y-10),(z-5,y-2),(z-5,y+6))
        line_(B[0],2,(z-9,y-10),(z-8,y+6))
        rect('f7b439',z-6,y-2,3,4)
        for j in (-1,1):
            u=z+j*10
            if abs(u-x)<13:
                line_(L[0],5,(u,y-12),(u-j*2,y-1),(u,y+6))
                line_(L[3],2,(u,y-12),(u-j*2,y-1),(u,y+6))
                rect(snow,u-2,y,4,2)
    rect(ink,x-13,y+7,26,6);rect('8b4a35',x-12,y+8,24,2)
    rect('ffc052',z-3,y+7,6,5);rect(L[0],z-2,y+8,4,3)
    if back:bag(x-round(dx*10),y-11,13)
    if not axial and not (order or mood.rest and not back):arm(-1)
    # Collar and wind knot.
    line_(R[0],10,(x-12,y-15),(x,y-11),(x+11,y-14))
    line_(R[2],7,(x-12,y-16),(x,y-12),(x+11,y-15))
    line_(R[3],2,(x-12,y-14),(x,y-10),(x+9,y-13))
    oval_(R[1],x-12,y-12,5,5)
    line_(R[4],1,(x-15,y-12),(x-13,y-15),(x-11,y-14))
    X=x+round(dx*5+mood.notice*mood.gaze*3)
    Y=y-33+round(mood.rest*2-mood.notice*2+walking*sin(2*phase))
    draw_head(a,X,Y,view,mood,B,R)
    if axial:arm(1);arm(-1)
    elif order or mood.rest and not back:arm(-1)
    return a,[]

def draw_head(a,x,y,view,mood,B,R):
    def pts(args):return [(x+i,y+j) for i,j in args]
    def P(c,*ps):
        p.draw.polygon(a,C(c),pts(ps))
    def L(c,w,*ps):p.draw.lines(a,C(c),False,pts(ps),w)
    def E(c,i,j,w,h):oval(a,c,x+i,y+j,w,h)
    def Q(c,i,j,w,h):box(a,c,x+i,y+j,w,h)
    side=view=='side'
    rear=view in ('up','back')
    off={'front':0,'down':6,'side':12,'up':7,'back':0}[view]
    E(ink,0,0,20,18);E(hair,0,1,19,17)
    for i in range(-17,16,6):
        P(hair,(i-2,4),(i+6,6),(i+4,18-abs(i)//3),(i,14-abs(i)//4),(i-5,15-abs(i)//3))
        L('864130',2,(i+2,4),(i-1,9),(i+2,8),(i+1,12))
    if not rear:
        v=off//2
        E('ac5539',v,5,16-v//2,14)
        E('feb26b',v+1,6,15-v//2,12)
        E('ffcf8f',v+2,8,13-v//2,9)
        if side:P('ffcf8f',(15,5),(20,9),(15,11))
        for i in ([-14,14] if not off else [-12+v]):
            E(hair,i,8,5,6);E('ffb371',i,8,4,5);E('bf5c41',i,8,2,3)
        for i,d in ([(13,1)] if side else [(off-7,1),(off+7,-1)]):
            w=2 if off and d<0 else 3
            if mood.blink:L(hair,2,(i-w,9),(i,10),(i+w,9))
            else:
                Q('fff4db',i-w,5,2*w+1,7)
                u=i+int(off>0 and d>0)
                Q('21162b',u-2,4,5,8);Q('16649c',u-1,8,3,4)
                Q('5eeafa',u-1,10,3,1);Q('ffffff',u-1,5,2,2)
                L(ink,2,(i-w,4-d),(i+w,4+d))
                L(hair,1,(i-w,1-d),(i+w,1+d))
            Q('f98a5c',i-3,12,4,1)
        L('883634',1,(off+2 if side else off-2,15),(off+2,15),(off+4,14))
        for d in ([-1] if off else [-1,1]):
            i=off+11*d
            P(hair,(i+5*d,-4),(i+3*d,10),(i,6),(i-2*d,8),(i-3*d,1),(i-8*d,5),(i-5*d,-5))
            L('9b4930',2,(i-2*d,-2),(i+2*d,1),(i+2*d,5))
    # Paneled crown, contrasting piping, fastener and enamel badge.
    E(ink,0,-8,21,14);E('142648',0,-8,20,13)
    P('214a84',(-19,-7),(-16,-15),(-9,-19),(0,-20),(9,-18),(6,-13),(4,-5),(-10,-3))
    L('4688cb',2,(-18,-9),(-15,-14),(-8,-18),(0,-19))
    L('93ddff',1,(-15,-14),(-10,-17),(-5,-18))
    L(ink,2,(-19,-5),(-10,-2),(3,-3),(18,-6))
    L(B[3],1,(-19,-6),(-10,-3),(3,-4),(18,-7))
    E('0d1935',0,-21,4,2);Q('5786b1',-2,-22,4,1)
    if rear:
        u=-off
        E(ink,u,-4,8,6);E(hair,u,-3,6,4)
        Q('2d5790',u-9,-4,18,4);Q('71cdee',u-8,-4,16,1)
        Q('ffc754',u+3,-5,5,5);Q(ink,u+4,-4,3,3)
        if off:L('50bffc',2,(16,-6),(24,-4),(19,-3))
    else:
        u=off
        P('367bc0',(u-10,-5),(u-8,-14),(u-3,-18),(u+3,-17),(min(18,u+9),-6))
        E(ink,u,-11,7,7);E(snow,u,-11,6,6);E(R[2],u,-12,5,4)
        L(ink,2,(u-6,-10),(u+5,-12));E(ink,u,-11,3,3);E(snow,u,-11,2,2)
        Q('ffb284',u-3,-15,3,1)
        l=u-16+(4 if side else 0);r=min(u+17,28)
        P(ink,(l,-5),(u+4,-7),(r,-4),(r-1,0),(u+3,2),(l,0))
        P('1a538d',(l,-4),(u+3,-6),(r-1,-3),(u+4,0),(l+1,-1))
        L('49aef7',2,(l+1,-3),(u+1,-1),(r-2,-3))
        L('a3edff',1,(l+3,-3),(u,-2))
