"""Prawdziwy mikrofon, bez rozpoznawania mowy i bez zapisu: czy wyciszenie naprawdę go zamyka i ile trwa powrót.
Uruchom ręcznie: proba_mikrofonu.py program_wejscie (oddaje 1, gdy proces o podanym pid ma otwarte wejście dźwięku)."""
import multiprocessing as mp
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import ucho  # noqa: E402


class BezMowy:
    def __init__(self): self.hipoteza, self.mowca, self.surowe = "", "", []; import queue; self.segmenty = queue.Queue()
    def zacznij(self, gwar=False): return BezMowy()
    def dodaj(self, b): pass
    def dokoncz(self, wczesnie=False): pass
    def porzuc(self): pass
    def blad(self): return None


def proces(*arg):
    ucho.Rozpoznawanie = BezMowy
    ucho.zapisz_puste = lambda *a: ""
    ucho.sluchaj(*arg)


if __name__ == "__main__":
    kolejka, wyciszony, mowi = mp.Queue(), mp.Value("b", 0, lock=False), mp.Value("d", 0.0)
    p = mp.Process(target=proces, args=(kolejka, mowi, wyciszony), daemon=True)
    p.start()

    def otwarty(): return subprocess.run([sys.argv[1], str(p.pid)], capture_output=True, text=True).stdout.strip() == "1"

    def zdarzenie(ktore, limit=8):
        koniec = time.time() + limit
        while time.time() < koniec:
            z = kolejka.get(timeout=limit)
            if z[0] == ktore:
                return z

    print("gotowe:", zdarzenie("gotowe"), "| wejście otwarte:", otwarty())
    for i in range(3):
        t = time.time()
        wyciszony.value = 1
        z = zdarzenie("mikrofon")
        t = time.time() - t
        print(f"wyciszenie {i + 1}: {z}, {t:.3f} s | wejście otwarte: {otwarty()}")
        time.sleep(0.8)
        print("   po 0,8 s:", otwarty())
        t = time.time()
        wyciszony.value = 0
        while not otwarty() and time.time() - t < 6:
            pass
        print(f"odciszenie {i + 1}: {time.time() - t:.3f} s | wejście otwarte: {otwarty()}")
        time.sleep(0.7)
    print("proces żyje:", p.is_alive())
    p.terminate()
