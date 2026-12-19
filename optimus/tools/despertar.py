"""Bom dia completo ("protocolo despertar"): um resumo falado do começo do dia.

Junta saudação, clima (geral.cidade), cotação do dólar, as manchetes, os compromissos do dia
(Google Agenda, lembretes e tarefas) e, se pedido, começa a tocar música no Spotify. Cada parte
que falhar (sem internet, sem cidade, sem Spotify) é só pulada; o resto continua.
"""

from __future__ import annotations

import datetime as dt

from optimus.safety import LIVRE
from optimus.tools.base import ferramenta, texto


def _saudacao(agora: dt.datetime, nome: str) -> str:
    periodo = "Bom dia" if agora.hour < 12 else "Boa tarde" if agora.hour < 18 else "Boa noite"
    dias = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
    return (f"{periodo}{', ' + nome if nome else ''}! Hoje é {dias[agora.weekday()]}, "
            f"{agora.day} de {_MESES[agora.month - 1]}, {agora:%H:%M}.")


_MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
          "setembro", "outubro", "novembro", "dezembro"]


def montar_bom_dia(ctx, musica: str = "", agora: dt.datetime | None = None,
                   buscar: dict | None = None) -> dict:
    """buscar: troca as fontes externas nos testes (clima, cotacao, noticias, agenda, spotify)."""
    from optimus.tools import agenda, internet, musica as mod_musica, utilitarios

    agora = agora or dt.datetime.now()
    fontes = {"clima": internet.clima, "cotacao": utilitarios.cotacao,
              "noticias": internet.noticias, "agenda": agenda.agenda_ver,
              "spotify": mod_musica.spotify, **(buscar or {})}
    config = ctx.config
    partes = [_saudacao(agora, config.get("geral", "usuario") or "")]
    usadas: list[str] = []

    cidade = config.get("geral", "cidade", "") or ""
    if cidade:
        try:
            c = fontes["clima"](ctx, cidade)
            atual, dias = c.get("agora") or {}, c.get("proximos_dias") or {}
            frase = f"Em {c['cidade'].split(',')[0]} faz {round(atual['temperature_2m'])} graus"
            maxima = (dias.get("temperature_2m_max") or [None])[0]
            chuva = (dias.get("precipitation_probability_max") or [None])[0]
            if maxima is not None:
                frase += f", máxima de {round(maxima)}"
            if chuva is not None:
                frase += f" e {chuva}% de chance de chuva"
            partes.append(frase + ".")
            usadas.append("open-meteo.com")
        except Exception:  # noqa: BLE001
            pass
    try:
        dolar = fontes["cotacao"](ctx, "dólar", "real")
        if "cotacao" in dolar:
            partes.append(f"O dólar está a R$ {dolar['cotacao']:.2f}".replace(".", ",") + ".")
            usadas.append("economia.awesomeapi.com.br")
    except Exception:  # noqa: BLE001
        pass
    try:
        noticias = fontes["noticias"](ctx, "")
        manchetes = [n.get("nome", "").rsplit(" - ", 1)[0] for n in
                     (noticias.get("itens") or [])[:3]]
        manchetes = [m for m in manchetes if m]
        if manchetes:
            partes.append("Manchetes: " + "; ".join(manchetes) + ".")
            usadas.append(noticias.get("fonte") or "notícias")
    except Exception:  # noqa: BLE001
        pass
    try:
        hoje = agora.strftime("%d/%m")
        itens = [i for i in fontes["agenda"](ctx, 1).get("itens", [])
                 if i["quando"].startswith(hoje)]
        if itens:
            partes.append("Na agenda de hoje: " + "; ".join(
                f"{i['titulo']}" + (f" às {i['quando'][6:]}" if len(i["quando"]) > 5 else "")
                for i in itens[:5]) + ".")
        else:
            partes.append("Sua agenda de hoje está livre.")
    except Exception:  # noqa: BLE001
        pass
    if getattr(ctx, "banco", None):
        tarefas = ctx.banco.listar_tarefas()
        atrasadas = sum(t["atrasada"] for t in tarefas)
        if tarefas:
            frase = f"Você tem {len(tarefas)} tarefa{'s' if len(tarefas) > 1 else ''} pendente"
            frase += "s" if len(tarefas) > 1 else ""
            if atrasadas:
                frase += f", {atrasadas} atrasada{'s' if atrasadas > 1 else ''}"
            partes.append(frase + f". A primeira: {tarefas[0]['titulo']}.")
    if musica and config.get("spotify", "refresh_token", ""):
        r = fontes["spotify"](ctx, "tocar", busca=musica)
        if r.get("faixa"):
            partes.append(f"Tocando {r['faixa']['musica']}.")
    return {"texto": " ".join(partes), "fontes": usadas}


@ferramenta(
    "bom_dia",
    "Bom dia completo (protocolo despertar): saudação, clima, dólar, manchetes, agenda e "
    "tarefas do dia, e opcionalmente começa uma música. Leia o 'texto' para o usuário.",
    {"musica": texto("Música, artista ou playlist para tocar no Spotify (opcional)")},
    grupo="internet", risco=LIVRE, obrigatorios=[],
)
def bom_dia(ctx, musica: str = ""):
    return montar_bom_dia(ctx, musica or ctx.config.get("despertar", "musica", "") or "")
