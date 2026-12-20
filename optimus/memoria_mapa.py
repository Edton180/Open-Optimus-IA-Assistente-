"""Mapa de ideias da memória: liga os fatos guardados pelos assuntos em comum.

Cada fato vira um nó; palavras que aparecem em dois ou mais fatos viram nós de assunto
ligados a eles. Fatos sem assunto em comum ligam no nó central "Você". O que foi estudado
(base de conhecimento) entra como nós de fonte ligados ao centro.
"""

from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from typing import Any

_PARADAS = set("""
para pelo pela pelos pelas como mais muito muita meus minha minhas meu seus suas nosso nossa
esse essa esses essas este esta estes estas isso isto aquele aquela quando onde porque porem
sobre entre depois antes sempre nunca tambem ainda cada todo toda todos todas outro outra
tenho tinha gosto gosta gostam sou estou fica ficar fazer faço faz feito pode posso quer quero
""".split())


def _normal(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return sem_acento.lower()


def palavras(texto: str) -> set[str]:
    return {p for p in re.findall(r"[a-z0-9]{4,}", _normal(texto)) if p not in _PARADAS}


def montar_mapa(fatos: list[dict[str, Any]], fontes: list[dict[str, Any]] | None = None,
                max_assuntos: int = 24) -> dict[str, Any]:
    nos: list[dict[str, Any]] = [{"id": "voce", "rotulo": "Você", "tipo": "centro"}]
    ligacoes: list[list[str]] = []
    por_palavra: dict[str, list[str]] = defaultdict(list)
    for fato in fatos:
        ident = f"fato-{fato['id']}"
        nos.append({"id": ident, "rotulo": fato["texto"][:80], "tipo": "fato"})
        for palavra in palavras(fato["texto"]):
            por_palavra[palavra].append(ident)
    assuntos = sorted((p for p, ids in por_palavra.items() if len(ids) >= 2),
                      key=lambda p: (-len(por_palavra[p]), p))[:max_assuntos]
    ligados: set[str] = set()
    for palavra in assuntos:
        nos.append({"id": f"assunto-{palavra}", "rotulo": palavra, "tipo": "assunto"})
        ligacoes.append(["voce", f"assunto-{palavra}"])
        for ident in por_palavra[palavra]:
            ligacoes.append([f"assunto-{palavra}", ident])
            ligados.add(ident)
    for no in nos:
        if no["tipo"] == "fato" and no["id"] not in ligados:
            ligacoes.append(["voce", no["id"]])
    for i, fonte in enumerate(fontes or []):
        ident = f"fonte-{i}"
        nos.append({"id": ident, "rotulo": (fonte.get("titulo") or fonte.get("fonte", ""))[:60],
                    "tipo": "fonte"})
        ligacoes.append(["voce", ident])
    return {"nos": nos, "ligacoes": ligacoes}
