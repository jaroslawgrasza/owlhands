"""Drugi klik w język, gdy Owlhands już się zamyka: ma wstać od nowa, a nie zniknąć. Prawdziwe uruchom() i zmien_jezyk(), reszta udawana jak w t_start.py."""
import os
import queue
import sys
import threading
import time
from argparse import Namespace
from types import SimpleNamespace as NS

from atrapa import sowa2

import jezyk

BLEDY = []


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:700]}"))
    if not warunek:
        BLEDY.append(opis)


def nic(*a, **k): return None


Prawdziwa = sowa2.Sowa2
sowa2.Foundation = NS(NSRunLoop=NS(mainRunLoop=lambda: NS(runMode_beforeDate_=lambda t, d: time.sleep(0.02))), NSDefaultRunLoopMode="", NSDate=NS(dateWithTimeIntervalSinceNow_=lambda s: s))
KLIKI = []   # (po ilu sekundach, język)


class Sowa:
    zmien_jezyk, nic_nie_przepadnie, moze_wstac = Prawdziwa.zmien_jezyk, Prawdziwa.nic_nie_przepadnie, Prawdziwa.moze_wstac

    def __init__(self, arg):
        self.na_glos, self.kamera = NS(slady=NS(usun=nic), wylacz=nic, trwa=False), NS(wylacz=nic)
        self.agenci = NS(zamknij=lambda: time.sleep(0.8), agenci={})   # prawdziwe zamknięcie czeka na proces
        self.dyzury, self.refleks, self.astra, self.przestan = NS(wznow=nic, w_tle=nic, zamknij=nic), NS(zamknij=nic), NS(zamknij=nic), nic
        self.oko, self.przez_api, self.wyciszona, self.pokaz = NS(rozmiar=(1, 1)), False, NS(value=True), nic
        self.ucho_gotowe, self.sesje, self.zegar = threading.Event(), NS(w_tle=nic), nic
        self.pasek, self.czuwa, self.od_paska, self.powiedz_o_przerwanych, self.telefon, self.sluchacz = None, False, nic, nic, None, nic
        self.widzi, self.czekanie = NS(w_tle=lambda k: k.wait()), NS(w_tle=lambda k: k.wait(), w_uchu=lambda: [])
        self.slowa = NS(w_tle=nic, pamiec=None, lista=[])
        self.dosw = self.ciaglosc = self.mozg = self.wyspa = self.zadanie = self.proba = self.urwane = self.pytanie_agenta = None
        self.teksty, self.wiesci, self.nieogloszone = queue.Queue(), queue.PriorityQueue(), {}
        self.zamek, self.od_nowa, self.doczyta, self.zajete_do = threading.RLock(), threading.Event(), False, 0.0
        self.odpowiedz = nic
        for po, j in KLIKI:
            threading.Timer(po, self.klik, [j]).start()

    def klik(self, j):   # to samo robi dziupla.ustaw
        if j != (jezyk.zapisany() or jezyk.J) and jezyk.zapisz(j):
            self.zmien_jezyk(j)

    def petla(self): time.sleep(30)


sowa2.Sowa2, sowa2.pilnuj_ucha = Sowa, lambda s, p, k: k.wait()
sowa2.kamera.zbuduj = sowa2.rozmowa_mod.zbuduj = sowa2.pasek.uruchom_ikone = nic
sowa2.pasek.Pasek = lambda *a: NS(start=lambda: NS(oglos=nic, zamknij=nic))


def padl(*a, **k): raise OSError("bez telefonu")


sowa2.telefon.Telefon = padl
os.environ["SONIOX_API_KEY"] = "x"
for kliki, opis, jaki in (([(0.4, "en")], "jeden klik", "en"), ([(0.4, "en"), (1.2, "pl")], "drugi klik, gdy już się zamyka", "pl")):
    jezyk.zapisz("pl")
    KLIKI[:] = kliki
    wstaje = sowa2.uruchom(Namespace(tekst=None, model="", effort="", szybko=False), sowa2.DZIENNIK / "zapis" / "x.log")
    time.sleep(0.6)
    sprawdz(wstaje and jezyk.zapisany() == jaki, f"{opis}: wstaje od nowa z językiem, który wybrano na końcu", (wstaje, jezyk.zapisany()))
print("\nBŁĘDY:", "; ".join(BLEDY) if BLEDY else "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))
