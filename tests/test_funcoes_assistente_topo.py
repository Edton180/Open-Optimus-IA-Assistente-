"""Funções de assistente de produtividade: tarefas, Pomodoro, personalidades, permissões,
alerta do PC, limpeza, Claude Code/Codex, agenda iCal, Spotify, caixas DLNA, tela cheia e
chamado ensinado."""

import datetime as dt
import json
import os
import stat
import sys
import time

import httpx
import pytest

from optimus.agent import Agente
from optimus.banco import Banco
from optimus.config import Config
from optimus.engine.base import ChamadaFerramenta
from optimus.tools.base import Contexto


@pytest.fixture
def ctx(tmp_path):
    return Contexto(config=Config(), banco=Banco(tmp_path / "db.sqlite"), pasta_trabalho=tmp_path)


# --------------------------------------------------------------------------- tarefas
def test_tarefas_ordem_subtarefas_e_repeticao(ctx):
    from optimus.tools import tarefas

    b = ctx.banco
    agora = time.time()
    baixa = b.criar_tarefa("ler", prioridade=3)
    alta = b.criar_tarefa("pagar luz", prioridade=1, prazo=agora + 3600)
    atrasada = b.criar_tarefa("ligar banco", prioridade=3, prazo=agora - 60)
    b.criar_tarefa("separar boleto", pai=alta)
    lista = b.listar_tarefas()
    assert [t["id"] for t in lista] == [atrasada, alta, baixa]
    assert lista[0]["atrasada"] and lista[1]["subtarefas"][0]["titulo"] == "separar boleto"

    semanal = b.criar_tarefa("lixo", prazo=agora - 10, repetir_dias=7)
    r = tarefas.tarefa_concluir(ctx, semanal)
    assert "próxima" in r["mensagem"]
    assert b.tarefa(semanal)["prazo"] > agora and not b.tarefa(semanal)["feita"]

    tarefas.tarefa_concluir(ctx, alta)
    assert all(t["id"] != alta for t in b.listar_tarefas())  # subtarefa também saiu
    assert len(b.listar_tarefas(incluir_feitas=True)) == 4


def test_tarefa_criar_entende_prazo_e_prioridade(ctx):
    from optimus.tools import tarefas

    r = tarefas.tarefa_criar(ctx, "pagar luz", prioridade="alta", data="amanhã", hora="14:30",
                             avisar_minutos_antes=60)
    t = ctx.banco.tarefa(r["id"])
    amanha = (dt.datetime.now() + dt.timedelta(days=1)).replace(hour=14, minute=30, second=0,
                                                               microsecond=0)
    assert t["prioridade"] == 1 and t["aviso_min"] == 60
    assert abs(t["prazo"] - amanha.timestamp()) < 1
    sub = tarefas.tarefa_criar(ctx, "separar boleto", dentro_de=r["id"])
    assert ctx.banco.tarefa(sub["id"])["pai"] == r["id"]
    assert "erro" in tarefas.tarefa_criar(ctx, "x", data="dia de são nunca")
    sexta = tarefas.interpretar_prazo("sexta", "", dt.datetime(2026, 12, 19, 10))  # sábado
    assert dt.datetime.fromtimestamp(sexta).date() == dt.date(2026, 12, 25)


def test_aviso_de_tarefa_antes_do_prazo(tmp_path):
    from optimus.app import Optimus

    cfg = Config()
    cfg.definir("presenca", "silencio_tela_cheia", False)
    cfg.definir("alertas", "ativo", False)
    app = Optimus.__new__(Optimus)
    app.config, app.banco = cfg, Banco(tmp_path / "db.sqlite")
    from optimus.tools.manutencao import AlertaRecursos

    app._alerta_recursos = AlertaRecursos()
    app.banco.criar_tarefa("reunião", prazo=time.time() + 20 * 60, aviso_min=30)
    app.banco.criar_tarefa("depois", prazo=time.time() + 5 * 3600, aviso_min=30)
    avisos = []
    app._verificar_avisos(avisos.append)
    app._verificar_avisos(avisos.append)  # não repete
    assert len(avisos) == 1 and avisos[0]["tipo"] == "tarefa" and "reunião" in avisos[0]["texto"]


def test_pomodoro_cria_sequencia_e_para(ctx):
    from optimus.tools import tarefas

    r = tarefas.pomodoro_iniciar(ctx, ciclos=2, foco_min=25, pausa_min=5, pausa_longa_min=15)
    timers = ctx.banco.listar_timers()
    assert len(timers) == 4 and r["total_min"] == 70
    fins = [round(t["termina"] - t["criado"]) for t in timers]
    assert fins == [25 * 60, 30 * 60, 55 * 60, 70 * 60]
    assert "pausa longa" in timers[-1]["nome"]
    assert "4 timers" in tarefas.pomodoro_parar(ctx)["mensagem"]
    assert ctx.banco.listar_timers() == []


# --------------------------------------------------------------------------- personalidades
def test_personalidades_prontas_entram_uma_vez(tmp_path):
    caminho = tmp_path / "db.sqlite"
    b = Banco(caminho)
    chaves = {p["chave"] for p in b.personas()}
    assert {"divertido", "fofo", "profissional", "sarcastico", "zen", "mordomo"} <= chaves
    b.apagar_persona("sarcastico")
    assert "sarcastico" not in {p["chave"] for p in Banco(caminho).personas()}


# --------------------------------------------------------------------------- permissões
def _agente(tmp_path, permissao, modo="equilibrado", confirmar=None):
    from tests.test_agente import MotorRoteiro

    cfg = Config()
    cfg.definir("motor", "modelo", "teste")
    cfg.definir("agente", "modo", modo)
    cfg.definir("permissoes", "produtividade", permissao)
    return Agente(config=cfg, motor=MotorRoteiro([]), banco=Banco(tmp_path / "db.sqlite"),
                  confirmar=confirmar)


def test_permissoes_por_tipo(tmp_path):
    perguntas = []

    def confirmar(chamada, avaliacao):
        perguntas.append(chamada.nome)
        return True

    r = _agente(tmp_path, "bloquear").executar_chamada(ChamadaFerramenta("habitos_listar", {}))
    assert "desligou" in json.loads(r)["erro"]

    _agente(tmp_path, "perguntar", confirmar=confirmar).executar_chamada(
        ChamadaFerramenta("habitos_listar", {}))
    assert perguntas == ["habitos_listar"]

    a = _agente(tmp_path, "automatico", modo="seguro", confirmar=confirmar)
    hid = a.banco.criar_habito("água")
    a.executar_chamada(ChamadaFerramenta("habito_apagar", {"id": hid}))  # moderado
    assert perguntas == ["habitos_listar"]  # não perguntou de novo

    a = _agente(tmp_path, "padrao", modo="seguro", confirmar=confirmar)
    hid = a.banco.criar_habito("ler")
    a.executar_chamada(ChamadaFerramenta("habito_apagar", {"id": hid}))
    assert perguntas[-1] == "habito_apagar"


# --------------------------------------------------------------------------- PC
def test_alerta_de_limite(monkeypatch):
    from optimus.tools.manutencao import AlertaRecursos

    alerta, cfg = AlertaRecursos(), Config()
    medidas = {"cpu": 99, "ram": 50, "disco": 97, "top": "jogo.exe"}
    primeira = alerta.verificar(cfg, lambda: medidas)
    assert [a["recurso"] for a in primeira] == ["disco"]  # CPU precisa de 2 passadas
    segunda = alerta.verificar(cfg, lambda: medidas)
    assert [a["recurso"] for a in segunda] == ["cpu"] and "jogo.exe" in segunda[0]["texto"]
    assert alerta.verificar(cfg, lambda: medidas) == []  # intervalo entre avisos
    cfg.definir("alertas", "ativo", False)
    assert AlertaRecursos().verificar(cfg, lambda: medidas) == []


def test_limpar_temporarios_so_apaga_antigos(tmp_path, monkeypatch):
    from optimus.tools import manutencao

    temp = tmp_path / "temp"
    (temp / "sub").mkdir(parents=True)
    velho, novo = temp / "sub" / "velho.tmp", temp / "novo.tmp"
    velho.write_bytes(b"x" * 2048)
    novo.write_bytes(b"y")
    antigo = time.time() - 3 * 86400
    os.utime(velho, (antigo, antigo))
    monkeypatch.setattr(manutencao, "pastas_temporarias", lambda: [temp])
    r = manutencao.pc_limpar_temporarios(None, horas=24)
    assert r["apagados"] == 1 and not velho.exists() and novo.exists()
    assert not (temp / "sub").exists()


@pytest.mark.skipif(sys.platform == "win32", reason="testa a pasta autostart do Linux/macOS")
def test_inicializacao_desativar_e_reativar(tmp_path, monkeypatch):
    from optimus.tools import manutencao

    auto = tmp_path / "autostart"
    auto.mkdir()
    (auto / "discord.desktop").write_text("[Desktop Entry]\n")
    monkeypatch.setattr(manutencao, "pastas_inicializacao", lambda: [auto])
    assert [i["nome"] for i in manutencao.listar_inicializacao()] == ["discord"]
    assert "não abre mais" in manutencao.inicializacao_desativar(None, "Discord")["mensagem"]
    assert manutencao.listar_inicializacao() == []
    assert manutencao.inicializacao_reativar(None)["desativados"] == ["discord"]
    manutencao.inicializacao_reativar(None, "disc")
    assert (auto / "discord.desktop").exists()


# --------------------------------------------------------------------------- Claude Code/Codex
@pytest.mark.skipif(sys.platform == "win32", reason="programa falso em shell script")
def test_programar_com_claude_code(tmp_path, monkeypatch, ctx):
    from optimus.tools import programadores

    bin_ = tmp_path / "bin"
    bin_.mkdir()
    falso = bin_ / "claude"
    falso.write_text('#!/bin/sh\necho "args: $@"\necho "pronto"\n')
    falso.chmod(falso.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("PATH", str(bin_) + os.pathsep + os.environ.get("PATH", ""))
    r = programadores.programar_com(ctx, "arrume os testes", "claude", str(tmp_path))
    programadores._ATIVOS[r["id"]].wait(10)
    v = programadores.trabalhos_ver(ctx, r["id"])
    assert v["situacao"] == "concluido"
    assert "-p arrume os testes --permission-mode acceptEdits" in v["andamento"]
    assert programadores.trabalhos_ver(ctx)["trabalhos"][0]["id"] == r["id"]
    monkeypatch.setenv("PATH", str(tmp_path / "vazio"))
    assert "não está instalado" in programadores.programar_com(ctx, "x", "codex")["erro"]


# --------------------------------------------------------------------------- agenda
_ICS = """BEGIN:VCALENDAR\r
BEGIN:VEVENT\r
DTSTART:20261221T130000Z\r
DTEND:20261221T140000Z\r
SUMMARY:Reunião\\, time\r
LOCATION:Sala 2\r
END:VEVENT\r
BEGIN:VEVENT\r
DTSTART;VALUE=DATE:20261225\r
SUMMARY:Natal com a famí\r
 lia\r
END:VEVENT\r
BEGIN:VEVENT\r
DTSTART;TZID=America/Sao_Paulo:20270301T090000\r
SUMMARY:Longe demais\r
END:VEVENT\r
END:VCALENDAR\r
"""


def test_agenda_ical_com_lembretes_e_tarefas(ctx):
    from optimus.tools import agenda

    eventos = agenda.ler_ics(_ICS)
    assert [e["titulo"] for e in eventos] == ["Reunião, time", "Natal com a família",
                                              "Longe demais"]
    assert eventos[1]["dia_inteiro"]
    ctx.config.definir("agenda", "calendarios_ics", ["webcal://calendar.google.com/x.ics"])
    pedidos = []

    def responder(req):
        pedidos.append(str(req.url))
        return httpx.Response(200, text=_ICS)

    cliente = httpx.Client(transport=httpx.MockTransport(responder))
    vistos, erros = agenda.proximos_eventos(ctx.config, 30, cliente,
                                            agora=dt.datetime(2026, 12, 19, 12))
    assert [e["titulo"] for e in vistos] == ["Reunião, time", "Natal com a família"]
    assert pedidos[0].startswith("https://") and not erros

    ctx.config.definir("agenda", "calendarios_ics", [])
    ctx.banco.criar_tarefa("entregar relatório", prazo=time.time() + 3600)
    r = agenda.agenda_ver(ctx, 3)
    assert r["itens"][0]["origem"] == "tarefa" and "dica" in r


def test_agenda_ics_exportada_inclui_tarefas():
    from optimus.web import celular

    ics = celular.agenda_ics([{"uid": "tarefa-3", "id": 3, "quando": 1_800_000_000,
                               "texto": "☐ pagar", "repetir_minutos": 7 * 1440}])
    assert "UID:tarefa-3@open-optimus" in ics and "FREQ=WEEKLY;INTERVAL=1" in ics


# --------------------------------------------------------------------------- Spotify
def test_spotify_agora_tocar_e_premium(ctx, monkeypatch):
    from optimus.tools import musica

    monkeypatch.setattr(musica, "_token", {"valor": "", "expira": 0.0})
    ctx.config.definir("spotify", "client_id", "abc")
    ctx.config.definir("spotify", "refresh_token", "r1")
    vistos = []

    def responder(req):
        vistos.append((req.method, req.url.path))
        if req.url.path == "/api/token":
            assert b"refresh_token=r1" in req.content
            return httpx.Response(200, json={"access_token": "t", "expires_in": 3600})
        assert req.headers["Authorization"] == "Bearer t"
        if req.url.path == "/v1/me/player" and req.method == "GET":
            return httpx.Response(200, json={"is_playing": True, "device": {"name": "PC"},
                                             "item": {"name": "Asa Branca", "uri": "u1",
                                                      "artists": [{"name": "Luiz Gonzaga"}],
                                                      "album": {"name": "A", "images": [
                                                          {"url": "http://capa"}]}}})
        if req.url.path == "/v1/me/player/devices":
            return httpx.Response(200, json={"devices": [
                {"id": "d1", "name": "Echo da Sala", "type": "Speaker", "is_active": False}]})
        if req.url.path == "/v1/search":
            return httpx.Response(200, json={"tracks": {"items": [
                {"name": "Xote", "uri": "u2", "artists": [{"name": "X"}], "album": {}}]}})
        if req.url.path == "/v1/me/player/play":
            assert req.url.params["device_id"] == "d1"
            return httpx.Response(204)
        if req.url.path == "/v1/me/player/next":
            return httpx.Response(403)
        return httpx.Response(500)

    cliente = httpx.Client(transport=httpx.MockTransport(responder))
    agora = musica.spotify(ctx, "agora", cliente=cliente)
    assert agora["faixa"]["artista"] == "Luiz Gonzaga" and agora["faixa"]["capa"] == "http://capa"
    r = musica.spotify(ctx, "tocar", busca="xote", aparelho="sala", cliente=cliente)
    assert "Xote" in r["mensagem"]
    assert "Premium" in musica.spotify(ctx, "proxima", cliente=cliente)["erro"]
    assert sum(1 for v in vistos if v[1] == "/api/token") == 1  # token reaproveitado


def test_spotify_sem_login(ctx, monkeypatch):
    from optimus.tools import musica

    monkeypatch.setattr(musica, "_token", {"valor": "", "expira": 0.0})
    assert "optimus spotify login" in musica.spotify(ctx, "agora",
                                                     cliente=httpx.Client())["erro"]
    link = musica.link_login("abc", "v" * 64, "e")
    assert "code_challenge_method=S256" in link and "client_id=abc" in link


# --------------------------------------------------------------------------- caixas DLNA
_DESCRICAO = """<?xml version="1.0"?><root xmlns="urn:schemas-upnp-org:device-1-0"><device>
<friendlyName>Caixa da Sala</friendlyName><serviceList><service>
<serviceType>urn:schemas-upnp-org:service:AVTransport:1</serviceType>
<controlURL>/ctl/av</controlURL></service></serviceList></device></root>"""


def test_dlna_descreve_e_toca():
    from optimus.tools import musica

    acoes = []

    def responder(req):
        if req.method == "GET":
            return httpx.Response(200, text=_DESCRICAO)
        acoes.append(req.headers["SOAPAction"])
        assert str(req.url) == "http://192.168.0.9:1400/ctl/av"
        return httpx.Response(200, text="<ok/>")

    cliente = httpx.Client(transport=httpx.MockTransport(responder))
    caixa = musica._descrever("http://192.168.0.9:1400/desc.xml", cliente)
    assert caixa["nome"] == "Caixa da Sala"
    musica.tocar_dlna(caixa, "http://pc/musica.mp3?a=1&b=2", cliente)
    assert [a.split("#")[1].strip('"') for a in acoes] == ["SetAVTransportURI", "Play"]


def test_servir_arquivo_para_a_caixa(tmp_path):
    from optimus.tools import musica

    arq = tmp_path / "som.mp3"
    arq.write_bytes(b"ID3" + b"0" * 100)
    url = musica.servir_arquivo(arq, minutos=1)
    local = url.replace(url.split("/")[2].split(":")[0], "127.0.0.1", 1)
    r = httpx.get(local, timeout=5)
    assert r.status_code == 200 and r.content.startswith(b"ID3")
    assert httpx.get(local.rsplit("/", 1)[0] + "/outro.mp3", timeout=5).status_code == 404


# --------------------------------------------------------------------------- tela cheia / chamado
def test_tela_cheia_linux():
    from optimus import presenca

    class Saida:
        def __init__(self, stdout):
            self.stdout = stdout

    def executar(cmd, **_kw):
        if "-root" in cmd:
            return Saida("_NET_ACTIVE_WINDOW(WINDOW): window id # 0x3a00007\n")
        return Saida("_NET_WM_STATE(ATOM) = _NET_WM_STATE_FULLSCREEN\n")

    import shutil

    if not shutil.which("xprop"):
        pytest.skip("xprop ausente: _linux devolve False antes de perguntar")
    assert presenca._linux(executar) is True


def test_aviso_silencioso_em_tela_cheia(tmp_path, monkeypatch):
    from optimus import presenca
    from optimus.app import Optimus
    from optimus.tools.manutencao import AlertaRecursos

    monkeypatch.setattr(presenca, "em_tela_cheia", lambda: True)
    app = Optimus.__new__(Optimus)
    app.config, app.banco = Config(), Banco(tmp_path / "db.sqlite")
    app.config.definir("alertas", "ativo", False)
    app._alerta_recursos = AlertaRecursos()
    app.banco.criar_timer("pão", 0)
    avisos = []
    app._verificar_avisos(avisos.append)
    assert avisos and avisos[0]["silencioso"] is True


def test_chamado_ensinado():
    from optimus.voice.stt import contem_palavra_ativacao, variantes_do_chamado

    formas = variantes_do_chamado(["Ótimo.", "optimus", "", "Ótimo!", "Ok, Timus"], "optimus")
    assert formas == ["otimo", "ok timus"]
    achou, resto = contem_palavra_ativacao("ótimo, que horas são", "optimus", formas)
    assert achou and resto == "que horas sao"
    assert contem_palavra_ativacao("ótimo dia", "optimus")[0] is False


# --------------------------------------------------------------------------- etapa 2
def test_painel_junta_o_que_o_entalho_mostra(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from optimus.tools import utilitarios
    from optimus.web import painel

    monkeypatch.setattr(utilitarios, "_base", lambda: tmp_path)
    utilitarios.nota_criar(None, "comprar café")
    cfg = Config()
    cfg.definir("aparencia", "acessorio", "coroa")
    banco = Banco(tmp_path / "db.sqlite")
    banco.criar_timer("pizza", 600)
    banco.criar_tarefa("pagar luz", prazo=time.time() - 10)
    banco.criar_lembrete("reunião", time.time() + 3600)
    estado = SimpleNamespace(optimus=SimpleNamespace(config=cfg, banco=banco),
                             tarefas={"x": SimpleNamespace(estado="executando")}, avisos=[])
    p = painel.montar(estado)
    assert p["aparencia"]["acessorio"] == "coroa" and p["ocupado"] is True
    assert p["timers"][0]["nome"] == "pizza" and p["tarefas_atrasadas"] == 1
    assert p["proximo_lembrete"]["texto"] == "reunião" and p["notas"] == ["comprar café"]
    assert "musica" not in p and "clima" not in p  # sem Spotify nem cidade: não busca


def test_painel_cache_nao_espera_a_internet(monkeypatch):
    from optimus.web import painel

    monkeypatch.setattr(painel, "_cache", {})
    chamadas = []

    def buscar():
        chamadas.append(1)
        return {"temperatura": 30}

    assert painel._em_cache("x", 60, buscar) is None  # primeira vez: busca em segundo plano
    for _ in range(50):
        if painel._cache["x"][1]:
            break
        time.sleep(0.02)
    assert painel._em_cache("x", 60, buscar) == {"temperatura": 30} and len(chamadas) == 1


def test_segurar_para_falar_e_toque_cancela():
    from optimus.voice.conversa import SegurarParaFalar

    agora = [0.0]
    pedidos, cancelou = [], []

    def gravar(segurando):
        return "audio" if segurando.is_set() else None

    c = SegurarParaFalar(gravar, pedidos.append, lambda: cancelou.append(1),
                         relogio=lambda: agora[0])
    c.apertou()
    c.apertou()  # repetição do teclado não grava de novo
    agora[0] = 2.0
    c.soltou()
    assert pedidos == ["audio"] and not cancelou
    c.apertou()
    agora[0] = 2.1
    c.soltou()
    assert cancelou == [1] and pedidos == ["audio"]


def test_bom_dia_junta_tudo_e_pula_o_que_falha(ctx):
    from optimus.tools import despertar

    ctx.config.definir("geral", "usuario", "Kaik")
    ctx.config.definir("geral", "cidade", "Goiânia")
    ctx.banco.criar_tarefa("pagar luz", prazo=time.time() - 60)
    agora = dt.datetime(2026, 12, 21, 7, 30)

    def sem_internet(*_a, **_k):
        raise httpx.ConnectError("offline")

    r = despertar.montar_bom_dia(ctx, agora=agora, buscar={
        "clima": lambda c, cidade: {"cidade": "Goiânia, Goiás",
                                    "agora": {"temperature_2m": 24.4},
                                    "proximos_dias": {"temperature_2m_max": [31],
                                                      "precipitation_probability_max": [70]}},
        "cotacao": sem_internet,
        "noticias": lambda c, a: {"fonte": "Google Notícias",
                                  "itens": [{"nome": "Chuva forte no Centro-Oeste - G1"}]},
        "agenda": lambda c, d: {"itens": [{"titulo": "Dentista", "quando": "21/12 15:00"}]},
    })
    t = r["texto"]
    assert t.startswith("Bom dia, Kaik! Hoje é segunda, 21 de dezembro")
    assert "24 graus, máxima de 31 e 70% de chance de chuva" in t
    assert "dólar" not in t and "Chuva forte no Centro-Oeste;" not in t
    assert "Manchetes: Chuva forte no Centro-Oeste." in t and "Dentista às 15:00" in t
    assert "1 tarefa pendente, 1 atrasada" in t
    assert r["fontes"] == ["open-meteo.com", "Google Notícias"]


def test_entalho_muda_de_tamanho_e_centraliza():
    from optimus import janelas

    class Janela:
        def __init__(self):
            self.chamadas = []

        def resize(self, w, h):
            self.chamadas.append(("resize", w, h))

        def move(self, x, y):
            self.chamadas.append(("move", x, y))

    api = janelas._ApiEntalho()
    api.janela, api.largura_tela = Janela(), 1920
    api.tamanho(True)
    assert api.janela.chamadas == [("resize", 520, 420), ("move", 700, 0)]
    assert janelas.abrir_widget("inexistente") == 1
