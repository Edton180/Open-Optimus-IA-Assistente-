#!/usr/bin/env bash
# Monta o Optimus-<versao>-macOS.pkg (precisa do macOS: pkgbuild vem com o sistema).
#   bash packaging/macos/construir_pkg.sh
# O pacote copia o código para /Library/Application Support/Optimus e, no fim, roda o
# scripts/instalar.sh como o usuário que está logado (Homebrew não roda como root).
set -euo pipefail
RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
VERSAO="$(python3 -c "import re;print(re.search(r'__version__ = \"(.+?)\"', open('$RAIZ/optimus/__init__.py').read())[1])")"
SAIDA="$RAIZ/dist"; TMP="$(mktemp -d)"
mkdir -p "$TMP/raiz/Library/Application Support/Optimus/fonte" "$TMP/scripts" "$SAIDA"
git -C "$RAIZ" archive HEAD | tar -x -C "$TMP/raiz/Library/Application Support/Optimus/fonte"
rm -rf "$TMP/raiz/Library/Application Support/Optimus/fonte/"{docs/imagens,docs/proposta,tests}
cat > "$TMP/scripts/postinstall" <<'POST'
#!/bin/bash
USUARIO="$(stat -f%Su /dev/console)"
FONTE="/Library/Application Support/Optimus/fonte"
[ -z "$USUARIO" ] || [ "$USUARIO" = "root" ] && { echo "Abra o Terminal e rode: bash \"$FONTE/scripts/instalar.sh\""; exit 0; }
sudo -u "$USUARIO" -H bash -lc "bash \"$FONTE/scripts/instalar.sh\" --sem-ia" || true
exit 0
POST
chmod 755 "$TMP/scripts/postinstall"
pkgbuild --root "$TMP/raiz" --scripts "$TMP/scripts" --identifier io.github.edton180.optimus \
  --version "$VERSAO" --install-location / "$SAIDA/Optimus-${VERSAO}-macOS.pkg" >/dev/null
rm -rf "$TMP"
echo "$SAIDA/Optimus-${VERSAO}-macOS.pkg"
