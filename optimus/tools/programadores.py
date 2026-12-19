"""Mandar trabalho pesado de programação para o Claude Code ou o Codex instalados no PC.

O Optimus abre o programa em segundo plano, na pasta do projeto, e grava tudo o que ele
escreve num arquivo de registro. `trabalhos_ver` mostra o andamento ao vivo (as últimas
linhas) e o painel web lê o mesmo registro em /api/trabalhos.

Os comandos usados são os modos não interativos oficiais:
    claude -p "<tarefa>" --permission-mode acceptEdits
    codex exec --full-auto "<tarefa>"
"""

from __future__ import annotations

import json
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

from optimus.config import pasta_base
from optimus.safety import CRITICO, LIVRE, MODERADO
from optimus.tools.base import ferramenta, numero, texto

PROGRAMAS = {
    "claude": {"exe": "claude", "nome": "Claude Code",
               "args": lambda t: ["-p", t, "--permission-mode", "acceptEdits"]},
    "codex": {"exe": "codex", "nome": "Codex",
              "args": lambda t: ["exec", "--full-auto", t]},
}
_ATIVOS: dict[int, subprocess.Popen] = {}


def _pasta() -> Path:
    pasta = pasta_base() / "trabalhos"
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


def _qual(nome: str) -> str | None:
    n = (nome or "").strip().lower()
    if "codex" in n or "openai" in n:
        return "codex"
    if "claude" in n or not n:
        return "claude"
    return None


def _ler(tid: int) -> dict[str, Any] | None:
    try:
        return json.loads((_pasta() / f"{tid}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _gravar(info: dict[str, Any]) -> None:
    (_pasta() / f"{info['id']}.json").write_text(json.dumps(info, ensure_ascii=False),
                                                 encoding="utf-8")


def _situacao(info: dict[str, Any]) -> str:
    proc = _ATIVOS.get(info["id"])
    if proc is not None:
        codigo = proc.poll()
        if codigo is None:
            return "rodando"
        if info.get("codigo") is None:
            info["codigo"], info["fim"] = codigo, time.time()
            _gravar(info)
    if info.get("parado"):
        return "parado"
    if info.get("codigo") is None:
        try:
            import psutil

            if psutil.pid_exists(info["pid"]):
                return "rodando"
        except Exception:  # noqa: BLE001
            pass
        return "terminou"
    return "concluido" if info["codigo"] == 0 else f"falhou (código {info['codigo']})"


def _final(caminho: Path, linhas: int = 40) -> str:
    try:
        return "\n".join(caminho.read_text(encoding="utf-8", errors="replace")
                         .splitlines()[-linhas:])
    except OSError:
        return ""


def listar_trabalhos(linhas: int = 0) -> list[dict[str, Any]]:
    saida = []
    for arq in sorted(_pasta().glob("*.json"), key=lambda a: int(a.stem), reverse=True)[:20]:
        info = _ler(int(arq.stem))
        if info:
            item = {k: info[k] for k in ("id", "programa", "tarefa", "pasta", "inicio")}
            item["situacao"] = _situacao(info)
            if linhas:
                item["andamento"] = _final(Path(info["log"]), linhas)
            saida.append(item)
    return saida


@ferramenta(
    "programar_com",
    "Manda uma tarefa de programação pesada para o Claude Code ou o Codex instalados no PC. "
    "Eles trabalham sozinhos na pasta do projeto (podem editar arquivos) e você acompanha com "
    "trabalhos_ver.",
    {"programa": texto("claude (Claude Code) ou codex (padrão claude)"),
     "tarefa": texto("O que ele deve fazer, com detalhes"),
     "pasta": texto("Pasta do projeto (padrão: a pasta de trabalho do Optimus)")},
    grupo="comandos", risco=CRITICO, obrigatorios=["tarefa"],
)
def programar_com(ctx, tarefa: str, programa: str = "claude", pasta: str = ""):
    chave = _qual(programa)
    if not chave:
        return {"erro": "Escolha claude (Claude Code) ou codex."}
    dados = PROGRAMAS[chave]
    exe = shutil.which(dados["exe"])
    if not exe:
        dica = ("npm install -g @anthropic-ai/claude-code" if chave == "claude"
                else "npm install -g @openai/codex")
        return {"erro": f"O {dados['nome']} não está instalado neste PC. Instale com: {dica}"}
    base = Path(pasta).expanduser() if pasta else Path(getattr(ctx, "pasta_trabalho", None)
                                                         or Path.home())
    if not base.is_dir():
        return {"erro": f"A pasta {base} não existe."}
    tid = max((int(a.stem) for a in _pasta().glob("*.json")), default=0) + 1
    log = _pasta() / f"{tid}.log"
    with open(log, "w", encoding="utf-8") as saida:
        proc = subprocess.Popen([exe, *dados["args"](tarefa)], cwd=base, stdout=saida,
                                stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    _ATIVOS[tid] = proc
    _gravar({"id": tid, "programa": dados["nome"], "tarefa": tarefa, "pasta": str(base),
             "pid": proc.pid, "log": str(log), "inicio": time.time(), "codigo": None})
    return {"id": tid, "mensagem": f"{dados['nome']} começou a trabalhar (trabalho {tid}) em "
                                   f"{base}. Peça 'como está o trabalho {tid}' para ver."}


@ferramenta(
    "trabalhos_ver",
    "Mostra o andamento ao vivo dos trabalhos mandados ao Claude Code/Codex: situação e as "
    "últimas linhas que eles escreveram. Sem id, lista os recentes.",
    {"id": numero("Id do trabalho (0 = listar)"),
     "linhas": numero("Quantas linhas finais mostrar (padrão 30)")},
    grupo="comandos", risco=LIVRE, obrigatorios=[],
)
def trabalhos_ver(ctx, id: int = 0, linhas: int = 30):
    if not id:
        return {"trabalhos": listar_trabalhos()}
    info = _ler(int(id))
    if not info:
        return {"erro": f"Não existe o trabalho {id}."}
    return {"id": info["id"], "programa": info["programa"], "situacao": _situacao(info),
            "andamento": _final(Path(info["log"]), int(linhas or 30))}


@ferramenta(
    "trabalho_parar",
    "Para um trabalho do Claude Code/Codex que ainda está rodando.",
    {"id": numero("Id do trabalho")}, grupo="comandos", risco=MODERADO, obrigatorios=["id"],
)
def trabalho_parar(ctx, id: int):
    info = _ler(int(id))
    if not info:
        return {"erro": f"Não existe o trabalho {id}."}
    if _situacao(info) != "rodando":
        return {"mensagem": "Esse trabalho já tinha terminado."}
    proc = _ATIVOS.get(info["id"])
    try:
        if proc is not None:
            proc.terminate()
        else:
            import psutil

            psutil.Process(info["pid"]).terminate()
    except Exception as erro:  # noqa: BLE001
        return {"erro": f"Não consegui parar: {erro}"}
    info["parado"] = True
    _gravar(info)
    return {"mensagem": f"Trabalho {id} parado."}
