"""Tekst wpisany w pole sprawdzamy na miejscu: gdy w polu widać to, co miało być, model nie ogląda tego drugi raz.

W dzienniku z 23-24.12.2026 powodem drugiego pytania było 13 razy „nie wiadomo, w co trafiła akcja”, z tego 10 razy po wpisaniu tekstu, który doszedł.
"""
import copy
import os
import sys

from przebieg import BLEDY, s, sprawdz, zadanie
from udawany_ekran import Ekran, el


class Zdjecia(Ekran):
    """Odczyt to zdjęcie z tamtej chwili, jak w prawdziwym drzewie, a nie okno na te same obiekty."""
    gubi = zmienia = None          # co program robi z wpisanym tekstem
    zegar = False                  # coś na ekranie rusza się samo

    def przod(self, *a, **k):
        w = super().przod()
        w.elementy = [copy.copy(e) for e in w.elementy]
        if self.zegar:
            w.elementy.append(el(f"0:{self.odczyty % 60:02d}", "AXStaticText", 900, 900))
        return w

    def ma_fokus(self, e):         # odczyt oddaje kopie, więc po nazwie i roli
        f = self.fokus_na
        return None if f is None else (f.rola, f.nazwa) == (e.rola, e.nazwa)

    def ten_sam(self, e): return True
    def trafiony(self, e, x, y): return True

    def pisz(self, tekst, jak="pisz", po_znaku=False, **k):
        if self.gubi:
            self.dziennik.append((jak, tekst))
            return
        stare = self.fokus_na.wartosc if self.fokus_na is not None else None
        super().pisz(tekst, jak, po_znaku)
        if self.zmienia and self.fokus_na is not None:
            self.fokus_na.wartosc = self.zmienia(stare, self.fokus_na.wartosc)


def okno(wartosc="stary tekst", fokus=True, gubi=None, zmienia=None, zegar=False, bez_zaznaczania=False):
    ek = Zdjecia(el("Prompt", "AXTextArea", x=400, y=700, w=600, h=60, wartosc=wartosc), el("Send", x=1010, y=700), el("New session", x=20, y=100),
                 el("Szukaj", "AXTextField", x=20, y=60, w=200, wartosc=""), aplikacja="Claude")
    ek.fokus_na, ek.gubi, ek.zmienia, ek.zegar = ek.elementy[0] if fokus else ek.elementy[3], gubi, zmienia, zegar
    if bez_zaznaczania:
        ek.klawisze = lambda nazwy: ek.dziennik.append(("skrót", "+".join(nazwy)))
    return ek


def tur(ek, linie_): return zadanie("napisz to", ek, linie_, "OK", "OK")[2]


STRONA = "pisz Zrób stronę o regulaminach\n= Wpisałam."
print("--- tekst doszedł i widać go w polu: jedno pytanie do modelu")
for opis, ek, linie_ in (
        ("klik w pole, w którym kursor już był, cmd+a, pisz", okno(), "klik „Prompt”\nskrót cmd+a\n" + STRONA),
        ("klik w inne pole, cmd+a, pisz", okno(fokus=False), "klik „Prompt”\nskrót cmd+a\n" + STRONA),
        ("cmd+a, pisz", okno(), "skrót cmd+a\n" + STRONA),
        ("cmd+A zapisane inaczej", okno(), "skrót Command+A\n" + STRONA),
        ("klik w pole, cmd+down, pisz", okno(), "klik „Prompt”\nskrót cmd+down\npisz  i jeszcze research\n= Dopisałam."),
        ("cmd+down, pisz", okno(), "skrót cmd+down\npisz  i jeszcze research\n= Dopisałam."),
        ("klik w pole, pisz", okno(), "klik „Prompt”\npisz  i jeszcze research\n= Dopisałam."),
        ("samo pisz", okno(), "pisz  i jeszcze research\n= Dopisałam."),
        ("cmd+a, pisz, a obok tyka zegar", okno(zegar=True), "skrót cmd+a\n" + STRONA)):
    sprawdz((tur(ek, linie_), "regulaminach" in ek.elementy[0].wartosc or "research" in ek.elementy[0].wartosc), (1, True), opis)

for opis, ek, linie_ in (
        ("wpisz w pole po nazwie, tekst w dwóch wierszach", okno(), "wpisz „Prompt” = Pierwszy wiersz\\nresearch\n= Wpisałam."),
        ("pisz w dwóch wierszach", okno(), "klik „Prompt”\npisz  pierwszy wiersz\\nresearch\n= Wpisałam.")):
    s_potwierdz, s.potwierdz = s.potwierdz, lambda *a, **k: True   # o Enter w środku tekstu Sowa pyta osobno (t_bezpieczne)
    sprawdz((tur(ek, linie_), ek.elementy[0].wartosc.endswith("wiersz\nresearch")), (1, True), opis)
    s.potwierdz = s_potwierdz

print("--- tu model ma spojrzeć")
for opis, ek, linie_ in (
        ("cmd+a nic nie zaznaczyło, tekst jest dopisany do starego", okno(bez_zaznaczania=True), "klik „Prompt”\nskrót cmd+a\n" + STRONA),
        ("to samo, gdy obok tyka zegar", okno(bez_zaznaczania=True, zegar=True), "klik „Prompt”\nskrót cmd+a\n" + STRONA),
        ("autouzupełnianie zmieniło literę", okno(zmienia=lambda stare, nowe: "Zrób strona o regulaminach"), "klik „Prompt”\nskrót cmd+a\n" + STRONA),
        ("program zgubił tekst, a taki sam był już w polu", okno("Cena 20", gubi=True), "pisz 20\n= Dopisałam 20."),
        ("program nie mówi, co jest w polu", okno(None, gubi=True), "klik „Prompt”\n" + STRONA),
        ("wcześniejszy klik nic nie zmienił", okno(), "klik „New session”\nklik „Prompt”\nskrót cmd+a\n" + STRONA),
        ("po tekście jest jeszcze Enter", okno(), "klik „Prompt”\nskrót cmd+a\npisz Zrób stronę\nskrót return\n= Wysłałam."),
        ("wpisz po nazwie, a tekst stanął na początku", okno(zmienia=lambda stare, nowe: "Zrób stronę" + stare), "wpisz „Prompt” = Zrób stronę\n= Dopisałam."),
        ("cmd+down nie zadziałało, tekst stoi na początku", okno(zmienia=lambda stare, nowe: "Zrób stronę" + stare), "skrót cmd+down\npisz Zrób stronę\n= Dopisałam.")):
    sprawdz(tur(ek, linie_), 2, opis)

print("--- klik współrzędnymi, który model już obejrzał, nie psuje sprawdzania do końca zadania")
ek = okno()
ek.dodaj(el("Karta", x=100, y=100))
ek.skutki["Karta"] = lambda: ek.dodaj(el("Otwarta karta", "AXStaticText", 500, 100))
sprawdz(zadanie("otwórz kartę i napisz", ek, "klik 120 110\n= Otworzyłam kartę.", "klik „Prompt”\nskrót cmd+a\n" + STRONA, "OK", "OK")[2], 2, "tekst w nazwanym polu sprawdzony na miejscu")
print("BŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))
