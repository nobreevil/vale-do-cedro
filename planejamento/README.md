# Atlas de Kanto • Vale do Cedro

**Etapa 1.1 | Proposta de geografia para revisão.** Esta é uma disposição original para o mundo do Vale do Cedro. A praça, a trilha, o Salto e a gruta correspondem ao capítulo jogável. O restante orienta a produção futura. Os nomes das novas povoações são provisórios.

A carta anotada está em [kanto.png](kanto.png) e o passeio em [atlas-kanto.mp4](../previews/atlas-kanto.mp4). O arquivo [kanto.json](kanto.json) define a costa, as ilhas, os eixos de relevo, a hidrografia, as zonas de transição, os povoados e os percursos. O desenho representa uma região inteira. Os ícones de vilas e montanhas são ampliados para facilitar a leitura.

## Escala e continuidade

A carta mede 1.600 por 1.000 unidades, com 128 pixels de jogo por unidade. A área de planejamento, incluindo o mar, mede **204.800 × 128.000 pixels de jogo**. Norte para cima, leste para a direita. Um agrupamento futuro em setores de 1.024 × 1.024 daria 200 colunas e 125 linhas. Criar setores sob demanda evitará carregar uma imagem de mundo inteiro.

A porta do Centro fica em (693, −485) no jogo e em (560, 478) no atlas. Para qualquer ponto do jogo, some o vetor `origin_px` e divida por 128. Mantenha as coordenadas dos mapas e dos arquivos salvos. Use `local` para o encaixe fino. As bordas entre os mapas atuais devem continuar com as mesmas posições. A rede de trilhas indica corredores aproximados, sem definir colisões, limites de habitat ou o trajeto preciso de cada curva.

| Percurso proposto | Tempo a pé |
|---|---:|
| Cedro → Pomar | 1 min 19 s |
| Cedro → Olho-d’Água | 2 min 17 s |
| Cedro → Olho-d’Água → Pedra Clara → Cedro pela gruta | 6 min 23 s |
| Cedro → Pomar → Junco → Vila da Foz → Porto Lua | 8 min 56 s |

Estimativas pela soma dos segmentos, a 160 pixels por segundo. O tempo real depende das curvas locais, de obstáculos, da exploração e dos encontros. A etapa 1.2 deve medir o percurso com quatro iniciais antes de fixar distâncias e recompensas.

## O eixo do Cedro

A primeira paisagem que anuncia o mar é o mangue. Ao partir do Centro, o jogador desce a ponte, cruza a trilha e pode seguir a leste para a Gruta de Cristal ou usar a bifurcação sul rumo ao Pomar. Preserve a segurança da praça e da trilha. Nenhum inicial selvagem entra nesses trechos.

1. **Pomar.** Um antigo braço do Cedro irriga as clareiras. O canal se separa do rio abaixo do Salto e volta ao leito antes de Junco. O deslizamento previsto em JORNADA.md afeta só esse braço. A cachoeira continua correndo, o que dá ao jogador uma pista sobre o problema.
2. **Olho-d’Água.** A trilha passa pela ponte do Salto e sobe pela margem oriental. A vila dá acesso à nascente e ao caminho de Pinhal. A pedreira tem uma entrada superior para a galeria que desemboca na gruta atual. Conectar o ramal à lateral da câmara preserva o baú e a primeira visita de Lia.
3. **Pedra Clara.** A estrada atravessa um colo da serra até a cidade da pedreira. Para voltar, o jogador pode descer pela galeria ou seguir a Três Pontes e retornar pelo sul. A via de superfície permanece disponível sem exigir um parceiro específico.
4. **Junco.** O vale perde inclinação e o rio se espalha. Estrados, gramíneas altas e canais rasos substituem a mata. O ramo oeste deposita sedimento no delta. A estrada cruza para a margem oriental antes da maré.
5. **Vila da Foz.** Raízes expostas, lama e barcos de fundo chato anunciam água salobra. As primeiras praias abertas aparecem depois da vila, onde as ondas separam a areia do lodo. Porto Lua fica além da restinga, em água funda.

## Divisores de água e saídas

| Setor | Estrutura geográfica | Conexões e revisita |
|---|---|---|
| Poente | As chuvas vindas do leste perdem força na Espinha de Pedra. A vertente seca passa de pastos a cânions. O rio Poente sustenta o Lago Fundo. | Campo Largo liga o Pomar a Lago Fundo. Barro Alto sobe até Pinhal. A galeria do Pomar contorna a margem sul do lago. |
| Norte | A Serra da Geada alimenta o Prata. A neve permanente recua em direção às coníferas de Pinhal. | Alva liga Pinhal a Cidade Prata pelo lado leste do Lago do Espelho. A passagem norte fica reservada. |
| Centro | O Prata recebe o afluente do Trovão e atravessa o Lago da Lua antes de desaguar no sul. A bacia do Cedro fica separada pela Serra do Cristal. | Cidade Prata e Três Pontes formam o eixo comercial. Uma galeria liga Pedra Clara à metrópole. Rotas secas contornam os lagos. |
| Leste | Ferrária ocupa a borda das minas. O ar úmido do mar alimenta a mata de encosta acima de Copa Alta. | A estrada costeira passa pela Vila da Vela. Uma travessia subterrânea conecta Ferrária a Copa Alta por baixo da serra. |
| Sul | A restinga fecha parte do estuário e se abre para a Costa da Lua. | Porto Lua liga Três Pontes, a Foz, Copa Alta e as ilhas. |

Nas cinco galerias, marcar a inclinação com paredes, cortes de rocha e luz decrescente. Nas bocas da gruta, preservar o espaço contínuo de entrada e saída. Os cruzamentos entre estradas e rios exigem pontes, vaus ou passarelas no projeto local. Um cruzamento visual entre uma galeria e uma estrada não cria uma saída. Em cada margem, sobrepor gradualmente dois tipos de vegetação e manter os cursos de água alinhados entre setores.

## Navegação

As rotas azuis ligam pontos de interesse. Dentro das ilhas, os marcadores representam o local de visita. O traçado navegável deve terminar na margem e recomeçar no embarcadouro. Há 24 ligações terrestres, cinco subterrâneas e sete itinerários marítimos. Os circuitos com início e fim iguais passam por várias ilhas.

- **Agulhas, seis ilhas.** O Porto do Poente recebe viajantes por estrada. O farol de Ponta Fria guia a entrada entre as falésias. As ilhas menores formam um circuito de navegação costeira. A saída oeste fica livre.
- **Brasa, sete ilhas.** A falha da Serra do Trovão continua no mar. A Vila da Vela leva ao abrigo de Caldeira. A navegação contorna o flanco oriental do cone e passa pelos demais vulcões.
- **Corais, oito ilhas.** Porto Lua dá acesso a Coralina. A rota interna passa por águas rasas até Atol Sul. A volta pela borda exterior visita os recifes meridionais. O Mar Austral fica livre.

O passo ao norte, o mar a oeste e o Mar Austral reservam conexões para novas regiões. A escolha de geração, as espécies, a dificuldade de acesso e o transporte disponível ficam para as próximas etapas. Nenhuma nova população foi adicionada.

## Reprodução

Com Python, Pillow, NumPy, SciPy, fontes DejaVu e FFmpeg, execute na raiz do projeto

```sh
python tools/atlas/verificar.py
python tools/atlas/mapa.py
python tools/atlas/viagem.py
```

A primeira rotina valida os pontos compartilhados com os mapas atuais, a localização dos núcleos terrestres, as estradas principais, as conexões e as escalas de navegação nas 21 ilhas. O teste cobre o plano geográfico. Colisões e tempo de jogo precisam de testes próprios quando cada setor existir.
