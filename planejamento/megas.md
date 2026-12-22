# Mega Evolução

Pedido do usuário em 22/12/2026: "Tambem quero que tenha pokemons mega no jogo".

## Situação

As 13 formas estão no jogo com os desenhos do pacote enviado pelo usuário em 22/12/2026. O segundo pacote, do mesmo dia, trouxe os dois quadros de passo por direção das 13 formas, e todas andam ou batem asas com eles. Mewtwo X e Y ficam para a etapa dos lendários.

A Mega Pedra vem dos Alfas no modo sozinho (3%) e dos chefes do mundo no online (10% para quem mais ajudou, cerca de 3% para os outros). Ginásios em revanche não dão a pedra.

## Formas de Kanto

| Mega | Tipos | Pedra |
| --- | --- | --- |
| Venusaur | Planta, Veneno | Venusaurita |
| Charizard X | Fogo, Dragão | Charizardita X |
| Charizard Y | Fogo, Voador | Charizardita Y |
| Blastoise | Água | Blastoisita |
| Beedrill | Inseto, Veneno | Beedrillita |
| Pidgeot | Normal, Voador | Pidgeotita |
| Alakazam | Psíquico | Alakazita |
| Slowbro | Água, Psíquico | Slowbroita |
| Gengar | Fantasma, Veneno | Gengarita |
| Kangaskhan | Normal | Kangaskhanita |
| Pinsir | Inseto, Voador | Pinsirita |
| Gyarados | Água, Sombrio | Gyaradosita |
| Aerodactyl | Pedra, Voador | Aerodactylita |
| Mewtwo X e Y | Psíquico, Lutador / Psíquico | ficam para a etapa dos lendários |

## Como deve funcionar

- A Mega Pedra é um item equipado, como os outros de `gear.py`. Cada uma serve a uma espécie e ocupa o lugar do item comum.
- Em luta, o jogador ativa a Mega com um botão próprio na barra. Dura um tempo curto e tem recarga longa. Acaba quando o Pokémon desmaia ou sai de campo.
- Atributos e tipos passam a ser os da Mega. A vida continua na mesma proporção.
- Uma Mega por vez em cada equipe, também no duelo entre jogadores, com o servidor conferindo pedra, tempo e recarga.
- A pedra é rara e cara: chefes do mundo, líderes em revanche e o Mercado. Nunca na loja comum.
- Shiny e Mega se somam na cor. Os números precisam ser medidos antes de publicar, para que a Mega não seja obrigatória.

## Desenhos necessários

Uma folha PNG por Mega, com fundo transparente, em 3 colunas e 4 linhas:

- Linhas, de cima para baixo: de frente, de costas, lado esquerdo, lado direito.
- Colunas: parado, passo com uma perna, passo com a outra.
- Células quadradas e iguais, de 192 px ou mais, com o Pokémon do mesmo tamanho e os pés na mesma altura em todas.
- Mesmo estilo das folhas atuais. Usar `assets/detail/sprites/<espécie>/sheet.png` como referência de traço e de pose.
- Sem texto, moldura, sombra no chão ou efeitos soltos.

Nome do arquivo: `mega_charizard_x.png`, `mega_blastoise.png` e assim por diante.

Texto para pedir a um gerador de imagens, junto com a folha da espécie comum:

> Refaça esta folha de sprites com a Mega Evolução oficial de [NOME]. Mantenha exatamente a mesma grade de 3 colunas por 4 linhas, as mesmas poses, o mesmo tamanho e o mesmo estilo de pixel art. Linha 1 de frente, linha 2 de costas, linha 3 lado esquerdo, linha 4 lado direito. Colunas: parado, passo com uma perna, passo com a outra. Fundo totalmente transparente, sem texto, moldura, sombra ou efeitos.
