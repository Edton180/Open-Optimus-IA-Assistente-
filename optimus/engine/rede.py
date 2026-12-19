"""Rede de motores: outros computadores e outras IAs.

O usuário pode cadastrar vários destinos (o próprio PC, outro PC da casa com placa de
vídeo melhor, ou um provedor na nuvem). O Optimus testa quem está ligado e manda o pedido
para o melhor destino disponível, na ordem de prioridade. Se um cair no meio, tenta o
próximo. Assim um notebook fraco pode usar a placa de vídeo do PC da sala.

Exemplo no config.toml:

    [[destinos]]
    nome = "PC da sala"
    backend = "ollama"
    url = "http://192.168.0.20:11434"
    modelo = "qwen3.5:27b"
    prioridade = 1

    [[destinos]]
    nome = "OpenRouter"
    backend = "openai"
    url = "https://openrouter.ai/api/v1"
    chave_api = "sk-..."
    modelo = "qualquer-modelo"
    prioridade = 9
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Any

from optimus.engine.base import ErroMotor, Motor, Resposta
from optimus.engine.ollama import MotorOllama
from optimus.engine.openai_compat import MotorOpenAI

# Provedores conhecidos com API compatível com a da OpenAI. O usuário só põe a chave.
PROVEDORES: dict[str, dict[str, str]] = {
    # Modelos padrão conferidos em 19/12/2026. Se o provedor aposentar um deles, o Optimus
    # troca sozinho por um parecido da lista do provedor (veja substituto()).
    "openai": {"url": "https://api.openai.com/v1", "modelo": "gpt-6.1-terra"},
    "anthropic": {"url": "https://api.anthropic.com/v1", "modelo": "claude-sonnet-5-5"},
    "gemini": {"url": "https://generativelanguage.googleapis.com/v1beta/openai",
               "modelo": "gemini-3.5-flash-lite"},
    "groq": {"url": "https://api.groq.com/openai/v1", "modelo": "llama-3.3-70b-versatile"},
    "openrouter": {"url": "https://openrouter.ai/api/v1", "modelo": "openrouter/auto"},
    "deepseek": {"url": "https://api.deepseek.com/v1", "modelo": "deepseek-chat"},
    "mistral": {"url": "https://api.mistral.ai/v1", "modelo": "mistral-large-latest"},
    "cerebras": {"url": "https://api.cerebras.ai/v1", "modelo": "gpt-oss-120b"},
    "qwen": {"url": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
             "modelo": "qwen3.8-flash"},
    # Modelo vazio = o Optimus escolhe sozinho na lista do provedor (/models).
    "moonshot": {"url": "https://api.moonshot.ai/v1", "modelo": ""},
    "zai": {"url": "https://api.z.ai/api/paas/v4", "modelo": ""},
    # NVIDIA build.nvidia.com: chave grátis (nvapi-...), modelos Nemotron sem custo.
    "nvidia": {"url": "https://integrate.api.nvidia.com/v1", "modelo": "", "preferir": "nemotron"},
    "xai": {"url": "https://api.x.ai/v1", "modelo": ""},
    "together": {"url": "https://api.together.xyz/v1", "modelo": ""},
    "fireworks": {"url": "https://api.fireworks.ai/inference/v1", "modelo": ""},
    "sambanova": {"url": "https://api.sambanova.ai/v1", "modelo": ""},
    "huggingface": {"url": "https://router.huggingface.co/v1", "modelo": ""},
    "lmstudio": {"url": "http://127.0.0.1:1234/v1", "modelo": ""},
    "llamacpp": {"url": "http://127.0.0.1:8080/v1", "modelo": ""},
    "vllm": {"url": "http://127.0.0.1:8000/v1", "modelo": ""},
}

# Ao escolher sozinho o modelo de um provedor, prefere nomes com estas palavras (na ordem).
# Modelos ":free" primeiro (OpenRouter), depois os grandes de uso geral.
PREFERENCIA = (":free", "instruct", "chat", "turbo", "flash", "")
_EVITAR = ("embed", "whisper", "tts", "audio", "image", "vision-preview", "guard", "rerank",
           "moderation", "transcribe", "realtime", "live", "search-preview", "computer-use",
           "dall-e", "sora", "veo", "imagen", "babbage", "davinci")
# Palavras que dizem o "tamanho" de um modelo na nuvem: o substituto mantém a mesma faixa.
_FAIXAS = ("nano", "mini", "lite", "flash", "small", "haiku", "turbo", "versatile", "plus",
           "chat", "pro", "large", "max", "sonnet", "opus")
# Mensagens de erro de modelo aposentado, renomeado ou inexistente.
_MODELO_SUMIU = re.compile(
    r"model[\w\s\"'`:.-]{0,80}(not.?found|does not exist|deprecat|decommission|retired|"
    r"no longer|not supported|unknown|invalid|unavailable|shut ?down)|model_not_found|"
    r"(unknown|invalid|unsupported) model", re.IGNORECASE)


def modelo_sumiu(erro: str) -> bool:
    """O erro diz que o modelo pedido não existe mais neste provedor?"""
    return bool(_MODELO_SUMIU.search(erro or ""))


def substituto(lista: list[str], antigo: str) -> str:
    """Modelo da lista que melhor substitui um aposentado: mesma família e mesma faixa,
    na versão mais nova (nomes maiores na ordem alfabética costumam ser os mais novos)."""
    bons = [m for m in lista if m != antigo and not any(e in m.lower() for e in _EVITAR)]
    if not bons:
        return ""
    familia = (re.match(r"[a-z]+", (antigo or "").lower().split("/")[-1]) or [""])[0]
    mesmos = [m for m in bons if familia and m.lower().split("/")[-1].startswith(familia)]
    candidatos = mesmos or bons
    faixa = next((f for f in _FAIXAS if f in (antigo or "").lower()), "")
    if faixa:
        candidatos = [m for m in candidatos if faixa in m.lower()] or candidatos
    # Sem data no fim (ex.: -2025-04-14) primeiro: o apelido aponta sempre para o atual.
    sem_data = [m for m in candidatos if not re.search(r"\d{4}-?\d{2}-?\d{2}$", m)]
    return sorted(sem_data or candidatos, reverse=True)[0]


def escolher_modelo(lista: list[str], preferir: str = "") -> str:
    """Escolhe um modelo de conversa razoável na lista de um provedor."""
    bons = [m for m in lista if not any(e in m.lower() for e in _EVITAR)]
    if preferir:
        achados = [m for m in bons if preferir in m.lower()]
        if achados:
            return sorted(achados, reverse=True)[0]
    for palavra in PREFERENCIA:
        achados = [m for m in bons if palavra in m.lower()]
        if achados:
            return achados[0]
    return lista[0] if lista else ""



@dataclass
class Destino:
    nome: str
    motor: Motor
    modelo: str = ""
    prioridade: int = 5
    local: bool = True
    testar: bool = True  # False = sempre tenta (provedor único: não há para onde fugir)
    preferir: str = ""  # palavra do modelo preferido quando o Optimus escolhe sozinho
    _ultimo_teste: float = field(default=float("-inf"), repr=False)  # nunca testado
    _ligado: bool = field(default=False, repr=False)

    def ligado(self, cache_segundos: float = 30.0) -> bool:
        if not self.testar:
            return True
        agora = time.monotonic()
        # Destino desligado só é testado de novo depois de 2 minutos, para não atrasar pedidos.
        espera = cache_segundos if self._ligado else 120.0
        if agora - self._ultimo_teste > espera:
            self._ligado = self.motor.disponivel()
            self._ultimo_teste = agora
        return self._ligado

    def modelo_para(self, geral: str) -> str:
        """Modelo deste destino. Na nuvem sem modelo definido, escolhe um na lista dele."""
        if self.modelo:
            return self.modelo
        if self.local:
            return geral
        try:
            self.modelo = escolher_modelo(self.motor.modelos(), self.preferir)
        except Exception:  # noqa: BLE001
            self.modelo = ""
        return self.modelo or geral

    def trocar_modelo_aposentado(self, erro: str) -> bool:
        """Se o provedor aposentou o modelo, escolhe outro parecido na lista dele."""
        if self.local or not self.modelo or not modelo_sumiu(erro):
            return False
        try:
            novo = substituto(self.motor.modelos(), self.modelo)
        except Exception:  # noqa: BLE001
            return False
        if not novo:
            return False
        self.modelo = novo
        return True

    def descartar(self) -> None:
        self._ligado = False
        self._ultimo_teste = time.monotonic()


def destinos_gratis(config) -> list[Destino]:
    """IA grátis automática: provedores com plano gratuito, na ordem, e a IA local no fim.

    Se um bater no limite gratuito (erro 429) ou cair, o pedido passa para o próximo e ele
    fica de lado por 2 minutos. Só entram os provedores com chave cadastrada.
    """
    saida = []
    for i, nome in enumerate(config.get("provedores", "gratis", []) or []):
        nome = str(nome).lower()
        chave = config.get("provedores", f"{nome}_chave", "")
        if nome not in PROVEDORES or not chave:
            continue
        info = PROVEDORES[nome]
        modelo = config.get("provedores", f"{nome}_modelo", "") or info["modelo"]
        saida.append(Destino(nome=nome, motor=MotorOpenAI(info["url"], chave_api=chave),
                             modelo=modelo, prioridade=i + 1, local=False,
                             preferir=info.get("preferir", "")))
    url_local = config.get("motor", "url", "") or "http://127.0.0.1:11434"
    if "11434" not in url_local:
        url_local = "http://127.0.0.1:11434"
    saida.append(Destino(nome="IA local", motor=MotorOllama(url_local), prioridade=99))
    return saida


def criar_destino(dados: dict[str, Any]) -> Destino:
    backend = (dados.get("backend") or "ollama").lower()
    url = dados.get("url", "")
    modelo = dados.get("modelo", "")
    if backend in PROVEDORES and not url:
        url = PROVEDORES[backend]["url"]
        modelo = modelo or PROVEDORES[backend]["modelo"]
    if backend == "ollama":
        motor: Motor = MotorOllama(url or "http://127.0.0.1:11434")
    else:
        from optimus.chaves import resolver

        motor = MotorOpenAI(url, chave_api=resolver(dados.get("chave_api", "")) or "")
    local = any(p in url for p in ("127.0.0.1", "localhost", "192.168.", "10.", "172.16."))
    return Destino(nome=dados.get("nome") or backend, motor=motor, modelo=modelo,
                   prioridade=int(dados.get("prioridade", 5)), local=local,
                   preferir=PROVEDORES.get(backend, {}).get("preferir", ""))


class MotorRede(Motor):
    """Encaminha para o primeiro destino ligado; o modelo de cada destino vale sobre o geral."""

    nome = "rede"

    def __init__(self, destinos: list[Destino]):
        self.destinos = sorted(destinos, key=lambda d: d.prioridade)
        self.ultimo_destino: Destino | None = None

    def _candidatos(self) -> list[Destino]:
        return [d for d in self.destinos if d.ligado()]

    def conversar(self, mensagens, modelo, ferramentas=None, opcoes=None,
                  ao_pedaco=None, cancelado=None) -> Resposta:
        erros = []
        for destino in self._candidatos():
            enviados: list[str] = []

            def repassar(pedaco, enviados=enviados):
                enviados.append(pedaco)
                if ao_pedaco is not None:
                    ao_pedaco(pedaco)

            for tentativa in range(2):
                try:
                    resposta = destino.motor.conversar(mensagens, destino.modelo_para(modelo),
                                                       ferramentas, opcoes, ao_pedaco=repassar,
                                                       cancelado=cancelado)
                    self.ultimo_destino = destino
                    resposta.modelo = f"{resposta.modelo} @ {destino.nome}"
                    return resposta
                except ErroMotor as erro:
                    # Modelo aposentado pelo provedor: tenta uma vez com um parecido.
                    if (tentativa == 0 and not enviados
                            and destino.trocar_modelo_aposentado(str(erro))):
                        continue
                    destino.descartar()
                    erros.append(f"{destino.nome}: {erro}")
                    break
            if enviados:  # já mostrou parte da resposta: não repete em outro destino
                break
        raise ErroMotor("Nenhum destino respondeu. " + " | ".join(erros or ["todos desligados"]))

    def transmitir(self, mensagens, modelo, opcoes=None):
        for destino in self._candidatos():
            try:
                yield from destino.motor.transmitir(mensagens, destino.modelo_para(modelo), opcoes)
                self.ultimo_destino = destino
                return
            except ErroMotor:
                destino.descartar()
        raise ErroMotor("Nenhum destino respondeu.")

    def disponivel(self) -> bool:
        return bool(self._candidatos())

    def modelos(self) -> list[str]:
        nomes: list[str] = []
        for destino in self._candidatos():
            nomes.extend(f"{m}" for m in destino.motor.modelos())
        return sorted(set(nomes))

    def baixar(self, modelo, progresso=None) -> bool:
        locais = [d for d in self._candidatos() if d.local]
        for destino in locais:
            if destino.motor.baixar(modelo, progresso):
                return True
        if not locais and progresso:
            progresso({"error": "nenhum Ollama ligado neste PC para baixar o modelo"})
        return False

    def estado(self) -> list[dict[str, Any]]:
        return [{"nome": d.nome, "modelo": d.modelo, "prioridade": d.prioridade,
                 "ligado": d.ligado(), "local": d.local} for d in self.destinos]
