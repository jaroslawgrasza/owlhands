"""Co zostaje na wyspie: odpowiedź nie znika pod „Klikam…”, a cudze zdanie z pokoju nie zabiera tej, której nikt nie doczytał."""
import os
import sys
import threading
import time
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from atrapa import czekaj, sowa2, zbuduj  # noqa: E402

BLEDY = []
s = zbuduj()
m = s.mozg


def sprawdz(jest, ma, opis, co=""):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis + (f"   {co}" if jest != ma and co else ""), flush=True)
    if jest != ma:
        BLEDY.append(opis)


def bezczynna(): return s.zadanie is None and s.proba is None and s.teksty.empty() and s.ucho.empty() and not m.zamek.locked()
def cisza(ile=8): return czekaj(lambda: bezczynna() and (time.sleep(0.05) or bezczynna()), ile)
def klik(x=100, y=100): return ("narz", "left_click", {"x": x, "y": y})
def na_wierzchu(): return [(t, d.get("tekst", "").replace("\xa0", " ")) for t, d in s.ekran if t in ("slyszy", "dziala", "odpowiedz", "spoczynek", "cisza")][-1]


def proba(zdanie, *tury):
    cisza()
    m.scenariusz[:], m.wyslane[:], m.wyniki[:], s.ekran[:] = list(tury), [], [], []
    s.przypisy.clear()
    s.dialog.clear()
    s.zajete_do = 0
    s.ucho.put(("tekst", zdanie, time.time(), 0.3, 0.5))
    czekaj(lambda: s.ekran and bezczynna() and (time.sleep(0.05) or bezczynna()), 8)


# ---- jeszcze jedna akcja po odpowiedzi ----
proba("Sowa, zatrzymaj film.", [[("narz", "screenshot", {}), ("narz", "zakoncz", {"odpowiedz": "Zatrzymałam film."})], [klik()], [("tekst", "OK")]])
sprawdz(na_wierzchu(), ("odpowiedz", "Zatrzymałam film."), "po jeszcze jednym kliku odpowiedź wraca na wierzch", s.ekran)
proba("Sowa, zatrzymaj film.", [[("narz", "screenshot", {}), ("narz", "zakoncz", {"odpowiedz": "Zatrzymałam film."})], [klik()], [("tekst", "Jednak się nie zatrzymał, film nie reaguje.")]])
sprawdz(na_wierzchu(), ("odpowiedz", "Jednak się nie zatrzymał, film nie reaguje."), "a gdy model się poprawia, widać poprawkę", s.ekran)
proba("Sowa, zatrzymaj film.", [[klik()], [("tekst", "Zatrzymałam film.")]])
sprawdz(na_wierzchu(), ("odpowiedz", "Zatrzymałam film."), "zwykłe zadanie jak dotąd", s.ekran)

# ---- cudze zdanie ----
DLUGA = ("Według najnowszego CV mieszkasz w Warszawie i studiujesz politologię, a najbardziej pasuje dział Engineering. "
         "Brak tam kraju i planowanego końca studiów, więc te dwa pola zostawiłam puste.")
proba("Sowa, co jest w moim CV?", [[("tekst", DLUGA)]])
czyta_do = s.zajete_do
m.scenariusz[:] = [[[("tekst", "-")]]] * 6
s.ucho.put(("tekst", "30 świadków.", time.time(), 0.3, 0.5))
czekaj(lambda: len(m.scenariusz) < 6 and bezczynna())
cisza()
sprawdz(na_wierzchu(), ("odpowiedz", DLUGA), "odpowiedź, której nikt nie doczytał, wraca po cudzym zdaniu", s.ekran[-4:])
sprawdz(s.zajete_do >= czyta_do, True, "i ma znowu pełny czas na przeczytanie")
s.zajete_do = 0      # doczytana
s.ekran.clear()
s.ucho.put(("tekst", "30 świadków.", time.time(), 0.3, 0.5))
czekaj(lambda: s.ekran)
cisza()
sprawdz(na_wierzchu()[0], "spoczynek", "doczytana już nie wraca", s.ekran[-4:])

# ---- dłuższa odpowiedź po kawałku ----
def odpowiedzi(): return [{**d, "tekst": d["tekst"].replace("\xa0", " ")} for t, d in s.ekran if t == "odpowiedz"]


GDZIE, CALE = "Mieszkasz w Warszawie.", "Mieszkasz w Warszawie. Tak jest w Twoim CV z 14 grudnia."
t = time.time()
proba("Sowa, gdzie mieszkam?", [[("poczatek", GDZIE), ("pauza", 0.4), ("tekst", CALE)]])
sprawdz(odpowiedzi(), [{"tekst": GDZIE, "dalej": True}, {"tekst": CALE}], "pierwsze zdanie od razu, potem całość")
sprawdz([d[2] for d in s.dialog if d[1] == "sowa"], [CALE], "w rozmowie zostaje jedna odpowiedź")
sprawdz(abs(s.zajete_do - sowa2.czas_czytania(CALE) - t) < 0.35, True, "czas na czytanie liczy się od pierwszego zdania", s.zajete_do - sowa2.czas_czytania(CALE) - t)
proba("Sowa, gdzie mieszkam?", [[("poczatek", GDZIE), ("tekst", "Nie mogę tego zrobić.")]])
sprawdz(na_wierzchu(), ("odpowiedz", "Nie mogę tego zrobić."), "gdy koniec jest inny, obowiązuje koniec")
proba("Sowa, gdzie mieszkam?", [[("pauza", 0.3), ("poczatek", GDZIE), ("pauza", 0.3), ("tekst", CALE)]])
s.ekran.clear()
m.scenariusz[:] = [[[("pauza", 0.4), ("poczatek", GDZIE), ("tekst", CALE)]]]
s.ucho.put(("tekst", "Sowa, gdzie mieszkam?", time.time(), 0.3, 0.5))
czekaj(lambda: m.scenariusz == [] and s.zadanie is not None)
s.przerwij(s.zadanie, "stop")
cisza()
sprawdz(odpowiedzi(), [], "po „stop” początek już nie wychodzi", s.ekran)

# podejście, które ruszyło przed końcem zdania
cisza()
for przyjete in (True, False):
    z = sowa2.Zadanie("gdzie mieszkam", time.time(), podejscie=sowa2.skok.Podejscie("gdzie mieszkam", pelne=True))
    s.ekran.clear()
    s.zadanie = z
    s.pokaz_poczatek(z, GDZIE)
    jest = odpowiedzi()
    z.przyjete = przyjete
    s.pokaz_poczatek(z)
    sprawdz((jest, odpowiedzi()), ([], [{"tekst": GDZIE, "dalej": True}] if przyjete else []), f"zdanie jeszcze trwa: początek czeka na przyjęcie ({przyjete})")
    s.zadanie = None

# ---- nowa wyspa ----
odnowione = []
o = types.SimpleNamespace(widzi=types.SimpleNamespace(od_nowa=lambda: odnowione.append(1)), czekanie=types.SimpleNamespace(od_nowa=lambda: odnowione.append(2)), oko=types.SimpleNamespace(pomin_pid=1, filtry={1: "stary filtr"}), zamek=threading.RLock(), pytanie_agenta=None, zadanie=None, widgety=types.SimpleNamespace(wznow=lambda: None))
if hasattr(sowa2.Sowa2, "nowa_wyspa"):
    sowa2.Sowa2.nowa_wyspa(o, 77)
sprawdz((o.oko.pomin_pid, o.oko.filtry), (77, {}), "gdy wyspa wstała od nowa, dalej nie widać jej na zrzutach dla modelu")
sprawdz(odnowione, [1, 2], "ani na podglądzie ekranu, ani przy czekaniu na zmianę")

# ---- znaczki ----
s.ekran.clear()
s.odpowiedz("Raport jest w `raport.md`, źródło: https://www.sekurak.pl/wyciek?x=1.")
sprawdz(na_wierzchu(), ("odpowiedz", "Raport jest w raport.md, źródło: sekurak.pl."), "bez znaczników i długich adresów")
sprawdz("https://www.sekurak.pl" in s.dialog[-1][2], True, "a model pamięta całość")

print("BŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))
