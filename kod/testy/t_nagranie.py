"""Nagranie tego, co gra na Macu: długość, cisza, stop i sprzątanie. Źródło dźwięku jest podstawione, nic nie gra i nic nigdzie nie idzie."""
import sys
import threading
import time
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))
import nagranie  # noqa: E402
from sluch import BrakSluchu  # noqa: E402

BLEDY = []


def sprawdz(jest, ma, opis):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis)
    if jest != ma:
        BLEDY.append(opis)


class Zrodlo:
    """Podaje dźwięk 20 razy szybciej niż naprawdę: glosnosc(ułamek nagrania) mówi, jak głośno jest w danej chwili."""
    zamkniete = 0

    def __init__(self, glosnosc, rusza=True):
        self.probki, self.glosnosc, self.rusza, self.koniec = [], glosnosc, rusza, threading.Event()

    def start(self):
        if not self.rusza:
            raise BrakSluchu("Mac nie oddaje dźwięku.")

        def graj():
            t = 0.0
            while not self.koniec.wait(0.005):
                ile = nagranie.HZ // 10
                self.probki.append((self.glosnosc(t) * np.sin(np.arange(ile) * 0.1)).astype(np.float32))
                t += 0.1
        threading.Thread(target=graj, daemon=True).start()

    def zatrzymaj(self):
        Zrodlo.zamkniete += 1
        self.koniec.set()


def nagraj(glosnosc, sekundy, stop=None, **k):
    z = Zrodlo(glosnosc, **k)
    try:
        return nagranie.nagraj(None, sekundy, stop or threading.Event(), zrodlo=lambda filtr: z)
    except BrakSluchu as b:
        return str(b)


p = nagraj(lambda t: 0.02, 3)
w = wave.open(str(p))
x = np.frombuffer(w.readframes(w.getnframes()), np.int16)
sprawdz((w.getframerate(), w.getnchannels(), w.getsampwidth(), len(x)), (nagranie.HZ, 1, 2, 3 * nagranie.HZ), "plik ma dokładnie tyle sekund, o ile prosił model")
sprawdz(bool(np.abs(x).max() > 20000), True, "cichy odtwarzacz jest podgłośniony, żeby Astra go słyszała")
sprawdz(p.stat().st_mode & 0o077, 0, "nagranie widzi tylko właściciel")
p.unlink()
sprawdz(nagraj(lambda t: 0.0, 9), nagranie.CISZA, "gdy nic nie gra, mówi o tym i nic nie zapisuje")
p = nagraj(lambda t: 0.3 if t > 3 else 0.0, 12)
sprawdz(isinstance(p, Path) and p.is_file(), True, "dźwięk, który odezwie się dopiero po chwili, też się nagrywa")
p.unlink()
t = time.time()
stop = threading.Event()
threading.Timer(0.1, stop.set).start()
sprawdz((nagraj(lambda t: 0.3, 60, stop), time.time() - t < 0.4), (None, True), "stop kończy nagrywanie od razu, bez pliku")
sprawdz(nagraj(lambda t: 0.3, 3, rusza=False), "Mac nie oddaje dźwięku.", "brak dostępu do dźwięku: zdanie dla użytkownika")
zwrot = []
nagranie._poczekaj(lambda koniec: zwrot.append(koniec(None)))
sprawdz(zwrot, [None], "odpowiedź dla macOS nic nie zwraca: inna wartość zamyka cały program")
sprawdz(Zrodlo.zamkniete, 5, "strumień zawsze jest zamykany")
sprawdz([q.name for q in nagranie.FOLDER.glob("*")], [], "nie zostają żadne pliki")

print("\nBŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))
