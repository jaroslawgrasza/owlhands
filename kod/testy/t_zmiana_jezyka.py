"""Zmiana języka w notchu: zapisuje się od razu, a Owlhands wstaje od nowa dopiero wtedy, gdy nic przez to nie przepadnie."""
import sys
import time
from types import SimpleNamespace

from atrapa import czekaj, sowa2, zbuduj

import jezyk

BLEDY = []


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:700]}"))
    if not warunek:
        BLEDY.append(opis)


s = zbuduj()
s.udaje_wyspe = True


def pokazane(t): return [x for n, x in s.ekran if n == t]


sprawdz(jezyk.J == "pl", "próba idzie po polsku", jezyk.J)
s.dziupla.pokaz_ustawienia()
sprawdz(pokazane("ustawienia")[-1].get("jezyk") == "pl", "notch wie, który język jest wybrany", pokazane("ustawienia")[-1:])
s.od_wyspy({"t": "ustaw", "co": "jezyk", "v": "klingoński"})
sprawdz(jezyk.zapisany() is None and not s.od_nowa.is_set(), "nieznany język niczego nie zmienia")
s.od_wyspy({"t": "ustaw", "co": "jezyk", "v": "en"})
sprawdz(jezyk.zapisany() == "en" and s.od_nowa.is_set() and s.nic_nie_przepadnie(), "wybór zapisuje się od razu, a wolna Owlhands może wstać", (jezyk.zapisany(), s.od_nowa.is_set()))
sprawdz(pokazane("ustawienia")[-1]["jezyk"] == "en", "notch od razu pokazuje nowy wybór")
s.od_wyspy({"t": "ustaw", "co": "jezyk", "v": "pl"})
sprawdz(jezyk.zapisany() == "pl" and not s.od_nowa.is_set(), "kto się rozmyślił, zostaje bez wstawania od nowa")

s.zadanie = SimpleNamespace(stop=SimpleNamespace(is_set=lambda: False), pytanie=None)
s.ekran.clear()
s.od_wyspy({"t": "ustaw", "co": "jezyk", "v": "es"})
sprawdz(s.od_nowa.is_set() and not s.nic_nie_przepadnie() and any("Zmienię język" in str(x) for x in pokazane("odpowiedz")), "w trakcie zadania czeka i mówi o tym", s.ekran)
s.zadanie = None
sprawdz(s.nic_nie_przepadnie(), "po zadaniu wstaje")
s.zajete_do = time.time() + 30
sprawdz(not s.moze_wstac(), "wynik pracy, w której trakcie kliknął, daje się przeczytać do końca", (s.doczyta, s.zajete_do))
s.od_nowa.clear()
jezyk.zapisz("pl")
s.od_wyspy({"t": "ustaw", "co": "jezyk", "v": "es"})
sprawdz(s.moze_wstac(), "a na starą odpowiedź, przy której sam kliknął, nie czeka")
s.zajete_do = 0.0
for stan, czeka in (("pracuje", True), ("pyta", True), ("czeka", True), ("czuwa", False), ("gotowe", False)):
    s.agenci.agenci = {1: SimpleNamespace(stan=stan)}
    sprawdz(s.nic_nie_przepadnie() is not czeka, f"agent w stanie „{stan}” {'wstrzymuje' if czeka else 'nie wstrzymuje'}")
s.agenci.agenci = {}
s.nieogloszone["x"] = {}
sprawdz(not s.nic_nie_przepadnie(), "wynik agenta, którego nikt jeszcze nie widział, też nie może przepaść")
s.nieogloszone.clear()

s.od_nowa.clear()
jezyk.zapisz("pl")
s.zadanie = SimpleNamespace(stop=SimpleNamespace(is_set=lambda: False), pytanie=object())
s.ekran.clear()
s.od_wyspy({"t": "ustaw", "co": "jezyk", "v": "en"})
sprawdz(s.od_nowa.is_set() and not pokazane("odpowiedz"), "pytania o zgodę nic nie zasłania", s.ekran)
s.zadanie = None

s.od_nowa.clear()
jezyk.zapisz("pl")
s.ekran.clear()
prawdziwe, jezyk.os.replace = jezyk.os.replace, lambda *a: (_ for _ in ()).throw(OSError("dysk pełny"))
s.od_wyspy({"t": "ustaw", "co": "jezyk", "v": "en"})
jezyk.os.replace = prawdziwe
sprawdz(not s.od_nowa.is_set() and jezyk.zapisany() == "pl" and any("Nie udało mi się zapisać języka" in str(x) for x in pokazane("odpowiedz")), "gdy wyboru nie da się zapisać, mówi o tym i zostaje", s.ekran)

exec_ = []
sowa2.os.execv, dawny = (lambda *a: exec_.append(a)), sowa2.os.execv
sowa2.wstan_od_nowa()
sowa2.os.execv = dawny
sprawdz(exec_ and exec_[0][1][1:] == ["-u", *sys.argv] and jezyk.ZMIENNA not in sowa2.os.environ, "wstaje ten sam program, a język bierze z pliku", exec_)

print("\nBŁĘDY:", "; ".join(BLEDY) if BLEDY else "brak")
sys.stdout.flush()
sowa2.os._exit(bool(BLEDY))
