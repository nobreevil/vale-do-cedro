# 1.7 · Viridian e Rota 1

Saia de Pallet pela rua entre o laboratório e a botica. A estrada de terra atravessa a paliçada sul de Viridian. A entrada é livre em qualquer nível. A ligação atual serve para viajar entre as duas cidades. As hunts da Rota 1 e a saída pela Rota 2 ainda não estão disponíveis.

Abra as portas com Enter e caminhe até o balcão. Use Enter para interagir e Esc para voltar à rua. O mercado fecha primeiro o painel de compra e venda.

| Rua | Oeste | Centro-oeste | Centro-leste | Leste |
|---|---|---|---|---|
| Norte | Forja | Casa dos guardas | Dojo da Folha | Apiário |
| Sul | Estalagem | Enfermaria | Mercado | Viveiro |

## Atividades opcionais

- Peça a patrulha na casa das duas torres. Retire as mudas no viveiro, entregue no apiário e volte aos guardas. O canteiro permanece florido e o pagamento de 180 moedas só pode ser recebido uma vez.
- O apiário troca uma fruta por uma isca especial. A forja converte duas Pokébolas e 65 moedas em uma Great Ball. O custo em materiais evita lucro na revenda.
- No dojo, use as teclas 1, 2 ou 3 para responder. A primeira resposta correta rende um Éter. O ginásio de Giovanni é um desafio separado, ainda planejado.
- A enfermaria recupera a equipe ativa e as reservas da equipe. O depósito continua em Pallet. A estalagem fornece orientações.

## Manutenção

Em `src/vale/world/viridian.py`, mantenha os eixos das ruas, as posições das portas e as regras de interação. `tools/world/north.py` usa essas posições ao compor o cenário. Para cada fachada, recorte o maior componente conectado e confira a soleira contra a sombra no jogo. Mantenha o eixo das portas livre de móveis e postes.

Compile com `PYTHONPATH=src python tools/world/bake.py` antes de iniciar o cliente ou os testes. Execute `python tests/test_viridian.py` e `python tests/test_sectors.py`. Grave a viagem com `python tools/demos/kanto.py --viridian`. O percurso parte da saída de Pallet, conclui a patrulha e passa pelo dojo com um perfil temporário.
