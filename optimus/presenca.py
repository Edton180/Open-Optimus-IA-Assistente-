"""Saber se o usuário está num jogo ou vídeo em tela cheia, para o Optimus não atrapalhar.

Windows: compara a janela da frente com o tamanho do monitor (API do Windows via ctypes).
Linux (X11): pergunta ao gerenciador de janelas pelo estado _NET_WM_STATE_FULLSCREEN (xprop).
macOS: pergunta ao System Events (AXFullScreen); precisa da permissão de Acessibilidade.
Wayland: sem forma confiável, então responde False.
"""

from __future__ import annotations

import shutil
import subprocess
import sys


def _windows() -> bool:
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32  # type: ignore[attr-defined]
    janela = user32.GetForegroundWindow()
    if not janela or janela in (user32.GetDesktopWindow(), user32.GetShellWindow()):
        return False
    caixa = wintypes.RECT()
    user32.GetWindowRect(janela, ctypes.byref(caixa))

    class MonitorInfo(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                    ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]

    info = MonitorInfo()
    info.cbSize = ctypes.sizeof(MonitorInfo)
    monitor = user32.MonitorFromWindow(janela, 2)  # MONITOR_DEFAULTTONEAREST
    if not user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
        return False
    m = info.rcMonitor
    return (caixa.left <= m.left and caixa.top <= m.top and caixa.right >= m.right
            and caixa.bottom >= m.bottom)


def _linux(executar=subprocess.run) -> bool:
    if not shutil.which("xprop"):
        return False
    ativo = executar(["xprop", "-root", "_NET_ACTIVE_WINDOW"], capture_output=True, text=True,
                     timeout=2).stdout
    janela = ativo.strip().split()[-1] if ativo.strip() else ""
    if not janela.startswith("0x") or janela == "0x0":
        return False
    estado = executar(["xprop", "-id", janela, "_NET_WM_STATE"], capture_output=True,
                      text=True, timeout=2).stdout
    return "_NET_WM_STATE_FULLSCREEN" in estado


def _mac(executar=subprocess.run) -> bool:
    """Pergunta ao System Events se a janela da frente está em tela cheia (precisa da permissão
    de Acessibilidade; sem ela, o osascript falha e tratamos como 'não está')."""
    script = ('tell application "System Events" to tell (first process whose frontmost is true) '
              'to get value of attribute "AXFullScreen" of window 1')
    r = executar(["osascript", "-e", script], capture_output=True, text=True, timeout=2)
    return r.returncode == 0 and r.stdout.strip().lower() == "true"


def em_tela_cheia() -> bool:
    try:
        if sys.platform == "win32":
            return _windows()
        if sys.platform.startswith("linux"):
            return _linux()
        if sys.platform == "darwin":
            return _mac()
    except Exception:  # noqa: BLE001 - sem tela, sem X, API indisponível
        return False
    return False
