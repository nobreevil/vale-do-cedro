# Mundo online

O jogo sozinho continua igual. **Jogar online** usa uma conta e um personagem próprio, que começa do zero e fica guardado no servidor.

## Testar

| Situação | Como fazer |
|---|---|
| Dois jogos no mesmo computador | Abra `python game.py`, entre em **Jogar online**, preencha **Criar conta** e escolha **Abrir o mundo aqui**. Abra `python game.py --perfil 2`, entre em **Jogar online** com outro nome e o endereço `127.0.0.1`. |
| Depois de atualizar | Rode `pip install -r requirements.txt` uma vez. A conexão cifrada usa o pacote `cryptography`. Os dois jogadores precisam da mesma versão do jogo. |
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
- O derrotado fica no chão para todos. Nos primeiros 8 s só quem ajudou lança a Pokébola, depois qualquer um por perto. Uma por vez, com o resultado sorteado no servidor.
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
- O servidor guarda só a lista de nomes. As mensagens privadas não são gravadas, mas passam pelo servidor.

## Duelo entre jogadores

- Na janela **R**, D desafia quem está perto. O outro aceita, os dois veem 3, 2, 1 e a luta começa.
- Cada um usa a própria equipe, com vida cheia. O nível é limitado ao mais alto da equipe mais fraca, e o dano é menor que contra selvagens, para a luta durar.
- Quem fica sem Pokémon de pé, desiste, se afasta, entra num prédio ou sai do jogo perde. Depois de 10 minutos vence quem está melhor.
- Ninguém perde nem ganha nada: vida, recargas, itens e experiência voltam como estavam. Itens não são usados no duelo.
- Quem está por perto assiste, com o placar no alto da tela.

## Mundo vivo

Tudo na janela **F7**, também no menu (Esc), em Mundo online.

- **Eventos.** Um chefe ou uma invasão a cada 20 minutos, alternados, enquanto há alguém no Vale. O primeiro vem 5 minutos depois da primeira entrada. Um aviso aparece 45 segundos antes e Enter marca o caminho. Chefes: Snorlax (Rota 1), Onix (Pewter) e Nidoking (Rota 3), com mais vida quanto mais gente. Invasões: Rattata (Rota 1), Beedrill (Floresta de Viridian) e Spearow (Rota 3). Quem ajudou recebe moedas, Great Balls e Poções, e os três primeiros ganham mais. No chefe, quem tirou pelo menos 2% da vida recebe mesmo que a equipe caia antes do fim ou a pessoa saia do jogo.
- **Missões.** Três por dia, escolhidas pelo nível do jogador, e um prêmio por receber as três. Sete dias seguidos rendem uma pedra. O dia vira à meia-noite do computador do servidor.
- **Conquistas.** Vinte, com moedas. Algumas dão um título, que aparece acima do nome.
- **Ranking.** Equipe, Pokédex, duelos, chefes, vitórias da semana e clãs. Vencer a mesma pessoa conta até 3 vezes por dia.
- **Clã.** Fundar custa 3000 moedas. Líder, oficiais e membros, recado, sigla colorida e conversa própria (Tab na conversa). O convite está em Jogadores, B. Doações, missões e eventos dão pontos. Cada nível soma 1% de experiência e 2 vagas, até o nível 10. O que foi doado não volta.
- **Mercado.** Pokémon e itens por moedas, até 8 anúncios por pessoa, por 3 dias. O que é anunciado fica com o servidor. A venda vale com o dono fora, e o pagamento, menos 5%, espera em Entregas.
- Comandos de quem cuida do servidor: `/evento chefe`, `/evento invasao` e `/desfazercla SIGLA`.
- Arquivos em `mundo-online/`: `_vale.mercado.json`, `_vale.clas.json`, `_vale.placar.json` e um `.feitos.json` por conta.
- Limite: os números de equipe e Pokédex vêm do progresso que o jogo envia, conferido só pelo ganho no tempo.

## Convivência

- Na janela **R**, B abre bloquear, silenciar e denunciar. A aba Bloqueados desfaz um bloqueio.
- **Trocar senha** fica no menu (Esc), dentro do jogo.
- Quem abre o mundo pelo jogo já cuida dele. Em um servidor sem jogo: `python servidor.py --admin NOME`, ou `--tirar-admin NOME`.
- Comandos na conversa: `/ajuda`, `/avisar`, `/expulsar`, `/silenciar`, `/banir`, `/desbanir`, `/denuncias`, `/hora` e `/clima`. As denúncias ficam em `mundo-online/denuncias.jsonl`.

## O que o servidor confere

- Passos: velocidade, voo, montaria, teleporte e entradas de prédio. Um salto impossível leva o jogador de volta.
- Golpes: se o Pokémon é dele, conhece o golpe, está perto e já recarregou. O dano, os efeitos e a captura são calculados no servidor.
- A conexão é cifrada. Na primeira entrada o jogo guarda a identidade do servidor e avisa se ela mudar.

## Antes de abrir para desconhecidos

- Os ataques dos selvagens e a vida do próprio parceiro contra eles ainda são calculados em cada jogo. Um jogo modificado pode não perder vida contra selvagens. Nos duelos entre jogadores tudo é do servidor.
- Alfas, pesca e treinadores são locais, e o caminho dentro de prédios não é conferido. O servidor continua limitando o ganho por tempo.
- A identidade do servidor é aceita sem conferência na primeira entrada. Quem já estiver no meio do caminho nessa hora não é percebido.
- Falta testar entre dois computadores reais e com muitos jogadores.
