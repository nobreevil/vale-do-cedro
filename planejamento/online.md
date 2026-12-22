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

- **Servidor** (`net/world.py`, `net/wilds.py`): hora, clima, quem está no Vale, a conversa e os selvagens: quais existem, vida, quem luta, queda, captura e volta ao mapa.
- **Jogo de cada jogador** (`Game`): equipe, mochila, missões, duelos e progresso salvo.

## Selvagens de todos

O servidor não conhece o terreno. Os passos e golpes de cada selvagem são calculados pelo jogo de um jogador, o **condutor**: quem ele enfrenta ou, sem luta, quem está mais perto. Os outros acompanham com um pequeno atraso (`net/hunt.py`). Se o condutor sai, cai ou se afasta, outro assume.

- O selvagem se vira contra quem mais o machuca. O golpe tem um alvo, mas a área acerta todos os que lutam dentro dela.
- A queda vale quando o servidor confirma. Quem causou pelo menos 5% da vida e está por perto recebe XP e itens, sem disputa.
- Só um jogador por vez lança a Pokébola em cada selvagem, e ele fica com quem capturou.
- Sem luta por 8 segundos, a vida volta.
- As Clefairy aparecem para todos à noite e somem para todos se alguém correr.
- Sem conexão, cada jogo volta a cuidar dos próprios selvagens até reconectar.

`data/wilds.json` é a lista que o servidor lê. Rode `python tools/world/shared_wilds.py` depois de mudar encontros ou terreno.

Moradores (`net/folk.py`): quem está por perto há mais tempo diz onde cada um está, e os outros se acertam.

## Limites desta etapa

- O progresso fica no computador do jogador e o servidor confia no dano, na posição e no resultado da captura que cada jogo envia, dentro de limites. Serve para jogar com amigos. Antes de abrir para desconhecidos é preciso conta com senha, progresso e cálculo do dano no servidor e conexão cifrada.
- Pescaria, Alfa, duelos de treinador e ginásio continuam só de quem os iniciou.
- Troca de parceiro, captura e subida de nível ainda congelam o campo do próprio jogador por instantes.
- Testado com vários jogos no mesmo computador, ainda não entre dois computadores reais.

## Falta decidir: conta e progresso no servidor

Usar o mesmo progresso do modo sozinho ou um personagem próprio do mundo online, e como recuperar a senha.
