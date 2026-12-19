"""Proteção do que vai para uma IA na nuvem.

Antes de um pedido sair do PC para um provedor na nuvem (OpenAI, Gemini, Groq, NVIDIA...),
o texto passa por aqui: chaves de API, tokens, chaves privadas, números de cartão, códigos
de verificação (2FA/OTP) e CPF viram marcadores como <CARTAO>. A IA local (Ollama, LM
Studio, llama.cpp no próprio PC ou na rede de casa) recebe o texto original.

A conversa continua funcionando: o modelo entende "<CARTAO>" e responde, só não vê o número.
"""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlparse

from optimus.privacy_guard import _REGRAS

_SEGREDOS = [(regex, marcador) for rotulo, regex, marcador in _REGRAS
             if marcador and rotulo not in ("mac", "ipv4", "home-win", "home-nix", "home-mac")]
_SEGREDOS += [
    (re.compile(r"\bnvapi-[A-Za-z0-9_\-]{20,}"), "<SUA_API_KEY>"),
    (re.compile(r"\bxai-[A-Za-z0-9]{20,}"), "<SUA_API_KEY>"),
    (re.compile(r"\bhf_[A-Za-z0-9]{20,}"), "<SUA_API_KEY>"),
    (re.compile(r"\b\d{8,10}:[A-Za-z0-9_-]{35}\b"), "<TOKEN_TELEGRAM>"),
]
_CARTAO = re.compile(r"\b(?:\d[ .-]?){12,18}\d\b")
_OTP = re.compile(r"(?i)\b(c[oó]digo|code|otp|token|pin|verifica[cç][aã]o|2fa)"
                  r"(\s*(?:de\s+\w+\s*)?(?:[:=é]|is|e)?\s*)(\d{4,8})\b")
_CPF = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")
_REDE_LOCAL = re.compile(r"^(localhost|127\.|10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|"
                         r"\[?::1\]?$|.*\.local$|.*\.lan$)")


def eh_nuvem(url: str) -> bool:
    """True se o endereço não é o próprio PC nem a rede de casa."""
    host = (urlparse(url if "//" in url else f"http://{url}").hostname or "").lower()
    return bool(host) and not _REDE_LOCAL.match(host)


def _luhn(digitos: str) -> bool:
    soma = 0
    for i, c in enumerate(reversed(digitos)):
        n = int(c)
        if i % 2:
            n = n * 2 - 9 if n > 4 else n * 2
        soma += n
    return soma % 10 == 0


def _cartao(m: re.Match[str]) -> str:
    digitos = re.sub(r"\D", "", m.group(0))
    return "<CARTAO>" if 13 <= len(digitos) <= 19 and _luhn(digitos) else m.group(0)


def proteger(texto: str) -> str:
    """Texto com segredos, cartões, códigos de verificação e CPF mascarados."""
    if not texto:
        return texto
    for regex, marcador in _SEGREDOS:
        texto = regex.sub(marcador, texto)
    texto = _CARTAO.sub(_cartao, texto)
    texto = _OTP.sub(lambda m: f"{m.group(1)}{m.group(2)}<CODIGO>", texto)
    return _CPF.sub("<CPF>", texto)


def proteger_mensagens(mensagens: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Cópia das mensagens com o conteúdo de texto protegido (não altera o histórico)."""
    saida = []
    for m in mensagens:
        conteudo = m.get("content")
        if isinstance(conteudo, str):
            m = {**m, "content": proteger(conteudo)}
        elif isinstance(conteudo, list):  # partes multimodais: só as de texto
            m = {**m, "content": [{**p, "text": proteger(p["text"])}
                                  if isinstance(p, dict) and isinstance(p.get("text"), str)
                                  else p for p in conteudo]}
        saida.append(m)
    return saida
