import pytest

from fluxo_carteira.mcp_b3 import ErroMCP, RespostaMCP
from fluxo_carteira.setores import SetorDoAtivo, buscar_setores, fixture_de


class SessaoFalsa:
    def __init__(self, respostas: dict):
        self.respostas = respostas
        self.chamadas: list[tuple[str, dict]] = []

    async def chamar(self, ferramenta: str, argumentos: dict | None = None):
        self.chamadas.append((ferramenta, argumentos))
        resposta = self.respostas[argumentos["ticker"]]
        if isinstance(resposta, Exception):
            raise resposta
        return resposta


def _perfil(setor, subsetor, avisos=()):
    return RespostaMCP({"setor": setor, "subsetor": subsetor}, list(avisos))


@pytest.mark.asyncio
async def test_le_setor_e_subsetor_de_get_company_profile():
    sessao = SessaoFalsa({"VALE3": _perfil("Materiais Básicos", "Mineração"), "ITUB4": _perfil("Financeiro", "Bancos")})
    setores = await buscar_setores(sessao, ["VALE3", "ITUB4"])
    assert setores["VALE3"] == SetorDoAtivo("VALE3", "Materiais Básicos", "Mineração", [])
    assert setores["ITUB4"].setor == "Financeiro"
    assert [c[0] for c in sessao.chamadas] == ["get_company_profile", "get_company_profile"]


@pytest.mark.asyncio
async def test_texto_vazio_vira_none_e_avisos_seguem_para_o_ativo():
    aviso = "Fonte parcial: Brapi (timeout)."
    sessao = SessaoFalsa({"TOTS3": _perfil("", None, [aviso])})
    resultado = (await buscar_setores(sessao, ["TOTS3"]))["TOTS3"]
    assert resultado.setor is None
    assert resultado.subsetor is None
    assert resultado.avisos == [aviso]


@pytest.mark.asyncio
async def test_ticker_recusado_ou_lento_nao_derruba_a_busca():
    recusa = ErroMCP("Ticker XXXX3 não encontrado.", retryable=False, ticker_nao_encontrado=True, ferramenta="get_company_profile")
    sessao = SessaoFalsa({"XXXX3": recusa, "LENT3": TimeoutError(), "VALE3": _perfil("Materiais Básicos", "Mineração")})
    setores = await buscar_setores(sessao, ["XXXX3", "LENT3", "VALE3"])
    assert setores["XXXX3"].setor is None
    assert "XXXX3" in setores["XXXX3"].avisos[0]
    assert "não encontrado" in setores["XXXX3"].avisos[0]
    assert setores["LENT3"].setor is None
    assert "LENT3" in setores["LENT3"].avisos[0]
    assert setores["VALE3"].setor == "Materiais Básicos"


def test_fixture_traz_um_registro_por_ticker():
    setores = {"VALE3": SetorDoAtivo("VALE3", "Materiais Básicos", "Mineração", [])}
    fixture = fixture_de(setores, "2026-12-08")
    assert fixture["gerado_em"] == "2026-12-08"
    assert fixture["setores"] == {"VALE3": {"setor": "Materiais Básicos", "subsetor": "Mineração"}}


def test_fixture_recusa_ativo_sem_setor_ou_subsetor_citando_o_ticker():
    setores = {
        "VALE3": SetorDoAtivo("VALE3", "Materiais Básicos", "Mineração", []),
        "TOTS3": SetorDoAtivo("TOTS3", None, "Software", []),
        "ABEV3": SetorDoAtivo("ABEV3", "Consumo", None, []),
    }
    with pytest.raises(ValueError, match="TOTS3") as erro:
        fixture_de(setores, "2026-12-08")
    assert "ABEV3" in str(erro.value)
    assert "VALE3" not in str(erro.value)
