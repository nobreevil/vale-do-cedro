"""Prévia dos treinadores da Rota 3, com a música de duelo do jogo. Usa um arquivo temporário."""
from pathlib import Path
from random import Random
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import Recorder
from vale.game import p
from vale.gameplay import mob
from vale.gameplay.progress import Growth, xp_for_level
from vale.paths import PREVIEWS_DIR
from vale.world import vale


def fight(rec, g, caption, limit=60):
    """Usa o melhor golpe pronto e esquiva dos avisos, como um jogador."""
    seen = set()
    for k in range(limit * 30):
        for tg in mob.warnings(g):
            if id(tg) not in seen and 0 < tg.impact - g.t < .3:
                seen.add(id(tg))
                g.dodge()
                break
        if g.active and g.hp and k % 22 == 14:
            for i, q in sorted(enumerate(g.book), key=lambda e: -e[1].move.power * (1 + (mob.reach_of(e[1].move) is not None))):
                if q.level <= g.progress.level and q.move.power > 0 and g.ready_in(q) <= 0:
                    g.cast(i)
                    break
        rec.run(g, caption, 1 / 30)
        if not g.duel and not mob.fighting(g) and not (g.active and g.hp):
            return
    raise RuntimeError('luta longa demais')


def visit(rec, g, key, start, *captions):
    """Chega ao treinador a pé, conversa e aceita o duelo."""
    vale.arrive(g, vale.point(*start))
    g.region_until = g.expire = 0
    pos = g.residents[key][1]
    for _ in range(150):
        if vale.near(g) == key and g.pos.distance_to(pos) < 76:
            break
        rec.run(g, captions[0], 1 / 30, (pos - g.pos).normalize())
    rec.run(g, captions[0], .7)
    g.keydown(p.K_RETURN)
    rec.run(g, captions[1], 2.8)
    g.keydown(p.K_RETURN)


def prize(rec, g, caption):
    rec.run(g, caption, 2.6)
    g.keydown(p.K_RETURN)
    rec.run(g, caption, 1.6)
    while g.growing is not None:
        rec.run(g, caption, 1 / 30)
    g.life = g.progress.max_hp


def team(path, starter, level, *extra):
    pr = Growth.begin(path, starter)
    pr.lesson, pr.delivered, pr.crystal_loot = None, True, True
    pr.badges.append('pewter')
    pr.cleared.add('r3_camp')
    pr.instances[starter].xp_total = pr.total[starter] = xp_for_level(level)
    for species in extra:
        pr.add_captured(species, level)
    pr.seen.update(('spearow', 'ekans', 'jigglypuff', 'weedle', 'butterfree', 'pidgey', 'geodude', 'machop', 'zubat',
                    'paras', 'sandshrew', 'golbat', 'onix'))
    pr.refresh()
    return pr


def main():
    with Recorder(PREVIEWS_DIR / 'treinadores-rota-3.mp4') as rec:
        g = rec.game(team(rec.tmp / 'save.json', 'squirtle', 13, 'oddish', 'pidgey'))
        g.roll = Random(4)
        vale.arrive(g, vale.point(33, -55.8))
        rec.walk(g, 'Ligue o som. Na estrada toca a música da rota.', (37.8, -55.6))
        visit(rec, g, 'nico', (37.8, -55.6), 'A Pokébola marca quem ainda não foi vencido.', 'O duelo é só por convite: dá para recusar e seguir viagem.')
        fight(rec, g, 'Ao aceitar, entra a música própria dos treinadores.')
        prize(rec, g, 'Vitória: a música da rota volta de onde parou.')
        visit(rec, g, 'lara', (41, -61.4), 'Lara fica no segundo patamar da rota.', 'Lara luta em dupla.')
        fight(rec, g, 'Dois ao mesmo tempo: golpes em área acertam a dupla.')
        prize(rec, g, 'A primeira vitória rende moedas e experiência.')
        visit(rec, g, 'tadeu', (39, -66.3), 'O último fica no sopé do Monte Lua.', 'Tadeu espera perto do Centro do acampamento.')
        fight(rec, g, 'Derrotado? A equipe volta curada ao Centro mais próximo.')
        prize(rec, g, 'A revanche fica sempre aberta, sem novo prêmio.')


if __name__ == '__main__':
    main()
