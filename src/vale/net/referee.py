"""O juiz: confere passos e golpes de um jogador, com os dados guardados no servidor.

O jogo só informa a intenção (golpe, alvo, posição). Quem atacou, se podia atacar e
quanto doeu saem daqui, com as mesmas contas de `gameplay/rules.py`. A rede atrasa e
junta mensagens, então os prazos têm uma folga que não se acumula.
"""
from dataclasses import dataclass, field
from functools import lru_cache
import json

from vale.catalog import get_catalog
from vale.gameplay import career, rules
from vale.gameplay.contracts import Journal
from vale.gameplay.pokemon import default_ivs, xp_for_level
from vale.paths import data_path

SLACK = .6              # adiantamento aceito numa recarga
LATE = 2.5              # tempo depois do impacto em que o acerto ainda vale
EARLY = .45
WIDE = 12               # alvos por golpe em área
AUTO, AUTO_POWER, AUTO_REACH = rules.AUTO, rules.AUTO_POWER, 250
NEAR = 170              # folga de distância: as posições chegam atrasadas
WALK = 160 * 1.6        # Kaio correndo
MARGIN, SPARE, BURST = 1.2, 200, 3.     # folga de velocidade, em pontos e em segundos acumulados
GATE, REST = 260, 2.    # chegada perto de um lugar conhecido e intervalo entre viagens
LEASH = 900             # maior distância entre o treinador e o parceiro


def moves():
    return get_catalog().moves


@lru_cache(None)
def places():
    """Portas, passagens e arenas aonde o jogo leva o treinador de uma vez."""
    return json.loads(data_path('places.json').read_text(encoding='utf-8'))


@lru_cache(None)
def mounts():
    raw = json.loads(data_path('field_actions.json').read_text(encoding='utf-8'))
    base = dict(Ride=240, Fly=285, Surf=180)
    return {mode: {sid: raw[mode]['speeds'].get(sid, v) for sid in raw[mode]['species'].split()} for mode, v in base.items()}


def gap(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** .5


# ----- passos -------------------------------------------------------------------
class Steps:
    """Distância que um jogador pode andar. Enche com o tempo e gasta com os passos."""

    def __init__(self):
        self.pos, self.at, self.left, self.jumped = None, 0., 0., -9.

    def allow(self, state, t, pace=1.):
        """False quando ninguém chega tão longe tão depressa."""
        if state['r']:              # dentro de um prédio vale outra medida de posição
            return True
        speed = max(WALK * pace, mounts().get(state['m'], {}).get(state['k'], 0)) * MARGIN
        pos = state['p']
        if self.pos is None:
            self.pos, self.at, self.left = pos, t, SPARE
            return True
        self.left = min(SPARE + speed * BURST, self.left + speed * (t - self.at))
        self.at = t
        far = gap(pos, self.pos)
        if far > self.left:
            if t - self.jumped < REST or not any(gap(pos, q) < GATE for q in places()):
                return False
            self.jumped, far = t, 0
        self.left -= far
        self.pos = pos
        return True


# ----- golpes -------------------------------------------------------------------
@dataclass
class Cast:
    key: str
    at: float
    aim: tuple
    who: object             # rules.Fighter
    hits: set = field(default_factory=set)

    @property
    def move(self):
        return moves().get(self.key, {})

    @property
    def single(self):
        return self.key in ('shot', 'support') or self.move.get('contact') and self.key != 'rapid_spin'


def newborn(form, level):
    """Ficha comum para quem o servidor ainda não guardou."""
    return dict(uid='~', line=form, xp_total=xp_for_level(level, 1), start_level=1, ivs=default_ivs(15), nature='Dócil', shiny=False, evolved_form=form)


class Hands:
    """Golpes que um jogador lançou há pouco."""

    def __init__(self, me):
        self.me = me
        self.ready, self.busy, self.casts = {}, 0., []
        self.fresh = {}         # espécie -> nível de quem acabou de capturar
        self.dance = self.copied = -99.
        self.read = None
        self.mega, self.rested = None, 0.       # (indivíduo, forma, fim) e quando a próxima pode

    @property
    def journal(self):
        """Diário da ficha guardada, com o nível, a vocação e o ofício de quem joga."""
        data = self.me.seat.data if self.me.seat else None
        raw = data.get('journal', {}) if data else {}
        if self.read is None or self.read[0] is not raw:
            self.read = raw, Journal.load(raw)
        return self.read[1]

    def surge(self, uid, t):
        """Mega Evolução em luta. A pedra, a espécie e a espera saem da ficha guardada."""
        who = self.fighter(uid) if isinstance(uid, str) and self.me.state else None
        form = rules.mega_for(who.held, who.form) if who else None
        if form and not self.mega and t >= self.rested - SLACK and self.me.state['k'] == who.form and self.me.state['a']:
            self.mega = uid, form, t + rules.MEGA_TIME

    def rise(self, t):
        """Encerra a Mega no prazo e devolve a forma em cena, ou None. A espera conta do fim."""
        if self.mega:
            uid, form, end = self.mega
            st, seat = self.me.state, self.me.seat
            here = seat and seat.data and seat.data['partner'] == uid
            if t >= end + LATE or not st or not st['a'] or st['k'] != get_catalog().megas[form]['base'] or not here:
                self.mega, self.rested = None, min(t, end) + rules.MEGA_REST
        return self.mega[1] if self.mega else None

    def fighter(self, uid):
        """O parceiro em campo, pela ficha guardada."""
        me = self.me
        form = me.state['k']
        data = me.seat.data if me.seat else None
        for q in data['instances'] if data else ():
            if q['uid'] == uid:
                return rules.Fighter(q)
        if form in self.fresh:
            return rules.Fighter(newborn(form, self.fresh[form]))
        if data is None and me.seat and form in ('pikachu', 'charmander', 'squirtle', 'bulbasaur'):
            return rules.Fighter(newborn(form, 5))

    def spend(self, key, wait, t, slack=SLACK):
        """A recarga já passou? Se sim, começa de novo."""
        ready = self.ready.get(key, -99.)
        if t < ready - slack:
            return False
        self.ready[key] = max(t, ready) + wait
        return True

    def begin(self, key, uid, aim, t):
        """Registra um golpe. Devolve o Cast, ou None se ele não podia sair agora."""
        me = self.me
        if not me.state or me.state['r'] or not me.state['a'] or not isinstance(uid, str):
            return None
        who = self.fighter(uid)
        if who is None:
            return None
        if self.rise(t) and self.mega[0] == uid and who.form == get_catalog().megas[self.mega[1]]['base']:
            who.change(self.mega[1])
        far = gap(aim, me.state['q'])
        if key == 'shot':
            if far > AUTO_REACH + NEAR or not self.spend('shot', AUTO * who.tempo, t):
                return None
        elif key == 'support':
            wait = 14 if who.form == 'stantler' else 45 if who.form in ('squirtle', 'wartortle', 'blastoise') else 0
            if not wait or not self.spend((uid, 'support'), wait, t):
                return None
            if wait == 45:
                self.dance = t
                return None
        else:
            q = who.knows(key, me.state['k'], 3)
            if q is None and t - self.copied < 17 and key in moves():
                q = 1, 330, 1.5
            if q is None or moves()[key]['power'] > 0 and far > q[1] + NEAR:
                return None
            m = moves()[key]
            if t < self.busy - SLACK or not self.spend((uid, key), q[2] * who.tempo, t):
                return None
            self.busy = max(t, self.busy) + rules.chain(m['release'], m['impact'], m.get('contact'))
            if key == 'transform':
                self.copied = t
        cast = Cast(key, t, tuple(aim), who)
        self.casts = [c for c in self.casts if t - c.at < 5][-7:] + [cast]
        return cast

    def land(self, key, target, at, t):
        """O golpe já lançado que explica este acerto, ou None."""
        for cast in reversed(self.casts):
            wait = cast.move.get('impact', 0)
            if (cast.key != key or target in cast.hits or len(cast.hits) >= (1 if cast.single else WIDE)
                    or not EARLY * -1 <= t - cast.at - wait <= LATE):
                continue
            if gap(at, cast.aim) > 330:
                continue
            cast.hits.add(target)
            return cast

    def damage(self, cast, form, level, stats, rng, wet):
        """Dano do golpe contra um selvagem."""
        who, st = cast.who, self.me.state
        if cast.key == 'shot':
            kind = get_catalog().body(who.body)['types'][0]
            return rules.compute_damage(AUTO_POWER, kind, 'special' if kind == 'water' else 'physical', who.body, who.level, who.stats,
                                        form, stats, weather_rain=wet, rng=rng, held=who.held, boost=career.power(self.journal, kind))
        m = cast.move
        return rules.compute_damage(m['power'], m['element'], m.get('category', 'special'), who.body, who.level, who.stats, form, stats,
                                    weather_rain=wet, torrent=m['element'] == 'water' and st['h'] <= 33,
                                    intimidate=form == 'stantler' and m.get('category') == 'physical', rng=rng, defender_level=level, held=who.held,
                                    boost=career.power(self.journal, m['element']))
