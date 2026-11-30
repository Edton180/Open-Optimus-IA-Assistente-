"""Endereço seguro (https) para o celular: o navegador só libera o microfone e a câmera em
https ou em localhost. Pela rede de casa (http://192.168.x.x) o microfone não abre.

O Optimus cria um certificado próprio deste PC (autoassinado), válido para os IPs da rede de
casa, e abre uma porta https ao lado da porta do celular. Na primeira vez o navegador avisa
que não conhece quem assinou: toque em "Avançado" e "Continuar". Depois o microfone funciona.

O certificado e a chave ficam em `~/.optimus/web/` e nunca saem do PC. Ele é criado com o
pacote `cryptography` (vem no extra [celular]) ou, sem ele, com o comando `openssl`.

Renovação automática: o certificado vale 825 dias. Faltando `web.certificado_renovar_dias`
(30) dias para vencer, já vencido, ilegível ou sem o IP atual do PC, ele é refeito sozinho.
O servidor https confere de tempos em tempos e troca o certificado sem reiniciar.
"""

from __future__ import annotations

import datetime as dt
import ipaddress
import json
import logging
import shutil
import ssl
import subprocess
from pathlib import Path

from optimus.config import pasta_base

log = logging.getLogger(__name__)

VALIDADE_DIAS = 825
RENOVAR_DIAS_ANTES = 30


def pasta() -> Path:
    return pasta_base() / "web"


def arquivos() -> tuple[Path, Path]:
    return pasta() / "optimus-cert.pem", pasta() / "optimus-chave.pem"


def _info_salva() -> dict:
    try:
        info = json.loads((pasta() / "optimus-cert.json").read_text(encoding="utf-8"))
        return info if isinstance(info, dict) else {}
    except (OSError, ValueError):
        return {}


def _ips_salvos() -> list[str]:
    ips = _info_salva().get("ips")
    return [str(i) for i in ips] if isinstance(ips, list) else []


def _ler_vencimento(cert: Path) -> dt.datetime | None:
    """Data em que o certificado vence (UTC), lida do próprio arquivo."""
    try:
        from cryptography import x509

        c = x509.load_pem_x509_certificate(cert.read_bytes())
        fim = getattr(c, "not_valid_after_utc", None)
        return fim or c.not_valid_after.replace(tzinfo=dt.timezone.utc)
    except ImportError:
        pass
    except (OSError, ValueError):
        return None
    try:  # sem cryptography: o próprio Python sabe ler o PEM
        texto = ssl._ssl._test_decode_cert(str(cert))["notAfter"]  # type: ignore[attr-defined]
        return dt.datetime.fromtimestamp(ssl.cert_time_to_seconds(texto), dt.timezone.utc)
    except Exception:  # noqa: BLE001
        return None


def vencimento() -> dt.datetime | None:
    cert, _ = arquivos()
    if not cert.exists():
        return None
    return _ler_vencimento(cert)


def _ips_validos(ips: list[str]) -> list[str]:
    validos = []
    for ip in dict.fromkeys(["127.0.0.1", *ips]):
        try:
            ipaddress.ip_address(ip)
            validos.append(ip)
        except ValueError:
            continue
    return validos


def motivo_renovar(ips: list[str], agora: dt.datetime | None = None,
                   dias_antes: int = RENOVAR_DIAS_ANTES) -> str:
    """Por que o certificado precisa ser refeito ("" = está bom)."""
    cert, chave = arquivos()
    if not (cert.exists() and chave.exists()):
        return "sem certificado"
    if not set(_ips_validos(ips)) <= set(_ips_salvos()):
        return "o IP do PC mudou"
    fim = _ler_vencimento(cert)
    if fim is None:
        return "certificado ilegível"
    agora = agora or dt.datetime.now(dt.timezone.utc)
    if fim <= agora:
        return "certificado vencido"
    if fim - agora <= dt.timedelta(days=max(0, int(dias_antes))):
        return "certificado perto de vencer"
    return ""


def situacao(dias_antes: int = RENOVAR_DIAS_ANTES, agora: dt.datetime | None = None) -> dict:
    """Resumo para o painel: quando vence e quando será renovado."""
    fim = vencimento()
    if fim is None:
        return {"existe": False}
    agora = agora or dt.datetime.now(dt.timezone.utc)
    renova = fim - dt.timedelta(days=max(0, int(dias_antes)))
    info = _info_salva()
    return {"existe": True, "vence": fim.isoformat(),
            "dias_restantes": (fim - agora).days,
            "renova_em": max(renova, agora).isoformat(),
            "renovado_em": info.get("criado", ""), "ips": _ips_salvos()}


def _com_cryptography(ips: list[str], cert: Path, chave: Path) -> bool:
    try:
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID
    except ImportError:
        return False
    k = ec.generate_private_key(ec.SECP256R1())
    nome = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Open Optimus (este PC)")])
    agora = dt.datetime.now(dt.timezone.utc)
    nomes = [x509.DNSName("localhost")] + [x509.IPAddress(ipaddress.ip_address(i)) for i in ips]
    certificado = (
        x509.CertificateBuilder().subject_name(nome).issuer_name(nome)
        .public_key(k.public_key()).serial_number(x509.random_serial_number())
        .not_valid_before(agora - dt.timedelta(days=1))
        .not_valid_after(agora + dt.timedelta(days=VALIDADE_DIAS))
        .add_extension(x509.SubjectAlternativeName(nomes), critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .sign(k, hashes.SHA256()))
    chave.write_bytes(k.private_bytes(serialization.Encoding.PEM,
                                      serialization.PrivateFormat.PKCS8,
                                      serialization.NoEncryption()))
    cert.write_bytes(certificado.public_bytes(serialization.Encoding.PEM))
    return True


def _com_openssl(ips: list[str], cert: Path, chave: Path) -> bool:
    openssl = shutil.which("openssl")
    if not openssl:
        return False
    nomes = ",".join(["DNS:localhost", *(f"IP:{i}" for i in ips)])
    r = subprocess.run(
        [openssl, "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1",
         "-nodes", "-keyout", str(chave), "-out", str(cert), "-days", str(VALIDADE_DIAS),
         "-subj", "/CN=Open Optimus (este PC)", "-addext", f"subjectAltName={nomes}"],
        capture_output=True, timeout=60, check=False)
    return r.returncode == 0 and cert.exists() and chave.exists()


def garantir(ips: list[str], forcar: bool = False, agora: dt.datetime | None = None,
             dias_antes: int = RENOVAR_DIAS_ANTES) -> tuple[Path, Path] | None:
    """Cria o certificado ou o renova (IP novo, vencido ou perto de vencer).

    None se não houver como criar. Se a renovação falhar, segue com o certificado antigo
    enquanto ele ainda valer."""
    validos = _ips_validos(ips)
    cert, chave = arquivos()
    motivo = "pedido" if forcar else motivo_renovar(validos, agora, dias_antes)
    if not motivo:
        return cert, chave
    pasta().mkdir(parents=True, exist_ok=True)
    # Gera ao lado e só troca no fim: um erro no meio não estraga o certificado que funciona.
    novo_cert, nova_chave = cert.with_suffix(".novo.pem"), chave.with_suffix(".novo.pem")
    try:
        feito = (_com_cryptography(validos, novo_cert, nova_chave)
                 or _com_openssl(validos, novo_cert, nova_chave))
    except Exception:  # noqa: BLE001 - sem https o resto continua funcionando
        log.exception("Não consegui criar o certificado do https")
        feito = False
    if not feito:
        for f in (novo_cert, nova_chave):
            f.unlink(missing_ok=True)
        antigo = _ler_vencimento(cert) if cert.exists() and chave.exists() else None
        if antigo and antigo > (agora or dt.datetime.now(dt.timezone.utc)):
            return cert, chave
        return None
    try:
        nova_chave.chmod(0o600)
    except OSError:
        pass
    nova_chave.replace(chave)
    novo_cert.replace(cert)
    (pasta() / "optimus-cert.json").write_text(json.dumps({
        "ips": validos,
        "criado": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "motivo": motivo}), encoding="utf-8")
    if motivo != "sem certificado":
        log.info("Certificado do https renovado (%s).", motivo)
    return cert, chave


def contexto(ips: list[str], forcar: bool = False,
             dias_antes: int = RENOVAR_DIAS_ANTES) -> ssl.SSLContext | None:
    par = garantir(ips, forcar=forcar, dias_antes=dias_antes)
    if not par:
        return None
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(str(par[0]), str(par[1]))
    return ctx
