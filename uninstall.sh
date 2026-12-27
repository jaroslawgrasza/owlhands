#!/bin/zsh
# Usuwa Owlhands z tego Maca: obie aplikacje, zgody systemowe i klucz z pęku kluczy.
# Pamięć (czego się nauczyła, co robiła) zostaje, chyba że podasz --z-pamiecia. Tego folderu skrypt nie usuwa.
programy="$HOME/Applications"; pamiec="$HOME/Library/Application Support/Sowa"
[[ "$(defaults read -g AppleLanguages 2>/dev/null | sed -n 2p)" == *pl* ]] && polski=1 || polski=0
mow() { (( polski )) && print -r -- "$1" || print -r -- "$2"; }

for a in Owlhands "Ikona Owlhands"; do
  wzor="^$programy/$a.app/Contents/MacOS/"
  pkill -TERM -f "$wzor" && for i in {1..75}; do pgrep -qf "$wzor" || break; sleep 0.2; done
  rm -rf "$programy/$a.app"
done
tccutil reset All local.sowa >/dev/null 2>&1
security delete-generic-password -s owlhands-soniox >/dev/null 2>&1

if [[ "$1" == --z-pamiecia ]]; then
  rm -rf "$pamiec"
  mow "Owlhands usunięta razem z pamięcią. Został ten folder: ${0:A:h}" "Owlhands is gone, along with its memory. This folder is left: ${0:A:h}"
else
  mow "Owlhands usunięta. Została jej pamięć ($pamiec) i ten folder (${0:A:h})." "Owlhands is gone. Its memory ($pamiec) and this folder (${0:A:h}) are left."
fi
