# Vale do Cedro

A aventura começa em Pallet. Consulte o [atlas de Kanto medieval](planejamento/README.md) para a geografia proposta.
Protótipo 2D local para PC em Python e pygame-ce. Sem servidor multiplayer. Leia `AGENTS.md` para o histórico técnico e os critérios de arte. A prévia de sprites é `previews/sprites-originais.mp4`. O usuário acompanha pelo celular e quer receber vídeos MP4 em português. Preserve o projeto e o estilo detalhado da floresta, da praça e do Centro. Evite estética de GBA e fantasia medieval genérica.

## Estrutura
- `game.py` — inicializador fino na raiz (`python game.py`)
- `src/vale/` — código-fonte modularizado:
  - `paths.py` — caminhos centrais de dados, assets e prévias
  - `catalog.py` — carregador e validador único de `data/*.json`
  - `settings.py` — configurações persistentes (áudio, efeitos, auto-ataque, tela cheia, FPS)
  - `game.py` — loop principal, tela inicial e `Game` (sem efeitos colaterais de janela no import)
  - `engine/` — `forest`, `paint`, `motion`, `spritesheet`, `behavior`, `lighting`, `weather`, `atmosphere`, `render`
  - `gameplay/` — `tactics`, `pokemon`, `spawns`, `combat`, `skills`, `capture`, `progress`, `party`, `wildlife`, `herd`, `clinic`, `growth_fx`
  - `actors/` — `actors`, `turtles`, `nurse`
  - `world/` — `village`, `village_art`, `east`, `depth`
  - `ui/` — `design`, `interface`, `title`, `options`
- `data/` — fonte única da verdade em JSON (`types.json`, `moves.json`, `species.json`, `items.json`, `maps.json`)
- `assets/` — mapas (`maps/` + `maps/props/`), spritesheets (`sprites/`), retratos (`portraits/`) e áudios (`audio/`)
- `tests/` — suíte automatizada (`tests/run_all.py` roda os 29 testes isolados)
- `tools/` — `art/` (`bake_pxg_1x.py`, `extract_sheet.py`, `extract_props.py`), `audio/`, `demos/` (`etapa8_demo.py`), `inspect/` e `archive/`
- `previews/` — vídeos MP4 de validação
- `referencias/` — catálogo visual importado (não são espécies jogáveis automaticamente)

## Executar
Use Python 3.12 em ambiente virtual (`.venv`):
```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python game.py
```
O progresso local fica em `progresso.json` e as preferências em `configuracoes.json` (ambos ignorados pelo Git; progresso compatível com saves v1 e v2). Na tela inicial escolha **Continuar**, **Novo jogo**, **Configurações** ou **Sair**. Em jogo: `WASD` move, `Enter` interage, `Tab` abre a Pokédex ou muda a aba do PC no Centro, `F1` a `F6` escolhem parceiro, `T` ou o painel **Por perto** travam o alvo selvagem, `B` recolhe a lista, `H` oculta a interface, `Espaço`/`Shift` esquiva tática, `V` liga/desliga auto-ataque, `1` a `0` usam golpes, `G` dá suporte, `E` captura, `I` abre a mochila, `Q`/`E` trocam Box no PC, `O` (na pausa) abre Configurações e `Esc` volta.

## Bairro oeste de Pallet

Em Novo jogo, escolha seu parceiro no laboratório. Ao voltar com um arquivo que já tem inicial, siga a rua de pedra para oeste a partir do Centro. Use **Enter** perto de uma porta ou placa. Dentro das casas, ande para cima e use **Enter** para interagir. Desça até a saída ou use **Esc** para voltar à rua.

Carvalho oferece uma pesquisa opcional. A boticária troca duas frutas por uma Poção. Na rua ao sul ficam a casa de Kaio e a feira. Examine o poço e leia o mapa em casa para descobrir duas pistas. A placa ao norte e o cais indicam os rumos das futuras rotas 1 e 21. Por enquanto, os caminhos de caça começam na ponte ao sul da praça.

## Passeio por Pallet

A partir da praça, siga para oeste pela rua do laboratório. Depois do arquivo e da escola ficam a padaria e o moinho. Na rua de baixo, o armazém fica entre a casa das expedições e a casa do pescador. Ao sul, o calçadão liga os píeres.

- **Farinha** — Consulte o moinho e leve a encomenda à padaria para receber duas Pokébolas.
- **Óleo** — Retire o óleo no armazém e entregue no farol para receber três Pokébolas.

As entregas são opcionais e pagam uma vez por arquivo. Dentro do prédio, avance em direção ao balcão e pressione **Enter**. Para pescar ou usar Surf, procure as margens do Salto. Os píeres de Pallet são pontos de observação. A travessia da Rota 21 continua fechada.

## Caças e contratos de Pallet

Caçar dá XP para Kaio e o parceiro ativo desde a escolha do inicial. Use **L** fora de combate no exterior para abrir o mural. Clique ou use **1**, **2** ou **3** para aceitar, pausar, retomar ou receber a recompensa. Use as setas esquerda e direita ou clique nas abas para alternar entre Pallet, Trilha e Gruta e águas. Cada contrato pode ser repetido.

Consulte o [guia de habitats](planejamento/habitats.md). A pesca com **K** considera a posição da boia. As espécies marinhas ficam reservadas para o litoral. Para o contrato de Poliwag, pesque e derrote o alvo. Capturá-lo conta para a sequência de capturas, sem registrar vitória na tarefa.

Use **N** perto do pomar, das margens de Surf ou da pedreira para rastrear Snorlax, Gyarados ou Onix Alfa. Os Alfas de Charizard e Gengar ficam reservados para áreas futuras. A praça permanece segura.

Para a ronda, caminhe da ponte sul à ponte da cachoeira e volte. **J** consulta a história opcional da Lia.

## Desenvolvimento e Testes
Instale também `numpy`, `scipy` e `pillow` (além de `ffmpeg` e `fonts-liberation` no sistema):
```bash
.venv/bin/python tests/run_all.py
.venv/bin/python tools/demos/etapa8_demo.py
```
## Kanto no Vale do Cedro
O catálogo reúne os 151 Pokémon de Kanto e Stantler. Abra a Pokédex com Tab, digite o número da espécie, use Page Up ou Page Down e clique em um golpe para assistir ao efeito. A simulação fica pausada. A prévia usa um perfil temporário em tools/demos/kanto.py.

As folhas, os ícones, os efeitos e a ordem dos 745 espaços de golpes vêm dos dois pacotes fornecidos. Há 67 golpes e 66 efeitos distintos. Explosion e Self-Destruct compartilham a arte. Os dados de altura, peso, atributos e referências de golpes vêm das [tabelas da PokéAPI](https://github.com/PokeAPI/pokeapi/tree/master/data/v2/csv). Para refazer a importação, execute `python tools/importers/kanto.py pack_kanto_skills_pxg.zip pack_kanto_pxg.zip pasta_csv` com pokemon.csv, pokemon_stats.csv e moves.csv. O jogo funciona offline.

Os níveis de aprendizado, danos, tempos e alcances usam um balanceamento inicial. Os sons reutilizam o banco local. Transform copia o repertório por 15 s e Teleport concede esquiva. O catálogo não libera capturas nem cria cadeias evolutivas novas. O percurso e os iniciais continuam definidos em JORNADA.md.

## Interface do Vale • Etapa 6
A arte da abertura, os ícones Lucide (ISC e MIT) e a fonte Outfit (SIL OFL) estão em `assets/ui` com as respectivas licenças. O jogo carrega tudo localmente. Use os controles de volume com clique ou arraste. A tecla V e o painel de ajustes compartilham a preferência de auto-ataque. Na Pokédex, clique na ilustração para girar, use as setas laterais para trocar de espécie e passe o mouse nos golpes para ver os atributos.

## Etapa 7 • Exploração e áudio
A barra de golpes aparece durante o combate, ao travar um alvo, clicar em Golpes ou manter o mouse na região inferior ao lado dos atalhos. Use B para revelar os selvagens. Passe o mouse nos retratos e nos Pokémon no campo para ver detalhes.

A música original e os efeitos são arquivos pré-renderizados. Para regenerá-los em Linux, use tools/audio/vale_score.py com NumPy, SciPy, pyFluidSynth, libfluidsynth e TimGM6mb. O jogo só precisa dos WAV. A prévia usa uma mixagem estéreo normalizada para celular.

## Cachoeira de Pallet
Saia pela trilha leste, atravesse a ponte e siga o caminho ao norte entre os dois lampiões. Caminhe pela passagem até a gruta de Pallet com seu parceiro. Use Enter ou clique perto do baú para abri-lo e volte pelo caminho ao sul. O baú concede três Pokébolas e duas Poções uma vez por arquivo de progresso.

## Sprites de Kanto
O carregador lê as folhas transparentes de 64 × 64 por quadro do pacote enviado. Cada direção usa as duas passadas e o repouso. Nas diagonais aparecem os perfis e as ações reaproveitam poses existentes. Em Novo jogo, escolha Pikachu, Charmander, Squirtle ou Bulbasaur no nível 5 com as setas, teclas 1 a 4 ou mouse. Confirme com Enter ou clique no botão de escolha. O bairro e a praça ficam livres de encontros. A trilha tem Pidgey, Caterpie e Rattata. Um Stantler vive no bosque do Salto e um Geodude na pedreira. Use J no caminho para consultar a tarefa de Lia. Consulte [JORNADA.md](JORNADA.md) para ver o percurso e as propostas de progressão. Dentro da gruta, use T para mirar no Geodude, reduza a vida dele a 30% ou menos e use E para tentar capturá-lo. O local de captura fica salvo com o Pokémon.

Na praça, suba os degraus do Centro Pokémon. Seu parceiro aguarda na praça. Use Enter no balcão para falar com Lia ou no terminal da direita para abrir o depósito. Desça pelo tapete para voltar à praça.

## Porte no mapa

O Kaio mede cerca de 67 pixels de frente. O porte vem da maior dimensão visível prevista em data/field_sizes.json. Pequenos ficam abaixo de 60 px, médios vão de 60 a 99 px, grandes de 100 a 159 px e gigantes começam em 160 px. A proporção é artística. O comprimento dos Pokémon serpentinos e a envergadura dos voadores também contam. As miniaturas continuam ajustadas ao espaço de cada menu.

Para uma espécie nova, adicione seu identificador e o tamanho alvo em pixels como valor numérico em data/field_sizes.json. Ao trocar a arte, mantenha ou ajuste o campo span e execute `python tools/importers/measure.py`. A ferramenta mede todas as poses sem modificar os PNGs. Confira `python tests/test_field_sizes.py`, `python tests/test_silhouette.py` e a comparação `python tools/demos/kanto.py --sizes` com perfis temporários. Os grupos do vídeo não alteram os encontros da jornada.

## Exploração com o parceiro

Pressione **X** e escolha uma ação com o mouse ou os números de 1 a 9. O cadeado indica incompatibilidade com a forma atual. Consulte as ações na Pokédex. O menu não pausa o combate.

| Tecla após X | Ação | Nível mínimo | Uso |
|---|---|---|---|
| 1 | Ride | 10 | Cavalgar em terra com Stantler e outros quadrúpedes ou Dodrio. |
| 2 | Fly | 18 | Sobrevoar mata e água na faixa externa do vale. Pousar em chão livre. |
| 3 | Surf | 16 | Usar as margens sinalizadas ao sul da ponte da cachoeira. |
| 4 | Teleport | 20 | Voltar à Praça de Pallet após entregar o estojo à Lia, receber a recompensa de um contrato ou atingir nível 5 com Kaio. Recarga de 90 s. |
| 5 | Cut | 8 | Cortar os espinhos no sudoeste da trilha de Pallet e recolher uma fruta. |
| 6 | Break | 10 | Quebrar rochas opcionais no sudeste da trilha e a oeste na gruta. Cada uma rende uma moeda. |
| 7 | Blind | 12 | Fazer um inimigo em combate errar o próximo ataque em até 5 s. Alcance de 250 px e recarga de 24 s. |
| 8 | Blink | 15 | Clicar em chão livre na mesma área a até 190 px. Esc cancela. Recarga de 12 s. |
| 9 | Flash | 8 | Iluminar a área por 30 s. Recarga de 45 s. |

Use WASD para se mover e X para descer. Surf exige proximidade da boia para desembarcar. Durante a montaria, ataques, trocas e captura ficam bloqueados. Blind é a única ação de exploração disponível durante o combate. Os pontos de coleta ficam registrados no progresso. As recargas são da sessão e compartilhadas entre parceiros.

A autorização depende da forma atual em data/field_actions.json. O golpe Surf de batalha e a travessia são independentes. Squirtle e Pidgey não transportam o treinador. Wartortle e Pidgeotto viajam a 84% da velocidade de Blastoise e Pidgeot. A prancha acompanha o nadador no Surf. Na Pokédex, X alterna entre a pose normal e a animação de campo quando houver folha própria. Farfetch’d pode ser visto voando na Pokédex e não transporta o treinador. O vídeo de demonstração usa perfis temporários, inclusive espécies ainda indisponíveis na jornada. Para reproduzir, use `python tools/demos/kanto.py --field` para as nove ações ou `python tools/demos/kanto.py --mounts` para as novas animações.

Os dois pacotes de campo fornecem 41 folhas de Pokémon e cinco do treinador e da prancha. Ride, Fly e Surf usam três poses por direção na ordem sul, norte, oeste e leste. Nas diagonais, Pokémon e treinador usam a mesma vista lateral. Teleport usa quatro quadros em sequência e inverte na chegada. Formas sem folha para a ação mantêm o desenho de campo anterior. Para reimportar, execute `python tools/importers/mounts.py pack_player_acoes_pxg.zip pack_kanto_montarias_pxg.zip`. Os pontos de encaixe ficam em `src/vale/engine/field_sheets.py`.

### Nitidez dos Pokémon

Veja a comparação em `previews/nitidez.mp4`. O jogo usa folhas de 128 ou 192 pixels por quadro em `assets/detail`. Elas foram reconstruídas a partir dos originais de 64 pixels. A resolução de desenho é independente do porte no mapa. O Kaio mantém a arte anterior. O menu de iniciais, os retratos e a Pokédex consultam a arte de maior resolução diretamente.

O jogo continua exigindo apenas pygame-ce. Ao substituir um PNG original, o jogo ignora a cópia detalhada desatualizada até a próxima geração. Para atualizar as folhas, use um ambiente de ferramentas com NumPy, Pillow e ncnn. Baixe os dois arquivos `scale2.0x_model.param` e `scale2.0x_model.bin` de [waifu2x-ncnn-vulkan](https://github.com/nihui/waifu2x-ncnn-vulkan/tree/master/models/models-upconv_7_anime_style_art_rgb) e execute `python tools/art/detail.py PASTA_DOS_MODELOS`. O gerador valida os arquivos e processa cada pose em separado sobre fundos preto e branco para recuperar a transparência. Guarde os PNGs de origem. Para verificar o resultado, execute `python tests/run_all.py`.
