"""Conexões: WhatsApp (mensagem pronta), e-mails (Gmail, Outlook, Yahoo, iCloud), Todoist,
automações (Zapier, Make, n8n, IFTTT) e Smart Life.

Cada conexão é ligada uma vez no config (ou na tela Configurações) e depois usada por voz ou
texto. Nada é enviado sozinho para terceiros:
- WhatsApp só ABRE a conversa com o texto pronto; quem aperta enviar é você.
- E-mail é só leitura (IMAP com "senha de app"); nada é apagado nem marcado como lido.
- Automações disparam apenas os webhooks que você cadastrou, pelo nome, e pedem "sim".
"""

from __future__ import annotations

import email
import email.header
import email.utils
import imaplib
import re
import urllib.parse
import webbrowser
from typing import Any

from optimus.safety import CRITICO, LIVRE, MODERADO
from optimus.tools.base import ferramenta, numero, sistema, texto
from optimus.tools.utilitarios import _normal


# --------------------------------------------------------------------------- utilidades
def _achar(itens: list[dict], nome: str, campo: str = "nome") -> dict | None:
    alvo = _normal(nome or "")
    if not alvo:
        return None
    exato = [i for i in itens if _normal(str(i.get(campo, ""))) == alvo]
    if exato:
        return exato[0]
    return next((i for i in itens if alvo in _normal(str(i.get(campo, "")))), None)


# --------------------------------------------------------------------------- WhatsApp
def link_whatsapp(telefone: str, mensagem: str, app: bool = False) -> str:
    numero_limpo = re.sub(r"\D", "", telefone or "")
    if numero_limpo and len(numero_limpo) <= 11:  # número brasileiro sem o 55
        numero_limpo = "55" + numero_limpo
    if app:
        return "whatsapp://send?" + urllib.parse.urlencode(
            {"phone": numero_limpo, "text": mensagem}, quote_via=urllib.parse.quote)
    return f"https://wa.me/{numero_limpo}?text={urllib.parse.quote(mensagem)}"


@ferramenta(
    "whatsapp_preparar",
    "Abre o WhatsApp com a mensagem pronta para um contato ('manda para a mãe que chego às "
    "8h'). Não envia sozinho: a pessoa confere e aperta enviar. Contatos ficam em "
    "[[contatos]] no config (nome e telefone) ou passe o número.",
    {"para": texto("Nome do contato (da lista) ou número com DDD"),
     "mensagem": texto("Texto da mensagem")},
    grupo="internet", risco=MODERADO, obrigatorios=["para", "mensagem"],
)
def whatsapp_preparar(ctx, para: str, mensagem: str, abrir=None):
    contatos = ctx.config.dados.get("contatos") or []
    contato = _achar(contatos, para)
    telefone = (contato or {}).get("telefone") or (para if re.search(r"\d{8,}", re.sub(
        r"\D", "", para or "")) else "")
    if not telefone:
        nomes = ", ".join(c.get("nome", "") for c in contatos) or "nenhum"
        return {"erro": f"Não conheço '{para}'. Contatos salvos: {nomes}. Adicione em "
                        "[[contatos]] (nome, telefone) ou diga o número."}
    app = sistema() in ("windows", "macos")
    link = link_whatsapp(telefone, mensagem, app=app)
    (abrir or webbrowser.open)(link)
    quem = (contato or {}).get("nome") or telefone
    return {"mensagem": f"Abri a conversa com {quem} e a mensagem está pronta. Confira e "
                        "aperte enviar."}


# --------------------------------------------------------------------------- e-mail
SERVIDORES_IMAP = {"gmail": "imap.gmail.com", "outlook": "outlook.office365.com",
                   "hotmail": "outlook.office365.com", "yahoo": "imap.mail.yahoo.com",
                   "icloud": "imap.mail.me.com"}


def _decodificar(valor: str | None) -> str:
    if not valor:
        return ""
    partes = []
    for pedaco, cod in email.header.decode_header(valor):
        if isinstance(pedaco, bytes):
            partes.append(pedaco.decode(cod or "utf-8", errors="replace"))
        else:
            partes.append(pedaco)
    return "".join(partes).strip()


def _corpo_texto(msg) -> str:
    for parte in (msg.walk() if msg.is_multipart() else [msg]):
        if parte.get_content_type() == "text/plain" and not parte.get_filename():
            dados = parte.get_payload(decode=True) or b""
            return dados.decode(parte.get_content_charset() or "utf-8", errors="replace")
    for parte in (msg.walk() if msg.is_multipart() else [msg]):
        if parte.get_content_type() == "text/html":
            dados = (parte.get_payload(decode=True) or b"").decode(
                parte.get_content_charset() or "utf-8", errors="replace")
            return re.sub(r"<[^>]+>", " ", dados)
    return ""


def ler_caixa(conta: dict, quantidade: int = 10, so_nao_lidos: bool = True,
              conectar=imaplib.IMAP4_SSL) -> list[dict[str, Any]]:
    servidor = conta.get("servidor") or SERVIDORES_IMAP.get(
        _normal(conta.get("provedor", "")), "")
    if not servidor:
        raise ValueError(f"Conta '{conta.get('nome')}' sem servidor IMAP.")
    imap = conectar(servidor, int(conta.get("porta") or 993))
    try:
        imap.login(conta["usuario"], conta["senha"])
        imap.select("INBOX", readonly=True)  # só leitura: não marca nada como lido
        _, dados = imap.search(None, "UNSEEN" if so_nao_lidos else "ALL")
        ids = (dados[0] or b"").split()[-max(1, quantidade):]
        saida = []
        for ident in reversed(ids):
            _, partes = imap.fetch(ident, "(BODY.PEEK[])")
            bruto = next((p[1] for p in partes if isinstance(p, tuple)), b"")
            msg = email.message_from_bytes(bruto)
            trecho = re.sub(r"\s+", " ", _corpo_texto(msg)).strip()[:400]
            saida.append({"de": _decodificar(msg.get("From")),
                          "assunto": _decodificar(msg.get("Subject")) or "(sem assunto)",
                          "data": msg.get("Date", ""), "trecho": trecho})
        return saida
    finally:
        try:
            imap.logout()
        except Exception:  # noqa: BLE001
            pass


@ferramenta(
    "emails_ler",
    "Lê os e-mails novos (Gmail, Outlook, Yahoo, iCloud) para resumir: remetente, assunto e "
    "um trecho. Só leitura. Contas em [[emails]] no config (nome, provedor, usuario, senha de "
    "app).",
    {"conta": texto("Nome da conta (vazio = todas)"),
     "quantidade": numero("Quantos e-mails por conta (padrão 10)"),
     "todos": {"type": "boolean", "description": "Incluir os já lidos (padrão: só não lidos)"}},
    grupo="internet", risco=LIVRE, obrigatorios=[],
)
def emails_ler(ctx, conta: str = "", quantidade: int = 10, todos: bool = False, conectar=None):
    contas = ctx.config.dados.get("emails") or []
    if not contas:
        return {"erro": "Nenhuma conta de e-mail ligada. Em Configurações, adicione em [[emails]]: "
                        "nome, provedor (gmail, outlook, yahoo, icloud), usuario e uma 'senha de "
                        "app' (não a senha normal)."}
    escolhidas = [_achar(contas, conta)] if conta else contas
    if conta and not escolhidas[0]:
        return {"erro": f"Não há conta '{conta}'. Contas: "
                        + ", ".join(c.get("nome", "") for c in contas)}
    saida, erros = {}, {}
    for c in escolhidas:
        try:
            saida[c.get("nome") or c.get("usuario")] = ler_caixa(
                c, int(quantidade or 10), not todos, **({"conectar": conectar} if conectar else {}))
        except Exception as erro:  # noqa: BLE001 - senha errada, sem rede...
            erros[c.get("nome") or "conta"] = f"{type(erro).__name__}: {erro}"[:200]
    resultado: dict[str, Any] = {"caixas": saida}
    if erros:
        resultado["erros"] = erros
    return resultado


# --------------------------------------------------------------------------- Todoist
TODOIST = "https://api.todoist.com/api/v1"


def _todoist(ctx, cliente):
    import httpx

    chave = ctx.config.get("todoist", "token", "")
    if not chave:
        raise PermissionError("Todoist não ligado. Pegue o token em todoist.com > Configurações "
                              "> Integrações > Desenvolvedor e rode: optimus chaves definir "
                              "todoist.token")
    return cliente or httpx.Client(timeout=15), {"Authorization": f"Bearer {chave}"}


@ferramenta(
    "todoist",
    "Tarefas do Todoist (nuvem): 'listar' (de hoje e atrasadas, ou com filtro), 'criar' "
    "(com prazo em português, ex.: 'amanhã às 10h') e 'concluir'.",
    {"acao": texto("listar | criar | concluir"),
     "texto": texto("O que criar, ou o filtro do Todoist ao listar (ex.: 'hoje')"),
     "prazo": texto("Prazo ao criar, em português (ex.: 'sexta 18h')"),
     "id": texto("Id da tarefa para concluir")},
    grupo="produtividade", risco=LIVRE, obrigatorios=["acao"],
)
def todoist(ctx, acao: str = "listar", texto: str = "", prazo: str = "", id: str = "",
            cliente=None):
    try:
        dono, cab = _todoist(ctx, cliente)
    except PermissionError as erro:
        return {"erro": str(erro)}
    try:
        acao = (acao or "listar").lower()
        if acao == "criar":
            if not texto:
                return {"erro": "Diga o que é a tarefa."}
            corpo = {"content": texto}
            if prazo:
                corpo.update(due_string=prazo, due_lang="pt")
            r = dono.post(f"{TODOIST}/tasks", headers=cab, json=corpo)
            r.raise_for_status()
            return {"id": r.json().get("id"), "mensagem": f"Criei no Todoist: {texto}."}
        if acao == "concluir":
            r = dono.post(f"{TODOIST}/tasks/{id}/close", headers=cab)
            r.raise_for_status()
            return {"mensagem": "Concluída no Todoist."}
        filtro = texto or "today | overdue"
        r = dono.get(f"{TODOIST}/tasks/filter", headers=cab, params={"query": filtro})
        r.raise_for_status()
        dados = r.json()
        itens = dados.get("results", dados) if isinstance(dados, dict) else dados
        return {"tarefas": [{"id": t["id"], "titulo": t["content"],
                             "prazo": (t.get("due") or {}).get("string", "")} for t in itens]}
    except Exception as erro:  # noqa: BLE001
        return {"erro": f"O Todoist não respondeu direito: {erro}"}
    finally:
        if cliente is None:
            dono.close()


# --------------------------------------------------------------------------- automações
@ferramenta(
    "automacao_disparar",
    "Dispara uma automação cadastrada pelo nome (Zapier, Make, n8n, IFTTT ou qualquer "
    "webhook): 'roda a planilha de gastos', 'avisa a equipe'. Sem nome, lista as cadastradas. "
    "Cadastro em [[automacoes]] no config: nome, url e, se quiser, descricao.",
    {"nome": texto("Nome da automação"),
     "dados": texto("Texto para mandar junto (opcional)")},
    grupo="internet", risco=lambda args, ctx: _risco_automacao(args, ctx), obrigatorios=[],
)
def automacao_disparar(ctx, nome: str = "", dados: str = "", cliente=None):
    import httpx

    lista = ctx.config.dados.get("automacoes") or []
    if not nome:
        return {"automacoes": [{"nome": a.get("nome"), "descricao": a.get("descricao", "")}
                               for a in lista]}
    alvo = _achar(lista, nome)
    if not alvo:
        return {"erro": f"Não tenho a automação '{nome}'. Cadastradas: "
                        + (", ".join(a.get("nome", "") for a in lista) or "nenhuma")}
    dono = cliente or httpx.Client(timeout=20)
    try:
        r = dono.post(alvo["url"], json={"origem": "Optimus", "automacao": alvo.get("nome"),
                                         "texto": dados})
        r.raise_for_status()
    except Exception as erro:  # noqa: BLE001
        return {"erro": f"A automação '{alvo.get('nome')}' não respondeu: {erro}"}
    finally:
        if cliente is None:
            dono.close()
    return {"mensagem": f"Automação '{alvo.get('nome')}' disparada."}


def _risco_automacao(args, ctx):
    from optimus.safety import Avaliacao

    if not args.get("nome"):
        return Avaliacao(LIVRE, "listar as automações")
    return Avaliacao(CRITICO, f"disparar a automação '{args['nome']}' (age fora do PC)")


# --------------------------------------------------------------------------- Smart Life
@ferramenta(
    "smartlife_controlar",
    "Liga, desliga ou alterna lâmpadas e tomadas Smart Life/Tuya na rede local, pelo nome. "
    "Aparelhos em [[smartlife]] no config: nome, id, ip, chave_local (do 'tinytuya wizard').",
    {"nome": texto("Nome do aparelho, ex.: 'lâmpada da sala'"),
     "acao": texto("ligar | desligar | alternar | ver")},
    grupo="casa", risco=MODERADO, obrigatorios=["nome", "acao"],
)
def smartlife_controlar(ctx, nome: str, acao: str = "alternar", fabrica=None):
    aparelhos = ctx.config.dados.get("smartlife") or []
    alvo = _achar(aparelhos, nome)
    if not alvo:
        return {"erro": f"Não conheço '{nome}'. Aparelhos: "
                        + (", ".join(a.get("nome", "") for a in aparelhos) or "nenhum")}
    if fabrica is None:
        try:
            import tinytuya  # type: ignore[import-not-found]
        except ImportError:
            return {"erro": "Instale o controle local Tuya: pip install tinytuya"}
        fabrica = tinytuya.OutletDevice
    aparelho = fabrica(alvo["id"], alvo.get("ip") or "Auto", alvo["chave_local"])
    aparelho.set_version(float(alvo.get("versao", 3.3)))
    acao = (acao or "alternar").lower()
    if acao in ("ver", "estado"):
        estado = aparelho.status().get("dps", {}).get("1")
        return {"ligado": estado}
    if acao == "alternar":
        acao = "desligar" if aparelho.status().get("dps", {}).get("1") else "ligar"
    (aparelho.turn_on if acao == "ligar" else aparelho.turn_off)()
    return {"mensagem": f"{alvo['nome']}: {'ligado' if acao == 'ligar' else 'desligado'}."}
