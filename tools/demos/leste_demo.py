"""Prévia do leste de Kanto: Rota 4, Cerulean, Casa do Bill, rotas 5 e 6, Vermilion, S.S. Anne e os ginásios de Misty e Surge.

Uso: python tools/demos/leste_demo.py [cena ...]     (sem argumento grava todas em previews/cerulean-e-vermilion.mp4)
Com cenas indicadas, grava cada uma em previews/cerulean-e-vermilion-<cena>.mp4. O progresso é temporário.
"""
from pathlib import Path
from random import Random
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from caca_demo import attack, hunt
from gravador import FPS, Recorder
from treinadores_demo import team
from vale.game import V, p
from vale.gameplay import bodies, gym
from vale.paths import PREVIEWS_DIR
from vale.ui import atlas
from vale.world import east_rooms, vale


def play(rec, starter='squirtle', level=22, hour=10, flags=(), badges=(), extra=()):
    pr = team(rec.tmp / f'{starter}{level}{hour}{len(flags)}.json', starter, level, *extra)
    pr.cleared.update(('lua_pedra', 'tip_life', 'tip_type', 'tip_group', 'tip_swap', *flags))
    pr.badges.extend(badges)
    pr.pack[4], pr.pack[3] = 5200, 6
    g = rec.game(pr)
    g.hour, g.roll, g.expire, g.goals_owed = hour, Random(4), 0, None
    return g


def stand(g, x, y, side=(60, 16)):
    vale.arrive(g, vale.point(x, y))
    g.pet = g.pos + V(side)
    g.region_until = g.expire = 0
    g.calm_until = g.t + 60
    g._cam_pos = g._cam_target()


def fossil(rec):
    g = play(rec, hour=9)
    stand(g, 83.4, -71.7)
    text = 'No fundo do Monte Lua, Hélio achou dois fósseis. Só dá para levar um.'
    rec.run(g, text, 1.4)
    rec.walk(g, text, (82, -72.1))
    g.keydown(p.K_RETURN)
    rec.run(g, text, 1.8)
    g.keydown(p.K_RETURN)
    rec.run(g, text, 1.8)
    stand(g, -10.6, 64.4)
    text = 'A saída leste do Monte Lua dá na Rota 4'
    rec.run(g, text, .6)
    rec.walk(g, text, (-9.8, 66.6), (-6.5, 68), (-1, 68.9), sprint=True)


def cerulean(rec):
    g = play(rec, hour=10)
    stand(g, 9, 66.3)
    text = 'Cerulean, com os seus desenhos: ginásio de Misty, aquário, loja de bicicletas'
    rec.walk(g, text, (15, 66.2), (21.6, 66.2), sprint=True)
    rec.walk(g, text, (26, 63.4))
    rec.run(g, text, 1)
    text = 'As casas têm interior próprio, com tarefas e trocas'
    rec.walk(g, text, (36, 66.2), sprint=True)
    for room in ('ce_aqua', 'ce_bike', 'ce_water'):
        vale.arrive(g, vale.door(room))
        g.keydown(p.K_RETURN)
        g.indoor = V(550, 450)
        rec.run(g, text, .5)
        g.room_note = east_rooms.serve(g, p.K_RETURN)
        rec.run(g, text, 2)
        g.keydown(p.K_ESCAPE)
    stand(g, 43.4, 58.6)
    text = 'Ajude a estação de água: três válvulas espalhadas pela cidade'
    rec.walk(g, text, (43.2, 58.2))
    if vale.near(g) == 'agua_3':
        g.keydown(p.K_RETURN)
    rec.run(g, text, 1.8)


def leader(rec, key, starter, level, badges, lines, extra=()):
    """Entrada no salão, convite e a luta inteira, com esquiva nos avisos."""
    g = play(rec, starter, level, badges=badges, extra=extra)
    out = 'ce_out' if key == 'cerulean' else 've_out'
    x, y = vale.SPECIAL[out][:2]
    stand(g, x, y - 1.6)
    rec.run(g, lines[0], 1.4)
    cfg = gym.GYMS[key]
    at = vale.SPECIAL[cfg['who']][:2]
    stand(g, at[0], at[1] + 2.1)
    rec.run(g, lines[0], 1.4)
    g.pos = g.residents[cfg['who']][1] + V(0, 74)
    rec.run(g, lines[0], .2)
    vale.interact(g, cfg['who'])
    rec.run(g, lines[0], 3)
    gym.start(g, key)
    g.trial = None
    seen = None
    for i in range(FPS * 75):
        if not g.duel:
            break
        d = g.duel
        text = lines[2] if d.lane else lines[3] if g.t < d.exposed else lines[1]
        tg = g.telegraphs[-1] if g.telegraphs else None
        if tg and tg is not seen and g.t > tg.impact - .4:
            seen = tg
            if d.lane:
                way = d.lane.escape(g.pet)
                g.dodge()
                if not d.lane.outside(g.pet):
                    g.pet += way * 40
            else:
                g.dodge()
        if not g.life:
            g.keydown(p.K_p)
        if g.active and i % 7 == 0:
            ready = [n for n, s in enumerate(g.book) if s.move.power > 0 and s.level <= g.progress.level and g.ready_in(s) <= 0]
            if ready:
                g.cast(ready[i // 7 % len(ready)])
        rec.run(g, text, 1 / FPS)
    assert g.trial == 'badge', g.trial
    rec.run(g, lines[4], 3.6)


def misty(rec):
    leader(rec, 'cerulean', 'bulbasaur', 22, (), (
        'Ginásio de Cerulean: convite de Misty', 'Staryu e Starmie, níveis 20 e 23',
        'Maré: duas das três raias alagam. Esquive para a raia seca', 'Depois da onda, 50% a mais de dano',
        'Insígnia Cascata'))


def bill(rec):
    g = play(rec, hour=16, badges=('cerulean',))
    stand(g, 47.4, 58)
    text = 'Ponte Nugget: três treinadores esperam do outro lado'
    rec.walk(g, text, (52, 58.1), (57.4, 58.4), sprint=True)
    rec.run(g, text, .8)
    stand(g, 68.6, 61.8)
    text = 'Casa do Bill: conserte o teleporte e ganhe o convite do navio'
    rec.walk(g, text, (71.4, 61.4))
    g.keydown(p.K_RETURN)
    g.indoor = V(550, 450)
    for k in (p.K_RETURN, *east_rooms.ORDER):
        g.room_note = east_rooms.serve(g, k)
        rec.run(g, text, 2 if k == p.K_RETURN else 1.2)
    rec.run(g, text, 1.4)


def south(rec):
    g = hunt(rec, rec.tmp, 'charmander', 21, 'r6_brejo', off=(-150, 40), hour=11)
    for i in range(round(12 * FPS)):
        attack(g, i, 7)
        if bodies.nearest(g) and i % 40 == 20:
            g.keydown(p.K_e)
        if g.life < .35 * g.progress.max_hp:
            g.keydown(p.K_z)
        way = g.foe - g.pos
        rec.run(g, 'Onze caçadas novas nas rotas 4, 5, 6, 24 e 25, níveis 11 a 21', 1 / FPS, way.normalize() if g.active and way.length() > 250 else None)


def vermilion(rec):
    g = play(rec, hour=14, badges=('cerulean',))
    stand(g, 28, 107)
    text = 'Vermilion: porto, hotel, clube e o farol da praça'
    rec.walk(g, text, (24.8, 112), (24.6, 116.4), sprint=True)
    rec.run(g, text, .8)
    rec.walk(g, text, (25.4, 121), (30, 125.6), (36.6, 125.6), sprint=True)
    rec.run(g, text, .8)
    stand(g, 100.4, 121)
    text = 'Caverna de Diglett: atalho de volta para a Rota 2'
    rec.run(g, text, 1)
    rec.walk(g, text, (102.4, 122.4))
    rec.run(g, text, 1.4)


def surge(rec):
    leader(rec, 'vermilion', 'squirtle', 26, ('cerulean',), (
        'Ginásio de Vermilion: convite de Lt. Surge', 'Voltorb, Pikachu e Raichu, níveis 24 a 28',
        'Descarga: troque de faixa e volte antes do segundo choque', 'Depois da Descarga, 50% a mais de dano',
        'Insígnia Trovão'), extra=('diglett',))


def ship(rec):
    g = play(rec, hour=21.6, badges=('cerulean', 'vermilion'), flags=('bill_ajuda', 'bill_convite'))
    stand(g, 21, 137)
    text = 'À noite, o S.S. Anne fica aceso no porto'
    rec.run(g, text, 1)
    rec.walk(g, text, (25, 136.8))
    rec.run(g, text, 1.4)
    vale.interact(g, 'ship')
    g.indoor = V(550, 450)
    text = 'A bordo, o capitão entrega a primeira pista dos selos falsos da Silph'
    rec.run(g, text, 1)
    g.room_note = east_rooms.serve(g, p.K_RETURN)
    rec.run(g, text, 2.6)
    g.keydown(p.K_ESCAPE)
    stand(g, 26, 70, side=(56, 10))
    rec.run(g, 'Cerulean à noite', 3)
    g.hour = 10
    atlas.show(g)
    rec.run(g, 'O mapa ganhou duas folhas, Oeste e Leste. Tab troca.', 2.4)
    g.keydown(p.K_TAB)
    rec.run(g, 'O mapa ganhou duas folhas, Oeste e Leste. Tab troca.', 1.8)


SCENES = dict(fossil=fossil, cerulean=cerulean, misty=misty, bill=bill, south=south, vermilion=vermilion, surge=surge, ship=ship)


def main():
    names = sys.argv[1:]
    for out, scenes in [(f'cerulean-e-vermilion-{n}.mp4', [n]) for n in names] or [('cerulean-e-vermilion.mp4', SCENES)]:
        with Recorder(PREVIEWS_DIR / out) as rec:
            for n in scenes:
                SCENES[n](rec)


if __name__ == '__main__':
    main()
