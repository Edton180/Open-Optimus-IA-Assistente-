"""Conversa por voz no terminal: palavra de ativação + modo conversa.

Diga "Optimus, ..." para chamar. Depois de cada resposta, por alguns segundos, dá para
continuar falando sem repetir a palavra (modo conversa). Diga "pode parar" ou "tchau" para
encerrar o modo conversa. Ctrl+C sai.
"""

from __future__ import annotations

import re
import time

from optimus.safety import interpretar_confirmacao
from optimus.voice.stt import (Ouvinte, contem_palavra_ativacao, gravar_ate_silencio,
                               ouvir_android)
from optimus.voice import voz_id
from optimus.voice.tts import Falante

JANELA_CONVERSA = 25.0


def conversar_por_voz(agente, config, ao_texto=print) -> None:
    from optimus.tools.base import no_android

    voz_cfg = config["voz"]
    falante = Falante(voz_cfg.get("voz") or "valkyrie", voz_cfg.get("velocidade", 1.0),
                      config=config)
    ouvinte = None if no_android() else Ouvinte(
        voz_cfg.get("modelo_stt") or (agente.perfil.modelo_stt if agente.perfil else "small"))
    palavra = voz_cfg.get("palavra_ativacao") or "optimus"
    historico: list[dict] = []
    ultima_resposta = 0.0

    def ouvir() -> str:
        if ouvinte is None:
            return ouvir_android()
        audio = gravar_ate_silencio()
        if audio is None:
            return ""
        if voz_id.ativa(config):
            try:
                dono, nota = voz_id.e_o_dono(audio, voz_id.limiar(config))
            except voz_id.ErroVozId as erro:
                ao_texto(f"[voz id] {erro}")
                dono, nota = True, 0.0
            if not dono:  # TV, vídeo ou outra pessoa: ignora sem nem transcrever
                ao_texto(f"[voz id] voz de outra pessoa ignorada (semelhança {nota})")
                return ""
        return ouvinte.transcrever(audio)

    def confirmar_por_voz(chamada, avaliacao) -> bool:
        exigencia = ' Diga "confirmo" para continuar.' if avaliacao.nivel >= 2 else \
            " Posso continuar?"
        pergunta = f"Atenção: vou {avaliacao.motivo}.{exigencia}"
        ao_texto(f"[confirmação] {pergunta}")
        falante.falar(pergunta)
        resposta = ouvir()
        ao_texto(f"[você] {resposta}")
        return interpretar_confirmacao(resposta, avaliacao.nivel)

    agente.confirmar = confirmar_por_voz
    ao_texto(f'Ouvindo. Diga "{palavra.capitalize()}" para chamar (Ctrl+C para sair). '
             f"Voz: {falante.voz.nome} ({falante.voz.descricao}).")
    falante.falar("Optimus online. Estou ouvindo.")
    while True:
        texto = ouvir()
        if not texto:
            continue
        em_conversa = time.monotonic() - ultima_resposta < JANELA_CONVERSA
        # relê a cada volta para pegar uma troca de palavra de ativação sem reiniciar.
        palavra = config.get("voz", "palavra_ativacao") or "optimus"
        achou, resto = contem_palavra_ativacao(texto, palavra,
                                               config.get("voz", "palavra_variantes", []))
        if not achou and not em_conversa:
            continue
        pedido = resto if achou else texto
        if re.search(r"\b(pode parar|tchau|encerrar conversa|so isso|só isso)\b", pedido.lower()):
            ultima_resposta = 0.0
            falante.falar("Certo. Estou aqui se precisar.")
            continue
        if not pedido:
            falante.falar("Sim?")
            ultima_resposta = time.monotonic()
            continue
        ao_texto(f"[você] {pedido}")
        resposta = agente.responder(pedido, historico, por_voz=True)
        if (config.get("voz", "voz") or "") != falante.pedida:
            # O usuário trocou a voz por comando ("mude para a voz Nexus"): usa a nova já.
            falante = Falante(config.get("voz", "voz"), voz_cfg.get("velocidade", 1.0),
                              config=config)
        historico += [{"role": "user", "content": pedido},
                      {"role": "assistant", "content": resposta}]
        historico = historico[-20:]
        ao_texto(f"[optimus] {resposta}")
        if voz_cfg.get("falar_respostas", True) and not voz_cfg.get("so_executar", False):
            falante.falar(resposta)
        ultima_resposta = time.monotonic()


TOQUE_RAPIDO = 0.35  # segundos: menos que isso é um toque, que cancela


class SegurarParaFalar:
    """Segurar a tecla grava o pedido; um toque rápido cancela a fala e o pedido em andamento.
    A parte da tecla é separada do microfone para poder ser testada sem hardware."""

    def __init__(self, gravar, ao_pedido, ao_cancelar, relogio=time.monotonic):
        import threading

        self._gravar, self._ao_pedido, self._ao_cancelar = gravar, ao_pedido, ao_cancelar
        self._relogio = relogio
        self.segurando = threading.Event()
        self._inicio = 0.0
        self._fio = None
        self._audio = None

    def apertou(self) -> None:
        import threading

        if self.segurando.is_set():
            return  # repetição automática do teclado
        self._inicio = self._relogio()
        self.segurando.set()

        def gravar():
            self._audio = self._gravar(self.segurando)

        self._fio = threading.Thread(target=gravar, daemon=True)
        self._fio.start()

    def soltou(self) -> None:
        if not self.segurando.is_set():
            return
        self.segurando.clear()
        duracao = self._relogio() - self._inicio
        if self._fio:
            self._fio.join(timeout=2)
        if duracao < TOQUE_RAPIDO:
            self._ao_cancelar()
        elif self._audio is not None:
            self._ao_pedido(self._audio)


def _tecla(nome: str):
    from pynput import keyboard  # type: ignore[import-not-found]

    nome = (nome or "f8").strip().lower()
    if len(nome) == 1:
        return keyboard.KeyCode.from_char(nome)
    return getattr(keyboard.Key, nome)


def conversar_segurando(agente, config, tecla: str = "f8", ao_texto=print) -> None:
    """Modo segurar para falar: sem palavra de ativação. Segure a tecla e fale; solte para
    mandar. Um toque rápido na tecla cala a resposta e cancela o pedido em andamento."""
    import queue
    import threading

    from pynput import keyboard  # type: ignore[import-not-found]

    from optimus.voice.stt import gravar_enquanto

    voz_cfg = config["voz"]
    falante = Falante(voz_cfg.get("voz") or "valkyrie", voz_cfg.get("velocidade", 1.0),
                      config=config)
    ouvinte = Ouvinte(voz_cfg.get("modelo_stt") or
                      (agente.perfil.modelo_stt if agente.perfil else "small"))
    pedidos: queue.Queue = queue.Queue()
    cancelar = threading.Event()
    agente.cancelado = cancelar.is_set

    def ao_cancelar():
        cancelar.set()
        falante.parar()
        ao_texto("[cancelado]")

    controle = SegurarParaFalar(gravar_enquanto, pedidos.put, ao_cancelar)
    alvo = _tecla(tecla)
    ouvinte_teclado = keyboard.Listener(
        on_press=lambda k: controle.apertou() if k == alvo else None,
        on_release=lambda k: controle.soltou() if k == alvo else None)
    ouvinte_teclado.start()
    ao_texto(f"Segure {tecla.upper()} e fale; solte para mandar. Toque rápido cancela. "
             "Ctrl+C sai.")
    historico: list[dict] = []
    while True:
        audio = pedidos.get()
        pedido = ouvinte.transcrever(audio).strip()
        if not pedido:
            continue
        cancelar.clear()
        ao_texto(f"[você] {pedido}")
        resposta = agente.responder(pedido, historico, por_voz=True)
        historico = (historico + [{"role": "user", "content": pedido},
                                  {"role": "assistant", "content": resposta}])[-20:]
        ao_texto(f"[optimus] {resposta}")
        if cancelar.is_set():
            continue
        if voz_cfg.get("falar_respostas", True) and not voz_cfg.get("so_executar", False):
            threading.Thread(target=falante.falar, args=(resposta,), daemon=True).start()
