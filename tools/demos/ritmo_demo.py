"""Prévia do combate contínuo: golpes em sequência, ataque básico dos dois lados, esquiva e grupo. Usa um arquivo temporário."""
from pathlib import Path
from random import Random
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import FPS, Recorder
from vale.game import Growth, V
from vale.gameplay import mob, rules
from vale.gameplay.pokemon import xp_for_level
from vale.gameplay.skills import KEYS
from vale.paths import PREVIEWS_DIR


def main():
    with tempfile.TemporaryDirectory() as tmp, Recorder(PREVIEWS_DIR / 'ritmo.mp4') as rec:

        def scene(starter, level, foes, count, seed):
            pr = Growth.begin(Path(tmp) / f'{seed}.json', starter)
            pr.lesson = None
            pr.cleared.update(('tip_life', 'tip_type', 'tip_group', 'tip_swap')) if isinstance(pr.cleared, set) else None
            pr.instances[starter].xp_total = pr.total[starter] = xp_for_level(level) + 40
            pr.refresh()
            g = rec.game(pr)
            g.roll, g.auto_attack = Random(seed), True
            first = next(s for s in g.spawns.spawns if s.id == 'campina')
            pack = [first] + [s for s in g.spawns.spawns if s is not first and s.species in ('rattata', 'pidgey')][:count - 1]
            base = first.pos + V(-150, 40)
            for i, sp in enumerate(pack):
                sp.pos = base + V(20 * (i % 2), (0, 80, -80)[i])
                sp.home = sp.ai.home = sp.pos.copy()
                sp.ai.trail = [sp.home.copy()]
                sp.level, sp.max_hp = foes, rules.wild_top(foes)
                sp.hp = sp.max_hp
            g.pet = base + V(-150, 0)
            g.pos = g.pet + V(-70, 20)
            g.spawns.focus(g, first)
            g.target_locked = g.active = True
            g.expire, g.life, g.next = 0, pr.max_hp, g.t + .9
            for sp in pack[1:]:
                mob.enter(g, sp)
            g._cam_pos = g._cam_target()
            return g

        def play(g, text, seconds, cast=True, dodge=False, burst=False):
            for i in range(round(seconds * FPS)):
                left = [k for k, s in enumerate(g.book) if s.level <= g.progress.level and s.move.power > 0 and g.ready_in(s) <= 0
                        and g.pet.distance_to(g.foe) <= s.reach]
                if g.active and cast and left and (not burst or i % 9 == 0):
                    g.keydown(KEYS[max(left, key=lambda k: g.book[k].move.power)])
                if dodge and g.t >= g.dodge_ready and any(0 < q.impact - g.t < .22 and not q.outside(g.pet) for q in mob.warnings(g)):
                    g.dodge()
                rec.run(g, text, 1 / FPS)
                if not g.active:
                    rec.run(g, text, 1.2)
                    return

        g = scene('squirtle', 15, 18, 1, 3)
        play(g, 'Sem usar golpes, os dois trocam ataques básicos', 5, cast=False)
        play(g, 'Aperte as teclas em seguida: os golpes saem um atrás do outro', 14, burst=True)
        g = scene('charmander', 24, 27, 1, 5)
        play(g, 'O selvagem também emenda golpes e anda em volta', 16, dodge=True)
        g = scene('bulbasaur', 22, 14, 3, 8)
        play(g, 'Contra um grupo, golpes em área e esquiva', 24, dodge=True)


if __name__ == '__main__':
    main()
