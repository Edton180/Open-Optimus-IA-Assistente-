"""Comandos rápidos, modelos aposentados, proteção na nuvem, Voz ID, visão/piloto e Telegram."""

import sys
import types

import numpy as np
import pytest

from optimus.agent import frase_rapida
from optimus.config import Config
from optimus.engine.base import ErroMotor, Motor, Resposta
from optimus.engine.openai_compat import MotorOpenAI
from optimus.engine.rede import Destino, MotorRede, modelo_sumiu, substituto
from optimus.protecao_nuvem import eh_nuvem, proteger
from optimus.roteador import limpar_cortesia, roteador_rapido
from tests.test_agente import MotorRoteiro, agente


# ------------------------------------------------------------------ comandos rápidos
@pytest.mark.parametrize("frase, esperado", [
    ("Olá, que horas são?", ("data_hora", {})),
    ("bom dia Optimus, que dia é hoje?", ("data_hora", {})),
    ("que horas são, por favor", ("data_hora", {})),
    ("aumentar o volume", ("volume", {"acao": "aumentar"})),
    ("volume em 30%", ("volume", {"acao": "definir", "valor": 30})),
    ("silencia", ("volume", {"acao": "mudo"})),
    ("brilho 70", ("brilho", {"valor": 70})),
    ("pausa a música", ("midia", {"acao": "pausar"})),
    ("pula a música", ("midia", {"acao": "proxima"})),
    ("gere uma senha forte", ("gerar_senha", {})),
    ("cara ou coroa", ("sortear", {"tipo": "moeda"})),
    ("quanto é 15*3", ("calcular", {"expressao": "15*3"})),
    ("Optimus, o que tem na minha tela?", ("ver_tela", {})),
])
def test_roteador_rapido_entende_frases_comuns(frase, esperado):
    assert roteador_rapido(frase) == esperado


def test_conversa_normal_nao_vira_comando():
    assert roteador_rapido("quanto é a cotação do dólar") is None
    assert roteador_rapido("me conta uma piada") is None
    assert limpar_cortesia("Oi Optimus, me diz: que horas são?") == "que horas sao"


def test_comando_rapido_que_falha_nao_espera_o_modelo(tmp_path):
    motor = MotorRoteiro([])  # se o modelo fosse chamado, pop() de lista vazia quebraria
    resposta = agente(motor, tmp_path).responder("cara ou coroa")
    assert resposta in ("Deu cara.", "Deu coroa.") and not motor.recebidas


def test_frase_rapida():
    assert frase_rapida("calcular", {"expressao": "6*7", "resultado": 42.0}) == "6*7 = 42"
    assert frase_rapida("gerar_senha", {"senha": "abc", "tamanho": 3}).endswith("abc")
    assert frase_rapida("volume", {"mensagem": "Volume em 30%."}) == "Volume em 30%."


# ------------------------------------------------------------------ modelos aposentados
def test_substituto_mantem_familia_e_faixa():
    lista = ["gpt-6.1-terra", "gpt-6.1-mini", "gpt-6.2-mini", "gpt-4o-mini-transcribe",
             "gpt-realtime-2.1-mini", "text-embedding-3-small"]
    assert substituto(lista, "gpt-5-mini") == "gpt-6.2-mini"
    lista = ["gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-3.8-flash-tts",
             "gemini-3.8-live"]
    assert substituto(lista, "gemini-2.5-flash") == "gemini-3.8-flash"


def test_modelo_sumiu():
    assert modelo_sumiu('Servidor respondeu 404: {"error": {"code": "model_not_found"}}')
    assert modelo_sumiu("The model `gpt-5-mini` has been deprecated")
    assert not modelo_sumiu("Servidor respondeu 429: rate limit")


class MotorAposentado(Motor):
    def __init__(self):
        self.pedidos = []

    def conversar(self, mensagens, modelo, ferramentas=None, opcoes=None, ao_pedaco=None,
                  cancelado=None):
        self.pedidos.append(modelo)
        if modelo == "gpt-5-mini":
            raise ErroMotor("Servidor respondeu 404: The model gpt-5-mini does not exist")
        return Resposta(texto="ok", modelo=modelo)

    def modelos(self):
        return ["gpt-6.1-mini", "whisper-1"]

    def disponivel(self):
        return True


def test_rede_troca_sozinha_modelo_aposentado():
    motor = MotorAposentado()
    rede = MotorRede([Destino("openai", motor, modelo="gpt-5-mini", local=False)])
    resposta = rede.conversar([{"role": "user", "content": "oi"}], "local")
    assert resposta.texto == "ok" and motor.pedidos == ["gpt-5-mini", "gpt-6.1-mini"]
    assert rede.destinos[0].modelo == "gpt-6.1-mini"


# ------------------------------------------------------------------ proteção na nuvem
def test_proteger_mascara_dados_sensiveis():
    texto = ("meu cartão 4111 1111 1111 1111, código de verificação 482913, cpf 123.456.789-09 "
             "e chave nvapi-abcdefghijklmnopqrstuvwxyz0123")
    seguro = proteger(texto)
    for vazado in ("4111", "482913", "123.456.789-09", "nvapi-"):
        assert vazado not in seguro
    assert "<CARTAO>" in seguro and "<CODIGO>" in seguro and "<CPF>" in seguro
    # Número que não é cartão (falha no Luhn) fica como está.
    assert proteger("pedido 1234567890123") == "pedido 1234567890123"


def test_so_a_nuvem_recebe_texto_mascarado():
    assert eh_nuvem("https://api.openai.com/v1") and not eh_nuvem("http://127.0.0.1:1234/v1")
    assert not eh_nuvem("http://192.168.0.20:8080/v1")
    msgs = [{"role": "user", "content": "cartão 4111111111111111"}]
    nuvem = MotorOpenAI("https://api.groq.com/openai/v1")._corpo(msgs, "m", {})
    local = MotorOpenAI("http://127.0.0.1:1234/v1")._corpo(msgs, "m", {})
    assert "<CARTAO>" in nuvem["messages"][0]["content"]
    assert "4111111111111111" in local["messages"][0]["content"]
    assert msgs[0]["content"] == "cartão 4111111111111111"  # histórico intacto


# ------------------------------------------------------------------ Voz ID
class ExtratorFalso:
    """Impressão de voz = tom dominante do áudio (dois "falantes" com tons diferentes)."""

    def create_stream(self):
        return types.SimpleNamespace(accept_waveform=lambda taxa, a: setattr(self, "a", a),
                                     input_finished=lambda: None)

    def compute(self, _fluxo):
        espectro = np.abs(np.fft.rfft(self.a))[:2000]
        return espectro / np.linalg.norm(espectro)


def tom(freq, segundos=1.5):
    t = np.arange(int(16000 * segundos)) / 16000
    return np.sin(2 * np.pi * freq * t).astype("float32")


def test_voz_id_aceita_o_dono_e_ignora_outra_voz():
    from optimus.voice import voz_id

    ext = ExtratorFalso()
    assert voz_id.e_o_dono(tom(220), extrator=ext) == (True, 1.0)  # sem cadastro: passa
    voz_id.cadastrar([tom(220), tom(221), tom(219)], extrator=ext)
    assert voz_id.e_o_dono(tom(220), extrator=ext)[0]
    assert not voz_id.e_o_dono(tom(700), extrator=ext)[0]
    assert voz_id.e_o_dono(tom(700, 0.3), extrator=ext)[0]  # "sim" curto: não dá para saber
    config = Config()
    config.definir("voz", "so_minha_voz", True)
    assert voz_id.ativa(config)
    assert voz_id.apagar() and not voz_id.ativa(config)


def test_voz_id_exige_tres_frases():
    from optimus.voice import voz_id

    with pytest.raises(voz_id.ErroVozId):
        voz_id.cadastrar([tom(220)], extrator=ExtratorFalso())


# ------------------------------------------------------------------ visão e piloto
def test_modelo_visao_escolhe_o_melhor_instalado():
    from optimus.tools.piloto import modelo_visao

    config = Config()
    assert modelo_visao(config, ["qwen3.5:2b", "gemma4:e4b", "qwen3-vl:8b"]) == "qwen3-vl:8b"
    assert modelo_visao(config, ["qwen3.5:2b"]) == ""
    config.definir("visao", "modelo", "llava:7b")
    assert modelo_visao(config, []) == "llava:7b"


class ElementoFalso:
    def __init__(self, tipo, nome, senha=False):
        self.element_info = types.SimpleNamespace(
            control_type=tipo, name=nome, element=types.SimpleNamespace(CurrentIsPassword=senha))
        self.acoes = []

    def is_visible(self):
        return True

    def is_enabled(self):
        return True

    def click_input(self):
        self.acoes.append("clique")

    def type_keys(self, texto, **_):
        self.acoes.append(texto)


def test_piloto_clica_pelo_nome_e_nao_digita_senha(monkeypatch):
    from optimus.tools import piloto

    botao = ElementoFalso("Button", "Entrar")
    senha = ElementoFalso("Edit", "Senha", senha=True)
    busca = ElementoFalso("Edit", "Pesquisar")
    janela = types.SimpleNamespace(descendants=lambda: [botao, senha, busca],
                                   window_text=lambda: "Site")
    monkeypatch.setattr(piloto, "_janela_em_foco", lambda: janela)
    monkeypatch.setattr(piloto.time, "sleep", lambda s: None)
    lido = piloto.piloto_ler_janela(None)
    assert lido["total"] == 3 and lido["itens"][1]["senha"]
    assert "Cliquei" in piloto.piloto_clicar(None, "entrar")["mensagem"]
    assert botao.acoes == ["clique"]
    assert "erro" in piloto.piloto_digitar(None, "Senha", "123456")
    assert senha.acoes == []
    piloto.piloto_digitar(None, "Pesquisar", "lo-fi", enter=True)
    assert busca.acoes == ["clique", "lo-fi{ENTER}"]


def test_piloto_sem_pywinauto_explica(monkeypatch):
    from optimus.tools import piloto

    monkeypatch.setitem(sys.modules, "pywinauto", None)
    assert "Windows" in piloto.piloto_ler_janela(None)["erro"]


# ------------------------------------------------------------------ Telegram
class BotFalso:
    def __init__(self):
        self.enviados = []

    def enviar(self, chat, texto):
        self.enviados.append((chat, texto))

    def baixar(self, file_id):
        return b"audio"

    def enviar_audio(self, chat, audio, formato):
        self.enviados.append((chat, f"<audio {formato}>"))


class AgenteEco:
    def responder(self, texto, historico=None):
        return f"eco: {texto}"


def test_telegram_so_conversa_com_ids_permitidos():
    from optimus import telegram

    config = Config()
    bot = BotFalso()
    telegram.tratar(bot, {"chat": {"id": 55}, "text": "oi"}, AgenteEco(), config, {})
    assert "55" in bot.enviados[0][1] and "eco" not in bot.enviados[0][1]
    config.definir("telegram", "permitidos", [55])
    historicos = {}
    assert telegram.tratar(bot, {"chat": {"id": 55}, "text": "oi"}, AgenteEco(), config,
                           historicos) == "eco: oi"
    assert len(historicos[55]) == 2


def test_telegram_audio_vira_texto_e_volta_em_audio():
    from optimus import telegram

    config = Config()
    config.definir("telegram", "permitidos", ["55"])
    bot = BotFalso()
    ouvinte = types.SimpleNamespace(transcrever=lambda dados: "que horas são")
    falante = types.SimpleNamespace(sintetizar=lambda texto: (b"mp3", "mp3"))
    telegram.tratar(bot, {"chat": {"id": 55}, "voice": {"file_id": "x"}}, AgenteEco(),
                    config, {}, ouvinte, falante)
    assert [t for _, t in bot.enviados] == ["🎙️ que horas são", "eco: que horas são",
                                            "<audio mp3>"]
