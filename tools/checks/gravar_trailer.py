"""Gera o Trailer Oficial de Gameplay de Vale do Cedro (~43s) usando 100% cenas reais do jogo + trilha sonora."""
import math
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src')]

import pygame as pg
from pygame import Vector2 as V

from vale.game import Game, ensure_display
from vale.gameplay import anomalies
from vale.gameplay.progress import Growth
from vale.ui import interface as ux, summary
from vale.world import vale

OUT_VIDEO = ROOT / 'previews' / 'vale-do-cedro-trailer-oficial.mp4'
OUT_VIDEO.parent.mkdir(parents=True, exist_ok=True)
W, H = 1100, 660
FPS = 30


def _ease(k: float) -> float:
    k = max(0.0, min(1.0, k))
    return k * k * (3.0 - 2.0 * k)


def _letterbox(surf: pg.Surface, bar_h: int = 44, alpha: int = 215):
    if bar_h <= 0:
        return
    bar = pg.Surface((W, bar_h), pg.SRCALPHA)
    bar.fill((6, 10, 18, alpha))
    surf.blit(bar, (0, 0))
    surf.blit(bar, (0, H - bar_h))


def _lower_third(surf: pg.Surface, tag: str, title: str, progress: float):
    """Faixa cinematográfica Tactical Glass no canto inferior ou topo com entrada/saída suave."""
    a_in = _ease(progress / 0.16) if progress < 0.16 else 1.0
    a_out = _ease((1.0 - progress) / 0.18) if progress > 0.82 else 1.0
    vis = min(a_in, a_out)
    if vis <= 0.02:
        return
    bh = 56
    bw = min(560, max(340, ux.width(title, 22, True) + 56))
    ov = pg.Surface((bw, bh), pg.SRCALPHA)
    ov.fill((8, 15, 25, round(212 * vis)))
    pg.draw.rect(ov, (94, 230, 255, round(155 * vis)), (0, 0, bw, bh), 1)
    pg.draw.rect(ov, (94, 230, 255, round(240 * vis)), (0, 0, 4, bh))
    ux.label(ov, 16, 16, tag.upper(), 11, ux.CYAN, 'midleft', True)
    ux.label(ov, 16, 37, title, 20, ux.PAPER, 'midleft', True)
    ov.set_alpha(round(255 * vis))
    dx = round((1.0 - a_in) * -28)
    surf.blit(ov, (26 + dx, 24))


def _title_card(title: str, subtitle: str, footer: str, t_norm: float, bg_surf: pg.Surface | None = None) -> pg.Surface:
    """Cartão de título cinematográfico em Tactical Glass sobre cena real desfocada/escurecida."""
    s = pg.Surface((W, H))
    if bg_surf is not None:
        # Desfoque suave por downsample + upsample
        tiny = pg.transform.smoothscale(bg_surf, (W // 4, H // 4))
        s.blit(pg.transform.smoothscale(tiny, (W, H)), (0, 0))
        veil = pg.Surface((W, H), pg.SRCALPHA)
        veil.fill((6, 11, 20, 198))
        s.blit(veil, (0, 0))
    else:
        s.fill((7, 13, 22))

    # Brilho radial ciano sutil no centro
    glow = pg.Surface((W, H), pg.SRCALPHA)
    for r, a in ((280, 16), (190, 22), (110, 28)):
        pg.draw.ellipse(glow, (94, 230, 255, a), (W // 2 - r * 1.6, H // 2 - r * 0.55, r * 3.2, r * 1.1))
    s.blit(glow, (0, 0))

    _letterbox(s, 46, 235)
    a_in = _ease(t_norm / 0.22) if t_norm < 0.22 else 1.0
    a_out = _ease((1.0 - t_norm) / 0.22) if t_norm > 0.78 else 1.0
    vis = min(a_in, a_out)

    layer = pg.Surface((W, H), pg.SRCALPHA)
    line_w = round(420 * _ease(min(1.0, t_norm * 2.2)))
    if line_w > 4:
        pg.draw.line(layer, (94, 230, 255, 220), (W // 2 - line_w // 2, H // 2 - 44), (W // 2 + line_w // 2, H // 2 - 44), 2)
        pg.draw.line(layer, (244, 199, 98, 200), (W // 2 - line_w // 3, H // 2 + 46), (W // 2 + line_w // 3, H // 2 + 46), 1)
    ux.label(layer, W // 2, H // 2 - 12, title, 56, ux.PAPER, 'center', True, True)
    ux.label(layer, W // 2, H // 2 + 28, subtitle, 19, ux.CYAN, 'center', True)
    if footer:
        ux.label(layer, W // 2, H // 2 + 72, footer, 15, ux.SOFT, 'center')
    layer.set_alpha(round(255 * vis))
    s.blit(layer, (0, 0))
    return s


def _blend(a: pg.Surface, b: pg.Surface, k: float) -> pg.Surface:
    out = a.copy()
    fb = b.copy()
    fb.set_alpha(round(255 * _ease(k)))
    out.blit(fb, (0, 0))
    return out


def _setup_game(td: Path, hour: float = 11.2) -> Game:
    pr = Growth.begin(td / 'save.json', 'pikachu')
    pr.lesson = None
    pr.instances[pr.key].variant = 'pikachu_crystal'
    pr.add_captured('blastoise', 42)
    pr.add_captured('charizard', 45)
    pr.add_captured('gengar', 40)
    pr.add_captured('snorlax', 39)
    pr.add_captured('dragonite', 48)
    pr.save()
    g = Game(pr, tactical=True)
    g.book_mode = True
    g.hour = hour
    vale.start(g)
    g.step(1 / FPS, V())
    return g


def record_clips() -> list[list[pg.Surface]]:
    clips: list[list[pg.Surface]] = []

    # ---- ATO 1: Abertura em Pallet ensolarada + Logo Vale do Cedro (5.5s) ----
    with TemporaryDirectory() as td:
        g = _setup_game(Path(td), hour=10.8)
        g.region_until = 0.0
        # Deixa a praça limpa e viva caminhando com Pikachu
        c1 = []
        for i in range(105):
            mv = V(0.55, 0.12) if i < 65 else V(0.15, -0.2)
            g.step(1 / FPS, mv)
            show_hud = i >= 55
            g.draw(show_hud=show_hud)
            fr = g.screen.copy()
            if not show_hud:
                _letterbox(fr, 44, 210)
            else:
                _lower_third(fr, 'Mundo Aberto 2.5D', 'Bem-vindo ao Vale do Cedro', (i - 55) / 50)
            c1.append(fr)
        # Cartão de título sobre a última cena real
        last_bg = c1[-1].copy()
        title_frames = [
            _title_card('VALE DO CEDRO', 'O RPG POKÉMON DE PC — REINVENTADO', '152 Pokémon de Kanto • Combate Action-RPG • Mundo Vivo', i / 68, last_bg)
            for i in range(68)
        ]
        clips.append(c1)
        clips.append(title_frames)

    # ---- ATO 2: Modo Synchro (Controle Direto + Dash + Raio Glacial) (6.0s) ----
    with TemporaryDirectory() as td:
        g = _setup_game(Path(td), hour=14.2)
        ws = anomalies.spawn_anomaly_rift(g, 'charizard_volcanic', offset=V(150, -10))
        g.spawns.focus(g, ws)
        g.target_locked = True
        for _ in range(32):
            g.step(1 / FPS, V())
        g.synchro.toggle(g)
        c2 = []
        for i in range(165):
            if i == 25:
                g.synchro.dash(g, V(1.0, -0.25))
            if i == 55:
                g.cast(len(g.book) - 1)  # Raio Glacial!
            if i == 95:
                g.synchro.dash(g, V(-0.6, 0.7))
            if i == 118:
                g.cast(0)
            mv = V(0.65, -0.1) if i < 45 else V(-0.35, 0.45) if i < 110 else V(0.4, -0.15)
            g.step(1 / FPS, mv)
            g.draw(show_hud=True)
            fr = g.screen.copy()
            _lower_third(fr, 'Modo Synchro', 'Controle Direto, Dash & Esquiva Perfeita', i / 165)
            c2.append(fr)
        clips.append(c2)

    # ---- ATO 3: Modo Dupla + Ultimate Combinado (6.0s) ----
    with TemporaryDirectory() as td:
        g = _setup_game(Path(td), hour=16.0)
        ws1 = anomalies.spawn_anomaly_rift(g, 'charizard_volcanic', offset=V(145, -15))
        anomalies.spawn_anomaly_rift(g, 'gengar_lunar', offset=V(165, 85))
        g.spawns.focus(g, ws1)
        g.target_locked = True
        g.duo.gauge = 100.0
        for _ in range(30):
            g.step(1 / FPS, V())
        c3 = []
        for i in range(165):
            if i == 18:
                g.duo.trigger(g)  # Invoca Blastoise em Dupla!
            if i == 68:
                g.duo.gauge = 100.0
                g.duo.trigger(g)  # Ultimate Combinado: Tempestade Abissal!
            if i == 115:
                g.cast(1)
            g.step(1 / FPS, V(0.25, 0.05) if i < 60 else V())
            g.draw(show_hud=True)
            fr = g.screen.copy()
            _lower_third(fr, 'Modo Dupla', '2 Pokémon Simultâneos + Ultimates Combinados', i / 165)
            c3.append(fr)
        clips.append(c3)

    # ---- ATO 4: Anomalias & Formas do Vale + Ficha Y (5.5s) ----
    with TemporaryDirectory() as td:
        g = _setup_game(Path(td), hour=18.2)
        ws_c = anomalies.spawn_anomaly_rift(g, 'charizard_volcanic', offset=V(145, -18))
        anomalies.spawn_anomaly_rift(g, 'blastoise_abyssal', offset=V(-135, -10))
        anomalies.spawn_anomaly_rift(g, 'gengar_lunar', offset=V(150, 95))
        g.spawns.focus(g, ws_c)
        g.target_locked = True
        for _ in range(28):
            g.step(1 / FPS, V())
        c4 = []
        for i in range(95):
            g.step(1 / FPS, V(0.18, 0.0) if i < 40 else V())
            g.draw(show_hud=True)
            fr = g.screen.copy()
            _lower_third(fr, 'Anomalias do Vale', 'Variantes Elementais, Auras & Golpes Assinatura', i / 95)
            c4.append(fr)
        summary.show(g)
        for i in range(60):
            g.draw(show_hud=True)
            fr = g.screen.copy()
            _lower_third(fr, 'Ficha & Progressão', 'Tipagem Alterada, Passivas & Memória de Batalha', i / 60)
            c4.append(fr)
        clips.append(c4)

    # ---- ATO 5: Caçada Tática (Furtividade, Rastreamento & Armadilha) (4.5s) ----
    with TemporaryDirectory() as td:
        g = _setup_game(Path(td), hour=15.0)
        anomalies.spawn_anomaly_rift(g, 'gengar_lunar', offset=V(190, 20))
        for _ in range(30):
            g.step(1 / FPS, V())
        g.stealth.start_tracking(g)
        g.stealth.toggle_crouch(g)
        c5 = []
        for i in range(125):
            if i == 55:
                g.stealth.use_tool(g)
            g.step(1 / FPS, V(0.55, 0.08) if i < 85 else V())
            g.draw(show_hud=True)
            fr = g.screen.copy()
            _lower_third(fr, 'Caçada Tática', 'Furtividade, Pegadas Elementais & Armadilhas', i / 125)
            c5.append(fr)
        clips.append(c5)

    # ---- ATO 6: Acampamento Portátil com toda a Equipe (4.0s) ----
    with TemporaryDirectory() as td:
        g = _setup_game(Path(td), hour=18.8)
        for _ in range(10):
            g.step(1 / FPS, V())
        g.camp.toggle(g)
        c6 = []
        for i in range(115):
            if i == 45:
                g.camp.pet_team(g)
            g.step(1 / FPS, V())
            g.draw(show_hud=True)
            fr = g.screen.copy()
            _lower_third(fr, 'Acampamento & Cozinha', 'Solte os 6 Pokémon, Cure & Cozinhe Buffs', i / 115)
            c6.append(fr)
        clips.append(c6)

    # ---- ATO 7: Rancho Vivo / Base Secreta (4.0s) ----
    with TemporaryDirectory() as td:
        from vale.gameplay import ranch as ranch_mod
        g = _setup_game(Path(td), hour=11.0)
        for sp in ('bulbasaur', 'geodude', 'pikachu', 'squirtle'):
            g.progress.add_captured(sp, 25)
        g.ranch.toggle(g)
        for st in ranch_mod.STATIONS:
            g.ranch.assign_next(g, st.id)
        c7 = []
        for i in range(110):
            g.ranch.tick(g, 1.5)
            g.draw(show_hud=True)
            fr = g.screen.copy()
            _lower_third(fr, 'Rancho Vivo', 'Sua Base Secreta com Produção & Forja de Pedras', i / 110)
            c7.append(fr)
        clips.append(c7)

    # ---- ATO 8: Cartão Final Épico (4.0s) ----
    end_bg = clips[2][-1].copy()
    outro = [
        _title_card(
            'VALE DO CEDRO',
            'SYNCHRO • DUPLA • ANOMALIAS • CAÇADA • RANCHO VIVO',
            'github.com/nobreevil/vale-do-cedro  •  UI Tactical Glass PC',
            i / 105,
            end_bg,
        )
        for i in range(105)
    ]
    clips.append(outro)
    return clips


def main():
    ensure_display()
    print('Gravando cenas reais do jogo em HD...')
    clips = record_clips()

    # Monta sequência final com crossfade suave de 10 frames entre cada ato
    XFADE = 10
    timeline: list[pg.Surface] = []
    for idx, clip in enumerate(clips):
        if idx == 0:
            timeline.extend(clip)
        else:
            prev_tail = timeline[-XFADE:]
            timeline = timeline[:-XFADE]
            for j in range(XFADE):
                timeline.append(_blend(prev_tail[j], clip[j], (j + 1) / (XFADE + 1)))
            timeline.extend(clip[XFADE:])

    total_frames = len(timeline)
    dur_s = total_frames / FPS
    print(f'Total de frames montados: {total_frames} ({dur_s:.1f}s @ {FPS}fps)')

    # Codifica vídeo bruto primeiro
    raw_mp4 = OUT_VIDEO.with_suffix('.raw.mp4')
    cmd_v = [
        'ffmpeg', '-y', '-f', 'rawvideo', '-vcodec', 'rawvideo',
        '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
        '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
        '-crf', '19', '-preset', 'medium', str(raw_mp4),
    ]
    proc = subprocess.Popen(cmd_v, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    for fr in timeline:
        proc.stdin.write(pg.image.tobytes(fr, 'RGB'))
    proc.stdin.close()
    proc.wait()

    # Mistura trilha sonora real do jogo: cidade.ogg (intro 0-6s) -> batalha.ogg (ação 6s-fim) com fade suave!
    intro_ogg = ROOT / 'assets' / 'audio' / 'cidade.ogg'
    battle_ogg = ROOT / 'assets' / 'audio' / 'batalha.ogg'
    if intro_ogg.exists() and battle_ogg.exists():
        fade_out_start = max(1.0, dur_s - 2.6)
        fc = (
            f"[1:a]atrim=0:6.8,afade=t=in:st=0:d=0.8,afade=t=out:st=5.2:d=1.6,volume=0.85[a1];"
            f"[2:a]aloop=loop=-1:size=2e+07,atrim=0:{dur_s - 5.0:.2f},adelay=5000|5000,"
            f"afade=t=in:st=5.0:d=1.2,afade=t=out:st={fade_out_start:.2f}:d=2.5,volume=0.90[a2];"
            f"[a1][a2]amix=inputs=2:duration=longest:normalize=0[aout]"
        )
        cmd_mux = [
            'ffmpeg', '-y',
            '-i', str(raw_mp4),
            '-i', str(intro_ogg),
            '-i', str(battle_ogg),
            '-filter_complex', fc,
            '-map', '0:v:0', '-map', '[aout]',
            '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
            '-shortest', str(OUT_VIDEO),
        ]
        res = subprocess.run(cmd_mux, stderr=subprocess.PIPE, text=True)
        if res.returncode != 0:
            print('Fallback mux warning:', res.stderr[-300:])
            raw_mp4.replace(OUT_VIDEO)
        else:
            raw_mp4.unlink(missing_ok=True)
    else:
        raw_mp4.replace(OUT_VIDEO)

    print(f'Trailer oficial salvo em: {OUT_VIDEO} ({OUT_VIDEO.stat().st_size // 1024} KB, {dur_s:.1f}s)')


if __name__ == '__main__':
    main()
