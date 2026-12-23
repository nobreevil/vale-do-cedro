"""Prévia da interface: abertura, luta contra grupo, mochila, Pokédex, ficha, pausa, mapa, PC e ginásio. Usa um arquivo temporário."""
from pathlib import Path
from random import Random
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src'))
from vale.game import Game, V, p, ensure_display, get_ui, get_stage
from vale.gameplay import economy, party
from vale.gameplay.progress import Growth, xp_for_level
from vale.paths import PREVIEWS_DIR
from vale.settings import Settings
from vale.ui import box, design, interface as ux
from vale.ui.title import TitleScreen
from vale.world import vale, village

FPS = 30
OUT = PREVIEWS_DIR / 'interface-do-vale.mp4'


def main():
    ensure_display()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'save.json'
        pipe = subprocess.Popen(
            ['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1100x720', '-r', str(FPS), '-i', '-',
             '-c:v', 'libx264', '-preset', 'fast', '-crf', '19', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(OUT)], stdin=subprocess.PIPE)
        frame = p.Surface((1100, 720))
        hand = V(700, 400)

        def write(ui, caption):
            frame.fill('#141518')
            frame.blit(ui, (0, 60))
            tip = hand + V(0, 60)
            shape = [tip + V(q) for q in ((0, 0), (0, 19), (5, 15), (9, 23), (12, 21), (8, 13), (14, 13))]
            p.draw.polygon(frame, '#ffffff', shape)
            p.draw.polygon(frame, '#101010', shape, 2)
            design.label(frame, 550, 29, caption, 24, design.PAPER, title=True)
            pipe.stdin.write(p.image.tobytes(frame, 'RGB'))

        def move(draw, to, caption, seconds=.55):
            a = hand.copy()
            n = int(seconds * FPS)
            for i in range(1, n + 1):
                k = i / n
                hand.update(a.lerp(V(to), k * k * (3 - 2 * k)))
                draw(caption)

        # Abertura e escolha do inicial
        Growth.begin(path, 'charmander').save()
        title = TitleScreen(path, Settings(Path(tmp) / 'cfg.json'))

        def intro(caption):
            title.step(1 / FPS)
            title.pointer(hand)
            title.draw(get_ui(), hand)
            write(get_stage().still(), caption)

        for _ in range(60):
            intro('Nova abertura')
        move(intro, title.button_rect(1).center, 'Nova abertura')
        title.click(hand)
        title.key(p.K_RETURN)
        for i in range(4):
            move(intro, title.pick_rect(i).center, 'Escolha do primeiro parceiro')
            title.click(hand)
            for _ in range(24):
                intro('Escolha do primeiro parceiro')

        # Jornada de demonstração
        pr = Growth.begin(path, 'charmander')
        pr.lesson, pr.delivered = None, True
        pr.total['charmander'] = pr.instances['charmander'].xp_total = xp_for_level(15) + 60
        for line in ('pikachu', 'pidgey', 'geodude', 'oddish', 'eevee', 'staryu', 'rattata', 'gastly', 'caterpie'):
            pr.add_captured(line, 11)
        pr.refresh()
        economy.add_coins(pr, 900)
        pr.pack[1], pr.pack[2] = 4, 2
        g = Game(pr, tactical=True)
        g.audio = lambda *_: None
        g.roll = Random(3)
        vale.start(g)
        g.life = pr.max_hp
        g.expire = 0

        def live(caption, d=V()):
            g.cursor = hand
            g.step(1 / FPS, d)
            g.draw()
            write(g.ui, caption)

        def hold(caption, seconds, d=V()):
            for _ in range(int(seconds * FPS)):
                live(caption, d)

        def tap(rect, caption, wait=1.):
            move(live, p.Rect(rect).center, caption)
            g.click(hand, 1)
            hold(caption, wait)

        vale.arrive(g, vale.point(43, -8))
        g.expire = 0
        hold('Explorando: equipe, minimapa e atalhos', 2, V(0, 1))
        move(live, ux.tray_rect('bag').center, 'Atalhos clicáveis, com a tecla no canto')
        hold('Atalhos clicáveis, com a tecla no canto', .8)

        # Luta contra três selvagens
        sp = next(q for q in g.spawns.spawns if q.id == 'r1_campo')
        g.pet = sp.pos + V(-125, 0)
        g.pos = g.pet + V(-60, 20)
        pack = [sp] + sorted((q for q in g.spawns.spawns if q is not sp and q.species in ('pidgey', 'rattata')), key=lambda q: q.pos.distance_to(sp.pos))[:2]
        for i, q in enumerate(pack):
            q.pos = sp.pos + V([0, 60, 40][i], [0, 66, -70][i])
            q.home = q.ai.home = q.pos.copy()
            q.route = [q.pos.copy()]
            q.waypoint = 0
            q.level = 9
            q.hp = q.max_hp = 90
            q.actor.look(V(-1, 0))
        g.folded = False
        g.auto_attack = False
        g.spawns.focus(g, sp)
        g.target_locked = True
        g.hero.look(V(1, 0))
        g._cam_pos = g._cam_target()
        g.expire = 0
        hold('Na luta, os atalhos dão lugar aos golpes', 1)
        move(live, ux.move_rect(1, ux.places(g)).center, 'Descrição do golpe ao passar o mouse')
        hold('Descrição do golpe ao passar o mouse', 1.6)
        g.click(hand, 1)
        move(live, (700, 300), 'Alvo, equipe e lista de batalha sempre à vista')
        for i in (0, 2, 3, 1, 0):
            g.cast(i)
            hold('Alvo, equipe e lista de batalha sempre à vista', 1.25)
        tap(ux.action_rect(1, ux.places(g)), 'Poção direto na barra ou com Z', 1.2)
        for q in pack:
            q.hp = 0 if q is not g.spawns.selected else q.hp
        vale.arrive(g, vale.point(43, -8))
        g.active = g.target_locked = False
        g.bar_time = 0
        g.expire = 0
        g.counter = False

        # Janelas rápidas
        g.keydown(p.K_i)
        for r in [r for _, r in ux.bag_item_rects()[:2]] + [ux.bag_ball_rects()[1][1]]:
            move(live, r.center, 'Mochila em grade, com a descrição ao lado')
            hold('Mochila em grade, com a descrição ao lado', .7)
        tap(ux.bag_tab_rects()[1][1], 'Pedras de evolução', 1)
        g.keydown(p.K_ESCAPE)

        # Telas cheias
        g.keydown(p.K_TAB)
        hold('Pokédex em tela cheia, na cor do tipo', 1.6)
        for form in ('pikachu', 'geodude', 'oddish', 'gastly'):
            ux.dex_select(g, tuple(ux.DEX).index(form))
            hold('Pokédex em tela cheia, na cor do tipo', 1.1)
        move(live, ux.dex_skill(1).center, 'Clique em um golpe para ver o efeito')
        g.click(hand, 1)
        hold('Clique em um golpe para ver o efeito', 1.3)
        g.keydown(p.K_ESCAPE)
        g.keydown(p.K_y)
        hold('Ficha do Pokémon', 1.8)
        g.keydown(p.K_RIGHT)
        hold('Ficha do Pokémon', 1.4)
        g.keydown(p.K_ESCAPE)
        g.keydown(p.K_ESCAPE)
        hold('O menu de pausa agora leva a todas as telas', 1.2)
        from vale.ui import hub
        for i in range(1, 5):
            move(live, hub.row(i).center, 'O menu de pausa agora leva a todas as telas', .3)
        g.click(hand, 1)
        hold('Mapa do Vale', 2)
        g.keydown(p.K_ESCAPE)
        g.keydown(p.K_j)
        hold('Objetivos', 1.6)
        g.keydown(p.K_ESCAPE)
        g.keydown(p.K_l)
        hold('Contratos', 1.6)
        g.keydown(p.K_ESCAPE)
        g.open_shop()
        hold('Loja', 1.6)
        g.keydown(p.K_ESCAPE)

        # PC e Enfermeira Lia
        village.change(g, 'hall', 550, 380, 6)
        g.keydown(p.K_RETURN)
        hold('Conversas sem caixa, com o retrato solto na cena', 2)
        g.keydown(p.K_ESCAPE)
        g.menu, g.row, g.page, g.tab = 'depot', 0, 0, 0
        hold('PC em grade, com a equipe ao lado', 1)
        n = village._depot_list(g).index(next(u for u in village._depot_list(g) if u in pr.stored))
        tap(box.cell(n), 'PC em grade, com a equipe ao lado', 1)
        tap(box.mate(5), 'PC em grade, com a equipe ao lado', .6)
        tap(box.STORE, 'Guardar e retirar com um clique', 1.2)
        g.menu = None
        g.area = None

        # Ginásio
        vale.arrive(g, vale.point(43, -8))
        g.trial = 'offer'
        hold('Convite do ginásio', 2.4)
        g.trial = 'badge'
        hold('Insígnia conquistada', 2.4)
        pipe.stdin.close()
        assert pipe.wait() == 0
    print('Prévia:', OUT)


if __name__ == '__main__':
    main()
