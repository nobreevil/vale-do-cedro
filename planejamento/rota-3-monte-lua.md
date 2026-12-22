# Rota 3, Monte Lua e mirante da Rota 4

Situação: **aprovada. Entregas 1 (Rota 3), 2 (três treinadores da rota) e 3 (Monte Lua) implementadas; entrega 4 pendente.** Ficou decidido que treinadores só lutam por convite e que o jogador escolhe um único fóssil, guardado no museu até Cinnabar. Continua a etapa 1.8 e prepara Cerulean. O traçado está em `previews/plano-rota-3.mp4`, gerado por `python tools/demos/plano_rota3.py`.

## Por que este trecho

Depois da Insígnia Pedra, a jornada não tem estrada nova. Este capítulo dá um motivo para seguir (a carta do museu e os fósseis), apresenta treinadores e leva a equipe do nível 13 ao 18, perto do que Misty vai pedir (20).

## Espaço

A área a leste de Pewter está livre dentro da máscara atual de 4096 × 4096, portanto o mundo não cresce. Coordenadas em casas de 64 pixels.

| Lugar | Casas (x, y) | Função |
| --- | --- | --- |
| Rota 3 | 27 a 58, −70 a −53 | Estrada de montanha em degraus, com três clareiras de caça e mirantes |
| Acampamento do sopé | 39 a 56, −70 a −64 | Centro Pokémon e vendedor antes da gruta. Primeiro ponto de descanso fora de cidade |
| Monte Lua | 68 a 95, −79 a −35 | Galerias subterrâneas, em três salões |
| Mirante da Rota 4 | a definir na entrega 4, a leste de 68 e fora das galerias | Saída, descida curta e a primeira vista de Cerulean |

O percurso segue sempre para leste, como em Kanto. A borda atual da máscara é a casa 95, então o mirante fecha o mapa e **Cerulean vai exigir ampliar o mundo para leste**. Isso fica para o capítulo dela.

O código tratava toda casa com x maior que 68 como interior. A primeira entrega trocou a comparação pela tabela de áreas em `src/vale/world/areas.py`, consultada por região, colisão, minimapa, luz, chuva, música e passos.

## Selvagens

| Lugar | Comuns | Raro | Níveis |
| --- | --- | --- | --- |
| Rota 3 | Spearow, Ekans | Jigglypuff | 11–14 |
| Galeria da mina | Zubat, Geodude | — | 13–16 |
| Lago subterrâneo | Paras, Zubat em bando | — | 14–17 |
| Salão da Lua | Clefairy, só à noite | Golbat | 15–18 |
| Rota 4 | Sandshrew, Rattata | Mankey | 12–16 |

Todas têm sprite e golpes prontos. As faixas das Rotas 3 e 4 seguem `habitats.md`, com o piso da Rota 3 em 11. Selvagens andam em grupo, porque o combate do jogo é aberto a vários ao mesmo tempo. A estrada principal continua segura: ninguém ataca primeiro em cima da trilha.

## Treinadores

O duelo de Brock já tem equipe, ordem, prêmio e regra de não capturar. A proposta é separar essa base em um duelo comum e deixar em `gym.py` só o que é de ginásio.

- Cinco treinadores: três na Rota 3 e dois no Monte Lua, com equipes de 11 a 17.
- O desafio é por convite, com Enter. Passar reto é sempre permitido.
- Dois deles enviam **dois Pokémon ao mesmo tempo**, para usar golpes em área.
- Prêmio em moedas e experiência na primeira vitória. A revanche rende só a experiência da luta.
- Derrota leva ao Centro mais próximo, com a equipe curada.
- Na Rota 3: Nico (Weedle 11, Butterfree 12), Lara (Pidgey 12 e Jigglypuff 12, juntos) e Tadeu (Geodude 13, Machop 14). No Monte Lua: Ivo (Zubat 14, Onix 15) e Dália (Paras 16 e Sandshrew 16, juntos).
- Desenho novo com o padrão dos moradores aprovados na revisão e19f3bd, nas oito direções.

## Monte Lua

1. **Galeria da mina.** Trilhos, escoras e lampiões. Um caminho iluminado leva à saída sem luta obrigatória.
2. **Lago subterrâneo.** Água com reflexo e cogumelos luminosos. Desvio com um baú.
3. **Salão da Lua.** Abertura no teto. À noite entra o luar e as Clefairy dançam em roda. Chegar correndo as espanta. Uma Pedra da Lua por jogo.

**Fósseis.** O museu entrega uma carta opcional. Um pesquisador mostra dois fósseis e o jogador escolhe Omanyte ou Kabuto. O fóssil escolhido fica guardado no museu, para ser restaurado em Cinnabar, como já previsto em `desafios.md`.

**Gancho da história.** Uma caixa de Pokébolas com selo falso, a primeira pista da investigação da Silph. Só conversa e registro, sem bloquear a passagem.

## Sistemas que mudam juntos

Mapa e destinos, objetivos (J), Pokédex com o lugar de cada espécie, contratos, Centro mais próximo, sessão salva, música, passos na pedra e no cascalho, luz, chuva só ao ar livre, montaria e voo, minimapa e saves antigos.

## Entregas

Cada uma é jogável, testada, publicada e mostrada em vídeo.

1. **Rota 3.** Saída leste de Pewter, relevo, acampamento, selvagens e ligação com mapa, música e Pokédex.
2. **Treinadores.** Duelo comum, três treinadores da rota e combate contra dois.
3. **Monte Lua.** Os três salões, selvagens, dois treinadores, Clefairy à noite e luz própria.
4. **Fósseis e Rota 4.** Carta do museu, escolha do fóssil, pista da Silph, mirante e contratos novos.

## Critérios de aceite

- Ida e volta a pé de Pewter ao mirante, com o parceiro, sem luta obrigatória.
- Os quatro iniciais atravessam o trecho a partir do nível 13.
- Todo treinador pode ser recusado e todo prêmio inicial é único, inclusive depois de recarregar.
- Um selvagem raro nunca é exigência para avançar.
- Nenhuma queda de desempenho em relação à Floresta de Viridian, medida na mesma máquina.
- Suíte completa aprovada e testes novos por entrega.

## Riscos

- **Pintura do terreno.** É a maior parte do trabalho visual. Será composta com as peças de montanha das encostas de Pewter e conferida na emenda da cidade antes do restante.
- **Gruta grande.** A Gruta dos Cristais é uma pintura única. O Monte Lua precisa ser montado por peças para não ficar repetido nem pesado.
- **Fim temporário.** Cerulean ainda não existe. O mirante termina em um ponto de vista natural, com um morador explicando a estrada, sem muro artificial.
