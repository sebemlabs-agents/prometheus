"""O guia ensina o n8n na aplicacao demo pela pagina /n8n [LST-18163].

Antes, ao ouvir "me ajuda a conectar com o n8n" com a pasta na aplicacao demo,
o Claude respondia que "nao da" porque a chave nao pode sair da pasta. O Marvin
decidiu o contrario: a chave vai da pagina prometheus.sebemlabs.com.br/n8n
direto para o n8n, nunca pelo chat.

Estes testes leem o texto que o Claude segue e protegem:
- o pedido de n8n chega a secao certa (gatilho na descricao e linha na tabela);
- a secao aponta para /n8n e traz os campos que o aluno mais erra;
- as regras de seguranca e de prazo estao escritas;
- nenhum trecho do pacote volta a dizer que o n8n "nao da" na demo.

Rodar:  python3 -m pytest tests -q        (na raiz do repositorio)
"""
import re
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
SKILL = RAIZ / "skills" / "prometheus-conectar-meli" / "SKILL.md"
APP_DA_TURMA = RAIZ / "skills" / "prometheus-conectar-meli" / "references" / "app-da-turma.md"
TITULO = "## Ligar o n8n na aplicação demo"


def _secao_n8n():
    texto = APP_DA_TURMA.read_text(encoding="utf-8")
    assert TITULO in texto, "app-da-turma.md perdeu a secao do n8n"
    resto = texto.split(TITULO, 1)[1]
    return resto.split("\n## ", 1)[0]


def _simples(texto):
    """Minusculas e sem a marcacao de negrito, para comparar frases."""
    return re.sub(r"\s+", " ", texto.replace("**", "").replace("`", "")).lower()


def test_descricao_da_skill_dispara_com_n8n():
    cabecalho = SKILL.read_text(encoding="utf-8").split("---", 2)[1]
    assert "n8n" in cabecalho, "a skill nao e chamada quando o aluno fala em n8n"


def test_tabela_do_dia_a_dia_leva_o_n8n_para_a_secao_da_demo():
    linhas = [l for l in SKILL.read_text(encoding="utf-8").splitlines()
              if l.startswith("|") and "n8n" in l]
    assert linhas, "nenhuma linha da tabela fala em n8n"
    linha = linhas[0]
    assert "app-da-turma.md" in linha
    assert "Ligar o n8n na aplicação demo" in linha
    assert "prometheus.sebemlabs.com.br/n8n" in linha
    assert "aplicação própria" in linha, "a linha precisa dizer que com a propria nao vale"


def test_secao_aponta_para_a_pagina_n8n():
    secao = _secao_n8n()
    assert "https://prometheus.sebemlabs.com.br/n8n" in secao
    assert "Mostrar os campos" in secao


def test_secao_traz_os_campos_que_o_aluno_mais_erra():
    simples = _simples(_secao_n8n())
    for campo in ("OAuth2 API", "PKCE", "Authorization URL", "Access Token URL",
                  "Client ID", "Client Secret", "Scope",
                  "Auth URI Query Parameters", "Body", "Header",
                  "https://oauth.n8n.cloud/oauth2/callback",
                  "Account connected", "Limpar desta tela"):
        assert campo.lower() in simples, f"secao do n8n sem: {campo}"
    assert "troque para body" in simples
    assert "n8n na nuvem" in simples
    assert "não está cadastrado na aplicação demo" in simples, "falta o aviso do self-hosted"


def test_secao_diz_as_regras_de_seguranca_e_prazo():
    simples = _simples(_secao_n8n())
    regras = {
        "segredo fora do chat": "a chave nunca entra no chat",
        "sem copia nova": "não grava a chave em nenhum outro arquivo",
        "colou no chat": "sem reenviar a chave",
        "claude nao preenche": "o mcp do n8n não cria credencial",
        "mesma conta": "é a mesma conta da pasta",
        "uma conta por pessoa": "uma conta por pessoa",
        "historico com dados pessoais": "o histórico do n8n guarda dados pessoais",
        "fim da demo": "15/12",
        "colisao em teste": "ainda está em teste",
        "sem prometer": "não prometa",
        "nao ler turma.json": "você não abre esse arquivo",
    }
    faltam = [nome for nome, frase in regras.items() if frase not in simples]
    assert not faltam, f"secao do n8n sem as regras: {faltam}"


def test_aplicacao_propria_erro_ou_duvida_nao_vao_para_a_pagina():
    simples = _simples(_secao_n8n())
    assert "confira antes de falar da página" in simples
    for caso in ("aplicacao propria", "der erro", "não deixar claro qual aplicação"):
        assert caso in simples, f"falta o caso: {caso}"
    assert "este caminho não vale" in simples
    assert "não peça chave, acesso nem código de autorização" in simples


def test_aviso_do_topo_so_vale_com_a_pasta_na_demo():
    topo = _simples(APP_DA_TURMA.read_text(encoding="utf-8").split("## ", 1)[0])
    assert "e a pasta está na aplicação demo" in topo


PROIBIDAS = ("não dá", "nao da", "não pode sair da pasta", "não é possível",
             "impossível", "não tem como", "não consigo ligar o n8n")


def _paragrafos_que_negam_o_n8n(texto):
    """Paragrafos (separados por linha em branco) que falam de n8n e dizem que nao da."""
    achados = []
    for paragrafo in re.split(r"\n\s*\n", texto):
        simples = _simples(paragrafo)
        if "n8n" in simples and any(f in simples for f in PROIBIDAS):
            achados.append(paragrafo.strip()[:120])
    return achados


@pytest.mark.parametrize("mutante", [
    "Para conectar o n8n na demo,\nnão dá: a chave não pode sair da pasta.",
    "Não dá para colocar essa conexão como credencial no n8n.",
    "O acesso não pode sair da pasta,\nentão o n8n fica para a aplicação própria.",
    "Ligar o n8n na demo é impossível.",
])
def test_detector_pega_o_texto_antigo_mesmo_quebrado_em_linhas(mutante):
    assert _paragrafos_que_negam_o_n8n(mutante), "o detector deixou passar o 'não dá'"


def test_nenhum_paragrafo_do_pacote_diz_que_o_n8n_nao_da():
    for arquivo in sorted((RAIZ / "skills").rglob("*.md")):
        achados = _paragrafos_que_negam_o_n8n(arquivo.read_text(encoding="utf-8"))
        assert not achados, f"{arquivo.relative_to(RAIZ)} volta a negar o n8n: {achados}"


def test_aviso_logo_no_topo_desfaz_a_leitura_errada():
    """O Claude tirou o 'nao da' da frase sobre a chave no topo do arquivo."""
    topo = APP_DA_TURMA.read_text(encoding="utf-8").split("## ", 1)[0]
    simples = _simples(topo)
    assert "o n8n também liga na aplicação demo" in simples
    assert "ligar o n8n na aplicação demo" in simples
