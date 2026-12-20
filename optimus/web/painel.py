"""Dados do entalho no topo da tela, dos widgets e do modo imersivo (GET /api/painel).

Junta numa resposta só o que essas telas mostram: aparência do personagem, timers, próximo
lembrete, tarefas, uso do PC, música do Spotify, clima e trabalhos do Claude Code/Codex.
Clima e Spotify ficam em cache para a tela poder perguntar a cada poucos segundos.
"""

from __future__ import annotations

import datetime as dt
import re
import threading
import time
from typing import Any

import psutil
from optimus.hardware import uso_cpu

_cache: dict[str, tuple[float, Any]] = {}
_trava = threading.Lock()


def _em_cache(chave: str, validade: float, buscar) -> Any:
    """Devolve o valor guardado e, se venceu, atualiza em segundo plano (a tela não espera a
    internet)."""
    with _trava:
        quando, valor = _cache.get(chave, (0.0, None))
        vencido = time.time() - quando > validade
        if vencido:
            _cache[chave] = (time.time(), valor)  # marca para não disparar duas buscas

    def atualizar():
        try:
            novo = buscar()
        except Exception:  # noqa: BLE001 - sem internet: mantém o último valor
            return
        with _trava:
            _cache[chave] = (time.time(), novo)

    if vencido:
        threading.Thread(target=atualizar, daemon=True).start()
    return valor


def _clima(cidade: str) -> dict[str, Any] | None:
    from optimus.tools.internet import clima

    dados = clima(None, cidade)
    if dados.get("erro"):
        return None
    agora, dias = dados.get("agora") or {}, dados.get("proximos_dias") or {}
    chuva = (dias.get("precipitation_probability_max") or [None])[0]
    return {"cidade": dados["cidade"].split(",")[0], "temperatura": agora.get("temperature_2m"),
            "sensacao": agora.get("apparent_temperature"), "chuva_pct": chuva,
            "max": (dias.get("temperature_2m_max") or [None])[0],
            "min": (dias.get("temperature_2m_min") or [None])[0],
            "fonte": "open-meteo.com", "atualizado": dt.datetime.now().strftime("%H:%M")}


def _spotify(config) -> dict[str, Any] | None:
    from optimus.tools.musica import spotify_executar

    dados = spotify_executar(config, "agora")
    return dados if dados.get("faixa") else None


CAMPOS_VISUAL = ("cor", "olhos", "roupa", "chapeu", "rosto", "pescoco", "visual", "acessorio",
                 "personagem", "especie", "genero", "cabelo", "cor_cabelo", "barba", "mascara",
                 "calca", "calcado", "luvas", "mao", "cor_extra")
CAMPOS_COR = ("cor", "cor_cabelo", "cor_extra")


def aparencia(config) -> dict[str, str]:
    return {campo: str(config.get("aparencia", campo, "") or "") for campo in CAMPOS_VISUAL}


def limpar_visual(dados: Any) -> dict[str, str]:
    """Só aceita os campos do personagem, com nomes curtos e cor em #hex."""
    if not isinstance(dados, dict):
        return {}
    saida = {}
    for campo in CAMPOS_VISUAL:
        valor = str(dados.get(campo, "") or "")
        if not valor or len(valor) > 40:
            continue
        if campo in CAMPOS_COR:
            if re.fullmatch(r"#[0-9a-fA-F]{6}", valor):
                saida[campo] = valor
        elif re.fullmatch(r"[a-z_]*", valor):
            saida[campo] = valor
    return saida


def _notificacoes(config) -> list[dict[str, Any]]:
    if not config.get("notificacoes", "ativo", False):
        return []
    from optimus import notificacoes

    return notificacoes.recentes(config.get("notificacoes", "apps", []) or [], 5)


def montar(estado) -> dict[str, Any]:
    optimus = estado.optimus
    config, banco = optimus.config, optimus.banco
    agora = time.time()
    lembretes = [lembrete for lembrete in banco.lembretes() if lembrete["quando"] >= agora - 60]
    tarefas = banco.listar_tarefas()
    ocupado = any(t.estado == "executando" for t in list(estado.tarefas.values()))
    saida: dict[str, Any] = {
        "nome": config.get("geral", "nome") or "Optimus",
        "usuario": config.get("geral", "usuario") or "",
        "aparencia": aparencia(config),
        "visuais": banco.visuais(),
        "falando": bool(getattr(estado, "falando", False)),
        "notificacoes": _notificacoes(config),
        "ocupado": ocupado,
        "timers": [{"nome": t["nome"], "restante_seg": t["restante_seg"]}
                   for t in banco.listar_timers()][:3],
        "proximo_lembrete": ({"texto": lembretes[0]["texto"],
                              "quando": dt.datetime.fromtimestamp(lembretes[0]["quando"])
                              .strftime("%H:%M")} if lembretes else None),
        "tarefas": [{"titulo": t["titulo"], "atrasada": t["atrasada"],
                     "prioridade": t["prioridade"]} for t in tarefas[:5]],
        "tarefas_atrasadas": sum(t["atrasada"] for t in tarefas),
        "uso": {"cpu": uso_cpu(),
                "ram": psutil.virtual_memory().percent},
        "avisos": estado.avisos[-5:],
        "so_executar": bool(config.get("voz", "so_executar", False)),
    }
    cidade = config.get("geral", "cidade", "") or ""
    if cidade:
        saida["clima"] = _em_cache(f"clima:{cidade}", 1800, lambda: _clima(cidade))
    if config.get("spotify", "refresh_token", ""):
        saida["musica"] = _em_cache("spotify", 10, lambda: _spotify(config))
    from optimus.tools.utilitarios import nota_ler

    nota = nota_ler(None).get("conteudo", "")
    saida["notas"] = [linha[2:].split("  _(")[0] for linha in nota.splitlines()
                      if linha.startswith("- ")][-5:]
    if config.get("agenda", "calendarios_ics", []):
        from optimus.tools.agenda import proximos_eventos

        eventos = _em_cache("agenda", 600, lambda: proximos_eventos(config, 2)[0]) or []
        saida["agenda"] = [{"titulo": e.get("titulo", ""), "quando": e["inicio"].strftime(
            "%d/%m" if e.get("dia_inteiro") else "%d/%m %H:%M")} for e in eventos[:5]]
    try:
        from optimus.tools.programadores import listar_trabalhos

        saida["trabalhos"] = [t for t in listar_trabalhos(linhas=3)
                              if t["situacao"] == "rodando"][:2]
    except Exception:  # noqa: BLE001
        saida["trabalhos"] = []
    return saida
