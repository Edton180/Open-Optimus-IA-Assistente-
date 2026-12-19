"""Voz ID: o Optimus responde só à voz do dono.

Com a Voz ID ligada, a TV, um vídeo no YouTube ou uma visita dizendo "Optimus" não disparam
nada: cada fala é comparada com a impressão de voz cadastrada, e só a do dono passa.

Tudo fica no PC: o modelo de impressão de voz (CAM++, do projeto sherpa-onnx, ~28 MB) roda
offline, e a impressão cadastrada é um vetor de números em `voz_id.npy` na pasta do Optimus.
Nenhum áudio é guardado.

Cadastro: `optimus voz-id cadastrar` grava 3 frases curtas. Ligar: `[voz] so_minha_voz = true`
(ou `optimus voz-id ligar`).
"""

from __future__ import annotations

import io
from pathlib import Path

from optimus.config import pasta_base

TAXA = 16000
LIMIAR_PADRAO = 0.5  # similaridade de cosseno; mais alto = mais exigente
MINIMO_SEGUNDOS = 1.0


class ErroVozId(RuntimeError):
    pass


def arquivo() -> Path:
    return Path(pasta_base()) / "voz_id.npy"


def cadastrada() -> bool:
    return arquivo().exists()


def apagar() -> bool:
    if cadastrada():
        arquivo().unlink()
        return True
    return False


def _extrator():
    try:
        import sherpa_onnx
    except ImportError as erro:
        raise ErroVozId("A Voz ID precisa do sherpa-onnx: pip install sherpa-onnx") from erro
    from optimus.estudio import diarizar

    modelo = diarizar._impressao()
    if not modelo.exists():
        import httpx

        modelo.parent.mkdir(parents=True, exist_ok=True)
        temporario = modelo.with_suffix(".parcial")
        with httpx.stream("GET", diarizar.URL_IMPRESSAO, follow_redirects=True,
                          timeout=120) as r:
            r.raise_for_status()
            with open(temporario, "wb") as f:
                f.writelines(r.iter_bytes())
        temporario.replace(modelo)
    config = sherpa_onnx.SpeakerEmbeddingExtractorConfig(model=str(modelo))
    if not config.validate():
        raise ErroVozId("Modelo de impressão de voz inválido (apague e baixe de novo).")
    return sherpa_onnx.SpeakerEmbeddingExtractor(config)


_EXTRATOR = None


def _amostras(audio):
    """numpy float32 16 kHz a partir de numpy, bytes (wav/webm/ogg) ou caminho."""
    import numpy as np

    if isinstance(audio, (bytes, bytearray, str, Path)):
        from faster_whisper.audio import decode_audio

        fonte = io.BytesIO(audio) if isinstance(audio, (bytes, bytearray)) else str(audio)
        audio = decode_audio(fonte, sampling_rate=TAXA)
    return np.asarray(audio, dtype="float32").reshape(-1)


def impressao(audio, extrator=None):
    """Vetor normalizado que representa a voz de quem fala no áudio."""
    import numpy as np

    global _EXTRATOR
    amostras = _amostras(audio)
    if len(amostras) < MINIMO_SEGUNDOS * TAXA:
        raise ErroVozId("Fala curta demais para reconhecer a voz (mínimo de 1 segundo).")
    if extrator is None:
        _EXTRATOR = _EXTRATOR or _extrator()
        extrator = _EXTRATOR
    fluxo = extrator.create_stream()
    fluxo.accept_waveform(TAXA, amostras)
    fluxo.input_finished()
    vetor = np.asarray(extrator.compute(fluxo), dtype="float32")
    norma = float(np.linalg.norm(vetor)) or 1.0
    return vetor / norma


def cadastrar(audios: list, extrator=None) -> dict:
    """Cria a impressão do dono a partir de 3 ou mais falas."""
    import numpy as np

    if len(audios) < 3:
        raise ErroVozId("Grave pelo menos 3 frases para cadastrar a sua voz.")
    vetores = [impressao(a, extrator) for a in audios]
    media = np.mean(vetores, axis=0)
    media = media / (float(np.linalg.norm(media)) or 1.0)
    # Quão parecidas as próprias amostras são entre si: ajuda a escolher o limiar.
    coerencia = float(min(np.dot(v, media) for v in vetores))
    arquivo().parent.mkdir(parents=True, exist_ok=True)
    np.save(arquivo(), media.astype("float32"))
    return {"amostras": len(vetores), "coerencia": round(coerencia, 3),
            "mensagem": "Voz cadastrada. Agora eu só respondo a você."}


def semelhanca(audio, extrator=None) -> float:
    import numpy as np

    if not cadastrada():
        raise ErroVozId("Nenhuma voz cadastrada: rode optimus voz-id cadastrar")
    dono = np.load(arquivo())
    return float(np.dot(impressao(audio, extrator), dono))


def e_o_dono(audio, limiar: float = LIMIAR_PADRAO, extrator=None) -> tuple[bool, float]:
    """(é o dono?, semelhança). Sem cadastro, ou se der erro, deixa passar."""
    if not cadastrada():
        return True, 1.0
    try:
        nota = semelhanca(audio, extrator)
    except ErroVozId as erro:
        # Fala curta demais ("sim", "pare"): não dá para saber, então passa.
        if "curta" in str(erro):
            return True, 0.0
        raise
    return nota >= limiar, round(nota, 3)


def ativa(config) -> bool:
    """Voz ID ligada nas configurações e com voz cadastrada."""
    return bool(config.get("voz", "so_minha_voz", False)) and cadastrada()


def limiar(config) -> float:
    try:
        return float(config.get("voz", "voz_id_limiar", LIMIAR_PADRAO) or LIMIAR_PADRAO)
    except (TypeError, ValueError):
        return LIMIAR_PADRAO
