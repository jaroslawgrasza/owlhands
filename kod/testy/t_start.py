"""Start z wyciszonym mikrofonem: ucho może się nie zgłosić godzinami, a reszta Sowy ma działać od razu. Bez pętli AppKit
frontmostApplication() pokazuje do końca program z chwili startu, a każde otwarcie aplikacji czeka pełne trzy sekundy (23.12.2026, rozmowa na głos)."""
import os
import sys
import threading
import time
from argparse import Namespace
from types import SimpleNamespace as NS

from atrapa import sowa2

BLEDY, obroty, zamykanie, mowi = [], [], [], []


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:700]}"))
    if not warunek:
        BLEDY.append(opis)


def nic(*a, **k): return None


sowa2.Foundation = NS(NSRunLoop=NS(mainRunLoop=lambda: NS(runMode_beforeDate_=lambda tryb, do: (obroty.append(time.time()), time.sleep(0.02)))),
                      NSDefaultRunLoopMode="", NSDate=NS(dateWithTimeIntervalSinceNow_=lambda s: s))
praca, patrzyla = [], []


def dyzur_padl(): raise OSError("dyżur nie wstał")   # tak samo jak telefon: bez niego Owlhands ma wstać


class Sowa:
    def __init__(self, arg):
        self.na_glos, self.kamera, self.agenci = NS(slady=NS(usun=nic), wylacz=lambda: zamykanie.append("rozmowa")), NS(wylacz=nic), NS(zamknij=lambda: zamykanie.append("agenci"))
        self.dyzury = NS(wznow=dyzur_padl, w_tle=nic, zamknij=lambda: zamykanie.append("dyżury"))
        self.refleks = NS(zamknij=dyzur_padl)
        self.przestan = lambda: zamykanie.append("zadanie")
        self.oko, self.przez_api, self.wyciszona, self.pokaz = NS(rozmiar=(1, 1)), False, NS(value=True), nic
        self.ucho_gotowe, self.sesje, self.zegar = threading.Event(), NS(w_tle=nic), nic
        self.pasek, self.czuwa, self.od_paska, self.powiedz_o_przerwanych = None, False, nic, nic
        self.telefon, self.sluchacz, self.odpowiedz = None, nic, lambda tekst: mowi.append((time.time(), tekst))
        self.widzi = NS(w_tle=lambda koniec: (patrzyla.append(time.time()), koniec.wait(), time.sleep(.1), zamykanie.append("podgląd ekranu")))
        self.czekanie = NS(w_tle=lambda koniec: (patrzyla.append(time.time()), koniec.wait(), time.sleep(.3), zamykanie.append("czekanie na zmianę")))
        self.slowa = NS(w_tle=nic, pamiec=None, lista=[])
        self.dosw = self.ciaglosc = self.mozg = self.wyspa = None
        self.moze_wstac = lambda: False   # nikt nie zmienia języka
        threading.Timer(0.8, self.ucho_gotowe.set).start()   # ktoś włącza mikrofon dopiero po chwili

    def petla(self):
        praca.append(time.time())
        time.sleep(1.2)


sowa2.Sowa2, sowa2.pilnuj_ucha = Sowa, lambda sowa, plik, koniec: (koniec.wait(), zamykanie.append("ucho"))
sowa2.kamera.zbuduj = sowa2.rozmowa_mod.zbuduj = sowa2.pasek.uruchom_ikone = nic   # prawdziwej ikony test nie rusza
sowa2.pasek.Pasek = lambda *a: NS(start=lambda: NS(oglos=nic, zamknij=nic))


def telefon_padl(*a, **k): raise OSError("telefon nie wstał")


sowa2.telefon.Telefon = telefon_padl   # najgorszy przypadek: Sowa ma wstać i bez niego
os.environ["SONIOX_API_KEY"] = "x"
sowa2.uprawnienia.stan = lambda: sowa2.uprawnienia.Stan(False, True)   # zgodę cofnięto, gdy nie działała, a wstała bez Owlhands.app
od = time.time()
sowa2.uruchom(Namespace(tekst=None, model="", effort="", szybko=False), sowa2.DZIENNIK / "zapis" / "x.log")
sprawdz(sum(t < od + 0.7 for t in obroty) > 5, "pętla AppKit kręci się, zanim ucho się zgłosi", [round(t - od, 2) for t in obroty[:5]])
sprawdz(praca and praca[0] < od + 0.7, "wieści od agentów i rozmowa na głos też na nie nie czekają", [round(t - od, 2) for t in praca])
sprawdz(len(mowi) == 1 and mowi[0][0] < od + 0.7 and "Dostępność" in mowi[0][1], "o braku zgody macOS mówi, zanim ucho się zgłosi i padnie pierwsze polecenie", mowi)

# Sprzątanie trwa kilka sekund, a silnik i notch dostają od Sowa.app ten sam sygnał co Sowa. Zadanie, które wtedy trwa, nie może w tym czasie klikać.
sprawdz(zamykanie == ["zadanie", "ucho", "podgląd ekranu", "czekanie na zmianę", "rozmowa", "dyżury", "agenci"], "przy zamykaniu najpierw staje zadanie, a na zamknięcie obu podglądów ekranu Sowa czeka", zamykanie)
sprawdz(len(patrzyla) == 2 and max(patrzyla) < od + 0.7, "stałe widzenie ekranu i czekanie na zmianę ruszają razem z resztą", patrzyla)

print("\nBŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))
