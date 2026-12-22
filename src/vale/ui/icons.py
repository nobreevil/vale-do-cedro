"""Ícones próprios dos menus do Vale, desenhados numa grade de 16 × 16."""
from functools import lru_cache
import pygame as p
from vale.engine.stage import shrink

COLORS = dict(k='28303c', r='e84838', R='a82c30', w='fcfcf8', g='c4ccd8', G='78869a', b='3c8cec', B='2458a8',
              y='f8d048', Y='d08c20', n='b87444', N='744428', e='50c060', E='2c7c44', c='a0e8fc', p='fcf0d0',
              P='d8c08c', o='f08c38', s='f8c898')
ART = {
    'pokedex': '''
..kkkkkkkkkkkk..
.krrrrrrrrrrrRk.
krrkkkrrrrrrrrRk
krkccwkrykerrrRk
krkbcckrrrrrrrRk
krrkkkrrrrrrrrRk
kkkkkkkkkkkkkkkk
krrkkkkkkkkrrrRk
krkwwwwwwwwkrrRk
krkwceeecwwkkkRk
krkweeeeewwkbkRk
krkEEEEEEEEkkkRk
krrkkkkkkkkrrrRk
krrrryyrrgggrrRk
.kRRRRRRRRRRRRk.
..kkkkkkkkkkkk..''',
    'bag': '''
.....kkkkkk.....
....kGkkkkGk....
...kkk....kkk...
..krrrrrrrrrrk..
.krrrrrrrrrrrRk.
.krrrrrrrrrrrRk.
.kkkkkkkkkkkkkk.
.krrrrkyykrrrRk.
kkrrrrkyykrrrRkk
krkrrrrkkrrrrkRk
krkppppppppppkRk
krkpPPPPPPPPpkRk
krkppppppppppkRk
kRkpppppppppPkRk
.kkRRRRRRRRRRkk.
..kkkkkkkkkkkk..''',
    'map': '''
................
.kkk......kkkk..
kpppkk..kkpppPk.
kpeeppkkppppbPk.
kpeeeppPpppbbPk.
kpeeeppPppbbbPk.
kppeeepPppbbPPk.
kppepppPpppppPk.
kpppprpPpppppPk.
kppprpppprpppPk.
kppppppPrrrppPk.
kpeeepppprppePk.
kpeeeepPpppeePk.
kkkppppPppppPkk.
...kkppkkppkk...
.....kk..kk.....''',
    'jobs': '''
....kkkkkkkk....
.kkkkgggGGkkkk..
kNnnkkkkkkkknnk.
knppppppppppppnk
knpkkkkkkpppppnk
knpppppppprrppnk
knpkkkkkprrrrpnk
knppppppprrrrpnk
knpkkkkkkprrppnk
knppppppppppppnk
knpkkkkppkkkkpnk
knppppppppppppnk
knpkkkkkkkppppnk
knppppppppppppnk
kNnnnnnnnnnnnnNk
.kkkkkkkkkkkkkk.''',
    'goals': '''
..kkkkkkkkkkkk..
.kbbkbbbbbbbbBk.
.kbbkbbbbbbbbBk.
gkkbkbkkkkkkbBk.
.kbbkbkwwwwkbBk.
.kbbkbkwkkwkbBk.
gkkbkbkwwwwkbBk.
.kbbkbkkkkkkbBk.
.kbbkbbbbbbbbBk.
gkkbkbbbyybbbBk.
.kbbkbbyyyybbBk.
.kbbkbbbyybbbBk.
gkkbkbbbbbbbbBk.
.kbbkbbbbbbbbBk.
.kBBkBBBBBBBBBk.
..kkkkkkkkkkkk..''',
    'gear': '''
......kkkk......
.kkk.kggGk.kkk..
kgggkkggGkkgGGk.
kgggggggggggGGk.
.kggggggggggGk..
..kgggkkkkggGk..
kkkggk....kgGkkk
kgggk......kgGGk
kgggk......kgGGk
kkkggk....kgGkkk
..kgggkkkkggGk..
.kgggggggggGGk..
kggggggggggGGGk.
kgggkkggGkkGGGk.
.kkk.kgGGk.kkk..
......kkkk......''',
    'boot': '''
....kkkkkkk.....
...kyyyyyyYk....
...kkkkkkkkk....
...knnnnnnNk....
...knnnnwwNk....
...knnnnnnNk....
...knnnnwwNk....
...knnnnnnNkk...
...knnnnnnnnNkk.
..knnnnnnnnnnnNk
.knnnnnnnnnnnnNk
.knnnnnnnnnnnNNk
.kNNNNNNNNNNNNNk
.kkkkkkkkkkkkkkk
.kGk.kGk.kGk.kGk
..k...k...k...k.''',
    'cap': '''
................
.....kkkkkk.....
...kkrrrrrrkk...
..krrrkkkkrrrk..
.krrrkwwwwkrrRk.
.krrrkwwwwkrrRk.
krrrrkwrrwkrrrRk
krrrrkwrrwkrrrRk
krrrrrkkkkrrrrRk
krrrrrrrrrrrrRRk
kkkkkkkkkkkkkkkk
kwwwwwwwwwwwwggk
.kwwwwwwwwwwggk.
..kkkkkkkkkkkk..
................
................''',
    'exit': '''
kkkkkkkkkk......
kNNNNNNNNk......
kNnnnnnnNk......
kNnnnnnnNk..kk..
kNnnnnnnNk..krk.
kNnnnnnnNkkkkrrk
kNnnnnnnNkrrrrrr
kNnnnnynNkrrrrrr
kNnnnnynNkrrrrrr
kNnnnnnnNkkkkrrk
kNnnnnnnNk..krk.
kNnnnnnnNk..kk..
kNnnnnnnNk......
kNnnnnnnNk......
kNNNNNNNNk......
kkkkkkkkkk......''',
    'play': '''
...kkk..........
...krrkk........
...krrrrkk......
...krrrrrrkk....
...krrrrrrrrkk..
...krrrrrrrrrrk.
...krrrrrrrrrrRk
...krrrrrrrrrrRk
...krrrrrrrrrRk.
...krrrrrrrRRk..
...krrrrrRRk....
...krrrRRk......
...krRRk........
...kkk..........
................
................''',
    'pc': '''
.kkkkkkkkkkkkkk.
kggggggggggggGGk
kgkkkkkkkkkkkkGk
kgkbbbbbbbbbbkGk
kgkbcwbbbrrbbkGk
kgkbwbbbrrrrbkGk
kgkbbbbbkkkkbkGk
kgkbbbbbwwwwbkGk
kgkBBBBBBwwBBkGk
kgkkkkkkkkkkkkGk
kggggggggggkegGk
.kkkkkkkkkkkkkk.
...kggGGGGGGk...
.kkkkkkkkkkkkkk.
kggkgkgkgkgkgGGk
.kkkkkkkkkkkkkk.''',
    'sun': '''
.......yy.......
.......yy.......
..yy........yy..
..yyy.kkkk.yyy..
....kkyyyykk....
....kyyyyyyk....
...kyywyyyyYk...
yy.kywyyyyyYk.yy
yy.kyyyyyyyYk.yy
...kyyyyyyYYk...
....kyyyyYYk....
....kkYYYYkk....
..yyy.kkkk.yyy..
..yy........yy..
.......yy.......
.......yy.......''',
    'moon': '''
.....kkkkk......
...kkyyyykk.....
..kyyyykk.......
.kyyyyk.........
.kyyyk......w...
kyyyYk.....www..
kyyyYk......w...
kyyyYk..........
kyyyYk..........
kyyyYyk.........
.kyyyYyk........
.kyyyyYyyk..kk..
..kyyyyYYyyyyk..
...kkyyyYYYkk...
.....kkkkkk.....
................''',
    'rain': '''
.....kkkkk......
...kkwwwwwkk....
..kwwwwwwwwwk...
.kkwwwwwwwwwwkk.
kwwwwwwwwwwwwggk
kwwwwwwwwwwwgggk
kgggggggggggggGk
.kkkkkkkkkkkkkk.
................
..b....b....b...
..b....b....b...
.bcb..bcb..bcb..
.bbb..bbb..bbb..
.....b....b.....
....bcb..bcb....
....bbb..bbb....''',
    'lock': '''
................
.....kkkkkk.....
....kggggGGk....
...kggkkkkGGk...
...kgk....kGk...
...kgk....kGk...
..kkkkkkkkkkkk..
..kyyyyyyyyyYk..
..kyyyykkyyyYk..
..kyyyykkyyyYk..
..kyyyyykyyyYk..
..kyyyykkyyyYk..
..kyyyyyyyyyYk..
..kYYYYYYYYYYk..
...kkkkkkkkkk...
................''',
    'claw': '''
...........kk...
..........kwwk..
.....kk..kwwwk..
....kwwkkwwwk...
...kwwwkwwwk....
.kkwwwkwwwk.....
kwkwwkkwwk..kk..
kwwwwkwwk..kwwk.
kwwwkwwk..kwwwk.
kwwkwwk..kwwwk..
kwkwwk..kwwwk...
kkwwk..kwwwk....
.kwk..kwwwk.....
.kk..kwwwk......
....kwwkk.......
....kkk.........''',
}


@lru_cache(64)
def art(name, size=30):
    """Ícone com contornos suavizados, no acabamento dos retratos pintados."""
    s = p.Surface((18, 18), p.SRCALPHA)
    for y, line in enumerate(ART[name].split()):
        for x, c in enumerate(line):
            if c != '.':
                s.set_at((x + 1, y + 1), '#' + COLORS[c])
    for _ in range(4):
        s = p.transform.scale2x(s)
    light = p.Surface(s.get_size(), p.SRCALPHA)
    for y in range(s.height):
        k = round(34 * (1 - y / s.height))
        light.fill((k, k, k, 0), (0, y, s.width, 1))
    s.blit(light, (0, 0), special_flags=p.BLEND_RGB_ADD)
    return shrink(s, (size, size))
