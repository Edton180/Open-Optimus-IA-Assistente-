"""Notificações de outros programas (WhatsApp, Telegram, e-mail...) no painel do Optimus.

Opt-in: só liga com [notificacoes] ativo = true, porque notificação é conteúdo pessoal.
Nada sai do PC; guardamos só as últimas na memória do programa.

- Linux: escuta o D-Bus de notificações (dbus-monitor, já vem no sistema).
- Windows: UserNotificationListener do Windows (pip install winrt-Windows.UI.Notifications
  winrt-Windows.UI.Notifications.Management); o Windows pede permissão na primeira vez.
- macOS: lê o banco da Central de Notificações do próprio usuário, só para leitura. O macOS só
  deixa com "Acesso Total ao Disco" dado ao Terminal/Optimus em Ajustes > Privacidade e
  Segurança; sem isso, dizemos na tela o que falta. A Apple pode mudar esse banco numa versão
  nova do macOS.
"""

from __future__ import annotations

import logging
import plistlib
import re
import sqlite3
import subprocess
import threading
import time
from collections import deque
from pathlib import Path
from typing import Any, Iterable

log = logging.getLogger(__name__)

_RECENTES: deque[dict[str, Any]] = deque(maxlen=40)
_THREAD: threading.Thread | None = None


def registrar(app: str, titulo: str, texto: str = "", quando: float | None = None) -> None:
    _RECENTES.append({"app": app.strip() or "?", "titulo": titulo.strip()[:120],
                      "texto": texto.strip()[:300], "quando": quando or time.time()})


def recentes(apps: Iterable[str] = (), limite: int = 10) -> list[dict[str, Any]]:
    filtro = [a.lower() for a in apps if a]
    itens = [n for n in _RECENTES if not filtro or any(f in n["app"].lower() for f in filtro)]
    return list(reversed(itens))[:limite]


def ler_dbus_monitor(linhas: Iterable[str]) -> Iterable[tuple[str, str, str]]:
    """Tira (app, título, texto) da saída do dbus-monitor para cada chamada Notify."""
    dentro, textos = False, []
    for linha in linhas:
        if "member=Notify" in linha:
            dentro, textos = True, []
            continue
        if not dentro:
            continue
        achado = re.match(r'\s*string "(.*)"\s*$', linha)
        if achado:
            textos.append(achado.group(1))
        # Notify(app_name, replaces_id, icon, summary, body, ...): strings 0, 2, 3, 4
        if len(textos) == 4:
            dentro = False
            yield textos[0], textos[2], textos[3]


def _linux() -> None:
    proc = subprocess.Popen(
        ["dbus-monitor", "--session", "interface='org.freedesktop.Notifications',member='Notify'"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    for app, titulo, texto in ler_dbus_monitor(proc.stdout or []):
        registrar(app, titulo, texto)


def bancos_mac() -> list[Path]:
    """Onde a Central de Notificações guarda o banco (macOS 15+ e versões anteriores)."""
    caminhos = [Path.home() / "Library/Group Containers/group.com.apple.usernoted/db2/db"]
    try:
        pasta = subprocess.run(["getconf", "DARWIN_USER_DIR"], capture_output=True, text=True,
                               timeout=3).stdout.strip()
        if pasta:
            caminhos.append(Path(pasta) / "com.apple.notificationcenter/db2/db")
    except (OSError, subprocess.SubprocessError):
        pass
    return caminhos


def ler_registro_mac(dados: bytes) -> tuple[str, str, str] | None:
    """(app, título, texto) de um registro do banco de notificações do macOS (plist binário)."""
    try:
        info = plistlib.loads(dados)
    except Exception:  # noqa: BLE001 - registro em formato desconhecido
        return None
    pedido = info.get("req") or {}
    titulo = str(pedido.get("titl") or "")
    texto = " ".join(str(pedido.get(k) or "") for k in ("subt", "body")).strip()
    if not (titulo or texto):
        return None
    app = str(info.get("app") or "?").rsplit(".", 1)[-1]
    return app, titulo, texto


def ler_novas_mac(banco: Path, ultimo: int) -> tuple[int, list[tuple[str, str, str]]]:
    """Registros com rec_id maior que `ultimo`. Abre o banco só para leitura."""
    con = sqlite3.connect(f"file:{banco}?mode=ro", uri=True, timeout=2)
    try:
        linhas = con.execute("SELECT rec_id, data FROM record WHERE rec_id > ? ORDER BY rec_id",
                             (ultimo,)).fetchall()
    finally:
        con.close()
    novas = [r for _, dados in linhas if dados and (r := ler_registro_mac(bytes(dados)))]
    return (linhas[-1][0] if linhas else ultimo), novas


def _mac() -> None:  # pragma: no cover - precisa do macOS
    banco = next((b for b in bancos_mac() if b.exists()), None)
    if banco is None:
        raise RuntimeError("banco da Central de Notificações não encontrado")
    # Começa do fim: só mostra o que chegar depois de ligar.
    ultimo, _ = ler_novas_mac(banco, 0)
    while True:
        time.sleep(4)
        ultimo, novas = ler_novas_mac(banco, ultimo)
        for app, titulo, texto in novas:
            registrar(app, titulo, texto)


def _windows() -> None:  # pragma: no cover - precisa do Windows
    import asyncio

    from winrt.windows.ui.notifications import NotificationKinds, KnownNotificationBindings
    from winrt.windows.ui.notifications.management import (
        UserNotificationListener, UserNotificationListenerAccessStatus)

    async def ciclo():
        ouvinte = UserNotificationListener.current
        if await ouvinte.request_access_async() != UserNotificationListenerAccessStatus.ALLOWED:
            log.info("O Windows não deu acesso às notificações.")
            return
        vistos: set[int] = set()
        while True:
            for n in await ouvinte.get_notifications_async(NotificationKinds.TOAST):
                if n.id in vistos:
                    continue
                vistos.add(n.id)
                visual = n.notification.visual.get_binding(KnownNotificationBindings.toast_generic)
                textos = [t.text for t in visual.get_text_elements()] if visual else []
                registrar(n.app_info.display_info.display_name, textos[0] if textos else "",
                          " ".join(textos[1:]))
            await asyncio.sleep(4)

    asyncio.run(ciclo())


def iniciar(config) -> str:
    """Liga a escuta em segundo plano. Devolve o que aconteceu (para mostrar na tela)."""
    global _THREAD
    if not config.get("notificacoes", "ativo", False):
        return "desligado"
    if _THREAD and _THREAD.is_alive():
        return "ligado"
    import shutil
    import sys

    if sys.platform.startswith("linux") and shutil.which("dbus-monitor"):
        alvo = _linux
    elif sys.platform == "win32":
        alvo = _windows
    elif sys.platform == "darwin":
        if not any(b.exists() for b in bancos_mac()):
            return ("sem acesso: dê 'Acesso Total ao Disco' ao Terminal (ou ao Optimus) em "
                    "Ajustes do Sistema > Privacidade e Segurança e reinicie o Optimus")
        alvo = _mac
    else:
        return "sem suporte neste sistema"

    def rodar():
        try:
            alvo()
        except Exception as erro:  # noqa: BLE001 - sem permissão, sem winrt...
            log.info("Escuta de notificações parou: %s", erro)

    _THREAD = threading.Thread(target=rodar, name="optimus-notificacoes", daemon=True)
    _THREAD.start()
    return "ligado"
