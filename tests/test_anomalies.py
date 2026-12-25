"""Testes completos da Etapa 6: Anomalias & Formas do Vale (Variantes Elementais Únicas)."""
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / 'src')]

import pygame as pg
from pygame import Vector2 as V

from vale.game import Game, ensure_display
from vale.gameplay import anomalies, tms
from vale.gameplay.progress import Growth
from vale.ui import summary
from vale.world import vale


def test_anomaly_catalog_types_and_signature_moves():
    assert len(anomalies.ANOMALIES) == 8
    for spec in anomalies.ANOMALIES:
        assert len(spec.types) == 2
        sig = anomalies.signature_skill(spec.id)
        assert sig is not None
        assert sig.name == spec.sig_name
        assert sig.move.element == spec.sig_element
        assert sig.move.power == spec.sig_power
        assert anomalies.effective_types(spec.species, spec.id) == spec.types


def test_anomaly_instance_persistence_book_and_ficha():
    with TemporaryDirectory() as td:
        ensure_display()
        pr = Growth.begin(Path(td) / 'save.json', 'pikachu')
        uid, dest = pr.add_captured('pikachu', 26, variant='pikachu_crystal', location='Fenda Anômala')
        assert dest == 'party'
        inst = pr.instances[uid]
        assert inst.variant == 'pikachu_crystal'

        # Golpe Assinatura (Raio Glacial) presente automaticamente no livro de golpes!
        book = tms.effective_book(inst, pr.form_of(uid))
        assert any(sk.name == 'Raio Glacial' and sk.move.element == 'ice' for sk in book)

        # HP máximo recebe o bônus da Variante Anômala
        normal_uid, _ = pr.add_captured('pikachu', 26, ivs=inst.ivs, nature=inst.nature)
        assert inst.vitality(26) > pr.instances[normal_uid].vitality(26)

        # Persistência no save JSON
        pr2 = Growth(Path(td) / 'save.json')
        assert pr2.instances[uid].variant == 'pikachu_crystal'

        # Render da Ficha (`summary.py`) exibindo título, tipos alterados e passiva da Anomalia
        g = Game(pr, tactical=True)
        g.book_mode = True
        vale.start(g)
        g.step(1 / 30, V())
        summary.show(g, uid)
        g.draw(show_hud=True)


def test_anomaly_rift_spawn_tracking_and_render():
    with TemporaryDirectory() as td:
        ensure_display()
        pr = Growth.begin(Path(td) / 'save.json', 'pikachu')
        pr.instances[pr.key].variant = 'pikachu_crystal'
        pr.save()
        g = Game(pr, tactical=True)
        g.book_mode = True
        vale.start(g)
        g.step(1 / 30, V())

        # Abre uma Fenda Anômala com Charizard Vulcânico no mapa
        ws = anomalies.spawn_anomaly_rift(g, 'charizard_volcanic', offset=V(145, 0))
        assert ws.variant == 'charizard_volcanic'
        assert ws.traits.get('variant') == 'charizard_volcanic'

        # Rastreamento `/` prioriza a Anomalia recém-aberta!
        assert g.stealth.start_tracking(g)
        assert g.stealth.trail is not None
        assert g.stealth.trail.spawn_ref is ws

        # Garante que todo som de golpe assinatura existe e que conjurar funciona sem erro
        audio_dir = Path(__file__).resolve().parents[1] / 'assets' / 'audio'
        for spec in anomalies.ANOMALIES:
            sig = anomalies.signature_skill(spec.id)
            assert (audio_dir / f'{sig.move.sound}.wav').exists(), f'Missing {sig.move.sound}.wav'
        g.spawns.focus(g, ws)
        g.cast(len(g.book) - 1)
        g.step(1 / 30, V())

        # Renderiza o mundo com Pikachu Cristal + Charizard Vulcânico + auras cristalinas
        g.draw(show_hud=True)


if __name__ == '__main__':
    for fn in (
        test_anomaly_catalog_types_and_signature_moves,
        test_anomaly_instance_persistence_book_and_ficha,
        test_anomaly_rift_spawn_tracking_and_render,
    ):
        fn()
        print(f'PASS {fn.__name__}')
    print('ALL VALE ANOMALIES TESTS PASSED!')
