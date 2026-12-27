"""Tempo podane przez użytkownika. 23.12.2026: „Przeklikuj się powoli do tyłu ze screenami, tak, 3-4 sekundy na screen”, a Sowa klikała co 1,6 s, bo „czekaj”
kończy się, gdy tylko ekran stanie. Do tego jego „o, ten!” w trakcie takiego przeglądania docierało do modelu dopiero po ostatnim kliknięciu serii."""
import os
import time

from przebieg import BLEDY, linie, s, sprawdz, tekst, zadanie
from udawany_ekran import Ekran, el

sprawdz([linie.rozbierz(l) for l in ("pauza 3", "pauza 2,5 s", "pauza 4 sekundy")], [("pauza", {"duration": x}) for x in (3.0, 2.5, 4.0)], "zapis pauzy")
sprawdz([linie.zapisz(*linie.rozbierz(l)) for l in ("pauza 3", "pauza 2,5")], ["pauza 3", "pauza 2.5"], "i z powrotem")
sprawdz(linie.rozbierz("Pauza w filmie trwa 3 minuty."), None, "zdanie o pauzie to nie pauza")


class Zdjecia(Ekran):
    """Przeglądarka zdjęć: „Poprzednie” zostaje w miejscu, zmienia się tylko numer."""
    def klik(self, *a, **k):
        super().klik(*a, **k)
        self.kiedy.append(time.time())
        self.jest("Numer").wartosc = str(320 - len(self.kiedy))


def zdjecia():
    ek = Zdjecia(el("Poprzednie", x=100, y=400), el("Numer", "AXStaticText", x=600, y=40, wartosc="320"), aplikacja="Podgląd")
    ek.kiedy = []
    return ek


def odstepy(ek): return [round(b - a, 2) for a, b in zip(ek.kiedy, ek.kiedy[1:])]


SERIA = "klik „Poprzednie”\npauza 0.6\nklik „Poprzednie”\npauza 0.6\nklik „Poprzednie”\n= Cofnęłam się o trzy zdjęcia."

ek = zdjecia()
zadanie("Cofaj się powoli.", ek, SERIA, "OK")
sprawdz((len(ek.kiedy), all(0.6 <= o <= 0.95 for o in odstepy(ek))), (3, True), f"każde zdjęcie stoi tyle, ile kazał użytkownik: {odstepy(ek)}")

ek = zdjecia()
odp, _, pytan = zadanie("Cofaj się powoli.", ek, SERIA.replace("0.6", "4"), "= To jest zdjęcie 319.",
                        w_trakcie=lambda z: (time.sleep(0.5), z.dopiski.append("o, ten, co to jest")))
sprawdz((len(ek.kiedy), odp), (1, ["To jest zdjęcie 319."]), "słowa w trakcie pauzy zatrzymują serię od razu")
sprawdz(("o, ten, co to jest" in tekst(1), "BŁĄD" in tekst(1)), (True, False), "model dostaje je razem z wiadomością, że reszty nie zrobił")

ek = zdjecia()
t = time.time()
zadanie("Cofaj się powoli.", ek, SERIA.replace("0.6", "8"), "OK", w_trakcie=lambda z: (time.sleep(0.4), s.przerwij(z, "„stop”")))
sprawdz((len(ek.kiedy), time.time() - t < 2), (1, True), "„stop” działa też w środku pauzy")

ek = zdjecia()
odp, _, _ = zadanie("Poczekaj chwilę.", ek, "czekaj 9\n= Już.", "OK")
sprawdz(("BŁĄD" in tekst(1), odp), (False, ["Już."]), "za długie „czekaj” to krótsze czekanie, a nie błąd i stracona tura")

print("\nBŁĘDY:", BLEDY or "brak", flush=True)
os._exit(bool(BLEDY))
