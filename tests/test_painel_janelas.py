"""Topo, Imersivo e Widgets abrem janelas de verdade; reinício após atualização não some."""
import sys
from pathlib import Path

import pytest

from optimus import janelas, janelas_qt
from optimus.web import server
from tests.test_web import _req, _subir

ESTATICOS = Path(server.__file__).parent / "static"


def test_janela_sem_qt_cai_para_a_aba(monkeypatch):
    monkeypatch.setattr(janelas_qt, "qt_instalado", lambda: False)
    monkeypatch.setattr(janelas, "navegador_app", lambda: None)
    httpd, base = _subir()
    try:
        d = _req(base + "/api/janela", {"tipo": "entalho"})
        assert d["ok"] and d["janela"] is False and d["pode_instalar"] is True
        assert _req(base + "/api/janela", {"tipo": "widget", "widget": "xyz"})["ok"] is False
    finally:
        httpd.shutdown()


def test_janela_sem_qt_usa_chrome_em_modo_app(monkeypatch):
    abertos = []
    monkeypatch.setattr(janelas_qt, "qt_instalado", lambda: False)
    monkeypatch.setattr(janelas, "navegador_app", lambda: "/usr/bin/google-chrome")
    monkeypatch.setattr(janelas, "lancar", lambda cmd, **_k: abertos.append(cmd))
    httpd, base = _subir()
    try:
        d = _req(base + "/api/janela", {"tipo": "widget", "widget": "clima"})
        assert d["janela"] is True and d["modo"] == "navegador"
    finally:
        httpd.shutdown()
    assert abertos[0][0] == "/usr/bin/google-chrome"
    assert abertos[0][1].startswith("--app=http://127.0.0.1:") and "tipo=clima" in abertos[0][1]


def test_janela_com_qt_pede_ao_anfitriao(monkeypatch, tmp_path):
    monkeypatch.setenv("OPTIMUS_HOME", str(tmp_path))
    monkeypatch.setattr(janelas_qt, "qt_instalado", lambda: True)
    monkeypatch.setattr(janelas_qt, "falta_no_sistema", lambda: "")
    lancados = []
    real = janelas_qt.pedir
    monkeypatch.setattr(janelas_qt, "pedir", lambda t, b, w="tarefas": real(
        t, b, w, lancar=lambda cmd, **k: lancados.append((cmd, k))))
    httpd, base = _subir()
    try:
        assert _req(base + "/api/janela", {"tipo": "widget", "widget": "pc"})["modo"] == "qt"
        assert _req(base + "/api/janela", {"tipo": "entalho"})["modo"] == "qt"
    finally:
        httpd.shutdown()
    pedidos = sorted((janelas_qt.pasta() / "pedidos").glob("*.json"))
    tipos = [__import__("json").loads(p.read_text())["tipo"] for p in pedidos]
    assert tipos == ["widget", "entalho"]
    assert lancados[0][0] == [sys.executable, "-m", "optimus", "janelas-anfitriao"]
    assert (tmp_path / "logs" / "janelas.log").exists()  # erros do Qt ficam num log local


def test_qt_sem_biblioteca_do_sistema_avisa_o_comando(monkeypatch):
    monkeypatch.setattr(janelas_qt, "qt_instalado", lambda: True)
    monkeypatch.setattr(janelas_qt, "falta_no_sistema", lambda: "sudo apt install libxcb-cursor0")
    monkeypatch.setattr(janelas, "navegador_app", lambda: None)
    httpd, base = _subir()
    try:
        d = _req(base + "/api/janela", {"tipo": "entalho"})
    finally:
        httpd.shutdown()
    assert d["janela"] is False and "libxcb-cursor0" in d["dica"] and not d["pode_instalar"]


def test_qt_usa_xwayland_no_gnome(monkeypatch):
    monkeypatch.setattr(janelas_qt.sys, "platform", "linux")
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
    monkeypatch.setenv("DISPLAY", ":0")
    assert janelas_qt.ambiente()["QT_QPA_PLATFORM"] == "xcb"


@pytest.mark.skipif(sys.platform == "win32", reason="os.execv só no Linux/macOS")
def test_reinicio_troca_o_processo_no_lugar(monkeypatch):
    trocas = []
    monkeypatch.setattr(server.os, "execv", lambda exe, cmd: trocas.append((exe, cmd)))
    comando = [sys.executable, "-m", "optimus", "gui", "--porta", "8765", "--sem-navegador"]
    server._reiniciar_processo(comando)
    assert trocas == [(sys.executable, comando)]


def test_lateral_rola_e_atalhos_usam_janela():
    css = (ESTATICOS / "style.css").read_text(encoding="utf-8")
    regra = css[css.index("#lateral {"):].split("}", 1)[0]
    assert "overflow-y: auto" in regra and "overflow: hidden" not in regra
    html = (ESTATICOS / "index.html").read_text(encoding="utf-8")
    assert 'data-janela="entalho"' in html and 'data-janela="imersivo"' in html
    assert "?janela=1" in Path(janelas.__file__).read_text(encoding="utf-8")


def test_instalar_janelas_usa_o_python_do_optimus(monkeypatch):
    rodados = []

    class R:
        returncode, stdout, stderr = 0, "", ""

    monkeypatch.setattr(janelas, "_pip", lambda cmd: rodados.append(cmd) or R())
    monkeypatch.setattr(janelas_qt, "qt_instalado", lambda: True)
    httpd, base = _subir()
    try:
        assert _req(base + "/api/janela", {"instalar": True})["ok"] is True
    finally:
        httpd.shutdown()
    assert rodados[0][:4] == [sys.executable, "-m", "pip", "install"]
    assert any(p.startswith("PyQt6-WebEngine") for p in rodados[0])


def test_hud_mostra_o_personagem_do_guarda_roupa():
    html = (ESTATICOS / "index.html").read_text(encoding="utf-8")
    assert 'id="hud-avatar"' in html and "/janelas.js" in html
    hoje = (ESTATICOS / "hoje.js").read_text(encoding="utf-8")
    assert 'getElementById("hud-avatar")' in hoje and "Hud.personagem(true)" in hoje


def test_criar_lembrete_pela_tela():
    import time

    httpd, base = _subir()
    try:
        d = _req(base + "/api/lembretes", {"texto": "Ligar para o João", "quando": time.time() + 3600,
                                           "repetir_minutos": 1440})
        assert d["ok"]
        lista = _req(base + "/api/lembretes")["lembretes"]
        assert any(x["texto"] == "Ligar para o João" and x["repetir_minutos"] == 1440 for x in lista)
        import urllib.error

        with pytest.raises(urllib.error.HTTPError):
            _req(base + "/api/lembretes", {"texto": "passado", "quando": time.time() - 3600})
    finally:
        httpd.shutdown()
