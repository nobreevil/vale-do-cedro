"""Small, stepped ramps and contact outlines for the overhead camera."""
import pygame as pg
from functools import lru_cache
from math import sqrt

@lru_cache(512)
def tint(rgb, light):
    r,g,b = bytes.fromhex(rgb)
    return tuple(max(0,min(255,round(c*light+max(0,light-1)*highlight))) for c,highlight in zip((r,g,b),(22,29,38)))

@lru_cache(1024)
def solid(color,w,h):
    s=pg.Surface((2*w,2*h),pg.SRCALPHA)
    for i in range(2*w):
        u=(i+.5)/w-1
        for j in range(2*h):
            v=(j+.5)/h-1
            r=u*u+v*v
            if r>1:continue
            z=sqrt(1-r)
            shade=.72+.25*z-.17*u-.23*v
            s.set_at((i,j),tint(color,round(shade*6)/6))
    return s

def volume(s,color,x,y,w,h):
    s.blit(solid(color,w,h),(round(x-w),round(y-h)))

def finish(img,step=2):
    # Work at the same pixel density regardless of the creature's dimensions.
    bounds=img.get_bounding_rect().inflate(8,8).clip(img.get_rect())
    bounds.x-=bounds.x%step
    bounds.y-=bounds.y%step
    size=(bounds.w//step,bounds.h//step)
    small=pg.transform.smoothscale(img.subsurface(bounds),size)
    mask=pg.mask.from_surface(small,100)
    ink=mask.to_surface(setcolor=(24,15,21,255),unsetcolor=(0,0,0,0))
    layer=pg.Surface(size,pg.SRCALPHA)
    for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
        layer.blit(ink,(dx,dy))
    layer.blit(small,(0,0))
    result=pg.Surface(img.get_size(),pg.SRCALPHA)
    result.blit(pg.transform.scale_by(layer,step),bounds)
    return result

def sculpt(surface, color, depth=5):
    """Light a connected silhouette after joining skin regions, before details."""
    bounds=surface.get_bounding_rect().inflate(4*depth,4*depth).clip(surface.get_rect())
    body=surface.subsurface(bounds)
    mask=pg.mask.from_surface(body)
    def rim(rgb,offset):
        layer=mask.to_surface(setcolor=rgb,unsetcolor=(0,0,0,0))
        layer.blit(layer.copy(),offset,special_flags=pg.BLEND_RGBA_SUB)
        return pg.transform.box_blur(layer,max(1,depth//2))
    body.fill((0,0,0),special_flags=pg.BLEND_RGB_MULT)
    body.fill(tuple(bytes.fromhex(color)),special_flags=pg.BLEND_RGB_ADD)
    body.blit(rim((41,39,33,255),(depth,depth)),(0,0),special_flags=pg.BLEND_RGB_ADD)
    body.blit(rim((88,79,57,255),(-depth,-depth)),(0,0),special_flags=pg.BLEND_RGB_SUB)
