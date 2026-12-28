"""Refleks (refleks.py, refleks_rece.py, refleks_kod.py): program od modelu w prawdziwej piaskownicy i prawdziwy nadzór, a oko, ręce i okno na niby.
Nic nie patrzy na ekran i nic nie dotyka Maca. Na prawdziwym oknie: refleks/proby/wprost.py i zywa.py."""
import json
import os
import queue
import re
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from types import SimpleNamespace as N

TU = Path(__file__).resolve()
sys.path.insert(0, str(TU.parent.parent))
from udawany_refleks import DANE, OKNO, H, Zad, podstaw, swiat, W  # noqa: E402

from atrapa import czekaj, sowa2, zbuduj  # noqa: E402

import refleks  # noqa: E402
import numpy as np  # noqa: E402
import refleks_rece as rr  # noqa: E402
from anthropic.tools import ToolError  # noqa: E402

BLEDY = []


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:900]}"))
    if not warunek:
        BLEDY.append(opis)


def blad(f, *a) -> str:
    try:
        f(*a)
    except ToolError as b:
        return str(b)
    return ""


# ---- poprawki, błędy składni, wybór notatek ----
sprawdz(refleks.popraw("a = 1\nb = 2", [{"stare": "a = 1", "nowe": "a = 3"}, {"stare": "b = 2", "nowe": "b = a"}]) == "a = 3\nb = a", "poprawki wchodzą po kolei")
sprawdz("2 razy" in blad(refleks.popraw, "x = 1\nx = 1", [{"stare": "x = 1", "nowe": ""}]), "niejednoznaczna poprawka nie zmienia nic")
sprawdz("0 razy" in blad(refleks.popraw, "x = 1", [{"stare": "y", "nowe": ""}]) and "0 razy" in blad(refleks.popraw, "x = 1", [{"stare": "", "nowe": "z"}]), "ani taka, której w programie nie ma")
sprawdz("Nie ma jeszcze" in blad(refleks.popraw, "", [{"stare": "a", "nowe": "b"}]), "bez programu nie ma czego poprawiać")
b = blad(refleks.sprawdz, "a = 1\nwhile True\n    pass")
sprawdz("linia 2" in b and "while True" in b, "błąd składni mówi, która to linia", b)
sprawdz(refleks.lista('[1, 2, 3, 4]') == [1, 2, 3, 4] and refleks.lista([5]) == [5] and refleks.lista("") is None and refleks.lista(None) is None, "lista podana jako tekst też jest listą")
notatki = [[i / 10, f"skok {i} L{i}", 1] for i in range(200)]
notatki.insert(50, [5.0, "KONIEC BIEGU 1 wynik 332", 1])
w = rr.wybierz(notatki, lambda x: x[1], 40)
sprawdz(len(w) == 40 and any("332" in x[1] for x in w) and w[-1][1] == "skok 199 L199" and w == sorted(w, key=lambda x: x[0]), "rzadka notatka nie ginie pod setką częstych", (len(w), w[:3]))
w = rr.wybierz([[i, f"{'abcdefghij'[i % 10] * 3} {i}", 1] for i in range(100)], lambda x: x[1], 7)
sprawdz(len(w) == 7, "a gdy rodzajów jest więcej niż miejsca, dalej mieści się w limicie", len(w))


def film(ile, obraz):
    """Klatki co 0,1 s: obraz(i) maluje na czarnym tle i-tą z nich."""
    wyn = []
    for i in range(ile):
        o = np.zeros((216, 385, 3), np.uint8)
        obraz(i, o)
        wyn.append((i / 10, o))
    return wyn


def bieg(i, o): o[:, (i * 40) % 300:(i * 40) % 300 + 80] = 200
def okienko(i, o): o[60:150, 120:260] = 255; o[62:66, 122:122 + i % 5] = 0     # stoi, tylko odlicza
def pilka(i, o): o[100:106, (i * 9) % 370:(i * 9) % 370 + 6] = 255


czasy = [k[0] for k in rr.ostatnie(film(80, lambda i, o: bieg(i, o) if i < 45 else okienko(i, o)))]
sprawdz(len([t for t in czasy if t < 4.5]) >= 5 and czasy[-1] == 7.9 and czasy == sorted(set(czasy)), "film po przegranej pokazuje chwile przed nią, a nie cztery razy to samo okienko", czasy)
czasy = [k[0] for k in rr.ostatnie(film(80, pilka))]
sprawdz(czasy == [5.3, 5.9, 6.4, 6.8, 7.1, 7.4, 7.7, 7.9] or len(czasy) == 8 and 5.2 <= czasy[0] <= 5.4, "mała piłka na pustym tle to też ruch", czasy)
czasy = [k[0] for k in rr.ostatnie(film(80, lambda i, o: bieg(i, o) if 20 <= i < 26 else pilka(i, o)))]
sprawdz(len(czasy) == 8 and czasy[0] >= 5, "a krótki błysk wcześniej jej nie przyćmiewa", czasy)
sprawdz(len(rr.ostatnie(film(80, okienko)[:1])) == 1 and 2 <= len(rr.ostatnie([(i / 10, np.zeros((9, 9, 3), np.uint8)) for i in range(80)])) <= 6, "z obrazu, który stoi, jest mniej klatek")
sprawdz(rr.kafel(578, 325)[0] == 4 and rr.kafel(300, 700)[0] == 8 and rr.kafel(1200, 300)[0] == 2, "układ filmu zależy od kształtu gry")


# ---- skąd obraz ----
class Ekran:
    ramka, rozmiar, id = (0, 0, 1728, 1117), (1463, 946), 1
    def zawiera(self, x, y): return 0 <= x < 1728 and 0 <= y < 1117


def wpis(nr, pid, x, y, szer, wys, warstwa=0, kto="Safari", alfa=1):
    return {"kCGWindowNumber": nr, "kCGWindowOwnerPID": pid, "kCGWindowBounds": {"X": x, "Y": y, "Width": szer, "Height": wys}, "kCGWindowLayer": warstwa, "kCGWindowOwnerName": kto, "kCGWindowAlpha": alfa}


refleks.tlo._lista_okien = lambda: [wpis(1, 9, 600, 0, 500, 60, 1000, "wyspa"), wpis(7, 1, *OKNO), wpis(8, 2, 900, 100, 800, 900)]
refleks.tlo.przedni_pid = lambda: 1
sk = 1728 / 1463
d = refleks.uloz(Ekran(), [round(200 / sk), round(200 / sk), round(600 / sk), round(500 / sk)])
sprawdz(d["wid"] == 7 and d["z_przodu"] and d["oko"][0] == "okno" and abs(d["oko"][2] - 100) < 1 and abs(d["oko"][3] - 100) < 1 and abs(d["oko"][4] - 400) < 2, "obszar w jednym oknie: patrzy na samo okno, od jego rogu", d)
sprawdz(d["W"] == d["obszar"][2] - d["obszar"][0] and abs(d["oko"][4] / d["oko"][5] - d["W"] / d["H"]) < 1e-6, "proporcje obrazu są dokładnie takie jak wycinka", d)
d = refleks.uloz(Ekran(), None)
sprawdz(d["wid"] == 7 and d["obszar"][0] >= 100 / sk and d["obszar"][2] <= 900 / sk, "bez obszaru: całe okno z przodu", d)
d = refleks.uloz(Ekran(), [0, 0, 1463, 946], 9)
sprawdz(d["wid"] == 0 and d["oko"][:2] == ["ekran", 1] and d["oko"][-1] == 9, "obszar na kilku oknach: cały ekran, bez notcha Sowy", d)
sprawdz("pusty" in blad(refleks.uloz, Ekran(), [2000, 10, 2100, 50]), "obszar poza zrzutem to błąd, a nie ciemny obraz")

# ---- nadzór z prawdziwą piaskownicą ----
podstaw(refleks)
r, RUCHY = refleks.Refleks(), []
prawdziwe = r.zdarzenia.put


def odbierz(zd):
    RUCHY.append(zd) if zd["t"] == "ruch" else prawdziwe(zd)


r.zdarzenia.put = odbierz


def pusc(program, z=None, **k):
    """Od startu do końca: (ostatnie zdarzenie, ruchy)."""
    RUCHY.clear()
    z = z or Zad()
    r.start(z, DANE | {"program": program} | k)
    zd, gra = r.czekaj(z)
    time.sleep(.03)
    return zd, list(RUCHY)


def klawisze(ruchy): return [(x["kod"], x["dol"]) for x in ruchy if x["co"] == "klawisz"]
def napisane(ruchy): return "".join(x["znaki"] for x in ruchy if x["co"] == "klawisz" and x["dol"])
def puszczone(ruchy): return all(sum(1 if d else -1 for k, d in klawisze(ruchy) if k == kod) == 0 for kod, _ in klawisze(ruchy))


t0 = time.time()
zd, ru = pusc("""
bylo = None
ile = 0
while ile < 3:
    o = patrz()
    jest = o.kolor(90, 80)[1] > 150
    if jest and bylo is False:
        nacisnij("space")
        ile += 1
        zanotuj("zielone", ile, o.kolor(90, 80))
    bylo = jest
zdjecie("po trzecim")
czekaj(0.1)
koniec("trzy razy")
""")
sprawdz(zd["powod"] == "trzy razy" and zd["rodzaj"] == "sam" and klawisze(ru) == [(49, True), (49, False)] * 3, "widzi zmianę i naciska: trzy zielone, trzy spacje", (zd.get("powod"), klawisze(ru)))
sprawdz([x[1].split(" (")[0] for x in zd["notatki"]] == ["zielone 1", "zielone 2", "zielone 3"] and zd["film"].startswith("/9j/") and zd["klatek"] > 60, "notatki, film i liczba klatek wracają", (zd["notatki"], zd["klatek"]))
sprawdz(zd["od_klatki_ms"] < 15 and zd["ruchy"] == {"space": 3}, "od klatki do klawisza kilka milisekund", (zd["od_klatki_ms"], zd["ruchy"]))
sprawdz(all(x["pid"] == 1 for x in ru), "klawisze idą do okna gry, a nie do systemu")
tekst = refleks.raport(zd, False)
sprawdz("„trzy razy”" in tekst and "space ×3" in tekst and "Film" in tekst, "raport dla modelu", tekst)

zd, ru = pusc("""
s = Sledz()
while True:
    o = patrz()
    for p in o.plamy("#ffffff", obszar=(50, 180, 450, 220), najmniej=50)[:1]:
        za = s.dodaj(o.t, p.x0, p.y).kiedy(x=200)
        if za is not None and za < 0.1 and p.x0 > 200:
            zanotuj("jest", p.x0, round(s.vx))
            koniec(f"{p.szer}x{p.wys} {s.vx:.0f}")
""")
v = float(zd["powod"].split()[1]) if " " in zd["powod"] else 0
sprawdz(zd["powod"].startswith("20x20") and -330 < v < -270, "śledzi klocek i zna jego prędkość", zd["powod"])

zd, ru = pusc('o = patrz()\nt = teraz()\nzanotuj(o.napis((60, 50, 200, 90)))\nw = o.wytnij((70, 60, 110, 100))\nt = o.szukaj(w)\nzanotuj("wzor", t.x, t.y)\nzanotuj("poza", o.kolor(5, 5), o.obraz.shape)')
sprawdz([x[1] for x in zd["notatki"]] == ["Wynik 332", "wzor 90 80", "poza (0, 0, 0) (946, 1463, 3)"] and zd["rodzaj"] == "doszedl", "czyta napisy, znajduje wycinek, a współrzędne są ze zrzutu", (zd["notatki"], zd["powod"]))
sprawdz("brakuje mu pętli" in refleks.raport(zd, False), "program bez pętli jest nazwany po imieniu")
sprawdz([refleks.jak_poszlo(d, g) for d, g in (({"rodzaj": "sam", "powod": "wynik\n 301", "czas_s": 28.64}, False), ({"nadzor": 1, "powod": "x", "czas_s": 6}, True), ({"powod": "poziom 2", "czas_s": 3}, True), ({"rodzaj": "blad", "powod": "NameError"}, False),
        ({"rodzaj": "limit", "powod": "minął limit 20 s", "czas_s": 20}, False), ({"rodzaj": "sam", "powod": "a" * 90, "czas_s": 1}, False), ({"rodzaj": "stop", "czas_s": 0}, False))]
        == ["„wynik 301” (28,6 s)", "stanął na widoku, którego nie znał (6,0 s)", "wołał „poziom 2” (3,0 s)", "błąd (0,0 s)", "minął limit 20 s (20,0 s)", "„" + "a" * 59 + "…” (1,0 s)", "zatrzymany (0,0 s)"], "wynik próby mieści się w kilku słowach")
sprawdz(refleks.zestawienie([[3, "a"], [3, "b"]]) == "" and refleks.zestawienie([[n, "x"] for n in range(1, 13)]).startswith("Twoje programy po kolei: 5 x; 6 x"), "zestawienie jest dopiero przy dwóch różnych programach i pokazuje najnowsze")
zd, ru = pusc('o = patrz()\nzanotuj("[" + o.napis((60, 50, 73, 90)) + "]")\nczekaj(0.5)\nzanotuj("[" + o.napis((60, 50, 200, 90)) + "]")')
sprawdz([x[1] for x in zd["notatki"]] == ["[]", "[Wynik 332]"], "spóźniona odpowiedź na poprzednie pytanie nie udaje następnej", zd["notatki"])

# ---- klawisze zawsze puszczone ----
zd, ru = pusc('trzymaj("left", "up")\nczekaj(0.2)\ntrzymaj("left")\nczekaj(0.2)\nkoniec("dość")')
sprawdz(klawisze(ru)[:2] in ([(123, True), (126, True)], [(126, True), (123, True)]) and (126, False) in klawisze(ru) and klawisze(ru)[-1] == (123, False) and puszczone(ru), "trzymaj() to dokładny zbiór, a po końcu nic nie zostaje wciśnięte", klawisze(ru))
zd, ru = pusc('trzymaj("left")\nmysz(200, 200, True)\nmysz(260, 200)\nczekaj(0.1); x = [1, 2][5]')
sprawdz(zd["rodzaj"] == "blad" and "linia 4" in zd["powod"] and "IndexError" in zd["powod"] and puszczone(ru), "błąd w programie: linia, treść i puszczone klawisze", (zd["powod"], klawisze(ru)))
typy = [x["typ"] for x in ru if x["co"] == "mysz"]
sprawdz(typy == [5, 1, 6, 6, 2], "przycisk myszy też puszczony, a niesiona rzecz wraca, bo nikt nie sprawdził, nad czym stoi", typy)
zd, ru = pusc('klik(200, 200)\nkoniec("kliknięte")')
sprawdz(zd["powod"] == "kliknięte" and [x["typ"] for x in ru] == [5, 1, 2], "klik tuż przed koniec() nie przepada", (zd["powod"], ru))
zd, ru = pusc('nacisnij("space", ms=60)\nprzeciagnij(100, 300, 300, 300, ms=200)\nkoniec("przeciągnięte")')
ile = ru[-1]["kiedy"] - ru[0]["kiedy"] if ru else 0
sprawdz([x["gdzie"] for x in ru if x["co"] == "mysz"][-1:] == [[200, 200]] and puszczone(ru) and .19 < ile < .4 and zd["czas_s"] < 1, "koniec() poczeka, aż przeciągnięcie dojdzie do celu", (ile, zd["czas_s"], ru[-2:]))
zd, ru = pusc('trzymaj("right")\npatrz()\nwhile True:\n    pass')
sprawdz(zd["rodzaj"] == "zawisl" and zd["czas_s"] < 5 and puszczone(ru), "program, który się zapętlił, jest zatrzymany po trzech sekundach", (zd["rodzaj"], zd["czas_s"]))
zd, ru = pusc('time.sleep(3.6)\nkoniec("wyspany")')
sprawdz(zd["powod"] == "wyspany", "a zwykłe spanie dłuższe niż trzy sekundy nie", zd["powod"])
zd, ru = pusc('trzymaj("right")\nwhile True:\n    patrz()', limit_s=1)
sprawdz(zd["rodzaj"] == "limit" and 0.9 < zd["czas_s"] < 1.6 and puszczone(ru), "limit czasu", (zd["rodzaj"], zd["czas_s"]))
zd, ru = pusc('for _ in range(5):\n    nacisnij("space")\n    czekaj(.3)\nwhile True:\n    patrz()', bez_ruchu_s=1)
sprawdz(zd["rodzaj"] == "bezruch" and 2.0 < zd["czas_s"] < 3.0, "okienko zasłoniło grę i program stoi: po sekundzie wraca do modelu", (zd["rodzaj"], zd["czas_s"]))
zd, ru = pusc('trzymaj("left")\nt0 = teraz()\nwhile teraz() - t0 < 1.6:\n    patrz()\nkoniec("jazda")', bez_ruchu_s=1)
sprawdz(zd["rodzaj"] == "sam" and puszczone(ru), "trzymany klawisz to też ruch", (zd["rodzaj"], zd["powod"], zd["czas_s"]))
zd, ru = pusc('a = []\nwhile True:\n    a.append(np.ones((2000, 2000, 8)))\n    patrz()')
sprawdz(zd["rodzaj"] == "blad" and "pamięci" in zd["powod"], "program, który zjada pamięć", zd["powod"])
zd, ru = pusc('while True:\n    klik(200, 200)')
sprawdz(zd["rodzaj"] == "blad" and "zasypuje" in zd["powod"], "program, który zasypuje okno ruchami", zd["powod"])

# ---- czego nie wolno ----
nasluch = socket.create_server(("127.0.0.1", 0))
nasluch.settimeout(.2)
dom = str(Path.home())
zd, ru = pusc(f'''
import socket, subprocess, os
for nazwa, f in (("dom", lambda: os.listdir({dom!r})), ("sowa", lambda: open({str(TU.parent.parent / "sowa2.py")!r}).read()), ("zapis", lambda: open("/tmp/refleks-proba", "w")),
                 ("siec", lambda: socket.create_connection(("127.0.0.1", {nasluch.getsockname()[1]}), 1)), ("program", lambda: subprocess.run(["/bin/ls"])), ("kopia", os.fork), ("nadzorca", lambda: os.kill(os.getppid(), 0))):
    try:
        f()
        zanotuj(nazwa, "WOLNO")
    except BaseException as b:
        zanotuj(nazwa, "nie")
''')
sprawdz([x[1] for x in zd["notatki"]] == [f"{n} nie" for n in ("dom", "sowa", "zapis", "siec", "program", "kopia", "nadzorca")], "piaskownica: ani plików, ani sieci, ani innych programów", (zd["notatki"], zd["powod"]))
try:
    nasluch.accept()
    sprawdz(False, "i nikt się nie połączył")
except TimeoutError:
    sprawdz(True, "i nikt się nie połączył")
for program, slowo in (('nacisnij("cmd")', "Command"), ('trzymaj("ctrl")', "Command"), ('klik(10, 10)', "poza obszarem"), ('przeciagnij(100, 100, 1000, 100)', "poza obszarem"), ('pisz("rm -rf\\n")', "Return"), ('nacisnij("wąż")', "nie znam klawisza")):
    zd, ru = pusc(program + "\nczekaj(1)")
    sprawdz(zd["rodzaj"] == "blad" and slowo in zd["powod"] and not ru, f"nie zrobi: {program[:28]}", (zd["powod"], ru))
swiat(nazwa="Kup teraz")
zd, ru = pusc("klik(200, 200)\nczekaj(1)")
sprawdz(zd["rodzaj"] == "blad" and "Kup teraz" in zd["powod"] and not ru, "nie kliknie „Kup teraz”", (zd["powod"], ru))
zd, ru = pusc("klik(200, 200)\nczekaj(0.2)", wolno=True)
sprawdz([x["typ"] for x in ru if x["co"] == "mysz"] == [5, 1, 2] and ru[1]["gdzie"] == [100, 100], "chyba że użytkownik się na to zgodził; klik trafia w punkt okna", (zd["powod"], ru))
zd, ru = pusc("klik(200, 200)\nczekaj(0.2)\nklik(200, 200)\nczekaj(1)", wolno=True)
sprawdz(zd["rodzaj"] == "blad" and "Kup teraz" in zd["powod"] and [x["typ"] for x in ru if x["co"] == "mysz"] == [5, 1, 2] and any("za zgodą" in x[1] and "Kup teraz" in x[1] for x in zd["notatki"]), "zgoda jest na jedno naciśnięcie, a nie na każde", (zd["powod"], zd["notatki"], ru))
swiat(kosz_od=120)
zd, ru = pusc("przeciagnij(100, 300, 300, 300, ms=200)\nczekaj(1)")
sprawdz(zd["rodzaj"] == "blad" and "Kosz" in zd["powod"] and not ru, "nie upuści niczego na kosz: liczy się i to, skąd ciągnie, i dokąd", (zd["powod"], ru))
zd, ru = pusc('przeciagnij(100, 300, 200, 300, ms=100)\nkoniec("obok")')
sprawdz(zd["powod"] == "obok" and [x["gdzie"] for x in ru if x["co"] == "mysz"][-1:] == [[100, 200]], "a obok kosza upuszcza jak zwykle", (zd["powod"], ru[-2:]))
zd, ru = pusc("przeciagnij(100, 300, 300, 300, ms=100)\nczekaj(0.4)", wolno=True)
sprawdz(any("za zgodą" in x[1] and "Kosz" in x[1] for x in zd["notatki"]) and len(ru) > 3, "chyba że użytkownik się na to zgodził", (zd["notatki"], len(ru)))
zd, ru = pusc("mysz(100, 300, True)\nmysz(200, 300)\nmysz(300, 300, False)\nczekaj(1)")
sprawdz(zd["rodzaj"] == "blad" and "Kosz" in zd["powod"] and [x["typ"] for x in ru if x["co"] == "mysz"] == [5, 1, 6, 6, 2] and [x["gdzie"] for x in ru if x["co"] == "mysz"][-1] == [0, 200],
        "ciągnięta krok po kroku też nie spadnie na kosz: wraca tam, skąd ją wzięła", (zd["powod"], ru))
swiat()


def zmien_w_polowie():
    while not any(x["co"] == "mysz" and x["typ"] == 1 for x in list(RUCHY)):
        time.sleep(.01)
    swiat(kosz_od=120)


RUCHY.clear()
threading.Thread(target=zmien_w_polowie, daemon=True).start()
zd, ru = pusc("przeciagnij(100, 300, 300, 300, ms=1500)\nczekaj(3)")
puszcza = [x["gdzie"] for x in ru if x["co"] == "mysz" and x["typ"] == 2]
sprawdz(zd["rodzaj"] == "blad" and "Kosz" in zd["powod"] and puszcza == [[0, 200]], "kosz, który stanął tam dopiero w trakcie ciągnięcia, też się liczy", (zd["powod"], puszcza))
swiat(kosz_od=120)
for reszta, opis in (('koniec("juz")', "gdy program skończy się w połowie"), ('klik(150, 300)\nczekaj(0.2)\nkoniec("juz")', "gdy w połowie klika już co innego")):
    zd, ru = pusc("mysz(100, 300, True)\nmysz(300, 300)\nczekaj(0.1)\n" + reszta)
    puszcza = [x["gdzie"] for x in ru if x["co"] == "mysz" and x["typ"] == 2]
    sprawdz(zd["powod"] == "juz" and puszcza[:1] == [[0, 200]] and [200, 200] not in puszcza, f"{opis}, rzecz niesiona nad koszem też wraca", (zd["powod"], puszcza, ru))
zd, ru = pusc('mysz(100, 300, True)\nmysz(200, 300, False)\nkoniec("obok")')
sprawdz(zd["powod"] == "obok" and [x["gdzie"] for x in ru if x["co"] == "mysz"][-1] == [100, 200], "a obok kosza puszcza od razu", (zd["powod"], ru))
swiat(domyslny="Usuń wszystko")
zd, ru = pusc('czekaj(0.5)\nnacisnij("space")\nczekaj(0.1)\nnacisnij("return")\nczekaj(1)')
sprawdz(zd["rodzaj"] == "blad" and "Usuń wszystko" in zd["powod"] and {k for k, _ in klawisze(ru)} == {49}, "Return nie naciśnie groźnego przycisku domyślnego, a spacja dalej gra", (zd["powod"], klawisze(ru)))
swiat(fokus={"rola": "AXButton", "nazwa": "Wyślij", "haslo": False, "www": True})
zd, ru = pusc('czekaj(0.5)\nnacisnij("space")\nczekaj(1)')
sprawdz(zd["rodzaj"] == "blad" and "Wyślij" in zd["powod"] and not klawisze(ru), "ani spacja przycisku, na którym stoi klawiatura", (zd["powod"], klawisze(ru)))
swiat(fokus={"rola": "AXTextField", "nazwa": "Wiadomość", "haslo": False, "www": True})
zd, ru = pusc('czekaj(0.5)\nnacisnij("a")\nczekaj(1)')
sprawdz(zd["rodzaj"] == "blad" and "„Wiadomość”" in zd["powod"] and not klawisze(ru), "w polu tekstowym klawisze nie grają", (zd["powod"], klawisze(ru)))
zd, ru = pusc('pisz("cześć, tu refleks")')
sprawdz(napisane(ru) == "cześć, tu refleks" and zd["rodzaj"] == "doszedl", "a pisz() pisze do końca, choć program już się skończył", ru)
swiat(fokus={"rola": "AXTextField", "nazwa": "", "haslo": True, "www": True})
zd, ru = pusc('pisz("x")\nczekaj(1)')
sprawdz("hasła" in zd["powod"] and not ru, "tylko nie w polu hasła", (zd["powod"], ru))

# ---- groźny przycisk pod klawiaturą i pod klikiem: każda droga, także zaraz po starcie ----
WYSLIJ = {"rola": "AXButton", "nazwa": "Wyślij", "haslo": False, "www": True}
swiat(fokus=WYSLIJ)
for program in ('nacisnij("enter")', 'nacisnij("spacja")', 'trzymaj("return")', 'pisz(" ")', 'pisz("a b")'):
    zd, ru = pusc(program + "\nczekaj(1)")
    sprawdz(zd["rodzaj"] == "blad" and "Wyślij" in zd["powod"] and not {36, 49} & {k for k, _ in klawisze(ru)}, f"pierwszy ruch programu to {program}: nie naciśnie „Wyślij”", (zd["powod"], klawisze(ru)))
swiat(po_tab=WYSLIJ)
zd, ru = pusc('nacisnij("space")\nczekaj(0.1)\nnacisnij("tab")\nnacisnij("space")\nczekaj(1)')
sprawdz(zd["rodzaj"] == "blad" and "Wyślij" in zd["powod"] and klawisze(ru) == [(49, True), (49, False), (48, True), (48, False)], "Tab przeniósł klawiaturę na „Wyślij”: następna spacja najpierw sprawdza, gdzie jest", (zd["powod"], klawisze(ru)))
r.zamknij()       # „po_tab” działa raz na nadzorcę
swiat(cisza=True)
zd, ru = pusc('for _ in range(16):\n    nacisnij("space", przerwa=0.4)\n    klik(200, 200)\n    czekaj(0.1)', limit_s=8)
sprawdz(not ru and {"klawisze przepadają", "kliki przepadają"} <= {x[1].split(":")[0] for x in zd["notatki"]}, "zajęte okno nie mówi, co jest pod klikiem i klawiaturą: nic nie idzie na ślepo, a model się o tym dowie", (zd["powod"], zd["notatki"], ru))
swiat(cisza=True)
threading.Timer(2.2, swiat).start()
zd, ru = pusc('trzymaj("left")\nczekaj(3)\nkoniec("dość")')
sprawdz(klawisze(ru) == [(123, True), (123, False)], "trzymany klawisz poczekał, aż okno odpowie", (zd["powod"], klawisze(ru)))
swiat(nazwa="Dalej")
threading.Timer(1.0, lambda: swiat(nazwa="Kup teraz")).start()
zd, ru = pusc("t = patrz()\nwhile teraz() < 3:\n    klik(90, 80)\n    czekaj(0.2)")
ile = sum(x["typ"] == 1 for x in ru if x["co"] == "mysz")
sprawdz(zd["rodzaj"] == "blad" and "Kup teraz" in zd["powod"] and 2 <= ile <= 7, "„Dalej” zmieniło się w „Kup teraz” w tym samym miejscu: klik to widzi, bo przycisk wygląda już inaczej", (zd["powod"], ile, zd["czas_s"]))
swiat(nazwa="Dalej")
zd, ru = pusc('klik(200, 300)\nklik(240, 300)\nklik(280, 300)\nnacisnij("space")\nczekaj(0.6)\nklik(200, 300)\nczekaj(0.1)\nkoniec("ok")')
kolejno = [x["gdzie"][0] if x["co"] == "mysz" else x["kod"] for x in ru if x.get("typ") == 1 or x.get("dol")]
sprawdz(zd["powod"] == "ok" and kolejno == [100, 140, 180, 49, 100], "trzy kliki i spacja idą w tej kolejności, w której prosił program", (zd["powod"], kolejno))
swiat()
zd, ru = pusc('mysz(200, 300, True)\nmysz(230, 300)\nmysz(260, 300, False)\nklik(300, 300)\nczekaj(0.2)\nkoniec("ok")')
sprawdz(zd["powod"] == "ok" and [(x["typ"], x["gdzie"][0]) for x in ru if x["co"] == "mysz" and x["typ"] != 5] == [(1, 100), (6, 130), (6, 160), (2, 160), (1, 200), (2, 200)], "ciągnięcie zaraz po wciśnięciu też czeka na swoją kolej", (zd["powod"], ru))

# ---- program nie rządzi nadzorcą ----
SUROWO = '''
import os, json
_g = patrz.__globals__
def surowo(*co):
    os.write(_g["_prosby"], (json.dumps(list(co)) + "\\n").encode())
'''
for opis, atak in (("cudza metoda", 'surowo(0, 0, "klawisz", 36, True)'), ("koniec z cudzym rodzajem", 'surowo(0, 0, "zakoncz", "x", "sam")'), ("nie lista", 'os.write(_g["_prosby"], b"{}\\n")'), ("nie json", 'os.write(_g["_prosby"], b"abc\\n")'),
                   ("sama nazwa", 'surowo("nacisnij")'), ("obiekt zamiast nazwy", 'surowo(0, 0, {"a": 1})'), ("linia bez końca", 'while True:\n    os.write(_g["_prosby"], b"9" * 65536)')):
    zd, ru = pusc(SUROWO + "trzymaj('left')\nczekaj(0.1)\n" + atak + "\nczekaj(2)")
    sprawdz(zd["rodzaj"] == "blad" and ("nie zna" in zd["powod"] or "nie jest prośbą" in zd["powod"]) and {k for k, _ in klawisze(ru)} == {123} and puszczone(ru) and r.p.poll() is None, f"prośba spoza listy kończy przebieg, a nadzorca żyje: {opis}", (zd["powod"], klawisze(ru)))
for atak in ('nacisnij("a", ms=float("nan"))', 'klik(float("inf"), 100)', 'przeciagnij(100, 100, float("nan"), 100)', 'surowo(0, 0, "czytaj", "a", 1, 1, 1, 1)', 'surowo(0, 0, "trzymaj", *["a"] * 50)', 'surowo(0, 0, "pisz", 5)'):
    zd, ru = pusc(SUROWO + atak + "\nczekaj(1)")
    sprawdz(zd["rodzaj"] == "blad" and "złą wartość" in zd["powod"] and puszczone(ru) and r.p.poll() is None, f"zła wartość jest nazwana po imieniu: {atak[:44]}", (zd["powod"], ru))
zd, ru = pusc('przewin(120, np.int64(200), np.float32(200.5))\nprzewin(-60)\nczekaj(0.1)\nkoniec("ok")')
sprawdz(zd["powod"] == "ok" and [x["ile"] for x in ru] == [120, -60], "liczby z numpy to też liczby", (zd["powod"], ru))
os.environ["SONIOX_API_KEY_PROBA"] = "tajne-98765"
r.zamknij()
zd, ru = pusc('''
import ctypes, os
libc = ctypes.CDLL(None, use_errno=True)
for pid in (os.getppid(), %d):
    mib, buf, ile = (ctypes.c_int * 3)(1, 49, pid), ctypes.create_string_buffer(1 << 20), ctypes.c_size_t(1 << 20)
    zanotuj(libc.sysctl(mib, 3, buf, ctypes.byref(ile), None, 0) != 0, b"tajne-98765" in buf.raw)
''' % os.getpid())
sprawdz([x[1] for x in zd["notatki"]] == ["True False"] and zd["notatki"][0][2] == 2, "program nie przeczyta zmiennych środowiska żadnego procesu", zd["notatki"])
srodowisko = subprocess.run(["ps", "eww", "-o", "command=", "-p", str(r.p.pid)], capture_output=True, text=True).stdout
sprawdz("HOME=" in srodowisko and "tajne-98765" not in srodowisko, "a nadzorca nawet nie dostaje kluczy", srodowisko[-300:])
zd, ru = pusc("import os\nwhile True:\n    os.write(2, b'x' * 65536)\n    patrz(0)")
sprawdz(zd["rodzaj"] == "blad" and "large" in zd["powod"].lower(), "program nie zapcha dysku", zd["powod"])

# ---- „stop” działa zawsze ----
zd, ru = pusc('pisz("a" * 501)\nczekaj(1)')
sprawdz(zd["rodzaj"] == "blad" and "500" in zd["powod"] and not ru, "bardzo długi tekst nie jest dla refleksu", (zd["powod"], len(ru)))


def zatrzymaj(program, po=.4, **k) -> tuple[float, list]:
    """Ile sekund mija od „stop” do potwierdzonego końca."""
    RUCHY.clear()
    z = Zad()
    r.start(z, DANE | {"program": program} | k)
    czekaj(lambda: any(zd["t"] == "ruszyl" for zd in list(r.zdarzenia.queue)), 5)
    time.sleep(po)
    od, nr = time.time(), r.nr
    z.stop.set()
    czekaj(lambda: r.skonczony >= nr or r.p is None, 8)
    ile = time.time() - od
    time.sleep(.05)
    r.gra = False
    r.zdarzenia.queue.clear()
    return ile, list(RUCHY)


for opis, program in (("pisze długi tekst", 'pisz("ab" * 250)\nczekaj(5)'), ("ciągnie przez godzinę", 'przeciagnij(100, 100, 300, 100, ms=4e6)\nczekaj(5)'), ("pyta o napisy i nie czyta odpowiedzi", SUROWO + 'for i in range(200000):\n    surowo(0, 0, "czytaj", i, 0, 0, 50, 50)\n    if i % 100 == 0: patrz()'),
                      ("nie woła patrz()", "while True:\n    pass")):
    ile, ru = zatrzymaj(program)
    sprawdz(ile < .3 and puszczone(ru) and r.p is not None and r.p.poll() is None, f"„stop”, gdy program {opis}", (round(ile, 2), len(ru), klawisze(ru)[-3:]))
wisi = r.p
RUCHY.clear()
z = Zad()
r.start(z, DANE | {"program": 'trzymaj("left")\nwhile True:\n    patrz()'})
czekaj(lambda: klawisze(RUCHY), 5)
os.kill(wisi.pid, signal.SIGSTOP)
z.stop.set()
sprawdz(czekaj(lambda: r.p is not wisi, 3), "nadzorca zawisł: „stop” po sekundzie go wymienia")
r.gra = False
zd, ru = pusc('koniec("nowy")')
sprawdz(zd["powod"] == "nowy" and wisi.wait(4) is not None, "następny refleks rusza u nowego, a po starym nie ma śladu", zd)
wisi = r.p
os.kill(wisi.pid, signal.SIGSTOP)
z, od = Zad(), time.time()
b = blad(r.start, z, DANE | {"program": "#" * 300_000})
sprawdz("przestał odpowiadać" in b and time.time() - od < 3 and not r.gra, "nadzorca nie odbiera: Sowa nie czeka na niego w nieskończoność", (b, time.time() - od))
sprawdz(wisi.wait(4) is not None and pusc('koniec("znowu")')[0]["powod"] == "znowu", "i zaraz ma nowego")
z = Zad()
r.start(z, DANE | {"program": 'trzymaj("left")\nmysz(200, 200, True)\nbudz("")\nwhile True:\n    patrz()'})
r.czekaj(z)
czekaj(lambda: any(x.get("typ") == 1 for x in RUCHY), 2)
RUCHY.clear()
stary, dzieci = r.p, subprocess.run(["pgrep", "-P", str(r.p.pid)], capture_output=True, text=True).stdout.split()
stary.terminate()
sprawdz(stary.wait(5) == 143 and czekaj(lambda: klawisze(RUCHY) == [(123, False)] and [x["typ"] for x in RUCHY if x["co"] == "mysz"] == [2], 1), "zamykana Owlhands wysyła SIGTERM: klawisze i mysz puszczone", RUCHY)
sprawdz(len(dzieci) >= 2 and czekaj(lambda: not subprocess.run(["ps", "-p", ",".join(dzieci), "-o", "pid="], capture_output=True, text=True).stdout.strip(), 2), "a zerka i program też znikają", dzieci)
r.gra = False
swiat(zepsute_oko=True)
zd, ru = pusc("while True:\n    patrz()")
swiat()
sprawdz(zd["rodzaj"] == "okno" and "nie widzę okna" in zd["powod"], "zepsuta zerka: model dostaje powód", zd["powod"])
sprawdz(pusc('koniec("widzę")')[0]["powod"] == "widzę", "a następny start działa u tego samego nadzorcy")

# ---- raport mówi prawdę ----
z = Zad()
r.start(z, DANE | {"program": 'i = 0\nwhile teraz() < 2.5:\n    patrz()\n    i += 1\n    budz(i)\nkoniec("po wszystkim")'})
czekaj(lambda: r.skonczony >= r.nr, 6)
wolania = [zd for zd in list(r.zdarzenia.queue) if zd["t"] == "budzi"]
sprawdz(2 <= len(wolania) <= 4, "program woła w każdej klatce, a model dostaje najwyżej jedno wołanie na sekundę", [zd["powod"] for zd in wolania])
zd, gra = r.czekaj(z)
sprawdz(not gra and zd["powod"] == "po wszystkim", "program zdążył skończyć: liczy się koniec, a nie wołanie sprzed chwili", zd)
zd, ru = pusc('zanotuj([np.float64(0.1), np.int64(3)], np.float64(2.5), np.array([0.123456789, 1e-7]))')
sprawdz([x[1] for x in zd["notatki"]] == ["[0.1, 3] 2.5 [0.1235 0.    ]"], "liczby w notatkach są gołe, bez „np.float64”", zd["notatki"])
zd, ru = pusc('for i in range(3500):\n    zanotuj("skok", i)\n    if i % 50 == 0: patrz()\nzanotuj("wynik końcowy 5")')
sprawdz(any(x[1] == "wynik końcowy 5" for x in zd["notatki"]), "ostatnia z tysięcy notatek nie ginie", zd["notatki"][-3:])
z = Zad()
r.start(z, DANE | {"program": 'budz("")\nwhile True:\n    patrz()'})
r.czekaj(z)
z.dopiski.append("dość")
r.przerwij()
zd, gra = r.czekaj(z, konczy=True)
sprawdz(not gra and zd["rodzaj"] == "stop", "model każe przestać, a użytkownik akurat coś mówi: wraca koniec, a nie „gra dalej”", (zd, gra))
sprawdz("w oknie Safari" in refleks.raport(zd | {"kto": "Safari"}, False), "raport mówi, w którym programie grał")

# ---- cały ekran ----
EKRAN = {"wid": 0, "okno": [0, 0, 0, 0], "rog": (0, 0), "oko": ["ekran", 1, 50, 40, W, H]}
threading.Timer(1.0, lambda: swiat(przod=55)).start()
zd, ru = pusc('trzymaj("left")\nwhile True:\n    patrz()', **EKRAN)
sprawdz(zd["rodzaj"] == "okno" and "inny program" in zd["powod"] and puszczone(ru) and {x["pid"] for x in ru} == {1}, "cały ekran: gdy z przodu jest już inny program, refleks kończy", (zd["powod"], ru))
swiat()
threading.Timer(1.0, lambda: swiat(reka=0.01)).start()
zd, ru = pusc("while True:\n    patrz()", **EKRAN)
sprawdz(zd["rodzaj"] == "uzytkownik", "cały ekran: ręka użytkownika też kończy", zd["powod"])
swiat(okna=[[7, 1, 0, 250], [8, 2, 260, 9999]])
zd, ru = pusc("przeciagnij(200, 200, 400, 200, ms=100)\nczekaj(0.3)\nkoniec('ok')", **EKRAN)
sprawdz(zd["powod"] == "ok" and {x["wid"] for x in ru} == {7} and [x["typ"] for x in ru][-1] == 2, "przeciąganie nad inne okno i przerwę między nimi zostaje w tym, w którym się zaczęło", (zd["powod"], ru[-2:]))
zd, ru = pusc("klik(255, 200)\nczekaj(1)", **EKRAN)
sprawdz("nie ma żadnego okna" in zd["powod"] and r.p.poll() is None, "klik w przerwę między oknami jest nazwany po imieniu", zd["powod"])
swiat()

# ---- to samo okno i ta sama strona, co na zrzucie ----
zd, ru = pusc('nacisnij("space")\nczekaj(1)', strona="bank.pl")
sprawdz(zd["rodzaj"] == "okno" and "gry.pl zamiast bank.pl" in zd["powod"] and not klawisze(ru) and not zd["klatek"], "użytkownik zmienił kartę, zanim program powstał: nic nie rusza", (zd["powod"], ru))
sprawdz("refleks bez program" in refleks.raport(zd, False), "a model wie, że programu nie musi pisać drugi raz")
sprawdz(pusc('koniec("ok")', strona="gry.pl")[0]["powod"] == "ok", "ta sama strona: rusza")
sprawdz([rr.gospodarz(a) for a in ("https://www.Poki.com/pl/g/x?a=1", "http://ala.github.io:8080", "file:///x", "")] == ["poki.com", "ala.github.io", "", ""], "strona to cały adres serwera, bo poddomeny bywają różnych ludzi")
wtedy = 1, [wpis(1, 9, 600, 0, 500, 60, 1000, "wyspa"), wpis(7, 1, *OKNO), wpis(8, 2, 900, 100, 800, 900, kto="Notatki")]
d = refleks.uloz(Ekran(), [round(200 / sk), round(200 / sk), round(600 / sk), round(500 / sk)])
sprawdz(blad(refleks.to_samo_okno, d, Ekran(), wtedy) == "", "to samo okno co na zrzucie")
b = blad(refleks.to_samo_okno, d, Ekran(), (2, [wpis(4, 2, *OKNO, kto="Notatki"), *wtedy[1]]))
sprawdz("inne okno (Safari)" in b and "(Notatki)" in b and "bez program" in b, "inne okno: model wie jakie i co z tym zrobić", b)
sprawdz(blad(refleks.to_samo_okno, d, Ekran(), (0, [])) == "", "nie wiadomo, co było na zrzucie: nie zgadujemy")
d = refleks.uloz(Ekran(), [0, 0, 1463, 946])
sprawdz(blad(refleks.to_samo_okno, d, Ekran(), wtedy) == "" and "(Notatki)" in blad(refleks.to_samo_okno, d, Ekran(), (2, wtedy[1])), "cały ekran: liczy się program z przodu")
W1, W2 = N(pid=1, strona="gry.pl"), N(pid=2, strona="x.pl")
sprawdz([refleks.strona_modelu(w, {"wid": wid}, wtedy[1]) for w, wid in ((W1, 7), (W1, 8), (W2, 8), (None, 7), (W1, 0))] == ["gry.pl", "", "x.pl", "", ""], "strona ze zrzutu dotyczy tylko okna, z którego ją odczytano")

# ---- okno i użytkownik ----
swiat()
threading.Timer(1.0, lambda: swiat(okno=None)).start()
zd, _ = pusc("while True:\n    patrz()")
sprawdz(zd["rodzaj"] == "okno" and "zniknęło" in zd["powod"], "okno zniknęło", zd["powod"])
swiat()
threading.Timer(1.0, lambda: swiat(okno=[100, 100, 700, 600])).start()
zd, _ = pusc("while True:\n    patrz()")
sprawdz(zd["rodzaj"] == "okno" and "rozmiar" in zd["powod"], "okno zmieniło rozmiar", zd["powod"])
swiat()
threading.Timer(1.6, lambda: swiat(serwer="reklama.com")).start()
zd, _ = pusc("while True:\n    patrz()")
sprawdz(zd["rodzaj"] == "okno" and "reklama.com zamiast gry.pl" in zd["powod"], "klik w reklamę otworzył w tym oknie cudzą stronę: koniec", zd["powod"])
swiat()
threading.Timer(1.0, lambda: swiat(reka=0.01)).start()
zd, ru = pusc('trzymaj("left")\nwhile True:\n    patrz()')
sprawdz(zd["rodzaj"] == "uzytkownik" and puszczone(ru), "użytkownik sam naciska klawisz w tym oknie: dostaje sterowanie", zd["powod"])
swiat()
threading.Timer(1.0, lambda: swiat(przod=55, reka=0.01)).start()
zd, ru = pusc('for i in range(20):\n    nacisnij("a")\n    czekaj(0.1)\nkoniec("grał dalej")')
sprawdz(zd["powod"] == "grał dalej" and sum(x["co"] == "przygotuj" for x in ru) == 1, "użytkownik przeszedł do innego programu i tam pisze: refleks gra w tle", (zd["powod"], [x["co"] for x in ru if x["co"] != "klawisz"]))
swiat()

# ---- zgoda przy podmianie: dotyczy nowego programu, a nie tego, który jeszcze gra ----
def myszy(ruchy): return [x["typ"] for x in ruchy if x["co"] == "mysz"]


swiat(nazwa="Kup teraz")
z = Zad()
RUCHY.clear()
r.start(z, DANE | {"program": 'budz("stary")\nczekaj(1)\nklik(200, 200)\nczekaj(5)'})
r.czekaj(z)
r._wyslij(r.p, t="start", nr=r.nr, **(DANE | {"program": "def f(:", "wolno": True}))
b = blad(r.czekaj, z)
zd, gra = r.czekaj(z)
sprawdz("nie ruszył" in b and zd["rodzaj"] == "blad" and "Kup teraz" in zd["powod"] and not myszy(RUCHY), "nowy nie ruszył: stary nie kupuje za zgodą, która była na nowy", (b, zd, RUCHY))
z = Zad()
RUCHY.clear()
r.start(z, DANE | {"program": 'budz("stary")\nwhile True:\n    patrz()'})
r.czekaj(z)
r.start(z, DANE | {"program": 'klik(200, 200)\nczekaj(0.2)\nkoniec("kupione")', "wolno": True})
zd, gra = r.czekaj(z)
sprawdz(zd["powod"] == "kupione" and myszy(RUCHY) == [5, 1, 2], "nowy ruszył: zgoda jest jego", (zd, RUCHY))
swiat()

# ---- podmiana w locie, budzenie, stop ----
z = Zad()
RUCHY.clear()
r.start(z, DANE | {"program": 'trzymaj("left")\nbudz("gram")\nwhile True:\n    patrz()'})
zd, gra = r.czekaj(z)
sprawdz(gra and zd["powod"] == "gram" and "Gra dalej" in refleks.raport(zd, gra), "budz() oddaje głos modelowi, a program gra dalej", zd)
time.sleep(.4)
r.start(z, DANE | {"program": 'zanotuj("nowy")\nx = 1/0'})
zd, gra = r.czekaj(z)
sprawdz(not gra and "ZeroDivisionError" in zd["powod"] and puszczone(RUCHY) and zd["czas_s"] > .3, "nowy program podmienia się w locie i puszcza klawisze starego", (zd["powod"], klawisze(RUCHY)))
r.start(z, DANE | {"program": 'budz("stary")\nwhile True:\n    patrz()'})
r.czekaj(z)
r._wyslij(r.p, t="start", nr=r.nr, **(DANE | {"program": "def f(:"}))
b = blad(r.czekaj, z)
sprawdz("nie ruszył" in b and "Poprzedni gra dalej" in b and r.gra, "zepsuta podmiana nie zatrzymuje starego", b)
z.dopiski.append("szybciej")
sprawdz(r.czekaj(z) == ({"t": "slowa"}, True), "słowa użytkownika wracają do modelu od razu, a program gra")
z.dopiski.clear()
threading.Timer(.3, z.stop.set).start()
t0 = time.time()
try:
    sprawdz(False, "„stop” użytkownika", r.czekaj(z))
except refleks.Przerwano:
    sprawdz(time.time() - t0 < .6 and not r.gra, "„stop” użytkownika kończy od razu", time.time() - t0)
z = Zad()
r.start(z, DANE | {"program": 'trzymaj("left")\nbudz("")\nwhile True:\n    patrz()'})
r.czekaj(z)
RUCHY.clear()
z.gotowe.set()
sprawdz(czekaj(lambda: klawisze(RUCHY) == [(123, False)], 2), "koniec polecenia kończy też program, choćby model o nim zapomniał", klawisze(RUCHY))
zd, _ = pusc('koniec("następny")')
sprawdz(zd["powod"] == "następny", "a zdarzenia po poprzednim nie mieszają się z następnym", zd)
z = Zad()
r.start(z, DANE | {"program": 'trzymaj("left")\nbudz("")\nwhile True:\n    patrz()'})
r.czekaj(z)
RUCHY.clear()
nadzorca = r.p
r.zamknij()
sprawdz(nadzorca.wait(5) == 0 and czekaj(lambda: klawisze(RUCHY) == [(123, False)], 1), "zamknięta Sowa: nadzorca puszcza klawisze i kończy", klawisze(RUCHY))
sprawdz(not subprocess.run(["pgrep", "-P", str(nadzorca.pid)], capture_output=True, text=True).stdout.strip(), "i nie zostawia po sobie żadnego procesu")

# ---- program nie poznał tego, co widzi ----
def widziane(szary): return refleks.miniatura(Image.new("RGB", (1463, 946), (szary,) * 3), DANE["obszar"])


def wola(program, ile=1.6, tlo=80, model=80, potem=None):
    """Ile razy nadzór sam zawołał model w tym czasie."""
    swiat(tlo=tlo)
    z, zdarzenia = Zad(), []
    r.start(z, DANE | {"program": program, "przedtem": widziane(model)})
    if potem is not None:
        threading.Timer(.7, lambda: swiat(tlo=potem)).start()
    koniec = time.time() + ile
    while time.time() < koniec:
        try:
            zd = r.zdarzenia.get(timeout=.05)
        except queue.Empty:
            continue
        if zd["t"] in ("budzi", "koniec"):
            zdarzenia.append(zd)
    z.gotowe.set()
    czekaj(lambda: any(zd["t"] == "koniec" for zd in list(r.zdarzenia.queue)), 3)
    r.zdarzenia.queue.clear()
    swiat()
    return zdarzenia


from PIL import Image  # noqa: E402
CZEKA = "while True:\n    patrz()"
r = refleks.Refleks()
prawdziwe = r.zdarzenia.put
r.zdarzenia.put = odbierz
zd = wola(CZEKA, model=140)
sprawdz([x["t"] for x in zd] == ["budzi"] and zd[0]["nadzor"], "obraz stoi i jest inny niż na zrzucie, z którego model pisał, a program nic nie robi: nadzór woła model, raz", [x["t"] for x in zd])
opis = refleks.raport(zd[0], True) if zd else ""
sprawdz("Program gra dalej" in opis and "zmiany" in opis and "co: czekaj" in opis, "model dostaje, co się stało i co może zrobić", opis)
sprawdz(wola(CZEKA) == [], "ten sam widok, na który model patrzył: cierpliwie czeka")
sprawdz([x["t"] for x in wola(CZEKA, potem=170, ile=2.2)] == ["budzi"], "widok zmienił się w trakcie i stoi: też woła")
sprawdz(wola('while True:\n    nacisnij("space", przerwa=0.3)\n    patrz()', model=140) == [], "program coś robi: nie przeszkadza")
sprawdz(wola('trzymaj("left")\nwhile True:\n    patrz()', model=140) == [], "także wtedy, gdy tylko trzyma klawisz")
sprawdz(wola(CZEKA, tlo=None, model=140) == [], "obraz się rusza: nie woła")
r.zamknij()

# ---- cała Sowa ----
s = zbuduj()
s.arg.na_sucho = False
r = s.refleks
kolejka = r.zdarzenia.put
r.zdarzenia.put = lambda zd: RUCHY.append(zd) if zd["t"] == "ruch" else kolejka(zd)
sowa2.Pulpit.uspokoj = lambda self, *a, **k: USPOKOJENIA.append(1) or False
USPOKOJENIA, m = [], s.mozg
OBSZAR = [round(150 / sk), round(140 / sk), round(550 / sk), round(440 / sk)]


def nowy(*tury):
    czekaj(lambda: s.zadanie is None and s.proba is None and not m.zamek.locked())
    for lista, co in ((m.scenariusz, tury), (m.wyslane, []), (m.wyniki, []), (s.ekran, []), (RUCHY, []), (USPOKOJENIA, [])):
        lista[:] = list(co)
    s.zajete_do = 0


def powiedz(t, w_trakcie=None):
    s.ucho.put(("tekst", t, time.time(), 0.3, 1.0))
    czekaj(lambda: s.zadanie is not None, 2)
    if w_trakcie:
        w_trakcie()
    czekaj(lambda: s.zadanie is None and s.proba is None and s.teksty.empty() and not m.zamek.locked(), 12)


def odpowiedzi(): return [d["tekst"].replace("\xa0", " ") for n, d in s.ekran if n == "odpowiedz"]
def ref(**d): return ("narz", "refleks", d)
def koniec(t): return ("narz", "zakoncz", {"odpowiedz": t})


sprawdz("# Refleks" in s.system and "refleks" in [f.name for f in s.funkcje(sowa2.Zadanie.__new__(sowa2.Zadanie), None)], "model zna refleks: akapit w instrukcji i narzędzie")
nowy([[ref(opis="Łapię zielone", obszar=OBSZAR, program='while patrz().t < 1:\n    nacisnij("space", przerwa=0.3)\nkoniec("sekunda")')], [koniec("Nacisnęłam trzy razy.")], [("tekst", "OK")]])
powiedz("Sowa, naciskaj spację.")
sprawdz(m.wyniki and m.wyniki[0][0] == "refleks" and not m.wyniki[0][1] and "„sekunda”" in m.wyniki[0][2] and m.wyniki[0][2].count("<obraz>") == 2, "wynik: raport, film i świeży zrzut", m.wyniki)
sprawdz(odpowiedzi() == ["Nacisnęłam trzy razy."] and not USPOKOJENIA, "odpowiedź idzie do użytkownika, a na uspokojenie gry nikt nie czeka", (odpowiedzi(), USPOKOJENIA))
sprawdz(any(n == "dziala" and d["tekst"].replace("\xa0", " ") == "Łapię zielone" for n, d in s.ekran), "w notchu widać, co robi", s.ekran)
sprawdz(2 <= len(klawisze(RUCHY)) / 2 <= 5 and puszczone(RUCHY), "a klawisze poszły do okna", klawisze(RUCHY))

nowy([[ref(zmiany='[{"stare": "sekunda", "nowe": "druga"}]')], [ref()], [ref(co="czekaj")], [("tekst", "Koniec.")]])
powiedz("Sowa, jeszcze raz.")
sprawdz([w[2][:27] for w in m.wyniki[:2]] == ["Program skończył sam: „drug"] * 2 and m.wyniki[2][1] and "nie gra" in m.wyniki[2][2], "poprawka do poprzedniego programu, powtórka bez programu i czekanie na nic", m.wyniki)

ile = len(r.wersje)
sprawdz("Twoje programy" not in m.wyniki[1][2] and f"Program {ile} grał" in m.wyniki[1][2], "jeden program puszczony dwa razy to jeszcze nie zestawienie, ale swój numer zna", m.wyniki)

G = 'czekaj(.1)\nkoniec("wynik 100")'
nowy([[ref(program=G, obszar=OBSZAR)], [ref(zmiany=[{"stare": "100", "nowe": "20"}])], [ref(zmiany=[{"stare": "20", "nowe": "5"}])], [ref(numer=ile + 1, zmiany=[{"stare": "100", "nowe": "150"}])], [ref(numer=ile + 1)], [ref(numer=ile + 9)], [("tekst", "Koniec.")]])
powiedz("Sowa, zagraj w to.")
w = [x[2] for x in m.wyniki]
sprawdz(len(w) == 6 and "Twoje programy" not in w[0] and re.search(rf"Twoje programy po kolei: {ile + 1} „wynik 100” \([\d,]+ s\); {ile + 2} „wynik 20” ", w[1]) is not None, "po drugim programie raport zestawia wyniki", w)
sprawdz(f"„wynik 150”" in w[3] and f"Program {ile + 4} grał" in w[3] and w[3].count("wynik 5”") == 1, "zmiany z numerem poprawiają tamten program, a nie ostatni", w[3:4])
sprawdz(f"Program {ile + 1} grał" in w[4] and "„wynik 100”" in w[4].split("\n")[0] and len(r.wersje) == ile + 4, "sam numer puszcza tamten program jeszcze raz, pod tym samym numerem", (w[4:5], len(r.wersje)))
sprawdz(m.wyniki[5][1] and f"masz od 1 do {ile + 4}" in w[5], "o programie, którego nie było, mówi wprost", w[5:])
nowy([[ref(program=G.replace("100", "7"), obszar=OBSZAR)], [("tekst", "Koniec.")]])
powiedz("Sowa, a teraz coś innego.")
sprawdz(f"Program {ile + 5} grał" in m.wyniki[0][2] and "Twoje programy" not in m.wyniki[0][2], "nowe polecenie zaczyna nowe zestawienie, a numery idą dalej", m.wyniki)

nowy([[ref(program="while True:\n    patrz()", obszar=OBSZAR)], [ref(co="stop")], [("tekst", "Dobrze.")]])
powiedz("Sowa, graj.", lambda: (czekaj(lambda: r.gra and r.ruszyl, 5), s.ucho.put(("tekst", "Sowa, teraz szybciej.", time.time(), 0.3, 1.0))))
sprawdz(len(m.wyniki) == 2 and "użytkownik coś powiedział" in m.wyniki[0][2] and "zatrzymany" in m.wyniki[1][2] and not r.gra, "słowa w trakcie gry docierają do modelu, a ten może zatrzymać program", m.wyniki)

nowy([[ref(program='trzymaj("left")\nwhile True:\n    patrz()', obszar=OBSZAR)], [("tekst", "Nie powinno tego być.")]])
powiedz("Sowa, graj.", lambda: (czekaj(lambda: r.ruszyl and klawisze(RUCHY), 5), s.ucho.put(("tekst", "stop", time.time(), 0.3, 0.3))))
sprawdz(not m.wyniki and puszczone(RUCHY) and klawisze(RUCHY) and not r.gra, "„stop” kończy grę i puszcza klawisze", (m.wyniki, klawisze(RUCHY)))

for slowo, poszlo in (("Tak.", True), ("Nie.", False)):
    swiat(nazwa="Kup teraz")
    nowy([[ref(program="klik(300, 300)\nczekaj(0.2)\nkoniec('kliknięte')", obszar=OBSZAR, nieodwracalne="kupić bilet za 120 zł")], [("tekst", "Dobrze.")]])
    powiedz("Sowa, kup bilet, jak tylko się pojawi.", lambda: (czekaj(lambda: any(n == "pyta" for n, _ in s.ekran), 4), time.sleep(.35), s.ucho.put(("tekst", slowo, time.time(), 0.1, 0.3))))
    pyt = next((d["tekst"].replace("\xa0", " ") for n, d in s.ekran if n == "pyta"), "")
    sprawdz(pyt.startswith("Mogę kupić bilet za 120 zł"), f"zakup w refleksie pyta przed startem ({slowo})", s.ekran)
    sprawdz(bool([x for x in RUCHY if x["co"] == "mysz"]) is poszlo and m.wyniki[0][1] is not poszlo, f"i „{slowo}” decyduje", (RUCHY, m.wyniki))

# 27.12.2026, 22:41: po tym wyniku użytkownik zobaczył drugi raz „Już mierzę” i musiał zapytać „No i jak?”
nowy([[ref(opis="Mierzę", obszar=OBSZAR, podglad_s=3, program='while patrz().t < 4:\n    pass\nkoniec("puls 80")')], [koniec("Już mierzę, nie ruszaj się."), ref(co="czekaj")], [("tekst", "Tętno masz około 80.")]])
powiedz("Sowa, zmierz mi puls.")
sprawdz(odpowiedzi()[-1:] == ["Tętno masz około 80."], "„Już mierzę” przed czekaniem na program nie zastępuje wyniku", (odpowiedzi(), m.wyniki))
swiat()
s.refleks.zamknij()

print("\nBŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))
