"""Onde o jogador parou: posição, vida de cada parceiro e horário.

Growth guarda e grava os dados. Este módulo os lê do jogo e os devolve ao abrir.
A simulação não salva sozinha: apenas o laço principal chama `tick` e `store`.
"""
from math import isfinite
from pygame import Vector2 as V

EVERY = 3.      # intervalo mínimo quando posição ou vida mudam
IDLE = 30.      # intervalo para registrar só o horário


def number(value):
    return type(value) in (int, float) and isfinite(value)


def clean(raw):
    """Aceita só valores utilizáveis. Um campo ruim não derruba o arquivo."""
    if not isinstance(raw, dict):
        return {}
    data = {}
    pos, hour, team = raw.get('pos'), raw.get('hour'), raw.get('team')
    if isinstance(pos, list) and len(pos) == 2 and all(number(v) and abs(v) < 1e6 for v in pos):
        data['pos'] = [float(v) for v in pos]
    if type(raw.get('facing')) is int and 0 <= raw['facing'] < 8:
        data['facing'] = raw['facing']
    if number(hour) and 0 <= hour < 24:
        data['hour'] = float(hour)
    if isinstance(team, dict):
        data['team'] = {k: v for k, v in team.items() if type(v) is int and v >= 0}
    return data


def capture(g):
    """Fotografa o jogo. Sobre a água ou no ar, mantém o último ponto em terra."""
    data = dict(g.progress.session)
    from vale.world import vale
    if vale.here(g.pos) and not g.field.mode and g.field.free(g.pos):
        data['pos'] = [round(g.pos.x, 1), round(g.pos.y, 1)]
        data['facing'] = int(g.hero.facing) % 8
    data['hour'] = round(g.hour, 3)
    team = {k: int(hp) for k, (hp, _) in g.reserve.items() if k in g.progress.instances}
    team[g.progress.key] = int(g.life)
    if g.duel and g.duel.live:      # no duelo entre jogadores a vida é emprestada
        team = data.get('team', {})
    data['team'] = team
    g.progress.session = data
    return data


def store(g):
    capture(g)
    g.progress.save()
    g.saved_at = g.saved_wait = 0.
    g.saved_mark = mark(g)


def mark(g):
    data = g.progress.session
    return data.get('pos'), data.get('team')


def tick(g, dt):
    """Chamado a cada quadro pelo laço principal, em tempo real."""
    g.saved_wait = getattr(g, 'saved_wait', 0.) + dt
    if g.saved_wait < EVERY or g.swapping:
        return
    capture(g)
    if mark(g) != getattr(g, 'saved_mark', None) or g.saved_wait >= IDLE:
        store(g)


def landing(g, pos):
    """Ponto livre mais próximo, se o mapa mudou desde o último salvamento."""
    for radius in range(0, 260, 16):
        for angle in range(0, 360, 30 if radius else 360):
            q = pos + V(radius, 0).rotate(angle)
            if g.field.free(q):
                return q


def restore(g):
    """Aplica a sessão gravada depois de vale.start. Devolve False sem sessão."""
    from vale.gameplay import party
    from vale.world import vale
    data = g.progress.session
    if not data:
        return False
    g.hour = data.get('hour', g.hour)
    place = None
    if 'pos' in data and vale.here(V(data['pos'])):
        place = landing(g, V(data['pos']))
    if place is not None:
        vale.arrive(g, place)
        g.hero.facing = data.get('facing', g.hero.facing)
    team = data.get('team', {})
    for key in party.owned(g):
        profile, _, ready = party.stats(g, key)
        hp = min(profile.max_hp, team.get(key, profile.max_hp))
        if key == g.progress.key:
            g.life = hp
        else:
            g.reserve[key] = (hp, ready)
    if not any(party.stats(g, k)[1] for k in party.roster(g)):
        # O jogo fechou durante a derrota: conclui a ida ao Centro.
        for key in party.roster(g):
            profile, _, ready = party.stats(g, key)
            if key == g.progress.key:
                g.life = profile.max_hp
            else:
                g.reserve[key] = (profile.max_hp, ready)
        vale.arrive(g, vale.door(vale.nearest(g.pos)[1]))
        g.msg('Enfermeira Lia recuperou toda a sua equipe!')
    elif place is not None:
        g.msg(f'Bem-vindo de volta   •   {vale.region(g.pos)}, {clock(g.hour)}')
    return True


def clock(hour):
    minute = int(hour * 60)
    return f'{minute // 60:02}h{minute % 60:02}'


def summary(progress):
    """Local e horário para a tela inicial."""
    from vale.world import vale
    data = progress.session
    if 'pos' not in data or 'hour' not in data or not vale.here(V(data['pos'])):
        return ''
    return f"{vale.region(V(data['pos']))}, {clock(data['hour'])}"
