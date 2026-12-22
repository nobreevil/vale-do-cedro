"""Prévia do visual em alta definição: a mesma luta antes e depois, golpes por tipo, grupo, cidade e noite.

Uso: python tools/demos/visual_demo.py [pasta com antes.npy]
`--antes PASTA` roda na versão antiga do código e só guarda os quadros da comparação.
"""
from pathlib import Path
from random import Random
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import FPS, Recorder
from vale.game import Growth, V, p
from vale.gameplay import mob, rules
from vale.gameplay.pokemon import xp_for_level
from vale.gameplay.skills import KEYS
from vale.paths import PREVIEWS_DIR
from vale.ui import design
from vale.world import vale

COMPARE = 7     # segundos da comparação lado a lado


def scene(rec, tmp, starter, level, foes, count, seed, hour=11, place='campina'):
    pr = Growth.begin(Path(tmp) / f'{seed}.json', starter)
    pr.lesson = None
    pr.cleared.update(('tip_life', 'tip_type', 'tip_group', 'tip_swap'))
    pr.instances[starter].xp_total = pr.total[starter] = xp_for_level(level) + 40
    pr.refresh()
    g = rec.game(pr)
    g.roll, g.auto_attack, g.hour = Random(seed), True, hour
    first = next(s for s in g.spawns.spawns if s.id == place)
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


def moves(g, i, burst=9, dodge=True):
    left = [k for k, s in enumerate(g.book) if s.level <= g.progress.level and s.move.power > 0 and g.ready_in(s) <= 0
            and g.pet.distance_to(g.foe) <= s.reach]
    if g.active and left and i % burst == 0:
        g.keydown(KEYS[max(left, key=lambda k: g.book[k].move.power)])
    if dodge and g.t >= g.dodge_ready and any(0 < q.impact - g.t < .22 and not q.outside(g.pet) for q in mob.warnings(g)):
        g.dodge()


def play(rec, g, text, seconds):
    for i in range(round(seconds * FPS)):
        moves(g, i)
        rec.run(g, text, 1 / FPS)
        if not g.active:
            rec.run(g, text, 1.4)
            return


def crop(full, q):
    """Metade do quadro em volta da luta."""
    view = p.Rect(0, 0, 825, 990)
    view.center = q.x, 495
    return full.subsurface(view.clamp(full.get_rect())).copy()


def old(folder):
    """Quadros da versão antiga, na mesma luta."""
    with tempfile.TemporaryDirectory() as tmp:
        rec = Recorder(Path(tmp) / 'x.mp4')
        g = scene(rec, tmp, 'squirtle', 15, 18, 1, 3)
        for i in range(COMPARE * FPS):
            moves(g, i)
            g.step(1 / FPS, V())
            g.draw()
            p.image.save(crop(p.transform.smoothscale(g.ui, (1650, 990)), ((g.pet + g.foe) / 2 - g.cam) * 1.5), str(Path(folder) / f'{i:03d}.jpg'))


def main(folder=None):
    with tempfile.TemporaryDirectory() as tmp, Recorder(PREVIEWS_DIR / 'visual-hd.mp4') as rec:
        before = sorted(Path(folder).glob('*.jpg')) if folder else []
        if before:
            g = scene(rec, tmp, 'squirtle', 15, 18, 1, 3)
            shot = rec.shot

            def split(g, caption):
                g.draw()
                from vale.game import get_stage
                rec.frame.fill('#141518')
                rec.frame.blit(p.image.load(before[min(len(before) - 1, split.i)]), (0, 90))
                rec.frame.blit(crop(get_stage().frame, V(g.spot((g.pet + g.foe) / 2)) * 1.5), (825, 90))
                rec.frame.fill((255, 255, 255), (823, 90, 4, 990))
                design.label(rec.frame, 412, 43, 'Antes', 36, design.PAPER, title=True)
                design.label(rec.frame, 1237, 43, 'Agora', 36, design.GOLD, title=True)
                rec.push(g)
                split.i += 1
            split.i = 0
            rec.shot = split
            for i in range(len(before)):
                moves(g, i)
                rec.run(g, '', 1 / FPS)
            rec.shot = shot
        g = scene(rec, tmp, 'squirtle', 15, 18, 1, 3)
        play(rec, g, 'Ferido, o Pidgey arranca, volta e continua lutando', 26)
        for who, text, seed in (('charmander', 'Cada tipo tem o próprio efeito: fogo', 5), ('bulbasaur', 'Planta', 6), ('pikachu', 'Elétrico', 7)):
            g = scene(rec, tmp, who, 26, 48 if who == 'pikachu' else 36, 1, seed)
            play(rec, g, text, 8)
        g = scene(rec, tmp, 'squirtle', 26, 26, 3, 8)
        play(rec, g, 'Contra um grupo', 16)
        g = scene(rec, tmp, 'charmander', 24, 20, 3, 9, 21)
        play(rec, g, 'À noite', 10)
        pr = Growth.begin(Path(tmp) / 'cidade.json', 'pikachu')
        pr.lesson = None
        g = rec.game(pr)
        g.hour = 17.6
        vale.arrive(g, vale.point(15.9, 14))
        rec.walk(g, 'Personagens, casas e chão com o dobro de detalhe', (15.9, 12.2), (13, 12.5), (18.5, 12.5), (15.9, 14))
        rec.run(g, 'Personagens, casas e chão com o dobro de detalhe', 1.5)


if __name__ == '__main__':
    if '--antes' in sys.argv:
        old(sys.argv[sys.argv.index('--antes') + 1])
    else:
        main(*sys.argv[1:2])
