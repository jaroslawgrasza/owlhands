"""Wpisywanie: tyle czekania, ile trzeba, i ani jednego sklejonego zdania.

Stałe przerwy przy pisaniu (0,12 s przed i 0,2 s po) płaciło każde wpisanie, a zajętemu programowi i tak nie wystarczały: tekst, który pokazał się
po 0,3 s, szedł drugi raz przez schowek i stał w polu podwójnie. Tekst dopisany za kropką sklejał się z nią: „telefonie.Wieczorem” (próba z 24.12.2026).
"""
import copy
import os
import sys
import time

from przebieg import BLEDY, s, sowa2, sprawdz, zadanie
from udawany_ekran import Ekran, el

ZDANIE = "Całość ma działać na telefonie."


class Pole(Ekran):
    """Pole, w którym tekst pojawia się po chwili."""
    po_ilu = 0.0

    def przod(self, *a, **k):
        w = super().przod()
        w.elementy = [copy.copy(e) for e in w.elementy]
        return w

    def ma_fokus(self, e): return (self.fokus_na.rola, self.fokus_na.nazwa) == (e.rola, e.nazwa)
    def ten_sam(self, e): return True
    def trafiony(self, e, x, y): return True

    def fokus(self):
        self._czas()
        return super().fokus()

    def pisz(self, tekst, jak="pisz", po_znaku=False, **k):
        if not self.po_ilu:
            return super().pisz(tekst, jak, po_znaku)
        self.dziennik.append((jak, tekst))
        self.za(self.po_ilu, lambda: setattr(self.fokus_na, "wartosc", self.fokus_na.wartosc + tekst))


def pole(wartosc=ZDANIE, rola="AXTextArea", po_ilu=0.0, kursor=None):
    ek = Pole(el("Prompt", rola, x=400, y=700, w=600, h=60, wartosc=wartosc), el("Send", x=1010, y=700), aplikacja="Claude")
    ek.fokus_na, ek.po_ilu, ek.kursor = ek.elementy[0], po_ilu, kursor
    return ek


print("--- odstęp za tym, co już jest w polu")
for opis, ek, linie_, ma in (
        ("cmd+down i pisz", pole(), "skrót cmd+down\npisz Wieczorem świeci.", ZDANIE + " Wieczorem świeci."),
        ("samo pisz, kursor stoi na końcu", pole(), "pisz Wieczorem świeci.", ZDANIE + " Wieczorem świeci."),
        ("wpisz w pole na dłuższy tekst", pole(), "wpisz „Prompt” = Wieczorem świeci.", ZDANIE + " Wieczorem świeci."),
        ("model sam dał odstęp", pole(), "skrót cmd+down\npisz  Wieczorem świeci.", ZDANIE + " Wieczorem świeci."),
        ("pole kończy się nowym wierszem", pole(ZDANIE + "\n"), "pisz Wieczorem", ZDANIE + "\nWieczorem"),
        ("dopisany przecinek", pole("kot"), "pisz , pies", "kot, pies"),
        ("puste pole", pole(""), "pisz Wieczorem", "Wieczorem"),
        ("pole w jednym wierszu", pole("jan", "AXTextField"), "pisz ek", "janek"),
        ("kursor w środku tekstu", pole("abc", kursor=(1, 0)), "pisz Wieczorem", "abcWieczorem"),
        ("zaznaczona całość", pole(), "skrót cmd+a\npisz Wieczorem", "Wieczorem"),
        ("program nie mówi, gdzie stoi kursor", pole("abc", kursor=(None, None)), "pisz Wieczorem", "abcWieczorem"),
        ("nie mówi, ale było cmd+down", pole("abc", kursor=(None, None)), "skrót cmd+down\npisz Wieczorem", "abc Wieczorem")):
    _, _, ile = zadanie("dopisz to", ek, linie_ + "\n= Dopisałam.", "OK", "OK")
    sprawdz((ek.elementy[0].wartosc, ile), (ma, 1 if "Wieczorem" in ma else ile), opis)

print("--- czekanie")
czasy, stare = [], sowa2.Pulpit.type


def mierzone(self, *a):
    t = time.time()
    try:
        return stare(self, *a)
    finally:
        czasy.append(time.time() - t)


sowa2.Pulpit.type = mierzone
for linia in ("pisz Wieczorem świeci.", "wpisz „Prompt” = Wieczorem świeci."):
    czasy.clear()
    for _ in range(5):
        zadanie("dopisz to", pole(), linia + "\n= Dopisałam.", "OK")
    sprawdz(sorted(czasy)[2] < .15, True, f"zwykłe pole ({linia.split()[0]}): bez stałych przerw, jest {sorted(czasy)[2]:.2f} s")
ek = pole(po_ilu=.4)
odp, ak, ile = zadanie("dopisz to", ek, "pisz Wieczorem świeci.\n= Dopisałam.", "OK")
sprawdz((ek.elementy[0].wartosc, [a[0] for a in ak], ile), (ZDANIE + " Wieczorem świeci.", ["pisz"], 1), "zajęty program: tekst po 0,4 s, więc nie idzie drugi raz przez schowek")
ek = pole(po_ilu=60)
_, ak, _ = zadanie("dopisz to", ek, "pisz Wieczorem świeci.\n= Dopisałam.", "= Nie wyszło.")
sprawdz([a[0] for a in ak], ["pisz", "wklej"], "tekst przepadł: druga próba przez schowek jak dotąd")
sowa2.Pulpit.type = stare
print("BŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))
