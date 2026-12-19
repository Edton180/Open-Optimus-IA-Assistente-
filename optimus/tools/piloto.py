"""Visão da tela e modo piloto: o Optimus olha a tela e usa os programas por você.

- `ver_tela`: tira um print e pergunta a um modelo de visão LOCAL (Ollama) o que aparece.
  A imagem nunca sai do PC; só o texto da descrição volta para a conversa.
- `piloto_*` (Windows): lê os botões, campos e menus da janela em foco pelo nome, do jeito
  que um leitor de tela faz (UI Automation), e clica ou digita neles. É mais preciso e mais
  leve que mandar vídeo da tela: o modelo recebe só uma lista de nomes.

Segurança do piloto: fica no grupo teclado_mouse (desligado por padrão), cada clique e cada
texto digitado passa pela confirmação de risco, e o Optimus se recusa a digitar em campos
de senha. Mouse no canto superior esquerdo interrompe (pyautogui FAILSAFE).
"""

from __future__ import annotations

import base64
import re
import time
from typing import Any

from optimus.safety import LIVRE, MODERADO
from optimus.tools.base import ferramenta, texto

# Famílias de modelo que enxergam imagens no Ollama, da melhor para a mais leve.
VISAO = ("qwen3-vl", "qwen3.8", "qwen3.6", "qwen4", "gemma4", "gemma3", "mistral-small3",
         "llama3.2-vision", "llava", "minicpm-v", "moondream")


def _url_local(config) -> str:
    url = config.get("motor", "url", "") or ""
    if config.get("motor", "backend", "ollama") == "ollama" and url:
        from optimus.protecao_nuvem import eh_nuvem

        if not eh_nuvem(url):
            return url
    return "http://127.0.0.1:11434"


def modelo_visao(config, instalados: list[str]) -> str:
    """Modelo de visão escolhido: o da configuração ou o melhor instalado."""
    pedido = config.get("visao", "modelo", "") if hasattr(config, "get") else ""
    if pedido:
        return pedido
    for familia in VISAO:
        for nome in instalados:
            if nome.lower().startswith(familia):
                return nome
    return ""


def _print_png() -> bytes:
    try:
        import mss
        import mss.tools
    except ImportError as erro:
        raise RuntimeError("Instale o extra de desktop: pip install optimus-assistente[desktop]"
                           ) from erro
    with mss.mss() as tela:
        imagem = tela.grab(tela.monitors[1] if len(tela.monitors) > 1 else tela.monitors[0])
        return mss.tools.to_png(imagem.rgb, imagem.size)


@ferramenta(
    "ver_tela",
    "Olha a tela agora e diz o que aparece (janela aberta, texto, erro, imagem). Usa um "
    "modelo de visão do próprio PC: a imagem não sai do computador.",
    {"pergunta": texto("O que quer saber sobre a tela (opcional)")},
    grupo="geral", risco=LIVRE, obrigatorios=[],
)
def ver_tela(ctx, pergunta: str = ""):
    from optimus.engine.base import ErroMotor
    from optimus.engine.ollama import MotorOllama

    motor = MotorOllama(_url_local(ctx.config), tempo_limite=180)
    modelo = modelo_visao(ctx.config, motor.modelos())
    if not modelo:
        return {"erro": "Nenhum modelo de visão instalado no Ollama. Baixe um, por exemplo: "
                        "ollama pull qwen3-vl:8b (ou gemma4:e4b em PC mais fraco)."}
    try:
        png = _print_png()
    except Exception as erro:  # noqa: BLE001  sem tela (servidor) ou sem o extra
        return {"erro": f"Não consegui tirar o print: {erro}"}
    pedido = (pergunta or "Descreva em português, em poucas frases, o que aparece nesta tela: "
              "programa aberto, textos importantes, mensagens de erro e o que o usuário "
              "parece estar fazendo.")
    mensagens = [{"role": "user", "content": pedido,
                  "images": [base64.b64encode(png).decode()]}]
    try:
        resposta = motor.conversar(mensagens, modelo, opcoes={"temperatura": 0.2,
                                                              "max_resposta": 400})
    except ErroMotor as erro:
        return {"erro": f"O modelo de visão {modelo} não respondeu: {erro}"}
    return {"descricao": resposta.texto.strip(), "modelo": modelo, "local": True}


# ---------------------------------------------------------------------------------- piloto
_CLICAVEIS = {"Button", "MenuItem", "Hyperlink", "ListItem", "TabItem", "CheckBox",
              "RadioButton", "TreeItem", "SplitButton", "MenuBar", "ComboBox"}
_CAMPOS = {"Edit", "ComboBox", "Document"}
_ULTIMA: dict[str, Any] = {"itens": []}


def _janela_em_foco():
    try:
        from pywinauto import Application
    except ImportError as erro:
        raise RuntimeError("O modo piloto funciona no Windows com o extra de desktop: "
                           "pip install optimus-assistente[desktop]") from erro
    app = Application(backend="uia").connect(active_only=True, timeout=5)
    return app.top_window()


def _eh_senha(elemento) -> bool:
    info = getattr(elemento, "element_info", None)
    bruto = getattr(info, "element", None)
    if bool(getattr(bruto, "CurrentIsPassword", False)):
        return True
    nome = (getattr(info, "name", "") or "").lower()
    return bool(re.search(r"senha|password|passcode|\bpin\b|cvv|cart[aã]o", nome))


def _itens(janela) -> list[dict[str, Any]]:
    itens = []
    for elemento in janela.descendants():
        info = elemento.element_info
        tipo = getattr(info, "control_type", "") or ""
        nome = (getattr(info, "name", "") or "").strip()
        if tipo not in _CLICAVEIS | _CAMPOS or not (nome or tipo in _CAMPOS):
            continue
        try:
            if not elemento.is_visible() or not elemento.is_enabled():
                continue
        except Exception:  # noqa: BLE001
            continue
        itens.append({"id": len(itens) + 1, "tipo": tipo, "nome": nome[:80],
                      "campo": tipo in _CAMPOS, "senha": _eh_senha(elemento),
                      "_elemento": elemento})
        if len(itens) >= 150:
            break
    return itens


def _publico(itens):
    return [{k: v for k, v in i.items() if not k.startswith("_")} for i in itens]


def _achar(alvo: str) -> dict[str, Any] | None:
    itens = _ULTIMA["itens"] or _itens(_janela_em_foco())
    alvo = (alvo or "").strip()
    if alvo.isdigit():
        return next((i for i in itens if i["id"] == int(alvo)), None)
    baixo = alvo.casefold()
    exato = [i for i in itens if i["nome"].casefold() == baixo]
    parecido = [i for i in itens if baixo and baixo in i["nome"].casefold()]
    return (exato or parecido or [None])[0]


@ferramenta(
    "piloto_ler_janela",
    "Modo piloto: lista os botões, menus e campos da janela em foco, com um número para "
    "cada um. Use antes de clicar ou digitar.",
    grupo="teclado_mouse", risco=LIVRE, obrigatorios=[],
)
def piloto_ler_janela(ctx):
    try:
        janela = _janela_em_foco()
        _ULTIMA["itens"] = _itens(janela)
    except Exception as erro:  # noqa: BLE001
        return {"erro": str(erro)}
    return {"janela": janela.window_text(), "total": len(_ULTIMA["itens"]),
            "itens": _publico(_ULTIMA["itens"])}


@ferramenta(
    "piloto_clicar",
    "Modo piloto: clica num botão, menu, aba ou link da janela em foco pelo nome ou número "
    "(veja piloto_ler_janela).",
    {"alvo": texto("Nome ou número do item")}, grupo="teclado_mouse", risco=MODERADO,
)
def piloto_clicar(ctx, alvo: str):
    try:
        item = _achar(alvo)
        if not item:
            return {"erro": f"Não achei '{alvo}' na janela. Leia a janela de novo."}
        item["_elemento"].click_input()
    except Exception as erro:  # noqa: BLE001
        return {"erro": str(erro)}
    _ULTIMA["itens"] = []  # a tela mudou: a próxima ação relê a janela
    time.sleep(0.4)
    return {"mensagem": f"Cliquei em {item['nome'] or item['tipo']}."}


@ferramenta(
    "piloto_digitar",
    "Modo piloto: escreve um texto num campo da janela em foco (pelo nome ou número). "
    "Nunca digita em campos de senha ou de cartão.",
    {"campo": texto("Nome ou número do campo"), "texto": texto("O que escrever"),
     "enter": {"type": "boolean", "description": "Apertar Enter depois"}},
    grupo="teclado_mouse", risco=MODERADO, obrigatorios=["campo", "texto"],
)
def piloto_digitar(ctx, campo: str, texto: str, enter: bool = False):
    try:
        item = _achar(campo)
        if not item:
            return {"erro": f"Não achei o campo '{campo}'. Leia a janela de novo."}
        if item["senha"]:
            return {"erro": "Esse campo é de senha ou cartão: por segurança, digite você."}
        elemento = item["_elemento"]
        elemento.click_input()
        elemento.type_keys(texto + ("{ENTER}" if enter else ""), with_spaces=True,
                           with_newlines=True, pause=0.01)
    except Exception as erro:  # noqa: BLE001
        return {"erro": str(erro)}
    _ULTIMA["itens"] = []
    return {"mensagem": f"Escrevi em {item['nome'] or item['tipo']}."}

