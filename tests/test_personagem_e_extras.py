"""Personagem com guarda-roupa por persona, mapa da memória, otimização profunda do Windows
e notificações de outros apps."""

import json
from types import SimpleNamespace

import pytest

from optimus.banco import Banco
from optimus.config import Config
from optimus.tools.base import Contexto


@pytest.fixture
def ctx(tmp_path):
    return Contexto(config=Config(), banco=Banco(tmp_path / "db.sqlite"), pasta_trabalho=tmp_path)


# --------------------------------------------------------------------------- guarda-roupa
def test_visual_por_persona_e_limpeza(tmp_path):
    from optimus.web import painel

    banco = Banco(tmp_path / "db.sqlite")
    banco.salvar_persona("teste", "Teste", "Você é teste.")
    banco.salvar_visual("teste", {"roupa": "terno", "chapeu": "cartola"})
    assert banco.visuais() == {"teste": {"roupa": "terno", "chapeu": "cartola"}}
    banco.apagar_persona("teste")
    assert banco.visuais() == {}
    banco.salvar_visual("optimus", {"roupa": "gamer"})
    banco.salvar_visual("optimus", None)
    assert banco.visuais() == {}
    limpo = painel.limpar_visual({"cor": "#ABCDEF", "roupa": "chef", "chapeu": "<script>",
                                  "olhos": "grandes", "invasor": "x", "rosto": "a" * 99})
    assert limpo == {"cor": "#ABCDEF", "roupa": "chef", "olhos": "grandes"}
    assert painel.limpar_visual({"cor": "red"}) == {} and painel.limpar_visual("x") == {}


def test_api_visual_salva_padrao_e_persona(tmp_path):
    from tests.test_web import _req, _subir

    httpd, base = _subir()
    try:
        _req(base + "/api/visual", {"persona": "", "visual": {"roupa": "astronauta",
                                                               "chapeu": "capacete"}})
        _req(base + "/api/visual", {"persona": "optimus", "visual": {"visual": "chef"}})
        dados = _req(base + "/api/visual")
        assert dados["padrao"]["roupa"] == "astronauta" and dados["padrao"]["chapeu"] == "capacete"
        assert dados["personas"]["optimus"] == {"visual": "chef"}
        painel = _req(base + "/api/painel")
        assert painel["visuais"]["optimus"]["visual"] == "chef" and painel["falando"] is False
        _req(base + "/api/painel/fala", {"falando": True})
        assert _req(base + "/api/painel")["falando"] is True
    finally:
        httpd.shutdown()


# --------------------------------------------------------------------------- mapa da memória
def test_mapa_da_memoria_liga_fatos_por_assunto():
    from optimus.memoria_mapa import montar_mapa

    fatos = [{"id": 1, "texto": "Meu time é o Flamengo"},
             {"id": 2, "texto": "Vou ao jogo do Flamengo domingo"},
             {"id": 3, "texto": "Sou alérgico a camarão"}]
    mapa = montar_mapa(fatos, [{"fonte": "manual.pdf", "titulo": "Manual da TV"}])
    ids = {n["id"]: n for n in mapa["nos"]}
    assert ids["assunto-flamengo"]["tipo"] == "assunto"
    assert ["assunto-flamengo", "fato-1"] in mapa["ligacoes"]
    assert ["assunto-flamengo", "fato-2"] in mapa["ligacoes"]
    assert ["voce", "fato-3"] in mapa["ligacoes"]  # sem assunto em comum: liga no centro
    assert ids["fonte-0"]["rotulo"] == "Manual da TV"


# --------------------------------------------------------------------------- otimização
class _Rodar:
    def __init__(self, ponto_ok=True):
        self.chamadas, self.ponto_ok = [], ponto_ok

    def __call__(self, args):
        self.chamadas.append(args)
        if args[0] == "powershell":
            return SimpleNamespace(returncode=0 if self.ponto_ok else 1, stdout="",
                                   stderr="Acesso negado")
        if args[:2] == ["powercfg", "/getactivescheme"]:
            return SimpleNamespace(returncode=0, stderr="", stdout=(
                "GUID do Esquema de Energia: 381b4222-f694-41f0-9685-ff5bb260df2e  (Equilibrado)"))
        if args[:2] == ["reg", "query"]:
            if args[4] == "VisualFXSetting":
                return SimpleNamespace(returncode=0, stderr="",
                                       stdout=f"\n{args[2]}\n    VisualFXSetting    REG_DWORD    0x0\n")
            return SimpleNamespace(returncode=1, stdout="", stderr="não encontrado")
        return SimpleNamespace(returncode=0, stdout="", stderr="")


def test_otimizacao_sem_ponto_de_restauracao_nao_muda_nada(ctx, monkeypatch, tmp_path):
    from optimus.tools import manutencao

    monkeypatch.setattr(manutencao, "sistema", lambda: "windows")
    monkeypatch.setattr(manutencao, "pasta_base", lambda: tmp_path)
    rodar = _Rodar(ponto_ok=False)
    r = manutencao.pc_otimizar_profundo(ctx, rodar=rodar)
    assert "Não mudei nada" in r["erro"] and len(rodar.chamadas) == 1


def test_otimizacao_profunda_e_desfazer(ctx, monkeypatch, tmp_path):
    from optimus.tools import manutencao

    monkeypatch.setattr(manutencao, "sistema", lambda: "windows")
    monkeypatch.setattr(manutencao, "pasta_base", lambda: tmp_path)
    rodar = _Rodar()
    r = manutencao.pc_otimizar_profundo(ctx, "energia, efeitos, segundo_plano", rodar=rodar)
    assert r["feitos"] == ["Plano de energia de alto desempenho",
                           "Efeitos visuais no modo desempenho",
                           "Apps da loja sem rodar em segundo plano"]
    assert rodar.chamadas[0][0] == "powershell"  # ponto de restauração vem antes de tudo
    assert ["powercfg", "/setactive", "SCHEME_MIN"] in rodar.chamadas
    backup = json.loads((tmp_path / "otimizacao" / "backup.json").read_text("utf-8"))
    assert backup["energia"] == "381b4222-f694-41f0-9685-ff5bb260df2e"
    desfazer = _Rodar()
    manutencao.pc_otimizacao_desfazer(ctx, rodar=desfazer)
    assert ["powercfg", "/setactive", "381b4222-f694-41f0-9685-ff5bb260df2e"] in desfazer.chamadas
    assert any(c[:2] == ["reg", "add"] and "VisualFXSetting" in c and c[-2] == "0"
               for c in desfazer.chamadas)  # volta o valor antigo
    assert any(c[:2] == ["reg", "delete"] and "GlobalUserDisabled" in c
               for c in desfazer.chamadas)  # não existia: apaga
    assert "erro" in manutencao.pc_otimizacao_desfazer(ctx, rodar=desfazer)
    assert "erro" in manutencao.pc_otimizar_profundo(ctx, "turbo", rodar=_Rodar())


def test_otimizacao_nao_existe_no_linux(ctx, monkeypatch):
    from optimus.tools import manutencao

    monkeypatch.setattr(manutencao, "sistema", lambda: "linux")
    assert "Windows e macOS" in manutencao.pc_otimizar_profundo(ctx)["erro"]


def test_otimizacao_no_mac_e_desfazer(ctx, monkeypatch, tmp_path):
    from optimus.tools import manutencao

    monkeypatch.setattr(manutencao, "sistema", lambda: "macos")
    monkeypatch.setattr(manutencao, "pasta_base", lambda: tmp_path)
    chamadas = []

    def rodar(args):
        chamadas.append(args)
        if args[:2] == ["defaults", "read"]:
            if args[3] == "autohide-delay":
                return SimpleNamespace(returncode=0, stdout="0.5\n", stderr="")
            if args[3] == "launchanim":
                return SimpleNamespace(returncode=0, stdout="1\n", stderr="")
            return SimpleNamespace(returncode=1, stdout="", stderr="does not exist")
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    r = manutencao.pc_otimizar_profundo(ctx, "dock", rodar=rodar)
    assert r["feitos"] == ["Dock mais rápido (sem atraso e sem animação ao abrir apps)"]
    assert ["defaults", "write", "com.apple.dock", "launchanim", "-bool", "false"] in chamadas
    assert ["killall", "Dock"] in chamadas
    assert not any(c[0] in ("powershell", "reg", "powercfg") for c in chamadas)
    assert "erro" in manutencao.pc_otimizar_profundo(ctx, "energia", rodar=rodar)
    chamadas.clear()
    manutencao.pc_otimizacao_desfazer(ctx, rodar=rodar)
    assert ["defaults", "write", "com.apple.dock", "autohide-delay", "-float", "0.5"] in chamadas
    assert ["defaults", "write", "com.apple.dock", "launchanim", "-bool", "true"] in chamadas
    assert ["defaults", "delete", "com.apple.dock", "autohide-time-modifier"] in chamadas


def test_notificacoes_do_mac_saem_do_banco(tmp_path):
    import plistlib
    import sqlite3

    from optimus import notificacoes

    banco = tmp_path / "db"
    con = sqlite3.connect(banco)
    con.execute("CREATE TABLE record (rec_id INTEGER PRIMARY KEY, data BLOB)")
    regs = [{"app": "net.whatsapp.WhatsApp", "req": {"titl": "Ana", "body": "Chego às 8"}},
            {"app": "com.apple.mail", "req": {"titl": "", "body": ""}},
            {"app": "ru.keepcoder.Telegram", "req": {"titl": "Grupo", "subt": "Leo", "body": "oi"}}]
    for r in regs:
        con.execute("INSERT INTO record (data) VALUES (?)", (plistlib.dumps(r, fmt=plistlib.FMT_BINARY),))
    con.execute("INSERT INTO record (data) VALUES (?)", (b"lixo",))
    con.commit()
    con.close()
    ultimo, novas = notificacoes.ler_novas_mac(banco, 0)
    assert ultimo == 4
    assert novas == [("WhatsApp", "Ana", "Chego às 8"), ("Telegram", "Grupo", "Leo oi")]
    assert notificacoes.ler_novas_mac(banco, 4) == (4, [])


def test_tela_cheia_no_mac():
    from optimus import presenca

    sim = lambda *_a, **_k: SimpleNamespace(returncode=0, stdout="true\n")  # noqa: E731
    sem_permissao = lambda *_a, **_k: SimpleNamespace(returncode=1, stdout="")  # noqa: E731
    assert presenca._mac(sim) is True
    assert presenca._mac(sem_permissao) is False


# --------------------------------------------------------------------------- notificações
DBUS = """method call time=1.2 sender=:1.5 -> destination=:1.20 serial=7 path=/org/freedesktop/Notifications; interface=org.freedesktop.Notifications; member=Notify
   string "WhatsApp"
   uint32 0
   string "whatsapp-icon"
   string "Mãe"
   string "chego às 8"
   array [
   ]
method call time=1.3 sender=:1.5 -> destination=:1.20 serial=8 path=/org/freedesktop/Notifications; interface=org.freedesktop.Notifications; member=Notify
   string "Thunderbird"
   uint32 0
   string ""
   string "Fatura"
   string "Sua fatura chegou"
"""


def test_notificacoes_do_dbus_e_filtro(ctx):
    from optimus import notificacoes
    from optimus.tools.notificacoes_tool import notificacoes_ver

    lidas = list(notificacoes.ler_dbus_monitor(DBUS.splitlines()))
    assert lidas == [("WhatsApp", "Mãe", "chego às 8"), ("Thunderbird", "Fatura", "Sua fatura chegou")]
    notificacoes._RECENTES.clear()
    for item in lidas:
        notificacoes.registrar(*item)
    assert "desligadas" in notificacoes_ver(ctx)["erro"]
    ctx.config.definir("notificacoes", "ativo", True)
    r = notificacoes_ver(ctx)
    assert [n["app"] for n in r["notificacoes"]] == ["WhatsApp"]  # apps padrão: whatsapp, telegram
    assert notificacoes_ver(ctx, "thunder")["notificacoes"][0]["titulo"] == "Fatura"
    assert notificacoes.iniciar(Config()) == "desligado"


# --------------------------------------------------------------------------- logo
def test_personagem_vira_logo_e_volta_a_original():
    import base64
    import urllib.error
    import urllib.request

    from tests.test_web import _req, _subir

    png = b"\x89PNG\r\n\x1a\n" + b"x" * 40
    dado = "data:image/png;base64," + base64.b64encode(png).decode()
    httpd, base = _subir()
    try:
        original = urllib.request.urlopen(base + "/favicon.png").read()
        resp = _req(base + "/api/logo", {"imagens": {"favicon.png": dado, "../config.toml": dado}})
        assert resp["salvas"] == ["favicon.png"]
        assert urllib.request.urlopen(base + "/favicon.png").read() == png
        assert urllib.request.urlopen(base + "/emblema.png").read() != png  # só o que foi salvo muda
        assert _req(base + "/api/logo")["personalizada"] == ["favicon.png"]
        with pytest.raises(urllib.error.HTTPError) as erro:
            _req(base + "/api/logo", {"imagens": {"logo.png": "data:image/png;base64," +
                                                  base64.b64encode(b"<svg>").decode()}})
        assert erro.value.code == 400
        _req(base + "/api/logo", {"original": True})
        assert urllib.request.urlopen(base + "/favicon.png").read() == original
    finally:
        httpd.shutdown()


def test_visual_aceita_campos_novos_do_personagem():
    from optimus.web import painel

    limpo = painel.limpar_visual({"especie": "robo", "genero": "feminino", "cabelo": "chiquinhas",
                                  "cor_cabelo": "#FF8FB8", "calca": "saia", "calcado": "tenis",
                                  "mascara": "heroi", "barba": "nenhuma", "personagem": "aiko"})
    assert limpo["cor_cabelo"] == "#FF8FB8" and limpo["calcado"] == "tenis" and limpo["especie"] == "robo"
    assert "cor_cabelo" not in painel.limpar_visual({"cor_cabelo": "url(javascript:x)"})
    epico = painel.limpar_visual({"especie": "centauro", "mao": "espada_escudo", "cor_extra": "#8a5a3b"})
    assert epico == {"especie": "centauro", "mao": "espada_escudo", "cor_extra": "#8a5a3b"}
    assert "cor_extra" not in painel.limpar_visual({"cor_extra": "red;x"})


def test_todos_os_personagens_e_pecas_desenham(tmp_path):
    """Roda o avatar.js no Node: cada personagem pronto, cada espécie com cada peça."""
    import shutil
    import subprocess
    from pathlib import Path

    node = shutil.which("node")
    if not node:
        pytest.skip("Node não instalado")
    avatar = Path(__file__).parents[1] / "optimus" / "web" / "static" / "avatar.js"
    script = tmp_path / "checar.js"
    script.write_text(f"""
global.window = {{}};
require({json.dumps(str(avatar))});
const A = window.OptimusAvatar;
let n = 0;
const ok = (s, o) => {{ if (!s.endsWith("</svg>") || s.includes("undefined") || s.includes("NaN")) throw new Error(JSON.stringify(o)); n++; }};
for (const k of Object.keys(A.PERSONAGENS)) for (const e of A.EXPRESSOES) ok(A.svg({{personagem: k}}, e, e === "falando" ? "a" : ""), k);
const listas = {{cabelo: A.CABELOS, barba: A.BARBAS, mascara: A.MASCARAS, roupa: A.ROUPAS, calca: A.CALCAS,
  calcado: A.CALCADOS, luvas: A.LUVAS, mao: A.MAOS, chapeu: A.CHAPEUS, rosto: A.ROSTOS, pescoco: A.PESCOCOS, visual: A.VISUAIS}};
for (const especie of Object.keys(A.ESPECIES)) for (const genero of ["masculino", "feminino"])
  for (const [campo, lista] of Object.entries(listas)) for (const v of Object.keys(lista))
    ok(A.svg({{especie, genero, [campo]: v, olhos: "anime"}}, "neutro"), {{especie, campo, v}});
console.log(n);
""", encoding="utf-8")
    saida = subprocess.run([node, str(script)], capture_output=True, text=True, timeout=60)
    assert saida.returncode == 0, saida.stderr
    assert int(saida.stdout.strip()) > 2000
