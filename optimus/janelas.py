"""Janelas do Optimus fora do navegador: entalho no topo da tela, widgets e modo imersivo.

Usa o pywebview (licença BSD; `pip install "optimus-assistente[janela]"`), que abre a própria
interface web do Optimus numa janela sem borda. Sem o pywebview, abre a mesma página no
navegador. Se a interface do Optimus ainda não estiver rodando, sobe junto, só neste PC.

    optimus entalho                 ilha no topo da tela; abre ao passar o mouse
    optimus widget clima --tamanho m
    optimus imersivo                tela cheia com o personagem grande e os painéis
"""

from __future__ import annotations

import socket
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


def abrir_entalho() -> int:
    config = cfg.carregar()
    base = garantir_servidor(config)
    webview = _webview()
    if webview is None:
        webbrowser.open(base + "/entalho.html")
        print("Para o entalho flutuar no topo da tela, instale: pip install pywebview")
        return 0
    api = _ApiEntalho()
    api.largura_tela = _largura_tela(webview)
    w, h = ENTALHO_FECHADO
    janela = webview.create_window(
        "Optimus", base + "/entalho.html", width=w, height=h,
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
    url = base + "/imersivo.html"
    webview = _webview()
    if webview is None:
        webbrowser.open(url)
        return 0
    api = _ApiEntalho()
    api.janela = webview.create_window("Optimus · imersivo", url, fullscreen=True, js_api=api)
    webview.start()
    return 0
