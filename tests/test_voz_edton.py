"""Voz "Edton Braz" (ElevenLabs Matheus) cadastrada, com reserva sem chave."""
from optimus.config import Config
from optimus.voice import tts


def test_voz_cadastrada_e_achada_pelo_nome():
    voz = tts.buscar_voz("Edton Braz")
    assert voz and voz.id == "edton-braz" and voz.offline and voz.motor == "kokoro"
    assert voz.base == "pm_santa" and voz.tom == 3.0
    assert tts.buscar_voz("edton").id == "edton-braz"


def test_sem_chave_usa_a_voz_propria_offline(monkeypatch):
    monkeypatch.setattr(tts, "kokoro_instalado", lambda: True)
    voz = tts.escolher_voz("edton-braz", online=False, chave_elevenlabs="")
    assert voz.id == "edton-braz" and voz.offline


def test_sem_kokoro_cai_para_voz_masculina(monkeypatch):
    monkeypatch.setattr(tts, "kokoro_instalado", lambda: False)
    voz = tts.escolher_voz("edton-braz", online=False, chave_elevenlabs="")
    assert voz.id != "edton-braz" and voz.genero == "masculina"


def test_com_chave_usa_o_id_da_voz_e_elite_usa_a_configurada():
    cfg = Config({"voz": {"elevenlabs_chave": "x", "elevenlabs_voz": "OUTRA",
                          "edton_elevenlabs": True}})
    assert tts.Falante("edton-braz", config=cfg)._id_elevenlabs() == tts.VOZ_EDTON_BRAZ
    assert tts.Falante("elite", config=cfg)._id_elevenlabs() == "OUTRA"


def test_aparece_no_estudio():
    from optimus.estudio import vozes

    assert any(p.nome == "Edton Braz" for p in vozes.listar())



def test_perfil_pessoal_edton_substitui_voz_publica_na_conversa(monkeypatch, tmp_path):
    from types import SimpleNamespace
    from optimus.estudio import omnivoice, vozes

    amostra = tmp_path / "amostra.wav"
    amostra.write_bytes(b"amostra autorizada")
    perfil = SimpleNamespace(tipo="clonada", caminho_amostra=lambda: amostra)
    monkeypatch.setattr(vozes, "obter", lambda nome: perfil)
    chamadas = []
    monkeypatch.setattr(omnivoice, "gerar",
                        lambda texto, **kwargs: chamadas.append((texto, kwargs)) or [0.1, -0.1])
    monkeypatch.setattr(tts, "_wav_bytes", lambda onda, taxa: b"wav-pessoal")

    falante = tts.Falante("edton-braz", config=Config({"voz": {}}))
    audio, formato = falante.sintetizar("Olá, este é um teste.")

    assert formato == "wav"
    assert audio == b"wav-pessoal"
    assert chamadas and chamadas[0][1]["amostra"] == amostra


class _Resp:
    def __init__(self, codigo, dados=None, conteudo=b""):
        self.status_code, self._dados, self.content = codigo, dados or {}, conteudo

    def json(self):
        return self._dados

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


def _falante_com_api(monkeypatch, respostas_post, ajustes=None, modelo=""):
    import httpx

    tts._AJUSTES_VOZ_CACHE.clear()
    enviados = []
    monkeypatch.setattr(httpx, "get", lambda url, **kw: _Resp(200 if ajustes is not None else 500,
                                                               ajustes))
    fila = list(respostas_post)
    monkeypatch.setattr(httpx, "post", lambda url, **kw: enviados.append((url, kw["json"]))
                        or fila.pop(0))
    cfg = Config({"voz": {"elevenlabs_chave": "x", "elevenlabs_modelo": modelo,
                          "edton_elevenlabs": True}})
    return tts.Falante("edton-braz", config=cfg), enviados


def test_edton_usa_eleven_v4_e_os_ajustes_da_propria_voz(monkeypatch):
    falante, enviados = _falante_com_api(
        monkeypatch, [_Resp(200, conteudo=b"mp3")],
        ajustes={"stability": 0.45, "similarity_boost": 0.75, "style": 0.1, "speed": 1.05})
    assert falante._elevenlabs_mp3("Olá") == b"mp3"
    url, corpo = enviados[0]
    assert url.endswith(tts.VOZ_EDTON_BRAZ)
    assert corpo["model_id"] == "eleven_v4"
    assert corpo["voice_settings"]["stability"] == 0.45
    assert corpo["voice_settings"]["similarity_boost"] == 0.75
    assert corpo["voice_settings"]["speed"] == 1.05


def test_edton_sem_ajustes_salvos_usa_semelhanca_alta_sem_estilo(monkeypatch):
    falante, enviados = _falante_com_api(monkeypatch, [_Resp(200, conteudo=b"mp3")])
    falante._elevenlabs_mp3("Olá")
    ajustes = enviados[0][1]["voice_settings"]
    assert ajustes["similarity_boost"] >= 0.9 and ajustes["style"] == 0.0
    assert ajustes["speed"] == 1.0


def test_conta_sem_v4_cai_para_multilingue_v2(monkeypatch):
    falante, enviados = _falante_com_api(
        monkeypatch, [_Resp(422), _Resp(400), _Resp(200, conteudo=b"mp3-v2")])
    assert falante._elevenlabs_mp3("Olá") == b"mp3-v2"
    assert [c["model_id"] for _, c in enviados] == ["eleven_v4", "eleven_v4",
                                                     "eleven_multilingual_v2"]
    assert "voice_settings" not in enviados[1][1]


def test_erro_de_chave_nao_tenta_outros_modelos(monkeypatch):
    import pytest

    falante, enviados = _falante_com_api(monkeypatch, [_Resp(401)])
    with pytest.raises(RuntimeError):
        falante._elevenlabs_mp3("Olá")
    assert len(enviados) == 1


def test_modelo_configurado_tem_prioridade(monkeypatch):
    falante, enviados = _falante_com_api(monkeypatch, [_Resp(200, conteudo=b"x")],
                                         modelo="eleven_v3")
    falante._elevenlabs_mp3("Olá")
    assert enviados[0][1]["model_id"] == "eleven_v3"
