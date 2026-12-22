"""Atributos que valem de verdade e itens equipados, no jogo e no servidor."""
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'src')]
import pygame as p
from pygame import Vector2 as V

from vale.catalog import get_catalog
from vale.game import Game, ensure_display
from vale.gameplay import economy, gear, rules
from vale.gameplay.pokemon import PokemonInstance, default_ivs
from vale.gameplay.progress import Growth
from vale.net import ledger
from vale.ui import gear_icons, interface as ux, summary
from vale.ui.shop import PokeMart
from vale.world import vale

ensure_display()
cat = get_catalog()

# IV e natureza mexem na vida e no ritmo; o IV 15 é neutro.
def made(hp=15, speed=15, nature='Dócil', held=None):
    return PokemonInstance(uid='a', line='pidgey', xp_total=0, ivs=default_ivs(15) | dict(hp=hp, speed=speed), nature=nature, held=held)

assert made(31).vitality(20) > made(15).vitality(20) > made(0).vitality(20)
assert made().tempo() == 1 and made(speed=31).tempo() < 1 < made(speed=0).tempo()
assert .9 < made(speed=31).tempo() and made(speed=0).tempo() < 1.1
assert made(held='quick_claw').tempo() < made().tempo()
assert made(held='vital_belt').vitality(20) > made().vitality(20)
back = PokemonInstance.from_dict(made(held='charcoal').to_dict())
assert back.held == 'charcoal'

# Todo item da tabela tem efeito, preço, ícone e texto.
assert len(gear.slots()) == 39
for k, i in gear.slots().items():
    q = cat.items[i]
    assert q['price'] > 0 and q['description'] and q['effect']
    assert gear_icons.icon(k, 40).get_bounding_rect().w > 18, k
    assert dict(economy.SELL_ITEMS).get(i) == (None if 'mega' in q['effect'] else q['price'] // 2)

# O item certo aumenta só o golpe do tipo dele.
assert gear.power('charcoal', 'fire', 'special') > 1 == gear.power('charcoal', 'water', 'special')
assert gear.power('muscle_band', 'normal', 'physical') > 1 == gear.power('muscle_band', 'normal', 'special')

with TemporaryDirectory() as d:
    path = Path(d) / 'save.json'
    pr = Growth.begin(path, 'squirtle')
    g = Game(pr, tactical=True)
    g.book_mode = True
    vale.start(g)
    slot = gear.slots()
    assert not gear.equip(pr, pr.key, 'mystic_water')[0]        # não está na mochila
    pr.pack[slot['mystic_water']] = pr.pack[slot['vital_belt']] = 1
    top = pr.max_hp
    assert gear.equip(pr, pr.key, 'mystic_water')[0] and not pr.pack[slot['mystic_water']]
    assert Growth(path).instance().held == 'mystic_water'
    # Trocar devolve o anterior e o Cinto Vital aumenta a vida na hora.
    assert summary.equip(g, pr.key, 'vital_belt')
    assert pr.pack[slot['mystic_water']] == 1 and pr.max_hp > top
    g.life = pr.max_hp
    assert summary.equip(g, pr.key, None) and g.life == pr.max_hp == top
    # Em combate o item não muda.
    g.active = True
    assert not summary.equip(g, pr.key, 'vital_belt') and pr.instance().held is None
    g.active = False

    # Restos recuperam vida com o tempo e param na pausa.
    pr.instance().held = 'leftovers'
    g.life = top - 9
    for _ in range(150):
        g.step(1 / 30, V())
    assert g.life > top - 9
    g.paused, life = True, g.life
    for _ in range(150):
        g.step(1 / 30, V())
    assert g.life == life
    g.paused = False
    # Ovo da Sorte e Moeda Amuleto.
    pr.instance().held = 'lucky_egg'
    was = pr.instance().xp_total
    g.earn(100)
    assert pr.instance().xp_total - was == 120
    g.growing = None
    pr.instance().held = 'amulet_coin'
    was = economy.coins(pr)
    economy.collect_loot(g, economy.LootDrop(V(g.pos), 0, coins=40))
    assert economy.coins(pr) == was + 50
    # Pedra Eterna segura a evolução.
    pr.instance().held = None
    pr.pack[slot['everstone']] = 1
    assert gear.equip(pr, pr.key, 'everstone')[0]
    pr.gain(40000)
    assert pr.level > 16 and pr.form == 'squirtle' == Growth(path).form

    # Mart: aba própria, compra pelo teclado e venda pela metade.
    pr.pack[4] = 1200
    mart = PokeMart(g)
    mart.key(p.K_TAB)
    assert mart.tab == 2 and len(mart._entries()) == 26
    mart.key(p.K_DOWN)
    mart.key(p.K_RETURN)
    assert pr.pack[slot['mystic_water']] == 2 and economy.coins(pr) == 0
    mart.go(1)
    names = [e[1] for e in mart._entries()]
    assert slot['mystic_water'] in names and slot['charcoal'] not in names
    assert economy.sell_item(pr, slot['mystic_water'])[0] and economy.coins(pr) == 600

    # Mochila e ficha: clique equipa e a lista mostra o item em uso primeiro.
    g.bag, g.bag_tab = True, 2
    rows = ux.bag_gear(g)
    assert rows[0][0] == 'everstone'
    r = next(r for k, _, r in rows if k == 'mystic_water')
    ux.bag_click(g, V(r.center))
    assert pr.instance().held == 'mystic_water'
    g.bag = False
    summary.show(g)
    g.keydown(p.K_i)
    g.draw()
    assert summary.options(g)[0] is None
    g.keydown(p.K_RETURN)
    assert pr.instance().held is None and g.summary.pick is None
    # Sem a Pedra Eterna, a evolução guardada vem no próximo nível.
    assert pr.form == 'squirtle'
    pr.gain(9000)
    assert pr.form == 'blastoise'
    g.keydown(p.K_ESCAPE)
    assert g.summary is None

    # Soltar devolve o item.
    uid, _ = pr.add_captured('pidgey', 5)
    pr.pack[slot['charcoal']] = 1
    gear.equip(pr, uid, 'charcoal')
    pr.store_to_box(uid, 0)
    assert pr.release(uid)[0] and pr.pack[slot['charcoal']] == 1

# O servidor confere o item, e o equipado conta como posse.
new = Growth.begin(None, 'pikachu')
data = new.payload()
assert not ledger.sound(data) and ledger.fresh(data)
bad = new.payload()
bad['instances'][0]['held'] = 'espada'
assert ledger.sound(bad)
rich = new.payload()
rich['instances'][0]['held'] = 'charcoal'
assert not ledger.sound(rich) and not ledger.fresh(rich)
moved = new.payload()
moved['pack'][gear.slots()['charcoal']] = 1
assert not ledger.excess(moved, rich, 0) and not ledger.excess(rich, moved, 0)
# Personagem guardado antes dos itens novos é completado.
old = new.payload()
old['pack'], old['vault'] = old['pack'][:9], old['vault'][:9]
for k in ('eggs', 'nursery', 'claimed'):
    old.pop(k)
assert ledger.sound(old) and not ledger.sound(ledger.renew(old))
# Dano, vida e recarga usam o item também nas contas do servidor.
a = rules.Fighter(new.payload()['instances'][0])
b = rules.Fighter(rich['instances'][0] | dict(held='quick_claw'))
assert b.tempo < a.tempo == 1
print('gear ok')
