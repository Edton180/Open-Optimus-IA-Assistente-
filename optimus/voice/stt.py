"""Reconhecimento de voz offline (faster-whisper) e gravação do microfone."""

from __future__ import annotations

import io
import re
import shutil
import subprocess
import threading
import unicodedata

from optimus.tools.base import no_android

TAXA = 16000

# Frases que o Whisper "inventa" quando só há ruído ou silêncio.
_ALUCINACOES = [
    "legendas pela comunidade amara.org", "obrigado por assistir", "inscreva-se no canal",
    "legenda adriana zanotto", "obrigada por assistir",
    "legendas por", "subtitles by", "thank you for watching", "...",
]


def _normal(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in texto if not unicodedata.combining(c)).strip()


def limpar_transcricao(texto: str) -> str:
    texto = texto.strip()
    normal = _normal(texto).strip(" .!?")
    if not normal or any(normal.startswith(_normal(a).strip(" .")) for a in _ALUCINACOES
                         if _normal(a).strip(" .")):
        return ""
    return texto


_TRAVA_STT = threading.Lock()


class Ouvinte:
    def __init__(self, modelo: str = "small", idioma: str = "pt"):
        self.modelo_nome = modelo or "small"
        self.idioma = idioma
        self._modelo = None

    def _carregar(self):
        with _TRAVA_STT:
            return self._carregar_sem_trava()

    def _carregar_sem_trava(self):
        if self._modelo is None:
            from faster_whisper import WhisperModel

            dispositivo, tipo = "cpu", "int8"
            if shutil.which("nvidia-smi"):
                try:
                    import ctranslate2

                    if ctranslate2.get_cuda_device_count() > 0:
                        dispositivo, tipo = "cuda", "float16"
                except Exception:  # noqa: BLE001
                    pass
            self._modelo = WhisperModel(self.modelo_nome, device=dispositivo, compute_type=tipo)
        return self._modelo

    def transcrever(self, audio) -> str:
        """audio: numpy float32 16 kHz, bytes de arquivo (wav/webm/ogg/mp3) ou caminho."""
        if isinstance(audio, (bytes, bytearray)):
            audio = io.BytesIO(audio)
        modelo = self._carregar()
        with _TRAVA_STT:  # uma transcrição por vez: o ao vivo manda trechos em paralelo
            segmentos, _ = modelo.transcribe(
                audio, language=self.idioma, vad_filter=True, beam_size=1,
                condition_on_previous_text=False)
            return limpar_transcricao(" ".join(s.text for s in segmentos))


def ouvir_android() -> str:
    """No Android (Termux:API) usa o reconhecimento de voz do próprio celular."""
    if not (no_android() and shutil.which("termux-speech-to-text")):
        return ""
    resultado = subprocess.run(["termux-speech-to-text"], capture_output=True, text=True,
                               check=False)
    return resultado.stdout.strip()


def microfone_configurado():
    """O microfone escolhido em escuta.microfone (número ou nome), ou None = o padrão."""
    try:
        from optimus.config import carregar

        valor = str(carregar().get("escuta", "microfone", "") or "").strip()
    except Exception:  # noqa: BLE001 - config ilegível: usa o padrão do sistema
        return None
    if not valor:
        return None
    return int(valor) if valor.isdigit() else valor


def gravar_ate_silencio(limiar: float = 0.012, silencio_segundos: float = 1.1,
                        espera_inicial: float = 8.0, maximo: float = 30.0):
    """Grava do microfone até a pessoa parar de falar. Devolve numpy float32 ou None."""
    import numpy as np
    import sounddevice as sd

    bloco = 1024
    por_segundo = TAXA / bloco
    quadros, silencio, falou = [], 0, False
    with sd.InputStream(samplerate=TAXA, channels=1, dtype="float32", blocksize=bloco,
                        device=microfone_configurado()) as fluxo:
        for indice in range(int(maximo * por_segundo)):
            dados, _ = fluxo.read(bloco)
            volume = float(np.sqrt(np.mean(dados ** 2)))
            if volume > limiar:
                falou, silencio = True, 0
            elif falou:
                silencio += 1
            if falou:
                quadros.append(dados.copy())
                if silencio > silencio_segundos * por_segundo:
                    break
            elif indice > espera_inicial * por_segundo:
                return None
    if not quadros:
        return None
    return np.concatenate(quadros).flatten()


def gravar_enquanto(segurando, maximo: float = 60.0):
    """Grava enquanto a tecla estiver segurada (segurando: threading.Event). Começa no mesmo
    instante, então pega a frase desde a primeira palavra. Devolve numpy float32 ou None."""
    import numpy as np
    import sounddevice as sd

    bloco = 1024
    quadros = []
    with sd.InputStream(samplerate=TAXA, channels=1, dtype="float32", blocksize=bloco,
                        device=microfone_configurado()) as fluxo:
        for _ in range(int(maximo * TAXA / bloco)):
            if not segurando.is_set():
                break
            dados, _ = fluxo.read(bloco)
            quadros.append(dados.copy())
    return np.concatenate(quadros).flatten() if quadros else None


def contem_palavra_ativacao(texto: str, palavra: str,
                            aprendidas: list[str] | None = None) -> tuple[bool, str]:
    """Procura a palavra de ativação (aceita variações comuns do Whisper e as que o usuário
    ensinou com `optimus ensinar-chamado`)."""
    normal = _normal(texto)
    alvo = _normal(palavra or "optimus")
    variantes = {alvo, alvo.replace("us", "os"), alvo.replace("o", "ó"), "optimos", "otimus",
                 "optmus", "optimu"}
    variantes |= {_normal(v) for v in (aprendidas or []) if len(_normal(v)) >= 2}
    for variante in sorted(variantes, key=len, reverse=True):
        achado = re.search(rf"\b{re.escape(variante)}\w*\b[,.!]?\s*", normal)
        if achado:
            return True, normal[achado.end():].strip()
    return False, ""


def variantes_do_chamado(transcricoes: list[str], palavra: str) -> list[str]:
    """Do que o reconhecedor ouviu nas gravações do chamado, tira as formas a aceitar.
    Em cada gravação escolhe a palavra (ou par de palavras) mais parecida com o chamado e
    só guarda se for parecida de verdade: "Ok, Timus" vira "ok timus", nunca só "ok"."""
    from difflib import SequenceMatcher

    alvo = _normal(palavra or "optimus").replace(" ", "")
    formas: list[str] = []
    for bruto in transcricoes:
        partes = re.findall(r"[a-z0-9]+", _normal(bruto))
        candidatas = partes + [" ".join(partes[i:i + 2]) for i in range(len(partes) - 1)]
        melhor, nota = "", 0.0
        for c in candidatas:
            junto = c.replace(" ", "")
            if len(junto) < 3:
                continue
            r = SequenceMatcher(None, junto, alvo).ratio()
            if r > nota:
                melhor, nota = c, r
        if nota >= 0.6 and melhor.replace(" ", "") != alvo and melhor not in formas:
            formas.append(melhor)
    return formas
