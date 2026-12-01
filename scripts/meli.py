#!/usr/bin/env python3
"""Cliente somente leitura da API do Mercado Livre, com renovacao automatica de token.

CLI:
    python3 meli.py check               # diz se as credenciais estao preenchidas
    python3 meli.py renovar             # PROVA que a renovacao automatica funciona
                                        # (sem mostrar nenhum valor)
    python3 meli.py me                  # GET /users/me — confirma qual conta conectou
    python3 meli.py get /users/me       # GET em qualquer path

Nenhum comando imprime token, Client Secret ou App ID. Esses valores nunca
devem aparecer em chat, print ou log.

Biblioteca:
    from meli import api, conta_conectada
    eu = api("/users/me")

SOMENTE LEITURA: api() levanta PermissionError para qualquer metodo que nao
seja GET, antes de a chamada sair do computador. Nenhum script deste pacote
consegue aderir a promocao, mudar preco, estoque, anuncio ou campanha, nem
responder pergunta ou enviar mensagem — mesmo que alguem peca.

Compatibilidade: Python 3.8+ (macOS ainda sai com 3.9).
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pasta  # mesma pasta dos scripts; usa fechado()
import seguro
import turma

BASE = Path(__file__).resolve().parent
# aceita credenciais.txt (visivel no Finder) ou .env
ENV_FILE = next(
    (BASE / n for n in ("credenciais.txt", ".env") if (BASE / n).exists()),
    BASE / "credenciais.txt",
)
TOKENS_FILE = BASE / "tokens.json"
API = "https://api.mercadolibre.com"
MARGEM_SEG = 600  # renova 10 min antes de expirar

CHAVES = ("MELI_APP_ID", "MELI_CLIENT_SECRET", "MELI_REDIRECT_URI")


class CredenciaisIncompletas(RuntimeError):
    """credenciais.txt nao existe ou tem campo vazio."""


class TurmaEncerrada(CredenciaisIncompletas):
    """O app da turma acabou: a pessoa precisa da propria aplicacao."""

    def __init__(self, valido_ate=None, hoje=None):
        # Com a data ainda pela frente, a pagina tirou a turma do ar antes do
        # prazo: "acabou em 20/12" lido no dia 03/12 confunde.
        # No proprio ultimo dia, "acabou em" e a frase natural.
        try:
            antes_do_prazo = (turma.date.fromisoformat(valido_ate)
                              > (hoje or turma._hoje()))
        except (TypeError, ValueError):
            antes_do_prazo = False
        if valido_ate and antes_do_prazo:
            inicio = "A aplicacao demo da imersao foi encerrada antes do prazo (valia ate %s)" % turma.ddmm(valido_ate)
        elif valido_ate:
            inicio = "A aplicacao demo da imersao acabou em %s" % turma.ddmm(valido_ate)
        else:
            inicio = "A aplicacao demo da imersao acabou"
        super().__init__(
            "%s. Para seguir, conecte a sua propria "
            "aplicacao: preencha MELI_APP_ID e MELI_CLIENT_SECRET no "
            "credenciais.txt e rode python3 autorizar.py (o Claude te guia)."
            % inicio)
        self.valido_ate = valido_ate


class SemAutorizacao(RuntimeError):
    """Ainda nao foi feita a autorizacao (nao existe tokens.json)."""


class RespostaInvalida(RuntimeError):
    """O provedor respondeu sem um par utilizavel.

    Nao se grava isso por cima de uma credencial boa: antes, `salvar_tokens`
    aceitava refresh vazio como "" e INVENTAVA a validade padrao, entao uma
    resposta incompleta trocava uma conexao que renovava por uma que nao renova,
    sem dizer nada."""


class ErroDaAPI(RuntimeError):
    """A API respondeu com erro. Guarda o codigo HTTP em .status e, quando o
    provedor manda um dos codigos conhecidos do OAuth, esse codigo em .codigo.
    Nunca guarda o corpo: ele pode ecoar o que foi enviado."""

    def __init__(self, status, mensagem, codigo=None):
        super().__init__(mensagem)
        self.status = status
        self.codigo = codigo


# Codigos de erro do OAuth que podem ser guardados. Qualquer outro texto do
# corpo e descartado: so entra o que esta nesta lista fechada.
CODIGOS_OAUTH = frozenset((
    "invalid_grant", "invalid_client", "unauthorized_client", "invalid_request",
    "invalid_scope", "unsupported_grant_type", "invalid_operator_user_id",
))


def _ler_arquivo_env():
    vals = {}
    if not ENV_FILE.exists():
        return vals
    for linha in ENV_FILE.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        k, v = linha.split("=", 1)
        vals[k.strip()] = v.strip().strip('"').strip("'")
    return vals


def _config_propria():
    """A aplicacao propria: ambiente por cima do arquivo, campo a campo, como
    sempre foi. As duas fontes sao da MESMA pessoa e da mesma aplicacao."""
    cfg = _ler_arquivo_env()
    for k in CHAVES:
        cfg[k] = os.environ.get(k) or cfg.get(k, "")
    return cfg


def carregar_env():
    """Configuracao da aplicacao em uso, escolhida por ORIGEM INTEIRA.

    1. Aplicacao propria completa (ambiente e/ou credenciais.txt) -> ela.
    2. Senao, app da turma (turma.json) -> ele, inteiro.
    3. Senao, o erro de sempre.

    Nunca mistura campos de aplicacoes diferentes: App ID proprio com a chave
    da turma nao autoriza nada. Aplicacao propria pela metade COM turma na pasta
    vira erro que explica as duas saidas. Levanta CredenciaisIncompletas sem
    revelar valor nenhum. A chave `_origem` diz qual foi usada."""
    cfg = _config_propria()
    faltando = [k for k in CHAVES if not cfg[k]]
    if not faltando:
        cfg["_origem"] = "propria"
        return cfg
    try:
        t = turma.ler()
    except turma.ArquivoDaTurmaInvalido as e:
        raise CredenciaisIncompletas(str(e))
    if t is None:
        raise CredenciaisIncompletas(
            "Faltam valores em %s: %s. Abra o arquivo, preencha depois do '=' e salve."
            % (ENV_FILE.name, ", ".join(faltando))
        )
    # O credenciais.txt nasce com a URL de retorno preenchida: so ela nao e
    # aplicacao propria. App ID ou chave preenchidos, sim.
    if cfg["MELI_APP_ID"] or cfg["MELI_CLIENT_SECRET"]:
        raise CredenciaisIncompletas(
            "A sua aplicacao esta pela metade em %s (faltam: %s) e esta pasta "
            "tambem tem a aplicacao demo. Escolha uma: para usar a sua aplicacao, "
            "complete os campos; para usar a aplicacao demo, deixe MELI_APP_ID e "
            "MELI_CLIENT_SECRET vazios." % (ENV_FILE.name, ", ".join(faltando))
        )
    if turma.vencido(t):
        raise TurmaEncerrada(t["valido_ate"])
    return {
        "MELI_APP_ID": t["app_id"],
        "MELI_CLIENT_SECRET": t["client_secret"],
        "MELI_REDIRECT_URI": t["redirect_uri"],
        "_origem": "turma",
        "_valido_ate": t["valido_ate"],
    }


def origem_da_aplicacao():
    """Para o check e para escolher a trava. Nunca levanta, nunca devolve segredo."""
    try:
        cfg = carregar_env()
    except TurmaEncerrada as e:
        return {"origem": "turma_encerrada", "valido_ate": e.valido_ate}
    except CredenciaisIncompletas:
        return {"origem": "incompleta", "valido_ate": None}
    return {"origem": cfg.get("_origem", "propria"),
            "valido_ate": cfg.get("_valido_ate"),
            "redirect_uri": cfg.get("MELI_REDIRECT_URI")}


def situacao_credenciais():
    """Para o comando check: diz apenas 'preenchido' ou 'VAZIO' por chave.

    Nunca devolve o valor de um segredo. A URL DE RETORNO e a excecao, e de
    proposito: ela nao e segredo (viaja na barra do navegador) e o erro numero
    um desta conexao e ela nao bater com a cadastrada no DevCenter. Nao da para
    comparar o que nao se ve.
    """
    vals = _ler_arquivo_env()
    estado = {}
    for k in CHAVES:
        valor = os.environ.get(k) or vals.get(k)
        if k == "MELI_REDIRECT_URI" and valor:
            estado[k] = valor
        else:
            estado[k] = "preenchido" if valor else "VAZIO"
    return {
        "arquivo": ENV_FILE.name,
        "arquivo_existe": ENV_FILE.exists(),
        "chaves": estado,
        "tokens": TOKENS_FILE.exists(),
    }


def post_form(url, dados):
    corpo = urllib.parse.urlencode(dados).encode()
    req = urllib.request.Request(
        url,
        data=corpo,
        method="POST",
        headers={
            "Accept": "application/json",
            "Content-Type": "application/x-www-form-urlencoded",
        },
    )
    try:
        # Sem seguir redirecionamento: o corpo leva Client Secret e um 302
        # reenviaria o segredo para um host que nao escolhemos.
        with seguro.abrir(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        bruto = e.read().decode("utf-8", "replace")
        raise ErroDaAPI(e.code, traduzir_erro(e.code, bruto), _codigo_oauth(bruto))


def _codigo_oauth(bruto):
    """O campo `error` do corpo, se for um dos codigos conhecidos; senao None."""
    try:
        codigo = json.loads(bruto).get("error")
    except (ValueError, AttributeError):
        return None
    return codigo if codigo in CODIGOS_OAUTH else None


def traduzir_erro(status, bruto):
    """Mensagem em portugues para os erros que mais aparecem, em vez de
    despejar o JSON do Mercado Livre na cara da pessoa."""
    texto = (bruto or "").lower()
    if "invalid_operator_user_id" in texto:
        return ("Essa conta e de operador/colaborador. A autorizacao precisa ser feita "
                "com a conta ADMINISTRADORA da loja.")
    if "invalid_grant" in texto:
        return ("A autorizacao expirou ou ja foi usada. Rode a conexao de novo: "
                "python3 autorizar.py")
    if "invalid_client" in texto:
        return ("App ID ou Client Secret nao conferem. Confira os dois no DevCenter e "
                "no arquivo de credenciais.")
    if "redirect_uri" in texto:
        return ("A URL de retorno nao e identica a cadastrada na aplicacao. Ela precisa "
                "bater caractere por caractere.")
    if status == 403:
        return ("Sem permissao (403). Falta marcar uma permissao funcional no DevCenter, "
                "ou o IP esta bloqueado.")
    if status == 429:
        return "Muitas chamadas seguidas (429). Espere alguns segundos e tente de novo."
    if status == 401:
        return "Acesso expirado (401). Rode de novo: python3 autorizar.py"
    return "O Mercado Livre respondeu com erro %s." % status


def _prazo_em_segundos(valor):
    """Prazo de validade em segundos, ou None se nao der para entender.

    Aceita numero em TEXTO de proposito: o codigo anterior fazia
    `int(resp.get(...))` e aceitava "21600". Recusar isso seria regressao em quem
    hoje funciona, se o provedor ou um proxy devolver o numero como texto."""
    if isinstance(valor, bool) or valor is None:
        return None
    if isinstance(valor, (int, float)):
        return int(valor)
    if isinstance(valor, str):
        try:
            return int(float(valor.strip()))
        except ValueError:
            return None
    return None


def _validar_par(resp, exigir_refresh, campo_prazo):
    """Confere o contrato ANTES de substituir a credencial no disco.

    `exigir_refresh` e falso somente na autorizacao inicial: ali, uma conta sem
    acesso continuo ainda pode ser usada por algumas horas, e recusar deixaria a
    pessoa sem leitura nenhuma. Na RENOVACAO e sempre verdadeiro — gravar um
    refresh vazio em cima de um bom mata a renovacao em silencio."""
    acesso = resp.get("access_token")
    if not isinstance(acesso, str) or not acesso:
        raise RespostaInvalida("A resposta do provedor veio sem token de acesso.")
    prazo = _prazo_em_segundos(resp.get(campo_prazo))
    if prazo is None:
        raise RespostaInvalida("A resposta do provedor veio sem prazo de validade.")
    if prazo <= 0:
        raise RespostaInvalida("A resposta do provedor veio com prazo invalido.")
    renovacao = resp.get("refresh_token")
    if exigir_refresh and (not isinstance(renovacao, str) or not renovacao):
        raise RespostaInvalida(
            "A renovacao veio sem o token de renovacao novo. Nao gravei nada: a "
            "conexao atual continua valendo."
        )
    return int(prazo)


def salvar_tokens(resp, exigir_refresh=True, app_id=None):
    """Grava o par. `app_id` e o App ID que EMITIU o par: o refresh so vale com
    a chave desse app, e mandar com outro queima a renovacao [LST-18163]."""
    prazo = _validar_par(resp, exigir_refresh, "expires_in")
    dados = {
        "access_token": resp["access_token"],
        "refresh_token": resp.get("refresh_token") or "",
        "user_id": resp.get("user_id"),
        "scope": resp.get("scope", ""),
        "expires_at": int(time.time()) + prazo,
        "atualizado_em": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    if app_id:
        dados["app_id"] = str(app_id)
    # Este e o arquivo mais sensivel da pasta, e ele nasce DEPOIS que o
    # pasta.py rodou — a verificacao tem de acontecer aqui. Gravacao atomica
    # com a permissao fechada desde a abertura: gravar primeiro e fechar
    # depois deixava o token legivel por outros usuarios da maquina nesse
    # intervalo. Mesma regra de sempre: medir o resultado, nunca confiar na
    # chamada.
    dados.update(seguro.gravar_insistindo(
        TOKENS_FILE, json.dumps(dados, indent=2, ensure_ascii=False) + "\n"))
    return dados


def trocar_code_por_token(code, code_verifier=None, cfg=None):
    cfg = cfg or carregar_env()
    dados = {
        "grant_type": "authorization_code",
        "client_id": cfg["MELI_APP_ID"],
        "client_secret": cfg["MELI_CLIENT_SECRET"],
        "code": code,
        "redirect_uri": cfg["MELI_REDIRECT_URI"],
    }
    if code_verifier:
        dados["code_verifier"] = code_verifier
    # exigir_refresh=False: conta sem acesso continuo ainda da leitura por
    # algumas horas, e o autorizar.py avisa. Recusar aqui seria pior.
    return salvar_tokens(post_form(API + "/oauth/token", dados), exigir_refresh=False,
                         app_id=cfg["MELI_APP_ID"])


def estado_da_renovacao():
    """"tem refresh" / "nao veio" / "sem conexao" — presenca, NAO prova.

    Presenca de refresh significa configuracao disponivel. Renovacao comprovada
    exige POST concluido, corpo validado e par gravado: isso e o `renovar`."""
    if not TOKENS_FILE.exists():
        return "sem_conexao"
    try:
        t = json.loads(TOKENS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "ilegivel"
    return "tem_refresh" if t.get("refresh_token") else "nao_veio"


def renovacao_incerta():
    """Quando a ultima renovacao ficou sem resposta, o horario; senao None."""
    try:
        return json.loads(TOKENS_FILE.read_text(encoding="utf-8")).get("renovacao_incerta")
    except (OSError, ValueError, AttributeError):
        return None


def get_access_token(forcar=False):
    """access_token valido, renovando pelo refresh_token quando preciso.

    O refresh_token do Mercado Livre e de USO UNICO: cada renovacao devolve um
    novo, que substitui o anterior em disco. Gravar errado aqui derruba a
    conexao algumas horas depois, por isso salvar_tokens roda antes de a
    funcao devolver o token."""
    if not TOKENS_FILE.exists():
        raise SemAutorizacao(
            "Ainda nao conectei nenhuma conta. Rode primeiro: python3 autorizar.py"
        )
    t = json.loads(TOKENS_FILE.read_text(encoding="utf-8"))
    if not forcar and t.get("expires_at", 0) - MARGEM_SEG > time.time():
        return t["access_token"]

    # Daqui para baixo vai renovar, e o refresh e de USO UNICO: ler->renovar->
    # gravar tem de ser um trecho so, exclusivo entre processos. Sem a trava,
    # duas execucoes na mesma pasta mandam o mesmo refresh e a conexao morre
    # horas depois, parecendo falha de rede.
    # No app da turma, sem trava o pacote PARA (decisao do Marvin, 01/12). No
    # app proprio segue sem trava e avisa, como desde a 1.8.6.
    with trava_da_conexao():
        # Rele DENTRO da trava: quem esperou normalmente ja encontra o par novo,
        # e mandar o refresh lido antes de esperar seria mandar um token
        # consumido.
        t = json.loads(TOKENS_FILE.read_text(encoding="utf-8"))
        if not forcar and t.get("expires_at", 0) - MARGEM_SEG > time.time():
            return t["access_token"]
        if not t.get("refresh_token"):
            raise SemAutorizacao(
                "A conexao nao tem renovacao automatica. Refaca: python3 autorizar.py"
            )
        if t.get("renovacao_incerta"):
            # A ultima tentativa ficou sem resposta: o Mercado Livre pode ter
            # consumido o refresh. Mandar de novo e mandar um token gasto.
            raise SemAutorizacao(
                "A ultima renovacao ficou sem resposta (%s) e pode ter gasto a "
                "renovacao desta conexao. Para nao arriscar, conecte de novo: "
                "python3 autorizar.py" % t["renovacao_incerta"]
            )
        cfg = carregar_env()
        exigir_trava_real(cfg)
        _conferir_emissor(t, cfg)
        # Confere ANTES de consumir o refresh: sem isto, uma pasta que nao
        # aceita gravacao faz o token de uso unico ser queimado sem o par novo
        # ter onde ficar — e a conexao morre de verdade, em vez de so expirar.
        if not seguro.pode_gravar(TOKENS_FILE):
            raise SemAutorizacao(
                "Nao consigo gravar na pasta da conexao, entao nao renovei "
                "(renovar sem poder guardar o resultado derrubaria o acesso). "
                "Confira a permissao da pasta e rode de novo."
            )
        # Claim antes do POST: a marca de incerta vai para o disco ANTES de o
        # refresh sair. So some quando o par novo for gravado (salvar_tokens
        # reescreve o arquivo) ou quando o Mercado Livre responder recusando.
        # Resposta invalida, falha ao gravar, rede ou processo morto no meio:
        # a marca fica, e a proxima execucao nao manda o refresh de novo.
        # Sem conseguir marcar, nao renova. No app da turma a marca tem de
        # estar CONFIRMADA no disco (sobreviver a queda de energia); no app
        # proprio segue tolerante, como a trava. So esta gravacao precisa da
        # garantia: se a do par novo se perder, volta o arquivo com a marca,
        # e o pacote pede para conectar de novo — seguro.
        try:
            seguro.gravar_insistindo(TOKENS_FILE, json.dumps(
                dict(t, renovacao_incerta=time.strftime("%Y-%m-%d %H:%M:%S")),
                indent=2, ensure_ascii=False) + "\n",
                duravel=cfg.get("_origem") == "turma")
        except OSError:
            raise SemAutorizacao(
                "Nao consegui gravar na pasta da conexao, entao nao renovei. "
                "Confira a permissao da pasta e rode de novo."
            )
        # Uma tentativa, e so. Refresh de uso unico: repetir manda um token que
        # pode ja ter sido consumido.
        try:
            novo = post_form(
                API + "/oauth/token",
                {
                    "grant_type": "refresh_token",
                    "client_id": cfg["MELI_APP_ID"],
                    "client_secret": cfg["MELI_CLIENT_SECRET"],
                    "refresh_token": t["refresh_token"],
                },
            )
        except ErroDaAPI as e:
            if e.status in RECUSA_COMPROVADA:
                # Recusa comprovada: o refresh nao foi aceito. Volta o arquivo
                # como estava (sem a marca). Qualquer outra resposta (408,
                # 429, 5xx...) nao prova que o refresh ficou intacto: a marca
                # fica.
                _desmarcar(t)
                if cfg.get("_origem") == "turma" and e.status in (400, 401):
                    _explicar_recusa_da_turma(cfg)
            raise
        return salvar_tokens(novo, app_id=cfg["MELI_APP_ID"])["access_token"]


def trava_da_conexao():
    """A trava do tokens.json. No app da turma ela e exigida."""
    if origem_da_aplicacao()["origem"] in ("turma", "turma_encerrada"):
        return seguro.trava_exigida(TOKENS_FILE)
    return seguro.trava(TOKENS_FILE)


def _conferir_emissor(t, cfg):
    """Nao manda refresh de um app com a chave de outro.

    Par sem `app_id` vem da 1.8.x, quando so existia aplicacao propria: segue
    como antes no app proprio, e nao serve para o app da turma."""
    emissor = t.get("app_id")
    if emissor is None:
        trocou = cfg.get("_origem") == "turma"
    else:
        trocou = str(emissor) != str(cfg["MELI_APP_ID"])
    if trocou:
        raise SemAutorizacao(
            "A conexao desta pasta foi feita com outra aplicacao. Depois de trocar "
            "de aplicacao, conecte de novo: python3 autorizar.py (nada foi enviado "
            "ao Mercado Livre)."
        )


# Recusas do /oauth/token que provam que o refresh NAO foi consumido.
RECUSA_COMPROVADA = (400, 401, 403)


def _desmarcar(t):
    """Tira a marca de incerta depois de uma recusa COM resposta.

    Se nao der para gravar, a marca fica: falha fechada (pede para conectar de
    novo), nunca manda o refresh de novo."""
    try:
        seguro.gravar_insistindo(
            TOKENS_FILE, json.dumps(t, indent=2, ensure_ascii=False) + "\n")
    except OSError:
        pass


def exigir_trava_real(cfg):
    """No app da turma, confere DEPOIS de entrar no trecho que a trava e real.

    A origem e lida para escolher a trava e de novo dentro dela; se mudou de
    propria para turma no meio, a trava escolhida pode ter sido a opcional."""
    if cfg.get("_origem") == "turma" and not seguro.trava_em_uso(TOKENS_FILE):
        raise seguro.TravaIndisponivel("a trava nao foi pega para a aplicacao demo")


def _explicar_recusa_da_turma(cfg):
    """Recusa no app da turma: descobre por que, SEM repetir a renovacao.

    Rebusca a configuracao com o codigo guardado so para dar o aviso certo:
    turma acabou, ou a chave foi trocada (guarda a nova e pede para conectar de
    novo). Mesma chave ou pagina fora do ar: volta o erro original."""
    try:
        nova = turma.rebuscar()
    except turma.CodigoRecusado:
        raise TurmaEncerrada(cfg.get("_valido_ate"))
    except (turma.TurmaIndisponivel, turma.RespostaDaTurmaInvalida,
            turma.ArquivoDaTurmaInvalido, turma.CodigoInvalido):
        return
    if (nova["app_id"] == cfg["MELI_APP_ID"]
            and nova["client_secret"] == cfg["MELI_CLIENT_SECRET"]):
        return
    atual = turma.ler() or {}
    turma.gravar(nova, atual.get("codigo") or "")
    raise SemAutorizacao(
        "A aplicacao demo trocou de chave; ja guardei a nova. Conecte de novo: "
        "python3 autorizar.py"
    )


# Repetir so faz sentido para limite de chamadas e falha passageira do servidor.
# 401 e 403 nao melhoram com insistencia, e 404 muito menos.
REPETIVEIS = (429, 500, 502, 503, 504)
ESPERAS = (2.0, 5.0, 12.0)


def request(metodo, path, params=None):
    """Porta unica de saida para a API. Recusa tudo que nao for leitura."""
    if str(metodo).upper() != "GET":
        raise PermissionError(
            "Recusado: este pacote so faz leitura (GET). Metodo pedido: %s. "
            "Nada e alterado na sua conta." % metodo
        )
    url = API + path
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    headers = {
        "Authorization": "Bearer " + get_access_token(),
        "Accept": "application/json",
    }
    req = urllib.request.Request(url, method="GET", headers=headers)
    # O limite de chamadas e da CONTA, nao do aplicativo: se a pessoa tem outra
    # integracao rodando, o 429 chega sem ela ter feito nada demais. Desistir na
    # primeira negativa faria uma skill inteira parar no meio por causa de um
    # segundo de espera. So GET chega aqui, entao repetir e seguro.
    for tentativa in range(len(ESPERAS) + 1):
        try:
            with seguro.abrir(req, timeout=60) as r:
                bruto = r.read().decode("utf-8", "replace")
                return json.loads(bruto) if bruto.strip() else {}
        except urllib.error.HTTPError as e:
            if e.code not in REPETIVEIS or tentativa >= len(ESPERAS):
                bruto = e.read().decode("utf-8", "replace")
                raise ErroDaAPI(e.code, traduzir_erro(e.code, bruto))
            espera = ESPERAS[tentativa]
            pedido = e.headers.get("Retry-After") if e.headers else None
            if pedido:
                try:
                    # O servidor sabe melhor que a gente quanto esperar.
                    espera = max(espera, min(60.0, float(pedido)))
                except (TypeError, ValueError):
                    pass
            e.close()
            time.sleep(espera)


def api(path, params=None):
    """Leitura autenticada. path comeca com '/'."""
    return request("GET", path, params=params)


def conta_conectada():
    """Identificacao da conta, no formato do contrato de dados:
    {'id': ..., 'apelido': ..., 'site': ...}

    O id vem do tokens.json quando esta la (gravado na autorizacao); se nao
    estiver, pergunta a API. Nada fica fixo no codigo, entao os mesmos scripts
    servem para qualquer conta."""
    eu = api("/users/me")
    return {
        "id": int(eu["id"]),
        "apelido": eu.get("nickname") or "",
        "site": eu.get("site_id") or "MLB",
    }


def _main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help", "help"):
        print(__doc__)
        return 0
    cmd = args[0]
    if cmd == "check":
        s = situacao_credenciais()
        o = origem_da_aplicacao()
        if o["origem"] == "turma_encerrada":
            print("%-22s demo da imersao — ACABOU em %s" % ("aplicacao", turma.ddmm(o["valido_ate"])))
            print("%-22s conecte a sua propria aplicacao (o Claude te guia)" % "")
            return 1
        if o["origem"] == "turma":
            # A chave da turma nao aparece nunca: so a origem, a validade e a
            # URL de retorno, que nao e segredo.
            print("%-22s demo da imersao (vale ate %s)" % ("aplicacao", turma.ddmm(o["valido_ate"])))
            print("%-22s %s" % ("MELI_REDIRECT_URI", o["redirect_uri"]))
            print("%-22s e emprestada: quando a sua aplicacao sair, diga ao Claude"
                  " \"minha aplicacao saiu\"" % "")
        else:
            if not s["arquivo_existe"]:
                print("NAO ENCONTRADO: %s" % s["arquivo"])
                return 1
            if o["origem"] == "propria":
                print("%-22s %s" % ("aplicacao", "propria"))
            for k, v in s["chaves"].items():
                print("%-22s %s" % (k, v))
                if k == "MELI_REDIRECT_URI" and v not in ("VAZIO",):
                    print("%-22s (confira se esta IDENTICA no DevCenter)" % "")
        print("%-22s %s" % ("conexao", "feita" if s["tokens"] else "ainda nao (rode autorizar.py)"))
        estado = estado_da_renovacao()
        print("%-22s %s" % ("renovacao automatica", {
            "tem_refresh": "ligada (confirme com: python3 meli.py renovar)",
            "nao_veio": "NAO veio — o acesso para em ~6h. Veja 'Acesso continuo' no guia",
            "sem_conexao": "ainda nao (rode autorizar.py)",
            "ilegivel": "nao deu para ler o arquivo da conexao",
        }[estado]))
        incerta = renovacao_incerta()
        if incerta:
            print("%-22s a ultima renovacao nao confirmou (%s). Conecte de novo: "
                  "python3 autorizar.py" % ("ATENCAO", incerta))
        if o["origem"] == "turma":
            return 0
        return 1 if "VAZIO" in s["chaves"].values() else 0
    if cmd == "renovar":
        # Prova de verdade: "veio o refresh" nao diz que a renovacao funciona.
        # Client Secret com um espaco a mais so falha aqui, horas depois.
        try:
            get_access_token(forcar=True)
        except (SemAutorizacao, CredenciaisIncompletas, RespostaInvalida) as e:
            print("Nao deu: %s" % e)
            return 1
        except ErroDaAPI as e:
            print("Nao deu: o Mercado Livre recusou a renovacao (%s)." % e.status)
            print("Refaca a conexao: python3 autorizar.py")
            return 1
        except (seguro.TravaOcupada, seguro.TravaIndisponivel) as e:
            print("Nao deu: %s" % e)
            return 1
        print("renovacao funcionou: par novo guardado, acesso valido por ~6h.")
        return 0
    if cmd == "me":
        c = conta_conectada()
        print(json.dumps(c, indent=2, ensure_ascii=False))
        return 0
    if cmd == "get":
        if len(args) < 2:
            print("Uso: python3 meli.py get /algum/path")
            return 2
        print(json.dumps(api(args[1]), indent=2, ensure_ascii=False))
        return 0
    print("Comando desconhecido: %s (use check | me | get | renovar)" % cmd)
    return 2


if __name__ == "__main__":
    try:
        sys.exit(_main())
    except (CredenciaisIncompletas, SemAutorizacao, ErroDaAPI, PermissionError,
            seguro.TravaOcupada, seguro.TravaIndisponivel) as e:
        sys.exit(str(e))
