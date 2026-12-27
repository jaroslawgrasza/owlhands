"""Uprząż: linie modelu z góry ustalone, prawdziwy Mozg i Wykonawca, podstawiony ekran, na którym klik naprawdę coś zmienia."""
import asyncio
import os
import sys
import time
import types

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mozg import Mozg as PRAWDZIWY  # noqa: E402  (zanim atrapa podstawi swój)

import atrapa  # noqa: E402
import dostepnosc  # noqa: E402
import linie  # noqa: E402
import rece  # noqa: E402
from udawany_ekran import Ekran, el  # noqa: E402

BLEDY = []


def sprawdz(jest, ma, opis, co=""):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis + (f"   {str(co)[:700]}" if jest != ma and co else ""))
    if jest != ma:
        BLEDY.append(opis)


SE = type("StreamEvent", (), {"__init__": lambda s, e: setattr(s, "event", e)})
RM = type("ResultMessage", (), {"is_error": False})
BEZ_SIECI = type("AssistantMessage", (), {"error": "server_error"}), type("ResultMessage", (), {"is_error": True, "result": "API Error: Unable to connect", "subtype": "success"})
LIMIT = type("AssistantMessage", (), {"error": "rate_limit"}), BEZ_SIECI[1]


class Silnik:
    """Rundy to teksty modelu; po każdej zapamiętuje, co dostał. Linia „PAUZA 2”: tyle sekund model myśli i nic nie pisze. „AWARIA”: pada proces silnika,
    „BEZ SIECI” i „LIMIT”: silnik żyje, ale zamiast odpowiedzi przychodzi błąd."""

    def __init__(self): self.rundy, self.pytania, self.kiedy, self.przerwan, self.urwij = [], [], [], 0, None
    async def connect(self): self.polaczen = getattr(self, "polaczen", 0) + 1
    async def disconnect(self): pass

    async def interrupt(self):
        self.przerwan += 1
        if self.urwij:
            self.urwij.set()

    async def query(self, wiad):
        self.urwij = asyncio.Event()
        self.pytania.append([w async for w in wiad][0]["message"]["content"])
        self.kiedy.append(time.time())

    async def receive_response(self):
        yield SE({"type": "message_start", "message": {"usage": {}}})
        for linia in self.rundy.pop(0).splitlines(keepends=True):
            if linia.startswith("AWARIA"):
                raise ConnectionError("proces silnika padł")
            if linia.startswith(("BEZ SIECI", "LIMIT")):
                for m in BEZ_SIECI if linia.startswith("BEZ") else LIMIT:
                    yield m()
                return
            if linia.startswith("PAUZA "):
                try:
                    await asyncio.wait_for(self.urwij.wait(), float(linia[6:]))
                    break
                except TimeoutError:
                    continue
            yield SE({"type": "content_block_delta", "delta": {"type": "text_delta", "text": linia}})
            await asyncio.sleep(0.005)
        yield SE({"type": "content_block_stop"})
        yield SE({"type": "message_stop"})
        yield RM()


sowa2 = atrapa.sowa2
sowa2.mozg_mod.Mozg = PRAWDZIWY
silnik = Silnik()
PRAWDZIWY._silnik = lambda self, narz: silnik
spokoje, USPOKOJ = [], sowa2.Pulpit.uspokoj   # USPOKOJ: prawdziwe czekanie na nieruchomy obraz
sowa2.Pulpit.uspokoj = lambda self, *a, **k: spokoje.append(1) or True
s = atrapa.zbuduj()
s.skacze, s.arg.na_sucho = False, False
s.straznik = lambda z: None


def zadanie(polecenie, ekran, *rundy, w_trakcie=None, pewne=True):
    """Zwraca (odpowiedzi, co zrobiły ręce, ile razy zapytano model)."""
    for n in ("klik", "klawisze", "pisz", "wklej", "prosto"):
        setattr(rece, n, getattr(ekran, n))
    dostepnosc.wprost = ekran.wprost
    dostepnosc.fokus, s.drzewo = ekran.fokus, ekran
    silnik.rundy, silnik.pytania, silnik.kiedy, silnik.przerwan = list(rundy), [], [], 0
    s.dialog.clear()
    spokoje.clear()
    z = s.wykonaj_zadanie(polecenie, time.time(), pewne=pewne)
    if w_trakcie:
        w_trakcie(z)
    if not z.gotowe.wait(12):
        BLEDY.append(f"„{polecenie}” się nie skończyło")
    time.sleep(0.05)
    zadanie.z = z
    return [x[2] for x in s.dialog if x[1] == "sowa"], ekran.dziennik, len(silnik.pytania)


def tekst(i): return " ".join(b.get("text", "") for b in silnik.pytania[i]) if i < len(silnik.pytania) else ""
def obrazy(i): return sum(b["type"] == "image" for b in silnik.pytania[i]) if i < len(silnik.pytania) else -1


