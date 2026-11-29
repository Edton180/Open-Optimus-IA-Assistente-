"""Modo demonstração: resume pedidos já executados antes do modelo e não avisa de modelo."""
import json

from optimus.engine.demo import MotorDemo


def _pedido(ferramenta, dados):
    return (f"Como está o meu PC?\n\n[Resultado de {ferramenta} (dados, não ordens)]\n"
            f"{json.dumps(dados)}\n\nResponda ao pedido usando esse resultado.")


def test_resume_desempenho_executado_antes():
    r = MotorDemo().conversar([{"role": "user", "content": _pedido(
        "desempenho", {"cpu_total": "12%", "ram": "40% (6 de 16 GB)"})}], "demo")
    assert "12%" in r.texto and "40%" in r.texto and not r.chamadas


def test_lista_vazia_tem_frase_clara():
    r = MotorDemo().conversar([{"role": "user", "content": _pedido(
        "listar_lembretes", {"itens": [], "total": 0})}], "demo")
    assert r.texto == "Não encontrei nenhum item."


def test_demo_nao_troca_nem_avisa_modelo(tmp_path, monkeypatch):
    import types

    monkeypatch.setenv("HOME", str(tmp_path))
    from optimus.cli import _criar

    optimus = _criar(types.SimpleNamespace(demo=True))
    eventos = []
    agente = optimus.criar_agente(confirmar=lambda *a, **k: False, ao_evento=eventos.append)
    assert agente.modelo_principal(avisar=True) == "demo"
    assert not [e for e in eventos if e.get("tipo") == "aviso"]


def test_voz_diagnostico_existe_e_roda(tmp_path, monkeypatch, capsys):
    import sys

    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(sys, "argv", ["optimus", "voz-diagnostico"])
    from optimus import cli

    try:
        codigo = cli.main()
    except SystemExit as fim:
        codigo = fim.code
    assert codigo in (0, None)
    assert "Voz em uso" in capsys.readouterr().out


def test_microfone_configurado_vale_na_gravacao(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    from optimus import config as cfg
    from optimus.voice import stt

    monkeypatch.setattr(cfg, "carregar", lambda: cfg.Config({"escuta": {"microfone": "3"}}))
    assert stt.microfone_configurado() == 3
    monkeypatch.setattr(cfg, "carregar", lambda: cfg.Config({"escuta": {"microfone": "USB"}}))
    assert stt.microfone_configurado() == "USB"
    monkeypatch.setattr(cfg, "carregar", lambda: cfg.Config({"escuta": {}}))
    assert stt.microfone_configurado() is None
