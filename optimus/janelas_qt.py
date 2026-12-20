"""Janelas do Optimus integradas ao sistema, feitas com Qt (PyQt6 + QtWebEngine, GPL/comercial
da Riverbank; instalado à parte pelo usuário, como o pywebview).

Um só processo ("anfitrião") guarda todas as janelas: o Topo, o Imersivo e quantos widgets
o usuário quiser. Assim aparece um processo só, sem ícone no dock (janelas tipo ferramenta),
e a memória do navegador embutido é paga uma vez.

- Topo: pílula sem moldura, sempre por cima, centralizada no alto da tela; cresce ao passar
  o mouse (a página avisa pelo título: "optimus:aberta" / "optimus:fechada").
- Widgets: sem moldura, arrastáveis com o mouse; a posição fica salva.
- Imersivo: tela cheia; Esc fecha ("optimus:fechar").
- Botão direito em qualquer janela: Fechar.

O servidor pede janelas gravando um arquivo em <pasta_base>/janelas/pedidos/; o anfitrião
lê a pasta a cada 0,4 s. Se o anfitrião não estiver rodando, `pedir()` o inicia.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import uuid
from pathlib import Path

from optimus.config import pasta_base

ENTALHO_FECHADO = (320, 48)
ENTALHO_ABERTO = (520, 420)
WIDGET = (280, 200)
TIPOS = ("entalho", "imersivo", "widget")


def pasta() -> Path:
    p = pasta_base() / "janelas"
    (p / "pedidos").mkdir(parents=True, exist_ok=True)
    return p


def qt_instalado() -> bool:
    from optimus.pacotes import modulo_instalado

    return modulo_instalado("PyQt6") and modulo_instalado("PyQt6.QtWebEngineWidgets")


def _anfitriao_vivo() -> bool:
    try:
        pid = int((pasta() / "anfitriao.pid").read_text())
        import psutil

        return psutil.pid_exists(pid) and "optimus" in " ".join(psutil.Process(pid).cmdline())
    except Exception:  # noqa: BLE001 - sem arquivo, pid reaproveitado, sem permissão
        return False


def ambiente() -> dict[str, str]:
    env = dict(os.environ)
    # No GNOME/KDE com Wayland a janela não pode se posicionar nem ficar por cima sozinha;
    # pelo XWayland (xcb) ela pode. Sem X (Wayland puro), fica o padrão do Qt.
    if sys.platform.startswith("linux") and env.get("WAYLAND_DISPLAY") and env.get("DISPLAY"):
        env["QT_QPA_PLATFORM"] = "xcb"
    return env


def falta_no_sistema() -> str:
    """O Qt 6.5+ no X11/XWayland precisa da libxcb-cursor (falta em parte dos Ubuntu)."""
    if not sys.platform.startswith("linux") or not os.environ.get("DISPLAY"):
        return ""
    import ctypes.util

    if ctypes.util.find_library("xcb-cursor"):
        return ""
    return "sudo apt install libxcb-cursor0"


def pedir(tipo: str, base: str, widget: str = "tarefas", lancar=subprocess.Popen) -> None:
    """Pede uma janela ao anfitrião; inicia o anfitrião se ele não estiver rodando.
    Levanta RuntimeError com o comando que falta quando o sistema não tem a biblioteca."""
    if tipo not in TIPOS:
        raise ValueError("janela desconhecida")
    falta = falta_no_sistema()
    if falta:
        raise RuntimeError(falta)
    pedido = {"tipo": tipo, "widget": widget, "base": base.rstrip("/"), "quando": time.time()}
    destino = pasta() / "pedidos" / f"{time.time_ns()}-{uuid.uuid4().hex[:6]}.json"
    temporario = destino.with_suffix(".tmp")
    temporario.write_text(json.dumps(pedido), encoding="utf-8")
    temporario.replace(destino)  # o anfitrião nunca lê um pedido pela metade
    if _anfitriao_vivo():
        return
    log = pasta_base() / "logs"
    log.mkdir(parents=True, exist_ok=True)
    saida = open(log / "janelas.log", "ab")  # noqa: SIM115 - fica com o processo filho
    opcoes: dict = {"stdin": subprocess.DEVNULL, "stdout": saida, "stderr": subprocess.STDOUT,
                    "env": ambiente()}
    if sys.platform == "win32":
        opcoes["creationflags"] = getattr(subprocess, "DETACHED_PROCESS", 0)
    else:
        opcoes["start_new_session"] = True
    try:
        lancar([sys.executable, "-m", "optimus", "janelas-anfitriao"], **opcoes)
    finally:
        saida.close()


# ------------------------------------------------------------------------- o anfitrião
def _posicoes() -> dict:
    try:
        return json.loads((pasta() / "posicoes.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _salvar_posicao(chave: str, x: int, y: int) -> None:
    dados = _posicoes()
    dados[chave] = [x, y]
    try:
        (pasta() / "posicoes.json").write_text(json.dumps(dados), encoding="utf-8")
    except OSError:
        pass


def rodar_anfitriao() -> int:  # pragma: no cover - precisa de tela; testado à mão no Xvfb
    from PyQt6.QtCore import QEvent, QObject, QPoint, Qt, QTimer, QUrl
    from PyQt6.QtGui import QAction, QColor, QIcon
    from PyQt6.QtWebEngineWidgets import QWebEngineView
    from PyQt6.QtWidgets import QApplication, QMenu

    (pasta() / "anfitriao.pid").write_text(str(os.getpid()))
    app = QApplication(sys.argv[:1])
    app.setApplicationName("Optimus")
    app.setDesktopFileName("optimus")
    app.setQuitOnLastWindowClosed(False)  # quem decide é a contagem abaixo
    icone = Path(__file__).parent / "web" / "static" / "emblema.png"
    if icone.is_file():
        app.setWindowIcon(QIcon(str(icone)))
    janelas: list[QWebEngineView] = []

    class Arrastar(QObject):
        """Arrasta a janela sem moldura com o botão esquerdo; clique curto continua clique."""

        def __init__(self, janela, chave):
            super().__init__(janela)
            self.janela, self.chave, self.inicio = janela, chave, None

        def eventFilter(self, _obj, ev):  # nome do Qt
            if ev.type() == QEvent.Type.MouseButtonPress and ev.button() == Qt.MouseButton.LeftButton:
                self.inicio = ev.globalPosition().toPoint()
            elif ev.type() == QEvent.Type.MouseMove and self.inicio is not None:
                if (ev.globalPosition().toPoint() - self.inicio).manhattanLength() > 6:
                    self.inicio = None
                    alca = self.janela.windowHandle()
                    if alca is not None:
                        alca.startSystemMove()
                    return True
            elif ev.type() == QEvent.Type.MouseButtonRelease:
                self.inicio = None
                if self.chave:
                    p = self.janela.pos()
                    _salvar_posicao(self.chave, p.x(), p.y())
            return False

    def tela():
        return app.primaryScreen().availableGeometry()

    def ao_fechar(janela):
        if janela in janelas:
            janelas.remove(janela)
        if not janelas:
            app.quit()

    def nova(url: str, flags, tamanho, chave: str | None):
        v = QWebEngineView()
        v.setWindowFlags(flags)
        v.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        v.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        v.setStyleSheet("background: transparent")
        v.page().setBackgroundColor(QColor(0, 0, 0, 0))
        v.resize(*tamanho)
        v.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

        def menu(pos):
            m = QMenu(v)
            fechar = QAction("Fechar", m)
            fechar.triggered.connect(v.close)
            m.addAction(fechar)
            m.exec(v.mapToGlobal(pos))

        v.customContextMenuRequested.connect(menu)
        v.destroyed.connect(lambda *_: ao_fechar(v))
        v.load(QUrl(url))
        janelas.append(v)
        return v

    def abrir(pedido: dict) -> None:
        base, tipo = pedido["base"], pedido["tipo"]
        ferramenta = Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint  # sem ícone no dock
        if tipo == "entalho":
            for v in janelas:  # um Topo só
                if getattr(v, "optimus_tipo", "") == "entalho":
                    v.raise_()
                    return
            v = nova(base + "/entalho.html?janela=1",
                     ferramenta | Qt.WindowType.WindowStaysOnTopHint, ENTALHO_FECHADO, None)

            def centralizar(w, h):
                g = tela()
                v.setGeometry(g.x() + (g.width() - w) // 2, g.y(), w, h)

            def titulo(t):
                if t == "optimus:aberta":
                    centralizar(*ENTALHO_ABERTO)
                elif t == "optimus:fechada":
                    centralizar(*ENTALHO_FECHADO)

            v.titleChanged.connect(titulo)
            centralizar(*ENTALHO_FECHADO)
        elif tipo == "imersivo":
            v = nova(base + "/imersivo.html?janela=1", Qt.WindowType.FramelessWindowHint
                     | Qt.WindowType.WindowStaysOnTopHint, (1280, 800), None)
            v.titleChanged.connect(lambda t: v.close() if t == "optimus:fechar" else None)
            v.optimus_tipo = tipo
            v.showFullScreen()
            return
        else:
            nome = pedido.get("widget") or "tarefas"
            chave = f"widget:{nome}"
            v = nova(f"{base}/widget.html?tipo={nome}&janela=1", ferramenta, WIDGET, chave)
            salvo = _posicoes().get(chave)
            if salvo:
                v.move(QPoint(*salvo))
            else:  # empilha à direita
                g = tela()
                n = sum(1 for j in janelas if getattr(j, "optimus_tipo", "") == "widget")
                v.move(g.right() - WIDGET[0] - 24, g.y() + 24 + n * (WIDGET[1] + 16))
            filtro = Arrastar(v, chave)
            v.focusProxy() and v.focusProxy().installEventFilter(filtro)
            v.loadFinished.connect(lambda *_: v.focusProxy() and v.focusProxy().installEventFilter(filtro))
        v.optimus_tipo = tipo
        v.show()

    def ler_pedidos():
        for arquivo in sorted((pasta() / "pedidos").glob("*.json")):
            try:
                pedido = json.loads(arquivo.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                pedido = None
            arquivo.unlink(missing_ok=True)
            if pedido and pedido.get("tipo") in TIPOS and time.time() - pedido.get("quando", 0) < 60:
                abrir(pedido)

    relogio = QTimer()
    relogio.timeout.connect(ler_pedidos)
    relogio.start(400)
    ler_pedidos()
    if not janelas:  # iniciado sem pedido: espera um pouco e sai se nada chegar
        QTimer.singleShot(15000, lambda: None if janelas else app.quit())
    try:
        return app.exec()
    finally:
        (pasta() / "anfitriao.pid").unlink(missing_ok=True)
