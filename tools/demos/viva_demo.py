"""Prévia do cenário vivo: neblina da manhã, bandos que levantam voo, rajadas de vento e borboletas."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import FPS, Recorder, design, get_stage, p
from treinadores_demo import team
from vale.engine import alive
from vale.game import V
from vale.paths import PREVIEWS_DIR
from vale.world import vale


class Near(Recorder):
    """Mostra um recorte da cena, para os detalhes aparecerem no celular."""
    zoom, middle = 1, (825, 495)

    def shot(self, g, caption):
        g.draw()
        full = get_stage().frame
        area = p.Rect(0, 0, round(1650 / self.zoom), round(990 / self.zoom))
        area.center = self.middle
        area.clamp_ip(full.get_rect())
        self.frame.fill('#141518')
        self.frame.blit(p.transform.smoothscale(full.subsurface(area), (1650, 990)), (0, 90))
        design.label(self.frame, 825, 43, caption, 36, design.PAPER, title=True)
        self.push(g)


def flocks_near(cell, coat=None, reach=190):
    """Bandos perto do lugar que se alcançam em linha reta, a céu aberto: (centro, ponto de partida)."""
    at = vale.point(*cell)
    i, j = int(at.x // alive.GRID), int(at.y // alive.GRID)
    world, found = vale.world(), []
    for a in range(i - 5, i + 6):
        for b in range(j - 5, j + 6):
            f = alive.home(a, b)
            if f and len(f[2]) > 3 and coat in (None, f[1]):
                found.append(f)
    for f in sorted(found, key=lambda f: f[0].distance_to(at)):
        for turn in (0, 180, 20, 160, 90, 45, 135, 200, 340):
            start = f[0] + V(reach, 0).rotate(turn)
            if all(world.free(start.lerp(f[0], n / 12)) and not vale.area(start) for n in range(13)) and alive.clear(start):
                yield f[0], start
                break


def settle(g, pos, hour, seconds=5):
    vale.arrive(g, V(pos))
    for _ in range(round(seconds * FPS)):
        g.step(1 / FPS, V())
        g.hour, g.weather.next = hour, g.t + 99
    g.draw()
    g.region_until = g.expire = 0
    for _ in range(FPS // 2):
        g.step(1 / FPS, V())
        g.hour = hour
    g.expire = 0


def hold(rec, g, caption, seconds, hour, last=None, d=None):
    """Grava com a hora parada, ou correndo de `hour` até `last`."""
    n = round(seconds * FPS)
    for k in range(n):
        g.hour = hour + ((last or hour) - hour) * k / n
        g.weather.next, g.expire = g.t + 99, 0
        rec.run(g, caption, 1 / FPS, d)


def scare(rec, g, cell, before, after, hour, coat=None):
    for center, start in flocks_near(cell, coat):
        settle(g, start, hour)
        state = g.flocks.now[int(center.x // alive.GRID), int(center.y // alive.GRID)]
        others = [q for _, q, _ in g.spawns.visible(g)] + [q for _, q in g.residents.values()]
        if state['gone'] is None and all(q.distance_to(center) > 130 for q in others):      # ninguém no meio da cena
            break
    else:
        raise RuntimeError('Nenhum bando tranquilo perto')
    way = (center - g.pos).normalize()
    rec.zoom, rec.middle = 1.9, (825 + way.x * 190, 495 + way.y * 190)
    hold(rec, g, before, 3.5, hour)
    while g.pos.distance_to(center) > alive.SCARE - 4:
        hold(rec, g, before, 1 / FPS, hour, d=way)
    hold(rec, g, after, 1, hour, d=way)
    rec.zoom = 1.25
    hold(rec, g, after, 2.2, hour)
    rec.zoom = 1


def gale(rec, g, cell, caption, hour, seconds=9):
    """Começa um pouco antes da próxima rajada."""
    settle(g, vale.point(*cell), hour)
    for _ in range(FPS * 14):
        if alive.gust(g.t + 1.6, g.pos.x) > .3 > alive.gust(g.t, g.pos.x):
            break
        g.step(1 / FPS, V())
        g.hour = hour
    hold(rec, g, caption, seconds, hour)


def main():
    with Near(PREVIEWS_DIR / 'cenario-vivo.mp4') as rec:
        g = rec.game(team(rec.tmp / 'save.json', 'squirtle', 18, 'pikachu'))
        g.cursor, g.hidden = V(560, 330), True
        settle(g, vale.point(43.6, 19.4), 5.2, 1)
        hold(rec, g, 'Rota 1 ao amanhecer: a neblina chega e o sol a desfaz', 11, 5.2, 9.4)
        scare(rec, g, (12, 24), 'Pássaros ciscam pelas cidades', 'Chegue perto e o bando levanta voo', 11)
        scare(rec, g, (35, 30), 'Na costa, são gaivotas', 'E elas fogem para longe de quem as espantou', 14, 'gull')
        scare(rec, g, (43, 8), 'Nas rotas também', 'Depois eles voltam, quando o lugar esvazia', 10)
        rec.zoom, rec.middle = 1.5, (825, 495)
        gale(rec, g, vale.cell(atlas_spot('Floresta de Viridian')), 'Floresta de Viridian: a rajada passa pelas copas e pelo capim', 10)
        gale(rec, g, vale.cell(atlas_spot('Rota 24')), 'Rota 24: as folhas correm com o vento', 15)
        settle(g, atlas_spot('Rota 25'), 11)
        hold(rec, g, 'Borboletas nos campos em dia de sol', 6, 11)


def atlas_spot(name):
    from vale.ui import atlas
    return V(atlas.final(next(i for i, q in enumerate(atlas.PLACES) if q[0] == name)))


if __name__ == '__main__':
    main()
