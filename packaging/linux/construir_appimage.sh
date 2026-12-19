#!/usr/bin/env bash
# Monta o Optimus-<versao>-x86_64.AppImage: um arquivo só, sem instalar nada no sistema.
#   bash packaging/linux/construir_appimage.sh [caminho do appimagetool]
# Na primeira vez que abre, cria o ambiente em ~/.local/share/optimus/appimage-venv com o
# Python do sistema (3.10 ou mais novo) e baixa as dependências; depois abre direto.
set -euo pipefail
RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
FERRAMENTA="${1:-appimagetool}"
VERSAO="$(python3 -c "import re;print(re.search(r'__version__ = \"(.+?)\"', open('$RAIZ/optimus/__init__.py').read())[1])")"
SAIDA="$RAIZ/dist"; TMP="$(mktemp -d)"; APP="$TMP/Optimus.AppDir"
mkdir -p "$APP/fonte" "$SAIDA"
git -C "$RAIZ" archive HEAD | tar -x -C "$APP/fonte"
rm -rf "$APP/fonte/docs/imagens" "$APP/fonte/docs/proposta" "$APP/fonte/tests"
cp "$RAIZ/optimus/web/static/icone-512.png" "$APP/optimus.png"
cat > "$APP/optimus.desktop" <<'DESK'
[Desktop Entry]
Type=Application
Name=Optimus
Comment=Assistente de IA local
Exec=optimus
Icon=optimus
Terminal=false
Categories=Utility;
DESK
cat > "$APP/AppRun" <<'RUN'
#!/bin/sh
AQUI="$(dirname "$(readlink -f "$0")")"
VENV="${XDG_DATA_HOME:-$HOME/.local/share}/optimus/appimage-venv"
MARCA="$VENV/.versao"
VERSAO="$(cat "$AQUI/fonte/optimus/__init__.py" | sed -n 's/^__version__ = "\(.*\)"/\1/p')"
if [ ! -x "$VENV/bin/optimus" ] || [ "$(cat "$MARCA" 2>/dev/null)" != "$VERSAO" ]; then
  python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' || {
    msg="O Optimus precisa do Python 3.10 ou mais novo instalado no sistema."
    command -v notify-send >/dev/null && notify-send "Optimus" "$msg"; echo "$msg"; exit 1; }
  command -v notify-send >/dev/null && notify-send "Optimus" "Preparando na primeira vez (alguns minutos)..."
  python3 -m venv "$VENV" && "$VENV/bin/python" -m pip install --quiet --upgrade pip &&
    { "$VENV/bin/python" -m pip install --quiet "$AQUI/fonte[completo]" || "$VENV/bin/python" -m pip install --quiet "$AQUI/fonte"; } &&
    echo "$VERSAO" > "$MARCA" || exit 1
fi
[ $# -eq 0 ] && set -- gui
exec "$VENV/bin/optimus" "$@"
RUN
chmod 755 "$APP/AppRun"
ARCH=x86_64 "$FERRAMENTA" --no-appstream "$APP" "$SAIDA/Optimus-${VERSAO}-x86_64.AppImage" >/dev/null
rm -rf "$TMP"
echo "$SAIDA/Optimus-${VERSAO}-x86_64.AppImage"
