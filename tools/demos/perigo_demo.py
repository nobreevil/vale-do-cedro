"""Prévia de Kaio sem Pokémon de pé: é atacado, esquiva, foge e, se cair, perde algo. Usa um arquivo temporário."""
from pathlib import Path
from random import Random
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import FPS, Recorder
from vale.game import Growth, V
from vale.gameplay import economy, mob
from vale.gameplay.pokemon import xp_for_level
from vale.paths import PREVIEWS_DIR


def main():
    with tempfile.TemporaryDirectory() as tmp, Recorder(PREVIEWS_DIR / 'perigo.mp4') as rec:

        def scene(count, seed):
            pr = Growth.begin(Path(tmp) / f'{seed}.json', 'squirtle')
            pr.lesson = None
            pr.pack[economy.COIN_IDX] = 1240
            pr.instances['squirtle'].xp_total = pr.total['squirtle'] = xp_for_level(8) + 70
            pr.refresh()
            g = rec.game(pr)
            g.roll, g.auto_attack = Random(seed), False
            first = next(s for s in g.spawns.spawns if s.id == 'campina')
            pack = [first] + [s for s in g.spawns.spawns if s is not first and s.species in ('rattata', 'oddish')][:count - 1]
            base = first.pos.copy()
            for i, sp in enumerate(pack):
                sp.pos = base + V(20 * (i % 2), (0, 80, -80)[i])
                sp.home = sp.ai.home = sp.pos.copy()
                sp.ai.trail = [sp.home.copy()]
            g.pet = base + V(-120, 0)
            g.pos = g.pet + V(-70, 20)
            g.spawns.focus(g, first)
            g.target_locked = g.active = True
            g.expire = 0
            for sp in pack[1:]:
                mob.enter(g, sp)
            g._cam_pos = g._cam_target()
            g.life, g.next = 8, g.t + .8
            return g

        def until(g, text, test, seconds=25, way=None):
            for _ in range(round(seconds * FPS)):
                if test():
                    return
                rec.run(g, text, 1 / FPS, way() if way else None)
            raise RuntimeError(text)

        def flee(g):
            away = (g.pos - g.foe).normalize()
            return next((q for q in (away.rotate(a) for a in (0, 30, -30, 60, -60, 90, -90)) if g.field.free(g.pos + q * 34)), away)

        g = scene(1, 3)
        until(g, 'O último Pokémon da equipe está quase caindo', lambda: not g.life)
        until(g, 'Sem Pokémon de pé, o selvagem ataca você', lambda: g.vigor < 100)
        rec.run(g, 'Sem Pokémon de pé, o selvagem ataca você', 1)
        for _ in range(2):
            until(g, 'Espaço esquiva', lambda: any(not q.resolved and q.impact - g.t < .3 for q in g.telegraphs))
            g.dodge()
            rec.run(g, 'Espaço esquiva', 1)
        g.sprint = True
        until(g, 'Correr para longe faz o selvagem desistir', lambda: not g.active, way=lambda: flee(g))
        g.sprint = False
        rec.run(g, 'Fora de perigo, a sua vida volta aos poucos', 9)

        g = scene(3, 8)
        until(g, 'Contra um grupo é mais difícil', lambda: not g.life)
        until(g, 'Contra um grupo é mais difícil', lambda: g.whiteout_age is not None, 60)
        until(g, 'Se cair, perde 10% das moedas e parte da experiência', lambda: g.whiteout_age is None)
        rec.run(g, 'Você acorda no Centro Pokémon, com a equipe curada', 5)


if __name__ == '__main__':
    main()
