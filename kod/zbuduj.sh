#!/bin/zsh
# Kompiluje pomocników w Swifcie, na tym Macu i dla niego. Buduje tylko te, których źródła są nowsze od programu.
set -e
cd "${0:A:h}"
buduj() { # program, plik z Info.plist albo „-”, źródła…
  local cel=$1 opis=$2; shift 2
  [[ -x $cel && -z $(find $@ -newer $cel -print -quit) ]] && return
  local reszta=(); [[ $opis != - ]] && reszta=(-Xlinker -sectcreate -Xlinker __TEXT -Xlinker __info_plist -Xlinker $opis)
  swiftc -O -suppress-warnings $@ -o $cel.nowy $reszta && mv -f $cel.nowy $cel && echo "  $cel"
}
wyspa() { # Swift wykonuje kod z wierzchu tylko w pliku main.swift, a w notchu jest nim wyspa.swift
  [[ -x wyspa && -z $(find wyspa.swift notch/*.swift -newer wyspa -print -quit) ]] && return
  local gdzie=$(mktemp -d); ln -s $PWD/wyspa.swift $gdzie/main.swift
  swiftc -O -suppress-warnings $gdzie/main.swift notch/*.swift -o wyspa.nowa && mv -f wyspa.nowa wyspa && echo "  wyspa"
  local kod=$?; rm -rf $gdzie; return $kod
}
prace=()
wyspa & prace+=$!
buduj patrzy patrzenie/Info.plist patrzenie/*.swift & prace+=$!
buduj rozmawia glos/Info.plist glos/*.swift & prace+=$!
pilnuje() { [[ -x pilnuje && -z $(find pilnowanie/main.swift notch/jezyk.swift -newer pilnuje -print -quit) && -f pilnowanie/zbudowane ]] || { pilnowanie/zbuduj.sh && echo "  pilnuje"; }; }
pilnuje & prace+=$!
buduj zerka - zerkanie/main.swift & prace+=$!
zle=0; for p in $prace; do wait $p || zle=1; done
exit $zle
