"""Ślady rzeczy i ich ruch (refleks_slad.py) na sztucznych ramkach: numery, zasłonięcia, odblaski, spadanie, skoki. Bez obrazu i bez sieci."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import refleks_slad as sl  # noqa: E402

BLEDY = []


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:900]}"))
    if not warunek:
        BLEDY.append(opis)


def r(*ramki): return np.array(ramki, float).reshape(-1, 5)
def auto(x, y, w=.95, szer=60, wys=30): return (x, y, x + szer, y + wys, w)


los = np.random.default_rng(1)
# dwa auta obok siebie w tę samą stronę, a trzecie z naprzeciwka
s, numery = sl.Slady(), []
for i in range(90):
    t = i / 30
    numery.append({z.nr for z in s.krok(t, r(auto(10 + 200 * t, 100), auto(35 + 190 * t, 118), auto(700 - 220 * t, 110)))})
sprawdz(set.union(*numery) == {1, 2, 3} and all(n == {1, 2, 3} for n in numery[2:]), "auta obok siebie i mijające się mają trzy numery od początku do końca", set.union(*numery))

s, byly = sl.Slady(), set()
for i in range(90):
    t = i / 30
    byly |= {z.nr for z in s.krok(t, r(*([] if 30 <= i < 45 else [auto(10 + 200 * t, 100)])))}
sprawdz(byly == {1}, "auto zasłonięte na pół sekundy wraca z tym samym numerem", byly)

s, byly = sl.Slady(), set()
for i in range(60):
    byly |= {z.nr for z in s.krok(i / 30, r(auto(100 + 60 * (i % 7), 200, .4)))}
sprawdz(not byly, "niepewny odblask, który skacze, nie dostaje numeru", byly)
s, byly = sl.Slady(), set()
for i in range(20):
    byly |= {z.nr for z in s.krok(i / 30, r(auto(100, 200)) if i == 5 else r())}
sprawdz(not byly, "rzecz widziana raz to jeszcze nie rzecz", byly)
sprawdz(len(sl.bez_powtorek(r(auto(0, 0, .9), auto(2, 1, .7), auto(100, 0, .8)))) == 2, "to samo nazwane dwa razy liczy się raz")

# ruch: auto jedzie równo, a ramka drży
s, bledy = sl.Slady(), []
for i in range(120):
    t = i / 30
    z = s.krok(t, r(auto(10 + 200 * t + los.normal(0, .8), 100 + los.normal(0, .8))))
    if i > 30:
        bledy.append(abs(z[0].v[0] - 200))
sprawdz(np.mean(bledy) < 6 and s.wspolny.a == (0.0, 0.0), "równa jazda: prędkość bez drżenia i bez zmyślonego przyspieszenia", (np.mean(bledy), s.wspolny.a))


# ruch: spada i co chwilę podskakuje, jak ptak w grze
def ptak(ile, g=1500, skok=-390, szum=.4, dt=1 / 60):
    y, v, w = 300.0, 0.0, []
    for i in range(ile):
        w.append(y)
        v = skok if y > 340 else v + g * dt
        y += v * dt
    return np.array(w), np.array(w) + los.normal(0, szum, ile)


prawda, widac = ptak(900)
s, blad, przeskok = sl.Slady(), [], 3
for i, y in enumerate(widac[:-przeskok]):
    z = s.krok(i / 60, r(auto(150, y - 12, szer=34, wys=24)))
    skoczy = (np.diff(prawda[max(0, i - 1):i + przeskok + 1], 2) < -3).any()       # skoku, który dopiero będzie, nikt nie przewidzi
    if i > 200 and z and not skoczy:
        blad.append(z[0].ruch.za((i + przeskok) / 60)[1] - prawda[i + przeskok])
sprawdz(abs(s.wspolny.a[1] - 1500) < 90 and s.wspolny.a[0] == 0, "sam odkrywa, że coś ciągnie w dół, i jak mocno", s.wspolny.a)
sprawdz(np.sqrt(np.mean(np.square(blad))) < 2.0 and np.percentile(np.abs(blad), 95) < 4, "położenie za 50 ms zna co do 2 pikseli, także zaraz po skoku", (np.sqrt(np.mean(np.square(blad))), np.percentile(np.abs(blad), 95)))
s2 = sl.Slady()
s2.wspolny = s.wspolny
for i in range(4):
    z = s2.krok(i / 60, r(auto(150, 100, szer=34, wys=24)))
sprawdz(z[0].ruch.a == s.wspolny.a, "nowa rzecz tego samego rodzaju od razu spada tak samo")

# nieregularne klatki: raz 60, raz 20 na sekundę
s, t, w = sl.Slady(), 0.0, []
for i in range(100):
    t += 1 / 60 if i % 3 else 1 / 20
    z = s.krok(t, r(auto(10 + 300 * t, 100)))
    w.append(z[0].v[0] if z else 300)
sprawdz(max(abs(v - 300) for v in w[3:]) < 1, "prędkość nie zależy od tego, jak często sieć patrzy", (min(w[3:]), max(w[3:])))
s = sl.Slady()
for i in range(30):
    z = s.krok(5.0, r(auto(10, 100)))
sprawdz(np.isfinite(z[0].x).all(), "dwie klatki z tą samą godziną niczego nie psują", z[0].x)

print("\nBŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))
