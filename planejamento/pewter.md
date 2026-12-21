# 1.8 · Encostas da Rota 2 e Pewter

Da clareira do arco, siga para nordeste e acompanhe a curva até o terreno rochoso. A oeste, Geodude ocupa a escarpa (níveis 14–17). Mais adiante, Sandshrew procura abrigo no cascalho a leste (níveis 12–16). Os dois são territoriais e só atacam quem sai da trilha e insiste em ficar perto. É possível atravessar a pé em qualquer nível.

Na primeira rua de Pewter, o Centro fica à esquerda e o Poké Mart à direita. O Centro oferece cura e acesso ao depósito compartilhado com P. O mercado usa a mesma economia de Pallet e Viridian. Ambos reaproveitam os interiores dos serviços de Viridian.

A rua central sobe até o Museu de Ciências. A oficina de cantaria fica a oeste do museu. Use Enter diante das portas e depois junto aos balcões. As conversas são opcionais. Esc retorna à rua. O ginásio de Brock, a saída para a Rota 3 e o Monte Lua ainda não fazem parte deste trecho.

## Revisão

- `src/vale/world/pewter.py` define portas, ruas e áreas de caça. O traçado usa a mesma máscara do restante da Rota 2.
- `tools/world/highlands.py` compõe as encostas e os dois novos interiores. Para atualizar os interiores, execute `highlands.interiors(MAPS_DIR / "pallet")` com o diretório de ferramentas de mundo no caminho de importação. Para o exterior, reconstrua os [setores](setores.md).
- `tests/test_pewter.py` percorre a subida, visita os quatro balcões e volta ao arco. A gravação usa `python tools/demos/kanto.py --pewter`.
