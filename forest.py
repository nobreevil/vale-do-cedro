import pygame as p, random as r, math as m
from math import sin,cos
p.init()
V=p.Vector2
C=lambda s:p.Color('#'+s)
def box(a,c,x,y,w,h):a.fill(C(c),(x,y,w,h))
def dot(a,c,x,y,z):p.draw.circle(a,C(c),(int(x),int(y)),z)
def line(a,c,x,y,u,v,w=1):p.draw.line(a,C(c),(x,y),(u,v),w)
def oval(a,c,x,y,w,h):p.draw.ellipse(a,C(c),(x-w,y-h,w*2,h*2))
def blank(w,h):return p.Surface((w,h),p.SRCALPHA)
def shadow(a,x,y,w,h):
 s=blank(w*2,h*2);p.draw.ellipse(s,(9,39,43,92),s.get_rect());a.blit(s,(x-w,y-h))
