"""Dwie osobne zgody macOS, dostępność i nagrywanie ekranu: cofnięta w trakcie pracy psuje tylko swoją drogę, i to po cichu. Owlhands ma to powiedzieć, zamiast
klikać w próżnię („słyszała mnie i nic nie zrobiła”). Prawdziwych zgód tego Maca test nie zmienia, tylko raz o nie pyta."""
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import uprawnienia  # noqa: E402

PRAWDZIWE = uprawnienia.stan   # zanim atrapa odpowie za macOS
from przebieg import BLEDY, atrapa, s, sprawdz, tekst, zadanie  # noqa: E402, I001
from udawany_ekran import Ekran, el  # noqa: E402

import aplikacje  # noqa: E402
import oko  # noqa: E402
from uprawnienia import Stan  # noqa: E402

# ---- co widać w dzienniku i w notchu ----
sprawdz(uprawnienia.opis(Stan(True, False)), "dostępność jest, nagrywanie ekranu BRAK", "dziennik podaje obie zgody osobno")
sprawdz(uprawnienia.opis(Stan(None, None)), "dostępność nie wiadomo, nagrywanie ekranu nie wiadomo", "nieudane sprawdzenie to jeszcze nie brak zgody")
sprawdz([uprawnienia.zdanie(x) for x in (Stan(True, True), Stan(None, None), Stan(True, None))], ["", "", ""], "gdy żadnej na pewno nie brakuje, Owlhands milczy")
for stan, ma in ((Stan(False, True), (True, False)), (Stan(True, False), (False, True)), (Stan(False, False), (True, True))):
    z = uprawnienia.zdanie(stan)
    sprawdz(("Dostępność" in z, "Nagrywanie ekranu" in z), ma, f"mówi dokładnie o tym, czego brakuje: {uprawnienia.opis(stan)}", z)

# ---- prawdziwe pytanie do macOS, w świeżym procesie ----
od, stan = time.time(), PRAWDZIWE()
sprawdz(([type(x) for x in stan], time.time() - od < 3), ([bool, bool], True), "świeży proces odpowiada o obu zgodach i nie wstrzymuje startu", (stan, time.time() - od))
python, sys.executable = sys.executable, "/nie/ma/pythona"
sprawdz(PRAWDZIWE(), Stan(None, None), "bez odpowiedzi: nie wiadomo")
sys.executable = python


# ---- ręce bez dostępności ----
def okno(): return Ekran(el("Zapisz", x=100, y=100), aplikacja="Edytor")


for linia in ("klik „Zapisz”", "klik 110 110", "skrót cmd+s", "pisz abc"):
    uprawnienia.dostepnosc = lambda: False
    e = okno()
    odp, _, _ = zadanie("zapisz to w edytorze", e, linia, "= Nie mogę klikać.")
    sprawdz((e.dziennik, "Dostępność" in tekst(1), odp), ([], True, ["Nie mogę klikać."]), f"bez dostępności „{linia}” nie idzie w próżnię, a model wie dlaczego", tekst(1))
uprawnienia.dostepnosc = lambda: True
e = okno()
zadanie("zapisz to w edytorze", e, "klik „Zapisz”", "= Zapisane.")
sprawdz(bool(e.dziennik) and "Dostępność" not in tekst(1), True, "po włączeniu zgody klika od razu, bez restartu", (e.dziennik, tekst(1)))

uprawnienia.dostepnosc = lambda: False
try:
    s.zgoda_dla_sdk(NS(zaczete=0, czemu_nie="", stop=NS(is_set=lambda: False)), None, NS(member="left_click", input=NS()))
    wynik = "przeszło"
except atrapa.sowa2.ToolError as b:
    wynik = str(b)
sprawdz("Dostępność" in wynik, True, "z kluczem API, gdzie ręce prowadzi SDK, tak samo", wynik)
uprawnienia.dostepnosc = lambda: True


# ---- agenci w tle pytają o to samo, zanim zaczną klikać w oknach ----
aplikacje.tlo.dostepne = lambda: True
powody = []
for stan in (Stan(False, True), Stan(True, False), Stan(True, True), Stan(None, None)):
    uprawnienia.stan = lambda stan=stan: stan
    powody.append(aplikacje.czego_brakuje())
sprawdz(("Dostępność" in powody[0], "nagrywanie ekranu" in powody[1], powody[2:]), (True, True, ["", ""]), "agent wie, której zgody brakuje, i nie odmawia, gdy tylko nie udało się sprawdzić", powody)


# ---- oczy bez nagrywania ekranu ----
def slepe(*a, **k): raise oko.BrakObrazu("ScreenCaptureKit: odmowa")


klatka, s.oko.klatka = s.oko.klatka, slepe
for jest, ma in ((False, "Nagrywanie ekranu"), (True, "Powtórz za chwilę"), (None, "Powtórz za chwilę")):
    uprawnienia.ekran = lambda jest=jest: jest
    odp, _, _ = zadanie("co tu widać", okno(), "= Nic.")
    sprawdz(len(odp) == 1 and ma in odp[0].replace("\xa0", " "), True, f"brak obrazu, zgoda na ekran: {jest}", odp)
s.oko.klatka = klatka

# Bez zgody screencapture może oddać samą tapetę. Lepiej nie mieć obrazu niż klikać według pustego biurka.
o, zapasowe = oko.Oko.__new__(oko.Oko), []
o.zaciete_do, o._zapasowo, o._filtr = 0.0, lambda *a: zapasowe.append(1) or "tapeta", slepe
m = NS(podlaczony=True, id=1)
uprawnienia.ekran = lambda: False
try:
    wynik = o._zrob(m, None)
except oko.BrakObrazu:
    wynik = "brak"
sprawdz((wynik, zapasowe, o.zaciete_do), ("brak", [], 0.0), "bez zgody na ekran nie ma zrzutu zapasową drogą")
uprawnienia.ekran = lambda: True
sprawdz((o._zrob(m, None), len(zapasowe)), ("tapeta", 1), "a gdy zgoda jest i tylko się zacięło, zapasowa droga działa jak dotąd")

print("\nBŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))
