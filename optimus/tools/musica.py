"""Música: Spotify completo (capa, fila, aparelhos) e "toca na caixa da sala".

Spotify: usa a API oficial (Web API) com login PKCE, sem senha no Optimus. Uma vez só:
crie um app grátis em https://developer.spotify.com/dashboard com o endereço de retorno
http://127.0.0.1:8888/callback e rode `optimus spotify login <client_id>`. Controlar o que
toca exige conta Premium (regra do Spotify); ver o que está tocando funciona em qualquer conta.

Caixas: procura na rede aparelhos DLNA/UPnP (TVs, caixas, receivers) e Chromecast (se o
pacote pychromecast estiver instalado) e manda tocar um link ou um arquivo do PC. Caixas e
TVs com Spotify Connect aparecem como aparelhos do Spotify.
"""

from __future__ import annotations

import base64
import hashlib
import http.server
import mimetypes
import re
import secrets
import socket
import threading
import time
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from optimus.safety import LIVRE, MODERADO
from optimus.tools.base import ferramenta, texto

API = "https://api.spotify.com/v1"
CONTAS = "https://accounts.spotify.com"
RETORNO = "http://127.0.0.1:8888/callback"
ESCOPOS = "user-read-playback-state user-modify-playback-state user-read-currently-playing"
_token: dict[str, Any] = {"valor": "", "expira": 0.0}


# --------------------------------------------------------------------------- Spotify
def link_login(client_id: str, verificador: str, estado: str) -> str:
    desafio = base64.urlsafe_b64encode(hashlib.sha256(verificador.encode()).digest()) \
        .rstrip(b"=").decode()
    return f"{CONTAS}/authorize?" + urllib.parse.urlencode({
        "client_id": client_id, "response_type": "code", "redirect_uri": RETORNO,
        "scope": ESCOPOS, "code_challenge_method": "S256", "code_challenge": desafio,
        "state": estado})


def login(config, client_id: str, abrir=None, esperar_seg: int = 180, cliente=None) -> str:
    """Fluxo PKCE: abre o navegador, recebe o código em 127.0.0.1:8888 e guarda o
    refresh token no config (use `optimus chaves migrar` para levar ao cofre)."""
    import httpx

    verificador = secrets.token_urlsafe(64)[:96]
    estado = secrets.token_urlsafe(16)
    recebido: dict[str, str] = {}

    class Retorno(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if (q.get("state") or [""])[0] == estado:
                recebido["codigo"] = (q.get("code") or [""])[0]
                recebido["erro"] = (q.get("error") or [""])[0]
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"<h2>Pronto! Pode fechar esta aba e voltar ao Optimus.</h2>"
)

        def log_message(self, *_a):
            pass

    servidor = http.server.HTTPServer(("127.0.0.1", 8888), Retorno)
    servidor.timeout = 1
    link = link_login(client_id, verificador, estado)
    if abrir is None:
        import webbrowser

        abrir = webbrowser.open
    abrir(link)
    fim = time.time() + esperar_seg
    try:
        while "codigo" not in recebido and time.time() < fim:
            servidor.handle_request()
    finally:
        servidor.server_close()
    if not recebido.get("codigo"):
        raise RuntimeError(recebido.get("erro") or "o login não terminou a tempo")
    dono = cliente or httpx.Client(timeout=15)
    try:
        r = dono.post(f"{CONTAS}/api/token", data={
            "grant_type": "authorization_code", "code": recebido["codigo"],
            "redirect_uri": RETORNO, "client_id": client_id, "code_verifier": verificador})
        r.raise_for_status()
        dados = r.json()
    finally:
        if cliente is None:
            dono.close()
    config.definir("spotify", "client_id", client_id)
    config.definir("spotify", "refresh_token", dados["refresh_token"])
    config.salvar()
    _token.update(valor=dados["access_token"], expira=time.time() + dados["expires_in"] - 60)
    return link


def _acesso(config, cliente) -> str:
    if _token["valor"] and time.time() < _token["expira"]:
        return _token["valor"]
    client_id = config.get("spotify", "client_id", "")
    refresh = config.get("spotify", "refresh_token", "")
    if not (client_id and refresh):
        raise PermissionError("Spotify não conectado. Rode: optimus spotify login <client_id>")
    r = cliente.post(f"{CONTAS}/api/token", data={
        "grant_type": "refresh_token", "refresh_token": refresh, "client_id": client_id})
    r.raise_for_status()
    dados = r.json()
    if dados.get("refresh_token") and dados["refresh_token"] != refresh:
        config.definir("spotify", "refresh_token", dados["refresh_token"])
        try:
            config.salvar()
        except OSError:
            pass
    _token.update(valor=dados["access_token"], expira=time.time() + dados["expires_in"] - 60)
    return _token["valor"]


def _faixa(item: dict | None) -> dict[str, Any] | None:
    if not item:
        return None
    imagens = (item.get("album") or {}).get("images") or []
    return {"musica": item.get("name"),
            "artista": ", ".join(a["name"] for a in item.get("artists") or []),
            "album": (item.get("album") or {}).get("name"),
            "capa": imagens[0]["url"] if imagens else "", "uri": item.get("uri")}


def _aparelho(aparelhos: list[dict], nome: str) -> dict | None:
    alvo = nome.strip().casefold()
    return next((a for a in aparelhos if a["name"].casefold() == alvo), None) or \
        next((a for a in aparelhos if alvo in a["name"].casefold()), None)


def spotify_executar(config, acao: str, busca: str = "", aparelho: str = "",
                     cliente=None) -> dict[str, Any]:
    import httpx

    dono = cliente or httpx.Client(timeout=15)
    try:
        cab = {"Authorization": f"Bearer {_acesso(config, dono)}"}

        def chamar(metodo: str, caminho: str, **kw):
            r = dono.request(metodo, API + caminho, headers=cab, **kw)
            if r.status_code == 403:
                raise PermissionError("O Spotify só deixa controlar com conta Premium.")
            if r.status_code == 404:
                raise LookupError("Nenhum aparelho com Spotify ativo. Abra o Spotify em "
                                  "algum lugar ou escolha um aparelho.")
            r.raise_for_status()
            return r.json() if r.content else {}

        acao = (acao or "agora").strip().lower()
        if acao == "agora":
            d = chamar("GET", "/me/player")
            if not d:
                return {"mensagem": "Nada tocando no Spotify agora."}
            return {"tocando": d.get("is_playing"), "faixa": _faixa(d.get("item")),
                    "aparelho": (d.get("device") or {}).get("name"),
                    "volume": (d.get("device") or {}).get("volume_percent")}
        if acao == "fila":
            d = chamar("GET", "/me/player/queue")
            return {"agora": _faixa(d.get("currently_playing")),
                    "proximas": [_faixa(i) for i in (d.get("queue") or [])[:10]]}
        if acao == "aparelhos":
            d = chamar("GET", "/me/player/devices")
            return {"aparelhos": [{"nome": a["name"], "tipo": a["type"], "ativo": a["is_active"]}
                                  for a in d.get("devices", [])]}
        id_aparelho = None
        if aparelho:
            lista = chamar("GET", "/me/player/devices").get("devices", [])
            achado = _aparelho(lista, aparelho)
            if not achado:
                return {"erro": f"Não achei '{aparelho}' no Spotify. Aparelhos: "
                                + ", ".join(a["name"] for a in lista)}
            id_aparelho = achado["id"]
        params = {"device_id": id_aparelho} if id_aparelho else {}
        if acao == "transferir":
            if not id_aparelho:
                return {"erro": "Diga para qual aparelho transferir."}
            chamar("PUT", "/me/player", json={"device_ids": [id_aparelho], "play": True})
            return {"mensagem": f"Tocando agora em {aparelho}."}
        if acao in ("tocar", "adicionar_fila") and busca:
            achados = chamar("GET", "/search", params={"q": busca, "type": "track", "limit": 1})
            faixas = (achados.get("tracks") or {}).get("items") or []
            if not faixas:
                return {"erro": f"Não achei '{busca}' no Spotify."}
            faixa = _faixa(faixas[0])
            if acao == "adicionar_fila":
                chamar("POST", "/me/player/queue", params={"uri": faixa["uri"], **params})
                return {"mensagem": f"'{faixa['musica']}' entrou na fila.", "faixa": faixa}
            chamar("PUT", "/me/player/play", params=params, json={"uris": [faixa["uri"]]})
            return {"mensagem": f"Tocando {faixa['musica']} de {faixa['artista']}.",
                    "faixa": faixa}
        rotas = {"tocar": ("PUT", "/me/player/play"), "pausar": ("PUT", "/me/player/pause"),
                 "proxima": ("POST", "/me/player/next"),
                 "anterior": ("POST", "/me/player/previous")}
        if acao not in rotas:
            return {"erro": f"Ação '{acao}' desconhecida."}
        chamar(*rotas[acao], params=params)
        return {"mensagem": "Feito."}
    except (PermissionError, LookupError) as erro:
        return {"erro": str(erro)}
    except Exception as erro:  # noqa: BLE001 - rede
        return {"erro": f"Falha ao falar com o Spotify: {erro}"}
    finally:
        if cliente is None:
            dono.close()


@ferramenta(
    "spotify",
    "Controla o Spotify pela conta: 'agora' (música, artista e capa), 'fila', 'aparelhos', "
    "'tocar' (com busca toca a música pedida), 'adicionar_fila', 'pausar', 'proxima', "
    "'anterior', 'transferir' (muda o aparelho onde toca).",
    {"acao": texto("agora | fila | aparelhos | tocar | adicionar_fila | pausar | proxima | "
                   "anterior | transferir"),
     "busca": texto("Música/artista para tocar ou pôr na fila"),
     "aparelho": texto("Onde tocar, ex.: 'TV da sala', 'Echo Dot'")},
    grupo="controle", risco=LIVRE, obrigatorios=["acao"],
)
def spotify(ctx, acao: str = "agora", busca: str = "", aparelho: str = "", cliente=None):
    return spotify_executar(ctx.config, acao, busca, aparelho, cliente)


# --------------------------------------------------------------------------- DLNA / UPnP
_SSDP = ("M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\nMAN: \"ssdp:discover\"\r\n"
         "MX: 2\r\nST: urn:schemas-upnp-org:device:MediaRenderer:1\r\n\r\n")
_NS = {"d": "urn:schemas-upnp-org:device-1-0"}


def _descrever(local: str, cliente) -> dict[str, Any] | None:
    r = cliente.get(local, timeout=4)
    raiz = ET.fromstring(r.content)
    nome = raiz.findtext(".//d:friendlyName", default="", namespaces=_NS)
    for servico in raiz.iterfind(".//d:service", _NS):
        if "AVTransport" in (servico.findtext("d:serviceType", "", _NS) or ""):
            controle = servico.findtext("d:controlURL", "", _NS)
            return {"nome": nome or local, "tipo": "dlna",
                    "controle": urllib.parse.urljoin(local, controle),
                    "servico": servico.findtext("d:serviceType", "", _NS)}
    return None


def procurar_dlna(espera: float = 2.5, cliente=None) -> list[dict[str, Any]]:
    import httpx

    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
    s.settimeout(0.5)
    locais: set[str] = set()
    try:
        s.sendto(_SSDP.encode(), ("239.255.255.250", 1900))
        fim = time.time() + espera
        while time.time() < fim:
            try:
                dados, _ = s.recvfrom(65507)
            except TimeoutError:
                continue
            achado = re.search(rb"(?im)^location:\s*(\S+)", dados)
            if achado:
                locais.add(achado[1].decode(errors="ignore"))
    except OSError:
        pass
    finally:
        s.close()
    caixas = []
    dono = cliente or httpx.Client()
    try:
        for local in sorted(locais):
            try:
                info = _descrever(local, dono)
                if info:
                    caixas.append(info)
            except Exception:  # noqa: BLE001 - aparelho não respondeu direito
                continue
    finally:
        if cliente is None:
            dono.close()
    return caixas


def _soap(caixa: dict, acao: str, corpo: str, cliente) -> None:
    envelope = ('<?xml version="1.0" encoding="utf-8"?><s:Envelope '
                'xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
                's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/"><s:Body>'
                f'<u:{acao} xmlns:u="{caixa["servico"]}"><InstanceID>0</InstanceID>{corpo}'
                f'</u:{acao}></s:Body></s:Envelope>')
    r = cliente.post(caixa["controle"], content=envelope.encode(), timeout=8, headers={
        "Content-Type": 'text/xml; charset="utf-8"',
        "SOAPAction": f'"{caixa["servico"]}#{acao}"'})
    r.raise_for_status()


def tocar_dlna(caixa: dict, url: str, cliente=None) -> None:
    from xml.sax.saxutils import escape

    import httpx

    dono = cliente or httpx.Client()
    try:
        _soap(caixa, "SetAVTransportURI",
              f"<CurrentURI>{escape(url)}</CurrentURI><CurrentURIMetaData></CurrentURIMetaData>",
              dono)
        _soap(caixa, "Play", "<Speed>1</Speed>", dono)
    finally:
        if cliente is None:
            dono.close()


# --------------------------------------------------------------------------- Chromecast
def procurar_chromecast() -> list[dict[str, Any]]:
    try:
        import pychromecast  # type: ignore[import-not-found]
    except ImportError:
        return []
    try:
        casts, navegador = pychromecast.get_chromecasts(timeout=4)
        navegador.stop_discovery()
    except Exception:  # noqa: BLE001
        return []
    return [{"nome": c.cast_info.friendly_name, "tipo": "chromecast", "_cast": c} for c in casts]


def tocar_chromecast(caixa: dict, url: str) -> None:
    cast = caixa["_cast"]
    cast.wait(timeout=10)
    tipo = mimetypes.guess_type(urllib.parse.urlparse(url).path)[0] or "audio/mpeg"
    cast.media_controller.play_media(url, tipo)
    cast.media_controller.block_until_active(timeout=10)


# --------------------------------------------------------------------------- arquivo local
def _ip_local() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def servir_arquivo(arquivo: Path, minutos: int = 180) -> str:
    """Serve só este arquivo na rede local, por um tempo, para a caixa buscar.
    shortcut: um servidor por arquivo; trocar por um servidor de mídia se tocar listas."""
    caminho = arquivo.resolve()
    nome = "/" + secrets.token_urlsafe(8) + caminho.suffix

    class UmArquivo(http.server.SimpleHTTPRequestHandler):
        def do_GET(self):
            if self.path != nome:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", mimetypes.guess_type(caminho.name)[0]
                             or "application/octet-stream")
            self.send_header("Content-Length", str(caminho.stat().st_size))
            self.end_headers()
            with open(caminho, "rb") as f:
                try:
                    while bloco := f.read(64 * 1024):
                        self.wfile.write(bloco)
                except OSError:
                    pass

        def log_message(self, *_a):
            pass

    from optimus.web.server import Servidor  # sem o getfqdn lento do macOS

    servidor = Servidor(("0.0.0.0", 0), UmArquivo)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    threading.Timer(minutos * 60, servidor.shutdown).start()
    return f"http://{_ip_local()}:{servidor.server_address[1]}{nome}"


@ferramenta(
    "caixas_procurar",
    "Procura caixas de som, TVs e receivers na rede (DLNA/UPnP e Chromecast) e os aparelhos "
    "do Spotify Connect.",
    {}, grupo="controle", risco=LIVRE,
)
def caixas_procurar(ctx):
    caixas = [{"nome": c["nome"], "tipo": c["tipo"]} for c in procurar_dlna() +
              procurar_chromecast()]
    saida: dict[str, Any] = {"caixas": caixas}
    if ctx.config.get("spotify", "refresh_token", ""):
        spot = spotify_executar(ctx.config, "aparelhos")
        saida["spotify"] = spot.get("aparelhos", spot.get("erro"))
    if not caixas:
        saida["dica"] = "Nada achado. Confira se a caixa está ligada e na mesma rede Wi-Fi."
    return saida


@ferramenta(
    "tocar_na_caixa",
    "Toca na caixa/TV escolhida ('toca na caixa da sala'): um link de áudio/vídeo, um arquivo "
    "do PC ou, sem nada, passa o Spotify para lá.",
    {"caixa": texto("Nome da caixa ou TV (parte do nome serve)"),
     "o_que": texto("Link http(s) ou caminho de um arquivo do PC (vazio = Spotify)")},
    grupo="controle", risco=MODERADO, obrigatorios=["caixa"],
)
def tocar_na_caixa(ctx, caixa: str, o_que: str = ""):
    if not o_que:
        if not ctx.config.get("spotify", "refresh_token", ""):
            return {"erro": "Diga o que tocar (link ou arquivo), ou conecte o Spotify."}
        return spotify_executar(ctx.config, "transferir", aparelho=caixa)
    alvo = caixa.strip().casefold()
    todas = procurar_dlna() + procurar_chromecast()
    escolhida = next((c for c in todas if c["nome"].casefold() == alvo), None) or \
        next((c for c in todas if alvo in c["nome"].casefold()), None)
    if not escolhida:
        return {"erro": f"Não achei '{caixa}' na rede.",
                "caixas": [c["nome"] for c in todas]}
    if re.match(r"https?://", o_que):
        url = o_que
    else:
        arquivo = Path(o_que).expanduser()
        if not arquivo.is_file():
            return {"erro": f"O arquivo {arquivo} não existe."}
        url = servir_arquivo(arquivo)
    try:
        if escolhida["tipo"] == "chromecast":
            tocar_chromecast(escolhida, url)
        else:
            tocar_dlna(escolhida, url)
    except Exception as erro:  # noqa: BLE001
        return {"erro": f"A caixa '{escolhida['nome']}' recusou: {erro}"}
    return {"mensagem": f"Tocando em {escolhida['nome']}."}
