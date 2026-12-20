"""Janelas do Optimus fora do navegador: entalho no topo da tela, widgets e modo imersivo.

Usa o pywebview (licença BSD; `pip install "optimus-assistente[janela]"`), que abre a própria
interface web do Optimus numa janela sem borda. Sem o pywebview, abre a mesma página no
navegador. Se a interface do Optimus ainda não estiver rodando, sobe junto, só neste PC.

    optimus entalho                 ilha no topo da tela; abre ao passar o mouse
    optimus widget clima --tamanho m
    optimus imersivo                tela cheia com o personagem grande e os painéis
"""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import webbrowser

from optimus import config as cfg

TAMANHOS = {"p": (200, 140), "m": (280, 200), "g": (380, 300)}
WIDGETS = ("relogio", "clima", "agenda", "tarefas", "notas", "pc")
ENTALHO_FECHADO = (320, 48)
ENTALHO_ABERTO = (520, 420)


def _porta_aberta(porta: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", porta)) == 0


def garantir_servidor(config=None) -> str:
    """Endereço da interface local; sobe o servidor em segundo plano se precisar."""
    if os.environ.get("OPTIMUS_URL_BASE"):  # aberto pelo próprio painel: usa o servidor dele
        return os.environ["OPTIMUS_URL_BASE"].rstrip("/")
    config = config or cfg.carregar()
    porta = int(config.get("web", "porta", 8765) or 8765)
    if not _porta_aberta(porta):
        from optimus.web.server import iniciar

        threading.Thread(target=iniciar, kwargs={"host": "127.0.0.1", "porta": porta,
                                                 "abrir_navegador": False},
                         daemon=True, name="optimus-web").start()
        for _ in range(100):
            if _porta_aberta(porta):
                break
            time.sleep(0.1)
    return f"http://127.0.0.1:{porta}"


NAVEGADORES = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
               "microsoft-edge", "microsoft-edge-stable", "brave-browser", "msedge", "chrome")
CAMINHOS_NAVEGADOR = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
)


def lancar(comando: list[str], **opcoes) -> None:
    """Abre um programa solto deste processo (ponto de troca nos testes)."""
    subprocess.Popen(comando, **opcoes)


def navegador_app() -> str | None:
    """Chrome, Edge, Chromium ou Brave: abrem uma página como janela própria (--app)."""
    for nome in NAVEGADORES:
        caminho = shutil.which(nome)
        if caminho:
            return caminho
    return next((c for c in CAMINHOS_NAVEGADOR if os.path.isfile(c)), None)


def abrir_como_app(url: str, largura: int, altura: int, x: int | None = None, y: int = 0,
                   tela_cheia: bool = False) -> bool:
    """Sem o pywebview: janela sem barra de endereço do Chrome/Edge (modo aplicativo)."""
    binario = navegador_app()
    if not binario:
        return False
    comando = [binario, f"--app={url}", f"--window-size={largura},{altura}"]
    if x is not None:
        comando.append(f"--window-position={x},{y}")
    if tela_cheia:
        comando.append("--start-fullscreen")
    opcoes: dict = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL,
                    "stderr": subprocess.DEVNULL}
    if sys.platform == "win32":
        opcoes["creationflags"] = getattr(subprocess, "DETACHED_PROCESS", 0)
    else:
        opcoes["start_new_session"] = True
    try:
        lancar(comando, **opcoes)
    except OSError:
        return False
    return True


def webview_instalado() -> bool:
    from optimus.pacotes import modulo_instalado

    return modulo_instalado("webview")


def pacotes_janelas() -> list[str]:
    # Qt com navegador embutido: mesma janela em Linux, Windows e macOS, sem sudo.
    return ["PyQt6>=6.5", "PyQt6-WebEngine>=6.5"]


def _pip(comando: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(comando, capture_output=True, text=True, timeout=1200, check=False)


def instalar_webview() -> dict:
    """Instala o Qt no Python do Optimus: widgets e ilha viram janelas do sistema."""
    comando = [sys.executable, "-m", "pip", "install", "--disable-pip-version-check",
               *pacotes_janelas()]
    try:
        r = _pip(comando)
    except (OSError, subprocess.TimeoutExpired) as erro:
        return {"ok": False, "erro": f"Não consegui instalar: {erro}"}
    if r.returncode != 0:
        fim = (r.stderr or r.stdout or "").strip().splitlines()[-3:]
        return {"ok": False, "erro": "O pip recusou: " + " ".join(fim)}
    from optimus.janelas_qt import qt_instalado

    return {"ok": qt_instalado(), "mensagem": "Janelas do sistema instaladas."}


def _webview():
    try:
        import webview  # type: ignore[import-not-found]
    except ImportError:
        return None
    return webview


def _esconder_em_tela_cheia(janela, config) -> None:
    """Some em jogo ou vídeo em tela cheia e volta depois (a própria janela não conta)."""
    if not config.get("presenca", "silencio_tela_cheia", True):
        return
    from optimus.presenca import em_tela_cheia

    def ciclo():
        escondida = False
        while True:
            time.sleep(2)
            cheia = em_tela_cheia()
            if cheia and not escondida:
                janela.hide()
                escondida = True
            elif not cheia and escondida:
                janela.show()
                escondida = False

    threading.Thread(target=ciclo, daemon=True, name="entalho-tela-cheia").start()


class _ApiEntalho:
    """Chamado pelo JavaScript da página (window.pywebview.api)."""

    def __init__(self) -> None:
        self.janela = None
        self.largura_tela = 0

    def tamanho(self, aberto: bool) -> None:
        if not self.janela:
            return
        w, h = ENTALHO_ABERTO if aberto else ENTALHO_FECHADO
        self.janela.resize(w, h)
        if self.largura_tela:
            self.janela.move(max(0, (self.largura_tela - w) // 2), 0)

    def fechar(self) -> None:
        if self.janela:
            self.janela.destroy()


def _largura_tela(webview) -> int:
    try:
        return int(webview.screens[0].width)
    except Exception:  # noqa: BLE001
        return 0


def _pelo_qt(tipo: str, base: str, widget: str = "tarefas") -> bool:
    from optimus import janelas_qt

    if not janelas_qt.qt_instalado():
        return False
    janelas_qt.pedir(tipo, base, widget)
    return True


def abrir_entalho() -> int:
    config = cfg.carregar()
    base = garantir_servidor(config)
    if _pelo_qt("entalho", base):
        return 0
    webview = _webview()
    if webview is None:
        webbrowser.open(base + "/entalho.html")
        print("Para o entalho flutuar no topo da tela, instale: pip install pywebview")
        return 0
    api = _ApiEntalho()
    api.largura_tela = _largura_tela(webview)
    w, h = ENTALHO_FECHADO
    janela = webview.create_window(
        "Optimus", base + "/entalho.html?janela=1", width=w, height=h,
        x=max(0, (api.largura_tela - w) // 2) if api.largura_tela else None, y=0,
        frameless=True, on_top=True, transparent=True, easy_drag=True, resizable=False,
        js_api=api)
    api.janela = janela
    _esconder_em_tela_cheia(janela, config)
    webview.start()
    return 0


def abrir_widget(tipo: str, tamanho: str = "m") -> int:
    if tipo not in WIDGETS:
        print(f"Widgets: {', '.join(WIDGETS)}")
        return 1
    base = garantir_servidor()
    if _pelo_qt("widget", base, tipo):
        return 0
    url = f"{base}/widget.html?tipo={tipo}"
    webview = _webview()
    if webview is None:
        webbrowser.open(url)
        print("Para o widget ficar na área de trabalho, instale: pip install pywebview")
        return 0
    w, h = TAMANHOS.get(tamanho, TAMANHOS["m"])
    webview.create_window(f"Optimus · {tipo}", url, width=w, height=h, frameless=True,
                          transparent=True, easy_drag=True, resizable=True)
    webview.start()
    return 0


def abrir_imersivo() -> int:
    base = garantir_servidor()
    if _pelo_qt("imersivo", base):
        return 0
    url = base + "/imersivo.html"
    webview = _webview()
    if webview is None:
        webbrowser.open(url)
        return 0
    api = _ApiEntalho()
    api.janela = webview.create_window("Optimus · imersivo", url, fullscreen=True, js_api=api)
    webview.start()
    return 0
