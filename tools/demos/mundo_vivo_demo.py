"""Prévia de clãs, mercado, missões, ranking, chefes e invasões. Dois jogos num servidor temporário."""
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'tools/demos')]
from gravador import FPS
from online_demo import NAMES, Pair
from vale.game import Growth, V, p
from vale.gameplay import party
from vale.gameplay.pokemon import xp_for_level
from vale.net import protocol as net, vault
from vale.net.link import Link
from vale.net.online import Online
from vale.net.server import Host
from vale.net.world import World
from vale.paths import PREVIEWS_DIR
from vale.ui import people, realm as ui
from vale.world import vale

LOOKS = ((1, 2) + (0,) * 8, (6, 2) + (0,) * 8)


def main():
    host = Host('127.0.0.1', 0, World(seed=11, hour=13))
    world = host.server.world
    world.turn = 1e9
    world.events.next = 1e9
    do = host.loop.call_soon_threadsafe
    with Pair(PREVIEWS_DIR / 'mundo-vivo.mp4', (1100, 1396)) as rec:

        def enter(i):
            link = Link('127.0.0.1', host.port, NAMES[i], LOOKS[i], 'senha de teste', True)
            while link.status != 'on':
                time.sleep(.02)
            save = Growth.begin(None, ('charmander', 'squirtle')[i], link.save)
            save.lesson = None
            for species, level, shiny in ((('pidgey', 14, False), ('onix', 15, False), ('pikachu', 15, True)), (('geodude', 15, False), ('oddish', 13, False)))[i]:
                save.add_captured(species, level, shiny=shiny)
            save.total[save.starter] = xp_for_level(17, 5)
            save.refresh()
            save.save()
            while link.kept < 1:
                time.sleep(.02)
            g = rec.game(save)
            g.effects = True
            Online(link, NAMES[i], LOOKS[i]).start(g)
            return g

        games = nina, beto = enter(0), enter(1)

        def show(text, seconds):
            rec.both(text, games, seconds)

        def need(test, seconds, text):
            for _ in range(round(seconds * FPS)):
                rec.both(text, games, 1 / FPS)
                if test():
                    return
            raise RuntimeError(f"{text} {[g.net.realm.told for g in games]}")

        def write(g, value, text):
            for c in value:
                g.type(c)
                show(text, 2 / FPS)

        def tap(g, k, text, hold=.5):
            g.press(k)
            show(text, hold)

        def go(g, name):
            ui.turn(g, ui.NAMES.index(name) - g.net.realm.panel)

        who = {q.name: q for q in world.players.values()}
        for q in who.values():
            q.steps.allow = lambda *_: True         # a gravação leva os dois direto aos lugares
        for g, x in ((nina, -90), (beto, 90)):
            vale.arrive(g, vale.door(vale.CITIES[1][1]) + V(x, 110))
            g.veil = 0
        for q, stuff in ((who[NAMES[0]], dict(greatball=8)), (who[NAMES[1]], dict(potion=6))):
            do(lambda q=q, stuff=stuff: vault.change(world, q, vault.empty(6500, stuff), text='Moedas da demonstração.'))
        text = 'F7 abre o Mundo online'
        need(lambda: all(g.net.realm.jobs and g.progress.pack[4] > 6000 for g in games), 5, text)
        show(text, 1)

        # Clã
        nina.keydown(p.K_F7)
        show(text, 1.6)
        text = 'Fundar um clã: nome, sigla e cor'
        go(nina, 'Clã')
        show(text, 1.8)
        tap(nina, p.K_RETURN, text)
        write(nina, 'Folha Verde', text)
        tap(nina, p.K_TAB, text, .3)
        write(nina, 'fv', text)
        tap(nina, p.K_RETURN, text, .2)
        need(lambda: nina.net.realm.clan, 5, text)
        tap(nina, p.K_ESCAPE, text, .3)
        text = 'O convite sai da lista de jogadores'
        people.show(nina, beto.net.id)
        show(text, .8)
        tap(nina, p.K_b, text, 1.2)
        tap(nina, p.K_4, text, .2)
        tap(nina, p.K_ESCAPE, text, .2)
        need(lambda: people.visible(beto), 4, text)
        show(text, 1)
        people.reply(beto, people.visible(beto), True)
        need(lambda: beto.net.realm.clan, 4, text)
        text = 'Doações dão pontos, e cada nível dá mais experiência'
        beto.keydown(p.K_F7)
        go(beto, 'Clã')
        show(text, 1)
        tap(beto, p.K_d, text)
        write(beto, '1200', text)
        tap(beto, p.K_RETURN, text, .2)
        need(lambda: beto.net.realm.clan['xp'] >= 1200, 5, text)
        show(text, 2)
        tap(beto, p.K_ESCAPE, text, .2)
        show('A sigla aparece ao lado do nome', 2)

        # Mercado
        text = 'Mercado: escolha o que vender e o preço'
        nina.keydown(p.K_F7)
        go(nina, 'Mercado')
        ui.pick_sub(nina, 3)
        show(text, 1.2)
        q = nina.net.realm
        q.row = next(i for i, it in enumerate(ui.rows(nina)) if it[0] == 'mon' and nina.progress.instances[it[1]].shiny)
        show(text, 1)
        tap(nina, p.K_RETURN, text)
        write(nina, '3500', text)
        show(text, .7)
        tap(nina, p.K_RETURN, text, .2)
        need(lambda: 'Anúncio' in q.told[0], 6, text)
        show(text, 1.2)
        text = 'Qualquer jogador procura e compra'
        beto.keydown(p.K_F7)
        go(beto, 'Mercado')
        need(lambda: beto.net.realm.stall and beto.net.realm.stall['lots'], 4, text)
        show(text, 2.4)
        tap(beto, p.K_RETURN, text, .9)
        tap(beto, p.K_RETURN, text, .2)
        need(lambda: 'concluída' in beto.net.realm.told[0], 6, text)
        show(text, 1.4)
        text = 'O pagamento espera em Entregas, mesmo com o dono fora'
        ui.pick_sub(nina, 2)
        need(lambda: q.stall and q.stall['box'], 4, text)
        show(text, 2)
        tap(nina, p.K_r, text, .2)
        need(lambda: not q.box, 6, text)
        show(text, 1.2)

        # Missões, conquistas e ranking
        text = 'Três missões novas por dia'
        go(nina, 'Missões')
        card = world.feats.card(NAMES[0])
        card['jobs'][0]['have'] = card['jobs'][0]['n']
        card['jobs'][1]['have'] = 2
        card['n'].update(beat=203, catch=6, duel=2)
        do(lambda: world.feats.show(who[NAMES[0]]))
        go(beto, 'Ranking')
        show(text, 2.2)
        tap(nina, p.K_RETURN, text, 2)
        text = 'Conquistas dão moedas e títulos'
        go(nina, 'Conquistas')
        show(text, 1.4)
        nina.net.realm.row = next(i for i, a in enumerate(ui.rows(nina)) if a[0] == 'beat2')
        show(text, .8)
        tap(nina, p.K_RETURN, text, 2)
        text = 'Ranking de equipes, Pokédex, duelos, chefes, semana e clãs'
        go(nina, 'Ranking')
        show(text, 1.6)
        ui.pick_sub(nina, 5)
        ui.pick_sub(beto, 1)
        show(text, 1.8)
        for g in games:
            ui.close(g)
        show('O título aparece acima do nome', 1.6)

        # Chefe
        text = 'Chefe do mundo: um aviso aparece para todos'
        do(lambda: world.events.call('boss'))
        need(lambda: nina.net.realm.event, 4, text)
        show(text, 2)
        nina.keydown(p.K_F7)
        show(text, 2.4)
        tap(nina, p.K_RETURN, text, .4)
        nina.keydown(p.K_m)
        show('O lugar fica marcado no mapa', 2.4)
        nina.keydown(p.K_ESCAPE)

        def stage():
            for g, d in zip(games, ((-150, 70), (150, 70))):
                g.trip = None
                vale.arrive(g, V(world.events.now['den'][0].spec['home']) + V(d))
                g.veil = 0

        stage()
        world.events.now['until'] = world.t
        need(lambda: nina.net.realm.event['k'] == 'on', 4, text)
        show(text, .8)
        fallen = {}

        def play(text, seconds):
            """Os dois lutam até o evento acabar."""
            end = rec.count + seconds * FPS
            while world.events.now and rec.count < end:
                for g in games:
                    foes = [s for s in g.net.hunt.all if s.alive and world.wilds.all[s.net].spec.get('event')]
                    if not foes or g.swapping:
                        continue
                    if not g.life:
                        if g.t - fallen.setdefault((g, g.progress.key), g.t) > .8:
                            k = next((u for u in g.progress.party_uids if u != g.progress.key and g.reserve.get(u, (1,))[0] > 0), None)
                            if k:
                                party.choose(g, k)
                        continue
                    if g.spawns.selected not in foes:
                        g.spawns.focus(g, min(foes, key=lambda s: s.pos.distance_to(g.pos)))
                        g.target_locked = True
                    if g.t - g.hit > g.move.duration + .2:
                        ready = [i for i, s in enumerate(g.book) if g.progress.level >= s.level and s.move.power > 0 and not g.ready_in(s)]
                        if ready:
                            g.cast(ready[-1])
                show(text, 1 / FPS)

        play('Muita vida, e todos batem no mesmo chefe', 16)
        boss = world.events.now and world.events.now['den'][0]
        if boss:                    # encurta a luta na gravação
            boss.hp = min(boss.hp, 190)
            boss.touch()
        play('Quem ajuda leva o prêmio, sem disputar o último golpe', 25)
        assert world.events.now is None, boss
        show('Quem ajuda leva o prêmio, sem disputar o último golpe', 4)

        # Invasão
        text = 'Invasão: todos contra o bando'
        for g in games:
            g.life = g.progress.max_hp
        do(lambda: world.events.call('swarm'))
        need(lambda: nina.net.realm.event, 4, text)
        stage()
        world.events.now['until'] = world.t
        need(lambda: nina.net.realm.event['k'] == 'on', 4, text)
        world.events.now['goal'] = 8
        play(text, 30)
        assert world.events.now is None, 'a invasão não acabou'
        show('O clã também ganha pontos', 3.4)
        nina.keydown(p.K_F7)
        go(nina, 'Clã')
        show('O clã também ganha pontos', 2.6)
        assert all(not g.net.denied for g in games)
        for g in games:
            g.net.close()
    host.stop()


if __name__ == '__main__':
    main()
