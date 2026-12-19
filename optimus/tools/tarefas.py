"""Tarefas completas e foco Pomodoro.

Tarefas têm prioridade (alta, normal, baixa), prazo com aviso antecipado, repetição em dias e
subtarefas. As atrasadas aparecem primeiro. O laço de avisos do app (app._verificar_avisos)
avisa quando o prazo, menos o aviso antecipado, chega.

O Pomodoro cria a sequência de timers (foco, pausa, foco...) de uma vez: cada um já nasce
com o atraso certo, então a interface e a voz avisam em cada troca sem nenhum laço extra.
"""

from __future__ import annotations

import datetime as dt
import re

from optimus.safety import LIVRE, MODERADO
from optimus.tools.base import ferramenta, numero, texto
from optimus.tools.utilitarios import _normal, interpretar_data

_PRIORIDADES = {"alta": 1, "urgente": 1, "1": 1, "normal": 2, "media": 2, "2": 2,
                "baixa": 3, "3": 3}
_NOME_PRIORIDADE = {1: "alta", 2: "normal", 3: "baixa"}
_DIAS_SEMANA = ["segunda", "terca", "quarta", "quinta", "sexta", "sabado", "domingo"]


def _sem_banco(ctx) -> bool:
    return not ctx or not getattr(ctx, "banco", None)


def interpretar_prazo(data: str = "", hora: str = "", agora: dt.datetime | None = None) -> float:
    """'amanhã' / 'sexta' / '25/12' / 'Natal' + '14:30' -> timestamp. 0 = sem prazo."""
    agora = agora or dt.datetime.now()
    if not data and not hora:
        return 0
    dia = agora.date()
    t = _normal(data or "")
    if t:
        if "depois de amanha" in t:
            dia += dt.timedelta(days=2)
        elif "amanha" in t:
            dia += dt.timedelta(days=1)
        elif "hoje" not in t:
            semana = next((i for i, n in enumerate(_DIAS_SEMANA) if n in t), None)
            if semana is not None:
                dia += dt.timedelta(days=(semana - dia.weekday()) % 7 or 7)
            else:
                achada = interpretar_data(data, dia)
                if not achada:
                    raise ValueError(f"Não entendi a data '{data}'.")
                dia = achada
    h, m = 9, 0  # sem hora: 9h da manhã
    if hora:
        achado = re.match(r"\s*(\d{1,2})(?:[:hH](\d{2}))?", hora)
        if not achado:
            raise ValueError(f"Não entendi a hora '{hora}'.")
        h, m = int(achado[1]), int(achado[2] or 0)
    alvo = dt.datetime.combine(dia, dt.time(h % 24, m % 60))
    if not data and alvo < agora:  # só a hora e já passou: amanhã
        alvo += dt.timedelta(days=1)
    return alvo.timestamp()


def _resumo(t: dict) -> dict:
    saida = {"id": t["id"], "titulo": t["titulo"],
             "prioridade": _NOME_PRIORIDADE.get(t["prioridade"], "normal"),
             "atrasada": t.get("atrasada", False), "feita": bool(t["feita"])}
    if t["prazo"]:
        saida["prazo"] = dt.datetime.fromtimestamp(t["prazo"]).strftime("%d/%m %H:%M")
    if t["repetir_dias"]:
        saida["repete_a_cada_dias"] = t["repetir_dias"]
    if t.get("subtarefas"):
        saida["subtarefas"] = [_resumo(s) for s in t["subtarefas"]]
    return saida


@ferramenta(
    "tarefa_criar",
    "Cria uma tarefa (ou subtarefa) com prioridade, prazo, aviso antes e repetição. Ex.: "
    "'pagar a luz sexta 10h, prioridade alta, avisa 1 hora antes, todo mês (30 dias)'.",
    {"titulo": texto("O que fazer"),
     "prioridade": texto("alta, normal ou baixa (padrão normal)"),
     "data": texto("Dia do prazo: hoje, amanhã, sexta, 25/12... (opcional)"),
     "hora": texto("Hora do prazo, ex.: 14:30 (opcional)"),
     "avisar_minutos_antes": numero("Avisar quantos minutos antes do prazo (0 = na hora)"),
     "repetir_dias": numero("Repetir a cada N dias (7 = toda semana; 0 = não repete)"),
     "dentro_de": numero("Id da tarefa principal, para criar como subtarefa")},
    grupo="produtividade", risco=LIVRE, obrigatorios=["titulo"],
)
def tarefa_criar(ctx, titulo: str, prioridade: str = "normal", data: str = "", hora: str = "",
                 avisar_minutos_antes: int = 0, repetir_dias: int = 0, dentro_de: int = 0):
    if _sem_banco(ctx):
        return {"erro": "Sem banco para guardar a tarefa."}
    if not (titulo or "").strip():
        return {"erro": "Diga o que é a tarefa."}
    try:
        prazo = interpretar_prazo(data, hora)
    except ValueError as erro:
        return {"erro": str(erro)}
    pai = int(dentro_de or 0) or None
    if pai and not ctx.banco.tarefa(pai):
        return {"erro": f"Não existe a tarefa {pai} para pôr a subtarefa dentro."}
    nivel = _PRIORIDADES.get(_normal(str(prioridade or "normal")), 2)
    tid = ctx.banco.criar_tarefa(titulo, nivel, prazo, int(avisar_minutos_antes or 0),
                                 int(repetir_dias or 0), pai)
    msg = f"{'Subtarefa' if pai else 'Tarefa'} '{titulo.strip()}' criada"
    if prazo:
        msg += " para " + dt.datetime.fromtimestamp(prazo).strftime("%d/%m às %H:%M")
    return {"id": tid, "mensagem": msg + "."}


@ferramenta(
    "tarefas_listar",
    "Lista as tarefas pendentes com subtarefas: atrasadas primeiro, depois por prioridade e "
    "prazo.",
    {"incluir_feitas": {"type": "boolean", "description": "Mostrar também as concluídas"}},
    grupo="produtividade", risco=LIVRE, obrigatorios=[],
)
def tarefas_listar(ctx, incluir_feitas: bool = False):
    if _sem_banco(ctx):
        return {"tarefas": []}
    tarefas = [_resumo(t) for t in ctx.banco.listar_tarefas(bool(incluir_feitas))]
    return {"tarefas": tarefas, "atrasadas": sum(t["atrasada"] for t in tarefas)}


@ferramenta(
    "tarefa_concluir",
    "Marca uma tarefa como feita (com as subtarefas). Se ela repete, vai para o próximo prazo.",
    {"id": numero("Id da tarefa")}, grupo="produtividade", risco=LIVRE, obrigatorios=["id"],
)
def tarefa_concluir(ctx, id: int):
    if _sem_banco(ctx):
        return {"erro": "Sem banco."}
    t = ctx.banco.concluir_tarefa(int(id))
    if not t:
        return {"erro": f"Não achei a tarefa {id}."}
    if t.get("repetida"):
        quando = dt.datetime.fromtimestamp(t["prazo"]).strftime("%d/%m às %H:%M")
        return {"mensagem": f"Feita! Ela repete: próxima vez em {quando}."}
    return {"mensagem": f"Tarefa '{t['titulo']}' concluída."}


@ferramenta(
    "tarefa_apagar",
    "Apaga uma tarefa e as subtarefas dela.",
    {"id": numero("Id da tarefa")}, grupo="produtividade", risco=MODERADO, obrigatorios=["id"],
)
def tarefa_apagar(ctx, id: int):
    if _sem_banco(ctx):
        return {"erro": "Sem banco."}
    if not ctx.banco.tarefa(int(id)):
        return {"erro": f"Não achei a tarefa {id}."}
    ctx.banco.apagar_tarefa(int(id))
    return {"mensagem": "Tarefa apagada."}


@ferramenta(
    "pomodoro_iniciar",
    "Começa um foco Pomodoro: blocos de foco com pausas curtas e uma pausa longa no fim. "
    "Padrão: 4 ciclos de 25 minutos com pausas de 5 e pausa longa de 15.",
    {"ciclos": numero("Quantos blocos de foco (padrão 4)"),
     "foco_min": numero("Minutos de foco (padrão 25)"),
     "pausa_min": numero("Minutos de pausa curta (padrão 5)"),
     "pausa_longa_min": numero("Minutos da pausa longa no fim (padrão 15; 0 = sem)"),
     "tema": texto("No que vai focar (aparece no nome do timer)")},
    grupo="produtividade", risco=LIVRE, obrigatorios=[],
)
def pomodoro_iniciar(ctx, ciclos: int = 4, foco_min: float = 25, pausa_min: float = 5,
                     pausa_longa_min: float = 15, tema: str = ""):
    if _sem_banco(ctx):
        return {"erro": "Sem banco."}
    ciclos = max(1, min(12, int(ciclos or 4)))
    foco, pausa = float(foco_min or 25) * 60, float(pausa_min or 5) * 60
    longa = float(pausa_longa_min if pausa_longa_min is not None else 15) * 60
    rotulo = f" ({tema.strip()})" if tema and tema.strip() else ""
    atraso, ids = 0.0, []
    for n in range(1, ciclos + 1):
        ids.append(ctx.banco.criar_timer(f"Pomodoro {n}/{ciclos}: fim do foco{rotulo}",
                                         round(foco), atraso))
        atraso += foco
        descanso = longa if n == ciclos else pausa
        if descanso > 0:
            nome = "pausa longa" if n == ciclos else "pausa"
            ids.append(ctx.banco.criar_timer(f"Pomodoro {n}/{ciclos}: fim da {nome}",
                                             round(descanso), atraso))
            atraso += descanso
    return {"timers": ids, "total_min": round(atraso / 60),
            "mensagem": f"Pomodoro iniciado: {ciclos} blocos de {foco / 60:g} minutos. "
                        "Aviso em cada troca."}


@ferramenta(
    "pomodoro_parar",
    "Para o Pomodoro em andamento (cancela os timers dele).",
    {}, grupo="produtividade", risco=LIVRE,
)
def pomodoro_parar(ctx):
    if _sem_banco(ctx):
        return {"erro": "Sem banco."}
    ativos = [t for t in ctx.banco.listar_timers() if t["nome"].startswith("Pomodoro ")]
    for t in ativos:
        ctx.banco.cancelar_timer(t["id"])
    return {"mensagem": f"Pomodoro parado ({len(ativos)} timers cancelados)." if ativos
            else "Não havia Pomodoro em andamento."}
