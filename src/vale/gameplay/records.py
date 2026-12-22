"""Registros da Pokédex (vistos, capturados) e objetivos da jornada.

Tudo é lido do progresso salvo. Nenhum objetivo guarda estado próprio, por isso um
arquivo antigo já abre com o que o jogador fez marcado.
"""
from dataclasses import dataclass
from typing import Callable
from vale.gameplay.duel import TRAINERS, beaten

SIGHT = 380     # distância em que um selvagem entra nos vistos
CONTRACTS, TEAM, VETERAN = 5, 3, 20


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


@dataclass(frozen=True)
class Goal:
    title: str
    detail: str
    count: Callable             # (feito, total)
    place: Callable = lambda g: None
    icon: str = 'map-pin'

    def done(self, g):
        have, need = self.count(g)
        return have >= need


GOALS = (
    Goal('O estojo da Lia', 'Encontre o estojo perdido no extremo norte da gruta, ao fim da Rota 1.',
         lambda g: (int(g.progress.crystal_loot or g.progress.delivered), 1), lambda g: 'Gruta dos Cristais', 'backpack'),
    Goal('Entrega no Centro', 'Leve o estojo à Enfermeira Lia, no Centro Pokémon de Pallet.',
         lambda g: (int(g.progress.delivered), 1), lambda g: 'Pallet', 'heart-pulse'),
    Goal('Uma equipe de verdade', 'Reúna três Pokémon. Enfraqueça o alvo até 30% e use a Pokébola.',
         lambda g: (min(TEAM, len(g.progress.instances)), TEAM), lambda g: 'Rota 1', 'users'),
    Goal('Insígnia Pedra', 'Vença Brock no ginásio de Pewter. Chegue com a equipe perto do nível 13.',
         lambda g: (int('pewter' in g.progress.badges), 1), lambda g: 'Pewter', 'shield'),
    Goal('Ao pé do Monte Lua', 'Siga a Rota 3 a leste de Pewter e cure a equipe no Centro do acampamento.',
         lambda g: (int('r3_camp' in g.progress.cleared), 1), lambda g: 'Acampamento do Sopé', 'triangle'),
    Goal('Luar no Monte Lua', 'Siga os braseiros pelas três galerias e encontre a Pedra da Lua.',
         lambda g: (int('lua_pedra' in g.progress.cleared), 1), lambda g: 'Monte Lua', 'moon'),
    Goal('Treinadores da estrada', 'Vença os três treinadores da Rota 3 e os dois do Monte Lua.',
         lambda g: (sum(beaten(g.progress, k) for k in TRAINERS), len(TRAINERS)),
         lambda g: 'Rota 3' if not all(beaten(g.progress, k) for k in ('nico', 'lara', 'tadeu')) else 'Monte Lua', 'swords'),
    Goal('Trabalho de campo', 'Conclua cinco contratos do mural. Eles pagam experiência e moedas.',
         lambda g: (min(CONTRACTS, g.progress.journal.finished), CONTRACTS), lambda g: None, 'footprints'),
    Goal('Parceiro veterano', 'Leve um Pokémon ao nível 20.',
         lambda g: (min(VETERAN, max(i.compute(lines())[0] for i in g.progress.instances.values())), VETERAN),
         lambda g: None, 'biceps-flexed'),
    Goal('Pokédex do Vale', 'Capture todas as espécies que vivem nos lugares do mapa.',
         lambda g: (len(local(g) & g.progress.caught), len(local(g))), missing_place, 'book-open'),
)


def lines():
    from vale.gameplay.progress import LINES
    return LINES


def current(g):
    """Primeiro objetivo em aberto, ou None quando todos terminaram."""
    return next((q for q in GOALS if not q.done(g)), None)
