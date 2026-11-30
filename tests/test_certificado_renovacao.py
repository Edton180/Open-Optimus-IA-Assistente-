"""Renovação automática do certificado do https (microfone no celular)."""

from __future__ import annotations

import datetime as dt
import json
import ssl
import threading
import urllib.request

import pytest

from optimus.app import Optimus
from optimus.config import Config
from optimus.web import certificado, server

IP = "10.0.0.20"


@pytest.fixture
def pasta(tmp_path, monkeypatch):
    monkeypatch.setattr(certificado, "pasta_base", lambda: tmp_path)
    if certificado.garantir([IP]) is None:
        pytest.skip("sem cryptography e sem openssl neste ambiente")
    return tmp_path


def _agora_mais(dias: int) -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=dias)


def test_certificado_novo_nao_precisa_renovar(pasta):
    assert certificado.motivo_renovar([IP]) == ""
    fim = certificado.vencimento()
    assert fim is not None
    faltam = (fim - dt.datetime.now(dt.timezone.utc)).days
    assert certificado.VALIDADE_DIAS - 2 <= faltam <= certificado.VALIDADE_DIAS
    s = certificado.situacao()
    assert s["existe"] and s["dias_restantes"] == faltam and IP in s["ips"]


def test_renova_sozinho_perto_de_vencer(pasta):
    cert, _ = certificado.arquivos()
    antes = cert.read_bytes()
    perto = _agora_mais(certificado.VALIDADE_DIAS - 10)  # faltam ~10 dias
    assert certificado.motivo_renovar([IP], agora=perto) == "certificado perto de vencer"
    certificado.garantir([IP], agora=perto)
    assert cert.read_bytes() != antes
    info = json.loads((pasta / "web" / "optimus-cert.json").read_text(encoding="utf-8"))
    assert info["motivo"] == "certificado perto de vencer" and info["criado"]


def test_renova_vencido_e_respeita_a_margem(pasta):
    depois = _agora_mais(certificado.VALIDADE_DIAS + 5)
    assert certificado.motivo_renovar([IP], agora=depois) == "certificado vencido"
    meio = _agora_mais(certificado.VALIDADE_DIAS - 60)
    assert certificado.motivo_renovar([IP], agora=meio) == ""
    assert certificado.motivo_renovar([IP], agora=meio, dias_antes=90) != ""


def test_renova_quando_o_ip_muda_ou_o_arquivo_estraga(pasta):
    assert certificado.motivo_renovar(["10.0.0.99"]) == "o IP do PC mudou"
    cert, _ = certificado.arquivos()
    cert.write_text("lixo", encoding="utf-8")
    assert certificado.motivo_renovar([IP]) == "certificado ilegível"
    certificado.garantir([IP])
    assert certificado.motivo_renovar([IP]) == ""


def test_falha_na_renovacao_mantem_o_certificado_que_ainda_vale(pasta, monkeypatch):
    cert, chave = certificado.arquivos()
    antes = cert.read_bytes()
    monkeypatch.setattr(certificado, "_com_cryptography", lambda *a: False)
    monkeypatch.setattr(certificado, "_com_openssl", lambda *a: False)
    assert certificado.garantir([IP], forcar=True) == (cert, chave)
    assert cert.read_bytes() == antes
    assert not list((pasta / "web").glob("*.novo.pem"))
    # já vencido e sem como renovar: sem https
    assert certificado.garantir([IP], agora=_agora_mais(certificado.VALIDADE_DIAS + 1)) is None


def test_servidor_troca_o_certificado_sem_reiniciar(pasta, monkeypatch):
    config = Config()
    config.definir("motor", "backend", "demo")
    server.Manipulador.estado = server.Estado(Optimus(config))
    manipulador = type("M", (server.Manipulador,), {"senha": ""})
    monkeypatch.setattr("optimus.web.celular.ip_local", lambda: "127.0.0.1")
    servidor = server.ligar_https(config, manipulador, 0)
    try:
        assert servidor is not None
        porta = servidor.server_address[1]
        cert, _ = certificado.arquivos()
        antes = cert.read_bytes()

        # nada a fazer: não mexe
        r = server.renovar_certificado(config)
        assert r["renovado"] is False and r["motivo"] == "" and cert.read_bytes() == antes

        # perto de vencer (margem maior que a validade): renova e já entrega o novo
        config.definir("web", "certificado_renovar_dias", certificado.VALIDADE_DIAS + 5)
        r = server.renovar_certificado(config)
        assert r["renovado"] is True and r["motivo"] == "certificado perto de vencer"
        assert cert.read_bytes() != antes
        ctx = ssl.create_default_context(cafile=str(cert))  # só confia no novo
        with urllib.request.urlopen(f"https://127.0.0.1:{porta}/api/estado", timeout=10,
                                    context=ctx) as resp:
            assert resp.status == 200
    finally:
        server.desligar_https()


def test_vigia_confere_e_para_quando_o_https_desliga(monkeypatch):
    chamadas = []
    monkeypatch.setattr(server, "renovar_certificado",
                        lambda config: chamadas.append(1) or {"renovado": False})
    config = Config()
    config.definir("web", "certificado_verificar_horas", 0.001)  # mínimo: 60 s
    parar = threading.Event()
    esperas = []

    def esperar(segundos):
        esperas.append(segundos)
        return len(esperas) > 2  # duas voltas e depois "desligou"

    monkeypatch.setattr(parar, "wait", esperar)
    server._vigiar_certificado(config, parar)
    assert chamadas == [1, 1] and esperas[0] == 60.0

    config.definir("web", "certificado_auto", False)
    chamadas.clear(); esperas.clear()
    server._vigiar_certificado(config, parar)
    assert chamadas == []


def test_api_do_certificado(pasta, monkeypatch):
    config = Config()
    config.definir("motor", "backend", "demo")
    server.Manipulador.estado = server.Estado(Optimus(config))
    monkeypatch.setattr("optimus.web.celular.ip_local", lambda: "127.0.0.1")
    http = server.ThreadingHTTPServer(("127.0.0.1", 0),
                                      type("M", (server.Manipulador,), {"senha": ""}))
    threading.Thread(target=http.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{http.server_address[1]}/api/certificado"
    try:
        with urllib.request.urlopen(base, timeout=10) as r:
            d = json.loads(r.read())
        assert d["existe"] and d["automatico"] is True and d["renovar_dias"] == 30
        cert, _ = certificado.arquivos()
        antes = cert.read_bytes()
        pedido = urllib.request.Request(base, data=b"{}", method="POST",
                                        headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(pedido, timeout=10) as r:
            d = json.loads(r.read())
        assert d["renovado"] is True and d["motivo"] == "pedido"
        assert cert.read_bytes() != antes
    finally:
        http.shutdown()
        http.server_close()
