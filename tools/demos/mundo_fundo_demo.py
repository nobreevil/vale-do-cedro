"""Prévia do pacote Progresso e mundo: andares da montanha, carreira do treinador, viajantes e terminais.

Uso: python tools/demos/mundo_fundo_demo.py [cena ...]     (sem argumento grava todas em previews/progresso-e-mundo.mp4)
Com cenas indicadas, grava cada uma em previews/progresso-e-mundo-<cena>.mp4. O progresso é temporário.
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
from vale.gameplay import bodies
from vale.gameplay.pokemon import xp_for_level
from vale.paths import PREVIEWS_DIR
from vale.ui import atlas, career
from vale.world import depths, travelers, vale


def play(rec, level, trainer, starter='squirtle', hour=11):
    pr = team(rec.tmp / f'{starter}{level}{trainer}.json', starter, level)
    pr.journal.xp = xp_for_level(trainer) + 60
    pr.pack[4], pr.pack[3] = 6400, 6
    g = rec.game(pr)
    g.hour, g.roll, g.expire, g.goals_owed = hour, Random(4), 0, None
    return g


def stand(g, x, y, side=(60, 20)):
    vale.arrive(g, vale.point(x, y))
    g.pet = g.pos + V(side)
    g.region_until = g.expire = 0
    g.calm_until = g.t + 99


def road(rec):
    g = play(rec, 14, 9, hour=10)
    text = 'Viajantes andam de cidade em cidade com o próprio Pokémon'
    q = travelers.born(0)
    # Uma ida no meio do dia: Kaio espera um pouco adiante, na beira do caminho.
    now = next(t for t in range(620, 900) if 1300 < travelers.due(q, t) < 1400 and travelers.due(q, t + 1) > travelers.due(q, t))
    g.hour = now / travelers.DAY_SECONDS * 24
    at = travelers.at(q, travelers.due(q, now) + 300) + V(0, 46)
    stand(g, *((at - vale.point(0, 0)) / 64), side=(70, 26))
    rec.run(g, text, 6)
    if key := vale.near(g):
        vale.interact(g, key)
    rec.run(g, 'Eles param, conversam e seguem viagem', 3)
    x, y, _ = vale.TERMINALS['viridian']
    stand(g, x - 1.6, y + .5)
    text = 'Terminal na rua: contratos sozinho; mercado, clãs e missões no online'
    rec.walk(g, text, (x, y + .2))
    rec.run(g, text, .8)
    g.keydown(p.K_RETURN)
    g.board_page = 9
    rec.run(g, 'Doze contratos novos, nos quatro andares da montanha', 3)
    g.board = False


def growth(rec):
    g = play(rec, 26, 14)
    stand(g, 24, 15.6)
    rec.run(g, 'O treinador sobe de nível: moedas, mais vida e corrida mais rápida', .8)
    g.earn(xp_for_level(15) - g.progress.journal.xp)
    rec.run(g, 'O treinador sobe de nível: moedas, mais vida e corrida mais rápida', 2.6)
    g.keydown(p.K_F9)
    rec.run(g, 'Vocação no nível 10: nove caminhos, cada um fortalece dois tipos', 2.2)
    for k in (p.K_LEFT, p.K_RIGHT, p.K_RIGHT, p.K_DOWN, p.K_LEFT, p.K_UP):
        g.keydown(k)
        rec.run(g, 'Vocação no nível 10: nove caminhos, cada um fortalece dois tipos', .5)
    career.pick(g, 1)
    rec.run(g, 'Vocação no nível 10: nove caminhos, cada um fortalece dois tipos', .6)
    g.keydown(p.K_RETURN)
    rec.run(g, 'A primeira escolha é de graça', 2)
    career.pick(g, 11)
    rec.run(g, 'Ofício no nível 15: melhora com a prática e prepara itens', 2.2)
    g.keydown(p.K_RETURN)
    rec.run(g, 'Ofício no nível 15: melhora com a prática e prepara itens', 1.4)
    g.keydown(p.K_p)
    rec.run(g, 'O Médico faz Poções com Frutas', 2)


def descent(rec):
    g = play(rec, 60, 48)
    stand(g, 77.2, -40.6)
    atlas.show(g)
    atlas.select(g, [q[0] for q in atlas.PLACES].index('Fornalha'))
    rec.run(g, 'O mapa agora marca destino em outro andar', 2.8)
    g.keydown(p.K_RETURN)
    rec.walk(g, 'Monte Lua: a escada desce para as Galerias Fundas', (75.4, -40.6), (74.2, -40.2))
    rec.run(g, 'Monte Lua: a escada desce para as Galerias Fundas', .5)
    vale.interact(g, 'lua_poco')
    rec.run(g, 'Galerias Fundas, níveis 22 a 34', 1.2)
    a = depths.landing('fundas:df_sobe')
    rec.walk(g, 'Galerias Fundas, níveis 22 a 34', (a[0] + .2, a[1] + 1), (105, -40.8))
    rec.run(g, 'Galerias Fundas, níveis 22 a 34', 1)
    stand(g, 104.6, -21.8)
    rec.run(g, 'Atalho: pular no buraco', 1)
    vale.interact(g, 'df_buraco')
    rec.run(g, 'Lago Cristalino, níveis 38 a 50', 3)


def lake(rec):
    g = hunt(rec, rec.tmp, 'pikachu', 46, 'lg_starmie', off=(-150, 40))
    g.progress.journal.xp = xp_for_level(46)
    g.progress.journal.vocation = 'trovao'
    battle(rec, g, 'Lago Cristalino: cada andar tem luz, música e selvagens próprios', 11)


def forge(rec):
    g = play(rec, 86, 70)
    stand(g, *depths.landing('forno:' + next(k for k in depths.FLOORS['forno'].links if k.endswith('sobe'))))
    rec.run(g, 'Fornalha, níveis 78 a 100: o fundo da montanha', 3)
    g = hunt(rec, rec.tmp, 'squirtle', 86, 'fo_magmar', off=(-150, 40))
    g.progress.journal.xp, g.progress.journal.vocation = xp_for_level(72), 'mare'
    battle(rec, g, 'Vocação Maré no nível 72: +12% nos golpes de Água', 12)


def summit(rec):
    g = play(rec, 60, 48, hour=17.3)
    f = depths.FLOORS['cume']
    x, y = depths.landing('cume:' + next(k for k in f.links if 'desce' in k))
    stand(g, x, y)
    rec.run(g, 'Cume do Monte Lua, níveis 54 a 72, a céu aberto', 4.5)
    g = hunt(rec, rec.tmp, 'charmander', 66, 'cm_fearow', off=(-140, 40), hour=17.6)
    g.progress.journal.xp, g.progress.journal.vocation = xp_for_level(50), 'brasa'
    battle(rec, g, 'Cume do Monte Lua, níveis 54 a 72, a céu aberto', 9)


def battle(rec, g, text, seconds):
    for i in range(round(seconds * FPS)):
        attack(g, i, 7)
        if bodies.nearest(g) and i % 40 == 20:
            g.keydown(p.K_e)
        if g.life < .35 * g.progress.max_hp:
            g.keydown(p.K_z)
        way = g.foe - g.pos
        rec.run(g, text, 1 / FPS, way.normalize() if g.active and way.length() > 250 else None)


SCENES = dict(road=road, growth=growth, descent=descent, lake=lake, forge=forge, summit=summit)


def main():
    names = sys.argv[1:]
    for out, scenes in [(f'progresso-e-mundo-{n}.mp4', [n]) for n in names] or [('progresso-e-mundo.mp4', SCENES)]:
        with Recorder(PREVIEWS_DIR / out) as rec:
            for n in scenes:
                SCENES[n](rec)


if __name__ == '__main__':
    main()
