"""Pilnowanie rzeczy na obrazie (refleks_wzrok.py): ruch, zmiana wyglądu, sobowtóry, prędkość. Same obrazki, bez piaskownicy."""
import sys
import time
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import refleks_wzrok as wz  # noqa: E402

BLEDY = []
CALY = (0, 0, 1200, 800)


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:900]}"))
    if not warunek:
        BLEDY.append(opis)


def tlo(ziarno=0):
    los = np.random.default_rng(ziarno)
    o = cv2.resize(los.integers(90, 200, (20, 30, 3), dtype=np.uint8), (1200, 800), interpolation=cv2.INTER_CUBIC)
    return o


def przycisk(o, x, y, napis="Zapisz", barwa=(30, 110, 220), litery=(255, 255, 255)):
    cv2.rectangle(o, (x, y), (x + 120, y + 36), barwa, -1)
    cv2.putText(o, napis, (x + 12, y + 25), cv2.FONT_HERSHEY_SIMPLEX, .7, litery, 2, cv2.LINE_AA)
    return o


def ludzik(o, x, y, noga=0):
    cv2.circle(o, (x + 20, y + 10), 10, (235, 190, 160), -1)
    cv2.rectangle(o, (x + 10, y + 20), (x + 30, y + 45), (200, 40, 50), -1)
    cv2.line(o, (x + 15, y + 45), (x + 15 - noga, y + 64), (40, 40, 90), 5)
    cv2.line(o, (x + 25, y + 45), (x + 25 + noga, y + 64), (40, 40, 90), 5)
    return o


s = wz.Szukana()
sprawdz(s.znajdz(tlo(), CALY, False) == [], "nieznanej rzeczy nie ma")
s.naucz(przycisk(tlo(), 300, 200), [[300, 200, 421, 237, "Zapisz"]], CALY, False)
r = s.znajdz(przycisk(tlo(), 640, 500), CALY, False)
sprawdz(r and abs(r[0][0] - 640) <= 1 and abs(r[0][1] - 500) <= 1 and r[0][2] - r[0][0] == 121 and r[0][5] == "Zapisz", "przesunięty przycisk znajduje w całym obrazie", r)
sprawdz(s.znajdz(tlo(), CALY, False) == [], "gdy zniknął, nie wskazuje byle czego")

# ruch klatka po klatce i zmiana wyglądu w ruchu
s, x = wz.Szukana(), 100
s.naucz(ludzik(tlo(1), 100, 400), [[100, 398, 142, 468, "ludzik"]], CALY, False)
zle, czasy = 0, []
for i in range(160):
    x = 100 + i * 6
    o = ludzik(tlo(1), x, 400 - int(120 * abs(np.sin(i / 9))), noga=int(9 * np.sin(i / 3)))
    t = time.perf_counter()
    r = s.znajdz(o, CALY, False)
    czasy.append(time.perf_counter() - t)
    zle += not r or abs(r[0][0] - x) > 6
sprawdz(zle <= 4, "biegnącego i skaczącego ludzika śledzi klatka po klatce", zle)
sprawdz(all(s.znajdz(tlo(1), CALY, False) == [] for _ in range(3)), "a gdy ludzik zniknie, nie śledzi samego tła")
sprawdz(np.median(czasy) < .003, "śledzenie jednej rzeczy trwa poniżej 3 ms", np.median(czasy) * 1000)
sprawdz(len(s.wzorce) <= wz.WZORCOW, "wyglądów jednej rzeczy nie przybywa bez końca", len(s.wzorce))
t = time.perf_counter()
for _ in range(5):
    s.ostatnia, s.zgubiona = None, 0
    s.znajdz(o, CALY, False)
sprawdz((time.perf_counter() - t) / 5 < .04, "szukanie w całym obrazie trwa kilkanaście milisekund", (time.perf_counter() - t) / 5 * 1000)

# sobowtóry: „Zapisz” przy jodze i przy pilatesie wyglądają tak samo
s = wz.Szukana()
s.naucz(przycisk(przycisk(tlo(), 900, 200), 900, 500), [[900, 200, 1021, 237, "Zapisz"]], CALY, False)
r = s.znajdz(przycisk(przycisk(tlo(), 900, 210), 900, 500), CALY, False)
sprawdz(s.mylaca and r and r[0][1] == 210, "z dwóch takich samych przycisków pilnuje tego wskazanego", (s.mylaca, r))
sprawdz(s.znajdz(przycisk(tlo(), 900, 500), CALY, False) == [], "a gdy wskazany zniknie, nie bierze drugiego, tylko pyta")
s = wz.Szukana()
s.naucz(przycisk(tlo(), 300, 200), [[300, 200, 421, 237]], CALY, False)
s.zapomnij_miejsce()
sprawdz(s.znajdz(przycisk(tlo(), 300, 200), CALY, False) == [], "po wczytaniu strony od nowa każda rzecz jest rozpoznawana od nowa")
s.naucz(przycisk(tlo(), 300, 200), [[300, 200, 421, 237]], CALY, False)
sprawdz(s.znajdz(przycisk(tlo(), 300, 200, barwa=(240, 240, 240), litery=(10, 10, 10)), CALY, False) == [], "po zmianie wyglądu na zupełnie inny nie zgaduje: wraca pytanie, gdzie to jest")

# wiele rzeczy naraz
o = tlo(2)
s, o4 = wz.Szukana(), tlo()
for y in (120, 170, 220, 270):
    przycisk(o4, 400, y)
s.naucz(o4, [[400, 220, 521, 257, "Zapisz"]], CALY, False)
r = [s.znajdz(o4, CALY, False) for _ in range(3)]
sprawdz(all(q and abs(q[0][1] - 220) <= 1 for q in r), "z czterech jeden pod drugim trzyma się trzeciego, a nie pierwszego z góry", r[-1])
o4 = tlo()
for y in (108, 158, 208, 258):
    przycisk(o4, 400, y)
r = s.znajdz(o4, CALY, False)
sprawdz(r and abs(r[0][1] - 208) <= 1, "także gdy strona przewinęła się o kawałek", r)
for a, b in ((100, 100), (400, 300), (800, 650), (1000, 90)):
    cv2.circle(o, (a, b), 14, (250, 210, 40), -1)
    cv2.circle(o, (a, b), 8, (180, 130, 10), 2)
s = wz.Szukana()
s.naucz(o, [[86, 86, 115, 115, "moneta"], [386, 286, 415, 315, "moneta"]], CALY, True)
r = s.znajdz(o, CALY, True)
sprawdz(sorted((q[0] + q[2]) // 2 for q in r) in ([100, 400, 800, 1000], [99, 399, 799, 999]) and len(s.wzorce) <= 2, "wskazane dwie monety, a znajduje wszystkie cztery, każdą raz", r)
o = np.full((800, 1200, 3), 200, np.uint8)
o[300:340, 500:560] = (180, 40, 40)
s = wz.Szukana()
s.naucz(o, [[500, 300, 560, 340]], CALY, False)
o2 = np.full((800, 1200, 3), 200, np.uint8)
o2[100:140, 900:960] = (180, 40, 40)
r = s.znajdz(o2, CALY, False)
sprawdz(r and r[0][:4] == (900, 100, 960, 140), "gładki klocek poznaje po brzegach", r)
s.naucz(np.full((800, 1200, 3), 9, np.uint8), [[10, 10, 50, 50], [0, 0, 2, 2]], CALY, False)
sprawdz(not s.wzorce and s.znajdz(o, CALY, False) == [], "z jednobarwnego miejsca nie robi wzorca, który pasuje wszędzie")

print("WSZYSTKO OK" if not BLEDY else f"BŁĘDY: {BLEDY}")
sys.exit(bool(BLEDY))
