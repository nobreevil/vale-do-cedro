# 1.8 · Encostas da Rota 2 e Pewter

Da clareira do arco, siga para nordeste e acompanhe a curva até o terreno rochoso. A oeste, Geodude ocupa a escarpa (níveis 14–17). Mais adiante, Sandshrew procura abrigo no cascalho a leste (níveis 12–16). Os dois são territoriais e só atacam quem sai da trilha e insiste em ficar perto. É possível atravessar a pé em qualquer nível.

Na primeira rua de Pewter, o Centro fica à esquerda e o Poké Mart à direita. O Centro oferece cura e acesso ao depósito compartilhado com P. O mercado usa a mesma economia de Pallet e Viridian. Ambos reaproveitam os interiores dos serviços de Viridian.

A rua central sobe até o Museu de Ciências. A oficina de cantaria fica a oeste do museu. Use Enter diante das portas e depois junto aos balcões. As conversas são opcionais. Esc retorna à rua. A saída leste, em frente ao ginásio, leva à [Rota 3](rota-3-monte-lua.md).

## Desafio de Brock

Fale com Brock e confirme o convite. Não há nível mínimo. Geodude Nv. 11 abre a luta e Onix Nv. 13 fecha. Troca de parceiro e itens da bolsa são permitidos. Captura, Mart, exploração e contratos ficam suspensos até o fim.

Onix alterna golpes comuns com a Investida, avisada por uma faixa no chão durante 1,3 s. Sair da faixa evita o dano. Ao terminar, Onix fica exposto por 2,8 s e recebe 50% a mais. Robustez limita cada golpe a 14% da vida máxima, para que Água e Planta tenham vantagem sem encerrar a luta em dois ataques.

A primeira vitória entrega a Insígnia Pedra, 600 moedas, 3 Great Balls e 250 XP. A revanche dá apenas a experiência da luta. Na derrota, a equipe volta curada ao Centro de Pewter. A insígnia não bloqueia nenhuma passagem.

## Revisão

- `src/vale/world/pewter.py` define portas, ruas e áreas de caça. O traçado usa a mesma máscara do restante da Rota 2.
- `tools/world/highlands.py` compõe as encostas e os dois novos interiores. Para atualizar os interiores, execute `highlands.interiors(MAPS_DIR / "pallet")` com o diretório de ferramentas de mundo no caminho de importação. Para o exterior, reconstrua os [setores](setores.md).
- `src/vale/gameplay/gym.py` conduz o desafio e `src/vale/ui/gym.py` desenha convite, faixa, placar e insígnia. Valide com `tests/test_gym.py` e grave com `tools/demos/ginasio_demo.py`.
- `tests/test_pewter.py` percorre a subida, visita os quatro balcões e volta ao arco. A gravação usa `python tools/demos/kanto.py --pewter`.
