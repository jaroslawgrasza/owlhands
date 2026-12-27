"""Zegar odtwarzania i pasek postępu: ich ruch to nie skutek akcji ani powód, żeby dłużej czekać. Zegar zmienia się co 1 s, pasek co 0,25 s."""
import copy
import os
import sys
import time

from przebieg import BLEDY, sprawdz, zadanie
from udawany_ekran import Ekran, el

import nazwy
from drzewo import Widok


class Tyka(Ekran):
    """Odczyt to zdjęcie z tamtej chwili i trwa 40 ms. rusza: co na ekranie zmienia się samo."""
    rusza, szerzej = "", 0

    def przod(self, *a, **k):
        time.sleep(.04)
        w = super().przod()
        w.elementy = [copy.copy(e) for e in w.elementy]
        t = time.time()
        if self.rusza == "zegar":
            w.elementy.append(el(f"{int(t) // 60 % 60}:{int(t) % 60:02d}", "AXStaticText", 900, 900))
        elif self.rusza == "pasek":
            w.elementy.append(el("Postęp", "AXSlider", 900, 900, wartosc=int(t * 4)))
        return w

    def poza_widokiem(self, w, **k):
        self.szerzej += 1
        time.sleep(.15)
        return []

    def ma_fokus(self, e):
        f = self.fokus_na
        return None if f is None else (f.rola, f.nazwa) == (e.rola, e.nazwa)

    def ten_sam(self, e): return True
    def trafiony(self, e, x, y): return True


# ---- co jest zmianą ----
def w(*e, **k): return Widok(list(e), aplikacja="Próba", pid=1, **k)


pole = el("Prompt", "AXTextArea", 10, 10, wartosc="a")
for opis, a, b, ma in (
        ("nic się nie zmieniło", w(el("A")), w(el("A")), False),
        ("zegar tyknął", w(el("A"), el("0:31", "AXStaticText")), w(el("A"), el("0:32", "AXStaticText")), False),
        ("pasek postępu się przesunął", w(el("P", "AXSlider", wartosc=3)), w(el("P", "AXSlider", wartosc=4)), False),
        ("„2 min temu” to dalej to samo", w(el("Ania, 2 min temu")), w(el("Ania, 3 min temu")), False),
        ("w polu przybyło tekstu", w(pole), w(el("Prompt", "AXTextArea", 10, 10, wartosc="ab")), True),
        ("przybył przycisk", w(el("A")), w(el("A"), el("B")), True),
        ("przybył element bez nazwy", w(el("A")), w(el("A"), el("", "AXImage")), True),
        ("coś się przesunęło", w(el("A", y=100)), w(el("A", y=140)), True),
        ("przełącznik się przełączył", w(el("Tryb", "AXCheckBox", wartosc=0)), w(el("Tryb", "AXCheckBox", wartosc=1)), True),
        ("inna strona", w(el("A"), strona="a.pl"), w(el("A"), strona="b.pl"), True),
        ("kursor przeszedł gdzie indziej", w(el("A"), fokus="x"), w(el("A"), fokus="y"), True)):
    sprawdz(nazwy.zmienione(a, b), ma, f"{'zmiana' if ma else 'to nie zmiana'}: {opis}")
sprawdz(nazwy.zmienione(w(el("A"), fokus="x"), w(el("A"), fokus="y"), fokus=False), False, "kursora można nie liczyć")

# ---- nazwa, której nie ma: jak szybko model się o tym dowie ----
for rusza in ("", "zegar", "pasek"):
    ek = Tyka(el("Prompt", "AXTextArea", 400, 700), el("Send", x=900, y=700))
    ek.rusza, t = rusza, time.time()
    try:
        nazwy.Szukacz(ek).szukaj("Eksportuj wideo")
    except nazwy.BrakNazwy:
        pass
    sprawdz((time.time() - t < 2, ek.szerzej <= 2), (True, True), f"nazwy nie ma, a na ekranie rusza się: {rusza or 'nic'} ({time.time() - t:.2f} s, szukań poza widokiem {ek.szerzej})")

# ---- cmd+n i od razu pisanie; nowa notatka otwiera się po 0,3 s ----
for rusza in ("", "zegar", "pasek"):
    trafilo = []
    for proba in range(4):
        stara, nowa = el("Stara notatka", "AXTextArea", 400, 300, 600, 60, wartosc="stara"), el("Nowa notatka", "AXTextArea", 400, 500, 600, 60, wartosc="")
        ek = Tyka(stara, el("Send", x=1010, y=700), aplikacja="Notatki")
        ek.rusza, ek.fokus_na = rusza, stara
        ek.skutki["cmd+n"] = lambda: ek.za(.3, lambda: (ek.dodaj(nowa), setattr(ek, "fokus_na", nowa)))
        time.sleep(proba * .23)   # inny moment względem tyknięcia
        zadanie("nowa notatka: kup mleko", ek, "skrót cmd+n\npisz kup mleko\n= Zapisałam.", "OK", "OK")
        trafilo.append("nowa" if nowa.wartosc == "kup mleko" else f"STARA ({stara.wartosc!r})")
    sprawdz(set(trafilo), {"nowa"}, f"tekst trafia do nowej notatki, a na ekranie rusza się: {rusza or 'nic'}")

# ---- klik, który nic nie zrobił, a potem pisanie ----
for rusza in ("", "pasek"):
    ek = Tyka(el("Prompt", "AXTextArea", 400, 700, 600, 60, wartosc="stary tekst"), el("New session", x=20, y=100), aplikacja="Claude")
    ek.rusza, ek.fokus_na = rusza, ek.elementy[0]
    ek.skutki["New session"] = lambda: time.sleep(.3)
    sprawdz(zadanie("nowa sesja: zrób stronę", ek, "klik „New session”\nklik „Prompt”\nskrót cmd+a\npisz Zrób stronę\n= Otworzyłam nową sesję i wpisałam.", "OK", "OK")[2], 2,
            f"klik bez skutku ogląda model, a na ekranie rusza się: {rusza or 'nic'}")
print("BŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))
