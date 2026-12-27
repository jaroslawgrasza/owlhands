#!/bin/zsh
# Wszystkie testy: ./testy.sh [ile naraz]. Każdy idzie w osobnym procesie i na własnej, pustej pamięci. Wyniki zostają w folderze wyniki.
setopt null_glob
cd ${0:A:h}; wynik=$PWD/wyniki; mkdir -p $wynik; rm -f $wynik/*
cd kod
print -l testy/t_*.py | PYTHONDONTWRITEBYTECODE=1 xargs -P ${1:-4} -I{} zsh -c '
  n=${1:t:r}; perl -e "alarm 420; exec @ARGV or exit 127" .venv/bin/python -u $1 > $2/$n.txt 2>&1; echo $? > $2/$n.kod' _ {} $wynik
zle=()
for f in $wynik/*.kod; do
  [[ $(<$f) == 0 ]] && ! grep -q '^FAIL' ${f:r}.txt && grep -qiE '^PASS|dobrze|zgadza|błędy: brak' ${f:r}.txt || zle+=(${f:t:r})
done
pliki=($wynik/*.kod)
print "plików ${#pliki}, z błędem ${#zle}: $zle"
(( ${#zle} == 0 ))
