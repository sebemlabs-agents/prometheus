# Skill `prometheus-conectar-supabase` — a conexão do Mercado Livre rodando sozinha no Supabase

- **Ticket:** LST-18173
- **Data:** 2026-12-01
- **Estado:** desenho revisado pelo Codex (1 rodada, veredito BLOQUEIA, apontamentos incorporados
  abaixo) e decidido pelo Marvin (01/12, ver "Decisões do Marvin"). **Nenhum código escrito.**
  Pronta para construir quando houver janela; pode entrar antes da imersão #5 se as medições
  passarem.
- **Base:** `origin/main` em 50089db (1.8.6).
- **Pedido:** o aluno diz "quero usar o Supabase, como conecto?" e o Claude conduz, no molde das
  `prometheus-conectar-*`: passo a passo pela interface, sem terminal para o aluno, nunca segredo
  no chat. A skill e o guia de conexão (cookbook V5) ensinam a mesma coisa.

## Em uma tela

O Supabase serve para uma coisa: **a conexão com o Mercado Livre rodar sozinha**, com o computador
desligado. Funções no projeto do aluno guardam o acesso no cofre (Vault), renovam e coletam no
horário, e o Claude lê o resultado.

- **Só com aplicação própria aprovada.** Quem ainda não tem continua na pasta (própria ou aplicação
  demo) e **não sobe para o Supabase até ter**. Não existe meio-termo.
- **A aplicação demo da imersão nunca vai para o Supabase**, em nenhuma forma.
- É o caminho Supabase do cookbook V5 (blocos a–h), com o código das funções vindo pronto no
  pacote.

## Por que a `prometheus-spec` saiu, e o que isso impõe aqui

O CHANGELOG (1.2.0) registra: a `prometheus-spec` *"escrevia um plano para subir o painel que
ninguém executava"*. E na #4 o Dia 2 *"travou no setup do Supabase ao vivo"* (nota da imersão,
13/11). Três regras saem disso:

1. **A skill executa, não planeja.** Quem cria tabela, função e agendamento é o Claude, pelo
   conector do Supabase, dentro da conversa. Nada de "plano para você seguir depois".
2. **O código que roda no Supabase vem pronto no pacote**, testado, com nome fixo. O Claude não
   improvisa função que segura o acesso à loja. É a mesma regra da conexão do Meli: *"o caminho é
   fixo de propósito"*.
3. **Conta, organização, projeto e conector ficam prontos antes da aula** (no nivelamento ou em
   casa), como o pedido da aplicação. Em sala, a skill só confere e segue.

E a regra do CHANGELOG 1.2.0 vale inteira: **só entra no pacote depois de atravessar em conta
limpa contra servidor real** (Supabase de verdade, Mercado Livre de verdade). As medições M1–M10 e
a matriz de acesso no fim são **portões**, não evidência já obtida.

## Escopo

**Dentro (v1):**

- Skill nova `skills/prometheus-conectar-supabase/SKILL.md` com `references/passos.md` e
  `references/problemas.md`.
- Pasta nova no pacote, `supabase/`, com o que o Claude instala no projeto do aluno:
  - `sql/01-retrato.sql` — onde a coleta grava o resultado;
  - `sql/02-conexao.sql` — tabelas privadas, funções de banco e agendamentos;
  - `functions/meli-retorno/index.ts`, `functions/meli-ciclo/index.ts`;
  - `lista-permitida.json` — o que a coleta pode gravar.
- **Uma** coleta: pedidos (a mesma leitura do `prometheus-pedidos`). As outras vêm depois, cada uma
  validada com chamada de verdade, como manda o CHANGELOG.
- Testes do pacote e a lista do que o cookbook precisa mudar.

**Fora:**

- Aplicação demo no Supabase, em qualquer forma (decisão do Marvin).
- Mandar para o Supabase o que a pasta coletou ("Supabase como destino"): descartado pelo Marvin —
  o valor do Supabase é rodar sozinho.
- Tela hospedada (Vercel) lendo as tabelas: é o bloco seguinte do Dia 2, outra skill.
- Shopee e Olist no Supabase. A Shopee continua usando o endereço do projeto Supabase só como URL
  de retorno, como hoje, sem mudança.
- Várias contas (LST-18152, guardada). Uma conta do Mercado Livre por projeto.
- Retorno centralizado (uma página da Sebem Labs recebendo a volta de todos e repassando): põe o
  acesso dos lojistas na infraestrutura da Sebem.
- Escrever na loja. Continua somente leitura.

## Quem entra e quem espera

Antes do primeiro passo, a skill confere a aplicação:

- **Tem aplicação própria aprovada** (App ID e Client Secret em mãos, ou `meli.py check` diz
  `aplicacao  propria`): segue.
- **Está na aplicação demo** (`meli.py check` diz `demo da imersao`) **ou com o pedido em análise:**
  a skill diz, em uma frase, que o Supabase vem quando a aplicação própria sair, e que até lá ele
  continua usando a pasta, sem perder nada. Deixa combinada a frase de volta: **"minha aplicação
  saiu"** — a mesma da aplicação demo. Não oferece alternativa.
- **Pedido recusado pelo Mercado Livre:** mesma regra da conexão do Meli — para e orienta
  (`devcenter.md`, "Se o pedido foi recusado").

## Antes de qualquer passo: as três frases

1. **O que vai acontecer:** o Claude cria no seu Supabase funções que conversam com o Mercado Livre
   sozinhas, de 3 em 3 horas, com o computador desligado.
2. **O que isto nunca faz:** não altera preço, estoque, anúncio nem pedido, e não guarda nome,
   apelido, documento, endereço, telefone nem mensagem de comprador.
3. **A promessa:** *"eu nunca vou te pedir senha, nem chave ou código do Mercado Livre aqui no
   chat."* Existe **um** link de uso único que passa pelo chat (o bilhete, abaixo); a skill diz o
   que ele é: um ingresso de 10 minutos para começar a conexão, que não abre a loja de ninguém e não
   liga nada sem a confirmação dele.

## Passos do aluno

Tudo pela interface. Quem executa comando é o Claude, pelo conector.

| # | O aluno faz | Onde | O que deve ver |
|---|---|---|---|
| 1 | Cria conta e **organização** (plano gratuito serve para começar) | supabase.com | a organização criada |
| 2 | Cria o **projeto**, região **South America (São Paulo)**, senha do banco gerada e guardada no gerenciador de senhas | supabase.com | "configurando o projeto" |
| 3 | Vincula o **Supabase em Configurações → Conectores**, marcando **só** a organização deste projeto | Claude | Supabase conectado |
| 4 | Pede numa conversa nova: "confirma que o Supabase está conectado e lê o meu projeto" | Claude | o Claude nomeia organização, projeto e região |
| 5 | Pede: "preciso da URL de retorno do Mercado Livre no meu Supabase" | Claude | `https://<projeto>.supabase.co/functions/v1/meli-retorno` |
| 6 | **Adiciona** essa URL na aplicação dele no DevCenter (sem apagar as outras) | DevCenter | a URL na lista, idêntica |
| 7 | Em **Edge Functions → Secrets**, cria `MELI_APP_ID` e `MELI_CLIENT_SECRET` e cola os valores do DevCenter | painel do Supabase | dois segredos, valor escondido |
| 8 | Pede: "conecta com o Mercado Livre usando os segredos que eu preenchi" | Claude | "os dois estão preenchidos" e um link que vale 10 minutos |
| 9 | Abre o link **no mesmo navegador em que vai autorizar**, logado na conta **administradora**, e aprova | navegador | página do projeto dele: "Falta confirmar: conta APELIDO" |
| 10 | Diz ao Claude se o apelido é o da loja dele | Claude | "confirmado" — só aqui a conexão liga |
| 11 | Pede: "lista meus 3 últimos pedidos e força uma renovação" | Claude | os pedidos e "renovação feita às HH:MM" |

O passo 7 é o único com segredo, e ele vai **do DevCenter direto para o painel do Supabase**.

Regras da skill:

- **Projeto novo, só para isto.** Se o conector enxergar mais de um projeto, a skill lista e pede
  para o aluno **nomear** o certo; não segue com palpite. Projeto com tabela de outro sistema dele
  não serve: a skill não cria nada ali.
- **Organização:** pode ser uma que já existe **só se ela não tiver outros projetos**. O conector
  tem poder de dono sobre a organização inteira; com outros projetos dentro, cria-se uma nova.
- Se o conector não aparece na conta do Claude (conta de empresa sem permissão), a skill diz que
  depende do administrador e **para** — sem contorno por chave colada.

## O que o Claude faz

1. Aplica `01-retrato.sql` e `02-conexao.sql`; implanta `meli-retorno` e `meli-ciclo` com o código
   do pacote, sem editar.
2. **Passo 8:** `prometheus_api.novo_bilhete()` e entrega o link.
3. **Passo 10:** mostra apelido e id que chegaram; com o sim, `confirmar_conexao`; com o não,
   `recusar_conexao`.
4. **Passo 11:** `select prometheus_api.disparar_ciclo(true)`, espera a execução fechar e lê o
   retrato nas tabelas.
5. **No dia a dia** ("como estão minhas vendas?"): lê `prometheus.retrato` e diz de quando é o
   dado e se veio completo.

## A conexão tem geração

Toda escrita de acesso passa por **um protocolo só**, em `prometheus_privado.conexao` (uma linha):

- `geracao` (inteiro que só sobe), `estado` (`vazia` | `pendente` | `ativa` | `incerta` |
  `desligada`), `user_id`, `apelido`, `app_id` usado, datas.
- **Reconectar, trocar de loja ou desligar sobem a geração.** Tudo o que estava em voo carrega a
  geração com que começou e **não grava** se ela mudou: callback atrasado, renovação em voo,
  ciclo em andamento.
- **`pendente`**: o callback gravou um par, mas nada coleta nem renova. Só a confirmação do aluno
  (passo 10), feita pelo Claude com `prometheus_api.confirmar_conexao(geracao)`, passa a `ativa`.
  Se o aluno disser que não é a conta dele, `recusar_conexao(geracao)` apaga o par pendente e sobe
  a geração. Pendente por mais de 30 minutos é apagado pela limpeza.
- **Conta diferente da ativa:** o callback não sobrescreve; mostra "este projeto já está conectado a
  outra loja". Trocar de loja é pedido explícito ao Claude, que desliga a antiga primeiro.

## Início da autorização: bilhete, navegador e PKCE

1. **Passo 8, Claude:** `prometheus_api.novo_bilhete()` confere que os dois segredos de função
   existem (só nome, sem valor; ver M2) e devolve um bilhete de **128 bits aleatórios**. O banco
   guarda **só o hash**, com a geração atual e validade de 10 minutos.
2. **Passo 9, `meli-retorno?bilhete=…`:** consome o bilhete **numa instrução só** (marca usado se não
   usado e não vencido). Cria a sessão de autorização com `state` aleatório, verificador PKCE
   **S256**, `app_id` e URI exata em uso, geração, e devolve um cookie `HttpOnly; Secure;
   SameSite=Lax; Path=/functions/v1/meli-retorno` que **amarra a sessão a este navegador**.
   Redireciona para o Mercado Livre. Bilhete usado, vencido ou ausente → página de erro, sem
   redirecionar. Até 5 bilhetes por hora por projeto.
3. **Volta do Mercado Livre (`code` + `state`):** confere, numa instrução só, que o `state` existe,
   não venceu, não foi usado, que o cookie bate com a sessão, que `app_id` e URI atuais são os da
   sessão e que a geração não mudou; marca usado **antes** da troca. Troca o código com o
   verificador, lê `/users/me` e grava o par como `pendente`. Erro de autorização (`error=` na volta,
   aluno cancelou) → página explicando e sessão encerrada.
4. Resposta: página curta, `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, sem token,
   código ou chave. A função não registra a URL de chegada. O que o provedor guarda dela em log é
   medição (M6): o PKCE torna o código inútil sozinho, mas não prometemos que ele é invisível.

Por que isso fecha o furo do bilhete: quem roubar o bilhete precisa usá-lo antes do aluno (ele
some no uso), e mesmo assim a conta dele fica `pendente` e aparece para o aluno confirmar — o aluno
vê um apelido que não é o dele e recusa.

## O ciclo (`meli-ciclo`) e como ele é chamado

- **Fechado.** Recusa qualquer chamada sem o **segredo do ciclo**, comparado em tempo constante
  antes de qualquer efeito. O segredo nasce dentro do banco (`gen_random_bytes(32)`), vive no Vault,
  e a função o obtém por `prometheus_api.segredo_do_ciclo()` com o papel de serviço. Nunca aparece no
  chat, no SQL que o Claude escreve nem na definição da rotina.
- **Quem chama:** só `prometheus_api.disparar_ciclo(forcar_renovacao boolean)`, que lê o segredo do
  Vault por dentro e enfileira a chamada pelo `pg_net`. A rotina do `pg_cron` é literalmente
  `select prometheus_api.disparar_ciclo(false)`; o teste do passo 11 é o Claude rodando
  `select prometheus_api.disparar_ciclo(true)`. Nenhum dos dois vê o segredo.
- **Exposição que fica, declarada:** enquanto a chamada está na fila do `pg_net`, o segredo do ciclo
  fica legível a quem tem login no banco (documentação do Supabase). No projeto do aluno, quem tem
  esse login é o próprio dono — que já lê o Vault. Não amplia acesso; está escrito aqui para não
  virar surpresa. Rotação: `prometheus_api.trocar_segredo_do_ciclo()`.
- **O que o ciclo faz**, carregando a geração com que começou:
  1. abre uma linha em `prometheus.execucao` (início, geração, `forcar_renovacao`);
  2. renova se faltar menos de 1 hora para vencer **ou se `forcar_renovacao`**;
  3. coleta os pedidos dos últimos 30 dias, página a página, montando o retrato **inteiro em
     memória**; se o tempo ou uma página falhar, grava `completo = false` com a lacuna dita, nunca
     um retrato parcial como se fosse completo;
  4. filtra pela `lista-permitida.json` e grava por `prometheus_api.gravar_retrato`, que troca o
     retrato numa transação e **recusa retrato mais velho** que o guardado;
  5. fecha a execução com resultado (`ok` | `renovou` | `incompleto` | `erro: <classe>`), sem corpo
     nem segredo. **Execução sem fim registrado é falha**: o `check` não confia no sucesso do
     `pg_cron`, que só prova que a chamada foi enfileirada.
- Loja grande e limite de tempo das funções no plano gratuito: medição M7 define paginação e teto.

## Renovação sem corrida

O refresh do Mercado Livre é **de uso único** e gira a cada renovação. O molde do `echo` renova sem
trava e perde o par vivo. Aqui vale o claim/commit da casa, amarrado à geração:

- **Estados da guarda:** `livre` → `em_voo` → (`livre` com par novo | `incerta`).
- **Pegar a vez:** uma instrução só —
  `update … set estado='em_voo', nonce=…, hash_refresh=…, inicio=now() where geracao=$g and
  estado='livre' and hash_refresh=$hash_lido returning …`. Zero linhas = outro está renovando, a
  credencial mudou ou a geração mudou: **não faz POST**.
- **Gravar o par novo e liberar a guarda juntos**, numa transação: só se `geracao`, `nonce` e hash
  ainda forem os lidos (troca condicional). Sem prazo que descarte a gravação atrasada do próprio
  dono (a armadilha do commit da Shopee no horus).
- **Só recusa comprovada** volta para `livre` sem par novo: 400 com `invalid_grant` no corpo
  validado — e isso **vira medição** (M9: o que o Mercado Livre responde para refresh já gasto,
  revogado e chave errada). Qualquer outra resposta, rede, tempo esgotado, 408/429/5xx, corpo
  inválido ou falha ao gravar → `incerta`, e com ela **nenhum POST sai** até o aluno conectar de novo
  (passos 8–10). **Nunca repete o POST** depois de resultado ambíguo.
- **Backup restaurado:** o refresh restaurado pode já ter sido gasto. A primeira renovação recebe
  recusa comprovada e o aluno conecta de novo; não há como gastar duas vezes um refresh que já
  morreu. Restaurar ao meio de uma renovação (`em_voo`) é tratado como `incerta`.

## Agendamentos (`pg_cron` + `pg_net`)

`02-conexao.sql` liga as extensões `pg_cron`, `pg_net` e `supabase_vault` se faltarem (M3 mede se o
conector consegue).

- `prometheus-ciclo-3h` → `'7 */3 * * *'`: `select prometheus_api.disparar_ciclo(false)`. Mantém o
  acesso vivo (vence em 6 h) e o retrato fresco.
- `prometheus-limpeza-0417` → `'17 7 * * *'` (04:17 em São Paulo = 07:17 UTC; nome em hora local,
  expressão em UTC, convenção da casa): apaga histórico do `pg_cron` **só das rotinas
  `prometheus-%`** com mais de 7 dias, execuções com mais de 30 dias, bilhetes e sessões vencidos,
  pendentes com mais de 30 minutos. Privilégio para apagar em `cron.job_run_details`: medição M3.

## Um lugar por conta

A mesma conta do Mercado Livre, na mesma aplicação, mora **num lugar só**: pasta **ou** Supabase.
Quem passa da pasta para o Supabase conecta de novo pelo Supabase; **nunca copia `tokens.json` para
o cofre**. Ao fim, a skill sugere parar de usar a renovação da pasta. Se duas autorizações vivas da
mesma aplicação e conta se derrubam ou não é medição (M4).

## Desligar

Pedido explícito do aluno, nesta ordem, cada passo conferido: subir a geração para `desligada`
(invalida sessões, bilhetes e renovação em voo) → tirar as rotinas → esperar a execução aberta
fechar ou marcá-la como abandonada → apagar os segredos do Vault e de função → revogar a aplicação
no painel do Mercado Livre (o aluno faz) → ler de volta que não resta par no cofre. Backups do
projeto ainda guardam o par antigo até expirarem pelo plano; a revogação no Mercado Livre é o que
mata o acesso.

## O que vai para as tabelas (`lista-permitida.json`)

Lista **de inclusão até a folha**, versionada (`"retrato": "1"`). Cada caminho permitido declara tipo
e limite. O que não está na lista não é gravado, em nenhum nível.

| Parte | Vai (tipo) | Regra |
|---|---|---|
| envelope | `skill`, `contrato`, `gerado_em`, `fonte` (enum), `conta.id` (inteiro), `conta.apelido` (texto ≤ 60), `conta.site` (enum), `periodo.de/ate` (data), `moeda` (enum) | — |
| `resumo` | só as chaves declaradas, **número, booleano ou nulo** | texto em `resumo` não é gravado |
| `faltando` | nomes de campo que constem da própria lista | nome desconhecido é descartado |
| `lacunas`, `avisos` | texto ≤ 300 | passam pelo filtro de texto |
| pedidos | pedido: `id`, `data`, `situacao` (enum), `valor`, `pago`, `moeda`, `unidades`; linha: `mlb`, `titulo` (≤ 200), `unidades`, `preco_unitario`, `tarifa_por_unidade`, `tarifa_da_linha` | nada de `buyer`, envio, endereço, pagamento além do valor |

**Filtro de texto livre** (`titulo`, `apelido`, `lacunas`, `avisos`): corta no limite e descarta o
campo se aparecer padrão de e-mail, telefone, CPF/CNPJ ou endereço. Título de anúncio é do
vendedor, mas vendedor às vezes põe telefone no título.

Quando entrarem outras coletas (anúncios, promoções, devoluções), cada uma ganha sua parte na lista,
com a mesma regra. Devolução, quando vier: só o **código** do motivo (a tela traduz), nunca mensagem
nem anexo.

**Avaliação de dado pessoal:** não é gravada identificação direta de comprador. É gravado `id` do
pedido, data e valor, que identificam uma venda **para quem tem acesso à conta do vendedor** — é
registro comercial do próprio vendedor, mantido porque é o que o deixa achar a venda no Mercado
Livre. O apelido guardado é o da loja, que pode ser o nome de uma pessoa (o próprio aluno). Na
passagem, as funções recebem a resposta crua da API em memória; **resposta crua nunca é gravada**,
nem em log.

### Tabelas

- `prometheus.retrato` — uma linha por conta e coleta: o envelope filtrado, `gerado_em`, `completo`.
- `prometheus.retrato_item` — os itens do último retrato.
- `prometheus.execucao` — uma linha por ciclo: início, fim, geração, resultado.
- Sem histórico de retrato, igual ao CONTRATO (seção 7: *"cada execução sobrescreve"*).

## Quem pode o quê

| Objeto | Exposto na API (PostgREST) | `anon` / `authenticated` | papel de serviço (funções) | dono (conector do Claude) |
|---|---|---|---|---|
| schema `prometheus` (retrato, item, execução) | **não** | nada | nada direto | lê |
| schema `prometheus_privado` (conexão, guarda, bilhete, sessão) | **não** | nada | nada direto | lê (sem segredo: tokens ficam no Vault) |
| schema `prometheus_api` (funções `security definer`, `search_path` vazio) | **sim, só ele** | `revoke execute` de `public`, `anon`, `authenticated` | `execute` só nas que as funções usam, com checagem de papel **dentro** | `execute` em `novo_bilhete`, `confirmar_conexao`, `recusar_conexao`, `disparar_ciclo`, `desligar` |
| Vault | — | nada | só através de `prometheus_api` | o dono consegue ler; **a skill nunca lê** |

RLS ligada em todas as tabelas, sem política: segunda barreira, não a primeira. A primeira é o
`grant`/`revoke` por objeto, provado pela matriz de acesso (M10).

## A aplicação demo e o Supabase

**Decidido pelo Marvin (01/12): a aplicação demo não vai para o Supabase, em forma nenhuma.**
Quem está na demo usa a pasta e sobe para o Supabase quando a aplicação própria sair.

Os motivos que sustentaram a decisão, para quem perguntar:

1. **Vazamento derruba a turma toda.** Com a chave da demo copiada em ~100 projetos, qualquer um
   vazando obriga a trocar a chave, e a troca derruba todos. A exceção que o Marvin aprovou cobre
   **pastas**, com compensações; servidor de aluno ficaria fora dela.
2. **Sem conserto automático.** Medido: trocar a Client Secret recusa na hora a renovação com a
   chave velha, então o desligamento alcançaria quem está no Supabase. Mas só a pasta tem a rebusca
   pelo código da turma (`turma.py`), que mostra a mensagem certa; no Supabase, quem estivesse lá
   ficaria quebrado sem aviso no meio da imersão.
3. **Neste desenho, exigiria cadastrar a URL de cada aluno na demo.** Quem recebe a volta do Mercado
   Livre é a função no projeto do aluno, e essa URL precisa estar cadastrada na aplicação. A demo
   tem uma só, `prometheus.sebemlabs.com.br/`.
4. **Cota.** Ciclo a cada 3 h em ~100 projetos gastaria a cota da aplicação o dia inteiro, sem
   ninguém olhando.

**Barreira técnica, não só de conduta:** enquanto a demo tiver **só** a URL
`prometheus.sebemlabs.com.br/` cadastrada, o Mercado Livre recusa a autorização no passo 9
("callback has to match") se alguém tentar com a demo, antes de existir qualquer acesso. Isso vira
**compensação obrigatória** da demo (LST-18163): não cadastrar outra URL nela. Medir (M5b). A skill,
além disso, não segue quando `meli.py check` diz `demo da imersao` e nunca pede a Client Secret da
demo.

## Alinhamento com o cookbook V5

O caminho Supabase da V5 é o desta skill. Para os dois ensinarem a mesma coisa (editar a V5 é outra
tarefa, pela corrente de `patch*.py` da fonte em `Anexos/elo-cookbook-v4/`):

1. **S_ONDE:** a opção Supabase ganha a condição *"só com a sua aplicação própria aprovada; com a
   aplicação demo ou com o pedido em análise, fique no computador e volte quando ela sair"*.
2. **SB_CONTA:** hoje deixa usar organização existente. Passa a dizer: **só se ela não tiver outros
   projetos**.
3. **SB_URL:** hoje diz que *"o nome da função é escolha do Claude"*. Passa a ser fixo:
   `meli-retorno`.
4. **SB_CONECTA:** o link vale 10 minutos, uma vez, e tem de ser aberto no navegador em que vai
   autorizar. Erro novo: "o link venceu → peça outro".
5. **SB_COFRE:** a página de chegada diz "Falta confirmar: conta APELIDO", e a conexão só liga quando
   o aluno confirma ao Claude. Caso novo: "já conectado a outra loja". O aviso *"só existe no
   cofre"* vira *"fica guardado só no cofre"* (passa pela memória das funções a cada uso). As causas
   na coluna de erro viram "quase sempre", não certeza.
6. **SB_TESTE:** "roda uma renovação" vira "**força** uma renovação". O aviso *"cada consulta nova
   vira uma função criada pelo Claude"* passa a dizer que consultas novas **chegam pelo pacote**,
   testadas; o Claude não cria função que mexe no acesso.
7. **Plano gratuito:** "funciona com o computador desligado" ganha a ressalva de pausa de projeto
   parado (M8).
8. **Bloco "antes da aula":** conta, organização, projeto e conector feitos antes.
9. O índice `elo/docs/cookbooks/LEIA-ME.md` deixa de listar "falta o cookbook do Supabase".

Um teste do pacote confere que os nomes fixos (função, segredos, rotinas) e as frases-chave da skill
aparecem iguais no texto do cookbook quando ele for atualizado.

## Erros previstos (vira `references/problemas.md`)

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| "your client callback has to match…" | URL no DevCenter não é idêntica à da função; **ou** é a aplicação demo | comparar a URL até o fim; com a demo, não há Supabase |
| "o link venceu" / "já foi usado" | bilhete de 10 min passou, foi usado, ou abriu em outro navegador | pedir outro link e abrir onde vai autorizar |
| "este projeto já está conectado a outra loja" | autorizou com outra conta | conferir a conta logada; trocar de loja só pedindo ao Claude |
| "um segredo está vazio" | faltou colar no passo 7 | colar em Edge Functions → Secrets e pedir de novo |
| a renovação forçada falha | Client Secret com espaço ou errada | colar de novo e conectar de novo |
| "a última renovação ficou sem resposta" | rede caiu no meio | conectar de novo (8–10); não insistir |
| "o último ciclo não terminou" | função estourou o tempo, projeto pausado, fila perdida | ver `prometheus.execucao`; disparar de novo |
| Claude vê outro projeto | organização errada no conector | desconectar e marcar só a deste projeto |
| "o Supabase vem com a sua aplicação" | aluno na demo ou com pedido em análise | é o esperado; continua na pasta |

## Regras que valem o tempo todo

- **Somente leitura no Mercado Livre.** As funções só fazem `GET` na API de dados; o único `POST` é
  no `/oauth/token`.
- **Segredo nunca passa pelo chat, nem pelo Claude.** A skill nunca lê `vault.decrypted_secrets`,
  nunca seleciona coluna de token, nunca imprime variável de ambiente de função. **Isto é regra de
  conduta, não trava técnica:** o conector tem poder de dono e conseguiria ler o cofre, assim como o
  Claude conseguiria abrir o `tokens.json` da pasta. A skill diz isso em uma frase.
- **Confirmar a conta** antes de ligar a conexão e antes de analisar qualquer coisa.
- **Dado ausente não é zero**: as tabelas guardam `faltando`, `lacunas` e `completo` como vieram.
- **Não criar nada fora de `prometheus`, `prometheus_privado` e `prometheus_api`**, e não mexer em
  projeto que já tenha outro uso.

## Ciclo de vida dos dados (`data-lifecycle.md`)

| Superfície | Finalidade · dono · classificação | Volume e crescimento | Janela e retenção | Depois | Manutenção |
|---|---|---|---|---|---|
| `prometheus.retrato` | último envelope por coleta · aluno · comercial da loja dele | 1 linha na v1; **não cresce** | só o retrato atual | sobrescrito | troca em transação, recusa retrato mais velho, idempotente por `(conta_id, skill)` |
| `prometheus.retrato_item` | itens do último retrato · aluno · idem | pedidos de 30 dias: centenas a poucos milhares; **limitado pelo retrato** | idem | idem | idem; lote = um retrato |
| `prometheus.execucao` | prova de que o ciclo rodou · aluno · operacional, sem segredo nem corpo | 8/dia | **30 dias** | excluído | limpeza diária |
| `prometheus_privado.conexao` | geração, estado, conta · aluno · operacional | 1 linha | enquanto existir | `desligada` ao desligar | protocolo da geração |
| Vault: acesso e refresh | conectar à loja · aluno · **segredo** | 2, atualizados no lugar | enquanto ativa | apagados ao desligar | só via `prometheus_api` |
| Vault: segredo do ciclo | autenticar a rotina · aluno · **segredo** | 1 | enquanto houver ciclo | apagado ao desligar | rotação por função |
| `prometheus_privado.guarda` | trava de renovação · aluno · operacional | 1 linha | — | — | claim/commit por geração |
| `prometheus_privado.bilhete`, `sessao_oauth` | início da autorização · aluno · temporário sensível (só hash do bilhete) | ≤ 5/hora | **10 minutos** (pendente: 30) | excluídos | consumo atômico; limpeza diária e a cada ciclo |
| `cron.job_run_details` (do `pg_cron`) | histórico das rotinas | ~9 linhas/dia do pacote | **7 dias**, só `prometheus-%` | excluído | rotina diária, mecanismo documentado do `pg_cron`; privilégio medido (M3) |
| fila e respostas do `pg_net` | a chamada da rotina | ~8/dia | expira sozinho (6 h, padrão) | — | do provedor; o segredo do ciclo passa por ali (declarado acima) |
| logs das funções | diagnóstico | do provedor | retenção do plano | — | função não registra URL de chegada, corpo nem token (M6) |
| segredos de função `MELI_APP_ID`, `MELI_CLIENT_SECRET` | a aplicação do aluno · **segredo** | 2 | enquanto usar | apagados ao desligar | só pelo painel |

Restrições: sem dado de comprador gravado (avaliação acima); sem exigência fiscal ou de auditoria:
é retrato operacional. Chave temporal: `gerado_em` do envelope e `inicio` da execução. Índices: as
chaves primárias e `execucao(inicio)`.

**Backup e volta atrás:** o retrato se refaz rodando o ciclo de novo. O par restaurado de backup é
tratado como em "Renovação sem corrida". Desligar: seção "Desligar".

**Monitoramento:** o `check` lê `prometheus.execucao`: última execução **concluída**, última
renovação, estado da conexão. Mais de 6 h sem execução concluída vira aviso na próxima conversa.
**Não há alerta ativo** (o aluno não tem para onde receber): limite declarado.

**Decisões materiais abertas de ciclo de vida:** nenhuma.

## Medições e portões antes de anunciar (conta limpa, servidor real)

| # | O que medir | Por quê |
|---|---|---|
| M1 | O conector do Supabase existe no **Cowork** da conta da imersão, e quais ferramentas dá (SQL, implantar função, logs) | a skill inteira depende disso |
| M2 | Implantar função com `verify_jwt` desligado; uma função consegue dizer se um segredo de função existe sem expor o valor | `meli-retorno` pública; passo 8 |
| M3 | O conector liga `pg_cron`, `pg_net`, `supabase_vault` e apaga em `cron.job_run_details` | agendamento e limpeza |
| M4 | Duas autorizações vivas da mesma aplicação e conta: uma derruba a outra? | "um lugar por conta" é proibição técnica ou higiene |
| M5 | De ponta a ponta com aplicação própria, incluindo renovação forçada e o ciclo agendado rodando sozinho por 24 h | prova a coleta independente |
| M5b | Tentativa com a aplicação demo é recusada pelo Mercado Livre no passo 9 | a barreira técnica da demo |
| M6 | O que os logs do Supabase guardam da URL do `meli-retorno` | não prometer o que não é verdade |
| M7 | Chamadas e tempo do ciclo de pedidos numa loja grande, contra o limite de tempo do plano gratuito | paginação, teto e frequência |
| M8 | Projeto gratuito com só o ciclo rodando é pausado por inatividade? | a promessa "sem o computador" |
| M9 | Resposta do `/oauth/token` para refresh gasto, revogado e chave errada | o que conta como recusa comprovada |
| M10 | **Matriz de acesso no Supabase real**: cada objeto chamado como `anon`, `authenticated`, serviço e dono, pelo gateway, positivo e negativo; bilhete e `state` reaproveitados; callback e ciclo concorrentes; artefato implantado igual ao do pacote | gates `rpc-anon-grant` e "privilégio efetivo" do Cypher |

Recibo das medições: versão implantada, configuração, resultado observado sem segredo, pendências.

## Testes do pacote (cada um com o mutante que precisa reprovar)

| Teste | Prova | Mutante |
|---|---|---|
| Inclusão até a folha | campo novo fictício em item, em `resumo` e aninhado **não** é gravado | inclusão só no primeiro nível |
| Nada de comprador | `buyer`, `receiver_address`, mensagem, e-mail no título → nada é gravado | gravar o item inteiro |
| Texto em `resumo` | texto em `resumo` não é gravado | aceitar qualquer tipo |
| Retrato mais velho | `gravar_retrato` com `gerado_em` menor não troca nada | trocar sempre |
| Privilégios no SQL | `revoke` de `public/anon/authenticated`, schemas privados não expostos, checagem de papel dentro, `search_path` vazio | tirar qualquer um |
| Bilhete | só hash guardado; usado, vencido, outro navegador → recusa | guardar em claro; aceitar sem cookie |
| Sessão OAuth | `state` usado/vencido, `app_id` ou URI mudados, geração mudada → recusa sem troca; PKCE é S256 | aceitar `plain` |
| Pendente | callback grava `pendente`; ciclo não coleta nem renova pendente; recusar apaga | gravar direto como ativa |
| Outra loja | `user_id` diferente do ativo → não grava | sobrescrever |
| Resposta sem segredo | nenhuma saída contém token, código ou chave fictícios | ecoar o corpo |
| Guarda atômica | dois ciclos simultâneos → um POST só | ler e depois gravar em duas instruções |
| Geração | renovação ou callback em voo com geração antiga não grava | não conferir geração |
| Só recusa comprovada | 500, timeout, corpo inválido → `incerta`, nenhum POST depois | limpar em qualquer erro |
| Renovação forçada | `forcar_renovacao` faz o POST mesmo com acesso novo; só diz "renovou" depois de gravar | pular quando não está perto de vencer |
| Retrato incompleto | página falha → `completo = false` com lacuna | gravar parcial como completo |
| Somente leitura | método diferente de `GET` na API de dados falha antes de sair | permitir `PUT` |
| Demo não sobe | com `check` em `demo da imersao`, a skill não segue (teste de texto da skill) | — |
| Suíte atual | `tests/` inteira verde | — |

Locais: Deno com `fetch` falso para as funções; SQL contra Postgres descartável; Python para a
lista permitida e a consistência com o cookbook. **Nada disso substitui o M10**, que é no Supabase
real.

## Arquivos que mudam

- `skills/prometheus-conectar-supabase/` (novo): `SKILL.md`, `references/passos.md`,
  `references/problemas.md`.
- `supabase/sql/01-retrato.sql`, `supabase/sql/02-conexao.sql`, `supabase/lista-permitida.json`,
  `supabase/functions/meli-retorno/index.ts`, `supabase/functions/meli-ciclo/index.ts` (novos).
- `skills/prometheus-conectar-meli/SKILL.md`: uma linha apontando para a skill nova ("a sua
  aplicação saiu e quer que rode sozinho?").
- Testes das funções, do SQL e da lista; `CHANGELOG.md`; versão.
- Dependência: a aplicação demo (`claude/app-da-turma`) na principal antes, porque a skill usa o
  `check` dela para saber se a pasta está na demo. Se a demo não entrar, a skill pergunta.

## Decisões do Marvin (01/12)

1. **Supabase só com aplicação própria.** O "Supabase como destino" (pasta coleta, Supabase recebe)
   foi descartado: *"ele funciona para rodar automaticamente"*. Quem não tem aplicação própria não
   sobe até ter.
2. **Aplicação demo fora do Supabase**, em qualquer forma.
3. **A spec fica pronta para subir depois**, possivelmente antes da imersão: quem tiver aplicação
   própria aprovada é ajudado a subir para o Supabase; quem não tiver, espera.

## Decisões que ainda ficam com o Marvin

1. **Frequência do ciclo** (recomendo 3 h).
2. **Manter o `id` do pedido** nas tabelas (recomendo manter: é o que acha a venda no Mercado Livre).
3. **Quando construir e publicar** (depois da demo entrar na principal, e com M1–M10 passando).

## Revisão do Codex (1 rodada, 01/12) — BLOQUEIA (5 bloqueios, 9 altos, 5 médios, 1 baixo)

Resposta integral fora do repositório (scratchpad da sessão e pasta de notas compartilhada). A
rodada foi sobre a versão com dois usos; o que mudou por causa dela vale igual para esta:

| # | Apontamento | Onde ficou |
|---|---|---|
| 1 | autorização e renovação sem coordenação comum | "A conexão tem geração" |
| 2 | claim sem exclusão atômica; 400/401/403 não prova recusa | "Renovação sem corrida" (instrução única, estados, M9) |
| 3 | caminho do segredo do ciclo indefinido | "O ciclo e como ele é chamado" (Vault, `disparar_ciclo`, exposição na fila declarada) |
| 4 | lista permitida rasa | "O que vai para as tabelas" (até a folha, tipos, filtro de texto) |
| 5 | faltava matriz de privilégios | "Quem pode o quê" e M10 |
| 6 | bilhete exposto | hash, 128 bits, cookie no navegador, pendente; promessa reformulada |
| 7 | sessão OAuth não fixava configuração | sessão guarda `app_id`, URI, S256, geração |
| 8 | confirmação depois da coleta | estado `pendente` |
| 9 | teste não forçava renovação | `forcar_renovacao` |
| 10 | retrato podia apagar mais novo ou ser parcial | recusa retrato mais velho, `completo`, M7 |
| 11 | sucesso do cron não prova coleta | `prometheus.execucao`, execução sem fim é falha |
| 12 | "LGPD não se aplica" categórico | "Avaliação de dado pessoal" |
| 13 | argumento da URL tratado como impossibilidade | reescrito como consequência deste desenho |
| 14 | demo no "Supabase como destino" ainda carregava risco | o uso saiu (decisão do Marvin) |
| 15 | detecção da demo dependia da pasta | barreira do Mercado Livre (URL única) + M5b |
| 16 | restauração e desligamento | "Desligar" e backup na renovação |
| 17 | plano gratuito pausa | ressalva e M8 |
| 18 | cookbook com mais contradições | itens 1, 2, 5, 7 e teste de consistência |
| 19 | nome e escopo da limpeza | `prometheus-limpeza-0417`, só `prometheus-%`, M3 |
| 20 | validação sem portões de segurança | M10 e recibo |

A mudança de hoje **só tirou** superfície (sem envio da pasta, sem `destino.py`); nada novo de dado
ou segredo entrou, então não pede nova rodada.
