"""Ręce i nadzór refleksu: osobny proces między Sową a programem, który napisał model.

    Sowa  <- stdin, stdout, po linii JSON ->  ten proces  -+-  zerka            oko: klatki okna do wspólnej pamięci
                                                           +-  refleks_kod.py   program od modelu, w piaskownicy systemu

Program widzi obraz i prosi o ruch, a ruch wykonuje ten proces: zaadresowany do okna, więc strzałka i klawiatura użytkownika zostają na miejscu (tlo.py).
Osobno od Sowy, bo jej wątki potrafią zatrzymać Pythona na kilkanaście milisekund, a gdy Sowa padnie, zamknięte wejście kończy tu wszystko i puszcza klawisze.

O znaczenie (gdzie jest rzecz opisana słowami, jaka jest odpowiedź na pytanie o stronę) program pyta nadzorcę, a on okno i model: refleks_rzeczy.py.

Czego pilnuje: limitu czasu, okna (zniknęło, zmieniło rozmiar, inna strona), pola tekstowego pod klawiaturą, groźnych przycisków pod klikiem,
ręki użytkownika w tym samym oknie i programu, który się zawiesił, zajął za dużo pamięci albo prosi o coś, czego nie ma na liście PROSBY.

Gdy na grę patrzy też Astra (refleks_astra.py), stąd dostaje klatki, i tylko z okna, które wolno jej pokazać. Program z jej poprawką ma dodatkowe zakazy (_astrze_nie_wolno).
"""
import base64
import collections
import contextlib
import ctypes
import heapq
import io
import itertools
import json
import mmap
import os
import queue
import re
import select
import shutil
import signal
import statistics
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
from pathlib import Path

import cv2
import numpy as np
import Quartz

import jezyk
import prywatne
import rece
import refleks_oko
import refleks_raport
import refleks_rzeczy
import refleks_zmiany
import ryzyko
import tajemnice
import tlo
from nazwy import LICZBY, norm

TU = Path(__file__).resolve().parent
ZERKA = TU / "zerka"
PYTON, BAZA = Path(sys.executable).resolve(), Path(sys.base_prefix).resolve()
BIBLIOTEKI = str(Path(np.__file__).resolve().parents[1])
FPS = 120
FILM_CO_S, FILM_KLATEK = 0.1, 80
NADZOR_CO_S = 0.03                # co tyle nadzór sprawdza okno, limit i pamięć
NOTATEK, ZNAKOW_NOTATEK, ZDJEC = 40, 4000, 8    # tyle najwyżej dostaje model po końcu
ZAWISL_S, PAMIEC_MB, OKO_CZEKA_S, BEZCZYNNY_S = 3.0, 1500, 60, 600
ZGODA_S = 600                     # tyle jest ważna zgoda na zakup, wysłanie albo skasowanie: bez limitu czasu program mógłby ją wykorzystać dopiero jutro
NAJWIECEJ_NA_S = 150              # tyle ruchów na sekundę to już błąd w programie, a nie gra
NIE_POZNAL_S = 2.5                # tyle stoi widok, którego model nie znał, a program nic z nim nie robi: nadzór woła model
NAZWA_S, BEZ_NAZWY_S = 2.0, 1.0   # tyle najdłużej pamięta, co jest pod klikiem: gdy to przycisk, który dalej wygląda tak samo, i gdy nie ma tam nic nazwanego (gra na płótnie)
CZEKA_S, PO_KLIKU_S = 1.0, 0.06   # tyle ruch czeka na wiadomość, na czym stoi klawiatura albo co jest pod klikiem, i tyle okno ma na przeniesienie klawiatury po Tab albo kliku
CISZA_S = 0.3                     # tyle bez odpowiedzi to okno zajęte (tlo.program czeka pół sekundy), a nie takie, które nic o sobie nie mówi
SWIEZE_S = 0.1                    # odpowiedź sprzed chwili wystarcza, choć przycisk wygląda już inaczej: „Play” w grach lubi pulsować
WOLA_CO_S = 1.0                   # częściej program nie zawoła modelu
ZNAKOW, PYTAN = 500, 4            # najdłuższe pisz() i ile pytań o napisy może czekać naraz
NA_MINUTE, NA_GODZINE = 30, 600   # tyle pytań do modelu wolno zadać programom
WSTAJE = re.compile(r"\b(?:stan\b|wynik\s*\()")
OD_NOWA_PO_S, OD_NOWA_RAZY = 3.0, 2    # program, który grał co najmniej tyle i padł, rusza sam od nowa, najwyżej tyle razy; model dowiaduje się w trakcie
ZGLOSZENIE_CO_S, ZGLOSZEN = 8.0, 5     # tyle mija między raportami i tyle ich robi jeden przebieg: program potrafi zgłaszać to samo w każdej klatce
PROB = 80                         # tyle prób strojenia zostaje do zapamiętania
RETURN, SPACJA, TAB = 36, 49, 48
KLAWIATURA, MYSZ = {"nacisnij", "trzymaj", "pisz"}, {"klik", "mysz", "przeciagnij"}
PRZEPADA = {"klawisze": "klawisze przepadają: okno nie odpowiada, na czym stoi klawiatura", "kliki": "kliki przepadają: okno nie odpowiada, co tam jest"}
# Prośby, które wolno złożyć programowi, i co w nich ma być. Program mówi przez potok, więc mógłby wysłać cokolwiek: co nie pasuje, kończy przebieg.
# l: liczba, m: liczba albo nic, c: liczba całkowita, t: tekst, d: długi tekst, p: tak, nie albo nic, z gwiazdką: ile kto chce.
PROSBY = {"nacisnij": "tl", "trzymaj": "t*", "klik": "lllt", "mysz": "llp", "przeciagnij": "lllll", "przewin": "cmm", "pisz": "t",
          "zyje": "cll", "zanotuj": "t", "zdjecie": "t", "czytaj": "ccccc", "budz": "t",
          "gdzie": "ctccccc", "pytaj": "ctcccc", "odswiez": "c", "wynik": "lttt", "zglos": "t",
          "rozpoznaj": "tcccc", "zdarzenie": "tlmmmm", "stan": "dp"}
POLSKIE = {"spacja": "space", "lewo": "left", "prawo": "right", "góra": "up", "gora": "up", "dół": "down", "dol": "down", " ": "space"}
STRZALKI = {"left": "←", "right": "→", "up": "↑", "down": "↓"}
POLA = tlo.POLA | {"AXTextArea"}
GUZIKI = {"AXButton", "AXLink", "AXMenuItem", "AXMenuButton", "AXPopUpButton"}
OCZU_S, KLATEK_W_PASKU = 3.2, 6   # tyle ostatnich klatek czeka na Astrę i tyle dostaje na jednym pasku
OBRAZ_CO_S, CZYTA_OKNO_S = 0.4, 1.5    # co tyle strażnik sprawdza, czy to dalej to samo okno, i tyle najdłużej czyta je całe
CZYTA_CO_S, CZYTA_ZNOWU_S = 2.0, 20.0  # tytuł, który miga, nie może czytać okna w kółko; odczyt, który się nie zmieścił, warto powtórzyć dopiero po chwili
CZYTA_ZAWSZE_S, NAJRZADZIEJ_S, CZESC_CZASU = 10.0, 30.0, 0.01   # okienko logowania potrafi wyskoczyć pod tym samym tytułem i adresem, więc okno czytane jest też co 10 s, a wielkie co 30: odczyt zajmuje czas programowi, który gra
WZNAWIA, WRACA = {"sam", "blad", "bezruch"}, {"zawisl", "doszedl"}     # po takim końcu próby poprawka Astry puszcza następną, a powrót do wersji sprzed zepsutej poprawki także po drugich
OSTATNI_S = 12.0                  # tyle po końcu próby Astra może jeszcze poprosić o jej ostatnie klatki
ASTRY_ZWYKLE = {*"abcdefghijklmnopqrstuvwxyz0123456789", "left", "right", "up", "down", "space", "shift"}    # klawisze gry: te Astra może dodać, a inne tylko wtedy, gdy były w wersji Opusa
POD_KLIKIEM = 240, 100            # taki kawałek obrazu wokół kliku czyta się w programie z poprawką Astry
NAPIS_BLISKO = 34                 # napis tak blisko kliku w pionie to napis na tym, co się klika


PLIKI_PROGRAMU = "refleks_kod.py", "refleks_strojenie.py", "refleks_wzrok.py", "refleks_czas.py", "refleks_wyniki.py", "refleks_slad.py"
PEWNE_ZDARZENIE = 0.75            # zdarzenia mniej pewne model dostaje z obrazkiem, żeby sam rozstrzygnął
NIEPEWNYCH, OBRAZEK = 40, 170     # tyle ich czeka na rozstrzygnięcie i taki bok ma obrazek jednego
STAN_S = 0.3                      # tyle najdłużej nowy program czeka na to, co pamiętał stary


def profil(katalog: str) -> str:
    """Piaskownica: wolno czytać Pythona, biblioteki i wspólną pamięć. Nic więcej: ani plików użytkownika, ani sieci, ani innych programów."""
    czyta = " ".join(f'(subpath "{p}")' for p in (BIBLIOTEKI, BAZA, "/usr/lib", "/System/Library", "/System/Volumes/Preboot/Cryptexes", os.path.realpath(katalog)))
    return (f'(version 1)(deny default)(allow process-exec (literal "{PYTON}"))(allow file-read-metadata)'
            # z pełnym sysctl-read program przeczytałby zmienne środowiska innych programów, a w nich klucze
            '(allow sysctl-read (sysctl-name-prefix "hw.") (sysctl-name-prefix "kern.os") (sysctl-name "kern.version") (sysctl-name "kern.hostname"))'
            '(deny process-info*)(allow process-info* (target self))'
            f'(allow file-read* {czyta} {" ".join(f'(literal "{TU / n}")' for n in PLIKI_PROGRAMU)} (literal "/dev/urandom") (literal "/dev/null") (literal "/"))')


def pasuje(wzor: str, dane: list) -> bool:
    """Czy w prośbie jest to, co ma być."""
    def jest(r, x):
        liczba = isinstance(x, (int, float)) and not isinstance(x, bool) and abs(x) < 1e9   # nan i nieskończoność też nie przechodzą
        return liczba if r == "l" else x is None or liczba if r == "m" else liczba and isinstance(x, int) if r == "c" else isinstance(x, str) and len(x) <= (4000 if r == "t" else 60000) if r in "td" else x is None or isinstance(x, bool)
    return len(dane) <= 12 and all(jest(wzor[0], x) for x in dane) if wzor.endswith("*") else len(dane) == len(wzor) and all(map(jest, wzor, dane))


def pod_klikiem(pid: int, wid: int, x: float, y: float) -> tuple[str, str] | None:
    """(rola, nazwa) tego, co jest w tym miejscu okna. None: okno jest zajęte i nie odpowiada, a to co innego niż „nic tam nie ma”."""
    od = time.perf_counter()
    co = tlo.nazwa_w_punkcie(pid, wid, x, y)
    return co if co[1] or time.perf_counter() - od < CISZA_S else None


def gospodarz(adres: str) -> str:
    """„poki.com” z całego adresu; pusto, gdy to nie strona. Cały, bo na „github.io” każda poddomena jest czyjaś inna."""
    with contextlib.suppress(ValueError):
        u = urllib.parse.urlsplit(adres)            # nie wyrażenie: w „https://bank.pl:x@zly.pl” gospodarzem jest zly.pl
        return (u.hostname or "").removeprefix("www.") if u.scheme.lower() in ("http", "https") else ""
    return ""


def rodzaj(tekst: str) -> tuple:
    """Dwa pierwsze słowa bez liczb: „skok 312 -240” i „skok 298 -244” to jeden rodzaj notatki."""
    return tuple(re.sub(r"[\W\d_]+", " ", tekst).split()[:2])


def wybierz(rzeczy: list, opis, ile: int) -> list:
    """Najwyżej ile rzeczy, w kolejności czasu. Rzadkie rodzaje przechodzą całe, a częste dzielą resztę po równo i zostają z nich najnowsze:
    jedno „koniec biegu, wynik 332” nie może zginąć pod setką „skok”."""
    grupy = collections.defaultdict(list)
    for i, r in enumerate(rzeczy):
        grupy[rodzaj(opis(r))].append(i)
    zostaja, zostalo = [], ile
    for n, g in enumerate(sorted(grupy.values(), key=len)):
        bierze = min(len(g), max(1, zostalo // (len(grupy) - n)))
        if zostalo > 0:
            zostaja += g[-bierze:]
            zostalo -= bierze
    return [rzeczy[i] for i in sorted(zostaja)]


def inny(a: np.ndarray, b: np.ndarray) -> bool:
    """Czy na dwóch miniaturach widać co innego. Migający kursor się nie liczy."""
    return a.shape == b.shape and (np.abs(a.astype(np.int16) - b) > 24).mean() > 0.003


def ostatnie(klatki: list) -> list:
    """Klatki (czas, obraz) z ostatnich chwil, im bliżej końca, tym gęściej. Czas, w którym prawie nic się nie działo, liczy się dziesięć razy krócej:
    inaczej po przegranej film pokazywałby cztery razy to samo okienko zamiast zderzenia. Mała piłka na pustym tle to nie jest „prawie nic”, bo miarą jest to, ile działo się zwykle."""
    zmiany = [float((np.abs(b[1][::2, ::2].astype(np.int16) - a[1][::2, ::2]) > 24).mean()) for a, b in zip(klatki, klatki[1:])]
    malo = np.percentile(zmiany, 75) / 20 if zmiany else 0.0
    wstecz = [0.0]
    for i in range(len(zmiany) - 1, -1, -1):
        wstecz.append(wstecz[-1] + (klatki[i + 1][0] - klatki[i][0]) * (0.1 if zmiany[i] <= malo else 1.0))
    wstecz.reverse()
    ktore = sorted({min(range(len(klatki)), key=lambda i: abs(wstecz[i] - w)) for w in (2.6, 2.0, 1.5, 1.1, 0.75, 0.45, 0.2, 0.0)})
    return [klatki[i] for i in ktore]


def kafel(W: int, H: int) -> tuple[int, int, int]:
    """(kolumn, szerokość, wysokość) jednej klatki na filmie dla modelu."""
    kolumn = 8 if H > 1.2 * W else 4 if W < 3 * H else 2
    szer = min(W, (1560 - 6 * (kolumn - 1)) // kolumn)
    return kolumn, szer, max(1, round(H * szer / W))


class Zle(Exception):
    """Program poprosił o coś, czego refleks nie robi. Kończy przebieg, a model dostaje to zdanie."""


class Program:
    """Jeden proces z programem modelu. Rusza na zapas i czeka na kod, bo sam start z bibliotekami trwa ćwierć sekundy."""

    def __init__(self, katalog: str, sygnal: int):
        self.prosby, w = os.pipe()
        r, self.odpowiedzi = os.pipe()
        self.sygnal, self.bledy = sygnal, open(os.path.join(katalog, f"bledy-{time.time_ns()}.txt"), "w+b")
        self.proces = subprocess.Popen(["/usr/bin/sandbox-exec", "-p", profil(katalog), str(PYTON), "-P", "-S", "-s", "-E", str(TU / "refleks_kod.py"), BIBLIOTEKI, str(w), str(r), str(sygnal)],
                                       stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=self.bledy, pass_fds=(w, r, sygnal), cwd="/",
                                       env={"PATH": "/usr/bin:/bin", "HOME": "/nonexistent", "PYTHONDONTWRITEBYTECODE": "1", "OPENBLAS_NUM_THREADS": "1", "LANG": "en_US.UTF-8"})
        os.close(w)
        os.close(r)
        os.set_blocking(self.odpowiedzi, False)      # program, który nie odbiera odpowiedzi, nie może zatrzymać nadzoru
        self.reszta, self.gotowy, self.zyje_o, self.klatek, self.praca, self.najdluzej = b"", False, time.perf_counter(), 0, [], 0.0

    def rusz(self, dane: dict):
        self.zyje_o = time.perf_counter() + 1.0
        with contextlib.suppress(OSError):
            self.proces.stdin.write((json.dumps(dane, ensure_ascii=False) + "\n").encode())
            self.proces.stdin.flush()

    def pamiec_mb(self) -> float:
        b = (ctypes.c_uint64 * 40)()
        return b[9] / 1e6 if ctypes.CDLL(None).proc_pid_rusage(self.proces.pid, 2, b) == 0 else 0.0   # ri_phys_footprint

    def zabij(self) -> str:
        if self.bledy.closed:    # już zabity: drugi raz zamknąłby cudze pliki o tych samych numerach, a wyjątek przerywał resztę sprzątania (3 razy w refleks.log)
            return ""
        with contextlib.suppress(OSError):
            self.proces.kill()
        self.proces.wait()
        for f in (self.prosby, self.odpowiedzi):
            with contextlib.suppress(OSError):
                os.close(f)
        with contextlib.suppress(OSError):
            self.proces.stdin.close()
        self.bledy.seek(max(0, self.bledy.seek(0, 2) - 4096))
        ostatnie = self.bledy.read().decode(errors="replace").strip().splitlines()[-1:]
        self.bledy.close()
        return ostatnie[0][:200] if ostatnie else ""


class Oko:
    """zerka razem z widokiem na jej pamięć."""

    def __init__(self, katalog: str, opis: tuple, W: int, H: int, sygnaly: list[int]):
        self.opis, self.W, self.H, self.plik = (opis, W, H), W, H, os.path.join(katalog, f"obraz-{time.time_ns()}")
        self.proces = subprocess.Popen([str(ZERKA), self.plik, *map(str, opis[:6]), str(W), str(H), str(FPS), ",".join(map(str, sygnaly)), *map(str, opis[6:])],
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, pass_fds=sygnaly)
        self.reszta, self.patrzy, self.od, self.pamiec = b"", False, time.perf_counter(), None
        self.krok = (W * H * 4 + 16383) & ~16383

    def otworz(self):
        with open(self.plik, "rb") as f:
            self.pamiec = mmap.mmap(f.fileno(), 0, prot=mmap.PROT_READ)
        self.patrzy = True

    def klatka(self, n: int = 0):
        """(numer, kiedy na ekranie, obraz BGR) najnowszej klatki albo tej o numerze n; None, gdy już jej nie ma."""
        n = n or struct.unpack_from("Q", self.pamiec, 16)[0]
        i = n % struct.unpack_from("I", self.pamiec, 12)[0]
        a = np.frombuffer(self.pamiec, np.uint8, self.W * self.H * 4, 16384 + i * self.krok).reshape(self.H, self.W, 4)
        o = cv2.cvtColor(a, cv2.COLOR_BGRA2BGR)
        nr, kiedy, _ = struct.unpack_from("Qdd", self.pamiec, 64 + i * 64)
        return (n, kiedy, o) if nr == n and n else None

    def okolica(self, x: int, y: int) -> np.ndarray:
        """Kopia tego, co jest teraz wokół punktu klatki."""
        n = struct.unpack_from("Q", self.pamiec, 16)[0]
        a = np.frombuffer(self.pamiec, np.uint8, self.W * self.H * 4, 16384 + n % struct.unpack_from("I", self.pamiec, 12)[0] * self.krok).reshape(self.H, self.W, 4)
        return a[max(0, y - 14):y + 15, max(0, x - 40):x + 41, :3].copy()

    def zgas(self):
        with contextlib.suppress(OSError):
            self.proces.stdin.close()
        try:
            self.proces.wait(1.5)
        except subprocess.TimeoutExpired:
            self.proces.kill()
            self.proces.wait()
        self.proces.stdout.close()
        with contextlib.suppress(OSError):
            os.unlink(self.plik)


class Przebieg:
    """Wszystko, co wiadomo o jednym starcie: do raportu dla modelu."""

    def __init__(self, d: dict):
        self.d, self.start, self.limit = d, time.perf_counter(), float(d["limit_s"])
        self.ruchy: collections.deque = collections.deque(maxlen=600)       # (kiedy, opis, miejsce na zrzucie albo None)
        self.licz: collections.Counter = collections.Counter()
        self.opoznienia: collections.deque = collections.deque(maxlen=2000)
        self.notatki: list[list] = []
        self.film: collections.deque = collections.deque(maxlen=FILM_KLATEK)
        self.zdjecia: list[tuple] = []
        self.ostatnie: collections.deque = collections.deque(maxlen=NAJWIECEJ_NA_S)
        self.blokowane = ""                                                  # czemu klawisze teraz nie idą
        self.guzik: dict[int, str] = {}                                      # co nacisnęłyby teraz spacja i Return
        self.sprawdzone = False                                              # przed startem: na czym stoi klawiatura i czyja to strona
        self.zmian, self.obejrzane = 0, -1                                   # ile razy klawiatura mogła przejść gdzie indziej (własny Tab, klik w przycisk) i po której z tych zmian już wiadomo, gdzie jest
        self.zgoda_od = time.time()                                          # zegar ścienny, bo perf_counter stoi, gdy Mac śpi: zgoda z wieczora działałaby rano po otwarciu klapy
        self.odebrane: collections.deque = collections.deque(maxlen=20000)   # kiedy przyszły ostatnie zdarzenia, według nadzoru, a nie według programu
        self.zgoda = bool(d.get("wolno"))                                    # na jedną rzecz: potem trzeba zapytać znowu
        self.wolal_o, self.powod = -WOLA_CO_S, None                          # kiedy ostatnio wołał model i co czeka, bo woła za często
        self.kolumn, *self.kafel = kafel(d["W"], d["H"])
        self.mowil_o: set[str] = set()
        self.podmiana = 0.0                                                  # od kiedy gra obecny program
        self.widok, self.stoi_od, self.wolal = None, 0.0, False              # miniatura tego, co widać, od kiedy się nie zmienia i czy nadzór już o tym mówił
        self.serwer = d.get("strona", "")                                    # czyja strona jest w oknie; na początku ta, którą widział model, gdy pisał program
        self.bez_programu_od, self.gral, self.padl, self.padlo_oko = self.start, False, 0, 0    # od kiedy czeka na program, czy jakiś już ruszył, ile razy ten sam padł i ile razy padło szybkie oko
        self.proby: list[list] = []                                          # [wartości nastaw, punkty] kolejnych prób
        self.nastawy: dict = d.get("nastawy") or {}                          # najlepsze dotąd: {nazwa: [wartość, jaka była domyślna]}
        self.zgloszone: list[str] = []
        self.zglosil_o, self.zgloszen = -ZGLOSZENIE_CO_S, 0
        self.do_raportu: collections.deque = collections.deque()             # błędy, których film jeszcze trwa: (opis, kiedy, klatka)
        self.raportow, self.pierwszy = 0, d.get("nr")                        # ile raportów powstaje i od którego startu trwa ten przebieg
        self.duzy: collections.deque = collections.deque(maxlen=round((refleks_raport.FILM_S + refleks_raport.PO_S) * refleks_raport.FILM_KL_S))    # klatki do filmu z błędem: (kiedy, JPEG)
        self.konsola: collections.deque = collections.deque(maxlen=300)      # (kiedy, rodzaj, tekst): tylko z ukrytej przeglądarki
        self.zdarzenia: list[dict] = []                                      # wszystko, co program policzył: {nr, t, nazwa, pewnosc}, a niepewne także z obrazkiem
        self.stan = d.get("stan") or "{}"                                    # zmienna stan programu, ostatnia znana
        self.pokazane = 0.0                                                  # do tej chwili model już widział notatki
        self.klucz_oka, self.nauczone = "", None                             # czego szuka szybkie oko i ostatnia sieć, która się tego nauczyła
        self.oczy: collections.deque = collections.deque(maxlen=round(OCZU_S / FILM_CO_S))    # (kiedy, klatka) dla Astry
        self.wolno_od: float | None = None                                   # od kiedy to okno wolno pokazywać Astrze; None: nie wolno albo jeszcze nie wiadomo
        self.czemu_nie, self.to_okno, self.odrzucone = "jeszcze nie wiadomo", None, None       # sprawdzony (tytuł, adres) i ten, którego pokazać nie wolno
        self.czytane_o, self.czytanie_s, self.pierwsza_strefa = -1e9, 0.0, ""
        self.do_sprawdzenia = "{}", ""       # stan i pole pod klawiaturą z chwili, gdy strażnik zaczynał ostatnie sprawdzenie okna
        self.z_drzewa = False          # adres strony trzeba brać z drzewa okna, bo pod punktem nikt nie odpowiada
        self.tytul, self.zmian_tytulu = None, 0        # tytuł przy ostatniej klatce i ile razy się zmienił
        self.niepewne: set[tuple] = set()      # okna (tytuł, adres), które mignęły, a strażnik ich jeszcze nie obejrzał: póki tu są, stan też nie idzie
        self.zaslonil = False         # strażnik choć raz zamknął obraz: stan mógł wziąć coś z tamtej chwili, więc do końca gry nie idzie do Astry

    def t(self) -> float:
        return time.perf_counter() - self.start

    @property
    def fokus_znany(self) -> bool:
        return self.obejrzane == self.zmian

    def nie_poznal(self, klatka: np.ndarray, rusza: bool) -> bool:
        """Raz na program: stoi przed nim widok, którego model nie znał, gdy go pisał (przegrana, okienko, zielone światło, które wygląda inaczej, niż myślał),
        a program nic z tym nie robi. Bez tego czekałby na próżno aż do bez_ruchu_s albo limitu."""
        znany, t = self.d.get("przedtem"), self.t()
        if not znany or self.wolal:
            return False
        szer = 160
        wys = len(znany) * 3 // 4 // szer
        teraz = cv2.resize(cv2.cvtColor(klatka, cv2.COLOR_BGR2GRAY), (szer, wys), interpolation=cv2.INTER_AREA)
        if self.widok is None or inny(teraz, self.widok):
            self.widok, self.stoi_od = teraz, t
        od = max(self.stoi_od, self.podmiana, self.ruchy[-1][0] if self.ruchy else 0.0)
        self.wolal = not rusza and t - od > NIE_POZNAL_S and inny(teraz, np.frombuffer(base64.b64decode(znany), np.uint8)[:szer * wys].reshape(wys, szer))
        return self.wolal


class Nadzor:
    def __init__(self):
        self.katalog = tempfile.mkdtemp(prefix="sowa-refleks-")
        self.sygnaly = [os.pipe(), os.pipe()]     # dwa, bo przy podmianie przez chwilę żyją dwa programy
        self.kolej = itertools.cycle((0, 1))
        self.zapas: Program | None = None
        self.program: Program | None = None
        self.nowy: tuple[Program, dict] | None = None    # podmiana: rusza, a stary jeszcze gra
        self.oko: Oko | None = None
        self.p: Przebieg | None = None
        self.plan: list = []
        self.nr = itertools.count()
        self.dol: dict[int, int] = {}             # wciśnięty klawisz i program, w którym go wcisnął: tam ma też zostać puszczony
        self.trzymane: set[int] = set()
        self.mysz_dol: tuple | None = None
        self.mysz_skad: tuple | None = None       # gdzie przycisk został wciśnięty: tam wraca rzecz, której nie wolno upuścić
        self.kursor: tuple | None = None          # pożyczona strzałka: (gdzie była, gdzie ją postawił refleks, do kiedy ustępuje)
        self.nazwy: dict = {}                     # miejsce w oknie -> ((rola, nazwa), od kiedy to wiadomo, jak wtedy wyglądało)
        self.do_spytania, self.spytane = queue.SimpleQueue(), set()
        self.budzik_r, self.budzik_w = os.pipe()
        self.do_konca: tuple | None = None
        self.wola = False                         # nadzór chce, żeby spojrzał model
        self.czekaja: collections.deque = collections.deque()    # ruchy, które muszą poczekać: trwa pisanie albo nie wiadomo, w co by trafiły
        self.pisze_do, self.spojrz = 0.0, threading.Event()
        self.konczy: tuple | None = None          # program już skończył, ale jego ostatni klik czeka na sprawdzenie albo tekst jeszcze się pisze
        self.rusza_do = 0.0                       # do kiedy trwają zaczęte ruchy: puszczenie klawisza, przeciąganie, pisanie
        self.pytania: dict[int, tuple] = {}       # czyje to pytanie o napisy i jaki ma u niego numer
        self.reszta, self.czas_oka, self.prob_oka, self.ruszal = b"", 0.0, 0, time.perf_counter()
        self.koniec = False
        self.wyjscie = threading.Lock()
        self.bystre = refleks_oko.SzybkieOko(self.katalog, self.budzik_w)
        self.czeka_na_stan = False                # nowy program jest gotów i czeka, aż stary odda to, co pamięta
        self.do_modelu = refleks_rzeczy.Pytania(self.powiedz)
        self.rozumie = refleks_rzeczy.Rozumie(self.do_modelu.zapytaj, None, refleks_rzeczy.Budzet(NA_MINUTE, NA_GODZINE))
        self.zrozumiane, self.mysli = queue.SimpleQueue(), 0       # gotowe odpowiedzi dla programu i ile pytań jest w toku
        self.odczyt: tuple | None = None                           # ostatnio przeczytane okno: (kiedy, elementy, tekst, adres)
        self.pewnie: dict = {}                                     # miejsce w oknie i od kiedy okno naprawdę milczy o tym, co w nim jest
        self.obraz_dla_astry, self.o_pasek = threading.Event(), collections.deque()    # prośby o klatki dla Astry
        self.napisy_pod: dict = {}                                 # miejsce w oknie -> (napisy wokół, od kiedy to wiadomo, jak wtedy wyglądało)
        self.czytane_pod: set = set()
        self.poprzednie: dict | None = None                        # dane programu, który jeszcze gra, póki nie wiadomo, czy następny ruszy
        self.po_koncu: tuple | None = None                         # (przebieg, kiedy się skończył, czemu)
        self.zr = tlo.zrodlo_nowe(1)
        tlo.zrodlo_bez_blokady(self.zr, 0.0)      # bez tego system na ćwierć sekundy przestaje słuchać prawdziwej myszy i klawiatury

    # ---- rozmowa z Sową ----
    def powiedz(self, **d):
        with self.wyjscie:
            sys.stdout.write(json.dumps(d, ensure_ascii=False) + "\n")
            sys.stdout.flush()

    def petla(self):
        self._zapas()
        for f in (self._nadzoruj, self._patrz_na_program, self._pytaj_o_cele, self._pilnuj_obrazu):
            threading.Thread(target=f, daemon=True).start()
        while not self.koniec and not (self.p is None and time.perf_counter() - self.ruszal > BEZCZYNNY_S):   # Sowa postawi nowego, gdy będzie trzeba
            wejscia = [0, self.budzik_r, *(p.prosby for p in (self.zapas, self.program, self.nowy and self.nowy[0]) if p), *([self.oko.proces.stdout.fileno()] if self.oko else [])]
            ile = 0.1 if self.czekaja else 1.0
            gotowe = select.select(wejscia, [], [], max(0.0, min(ile, self.plan[0][0] - time.perf_counter())) if self.plan else ile)[0]
            self._zaplanowane()
            self._bezpiecznie(self._czekajace)
            for f in gotowe:
                if f == 0:
                    self._od_sowy()
                elif f == self.budzik_r:
                    os.read(f, 4096)
                    self._rusz_nowy()
                    self._rozdaj()
                    self._od_bystrego()
                elif self.oko and self.oko.proces.stdout and f == self.oko.proces.stdout.fileno():
                    self._od_oka()
                else:
                    self._od_programu(f)
            if self.do_konca and self.p:
                self.zakoncz(*self.do_konca)
            elif self.konczy and self.p and not self.czekaja and time.perf_counter() >= self.rusza_do:
                self.zakoncz(*self.konczy)
            elif self.wola and self.program:
                self.powiedz(t="budzi", nadzor=True, powod="", **self.raport())
            self.do_konca, self.wola = None, False
        self._sprzatnij()

    def _linie(self, kto, f: int) -> list[bytes] | None:
        """Całe linie z potoku; None, gdy druga strona go zamknęła."""
        d = os.read(f, 1 << 16)
        if not d:
            return None
        *linie, kto.reszta = (kto.reszta + d).split(b"\n")
        return linie

    def _od_sowy(self):
        linie = self._linie(self, 0)
        if linie is None:
            self.koniec = True
            return
        for l in linie:
            d = json.loads(l)
            if d["t"] == "start":
                self.start(d)
            elif d["t"] == "stop":
                if d.get("nr") is not None and (not self.p or self.p.d.get("nr") != d["nr"]):
                    continue                         # dotyczył poprawki, której już nikt nie chciał, a gra coś innego
                if self.p:
                    self.zakoncz("zatrzymany", "stop")
                else:
                    self.pusc_wszystko()
                self.po_koncu = None
            elif d["t"] == "nie patrz":
                if self.p and self.p.d.get("nr") == d.get("nr"):
                    self.p.d["astra"] = None         # Astra już nie patrzy: nikt nie czyta dla niej okna
            elif d["t"] == "limit" and self.p:
                self.p.limit = self.p.t() + float(d["limit_s"])
            elif d["t"] == "raport" and self.p:
                self.powiedz(t="raport", powod=d.get("powod", ""), **self.raport(podglad=bool(d.get("podglad"))))
            elif d["t"] == "pasek":
                self.o_pasek.append(d)
                self.obraz_dla_astry.set()
            elif d["t"] == "rozstrzygnij" and self.p:
                self._rozstrzygnij(d["co"])
            elif d["t"] == "odpowiedz":
                self.do_modelu.odpowiedz(d["numer"], d["tekst"])
            else:
                self._inne(d)

    def _inne(self, d: dict):
        """Polecenia, które zna tylko dyżur (refleks_strona.py)."""

    # ---- programy ----
    def _zapas(self):
        if self.zapas is None:
            self.zapas = Program(self.katalog, self.sygnaly[next(self.kolej)][0])

    def start(self, d: dict):
        """Nowy przebieg albo podmiana programu w trakcie, gdy patrzy na to samo miejsce."""
        self.ruszal = time.perf_counter()
        if (po := d.get("po")) is not None:      # poprawka Astry należy do jednej gry: po „stop” i po zmianie Opusa ma nie ruszyć nic. Tu widać to na pewno, bo wiadomości przychodzą po kolei
            byl = self.p or self.po_koncu and self.po_koncu[0]
            if not byl or byl.d.get("nr") != po:
                self.powiedz(t="nie ruszyl", nr=d.get("nr"), blad="ta gra już się skończyła albo zmieniła")
                return
            if self.p is None and (self.po_koncu[2] not in WZNAWIA | (WRACA if d.get("wraca") else set()) or not d.get("wraca") and not WSTAJE.search(byl.d["program"])):
                self.powiedz(t="nie ruszyl", nr=d.get("nr"), blad="ta gra skończyła się na dobre")      # użytkownik przejął klawiaturę, minął czas albo program robił coś raz: drugi raz zrobiłby to samo
                return
            if self.p is None:                   # próba się skończyła: następna zaczyna od miejsca, w którym stanęła
                d |= {"stan": byl.stan, "nastawy": d.get("nastawy") or byl.nastawy, "sieci": (d.get("sieci") or {}) | ({byl.nauczone["klucz"]: byl.nauczone["plik"]} if byl.nauczone else {})}
        opis = tuple(d["oko"])
        podmiana = self.p is not None and self.oko is not None and self.oko.opis == (opis, d["W"], d["H"])
        if not podmiana:
            if self.p:
                self.zakoncz("zastąpiony nowym", "stop")
            byl = self.p or self.po_koncu and self.po_koncu[0]
            self.p = Przebieg(d)
            if d.get("stan") and byl:
                self.p.zaslonil, self.p.niepewne = byl.zaslonil, set(byl.niepewne)
            if po is not None:
                self.p.zdarzenia = byl.zdarzenia     # licznik jest jeden na całą grę
            self.nazwy.clear()
            self.pewnie.clear()
            self.napisy_pod.clear()
            self.poprzednie = self.po_koncu = None
            self.obraz_dla_astry.set()
            self.odczyt = None
            self.do_konca = None
            self.spojrz.set()
            if self.oko is None or self.oko.opis != (opis, d["W"], d["H"]) or self.oko.proces.poll() is not None:
                self._wlacz_oko(opis, d["W"], d["H"])
                if self.oko is None:
                    return
            if not d["z_przodu"] and d["wid"]:
                with contextlib.suppress(tlo.BrakOkna):
                    tlo.przygotuj(d["pid"], d["wid"])      # program w tle ma uważać to okno za czynne: inaczej połknąłby pierwszy klik
        else:
            if self.program is not None and self.poprzednie is None:
                self.poprzednie = self.p.d
            if not d.get("limit_zostaje"):        # poprawka Astry nie przedłuża gry, o którą prosił Opus
                self.p.limit, self.p.wolal = self.p.t() + float(d["limit_s"]), False
            elif self.p.nauczone:
                d["sieci"] = (d.get("sieci") or {}) | {self.p.nauczone["klucz"]: self.p.nauczone["plik"]}
            self.p.d, self.p.podmiana, self.p.zgoda = d, self.p.t(), bool(d.get("wolno")) and self.poprzednie is None      # stary program gra jeszcze chwilę, a zgoda jest na nowy: dostaje ją dopiero, gdy ruszy
            self.p.zgoda_od = time.time()
            d["nastawy"] = d.get("nastawy") or self.p.nastawy
            self.p.padl, self.p.proby, self.p.nastawy = 0, [], d["nastawy"]
        if "rozpoznaj" not in d["program"]:
            self.bystre.spij()
        if self.nowy:
            self.nowy[0].zabij()
        self._zapas()
        self.nowy, self.zapas = (self.zapas, d), None
        self._rusz_nowy()

    def _wlacz_oko(self, opis, W, H):
        if self.oko:
            self.oko.zgas()
        self.oko, self.prob_oka = None, 0
        self._nowe_oko(opis, W, H)

    def _nowe_oko(self, opis, W, H):
        self.pytania.clear()
        self.czytane_pod.clear()
        try:
            self.oko = Oko(self.katalog, opis, W, H, [*(w for _, w in self.sygnaly), self.bystre.sygnal])
        except OSError as b:
            self.zakoncz(f"nie widzę okna: {b}", "okno")

    def _rusz_nowy(self):
        if self.nowy and self.nowy[0].gotowy and self.oko and self.oko.patrzy and self.p and self.p.sprawdzone:
            p, d = self.nowy
            p.gotowy = False
            if not self.p.gral:
                self.p.start = time.perf_counter()
            self.czeka_na_stan = self.program is not None
            p.rusz({"czeka": self.czeka_na_stan, "stan": self.p.stan, "wyniki": self.bystre.plik if refleks_oko.jest() else None, "program": d["program"], "nastawy": d.get("nastawy"), "proby": d.get("proby"), "plik": self.oko.plik, "W": d["W"], "H": d["H"], "x0": d["obszar"][0], "y0": d["obszar"][1], "szer": d["szer"], "wys": d["wys"], "start": self.p.start})

    def _od_programu(self, f: int):
        p = next((x for x in (self.program, self.zapas, self.nowy and self.nowy[0]) if x and x.prosby == f), None)
        if p is None:
            return
        linie = self._linie(p, f)
        if linie is None:
            self._padl(p)
            return
        if len(p.reszta) > 1 << 20:
            self._odrzuc(p, "program wysyła coś, co nie jest prośbą")
            return
        for l in linie:
            try:
                nr, kiedy, co, *reszta = json.loads(l)
                znana = pasuje("cl", [nr, kiedy]) and (co in ("gotowy", "ruszyl", "daj stan") and not reszta or co == "koniec" and pasuje("t*", reszta) and 0 < len(reszta) < 3 or co in PROSBY)
            except (ValueError, TypeError):
                znana = False
            if not znana:
                self._odrzuc(p, "program wysłał prośbę, której refleks nie zna")
                return
            if co == "gotowy":
                p.gotowy = True
                self.powiedz(t="gotowe")
                self._rusz_nowy()
            elif self.nowy and p is self.nowy[0]:
                if co == "daj stan":                         # skompilował się: teraz stary oddaje stan i staje, więc nic nie policzy się dwa razy ani wcale
                    if self.program:
                        self._odpisz(self.program, b'[0, {}]\n')
                        self.za(STAN_S, self._daj_stan, ruch=False)
                    else:
                        self._daj_stan()
                elif co == "ruszyl":
                    podmieniony = self.program
                    if self.poprzednie is not None:
                        self.p.zgoda, self.p.zgoda_od = bool(self.p.d.get("wolno")), time.time()
                    self.program, self.nowy, self.p.gral, self.poprzednie = p, None, True, None
                    if podmieniony:
                        self.pusc_wszystko()
                        podmieniony.zabij()
                    p.zyje_o = time.perf_counter()
                    self.powiedz(t="ruszyl", nr=self.p.d.get("nr"), podmieniony=podmieniony is not None)
                    self._zapas()
                elif co == "koniec":                         # nie dał się nawet uruchomić
                    p.zabij()
                    self.nowy = None
                    if self.program:
                        self._zostaje_stary(reszta[0])
                    else:
                        self.zakoncz(*reszta)
                    return
            elif p is self.program and self.p:
                if co == "koniec":
                    self.konczy = reszta[0], reszta[1] if reszta[1:] and reszta[1] in ("sam", "doszedl", "blad") else "sam"
                    if self.konczy[1] == "blad" and not self._od_nowa(self.konczy[0]):
                        self.zakoncz(*self.konczy)
                    return
                self._bezpiecznie(self._prosba, nr, kiedy, co, reszta)
                if self.p is None:
                    return

    def _daj_stan(self):
        if self.czeka_na_stan and self.nowy and self.p:
            self.czeka_na_stan = False
            self.nowy[0].rusz({"stan": self.p.stan})

    def _stan(self, nr, kiedy, tekst: str, oddany):
        self.p.stan = tekst
        if oddany:
            self._daj_stan()

    ZAWSZE_WSTAJE = False

    def _od_nowa(self, blad: str) -> bool:
        """Program padł w trakcie gry: rusza jeszcze raz od pierwszej linii, a model dostaje błąd i film, gdy gra już trwa. Póki model poprawia, coś dalej gra.
        Tylko taki, który był na to pisany: ma stan albo gra próbami. Zwykły wpisałby drugi raz ten sam tekst albo włożył do koszyka drugą rzecz."""
        p = self.p
        if p.d.get("sama_wraca") or not self.ZAWSZE_WSTAJE and not WSTAJE.search(p.d["program"]):      # zepsuta poprawka Astry: Owlhands wraca do wersji sprzed niej
            return False
        if p.t() - p.podmiana < OD_NOWA_PO_S or p.padl >= OD_NOWA_RAZY or p.t() > p.limit - 1:
            return False
        r, stary = self.raport(), self.program
        self.pusc_wszystko()
        p.padl, p.podmiana, p.bez_programu_od = p.padl + 1, p.t(), time.perf_counter()      # przed zdjęciem programu: nadzór w drugim wątku liczy od tego, jak długo go nie ma
        self.program = None
        stary.zabij()
        d = p.d | {"nastawy": p.nastawy, "proby": self._proby()}
        self._zapas()
        self.nowy, self.zapas = (self.zapas, d), None
        self.powiedz(t="budzi", padl=blad, powod="", **r)
        self._rusz_nowy()
        return True

    def _proby(self) -> list:
        return [*(self.p.d.get("proby") or []), *self.p.proby][-PROB:]

    def _bezpiecznie(self, co, *a):
        """Jedna zła prośba ma skończyć przebieg i powiedzieć modelowi dlaczego, a nie położyć nadzorcę razem z powodem, notatkami i filmem."""
        try:
            co(*a)
        except tlo.BrakOkna:
            koniec = "okno zniknęło", "okno"
        except Zle as b:
            koniec = str(b), "blad"
        except Exception as b:  # noqa: BLE001
            koniec = f"{type(b).__name__}: {b}", "blad"
        else:
            return
        if self.p:
            self.zakoncz(*koniec)

    def _prosba(self, nr, kiedy, co: str, reszta: list):
        if co not in PROSBY or not pasuje(PROSBY[co], reszta):
            raise Zle(f"{co}() dostało złą wartość: {', '.join(map(str, reszta))[:120]}")
        if co == "trzymaj":   # liczy się ostatnie, a puszczenie nie ma na co czekać
            self.czekaja = collections.deque(x for x in self.czekaja if x[3] != "trzymaj")
        if co in KLAWIATURA | MYSZ and (co != "trzymaj" or reszta) and (self.czekaja or self._blokada(co, reszta)):
            self.czekaja.append((time.perf_counter(), nr, kiedy, co, reszta))
        else:
            getattr(self, "_" + co)(nr, kiedy, *reszta)

    def _blokada(self, co: str, reszta: list) -> str:
        """Na co ten ruch musi poczekać; pusto, gdy na nic."""
        if co in KLAWIATURA:
            return "pisanie" if time.perf_counter() < self.pisze_do else "" if self.p.fokus_znany else "klawisze"
        if co == "mysz" and (not reszta[2] or self.mysz_dol):     # ciągnięcie i samo najechanie niczego nie naciskają, a puszczenie po ciągnięciu upuszcza
            return "" if reszta[2] is not False or not self.mysz_dol or self._cel_znany(*reszta[:2]) else "kliki"
        konce = [reszta[:2], reszta[2:4]] if co == "przeciagnij" else [reszta[:2]]   # przeciągnięcie ma dwa cele: upuszczone na koszu kasuje
        for x, y in konce:
            self._w_obszarze(x, y)
        return "" if all([self._cel_znany(x, y) for x, y in konce]) else "kliki"

    def _czekajace(self):
        """Ruchy, które czekały, po kolei. Na ślepo nie idzie żaden: gdy zajęte okno przez sekundę nie powie, w co by trafił, przepada.
        Tylko trzymanie czeka dalej, bo mówi, co ma być wciśnięte teraz, a nie co się zdarzyło."""
        while self.czekaja and self.p:
            _, nr, kiedy, co, reszta = self.czekaja[0]
            if na := self._blokada(co, reszta):
                stare = [x for x in self.czekaja if x[3] != "trzymaj" and time.perf_counter() - x[0] > CZEKA_S] if na != "pisanie" else []
                for x in stare:
                    self.czekaja.remove(x)
                    if x[3] == "mysz" and x[4][2] is False:
                        self._podnies()
                    self._zanotuj(0, 0, PRZEPADA["klawisze" if x[3] in KLAWIATURA else "kliki"])
                return
            self.czekaja.popleft()
            getattr(self, "_" + co)(nr, kiedy, *reszta)

    def _odrzuc(self, p: Program, powod: str):
        if p is self.program and self.p:
            self.zakoncz(powod, "blad")
        else:
            self._padl(p)

    def _zostaje_stary(self, blad: str):
        """Nowy program nie ruszył, a stary gra dalej: zakazy i treść do puszczenia od nowa mają być jego. Zgody nie odzyskuje, bo pytanie dotyczyło już nowego."""
        if self.poprzednie is not None:
            self.p.d, self.poprzednie = self.poprzednie | {"nr": self.p.d.get("nr")}, None
        self.p.zgoda = False
        self.powiedz(t="nie ruszyl", nr=self.p.d.get("nr"), blad=blad)

    def _padl(self, p: Program):
        if p is self.zapas:
            p.zabij()
            self.zapas = None
        elif self.nowy and p is self.nowy[0]:
            self.nowy = None
            blad = p.zabij()
            if self.program and self.p:
                self._zostaje_stary(f"program nie ruszył: {blad}")
            elif self.p:
                self.zakoncz(f"program nie ruszył: {blad}", "blad")
        elif p is self.program:
            self.program = None
            self.zakoncz(f"proces programu padł: {p.zabij()}", "blad")

    def _od_oka(self):
        try:
            self._sluchaj_oka(self.oko)
        except Exception as b:  # noqa: BLE001  (zepsute oko ma skończyć przebieg z powodem, a nie położyć nadzorcę)
            if self.oko:
                self.oko.zgas()
            self.oko = None
            if self.p:
                self.zakoncz(f"nie widzę okna: {type(b).__name__}: {b}", "okno")

    def _sluchaj_oka(self, o: Oko):
        linie = self._linie(o, o.proces.stdout.fileno())
        for d in map(json.loads, linie) if linie is not None else [{"t": "koniec", "powod": "oko zgasło"}]:
            if d["t"] == "patrzy":
                o.otworz()
                self.bystre.patrz(o.plik, o.W, o.H)
                self._rusz_nowy()
            elif d["t"] == "napisy":
                kto, numer = self.pytania.pop(d["nr"], (None, 0))
                if kto == "pod klikiem":
                    self._przeczytane_pod(numer, d["napisy"])
                elif kto is not None and not self._oddaj(kto, numer, d["napisy"]):
                    return
            elif d["t"] == "koniec":
                o.zgas()
                self.oko, self.prob_oka = None, self.prob_oka + 1
                if self.p and self.program is None and self.prob_oka < 3:     # start obrazu czasem się nie udaje za pierwszym razem
                    self._nowe_oko(o.opis[0], o.W, o.H)
                elif self.p:
                    self.zakoncz(f"nie widzę okna: {d['powod']}", "okno")
                return
            else:
                self._inne_oka(d)

    def _inne_oka(self, d: dict):
        """Wiadomości, które wysyła tylko ukryta strona (refleks_strona.py)."""

    def _oddaj(self, kto: Program, numer: int, dane) -> bool:
        """Odpowiedź na pytanie programu. Fałsz: program jej nie odbiera i przebieg się skończył."""
        if kto is self.program and not self._odpisz(kto, (json.dumps([numer, dane], ensure_ascii=False) + "\n").encode()):
            self.zakoncz("program pyta, ale nie odbiera odpowiedzi", "blad")
            return False
        return True

    @staticmethod
    def _odpisz(p: Program, dane: bytes) -> bool:
        """Fałsz: program nie czyta, a potok jest pełny."""
        koniec = time.perf_counter() + 0.2
        while dane:
            try:
                dane = dane[os.write(p.odpowiedzi, dane):]
            except BlockingIOError:
                if time.perf_counter() > koniec:
                    return False
                select.select([], [p.odpowiedzi], [], 0.02)
            except OSError:
                return True      # program właśnie padł, a o tym powie jego własny potok
        return True

    # ---- ruchy: wszystko w jednym wątku, więc po kolei i bez zamków ----
    def za(self, s: float, co, ruch: bool = True):
        kiedy = time.perf_counter() + s
        self.rusza_do = max(self.rusza_do, kiedy) if ruch else self.rusza_do
        heapq.heappush(self.plan, (kiedy, next(self.nr), co))

    def _zaplanowane(self):
        while self.plan and self.plan[0][0] <= time.perf_counter() + 0.0003:
            _, _, co = heapq.heappop(self.plan)
            self._bezpiecznie(co)

    def _zapisz(self, opis: str, kiedy: float, miejsce=None, klucz: str = ""):
        p, teraz = self.p, time.perf_counter()
        p.ruchy.append((teraz - p.start, opis, miejsce))
        p.licz[klucz or opis] += 1
        if kiedy:
            p.opoznienia.append(teraz - kiedy)
        p.ostatnie.append(teraz)
        if len(p.ostatnie) == NAJWIECEJ_NA_S and teraz - p.ostatnie[0] < 1:
            raise Zle(f"program zasypuje okno ruchami (ponad {NAJWIECEJ_NA_S} na sekundę)")

    @staticmethod
    def _nazwa(k: str) -> str:
        k = str(k).lower()
        return rece.ALIASY.get(POLSKIE.get(k, k), POLSKIE.get(k, k))

    def _kod(self, k: str) -> int:
        n = self._nazwa(k)
        if n in rece.MODYFIKATORY and n != "shift":
            raise Zle(f"klawisza „{k}” refleks nie naciska: skróty z Command, Control i Option robisz sama, zwykłą akcją")
        if n == "shift":
            return 56
        if n not in rece.KLAWISZE:
            raise Zle(f"nie znam klawisza „{k}”. Są: litery, cyfry, left, right, up, down, space, return, escape, tab, shift")
        if (a := self._astra()) is not None and n not in ASTRY_ZWYKLE and n not in {self._nazwa(x) for x in a["klawisze"]}:
            raise Zle(f"poprawka Astry chciała nacisnąć „{k}”, a takiego klawisza nie wolno jej dodać")
        return rece.KLAWISZE[n]

    def _astra(self) -> dict | None:
        """Zakazy programu, który teraz gra; None, gdy pisał go sam Opus. Przy podmianie przez chwilę gra jeszcze stary, więc liczą się jego, a nie tego, który dopiero wstaje."""
        return (self.poprzednie or self.p.d).get("astra_pisze")

    def _astrze_nie_wolno(self, prosba: str, co: str):
        """Treść programu da się napisać okrężnie, więc zakaz działa dopiero tutaj, na prawdziwej prośbie."""
        if (a := self._astra()) is not None and prosba not in a.get("wolno", ()):
            raise Zle(f"poprawka Astry chciała {co}, a tego jej nie wolno")

    def _klawisz(self, kod: int, wcisniety: bool):
        pid = self.dol.get(kod) or self.p.d["pid"]
        if wcisniety:
            self.dol[kod] = pid
        else:
            self.dol.pop(kod, None)
        tlo._klawisz(self.zr, pid, kod, wcisniety)
        if kod == TAB and wcisniety:
            self._nie_wiadomo()

    def _nie_wiadomo(self):
        """Po Tab i po kliku w przycisk albo pole klawiatura mogła przejść gdzie indziej. Zanim pójdzie następny klawisz, trzeba spojrzeć, na czym stoi."""
        self.p.zmian += 1
        self.spojrz.set()

    def _sprawdz_guzik(self, kod: int, k: str):
        """Spacja i Return naciskają to, na czym stoi klawiatura. Zakupu, wysłania i kasowania refleks tak nie zrobi, tak samo jak klikiem."""
        if (nazwa := self.p.guzik.get(kod)) and self._zakazany(nazwa):        # dopiero teraz, a nie przy spojrzeniu: w międzyczasie mógł wejść program z poprawką Astry
            self._za_zgoda(nazwa, f"klawisz „{k}” nacisnąłby teraz „{nazwa}”, a tego refleks sam nie robi. Jeśli to potrzebne, zrób to sama zwykłą akcją")

    def _za_zgoda(self, nazwa: str, odmowa: str):
        """Zakup, wysłanie i kasowanie: tylko gdy użytkownik zgodził się na to przed startem, i tylko raz."""
        if not self.p.zgoda:
            raise Zle(odmowa)
        if not 0 <= time.time() - self.p.zgoda_od <= ZGODA_S:
            raise Zle(f"zgoda na „{nazwa}” była na {ZGODA_S // 60} minut i minęła. Jeśli to nadal potrzebne, zapytaj użytkownika jeszcze raz")
        self.p.zgoda = False
        self._zanotuj(0, 0, f"za zgodą użytkownika nacisnął „{nazwa}”")

    def _wolno_pisac(self, co: str) -> bool:
        """W polu tekstowym zwykłe klawisze nie grają, tylko piszą. Program ma stanąć i powiedzieć o tym modelowi, zamiast wpisywać spacje w czyjąś wiadomość."""
        if self.p.blokowane:
            if self.p.blokowane not in self.p.mowil_o:
                self.p.mowil_o.add(self.p.blokowane)
                raise Zle(f"klawiatura jest w polu tekstowym {self.p.blokowane}, więc {co} pisałoby w nim zamiast sterować. Kliknij najpierw w to, czym sterujesz, albo użyj pisz()")
            return False
        return True

    def _nacisnij(self, nr, kiedy, k: str, ms: float):
        kod = self._kod(k)
        if kod in self.dol or not self._wolno_pisac(f"„{k}”"):
            return
        self._sprawdz_guzik(kod, k)
        self._klawisz(kod, True)
        self._zapisz(self._znak(k), kiedy)
        self.za(min(max(ms, 12), 5000) / 1000, lambda: kod in self.dol and kod not in self.trzymane and self._klawisz(kod, False))

    def _znak(self, k: str) -> str:
        n = self._nazwa(k)
        return STRZALKI.get(n, n)

    def _trzymaj(self, nr, kiedy, *klawisze):
        chce = {self._kod(k): k for k in klawisze}
        if chce and not self._wolno_pisac("trzymanie klawiszy"):
            return
        for kod in self.trzymane - set(chce):
            self._klawisz(kod, False)
        for kod in set(chce) - self.trzymane:
            self._sprawdz_guzik(kod, chce[kod])
            if kod not in self.dol:
                self._klawisz(kod, True)
        self.trzymane = set(chce)
        self._zapisz("trzyma " + "+".join(self._znak(k) for k in klawisze) if klawisze else "puszcza", kiedy)

    def cel(self, x: float, y: float) -> tuple:
        """(pid, okno, punkt na ekranie, punkt w oknie) dla punktu ze zrzutu."""
        d, (ex, ey) = self.p.d, self._na_ekranie(x, y)
        if not d["wid"] and (tlo.przedni_pid() or d["pid"]) != d["pid"]:
            raise Zle("z przodu jest już inny program")
        wid, pid = (d["wid"], d["pid"]) if d["wid"] else (tlo._pod_punktem(ex, ey) or (0, 0))[:2]
        if not wid:
            raise Zle(f"w punkcie {round(x)}, {round(y)} nie ma żadnego okna")
        ox, oy, _, _ = tlo.ramka_okna(wid)
        return pid, wid, (ex, ey), (ex - ox, ey - oy)

    def _na_ekranie(self, x: float, y: float) -> tuple[float, float]:
        d = self.p.d
        ox, oy = tlo.ramka_okna(d["wid"])[:2] if d["wid"] else (0, 0)     # okno mogło się przesunąć: liczy się miejsce w nim, a nie na ekranie
        return ox + d["rog"][0] + x * d["skala"], oy + d["rog"][1] + y * d.get("skala_y", d["skala"])

    def _w_obszarze(self, x: float, y: float):
        x0, y0, x1, y1 = self.p.d["obszar"]
        if not (x0 <= x < x1 and y0 <= y < y1):
            raise Zle(f"punkt {round(x)}, {round(y)} leży poza obszarem refleksu ({x0}, {y0}, {x1}, {y1})")

    @staticmethod
    def _miejsce(c: tuple) -> tuple:
        return c[1], int(c[3][0]) // 12, int(c[3][1]) // 12

    def _cel_znany(self, x: float, y: float) -> bool:
        """Czy wiadomo, co jest pod klikiem. O to samo nie pyta drugi raz, dopóki przycisk wygląda tak samo: „Dalej” potrafi w tym samym miejscu zmienić się w „Kup teraz”."""
        c, teraz = self.cel(x, y), time.perf_counter()
        klucz, tu = self._miejsce(c), (round(x - self.p.d["obszar"][0]), round(y - self.p.d["obszar"][1]))
        napis = self._astra() is None or self._napis_znany(klucz, tu)      # najpierw to, bo oba pytania mają iść naraz
        (rola, _), od, wtedy = self.nazwy.get(klucz) or (("", ""), -1e9, None)
        zywe = rola in GUZIKI | POLA
        if teraz - od < SWIEZE_S or not zywe and teraz - od < BEZ_NAZWY_S or zywe and teraz - od < NAZWA_S and not (cv2.absdiff(self.oko.okolica(*tu), wtedy) > 24).any():
            return napis
        if klucz not in self.spytane:
            self.spytane.add(klucz)
            self.do_spytania.put((klucz, c[0], c[1], *c[3], self.oko.okolica(*tu)))
        return False

    def _napis_znany(self, klucz: tuple, tu: tuple) -> bool:
        """Czy wiadomo, co jest napisane pod klikiem na samym obrazie. Przycisk narysowany w grze nie ma nazwy w systemie, a „Kup” może być na nim tak samo."""
        teraz, (_, od, wtedy) = time.perf_counter(), self.napisy_pod.get(klucz) or ("", -1e9, None)
        if teraz - od < SWIEZE_S or teraz - od < BEZ_NAZWY_S and not (cv2.absdiff(self.oko.okolica(*tu), wtedy) > 24).any():
            return True
        if klucz not in self.czytane_pod and len(self.czytane_pod) < PYTAN:
            self.czytane_pod.add(klucz)
            n, (szer, wys) = next(self.nr), POD_KLIKIEM
            x, y = max(0, min(tu[0] - szer // 2, self.oko.W - szer)), max(0, min(tu[1] - wys // 2, self.oko.H - wys))
            self.pytania[n] = "pod klikiem", (klucz, tu, self.oko.okolica(*tu))
            self.oko.proces.stdin.write(f"czytaj {n} {x} {y} {min(szer, self.oko.W)} {min(wys, self.oko.H)}\n".encode())
            self.oko.proces.stdin.flush()
        return False

    def _przeczytane_pod(self, dane: tuple, napisy: list):
        klucz, (x, y), wyglad = dane
        self.czytane_pod.discard(klucz)
        blisko = [str(t) for t, x0, y0, x1, y1, *_ in napisy if x0 - POD_KLIKIEM[0] / 2 <= x <= x1 + POD_KLIKIEM[0] / 2 and y0 - NAPIS_BLISKO <= y <= y1 + NAPIS_BLISKO]     # w poziomie wszystko, co przeczytane: przycisk bywa szeroki
        self.napisy_pod[klucz] = blisko, time.perf_counter(), wyglad

    def _narysowane(self, miejsce: tuple) -> str:
        """Groźny napis z obrazu w miejscu kliku. Sprawdza też całość: „Kup” i „teraz” bywają w dwóch wierszach."""
        if self._astra() is None:
            return ""
        t = (self.napisy_pod.get(miejsce) or ([],))[0]
        return next((n for n in [*t, " ".join(t)] if self._zakazany(n)), "")

    def _pytaj_o_cele(self):
        """Osobny wątek: zajęte okno każe czekać na odpowiedź pół sekundy, a „stop” i inne ruchy nie mogą."""
        while True:
            klucz, pid, wid, wx, wy, wyglad = self.do_spytania.get()
            with contextlib.suppress(Exception):       # okno mogło właśnie zniknąć, a o tym powie nadzór
                co, stare, teraz = pod_klikiem(pid, wid, wx, wy), self.nazwy.get(klucz), time.perf_counter()
                if co is not None:
                    self.pewnie[klucz] = teraz
                elif stare and stare[0][0] not in GUZIKI | POLA and teraz - self.pewnie.get(klucz, -1e9) < 10:
                    co = stare[0]                      # przed chwilą było tam płótno gry, a ta jest teraz zajęta: nadal nim jest. Liczy się od ostatniej prawdziwej odpowiedzi
                if co is not None:
                    self.nazwy[klucz] = co, teraz, wyglad
            self.spytane.discard(klucz)
            os.write(self.budzik_w, b"x")

    def _sprawdz_cel(self, c: tuple):
        """Zakup, wysłanie i kasowanie robi się zwykłą akcją, z pytaniem do użytkownika."""
        (rola, nazwa), _, _ = self.nazwy[self._miejsce(c)]
        zly = nazwa if self._zakazany(nazwa) else self._narysowane(self._miejsce(c))
        if zly:
            nazwa = zly
            self._za_zgoda(nazwa, f"klik trafiłby w „{nazwa}”, a tego refleks sam nie naciska. Jeśli to potrzebne, kliknij to sama zwykłą akcją")
        if rola in GUZIKI | POLA:
            self._nie_wiadomo()

    def _sprawdz_upuszczenie(self, x: float, y: float, skad: tuple | None = None):
        """Przeciągnięcie ma dwa cele: rzecz upuszczona na koszu znika tak samo jak po kliku w „Usuń”. Puszczenie tam, gdzie przycisk został wciśnięty, sprawdził już sam klik."""
        miejsce = self._miejsce(self.cel(x, y))
        if miejsce != self._miejsce(skad or self.mysz_skad) and (self._zakazany(nazwa := (self.nazwy.get(miejsce) or (("", ""),))[0][1]) or (nazwa := self._narysowane(miejsce))):
            self._za_zgoda(nazwa, f"rzecz spadłaby na „{nazwa}”, a tego refleks sam nie robi. Jeśli to potrzebne, przeciągnij ją sama zwykłą akcją")

    def _upusc(self, ten: int, x: float, y: float, do: float):
        """Koniec przeciągania. Od pierwszego sprawdzenia minęło do pięciu sekund, a pod rzeczą mogło w tym czasie stanąć co innego, więc patrzy jeszcze raz."""
        if not self.p or not self.mysz_dol or self.mysz_dol[2] != ten:
            return
        if not self._cel_znany(x, y):
            return self.za(0.01, lambda: self._upusc(ten, x, y, do)) if time.perf_counter() < do else self._podnies()
        try:
            self._sprawdz_upuszczenie(x, y)
        except Zle:
            self._podnies()
            raise
        if self.mysz_dol[0][2] != self._na_ekranie(x, y):   # program ruszył w tym czasie myszą
            self._ciagnij(x, y)
        self._podnies(tylko=ten, tutaj=True)

    def _zakazany(self, nazwa: str) -> bool:
        """Jedno miejsce na to pytanie: klik, upuszczenie i klawisz mają odmawiać tak samo. Program z poprawką Astry nie rusza też niczego z ceną."""
        return self._groznie(nazwa) or self._astra() is not None and refleks_zmiany.kosztuje(nazwa)

    def _groznie(self, nazwa: str) -> bool:
        return bool(nazwa) and ryzyko.grozny_cel(nazwa, self.p.d.get("slowa", ""))

    def _ruch_myszy(self, c: tuple, typ: int, faza: int = 0, ktory: int = 0, przycisk: int = 0):
        pid, wid, ekran, w_oknie = c
        tlo._mysz(self.zr, pid, wid, typ, ekran, w_oknie, przycisk, ktory, faza, 3, next(tlo._grupy))

    def _wcisnij(self, c: tuple, przycisk: str = "lewy"):
        dol, _, _, numer = tlo.PRZYCISKI[przycisk]
        self._ruch_myszy(c, tlo.RUCH, faza=2)
        self._ruch_myszy(c, dol, 0, 1, numer)
        self.mysz_dol, self.mysz_skad = (c, przycisk, next(self.nr)), c

    def _podnies(self, tylko: int | None = None, tutaj: bool = False):
        """tutaj: miejsce upuszczenia jest sprawdzone. Bez tego (program skończył się w połowie ciągnięcia, klika już co innego, na koszu nie wolno) rzecz wraca tam, skąd ją wziął."""
        if self.mysz_dol is None or tylko is not None and self.mysz_dol[2] != tylko:
            return
        c, przycisk, _ = self.mysz_dol
        self.mysz_dol = None
        if not tutaj and c != self.mysz_skad:
            c = self.mysz_skad
            self._ruch_myszy(c, tlo.PRZYCISKI[przycisk][2], 0, 1, tlo.PRZYCISKI[przycisk][3])
        self._ruch_myszy(c, tlo.PRZYCISKI[przycisk][1], 0, 1, tlo.PRZYCISKI[przycisk][3])

    def _ciagnij(self, x: float, y: float):
        """Ruch należy do okna, w którym przycisk został wciśnięty, choćby mysz była już nad innym: tak działa prawdziwe przeciąganie."""
        if self.mysz_dol:
            (pid, wid, _, _), przycisk, nr = self.mysz_dol
            (ex, ey), (ox, oy, _, _) = self._na_ekranie(x, y), tlo.ramka_okna(wid)
            c = pid, wid, (ex, ey), (ex - ox, ey - oy)
            self.mysz_dol = c, przycisk, nr
            self._ruch_myszy(c, tlo.PRZYCISKI[przycisk][2], 0, 1, tlo.PRZYCISKI[przycisk][3])

    def _klik(self, nr, kiedy, x: float, y: float, ms: float, przycisk: str):
        self._w_obszarze(x, y)
        if przycisk not in tlo.PRZYCISKI:
            raise Zle(f"nie ma przycisku „{przycisk}”: lewy, prawy albo srodkowy")
        c = self.cel(x, y)
        self._sprawdz_cel(c)
        self._podnies()
        self._wcisnij(c, przycisk)
        ten = self.mysz_dol[2]
        self._zapisz(f"klik {round(x)},{round(y)}", kiedy, (x, y), "klik")
        self.za(min(max(ms, 8), 5000) / 1000, lambda: self._podnies(tylko=ten))

    def _mysz(self, nr, kiedy, x: float, y: float, wcisnieta):
        self._w_obszarze(x, y)
        if wcisnieta and self.mysz_dol is None:
            c = self.cel(x, y)
            self._sprawdz_cel(c)
            self._wcisnij(c)
            self._zapisz(f"wciska {round(x)},{round(y)}", kiedy, (x, y), "wciska mysz")
        elif self.mysz_dol is not None:
            if wcisnieta is False:
                try:
                    self._sprawdz_upuszczenie(x, y)
                except Zle:
                    self._podnies()
                    raise
            self._ciagnij(x, y)
            self._zapisz(f"ciągnie {round(x)},{round(y)}", kiedy, (x, y), "ciągnie")
            if wcisnieta is False:
                self._podnies(tutaj=True)
        elif wcisnieta is None:
            self._najedz(self.cel(x, y))
            self._zapisz(f"mysz {round(x)},{round(y)}", kiedy, (x, y), "mysz")

    def _najedz(self, c: tuple):
        """O tym, nad czym jest mysz, mówi programom system, a on zna jedną strzałkę. Dlatego tylko tutaj refleks ją pożycza, i tylko w oknie, na które użytkownik patrzy."""
        if tlo.przedni_pid() != c[0]:
            raise Zle("mysz() bez wciśniętego przycisku działa tylko w oknie, które jest z przodu. Gdy wystarczy ciągnięcie, zacznij od mysz(x, y, True)")
        teraz, jest = time.perf_counter(), rece.pozycja_myszy()
        if self.kursor is None:
            self.kursor = jest, jest, 0.0
        skad, moja, ustepuje = self.kursor
        if abs(jest[0] - moja[0]) + abs(jest[1] - moja[1]) > 6:      # użytkownik sam ruszył myszą
            skad, ustepuje = jest, teraz + 1.5
        if teraz >= ustepuje:
            rece._przesun(*c[2])
            moja = c[2]
        else:
            moja = jest
        self.kursor = skad, moja, ustepuje

    def _przeciagnij(self, nr, kiedy, x0, y0, x1, y1, ms):
        self._w_obszarze(x0, y0)
        self._w_obszarze(x1, y1)
        c = self.cel(x0, y0)
        self._sprawdz_cel(c)
        self._sprawdz_upuszczenie(x1, y1, c)
        self._podnies()
        self._wcisnij(c)
        ms = min(max(ms, 20), 5000)
        ten, krokow, s = self.mysz_dol[2], max(3, round(ms / 8)), ms / 1000
        for i in range(1, krokow + 1):
            u = i / krokow
            self.za(s * u, lambda u=u: self.p and self.mysz_dol and self.mysz_dol[2] == ten and self._ciagnij(x0 + (x1 - x0) * u, y0 + (y1 - y0) * u))
        if s > 0.3:
            self.za(s - 0.15, lambda: self.p and self._cel_znany(x1, y1))   # odpowiedź ma już być, gdy przyjdzie puszczać
        self.za(s + 0.008, lambda: self._upusc(ten, x1, y1, time.perf_counter() + CZEKA_S))
        self._zapisz(f"przeciąga {round(x0)},{round(y0)} → {round(x1)},{round(y1)}", kiedy, (x1, y1), "przeciąga")

    def _przewin(self, nr, kiedy, ile: int, x, y):
        x0, y0, x1, y1 = self.p.d["obszar"]
        x, y = (x0 + x1) / 2 if x is None else x, (y0 + y1) / 2 if y is None else y
        self._w_obszarze(x, y)
        pid, wid, ekran, w_oknie = self.cel(x, y)
        tlo._kolko(self.zr, pid, wid, ekran, w_oknie, min(max(ile, -5000), 5000), w_pikselach=True)
        self._zapisz(f"przewija {ile}", kiedy, None, "przewija")

    def _pisz(self, nr, kiedy, tekst: str):
        """Znak po znaku, w planie: długi tekst nie zatrzymuje ani „stop”, ani reszty nadzoru."""
        self._astrze_nie_wolno("pisz", "wpisać tekst")
        if set(tekst) & set("\n\r\t"):
            raise Zle("pisz() nie naciska Return ani Tab, bo to mogłoby coś wysłać")
        if len(tekst) > ZNAKOW:
            raise Zle(f"pisz() przyjmuje najwyżej {ZNAKOW} znaków. Dłuższy tekst wpisz sama zwykłą akcją")
        pid, znaki = self.p.d["pid"], rece.kawalki(tekst, True)

        def znak(kod, litera):       # klawiatura potrafi przejść gdzie indziej w połowie tekstu
            if self.p.blokowane == "z hasłem":
                raise Zle("w pole hasła refleks nie pisze")
            if kod == SPACJA:
                self._sprawdz_guzik(kod, "spacja")
            for wcisniety in (True, False):
                tlo._klawisz(self.zr, pid, kod, wcisniety, 0, litera)
        for i, (kod, litera) in enumerate(znaki):
            self.za(i * rece.PAUZA_ZNAKU_S, lambda kod=kod, litera=litera: znak(kod, litera))
        self.pisze_do = time.perf_counter() + len(znaki) * rece.PAUZA_ZNAKU_S
        self.za(len(znaki) * rece.PAUZA_ZNAKU_S + 0.001, lambda: None)     # budzi pętlę: klawisze, które czekały na koniec pisania
        self._zapisz(f"pisze „{tekst[:20]}”", kiedy, None, "pisze")

    # ---- to, co program mówi modelowi ----
    def _zyje(self, nr, kiedy, klatek: int, srednio: float, najdluzej: float):
        self.program.zyje_o = time.perf_counter()
        self.program.klatek = klatek
        self.program.praca.append(srednio)
        self.program.najdluzej = max(self.program.najdluzej, najdluzej)

    def _zanotuj(self, nr, kiedy, tekst: str):
        n = self.p.notatki
        if n and n[-1][1] == tekst:
            n[-1][2] += 1
            return
        n.append([round(self.p.t(), 2), tekst, 1])
        if len(n) > 3000:            # „koniec, wynik 332” przychodzi na samym końcu, więc przerzedzamy stare, zamiast gubić nowe
            n[:] = wybierz(n, lambda x: x[1], 1500)

    def _zdjecie(self, nr, kiedy, opis: str):
        k = (self.oko.klatka(nr) or self.oko.klatka()) if self.oko else None
        if k:
            self.p.zdjecia.append((k[1] - self.p.start, cv2.resize(k[2], self.p.kafel, interpolation=cv2.INTER_AREA), opis))
            if len(self.p.zdjecia) > 40:
                self.p.zdjecia = wybierz(self.p.zdjecia, lambda z: z[2], 20)

    def _czytaj(self, nr, kiedy, pytanie: int, x, y, szer, wys):
        if len(self.pytania) >= PYTAN or not self.oko:
            return            # program po sekundzie uzna, że nic nie przeczytał
        n = next(self.nr)
        self.pytania[n] = self.program, pytanie
        self.oko.proces.stdin.write(f"czytaj {n} {x} {y} {szer} {wys}\n".encode())
        self.oko.proces.stdin.flush()

    # ---- rozumienie: odpowiedź przychodzi później, a ruchy i „stop” idą w tym czasie swoim trybem ----
    def _gdzie(self, nr, kiedy, numer: int, co: str, x, y, szer, wys, ile: int):
        self._zrozum(nr, numer, (x, y, szer, wys), lambda w: self.rozumie.gdzie(co, w, min(max(ile, 1), 12)))

    def _pytaj(self, nr, kiedy, numer: int, pytanie: str, x, y, szer, wys):
        self._zrozum(nr, numer, (x, y, szer, wys), lambda w: self.rozumie.pytaj(pytanie, (x, y, szer, wys), w))

    def _zrozum(self, nr, numer: int, okno: tuple, praca):
        k = (self.oko.klatka(nr) or self.oko.klatka()) if self.oko else None
        x, y, szer, wys = okno
        o = k[2][max(0, y):y + wys, max(0, x):x + szer].copy() if k else None
        if o is None or not o.size or self.mysli >= PYTAN:
            self._oddaj(self.program, numer, {"blad": "za dużo pytań naraz"})
            return
        program, d = self.program, self.p.d
        self.mysli += 1

        def zrob():
            try:
                elementy, tekst, adres = self._okno(d)
                w = praca(refleks_rzeczy.Widok(o, [(n, r, (q[0] - x, q[1] - y, q[2] - x, q[3] - y)) for n, r, q in elementy], tekst, adres))
            except Exception as b:  # noqa: BLE001  (okno mogło zniknąć w trakcie)
                w = {"blad": f"{type(b).__name__}: {b}"[:200]}
            self.zrozumiane.put((program, numer, w | {"klatka": k[0]}))
            os.write(self.budzik_w, b"x")
        threading.Thread(target=zrob, daemon=True).start()

    def _rozdaj(self):
        while not self.zrozumiane.empty():
            program, numer, w = self.zrozumiane.get()
            self.mysli -= 1
            if w.get("blad") and self.p and program is self.program:
                self._zanotuj(0, 0, f"bez odpowiedzi: {refleks_rzeczy.rodzaj_przeszkody(w['blad'])}")
            self._oddaj(program, numer, w)

    def _okno(self, d: dict) -> tuple[list, str, str]:
        """(nazwane rzeczy z ramkami w pikselach klatki, tekst okna, adres). To samo okno czytane drugi raz w tej samej sekundzie mówi to samo."""
        teraz = time.perf_counter()
        if self.odczyt is None or teraz - self.odczyt[0] > 1.0:
            self.odczyt = teraz, *self._czytaj_okno(d)
        return self.odczyt[1:]

    def _czytaj_okno(self, d: dict) -> tuple[list, str, str]:
        if not d["wid"]:
            return [], "", ""
        elementy, teksty = tlo.przeczytaj(d["pid"], d["wid"], 0.8)
        (rx, ry), sx, sy, (x0, y0, _, _) = d["rog"], d["skala"], d.get("skala_y", d["skala"]), d["obszar"]
        w = []
        for e in elementy:
            (x, y, s, h), nazwa = e["ramka"], e["nazwa"] or e["srodek"] or e["podpowiedz"]
            if nazwa and e["widac"]:
                w.append((" ".join(nazwa.split())[:200], e["rola"], ((x - rx) / sx - x0, (y - ry) / sy - y0, (x + s - rx) / sx - x0, (y + h - ry) / sy - y0)))
        return w, "\n".join(teksty), ""

    def _odswiez(self, nr, kiedy, numer: int):
        raise Zle("odswiez() działa tylko w dyżurze strony. W zwykłym oknie naciśnij klawisz albo przycisk, który to robi")

    # ---- szybkie oko: rzeczy z nazwy na każdej klatce ----
    def _rozpoznaj(self, nr, kiedy, co: str, x0, y0, x1, y1):
        try:
            co = json.loads(co)
        except ValueError:
            co = None
        if not isinstance(co, dict) or not 0 < len(co) <= 6 or not all(isinstance(v, str) and v.strip() for v in co.values()):
            raise Zle("rozpoznaj() potrzebuje nazw z opisami po angielsku, najwyżej sześciu")
        d = self.p.d
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(d["W"], x1), min(d["H"], y1)
        if x1 - x0 < 32 or y1 - y0 < 32:
            raise Zle("rozpoznaj(): obszar jest za mały")
        self.p.klucz_oka = json.dumps([co, [x1 - x0, y1 - y0]], ensure_ascii=False, sort_keys=True)      # czego się uczy i w jakim oknie: po tym zapamiętana sieć trafia do właściwego programu
        siec = (d.get("sieci") or {}).get(self.p.klucz_oka)
        if not self.bystre.szukaj(co, [x0, y0, x1, y1], siec if siec and os.path.exists(siec) else None):
            self._zanotuj(0, 0, "szybkiego oka tu nie ma, więc rzeczy wskazuje model, a śledzi je wygląd")

    def _od_bystrego(self):
        while not self.bystre.zdarzenia.empty():
            d = self.bystre.zdarzenia.get()
            if not self.p:
                continue
            if d["t"] == "uwaga":
                self._zanotuj(0, 0, f"oko: {d['tekst']}")
            elif d["t"] == "padlo":
                self._zanotuj(0, 0, "szybkie oko padło" + (" i wstaje od nowa" if self.bystre.co and self.p.padlo_oko < OD_NOWA_RAZY else ", więc rozpoznaj() już nic nie widzi"))
                if self.bystre.co and self.p.padlo_oko < OD_NOWA_RAZY:
                    self.p.padlo_oko += 1
                    self.bystre.szukaj(*self.bystre.szukane)
            elif d["t"] == "nauczone":
                self.p.nauczone = {"klucz": self.p.klucz_oka, "plik": d["plik"]}
                self.bystre.szukane = (*self.bystre.szukane[:2], d["plik"])
                self._zanotuj(0, 0, f"oko nauczyło się: {', '.join(d['nazwy'])} (z {d['klatek']} klatek)")
            elif d["t"] == "gorsza":
                self._zanotuj(0, 0, f"oko: nowa nauka wyszła gorzej ({round(100 * d['nowa'])}% zamiast {round(100 * d['dawna'])}%), więc patrzy dalej stara")
            elif d["t"] == "slowa":
                s = max(d["oceny"], key=d["oceny"].get)
                self._zanotuj(0, 0, f"oko: „{d['nazwa']}” pokazał mu model, bo opisu nie rozumie" if d["sam"] else f"oko: „{d['nazwa']}” rozumie najlepiej jako „{s}” ({round(100 * d['oceny'][s])}% zgodności z modelem)")
            elif d["t"] == "pomoz":
                self._pomoz_oku(d)

    def _pomoz_oku(self, d: dict):
        """Nauczyciel oka nie rozumie opisu: model zaznacza rzecz na jednej klatce i podaje inne słowa, a oko uczy się dalej samo."""
        def zrob():
            with contextlib.suppress(Exception):
                o = cv2.imread(d["plik"])
                w = self.rozumie.naucz(d["nazwa"], d["opis"], o)
                self.bystre.ramki(d["klatka"], d["nazwa"], w["ramki"], w["opisy"])
            with contextlib.suppress(OSError):
                os.unlink(d["plik"])
        threading.Thread(target=zrob, daemon=True).start()

    # ---- licznik, który zna swoją pewność ----
    def _zdarzenie(self, nr, kiedy, nazwa: str, pewnosc: float, x0, y0, x1, y1):
        p = self.p
        z = {"nr": len(p.zdarzenia) + 1, "t": round((kiedy or time.perf_counter()) - p.start, 2), "nazwa": nazwa, "pewnosc": min(1.0, max(0.0, pewnosc))}
        if pewnosc < PEWNE_ZDARZENIE and sum("obraz" in q for q in p.zdarzenia) < NIEPEWNYCH and self.oko and (k := self.oko.klatka(nr) or self.oko.klatka()):
            z["obraz"] = self._wycinek(k[2], None if None in (x0, y0, x1, y1) else [x0 - p.d["obszar"][0], y0 - p.d["obszar"][1], x1 - p.d["obszar"][0], y1 - p.d["obszar"][1]])
        p.zdarzenia.append(z)
        p.odebrane.append(p.t())
        if len(p.zdarzenia) > 500_000:
            raise Zle("program zgłosił pół miliona zdarzeń, więcej nie zmieszczę. Puść go od nowa")
        if len(p.odebrane) == p.odebrane.maxlen and p.odebrane[-1] - p.odebrane[0] < 1800:   # w kilka godzin uczciwie nazbiera się więcej
            raise Zle("program zgłosił 20 tysięcy zdarzeń w niecałe pół godziny: liczy pewnie to samo w każdej klatce")

    @staticmethod
    def _wycinek(o: np.ndarray, r) -> np.ndarray:
        """Rzecz z kawałkiem tego, co wokół niej, zaznaczona ramką."""
        h, w = o.shape[:2]
        if r is None:
            r, bok = [0, 0, w, h], max(w, h)
        else:
            bok = max(60, 2.2 * max(r[2] - r[0], r[3] - r[1]))
        x, y = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
        a0, b0 = int(min(max(0, x - bok / 2), max(0, w - bok))), int(min(max(0, y - bok / 2), max(0, h - bok)))
        m = o[b0:int(b0 + bok) + 1, a0:int(a0 + bok) + 1]
        s = OBRAZEK / max(m.shape[:2])
        m = cv2.resize(m, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
        if r[2] - r[0] < w:
            cv2.rectangle(m, (round((r[0] - a0) * s), round((r[1] - b0) * s)), (round((r[2] - a0) * s), round((r[3] - b0) * s)), (160, 40, 255), 1)
        return m

    def _rozstrzygnij(self, co: dict):
        """Model obejrzał niepewne: ile ich naprawdę było (0, 1, a czasem 2, gdy dwie rzeczy zlały się w jedną)."""
        for z in self.p.zdarzenia:
            if (ile := co.get(str(z["nr"]))) is not None:
                z["ile"] = ile
                z.pop("obraz", None)

    def bilans(self) -> tuple[dict, dict]:
        """({nazwa: [ile, najmniej, najwięcej, ile niepewnych]}, {nazwa: [suma, wariancja]}). Przedział obejmuje ok. 95% możliwości, jeśli pewności programu są prawdziwe."""
        w = {}
        for z in self.p.zdarzenia:
            suma = w.setdefault(z["nazwa"], [0.0, 0.0, 0])
            if "ile" in z:
                suma[0] += z["ile"]
            else:
                suma[0] += z["pewnosc"]
                suma[1] += z["pewnosc"] * (1 - z["pewnosc"])
                suma[2] += z["pewnosc"] < PEWNE_ZDARZENIE
        return {n: [round(s), max(0, round(s - 2 * v ** 0.5)), round(s + 2 * v ** 0.5), ile] for n, (s, v, ile) in w.items()}, {n: [round(s, 3), round(v, 3)] for n, (s, v, _) in w.items()}

    def niepewne(self) -> tuple[list, str]:
        """Do ośmiu zdarzeń, które czekają na model, i arkusz z ich obrazkami."""
        z = [q for q in self.p.zdarzenia if "obraz" in q][:8]
        if not z:
            return [], ""
        arkusz = np.full((2 * (OBRAZEK + 22) if len(z) > 4 else OBRAZEK + 22, 4 * (OBRAZEK + 6), 3), 24, np.uint8)
        for i, q in enumerate(z):
            x, y, m = i % 4 * (OBRAZEK + 6), i // 4 * (OBRAZEK + 22), q["obraz"][:OBRAZEK, :OBRAZEK]
            cv2.putText(arkusz, f"nr {q['nr']}  {q['t']:.1f} s", (x + 3, y + 15), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
            arkusz[y + 20:y + 20 + m.shape[0], x:x + m.shape[1]] = m
        return [[q["nr"], q["t"], q["nazwa"], round(q["pewnosc"], 2)] for q in z], base64.b64encode(cv2.imencode(".jpg", arkusz, [cv2.IMWRITE_JPEG_QUALITY, 80])[1]).decode()

    def chwila(self) -> str:
        """Najnowsza klatka z zaznaczonym tym, co widzi oko: nazwa, numer, pewność i dokąd leci."""
        k = self.oko.klatka() if self.oko and self.oko.patrzy else None
        if not k:
            return ""
        s = min(1.0, 900 / max(self.p.d["W"], self.p.d["H"]))
        o = cv2.resize(k[2], None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s < 1 else k[2]
        self._zaznacz(o, s, podpisy=True, nr=k[0])
        return base64.b64encode(cv2.imencode(".jpg", o, [cv2.IMWRITE_JPEG_QUALITY, 78])[1]).decode()

    def _zaznacz(self, o: np.ndarray, s: float, podpisy: bool = False, nr: int = 0):
        for nazwa, lista in self.bystre.teraz(nr).items():
            b = self.bystre.barwy.get(nazwa, (255, 255, 255))
            for i, (nr, x0, y0, x1, y1, vx, vy, p, *_) in enumerate(lista[:25]):
                a, c = (round(x0 * s), round(y0 * s)), (round(x1 * s), round(y1 * s))
                cv2.rectangle(o, a, c, b, 1 if p < 0.6 or not podpisy else 2)
                if podpisy:
                    x, y = (a[0] + c[0]) // 2, (a[1] + c[1]) // 2
                    cv2.arrowedLine(o, (x, y), (round(x + vx * s * 0.25), round(y + vy * s * 0.25)), b, 1, cv2.LINE_AA, tipLength=0.25)
                    if i < 12:
                        napis = f"{nazwa} {nr} {p:.2f}".encode("ascii", "replace").decode()
                        (szer, wys), _ = cv2.getTextSize(napis, cv2.FONT_HERSHEY_SIMPLEX, 0.42, 1)
                        gora = max(0, a[1] - wys - 6)
                        cv2.rectangle(o, (a[0], gora), (a[0] + szer + 4, gora + wys + 5), (24, 24, 24), -1)
                        cv2.putText(o, napis, (a[0] + 2, gora + wys + 1), cv2.FONT_HERSHEY_SIMPLEX, 0.42, b, 1, cv2.LINE_AA)

    # ---- strojenie i zgłoszenia ----
    def _wynik(self, nr, kiedy, punkty: float, opis: str, uzyte: str, najlepsze: str):
        """Koniec jednej próby. Same liczby liczy program (refleks_strojenie.py), tu zostają do raportu i do zapamiętania."""
        p = self.p
        with contextlib.suppress(ValueError, TypeError):
            uzyte, najlepsze = json.loads(uzyte), json.loads(najlepsze)
            liczba = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 1e12      # noqa: E731
            if isinstance(uzyte, dict) and isinstance(najlepsze, dict) and all(map(liczba, uzyte.values())) and all(isinstance(v, list) and len(v) == 2 and all(map(liczba, v)) for v in najlepsze.values()):
                p.proby = [*p.proby, [uzyte, punkty]][-PROB:]
                p.nastawy = najlepsze or p.nastawy
        self._zanotuj(0, 0, f"wynik próby: {punkty:g}" + (f" {opis}" if opis else "") + (f" [{', '.join(f'{n}={v:g}' for n, v in uzyte.items())}]" if isinstance(uzyte, dict) and uzyte else ""))

    def _zglos(self, nr, kiedy, opis: str):
        """Błąd w tym, co jest testowane. Film potrzebuje jeszcze chwili po nim, więc raport powstaje z opóźnieniem."""
        self._astrze_nie_wolno("zglos", "zgłosić błąd")
        p, t = self.p, self.p.t()
        self._zanotuj(0, 0, f"zgłasza błąd: {opis}")
        if t - p.zglosil_o < ZGLOSZENIE_CO_S or p.zgloszen >= ZGLOSZEN:
            return
        p.zglosil_o, p.zgloszen = t, p.zgloszen + 1
        self._zdjecie(nr, kiedy, jezyk.t("BŁĄD: {opis}", opis=opis))      # ten podpis trafia na klatki raportu, które ogląda też człowiek
        if not p.d.get("raporty"):
            p.zgloszone.append(opis[:300])
            return
        k = (self.oko.klatka(nr) or self.oko.klatka()) if self.oko else None
        p.do_raportu.append((opis, t, k[2] if k else None))
        self.za(refleks_raport.PO_S, self._raporty)

    def _raporty(self, wszystkie: bool = False):
        """wszystkie: przebieg właśnie się kończy, więc film urywa się na jego końcu."""
        while self.p and self.p.do_raportu and (wszystkie or self.p.t() - self.p.do_raportu[0][1] >= refleks_raport.PO_S - 0.01):
            self.p.raportow += 1
            self._bezpiecznie(self._zapisz_raport, self.p, *self.p.do_raportu.popleft())

    def _zapisz_raport(self, p: Przebieg, opis: str, t: float, chwila):
        d = {"opis": opis, "kiedy": t, "klatki": list(p.duzy), "ruchy": list(p.ruchy), "notatki": [list(n) for n in p.notatki], "konsola": list(p.konsola), "obszar": p.d["obszar"],
             "adres": self.odczyt[3] if self.odczyt else "", "program": p.d["program"], "zlepek": base64.b64decode(self.film()), "chwila": chwila, "gdzie": p.d.get("kto", "")}
        folder, nr = os.path.join(p.d["raporty"], refleks_raport.nazwa_folderu()), p.d.get("nr")

        def zrob():
            try:
                self.powiedz(t="zgloszony", nr=nr, przebieg=p.pierwszy, **refleks_raport.zapisz(folder, d))
            except Exception as b:  # noqa: BLE001
                self.powiedz(t="zgloszony", nr=nr, przebieg=p.pierwszy, folder="", film=False, opis=opis[:300], kiedy=round(t, 1), blad=f"{type(b).__name__}: {b}")
        threading.Thread(target=zrob).start()      # nie demon: raport ma się dopisać także wtedy, gdy program właśnie skończył

    def _budz(self, nr, kiedy, powod: str):
        """Program potrafi wołać w każdej klatce. Model dostaje najwyżej jedno wołanie na sekundę, zawsze najnowsze."""
        czeka, self.p.powod = self.p.powod is not None, powod
        if not czeka:
            self.za(max(0.0, WOLA_CO_S - (time.perf_counter() - self.p.wolal_o)), self._wolaj, ruch=False)

    def _wolaj(self):
        if self.p and self.p.powod is not None:
            powod, self.p.powod, self.p.wolal_o = self.p.powod, None, time.perf_counter()
            self.powiedz(t="budzi", powod=powod, **self.raport())

    # ---- koniec ----
    def pusc_wszystko(self):
        """Nic nie może zostać wciśnięte, choćby program padł w połowie skoku."""
        self.plan.clear()
        self.czekaja.clear()
        self.pisze_do, self.rusza_do, self.konczy = 0.0, 0.0, None
        if self.p:
            self.p.powod = None
            if self.p.do_raportu:                    # program się podmienia, a błąd poprzedniego dalej czeka na swój film
                self.za(refleks_raport.PO_S, self._raporty, ruch=False)
        for kod in list(self.dol):
            self._klawisz(kod, False)
        self.trzymane = set()
        with contextlib.suppress(tlo.BrakOkna):
            self._podnies()
        self.mysz_dol = None
        if self.kursor:
            skad, moja, ustepuje = self.kursor
            self.kursor = None
            jest = rece.pozycja_myszy()
            if abs(jest[0] - moja[0]) + abs(jest[1] - moja[1]) <= 6 and ustepuje <= time.perf_counter():
                tlo.ustaw_kursor(*skad)

    def zakoncz(self, powod: str = "", rodzaj: str = "sam"):
        """rodzaj: sam, doszedl, blad, limit, bezruch, okno, uzytkownik, zawisl, stop."""
        self.pusc_wszystko()
        self._raporty(wszystkie=True)
        r = self.raport() | {"przebieg": self.p.pierwszy, "raportow": self.p.raportow}
        if self.p.d.get("astra") is not None:       # Astra może puścić następną próbę od miejsca, w którym skończyła się ta
            self.po_koncu = self.p, time.perf_counter(), rodzaj
        for x in (self.program, self.nowy and self.nowy[0]):
            if x:
                x.zabij()
        self.program = self.nowy = self.p = self.poprzednie = None
        self.pytania.clear()
        self.czytane_pod.clear()
        self.czas_oka = self.ruszal = time.perf_counter()
        self.powiedz(t="koniec", powod=powod, rodzaj=rodzaj, **r)
        self._zapas()

    def raport(self, podglad: bool = False) -> dict:
        """podglad: model patrzy w trakcie, więc dostaje tylko to, czego jeszcze nie widział, i obraz z zaznaczonymi rzeczami."""
        p, k = self.p, self.program
        czas, oko = p.t(), self.bystre.odczyt.stan() if self.bystre.co else {}
        od, p.pokazane = p.pokazane, czas
        dodatki = {}
        if p.zdarzenia:
            dodatki["bilans"], dodatki["dokladnie"] = self.bilans()
            dodatki["niepewne"], dodatki["arkusz"] = self.niepewne()
        if oko.get("rzeczy"):
            dodatki["oko"] = {n: [r["jak"], r["jakosc"], r["gotowe"]] for n, r in oko["rzeczy"].items()} | {"ms": oko.get("ms")}
            dodatki["chwila"] = self.chwila()
        if podglad:
            dodatki["od"] = round(od, 1)
            dodatki["stan"] = p.stan[:1500]
        if p.nauczone:
            dodatki["nauczone"] = p.nauczone
        return dodatki | {"nr": p.d.get("nr"), "kto": p.d.get("kto", ""), "serwer": p.serwer, "czas_s": round(czas, 1), "klatek": k.klatek if k else 0, "petla_ms": [round(statistics.median(k.praca), 1), k.najdluzej] if k and k.praca else None,
                "od_klatki_ms": round(statistics.median(p.opoznienia) * 1000, 1) if p.opoznienia else None, "ruchy": dict(p.licz.most_common(12)),
                "notatki": self.notatki(od if podglad else None), "film": self.film(), "zgloszone": p.zgloszone, "pytan": self.rozumie.zapytan,
                **({"proby": self._proby(), "nastawy": p.nastawy, "nowych_prob": len(p.proby)} if p.proby else {})}

    def notatki(self, od: float | None = None) -> list:
        n = [x for x in self.p.notatki if od is None or x[0] >= od]
        srednio = sum(len(x[1]) + 8 for x in n[-200:]) / max(1, len(n[-200:]))
        return wybierz(n, lambda x: x[1], min(NOTATEK, max(8, int(ZNAKOW_NOTATEK / max(srednio, 1)))))

    def film(self) -> str:
        try:
            return self._sklej()
        except Exception as b:  # noqa: BLE001  (bez filmu model i tak ma się dowiedzieć, czym się skończyło)
            print(f"film: {b!r}", file=sys.stderr)
            return ""

    def _sklej(self) -> str:
        """Zdjęcia, o które prosił program, i ostatnie sekundy: im bliżej końca, tym gęściej. Podpis: czas i ruchy od poprzedniej klatki."""
        p, klatki = self.p, list(self.p.film)
        with contextlib.suppress(Exception):
            if self.oko and self.oko.patrzy and (k := self.oko.klatka()):
                klatki.append((time.perf_counter() - p.start, cv2.resize(k[2], p.kafel, interpolation=cv2.INTER_AREA)))
        if not klatki:
            return ""
        wybrane = [(*k, "") for k in ostatnie(klatki)]
        zdjecia = wybierz(p.zdjecia, lambda z: z[2], ZDJEC)
        return self._kafle(p, [*zdjecia, *wybrane], p.kolumn, len(zdjecia))

    @staticmethod
    def _kafle(p: Przebieg, kafle: list, kolumn: int, zdjec: int = 0, poprzednia: float | None = None) -> str:
        """Klatki obok siebie, w JPEG-u. zdjec: tyle pierwszych ma własny opis, a reszta dostaje ruchy od poprzedniej klatki. poprzednia: od kiedy liczyć je dla pierwszej."""
        from PIL import Image, ImageDraw, ImageFont
        szer, wys = p.kafel
        pismo = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 13)
        wierszy = -(-len(kafle) // kolumn)
        plotno = Image.new("RGB", (kolumn * (szer + 6) - 6, wierszy * (wys + 24)), (24, 24, 24))
        r, wszystkie = ImageDraw.Draw(plotno), list(p.ruchy)
        for i, (t, o, opis) in enumerate(kafle):
            x, y = i % kolumn * (szer + 6), i // kolumn * (wys + 24)
            plotno.paste(Image.fromarray(cv2.cvtColor(o, cv2.COLOR_BGR2RGB)), (x, y + 18))
            if i >= zdjec:
                ruchy = [m for m in wszystkie if (poprzednia if poprzednia is not None else t - 0.4) < m[0] <= t]
                opis, poprzednia = " ".join(m[1].split(",")[0] if "," in m[1] else m[1] for m in ruchy[-5:]), t
                for _, _, miejsce in ruchy:
                    if miejsce:
                        mx, my = x + (miejsce[0] - p.d["obszar"][0]) * szer / p.d["W"], y + 18 + (miejsce[1] - p.d["obszar"][1]) * wys / p.d["H"]
                        r.ellipse((mx - 7, my - 7, mx + 7, my + 7), outline=(255, 40, 160), width=2)
            napis = f"{t:.2f} s  {opis}"
            while napis and r.textlength(napis, font=pismo) > szer - 4:
                napis = napis[:-1]
            r.text((x + 2, y + 1), napis, fill=(255, 235, 120) if i < zdjec else "white", font=pismo)
        b = io.BytesIO()
        plotno.save(b, "JPEG", quality=72)
        return base64.b64encode(b.getvalue()).decode()

    # ---- nadzór: osobny wątek, żeby nie opóźniał ruchów ----
    def _przerwij(self, powod: str, rodzaj: str):
        if self.do_konca is None:
            self.do_konca = powod, rodzaj
            os.write(self.budzik_w, b"x")

    def _nadzoruj(self):
        nastepny_film = nastepna_duza = 0.0
        while True:
            time.sleep(NADZOR_CO_S)
            p, k, o = self.p, self.program, self.oko
            teraz = time.perf_counter()
            if p is None:
                if o and self.czas_oka and teraz - self.czas_oka > OKO_CZEKA_S:
                    self.czas_oka = 0.0
                    with contextlib.suppress(OSError):
                        o.proces.stdin.close()              # model przestał grać: nie patrzymy na darmo
                continue
            with contextlib.suppress(Exception):            # sam nadzór nie może paść na jednej złej odpowiedzi systemu
                if o and o.patrzy and teraz >= nastepny_film and (kl := o.klatka()):
                    nastepny_film = teraz + FILM_CO_S
                    maly = cv2.resize(kl[2], p.kafel, interpolation=cv2.INTER_AREA)
                    if self.bystre.co:
                        self._zaznacz(maly, p.kafel[0] / p.d["W"], nr=kl[0])
                    p.film.append((teraz - p.start, maly))
                    if p.d.get("astra") is not None:
                        p.oczy.append((teraz, maly))
                        if p.d["wid"] and (tytul := tlo.tytul_okna(p.d["wid"])) is not None and (tytul := self._bez_liczb(tytul)) != p.tytul:
                            p.tytul, p.zmian_tytulu = tytul, p.zmian_tytulu + 1          # także zanim strażnik pierwszy raz pozwolił i w trakcie jego czytania
                            if p.to_okno is None or tytul != p.to_okno[0]:
                                p.niepewne.add((tytul, None))
                        if p.wolno_od is not None and p.d["wid"] and p.tytul not in (None, p.to_okno[0]):
                            p.wolno_od = None          # inna karta: strażnik obejrzy ją, zanim cokolwiek z niej pójdzie
                            self.obraz_dla_astry.set()
                    if k and p.nie_poznal(kl[2], bool(self.dol or self.mysz_dol)):
                        self.wola = True
                        os.write(self.budzik_w, b"x")
                if p.d.get("raporty") and o and o.patrzy and teraz >= nastepna_duza and (kl := o.klatka()):
                    nastepna_duza = teraz + 1 / refleks_raport.FILM_KL_S
                    s = min(1.0, refleks_raport.BOK / max(p.d["W"], p.d["H"]))
                    p.duzy.append((teraz - p.start, cv2.imencode(".jpg", cv2.resize(kl[2], None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s < 1 else kl[2], [cv2.IMWRITE_JPEG_QUALITY, 80])[1].tobytes()))
                if (powod := self._co_nie_tak(p, k, o, teraz)) and self.p is p:
                    self._przerwij(*powod)

    def _co_nie_tak(self, p: Przebieg, k: Program | None, o: Oko | None, teraz: float):
        d = p.d
        if k is None:
            return ("obraz nie ruszył przez 6 sekund", "okno") if teraz - p.bez_programu_od > 6 else None
        if p.t() > p.limit:
            return f"minął limit {p.limit:.0f} s", "limit"
        if (b := d.get("bez_ruchu_s")) and not self.dol and not self.mysz_dol and p.t() - max(p.podmiana, p.ruchy[-1][0] if p.ruchy else 0.0) > b:
            return f"od {b:.0f} s program nie zrobił żadnego ruchu", "bezruch"
        if teraz - k.zyje_o > ZAWISL_S and not self.konczy:
            return f"program od {ZAWISL_S:.0f} s nie woła patrz() ani czekaj(): zawisł w swojej pętli", "zawisl"
        if k.pamiec_mb() > PAMIEC_MB:
            return "program zajął za dużo pamięci: trzyma stare klatki w liście", "blad"
        przod = tlo.przedni_pid()
        if d["wid"]:
            try:
                x, y, szer, wys = tlo.ramka_okna(d["wid"])
            except tlo.BrakOkna:
                return "okno zniknęło", "okno"
            if abs(szer - d["okno"][2]) > 2 or abs(wys - d["okno"][3]) > 2:
                return "okno zmieniło rozmiar, więc współrzędne przestały się zgadzać", "okno"
        else:
            (x, y), szer, wys = d["rog"], d["szer"] * d["skala"], d["wys"] * d["skala"]
            if przod and przod != d["pid"]:
                return "z przodu jest już inny program", "okno"
        if p.t() > 0.5 and przod == d["pid"]:
            od = lambda typ: Quartz.CGEventSourceSecondsSinceLastEventType(Quartz.kCGEventSourceStateHIDSystemState, typ)
            if od(Quartz.kCGEventKeyDown) < 0.1:
                return "użytkownik sam nacisnął klawisz w tym oknie, więc oddaję mu sterowanie", "uzytkownik"
            mx, my = rece.pozycja_myszy()
            if od(Quartz.kCGEventLeftMouseDown) < 0.1 and x <= mx <= x + szer and y <= my <= y + wys:
                return "użytkownik sam kliknął w tym oknie, więc oddaję mu sterowanie", "uzytkownik"
        return None

    def _patrz_na_program(self):
        """Gdzie jest klawiatura i czy to dalej ta sama strona. Program bywa zajęty grą i odpowiada po kilkuset milisekundach, więc z boku.
        Pierwszy raz, zanim ruszy program od modelu: inaczej przez ćwierć sekundy naciskałby na ślepo."""
        strona_o = 0.0
        while True:
            self.spojrz.wait(0.25)
            self.spojrz.clear()
            p = self.p
            if p is None:
                continue
            if p.sprawdzone and not p.fokus_znany:
                time.sleep(PO_KLIKU_S)
            zmian, od, przed = p.zmian, time.perf_counter(), p.sprawdzone and p.fokus_znany
            with contextlib.suppress(Exception):
                f = tlo.fokus(p.d["pid"])
                if f and f["rola"] or time.perf_counter() - od < CISZA_S:
                    p.blokowane = "" if not f or f["rola"] not in POLA else "z hasłem" if f["haslo"] else f"„{f['nazwa'][:40]}”" if f["nazwa"] else "na stronie" if f["www"] else "tego programu"
                    pod = f["nazwa"] if f and f["rola"] in GUZIKI else ""
                    p.guzik = {k: n for k, n in ((SPACJA, pod), (RETURN, pod or (tlo.domyslny_przycisk(p.d["pid"], p.d["wid"]) if p.d["wid"] else ""))) if n}
                    p.obejrzane = zmian
                else:
                    self.spojrz.set()        # zajęte: pytamy od razu znowu, bo czekają na to klawisze
                if p.d["wid"] and p.d["z_przodu"] and tlo.przedni_pid() != p.d["pid"]:
                    p.d["z_przodu"] = False
                    tlo.przygotuj(p.d["pid"], p.d["wid"])   # użytkownik przeszedł gdzie indziej: gra dalej w tle, a jej program ma to okno dalej uważać za czynne
                if p.d["wid"] and (not p.sprawdzone or time.perf_counter() - strona_o > 1):
                    strona_o = time.perf_counter()
                    if s := self._serwer(p.d):
                        if p.serwer and s != p.serwer and self.p is p:               # klik w reklamę potrafi podmienić całą stronę, a użytkownik kartę
                            self._przerwij(f"okno pokazuje już inną stronę: {s} zamiast {p.serwer}", "okno")
                            continue
                        p.serwer = s
            p.sprawdzone = p.sprawdzone or p.fokus_znany or p.t() > 1.5     # okno, które ciągle milczy, nie blokuje startu: blokuje tylko klawisze
            if not przed and p.sprawdzone:
                os.write(self.budzik_w, b"x")

    # ---- co wolno pokazać Astrze ----
    @staticmethod
    def _bez_liczb(tytul: str) -> str:
        return LICZBY.sub("#", norm(tytul))         # „(3) Gra, wynik 120” i „(4) Gra, wynik 130” to ta sama karta

    def _pilnuj_obrazu(self):
        """Osobny wątek: czy okno wolno pokazać komuś poza tym Makiem. Obraz idzie tylko z chwil, w których na pewno było w nim to, co zostało sprawdzone."""
        p = None
        while True:
            self.obraz_dla_astry.wait(OBRAZ_CO_S if p is not None and p.d.get("astra") is not None else None)      # bez Astry nic się tu nie dzieje
            self.obraz_dla_astry.clear()
            p, po = self.p, self.po_koncu
            p = p or (po[0] if po and time.perf_counter() - po[1] < OSTATNI_S else None)
            do = 0.0
            if p is not None and p.d.get("astra") is not None:
                try:
                    do = self._sprawdz_okno(p)
                except Exception as b:  # noqa: BLE001  (w razie wątpliwości obraz nie idzie)
                    self._zaslon(p, f"nie wiadomo, co jest w oknie ({type(b).__name__})")
            while self.o_pasek:
                d = self.o_pasek.popleft()
                try:
                    w = self._pasek(p, do, d) if p is not None and p.d.get("astra") is not None else {"brak": "nic nie gra"}
                except Exception as b:  # noqa: BLE001
                    w = {"brak": f"{type(b).__name__}: {b}"[:200]}
                self.powiedz(t="pasek", id=d.get("id"), **w)

    @staticmethod
    def _zaslon(p: Przebieg, czemu: str, odrzucone=None):
        p.wolno_od, p.to_okno, p.czemu_nie, p.odrzucone, p.zaslonil = None, None, czemu, odrzucone, True

    def _sprawdz_okno(self, p: Przebieg) -> float:
        """Ustala p.wolno_od i oddaje chwilę, do której klatki na pewno pokazują to samo okno."""
        d = p.d
        if not d["wid"]:
            p.wolno_od, p.czemu_nie = None, "refleks patrzy na kilka okien naraz"
            return 0.0
        if p.blokowane == "z hasłem":
            self._zaslon(p, "pole na hasło")
            return 0.0
        do, zmian = time.perf_counter(), p.zmian_tytulu
        p.do_sprawdzenia = p.stan, p.blokowane       # tylko to pójdzie do Astry: to, co program zapisał już po sprawdzeniu, mogło przyjść z innego okna
        tytul, adres = self._co_w_oknie(d)
        jest = self._bez_liczb(tytul), adres
        znane = jest == p.to_okno and p.wolno_od is not None
        if znane and do - p.czytane_o < min(max(CZYTA_ZAWSZE_S, p.czytanie_s / CZESC_CZASU), NAJRZADZIEJ_S):
            return do
        if not znane:
            p.wolno_od = None
            p.niepewne.add(jest)
        if jest == p.odrzucone and do - p.czytane_o < CZYTA_ZNOWU_S or do - p.czytane_o < CZYTA_CO_S:
            return 0.0
        p.czytane_o = do
        slad: dict = {}
        elementy, _ = tlo.przeczytaj(d["pid"], d["wid"], CZYTA_OKNO_S, slad=slad)
        p.czytanie_s = time.perf_counter() - do
        if not adres and any(slad.get("adresy", [])):
            p.z_drzewa = True
            jest = jest[0], (adres := self._co_w_oknie(d)[1])
        caly = p.czytanie_s < CZYTA_OKNO_S * 0.95 and bool(elementy) and not slad.get("uciete")
        okno = tlo.okno_ax(d["pid"], d["wid"])
        tytuly = f"{tytul} | {str(tlo._atrybut(okno, 'AXTitle') or '') if okno is not None else ''}"      # Chrome dopisuje „(Incognito)” tylko w drugim
        tajne = bool(slad.get("haslo")) or any(map(tajemnice.pole_tajne, slad.get("pola", []))) or any(e["haslo"] or e["rola"] in POLA and (tajemnice.pole_tajne(e["nazwa"]) or tajemnice.pole_tajne(e["podpowiedz"])) for e in elementy)      # numer karty, CVV, kod z SMS-a
        if (not adres or slad.get("gluche")) and (d["astra"].get("przegladarka") or p.serwer or d.get("strona") or any(e.get("www") for e in elementy) or prywatne.PRZEGLADARKI.match(d.get("kto", "").strip())):
            caly = False                                     # strona, która nie powiedziała, czym jest
        strefy = {prywatne.strefa(d.get("kto", ""), a, gospodarz(a), tytuly, tajne, [e["nazwa"] for e in elementy], d["astra"].get("pomijane") or []) if not prywatne.platnosc(a, tytuly) else prywatne.NIE
                  for a in {adres, *(a for a in slad.get("adresy", []) if a and a != "about:blank")}}      # ramka w środku strony też: okienko PayPala w grze
        strefa = next(s for s in (prywatne.NIE, prywatne.FAKT, prywatne.TAK) if s in strefy)
        p.pierwsza_strefa = p.pierwsza_strefa or strefa      # rozmowy i terminal: tylko gdy refleks od początku pracuje właśnie w nich
        if not (caly and (strefa == prywatne.TAK or strefa == prywatne.FAKT == p.pierwsza_strefa)):
            self._zaslon(p, "okno prywatne" if caly else "okna nie dało się przeczytać do końca", jest)
        elif (teraz := (self._bez_liczb((w := self._co_w_oknie(d))[0]), w[1])) != jest or p.zmian_tytulu != zmian and (zmian or p.zmian_tytulu > 1 or p.tytul != jest[0]):
            p.wolno_od, p.czemu_nie = None, "okno zmieniło się w trakcie czytania"      # coś mignęło: zaraz przeczyta jeszcze raz
            p.niepewne.add(teraz)
        else:
            p.to_okno, p.wolno_od, p.odrzucone, p.czemu_nie = jest, p.wolno_od or do, None, ""
            p.niepewne -= {jest, (jest[0], None), (jest[0], "")}
            return do if znane else 0.0
        return 0.0

    def _co_w_oknie(self, d: dict) -> tuple[str, str]:
        """(tytuł, cały adres strony) teraz."""
        t = tlo.tytul_okna(d["wid"])
        if t is None:
            okno = tlo.okno_ax(d["pid"], d["wid"])
            if okno is None:
                raise tlo.BrakOkna("okno nie mówi, jak się nazywa")
            t = str(tlo._atrybut(okno, "AXTitle") or "")
        return t, self._adres(d) or self._z_drzewa(d)

    def _z_drzewa(self, d: dict) -> str:
        """Adres, gdy pod środkiem obszaru nikt nie odpowiada, a pełny odczyt pokazał, że w oknie jest strona."""
        okno = tlo.okno_ax(d["pid"], d["wid"]) if self.p and self.p.z_drzewa else None
        return tlo.adres_z_drzewa(okno) if okno is not None else ""

    def _pasek(self, p: Przebieg, do: float, d: dict) -> dict:
        """Klatki z ostatniej chwili i liczby dla Astry. Klatki tylko z tego, co strażnik potwierdził: od p.wolno_od do tuż przed ostatnim sprawdzeniem."""
        od = p.wolno_od
        if od is None or not do:
            return {"brak": p.czemu_nie or "jeszcze nie wiadomo"}
        ile_s = min(max(float(d.get("ile_s") or 1.5), 0.5), OCZU_S)
        koniec = max((t for t, _ in list(p.oczy) if t <= do), default=0.0)
        klatki = [(t - p.start, o) for t, o in list(p.oczy) if max(od, koniec - ile_s) <= t <= do]
        if len(klatki) < 2:
            return {"brak": "za wcześnie"}
        ruch = max(float((np.abs(a[1][::2, ::2].astype(np.int16) - b[1][::2, ::2]) > 24).mean()) for a, b in zip(klatki, klatki[1:]))
        n = min(KLATEK_W_PASKU, len(klatki))
        wybrane = [klatki[round(i * (len(klatki) - 1) / (n - 1))] for i in range(n)]
        czas, oko = p.t(), self.bystre.odczyt.stan() if self.bystre.co else {}
        jawne = od - p.start          # to, co program zapisał, gdy na ekranie było coś innego, też zostaje na Macu
        notatki = [x for x in p.notatki if max(czas - 6, jawne) <= x[0] <= do - p.start]      # ani to, co doszło już po ostatnim sprawdzeniu
        return {"nr": p.d.get("nr"), "obraz": self._kafle(p, [(*k, "") for k in wybrane], 3 if p.kafel[0] >= 0.8 * p.kafel[1] else KLATEK_W_PASKU, 0, wybrane[0][0] - FILM_CO_S), "czas_s": round(czas, 1), "od_zmiany_s": round(czas - p.podmiana, 1),
                "ruch": round(ruch, 4), "notatki": wybierz(notatki, lambda x: x[1], 12), "ruchy": [[round(t, 2), co] for t, co, _ in list(p.ruchy) if max(czas - 4, jawne) <= t <= do - p.start][-16:], "stan": "" if p.zaslonil or p.niepewne else p.do_sprawdzenia[0][:800],
                "wyniki": [q for _, q in p.proby], "nastawy": {k: v[0] for k, v in p.nastawy.items()}, "blokowane": "tak" if p.do_sprawdzenia[1] else "", "oko": {k: r["jakosc"] for k, r in (oko.get("rzeczy") or {}).items()}}

    @classmethod
    def _serwer(cls, d: dict) -> str:
        """Czyja strona jest pod środkiem obszaru: „poki.com”. Pusto poza przeglądarką."""
        return gospodarz(cls._adres(d))

    @staticmethod
    def _adres(d: dict) -> str:
        (ox, oy, _, _), (x0, y0, x1, y1) = tlo.ramka_okna(d["wid"]), d["obszar"]
        blad, el = tlo.AX.AXUIElementCopyElementAtPosition(tlo.program(d["pid"]), ox + d["rog"][0] + (x0 + x1) / 2 * d["skala"], oy + d["rog"][1] + (y0 + y1) / 2 * d.get("skala_y", d["skala"]), None)
        adres = ""
        for _ in range(60):
            if blad or el is None:
                break
            if tlo._atrybut(el, "AXRole") == "AXWebArea":
                adres = str(tlo._atrybut(el, "AXURL") or "")     # ostatnia po drodze w górę: cała strona, a nie ramka z grą
            el = tlo._atrybut(el, "AXParent")
        return adres

    def _sprzatnij(self):
        self.pusc_wszystko()
        for x in (self.program, self.zapas, self.nowy and self.nowy[0]):
            if x:
                x.zabij()
        if self.oko:
            self.oko.zgas()
        self.bystre.zgas()
        shutil.rmtree(self.katalog, ignore_errors=True)


def sluchaj_sygnalow():
    """Zamykana Owlhands kończy sygnałem całą swoją rodzinę procesów. Klawisze i przycisk myszy mają wtedy zostać puszczone."""
    sygnaly = signal.SIGTERM, signal.SIGINT, signal.SIGHUP

    def wyjdz(*_):
        for s in sygnaly:
            signal.signal(s, signal.SIG_IGN)      # drugi nie przerwie sprzątania
        sys.exit(143)
    for s in sygnaly:
        signal.signal(s, wyjdz)


if __name__ == "__main__":
    sluchaj_sygnalow()
    ctypes.CDLL(None).pthread_set_qos_class_self_np(0x21, 0)
    tlo.AX.AXUIElementSetMessagingTimeout(tlo.AX.AXUIElementCreateSystemWide(), 0.5)    # dla wszystkich pytań: zwykle zajęty program trzymałby nas 6 sekund
    n = Nadzor()
    try:
        n.petla()
    finally:
        if not n.koniec:
            n._sprzatnij()
