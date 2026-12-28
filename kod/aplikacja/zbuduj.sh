#!/bin/zsh
# Składa Owlhands.app w ~/Applications (albo w katalogu z pierwszego argumentu) i wiąże ją z folderem, w którym leży ten skrypt.
# Podpis jest lokalny: po przebudowie macOS widzi inny program i pyta o wszystkie zgody od nowa. Dlatego skrypt przebudowuje ją tylko
# wtedy, gdy zmieniło się coś w tym folderze. Zmiany w samej Owlhands jej nie dotyczą, wystarczy restart.
set -e
cd "${0:A:h}"
folder="${SOWA_FOLDER:-${0:A:h:h}}"
cel="${1:-$HOME/Applications}/Owlhands.app"
odcisk=$(cat main.swift jezyk.swift slowa.swift ikona.swift Info.plist *.lproj/* =(print -r -- "$folder" "$SOWA_ID") | shasum -a 256 | cut -d' ' -f1)
if [[ "$(cat "$cel/Contents/Resources/odcisk" 2>/dev/null)" == $odcisk ]]; then echo "Bez zmian: ${cel:A}"; exit 0; fi
if pgrep -qf "^${cel:A}/Contents/MacOS/"; then echo "Owlhands.app działa. Zamknij ją i zbuduj jeszcze raz."; exit 1; fi
tmp=$(mktemp -d); trap 'rm -rf $tmp' EXIT
app="$tmp/Owlhands.app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
cp Info.plist "$app/Contents/"
cp -R *.lproj "$app/Contents/Resources/"   # opisy zgód w języku Maca: pyta o nie system, a nie Owlhands
plutil -replace SowaFolder -string "$folder" "$app/Contents/Info.plist"
[[ -n "$SOWA_ID" ]] && plutil -replace CFBundleIdentifier -string "$SOWA_ID" "$app/Contents/Info.plist"
swiftc -O main.swift jezyk.swift slowa.swift -o "$app/Contents/MacOS/Owlhands"
swiftc -O ikona.swift -o $tmp/ikona
$tmp/ikona $tmp/Sowa.iconset
iconutil -c icns $tmp/Sowa.iconset -o "$app/Contents/Resources/Owlhands.icns"
print $odcisk > "$app/Contents/Resources/odcisk"
codesign --force --sign - "$app"
rm -rf "$cel"
mkdir -p "${cel:h}"
mv "$app" "$cel"
echo "Gotowe: ${cel:A}"
