"""Refleks bez limitu czasu i bez reguły „trzy poprawki”: ile wolno mu pracować i kiedy program każe zmienić sposób.
Prawdziwy nadzorca i piaskownica, a okno, ręce i model na niby. Nic nie patrzy na ekran i nic nie dotyka Maca."""
import os
import sys
import time
from collections import deque
from pathlib import Path
from types import SimpleNamespace

os.environ["SOWA_OKO"] = "/nie/ma"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from udawany_refleks import OKNO, podstaw  # noqa: E402

from atrapa import czekaj, sowa2, zbuduj  # noqa: E402

import refleks  # noqa: E402
import refleks_rece  # noqa: E402

BLEDY = []
podstaw(refleks)


def sprawdz(jest, ma, opis, co=""):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis + (f"   {str(co)[:900]}" if jest != ma and co else ""), flush=True)
    if jest != ma:
        BLEDY.append(opis)


# ---- ile wolno pracować ----
sprawdz([refleks.czas_pracy(x) for x in (None, 0, 30, 0.2, 7200)], [60.0, 604800.0, 30.0, 1.0, 7200.0], "bez podania minuta, zero to do odwołania, a dwie godziny to dwie godziny")
sprawdz("trzy poprawki" in refleks.OPIS, False, "instrukcja nie każe kończyć po trzech poprawkach")
sprawdz(refleks.PODGLAD_S[-1] >= 300 and refleks.PODGLAD_S[:5] == (8.0, 15.0, 30.0, 45.0, 60.0), True, "na początku patrzy gęsto, a przy długiej grze co pięć minut")

r_ = refleks.Refleks.__new__(refleks.Refleks)
r_.patrzyl = 0
r_.co_ile, r_.limit = 0, 60.0
krotko = r_._kiedy_patrzy()
r_.limit = refleks.czas_pracy(0)
bez = r_._kiedy_patrzy()
r_.limit = refleks.czas_pracy(36000)
sprawdz((krotko, bez, r_._kiedy_patrzy()), (None, refleks.PODGLAD_S[-1], refleks.PODGLAD_S[-1]), "„nie zaglądaj” działa w krótkiej grze, a bez limitu czasu model i tak zerka co pięć minut")

# ---- zgoda na coś nieodwracalnego nie czeka godzinami, a uczciwy licznik może liczyć do woli ----
zapiski = []


def za_zgoda(po_ilu):
    n = SimpleNamespace(p=SimpleNamespace(zgoda=True, zgoda_od=time.time() - po_ilu), _zanotuj=lambda *a: zapiski.append(a))
    try:
        refleks_rece.Nadzor._za_zgoda(n, "Kup", "nie wolno")
    except refleks_rece.Zle as b:
        return str(b)
    return n.p.zgoda


sprawdz((za_zgoda(599), "minęła" in str(za_zgoda(601)), "minęła" in str(za_zgoda(-60))), (False, True, True), "zgoda jest na raz i na dziesięć minut, także gdy Mac w tym czasie spał albo cofnięto zegar")


def liczy(co_ile, ile):
    zegar = iter(range(ile + 1))
    n = SimpleNamespace(p=SimpleNamespace(zdarzenia=[], start=0.0, d={}, odebrane=deque(maxlen=20000), t=lambda: next(zegar) * co_ile), oko=None)
    try:
        for i in range(ile):
            refleks_rece.Nadzor._zdarzenie(n, 0, 1 + i * 100, "moneta", 1.0, None, None, None, None)
    except refleks_rece.Zle:
        return "za często"
    return len(n.p.zdarzenia)


sprawdz((liczy(1, 25_000), liczy(1 / 60, 25_000)), (25_000, "za często"), "moneta co sekundę przez siedem godzin jest w porządku, a sześćdziesiąt na sekundę to błąd w programie, choćby podawał inny czas")

# ---- miara ----
def wyniki(*p, starych=0): return {"proby": [[{}, x] for x in [99] * starych + list(p)], "nowych_prob": len(p)}  # noqa: E302, E704


def ciag(punkty):
    m, co = refleks.Miara(), []
    for p in punkty:
        if p is not None:
            m.punkty(wyniki(p))
        co.append(m.nowy_program())
    return co


sprawdz(any(ciag(range(1, 30))), False, "coraz lepiej: nic nie mówi, choćby było trzydzieści programów")
c = ciag([10] + [5] * 15)
sprawdz([i for i, t in enumerate(c) if t], [5, 10, 15], "pięć programów z rzędu bez poprawy: zmień sposób")
sprawdz(["zmień sposób" in c[5], "zmień sposób" in c[10], "zapytaj" in c[15]], [True] * 3, "a po trzech sposobach zapytaj", c[15])
sprawdz([i for i, t in enumerate(ciag([10, 5, 5, 5, 5, 11, 5, 5, 5, 5, 5])) if t], [10], "lepszy wynik zaczyna liczenie od nowa")
sprawdz(any(ciag([None] * 40)), False, "program bez wyniku ocenia model, a nie program")
m = refleks.Miara()
m.punkty(wyniki(3, 8, 5, starych=4))
m.punkty(wyniki(3, 8, 5, 6, starych=4))
m.nowy_program()
sprawdz(m.najlepszy, 8.0, "liczą się próby tego programu, bez odziedziczonych, a dwa raporty z tego samego to nadal on")
sprawdz(refleks.Miara().nowy_program(), "", "pierwszy program nie ma się z czym porównać")

# ---- cała Owlhands: model poprawia, a wynik stoi ----
s = zbuduj()
s.arg.na_sucho = False
r, m = s.refleks, s.mozg
kolejka = r.zdarzenia.put
r.zdarzenia.put = lambda zd: None if zd["t"] == "ruch" else kolejka(zd)
sowa2.Pulpit.uspokoj = lambda self, *a, **k: False
OBSZAR = [round(v / (1728 / 1463)) for v in (150, 140, 550, 440)]
refleks.tlo._lista_okien = lambda: [{"kCGWindowNumber": 7, "kCGWindowOwnerPID": 1, "kCGWindowBounds": dict(zip(("X", "Y", "Width", "Height"), OKNO)), "kCGWindowLayer": 0,
                                        "kCGWindowOwnerName": "Safari", "kCGWindowAlpha": 1}]
refleks.tlo.przedni_pid = lambda: 1
GRA = 'n = nastaw("skok", 5, 1, 9)\nczekaj(.05)\nwynik(7)\nkoniec("7 punktów, wersja 0")'


def ref(**d): return ("narz", "refleks", d)


wiadomosci = [[ref(program=GRA, obszar=OBSZAR)]] + [[ref(zmiany=[{"stare": f"wersja {i}", "nowe": f"wersja {i + 1}"}])] for i in range(6)] + [[("tekst", "Koniec.")]]
m.scenariusz[:], m.wyniki[:] = [wiadomosci], []
s.ucho.put(("tekst", "Sowa, zagraj w to.", time.time(), 0.3, 1.0))
czekaj(lambda: s.zadanie is not None, 2)
czekaj(lambda: s.zadanie is None and s.proba is None and not m.zamek.locked(), 40)
w = [x[2] for x in m.wyniki]
sprawdz((len(w), [i for i, t in enumerate(w) if "zmień sposób" in t]), (7, [6]), "model dowiaduje się o tym przy szóstej poprawce, która nic nie dała", w)
z = r.zadanie
nowa = r.dla_nowej(z)
sprawdz((r.program in nowa, "najlepszy wynik 7" in nowa, "już nie gra" in nowa, r.dla_nowej(object())), (True, True, True, ""), "nowa rozmowa dostaje treść programu i wynik, a program z innego zadania zostaje w domu", nowa)
r.zamknij()

print("BŁĘDY:", BLEDY or "brak", flush=True)
os._exit(bool(BLEDY))
