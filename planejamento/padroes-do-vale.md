# Padrões permanentes do Vale do Cedro

## Exigências diretas do usuário

- Preservar a leitura do cenário na perspectiva de RPG do Vale, com PokéXGames como referência visual. Evitar molduras artificiais em interiores e grutas. Conferir a câmera nas extremidades.
- Dar função a cada objeto. Revisar a cena inteira antes de repetir bancos, postes ou floreiras. Manter livres as portas, as calçadas e a linha de aproximação. Conferir imagem e colisão com o personagem e o parceiro.
- Conferir o contato de cada pedestal com o piso. A sombra deve acompanhar as quinas da pedra, inclusive em versões espelhadas.
- Comparar rostos, proporções e roupas dos moradores com as referências dos packs em repouso e em movimento. Manter o rosto visível ao carregar ferramentas.
- Dar função, movimento ou reação aos personagens. Fazer a roupa, as ferramentas, o lugar e o diálogo concordarem. Testar a interação no local visível.
- Distribuir os barcos de acordo com o uso. Conferir a amarração no píer e o casco encalhado na linha da praia. Revisar a costa inteira e testar a missão.
- Observar uma ronda completa de cada morador em movimento. Conferir passadas, paradas, retomada e interação na posição atual. Verificar se o caminho do jogador continua livre.
- Alinhar o pódio, a escadaria, a passadeira e o centro da arena. Revisar a perspectiva e a posição do líder em relação aos degraus.
- Integrar a entrada da gruta à encosta. Verificar a aproximação, as laterais, a parte de trás e a volta ao exterior.
- Mostrar a revisão em vídeo MP4 em português diretamente no chat, com pausas nos detalhes.

## Acertos com aprovação explícita

Registrar cada nova aprovação aqui. Indicar o que foi aprovado, em que situações deve ser repetido, a referência da entrega e a verificação para as próximas revisões. Quando só uma parte for aprovada, registrar apenas essa parte.

### Revisão 4e77a01 aprovada com ressalva sobre a caminhada

- Porto e praia. Preservar a amarração e o balanço do veleiro junto ao píer. Manter o naufrágio na faixa de areia, visível durante a interação e com a recompensa acessível.
- Ginásio de Pewter. Preservar o pódio frontal, as estátuas, a escada e o alinhamento com o tapete e a arena.
- Moradores. Preservar as rondas, as pausas e o atendimento onde o personagem está. A passada lateral com corpo frontal foi rejeitada. Verificar perfil, costas e frente, contato dos pés, direção dos acessórios e retomada depois da conversa.

Reproduzir os três pontos com `python tools/demos/pallet_walk.py --moradores record` e validar o percurso com `python tests/test_vale.py`.

### Revisão e19f3bd aprovada

- Usar os cinco moradores de `assets/maps/vale/moradores.png` como referência para NPCs novos e revisados. Preservar os detalhes do rosto, das roupas e dos acessórios em repouso e nas oito direções. O corpo acompanha a direção dos passos e as ferramentas deixam o rosto visível. Esta caminhada resolve a ressalva da revisão 4e77a01.
- Seguir o exemplo das estátuas de Pewter em todo pedestal de pedra. A sombra acompanha as duas faces inferiores até a quina, sem espaço entre a base e o chão.

Comparar com `previews/Moradores-do-Vale.mp4` da revisão e19f3bd e executar `python tests/test_residents.py` para conferir a caminhada e o contato dos pedestais com o piso.

### Pallet Viva · etapas 1 e 2 aprovadas na revisão 51ab499

Usar Pallet como referência nas próximas cidades. Adaptar os efeitos e as rotinas ao terreno, aos ofícios e aos pontos de encontro de cada lugar.

- Ambientação dinâmica. Manter os troncos firmes enquanto as copas balançam. Fazer as folhas caírem das árvores e a fumaça sair das chaminés. Restringir a correnteza e os reflexos à água. Ajustar a luz natural ao horário e ao clima.
- Vida na cidade. Os moradores se encontram, viram um para o outro e conversam. Ao atender o jogador, interrompem a rotina e depois a retomam. Preservar o lançamento e o recolhimento da linha no píer e a recepção, apresentação do produto e atendimento no balcão do Mart.

Comparar com `previews/Pallet-viva.mp4` da revisão 51ab499. Observar a cena com o jogador parado, aproximar-se dos moradores e conferir a retomada ao se afastar. Executar `python tests/test_pallet_life.py` e repetir essas verificações nas novas cidades.

### Viridian e Pewter · revisão f20f807 aprovada

- Em Viridian, preservar a conversa da jardineira com o caçador de insetos, a rega da floreira e a observação das borboletas. Manter as abelhas junto às colmeias em tempo seco durante o dia e o fogo, as faíscas e a fumaça na forja.
- Em Pewter, preservar o encontro do mineiro com a pesquisadora do museu, o impacto da picareta no quartzo, o exame da amostra com a lupa e a queda de folhas das árvores de outono.
- Nas próximas cidades, adaptar os ofícios e diálogos ao lugar. Usar a jardineira e a pesquisadora de `assets/maps/vale/especialistas.png` como referências visuais. Conferir o contato das ferramentas com as mãos e com o objeto de trabalho, a leitura dos rostos durante as falas, a retomada das tarefas após a interação e o atendimento nas lojas.

Comparar uma ronda completa com `previews/Viridian-e-Pewter.mp4` da revisão f20f807. Executar `python tests/test_city_life.py` e gravar com `python tools/demos/pallet_walk.py --cidades record`.

### Impacto do combate · revisão 8760ddf aprovada ("ficou bom")

Preservar o peso do nível no dano, os números maiores em críticos e golpes fortes, a queda dos derrotados e os selos de vantagem na barra. Comparar com `previews/combate-impacto.mp4` e executar `python tests/test_impact.py`.

### Orientação do usuário · combate aberto a vários Pokémon

O combate precisa permitir derrotar vários Pokémon de uma vez, como no PokeXGames. Toda mecânica nova de combate deve funcionar contra um alvo e contra um grupo. Executar `python tests/test_mob.py`. A primeira versão está em `previews/combate-em-grupo.mp4` e ainda aguarda a avaliação do usuário.

### Interface do Vale, direção visual aprovada

- Aprovado pelo usuário em 22/12/2026, ao ver as duas propostas, com "Pode ser, mistura as duas". A aprovação vale para a direção visual. O resultado aplicado em todas as telas ainda aguarda a opinião dele.
- Alcance. Campo, luta e janelas rápidas ficam discretos: fundo escuro quase transparente, cantos retos, linha fina e dourado só na escolha ou ação principal. Abertura, escolha do inicial, pausa, Pokédex, ficha e ginásio ficam sem caixas: cor do tipo, corte diagonal, Pokémon grande e letra condensada. Telas novas seguem uma das duas.
- Rejeitado. Interface em pixel art, por lembrar jogo antigo de GBA. Molduras metálicas ou douradas, por lembrar jogo genérico de celular. Aparência genérica de painéis iguais em todas as telas.
- Como verificar. Fotografar com `tools/checks/telas.py`, comparar as telas lado a lado, rodar `tests/test_interface.py` e conferir a prévia `tools/demos/interface_vale_demo.py`.

### Treinadores da Rota 3 aprovados

- Aprovado em 22/12/2026, com "Ficou bom, só faltou a musica mudar no duelo". Vale para os três treinadores: visual, convite, duelo em dupla, prêmio e objetivo.
- Música. Todo duelo precisa trocar a música ao começar e devolver a do lugar ao terminar, no jogo e nas prévias. A correção (tema próprio `treinador`) ainda aguarda a avaliação do usuário.
- Como verificar. Executar `tests/test_trainers.py` e `tests/test_music.py` e comparar com `previews/treinadores-rota-3.mp4`.

### Monte Lua aprovado

- Aprovado em 22/12/2026, na revisão `5535f92`, com "Ficou bom". A ressalva foi o andar sincronizado dos Pokémon, no jogo todo, resolvida em `df384f6`.
- Pedido do usuário. Pokémon do mesmo grupo não podem seguir o mesmo caminho ao mesmo tempo. Vale para todo selvagem, atual ou futuro.
- Como verificar. Executar `tests/test_moon.py` e `tests/test_roam.py` e comparar com `previews/monte-lua.mp4`.

### Passeio individual dos selvagens aprovado

- Aprovado em 22/12/2026, na revisão `df384f6`, com "Ficou bom agora". Preservar destino, ritmo, pausa e partida próprios de cada Pokémon, em todo o mapa. Comparar com `previews/passeio-individual.mp4` e executar `tests/test_roam.py`.
- Pedido do usuário. Pokémon parado não pode parecer travado nem ficar completamente imóvel. Vale para selvagens e parceiros de qualquer espécie. Executar `tests/test_idle.py`.

### Repouso vivo aprovado

- Aprovado em 22/12/2026, na revisão `8e21363`, com "Boa". Vale para selvagens e parceiros de qualquer espécie. Comparar com `previews/repouso-vivo.mp4` e executar `tests/test_idle.py`.

### Água e transparência

- Pedido do usuário em 22/12/2026. A água precisa ser mais bonita, e a transparência ao passar atrás de uma árvore precisava de revisão. A versão anterior apagava pedaços de telhado e tronco.
- Entregue na revisão `9f4768b`. À pergunta "Gostou da água e da transparência, e posso começar a limpeza visual?", respondeu "Pode". Autoriza a etapa seguinte e não traz ressalva, mas também não traz elogio explícito.
- Critério atual. O cenário nunca é apagado. Quem está coberto aparece só na parte coberta. Executar `tests/test_water.py` e comparar com `previews/agua-e-transparencia.mp4`.

### Limpeza visual, com ressalvas

- Entregue na revisão `a704bd3`. Resposta em 22/12/2026: "Melhorou, mas ainda tem coisas estranhas". Apontou o fogo feio e torto, máquinas e mesas que parecem flutuar e um sofá virado para a parede, e pediu esses detalhes no jogo todo.
- Cada prédio tem sala própria, coerente com a função. Executar `tests/test_cleanup.py`.

### Acabamento das peças, aguardando avaliação

- Pedido do usuário, válido para toda sala e área externa, atual ou futura. Nada flutua, nenhum móvel fica de frente para a parede, nenhum objeto entra em outro e fogo é pintado e se mexe.
- Como verificar. Executar `tests/test_contact.py`, olhar cada tela ampliada e comparar com `previews/acabamento.mp4`.

### Base online, aguardando avaliação

- Autorizada em 22/12/2026, depois do acabamento das peças. O jogo é para ser um MMORPG: sistema novo já nasce pensando em vários jogadores e em janelas que não param o mundo.
- Como verificar. Executar `tests/test_online.py` e comparar com `previews/mundo-online.mp4`.

### Skins e aparência, aguardando avaliação

- Pedido em 22/12/2026, com o pacote de nove skins do usuário: escolher skin, tamanho e a cor de boné, cabelo, olhos, pele, roupa de cima, roupa de baixo e sapatos. Nas palavras dele, "não quero nada estranho" nas animações.
- Em 22/12/2026 o usuário enviou a outra parte do pacote, com treze skins (Luffy, Zoro, Nami, Naruto, Hinata, Goku, Bulma, Ichigo, Rukia, Levi, Mikasa, Meliodas e Elizabeth). Os quadros foram igualados: a altura, a cabeça e a roupa não mudam entre parado e andando, nem as cores das peças entre o mapa e as ações.
- Alcance. Toda skin nova passa por parado, andar, montar, voar, surfar, teleporte e lançar, nas quatro vistas, no tamanho do jogo e ampliada.
- Como verificar. Executar `tests/test_outfits.py` e `tests/test_port_studies.py`, e comparar com `previews/skins.mp4`.

### Poses de ação e altura, aguardando avaliação

- Em 22/12/2026 o usuário rejeitou duas versões de montar, voar, surfar e teleporte: a sentada única e a desenhada por script. Enviou um pacote próprio com todas as poses e um guia de encaixe. Também rejeitou o tamanho Muito alto, que parecia gigante no mapa.
- Orientação explícita do usuário: "o surf é pra ser apenas na prancha, nao é pra ter surf montando em pokemon, a prancha é como se vinhesse do poder do pokemon". Substitui o Surf nas costas de Lapras e outros e o nado ao lado da prancha.
- Alcance. As poses são as do pacote, uma por direção, para toda skin dele. O Pokémon cria a prancha na margem e só volta ao desembarcar. O teleporte usa a pose e o efeito do pacote, nos tempos do guia. A altura muda pouco e a largura menos ainda.
- Como verificar. Executar `tests/test_outfits.py` e comparar com `previews/acoes.mp4`.

### Mundo compartilhado, aguardando avaliação

- Em 22/12/2026 o usuário autorizou o mundo compartilhado. Todos veem e enfrentam os mesmos selvagens, com uma vida só, XP e itens para todos que ajudaram e captura de um único jogador. Moradores ficam no mesmo lugar para todos.
- O usuário aprovou conta com senha e personagem online separado, que começa do zero e fica guardado no servidor. Verificar com `tests/test_accounts.py` e `previews/conta-online.mp4`.
- Como verificar. Executar `tests/test_shared.py` e `tests/test_online.py` e assistir a `previews/mundo-compartilhado.mp4`.

### Grupo e troca, aguardando avaliação

- Em 22/12/2026 o usuário autorizou começar a vida de MMO pelo grupo e pela troca entre jogadores. Verificar com `tests/test_social.py` e `previews/grupo-e-troca.mp4`.

### Amigos, aguardando avaliação

- Em 22/12/2026 o usuário autorizou a lista de amigos com conversa privada e convite para o grupo de longe. Verificar com `tests/test_friends.py` e `previews/amigos.mp4`.

### Duelo entre jogadores e convivência, aguardando avaliação

- Em 22/12/2026 o usuário autorizou fechar o online de uma vez: duelo entre jogadores sem perda na derrota, servidor no comando, conexão cifrada, bloqueio, silêncio, denúncia, troca de senha e comandos de administrador. Pediu etapas grandes, com um vídeo só no final. Verificar com `tests/test_versus.py`, `tests/test_orders.py`, `tests/test_shared.py` e `previews/duelo-online.mp4`.

### Mundo vivo, aguardando avaliação

- Em 22/12/2026 o usuário autorizou a segunda etapa grande: clãs, mercado entre jogadores, chefes do mundo e invasões, missões diárias, ranking e conquistas. Verificar com `tests/test_realm.py` e `previews/mundo-vivo.mp4`.

### Treinador em perigo, aguardando avaliação

- Pedido em 22/12/2026: "quando todos os pokemons do jogador morrerem, eu quero que o pokemon ataque o proprio player, como é no pxg, e que tenha algum tipo de perda ao morrer". Substitui a volta automática e gratuita ao Centro. O tamanho da perda (10% das moedas e da experiência do nível) foi escolha nossa.
- Alcance. Todo selvagem, inclusive em grupo, chefes e mundo online. Duelos e ginásios ficam de fora.
- Como verificar. Executar `tests/test_peril.py` e `tests/test_realm.py` e comparar com `previews/perigo.mp4`.

### Caça de verdade, aguardando avaliação

- Pedido em 22/12/2026: "o jogo ainda ta muito distoante de algo estilo pokexgames [...] quero que analise isso e me liste os motivos". O usuário autorizou começar pela caça.
- Alcance. Hunts cheias com retorno rápido, corpo no chão e Pokébola sem parar a luta, ordens ao parceiro e golpes de área maiores, no jogo sozinho e no mundo online. Substitui a captura do alvo vivo com 30% de vida e a chance de Shiny de 1 em 1500, que passa a 1 em 3000 porque há mais retornos.
- Como verificar. Executar `tests/test_bodies.py`, `tests/test_mob.py` e `tests/test_shared.py` e comparar com `previews/caca.mp4`.

### Painéis sempre à vista, aguardando avaliação

- Em 22/12/2026 o usuário autorizou o pacote "Visual e tela", com painéis de MMO sempre visíveis e uma cidade de amostra menos medieval. A amostra será Viridian, com desenhos que o usuário faz no Gemini a partir de `planejamento/pedidos/viridian-gemini.txt`.
- Alcance. Equipe, batalha, mochila, golpes, menu, registro e conversa no campo. Substitui a preferência por campo livre. A linguagem visual aprovada da interface não muda.
- Como verificar. Executar `tests/test_dock.py` e `tests/test_interface.py` e comparar com `previews/paineis.mp4`.

### Poses de luta dos iniciais, aguardando avaliação

- Em 23/12/2026 o usuário escolheu fazer desenhos próprios de ataque e enviou os 12 dos iniciais.
- Alcance. Preparar, golpe, soltar o poder e pancada em Pikachu, Charmander, Squirtle e Bulbasaur, como parceiros, selvagens e no mundo online.
- Como verificar. Executar `tests/test_actions.py` e `tests/test_body.py` e comparar com `previews/ataques-iniciais.mp4`.

### Fluidez, tela limpa e moradores, aguardando avaliação

- Em 23/12/2026 o usuário autorizou três das cinco melhorias propostas: jogo mais fluido, tela mais limpa e moradores mais naturais.
- Alcance. Quadros abaixo de 16,7 ms ao andar. Registro recolhido quando não há novidade e barra só com os golpes de quem está em campo, o que ajusta os painéis sempre à vista. Moradores separados nos encontros, pernas inteiras no passo e falas fora dos painéis e avisos.
- Como verificar. Executar `tests/test_smooth.py`, `tests/test_dock.py`, `tests/test_residents.py` e `tests/test_interface.py` e comparar com `previews/ruas-e-tela-limpa.mp4`.

### Viridian moderna · revisão d98bf45 aprovada ("Muito melhor")

- Em 22/12/2026 o usuário enviou os desenhos da cidade de amostra. Seis prédios deixaram de ser medievais, e a rua ganhou calçada, praça com Pokébola, postes, painéis, máquinas, bancos e árvores mais finas.
- Alcance. Em 22/12/2026 o usuário aprovou e autorizou levar o padrão a Pallet e Pewter. É a referência das próximas cidades: fachada de frente com símbolo luminoso, calçada, mobília moderna, praça própria, árvores de copa compacta e interiores com letreiro. Os desenhos novos são feitos pelo usuário a partir de `planejamento/pedidos/pallet-pewter-gemini.txt`.
- Substitui o visual medieval das cidades. Os moradores, as conversas e os ofícios aprovados de Pallet e Pewter continuam, adaptados aos prédios novos.
- Substitui, em Viridian, o fogo e a fumaça da forja pela solda da linha de montagem e pela fumaça da chaminé. Continuam a conversa da jardineira com o caçador, a rega, as borboletas e as abelhas junto às colmeias.
- Como verificar. Executar `tests/test_viridian_moderna.py`, `tests/test_city_life.py` e `tests/test_nightlife.py`, e comparar com `previews/viridian-moderna.mp4`.

### Combate contínuo, aguardando avaliação

- Pedido em 22/12/2026: "o combate parece muito como se fosse de turno [...] eu queria que fosse mais ou menos igual no pxg ou melhor, onde os pokemons podem soltar varias skills ao mesmo tempo, e dar ataque basico tambem quando nao usar nenhuma skill, claro tudo de uma forma muito equilibrada e balanceada".
- Alcance. Parceiro e selvagens, um contra um, grupos, ginásio, treinadores, duelo entre jogadores e mundo online. Recargas mais longas e selvagens com mais vida compensam os golpes sobrepostos.
- Como verificar. Executar `tests/test_flow.py`, `tests/test_mob.py` e `tests/test_versus.py` e comparar com `previews/ritmo.mp4`.

### Investida viva, aguardando avaliação

- Pedido em 22/12/2026: "oq ainda causa estranheza é na hora que o pokemon avança pra atacar o outro, parece uma imagem estatica indo pra cima entende?". Sobre o visual em alta definição, o usuário disse que "melhorou", sem aprovar por completo.
- Alcance. Ataques corpo a corpo, a distância e básicos, e a reação de quem apanha, para todas as espécies, dos dois lados e no mundo online.
- Como verificar. Executar `tests/test_body.py` e comparar com `previews/investida.mp4`.

### Itens, criação, prêmios e controle, aguardando avaliação

- Em 22/12/2026 o usuário autorizou a Etapa 3: atributos valendo de verdade, itens equipados, ovos e criação, mais contratos e prêmios, e controle em todos os menus.
- Alcance. Jogo sozinho e mundo online, com as mesmas contas no servidor. Os valores mantêm o tempo de luta do combate contínuo.
- Como verificar. Executar `tests/test_gear.py`, `tests/test_nursery.py`, `tests/test_prizes.py` e `tests/test_focus.py` e comparar com `previews/criacao-e-itens.mp4`.

### Shiny raro e valioso, aguardando avaliação

- Pedido em 22/12/2026: "a ideia é que eles sejam extremamente caros, raros, dificeis de capturar e mais forte".
- Alcance. Selvagens, pescaria, ovos, captura, força, Mercado, cores das 151 espécies e servidor. Substitui a chance de 5% da Etapa 3.
- Como verificar. Executar `tests/test_shiny.py` e comparar com `previews/shiny.mp4`.

### Visual em alta definição, aguardando avaliação

- Pedido em 22/12/2026: "o jogo ainda ta com um aspecto meio ragnarok online, mmorpg 2d antigo sabe? Nao é isso que eu quero" e "o pidgey que estava sendo atacado fica meio travado, isso nao pode acontecer". Escolhas do usuário: PokéXGames em alta definição, câmera um pouco mais perto, e bonecos, golpes e textos como o que mais incomodava.
- Alcance. Todo selvagem em luta, inclusive ferido e encurralado, continua andando e atacando. Personagens, peças e chão do Vale têm o dobro de detalhe, com os mesmos desenhos. Todo golpe tem o efeito do próprio tipo. Nome só no alvo e ao passar o mouse, e nome de golpe fora de cima dos personagens. Substitui os números ao lado da etiqueta.
- Como verificar. Executar `tests/test_flow.py`, `tests/test_stage.py` e `tests/test_strikes.py` e comparar com `previews/visual-hd.mp4`.

### Pallet, Pewter e Acampamento modernos, aguardando avaliação

- Autorizado em 23/12/2026 ("Muito melhor, pode sim"), com os 13 desenhos enviados pelo usuário.
- Alcance. Fachadas, ruas, praças, orla, mobília, árvores, luzes e todos os interiores das duas cidades, e o trailer do Acampamento. Substitui a aparência de vila antiga e as salas de madeira escura.
- Como verificar. Executar `tests/test_cidades.py`, `tests/test_vale.py` e `tests/test_nightlife.py`, e comparar com `previews/cidades-modernas.mp4`.

### Progresso e mundo, aguardando avaliação

- Autorizado em 23/12/2026 ("Pode"): nível do treinador, hunts para níveis altos, andares e mundo menos vazio.
- Alcance. Quatro andares ligados ao Monte Lua (níveis 22 a 100), doze contratos, nível, vocação e ofício do treinador, viajantes nas estradas e terminais nas cidades. As cidades novas vêm no pacote seguinte, com desenhos do usuário.
- Como verificar. Executar `tests/test_depths.py` e `tests/test_career.py` e comparar com `previews/progresso-e-mundo.mp4`.

### Captura com suspense e festa, aguardando avaliação

- Autorizado em 23/12/2026 ("Pode"): mais suspense nos balanços e comemoração própria para raro e Shiny.
- Alcance. Todo lance no corpo, no jogo sozinho e no mundo online. Raros e Shiny balançam mais devagar. Raro tem luz dourada, vinheta e cartão, e Shiny tem também uma cena depois da luta. As chances de captura não mudaram. Corrige as manchas da Ponyta e da Rapidash Shiny.
- Como verificar. Executar `tests/test_prize.py` e comparar com `previews/captura.mp4`.

### Escala dos Pokémon, aguardando avaliação

- Pedido em 23/12/2026: "o blastoise ta gigantesco, muito maior que os outros pokemons".
- Alcance. As 151 espécies, as Megas e as montarias. Os pequenos não mudaram. Os grandes foram reduzidos na mesma curva, e só Onix e Gyarados continuam gigantes. Substitui a escala em que Charizard e Venusaur passavam de duas vezes a altura de Kaio.
- Como verificar. Executar `tests/test_field_sizes.py` e comparar com `previews/escala-pokemon.mp4`.

### Cerulean, Casa do Bill e Vermilion, aguardando avaliação

- Autorizado em 23/12/2026 ("Pode começar o pacote 4"), com os desenhos enviados pelo usuário em quatro pacotes.
- Alcance. Rotas 4, 5, 6, 24 e 25, as duas cidades com interiores próprios, Caverna de Diglett, porto e S.S. Anne, ginásios de Misty e Surge, três treinadores, onze hunts, a história dos fósseis, da água e dos selos da Silph, dois temas musicais e o mapa em duas folhas.
- Como verificar. Executar `tests/test_leste.py`, `tests/test_vale.py` e `tests/test_trainers.py`, e comparar com `previews/cerulean-e-vermilion.mp4`.

### Cenário vivo, aguardando avaliação

- Autorizado em 23/12/2026 ("Pode"), como tarefa que não depende de desenhos do usuário.
- Alcance. Vento em rajadas nas copas, no capim e nas folhas em todas as áreas abertas, bandos de pássaros que levantam voo quando alguém chega perto, gaivotas na costa, borboletas de dia e neblina das 5 às 9 h. O véu de neblina do clima também mudou e não tem mais emenda.
- Como verificar. Executar `tests/test_alive.py` e `tests/test_pallet_life.py` e comparar com `previews/cenario-vivo.mp4`.

### Nível novo e evolução, aguardando avaliação

- Autorizado em 23/12/2026 ("Pode"), como tarefa que não depende de desenhos do usuário.
- Alcance. Todas as espécies. Nível novo com luz, som, cartão de ganhos e golpe novo aceso na barra, sem parar a luta. Evolução por nível ou pedra em cena de tela cheia depois da luta. Substitui a pausa de 4,3 s que congelava o jogo no meio do combate.
- Como verificar. Executar `tests/test_rise.py` e `tests/test_growth.py` e comparar com `previews/nivel-e-evolucao.mp4`.

### Interiores vivos, aguardando avaliação

- Autorizado em 23/12/2026 ("Pode"), como tarefa que não depende de desenhos do usuário.
- Alcance. Todas as salas do Vale. Atendentes que andam e arrumam prateleiras, visitantes que entram e saem, Pokémon da casa com carinho, janelas que seguem hora e chuva, telas, peixes e monitores em movimento. O Centro Pokémon deixou o estilo de taverna e segue o padrão das cidades modernas.
- Como verificar. Executar `tests/test_indoors.py` e `tests/test_room_scale.py` e comparar com `previews/interiores-vivos.mp4`.

## Missões com história

Situação: aguardando avaliação do usuário.

- **Autorizado em:** "Pode começar pelas missões com história".
- **Alcance:** seis histórias, uma em cada cidade ou acampamento (Pallet, Viridian, Pewter, Sopé, Cerulean e Vermilion), com pistas, entregas, escolhas que mudam falas e prêmio, um Pokémon que segue Kaio e mudanças que ficam no mundo. Aba Histórias nos objetivos, sinal dourado sobre quem tem algo a dizer e seta até a etapa atual.
- **Como verificar:** `tests/test_stories.py` joga cada história com todas as escolhas, recarregando o progresso no meio. Prévia em `previews/historias.mp4`.

## Verificação a cada revisão do mapa

1. Executar `python tests/test_vale.py` e `python tests/test_residents.py`. Verificar os acessos de todas as fachadas, a praça, o relevo, a navegação e as interações. Para as rotinas das cidades, executar `python tests/test_pallet_life.py` e `python tests/test_city_life.py`. Ao alterar personagens, executar também os testes de movimento, comportamento e silhueta.
2. Reproduzir os percursos pertinentes com `python tools/demos/pallet_walk.py` e as opções `--detalhes`, `--gruta`, `--bairros`, `--moradores`, `--cidades` ou `--pallet-viva`. Acrescentar `record` para gravar.
3. Assistir aos trechos alterados em escala de jogo. Registrar pendências separadamente das aprovações.

## Mega Evolução, aguardando avaliação

Desenhos do usuário sem redesenho, pouco maiores que a espécie, com os passos do pacote dele e o corpo do mesmo tamanho em todos os quadros. Dura 30 s em luta, com espera de 90 s, e a vida não muda. Vale para as 13 formas, no jogo sozinho, no mundo online e nos duelos. Verificar com `tests/test_mega.py`.

## Caminhada do Kaio com duas pernas, aguardando avaliação

- Rejeitado em 23/12/2026: "o personagem quando anda parece que tem 4 pernas ta muito estranho". De perfil, cada perna era uma cópia do par inteiro.
- Alcance. Kaio em todas as cores e tamanhos. Cada perna leva um tênis só, o joelho dobra na passagem e o braço é o do próprio desenho. Skins e moradores foram conferidos e já tinham duas pernas.
- Como verificar. Executar `tests/test_gait.py` e comparar com `previews/caminhada-do-kaio.mp4`.

## Vozes dos Pokémon, rejeitadas

- Rejeitado em 23/12/2026: "Ficou horrivel, nao gostei nem das suas nem do elevenlabs". Vale para os gritos gerados no ElevenLabs (o primeiro lembrava uma risada) e para os sintetizados por código.
- Alcance. O jogo continua sem voz de Pokémon. Nenhum som desses testes entrou no projeto. Não refazer por nenhum dos dois caminhos sem pedido novo do usuário.
