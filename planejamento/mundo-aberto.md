# Etapa 1 · Mundo aberto

A ordem abaixo é a referência para o desenvolvimento. Os capítulos de JORNADA.md orientam a narrativa opcional e não substituem a numeração técnica. O mundo usa nomes de Kanto, cidades modernas com Centros e lojas no padrão de Viridian (a estética medieval do plano antigo saiu a pedido do usuário), exploração livre e progressão por hunts e tasks.

| Etapa | Escopo |
|---|---|
| 1.1 | Geografia mundial. Escala, continentes, arquipélagos, cidades, relevo, rios e oceanos, fronteiras naturais, conexões e reservas para outras gerações. Entregar uma carta ilustrada. |
| 1.2 | Progressão do treinador até o conteúdo avançado. O perigo orienta a escolha dos caminhos. Evitar barreiras artificiais de nível. |
| 1.3 | Ecossistema dos 151. Ficha por espécie com dois habitats, raridade, níveis, limite por território, reaparecimento, atividade, clima e comportamento. Lendários com regras próprias. |
| 1.4 | Fundação técnica. Setores dinâmicos, descarregamento, continuidade, persistência, colisão, iluminação, preparação multiplayer, andares e elevação. |
| 1.5 | Biblioteca visual. Árvores e vegetação de cada bioma, relevo rochoso, caminhos naturais, água com profundidade e correnteza, cachoeiras, reflexos, edifícios, pontes, cercas, placas, mobiliário e transições variadas. |
| 1.6 | Reconstrução inicial. Revisar Pallet, Centro, laboratório, escolha contextualizada, casas, comércio, segurança, rotas, encontros e primeiros segredos. |
| 1.7 | Cidades com identidade, economia e interiores próprios. Agricultura, portos, indústria, montanha, litoral, magia, tecnologia, história e metrópole. |
| 1.8 | Biomas e rotas. Validar separadamente campos, bosques, florestas, montanhas, cavernas, praias, falésias, oceano, pântanos, vulcões, gelo, ruínas e selvas. |
| 1.9 | Exploração com Pokémon. Ride, Fly, Surf, Dive, Cut, Break, Dig, Flash, Teleport, Strength, Waterfall e Rock Climb. Planejar motivos para voltar a locais conhecidos. |
| 1.10 | Mundo vivo. Dia e noite, clima regional, migrações, tempestades marítimas, enxames, raros, rotinas de NPCs, sazonalidade e efeitos temporários. |
| 1.11 | Segredos. Passagens atrás de cachoeiras, naufrágios, laboratórios, ruínas, ilhas, túneis, enigmas, territórios lendários, tesouros e colecionáveis. |
| 1.12 | Revisão. Conexões, colisões, pontos sem saída, montarias, população, raridade, distâncias, viagens, exploração indevida, desempenho, continuidade visual e jornadas de iniciantes e veteranos. |

## Referências preliminares

Níveis do **treinador** sugeridos. Vila 1–10, campos 10–20, florestas profundas 20–35, montanhas e cavernas 30–50, costa 40–65, pântanos e cânions 60–85, vulcões 80–110, gelo 100–140, ilhas 130–180, territórios extremos 180–250+. As faixas do parceiro na jornada têm outra finalidade.

Metas de longo prazo. 10–12 grandes cidades, 8–15 vilarejos, ao menos 12 biomas, 30 cavernas ou masmorras, 20 ilhas exploráveis, 40 territórios secretos e 151 espécies de Kanto.

Cada área deve servir à jornada, considerar os vizinhos e o multiplayer e incentivar revisitas. Variar cidades e paisagens. Manter habitats compatíveis, iniciais raros longe da abertura, continuidade a pé e uma prévia em MP4 por área para o celular.

## Estado da implementação

O guia de habitats cobre as fontes de obtenção e as rotas propostas. A ficha ecológica completa de cada espécie ainda está pendente. A [fundação técnica](setores.md) usa as áreas existentes. O bairro oeste de Pallet usa a [biblioteca visual](biblioteca.md) na etapa 1.6. A etapa 1.7 começou por [Viridian](viridian.md), ligada a Pallet pela Rota 1. As demais cidades continuam planejadas.
A primeira parte da 1.8 abre os [campos das Rotas 1 e 2 e a Floresta de Viridian](viridian.md). A segunda parte liga a floresta a [Pewter](pewter.md) pelas encostas da Rota 2. A Rota 3 e o Monte Lua seguem um [plano aprovado](rota-3-monte-lua.md), com a Rota 3 e o acampamento já jogáveis.

## Serviços e conversas nas cidades

Toda cidade jogável deve ter um Centro Pokémon com cura e acesso ao depósito compartilhado de Pokémon e itens, além de um Poké Mart com compra e venda. Registre os dois locais em `src/vale/world/cities.py` para a bússola e verifique o acesso em `tests/test_cities.py`.

Conversar com um morador pode simplesmente revelar algo sobre o lugar. Lojas e serviços funcionam mesmo sem aceitar missões. Reserve as tarefas para situações específicas e ofereça uma escolha explícita antes de iniciá-las. Em Pallet, T aceita a pesquisa de Carvalho. Em Viridian, T aceita a patrulha após conversar com a guarda. As antigas entregas de farinha e óleo só podem ser concluídas por quem já as carregava.
