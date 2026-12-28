# Język instalatora: ten sam wybór co w jezyk.py i aplikacja/jezyk.swift (pilnuje tego testy/t_jezyk_start.py). Wczytują go install.sh i uninstall.sh.
# Wybrany w notchu, a gdy go nie ma: kto już używa Owlhands, zostaje przy polskim, a nowa instalacja bierze pierwszy znany język z ustawień Maca.
jezyk_folder="$HOME/Library/Application Support/Sowa"
[[ -n "$SOWA_PAMIEC_PLIK" ]] && jezyk_folder="${SOWA_PAMIEC_PLIK:h}"
wybierz_jezyk() {
  local j="$(tr -d '[:space:]' 2>/dev/null < "$jezyk_folder/jezyk")"
  [[ "$j" == (pl|en|es) ]] && { print $j; return; }
  [[ -e "$jezyk_folder/pamiec.db" ]] && { print pl; return; }
  for j in ${=OWLHANDS_JEZYKI_MACA:-$(defaults read -g AppleLanguages 2>/dev/null | tr -cs 'A-Za-z0-9-' ' ')}; do
    j=${(L)j%%-*}
    [[ "$j" == (pl|en|es) ]] && { print $j; return; }
  done
  print en
}
zapisz_jezyk() { mkdir -p "$jezyk_folder"; print $1 > "$jezyk_folder/jezyk"; }
jezyk=$(wybierz_jezyk 2>/dev/null)
mow() { case $jezyk in pl) print -r -- "$1";; es) print -r -- "$3";; *) print -r -- "$2";; esac; }   # po polsku, po angielsku, po hiszpańsku
