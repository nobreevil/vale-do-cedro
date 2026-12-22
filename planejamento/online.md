# Mundo online

O jogo sozinho continua igual. **Jogar online** usa uma conta e um personagem próprio, que começa do zero e fica guardado no servidor.

## Testar

| Situação | Como fazer |
|---|---|
| Dois jogos no mesmo computador | Abra `python game.py`, entre em **Jogar online**, preencha **Criar conta** e escolha **Abrir o mundo aqui**. Abra `python game.py --perfil 2`, entre em **Jogar online** com outro nome e o endereço `127.0.0.1`. |
| Outro computador na mesma rede | Quem abre o mundo vê o próprio endereço na conversa. O outro jogador digita esse endereço. O Windows pode pedir para liberar o Python no firewall. |
| Servidor sem jogo aberto | `python servidor.py`. Porta 7531, ou `--porta N`. Não precisa de tela, pygame ou numpy. |

`--perfil` separa progresso e preferências. Não abra o mesmo perfil duas vezes: os dois gravariam o mesmo arquivo.

## O que é de cada um

- **Servidor** (`net/world.py`, `net/wilds.py`): hora, clima, quem está no Vale, a conversa, as contas, os personagens salvos e os selvagens: quais existem, vida, quem luta, queda, captura e volta ao mapa.
- **Jogo de cada jogador** (`Game`): equipe, mochila, missões e duelos.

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

- Pescaria, Alfa, duelos de treinador e ginásio continuam só de quem os iniciou.
- Troca de parceiro, captura e subida de nível ainda congelam o campo do próprio jogador por instantes.
- Testado com vários jogos no mesmo computador, ainda não entre dois computadores reais.

## Contas

- Cada servidor tem as próprias contas, na pasta `mundo-online/` (fora do Git), ao lado do jogo ou onde `--pasta` indicar. Quem cuida do servidor deve copiar essa pasta de vez em quando: perdê-la apaga os personagens.
- A senha nunca sai do computador do jogador nem é salva nele. O jogo responde a um desafio (SCRAM, em `net/accounts.py`).
- Esqueceu a senha: `python servidor.py --nova-senha NOME`, no computador do servidor.
- Uma conta joga em um lugar por vez. Quem entra depois tira o anterior.
- O jogo envia o progresso ao salvar. O servidor grava no disco a cada 10 segundos, na saída e ao encerrar.
- `net/ledger.py` confere a forma do progresso e se o ganho cabe no tempo. Uma recusa aparece na conversa e no menu.

## Grupo e troca

- **R** abre os jogadores do Vale. Clicar em alguém no mapa também abre. Dali se chama para o grupo ou se pede uma troca.
- Grupo de até 4. A vida e o lugar de cada um ficam na tela, no minimapa e no mapa. Na conversa, Tab alterna entre todos e o grupo. Quem cai mantém a vaga por 2 minutos. O grupo se desfaz quando o servidor é fechado.
- Experiência, com o grupo a até 1000 px do selvagem: 100% para quem lutou, 50% para quem acompanhou, mais 10% por companheiro perto. O saque é de quem lutou.
- Troca de até 4 Pokémon e 10 tipos de item, com moedas e pedras. Os dois confirmam a mesma oferta e o servidor grava os dois personagens. Se a conexão cair logo depois, o resultado chega na volta.
- Limite: um item gasto no instante da troca, antes de o jogo salvar, ainda conta para o servidor.

## Amigos

- Na janela **R**, F pede amizade a quem está no Vale. A aba Amigos mostra quem está online, em que lugar e com qual Pokémon. O pedido espera se a pessoa estiver fora.
- C manda mensagem privada a um amigo que está no Vale. Na conversa, Tab escolhe entre todos, o grupo e o último amigo.
- Desfazer a amizade vale para os dois e não avisa o outro. Recusar um pedido também não avisa.
- O servidor guarda só a lista de nomes. As mensagens privadas não são gravadas, mas passam pelo servidor, e a conexão ainda não é cifrada.
- Ainda não há bloqueio de jogador: quem foi recusado pode pedir de novo.

## Antes de abrir para desconhecidos

- O servidor barra um arquivo editado e ganhos impossíveis, mas o dano, a posição e o resultado da captura ainda são calculados em cada jogo. Um jogo modificado ainda consegue trapacear dentro dos limites.
- A conexão não é cifrada. A senha está protegida, mas a conversa e o progresso podem ser lidos por quem estiver no caminho.
