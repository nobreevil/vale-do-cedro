import tempfile
import _bootstrap  # noqa: F401
from vale.game import *
g=Game(legacy=True)
g.hour=23.99
g.step(1,V())
assert 0<g.hour<.01
g.action(p.K_ESCAPE);h=g.hour;g.step(.1,V());assert g.hour==h
g.action(p.K_ESCAPE)
strip=p.Surface((1100,660))
for j,h in enumerate([8,18.1,19.2,22]):
 g.hour=h;g.draw()
 strip.blit(p.transform.smoothscale(g.screen,(550,330)),(550*(j%2),330*(j//2)))
p.image.save(strip, str(Path(tempfile.gettempdir())/'horas.png'))
from vale.engine.lighting import sky,Lighting,forest_audio
assert sky(0)==sky(24)
assert forest_audio(23)==(0,1)
assert forest_audio(12)==(1,0)
g=Game(legacy=True)
g.hour=22
g.action(p.K_1)
for i in range(106):
 g.step(1/30,V())
 if i in (0,10,20,30,79,88,98):g.draw()
assert g.life==105 and g.hp==72
g.action(p.K_F8)
g.draw()
assert not g.effects
mix_forest(g.hour)
print("Luz e combate OK")
