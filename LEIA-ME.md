# Vale do Cedro
Protótipo 2D local para PC em Python e pygame-ce. Sem servidor multiplayer. Leia AGENTS.md para o histórico técnico e os critérios de arte. A prévia atual é pokedex-cedro.mp4. O usuário acompanha pelo celular e quer receber vídeos MP4 em português. Preserve o projeto e o estilo detalhado da floresta, da praça e do Centro. Evite estética de GBA e fantasia medieval genérica.

## Executar
Extraia o ZIP. No terminal dentro da pasta vale, use Python 3.12 em ambiente virtual.
```
python -m pip install -r requirements.txt
python game.py
```
O progresso local fica em progresso.json. Faça cópia antes de alterar o formato. WASD move, Enter interage, Tab abre a Pokédex ou muda a aba do PC no Centro, F1 a F3 escolhem parceiro, 1 a 0 usam golpes, G dá suporte, E captura, I abre a mochila e Esc volta.

## Desenvolvimento
Instale também NumPy, SciPy e Pillow com python -m pip install numpy scipy pillow. Para gravar, instale FFmpeg no PATH e execute python dex_demo.py. Para testes sem tela, defina SDL_VIDEODRIVER e SDL_AUDIODRIVER como dummy. Execute cada test*.py separadamente. Comece por test_dex.py, test_ui.py e test_clinic.py.

game.py integra os sistemas. Consulte interface.py para Pokédex e HUD, village.py para Centro e PC, party.py e progress.py para equipe e evolução, skills.py para golpes e actors.py para desenhos. Squirtle, Wartortle, Blastoise e Stantler estão implementados. referencias contém material visual importado, não espécies jogáveis adicionais. Verifique direitos antes de publicar. Confira todas as direções e o impacto sobre a equipe inteira em cada mudança.

Este pacote inclui os fontes atuais, recursos de execução e última prévia. Exclui ambientes instalados, vídeos antigos, versões anteriores e imagens intermediárias. Scripts históricos de demonstração podem depender desses arquivos.
