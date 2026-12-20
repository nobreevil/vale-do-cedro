# Vale do Cedro
Protótipo 2D local para PC em Python e pygame-ce. Sem servidor multiplayer. Leia `AGENTS.md` para o histórico técnico e os critérios de arte. A prévia atual é `previews/etapa1-validacao.mp4`. O usuário acompanha pelo celular e quer receber vídeos MP4 em português. Preserve o projeto e o estilo detalhado da floresta, da praça e do Centro. Evite estética de GBA e fantasia medieval genérica.

## Estrutura
- `game.py` — inicializador fino na raiz (`python game.py`)
- `src/vale/` — código-fonte modularizado:
  - `paths.py` — caminhos centrais de dados, assets e prévias
  - `catalog.py` — carregador e validador único de `data/*.json`
  - `game.py` — loop principal e `Game` (sem efeitos colaterais de janela no import)
  - `engine/` — `forest`, `paint`, `motion`, `behavior`, `lighting`, `weather`, `atmosphere`, `render`
  - `gameplay/` — `combat`, `skills`, `capture`, `progress`, `party`, `wildlife`, `herd`, `clinic`, `growth_fx`
  - `actors/` — `actors`, `turtles`, `nurse`
  - `world/` — `village`, `village_art`
  - `ui/` — `interface`
- `data/` — fonte única da verdade em JSON (`types.json`, `moves.json`, `species.json`, `items.json`, `maps.json`)
- `assets/` — mapas (`maps/`), retratos (`portraits/`) e efeitos/ambientes (`audio/`)
- `tests/` — suíte automatizada (`tests/run_all.py` roda os 21 testes isolados)
- `tools/` — geradores de áudio (`audio/`), gravação de demos (`demos/`), inspeção (`inspect/`) e arquivo (`archive/`)
- `previews/` — vídeos MP4 de validação
- `referencias/` — catálogo visual importado (não são espécies jogáveis automaticamente)

## Executar
Use Python 3.12 em ambiente virtual (`.venv`):
```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python game.py
```
O progresso local fica em `progresso.json` (ignorado pelo Git). `WASD` move, `Enter` interage, `Tab` abre a Pokédex ou muda a aba do PC no Centro, `F1` a `F3` escolhem parceiro, `1` a `0` usam golpes, `G` dá suporte, `E` captura, `I` abre a mochila e `Esc` volta.

## Desenvolvimento e Testes
Instale também `numpy`, `scipy` e `pillow` (além de `ffmpeg` e `fonts-liberation` no sistema):
```bash
.venv/bin/python tests/run_all.py
.venv/bin/python tools/demos/dex_demo.py
```
O jogo possui 4 espécies implementadas (`Squirtle`, `Wartortle`, `Blastoise`, `Stantler`) e 18 tipos cadastrados em `data/types.json`. Ao adicionar espécies, golpes, itens ou mapas, atualize primeiro os JSONs em `data/` e valide com `tests/test_catalog.py`.
