# Aplicação demo da imersão — conectar enquanto a aplicação própria não sai

Leia este arquivo quando a pessoa está numa turma da imersão, **ainda não tem a aplicação
própria** (pedido em análise, ou mandando hoje) e **tem o código da aplicação demo**, dito na
aula. Frases que trazem até aqui: "quero conectar minha conta com a aplicação demo da imersão",
"tenho o código da demo", "não consegui criar a aplicação" (na imersão).

A aplicação demo é uma aplicação do Mercado Livre emprestada pela Sebem Labs, por poucos dias.
Cada pessoa autoriza **a própria conta** nela, e o acesso fica só no `tokens.json` da pasta
dela: a Sebem Labs não recebe o acesso nem os dados de ninguém. A chave da aplicação fica no
`turma.json`, na pasta, e **nunca aparece no chat**.

**O n8n também liga na aplicação demo.** A frase acima vale para o chat, não para o n8n: quando a
pessoa pede para conectar o n8n **e a pasta está na aplicação demo**, ela copia a chave da página
da Sebem Labs direto para o n8n, sem passar pelo chat. Siga a seção "Ligar o n8n na aplicação
demo", mais abaixo.

## Uma conta por pessoa

Na aplicação demo, **cada pessoa conecta uma conta só**: a da loja principal dela. A pasta já
guarda uma conta; não crie outras pastas para pendurar mais lojas na demo. Mais de uma conta é
com a aplicação própria. Diga o motivo se ela perguntar: a demo é dividida pela turma inteira, e
cada loja a mais gasta a cota de todos.

## Quando NÃO usar

- **Sem código:** não existe aplicação demo sem o código da aula. Nunca invente um código nem
  procure em outro lugar.
- **Pedido recusado pelo Mercado Livre:** não use. Contornar a recusa com uma aplicação
  emprestada põe em risco a aplicação demo da turma inteira. Siga `devcenter.md`, "Se o pedido
  foi recusado".
- **A pessoa já tem a aplicação própria funcionando:** não precisa. A própria sempre vence.

## É temporário — diga isso antes

A aplicação demo tem data para acabar (o pacote mostra). **No mesmo dia, a pessoa manda o pedido
da aplicação própria** (`devcenter.md`, "Quem nunca criou aplicação"), se ainda não mandou.
Quando a própria sair, ela troca em dois minutos (seção abaixo) e não perde nada do que construiu:
os dados e o que ela montou ficam na pasta dela.
Deixe a frase combinada: **quando o Mercado Livre aprovar, ela diz "minha aplicação saiu"** e você
conduz a troca. **Quem aprova a aplicação própria é o Mercado Livre, nunca a Sebem Labs**: diga
assim. A Sebem Labs só empresta a aplicação demo. O `meli.py check` repete esse lembrete
enquanto a pasta estiver na aplicação demo.

## Passo a passo

1. **Pasta preparada** (etapa 1 da skill), com uma diferença: **não pergunte o nome da loja**.
   A URL de retorno é a da aplicação demo e chega pronta com o código. Rode só
   `python3 pasta.py`. No `credenciais.txt`, `MELI_APP_ID` e `MELI_CLIENT_SECRET` **ficam vazios**.
   O "próximo passo" que o `pasta.py` mostra (DevCenter, App ID) é o da aplicação própria:
   não repasse. Na demo, o próximo é o passo 2 daqui.
2. **Conferir o acesso à página da aplicação demo.** O pacote fala com
   `prometheus.sebemlabs.com.br` para buscar a aplicação (o Mercado Livre já foi conferido na
   etapa 2 da skill):

   ```
   python3 -c "import http.client as h; c=h.HTTPSConnection('prometheus.sebemlabs.com.br',timeout=15); c.request('GET','/'); print('ok', c.getresponse().status)"
   ```

   **Qualquer `ok` serve.** Não deu `ok`: leia a mensagem com a mesma tabela da etapa 2 da
   skill. Se ela diz que o domínio não é permitido, ou se o Mercado Livre passou mas aqui falha
   de rede, o caminho é **Configurações → Capabilities → domínios permitidos → incluir
   `prometheus.sebemlabs.com.br`** (em conta de empresa, quem libera é o administrador). A página
   "Deu certo" abre no navegador dela e não precisa disso.
3. **Ligar a aplicação demo.** Peça o código (ele pode digitar no chat: o código não é a chave).
   Rode, trocando `CODIGO` pelo que ele disse:

   Mac:
   ```
   printf '%s\n' 'CODIGO' | python3 turma.py entrar
   ```
   Windows (PowerShell):
   ```
   'CODIGO' | python turma.py entrar
   ```
   O código vai pela entrada, nunca como argumento do `turma.py`: o script recusa código na
   linha de comando. Deve responder `Aplicacao demo da imersao ligada` e `vale ate DD/MM`.
   **Nunca abra nem mostre o `turma.json`.**
4. **Conferir:** `python3 meli.py check` mostra `aplicacao  demo da imersao (vale ate DD/MM)`.
5. **Conectar a conta:** etapa 5 da skill, igual, com uma diferença boa: depois de autorizar,
   abre uma página da Sebem Labs escrita **"Deu certo"**, com botão **Copiar**. Ele copia, cola
   no `RETORNO.txt`, salva e avisa. Não há página de erro neste caminho. Lembre: **uma conta só**,
   a da loja principal.
6. **Provar a renovação:** `python3 meli.py renovar` deve responder `renovacao funcionou`.

## Ligar o n8n na aplicação demo

Vale quando a pessoa pede para conectar o n8n ("me ajuda a conectar com o n8n", "quero ligar o
n8n no Mercado Livre") **e a pasta está na aplicação demo**: `python3 meli.py check` mostra
`aplicacao  demo da imersao`. **Confira antes de falar da página.** Se o `check` mostrar
`aplicacao  propria`, der erro ou não deixar claro qual aplicação está em uso, este caminho **não
vale**: não mande para a página e não peça chave, acesso nem código de autorização. A página só
entrega a aplicação demo.

Diga antes, em uma frase cada:

- **A chave nunca entra no chat, e você não faz cópia dela.** A cópia que já existe fica no
  `turma.json`, como sempre. Neste caminho você não abre esse arquivo, não pede para ela colar a
  chave aqui e não grava a chave em nenhum outro arquivo: ela copia da página da Sebem Labs direto
  para o n8n. Se ela colar a chave no chat mesmo assim, não repita o valor e peça para ela avisar a
  Sebem Labs agora, pelo canal da turma, **sem reenviar a chave**. A chave da demo é da turma
  inteira: decidir e fazer a troca é da Sebem Labs, não dela.
- **Quem preenche a credencial é ela, no n8n.** Você não preenche: o MCP do n8n não cria
  credencial. Você explica campo a campo e, depois de conectada, pode montar e rodar o fluxo.
- **É a mesma conta da pasta.** Uma conta por pessoa, a da loja principal, como na pasta.

Passo a passo:

1. Ela abre `https://prometheus.sebemlabs.com.br/n8n`, digita o código da turma (o mesmo da aula)
   e clica em **Mostrar os campos**.
2. No n8n: **Credentials → New → OAuth2 API**. Ela copia campo a campo, de cima para baixo, com os
   botões **Copiar** da página:
   - **Grant Type:** `PKCE`;
   - **Authorization URL**, **Access Token URL**, **Client ID** e **Client Secret**: copiados da
     página (o Client Secret aparece escondido; o botão copia o valor certo);
   - **Scope** e **Auth URI Query Parameters**: em branco (o `access_type=offline` em cinza é só
     exemplo do n8n);
   - **Authentication:** `Body`. O n8n vem com `Header`: **troque para Body**;
   - o resto, abaixo de Authentication, fica como veio.
3. **Conferir o endereço de retorno.** No topo da credencial, o campo **OAuth Redirect URL** tem de
   ser `https://oauth.n8n.cloud/oauth2/callback`. Só funciona com o **n8n na nuvem**. O n8n
   instalado no próprio servidor mostra outro endereço, que **não está cadastrado na aplicação
   demo**, e o Mercado Livre vai recusar. Nesse caso, pare: o caminho é a aplicação própria.
4. **Connect my account**, logada na **conta administradora** do Mercado Livre (a mesma da pasta).
   Espere aparecer **Account connected** e, na página da Sebem Labs, clique em **Limpar desta
   tela**.

Depois de conectada, avise também:

- **O histórico do n8n guarda dados pessoais.** Cada execução guarda a resposta inteira do Mercado
  Livre, com documento, endereço e telefone que vierem nela. Quem tem acesso ao n8n dela vê.
- **A aplicação demo acaba em 15/12.** A chave da demo será trocada nesse dia, e isso pode
  interromper a conexão do n8n e a da pasta. Depois disso, o caminho é a aplicação própria.
- **A pasta e o n8n na mesma conta, ao mesmo tempo, ainda está em teste.** Os dois renovam o
  acesso da mesma conta na mesma aplicação, e ainda não sabemos se um derruba a renovação do
  outro. Não prometa que convivem. Se a pasta passar a pedir para conectar de novo, refaça a
  etapa 5 da skill e conte para a Sebem Labs.

| Aparece | O que é | O que fazer |
|---|---|---|
| OAuth Redirect URL diferente de `https://oauth.n8n.cloud/oauth2/callback` | n8n instalado no próprio servidor | a aplicação demo não serve para esse n8n: aplicação própria |
| A conexão falha depois de autorizar | a mensagem não diz a causa; os campos que mais ficam errados são Authentication (em `Header`) e Grant Type (fora de `PKCE`) | confira esses dois primeiro e conecte de novo. Continuou, conte para a Sebem Labs |
| A página da Sebem Labs não reconhece o código | código errado, ou a aplicação demo já acabou | confira o código dito na aula. Se acabou, é a aplicação própria |

## Quando a aplicação própria sair

Vale para "minha aplicação saiu", "o Mercado Livre aprovou", "meu app foi aprovado", "recebi o
e-mail de aprovação" ou a pessoa chegar com App ID e chave na mão. Antes, confirme no DevCenter
(ou no e-mail) que a aplicação está **aprovada**: em análise, ela continua na aplicação demo.

1. Ele preenche `MELI_APP_ID` e `MELI_CLIENT_SECRET` no `credenciais.txt` (a URL de retorno
   cadastrada no DevCenter tem de ser a do arquivo, como sempre).
2. `python3 meli.py check` passa a mostrar `aplicacao  propria`: a própria vence sozinha.
3. **Conecte de novo:** `python3 autorizar.py` e o resto da etapa 5. O acesso feito na aplicação
   demo não serve para a aplicação própria. O pacote sabe disso: até a nova conexão, ele **não
   manda nada** ao Mercado Livre e pede para conectar de novo, sem queimar nada.
4. Depois de conectado, o `turma.json` pode ser apagado.

## Quando a aplicação demo acaba

A turma recebe aviso três dias antes. No dia, o pacote passa a dizer `A aplicacao demo da imersao
acabou em DD/MM`. O caminho é a aplicação própria (seção acima). Se ela ainda não saiu, a pessoa
espera a aprovação: não existe outra aplicação emprestada.

## Mensagens e o que fazer

| Aparece | O que é | O que fazer |
|---|---|---|
| `A pagina da aplicacao demo nao reconheceu esse codigo` | código errado, ou a aplicação demo já acabou | confira o código dito na aula. Se acabou, é a aplicação própria |
| `Esse codigo nao tem o formato do codigo da aplicacao demo` | erro de digitação | peça o código de novo |
| `Nao consegui falar com a pagina da aplicacao demo` | domínio não liberado no Claude, internet, ou a página fora do ar | se usa lista de domínios, inclua `prometheus.sebemlabs.com.br` (passo 2); senão, tente de novo em instantes |
| `A pagina da aplicacao demo recusou a conexao (erro 403)` | quase sempre o domínio não liberado no Claude | passo 2 |
| `A sua aplicacao esta pela metade ... e esta pasta tambem tem a aplicacao demo` | preencheu só parte do `credenciais.txt` | escolha uma: completar a própria, ou esvaziar `MELI_APP_ID` e `MELI_CLIENT_SECRET` |
| `A conexao desta pasta foi feita com outra aplicacao` | trocou de aplicação (demo ↔ própria) | `python3 autorizar.py` e a etapa 5. Nada foi enviado ao Mercado Livre |
| `A aplicacao mudou depois de gerar o link` | trocou de aplicação entre gerar o link e colar o retorno | gere o link de novo: `python3 autorizar.py` |
| `A aplicacao demo trocou de chave; ja guardei a nova` | a Sebem Labs trocou a chave | conecte de novo: `python3 autorizar.py` e a etapa 5 |
| `A aplicacao demo da imersao acabou em DD/MM` | fim do prazo | aplicação própria |
| `A aplicacao demo da imersao foi encerrada antes do prazo (valia ate DD/MM)` | a Sebem Labs desligou a demo antes da data | aplicação própria |
| `Com a aplicacao demo o pacote nao segue sem ela` (trava) | a pasta não deixa travar (rede, nuvem) | mova a pasta para Documentos e rode de novo |
| `a ultima renovacao nao confirmou` (no `check`) ou `A ultima renovacao ficou sem resposta` | a internet caiu no meio de uma renovação; pode ter gasto a renovação | conecte de novo: `python3 autorizar.py` e a etapa 5. Não rode `renovar` antes |
