"""„Przewiń”, „niżej”, „do góry”: bez pytania modelu. W dziennikach z 22-23.12.2026 każde z nich trwało 4-5 sekund, bo szło przez dwie tury."""
import sys
import time
from dataclasses import replace

from przebieg import BLEDY, s, silnik, sowa2, sprawdz, tekst, zadanie
from udawany_ekran import Ekran, el

import drzewo
import rece
import skroty

p = skroty.przewijanie

# ---- które zdania ----
for zdanie, ma in (("Przewiń.", ("down", 1)), ("Przewiń w dół.", ("down", 1)), ("Po prostu przewiń w dół.", ("down", 1)), ("Weź przewiń.", ("down", 1)), ("Przewiń tu.", ("down", 1)), ("Przewiń tę stronę niżej.", ("down", 1)),
                   ("To przewiń do góry.", ("up", 1)), ("Przewiń trochę wyżej.", ("up", .3)), ("Przewijaj dalej.", ("down", 1)), ("Zescrolluj w dół.", ("down", 1)), ("Poskroluj troszkę w dół.", ("down", .3)),
                   ("Sowa, przewiń jeszcze trochę niżej, proszę.", ("down", .3)), ("Przewiń mocno w dół", ("down", 2))):
    sprawdz(p(zdanie, False), ma, zdanie)
for zdanie in ("Przewiń na sam dół.", "Przewiń na dół.", "Przewiń do dołu.", "Przewiń do końca.", "Przewiń na sam początek.", "Przewiń do pierwszego testu.", "Przewiń do góry, żebym zobaczył tekst.", "Przewiń film o minutę.", "Nie przewijaj.",
               "Przewiń w lewo.", "Przewiń w Safari.", "Przewiń i streść mi, co napisał.", "Powoli przewijaj.", "Co piszą niżej?", "Zjedz obiad.", "Zjedź niżej z ceną.", "Podnieś wyżej to okno.", "Przewiń do góry i w dół", "Przewinęłam.", ""):
    sprawdz(p(zdanie, True), None, f"{zdanie or '(cisza)'}: to dla modelu")
for zdanie, ma in (("Niżej.", ("down", 1)), ("No, a wyżej?", ("up", 1)), ("Okej, troszkę niżej.", ("down", .3)), ("Dobra, i do góry.", ("up", 1)), ("Jeszcze trochę.", None), ("Do góry", ("up", 1))):
    sprawdz((p(zdanie, False), p(zdanie, True)), (None, ma), f"„{zdanie}” znaczy przewijanie tylko zaraz po przewijaniu")


# ---- które miejsce w oknie ----
def wezel(rola, ramka, *dzieci): return {"AXRole": rola, "ramka": ramka, "AXChildren": list(dzieci)}


def miejsce(okno):
    drzewo._atrybut = lambda e, co: okno if co == "AXFocusedWindow" else e.get(co)
    drzewo._gdzie, drzewo._aplikacja, drzewo.przedni = lambda e: e["ramka"], lambda pid: {}, lambda: 1
    return DO_PRZEWIJANIA()


DO_PRZEWIJANIA, PRAWDZIWE = drzewo.do_przewijania, (drzewo._atrybut, drzewo._gdzie, drzewo._aplikacja, drzewo.przedni)
pasek, lista = wezel("AXScrollArea", (0, 50, 250, 800)), wezel("AXScrollArea", (250, 50, 300, 800))
tresc = wezel("AXScrollArea", (550, 50, 650, 1900), wezel("AXTable", (550, 50, 650, 5000)))
sprawdz(miejsce(wezel("AXWindow", (0, 0, 1200, 850), wezel("AXGroup", (0, 50, 1200, 800), pasek, lista), tresc)), (550, 50, 650, 800), "poczta: treść listu, a nie lista ani pasek, i tylko tyle, ile jej widać")
sprawdz(miejsce(wezel("AXWindow", (100, 100, 800, 600), wezel("AXGroup", (100, 150, 800, 550), wezel("AXWebArea", (100, 150, 800, 9000))))), (100, 150, 800, 550), "strona w przeglądarce")
sprawdz(miejsce(wezel("AXWindow", (100, 100, 800, 600), wezel("AXGroup", (100, 100, 800, 600)))), (100, 100, 800, 600), "program, który nic nie mówi: środek okna")
drzewo._atrybut, drzewo._gdzie, drzewo._aplikacja, drzewo.przedni = PRAWDZIWE


# ---- przebieg ----
class Strona(Ekran):
    """Długa strona: elementy jadą razem z nią, na końcu nic się nie rusza."""

    def __init__(self, dlugosc=2000, **k):
        super().__init__(*[el(f"Akapit {i}", "AXStaticText", x=300, y=200 + 120 * i) for i in range(12)], aplikacja="Safari", **k)
        self.zostalo, self.przewiniete, self.kursor_na = dlugosc, 0, None

    def przewin_o(self, piksele):
        ile = min(-piksele, self.zostalo) if piksele < 0 else -min(piksele, self.przewiniete)
        self.zostalo, self.przewiniete = self.zostalo - ile, self.przewiniete + ile
        self.elementy = [replace(e, ramka=(e.ramka[0], e.ramka[1] - ile, *e.ramka[2:])) for e in self.elementy]


def powiedz(zdanie, ek, *rundy, pewne=False):
    ek.przewiniecia = []
    rece.przewin = lambda piksele: (ek.przewiniecia.append(piksele), ek.przewin_o(piksele))
    rece.przesun = lambda x, y: setattr(ek, "kursor_na", (x, y))
    drzewo.do_przewijania = lambda *a: (200, 100, 1000, 800)
    odp, _, ile = zadanie(zdanie, ek, *rundy, pewne=pewne)
    return odp, round(sum(ek.przewiniecia)), ile


ek = Strona()
sprawdz(powiedz("Przewiń", ek), (["Przewinęłam niżej."], -640, 0), "„Przewiń”: cztery piąte tego, co widać, bez pytania modelu")
sprawdz(ek.kursor_na, (700, 500), "nad środkiem tego, co w oknie największe")
sprawdz(powiedz("Troszkę niżej", ek), (["Przewinęłam niżej."], -192, 0), "„troszkę niżej” zaraz potem")
sprawdz(powiedz("No, a wyżej", ek), (["Przewinęłam wyżej."], 640, 0), "i z powrotem")
sprawdz(len(ek.przewiniecia) > 3, True, "kawałkami, żeby oko nadążyło")
s.przewijane -= 300
sprawdz(powiedz("Niżej", ek, "= Niżej, czyli gdzie?")[2], 1, "po pięciu minutach samo „niżej” znów jest dla modelu")

ek = Strona(dlugosc=0)
odp, _, ile = powiedz("Przewiń w dół", ek, "= To już koniec strony.")
sprawdz((odp, ile), (["To już koniec strony."], 1), "na końcu strony nic się nie rusza: mówi to model")
sprawdz("nic się nie przesunęło" in tekst(0), True, "   i wie, co już było", tekst(0))
sprawdz([d.numer for d in s.dosw.baza.drogi()], [], "z przewijania nie powstaje droga")

# ---- w trakcie zdania ----
s.dialog.clear()
s.drzewo, s.skacze, s.podejsc, s.dosc.value = Strona(), True, 0, 0
s.uslysz_poczatek("Przewiń", True)
sprawdz((s.dosc.value, s.proba), (0, None), "„Przewiń” i oddech: może paść jeszcze „do pierwszego testu”")
s.uslysz_poczatek("Przewiń", True, cicho=True)
sprawdz(s.dosc.value > 0, True, "po pół sekundy ciszy już nie czeka")
s.skacze = False

print("BŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))
