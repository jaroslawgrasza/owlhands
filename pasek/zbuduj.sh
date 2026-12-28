#!/bin/zsh
# Składa „Ikona Owlhands.app” w tym katalogu albo w katalogu z pierwszego argumentu. Na co dzień ma leżeć obok Owlhands.app: ./zbuduj.sh ~/Applications
# Podpis jest lokalny, a ikona nie ma żadnych zgód, więc przebudowa niczego nie kasuje. Owlhands.app zostaje nietknięta.
set -e
cd "${0:A:h}"
cel="${1:-$PWD}/Ikona Owlhands.app"
aplikacja=(../aplikacja(N/) ../kod/aplikacja(N/))   # stamtąd są ikona programu i wybór języka, te same co w Owlhands.app
odcisk=$(cat *.swift Info.plist *.lproj/* $aplikacja[1]/{jezyk,ikona}.swift =(print -r -- "$PASEK_ID") | shasum -a 256 | cut -d' ' -f1)
if [[ "$(cat "$cel/Contents/Resources/odcisk" 2>/dev/null)" == $odcisk ]]; then echo "Bez zmian: ${cel:A}"; exit 0; fi
if pgrep -qf "^${cel:A}/Contents/MacOS/"; then echo "Ikona Owlhands działa. Zakończ ją i zbuduj jeszcze raz."; exit 1; fi
tmp=$(mktemp -d); trap 'rm -rf $tmp' EXIT
app="$tmp/Ikona Owlhands.app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
cp Info.plist "$app/Contents/"
cp -R *.lproj "$app/Contents/Resources/"   # nazwa ikony w Ustawieniach systemowych, w języku Maca
[[ -n "$PASEK_ID" ]] && plutil -replace CFBundleIdentifier -string "$PASEK_ID" "$app/Contents/Info.plist"
swiftc -O *.swift $aplikacja[1]/jezyk.swift -o "$app/Contents/MacOS/Ikona Owlhands"
swiftc -O $aplikacja[1]/ikona.swift -o $tmp/ikona
$tmp/ikona $tmp/Sowa.iconset
iconutil -c icns $tmp/Sowa.iconset -o "$app/Contents/Resources/Sowa.icns"
print $odcisk > "$app/Contents/Resources/odcisk"
codesign --force --sign - "$app"
rm -rf "$cel"
mkdir -p "${cel:h}"
mv "$app" "$cel"
echo "Gotowe: ${cel:A}"
