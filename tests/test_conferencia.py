import urllib.error

from fluxo_carteira import __main__ as conferencia


class RespostaFalsa:
    def __init__(self, status: int):
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


def test_gateway_responde_monta_o_endereco_de_liveliness(monkeypatch):
    chamadas = []

    def urlopen_falso(endereco, timeout):
        chamadas.append((endereco, timeout))
        return RespostaFalsa(200)

    monkeypatch.setattr(conferencia.urllib.request, "urlopen", urlopen_falso)

    assert conferencia.gateway_responde("http://litellm:4000/") == (True, "HTTP 200")
    assert chamadas == [("http://litellm:4000/health/liveliness", conferencia.TEMPO_LIMITE_S)]


def test_gateway_fora_do_ar_devolve_so_o_tipo_do_erro(monkeypatch):
    def urlopen_falso(endereco, timeout):
        raise urllib.error.URLError("conexão recusada em http://usuario:senha@litellm:4000")

    monkeypatch.setattr(conferencia.urllib.request, "urlopen", urlopen_falso)

    assert conferencia.gateway_responde("http://litellm:4000") == (False, "URLError")


def test_main_sai_com_1_quando_o_gateway_nao_responde(monkeypatch, capsys):
    monkeypatch.setenv("LITELLM_BASE_URL", "http://litellm:4000")
    monkeypatch.setattr(conferencia, "gateway_responde", lambda url: (False, "URLError"))

    assert conferencia.main() == 1
    assert "sem resposta" in capsys.readouterr().out
