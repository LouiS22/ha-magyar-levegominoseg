#!/bin/sh
# Teleki téri levegőminőség – telepítő Home Assistanthoz
#
#   sh install.sh                    telepítés vagy frissítés
#   sh install.sh --uninstall        a fájlok eltávolítása
#   sh install.sh --config /utvonal  egyedi konfigurációs mappa
set -eu

DOMAIN=hu_levegominoseg
MIN_VERSION=2026.2
SRC="$(cd "$(dirname "$0")" && pwd)/custom_components/$DOMAIN"
CONFIG=""
MODE=install

fail() { echo "Hiba: $*" >&2; exit 1; }

while [ $# -gt 0 ]; do
  case "$1" in
    --uninstall) MODE=uninstall ;;
    --config) [ $# -ge 2 ] || fail "a --config után add meg a mappát."; CONFIG=$2; shift ;;
    -h|--help) sed -n '2,6s/^# \{0,1\}//p' "$0"; exit 0 ;;
    *) fail "ismeretlen kapcsoló: $1" ;;
  esac
  shift
done

if [ -z "$CONFIG" ]; then
  for dir in /homeassistant /config "$HOME/.homeassistant" /usr/share/hassio/homeassistant; do
    if [ -f "$dir/configuration.yaml" ]; then CONFIG=$dir; break; fi
  done
fi
[ -n "$CONFIG" ] || fail "nem találom a Home Assistant mappáját. Add meg így: sh install.sh --config /utvonal"
[ -f "$CONFIG/configuration.yaml" ] || fail "a(z) $CONFIG mappában nincs configuration.yaml."

TARGET="$CONFIG/custom_components/$DOMAIN"

if [ "$MODE" = uninstall ]; then
  [ -d "$TARGET" ] || fail "nincs telepítve itt: $TARGET"
  rm -rf "$TARGET"
  echo "Eltávolítva: $TARGET"
  echo "Ha még nem tetted meg, töröld az integrációt az Eszközök és szolgáltatások oldalon is, majd indítsd újra a Home Assistantot."
  exit 0
fi

[ -f "$SRC/manifest.json" ] || fail "hiányzik a custom_components mappa a telepítő mellől. Csomagold ki a teljes ZIP-et."

if [ -f "$CONFIG/.HA_VERSION" ]; then
  current=$(cat "$CONFIG/.HA_VERSION")
  ok=$(echo "$current $MIN_VERSION" | awk '{split($1,a,".");split($2,b,".");print (a[1]>b[1]||(a[1]==b[1]&&a[2]+0>=b[2]+0))?1:0}')
  [ "$ok" = 1 ] || fail "Home Assistant $MIN_VERSION vagy újabb kell, a tiéd: $current."
fi

# Először ideiglenes helyre másol, így megszakadt másolás nem hagy félkész telepítést.
mkdir -p "$CONFIG/custom_components"
STAGE="$CONFIG/.$DOMAIN.uj"
OLD="$CONFIG/.$DOMAIN.regi"
rm -rf "$STAGE" "$OLD"
cp -R "$SRC" "$STAGE"
rm -rf "$STAGE/__pycache__"
if [ -d "$TARGET" ]; then mv "$TARGET" "$OLD"; fi
if ! mv "$STAGE" "$TARGET"; then
  if [ -d "$OLD" ]; then mv "$OLD" "$TARGET"; fi
  fail "nem sikerült a helyére tenni a fájlokat, az előző változat megmaradt."
fi
rm -rf "$OLD"

version=$(sed -n 's/.*"version": *"\([^"]*\)".*/\1/p' "$TARGET/manifest.json")
echo "Telepítve: Teleki téri levegőminőség $version ($TARGET)"
echo
echo "Következő lépések:"
echo "  1. Indítsd újra a Home Assistantot."
echo "  2. Beállítások > Eszközök és szolgáltatások > Integráció hozzáadása > Teleki téri levegőminőség"
echo "  3. Frissítsd az oldalt a böngészőben, vagy indítsd újra a telefonos alkalmazást."
echo "  4. Műszerfal szerkesztése > Kártya hozzáadása > Kártya szerint > Teleki téri levegőminőség"
