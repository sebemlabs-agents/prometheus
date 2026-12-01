"""Testes do app da turma [LST-18163].

O app da turma e a reserva para quem nao conseguiu criar a propria aplicacao no
DevCenter: a pessoa digita o codigo dito na aula, o pacote troca o codigo pela
configuracao de uma aplicacao emprestada e grava em turma.json. Cada pessoa
autoriza a PROPRIA conta; o acesso fica so na pasta dela.

O que estes testes protegem, cada um com o mutante que precisa reprovar:
- a aplicacao propria sempre vence a da turma, e nunca se misturam campos;
- o acesso fica amarrado ao app que o emitiu (trocar de app nao queima refresh);
- recusa na renovacao nunca repete o POST;
- no modo turma, sem trava o pacote PARA (decisao do Marvin, 01/12);
- nenhuma saida imprime a chave.

Rodar:  python3 -m pytest tests -q        (na raiz do repositorio)
"""
import io
import json
import os
import stat
import sys
import time
import urllib.error
import urllib.parse
from datetime import date, timedelta
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))

import autorizar  # noqa: E402
import meli  # noqa: E402
import pasta  # noqa: E402
import seguro  # noqa: E402
import turma  # noqa: E402

SEGREDO = "SEGREDO-FICTICIO-9f8e7d"
SEGREDO_NOVO = "SEGREDO-NOVO-1a2b3c"
URI_TURMA = "https://prometheus.sebemlabs.com.br/"
URI_PROPRIA = "https://loja-do-fulano.invalid/callback"


def _amanha(dias=1):
    return (date.today() + timedelta(days=dias)).isoformat()


def _resposta_ativa(**over):
    base = {
        "estado": "ativo",
        "app_id": "1234567890",
        "client_secret": SEGREDO,
        "redirect_uri": URI_TURMA,
        "valido_ate": _amanha(15),
    }
    base.update(over)
    return base


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


def _abrir_que_responde(corpo, chamadas=None):
    """Falso seguro.abrir: guarda o pedido e devolve `corpo` (dict ou bytes)."""
    def abrir(req, timeout=30):
        if chamadas is not None:
            chamadas.append(req)
        dados = corpo if isinstance(corpo, bytes) else json.dumps(corpo).encode()
        return _Resp(dados)
    return abrir


def _abrir_que_recusa(status=404):
    def abrir(req, timeout=30):
        raise urllib.error.HTTPError(req.full_url, status, "x", {}, io.BytesIO(b"{}"))
    return abrir


@pytest.fixture
def pasta_limpa(tmp_path, monkeypatch):
    """Pasta do aluno isolada: credenciais, tokens, turma e estado do OAuth."""
    for k in meli.CHAVES:
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(meli, "ENV_FILE", tmp_path / "credenciais.txt")
    monkeypatch.setattr(meli, "TOKENS_FILE", tmp_path / "tokens.json")
    monkeypatch.setattr(turma, "TURMA_FILE", tmp_path / "turma.json")
    monkeypatch.setattr(turma, "BASE", tmp_path)
    monkeypatch.setattr(autorizar, "BASE", tmp_path)
    monkeypatch.setattr(autorizar, "STATE_FILE", tmp_path / ".oauth_state")
    monkeypatch.setattr(autorizar, "URL_FILE", tmp_path / "ABRIR_NO_NAVEGADOR.txt")
    return tmp_path


def _credenciais(pasta_, app_id="", segredo="", uri=URI_PROPRIA):
    (pasta_ / "credenciais.txt").write_text(
        "MELI_APP_ID=%s\nMELI_CLIENT_SECRET=%s\nMELI_REDIRECT_URI=%s\n"
        % (app_id, segredo, uri), encoding="utf-8")


def _turma_gravada(pasta_, **over):
    dados = {
        "codigo": "FALCAO-7342-RIO",
        "app_id": "1234567890",
        "client_secret": SEGREDO,
        "redirect_uri": URI_TURMA,
        "valido_ate": _amanha(15),
        "buscado_em": "2026-12-01 10:00:00",
    }
    dados.update(over)
    (pasta_ / "turma.json").write_text(json.dumps(dados), encoding="utf-8")
    return dados


def _tokens(pasta_, vencido=True, **over):
    dados = {"access_token": "AT", "refresh_token": "RT", "user_id": 1,
             "expires_at": int(time.time()) + (-60 if vencido else 3600)}
    dados.update(over)
    (pasta_ / "tokens.json").write_text(json.dumps(dados), encoding="utf-8")
    return dados


def _par_novo(**over):
    base = {"access_token": "AT-novo", "refresh_token": "RT-novo",
            "expires_in": 21600, "user_id": 1, "scope": "offline_access read"}
    base.update(over)
    return base


# ================================================================ o codigo

def test_codigo_e_normalizado_para_ser_dito_em_voz_alta():
    assert turma.normalizar("  falcao-7342-rio \n") == "FALCAO-7342-RIO"
    assert turma.normalizar("falcao 7342 rio") == "FALCAO7342RIO"


@pytest.mark.parametrize("ruim", ["", "   ", "abc", "FALCAO;rm -rf", "X" * 80, "falcão-1"])
def test_codigo_com_formato_estranho_e_recusado_sem_ir_a_rede(ruim, monkeypatch):
    monkeypatch.setattr(turma.seguro, "abrir", lambda *a, **k: pytest.fail("foi a rede"))
    with pytest.raises(turma.CodigoInvalido):
        turma.buscar(ruim)


# ============================================================ a busca na rede

def test_busca_manda_so_o_codigo_por_post_para_o_endereco_fixo(monkeypatch):
    chamadas = []
    monkeypatch.setattr(turma.seguro, "abrir",
                        _abrir_que_responde(_resposta_ativa(), chamadas))
    cfg = turma.buscar("falcao-7342-rio")
    assert cfg["app_id"] == "1234567890"
    (req,) = chamadas
    assert req.full_url == turma.URL_TURMA
    assert req.full_url.startswith("https://")
    assert req.get_method() == "POST"
    assert json.loads(req.data.decode()) == {"codigo": "FALCAO-7342-RIO"}


def test_codigo_recusado_vira_mensagem_de_gente(monkeypatch):
    monkeypatch.setattr(turma.seguro, "abrir", _abrir_que_recusa(404))
    with pytest.raises(turma.CodigoRecusado) as e:
        turma.buscar("FALCAO-7342-RIO")
    assert "codigo" in str(e.value).lower()


def test_falha_da_pagina_nao_e_confundida_com_codigo_errado(monkeypatch):
    monkeypatch.setattr(turma.seguro, "abrir", _abrir_que_recusa(500))
    with pytest.raises(turma.TurmaIndisponivel):
        turma.buscar("FALCAO-7342-RIO")


def _abrir_sem_rede(req, timeout=None):
    raise urllib.error.URLError(OSError("Tunnel connection failed: 403 Forbidden"))


@pytest.mark.parametrize("abrir", [_abrir_sem_rede, _abrir_que_recusa(403)])
def test_pagina_inalcancavel_ensina_o_dominio_a_liberar(abrir, monkeypatch):
    # No Cowork com lista de dominios, o bloqueio aparece como falha de rede:
    # a mensagem tem de dizer QUAL endereco liberar, nao so "confira a internet".
    monkeypatch.setattr(turma.seguro, "abrir", abrir)
    with pytest.raises(turma.TurmaIndisponivel) as e:
        turma.buscar("FALCAO-7342-RIO")
    texto = str(e.value).lower()
    assert "prometheus.sebemlabs.com.br" in texto
    assert "dominios permitidos" in texto


@pytest.mark.parametrize("over", [
    {"estado": "encerrado"},
    {"client_secret": ""},
    {"client_secret": "com espaco no meio"},
    {"app_id": "abc"},
    {"app_id": ""},
    {"redirect_uri": "http://prometheus.sebemlabs.com.br/"},
    {"redirect_uri": "https://outro-site.com/"},
    {"redirect_uri": "javascript:alert(1)"},
    {"valido_ate": "logo"},
    {"valido_ate": ""},
])
def test_resposta_fora_do_contrato_nao_e_gravada(over, monkeypatch):
    monkeypatch.setattr(turma.seguro, "abrir", _abrir_que_responde(_resposta_ativa(**over)))
    with pytest.raises(turma.RespostaDaTurmaInvalida):
        turma.buscar("FALCAO-7342-RIO")


def test_resposta_grande_demais_e_recusada(monkeypatch):
    enorme = json.dumps(_resposta_ativa(lixo="x" * 20000)).encode()
    monkeypatch.setattr(turma.seguro, "abrir", _abrir_que_responde(enorme))
    with pytest.raises(turma.RespostaDaTurmaInvalida):
        turma.buscar("FALCAO-7342-RIO")


def test_resposta_que_nao_e_json_e_recusada(monkeypatch):
    monkeypatch.setattr(turma.seguro, "abrir", _abrir_que_responde(b"<html>oi</html>"))
    with pytest.raises(turma.RespostaDaTurmaInvalida):
        turma.buscar("FALCAO-7342-RIO")


def test_busca_nao_usa_urlopen_que_segue_redirecionamento():
    texto = (RAIZ / "scripts" / "turma.py").read_text(encoding="utf-8")
    assert "seguro.abrir(" in texto


# ================================================================ gravar

def test_gravar_fecha_o_arquivo_e_nao_devolve_o_segredo(pasta_limpa):
    r = turma.gravar(_resposta_ativa(), "FALCAO-7342-RIO")
    arq = pasta_limpa / "turma.json"
    salvo = json.loads(arq.read_text(encoding="utf-8"))
    assert salvo["client_secret"] == SEGREDO
    assert salvo["codigo"] == "FALCAO-7342-RIO"
    assert SEGREDO not in json.dumps(r), "o retorno vai para a tela: sem segredo"
    if os.name == "posix":
        assert stat.S_IMODE(arq.stat().st_mode) & 0o077 == 0


def test_gravar_acrescenta_turma_no_gitignore_que_ja_existe(pasta_limpa):
    """Quem veio da 1.8.6 ja tem .gitignore, gerado sem turma.json."""
    gi = pasta_limpa / ".gitignore"
    gi.write_text("credenciais.txt\ntokens.json\nminha-linha\n", encoding="utf-8")
    turma.gravar(_resposta_ativa(), "FALCAO-7342-RIO")
    linhas = gi.read_text(encoding="utf-8").splitlines()
    assert "turma.json" in linhas
    assert "minha-linha" in linhas, "nao pode apagar o que a pessoa escreveu"
    turma.gravar(_resposta_ativa(), "FALCAO-7342-RIO")
    assert gi.read_text(encoding="utf-8").splitlines().count("turma.json") == 1


def test_gravar_em_pasta_sincronizada_e_recusado_antes_de_escrever(pasta_limpa, monkeypatch):
    monkeypatch.setattr(pasta, "servico_de_sincronizacao", lambda caminho: "Dropbox")
    with pytest.raises(pasta.PastaSincronizada):
        turma.gravar(_resposta_ativa(), "FALCAO-7342-RIO")
    assert not (pasta_limpa / "turma.json").exists()


def test_turma_json_e_arquivo_sensivel():
    assert "turma.json" in pasta.ARQUIVOS_SENSIVEIS
    assert "turma.json" in pasta.GITIGNORE.splitlines()


def test_preparar_completa_o_gitignore_de_quem_ja_tinha(tmp_path):
    gi = tmp_path / ".gitignore"
    gi.write_text("credenciais.txt\nminha-linha\n", encoding="utf-8")
    pasta.preparar(tmp_path, nome="Loja do Fulano")
    linhas = gi.read_text(encoding="utf-8").splitlines()
    for nome in pasta.ARQUIVOS_SENSIVEIS:
        assert nome in linhas, "%s e sensivel mas ficou fora do .gitignore" % nome
    assert "minha-linha" in linhas


# ============================================================ entrar (comando)

def test_entrar_le_o_codigo_da_entrada_e_nao_imprime_a_chave(pasta_limpa, monkeypatch, capsys):
    monkeypatch.setattr(turma.seguro, "abrir", _abrir_que_responde(_resposta_ativa()))
    monkeypatch.setattr(sys, "stdin", io.StringIO("falcao-7342-rio\n"))
    monkeypatch.setattr(sys, "argv", ["turma.py", "entrar"])
    assert turma._main() == 0
    saida = capsys.readouterr()
    assert SEGREDO not in saida.out + saida.err
    assert "vale ate" in saida.out.lower()
    assert "autorizar.py" in saida.out
    assert (pasta_limpa / "turma.json").exists()


def test_entrar_recusa_codigo_na_linha_de_comando(pasta_limpa, monkeypatch, capsys):
    monkeypatch.setattr(turma.seguro, "abrir", lambda *a, **k: pytest.fail("foi a rede"))
    monkeypatch.setattr(sys, "argv", ["turma.py", "entrar", "FALCAO-7342-RIO"])
    assert turma._main() != 0
    assert not (pasta_limpa / "turma.json").exists()


def test_entrar_com_codigo_errado_nao_grava_e_sai_nao_zero(pasta_limpa, monkeypatch, capsys):
    monkeypatch.setattr(turma.seguro, "abrir", _abrir_que_recusa(404))
    monkeypatch.setattr(sys, "stdin", io.StringIO("FALCAO-0000-RIO\n"))
    monkeypatch.setattr(sys, "argv", ["turma.py", "entrar"])
    assert turma._main() != 0
    assert not (pasta_limpa / "turma.json").exists()


# =========================================== escolha da aplicacao (origem)

def test_aplicacao_propria_completa_vence_a_da_turma(pasta_limpa):
    _credenciais(pasta_limpa, "999", "segredo-proprio")
    _turma_gravada(pasta_limpa)
    cfg = meli.carregar_env()
    assert cfg["MELI_APP_ID"] == "999"
    assert cfg["MELI_CLIENT_SECRET"] == "segredo-proprio"
    assert cfg["MELI_REDIRECT_URI"] == URI_PROPRIA
    assert cfg["_origem"] == "propria"


def test_credenciais_vazias_usam_a_turma_inteira(pasta_limpa):
    """O credenciais.txt nasce com a URL de retorno preenchida: so a URL nao e
    aplicacao propria. E a URL usada tem de ser a da turma, nunca a do arquivo."""
    _credenciais(pasta_limpa)
    _turma_gravada(pasta_limpa)
    cfg = meli.carregar_env()
    assert cfg["MELI_APP_ID"] == "1234567890"
    assert cfg["MELI_CLIENT_SECRET"] == SEGREDO
    assert cfg["MELI_REDIRECT_URI"] == URI_TURMA
    assert cfg["_origem"] == "turma"


def test_turma_sem_credenciais_txt(pasta_limpa):
    _turma_gravada(pasta_limpa)
    assert meli.carregar_env()["_origem"] == "turma"


def test_credenciais_pela_metade_com_turma_e_erro_que_explica(pasta_limpa):
    """Nunca mistura: App ID proprio com a chave da turma nao autoriza nada e
    queima tempo da pessoa."""
    _credenciais(pasta_limpa, app_id="999")
    _turma_gravada(pasta_limpa)
    with pytest.raises(meli.CredenciaisIncompletas) as e:
        meli.carregar_env()
    texto = str(e.value)
    assert "aplicacao demo" in texto.lower() and "MELI_CLIENT_SECRET" in texto
    assert SEGREDO not in texto


def test_credenciais_pela_metade_sem_turma_e_o_erro_de_sempre(pasta_limpa):
    _credenciais(pasta_limpa, app_id="999")
    with pytest.raises(meli.CredenciaisIncompletas) as e:
        meli.carregar_env()
    assert "Faltam valores" in str(e.value)
    assert "MELI_CLIENT_SECRET" in str(e.value)


def test_ambiente_completo_vence_a_turma(pasta_limpa, monkeypatch):
    _turma_gravada(pasta_limpa)
    monkeypatch.setenv("MELI_APP_ID", "777")
    monkeypatch.setenv("MELI_CLIENT_SECRET", "segredo-do-ambiente")
    monkeypatch.setenv("MELI_REDIRECT_URI", URI_PROPRIA)
    cfg = meli.carregar_env()
    assert cfg["MELI_APP_ID"] == "777" and cfg["_origem"] == "propria"


def test_ambiente_parcial_completa_o_arquivo_como_na_186(pasta_limpa, monkeypatch):
    _credenciais(pasta_limpa, app_id="999")
    monkeypatch.setenv("MELI_CLIENT_SECRET", "segredo-do-ambiente")
    cfg = meli.carregar_env()
    assert cfg["MELI_APP_ID"] == "999"
    assert cfg["MELI_CLIENT_SECRET"] == "segredo-do-ambiente"
    assert cfg["_origem"] == "propria"


def test_turma_vencida_diz_que_acabou_e_nao_devolve_a_chave(pasta_limpa):
    _turma_gravada(pasta_limpa, valido_ate=(date.today() - timedelta(days=1)).isoformat())
    with pytest.raises(meli.TurmaEncerrada) as e:
        meli.carregar_env()
    assert isinstance(e.value, meli.CredenciaisIncompletas)
    assert "acabou" in str(e.value).lower()


def test_turma_vale_ate_o_fim_do_ultimo_dia(pasta_limpa):
    _turma_gravada(pasta_limpa, valido_ate=date.today().isoformat())
    assert meli.carregar_env()["_origem"] == "turma"


def test_turma_json_estragado_vira_diagnostico(pasta_limpa):
    (pasta_limpa / "turma.json").write_text("{nao e json", encoding="utf-8")
    with pytest.raises(meli.CredenciaisIncompletas) as e:
        meli.carregar_env()
    assert "turma" in str(e.value).lower()


# ================================== acesso amarrado ao app que o emitiu

def test_salvar_tokens_guarda_o_app_que_emitiu(pasta_limpa):
    d = meli.salvar_tokens(_par_novo(), app_id="1234567890")
    salvo = json.loads((pasta_limpa / "tokens.json").read_text(encoding="utf-8"))
    assert salvo["app_id"] == "1234567890"
    assert d["app_id"] == "1234567890"


def test_troca_do_code_grava_o_app_usado(pasta_limpa, monkeypatch):
    _turma_gravada(pasta_limpa)
    monkeypatch.setattr(meli, "post_form", lambda url, dados: _par_novo())
    meli.trocar_code_por_token("CODE", "VERIFIER")
    salvo = json.loads((pasta_limpa / "tokens.json").read_text(encoding="utf-8"))
    assert salvo["app_id"] == "1234567890"


def test_trocar_de_app_nao_manda_o_refresh(pasta_limpa, monkeypatch):
    """Quem passa da turma para o app proprio: o refresh foi emitido para o app
    da turma. Manda-lo com a chave propria queima a renovacao, e a pessoa so
    descobre horas depois."""
    _credenciais(pasta_limpa, "999", "segredo-proprio")
    _tokens(pasta_limpa, app_id="1234567890")
    monkeypatch.setattr(meli, "post_form", lambda *a, **k: pytest.fail(
        "mandou refresh de um app com a chave de outro"))
    with pytest.raises(meli.SemAutorizacao) as e:
        meli.get_access_token()
    assert "autorizar.py" in str(e.value)
    assert json.loads((pasta_limpa / "tokens.json").read_text())["refresh_token"] == "RT"


def test_par_antigo_sem_app_id_continua_renovando_no_app_proprio(pasta_limpa, monkeypatch):
    _credenciais(pasta_limpa, "999", "segredo-proprio")
    _tokens(pasta_limpa)  # pasta da 1.8.x: sem app_id
    chamadas = []

    def post(url, dados):
        chamadas.append(dados)
        return _par_novo()

    monkeypatch.setattr(meli, "post_form", post)
    assert meli.get_access_token() == "AT-novo"
    assert len(chamadas) == 1 and chamadas[0]["client_id"] == "999"
    salvo = json.loads((pasta_limpa / "tokens.json").read_text())
    assert salvo["app_id"] == "999", "depois da primeira renovacao o par fica amarrado"


def test_par_antigo_sem_app_id_nao_renova_com_a_turma(pasta_limpa, monkeypatch):
    _turma_gravada(pasta_limpa)
    _tokens(pasta_limpa)
    monkeypatch.setattr(meli, "post_form", lambda *a, **k: pytest.fail(
        "par do app proprio mandado com a chave da turma"))
    with pytest.raises(meli.SemAutorizacao):
        meli.get_access_token()


def test_mesmo_app_renova_normalmente_na_turma(pasta_limpa, monkeypatch):
    _turma_gravada(pasta_limpa)
    _tokens(pasta_limpa, app_id="1234567890")
    enviados = []
    monkeypatch.setattr(meli, "post_form",
                        lambda url, dados: enviados.append(dados) or _par_novo())
    assert meli.get_access_token() == "AT-novo"
    assert enviados[0]["client_id"] == "1234567890"
    assert enviados[0]["client_secret"] == SEGREDO


# ========================================= recusa na renovacao (modo turma)

def _recusa(status=401, codigo="invalid_client"):
    def post(url, dados):
        post.vezes += 1
        raise meli.ErroDaAPI(status, "recusado", codigo=codigo)
    post.vezes = 0
    return post


def test_recusa_com_turma_encerrada_avisa_e_nao_repete(pasta_limpa, monkeypatch):
    _turma_gravada(pasta_limpa)
    _tokens(pasta_limpa, app_id="1234567890")
    post = _recusa()
    monkeypatch.setattr(meli, "post_form", post)
    monkeypatch.setattr(turma.seguro, "abrir", _abrir_que_recusa(404))
    with pytest.raises(meli.TurmaEncerrada) as e:
        meli.get_access_token()
    assert post.vezes == 1, "repetiu o POST de renovacao"
    assert SEGREDO not in str(e.value)
    assert (pasta_limpa / "turma.json").exists(), "nao apaga nada"


def test_recusa_com_turma_encerrada_antes_do_prazo_nao_diz_que_acabou_no_futuro(pasta_limpa, monkeypatch):
    # A pagina tirou a turma do ar com a data ainda pela frente: "acabou em
    # 20/12" no dia 03/12 confunde. O aviso diz que foi encerrada e ate quando valia.
    _turma_gravada(pasta_limpa, valido_ate="2026-12-20")
    _tokens(pasta_limpa, app_id="1234567890")
    monkeypatch.setattr(turma, "_hoje", lambda: date(2026, 12, 3))
    monkeypatch.setattr(meli, "post_form", _recusa())
    monkeypatch.setattr(turma.seguro, "abrir", _abrir_que_recusa(404))
    with pytest.raises(meli.TurmaEncerrada) as e:
        meli.get_access_token()
    texto = str(e.value).lower()
    assert "acabou em" not in texto
    assert "foi encerrada" in texto and "valia ate 20/12" in texto
    assert "autorizar.py" in texto


def test_turma_vencida_segue_dizendo_que_acabou_na_data():
    e = meli.TurmaEncerrada("2026-11-30", hoje=date(2026, 12, 3))
    assert "acabou em 30/11" in str(e).lower()


def test_turma_encerrada_no_ultimo_dia_diz_que_acabou_hoje():
    e = meli.TurmaEncerrada("2026-12-03", hoje=date(2026, 12, 3))
    texto = str(e).lower()
    assert "acabou em 03/12" in texto and "antes do prazo" not in texto


def test_turma_encerrada_com_data_estranha_nao_quebra():
    e = meli.TurmaEncerrada("nao-e-data", hoje=date(2026, 12, 3))
    assert "autorizar.py" in str(e)


def test_recusa_com_chave_nova_guarda_a_chave_e_nao_repete(pasta_limpa, monkeypatch):
    _turma_gravada(pasta_limpa)
    _tokens(pasta_limpa, app_id="1234567890")
    post = _recusa()
    monkeypatch.setattr(meli, "post_form", post)
    monkeypatch.setattr(turma.seguro, "abrir",
                        _abrir_que_responde(_resposta_ativa(client_secret=SEGREDO_NOVO)))
    with pytest.raises(meli.SemAutorizacao) as e:
        meli.get_access_token()
    assert post.vezes == 1, "tentou de novo com a chave nova: proibido sem prova"
    texto = str(e.value)
    assert SEGREDO_NOVO not in texto and SEGREDO not in texto
    assert "autorizar.py" in texto
    salvo = json.loads((pasta_limpa / "turma.json").read_text(encoding="utf-8"))
    assert salvo["client_secret"] == SEGREDO_NOVO


def test_recusa_com_a_mesma_chave_devolve_o_erro_original(pasta_limpa, monkeypatch):
    _turma_gravada(pasta_limpa)
    _tokens(pasta_limpa, app_id="1234567890")
    post = _recusa(400, "invalid_grant")
    monkeypatch.setattr(meli, "post_form", post)
    monkeypatch.setattr(turma.seguro, "abrir", _abrir_que_responde(_resposta_ativa()))
    with pytest.raises(meli.ErroDaAPI) as e:
        meli.get_access_token()
    assert e.value.codigo == "invalid_grant"
    assert post.vezes == 1


def test_recusa_sem_conseguir_rebuscar_devolve_o_erro_original(pasta_limpa, monkeypatch):
    _turma_gravada(pasta_limpa)
    _tokens(pasta_limpa, app_id="1234567890")
    post = _recusa()
    monkeypatch.setattr(meli, "post_form", post)

    def sem_rede(req, timeout=30):
        raise urllib.error.URLError("sem rede")

    monkeypatch.setattr(turma.seguro, "abrir", sem_rede)
    with pytest.raises(meli.ErroDaAPI):
        meli.get_access_token()
    assert post.vezes == 1


def test_recusa_no_app_proprio_nao_procura_a_turma(pasta_limpa, monkeypatch):
    _credenciais(pasta_limpa, "999", "segredo-proprio")
    _tokens(pasta_limpa, app_id="999")
    monkeypatch.setattr(meli, "post_form", _recusa())
    monkeypatch.setattr(turma.seguro, "abrir", lambda *a, **k: pytest.fail(
        "app proprio nao tem nada a ver com a pagina da turma"))
    with pytest.raises(meli.ErroDaAPI):
        meli.get_access_token()


# ======================================= resultado ambiguo fica registrado

@pytest.mark.parametrize("falha", [
    meli.ErroDaAPI(503, "servidor fora"),
    urllib.error.URLError("caiu a rede"),
])
def test_renovacao_sem_resposta_marca_a_credencial_como_incerta(pasta_limpa, monkeypatch, falha):
    """Sem resposta, nao da para saber se o Mercado Livre consumiu o refresh.
    Nao se repete (uso unico); registra-se para o check dizer a verdade."""
    _credenciais(pasta_limpa, "999", "segredo-proprio")
    _tokens(pasta_limpa, app_id="999")

    def post(url, dados):
        raise falha

    monkeypatch.setattr(meli, "post_form", post)
    with pytest.raises(type(falha)):
        meli.get_access_token()
    salvo = json.loads((pasta_limpa / "tokens.json").read_text(encoding="utf-8"))
    assert salvo.get("renovacao_incerta")
    assert salvo["refresh_token"] == "RT", "nao pode apagar o refresh"


def test_conectar_de_novo_limpa_a_marca_de_incerta(pasta_limpa):
    _tokens(pasta_limpa, app_id="999", renovacao_incerta="2026-12-01 10:00:00")
    meli.salvar_tokens(_par_novo(), app_id="999")
    salvo = json.loads((pasta_limpa / "tokens.json").read_text(encoding="utf-8"))
    assert "renovacao_incerta" not in salvo


# ===================== revisao Cypher (Codex, 01/12): incerto nao repete

def _salvo(pasta_):
    return json.loads((pasta_ / "tokens.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("forcar", [False, True])
def test_credencial_incerta_nao_manda_novo_post(pasta_limpa, monkeypatch, forcar):
    """Se o Mercado Livre consumiu o refresh na tentativa sem resposta, mandar
    de novo e mandar um token gasto. Com a marca, so conectando de novo."""
    _credenciais(pasta_limpa, "999", "segredo-proprio")
    _tokens(pasta_limpa, app_id="999", renovacao_incerta="2026-12-01 10:00:00")
    monkeypatch.setattr(meli, "post_form", lambda *a, **k: pytest.fail(
        "mandou refresh com a credencial incerta"))
    with pytest.raises(meli.SemAutorizacao) as e:
        meli.get_access_token(forcar=forcar)
    assert "autorizar.py" in str(e.value)


def test_marca_de_incerta_vem_antes_do_post(pasta_limpa, monkeypatch):
    """Claim antes do POST: se o processo morrer no meio, a marca ja esta la."""
    _credenciais(pasta_limpa, "999", "segredo-proprio")
    _tokens(pasta_limpa, app_id="999")
    visto = {}

    def post(url, dados):
        visto["marca"] = _salvo(pasta_limpa).get("renovacao_incerta")
        return _par_novo()

    monkeypatch.setattr(meli, "post_form", post)
    meli.get_access_token()
    assert visto["marca"], "o POST saiu sem a marca gravada antes"
    assert "renovacao_incerta" not in _salvo(pasta_limpa)


def test_sem_gravar_a_marca_nao_manda_post(pasta_limpa, monkeypatch):
    _credenciais(pasta_limpa, "999", "segredo-proprio")
    _tokens(pasta_limpa, app_id="999")

    def falha(*a, **k):
        raise OSError("disco cheio")

    monkeypatch.setattr(seguro, "gravar_insistindo", falha)
    monkeypatch.setattr(meli, "post_form", lambda *a, **k: pytest.fail(
        "mandou o refresh sem conseguir marcar"))
    with pytest.raises(meli.SemAutorizacao):
        meli.get_access_token()


def test_resposta_200_invalida_deixa_a_marca(pasta_limpa, monkeypatch):
    _credenciais(pasta_limpa, "999", "segredo-proprio")
    _tokens(pasta_limpa, app_id="999")
    monkeypatch.setattr(meli, "post_form", lambda url, dados: {"access_token": ""})
    with pytest.raises(Exception):
        meli.get_access_token()
    assert _salvo(pasta_limpa).get("renovacao_incerta")
    assert _salvo(pasta_limpa)["refresh_token"] == "RT"


def test_falha_ao_gravar_o_par_novo_deixa_a_marca(pasta_limpa, monkeypatch):
    _credenciais(pasta_limpa, "999", "segredo-proprio")
    _tokens(pasta_limpa, app_id="999")
    original = seguro.gravar_insistindo
    chamadas = {"n": 0}

    def grava(destino, conteudo, *a, **k):
        chamadas["n"] += 1
        if chamadas["n"] > 1:
            raise OSError("pasta sumiu")
        return original(destino, conteudo, *a, **k)

    monkeypatch.setattr(seguro, "gravar_insistindo", grava)
    monkeypatch.setattr(meli, "post_form", lambda url, dados: _par_novo())
    with pytest.raises(OSError):
        meli.get_access_token()
    assert _salvo(pasta_limpa).get("renovacao_incerta")


def test_recusa_definitiva_da_turma_desmarca_para_a_chave_nova(pasta_limpa, monkeypatch):
    """Recusa com resposta = o refresh nao foi aceito: tira a marca, senao o
    'renovar de novo' depois da troca de chave ficaria bloqueado."""
    _credenciais(pasta_limpa)
    _turma_gravada(pasta_limpa)
    _tokens(pasta_limpa, app_id="1234567890")
    monkeypatch.setattr(meli, "post_form", _recusa(401, "invalid_client"))
    monkeypatch.setattr(turma, "rebuscar", lambda *a, **k: turma.validar(
        _resposta_ativa(client_secret=SEGREDO_NOVO)))
    with pytest.raises(meli.SemAutorizacao):
        meli.get_access_token()
    assert "renovacao_incerta" not in _salvo(pasta_limpa)


# ================ trava da turma conferida DEPOIS de entrar no trecho

def test_turma_sem_trava_real_nao_renova(pasta_limpa, monkeypatch):
    """A origem e lida para escolher a trava e de novo dentro dela. Se virou
    turma no meio e a trava escolhida nao era real, PARA antes do POST."""
    import contextlib
    _credenciais(pasta_limpa)
    _turma_gravada(pasta_limpa)
    _tokens(pasta_limpa, app_id="1234567890")
    monkeypatch.setattr(meli, "trava_da_conexao", lambda: contextlib.nullcontext())
    monkeypatch.setattr(meli, "post_form", lambda *a, **k: pytest.fail(
        "renovou a turma sem trava real"))
    with pytest.raises(seguro.TravaIndisponivel):
        meli.get_access_token()


def test_turma_sem_trava_real_nao_troca_o_code(pasta_limpa, monkeypatch):
    import contextlib
    _credenciais(pasta_limpa)
    _turma_gravada(pasta_limpa)
    autorizar.gerar_url()
    state = json.loads((pasta_limpa / ".oauth_state").read_text())["state"]
    (pasta_limpa / "RETORNO.txt").write_text(
        "%s?code=CODE-1&state=%s" % (URI_TURMA, state), encoding="utf-8")
    monkeypatch.setattr(meli, "trava_da_conexao", lambda: contextlib.nullcontext())
    monkeypatch.setattr(meli, "post_form", lambda *a, **k: pytest.fail(
        "trocou o code da turma sem trava real"))
    with pytest.raises(seguro.TravaIndisponivel):
        autorizar.concluir("RETORNO.txt")


# ========================= sessao do OAuth nasce fechada, nao fecha depois

def test_sessao_do_oauth_e_gravada_protegida(pasta_limpa, monkeypatch):
    gravados = []
    original = seguro.gravar_protegido

    def espia(destino, conteudo):
        gravados.append(Path(destino).name)
        return original(destino, conteudo)

    monkeypatch.setattr(seguro, "gravar_protegido", espia)
    _credenciais(pasta_limpa, "999", "segredo-proprio")
    autorizar.gerar_url()
    assert ".oauth_state" in gravados


def test_recusa_definitiva_nao_marca_incerta(pasta_limpa, monkeypatch):
    _credenciais(pasta_limpa, "999", "segredo-proprio")
    _tokens(pasta_limpa, app_id="999")
    monkeypatch.setattr(meli, "post_form", _recusa(400, "invalid_grant"))
    with pytest.raises(meli.ErroDaAPI):
        meli.get_access_token()
    salvo = json.loads((pasta_limpa / "tokens.json").read_text(encoding="utf-8"))
    assert "renovacao_incerta" not in salvo


# ============================== erro estruturado sem corpo nem segredo

def test_post_form_guarda_o_codigo_do_erro_sem_o_corpo(monkeypatch):
    corpo = json.dumps({"error": "invalid_client",
                        "message": "client_secret %s nao confere" % SEGREDO}).encode()

    def abrir(req, timeout=30):
        raise urllib.error.HTTPError(req.full_url, 401, "x", {}, io.BytesIO(corpo))

    monkeypatch.setattr(meli.seguro, "abrir", abrir)
    with pytest.raises(meli.ErroDaAPI) as e:
        meli.post_form(meli.API + "/oauth/token", {"client_secret": SEGREDO})
    assert e.value.status == 401
    assert e.value.codigo == "invalid_client"
    assert SEGREDO not in str(e.value)


def test_post_form_ignora_codigo_fora_da_lista(monkeypatch):
    corpo = json.dumps({"error": "qualquer coisa %s" % SEGREDO}).encode()

    def abrir(req, timeout=30):
        raise urllib.error.HTTPError(req.full_url, 400, "x", {}, io.BytesIO(corpo))

    monkeypatch.setattr(meli.seguro, "abrir", abrir)
    with pytest.raises(meli.ErroDaAPI) as e:
        meli.post_form(meli.API + "/oauth/token", {})
    assert e.value.codigo is None


# ============================== trava: no modo turma, sem trava PARA

def _sem_suporte_a_trava(monkeypatch):
    import errno

    def nao_suportado(fd):
        raise OSError(errno.ENOTSUP, "Operation not supported")

    monkeypatch.setattr(seguro, "_tentar_travar", nao_suportado)


def test_trava_exigida_falha_fechada_quando_o_sistema_nao_trava(tmp_path, monkeypatch):
    _sem_suporte_a_trava(monkeypatch)
    with pytest.raises(seguro.TravaIndisponivel):
        with seguro.trava_exigida(tmp_path / "tokens.json"):
            pytest.fail("entrou sem trava")


def test_trava_exigida_falha_fechada_quando_nao_cria_o_arquivo(tmp_path, monkeypatch):
    real_open = os.open

    def abre_menos_a_trava(caminho, *a, **k):
        if str(caminho).endswith(".trava"):
            raise PermissionError(13, "negado")
        return real_open(caminho, *a, **k)

    monkeypatch.setattr(seguro.os, "open", abre_menos_a_trava)
    with pytest.raises(seguro.TravaIndisponivel):
        with seguro.trava_exigida(tmp_path / "tokens.json"):
            pytest.fail("entrou sem trava")


def test_modo_turma_sem_trava_nao_renova(pasta_limpa, monkeypatch):
    _sem_suporte_a_trava(monkeypatch)
    _turma_gravada(pasta_limpa)
    _tokens(pasta_limpa, app_id="1234567890")
    monkeypatch.setattr(meli, "post_form", lambda *a, **k: pytest.fail("renovou sem trava"))
    with pytest.raises(seguro.TravaIndisponivel) as e:
        meli.get_access_token()
    assert "pasta" in str(e.value).lower()


def test_app_proprio_sem_trava_continua_como_na_186(pasta_limpa, monkeypatch, capsys):
    _sem_suporte_a_trava(monkeypatch)
    _credenciais(pasta_limpa, "999", "segredo-proprio")
    _tokens(pasta_limpa, app_id="999")
    monkeypatch.setattr(meli, "post_form", lambda url, dados: _par_novo())
    assert meli.get_access_token() == "AT-novo"
    assert "trava" in capsys.readouterr().err.lower()


def test_renovar_sem_trava_na_turma_sai_nao_zero_sem_traceback(pasta_limpa, monkeypatch, capsys):
    _sem_suporte_a_trava(monkeypatch)
    _turma_gravada(pasta_limpa)
    _tokens(pasta_limpa, app_id="1234567890", vencido=False)
    monkeypatch.setattr(sys, "argv", ["meli.py", "renovar"])
    assert meli._main() != 0


# ==================================================================== check

def test_check_na_turma_mostra_a_origem_e_a_validade_sem_a_chave(pasta_limpa, monkeypatch, capsys):
    _credenciais(pasta_limpa)  # como o pasta.py deixa: so a URL preenchida
    _turma_gravada(pasta_limpa, valido_ate="2026-12-20")
    monkeypatch.setattr(turma, "_hoje", lambda: date(2026, 12, 3))
    monkeypatch.setattr(sys, "argv", ["meli.py", "check"])
    assert meli._main() == 0
    saida = capsys.readouterr().out
    assert "demo da imersao" in saida and "20/12" in saida
    assert SEGREDO not in saida


def test_check_na_turma_lembra_como_trocar_pela_aplicacao_propria(pasta_limpa, monkeypatch, capsys):
    _credenciais(pasta_limpa)
    _turma_gravada(pasta_limpa, valido_ate="2026-12-20")
    monkeypatch.setattr(turma, "_hoje", lambda: date(2026, 12, 3))
    monkeypatch.setattr(sys, "argv", ["meli.py", "check"])
    assert meli._main() == 0
    saida = capsys.readouterr().out
    assert "minha aplicacao saiu" in saida.lower()
    assert SEGREDO not in saida


def test_check_no_app_proprio_diz_propria(pasta_limpa, monkeypatch, capsys):
    _credenciais(pasta_limpa, "999", "segredo-proprio")
    monkeypatch.setattr(sys, "argv", ["meli.py", "check"])
    assert meli._main() == 0
    saida = capsys.readouterr().out
    assert "propria" in saida
    assert "segredo-proprio" not in saida


def test_check_com_turma_vencida_avisa_e_sai_nao_zero(pasta_limpa, monkeypatch, capsys):
    _turma_gravada(pasta_limpa, valido_ate="2026-11-30")
    monkeypatch.setattr(turma, "_hoje", lambda: date(2026, 12, 3))
    monkeypatch.setattr(sys, "argv", ["meli.py", "check"])
    assert meli._main() != 0
    saida = capsys.readouterr().out
    assert "acabou" in saida.lower() and "30/11" in saida
    assert SEGREDO not in saida


def test_check_mostra_renovacao_incerta(pasta_limpa, monkeypatch, capsys):
    _credenciais(pasta_limpa, "999", "segredo-proprio")
    _tokens(pasta_limpa, vencido=False, app_id="999",
            renovacao_incerta="2026-12-01 10:00:00")
    monkeypatch.setattr(sys, "argv", ["meli.py", "check"])
    meli._main()
    assert "nao confirmou" in capsys.readouterr().out.lower()


# ================================================ autorizacao amarrada

def test_link_da_turma_usa_o_app_e_o_retorno_da_turma(pasta_limpa):
    _credenciais(pasta_limpa)
    _turma_gravada(pasta_limpa)
    arq = autorizar.gerar_url()
    texto = arq.read_text(encoding="utf-8")
    url = next(l for l in texto.splitlines() if l.startswith("https://auth."))
    q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    assert q["client_id"] == ["1234567890"]
    assert q["redirect_uri"] == [URI_TURMA]
    assert SEGREDO not in texto
    assert "nao existe" not in texto.lower(), "a pagina da turma existe"
    sessao = json.loads((pasta_limpa / ".oauth_state").read_text(encoding="utf-8"))
    assert sessao["app_id"] == "1234567890"
    assert sessao["redirect_uri"] == URI_TURMA


def test_link_do_app_proprio_continua_explicando_o_erro_esperado(pasta_limpa):
    _credenciais(pasta_limpa, "999", "segredo-proprio")
    texto = autorizar.gerar_url().read_text(encoding="utf-8")
    assert "nao existe de proposito" in texto


def _retorno(pasta_, state):
    (pasta_ / "RETORNO.txt").write_text(
        "%s?code=CODE-1&state=%s" % (URI_TURMA, state), encoding="utf-8")


def test_concluir_recusa_se_o_app_mudou_depois_do_link(pasta_limpa, monkeypatch):
    _credenciais(pasta_limpa)
    _turma_gravada(pasta_limpa)
    autorizar.gerar_url()
    state = json.loads((pasta_limpa / ".oauth_state").read_text())["state"]
    _retorno(pasta_limpa, state)
    _credenciais(pasta_limpa, "999", "segredo-proprio")  # trocou no meio
    monkeypatch.setattr(meli, "post_form", lambda *a, **k: pytest.fail(
        "trocou o code com um app diferente do que gerou o link"))
    with pytest.raises(autorizar.RetornoInvalido) as e:
        autorizar.concluir("RETORNO.txt")
    assert "autorizar.py" in str(e.value)


def test_concluir_troca_dentro_da_trava_e_grava_o_app(pasta_limpa, monkeypatch):
    _credenciais(pasta_limpa)
    _turma_gravada(pasta_limpa)
    autorizar.gerar_url()
    state = json.loads((pasta_limpa / ".oauth_state").read_text())["state"]
    _retorno(pasta_limpa, state)
    dentro = {}

    def post(url, dados):
        dentro["travado"] = seguro.trava_em_uso(pasta_limpa / "tokens.json")
        dentro["client_id"] = dados["client_id"]
        dentro["redirect_uri"] = dados["redirect_uri"]
        return _par_novo()

    monkeypatch.setattr(meli, "post_form", post)
    t, _ = autorizar.concluir("RETORNO.txt")
    assert dentro == {"travado": True, "client_id": "1234567890",
                      "redirect_uri": URI_TURMA}
    salvo = json.loads((pasta_limpa / "tokens.json").read_text(encoding="utf-8"))
    assert salvo["app_id"] == "1234567890"


def test_concluir_com_sessao_antiga_sem_app_continua_funcionando(pasta_limpa, monkeypatch):
    """.oauth_state gerado pela 1.8.6 nao tem app_id: segue como antes."""
    _credenciais(pasta_limpa, "999", "segredo-proprio")
    (pasta_limpa / ".oauth_state").write_text(
        json.dumps({"state": "S1", "code_verifier": "V1"}), encoding="utf-8")
    (pasta_limpa / "RETORNO.txt").write_text(
        "%s?code=CODE-1&state=S1" % URI_PROPRIA, encoding="utf-8")
    monkeypatch.setattr(meli, "post_form", lambda url, dados: _par_novo())
    t, _ = autorizar.concluir("RETORNO.txt")
    assert t["app_id"] == "999"


# ============================== revisao Cypher, rodada 2 (Codex, 01/12)

@pytest.mark.parametrize("status", [408, 409, 429])
def test_resposta_ambigua_mantem_a_marca(pasta_limpa, monkeypatch, status):
    """So recusa comprovada (400/401/403 do /oauth/token) tira a marca."""
    _credenciais(pasta_limpa, "999", "segredo-proprio")
    _tokens(pasta_limpa, app_id="999")
    monkeypatch.setattr(meli, "post_form", _recusa(status, None))
    with pytest.raises(meli.ErroDaAPI):
        meli.get_access_token()
    assert _salvo(pasta_limpa).get("renovacao_incerta")


@pytest.mark.parametrize("status", [400, 401, 403])
def test_recusa_comprovada_tira_a_marca(pasta_limpa, monkeypatch, status):
    _credenciais(pasta_limpa, "999", "segredo-proprio")
    _tokens(pasta_limpa, app_id="999")
    monkeypatch.setattr(meli, "post_form", _recusa(status, "invalid_grant"))
    with pytest.raises(meli.ErroDaAPI):
        meli.get_access_token()
    assert "renovacao_incerta" not in _salvo(pasta_limpa)


def test_chave_nova_da_turma_pede_para_conectar_de_novo(pasta_limpa, monkeypatch):
    """Uma decisao so: sem segunda tentativa, nem automatica nem sugerida."""
    _credenciais(pasta_limpa)
    _turma_gravada(pasta_limpa)
    _tokens(pasta_limpa, app_id="1234567890")
    monkeypatch.setattr(meli, "post_form", _recusa(401, "invalid_client"))
    monkeypatch.setattr(turma, "rebuscar", lambda *a, **k: turma.validar(
        _resposta_ativa(client_secret=SEGREDO_NOVO)))
    with pytest.raises(meli.SemAutorizacao) as e:
        meli.get_access_token()
    assert "autorizar.py" in str(e.value)
    assert "renovar" not in str(e.value)


def test_gravacao_protegida_sincroniza_a_pasta(tmp_path, monkeypatch):
    """Sem sincronizar a pasta depois do replace, uma queda de energia pode
    trazer de volta o tokens.json antigo, sem a marca de incerta."""
    vistos = []
    monkeypatch.setattr(seguro, "_sincronizar_pasta", lambda p, *a, **k: vistos.append(Path(p)) or True)
    seguro.gravar_protegido(tmp_path / "tokens.json", "{}")
    assert vistos == [tmp_path]


def test_trava_nao_deixa_outra_thread_entrar(tmp_path):
    """Reentrada e so da thread dona; outra thread do mesmo processo espera."""
    import threading
    arq = tmp_path / "tokens.json"
    dentro = threading.Event()
    sair = threading.Event()
    resultado = {}

    def dona():
        with seguro.trava_exigida(arq):
            dentro.set()
            sair.wait(5)

    t = threading.Thread(target=dona)
    t.start()
    assert dentro.wait(5)
    try:
        resultado["em_uso_aqui"] = seguro.trava_em_uso(arq)
        with pytest.raises(seguro.TravaOcupada):
            with seguro.trava_exigida(arq, timeout=0.3):
                pass
    finally:
        sair.set()
        t.join(5)
    assert resultado["em_uso_aqui"] is False
    with seguro.trava_exigida(arq, timeout=1):
        assert seguro.trava_em_uso(arq)


# ============================== revisao Cypher, rodada 3 (Codex, 01/12)

def _pasta_sem_fsync(monkeypatch):
    def falha(pasta, exigir=False):
        if exigir:
            raise OSError("fsync da pasta recusado")
        return False
    monkeypatch.setattr(seguro, "_sincronizar_pasta", falha)


def test_turma_sem_confirmar_a_marca_no_disco_nao_renova(pasta_limpa, monkeypatch):
    _credenciais(pasta_limpa)
    _turma_gravada(pasta_limpa)
    _tokens(pasta_limpa, app_id="1234567890")
    _pasta_sem_fsync(monkeypatch)
    monkeypatch.setattr(meli, "post_form", lambda *a, **k: pytest.fail(
        "renovou a turma sem a marca confirmada no disco"))
    with pytest.raises(meli.SemAutorizacao):
        meli.get_access_token()


def test_app_proprio_sem_fsync_de_pasta_segue_como_antes(pasta_limpa, monkeypatch):
    _credenciais(pasta_limpa, "999", "segredo-proprio")
    _tokens(pasta_limpa, app_id="999")
    _pasta_sem_fsync(monkeypatch)
    monkeypatch.setattr(meli, "post_form", lambda url, dados: _par_novo())
    assert meli.get_access_token() == "AT-novo"


def test_no_windows_a_troca_e_gravada_direto_no_disco(tmp_path, monkeypatch):
    vistos = []

    def mover(origem, destino):
        vistos.append(Path(destino).name)
        os.replace(origem, destino)

    monkeypatch.setattr(seguro, "_WINDOWS", True)
    monkeypatch.setattr(seguro, "_mover_windows", mover)
    seguro.gravar_protegido(tmp_path / "tokens.json", "{}", duravel=True)
    assert vistos == ["tokens.json"]
    assert seguro.MOVER_SUBSTITUINDO_DIRETO_NO_DISCO == 0x1 | 0x8
