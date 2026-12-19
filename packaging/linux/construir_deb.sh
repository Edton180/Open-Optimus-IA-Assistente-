#!/usr/bin/env bash
# Monta o optimus_<versao>_all.deb (Debian, Ubuntu, Mint).
#   bash packaging/linux/construir_deb.sh            -> dist/optimus_<versao>_all.deb
# O pacote leva o código do Optimus; na instalação cria um ambiente Python em /opt/optimus
# (precisa de internet nesse passo para baixar as dependências do pip).
set -euo pipefail
RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
VERSAO="$(python3 -c "import re;print(re.search(r'__version__ = \"(.+?)\"', open('$RAIZ/optimus/__init__.py').read())[1])")"
SAIDA="$RAIZ/dist"; TMP="$(mktemp -d)"; PKG="$TMP/optimus_${VERSAO}_all"
mkdir -p "$PKG/DEBIAN" "$PKG/opt/optimus/fonte" "$PKG/usr/bin" "$PKG/usr/share/applications" "$PKG/usr/share/icons/hicolor/512x512/apps" "$SAIDA"
# Só o que está no Git (sem caches, prints nem a proposta).
git -C "$RAIZ" archive HEAD | tar -x -C "$PKG/opt/optimus/fonte"
rm -rf "$PKG/opt/optimus/fonte/docs/imagens" "$PKG/opt/optimus/fonte/docs/proposta" "$PKG/opt/optimus/fonte/tests"
cp "$RAIZ/optimus/web/static/icone-512.png" "$PKG/usr/share/icons/hicolor/512x512/apps/optimus.png"
cat > "$PKG/usr/bin/optimus" <<'SH'
#!/bin/sh
exec /opt/optimus/venv/bin/optimus "$@"
SH
chmod 755 "$PKG/usr/bin/optimus"
cat > "$PKG/usr/share/applications/optimus.desktop" <<'DESK'
[Desktop Entry]
Type=Application
Name=Optimus
Comment=Assistente de IA local
Exec=/usr/bin/optimus gui
Icon=optimus
Terminal=false
Categories=Utility;
DESK
cat > "$PKG/DEBIAN/control" <<CTRL
Package: optimus
Version: ${VERSAO}
Section: utils
Priority: optional
Architecture: all
Depends: python3 (>= 3.10), python3-venv, python3-pip
Recommends: ffmpeg, libportaudio2, espeak-ng
Maintainer: Edton Braz <noreply@github.com>
Homepage: https://github.com/Edton180/Open-Optimus-IA-Assistente-
Description: Open Optimus, assistente de IA pessoal que roda no seu PC
 Conversa por voz e texto, controla o PC e a casa, lembra das suas coisas e
 funciona offline com um modelo de IA local (Ollama).
CTRL
cat > "$PKG/DEBIAN/postinst" <<'POST'
#!/bin/sh
set -e
python3 -m venv /opt/optimus/venv
/opt/optimus/venv/bin/python -m pip install --quiet --upgrade pip
/opt/optimus/venv/bin/python -m pip install --quiet "/opt/optimus/fonte[completo]" || \
  /opt/optimus/venv/bin/python -m pip install --quiet /opt/optimus/fonte
echo "Optimus instalado. Abra pelo menu ou rode: optimus gui"
echo "Para a IA local: instale o Ollama (https://ollama.com) e rode: optimus instalar-modelo"
POST
cat > "$PKG/DEBIAN/prerm" <<'PRE'
#!/bin/sh
rm -rf /opt/optimus/venv
PRE
chmod 755 "$PKG/DEBIAN/postinst" "$PKG/DEBIAN/prerm"
dpkg-deb --root-owner-group --build "$PKG" "$SAIDA/optimus_${VERSAO}_all.deb" >/dev/null
rm -rf "$TMP"
echo "$SAIDA/optimus_${VERSAO}_all.deb"
