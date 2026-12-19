"""Google Agenda (e qualquer calendário iCal) dentro do Optimus, sem login.

No Google Agenda: Configurações > (sua agenda) > "Endereço secreto no formato iCal". Cole o
link com `optimus config agenda.calendarios_ics '["https://calendar.google.com/..."]'` ou
na tela Configurações. O iCloud, o Outlook e outros também dão um link .ics.

O link é secreto: ele fica só no config do PC e nunca vai para o modelo de IA.
"""

from __future__ import annotations

import datetime as dt
import re
from typing import Any

from optimus.safety import LIVRE
from optimus.tools.base import ferramenta, numero


def _desdobrar(texto: str) -> list[str]:
    """RFC 5545: linhas que começam com espaço/tab continuam a anterior."""
    linhas: list[str] = []
    for linha in texto.replace("\r\n", "\n").split("\n"):
        if linha[:1] in (" ", "\t") and linhas:
            linhas[-1] += linha[1:]
        else:
            linhas.append(linha)
    return linhas


def _data(valor: str, params: str) -> tuple[dt.datetime, bool]:
    """Devolve (início em hora local sem fuso, dia_inteiro)."""
    if "VALUE=DATE" in params.upper() or re.fullmatch(r"\d{8}", valor):
        return dt.datetime.strptime(valor[:8], "%Y%m%d"), True
    if valor.endswith("Z"):
        utc = dt.datetime.strptime(valor, "%Y%m%dT%H%M%SZ").replace(tzinfo=dt.timezone.utc)
        return utc.astimezone().replace(tzinfo=None), False
    tzid = re.search(r"TZID=([^;:]+)", params)
    ingenuo = dt.datetime.strptime(valor[:15], "%Y%m%dT%H%M%S")
    if tzid:
        try:
            from zoneinfo import ZoneInfo

            return ingenuo.replace(tzinfo=ZoneInfo(tzid[1])).astimezone().replace(
                tzinfo=None), False
        except Exception:  # noqa: BLE001 - fuso desconhecido: trata como local
            pass
    return ingenuo, False


def _texto(valor: str) -> str:
    return valor.replace("\\n", " ").replace("\\,", ",").replace("\\;", ";").replace("\\\\", "\\")


def ler_ics(texto: str) -> list[dict[str, Any]]:
    """Eventos de um calendário iCal.

    shortcut: eventos repetidos (RRULE) só aparecem na primeira data; para repetições
    completas, trocar por python-dateutil.rrule se alguém precisar.
    """
    eventos, atual = [], None
    for linha in _desdobrar(texto):
        if linha == "BEGIN:VEVENT":
            atual = {}
        elif linha == "END:VEVENT" and atual is not None:
            if "inicio" in atual:
                eventos.append(atual)
            atual = None
        elif atual is not None and ":" in linha:
            cabeca, valor = linha.split(":", 1)
            nome, _, params = cabeca.partition(";")
            try:
                if nome == "DTSTART":
                    atual["inicio"], atual["dia_inteiro"] = _data(valor.strip(), params)
                elif nome == "DTEND":
                    atual["fim"], _ = _data(valor.strip(), params)
            except ValueError:
                continue
            if nome == "SUMMARY":
                atual["titulo"] = _texto(valor)
            elif nome == "LOCATION" and valor:
                atual["local"] = _texto(valor)
            elif nome == "RRULE":
                atual["repete"] = True
    return eventos


def proximos_eventos(config, dias: int = 7, cliente=None,
                     agora: dt.datetime | None = None) -> tuple[list[dict], list[str]]:
    import httpx

    urls = config.get("agenda", "calendarios_ics", []) or []
    if isinstance(urls, str):
        urls = [u for u in re.split(r"[\s,]+", urls) if u]
    agora = agora or dt.datetime.now()
    hoje = agora.replace(hour=0, minute=0, second=0, microsecond=0)
    limite = hoje + dt.timedelta(days=max(1, dias))
    eventos, erros = [], []
    dono = cliente or httpx.Client(timeout=15, follow_redirects=True)
    try:
        for n, url in enumerate(urls, 1):
            try:
                r = dono.get(url.replace("webcal://", "https://", 1))
                r.raise_for_status()
                eventos += ler_ics(r.text)
            except Exception as erro:  # noqa: BLE001
                # Não mostra o link (é secreto): só o número do calendário.
                erros.append(f"calendário {n}: {type(erro).__name__}")
    finally:
        if cliente is None:
            dono.close()
    vistos = [e for e in eventos
              if (e.get("fim") or e["inicio"]) >= (hoje if e.get("dia_inteiro") else agora)
              and e["inicio"] < limite]
    vistos.sort(key=lambda e: e["inicio"])
    return vistos, erros


@ferramenta(
    "agenda_ver",
    "Compromissos dos próximos dias no Google Agenda (ou outro calendário iCal configurado), "
    "junto com os lembretes e as tarefas com prazo do Optimus.",
    {"dias": numero("Quantos dias à frente (padrão 7)")},
    grupo="lembretes", risco=LIVRE, obrigatorios=[],
)
def agenda_ver(ctx, dias: int = 7, cliente=None):
    dias = max(1, min(60, int(dias or 7)))
    itens: list[dict[str, Any]] = []
    erros: list[str] = []
    if ctx.config.get("agenda", "calendarios_ics", []):
        eventos, erros = proximos_eventos(ctx.config, dias, cliente)
        for e in eventos:
            item = {"origem": "agenda", "titulo": e.get("titulo", "(sem título)"),
                    "quando": e["inicio"].strftime("%d/%m" if e["dia_inteiro"] else "%d/%m %H:%M"),
                    "_ord": e["inicio"].timestamp()}
            if e.get("local"):
                item["local"] = e["local"]
            itens.append(item)
    if getattr(ctx, "banco", None):
        fim = (dt.datetime.now() + dt.timedelta(days=dias)).timestamp()
        for lembrete in ctx.banco.lembretes():
            if lembrete["quando"] <= fim:
                itens.append({"origem": "lembrete", "titulo": lembrete["texto"],
                              "quando": dt.datetime.fromtimestamp(lembrete["quando"])
                              .strftime("%d/%m %H:%M"), "_ord": lembrete["quando"]})
        for t in ctx.banco.listar_tarefas():
            if t["prazo"] and t["prazo"] <= fim:
                itens.append({"origem": "tarefa", "titulo": t["titulo"],
                              "quando": dt.datetime.fromtimestamp(t["prazo"])
                              .strftime("%d/%m %H:%M"), "_ord": t["prazo"]})
    itens.sort(key=lambda i: i.pop("_ord"))
    saida: dict[str, Any] = {"itens": itens}
    if not ctx.config.get("agenda", "calendarios_ics", []):
        saida["dica"] = ("Para ver o Google Agenda aqui, cole o 'Endereço secreto no formato "
                         "iCal' em agenda.calendarios_ics nas configurações.")
    if erros:
        saida["erros"] = erros
    return saida
