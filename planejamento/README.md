# Kanto medieval • Carta de viagem

A etapa 1.1 usa os nomes e as ligações principais da Kanto clássica, com as Rotas 1 a 25. A [carta ilustrada](kanto.png) e o [vídeo](../previews/kanto-medieval.mp4) substituem o plano anterior. Os contornos da costa, as distâncias, as construções e os detalhes locais são propostas próprias para esta aventura. A marca do projeto continua sendo Vale do Cedro.

## Ponto de partida

Pallet se abre para o mar ao sul. A saída da vila para Viridian fica ao norte. A ponte sul existente cruza um curso de água dentro da propriedade do laboratório. Leva à missão opcional de Lia, com a trilha, a cachoeira e a gruta já jogáveis. São detalhes locais desta versão. A gruta não dá acesso ao Monte Lua. Prever uma ligação própria do cais à Rota 21. A água visível em Pallet não autoriza encontros fáceis com Squirtle ou outros iniciais.

O jogo usa os nomes novos no guia, na seleção de inicial, nas áreas e em novos registros de captura. Os identificadores internos e as coordenadas foram mantidos. Registros históricos permanecem como foram salvos. A arte medieval da carta ainda precisa ser traduzida em cenários durante a construção do mundo.

## A viagem e os lugares

| Trecho | Caminho | Identidade medieval proposta |
|---|---|---|
| Pallet → Viridian | Rota 1 | O laboratório do Professor Carvalho reúne computadores, instrumentos e Poké Bolas. Viridian é uma cidade moderna, com calçadas e praça. |
| Viridian → Pewter | Rota 2 e Floresta de Viridian | O posto da patrulha e a mata conduzem ao museu de fósseis e à oficina de mineração. |
| Pewter → Cerulean | Rotas 3 e 4, Monte Lua | Galerias escavadas à mão e pedras da lua. A saída leste revela as piscinas do ginásio e os moinhos da cidade. |
| Cerulean → Casa do Bill | Rotas 24 e 25 | Cruzar a Ponte Nugget e seguir o cabo. Bill organiza o depósito com registros e mensageiros. |
| Cerulean → Vermilion | Rotas 5 e 6 | Cruzar Saffron ou seguir pela passagem subterrânea. O S.S. Anne é um veleiro de três conveses. |
| Vermilion → Rota 2 | Rota 11 e Caverna de Diglett | O túnel dá uma nova entrada à floresta pelo lado de Pewter. |
| Cerulean → Lavender | Rotas 9 e 10, Túnel Rochoso | Um braço do rio conduz à Usina Elétrica movida por rodas de água. A Torre Pokémon e seus sinos identificam Lavender. |
| Lavender → Celadon | Rotas 8 e 7 | Saffron concentra as oficinas da Silph Co. Há uma segunda passagem subterrânea até os jardins de Celadon. |
| Lavender ou Celadon → Fuchsia | Rotas 12 a 15 ou 16 a 18 | No leste, passarelas de pesca. No oeste, a ciclovia vira uma via de montarias com ponte de madeira sobre a enseada. A Zona Safari fica ao norte de Fuchsia. |
| Fuchsia → Ilha Cinnabar → Pallet | Rotas 19 a 21 | As Ilhas Seafoam guardam as cavernas de gelo. A Mansão Pokémon de Cinnabar foi construída com rocha vulcânica. |
| Viridian → Planalto Índigo | Rotas 22 e 23, Estrada da Vitória | Portões para a verificação das insígnias, seguidos pela cidadela da Liga Pokémon. |

Cada ginásio mantém seu tipo e sua cidade. A jornada sugere uma ordem para os ginásios. Johto a oeste e as Ilhas Sevii por via marítima são reservas para expansões.

## Registro geográfico

O arquivo [kanto.json](kanto.json) guarda o grafo, os números das rotas e as coordenadas. O norte fica no alto. Uma unidade equivale a 128 pixels de jogo. A carta reserva 204.800 × 128.000 pixels, incluindo o oceano. Para converter uma posição do jogo, somar o vetor origin_px e dividir por 128. A porta do Centro em (693, −485) corresponde ao marco de Pallet em (365, 628). O desenho representa corredores, não colisões. Trechos em lilás passam sob o terreno e não criam cruzamentos com as estradas na superfície.

Para reproduzir a carta e o vídeo, use Python com Pillow, NumPy e SciPy, fontes DejaVu e FFmpeg na raiz do projeto.

```sh
python tools/atlas/verificar.py
python tools/atlas/mapa.py
python tools/atlas/musica.py
python tools/atlas/viagem.py
```

A música instrumental original foi preparada para a prévia. O teste do atlas verifica a numeração, a conectividade, a correspondência com a área de Pallet e o terreno das estradas, exceto a travessia elevada das Rotas 17 e 18. A continuidade jogável de cada rota depende da construção dos setores.

## Etapa 1.2 · Progressão

O [plano da jornada](../JORNADA.md) descreve a investigação, escolhas e condições de avanço. Edite [progressao.json](progressao.json) e execute `python tools/atlas/progressao.py` para conferir os percursos e gerar [desafios.md](desafios.md). O simulador combina quatro iniciais, duas ordens dos ginásios centrais, dois caminhos para Fuchsia e duas formas de navegação. Execute `python tools/atlas/jornada.py` para gravar o vídeo com a música da etapa 1.1. Os valores não alteram os arquivos de progresso nem a economia em produção.

Além dos 32 itinerários sugeridos, há 12 simulações até o nível 65 sem XP de campanha. As hunts são independentes da história. As recompensas narrativas podem encurtar a viagem.

## Etapa 1.3 · Populações

O [guia de habitats](habitats.md) distingue as áreas jogáveis do planejamento das 25 rotas. Execute `python tools/atlas/habitats.py` para atualizar o guia e validar a cobertura dos 151 Pokémon, incluindo evoluções e encontros especiais. Os encontros de Pallet vêm do catálogo do jogo e das tabelas de pesca. Os trajetos da cachoeira e da gruta usam coordenadas locais relativas ao mapa. O teste de habitats confere o piso ao longo de cada trecho.

## Etapa 1.4 · Fundação técnica

Consulte o [plano do mundo aberto](mundo-aberto.md) e o [guia de setores](setores.md) para atualizar o terreno, verificar o cache e reproduzir a prévia.

## Etapa 1.5 · Biblioteca visual

Consulte o [guia de montagem](biblioteca.md) para combinar os objetos, gerar terreno contínuo e reproduzir o vídeo de avaliação.

## Etapa 1.6 · Pallet

O bairro a oeste da praça reúne o laboratório, a casa de Kaio, a farmácia, a feira e o cais. O cruzamento separa a estrada de Viridian do caminho para o mar. A Rota 1 leva a Viridian sem transição. A Rota 21 ainda não é transitável. A trilha de caça existente continua acessível pela ponte ao sul do Centro. O bairro é temperado e seguro. A primeira faixa de Caterpie fica nos níveis 3–4 e Rattata nos níveis 5–6.

Execute `python tools/demos/kanto.py --pallet` para gravar o passeio em MP4 com perfil temporário. O teste `tests/test_pallet.py` percorre o trajeto e verifica a troca na farmácia, a observação de campo e as recompensas persistentes.

## Etapa 1.6.1 · Estudos de direção artística

A opção C foi escolhida para o mapa jogável nesta fase. O comando `python tools/demos/kanto.py --directions` grava `previews/pallet-abc.mp4` sem alterar a superfície jogável ou o progresso. O estudo recria a caminhada da casa de Kaio até o cais em coordenadas locais. A câmera, os personagens, o traçado e a duração se repetem nas três versões.

| Início | Estudo | Elementos |
|---|---|---|
| 00:00 | A · Enxaimel | Telhas de barro, frontão, carvalhos e calçamento irregular |
| 00:11 | B · Pomar | Cobertura de palha, frutíferas e caminhos de terra |
| 00:22 | C · Vila costeira | Telhas azuis, ciprestes, muretas e lajes claras |
| 00:33 | Comparação | Fachadas lado a lado na mesma escala |

As peças de `tools/world/studies.py` usam duas unidades de tela por pixel de arte. O vídeo usa os atores do jogo com um percurso programado. Portas, colisões de objetos e iluminação dinâmica ficam para a integração da direção escolhida.

## Pallet · Estudos C, D e E

Execute `python tools/demos/kanto.py --harbor` para gravar `previews/pallet-cde.mp4` a 60 fps. Cada trecho dura 11 segundos e o último quadro compara as três saídas da casa. A opção C usa a vila costeira em pixel art. D usa uma vista ortográfica alta com câmera girada 36 graus. E aproxima a câmera do chão, acrescenta o farol e usa luz quente e árvores de pomar.

As versões D e E usam cenários modelados no Blender e pré-renderizados para o cliente 2D. O trajeto dos atores é projetado a partir das câmeras de cada cena. Para reconstruir os dois arquivos em `assets/maps/studies`, execute `blender -b -t 4 -P tools/world/harbor.py`. Mantenha a escala e os ângulos de `project` em `tools/demos/directions.py` sincronizados com o Blender. Os dois cenários são estudos com câmera fixa em cada direção, sem rotação interativa, navegação livre ou oclusão dinâmica.

A animação a pé de Kaio usa o tronco da folha original e um ciclo de 16 poses vinculado à distância percorrida, em oito direções. O teste `tests/test_port_studies.py` verifica a altura do pé de apoio, variação das poses, posição das setas e continuidade dos três trajetos.

## Pallet costeira · Integração da opção C

Execute `python tools/demos/kanto.py --coastal` para gravar `previews/pallet-costeira.mp4` a 60 fps. O passeio usa input simulado com dados temporários. Há cortes entre bairros. A câmera segue o jogador durante as caminhadas. Consulte o [guia de setores](setores.md) para gerar a arte.

A vila tem 14 interiores, além do balcão externo da feira. Dois trajetos de entregas ligam o comércio local ao moinho e ao farol. A água rasa distingue as margens da água profunda. A animação da orla compartilha o contorno do terreno e evita as tábuas dos quatro píeres. A Rota 21 permanece reservada para a expansão marítima.

## Revisão visual de Pallet

A prévia `previews/pallet-revisao.mp4` pode ser reproduzida com `python tools/demos/kanto.py --review`. A gravação começa dentro da gruta e acompanha o retorno pela ponte até o circuito do pomar. Em seguida mostra a escolha do inicial, o moinho, a padaria e a escola. Os atendentes são ilustrações de balcão fixas.

- `tools/world/valley.py` contém os caminhos, a composição da cachoeira com a ponte e a galeria a partir de `queda.png` e `gruta.png`. A torre e o rotor são partes separadas do moinho.
- `tools/world/counters.py` contém os desenhos dos atendentes. A arte é gravada nos interiores durante a compilação dos setores.
- `tests/test_valley.py` confere o traçado central dos caminhos contra as colisões, a cobertura do exterior pela gruta, a continuidade das silhuetas dos atendentes e o eixo das pás.

Após compilar, conferir no vídeo a entrada e a saída da galeria, o encaixe das duas margens da ponte, a visibilidade do treinador ao contornar o pomar, o contato das mãos com os balcões e a rotação das pás. Verificar a leitura no tamanho de jogo e em quadros ampliados.
