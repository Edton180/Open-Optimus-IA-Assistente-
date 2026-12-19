"""Optimus no Telegram: mande texto ou áudio pelo celular e receba a resposta (e a voz).

Como ligar:
1. No Telegram, fale com o @BotFather, crie um bot e copie o token.
2. `optimus chaves definir telegram.token` (cola o token, fica no cofre do sistema).
3. `optimus telegram` e mande qualquer mensagem para o bot: ele responde com o seu id.
4. `optimus config telegram.permitidos "[123456789]"` com esse id e rode de novo.

Só os ids permitidos conversam com o Optimus; os outros recebem só o próprio id. Ações de
risco (apagar, desligar, instalar...) nunca rodam pelo Telegram: faça no PC.
"""

from __future__ import annotations

import logging
import time
from typing import Any

import httpx

log = logging.getLogger(__name__)
API = "https://api.telegram.org"


class Telegram:
    def __init__(self, token: str, cliente: httpx.Client | None = None):
        if not token:
            raise ValueError("Falta o token do bot: optimus chaves definir telegram.token")
        self.base = f"{API}/bot{token}"
        self.arquivos = f"{API}/file/bot{token}"
        self.http = cliente or httpx.Client(timeout=70)

    def _chamar(self, metodo: str, **kwargs) -> Any:
        r = self.http.post(f"{self.base}/{metodo}", **kwargs)
        dados = r.json()
        if not dados.get("ok"):
            raise RuntimeError(f"Telegram {metodo}: {dados.get('description', r.status_code)}")
        return dados["result"]

    def novidades(self, depois: int, espera: int = 50) -> list[dict]:
        return self._chamar("getUpdates", json={"offset": depois, "timeout": espera,
                                                "allowed_updates": ["message"]})

    def enviar(self, chat: int, texto: str) -> None:
        for i in range(0, max(len(texto), 1), 4000):  # limite de 4096 por mensagem
            self._chamar("sendMessage", json={"chat_id": chat, "text": texto[i:i + 4000] or "…"})

    def enviar_audio(self, chat: int, audio: bytes, formato: str) -> None:
        self._chamar("sendAudio", data={"chat_id": str(chat), "title": "Optimus"},
                     files={"audio": (f"resposta.{formato}", audio)})

    def baixar(self, file_id: str) -> bytes:
        caminho = self._chamar("getFile", json={"file_id": file_id})["file_path"]
        r = self.http.get(f"{self.arquivos}/{caminho}")
        r.raise_for_status()
        return r.content


def permitidos(config) -> set[int]:
    valores = config.get("telegram", "permitidos", []) or []
    if isinstance(valores, (int, str)):
        valores = [valores]
    saida = set()
    for v in valores:
        try:
            saida.add(int(v))
        except (TypeError, ValueError):
            continue
    return saida


def tratar(bot: Telegram, mensagem: dict, agente, config, historicos: dict,
           ouvinte=None, falante=None) -> str:
    """Responde a uma mensagem do Telegram. Devolve o texto enviado."""
    chat = mensagem["chat"]["id"]
    if chat not in permitidos(config):
        aviso = (f"Seu id do Telegram é {chat}. Para conversar comigo, rode no PC: "
                 f'optimus config telegram.permitidos "[{chat}]"')
        bot.enviar(chat, aviso)
        return aviso
    pedido = (mensagem.get("text") or mensagem.get("caption") or "").strip()
    audio = mensagem.get("voice") or mensagem.get("audio")
    if audio and ouvinte is not None:
        pedido = ouvinte.transcrever(bot.baixar(audio["file_id"])).strip()
        if pedido:
            bot.enviar(chat, f"🎙️ {pedido}")
    if not pedido:
        resposta = "Mande texto ou áudio." if ouvinte is not None or not audio else \
            "Para entender áudio, instale o reconhecimento: pip install faster-whisper"
        bot.enviar(chat, resposta)
        return resposta
    historico = historicos.setdefault(chat, [])
    resposta = agente.responder(pedido, historico)
    historico += [{"role": "user", "content": pedido},
                  {"role": "assistant", "content": resposta}]
    del historico[:-20]
    bot.enviar(chat, resposta)
    if audio and falante is not None and config.get("telegram", "responder_com_voz", True):
        try:
            dados, formato = falante.sintetizar(resposta[:1500])
            bot.enviar_audio(chat, dados, formato)
        except Exception as erro:  # noqa: BLE001  sem voz: o texto já foi
            log.warning("Telegram: não consegui gerar a voz: %s", erro)
    return resposta


def rodar(optimus, ao_texto=print) -> None:
    from optimus.chaves import resolver

    config = optimus.config
    bot = Telegram(resolver(config.get("telegram", "token", "")) or "")
    # Pelo Telegram, nada de ações de risco: a pessoa não está na frente do PC.
    agente = optimus.criar_agente(confirmar=lambda *a, **k: False)
    try:
        from optimus.voice.stt import Ouvinte

        ouvinte = Ouvinte(config.get("voz", "modelo_stt") or "small")
    except ImportError:
        ouvinte = None
    try:
        from optimus.voice.tts import Falante

        falante = Falante(config.get("voz", "voz") or "valkyrie",
                          config.get("voz", "velocidade", 1.0), config=config)
    except Exception:  # noqa: BLE001
        falante = None
    ao_texto("Optimus no Telegram: esperando mensagens (Ctrl+C para sair).")
    if not permitidos(config):
        ao_texto("Nenhum id permitido ainda: mande uma mensagem ao bot para descobrir o seu.")
    historicos: dict[int, list] = {}
    depois = 0
    while True:
        try:
            for item in bot.novidades(depois):
                depois = item["update_id"] + 1
                if "message" in item:
                    try:
                        tratar(bot, item["message"], agente, config, historicos,
                               ouvinte, falante)
                    except Exception as erro:  # noqa: BLE001  uma mensagem ruim não para o bot
                        log.warning("Telegram: falha ao responder: %s", erro)
        except (httpx.HTTPError, RuntimeError) as erro:
            ao_texto(f"Telegram sem conexão ({erro}); tentando de novo em 10 s.")
            time.sleep(10)
