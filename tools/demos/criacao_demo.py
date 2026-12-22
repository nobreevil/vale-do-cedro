"""Prévia da Etapa 3: itens equipados, atributos, creche, ovos, contratos, prêmios e controle nos menus.

Uso: python tools/demos/criacao_demo.py
"""
from pathlib import Path
from random import Random
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import Recorder
from vale import controls
from vale.game import Growth, V, p
from vale.gameplay import gear
from vale.gameplay.pokemon import xp_for_level
from vale.paths import PREVIEWS_DIR
from vale.ui import focus, interface as ux, jobs, nursery, osk, shop, summary
from vale.world import vale

IVS = ('hp', 'atk', 'def', 'sp_atk', 'sp_def', 'speed')


def main():
    with tempfile.TemporaryDirectory() as tmp, Recorder(PREVIEWS_DIR / 'criacao-e-itens.mp4') as rec:
        pr = Growth.begin(Path(tmp) / 'jornada.json', 'squirtle')
        pr.lesson, pr.crystal_loot, pr.delivered = None, True, True
        pr.cleared.update(('tip_life', 'tip_type', 'tip_group', 'tip_swap', 'vr_task', 'vr_seed'))
        pr.instances['squirtle'].xp_total = pr.total['squirtle'] = xp_for_level(14) + 60
        pr.instances['squirtle'].ivs.update(hp=27, speed=24, sp_atk=30)
        one, _ = pr.add_captured('pikachu', 12, ivs=dict(zip(IVS, (31, 30, 22, 31, 25, 31))), nature='Tímido')
        two, _ = pr.add_captured('pikachu', 9, ivs=dict(zip(IVS, (12, 31, 28, 14, 31, 20))), nature='Dócil')
        for k in ('pidgey', 'geodude', 'oddish'):
            pr.add_captured(k, 9, rng=Random(4))
        slot = gear.slots()
        pr.pack[4] = 6000
        for k in ('leftovers', 'charcoal', 'quick_claw', 'everstone', 'scope_lens'):
            pr.pack[slot[k]] = 1
        pr.refresh()
        g = rec.game(pr)
        g.roll = Random(6)
        records_seen = {q for q in ('estojo', 'entrega', 'equipe')}
        g.goals_known = records_seen

        def hold(text, seconds, at=None):
            if at is not None:
                g.cursor = V(p.Rect(at).center)
            rec.run(g, text, seconds)

        def tap(text, r, after=1.):
            hold(text, .7, r)
            g.click(V(p.Rect(r).center), 1)
            hold(text, after)

        # ----- itens
        vale.arrive(g, vale.point(43, -8))
        hold('Etapa 3', 1.2)
        text = 'O Mart vende itens que o Pokémon carrega na luta'
        g.open_shop()
        hold(text, .8)
        tap(text, shop.TAB_GEAR, 1.2)
        g.keydown(p.K_DOWN)
        hold(text, .5)
        g.keydown(p.K_RETURN)
        hold(text, 1.2)
        g.keydown(p.K_ESCAPE)
        text = 'Equipe pela mochila com um clique'
        g.bag, g.bag_tab = True, 2
        hold(text, 1)
        for k in ('leftovers', 'mystic_water'):
            tap(text, next(r for q, _, r in ux.bag_gear(g) if q == k), 1.2)
        g.bag = False
        text = 'IV de Vida e de Velocidade agora valem: mais vida e recarga mais curta'
        summary.show(g)
        hold(text, 3.4)
        text = 'O item também se troca pela ficha'
        g.keydown(p.K_i)
        hold(text, 2)
        g.keydown(p.K_ESCAPE)
        g.keydown(p.K_ESCAPE)

        # ----- creche
        text = 'Creche no Viveiro de Viridian'
        g.pos = vale.door('vr_garden') + V(0, 20)
        g.keydown(p.K_RETURN)
        hold(text, 1.6)
        for _ in range(60):
            if g.indoor.y <= 425:
                break
            rec.run(g, text, 1 / 30, V(0, -1))
        g.keydown(p.K_RETURN)
        hold(text, 1)
        text = 'Escolha um par do mesmo grupo'
        for uid in (one, two):
            tap(text, nursery.cell(nursery.listed(g).index(uid)), 1.1)
        tap(text, nursery.MAIN, 1.6)
        g.keydown(p.K_ESCAPE)
        text = 'O par fica passeando na sala enquanto você joga'
        hold(text, 3.4)
        pr.nursery['left'] = 0
        text = 'Depois de alguns minutos, o ovo espera no balcão (tempo encurtado)'
        hold(text, 2.2)
        g.keydown(p.K_RETURN)
        hold(text, 1.2)
        tap('O filhote herda 3 dos 6 IVs dos pais', nursery.MAIN, 2.4)
        g.keydown(p.K_ESCAPE)
        g.keydown(p.K_ESCAPE)
        g.veil = 0
        text = 'O ovo choca com a sua caminhada'
        g.bag, g.bag_tab = True, 3
        hold(text, 2.4)
        g.bag = False
        pr.eggs[0]['left'] = 330
        for _ in range(300):
            if g.birth:
                break
            way = (_ // 40) % 2
            rec.run(g, text, 1 / 30, V(1 if way else -1, .25 if way else -.25))
        assert g.birth
        hold('Nasceu!', 6.4)
        g.keydown(p.K_RETURN)

        # ----- contratos e prêmios
        text = 'Contratos novos até o Monte Lua'
        g.board = True
        g.board_page = 0
        hold(text, .8)
        for i in (5, 6, 7):
            tap(text, jobs.tab(i), 1.1)
        g.board = False
        text = 'Cada objetivo tem um prêmio para receber'
        g.keydown(p.K_j)
        hold(text, 1.4)
        for _ in range(3):
            g.keydown(p.K_RETURN)
            hold(text, 1.4)
            g.keydown(p.K_ESCAPE)
            g.keydown(p.K_j)
            hold(text, .5)
        g.keydown(p.K_ESCAPE)

        # ----- controle
        focus.pad = True

        def pad(text, *keys, wait=.34):
            for k in keys:
                at = g.steer(k)
                if at:
                    g.cursor = V(at)
                rec.run(g, text, wait)

        text = 'Controle em todos os menus: o direcional escolhe e A confirma'
        g.steer(p.K_ESCAPE)
        hold(text, .8)
        pad(text, p.K_DOWN, p.K_DOWN, p.K_RETURN, wait=.5)
        hold(text, .6)
        text = 'Para escrever, um teclado aparece na tela'
        if g.summary is None:
            g.paused = False
            summary.show(g)
        g.keydown(p.K_n)
        rec.run(g, text, .5)
        pad(text, p.K_DOWN)
        for c in ('shift', 'F', 'a', 'i', 's', 'c', 'a'):
            want = next(r for r, name, t in osk.keys() if (t if name == 'type' else name) == c)
            for _ in range(24):
                if focus.at == want:
                    break
                d = V(want.center) - V(focus.at.center)
                k = (p.K_RIGHT if d.x > 0 else p.K_LEFT) if abs(d.x) > 30 and abs(d.y) < 30 else p.K_DOWN if d.y > 0 else p.K_UP
                pad(text, k, wait=.1)
            focus.at = want
            pad(text, p.K_RETURN, wait=.2)
        pad(text, controls.DONE)
        focus.pad = False
        hold(text, 2)


if __name__ == '__main__':
    main()
