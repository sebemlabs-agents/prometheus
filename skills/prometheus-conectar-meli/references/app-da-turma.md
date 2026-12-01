# App da turma — conectar enquanto a aplicação própria não sai

Leia este arquivo quando a pessoa está numa turma da imersão, **ainda não tem a aplicação
própria** (pedido em análise, ou mandando hoje) e **tem o código da turma**, dito na aula.

O app da turma é uma aplicação do Mercado Livre emprestada pela Sebem Labs, por poucos dias.
Cada pessoa autoriza **a própria conta** nela, e o acesso fica só no `tokens.json` da pasta
dela: a Sebem Labs não recebe o acesso de ninguém. A chave do app fica no `turma.json`, na
pasta, e **nunca aparece no chat**.

## Quando NÃO usar

- **Sem código:** não existe app da turma sem o código da aula. Nunca invente um código nem
  procure em outro lugar.
- **Pedido recusado pelo Mercado Livre:** não use. Contornar a recusa com uma aplicação
  emprestada põe em risco o app da turma inteira. Siga `devcenter.md`, "Se o pedido foi
  recusado".
- **A pessoa já tem a aplicação própria funcionando:** não precisa. A própria sempre vence.

## É temporário — diga isso antes

O app da turma tem data para acabar (o pacote mostra). **No mesmo dia, a pessoa manda o pedido
da aplicação própria** (`devcenter.md`, "Quem nunca criou aplicação"), se ainda não mandou.
Quando a própria sair, ela troca em dois minutos (seção abaixo) e não perde nada do que construiu.
Deixe a frase combinada: **quando o Mercado Livre aprovar, ela diz "minha aplicação saiu"** e você
conduz a troca. O `meli.py check` repete esse lembrete enquanto a pasta estiver no app da turma.

## Passo a passo

1. **Pasta preparada** (etapa 1 da skill), como sempre. No `credenciais.txt`, `MELI_APP_ID` e
   `MELI_CLIENT_SECRET` **ficam vazios**.
2. **Conferir o acesso à página da turma.** O pacote fala com `prometheus.sebemlabs.com.br`
   para buscar o app (o Mercado Livre já foi conferido na etapa 2 da skill):

   ```
   python3 -c "import http.client as h; c=h.HTTPSConnection('prometheus.sebemlabs.com.br',timeout=15); c.request('GET','/'); print('ok', c.getresponse().status)"
   ```

   **Qualquer `ok` serve.** Não deu `ok`: leia a mensagem com a mesma tabela da etapa 2 da
   skill. Se ela diz que o domínio não é permitido, ou se o Mercado Livre passou mas aqui falha
   de rede, o caminho é **Configurações → Capabilities → domínios permitidos → incluir
   `prometheus.sebemlabs.com.br`** (em conta de empresa, quem libera é o administrador). A página
   "Deu certo" abre no navegador dela e não precisa disso.
3. **Entrar na turma.** Peça o código (ele pode digitar no chat: o código não é a chave). Rode,
   trocando `CODIGO` pelo que ele disse:

   Mac:
   ```
   printf '%s\n' 'CODIGO' | python3 turma.py entrar
   ```
   Windows (PowerShell):
   ```
   'CODIGO' | python turma.py entrar
   ```
   O código vai pela entrada, nunca como argumento do `turma.py`: o script recusa código na
   linha de comando. Deve responder `App da turma ligado` e `vale ate DD/MM`. **Nunca abra nem
   mostre o `turma.json`.**
4. **Conferir:** `python3 meli.py check` mostra `aplicacao  da turma (vale ate DD/MM)`.
5. **Conectar a conta:** etapa 5 da skill, igual, com uma diferença boa: depois de autorizar,
   abre uma página da Sebem Labs escrita **"Deu certo"**, com botão **Copiar**. Ele copia, cola
   no `RETORNO.txt`, salva e avisa. Não há página de erro neste caminho.
6. **Provar a renovação:** `python3 meli.py renovar` deve responder `renovacao funcionou`.

## Quando a aplicação própria sair

Vale para "minha aplicação saiu", "o Mercado Livre aprovou", "meu app foi aprovado", "recebi o
e-mail de aprovação" ou a pessoa chegar com App ID e chave na mão. Antes, confirme no DevCenter
(ou no e-mail) que a aplicação está **aprovada**: em análise, ela continua no app da turma.

1. Ele preenche `MELI_APP_ID` e `MELI_CLIENT_SECRET` no `credenciais.txt` (a URL de retorno
   cadastrada no DevCenter tem de ser a do arquivo, como sempre).
2. `python3 meli.py check` passa a mostrar `aplicacao  propria`: a própria vence sozinha.
3. **Conecte de novo:** `python3 autorizar.py` e o resto da etapa 5. O acesso feito no app da
   turma não serve para a aplicação própria. O pacote sabe disso: até a nova conexão, ele **não
   manda nada** ao Mercado Livre e pede para conectar de novo, sem queimar nada.
4. Depois de conectado, o `turma.json` pode ser apagado.

## Quando a turma acaba

A turma recebe aviso três dias antes. No dia, o pacote passa a dizer `O app da turma acabou em
DD/MM`. O caminho é a aplicação própria (seção acima). Se ela ainda não saiu, a pessoa espera a
aprovação: não existe outro app emprestado.

## Mensagens e o que fazer

| Aparece | O que é | O que fazer |
|---|---|---|
| `A pagina da turma nao reconheceu esse codigo` | código errado, ou a turma já acabou | confira o código dito na aula. Se a turma acabou, é a aplicação própria |
| `Esse codigo nao tem o formato do codigo da turma` | erro de digitação | peça o código de novo |
| `Nao consegui falar com a pagina da turma` | domínio não liberado no Claude, internet, ou a página fora do ar | se usa lista de domínios, inclua `prometheus.sebemlabs.com.br` (passo 2); senão, tente de novo em instantes |
| `A pagina da turma recusou a conexao (erro 403)` | quase sempre o domínio não liberado no Claude | passo 2 |
| `A sua aplicacao esta pela metade ... e esta pasta tambem tem o app da turma` | preencheu só parte do `credenciais.txt` | escolha um: completar a própria, ou esvaziar `MELI_APP_ID` e `MELI_CLIENT_SECRET` |
| `A conexao desta pasta foi feita com outra aplicacao` | trocou de aplicação (turma ↔ própria) | `python3 autorizar.py` e a etapa 5. Nada foi enviado ao Mercado Livre |
| `A aplicacao mudou depois de gerar o link` | trocou de aplicação entre gerar o link e colar o retorno | gere o link de novo: `python3 autorizar.py` |
| `O app da turma trocou de chave; ja guardei a nova` | a Sebem Labs trocou a chave | conecte de novo: `python3 autorizar.py` e a etapa 5 |
| `O app da turma acabou em DD/MM` | fim do prazo | aplicação própria |
| `A turma foi encerrada antes do prazo (o app valia ate DD/MM)` | a Sebem Labs desligou a turma antes da data | aplicação própria |
| `Com o app da turma o pacote nao segue sem ela` (trava) | a pasta não deixa travar (rede, nuvem) | mova a pasta para Documentos e rode de novo |
| `a ultima renovacao nao confirmou` (no `check`) ou `A ultima renovacao ficou sem resposta` | a internet caiu no meio de uma renovação; pode ter gasto a renovação | conecte de novo: `python3 autorizar.py` e a etapa 5. Não rode `renovar` antes |
