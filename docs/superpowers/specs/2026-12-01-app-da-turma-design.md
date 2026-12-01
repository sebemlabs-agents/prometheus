# App da turma — conectar o Mercado Livre sem aplicação própria (reserva da Imersão #5)

- **Ticket:** LST-18163
- **Data:** 2026-12-01
- **Estado:** desenho para a rodada do Codex. Nenhum código escrito.
- **Base:** `origin/main` em 50089db (1.8.6).
- **Decisão do Marvin (01/12):** caminho de **reserva** para quem não conseguir criar a própria
  aplicação no DevCenter (formulário, até 10 dias, ou "No tenés permiso para crear aplicaciones").
  O caminho normal continua sendo a aplicação própria.

## Problema

Desde 24/11 o Mercado Livre exige formulário e aprovação para criar aplicação. Na imersão, parte da
turma não vai ter App ID e Client Secret. Sem isso o pacote não conecta.

## Ideia

Uma aplicação do Marvin, criada só para isso ("app da turma"), é emprestada à turma. Cada pessoa
autoriza **a própria conta** nela; o acesso fica na pasta dela, como hoje. É o mesmo modelo da
planilha do EP (cada cópia levava a chave do app e guardava o acesso de quem usava).

A chave **não vai no pacote**: o repositório do prometheus é público. Na aula o Marvin fala um
**código da turma**; o pacote troca esse código pela configuração do app numa função da página de
retorno (`prometheus.sebemlabs.com.br`, projeto Vercel `prometheus-retorno`, fonte em
`elo/site/retorno`).

O que a chave sozinha **não** dá: acesso à conta de ninguém. Só abre conta que autorizou o app.
O que ela dá a quem vazar: pedir autorização em nome do app (golpe contra terceiros) e gastar a cota
do app (18.000 chamadas/hora, medido em 01/12 via `GET /applications/{id}` de outro app).

## Partes

### 1. Função `POST /api/turma` (repo `elo`, `site/retorno/api/turma.js`)

- Entrada: `{"codigo": "<texto>"}`. Nada mais.
- Compara o código (normalizado: maiúsculas, sem espaço) em tempo constante com `TURMA_CODIGO`.
- Configuração só por variáveis de ambiente da Vercel, preenchidas pelo Marvin:
  `TURMA_CODIGO`, `TURMA_APP_ID`, `TURMA_CLIENT_SECRET`, `TURMA_REDIRECT_URI`,
  `TURMA_VALIDO_ATE` (data), `TURMA_ESTADO` (`ativo` | `encerrado`).
- Respostas:
  - código errado → `404` genérico, mesma forma e tempo do "não existe" (não confirma que há turma).
  - `ativo` e dentro da validade → `200 {"estado":"ativo","app_id","client_secret","redirect_uri","valido_ate"}`.
  - `encerrado` ou vencido → `200 {"estado":"encerrado","valido_ate","mensagem"}` **sem segredo**.
- `Cache-Control: no-store`. Só `POST`. Sem CORS (quem chama é Python, não navegador).
- **Não registra o código, a chave nem quem pediu.** Log só de desfecho agregado
  (`turma: ok|negado|encerrado`), sem IP. Quem autorizou o app o Marvin vê no próprio Mercado Livre.
- Contra tentativa em massa: código com entropia suficiente para ser dito em voz alta
  (ex.: `FALCAO-7342-RIO`, ~10^10 combinações) **e** regra de limite por IP no firewall da Vercel,
  se o plano permitir (decisão aberta 3).
- Trocar a chave ou encerrar = mudar a variável e **reimplantar** (variável da Vercel só vale após
  novo deploy). Isso é publicação: o Marvin faz.

### 2. Lado do pacote (repo `elo-kit`)

- **`turma.py entrar <CODIGO>`**: chama a função, grava `turma.json` na pasta
  (`{"codigo","app_id","client_secret","redirect_uri","valido_ate","buscado_em"}`) com gravação
  atômica e permissão fechada, igual ao `credenciais.txt`. Mostra "App da turma ligado, vale até
  DD/MM". Nunca imprime a chave.
- `turma.json` entra em `ARQUIVOS_SENSIVEIS` (logo no `.gitignore` gerado e na checagem de pasta
  sincronizada na nuvem).
- **Precedência**, num ponto só (`carregar_env`): `credenciais.txt` com App ID **e** Secret
  preenchidos → app próprio. Senão, `turma.json` válido → app da turma. Senão, o erro de hoje.
  Variável de ambiente continua acima de tudo, como hoje.
- **Amarrar o acesso ao app que o emitiu**: `salvar_tokens` grava `app_id` no `tokens.json`. Ao
  renovar, se o app em uso (`carregar_env`) não for o que emitiu o par, **não** manda o refresh: diz
  "você trocou de aplicação; conecte de novo: `python3 autorizar.py`". Sem isso, quem passa da turma
  para o app próprio queima a renovação com a chave errada e só descobre horas depois.
  Par antigo sem `app_id` (pastas da 1.8.x) é tratado como do app próprio: comportamento de hoje.
- **Renovação recusada no modo turma** (`invalid_client` / `unauthorized_client`, ou 400/401 do
  `/oauth/token` dentro da trava): rebusca a configuração com o código guardado.
  - veio `encerrado` → mensagem "O app da turma acabou em DD/MM. Conecte o seu: <cookbook>". Não
    apaga nada.
  - veio chave **diferente** → grava `turma.json` novo, **não tenta de novo** e pede para conectar
    de novo (`python3 autorizar.py`). *(Substituído em 01/12 pela revisão do Codex: nenhuma
    segunda tentativa, nem automática nem sugerida.)*
  - veio a mesma chave → erro original, sem nova tentativa.
- `autorizar.py` no modo turma usa o `redirect_uri` da turma (a página com botão "copiar") e PKCE,
  como hoje. Passos da pessoa: `turma.py entrar CODIGO` → `autorizar.py` → colar a URL.
- `meli.py check` mostra a origem: "aplicação: própria" ou "aplicação: da turma (vale até DD/MM)".
- Skill `prometheus-conectar-meli`: seção "Não consegui criar a aplicação" → caminho da turma, com o
  aviso de que é temporário e o lembrete de mandar o formulário da aplicação própria no mesmo dia.

### 3. Configuração do app da turma no DevCenter (Marvin, fora do código)

- Conta dona: **não** a conta da Sebem que vende (decisão aberta 1).
- Fluxos: Authorization Code + Refresh Token + PKCE. **Client Credentials desmarcado** (esse fluxo
  pode dar acesso em nome do dono sem consentimento).
- Permissões: só leitura no que o pacote usa.
- URI de retorno: `https://prometheus.sebemlabs.com.br/` (já existe).
- O dono **não** autoriza o app com a própria conta. Teste com conta de fora.

## Testes que precisam existir antes de anunciar

Medições no Mercado Livre (com conta de fora, no ensaio de 3/12):

- **T0a** — trocar a Client Secret no DevCenter mantém o refresh de quem já autorizou? (Define se a
  troca serve para manutenção ou só para desligar.)
- ~~**T0b**~~ — dispensado em 01/12: sem segunda tentativa, não importa se a chave errada consome
  o refresh. Na troca de chave a pessoa conecta de novo.
- **T0c** — aplicação "não certificada" aceita autorização de várias contas de fora? (3 a 5 contas.)
- **T0d** — quantas chamadas um painel gasta por pessoa (define ondas da turma frente à cota).

Automáticos, cada um com o mutante que precisa reprovar:

| Teste | Prova | Mutante |
|---|---|---|
| Código errado não vaza | resposta igual para errado e inexistente, sem segredo | devolver 403 com texto diferente |
| Encerrado não manda chave | `encerrado` e vencido sem `client_secret` | esquecer de tirar a chave |
| Precedência | `credenciais.txt` cheio vence `turma.json` | turma acima do próprio |
| Troca de app não queima refresh | `tokens.json` do app A + credencial B → nenhum POST sai | remover a checagem de `app_id` |
| Par antigo sem `app_id` | comporta igual à 1.8.6 | exigir `app_id` |
| Rebusca na recusa | chave nova → grava e para, sem segundo POST | repetir o POST com a chave nova |
| Renovação incerta | com a marca de incerta, nenhum POST sai; pede `autorizar.py` | ignorar a marca |
| Nada imprime segredo | saídas de `entrar`, `check`, erros, com segredo fictício | logar a resposta |
| `turma.json` sensível | aparece no `.gitignore` gerado e na checagem de nuvem | tirar da lista |
| Suíte atual | `tests/` inteira verde | — |

## Ciclo de vida dos dados (política data-lifecycle)

- **Função `/api/turma`:** não cria armazenamento. Não grava código, chave, IP nem identidade.
  Os logs da Vercel são do provedor, com a retenção do plano; a função só escreve o desfecho
  agregado. Volume: até ~100 pessoas × poucas chamadas (entrar + rebuscas na recusa); desprezível.
- **Variáveis da Vercel com a chave:** finalidade = emprestar o app à turma; responsável = Marvin;
  classificação = segredo. Retenção: até `TURMA_VALIDO_ATE`; depois, `TURMA_ESTADO=encerrado`,
  chave trocada no DevCenter e variável apagada (decisão aberta 2: prazo).
- **`turma.json` na pasta do aluno:** dado do aluno, na máquina dele. Fica até ele conectar a
  aplicação própria; não é apagado pelo pacote. Depois do encerramento a chave nele já não vale
  (trocada no DevCenter).
- **Acesso dos lojistas:** continua só no `tokens.json` de cada pasta. Nada passa a ser guardado
  no servidor. Backup/restauração: o de hoje (par restaurado é incerto por definição).
- Sem cron, fila, tabela ou webhook novos.

## Fora do escopo

Link automático sem copiar e colar (servidor que troca o código); guardar acesso de lojista no
servidor; Shopee e Olist; várias contas (LST-18152, guardado); o pedido de aplicação própria.

## Arquivos que mudam

- `elo`: `site/retorno/api/turma.js` (novo), teste da função.
- `elo-kit`: `scripts/turma.py` (novo), `scripts/meli.py` (`carregar_env`, `salvar_tokens`,
  `get_access_token`, `situacao_credenciais`), `scripts/pasta.py` (`ARQUIVOS_SENSIVEIS`),
  `skills/prometheus-conectar-meli/SKILL.md` e referência nova, `tests/test_turma.py`, CHANGELOG,
  `plugin.json` (versão).
- Atrito com LST-18152 (várias contas, guardado): mexe em `meli.py`/`pasta.py`. Se ela voltar, o
  `app_id` no `tokens.json` vale por conta.

## Decisões abertas para o Marvin

1. Qual conta é dona do app da turma, e se é o "app que não é usado" que já existe (conferir
   Client Credentials, permissões e URI de retorno nele).
2. Prazo do empréstimo (proposto: 15 dias após a imersão) e o código da turma.
3. Limite por IP no firewall da Vercel: depende do plano do projeto `prometheus-retorno`.
4. Versão (1.9.0?) e quando publicar.

## Revisão do Codex (1 rodada, 01/12) — veredito BLOQUEIA (3 bloqueios, 8 altos, 4 médios)

Resposta integral fora do repositório (scratchpad da sessão). O que muda no desenho:

- **Sem segunda tentativa de renovação.** Na recusa, o pacote só rebusca a configuração para
  mostrar o aviso certo (encerrado ou chave nova) e pede nova autorização. Nunca repete o POST.
  T0b deixa de ser necessário. Erro do `/oauth/token` passa a carregar o código estruturado
  (sem corpo nem segredo); resultado ambíguo marca a credencial como incerta.
- **Sessão de autorização amarrada ao app:** o estado guarda App ID e URI usados na URL; a troca do
  código confere que continuam iguais e grava o App ID efetivamente usado.
- **Autorização e renovação sob a mesma trava** do `tokens.json`.
- **Seleção de configuração por origem inteira** (ambiente, `credenciais.txt`/`.env`, turma), nunca
  campo a campo misturando apps; configuração parcial vira erro com diagnóstico. Matriz de testes
  cobrindo os cenários da 1.8.6.
- **`turma.py entrar` pede o código por entrada interativa** (não por argumento), usa
  `seguro.abrir` (HTTPS, destino fixo, sem redirecionamento), limita a resposta, valida esquema e
  URI antes de gravar, roda a checagem de pasta sincronizada antes de gravar e acrescenta a linha
  no `.gitignore` que já existe.
- **Função:** código gerado com aleatoriedade criptográfica (espaço documentado); limite por IP
  obrigatório antes do anúncio; mesma resposta para código errado e encerrado (a mensagem de
  encerrado vai no pacote, pela data guardada); validação de método, tipo e tamanho; `no-store` em
  todos os caminhos; chave só no ambiente de produção, previews sem ela.
- **Página de retorno:** `Referrer-Policy: no-referrer`, `no-store`, conferir o que os logs da
  Vercel guardam da URL com `code` (PKCE torna o código inútil sozinho, mas ele não pode ser
  prometido como invisível); texto da página corrigido.
- **Instruções:** fluxo real é `RETORNO.txt`; a mensagem "a página não existe" muda no modo turma.
- Cota, permissões e consentimento medidos **no app escolhido**, não em outro.

### Decisões que ficam com o Marvin

1. **Aceitar o risco de distribuir a chave** (exceção à regra `credencial-exposta` do checklist
   Cypher), com responsável, prazo e compensações: app descartável em conta separada, só leitura,
   sem Client Credentials, prazo fixo, chave trocada no fim.
2. **Sequência de desligamento:** aviso à turma, data de corte, troca da chave no DevCenter,
   revogação das autorizações que restarem no app, e o que fazer se a chave vazar antes.
3. **Trava indisponível:** hoje o pacote segue sem trava e avisa (há teste que espera isso). Codex
   quer parar. Opções: manter, parar só no modo turma, parar sempre. Mesma decisão aberta da
   LST-18152.

## Decisões do Marvin (01/12, "Aprovo as três")

1. **Exceção aceita** à regra `credencial-exposta`: a chave do app da turma vai para as pastas dos
   alunos. Responsável: Marvin. Compensações obrigatórias: app descartável em conta que não é a da
   Sebem que vende, só leitura, Client Credentials desmarcado, prazo fixo, chave trocada no fim.
2. **Desligamento:** aviso à turma 3 dias antes; no dia do corte, `TURMA_ESTADO=encerrado` +
   reimplantar + trocar a chave no DevCenter + revogar as autorizações que restarem no app. Vazou
   antes do prazo: trocar a chave na hora e a turma reconecta.
3. **Trava indisponível:** no modo turma o pacote **para** com mensagem clara (renovar e autorizar);
   no app próprio continua como na 1.8.6 (segue e avisa).

## Revisão Cypher do diff (Codex, 01/12) — veredito BLOQUEIA, corrigido no código

1. **Renovação incerta podia repetir o refresh.** Agora a marca de incerta vai para o disco
   **antes** do POST (claim) e só sai quando o par novo é gravado ou o Mercado Livre responde
   recusando. Resposta inválida, falha ao gravar, rede ou processo morto deixam a marca; com ela,
   nenhum POST sai e o pacote pede `python3 autorizar.py`. Sem conseguir gravar a marca, não
   renova. Vale também para o app próprio (mudança de comportamento em relação à 1.8.6: antes,
   depois de um timeout, a próxima execução tentava de novo).
2. **Trava da turma escolhida antes de reler a origem.** Dentro do trecho, se a configuração é
   da turma e a trava real não foi pega, para com `TravaIndisponivel` antes de qualquer POST
   (renovação e troca do code).
3. **`.oauth_state` nascia aberto e fechava depois.** Agora é gravado protegido desde a abertura.
4. **Spec contradizia a decisão de não repetir.** Corrigido acima.
5. **Compensações de produção sem prova** (não é código): antes de anunciar, registrar com data
   e responsável — firewall com limite por IP testado no domínio de produção; domínio →
   deployment → commit; no app do ML: conta descartável, só leitura, Client Credentials
   desmarcado, URI de retorno = `https://prometheus.sebemlabs.com.br/`; data de encerramento e
   troca da chave. Lista para o Marvin, fora do pacote do aluno.

### Rodada 2 do Codex no conserto (01/12) — BLOQUEIA → corrigido

- **Só recusa comprovada tira a marca** (400, 401, 403 do `/oauth/token`). 408, 429, 5xx e
  qualquer outra resposta mantêm a marca de incerta.
- **A troca de nome vai ao disco:** depois do `os.replace`, a pasta é sincronizada (`fsync` da
  pasta). No Windows não há fsync de pasta; o NTFS registra a troca no diário. Sistema que não
  aceita segue, como na trava.
- **Trava entre threads:** RLock por credencial antes do flock; reentrada só da thread dona.
  `trava_em_uso` responde pela thread que pergunta.
- **Decisão única na troca de chave da turma:** grava a nova e pede para conectar de novo.


### Rodada 3 do Codex (01/12) — BLOQUEIA → corrigido

- **A marca gravada antes do POST tem de estar confirmada no disco no app da turma**
  (`gravar_protegido(..., duravel=True)`): fsync da pasta no POSIX, `MoveFileExW` com
  write-through no Windows. Sem confirmar, não renova. No app próprio segue tolerante, como a
  trava (mesma regra da decisão 3 do Marvin).
- Só essa gravação precisa da garantia: se a gravação do par novo se perder numa queda, volta o
  arquivo com a marca e o pacote pede para conectar de novo — seguro, só custa reconectar.
