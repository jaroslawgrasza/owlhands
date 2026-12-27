"""Wyciszenie mikrofonu: ucho na sztucznym mikrofonie i cała Sowa z atrapą modelu. Prawdziwego mikrofonu test nie dotyka."""
import io
import queue
import sys
import threading
import time
import types

import numpy as np

from atrapa import czekaj, rece, sowa2, zbuduj
import ucho
from wyspa import Wyspa

BLEDY = []
CICHO, GLOSNO = np.full(480, 0.001, np.float32), np.full(480, 0.1, np.float32)


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:600]}"))
    if not warunek:
        BLEDY.append(opis)


# ---- mikrofon naprawdę się zamyka ----
class Strumien:
    def __init__(self, odbierz):
        self.odbierz, self.zamkniety = odbierz, False

    def close(self):
        self.zamkniety = True


otwarte, zmiany = [], []
wyciszony = types.SimpleNamespace(value=0)
mik = ucho.Mikrofon(wyciszony, lambda odbierz: otwarte.append(Strumien(odbierz)) or otwarte[-1], zmiany.append)
threading.Timer(0.05, lambda: otwarte[0].odbierz(CICHO)).start()
sprawdz(mik.blok() is CICHO and len(otwarte) == 1, "mikrofon otwiera się przy pierwszym bloku i oddaje dźwięk")
wyciszony.value = 1
sprawdz(mik.blok() is ucho.WYCISZONA and otwarte[0].zamkniety and zmiany == [False], "wyciszenie zamyka strumień i melduje to", (otwarte[0].zamkniety, zmiany))
wynik = queue.Queue()
threading.Thread(target=lambda: wynik.put(mik.blok()), daemon=True).start()
time.sleep(0.15)
sprawdz(wynik.empty() and len(otwarte) == 1, "wyciszona czeka i niczego nie otwiera")
otwarte[0].odbierz(GLOSNO)  # spóźniony blok ze starego strumienia
wyciszony.value = 0
sprawdz(czekaj(lambda: len(otwarte) == 2, 1), "po odciszeniu otwiera nowy strumień")
otwarte[1].odbierz(CICHO)
sprawdz(wynik.get(timeout=1) is CICHO, "to, co zostało sprzed wyciszenia, nie wraca")
od_poczatku = []
spi = types.SimpleNamespace(value=1)
threading.Thread(target=ucho.Mikrofon(spi, lambda o: od_poczatku.append(1), lambda s: zmiany.append(("start", s))).blok, daemon=True).start()
sprawdz(czekaj(lambda: ("start", False) in zmiany, 1) and not od_poczatku, "start z wyciszonym mikrofonem: niczego nie otwiera, ale melduje, że śpi")

# ---- strumień, który stanął ----
ucho.STANAL_S = 0.3
otwarte.clear()
zywy = ucho.Mikrofon(types.SimpleNamespace(value=0), lambda odbierz: otwarte.append(Strumien(odbierz)) or otwarte[-1], zmiany.append)
threading.Timer(0.05, lambda: otwarte[0].odbierz(CICHO)).start()
zywy.blok()
wynik = queue.Queue()
threading.Thread(target=lambda: wynik.put(zywy.blok()), daemon=True).start()   # słuchawki zniknęły: ani jednego bloku więcej
sprawdz(czekaj(lambda: len(otwarte) == 2, 2) and otwarte[0].zamkniety, "gdy z mikrofonu nic nie przychodzi, otwiera go jeszcze raz", len(otwarte))
if len(otwarte) == 2:
    otwarte[1].odbierz(GLOSNO)
    sprawdz(wynik.get(timeout=1) is GLOSNO, "i słyszy dalej")

# ---- wycinanie zdań ----
porzucone = []


class Wypowiedz:
    otwarte, przerobione = True, 1e9   # sieć działa bez zarzutu

    def __init__(self, gwar=False): self.hipoteza, self.mowca, self.segmenty, self.surowe = "Sowa, zrób", "1", queue.Queue(), []
    def dodaj(self, b): pass
    def dokoncz(self, wczesnie=False): pass
    def porzuc(self): porzucone.append(self)
    def blad(self): return None


def bieg(bloki):
    wyj, it = queue.Queue(), iter(bloki)
    ucho.przetwarzaj(lambda: next(it, None), wyj, types.SimpleNamespace(value=0.0), types.SimpleNamespace(zacznij=Wypowiedz))
    return [z[0] for z in wyj.queue]


z = bieg([CICHO] * 34 + [GLOSNO] * 20 + [ucho.WYCISZONA] + [CICHO] * 100)
sprawdz("mowa" in z and "tekst" not in z and len(porzucone) == 1, "zdanie przerwane wyciszeniem przepada", z)
z = bieg([CICHO] * 10 + [ucho.WYCISZONA] + [CICHO] * 40 + [GLOSNO] * 5)
sprawdz(z[:2] == ["gotowe", "mowa"], "wyciszenie w trakcie mierzenia szumu niczego nie psuje", z)

ZERA = np.zeros(480, np.float32)
z = bieg([CICHO] * 40 + [ZERA] * 400)
sprawdz(z == ["gotowe", "blad"], "same zera (zamknięta klapa, brak zgody na mikrofon): mówi o tym raz, a nie udaje, że słucha", z)
z = bieg([ZERA] * 400 + [CICHO] * 40 + [ZERA] * 60 + [CICHO] * 10)
sprawdz(z == ["gotowe", "blad"], "także od samego startu; chwila zer przy przełączaniu słuchawek to jeszcze nic", z)

# ---- Sowa ----
s = zbuduj()
m = s.mozg
PLIK = sowa2.DZIENNIK / "mikrofon-wyciszony"
def pokazane(t): return [d for n, d in s.ekran if n == t]


class Proces:
    """Ucho, które melduje zamknięcie mikrofonu albo wisi."""
    def __init__(self, odpowiada): self.odpowiada, self.zabity = odpowiada, False
    def is_alive(self): return not self.zabity
    def terminate(self): self.zabity = True


def ucho_odpowiada():
    while True:
        time.sleep(0.01)
        if s.wyciszona.value and s.ucho_proces is not None and s.ucho_proces.odpowiada and not s.mikrofon_zgasl.is_set():
            s.ucho.put(("mikrofon", False))


threading.Thread(target=ucho_odpowiada, daemon=True).start()
s.ucho_proces = Proces(True)
s.ekran.clear()
s.ucho.put(("slychac", "Sowa, zamknij tę", False))
czekaj(lambda: pokazane("slychac"))
t = time.time()
s.od_wyspy({"t": "mikrofon", "wyciszony": True, "nr": 7})
sprawdz(s.wyciszona.value and pokazane("mikrofon") == [{"wyciszony": True, "nr": 7}] and time.time() - t < 0.3, "klik wycisza i wraca potwierdzenie z numerem", s.ekran)
sprawdz([n for n, _ in s.ekran][-2:] == ["cisza", "mikrofon"] and s.proba is None, "słowa na żywo i podejście znikają", s.ekran)
s.wyciszona.value = 0
s.ucho.put(("slychac", "Sowa, sprawdź mi, kiedy jest następne spotkanie", True))
sprawdz(czekaj(lambda: s.proba is not None, 2), "(podejście w pół zdania)", s.ekran)
s.ucho.put(("gotowe", 0.001))   # ucho padło w pół zdania i wstało nowe
sprawdz(czekaj(lambda: s.proba is None, 2), "nowe ucho nie dokończy zdania starego, więc podejście znika i nie wstrzymuje pytań agentów")
s.wyciszona.value, s.mowi_do = 1, 0
sprawdz(PLIK.exists() and sowa2.czy_wyciszony(), "wyciszenie zapisane na dysku")
s.ekran.clear()
for zd in [("mowa", time.time()), ("poziom", 0.5), ("slychac", "Sowa", False), ("blad", "Nie usłyszałam.")]:
    s.ucho.put(zd)
czekaj(lambda: s.ucho.empty())
time.sleep(0.05)
sprawdz(not s.ekran and s.wolna_wyspa(), "spóźnione odgłosy nic nie pokazują i nie wstrzymują wieści od agentów", s.ekran)
s.od_wyspy({"t": "mikrofon", "wyciszony": False, "nr": 8})
sprawdz(not s.wyciszona.value and not PLIK.exists() and pokazane("mikrofon") == [{"wyciszony": False, "nr": 8}], "drugi klik odcisza", s.ekran)
s.ucho_proces = Proces(False)
s.od_wyspy({"t": "mikrofon", "wyciszony": True, "nr": 9})
sprawdz(s.ucho_proces.zabity and pokazane("mikrofon")[-1]["wyciszony"], "ucho, które nie zamknęło mikrofonu, jest kończone")
s.od_wyspy({"t": "mikrofon", "wyciszony": False, "nr": 10})
s.ucho_proces = Proces(True)
s.od_wyspy({"t": "coś"})

# ---- na polecenie głosowe: ta sama droga co klik, tylko bez klikania ----
czekaj(lambda: s.zadanie is None and not m.zamek.locked())
m.scenariusz[:] = [[[("narz", "wycisz_mikrofon", {})], [("tekst", "Wyciszyłam mikrofon. Kliknij notch, żeby mnie obudzić.")]]]
s.ekran.clear()
s.arg.na_sucho = False
s.ucho.put(("tekst", "Sowa, wycisz sobie mikrofon.", time.time(), 0.3, 1.0))
sprawdz(czekaj(lambda: pokazane("odpowiedz")) and s.wyciszona.value and PLIK.exists(), "„wycisz sobie mikrofon” wycisza tak jak przycisk", (s.wyciszona.value, s.ekran))
sprawdz({"wyciszony": True} in pokazane("mikrofon") and "notch" in pokazane("odpowiedz")[-1]["tekst"], "wyspa pokazuje, że śpi, a odpowiedź mówi, jak ją obudzić", s.ekran)
czekaj(lambda: s.zadanie is None)
s.od_wyspy({"t": "mikrofon", "wyciszony": False, "nr": 13})
sprawdz(not s.wyciszona.value and not PLIK.exists(), "klik w notch budzi ją jak zwykle")

# ---- zadanie i pytanie przy wyciszonym mikrofonie ----
def pytanie(rusza_po):
    """Zadanie z ryzykownym klawiszem; w trakcie pytania użytkownik rusza myszą. Zwraca (przerwane?, zadanie)."""
    czekaj(lambda: s.zadanie is None and not m.zamek.locked())
    m.scenariusz[:] = [[[("narz", "left_click", {"x": 1, "y": 1}), ("narz", "key", {"text": "cmd+q"})], [("tekst", "Gotowe.")]]]
    s.ekran.clear()
    s.arg.na_sucho = False
    s.ucho.put(("tekst", "Kliknij to pierwsze.", time.time(), 0.3, 1.0))
    czekaj(lambda: pokazane("pyta"))
    zad = s.zadanie
    rece.pozycja_myszy = lambda: (400, 300)
    rusza_po()
    time.sleep(0.2)
    przerwane = bool(pokazane("przerwane"))
    return przerwane, zad


def po():
    rece.pozycja_myszy = lambda: (0, 0)
    if s.zadanie is not None:
        s.przerwij(s.zadanie, "koniec testu")
    czekaj(lambda: s.zadanie is None)


przerwane, _ = pytanie(lambda: None)
sprawdz(not przerwane, "ruch myszą w czasie pytania niczego nie przerywa")
po()
s.od_wyspy({"t": "mikrofon", "wyciszony": True, "nr": 11})
przerwane, zad = pytanie(lambda: None)
sprawdz(not przerwane, "przy wyciszonym mikrofonie sięgnięcie do przycisku nie przerywa zadania", s.ekran)
s.od_wyspy({"t": "mikrofon", "wyciszony": False, "nr": 12})
rece.pozycja_myszy = lambda: (700, 500)
time.sleep(0.15)
sprawdz(not pokazane("przerwane") and s.mowi_do > time.time() + 2, "po odciszeniu jest czas na odpowiedź głosem")
s.ucho.put(("tekst", "Tak.", time.time(), 0.3, 0.1))   # zaczęte już przy pytaniu
sprawdz(czekaj(lambda: any("⌘Q" in d.get("tekst", "") for d in pokazane("dziala"))), "„tak” po odciszeniu rusza akcję", s.ekran)
po()

# ---- wyspa mówi do Sowy ----
zdarzenia = []
w = Wyspa.__new__(Wyspa)
w.na_zdarzenie = lambda zd: zdarzenia.append(zd) or (zd.get("nr") == 1 and 1 / 0)
w.proces, w.koniec = types.SimpleNamespace(stdout=io.StringIO('{"t":"mikrofon","nr":1}\nśmieć\n[1]\n{"t":"mikrofon","nr":2}\n'), wait=lambda: 0), True
w._czytaj()
sprawdz([z["nr"] for z in zdarzenia] == [1, 2], "śmieć i błąd w obsłudze nie zrywają kanału", zdarzenia)

print("\nBŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
raise SystemExit(bool(BLEDY))
