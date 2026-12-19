"""Extras do PC: volume por programa, atalhos de voz e gravação de tela.

- Volume por programa: Linux (PulseAudio/PipeWire via pactl) e Windows (pycaw, opcional).
  No macOS o sistema não expõe volume por app sem extensões de terceiros: dizemos isso.
- Atalhos de voz: frases suas ligadas a teclas, em [[atalhos_voz]] (frase, teclas).
- Gravação de tela: ffmpeg (do sistema ou do imageio-ffmpeg), salva em Vídeos/Optimus.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import time
from pathlib import Path

from optimus.safety import MODERADO
from optimus.tools.base import ferramenta, numero, sistema, texto
from optimus.tools.utilitarios import _normal


# --------------------------------------------------------------------------- volume por app
def apps_com_som_linux(executar=subprocess.run) -> list[dict]:
    """Lê `pactl list sink-inputs` e devolve [{id, nome, volume}]."""
    saida = executar(["pactl", "list", "sink-inputs"], capture_output=True, text=True,
                     check=False).stdout
    apps, atual = [], None
    for linha in saida.splitlines():
        linha = linha.strip()
        achado = re.match(r"Sink Input #(\d+)", linha)
        if achado:
            atual = {"id": achado.group(1), "nome": "", "volume": None}
            apps.append(atual)
        elif atual is not None and linha.startswith("Volume:") and atual["volume"] is None:
            pct = re.search(r"(\d+)%", linha)
            atual["volume"] = int(pct.group(1)) if pct else None
        elif atual is not None and linha.startswith("application.name") and not atual["nome"]:
            atual["nome"] = linha.split("=", 1)[1].strip().strip('"')
    return apps


def _sessoes_windows():
    from pycaw.pycaw import AudioUtilities  # type: ignore[import-not-found]

    for sessao in AudioUtilities.GetAllSessions():
        if sessao.Process:
            yield sessao.Process.name().removesuffix(".exe"), sessao.SimpleAudioVolume


@ferramenta(
    "volume_programa",
    "Volume de um programa só ('abaixa o Spotify para 30', 'muta o Discord'). Sem programa, "
    "lista quem está tocando som. Linux e Windows.",
    {"programa": texto("Nome do programa, ex.: spotify, chrome, discord"),
     "valor": numero("Volume de 0 a 100 (vazio com mudo=false: só listar)"),
     "mudo": {"type": "boolean", "description": "true para mutar, false para desmutar"}},
    grupo="controle", obrigatorios=[],
)
def volume_programa(ctx, programa: str = "", valor: int | None = None, mudo: bool | None = None,
                    executar=subprocess.run):
    so = sistema()
    alvo = _normal(programa or "")
    if so == "linux":
        if not shutil.which("pactl") and executar is subprocess.run:
            return {"erro": "Preciso do pactl (PulseAudio ou PipeWire) para isso."}
        apps = apps_com_som_linux(executar)
        if not alvo:
            return {"tocando": [{"nome": a["nome"], "volume": a["volume"]} for a in apps]}
        achados = [a for a in apps if alvo in _normal(a["nome"])]
        if not achados:
            return {"erro": f"'{programa}' não está tocando som agora. Tocando: "
                            + (", ".join(a["nome"] for a in apps) or "nada")}
        for a in achados:
            if mudo is not None:
                executar(["pactl", "set-sink-input-mute", a["id"], "1" if mudo else "0"],
                         check=False)
            if valor is not None:
                executar(["pactl", "set-sink-input-volume", a["id"],
                          f"{max(0, min(150, int(valor)))}%"], check=False)
        return {"mensagem": f"{achados[0]['nome']}: " + (
            "mudo" if mudo else f"{valor}%" if valor is not None else "desmutado")}
    if so == "windows":
        try:
            sessoes = list(_sessoes_windows())
        except ImportError:
            return {"erro": "Instale o controle por programa: pip install pycaw"}
        if not alvo:
            return {"tocando": [{"nome": n, "volume": round(v.GetMasterVolume() * 100)}
                                for n, v in sessoes]}
        achados = [(n, v) for n, v in sessoes if alvo in _normal(n)]
        if not achados:
            return {"erro": f"'{programa}' não está tocando som agora."}
        for _, vol in achados:
            if mudo is not None:
                vol.SetMute(1 if mudo else 0, None)
            if valor is not None:
                vol.SetMasterVolume(max(0, min(100, int(valor))) / 100, None)
        return {"mensagem": f"{achados[0][0]} ajustado."}
    return {"erro": "Volume por programa funciona no Windows e no Linux. No macOS o sistema "
                    "não oferece isso sem instalar extensões de áudio de terceiros."}


# --------------------------------------------------------------------------- atalhos de voz
def achar_atalho(atalhos: list[dict], frase: str) -> dict | None:
    alvo = _normal(frase or "")
    if not alvo:
        return None
    for item in atalhos:
        if _normal(str(item.get("frase", ""))) == alvo:
            return item
    return next((i for i in atalhos if _normal(str(i.get("frase", ""))) in alvo), None)


@ferramenta(
    "atalho_de_voz",
    "Roda um atalho de teclado que a pessoa ligou a uma frase ('modo reunião' aperta "
    "ctrl+alt+m). Sem frase, lista os atalhos. Cadastro em [[atalhos_voz]] no config: "
    "frase e teclas (ex.: 'ctrl+shift+m').",
    {"frase": texto("A frase dita")},
    grupo="teclado_mouse", risco=MODERADO, obrigatorios=[],
)
def atalho_de_voz(ctx, frase: str = "", apertar=None):
    atalhos = ctx.config.dados.get("atalhos_voz") or []
    if not frase:
        return {"atalhos": [{"frase": a.get("frase"), "teclas": a.get("teclas")}
                            for a in atalhos]}
    item = achar_atalho(atalhos, frase)
    if not item:
        return {"erro": f"Não tenho atalho para '{frase}'. Cadastre em [[atalhos_voz]]."}
    if apertar is None:
        from optimus.tools.desktop import teclas

        teclas(ctx, item["teclas"])
    else:
        apertar(item["teclas"])
    return {"mensagem": f"Feito: {item['frase']} ({item['teclas']})."}


# --------------------------------------------------------------------------- gravar tela
_GRAVACAO: dict = {}


def comando_gravacao(ffmpeg: str, so: str, destino: Path, fps: int = 20,
                     tela: str = ":0.0") -> list[str]:
    if so == "windows":
        entrada = ["-f", "gdigrab", "-framerate", str(fps), "-i", "desktop"]
    elif so == "macos":
        entrada = ["-f", "avfoundation", "-framerate", str(fps), "-i", "1:none"]
    else:
        entrada = ["-f", "x11grab", "-framerate", str(fps), "-i", tela]
    return [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", *entrada,
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(destino)]


@ferramenta(
    "gravar_tela",
    "Grava a tela em vídeo: 'iniciar' e 'parar'. O arquivo vai para Vídeos/Optimus.",
    {"acao": texto("iniciar | parar | ver")},
    grupo="teclado_mouse", risco=MODERADO, obrigatorios=["acao"],
)
def gravar_tela(ctx, acao: str = "iniciar", abrir=subprocess.Popen):
    import os

    acao = (acao or "iniciar").lower()
    proc = _GRAVACAO.get("proc")
    if acao == "ver":
        return {"gravando": bool(proc and proc.poll() is None),
                "arquivo": _GRAVACAO.get("arquivo")}
    if acao == "parar":
        if not proc or proc.poll() is not None:
            return {"erro": "Não estou gravando."}
        try:
            proc.communicate(b"q", timeout=10)  # 'q' fecha o vídeo direito
        except Exception:  # noqa: BLE001
            proc.kill()
        _GRAVACAO.pop("proc", None)
        return {"mensagem": "Gravação salva.", "arquivo": _GRAVACAO.get("arquivo")}
    if proc and proc.poll() is None:
        return {"erro": "Já estou gravando. Diga 'parar gravação'."}
    so = sistema()
    if so == "android":
        return {"erro": "No Android use o gravador de tela do próprio sistema."}
    from optimus.estudio.audio import ErroEstudio, ffmpeg

    try:
        exe = ffmpeg()
    except ErroEstudio as erro:
        return {"erro": str(erro)}
    pasta = Path.home() / ("Videos" if (Path.home() / "Videos").exists() else "Vídeos") / "Optimus"
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / time.strftime("tela-%Y-%m-%d-%H%M%S.mp4")
    tela = os.environ.get("DISPLAY", ":0") + ".0" if so == "linux" else ""
    _GRAVACAO["proc"] = abrir(comando_gravacao(exe, so, destino, tela=tela),
                              stdin=subprocess.PIPE)
    _GRAVACAO["arquivo"] = str(destino)
    return {"mensagem": "Gravando a tela. Diga 'parar gravação' quando terminar.",
            "arquivo": str(destino)}
