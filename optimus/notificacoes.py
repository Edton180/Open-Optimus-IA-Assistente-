"""Notificações de outros programas (WhatsApp, Telegram, e-mail...) no painel do Optimus.

Opt-in: só liga com [notificacoes] ativo = true, porque notificação é conteúdo pessoal.
Nada sai do PC; guardamos só as últimas na memória do programa.

- Linux: escuta o D-Bus de notificações (dbus-monitor, já vem no sistema).
- Windows: UserNotificationListener do Windows (pip install winrt-Windows.UI.Notifications
  winrt-Windows.UI.Notifications.Management); o Windows pede permissão na primeira vez.
- macOS: o sistema não deixa outro app ler as notificações; dizemos isso na tela.
"""

from __future__ import annotations

import logging
import re
import subprocess
import threading
import time
from collections import deque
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
