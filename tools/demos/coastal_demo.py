"""A filmed walk through live game sectors. Cuts between districts use temporary saves."""

from test_clinic import Game, Growth, TemporaryDirectory, Path, p, Weather, V
from vale.world import pallet
from vale.ui.design import face
from vale.ui.title import TitleScreen


def demo(ui, cue, write):
    with TemporaryDirectory() as folder:
        title = TitleScreen(audio=cue)
        title.key(p.K_RETURN)
        if ui:
            for i in range(156):
                title.step(1 / 60)
                title.draw(ui)
                write()
        g = Game(Growth.begin(Path(folder) / "walk.json", "pikachu"), tactical=True)
        g.weather = Weather(10)
        g.hour = 14
        g.audio = cue
        g.cursor = V(0, 320)
        g.herd.depart = g.wait = 1000

        def cut(label, x, y):
            nonlocal caption
            caption = label
            g.pos = V(x, y)
            g.pet = g.pos - V(48, -12)
            g.footsteps = []
            g._cam_pos = g._cam_target()

        def tick(n, d=V()):
            for _ in range(n):
                g.step(1 / 60, d)
                if ui:
                    g.draw(False)
                    words = face(24, True).render(caption, True, "#f9efc6")
                    badge = p.Surface((words.width + 34, 47), p.SRCALPHA)
                    p.draw.rect(
                        badge, (12, 31, 50, 230), badge.get_rect(), border_radius=12
                    )
                    badge.blit(words, (17, 8))
                    ui.blit(badge, (20, 18))
                    write()

        def go(x, y):
            for i in range(1100):
                d = V(x, y) - g.pos
                if d.length() < 2.5:
                    return
                tick(1, d)
            raise AssertionError((x, y, g.pos))

        def visit(key):
            g.keydown(p.K_RETURN)
            assert g.room == key, (key, g.pos, g.room)
            tick(49, V(0, -1))
            g.keydown(p.K_RETURN)
            tick(113)
            g.keydown(p.K_ESCAPE)

        caption = ""
        cut("Poente   •   Moinho", -4270, -360)
        tick(74)
        go(-4060, -360)
        visit("mill")
        caption = "Rua da Padaria"
        go(-3510, -360)
        visit("baker")
        cut("Farol de Pallet", -4430, 190)
        tick(69)
        go(-3590, 190)
        tick(26)
        cut("Porto   •   Armazém", -2520, 178)
        go(-3020, 188)
        caption = "Píer dos pescadores"
        go(-3020, 744)
        tick(158)
        cut("Escola e arquivo", -2800, -344)
        go(-1900, -344)
        tick(28)
        cut("Laboratório de Carvalho", -1450, -349)
        go(-892, -349)
        tick(30)
        cut("Casa de Kaio", -1420, 187)
        go(-780, 187)
        caption = "Feira e cais"
        go(-366, 187)
        tick(25)
        cut("Praça de Pallet", 178, -355)
        go(692, -355)
        tick(57)
        caption = "Centro Pokémon"
        tick(160, V(0, -1))
        assert g.area == "hall"
        tick(170)
        tick(185, V(0, 1))
        assert not g.area
        caption = "Ponte da trilha"
        go(693, 430)
        tick(54)
        caption = "Campina e bosque"
        go(1390, 430)
        go(1600, 445)
        go(1800, 478)
        tick(48)
        caption = "Cachoeira do Salto"
        go(2210, 478)
        tick(158)
        go(2570, 478)
        go(2660, 345)
        go(2751, 259)
        caption = "Gruta de Pallet"
        go(2760, 172)
        go(2758, 69)
        go(2842, -48)
        go(2863, -138)
        tick(95)
