"""Registros da Pokédex (vistos, capturados) e objetivos da jornada.

Tudo é lido do progresso salvo. Nenhum objetivo guarda estado próprio, por isso um
arquivo antigo já abre com o que o jogador fez marcado.
"""
from dataclasses import dataclass
from typing import Callable
from vale.gameplay import gear
from vale.gameplay.duel import BRIDGE, TRAINERS, beaten
from vale.world import depths
from vale.world.east_rooms import FOSSILS, SEALS, VALVES

SIGHT = 380     # distância em que um selvagem entra nos vistos
CONTRACTS, TEAM, VETERAN, ROUNDS, ELITE = 5, 3, 20, 15, 50


def hidden(g, species):
    """Espécie que o jogador ainda não encontrou. A equipe de simulação conhece todas."""
    return bool(g.progress.starter) and species not in g.progress.seen


def note(g, species):
    pr = g.progress
    if not pr.starter or species in pr.seen:
        return False
    pr.seen.add(species)
    pr.save()
    if g.expire <= g.t and not g.active:
        from vale.catalog import get_catalog
        g.msg(f"Novo registro na Pokédex   •   {get_catalog().species[species]['name']}")
    return True


def tick(g, dt):
    """Meio segundo entre buscas por selvagens novos em volta de Kaio."""
    if not g.progress.starter or g.room or g.area or g.paused:
        return
    if not (g.active or g.window()) and g.t >= getattr(g, 'goals_at', 0):
        g.goals_at = g.t + 2.5
        remind(g)
    g.sight_wait -= dt
    if g.sight_wait > 0:
        return
    g.sight_wait = .5
    from vale.world.east import inside
    near = [(sp.species, sp.pos) for sp in g.spawns.spawns if sp.alive and sp is not g.spawns.selected]
    if g.hp and not g.caught:
        near.append((g.target_info()[0], g.foe))
    for species, pos in near:
        if pos.distance_to(g.pos) < SIGHT and inside(pos) == inside(g.pos):
            note(g, species)


def where(g, species):
    """Lugares e meios de encontrar a espécie nesta versão do Vale."""
    from vale.catalog import get_catalog
    from vale.gameplay.boss import BOSS_SPECS
    from vale.gameplay.evolution import LEVEL_EVOS, STONE_EVOS, STONES
    from vale.gameplay.fishing import WATER_POOL
    from vale.ui.atlas import PLACES, dwellers
    out = []
    for i, place in enumerate(PLACES):
        found = dwellers(g, i).get(species)
        if found:
            out.append(f'{place[0]} (Nv. {found[0]} a {found[1]})')
    out += [f'Pesca nível {row[3]}' for row in WATER_POOL if row[0] == species]
    if any(row['species'] == species for row in BOSS_SPECS):
        out.append('Encontro Alfa')
    names = get_catalog().species
    for base, rule in LEVEL_EVOS.items():
        if rule['to'] == species:
            out.append(f"evolução de {names[base]['name']} no Nv. {rule['level']}")
    for base, rules in STONE_EVOS.items():
        out += [f"evolução de {names[base]['name']} com {STONES[stone]['name']}"
                for stone, to in rules.items() if to == species]
    return out


def local(g):
    """Espécies que vivem nos lugares do mapa."""
    from vale.ui.atlas import PLACES, dwellers
    return {name for i in range(len(PLACES)) for name in dwellers(g, i)}


def missing_place(g):
    """Lugar do mapa com mais espécies que faltam capturar."""
    from vale.ui.atlas import PLACES, dwellers
    left = [len(set(dwellers(g, i)) - g.progress.caught) for i in range(len(PLACES))]
    return PLACES[left.index(max(left))][0] if max(left) else None


def next_floor(g):
    """Primeiro andar ainda não visitado, do mais fácil ao mais difícil."""
    return next((f.name for f in sorted(depths.FLOORS.values(), key=lambda f: f.level) if 'andar_' + f.key not in g.progress.cleared), None)


def next_seal(g):
    flags = g.progress.cleared
    return 'Monte Lua' if 'selo_lua' not in flags else 'Casa do Bill' if 'bill_convite' not in flags else 'Porto de Vermilion'


@dataclass(frozen=True)
class Goal:
    title: str
    detail: str
    count: Callable             # (feito, total)
    place: Callable = lambda g: None
    icon: str = 'map-pin'
    key: str = ''
    coins: int = 0
    items: tuple = ()           # (posição na mochila, quantidade)

    def done(self, g):
        have, need = self.count(g)
        return have >= need


ROAD = tuple(k for k in TRAINERS if k not in BRIDGE)
GOALS = (
    Goal('O estojo da Lia', 'Encontre o estojo perdido no extremo norte da gruta, ao fim da Rota 1.',
         lambda g: (int(g.progress.crystal_loot or g.progress.delivered), 1), lambda g: 'Gruta dos Cristais', 'backpack', 'estojo', 0, ((1, 2),)),
    Goal('Entrega no Centro', 'Leve o estojo à Enfermeira Lia, no Centro Pokémon de Pallet.',
         lambda g: (int(g.progress.delivered), 1), lambda g: 'Pallet', 'heart-pulse', 'entrega', 150, ((3, 3),)),
    Goal('Uma equipe de verdade', 'Reúna três Pokémon. Derrote o selvagem e lance a Pokébola no corpo.',
         lambda g: (min(TEAM, len(g.progress.instances)), TEAM), lambda g: 'Rota 1', 'users', 'equipe', 0, ((gear.slots()['silk_scarf'], 1),)),
    Goal('Insígnia Pedra', 'Vença Brock no ginásio de Pewter. Chegue com a equipe perto do nível 13.',
         lambda g: (int('pewter' in g.progress.badges), 1), lambda g: 'Pewter', 'shield', 'pedra', 300, ((gear.slots()['hard_stone'], 1),)),
    Goal('Ao pé do Monte Lua', 'Siga a Rota 3 a leste de Pewter e cure a equipe no Centro do acampamento.',
         lambda g: (int('r3_camp' in g.progress.cleared), 1), lambda g: 'Acampamento do Sopé', 'triangle', 'sope', 0, ((5, 3),)),
    Goal('Luar no Monte Lua', 'Siga os braseiros pelas três galerias e encontre a Pedra da Lua.',
         lambda g: (int('lua_pedra' in g.progress.cleared), 1), lambda g: 'Monte Lua', 'moon', 'luar', 0, ((gear.slots()['everstone'], 1),)),
    Goal('Treinadores da estrada', 'Vença os três treinadores da Rota 3 e os dois do Monte Lua.',
         lambda g: (sum(beaten(g.progress, k) for k in ROAD), len(ROAD)),
         lambda g: 'Rota 3' if not all(beaten(g.progress, k) for k in ('nico', 'lara', 'tadeu')) else 'Monte Lua', 'swords',
         'estrada', 500, ((gear.slots()['muscle_band'], 1),)),
    Goal('Pedra que guarda história', 'Ajude Hélio no fundo do Monte Lua e escolha um dos dois fósseis.',
         lambda g: (int(any(k in g.progress.cleared for k in FOSSILS)), 1), lambda g: 'Monte Lua', 'moon', 'fossil', 0, ((gear.slots()['quick_claw'], 1),)),
    Goal('Insígnia Cascata', 'Vença Misty no ginásio de Cerulean. Chegue com a equipe perto do nível 20.',
         lambda g: (int('cerulean' in g.progress.badges), 1), lambda g: 'Cerulean', 'shield', 'cascata', 900, ((5, 4),)),
    Goal('Água limpa em Cerulean', 'Fale na estação de água e abra as três válvulas da cidade.',
         lambda g: (sum(k in g.progress.cleared for k in VALVES), len(VALVES)), lambda g: 'Cerulean', 'footprints', 'agua', 400, ((1, 4),)),
    Goal('Desafio da Ponte Nugget', 'Vença os três treinadores depois da ponte, ao norte de Cerulean.',
         lambda g: (sum(beaten(g.progress, k) for k in BRIDGE), len(BRIDGE)), lambda g: 'Rota 24', 'swords', 'ponte', 900, ((gear.slots()['wise_glasses'], 1),)),
    Goal('O teleporte do Bill', 'Conserte a máquina do Bill, a leste da ponte, e ganhe o convite do navio.',
         lambda g: (int('bill_convite' in g.progress.cleared), 1), lambda g: 'Casa do Bill', 'star', 'bill', 300, ((6, 1),)),
    Goal('Insígnia Trovão', 'Vença Lt. Surge no ginásio de Vermilion. Chegue com a equipe perto do nível 25.',
         lambda g: (int('vermilion' in g.progress.badges), 1), lambda g: 'Vermilion', 'shield', 'trovao', 1500, ((6, 3),)),
    Goal('Selos falsos da Silph', 'Ache o selo falso no Monte Lua, no registro do S.S. Anne e no cais.',
         lambda g: (sum(k in g.progress.cleared for k in SEALS), len(SEALS)), next_seal, 'book-open', 'selos', 1500, ((gear.slots()['black_glasses'], 1),)),
    Goal('Trabalho de campo', 'Conclua cinco contratos do mural. Eles pagam experiência e moedas.',
         lambda g: (min(CONTRACTS, g.progress.journal.finished), CONTRACTS), lambda g: None, 'footprints', 'campo', 0, ((gear.slots()['amulet_coin'], 1),)),
    Goal('Um ovo na estrada', 'Deixe um par na creche do Viveiro de Viridian e ande com o ovo até nascer.',
         lambda g: (int('egg' in g.progress.cleared), 1), lambda g: 'Viridian', 'egg', 'ovo', 0, ((gear.slots()['destiny_knot'], 1),)),
    Goal('Parceiro veterano', 'Leve um Pokémon ao nível 20.',
         lambda g: (min(VETERAN, max(i.compute(lines())[0] for i in g.progress.instances.values())), VETERAN),
         lambda g: None, 'biceps-flexed', 'veterano', 0, ((gear.slots()['lucky_egg'], 1),)),
    Goal('Mural em dia', 'Conclua quinze contratos em qualquer lugar do Vale.',
         lambda g: (min(ROUNDS, g.progress.journal.finished), ROUNDS), lambda g: None, 'star', 'mural', 400, ((gear.slots()['scope_lens'], 1),)),
    Goal('Vocação e ofício', 'Escolha uma vocação no nível 10 de treinador e um ofício no nível 15. Tecla F9.',
         lambda g: (bool(g.progress.journal.vocation) + bool(g.progress.journal.craft), 2), lambda g: None, 'star', 'carreira', 800, ((5, 5),)),
    Goal('Por dentro da montanha', 'Pise nos quatro andares além do Monte Lua: Galerias, Lago, Cume e Fornalha.',
         lambda g: (sum('andar_' + k in g.progress.cleared for k in depths.FLOORS), len(depths.FLOORS)), next_floor, 'triangle', 'andares', 3000, ((6, 5),)),
    Goal('Treinador de elite', 'Chegue ao nível 50 de treinador.',
         lambda g: (min(ELITE, g.progress.journal.level), ELITE), lambda g: None, 'shield', 'elite', 6000, ((6, 10), (2, 5))),
    Goal('Pokédex do Vale', 'Capture todas as espécies que vivem nos lugares do mapa.',
         lambda g: (len(local(g) & g.progress.caught), len(local(g))), missing_place, 'book-open',
         'pokedex', 1500, ((gear.slots()['leftovers'], 1), (6, 5))),
)


def lines():
    from vale.gameplay.progress import LINES
    return LINES


def current(g):
    """Primeiro objetivo em aberto, ou None quando todos terminaram."""
    return next((q for q in GOALS if not q.done(g)), None)


# ----- prêmios ---------------------------------------------------------------
def owed(g, q):
    """Objetivo concluído com prêmio ainda por receber."""
    return bool(g.progress.starter) and q.key not in g.progress.claimed and q.done(g)


def prize(q):
    from vale.catalog import get_catalog
    names = get_catalog().item_names
    return ', '.join(([f'{q.coins} moedas'] if q.coins else []) + [names[i] if n == 1 else f'{n}× {names[i]}' for i, n in q.items])


def claim(g, q):
    """Entrega o prêmio uma única vez."""
    if not owed(g, q):
        return False
    pr = g.progress
    pr.claimed.add(q.key)
    pr.pack[4] += q.coins
    for i, n in q.items:
        pr.pack[i] += n
    pr.save()
    return True


def remind(g):
    """Avisa no campo quando um objetivo acaba de ser concluído."""
    now = {q.key for q in GOALS if owed(g, q)}
    known, g.goals_owed = getattr(g, 'goals_owed', None), now
    if known is None:
        return
    if new := next((q for q in GOALS if q.key in now - known), None):
        g.msg(f'Objetivo concluído   •   {new.title}   •   J    Receber prêmio')
        g.audio('won')
