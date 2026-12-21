# 1.4 · Fundação técnica em Pallet

## Terreno

Execute `PYTHONPATH=src python tools/world/bake.py` com as dependências de desenvolvimento após alterar os mapas, dimensões, emendas ou máscaras de solo. Versione o índice, o arquivo binário e a carta juntos. A geração atual compõe Pallet inteiro em memória, portanto expansões grandes devem ser preparadas por região. O cliente lê apenas os intervalos necessários de terrain.bin. A carta reduzida evita carregar os cenários para mostrar a bússola.

Os setores têm 320 pixels de lado. O cliente antecipa uma célula extra por quadro dentro de uma margem de 160 pixels, descarta as distantes e carrega imediatamente qualquer setor visível que falte. As leituras são síncronas, então uma máquina com disco lento pode ter picos após teleporte. A gruta e o Centro têm 12 setores cada e antecipam a entrada pela proximidade. A transição usa a composição gradual original. O diagnóstico do vídeo acompanha o andar atual e marca o jogador em dourado. A contagem inclui todas as camadas residentes.

## Simulação

- O índice registra origem e extensão por camada. A superfície é 0, a gruta −1 e o interior do Centro +1. A altura do voo em pixels é independente da camada. Os interiores de Viridian têm identificadores próprios no andar +1.
- As máscaras de terreno usam um bit por pixel e cache limitado a 48 blocos. Praça e interior conservam colisões analíticas. Obstáculos interativos consultam o estado atual. Lampiões estáticos usam consulta espacial com margem para a luz.
- O save v2 mantém obstáculos removidos e baú aberto. Os encontros fixos de partidas com inicial registram o prazo de retorno em segundos Unix. Em jogo, o relógio de simulação pausa com o menu. Ao reabrir, conta o tempo de relógio real. Encontros de pesca e Alfas são temporários. Perfis antigos sem inicial continuam disponíveis para simulações.
- O registro de observadores separa jogadores por camada e setor, emite diferenças de entrada e saída e remove inscrições ao desconectar. A simulação fornece posição, altura, andar e mudanças persistentes. Servidor, autenticação, transporte de rede e sincronização entre máquinas permanecem futuros. A lista de atores ainda reside em memória. Patrulhas extras distantes suspendem movimento, mantendo seus prazos.

## Verificação

Execute `python tests/test_sectors.py`, `python tests/run_all.py` e `python tools/demos/kanto.py --sectors`. O teste compara os pixels nativos dos setores com a composição anterior, verifica colisões com semente fixa, descarregamento, isolamento por camada e recarga do save. A gravação usa perfil temporário e o percurso de integração até a gruta e de volta ao Centro.

## Extensão oeste de Pallet

A superfície de Pallet começa em (−5120, −9883) e mede 8430 × 10907 pixels. A bússola e a câmera consultam a origem no índice dos setores. Os prédios e píeres do oeste compartilham coordenadas entre o desenho e a simulação em `src/vale/world/shore.py`. A arte usa a escala de dois pixels de tela por pixel de desenho, com as peças da opção C de `tools/world/studies.py`.

O comando de compilação acima também gera os interiores e objetos com profundidade em `assets/maps/pallet`. Versione a pasta junto com os três arquivos dos setores. Para conferir os setores contra o desenho integral execute `python tests/test_sectors.py`. O teste `tests/test_waterfront.py` percorre os bairros e verifica as recompensas das entregas.

## Vegetação da trilha de Pallet

Em `tools/world/valley.py`, os grupos de carvalhos seguem as margens e a encosta. As macieiras ficam no pomar. Cada posição marca o pé da planta na grade de desenho, com origem no início da trilha e escala de dois pixels de tela por unidade. Ao acrescentar um grupo, defina primeiro o limite da mata e as clareiras. Confira o solo junto às raízes, a silhueta da copa e a distância até o caminho. Mantenha árvores e vegetação baixa na mesma fila de desenho, ordenada pela altura do pé na tela.

Execute `python tests/test_valley.py` para conferir as silhuetas das árvores contra a área caminhável e a vegetação baixa contra as copas. Depois de compilar, percorra a saída da gruta até o pomar. Pause nas duas cabeceiras da ponte e na borda da gruta para conferir as emendas e as sobreposições na escala do jogo.
