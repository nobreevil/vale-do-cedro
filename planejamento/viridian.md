# 1.7 · Viridian e Rota 1

Saia de Pallet pela rua entre o laboratório e a botica. A estrada de terra atravessa a paliçada sul de Viridian. A entrada é livre em qualquer nível. A Rota 1 tem dois campos de caça. Pela rua central, siga ao norte entre a guarda e o dojo para chegar à Rota 2.

Abra as portas com Enter e caminhe até o balcão. Use Enter para interagir e Esc para voltar à rua. O mercado fecha primeiro o painel de compra e venda.

| Rua | Oeste | Centro-oeste | Centro-leste | Leste |
|---|---|---|---|---|
| Norte | Forja | Casa dos guardas | Dojo da Folha | Apiário |
| Sul | Estalagem | Centro Pokémon | Poké Mart | Viveiro |

## Atividades opcionais

- Na casa das duas torres, converse com a guarda e pressione T se quiser aceitar a patrulha. Retire as mudas no viveiro, entregue no apiário e volte aos guardas. O canteiro permanece florido e o pagamento de 180 moedas só pode ser recebido uma vez.
- O apiário troca uma fruta por uma isca especial. A forja converte duas Pokébolas e 65 moedas em uma Great Ball. O custo em materiais evita lucro na revenda.
- No dojo, o mestre conta como começou a treinar. O ginásio de Giovanni é um desafio separado, ainda planejado.
- No Centro Pokémon, Enter cura a equipe e P abre o PC da rede de Pallet e Viridian. A estalagem fornece orientações.

## Manutenção

Em `src/vale/world/viridian.py`, mantenha os eixos das ruas, as posições das portas e as regras de interação. `tools/world/north.py` usa essas posições ao compor o cenário. Para cada fachada, recorte o maior componente conectado e confira a soleira contra a sombra no jogo. Mantenha o eixo das portas livre de móveis e postes.

Compile com `PYTHONPATH=src python tools/world/bake.py` antes de iniciar o cliente ou os testes. Execute `python tests/test_viridian.py` e `python tests/test_sectors.py`. Grave a viagem com `python tools/demos/kanto.py --viridian`. O percurso parte da saída de Pallet, conclui a patrulha e passa pelo dojo com um perfil temporário.

## 1.8 · Dos campos à Floresta de Viridian

A estrada continua sem portões ou missões obrigatórias. As espécies deste trecho só entram em combate se provocadas. O caminho oeste segue a nascente, enquanto o leste passa pelo tronco com uma colmeia. As duas trilhas se encontram na clareira do arco de pedra. Para chegar a [Pewter](pewter.md), contorne a ruína pelo lado leste e siga ao norte.

| Trecho | Encontros e níveis |
|---|---|
| Rota 1 | Pidgey 3–5 e Rattata 4–6 |
| Rota 2 | Caterpie 5–7 e Weedle 6–9 |
| Margem e flores | Metapod 7–10 e Butterfree 11–14 |
| Tronco e colmeia | Kakuna 8–10 e Beedrill 12–16 |

Edite o traçado em `src/vale/world/woodlands.py` e reconstrua os [setores](setores.md). As árvores devem respeitar toda a área caminhável, incluindo as clareiras. Verifique o circuito com `tests/test_woodlands.py` e grave a caminhada com `tools/demos/kanto.py --routes`.
