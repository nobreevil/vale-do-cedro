import _bootstrap  # noqa: F401
from vale.game import *
for level,move in [(1,GUN),(16,BEAM),(36,HYDRO)]:
 for direction in range(8):
  prog=Growth();prog.switch();prog.gain(sum(100+20*i for i in range(level-1)))
  g=Game(prog,legacy=True);g.audio=lambda key:None
  g.foe=g.pet+V(180,0).rotate(45*direction)
  g.herd.depart=100
  g.action(p.K_1)
  assert g.move==move and g.pending==move.power
  for i in range(100):
   g.step(.01,V())
   assert g.hp==(100 if g.t<move.impact else 100-move.power)
   if i in (12,39,56,72):
    g.draw(False)
    assert g.companion.facing==direction
  assert g.weather.damage(move)==move.power
print('24 disparos OK')

# O arredondamento da ponta do jato não pode sair do trajeto e fechar o jogo.
from random import Random as _Random
from vale.gameplay import combat as _combat
_r, _s, _edges = _Random(1), p.Surface((400, 300)), []
while len(_edges) < 6:
    for _m in _combat.PRIMARY.values():
        _age = _r.uniform(_m.release, _m.duration)
        _dt = _m.impact - _m.release
        _lo, _hi = (_combat.unit(v / _dt) for v in (_age - _m.release - _m.sustain, _age - _m.release))
        if max(_lo + (_hi - _lo) * i / 26 for i in range(27)) > 1:
            _edges.append((_m, _age))
for _m, _age in _edges:
    _combat.primary_stream(_s, _m, V(20, 20), V(300, 200), _age, True)
print('Jato no limite OK')
