"""Własna myszka w całej Sowie: atrapa modelu, rąk i okien, nic nie dotyka Maca."""
import os
import sys
import threading
import time
from types import SimpleNamespace

from atrapa import czekaj, rece, sowa2, zbuduj
from PIL import Image, ImageDraw

import myszka

BLEDY = []
s = zbuduj()
s.arg.na_sucho = False
m = s.mozg
sowa2.Pulpit.uspokoj = lambda self, *a, **k: True
SKALA = 1728 / 1463
kursor, kliki, przesuniecia = [(0, 0)], [], []
rece.pozycja_myszy = lambda: kursor[0]
rece.klik = lambda x, y, **k: kliki.append((time.time(), round(x / SKALA), round(y / SKALA)))
rece.przesun = lambda x, y: przesuniecia.append((round(x), round(y)))
bez = [True]
rece.swoja = SimpleNamespace(bez_kursora=lambda x, y: bez[0], oddaj=lambda: None, najedz=lambda x, y: None)


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:600]}"))
    if not warunek:
        BLEDY.append(opis)


def narz(x, y): return ("narz", "left_click", {"x": x, "y": y})


def w_ruchu(ile=1.2):
    """Dwa kliki, a użytkownik cały czas prowadzi mysz. Zwraca, ile minęło między nimi."""
    czekaj(lambda: s.zadanie is None and not m.zamek.locked())
    m.scenariusz[:] = [[[narz(100, 100)], [("pauza", 0.3), narz(200, 200)], [("tekst", "Zrobione oba.")]]]
    s.ekran.clear(), kliki.clear()
    s.ucho.put(("tekst", "Kliknij to pierwsze.", time.time(), 0.3, 1.0))
    czekaj(lambda: kliki)
    stop = threading.Event()

    def reka():
        i = 0
        while not stop.is_set():
            i += 1
            kursor[0] = (300 + 9 * (i % 50), 300)
            time.sleep(0.02)
    threading.Thread(target=reka, daemon=True).start()
    czekaj(lambda: len(kliki) == 2, 6)
    stop.set()
    czekaj(lambda: s.zadanie is None)
    return kliki[1][0] - kliki[0][0]


ile = w_ruchu()
sprawdz(ile < 1.0, "użytkownik cały czas rusza myszą, a Sowa klika swoją bez czekania", ile)
bez[0] = False
ile = w_ruchu()
sprawdz(ile > 2.5, "gdy musi pożyczyć kursor, dalej czeka, aż użytkownik odłoży mysz", ile)

# ---- pytanie o zgodę ----
for wolno, ma in ((True, 1), (False, 0)):
    bez[0] = wolno
    czekaj(lambda: s.zadanie is None and not m.zamek.locked())
    przesuniecia.clear(), s.ekran.clear(), kliki.clear()
    s.cel_w_punkcie = lambda x, y: "Wyślij"
    m.scenariusz[:] = [[[("narz", "left_click", {"x": 100, "y": 100, "pytaj": True})], [("tekst", "Dobrze.")]]]
    s.ucho.put(("tekst", "Kliknij ten niebieski.", time.time(), 0.3, 1.0))
    pytal = czekaj(lambda: any(n == "pyta" for n, _ in s.ekran), 3)
    pt = next((d.get("punkt") for n, d in s.ekran if n == "pyta"), None)
    sprawdz(pytal and pt and len(przesuniecia) == ma, "pytanie wskazuje miejsce okiem" + ("" if wolno else ", a prawdziwy kursor nie stoi tam do odpowiedzi"), (pytal, pt, przesuniecia, s.ekran))
    s.ucho.put(("tekst", "Nie.", time.time(), 0.3, 1.0))
    czekaj(lambda: s.zadanie is None, 6)

# ---- najechanie i położenie ----
bez[0] = True
pulpit = sowa2.Pulpit(s, z := sowa2.Zadanie("najedź", time.time()), confirm=lambda kontekst: True)
s.zadanie = z
s.ekran.clear()
pulpit.mouse_move(None, SimpleNamespace(coordinate=[100, 100]))
sprawdz([n for n, _ in s.ekran] == ["celuje"], "przy samym najechaniu oko też tam leci", s.ekran)
kursor[0] = (1000, 1000)
p = pulpit.cursor_position(None, None)
sprawdz((p.x, p.y) == (100, 100), "model pyta, gdzie jest kursor, i dostaje miejsce myszki Sowy, a nie strzałki użytkownika", (p.x, p.y))
s.zadanie = None

# ---- po czym widać, że klik nic nie dał ----
myszka.tlo.ramka_okna = lambda wid: (100, 100, 400, 300)
ekran = Image.new("RGB", (1463, 946), "white")
s.oko.odswiez()


def z_czyms(*ramka):
    o = ekran.copy()
    if ramka:
        ImageDraw.Draw(o).rectangle([round(v / SKALA) for v in ramka], fill="black")
    s.ostatnie_klatki[1] = o
    return s.slad_okna(200, 200, 7)


czyste = z_czyms()
sprawdz(not sowa2.inne_okno(czyste, z_czyms()), "to samo okno na nowej klatce: nic się nie zmieniło")
sprawdz(sowa2.inne_okno(czyste, czyste), "ta sama klatka o niczym nie świadczy")
sprawdz(sowa2.inne_okno(czyste, z_czyms(150, 150, 164, 164)), "ptaszek w polu wyboru to już zmiana")
sprawdz(not sowa2.inne_okno(czyste, z_czyms(150, 150, 151, 168)), "migający kursor jeszcze nie")
sprawdz(not sowa2.inne_okno(czyste, z_czyms(900, 600, 1200, 900)), "film w innym oknie też nie")
s.ostatnie_klatki.clear()
sprawdz(s.slad_okna(200, 200, 7) is None, "bez klatki nie wiadomo")

print("\nBŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))
