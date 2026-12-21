"""A filmed walk through live game sectors. Cuts between districts use temporary saves."""

from test_clinic import Game, Growth, TemporaryDirectory, Path, p, Weather, V
from vale.world import pallet
from vale.ui.design import face
from vale.ui.title import TitleScreen


def demo(ui, cue, write, review=False, city=False, services=False, routes=False, mountains=False):
    with TemporaryDirectory() as folder:
        title = TitleScreen(audio=cue)
        title.key(p.K_RETURN)
        if ui and not review and not city:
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
        if mountains:
            from vale.world import pewter, woodlands

            cut("Floresta de Viridian  •  Arco de pedra", *woodlands.GLADE)
            tick(65)
            for point in pewter.PASS[1:]:
                go(*point)
                caption = woodlands.region(*point)
                if point in [(-1550,-7150),(-1230,-7540),pewter.PASS[-1]]:
                    tick(74)
            for key in ("pw_care","pw_shop","pw_mason","pw_museum"):
                x,y,title,*_=pewter.DOORS[key]
                go(-1370,y+130)
                go(x,y+130)
                caption = title
                go(x,y+43)
                tick(75)
                g.keydown(p.K_RETURN)
                assert g.room==key
                tick(55,V(0,-1))
                tick(27)
                g.keydown(p.K_RETURN)
                assert g.room_note or g.shop
                tick(165 if key in ("pw_mason","pw_museum") else 86)
                if g.shop:
                    g.keydown(p.K_ESCAPE)
                g.keydown(p.K_ESCAPE)
                tick(12)
                caption="Pewter"
                go(x,y+130)
                go(-1370,y+130)
            tick(60)
            return
        if routes:
            from vale.world import viridian, woodlands as woods

            cut("Rota 1  •  Campos de Pallet", -770, -910)
            for point in viridian.ROUTE[1:]:
                if point[1] < -2000:
                    caption = "Viridian"
                go(*point)
            go(*woods.APPROACH[0])
            caption = "Rota 2"
            for point in woods.APPROACH[1:] + woods.WEST_PATH[1:] + woods.EAST_PATH[-2::-1]:
                go(*point)
                caption = woods.region(*point)
                if point in (woods.FORK, woods.GLADE, (-1880,-4880), (-2210,-5510), (-555,-5340)):
                    tick(78)
            return
        if services:
            for title, key, x, y in [
                ("Pallet  •  Moinho", "mill", -4060, -365),
                ("Viridian  •  Dojo", "vr_dojo", -970, -3311),
                ("Viridian  •  Viveiro", "vr_garden", -310, -2601),
                ("Viridian  •  Centro Pokémon", "vr_care", -1770, -2601),
                ("Viridian  •  Poké Mart", "vr_shop", -970, -2601),
            ]:
                cut(title, x, y)
                tick(71)
                g.keydown(p.K_RETURN)
                assert g.room == key
                tick(56, V(0, -1))
                tick(36)
                g.keydown(p.K_RETURN)
                tick(155)
                if key == "vr_care":
                    g.keydown(p.K_p)
                    assert g.menu == "depot"
                    tick(94)
                    g.keydown(p.K_TAB)
                    tick(86)
                    g.keydown(p.K_ESCAPE)
                if g.shop:
                    g.keydown(p.K_ESCAPE)
                g.keydown(p.K_ESCAPE)
            return
        if city:
            from vale.world.viridian import ROUTE, DOORS

            def shop(key):
                nonlocal caption
                x, y, caption, *_ = DOORS["vr_" + key]
                go(x, y + 100)
                go(x, y + 49)
                tick(42)
                g.keydown(p.K_RETURN)
                assert g.room == "vr_" + key
                tick(56, V(0, -1))
                tick(37)
                g.keydown(p.K_RETURN)
                tick(145)
                if key == "guard" and "vr_task" not in g.progress.cleared:
                    g.keydown(p.K_t)
                    tick(102)
                g.keydown(p.K_ESCAPE)
                go(x, y + 100)

            cut("Pallet  •  Saída norte", -770, -478)
            tick(42)
            for point in ROUTE:
                go(*point)
                if point == ROUTE[0]:
                    caption = "Rota 1"
                if point == ROUTE[-2]:
                    caption = "Viridian  •  Portão sul"
            tick(70)
            go(-1370, -3260)
            shop("guard")
            caption = "Viridian  •  Rua do mercado"
            go(-1370, -3260)
            go(-1370, -2550)
            shop("garden")
            caption = "Viridian  •  Rua das colmeias"
            go(-46, -2550)
            go(-46, -3260)
            shop("bees")
            tick(75)
            shop("dojo")
            shop("guard")
            assert "vr_paid" in g.progress.cleared
            return
        if review:
            cut("Gruta de Pallet", 2758, -116)
            tick(127)
            go(2756, -276)
            tick(68)
            go(2756, -105)
            go(2755, 84)
            go(2760, 254)
            go(2650, 341)
            tick(84)
            caption = "Caminho do Salto"
            go(2570, 472)
            go(2200, 472)
            tick(96)
            go(1795, 478)
            tick(54)
            go(1600, 445)
            go(1390, 430)
            go(1280, 429)
            go(1170, 398)
            go(1098, 439)
            go(973, 455)
            go(893, 424)
            go(675, 413)
            caption = "Volta do pomar"
            import sys

            sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "world"))
            from valley import footpaths

            for x, y in footpaths()[1][1:]:
                go(x, y)
            tick(59)
            if ui:
                for i in range(180):
                    title.step(1 / 60)
                    title.draw(ui)
                    write()

        cut("Poente   •   Moinho", -4270, -360)
        tick(74)
        go(-4060, -360)
        visit("mill")
        caption = "Rua da Padaria"
        go(-3510, -360)
        visit("baker")
        if review:
            cut("Escola e arquivo", -2850, -349)
            go(-2610, -349)
            visit("school")
            go(-1980, -349)
            tick(45)
            return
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
