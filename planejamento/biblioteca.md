# 1.5 · Biblioteca visual de Kanto

As três folhas transparentes em `assets/maps/library` contêm 48 elementos. `data/scenery.json` define o nome de cada peça, o tamanho em pixels do maior lado, as divisões das linhas e 13 sugestões de paleta e vegetação. Os desenhos têm luz superior esquerda e perspectiva de três quartos. Uma casa ocupa cerca de 318 pixels, uma árvore adulta de 177 a 245 e uma samambaia 56.

| Folha | Usos |
|---|---|
| nature | Carvalho, pinheiro, bordo, macieira, salgueiro, conífera nevada, palmeira, árvore tropical, encosta, queda de água, rochas, basalto, girassóis, taboas, samambaias e hortênsias |
| village | Casa, moinho, botica, torre, duas pontes, banca, poço, cerca, placa, banco, lampião, colmeias, barris, feno e carroça |
| frontier | Neve, gelo, vegetação queimada, lava, escarpa, ruínas, cristais, fungos e objetos costeiros |

## Montagem

Na lista de objetos de um mapa, use uma entrada como `{"asset":"fern","foot":[338,385],"scale":77,"flip":true}`. A posição indica o contato com o chão no sistema de coordenadas do renderizador. A escala é percentual. O carregador mantém compatibilidade com as imagens individuais antigas. A trilha de Pallet já usa cinco colocações de três espécies de plantas. O restante da composição filmada é uma cena de avaliação sem alteração das rotas.

Agrupe plantas por condições locais. Reserve as taboas para as margens, deixe espaços vazios entre grupos e evite repetir a mesma silhueta em sequência. Preserve a leitura das portas, bifurcações e zonas de combate. Cadastre os obstáculos sólidos na máscara de colisão do mapa ao construir cada área. O desenho de um objeto não determina sua colisão.

A função `layers` separa o piso da ponte arqueada do corrimão da frente. O personagem atravessa entre os dois. Para a passarela vertical, o piso fica atrás do personagem e a área de circulação deve caber entre as laterais. Use `Current` com a mesma linha central do rio, a largura interna de água e a ponte para animar correntes e reflexos. A função `rapids` usa a base e o tamanho da cachoeira para ajustar a espuma.

## Solo e continuidade

O gerador `tools/world/terrain.py` usa NumPy durante a preparação dos mapas. Passe a `paint` o retângulo em coordenadas globais, uma sequência de pares de posição horizontal e bioma, e a mesma semente em setores vizinhos. O caminho recebe uma função de altura em relação a X e o rio uma função de X em relação à altura. Ambas aceitam matrizes. Use `None` para omiti-los. A margem mistura terra, rocha e água com tonalidade por profundidade. As receitas são pontos de partida para a arte de cada área.

Execute `python tests/test_library.py` para verificar as folhas, a sobreposição da ponte, os efeitos animados e a continuidade por pixel. Para gravar, execute `python tools/demos/kanto.py --library` com as dependências de desenvolvimento. O vídeo apresenta o pomar, o vale do rio, a vila ao anoitecer e estudos de transição entre biomas.
