# Mundo online

O jogo sozinho continua igual. **Jogar online** liga o mesmo progresso a um servidor.

## Testar

| Situação | Como fazer |
|---|---|
| Dois jogos no mesmo computador | Abra `python game.py`, entre em **Jogar online** e escolha **Abrir o mundo aqui**. Abra `python game.py --perfil 2`, entre em **Jogar online** com outro nome e o endereço `127.0.0.1`. |
| Outro computador na mesma rede | Quem abre o mundo vê o próprio endereço na conversa. O outro jogador digita esse endereço. O Windows pode pedir para liberar o Python no firewall. |
| Servidor sem jogo aberto | `python servidor.py`. Porta 7531, ou `--porta N`. Não precisa de tela, pygame ou numpy. |

`--perfil` separa progresso e preferências. Não abra o mesmo perfil duas vezes: os dois gravariam o mesmo arquivo.

## O que é de cada um

- **Servidor** (`net/world.py`): hora, clima, quem está no Vale, onde cada um está e a conversa.
- **Jogo de cada jogador** (`Game`): equipe, mochila, missões, selvagens, combate e progresso salvo.

## Limites desta etapa

- Cada jogador ainda tem os próprios selvagens e moradores. Dois jogadores lado a lado veem o treinador e o parceiro um do outro, mas não a mesma luta.
- O progresso fica no computador do jogador e o servidor confia na posição enviada. Antes de abrir para desconhecidos é preciso conta com senha, progresso no servidor, conferência de movimento e conexão cifrada.
- Troca de parceiro, captura e subida de nível ainda congelam o campo do próprio jogador por instantes.

## Próximo pacote: mundo compartilhado

1. Selvagens no servidor: posição, vida, quem está lutando, reaparecimento.
2. Golpes e dano vistos por todos, e captura decidida pelo servidor.
3. Conta e progresso no servidor.
4. Moradores no mesmo lugar para todos.
