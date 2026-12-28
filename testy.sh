#!/bin/zsh
# Wszystkie testy: ./testy.sh [ile naraz]. Każdy idzie w osobnym procesie i na własnej, pustej pamięci. Wyniki zostają w folderze wyniki.
# Wiele z nich mierzy czas, więc ten, który padł w tłoku, idzie jeszcze raz albo dwa, sam. POMIN="t_a t_b" opuszcza wymienione.
setopt null_glob
cd ${0:A:h}; export wynik=$PWD/wyniki PYTHONDONTWRITEBYTECODE=1; mkdir -p $wynik; rm -f $wynik/*
cd kod
jeden() { perl -e 'alarm 420; exec @ARGV or exit 127' .venv/bin/python -u testy/$1.py > $wynik/$1.txt 2>&1; echo $? > $wynik/$1.kod; }
dobry() { [[ $(<$wynik/$1.kod) == 0 ]] && ! grep -aq '^FAIL' $wynik/$1.txt && grep -aqE '^PASS|^ +ok |^POMINIĘTE|[Dd]obrze|DOBRZE|zgadza|brak$' $wynik/$1.txt; }
lista=(testy/t_*.py(:t:r)); pomin=(${=POMIN}); lista=(${lista:|pomin})
print -l $lista | xargs -P ${1:-4} -n 1 zsh -c "$(functions jeden); jeden \$1" _
zle=()
for n in $lista; do dobry $n || { jeden $n; dobry $n || jeden $n; dobry $n || zle+=($n); }; done
print "plików ${#lista}, z błędem ${#zle}: $zle"
for n in $zle; do print "\n== $n, kod $(<$wynik/$n.kod)"; grep -a '^FAIL' $wynik/$n.txt | cut -c1-400 | head -20; tail -12 $wynik/$n.txt | cut -c1-300; done
(( ${#zle} == 0 ))
