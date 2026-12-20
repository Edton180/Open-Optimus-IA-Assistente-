"""Põe tarefas, lembretes, um timer e notas de exemplo no OPTIMUS_HOME para os prints.

    OPTIMUS_HOME=/tmp/prints python scripts/semear_demo.py
Rode antes de abrir o servidor demo. Nunca rode no seu OPTIMUS_HOME de verdade.
"""

import os
import sys
import time

from optimus.banco import Banco
from optimus.config import pasta_base

if not os.environ.get("OPTIMUS_HOME"):
    sys.exit("Defina OPTIMUS_HOME para uma pasta de teste (ex.: /tmp/prints).")

banco = Banco(pasta_base() / "optimus.db")
agora = time.time()
banco.marcar_tarefa_avisada(banco.criar_tarefa("Ligar para o banco", prioridade=1,
                                                prazo=agora - 1800))
pai = banco.criar_tarefa("Enviar proposta do cliente", prioridade=1, prazo=agora + 3 * 3600)
banco.criar_tarefa("Revisar os valores", pai=pai)
banco.criar_tarefa("Comprar ração", prioridade=2, prazo=agora + 26 * 3600)
banco.criar_tarefa("Ler 20 páginas", prioridade=3, repetir_dias=1)
banco.criar_lembrete("Reunião com a equipe", agora + 45 * 60)
banco.criar_lembrete("Remédio", agora + 5 * 3600)
banco.criar_timer("Foco", 25 * 60)
if not banco.fatos():
    for fato in ("Meu nome é Kaik e trabalho com vendas", "Minha cachorra se chama Mel",
                 "A Mel come ração de frango", "Prefiro reuniões de manhã",
                 "As reuniões de vendas são às segundas", "Meu time de futebol é o Grêmio",
                 "Gosto de café sem açúcar", "O café da manhã é às 7h"):
        banco.lembrar_fato(fato)
notas = pasta_base() / "notas" / "anotacoes.md"
notas.parent.mkdir(parents=True, exist_ok=True)
if not notas.exists():
    notas.write_text("- Senha do Wi-Fi da visita na geladeira\n- Ideia: widget de câmbio\n",
                     encoding="utf-8")
print("Demo semeada em", pasta_base())
