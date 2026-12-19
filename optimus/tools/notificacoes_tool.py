"""Ferramenta para ler as notificações recentes (WhatsApp e outros) que o Optimus viu."""

from __future__ import annotations

from optimus import notificacoes
from optimus.safety import LIVRE
from optimus.tools.base import ferramenta, texto


@ferramenta(
    "notificacoes_ver",
    "Mostra as últimas notificações do PC (WhatsApp, Telegram, e-mail...). Precisa ligar em "
    "[notificacoes] ativo = true. Sem app, mostra as dos apps escolhidos no config.",
    {"app": texto("Filtrar por app, ex.: whatsapp")},
    grupo="produtividade", risco=LIVRE, obrigatorios=[],
)
def notificacoes_ver(ctx, app: str = ""):
    if not ctx.config.get("notificacoes", "ativo", False):
        return {"erro": "As notificações estão desligadas. Ligue em Configurações (ou "
                        "[notificacoes] ativo = true) e reabra o Optimus."}
    apps = [app] if app else (ctx.config.get("notificacoes", "apps", []) or [])
    itens = notificacoes.recentes(apps)
    return {"notificacoes": itens} if itens else {"mensagem": "Nenhuma notificação nova."}
