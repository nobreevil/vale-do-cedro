# Padrão para personagens do Vale do Cedro

Para cada treinador, NPC ou Pokémon novo, cadastre um Rig em actors.RIGS e crie uma instância Motion por indivíduo. Os três primeiros são exemplos. Não duplique a lógica de direção, colisão ou passada. Use Motion.move com o limite de percurso até o destino e o teste de terreno, Motion.look para mirar e Motion.pose no desenho. Use render.draw_group para a sombra, poeira e a ordem por profundidade.

Cada desenho fornece cinco vistas (front, down, side, up e back), orientadas para a direita quando diagonais ou de perfil. Motion espelha as vistas e os pontos de emissão para a esquerda. O retorno é uma superfície transparente e uma lista de vetores em relação ao chão, na base do personagem. O centro horizontal é metade da largura e o vertical é rig.anchor. O ciclo em radianos depende da distância andada. Ajuste a velocidade, passada, sombra, altura da etiqueta e anatomia por espécie. Inclua respiração, pausa, reação e ação conforme a função. Preserve a escala e o estilo de pixel art e verifique se as patas, objetos e efeitos aparecem sem cortes.

Rode test_motion.py e test.py com pygame-ce. Adapte os testes de ação à função de cada personagem. A prancha angles.py e a demonstração tour.py usam o trio original como referência de escala. Faça capturas equivalentes para os personagens novos. O jogo é para PC e as entregas para acompanhamento pelo celular são apenas vídeos MP4 em português. O usuário informou que as fotos não carregam no celular. Para detalhes estáticos, inclua uma pausa no vídeo.

Cada Rig recebe um Temperament. Execute Motion.react uma vez por passo da simulação depois de mover o ator e antes de desenhar. Informe combate, vida proporcional e posição relativa do estímulo percebido. Use o parâmetro mood no desenho para adaptar postura, respiração, piscada, atenção, cansaço e gesto de descanso à anatomia do indivíduo. A pausa deve congelar os relógios. Não atualize o comportamento ao desenhar. Teste com test_behavior.py.

Para os Pokémon futuros, priorize a fidelidade ao desenho do anime nas proporções, cores, marcas, expressão e silhueta, usando o material fornecido. Compare o resultado de frente, em diagonal, de perfil, de costas e durante as ações. Mantenha os efeitos ligados às partes móveis correspondentes. Respeite as limitações dos sprites em pixel art.

Use a perspectiva de RPG vista de cima das referências do jogador. A silhueta deve mudar com a direção. No perfil, sobreponha estruturas em profundidade e desenhe apenas o olho visível. Confira proporções, contraste e leitura na escala de jogo e na ampliação. Use paint.volume para luz e sombra graduais e Motion.pose para aplicar o acabamento comum uma vez. Verifique também se os efeitos saem do ponto certo no perfil.

Para movimentos articulados, componha as áreas de pele contíguas numa silhueta única antes de sombrear. Use paint.sculpt nas regiões unidas para evitar anéis ou juntas aparentes. Confira 04, 05 e 06 em movimento, verificando a orientação das costas, apêndices e pontos de emissão.

Para o combate, compartilhe o tempo de preparação, disparo, impacto e recuperação em combat.Move. Os efeitos partem dos pontos de emissão da pose atual. Use o instante do impacto para sincronizar dano, reação e som. Mantenha F8 para desligar tremor e escurecimento. Os arquivos WAV em audio são gerados por synth.py, que usa NumPy e SciPy somente na geração.

O relógio de Game avança com a simulação e pausa com ela. Mantenha em Lighting a luz ambiente, os lampiões e a iluminação dos golpes. Para uma nova fonte, informe posição, alcance e cor antes de draw_group. Aplique o mapa de luz antes dos efeitos emissivos e da interface. Para a prévia acelerada, use cycle.py sem mudar o tempo de jogo padrão. Teste com test_light.py. Os sons da floresta são gerados por ambience.py.

Weather em weather.py controla as transições do clima, poças e trovões pelo relógio da simulação. Marque golpes de água com element='water' em Move. Calcule o dano no início do golpe e aplique no impacto. Mantenha os clarões vinculados a F8. Gere os sons meteorológicos com rain_audio.py, valide com test_weather.py e grave a demonstração acelerada com clima_demo.py.

Para cada selvagem, instancie Wildlife com um ponto de origem e um perfil Territory. Ajuste por espécie a percepção, duração do alerta, território, alcance, distância de defesa e condições de fuga. Mantenha a rota e o perfil independentes do desenho. Atualize o controlador na simulação, antes de Motion.react. Confira test_wildlife.py e grave com wild_demo.py. O roteiro de encounter.py usa os mesmos comandos de movimento e combate do jogador.

O usuário prefere o visual original do Kaio. Preserve actors.trainer com pixel_step 2 e as proporções originais. A margem transparente de 16 pixels evita cortes. hero.draw_trainer é um estudo alternativo arquivado. Valide as poses com test_hero.py e grave o jogo com kaio_demo.py.

Na caminhada de Kaio, posicione cabeça e gola em relação aos ombros, sem aplicar uma segunda oscilação à cabeça. Em capture.Attempt, derive animação e áudio do mesmo relógio. Sucesso exige três balanços e luz verde central. Falha exige dois balanços, luz vermelha e retorno do alvo. O jogo só confirma a captura ao terminar a sequência. Gere os efeitos com ball_audio.py e valide com test_capture.py. O vídeo capture_demo.py usa uma semente fixa e um alvo já enfraquecido para demonstrar os dois resultados.

As costas de Kaio e as diagonais superiores usam kaio_back. Mostre a mochila entre os ombros, com o calcanhar voltado à câmera, sem a faixa frontal da jaqueta. Use o mesmo sprite capture.shell no jogo e na barra. Mantenha raio de 9 pixels no mundo, com giro e luz no botão. Compare o elenco sobre a grama com style_video.py, sem ampliar a Pokébola sozinha. Use sombras em poucos tons, contornos escuros e detalhes de luz localizados nos personagens.

Para cada Pokémon e cada skin nova ou alterada, faça a revisão anatômica nas oito direções antes da entrega. Use a mesma anatomia de base para variações de roupa e ajuste o que fica na frente ou atrás em cada vista. Revise a passagem entre direções, repouso, passada, ataque, recuo e impacto. Inspecione a ligação dos membros ao corpo, a postura dos ombros, a separação visual das mãos e dos pés, a continuidade do contorno e os pontos de emissão. Confira a escala do jogo e uma vista ampliada em movimento. Ajuste e confira de novo qualquer pose que pareça solta, comprimida, cortada ou desconexa.

Rode test_silhouette.py para cada Rig e inclua os parâmetros de ação de novas anatomias. Para skins que usam o mesmo desenho, reutilize as ações da espécie. Para apêndices ou ornamentos separados de propósito, verifique individualmente a ligação esperada. As verificações de pixels só detectam parte dos problemas. Complete a revisão visual percorrendo todos os ângulos. Use arm_grid.py e shoulder_demo.py como exemplos para Blastoise.

Em herd.Herd, cada membro tem Motion, perfil de percepção e posição próprios. Mantenha a silhueta e a escala da espécie. A formação segue o guia, com alerta compartilhado, fuga e reagrupamento. O primeiro clique inicia combate e os seguintes mudam o alvo principal do bando. Teste deslocamento, pausa, fuga, seleção e retorno em test_herd.py. Para a prévia com os papéis identificados e câmera de observação, use herd_demo.py. Gere o chamado de alerta com herd_audio.py.

Para combate em grupo, Herd.defend organiza os defensores, com vida e relógio de ataque por indivíduo. Herd.resolve aplica dano e troca o alvo principal se necessário. Ao mudar de alvo, mantenha o fim do jato no ponto de impacto original. Maré Alta usa tecla 4 e os mesmos raios WAVE_X e WAVE_Y para a marcação e a colisão no impacto. Verifique test_wave.py e grave com wave_demo.py. Gere o som com wave_audio.py.

Use apenas espécies de Pokémon que o usuário pediu ou aprovou. Não invente criaturas para substituir formas ausentes. A linha evolutiva está cadastrada em progress.KANTO_WATER. O parceiro inicial do protótipo é o Blastoise já aprovado. Não habilite uma forma sem o desenho correspondente. Verifique a progressão com test_growth.py e grave a subida de nível do Blastoise com growth_demo.py.

Para material enviado pelo usuário em ZIP, use import_refs.py com um ou mais pacotes. O catálogo local guarda imagens únicas, nomes e pastas de origem. O número sugerido é apenas uma pista. Confira visualmente a espécie antes de adaptar o material. A importação organiza referências, sem publicar sprites ou habilitar personagens automaticamente. Teste com test_refs.py.

Squirtle e Wartortle usam turtles.turtle com proporções e traços de cada estágio. A tecla P troca o parceiro fora de combate. Mantenha a experiência separada entre o Blastoise inicial e a linha que começa com Squirtle. Verifique o disparo pela boca, a passagem para os dois canhões e a leitura de arquivos antigos em test_growth.py. Use check_turtles.py para a inspeção e evolution_demo.py para gravar os dois combates e a caminhada nas oito direções. A gravação usa progresso temporário.

A revisão visual de cada novo personagem, Pokémon ou skin inclui python review_gait.py NOME (sem argumento percorre todos os Rigs). Inspecione as oito fases de cada direção, principalmente contato, troca de apoio e extensão máxima. Confira se a cabeça tem perfil, mandíbula e transição para a nuca coerentes com a espécie. Evite usar a mesma esfera em todas as direções. Verifique qual braço e perna estão próximos da câmera em cada diagonal, a distância entre mãos e tronco, a dobra dos cotovelos e se a cauda esconde a passada. Compare antes e depois na mesma escala e fase. Corrija o desenho específico de cada anatomia. Rode test_silhouette.py e revise também os quadros de ataque e reação.

A tecla 1 usa combat.PRIMARY por forma. Consulte Game.move para sincronizar recarga, mira, câmera, áudio, iluminação e impacto com a forma em cena. As demais teclas continuam usando MOVES. Gere os sons de Jato d’Água e Raio de Bolhas com primary_audio.py. Valide test_primary.py, teste a saída dos projéteis nas oito direções e grave primary_demo.py. A demonstração usa uma batalha independente para cada tomada e reproduz a segunda em meia velocidade.

A barra atual usa skills.BOOKS e Game.cast. M1 a M10 correspondem a 1 até 9 e 0. G usa suporte, P troca o parceiro fora do combate. O Stantler fica disponível após a captura e tem progresso próprio. A progressão da barra vem de Skill.level. Game(legacy=True) preserva os roteiros antigos de cinco comandos. A orientação anterior sobre a tecla 1 vale apenas para esses roteiros. Para novas formas, cadastre o livro, associe a pose de ataque e registre efeitos, sons e passivas. Confira lunge e a posição das etiquetas nos contatos. Gere som com skills_audio.py, teste com test_books.py e use book_demo.py e support_demo.py para as prévias.

A equipe usa party.roster e identifica cada parceiro pela chave de progresso. Mantenha a vida e os prazos de recarga de cada parceiro durante o encontro. F1, F2, F3 ou os cartões selecionam um parceiro. P percorre os parceiros disponíveis. A troca em combate congela a simulação por 1,16 s e tem intervalo de 2,5 s, exceto após nocaute. Só o parceiro em campo, capturas e experiência persistem ao reiniciar. Verifique test_party.py e grave party_demo.py.

Centro Pokémon na trilha oeste. C perto de clinic.DOOR inicia a recuperação da equipe fora de combate ou após encerramento. Preserve XP, captura, Pokébolas e prazos de recarga. O relógio de atendimento pausa com Esc. Verifique equipes completas e incompletas com test_clinic.py e grave clinic_demo.py com dados temporários. Os efeitos sonoros de atendimento são gerados por clinic_audio.py.

O Centro Pokémon mudou de lugar. A rota atual vai da floresta à ponte norte, Praça do Cedro, recepção, balcão e terminal de depósito. Enter interage com o lugar mais próximo. Não ofereça cura pela fachada. A enfermeira Lia atende após confirmação. O terminal usa party.owned e party.roster para manter a ordem dos parceiros e o inventário persistente de Growth. Armazene por chave individual e preserve vida, experiência e recargas. Mantenha um parceiro na equipe. Valide ida e volta, diálogo, cancelamento, guarda e retirada, reinício e retorno ao combate em test_clinic.py. A prévia é clinic_demo.py.

Ao planejar novas mecânicas, confira como afetam todo o elenco atual, famílias futuras, Pokémon selvagens e reservas. Para o mapa, considere rotas entre áreas, contexto da vizinhança, interiores, atividades, personagens e continuidade da exploração. Mostre os sistemas funcionando em conjunto no vídeo.

A praça é uma extensão contínua da floresta após a ponte norte. Use a escala de cedro.png, detalhamento de folhagem e pedra, sombras de contato, madeira e luz ambiente da região nas próximas áreas. Confira a junção do cenário nos dois sentidos, com personagem e parceiro, de dia e ao anoitecer. Evite trocar a escala ou usar blocos planos de cor. A posição da margem está em village_art.OFFSET. A entrada no Centro é na escada da fachada, e a tecla Enter na ponte não é necessária.

Use interface.py para painéis, texto, ícones e botões no campo e em interiores. A Lia usa o retrato de lia-centro.png no balcão e no diálogo. Mantenha as áreas clicáveis sincronizadas com o desenho e ofereça atalhos de teclado. Confira textos, recargas, janelas sobrepostas e pausa em 1100 × 660. Rode test_ui.py e test_dex.py e gere a prévia com dex_demo.py.

A identidade visual parte dos Pokémon, da tecnologia da Pokédex e dos terminais do Centro. Mantenha a paisagem detalhada da região. Nos controles use azul-marinho, branco, vermelho e ciano, retratos dos parceiros e símbolos dos golpes por tipo. Evite ornamentos de fantasia medieval. Cadastre novas formas em interface.DEX com dados coerentes com BOOKS e progress.LINES e confira as oito direções. Tab abre a Pokédex no campo e alterna abas dentro do PC.

## Estrutura modular e dados centralizados (Etapa 1)

O código vive em `src/vale/` (`engine/`, `gameplay/`, `actors/`, `world/`, `ui/`), com inicializador fino em `game.py`. Caminhos de arquivos e assets ficam em `src/vale/paths.py` (`assets/maps/`, `assets/portraits/`, `assets/audio/`, `previews/`). Espécies, atores, linhas evolutivas, golpes, tabela completa de 18 tipos, itens e metadados de mapa ficam centralizados em `data/` (`species.json`, `moves.json`, `types.json`, `items.json`, `maps.json`), carregados e validados por `src/vale/catalog.py`.

Não crie janela ou carregue superfícies dependentes de `display` no topo dos módulos. Use `ensure_display()` / `get_ui()` / `get_screen()` em `vale.game`. Execute a suíte completa com `.venv/bin/python tests/run_all.py` (incluindo `tests/test_catalog.py`) e gere prévias MP4 com `.venv/bin/python tools/demos/dex_demo.py`.

## Spritesheets pixel art, profundidade 2.5D e performance (Etapa 2)

Os personagens principais (`stantler`, `blastoise`, `wartortle`, `squirtle`, `trainer`, `attendant`) usam spritesheets 2D pixel art em `assets/sprites/<id>/` (`sheet.png` + `meta.json`), carregados por `src/vale/engine/spritesheet.py` e ligados automaticamente em `vale.actors.actors.RIGS` com `pre_finished=True`. Use `tools/art/extract_sheet.py` para recortar novas folhas de 5 vistas com silhueta única conectada, contorno escuro e `muzzles` válidos. O retrato em HD `assets/portraits/lia-centro.png` permanece exclusivo para o diálogo da Enfermeira Lia.

Props de primeiro plano (`assets/maps/props/`, extraídos por `tools/art/extract_props.py` e listados em `data/maps.json`) são ordenados junto aos atores por `sort_y` em `vale.engine.render.draw_group` via `vale.world.depth.load_map_props`. Mantenha os caches de poses (`motion._POSE_CACHE`), sombras projetadas (`lighting._CAST_CACHE`), sombras de contato (`render._contact_shadow`) e poças (`weather._pond_base`) para garantir >70 FPS mesmo em chuva + noite. A validação fica em `tests/test_visual_pipeline.py` e a prévia em `previews/etapa2-visual-25d.mp4` (`tools/demos/etapa2_demo.py`).

## Animações multi-frame reais (Etapa 2b)

As folhas de cinco vistas em `assets/sprites/<id>/` usam 8 linhas: `idle`, `idle_b` (respiração com pés fixos no chão), `walk0`..`walk3`, `attack` e `hurt`, sem squash/stretch artificial em `spritesheet.py`. `stantler` e `blastoise` usam quadros de caminhada (e ataque de `stantler`) desenhados por IA com paleta travada via `tools/art/assemble_anim_sheet.py`; `blastoise` (postura de ataque), `wartortle`, `squirtle`, `trainer` (Kaio, com cachecol ondulando) e `attendant` (Lia, acenando no diálogo) usam articulação limpa na grade pixel nativa via `tools/art/articulate_sprite.py`. Prévia anterior: `previews/etapa2b-animacoes.mp4` (`tools/demos/etapa2b_anim_demo.py`).

## Padrão PokeXGames HD 1× Sel-Out (Etapa 2c)

Para eliminar o aspecto de "billboard / Ragnarok Online" preservando a arte pintada à mão de alta qualidade, `tools/art/bake_pxg_1x.py` reprocessa as pinturas originais `1344×756` diretamente para **densidade nativa `1×` (`pixel_step=1`)** com:
1. **Contorno seletivo colorido de 1px (`sel-out`)** derivado do pixel adjacente (azul-marinho para pele/jaqueta azul, âmbar-escuro para casco/pelagem, bordô para cachecol) no lugar de borda preta grossa de 2px;
2. **Compressão oblíqua sutil (`aspect_y=0.87`) e escala compacta proporcional aos marcos** (`squirtle` 52px, `trainer`/`attendant` 66px, `wartortle` 72px, `blastoise` 92px, `stantler` 96px), paleta travada de 48 cores e rim light quente no topo;
3. **Harmonização de cor e textura ao mundo:** `UnsharpMask` apenas no RGB (mantendo alfa limpo), curva gamma adaptativa (`1.34` para sprites claros de estúdio, `1.04` para Kaio), leve roll-off de altas-luzes, saturação média `+6%`, balanço quente dourado (`R×1.04, G×1.01, B×0.89`) e AO mais profunda nos pés com bounce oliva da grama;
4. **Sombras suaves orgânicas e luz interna:** `lighting.cast` e `atmosphere.shade` usam sombra oliva-âmbar `(14, 18, 9)` com `step=2` e `box_blur(2)` em cache (alpha diurno `58`), e `village.draw` aplica tint quente das lanternas `(248, 224, 192)` em Lia (`y=248`, chip `164`) e Kaio dentro do Centro Pokémon.

Prévia anterior: `previews/etapa2c-pxg-hd.mp4` (`tools/demos/etapa2c_pxg_demo.py`). Validado com `22/22` testes em `tests/run_all.py` e `9.02 ms/frame` (`110.9 FPS`) em chuva + noite.

## Pokémon individuais, equipe de 6, PC em Boxes e spawns (Etapa 3)

Cada Pokémon capturado ou inicial é uma instância individual `PokemonInstance` (`src/vale/gameplay/pokemon.py`) com `uid` único, `line`, `xp_total`, `ivs` (0–31 por atributo), `nature` (10 naturezas PT-BR com modificador ±10%), `shiny`, `box` (`None` na equipe, `0..3` nas Boxes 1–4) e `captured_at`. `Growth` (`src/vale/gameplay/progress.py`) persiste o formato v2 com migração automática de saves v1 e mantém compatibilidade com `total` e `stored`.

- **Equipe de 6 (`F1`–`F6`):** `party.KEYS_PARTY` suporta até 6 slots (`MAX_PARTY = 6`). `interface.partybar` reduz automaticamente a altura dos cartões quando `len(team) > 3` para caber acima da hotbar sem sobreposição. O Centro Pokémon (`clinic.py`) cura todos os 6 membros em grade 2×3 com sinos espaçados (`clinic{i % 3}`).
- **PC em Boxes:** `village.py` e `interface.depot` oferecem 4 Boxes (`BOX_CAPACITY = 20`), paginação de 5 linhas (`<`/`>`), atalhos `Q`/`E` para trocar Box, proteção de mínimo 1 na equipe e máximo 6/6, e envio automático da 7ª captura para a primeira Box com espaço.
- **Mundo multi-inimigos e respawn:** `data/maps.json` (`extra_spawns`) registra `squirtle_nw`, `stantler_east` e `wartortle_south`, gerenciados por `src/vale/gameplay/spawns.py` (`SpawnManager`). O jogador alterna alvos via clique ou tecla `T`, visualiza marcadores no minimapa, captura por percentual (`<= 30%`) sem encerrar o mundo aberto, e os spawns retornam após `respawn` segundos com novos IVs/natureza/chance Shiny (`5%`). Validado por `tests/test_etapa3.py`. Prévia anterior: `previews/etapa3-equipe-boxes-spawns.mp4` (`tools/demos/etapa3_demo.py`).

## Combate tático completo (Etapa 4)

O modo jogável (`main()`) roda com `Game(..., tactical=True)`, mantendo `tactical=False` como padrão apenas para os testes determinísticos legados. Toda a lógica vive em `src/vale/gameplay/tactics.py`:

- **Tabela de 18 tipos, STAB e stats:** `type_multiplier()` lê `data/types.json` (suporta tipos duplos); `compute_damage()` escala por nível/IV/natureza (`PokemonInstance.stat_block`), aplica STAB `1.25×`, chuva (`Água 1.25×`, `Fogo 0.75×`), Torrent `1.5×`, Intimidate `0.8×`, penalidade de queimadura (`0.75×` físico) e crítico (`6.25%`, `1.5×`).
- **5 efeitos de status (`StatusTracker`):** `sleep` (`SONO`), `confusion` (`CONFUSO`, 30% auto-dano), `burn` (`QUEIM.`, DoT 6), `paralysis` (`PARAL.`) e `poison` (`VENENO`, DoT crescente), com badge abaixo da barra do alvo e partículas em `render.py`.
- **Telegraphs, esquiva (`Espaço`/`Shift`), auto-ataque (`V`), hitstop, câmera lerp e whiteout:** ataques inimigos criam elipse de perigo 2.5D no chão (`draw_telegraph`); esquivar concede rastro ciano e invulnerabilidade (`0 dano` + `ESQUIVOU!`); auto-ataque dispara projéteis leves entre habilidades; `hitstop` congela impactos fortes por `40–55ms`; a câmera suaviza via `lerp`; derrota total aciona transição para a Enfermeira Lia com toda a equipe curada. Validado por `tests/test_etapa4.py`. Prévia anterior: `previews/etapa4-combate-tatico.mp4` (`tools/demos/etapa4_demo.py`).

## UI/UX polida: tela inicial, configurações, Battle List e Pokédex escalável (Etapa 5)

- **Configurações persistentes (`src/vale/settings.py` + `src/vale/ui/options.py`):** `Settings` salva `configuracoes.json` (volume de ambiente `music`, efeitos `sfx`, `effects`, `auto_attack`, `fullscreen` e `show_fps`), atualiza `VOLUME` lido por `combat.play()` e `lighting.mix_forest()`. `OptionsMenu` é compartilhado entre tela inicial e menu de pausa (tecla `O` ou botão dividido na linha de `F8`), com retângulos de clique sincronizados ao desenho.
- **Tela inicial animada (`src/vale/ui/title.py`):** `run_title()` em `game.py` exibe a Trilha do Cedro com personagens animados, logo, resumo do save, confirmação antes de substituir o progresso em **Novo jogo**, **Configurações** e **Sair**.
- **Painel Batalha / Target Lock (`interface.battle_list`, `spawns.targets`/`lock`):** lista selvagens próximos com retrato, nível, HP e indicador de aggro/Shiny. Clique ou tecla `T` trava o alvo, ativa o retículo 2.5D giratório no chão (`interface.lock_reticle`) e mantém a barra superior visível mesmo antes do primeiro golpe.
- **Pokédex escalável e oclusão de HUD:** `interface.pokedex` pagina automaticamente de 4 em 4 (`<`/`>`), exibe `Capturados X/Y` e selo Pokébola nos capturados. `game.tag()` consulta `interface.hud_rects()` para ocultar tags do mundo que passariam por baixo dos painéis fixos. Validado por `tests/test_etapa5.py`. Prévia atual: `previews/etapa5-ui-polida.mp4` (`tools/demos/etapa5_demo.py`).

## Etapa 6 • Interface do Vale
A interface usa coordenadas lógicas de 1100 × 660, fontes locais e ícones em assets/ui. Reutilize design.py para painéis, textos e ações, com amarelo na ação principal e verde-água para energia e foco. Preserve o contexto Pokémon e a paisagem do Vale na abertura. Confira o painel recolhível com B, seis parceiros, cinco alvos, cura, PC e cada tipo de entrada no teclado e mouse. Teste com tests/run_all.py e grave tools/demos/etapa6_demo.py. Mantenha os saves de demonstração temporários e fora do projeto.

Etapa 7. Preserve o campo livre por padrão. Não duplique a identificação dos atores no mapa e no HUD. Valide cliques nos modos compacto e expandido. Preserve o canal 3 para a trilha. Use sons próprios por ação, reservando clinic0 a clinic2 para o atendimento. A prévia atual usa tools/demos/etapa7_demo.py.

Na expansão leste, `world/east.py` usa coordenadas locais de `data/maps.json` e a mesma origem no cenário, no minimapa e nas colisões. Os trajetos de selvagens são globais. Teste a travessia nos dois sentidos com o parceiro, as margens bloqueadas e a persistência do baú em `tests/test_world.py`. O canal 4 do mixer fica reservado à cachoeira gerada por `tools/audio/cascata.py`. Grave com `tools/demos/etapa8_demo.py`.

## Folhas originais de quatro direções
Para material no formato de Bulbasaur e Geodude, mantenha o PNG RGBA do pacote intacto em `assets/sprites/<id>/sheet.png`. Use `layout` igual a `cardinal` no meta.json, com linhas sul, norte, oeste e leste e colunas de repouso e duas passadas. Use as duas laterais originais inclusive nas diagonais correspondentes. Preserve os contornos e confira os offsets de registro pelo tronco, sem separar membros. O jogador usa Motion com oito direções de deslocamento. Revise cada vista na escala do mapa e ampliada. Use tests/test_cardinal.py, tests/test_silhouette.py e tools/demos/sprites_demo.py. Valide a espécie e os pontos da rota contra o habitat em data/maps.json.

## Percurso contínuo
Use uma origem comum para colisões, câmera, minimapa e atores. Na gruta, converta as rotas locais uma vez com east.cave_specs e mantenha os encontros no SpawnManager do mundo. A entrada e a saída são feitas a pé. Preserve o parceiro no percurso e confirme a captura após recarregar o progresso. Execute tests/test_world.py e grave a jornada com tools/demos/etapa8_demo.py --battle.

## Progressão e encontros
Leia JORNADA.md antes de expandir o mundo. A praça e a trilha inicial são seguras. Preserve os iniciais fora das tabelas de encontros do começo, mesmo quando o habitat é compatível. Valide o encontro principal, os adicionais, as rotas e o reaparecimento. Use Growth.begin para uma jornada nova. Growth() sem escolha mantém a equipe histórica de simulação. Confira tests/test_clearings.py e tests/test_world.py com os dois parceiros e grave tools/demos/etapa8_demo.py --first.

## Golpes e temperamentos dos selvagens
No modo tático, `gameplay/instinct.py` escolhe os golpes em BOOKS conforme a espécie, o nível, o alcance e a recarga. PSY permanece só nas simulações antigas. Cadastre `temper` por encontro em data/maps.json. Arisco só reage e foge ferido, territorial avisa e defende a área, agressivo ataca primeiro. Mantenha o aviso mínimo de 0,85 s antes do impacto. Sobre a trilha aberta nenhum selvagem toma a iniciativa. Na gruta, mantenha a rota até o baú fora do alcance de percepção. Desenhe os golpes em `engine/foe_fx.py`. Valide com tests/test_instinct.py e grave tools/demos/instintos_demo.py.

## Desafios de ginásio
`gameplay/gym.py` reúne equipe, prêmio, posições e regras de cada líder em GYMS. O Pokémon do líder é um WildSpawn temporário com `trainer`, usa a IA e os golpes dos selvagens e nunca pode ser capturado, dar saque ou contar para contrato. `g.duel` fica ativo do convite aceito até a vitória ou derrota e `g.trial` abre o convite ou a cerimônia. Ao criar uma ação nova do jogador, decida se ela vale durante `g.duel`. As insígnias ficam em `Growth.badges` e o prêmio inicial é único. Para outro líder, cadastre o golpe de assinatura com aviso de pelo menos 0,85 s, janela de resposta e um caminho para os quatro iniciais. Valide com tests/test_gym.py e grave tools/demos/ginasio_demo.py.

## Sessão salva
`gameplay/session.py` lê e devolve posição, direção, vida por indivíduo e horário em `Growth.session`. Só o laço de `main` salva a sessão (`tick`, pausa e fechamento). A simulação, os testes e as demonstrações não gravam sozinhos. Todo estado novo que deva sobreviver ao fechamento passa por `clean`, `capture` e `restore`, com valor padrão para arquivos antigos. Golpes, recargas, clima e desafio de ginásio recomeçam. Valide com tests/test_session.py e grave tools/demos/sessao_demo.py.

## Economia da jornada
Um Novo jogo usa `journey_qty` em data/items.json. `starting_qty` serve só à equipe histórica de simulação. Compra e venda acontecem no balcão (`Game.open_shop`), e o botão da mochila chama `find_shop`, que indica o caminho (M abre o mapa). Contratos pagam o mesmo valor em XP e em moedas. No modo tático, R não reinicia nem cura. O parceiro desmaiado troca com P ou anda até o Centro, e o selvagem desiste quando Kaio passa de 365 px. Valide com tests/test_market.py e grave tools/demos/mercado_demo.py.

## Aulas de Carvalho
`gameplay/tutorial.py` observa o estado do jogo e avança uma aula por vez (LESSONS), guardada em `Growth.lesson`. None significa concluído, inclusive em arquivos antigos. Nada fica bloqueado e Backspace encerra. `spare` mantém de pé só o Pokémon da aula enquanto houver Pokébolas. A seta usa `waypoint`, que desvia de obstáculos. Dicas avulsas entram em `hint`, uma vez cada. Ao mudar uma tecla ou o balcão do Centro, atualize os textos e rode tests/test_tutorial.py, que joga as aulas com os quatro iniciais. Grave tools/demos/aulas_demo.py.

## Noite e vida do cenário
`engine/nightlife.py` acende postes, janelas e letreiros no Vale. `Valley.place` registra em `g.vale_lights` o que está em cena. Ao cadastrar uma fachada nova em BUILDINGS, acrescente suas regiões em GLOW e confira se só vidro, lanterna ou letreiro acende. As luzes são recortadas pelo que passa na frente. Plantas baixas (GRASS) inclinam perto de Kaio e do parceiro, vaga-lumes só aparecem sobre grama em noite sem chuva. Números de dano ficam ao lado da etiqueta e os textos de nome usam `design.fit`. A transição entre cenas usa `Game.veil`, contada em `step`. Valide com tests/test_nightlife.py e grave tools/demos/noite_demo.py.

## Controles, corrida e mapa
`vale/controls.py` guarda as ações, as teclas padrão e a leitura do controle. O código do jogo compara sempre com a tecla padrão: `Game.press` traduz a tecla física e `keydown` recebe a padrão, como nos testes e no controle. Uma ação nova com tecla própria entra em `controls.ACTIONS`. Nos textos, use `controls.of(ação)` ou o formato `X    Ação`, que `design.label` traduz por `localize`. Janelas de `Game.modal` usam as teclas fixas escritas nelas. A corrida (`Game.pace`) vale só fora de combate e desafio, com o parceiro acelerado por `chasing`. O mapa está em `ui/atlas.py`. Lugar, rota ou selvagem novo precisa entrar em PLACES, e mudança de terreno pede `python tools/art/bake_map.py`. O destino usa uma busca em largura por células livres e fica em `Game.trip` (`Game.route` é outra coisa). Descrições de menu têm pelo menos 13 px. Valide com tests/test_controls.py e grave tools/demos/controles_demo.py.

## Impacto do combate
`tactics.level_factor` pesa a diferença de nível no dano. Até 3 níveis nada muda, o parceiro chega a ×3 e o selvagem mais forte fica em ×1,35. O auto-ataque não recebe esse peso, para sobrar vida na hora da captura. Toda derrota de selvagem ou Pokémon de líder passa por `Game.down`, que registra a queda em `g.fallen`. O desenho está em `engine/faint.py` e vale para qualquer espécie. O parceiro sem vida usa `g.pet_down`. Na barra, `interface.versus` define o alvo e `tactics.matchup` o selo do golpe: seta verde forte, laranja fraco, X sem efeito, seta dupla para ×4 ou ×0,25. Números de 26 px ou mais entram com salto (`CombatPopup.scale`). O som da queda vem de `tools/audio/faint_audio.py`. Valide com tests/test_impact.py e grave tools/demos/impacto_demo.py.

## Luta contra grupos
O combate é aberto a vários selvagens ao mesmo tempo, como no PokeXGames. `gameplay/mob.py` cuida disso. O alvo travado usa os campos de `Game` e cada outro lutador guarda o estado em `WildSpawn.fight`, com `engaged` ligado. Para aplicar qualquer regra a um deles, use `with mob.lens(g, sp)`, sem duplicar a lógica. `mob.reach_of` define a área: contato acerta um alvo, jatos e feixes acertam a linha, energia estoura em volta do alvo e Surf usa a onda. Todo golpe novo precisa funcionar com um e com vários alvos, e todo inicial tem um golpe em área até o nível 5. O grupo divide `WARNINGS` avisos simultâneos e nunca reduz o aviso mínimo de 0,85 s. Trocar de alvo mantém o anterior na luta. Ginásio e aulas de Carvalho continuam com um oponente. Os indivíduos extras vêm de `vale.companions` com id terminado em `#n`. Valide com tests/test_mob.py e grave tools/demos/grupo_demo.py.

## Publicação das etapas

Ao concluir e testar cada etapa, conferir o histórico atualizado de nobreevil/vale-do-cedro, preservar alterações remotas e enviar os commits da etapa para main sem forçar o push. Confirmar o commit publicado com git ls-remote e informar qualquer bloqueio. Não incluir credenciais, saves ou arquivos pessoais.

## Plano de mundo aberto

Antes de iniciar uma subetapa, consulte [a ordem das 12 subetapas](planejamento/mundo-aberto.md). JORNADA.md descreve capítulos narrativos independentes dessa numeração. Ao alterar terreno ou colisões, siga [a compilação de setores](planejamento/setores.md).

## Regra permanente de aprovação do usuário

Antes de planejar qualquer alteração, ler [os padrões do Vale](planejamento/padroes-do-vale.md). Toda vez que o usuário aprovar um acerto, registrar nesta mesma etapa o comportamento aprovado, seu alcance e como verificá-lo. Preservá-lo nas entregas seguintes e aplicá-lo a casos equivalentes. Acrescentar um teste de regressão quando o critério for mensurável. Conferir os padrões afetados antes de publicar. Se o usuário mudar a orientação, atualizar o registro indicando a regra substituída. Não inferir aprovação pelo silêncio, pela passagem de etapa ou por testes bem-sucedidos.
