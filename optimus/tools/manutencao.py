"""Deixar o PC mais rápido: examinar, limpar temporários e controlar a inicialização.

Tudo pede "sim" antes de mudar algo (risco crítico) e o que dá para desfazer, desfaz:
programas tirados da inicialização vão para uma pasta de reserva com um manifesto e voltam
com `inicializacao_reativar`. Também tem o alerta automático de PC no limite (CPU, memória
e disco), usado pelo laço de avisos do app.
"""

from __future__ import annotations

import json
import re
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from optimus.config import pasta_base
from optimus.safety import CRITICO, LIVRE
from optimus.tools.base import ferramenta, numero, sistema, texto
from optimus.hardware import uso_cpu


# --------------------------------------------------------------------------- alerta de limite
class AlertaRecursos:
    """Avisa quando o PC passa do limite. CPU precisa ficar alta em 2 passadas seguidas
    (evita alarme por um pico de um segundo). Cada tipo só repete depois do intervalo."""

    def __init__(self) -> None:
        self._ultimo: dict[str, float] = {}
        self._cpu_alta = 0

    def verificar(self, config, medir=None) -> list[dict[str, Any]]:
        if not config.get("alertas", "ativo", True):
            return []
        medidas = (medir or _medir)()
        limites = {"cpu": float(config.get("alertas", "cpu", 90) or 90),
                   "ram": float(config.get("alertas", "ram", 90) or 90),
                   "disco": float(config.get("alertas", "disco", 95) or 95)}
        intervalo = float(config.get("alertas", "intervalo_min", 30) or 30) * 60
        self._cpu_alta = self._cpu_alta + 1 if medidas["cpu"] >= limites["cpu"] else 0
        estourados = [k for k in ("ram", "disco") if medidas[k] >= limites[k]]
        if self._cpu_alta >= 2:
            estourados.insert(0, "cpu")
        agora, avisos = time.time(), []
        nomes = {"cpu": "o processador", "ram": "a memória", "disco": "o disco"}
        for tipo in estourados:
            if agora - self._ultimo.get(tipo, 0) < intervalo:
                continue
            self._ultimo[tipo] = agora
            texto_aviso = f"Atenção: {nomes[tipo]} está em {medidas[tipo]:.0f}%."
            if tipo == "disco":
                texto_aviso += " Posso limpar os arquivos temporários se você quiser."
            elif medidas.get("top"):
                texto_aviso += f" Quem mais usa: {medidas['top']}."
            avisos.append({"tipo": "alerta_pc", "recurso": tipo, "valor": medidas[tipo],
                           "texto": texto_aviso})
        return avisos


def _medir() -> dict[str, Any]:
    import psutil

    top = ""
    try:
        procs = sorted(psutil.process_iter(["name", "memory_percent"]),
                       key=lambda p: p.info.get("memory_percent") or 0, reverse=True)
        top = procs[0].info.get("name") or "" if procs else ""
    except Exception:  # noqa: BLE001 - processos somem durante a leitura
        pass
    return {"cpu": uso_cpu(),
            "ram": psutil.virtual_memory().percent,
            "disco": psutil.disk_usage(str(Path.home().anchor or "/")).percent,
            "top": top}


# --------------------------------------------------------------------------- temporários
def pastas_temporarias() -> list[Path]:
    pastas = [Path(tempfile.gettempdir())]
    if sistema() == "linux":
        pastas.append(Path.home() / ".cache" / "thumbnails")
    elif sistema() == "macos":
        pastas.append(Path.home() / "Library" / "Caches")
    vistas, saida = set(), []
    for p in pastas:
        r = p.resolve()
        if r not in vistas and r.is_dir():
            vistas.add(r)
            saida.append(r)
    return saida


def _velhos(pasta: Path, horas: float):
    limite = time.time() - horas * 3600
    for raiz, _dirs, arquivos in os.walk(pasta, onerror=lambda e: None):
        for nome in arquivos:
            caminho = Path(raiz) / nome
            try:
                info = caminho.lstat()
                if info.st_mtime < limite:
                    yield caminho, info.st_size
            except OSError:
                continue


def _mb(b: float) -> float:
    return round(b / 1024 / 1024, 1)


@ferramenta(
    "pc_examinar",
    "Examina o PC para deixá-lo mais rápido: quanto espaço os temporários ocupam, uso de "
    "CPU/memória/disco, os programas que mais pesam e o que abre junto com o sistema. "
    "Só olha, não muda nada.",
    {}, grupo="sistema", risco=LIVRE,
)
def pc_examinar(ctx):
    import psutil

    temporarios = []
    for pasta in pastas_temporarias():
        total = sum(t for _c, t in _velhos(pasta, 24))
        temporarios.append({"pasta": str(pasta), "liberavel_mb": _mb(total)})
    procs = []
    for p in psutil.process_iter(["name", "memory_percent"]):
        procs.append(p.info)
    procs.sort(key=lambda i: i.get("memory_percent") or 0, reverse=True)
    inicio = listar_inicializacao()
    liberavel = sum(t["liberavel_mb"] for t in temporarios)
    return {"temporarios": temporarios, "liberavel_mb": round(liberavel, 1),
            "cpu_pct": psutil.cpu_percent(interval=0.3),
            "ram_pct": psutil.virtual_memory().percent,
            "disco_pct": psutil.disk_usage(str(Path.home().anchor or "/")).percent,
            "mais_pesados": [{"nome": i.get("name"), "memoria_pct": round(i.get(
                "memory_percent") or 0, 1)} for i in procs[:8]],
            "inicializacao": inicio,
            "sugestao": (f"Posso apagar {liberavel:.0f} MB de temporários com mais de 1 dia"
                         if liberavel >= 1 else "Os temporários já estão limpos") +
                        f" e você tem {len(inicio)} programas abrindo com o sistema."}


@ferramenta(
    "pc_limpar_temporarios",
    "Apaga arquivos temporários antigos (padrão: com mais de 24 horas). Arquivos em uso são "
    "pulados. Pede confirmação.",
    {"horas": numero("Só apaga o que não muda há mais de N horas (padrão 24)")},
    grupo="sistema", risco=CRITICO, obrigatorios=[],
)
def pc_limpar_temporarios(ctx, horas: float = 24):
    horas = max(1.0, float(horas or 24))
    apagados, liberado, pulados = 0, 0, 0
    for pasta in pastas_temporarias():
        for caminho, tamanho in list(_velhos(pasta, horas)):
            try:
                caminho.unlink()
                apagados += 1
                liberado += tamanho
            except OSError:
                pulados += 1
        # pastas vazias que sobraram (de baixo para cima)
        for raiz, dirs, arquivos in os.walk(pasta, topdown=False, onerror=lambda e: None):
            if Path(raiz) != pasta and not dirs and not arquivos:
                try:
                    Path(raiz).rmdir()
                except OSError:
                    pass
    return {"apagados": apagados, "liberado_mb": _mb(liberado), "em_uso_pulados": pulados,
            "mensagem": f"Limpei {apagados} arquivos e liberei {_mb(liberado)} MB."}


# --------------------------------------------------------------------------- inicialização
_CHAVE_RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"


def _reserva() -> Path:
    pasta = pasta_base() / "inicializacao_desativados"
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


def _manifesto() -> Path:
    return _reserva() / "manifesto.json"


def _ler_manifesto() -> list[dict[str, Any]]:
    try:
        return json.loads(_manifesto().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def _gravar_manifesto(itens: list[dict[str, Any]]) -> None:
    _manifesto().write_text(json.dumps(itens, ensure_ascii=False, indent=1), encoding="utf-8")


def pastas_inicializacao() -> list[Path]:
    so = sistema()
    if so == "windows":
        return [Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" /
                "Programs" / "Startup"]
    if so == "macos":
        return [Path.home() / "Library" / "LaunchAgents"]
    if so == "linux":
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
        return [base / "autostart"]
    return []


def listar_inicializacao() -> list[dict[str, Any]]:
    """Programas do usuário que abrem com o sistema (só os que dá para desativar sem admin)."""
    itens = []
    for pasta in pastas_inicializacao():
        if pasta.is_dir():
            for arq in sorted(pasta.iterdir()):
                if arq.is_file() and not arq.name.startswith("."):
                    itens.append({"nome": arq.stem, "tipo": "arquivo", "local": str(arq)})
    if sistema() == "windows":
        try:
            import winreg

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _CHAVE_RUN) as chave:
                i = 0
                while True:
                    try:
                        nome, valor, _t = winreg.EnumValue(chave, i)
                    except OSError:
                        break
                    itens.append({"nome": nome, "tipo": "registro", "local": str(valor)})
                    i += 1
        except OSError:
            pass
    return itens


@ferramenta(
    "inicializacao_desativar",
    "Tira um programa da inicialização do sistema (ele para de abrir sozinho). Dá para "
    "desfazer com inicializacao_reativar. Use o nome que aparece em pc_examinar.",
    {"nome": texto("Nome do programa na lista de inicialização")},
    grupo="sistema", risco=CRITICO, obrigatorios=["nome"],
)
def inicializacao_desativar(ctx, nome: str):
    alvo = (nome or "").strip().casefold()
    item = next((i for i in listar_inicializacao() if i["nome"].casefold() == alvo), None) or \
        next((i for i in listar_inicializacao() if alvo and alvo in i["nome"].casefold()), None)
    if not item:
        return {"erro": f"'{nome}' não está na inicialização. Veja a lista em pc_examinar."}
    manifesto = _ler_manifesto()
    if item["tipo"] == "arquivo":
        origem = Path(item["local"])
        destino = _reserva() / f"{int(time.time())}_{origem.name}"
        shutil.move(str(origem), destino)
        manifesto.append({**item, "reserva": str(destino)})
    else:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _CHAVE_RUN, 0,
                            winreg.KEY_SET_VALUE) as chave:
            winreg.DeleteValue(chave, item["nome"])
        manifesto.append(item)
    _gravar_manifesto(manifesto)
    return {"mensagem": f"'{item['nome']}' não abre mais com o sistema. Para voltar, peça "
                        "para reativar."}


@ferramenta(
    "inicializacao_reativar",
    "Devolve à inicialização um programa que o Optimus tinha desativado. Sem nome, lista os "
    "desativados.",
    {"nome": texto("Nome do programa (vazio = só listar)")},
    grupo="sistema", risco=LIVRE, obrigatorios=[],
)
def inicializacao_reativar(ctx, nome: str = ""):
    manifesto = _ler_manifesto()
    if not (nome or "").strip():
        return {"desativados": [i["nome"] for i in manifesto]}
    alvo = nome.strip().casefold()
    item = next((i for i in manifesto if i["nome"].casefold() == alvo), None) or \
        next((i for i in manifesto if alvo in i["nome"].casefold()), None)
    if not item:
        return {"erro": f"'{nome}' não está entre os desativados pelo Optimus."}
    if item["tipo"] == "arquivo":
        Path(item["local"]).parent.mkdir(parents=True, exist_ok=True)
        shutil.move(item["reserva"], item["local"])
    elif sys.platform == "win32":
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _CHAVE_RUN, 0,
                            winreg.KEY_SET_VALUE) as chave:
            winreg.SetValueEx(chave, item["nome"], 0, winreg.REG_SZ, item["local"])
    manifesto.remove(item)
    _gravar_manifesto(manifesto)
    return {"mensagem": f"'{item['nome']}' volta a abrir com o sistema."}


# --------------------------------------------------------------------------- otimização profunda
# Só Windows. Antes de mexer em qualquer coisa cria um ponto de restauração; se o Windows não
# deixar (sem administrador, proteção do sistema desligada), não muda nada. Os valores
# antigos ficam num backup e `pc_otimizacao_desfazer` devolve tudo.
_VISUAL = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects"
_FUNDO = r"HKCU\Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications"
_DICAS = r"HKCU\Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager"
_JOGO = r"HKCU\System\GameConfigStore"

AJUSTES_PROFUNDOS: dict[str, dict[str, Any]] = {
    "energia": {"nome": "Plano de energia de alto desempenho"},
    "efeitos": {"nome": "Efeitos visuais no modo desempenho",
                "registro": [(_VISUAL, "VisualFXSetting", "REG_DWORD", "2")]},
    "segundo_plano": {"nome": "Apps da loja sem rodar em segundo plano",
                      "registro": [(_FUNDO, "GlobalUserDisabled", "REG_DWORD", "1")]},
    "dicas": {"nome": "Sem dicas, sugestões e propagandas do Windows",
              "registro": [(_DICAS, "SubscribedContent-338389Enabled", "REG_DWORD", "0"),
                           (_DICAS, "SubscribedContent-310093Enabled", "REG_DWORD", "0"),
                           (_DICAS, "SystemPaneSuggestionsEnabled", "REG_DWORD", "0")]},
    "gravacao_jogos": {"nome": "Gravação de jogos em segundo plano desligada",
                       "registro": [(_JOGO, "GameDVR_Enabled", "REG_DWORD", "0")]},
    "dns": {"nome": "Cache de DNS limpo"},
}


# macOS: só preferências do próprio usuário (`defaults`), sem administrador. Os valores antigos
# vão para o mesmo backup e `pc_otimizacao_desfazer` devolve tudo.
AJUSTES_MAC: dict[str, dict[str, Any]] = {
    "animacoes": {"nome": "Janelas abrindo sem animação",
                  "defaults": [("NSGlobalDomain", "NSAutomaticWindowAnimationsEnabled", "-bool", "false"),
                               ("NSGlobalDomain", "NSWindowResizeTime", "-float", "0.001")]},
    "dock": {"nome": "Dock mais rápido (sem atraso e sem animação ao abrir apps)", "reiniciar": "Dock",
             "defaults": [("com.apple.dock", "autohide-delay", "-float", "0"),
                          ("com.apple.dock", "autohide-time-modifier", "-float", "0.2"),
                          ("com.apple.dock", "launchanim", "-bool", "false")]},
    "finder": {"nome": "Finder sem animações", "reiniciar": "Finder",
               "defaults": [("com.apple.finder", "DisableAllAnimations", "-bool", "true")]},
}


def _valor_defaults(tipo: str, antigo: str) -> str:
    if tipo == "-bool":
        return "true" if antigo.strip().lower() in ("1", "true", "yes") else "false"
    return antigo.strip()


def _otimizar_mac(escolhidos: list[str], rodar) -> dict[str, Any]:
    backup: dict[str, Any] = {"quando": time.time(), "sistema": "macos", "defaults": [],
                              "reiniciar": []}
    feitos, falhas = [], []
    for nome in escolhidos:
        ajuste = AJUSTES_MAC[nome]
        r = None
        for dominio, chave, tipo, valor in ajuste["defaults"]:
            lido = rodar(["defaults", "read", dominio, chave])
            backup["defaults"].append([dominio, chave, tipo,
                                       lido.stdout.strip() if lido.returncode == 0 else None])
            r = rodar(["defaults", "write", dominio, chave, tipo, valor])
            if r.returncode != 0:
                break
        if r is not None and r.returncode == 0:
            feitos.append(ajuste["nome"])
            if ajuste.get("reiniciar"):
                backup["reiniciar"].append(ajuste["reiniciar"])
                rodar(["killall", ajuste["reiniciar"]])
        else:
            falhas.append(ajuste["nome"])
    _backup_otimizacao().write_text(json.dumps(backup, ensure_ascii=False, indent=2), "utf-8")
    saida = {"feitos": feitos, "mensagem": "Pronto. Algumas mudanças aparecem depois de sair e "
             "entrar de novo no Mac. Para voltar: 'desfaz a otimização'."}
    if falhas:
        saida["falhas"] = falhas
    return saida


def _backup_otimizacao() -> Path:
    pasta = pasta_base() / "otimizacao"
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta / "backup.json"


def _ler_registro(rodar, chave: str, valor: str) -> str | None:
    r = rodar(["reg", "query", chave, "/v", valor])
    if r.returncode != 0:
        return None
    for linha in r.stdout.splitlines():
        partes = linha.split()
        if partes and partes[0] == valor and len(partes) >= 3:
            return partes[-1]
    return None


def _rodar_padrao(args: list[str]):
    import subprocess

    return subprocess.run(args, capture_output=True, text=True, check=False, timeout=600)


def criar_ponto_restauracao(rodar=None) -> tuple[bool, str]:
    rodar = rodar or _rodar_padrao
    r = rodar(["powershell", "-NoProfile", "-Command",
               "Checkpoint-Computer -Description 'Optimus antes da otimizacao' "
               "-RestorePointType MODIFY_SETTINGS"])
    if r.returncode != 0:
        detalhe = (r.stderr or r.stdout or "").strip().splitlines()
        return False, (detalhe[-1] if detalhe else "o Windows recusou")[:200]
    return True, "Ponto de restauração criado."


@ferramenta(
    "pc_otimizar_profundo",
    "Otimização profunda. Windows: cria um ponto de restauração e só então aplica ajustes "
    "(alto desempenho, efeitos visuais, apps em segundo plano, dicas do Windows, gravação de "
    "jogos, cache de DNS); precisa abrir o Optimus como administrador. macOS: janelas, Dock e "
    "Finder sem animações (preferências do usuário, sem administrador). Sem 'ajustes' aplica "
    "todos. Dá para desfazer com pc_otimizacao_desfazer.",
    {"ajustes": texto("Quais, separados por vírgula. Windows: " + ", ".join(AJUSTES_PROFUNDOS)
                      + ". macOS: " + ", ".join(AJUSTES_MAC))},
    grupo="sistema", risco=CRITICO, obrigatorios=[],
)
def pc_otimizar_profundo(ctx, ajustes: str = "", rodar=None):
    so = sistema()
    if so not in ("windows", "macos"):
        return {"erro": "A otimização profunda é para Windows e macOS. No Linux use "
                        "pc_examinar e pc_limpar_temporarios."}
    rodar = rodar or _rodar_padrao
    opcoes = AJUSTES_MAC if so == "macos" else AJUSTES_PROFUNDOS
    escolhidos = [a.strip() for a in (ajustes or "").split(",") if a.strip()] or list(opcoes)
    desconhecidos = [a for a in escolhidos if a not in opcoes]
    if desconhecidos:
        return {"erro": f"Não conheço: {', '.join(desconhecidos)}. Opções: " + ", ".join(opcoes)}
    if so == "macos":
        return _otimizar_mac(escolhidos, rodar)
    ok, msg = criar_ponto_restauracao(rodar)
    if not ok:
        return {"erro": "Não mudei nada: não consegui criar o ponto de restauração ("
                        f"{msg}). Abra o Optimus como administrador e confira se a Proteção do "
                        "Sistema está ligada no disco C:."}
    backup: dict[str, Any] = {"quando": time.time(), "registro": [], "energia": None}
    feitos, falhas = [], []
    for nome in escolhidos:
        ajuste = AJUSTES_PROFUNDOS[nome]
        if nome == "energia":
            atual = rodar(["powercfg", "/getactivescheme"]).stdout
            guid = next(iter(re.findall(r"[0-9a-fA-F-]{36}", atual or "")), None)
            backup["energia"] = guid
            r = rodar(["powercfg", "/setactive", "SCHEME_MIN"])
        elif nome == "dns":
            r = rodar(["ipconfig", "/flushdns"])
        else:
            r = None
            for chave, valor, tipo, dado in ajuste["registro"]:
                backup["registro"].append([chave, valor, tipo, _ler_registro(rodar, chave, valor)])
                r = rodar(["reg", "add", chave, "/v", valor, "/t", tipo, "/d", dado, "/f"])
                if r.returncode != 0:
                    break
        (feitos if r is not None and r.returncode == 0 else falhas).append(ajuste["nome"])
    _backup_otimizacao().write_text(json.dumps(backup, ensure_ascii=False, indent=2), "utf-8")
    saida = {"ponto_restauracao": msg, "feitos": feitos,
             "mensagem": "Pronto. Alguns ajustes só aparecem depois de sair e entrar de novo no "
                         "Windows. Para voltar: 'desfaz a otimização' ou o ponto de restauração."}
    if falhas:
        saida["falhas"] = falhas
    return saida


@ferramenta(
    "pc_otimizacao_desfazer",
    "Desfaz a última otimização profunda (Windows: volta os valores antigos e o plano de "
    "energia, e ainda há o ponto de restauração; macOS: volta as preferências de antes).",
    grupo="sistema", risco=CRITICO, obrigatorios=[],
)
def pc_otimizacao_desfazer(ctx, rodar=None):
    arquivo = _backup_otimizacao()
    if not arquivo.exists():
        return {"erro": "Não há otimização para desfazer."}
    rodar = rodar or _rodar_padrao
    backup = json.loads(arquivo.read_text("utf-8"))
    for dominio, chave, tipo, antigo in reversed(backup.get("defaults", [])):
        if antigo is None:
            rodar(["defaults", "delete", dominio, chave])
        else:
            rodar(["defaults", "write", dominio, chave, tipo, _valor_defaults(tipo, antigo)])
    for app in backup.get("reiniciar", []):
        rodar(["killall", app])
    for chave, valor, tipo, antigo in reversed(backup.get("registro", [])):
        if antigo is None:
            rodar(["reg", "delete", chave, "/v", valor, "/f"])
        else:
            rodar(["reg", "add", chave, "/v", valor, "/t", tipo, "/d", str(int(antigo, 0)), "/f"])
    if backup.get("energia"):
        rodar(["powercfg", "/setactive", backup["energia"]])
    arquivo.rename(arquivo.with_suffix(".desfeito.json"))
    return {"mensagem": "Voltei os ajustes de antes da otimização."}
