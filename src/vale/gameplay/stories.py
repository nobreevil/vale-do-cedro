"""Histórias dos moradores: pedidos em etapas, com escolhas, prêmio e algo que muda no mundo.

O avanço fica em `Growth.cleared`, como os outros marcos da jornada: `conto_<história>_<etapa>` para
cada etapa concluída e `conto_<história>_<escolha>` para cada decisão. Por isso um arquivo antigo e o
personagem online não precisam de campo novo. Nada aqui usa pygame além de vetores.
"""
from dataclasses import dataclass

from pygame import Vector2 as V

from vale.net.wilds import dark

BERRY = 3           # posição da fruta na mochila
REACH = 84          # distância do Enter em um lugar da história
GAP = 104           # distância de quem acompanha Kaio


@dataclass(frozen=True)
class Choice:
    label: str
    flag: str = ''              # marca que a decisão deixa; None recusa e fecha
    lines: tuple = ()
    take: tuple = ()            # (posição na mochila, quantidade)


@dataclass(frozen=True)
class Step:
    goal: str                   # o que fazer agora, na janela de histórias
    lines: tuple = ()           # (quem fala, texto) ou (quem fala, texto, marca), com ! para a falta dela
    who: str = ''               # morador da rua
    room: str = ''              # sala, no balcão
    spot: tuple = ()            # casa do Vale
    label: str = 'Examinar'
    art: str = ''               # desenho no chão
    pet: str = ''               # Pokémon que espera no lugar
    offset: tuple = (0, 0)      # onde ele fica, em casas, a partir do lugar
    choices: tuple = ()
    bring: tuple = ()           # itens entregues: (posição, quantidade)
    short: tuple = ()           # falas enquanto faltam os itens
    beat: tuple = ()            # (espécie, quantas)
    night: bool = False
    escort: str = ''            # Pokémon que acompanha Kaio até o fim desta etapa


@dataclass(frozen=True)
class Prize:
    coins: int = 0
    items: tuple = ()           # (posição na mochila ou chave do item equipável, quantidade)
    stone: str = ''
    flag: str = ''              # só para quem fez esta escolha


@dataclass(frozen=True)
class Story:
    key: str
    title: str
    city: str                   # nome em atlas.PLACES
    giver: str                  # quem começa, para a janela
    hint: str
    level: str
    steps: tuple
    prizes: tuple               # vale o primeiro que servir
    after: dict                 # fala de cada morador depois do fim: texto ou {marca: texto}
    guest: tuple = ()           # Pokémon que passa a viver por ali: espécie, casa, só à noite
    plant: tuple = ()           # peça que fica no lugar: desenho, casa


CAST = dict(        # nome e função de quem fala
    courier=('Téo', 'Aprendiz de Pallet'), gardener=('Íris', 'Jardineira de Viridian'), scout=('Beto', 'Caçador de insetos'),
    geologist=('Lívia', 'Pesquisadora do museu'), miner=('Rocha', 'Mineiro de Pewter'), climber=('Artur', 'Alpinista'),
    zeca=('Zeca', 'Entregador de Cerulean'), marta=('Marta', 'Jardineira de Cerulean'), vera=('Vera', 'Viajante'),
    bento=('Bento', 'Marinheiro de Vermilion'), rosa=('Rosa', 'Moradora de Vermilion'),
    ce_flora=('Florista', 'Floricultura de Cerulean'), ve_sailor=('Marinheiro', 'Casa do marinheiro'),
)
ACCEPT = (Choice('Pode contar comigo'), Choice('Agora não', None))


def ask(who, goal, *texts):
    return Step(goal, tuple((who, t) for t in texts), who=who, choices=ACCEPT)


STORIES = (
    Story(
        'encomenda', 'Encomenda molhada', 'Pallet', 'courier', 'Téo, o aprendiz da praça de Pallet, está preocupado com uma caixa.', 'Livre', (
            ask('courier', 'Fale com Téo na praça de Pallet.',
                'Kaio, que bom que você apareceu! Esta caixa é para a Íris, de Viridian. Só que eu tropecei na ponte e ela caiu no lago.',
                'São sementes do Professor Carvalho. Se eu aparecer lá com a caixa pingando, perco o serviço. Você leva para mim?'),
            Step('Leve a caixa a Íris, a jardineira de Viridian.', (
                ('gardener', 'As sementes do Carvalho! Esperei a semana inteira por elas.'),
                ('gardener', 'Ué... a caixa está pingando. O que aconteceu?')), who='gardener', choices=(
                    Choice('Contar a verdade', 'verdade', (
                        ('gardener', 'Caiu no lago? Obrigada por me contar. Semente molhada ainda brota, se for plantada hoje mesmo.'),
                        ('gardener', 'Para isso preciso de adubo: três frutas maduras. Você me ajuda?'))),
                    Choice('Dizer que choveu', 'desculpa', (
                        ('gardener', 'Choveu? Que estranho, aqui não caiu uma gota. Bom, vou plantar hoje, antes que estrague tudo.'),
                        ('gardener', 'Só falta o adubo: três frutas maduras. Você me ajuda?'))))),
            Step('Leve três frutas a Íris. Selvagens derrotados deixam frutas, e há algumas nas colmeias de Pallet.', (
                ('gardener', 'Três frutas maduras, perfeito! Vou misturar na terra agora.'),
                ('gardener', 'Pronto. Diga ao Téo que o canteiro vai se chamar "Lago".', 'verdade'),
                ('gardener', 'Pronto. E diga ao Téo que eu telefonei para Pallet. Lá também não choveu.', 'desculpa')),
                who='gardener', bring=(BERRY, 3), short=(
                    ('gardener', 'Ainda faltam frutas para o adubo. Preciso de três, bem maduras.'),)),
            Step('Conte a Téo como foi a entrega.', (
                ('courier', 'Ela deu o nome de Lago ao canteiro? Então não ficou brava!', 'verdade'),
                ('courier', 'Vou contar a verdade ao meu chefe também. Fique com a minha gorjeta, você merece mais do que eu.', 'verdade'),
                ('courier', 'Ela telefonou para cá? Ai... então ela sabe de tudo.', 'desculpa'),
                ('courier', 'Hoje mesmo eu vou até lá pedir desculpas. Tome, pelo trabalho. E pela vergonha.', 'desculpa')), who='courier')),
        (Prize(350, (('miracle_seed', 1),), flag='verdade'), Prize(350, ((1, 3),))),
        dict(courier={'verdade': 'Contei a verdade e ganhei até um aumento! As sementes já brotaram em Viridian.',
                      '': 'Pedi desculpas para a Íris. Ela me fez regar o canteiro inteiro!'},
             gardener='O canteiro do Téo pegou bem. Semente que cai no lago também dá flor!'),
        plant=('canteiro', (38.2, -13.0))),
    Story(
        'caterpie', 'O Caterpie sumido', 'Viridian', 'scout', 'Beto, o caçador de insetos de Viridian, perdeu alguém importante.', 'Nv. 6 em diante', (
            ask('scout', 'Fale com Beto em Viridian.',
                'Você viu um Caterpie por aí? O meu sumiu! Soltei ele um minutinho na Rota 2 e, quando olhei, nada.',
                'Ele rói folhas por onde passa, então deve ter deixado rastro. Me ajuda a procurar?'),
            Step('Procure folhas roídas na trilha da Rota 2, ao norte de Viridian.', (
                ('', 'Folhas roídas, ainda frescas. O rastro segue pela trilha, floresta adentro.'),), spot=(43.6, -27.4), art='folhas'),
            Step('Siga o rastro na Floresta de Viridian.', (
                ('', 'Um fio de seda brilha entre os galhos. Ele passou por aqui e continuou para o norte.'),), spot=(25.6, -35.3), art='seda'),
            Step('O fio de seda aponta para o norte da floresta, na beira da trilha.', (
                ('', 'O Caterpie está encolhido, tremendo. Os Beedrill da colmeia ao lado devem ter assustado o pequeno.'),),
                spot=(23.5, -38.4), label='Chegar perto do Caterpie', pet='caterpie', choices=(
                    Choice('Oferecer uma fruta', 'fruta', (('', 'Ele dá uma mordida, olha para você e dá outra. Depois sobe na sua bota.'),), (BERRY, 1)),
                    Choice('Sentar e esperar', 'calma', (('', 'Você senta na grama, sem falar nada. Um tempo depois, ele encosta na sua bota.'),)))),
            Step('Volte a Viridian com o Caterpie. Ele segue os seus passos.', (
                ('scout', 'Caterpie! Onde você se meteu? Eu procurei até embaixo das pedras!'),
                ('scout', 'Ele comeu na sua mão? Então gostou de você. Ele não aceita comida de estranhos.', 'fruta'),
                ('scout', 'Você só sentou e esperou? Eu teria corrido atrás dele... Acho que foi assim que ele fugiu.', 'calma')),
                who='scout', escort='caterpie')),
        (Prize(400, (('silver_powder', 1),), flag='calma'), Prize(400, ((5, 5),))),
        dict(scout={'calma': 'Agora, quando ele se assusta, eu sento e espero. Funciona sempre!', '': 'O Caterpie não sai mais do meu lado. Nem eu do dele!'}),
        guest=('caterpie', (43.2, -12.55), False)),
    Story(
        'amostra', 'A amostra que sumiu', 'Pewter', 'geologist', 'Lívia, a pesquisadora do museu de Pewter, precisa de um detetive.', 'Nv. 12 em diante', (
            ask('geologist', 'Fale com Lívia em Pewter.',
                'O melhor quartzo do museu sumiu! Emprestei ao Rocha ontem, e hoje a mesa amanheceu vazia.',
                'Todo mundo já culpa o mineiro. Eu prefiro provas. Você investiga para mim?'),
            Step('Pergunte ao mineiro Rocha, perto do museu.', (
                ('miner', 'Eu? Devolvi a pedra ontem à noite! O museu estava fechado, então deixei no degrau da porta.'),
                ('miner', 'Agora que você falou... hoje cedo tinha areia fina espalhada por ali. Areia, aqui na praça!')), who='miner'),
            Step('Procure areia e marcas na praça, perto do museu.', (
                ('', 'Areia fina e pegadas pequenas, com três garras. Elas saem do museu e vão para o sul, na direção das encostas.'),),
                spot=(13.4, -55.3), art='pegadas'),
            Step('Conte a Lívia o que descobriu.', (('geologist', 'E então, detetive? Quem levou o meu quartzo?'),), who='geologist', choices=(
                Choice('Foi o mineiro', 'acusou', (
                    ('geologist', 'O Rocha? Mas as pegadas têm três garras, e ele usa botas. Olhe de novo comigo...'),
                    ('geologist', 'Garras e areia: foi um Sandshrew! Eles adoram pedra lisa. Procure nas encostas da Rota 2. E peça desculpas ao Rocha!'))),
                Choice('Um Pokémon de Terra', 'acertou', (
                    ('geologist', 'Garras e areia... claro, um Sandshrew! Eles adoram pedra lisa. Procure nas encostas da Rota 2!'),)))),
            Step('Procure o Sandshrew nas encostas ao sul de Pewter.', (
                ('', 'O Sandshrew dorme enrolado no quartzo, como se fosse um ovo.'),),
                spot=(14.5, -46.5), label='Chegar perto do Sandshrew', art='quartzo', pet='sandshrew', choices=(
                    Choice('Trocar por outra pedra', 'trocou', (('', 'Você põe uma pedra lisa do riacho no lugar. Ele resmunga, abraça a nova e volta a dormir.'),)),
                    Choice('Deixar com ele', 'deixou', (('', 'Você desenha a cena no caderno e sai na ponta dos pés.'),)))),
            Step('Volte a Lívia, em Pewter.', (
                ('geologist', 'O quartzo! E o Sandshrew ganhou outra pedra? Troca justa. Vou contar isso na plaquinha.', 'trocou'),
                ('geologist', 'Ele dorme abraçado à pedra? Ninguém nunca registrou isso! Este desenho vale mais do que o quartzo.', 'deixou')), who='geologist')),
        (Prize(650, (('soft_sand', 1),), flag='deixou'), Prize(650, (('hard_stone', 1),))),
        dict(geologist={'deixou': 'O seu desenho está na parede principal do museu. As crianças adoram!', '': 'O quartzo voltou à vitrine. A plaquinha conta a história do Sandshrew.'},
             miner={'acusou': 'Então eu era o suspeito, é? Tudo bem, já passou. Da próxima vez, olhe as minhas botas!', '': 'Obrigado por procurar provas antes de apontar o dedo.'})),
    Story(
        'lanterna', 'A lanterna do Artur', 'Acampamento do Sopé', 'climber', 'Artur, o alpinista do acampamento, voltou do Monte Lua no escuro.', 'Nv. 14 em diante', (
            ask('climber', 'Fale com Artur no acampamento da Rota 3.',
                'Voltei do Monte Lua correndo e no escuro. Um bando de Zubat caiu em cima de mim, e a lanterna ficou lá!',
                'Era do meu avô. Você espanta uns três Zubat e procura para mim? Está perto dos braseiros da primeira galeria.'),
            Step('Derrote três Zubat no Monte Lua.', beat=('zubat', 3)),
            Step('Procure a lanterna perto dos braseiros da primeira galeria.', (
                ('', 'A lanterna ainda está acesa. Ao lado dela, um caderno velho com uma frase marcada.'),
                ('', '"No último salão, quando a noite cai, elas dançam em roda. Nunca contei a ninguém. Vá ver, meu neto."')),
                spot=(80.2, -42.4), art='lanterna', label='Pegar a lanterna'),
            Step('Vá ao Salão da Lua, no fim da trilha, durante a noite.', (
                ('', 'A luz da lua entra pela abertura. As Clefairy giram em volta dela, uma atrás da outra. Nenhuma percebeu você.'),
                ('', 'Um fotógrafo pagaria muito para saber onde fica este lugar.')),
                spot=(83.6, -66.5), label='Observar em silêncio', night=True, art='', choices=(
                    Choice('Guardar segredo', 'segredo', (('', 'Você fecha o caderno. Certas coisas só são bonitas porque ninguém conta.'),)),
                    Choice('Anotar o lugar', 'anotou', (('', 'Você marca o ponto no mapa e arranca a página.'),)))),
            Step('Devolva a lanterna a Artur, no acampamento.', (
                ('climber', 'A lanterna do vô! E ainda acesa! Você achou o caderno também? Viu a roda?'),
                ('climber', 'Viu e não vai contar nem para mim? Rá! O vô ia gostar de você. Fique com isto, ele guardou a vida toda.', 'segredo'),
                ('climber', 'Você vendeu o mapa para um fotógrafo? Bom... o dinheiro é seu. Só espero que elas voltem a dançar.', 'anotou')), who='climber')),
        (Prize(500, stone='moon_stone', flag='segredo'), Prize(1400)),
        dict(climber={'segredo': 'Toda noite eu acendo a lanterna do vô. Um dia subo lá para ver a roda com os meus olhos.',
                      '': 'O fotógrafo voltou de mãos vazias. As Clefairy ouviram ele chegar de longe!'})),
    Story(
        'carta', 'Carta sem nome', 'Cerulean', 'zeca', 'Zeca, o entregador de Cerulean, não sabe onde entregar uma carta.', 'Nv. 15 em diante', (
            ask('zeca', 'Fale com Zeca na praça de Cerulean.',
                'Esta carta chegou sem remetente e sem endereço. No envelope só está escrito: "Para quem rega as flores ao amanhecer".',
                'Entregador que se preza não abre carta. Você me ajuda a descobrir de quem ela é?'),
            Step('Pergunte na Floricultura de Cerulean.', (
                ('ce_flora', 'Eu só rego à tarde, por causa do sol. Ao amanhecer, quem está na rua é a Marta, a jardineira do lago.'),
                ('ce_flora', 'Ela canta para as flores quando acha que ninguém está ouvindo. Não diga que eu contei!')), room='ce_flora'),
            Step('Entregue a carta a Marta, em Cerulean.', (
                ('marta', 'Para mim? "As suas flores curaram a dor de cabeça do meu Psyduck. Obrigada. V."'),
                ('marta', 'V... deve ser a Vera, que vive na estrada de Vermilion. Quero responder, mas fico sem jeito. O que eu faço?')),
                who='marta', choices=(
                    Choice('Escrever uma resposta', 'resposta', (('marta', 'Então escreva aí: "Volte quando quiser. As flores sentem falta de visita." Leva para ela?'),)),
                    Choice('Convidar para um chá', 'cha', (('marta', 'Um chá? Aqui? Eu nem tenho xícaras iguais! Está bem... convide a Vera antes que eu desista.'),)))),
            Step('Encontre Vera e o Psyduck. Eles andam entre Cerulean e a Rota 5.', (
                ('vera', 'Uma resposta da Marta? "As flores sentem falta de visita." Ouviu, Psyduck? É para você também.', 'resposta'),
                ('vera', 'Um chá com a Marta? Aceito! O Psyduck leva os biscoitos. Ou o que sobrar deles.', 'cha'),
                ('vera', 'Diga ao Zeca que ele escolheu bem o carteiro.')), who='vera'),
            Step('Conte a Zeca que a carta foi entregue.', (
                ('zeca', 'Entregue, respondida e com final feliz! Isso é que é serviço completo.'),
                ('zeca', 'A Marta me pediu para levar um pacotinho de sementes para a estrada toda semana. Já virou rota fixa!', 'resposta'),
                ('zeca', 'A praça inteira só fala do chá. A Marta comprou seis xícaras, todas diferentes.', 'cha')), who='zeca')),
        (Prize(900, (('twisted_spoon', 1),), flag='cha'), Prize(900, ((5, 6), (2, 2)))),
        dict(marta={'cha': 'O chá foi ótimo. O Psyduck dormiu no canteiro e agora não quer mais ir embora!', '': 'A Vera deixou o Psyduck comigo por uns dias. A dor de cabeça sumiu!'},
             zeca='Carta sem endereço agora vem direto para você, viu?'),
        guest=('psyduck', (14.2, 66.6), False)),
    Story(
        'cancao', 'A canção do cais', 'Vermilion', 'bento', 'Bento, o marinheiro de Vermilion, jura que o cais é assombrado.', 'Nv. 17 em diante', (
            ask('bento', 'Fale com Bento em Vermilion.',
                'Toda noite alguém canta no cais. Ninguém aparece, só a voz. Os marinheiros já dizem que é fantasma!',
                'Eu não tenho medo, claro. Só estou... ocupado à noite. Todas as noites. Você vai lá ver para mim?'),
            Step('Pergunte a Rosa, moradora de Vermilion, sobre a canção.', (
                ('rosa', 'Fantasma? Eu escuto essa canção desde menina. Meu avô dizia que era um Lapras esperando um navio.'),
                ('rosa', 'O velho marinheiro navegou com ele no Aurora. A casa dele fica aqui em Vermilion. Pergunte lá!')), who='rosa'),
            Step('Fale com o velho marinheiro, na casa dele, em Vermilion.', (
                ('ve_sailor', 'O Aurora... Uma neblina nos prendeu no mar por três noites. Um Lapras cantou o caminho até o porto.'),
                ('ve_sailor', 'Prometemos voltar para agradecer. O navio foi desmontado, e ninguém voltou.'),
                ('ve_sailor', 'Este é o sino do Aurora. Toque no cais, à noite. Ele vai reconhecer.')), room='ve_sailor'),
            Step('Toque o sino na beira do cais, durante a noite.', (
                ('', 'O sino soa três vezes. A canção para. Um Lapras sobe à tona e olha para o cais, procurando o navio.'),),
                spot=(32.4, 126.7), label='Tocar o sino', night=True, pet='lapras', offset=(0, 2.9), choices=(
                    Choice('Contar a verdade', 'contou', (
                        ('', 'Você conta do Aurora e da promessa. O Lapras escuta até o fim e encosta a cabeça na madeira.'),
                        ('', 'Depois canta de novo, mais baixo. Não parece mais que está esperando.'))),
                    Choice('Tocar a canção dele', 'tocou', (
                        ('', 'Você repete a melodia no sino. O Lapras responde, uma nota de cada vez.'),
                        ('', 'Os dois cantam até a lua ficar alta. No porto, as janelas se acendem para ouvir.'))))),
            Step('Conte a Bento quem canta no cais.', (
                ('bento', 'Um Lapras? Esperando um navio esse tempo todo? E eu com medo... digo, ocupado!'),
                ('bento', 'Ontem ele cantou de novo, e o velho marinheiro foi até lá. Ficaram os dois até de manhã.', 'contou'),
                ('bento', 'Agora metade do porto vai dormir mais tarde para ouvir o concerto.', 'tocou')), who='bento')),
        (Prize(1500, (('mystic_water', 1),), flag='tocou'), Prize(1500, ((6, 3),))),
        dict(bento='Vá ao cais à noite. O Lapras sempre aparece. E eu também, agora!',
             rosa='Meu avô tinha razão. Eu devia ter ido procurar há muito tempo.'),
        guest=('lapras', (32.4, 129.6), True)),
)
BY_KEY = {q.key: q for q in STORIES}


# ----- avanço ----------------------------------------------------------------
def mark(q, name):
    return f'conto_{q.key}_{name}'


def chose(g, q, flag):
    return mark(q, flag) in g.progress.cleared


def stage(g, q):
    """Número da etapa atual. Igual a len(steps) quando a história terminou."""
    return next((i for i in range(len(q.steps)) if mark(q, i) not in g.progress.cleared), len(q.steps))


def done(g, q):
    return stage(g, q) == len(q.steps)


def begun(g, q):
    return 0 < stage(g, q) < len(q.steps)


def step_of(g, q):
    i = stage(g, q)
    return q.steps[i] if i < len(q.steps) else None


def open_(g):
    """As histórias só existem na jornada, no Vale e depois das aulas."""
    from vale.world import vale
    return bool(g.progress.starter and g.tactical and not g.legacy and g.progress.lesson is None and vale.here(g.pos))


def current(g):
    """(história, etapa) em aberto, com as já começadas na frente."""
    if not open_(g):
        return []
    return sorted(((q, s) for q in STORIES if (s := step_of(g, q))), key=lambda e: not begun(g, e[0]))


def kills(g, q):
    return sum(chose(g, q, f'n{i}') for i in range(q.steps[stage(g, q)].beat[1]))


def goal(g, q):
    """O que fazer agora, com a contagem quando houver."""
    s = step_of(g, q)
    if s is None:
        return 'História concluída.'
    if s.beat:
        return f'{s.goal}   {kills(g, q)}/{s.beat[1]}'
    if s.bring:
        return f'{s.goal}   {min(s.bring[1], g.progress.pack[s.bring[0]])}/{s.bring[1]}'
    return s.goal


def where(g, q):
    """Ponto do Vale para a seta."""
    from vale.world import travelers, vale
    s = step_of(g, q)
    if s is None:
        return None
    if s.room:
        return vale.door(s.room)
    if s.spot:
        return vale.point(*s.spot)
    if s.beat:
        return vale.point(83.4, -41.4)
    if s.who in travelers.LINES:
        from vale.engine.sky import DAY_SECONDS
        q = next((q for q in g.travelers if q.key == s.who), None)
        return V(q.pos or travelers.at(q, travelers.due(q, g.hour / 24 * DAY_SECONDS))) if q else vale.point(25, 88.5)
    return vale.point(*vale.SPECIAL[s.who][:2])


def guide(g, q):
    """Marca o destino da etapa atual."""
    from vale.ui import atlas
    end = where(g, q)
    g.trip = atlas.trip(q.title, g.pos, end) if end else None


# ----- conversa --------------------------------------------------------------
class Tale:
    """Conversa aberta: as falas de uma etapa, a escolha e o que vem depois dela."""

    def __init__(self, g, story, step, lines, choices=(), finish=None):
        self.story, self.step, self.finish = story, step, finish
        self.lines, self.choices = [q[:2] for q in lines if heard(g, story, q)], choices
        self.at, self.age, self.prize = 0, 0., ''

    @property
    def deciding(self):
        return bool(self.choices) and self.at == len(self.lines) - 1

    @property
    def line(self):
        return self.lines[self.at]


def heard(g, story, line):
    if len(line) < 3:
        return True
    return not chose(g, story, line[2][1:]) if line[2].startswith('!') else chose(g, story, line[2])


def show(g, story):
    """Abre a etapa atual no lugar onde Kaio está."""
    s = step_of(g, story)
    lacking = s.bring and g.progress.pack[s.bring[0]] < s.bring[1]
    if lacking:
        g.tale = Tale(g, story, s, s.short)
    elif s.night and not dark(g.hour):
        wait = Choice('Esperar anoitecer', 'wait')
        g.tale = Tale(g, story, s, (('', 'Ainda está claro. Isto só acontece à noite, depois das 19 horas.'),),
                      () if g.net else (wait, Choice('Voltar depois', None)))
    else:
        g.tale = Tale(g, story, s, s.lines, s.choices, True)
    g.hero.walking = False
    g.audio('open')


def leave(g):
    g.tale = None
    g.audio('dismiss')


def advance(g):
    """Enter: próxima fala ou o fim da conversa."""
    t = g.tale
    if t.deciding:
        return
    if t.at < len(t.lines) - 1:
        t.at += 1
        t.age = 0.
        g.audio('tick')
        return
    if t.finish:
        complete(g, t)
    else:
        leave(g)


def affordable(g, c):
    return not c.take or g.progress.pack[c.take[0]] >= c.take[1]


def choose(g, i):
    t = g.tale
    if not t.deciding or i >= len(t.choices):
        return
    c = t.choices[i]
    if c.flag is None:
        return leave(g)
    if not affordable(g, c):
        g.audio('dismiss')
        return
    if not t.finish:                    # espera pela noite, só no modo sozinho
        g.hour, g.veil = 20., .42 if g.effects else 0.
        return show(g, t.story)
    if c.take:
        g.progress.pack[c.take[0]] -= c.take[1]
    if c.flag:
        g.progress.cleared.add(mark(t.story, c.flag))
    t.choices = ()
    if c.lines:
        t.lines += [q[:2] for q in c.lines]
        t.at += 1
        t.age = 0.
        g.audio('accept')
        # A decisão vale na hora: fechar o jogo no meio da resposta não a desfaz.
        settle(g, t)
    else:
        complete(g, t)


def settle(g, t):
    """Marca a etapa como feita e entrega o que ela pede, uma vez."""
    pr = g.progress
    i = t.story.steps.index(t.step)
    if mark(t.story, i) in pr.cleared:
        return False
    if t.step.bring:
        pr.pack[t.step.bring[0]] -= t.step.bring[1]
    pr.cleared.add(mark(t.story, i))
    pr.save()
    return True


def prize(g, q):
    return next(k for k in q.prizes if not k.flag or chose(g, q, k.flag))


def lesson_xp(g):
    from vale.gameplay.contracts import hunt_xp
    return hunt_xp(g.progress.level) * 6


def reward(p):
    """O prêmio em palavras."""
    from vale.catalog import get_catalog
    from vale.gameplay import evolution, gear
    names, out = get_catalog().item_names, [f'{p.coins} moedas']
    for i, n in p.items:
        name = gear.name(i) if isinstance(i, str) else names[i]
        out.append(name if n == 1 else f'{n}× {name}')
    if p.stone:
        out.append(evolution.STONES[p.stone]['name'])
    return ', '.join(out)


def complete(g, t):
    q, pr = t.story, g.progress
    if t.step is q.steps[-1] and mark(q, len(q.steps) - 1) not in pr.cleared:
        from vale.gameplay import gear
        settle(g, t)
        p = prize(g, q)
        pr.pack[4] += p.coins
        for i, n in p.items:
            pr.pack[gear.slots()[i] if isinstance(i, str) else i] += n
        if p.stone:
            pr.add_stone(p.stone, 1)
        pr.save()
        xp = lesson_xp(g)
        t.prize = f'{reward(p)}, {xp} XP'
        t.age = 0.
        g.audio('won')
        if g.trip and g.trip.name == q.title:
            g.trip = None
        g.friend = None
        g.journal.add(f'História concluída: {q.title}', 'catch')
        g.earn(xp)
        g.reward = -10          # o ganho já está no cartão
        return
    if t.prize:
        g.tale = None
        return
    settle(g, t)
    g.tale = None
    g.audio('accept')
    move_on(g, q)


def move_on(g, q):
    guide(g, q)
    g.msg(f'{q.title}   •   Siga a seta dourada   •   J    Histórias')


# ----- encontros com o mundo -------------------------------------------------
def at_person(g, key):
    """História que o Enter deste morador abre agora."""
    return next((q for q, s in current(g) if s.who == key), None)


def at_room(g):
    if not g.room:
        return None
    return next((q for q, s in current(g) if s.room == g.room), None)


def at_spot(g):
    return next((q for q, s in current(g) if s.spot and vpoint(s.spot).distance_to(g.pos) < REACH), None)


def vpoint(cell):
    from vale.world import vale
    return vale.point(*cell)


def talk(g, key):
    """Enter em um morador. False quando ele não tem nada com as histórias."""
    if not open_(g):
        return False
    if q := at_person(g, key):
        show(g, q)
        return True
    for q in STORIES:
        if done(g, q) and key in q.after:
            text = q.after[key]
            if isinstance(text, dict):
                text = next((v for k, v in text.items() if k and chose(g, q, k)), text[''])
            g.msg(f'{CAST[key][0]}: "{text}"')
            return True
        if begun(g, q) and key == q.giver:
            g.msg(f'{CAST[key][0]}: "Conto com você!"   •   {goal(g, q)}')
            return True
    return False


def victory(g, species, count=1):
    """Selvagem derrotado com a ajuda do jogador."""
    from vale.world import areas, vale
    for q, s in current(g):
        if s.beat and s.beat[0] == species and begun(g, q) and vale.area(g.pos) is areas.LUA:
            for _ in range(count):
                if (n := kills(g, q)) < s.beat[1]:
                    g.progress.cleared.add(mark(q, f'n{n}'))
            n = kills(g, q)
            if n == s.beat[1]:
                g.progress.cleared.add(mark(q, q.steps.index(s)))
                g.audio('accept')
                move_on(g, q)
            else:
                g.msg(f'{q.title}   •   {species.capitalize()} {n}/{s.beat[1]}')
            g.progress.save()


# ----- quem aparece no mundo -------------------------------------------------
class Friend:
    """Pokémon que segue os passos de Kaio, um a um."""

    def __init__(self, species, at):
        from vale.actors.actors import RIGS
        from vale.engine.motion import Motion
        self.species, self.actor, self.pos, self.trail = species, Motion(RIGS[species], seed=61), V(at), [V(at)]

    def step(self, pos, dt, fast):
        a = self.actor
        a.walking = False
        if self.trail[-1].distance_to(pos) > 260:        # viagem ou passagem: aparece ao lado
            self.pos, self.trail = V(pos), [V(pos)]
        elif self.trail[-1].distance_to(pos) > 9:
            self.trail.append(V(pos))
        far = self.pos.distance_to(self.trail[0]) + sum(p.distance_to(q) for p, q in zip(self.trail, self.trail[1:]))
        if far > GAP:
            left = min(far - GAP, fast * dt * (1.5 if far > GAP * 1.6 else 1.05))
            while left > .01 and self.trail:
                delta = self.trail[0] - self.pos
                if delta.length() <= 1:
                    self.trail.pop(0)
                    continue
                hop = min(left, delta.length())
                a.move(self.pos, delta, hop / a.rig.speed, lambda _: True, hop)
                left -= hop
            self.trail = self.trail or [V(pos)]
        a.react(dt, focus=pos - self.pos)


def escort(g):
    """Espécie que acompanha Kaio agora, ou None."""
    return next((s.escort for q, s in current(g) if s.escort and begun(g, q)), None)


def figures(g):
    """Pokémon parados das histórias: (chave, espécie, posição)."""
    if not open_(g):
        return []
    out = []
    for q in STORIES:
        s = step_of(g, q)
        # Quem está na água só aparece quando é chamado.
        called = not any(s.offset) or g.tale and g.tale.story is q if s else False
        if s and s.pet and begun(g, q) and called and (not s.night or dark(g.hour)):
            out.append((q.key, s.pet, vpoint(s.spot) + V(s.offset) * 64))
        there = q.guest and (stage(g, q) >= len(q.steps) - 1 and dark(g.hour) if q.guest[2] else s is None)
        if there and not (g.tale and g.tale.story is q and q.guest[2] and not done(g, q) and s.pet):
            out.append((q.key, q.guest[0], vpoint(q.guest[1])))
    return out


def objects(g):
    """Peças no chão: (desenho, posição)."""
    if not open_(g):
        return []
    out = [(s.art, vpoint(s.spot)) for q, s in current(g) if s.art and begun(g, q)]
    return out + [(q.plant[0], vpoint(q.plant[1])) for q in STORIES if q.plant and stage(g, q) >= len(q.steps) - 1]


def tick(g, dt):
    from vale.actors.actors import RIGS
    from vale.engine.motion import Motion
    species = escort(g)
    if species is None:
        g.friend = None
    else:
        if g.friend is None or g.friend.species != species:
            g.friend = Friend(species, g.pos)
        g.friend.step(g.pos, dt, g.hero.rig.speed * g.pace())
    now = {}
    for key, name, pos in figures(g):
        if pos.distance_to(g.pos) < 1000:
            actor = g.extras[key][0] if key in g.extras and g.extras[key][1] == name else Motion(RIGS[name], seed=len(key) * 7)
            focus = g.pos - pos
            actor.walking = False
            if focus.length() < 150:
                actor.look(focus)
            actor.react(dt, focus=focus if focus.length() < 150 else None)
            now[key] = actor, name, pos
    g.extras = now
    follow(g)


def follow(g):
    """Quem viaja muda de lugar: a seta acompanha, sem refazer o caminho a cada passo."""
    from vale.ui import atlas
    from vale.world import travelers
    if not g.trip or g.t < g.story_next:
        return
    g.story_next = g.t + 4
    for q, s in current(g):
        if g.trip.name == q.title and s.who in travelers.LINES:
            end = where(g, q)
            if end.distance_to(g.trip.end) > 260:
                g.trip = atlas.trip(q.title, g.pos, end)


def visible(g):
    """(posição, animação) de quem as histórias põem em cena."""
    out = [(pos, actor) for actor, _, pos in g.extras.values()]
    if g.friend and not g.field.busy:
        from vale.world import vale
        if vale.world().free(g.friend.pos):
            out.append((g.friend.pos, g.friend.actor))
    return out
