"""Atualização pelo clone do Git: bibliotecas novas são instaladas quando o pyproject muda."""
from __future__ import annotations

import subprocess

import pytest

from optimus import autoatualizar
from optimus.config import Config


def _git(pasta, *args):
    subprocess.run(["git", "-C", str(pasta), *args], check=True, capture_output=True)


@pytest.fixture
def clones(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    origem = tmp_path / "origem"
    origem.mkdir()
    _git(origem, "init", "-q", "-b", "main")
    _git(origem, "config", "user.email", "t@t")
    _git(origem, "config", "user.name", "t")
    (origem / "pyproject.toml").write_text("[project]\nname='x'\n")
    (origem / "a.py").write_text("v=1\n")
    _git(origem, "add", ".")
    _git(origem, "commit", "-q", "-m", "1")
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", "-q", str(origem), str(clone)], check=True)
    chamadas = []
    monkeypatch.setattr(autoatualizar, "_pip_editavel",
                        lambda pasta: chamadas.append(pasta) or (0, "ok"))
    monkeypatch.setattr(autoatualizar.releases, "listar", lambda repo: [])
    return origem, clone, Config({"atualizacao": {"repo": str(clone)}}), chamadas


def _commit(origem, arquivo, texto):
    (origem / arquivo).write_text(texto)
    _git(origem, "commit", "-q", "-am", "novo")


def test_pyproject_mudou_reinstala_dependencias(clones):
    origem, clone, config, chamadas = clones
    _commit(origem, "pyproject.toml", "[project]\nname='x'\ndependencies=['y']\n")
    resultado = autoatualizar.baixar(config)
    assert resultado["ok"] and resultado["mudou"] and resultado.get("dependencias")
    assert chamadas == [str(clone)]


def test_so_codigo_mudou_nao_chama_pip(clones):
    origem, clone, config, chamadas = clones
    _commit(origem, "a.py", "v=2\n")
    resultado = autoatualizar.baixar(config)
    assert resultado["ok"] and resultado["mudou"] and not chamadas
    assert (clone / "a.py").read_text() == "v=2\n"


def test_pip_falhou_avisa_sem_desfazer(clones, monkeypatch):
    origem, _clone, config, _ = clones
    monkeypatch.setattr(autoatualizar, "_pip_editavel", lambda pasta: (1, "sem internet"))
    _commit(origem, "pyproject.toml", "[project]\nname='x'\nversion='2'\n")
    resultado = autoatualizar.baixar(config)
    assert resultado["ok"] and "pip install -e" in resultado["aviso"]
