"""Etapa 3: WhatsApp, e-mails, Todoist, automações, Smart Life, volume por programa,
atalhos de voz e gravação de tela."""

import email.message
import json
from types import SimpleNamespace

import httpx
import pytest

from optimus.banco import Banco
from optimus.config import Config
from optimus.roteador import selecionar_ferramentas
from optimus.tools import conectores, pc_extras
from optimus.tools.base import Contexto


@pytest.fixture
def ctx(tmp_path):
    return Contexto(config=Config(), banco=Banco(tmp_path / "db.sqlite"), pasta_trabalho=tmp_path)


def test_link_whatsapp_poe_55_e_codifica():
    assert conectores.link_whatsapp("(11) 98888-7777", "chego às 8h") == \
        "https://wa.me/5511988887777?text=chego%20%C3%A0s%208h"
    assert conectores.link_whatsapp("5511988887777", "oi", app=True).startswith(
        "whatsapp://send?phone=5511988887777&text=oi")


def test_whatsapp_usa_contato_salvo_e_nao_envia(ctx, monkeypatch):
    monkeypatch.setattr(conectores, "sistema", lambda: "linux")
    ctx.config.dados["contatos"] = [{"nome": "Mãe", "telefone": "11 97777-0000"}]
    abertos = []
    r = conectores.whatsapp_preparar(ctx, "mae", "chego às 8h", abrir=abertos.append)
    assert abertos == ["https://wa.me/5511977770000?text=chego%20%C3%A0s%208h"]
    assert "aperte enviar" in r["mensagem"]
    assert "erro" in conectores.whatsapp_preparar(ctx, "tio", "oi", abrir=abertos.append)


class _ImapFalso:
    def __init__(self, servidor, porta):
        self.servidor, self.selecionado = servidor, None

    def login(self, u, s):
        assert (u, s) == ("eu@gmail.com", "app")

    def select(self, caixa, readonly=False):
        self.selecionado = readonly

    def search(self, _c, criterio):
        assert criterio == "UNSEEN"
        return "OK", [b"1 2"]

    def fetch(self, ident, partes):
        assert partes == "(BODY.PEEK[])" and self.selecionado is True
        msg = email.message.EmailMessage()
        msg["From"], msg["Subject"] = "Banco <b@x.com>", f"Fatura {ident.decode()}"
        msg.set_content("Sua fatura   chegou.")
        return "OK", [(b"1", msg.as_bytes())]

    def logout(self):
        pass


def test_emails_le_so_nao_lidos_sem_marcar(ctx):
    ctx.config.dados["emails"] = [{"nome": "pessoal", "provedor": "gmail",
                                   "usuario": "eu@gmail.com", "senha": "app"}]
    r = conectores.emails_ler(ctx, conectar=_ImapFalso)
    caixa = r["caixas"]["pessoal"]
    assert [m["assunto"] for m in caixa] == ["Fatura 2", "Fatura 1"]
    assert caixa[0]["trecho"] == "Sua fatura chegou."
    assert "erro" in conectores.emails_ler(Contexto(config=Config(), banco=ctx.banco,
                                                    pasta_trabalho=ctx.pasta_trabalho))


def test_todoist_listar_e_criar(ctx):
    ctx.config.dados["todoist"] = {"token": "tk"}
    pedidos = []

    def responder(req):
        pedidos.append(req)
        assert req.headers["Authorization"] == "Bearer tk"
        if req.method == "GET":
            return httpx.Response(200, json={"results": [
                {"id": "7", "content": "pagar luz", "due": {"string": "hoje"}}]})
        return httpx.Response(200, json={"id": "8"})

    cliente = httpx.Client(transport=httpx.MockTransport(responder))
    r = conectores.todoist(ctx, "listar", cliente=cliente)
    assert r["tarefas"] == [{"id": "7", "titulo": "pagar luz", "prazo": "hoje"}]
    assert pedidos[0].url.params["query"] == "today | overdue"
    r = conectores.todoist(ctx, "criar", texto="ligar banco", prazo="amanhã 10h", cliente=cliente)
    assert r["id"] == "8"
    assert json.loads(pedidos[1].content) == {"content": "ligar banco", "due_string": "amanhã 10h",
                                              "due_lang": "pt"}


def test_todoist_sem_token(ctx):
    assert "token" in conectores.todoist(ctx, "listar")["erro"]


def test_automacao_lista_livre_e_disparo_critico(ctx):
    from optimus.safety import CRITICO, LIVRE
    from optimus.tools.base import registradas

    ctx.config.dados["automacoes"] = [{"nome": "Planilha de gastos", "url": "https://h.com/x"}]
    ferr = registradas()["automacao_disparar"]
    assert ferr.avaliar({}, ctx).nivel == LIVRE
    assert ferr.avaliar({"nome": "planilha"}, ctx).nivel == CRITICO
    corpo = []
    cliente = httpx.Client(transport=httpx.MockTransport(
        lambda req: corpo.append(json.loads(req.content)) or httpx.Response(200)))
    r = conectores.automacao_disparar(ctx, "planilha", "R$ 30 mercado", cliente=cliente)
    assert "disparada" in r["mensagem"]
    assert corpo == [{"origem": "Optimus", "automacao": "Planilha de gastos",
                      "texto": "R$ 30 mercado"}]
    assert conectores.automacao_disparar(ctx)["automacoes"][0]["nome"] == "Planilha de gastos"


def test_smartlife_alterna(ctx):
    ctx.config.dados["smartlife"] = [{"nome": "Lâmpada da sala", "id": "a", "ip": "1.2.3.4",
                                      "chave_local": "k"}]
    feito = []

    class Aparelho:
        def __init__(self, *args):
            feito.append(args)

        def set_version(self, v):
            feito.append(v)

        def status(self):
            return {"dps": {"1": True}}

        def turn_on(self):
            feito.append("on")

        def turn_off(self):
            feito.append("off")

    r = conectores.smartlife_controlar(ctx, "lampada", "alternar", fabrica=Aparelho)
    assert feito == [("a", "1.2.3.4", "k"), 3.3, "off"] and "desligado" in r["mensagem"]


SINK_INPUTS = """Sink Input #41
\tVolume: front-left: 65536 / 100% / 0,00 dB
\tProperties:
\t\tapplication.name = "Spotify"
Sink Input #57
\tVolume: front-left: 32768 /  50% / -18,06 dB
\tProperties:
\t\tapplication.name = "Firefox"
"""


def test_volume_programa_linux(ctx, monkeypatch):
    monkeypatch.setattr(pc_extras, "sistema", lambda: "linux")
    chamadas = []

    def executar(args, **_):
        chamadas.append(args)
        return SimpleNamespace(stdout=SINK_INPUTS)

    lista = pc_extras.volume_programa(ctx, executar=executar)
    assert lista["tocando"] == [{"nome": "Spotify", "volume": 100},
                                {"nome": "Firefox", "volume": 50}]
    r = pc_extras.volume_programa(ctx, "spotify", valor=30, executar=executar)
    assert ["pactl", "set-sink-input-volume", "41", "30%"] in chamadas
    assert r["mensagem"] == "Spotify: 30%"
    assert "erro" in pc_extras.volume_programa(ctx, "discord", mudo=True, executar=executar)


def test_volume_programa_mac_honesto(ctx, monkeypatch):
    monkeypatch.setattr(pc_extras, "sistema", lambda: "macos")
    assert "macOS" in pc_extras.volume_programa(ctx, "spotify", valor=20)["erro"]


def test_atalho_de_voz(ctx):
    ctx.config.dados["atalhos_voz"] = [{"frase": "modo reunião", "teclas": "ctrl+alt+m"}]
    apertado = []
    r = pc_extras.atalho_de_voz(ctx, "ativa o modo reuniao", apertar=apertado.append)
    assert apertado == ["ctrl+alt+m"] and "modo reunião" in r["mensagem"]
    assert "erro" in pc_extras.atalho_de_voz(ctx, "modo festa", apertar=apertado.append)


def test_comando_gravacao_por_sistema(tmp_path):
    destino = tmp_path / "v.mp4"
    assert "gdigrab" in pc_extras.comando_gravacao("ff", "windows", destino)
    assert "avfoundation" in pc_extras.comando_gravacao("ff", "macos", destino)
    linux = pc_extras.comando_gravacao("ff", "linux", destino, tela=":1.0")
    assert linux[linux.index("x11grab") + 4] == ":1.0" and linux[-1] == str(destino)


def test_gravar_tela_inicia_e_para(ctx, monkeypatch, tmp_path):
    monkeypatch.setattr(pc_extras, "sistema", lambda: "linux")
    monkeypatch.setattr(pc_extras.Path, "home", lambda: tmp_path)
    from optimus.estudio import audio

    monkeypatch.setattr(audio, "ffmpeg", lambda: "ffmpeg")

    class Proc:
        def __init__(self, args, **_):
            self.args, self.vivo, self.entrada = args, True, None

        def poll(self):
            return None if self.vivo else 0

        def communicate(self, dados, timeout=None):
            self.entrada, self.vivo = dados, False

    r = pc_extras.gravar_tela(ctx, "iniciar", abrir=Proc)
    proc = pc_extras._GRAVACAO["proc"]
    assert proc.args[0] == "ffmpeg" and r["arquivo"].endswith(".mp4")
    assert "erro" in pc_extras.gravar_tela(ctx, "iniciar", abrir=Proc)
    assert pc_extras.gravar_tela(ctx, "parar")["mensagem"] == "Gravação salva."
    assert proc.entrada == b"q"


@pytest.mark.parametrize("frase,esperada", [
    ("manda no whats para a mãe que chego às 8", "whatsapp_preparar"),
    ("lê meus e-mails", "emails_ler"),
    ("o que tem na minha caixa de entrada", "emails_ler"),
    ("cria no todoist comprar pão", "todoist"),
    ("abaixa o volume do spotify", "volume_programa"),
    ("grava a tela", "gravar_tela"),
])
def test_roteador_etapa3(frase, esperada):
    from optimus.tools.base import registradas

    escolhidas = selecionar_ferramentas(frase, registradas(), pequeno=True)
    assert esperada in escolhidas
