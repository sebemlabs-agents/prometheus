#!/usr/bin/env python3
"""Aplicacao demo da imersao: conectar o Mercado Livre sem aplicacao propria [LST-18163].

Reserva para quem nao conseguiu criar a propria aplicacao no DevCenter. Na aula
e dito um codigo; este script troca o codigo pela configuracao de uma aplicacao
emprestada e grava em turma.json, nesta pasta. Depois a conexao e a de sempre:
    python3 autorizar.py

Cada pessoa autoriza a PROPRIA conta, uma so. O acesso fica so no tokens.json
desta pasta; a pagina da aplicacao demo nunca ve nem guarda o acesso de ninguem.

E temporario: a aplicacao demo tem data para acabar. A aplicacao propria, quando
ficar pronta, passa na frente sozinha — basta preencher o credenciais.txt.

Uso:
    python3 turma.py entrar        # pede o codigo e grava turma.json

O codigo e lido da entrada, nunca da linha de comando: na linha de comando ele
ficaria no historico do terminal e na lista de processos da maquina.

Compatibilidade: Python 3.8+.
"""
import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

import pasta
import seguro

BASE = Path(__file__).resolve().parent
TURMA_FILE = BASE / "turma.json"
URL_TURMA = "https://prometheus.sebemlabs.com.br/api/turma"
# No Cowork com lista de dominios, o bloqueio parece falha de rede comum: o
# aviso diz qual endereco liberar, alem de conferir a internet.
DICA_DOMINIO = (
    "Se o Claude usa lista de dominios permitidos (Configuracoes -> Capabilities), "
    "inclua prometheus.sebemlabs.com.br; em conta de empresa, quem libera e o "
    "administrador. Senao, confira a internet e tente de novo.")

# A URL de retorno do app da turma e a pagina de socorro da Sebem Labs, que ja
# existe. Fixar o endereco aqui impede que uma resposta adulterada mande o
# codigo de autorizacao de alguem para outro lugar.
RETORNO_PERMITIDO = "https://prometheus.sebemlabs.com.br/"
LIMITE_RESPOSTA = 8192
_CODIGO = re.compile(r"^[A-Z0-9-]{6,40}$")
_APP_ID = re.compile(r"^[0-9]{1,20}$")
_SEGREDO = re.compile(r"^[\x21-\x7e]{8,128}$")  # ASCII visivel, sem espaco
CAMPOS = ("app_id", "client_secret", "redirect_uri", "valido_ate")


class CodigoInvalido(ValueError):
    """O codigo digitado nao tem o formato de um codigo de turma."""


class CodigoRecusado(RuntimeError):
    """A pagina nao reconheceu o codigo (errado, ou a turma ja acabou)."""


class TurmaIndisponivel(RuntimeError):
    """Nao deu para falar com a pagina da turma agora."""


class RespostaDaTurmaInvalida(RuntimeError):
    """A pagina respondeu algo fora do combinado. Nada foi gravado."""


class ArquivoDaTurmaInvalido(ValueError):
    """O turma.json desta pasta nao da para usar."""


def _hoje():
    return date.today()


def ddmm(iso):
    try:
        d = date.fromisoformat(iso)
    except (TypeError, ValueError):
        return str(iso)
    return d.strftime("%d/%m")


def vencido(cfg, hoje=None):
    """O app vale ate o FIM do ultimo dia."""
    return date.fromisoformat(cfg["valido_ate"]) < (hoje or _hoje())


def normalizar(codigo):
    """Maiusculas e sem espaco: o codigo e dito em voz alta, e ninguem deve
    errar por causa de caixa ou de um espaco a mais."""
    c = re.sub(r"\s+", "", str(codigo or "")).upper()
    if not _CODIGO.match(c):
        raise CodigoInvalido(
            "Esse codigo nao tem o formato do codigo da aplicacao demo (letras, numeros e "
            "tracos, como foi dito na aula). Confira e digite de novo."
        )
    return c


def validar(cfg, exigir_estado=True):
    """Confere o contrato ANTES de gravar. Devolve so os campos combinados."""
    if not isinstance(cfg, dict):
        raise RespostaDaTurmaInvalida("A pagina da aplicacao demo respondeu fora do combinado.")
    if exigir_estado and cfg.get("estado") != "ativo":
        raise RespostaDaTurmaInvalida("A pagina da aplicacao demo nao entregou um app ativo.")
    app_id = cfg.get("app_id")
    if isinstance(app_id, int) and not isinstance(app_id, bool):
        app_id = str(app_id)
    if not isinstance(app_id, str) or not _APP_ID.match(app_id):
        raise RespostaDaTurmaInvalida("A pagina da aplicacao demo mandou um App ID invalido.")
    segredo = cfg.get("client_secret")
    if not isinstance(segredo, str) or not _SEGREDO.match(segredo):
        raise RespostaDaTurmaInvalida("A pagina da aplicacao demo mandou uma chave invalida.")
    if cfg.get("redirect_uri") != RETORNO_PERMITIDO:
        raise RespostaDaTurmaInvalida(
            "A pagina da aplicacao demo mandou um endereco de retorno que nao e o da Sebem "
            "Labs. Nada foi gravado.")
    valido_ate = cfg.get("valido_ate")
    try:
        date.fromisoformat(valido_ate)
    except (TypeError, ValueError):
        raise RespostaDaTurmaInvalida("A pagina da aplicacao demo mandou uma data invalida.")
    return {"app_id": app_id, "client_secret": segredo,
            "redirect_uri": RETORNO_PERMITIDO, "valido_ate": valido_ate}


def buscar(codigo):
    """Troca o codigo pela configuracao do app da turma. Nao grava nada."""
    codigo = normalizar(codigo)
    req = urllib.request.Request(
        URL_TURMA,
        data=json.dumps({"codigo": codigo}).encode("utf-8"),
        method="POST",
        headers={"Content-Type": "application/json", "Accept": "application/json",
                 "User-Agent": "prometheus-turma"},
    )
    try:
        # Sem seguir redirecionamento: a resposta traz uma chave, e o endereco
        # de quem responde nao pode mudar no caminho.
        with seguro.abrir(req, timeout=15) as r:
            bruto = r.read(LIMITE_RESPOSTA + 1)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise CodigoRecusado(
                "A pagina da aplicacao demo nao reconheceu esse codigo. Confira o codigo "
                "dito na aula. Se a aplicacao demo ja acabou, o caminho e conectar a sua "
                "propria aplicacao.")
        if e.code == 403:
            raise TurmaIndisponivel(
                "A pagina da aplicacao demo recusou a conexao (erro 403). " + DICA_DOMINIO)
        raise TurmaIndisponivel(
            "A pagina da aplicacao demo respondeu com erro %s. Tente de novo em instantes."
            % e.code)
    except (urllib.error.URLError, OSError):
        raise TurmaIndisponivel(
            "Nao consegui falar com a pagina da aplicacao demo. " + DICA_DOMINIO)
    if len(bruto) > LIMITE_RESPOSTA:
        raise RespostaDaTurmaInvalida("A pagina da aplicacao demo respondeu grande demais.")
    try:
        cfg = json.loads(bruto.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise RespostaDaTurmaInvalida("A pagina da aplicacao demo respondeu fora do combinado.")
    return validar(cfg)


def ler(destino=None):
    """Configuracao gravada, ou None quando nao ha app da turma nesta pasta."""
    destino = Path(destino or TURMA_FILE)
    if not destino.exists():
        return None
    try:
        dados = json.loads(destino.read_text(encoding="utf-8"))
        cfg = validar(dados, exigir_estado=False)
    except (OSError, ValueError, RespostaDaTurmaInvalida):
        raise ArquivoDaTurmaInvalido(
            "O arquivo turma.json desta pasta esta estragado. Rode de novo: "
            "python3 turma.py entrar")
    cfg["codigo"] = dados.get("codigo") or ""
    return cfg


def gravar(cfg, codigo, destino=None):
    """Grava turma.json fechado ao dono. Devolve so o que pode ir para a tela."""
    destino = Path(destino or TURMA_FILE)
    pasta.conferir(destino.parent)
    cfg = validar(dict(cfg, estado="ativo"))
    dados = dict(cfg, codigo=codigo, buscado_em=time.strftime("%Y-%m-%d %H:%M:%S"))
    r = seguro.gravar_protegido(
        destino, json.dumps(dados, indent=2, ensure_ascii=False) + "\n")
    pasta.garantir_no_gitignore(destino.parent, (destino.name,))
    return {"valido_ate": cfg["valido_ate"], "protegido": r["protegido"],
            "motivo": r["motivo"]}


def rebuscar(destino=None):
    """Busca de novo com o codigo guardado. Nao grava nada."""
    atual = ler(destino)
    if not atual or not atual.get("codigo"):
        raise TurmaIndisponivel("Nao ha codigo da aplicacao demo guardado nesta pasta.")
    return buscar(atual["codigo"])


def _ler_codigo():
    if sys.stdin is not None and sys.stdin.isatty():
        return input("Codigo da aplicacao demo: ")
    return (sys.stdin.readline() if sys.stdin is not None else "") or ""


def entrar(ler_codigo=None):
    pasta.conferir(TURMA_FILE.parent)
    codigo = normalizar((ler_codigo or _ler_codigo)())
    return gravar(buscar(codigo), codigo)


def _main():
    args = sys.argv[1:]
    if args[:1] != ["entrar"]:
        print(__doc__)
        return 2 if args else 0
    if len(args) > 1:
        print("O codigo nao vai na linha de comando. Rode:")
        print("  python3 turma.py entrar")
        print("e digite o codigo quando ele pedir.")
        return 2
    try:
        r = entrar()
    except (CodigoInvalido, CodigoRecusado, TurmaIndisponivel,
            RespostaDaTurmaInvalida, pasta.PastaSincronizada) as e:
        print("PARADO: %s" % e)
        return 1
    print("Aplicacao demo da imersao ligada (configuracao em turma.json, conteudo nao mostrado).")
    print("  vale ate: %s" % ddmm(r["valido_ate"]))
    if r.get("protegido") is False:
        print("  ATENCAO: nao foi possivel confirmar a restricao de leitura do")
        print("           turma.json — %s" % pasta.MOTIVOS_SEM_PROTECAO[r["motivo"]])
    print("\nE temporario. Mande hoje o pedido da sua propria aplicacao no DevCenter.")
    print("\nProximo passo:  python3 autorizar.py\n")
    return 0


if __name__ == "__main__":
    sys.exit(_main())
