"""Gniazdo dla ikony na pasku menu: stan, kliknięcia, dwie Sowy, awarie. Wszystko w katalogu tymczasowym, prawdziwej ikony i Sowy test nie dotyka."""
import contextlib
import io
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

TU = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(TU), str(TU.parent)]
import pasek  # noqa: E402
from pasek import Pasek  # noqa: E402

BLEDY = []
GDZIE = str(Path(pasek.__file__).parent)   # test leży obok pasek.py albo piętro niżej, w testy/
PROSTO_Z_IKONY = pasek.z_ikony
pasek.PONOWNIE_S = 0.2


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:600]}"), flush=True)
    if not warunek:
        BLEDY.append(opis)


def czekaj(warunek, ile=5.0):
    koniec = time.time() + ile
    while time.time() < koniec:
        if warunek():
            return True
        time.sleep(0.01)
    return False


class Ikona:
    """Druga strona gniazda, jaką widzi program na pasku."""

    def __init__(self, gniazdo):
        self.s = socket.socket(socket.AF_UNIX)
        self.s.connect(str(gniazdo))
        self.s.settimeout(2)
        self.reszta = b""

    def linia(self, ile=2.0):
        """Następna wiadomość, None gdy cisza, "koniec" gdy Sowa się rozłączyła."""
        self.s.settimeout(ile)
        while b"\n" not in self.reszta:
            try:
                k = self.s.recv(4096)
            except TimeoutError:
                return None
            except OSError:
                return "koniec"
            if not k:
                return "koniec"
            self.reszta += k
        l, self.reszta = self.reszta.split(b"\n", 1)
        return json.loads(l)

    def mow(self, zd):
        self.s.sendall((zd if isinstance(zd, bytes) else json.dumps(zd).encode()) + b"\n")


def cisza(ikona): return ikona.linia(0.15) is None


baza = Path(tempfile.mkdtemp(prefix="pasek-")).resolve()
G = baza / "Sowa" / "pasek.sock"
mikrofon, dostane, zapis = {"mikrofon": True}, [], io.StringIO()
pasek.print = lambda *a: print(*a, file=zapis)   # to, co Sowa wypisałaby do swojego zapisu

try:
    # ---- połączenie i stan ----
    p = Pasek(lambda: dict(mikrofon), dostane.append, G).start()
    sprawdz(czekaj(G.exists), "gniazdo powstaje samo, razem z katalogiem")
    sprawdz((G.parent.stat().st_mode & 0o777, G.stat().st_mode & 0o777) == (0o700, 0o600), "katalog tylko dla właściciela, gniazdo też", (oct(G.parent.stat().st_mode), oct(G.stat().st_mode)))
    sprawdz([x.name for x in G.parent.iterdir()] == ["pasek.sock"], "nic poza nim nie zostaje", list(G.parent.iterdir()))
    i = Ikona(G)
    sprawdz(i.linia() == {"t": "stan", "mikrofon": True, "pid": os.getpid()}, "ikona od razu dostaje stan i numer procesu")
    mikrofon["mikrofon"] = False
    t = time.perf_counter()
    p.oglos()
    sprawdz(i.linia() == {"t": "stan", "mikrofon": False, "pid": os.getpid()} and time.perf_counter() - t < 0.1, "a potem każdą zmianę, bez czekania", time.perf_counter() - t)
    p.oglos(), p.oglos()
    sprawdz(cisza(i), "to samo dwa razy nie idzie")
    druga = Ikona(G)
    sprawdz(druga.linia() == {"t": "stan", "mikrofon": False, "pid": os.getpid()} and cisza(i), "druga ikona dostaje swoje, pierwszej to nie obchodzi")
    druga.s.close()
    mikrofon["mikrofon"] = True
    p.oglos()
    sprawdz(i.linia()["mikrofon"] is True, "zniknięcie jednej nie szkodzi drugiej")

    # ---- kliknięcia ----
    i.mow({"t": "mikrofon", "wlacz": False}), i.mow({"t": "ustawienia"}), i.mow({"t": "wylacz"})
    sprawdz(czekaj(lambda: len(dostane) == 3) and dostane == [{"t": "mikrofon", "wlacz": False}, {"t": "ustawienia"}, {"t": "wylacz"}], "wyciszenie, ustawienia i wyłączenie docierają po kolei", dostane)
    dostane.clear()
    i.mow({"t": "mikrofon", "wlacz": True}), i.mow({"t": "ustawienia"})
    sprawdz(czekaj(lambda: dostane) and dostane == [{"t": "ustawienia"}] and "inny program niż ikona" in zapis.getvalue(), "mikrofonu nie włączy program, który sam napisał do gniazda", (dostane, zapis.getvalue()))
    pasek.z_ikony = lambda s: True
    i.mow({"t": "mikrofon", "wlacz": True})
    sprawdz(czekaj(lambda: len(dostane) == 2) and dostane[-1] == {"t": "mikrofon", "wlacz": True}, "ikona może", dostane)
    pasek.z_ikony = PROSTO_Z_IKONY
    para = socket.socketpair()
    sprawdz(pasek.uzytkownik(para[0]) == os.getuid() and pasek.z_ikony(para[0]) is False, "wie, czyj proces jest po drugiej stronie i że to nie ikona", pasek.uzytkownik(para[0]))
    dostane.clear()

    # ---- śmieci i awarie ----
    i.mow(b"{zepsute"), i.mow(b"[1, 2]"), i.mow(b'{"t": 5}'), i.mow(b"\xff\x00\xfe"), i.mow(b""), i.mow({"t": "ustawienia"})
    sprawdz(czekaj(lambda: dostane == [{"t": "ustawienia"}]), "po uszkodzonych liniach działa dalej", dostane)
    zapis.truncate(0), zapis.seek(0)
    p.co = lambda zd: 1 / 0
    i.mow({"t": "ustawienia"}), i.mow({"t": "ustawienia"}), i.mow({"t": "ustawienia"})
    sprawdz(czekaj(lambda: "ZeroDivisionError" in zapis.getvalue()) and cisza(i) and zapis.getvalue().count("\n") == 1, "błąd w Sowie to jeden wiersz w zapisie, a połączenie zostaje", zapis.getvalue())
    p.co = dostane.append
    stan, p.stan = p.stan, lambda: {}["nie ma"]
    p.oglos()
    sprawdz(czekaj(lambda: "KeyError" in zapis.getvalue()) and cisza(i), "nie da się odczytać stanu: milczy, ale się nie rozłącza", zapis.getvalue())
    p.stan = stan
    mikrofon["mikrofon"] = False
    p.oglos()
    sprawdz(i.linia()["mikrofon"] is False, "i wraca, gdy znowu się da")
    gadula = Ikona(G)
    gadula.linia()
    with contextlib.suppress(OSError):
        gadula.s.sendall(b"x" * (3 * pasek.NAJDLUZSZA_LINIA))
    sprawdz(gadula.linia() == "koniec" and cisza(i), "linia bez końca zrywa tylko tamto połączenie")

    # ---- nikt nie opóźnia Sowy ----
    glucha = Ikona(G)   # połączona, ale niczego nie czyta
    najdluzej = 0.0
    for n in range(4000):
        mikrofon["mikrofon"] = n % 2 == 0
        t = time.perf_counter()
        p.oglos()
        najdluzej = max(najdluzej, time.perf_counter() - t)
        if n % 8 == 0:
            i.linia(0.02)
    sprawdz(najdluzej < 0.05, "oglos() wraca od razu, także gdy ikona nie czyta", f"{najdluzej * 1000:.1f} ms")
    sprawdz(czekaj(lambda: len(p.klienci) == 1, 3), "tej, która nie czyta, nikt nie pilnuje", len(p.klienci))
    while i.linia(0.2) is not None:
        pass
    trwa = threading.Event()
    p.co = lambda zd: trwa.wait(3)
    i.mow({"t": "ustawienia"})
    time.sleep(0.05)
    t = time.perf_counter()
    p.oglos()
    sprawdz(time.perf_counter() - t < 0.01, "nawet gdy obsługa kliknięcia akurat trwa", time.perf_counter() - t)
    t = time.perf_counter()
    p.zamknij()
    sprawdz(time.perf_counter() - t < 1.3, "zamknięcie nie czeka na nią dłużej niż sekundę", time.perf_counter() - t)
    trwa.set()
    sprawdz(czekaj(lambda: not p.watek.is_alive()) and not G.exists() and i.linia() == "koniec", "po zamknięciu nie ma gniazda, a ikona wie o tym od razu", list(G.parent.iterdir()))
    p.zamknij(), p.oglos()
    sprawdz(True, "drugie zamknięcie niczego nie psuje")

    # ---- dwie Sowy i awarie ----
    martwe = socket.socket(socket.AF_UNIX)
    martwe.bind(str(G))
    martwe.close()   # tak zostaje gniazdo po Sowie, która padła
    pierwsza = Pasek(lambda: {"mikrofon": True, "kto": 1}, dostane.append, G).start()
    sprawdz(czekaj(lambda: pierwsza.nasluch is not None) and Ikona(G).linia()["kto"] == 1, "martwe gniazdo po awarii znika przy starcie")
    numer, trzyma = G.stat().st_ino, Ikona(G)
    trzyma.linia()
    zapis.truncate(0), zapis.seek(0)
    nastepna = Pasek(lambda: {"mikrofon": True, "kto": 2}, dostane.append, G).start()
    time.sleep(0.7)
    sprawdz(G.stat().st_ino == numer and nastepna.nasluch is None and Ikona(G).linia()["kto"] == 1 and cisza(trzyma), "druga Sowa nie rusza gniazda żywej")
    sprawdz(zapis.getvalue().count("inną Owlhands") == 1 and zapis.getvalue().count("\n") == 1, "i mówi o tym raz", zapis.getvalue())
    pierwsza.zamknij()
    sprawdz(czekaj(lambda: nastepna.nasluch is not None) and Ikona(G).linia()["kto"] == 2, "a gdy tamta się skończy, zajmuje jej miejsce")
    pierwsza._posprzataj()
    sprawdz(G.exists(), "spóźnione sprzątanie nie kasuje gniazda następnej")
    nastepna.zamknij()

    osobna = subprocess.Popen([sys.executable, "-c", f"import sys, time; sys.dont_write_bytecode = True; sys.path.insert(0, {GDZIE!r}); import pasek; pasek.Pasek(lambda: {{'mikrofon': True}}, print, {str(G)!r}).start(); time.sleep(60)"])
    czekaj(G.exists)
    i = Ikona(G)
    sprawdz(i.linia()["pid"] == osobna.pid, "osobny proces: stan niesie jego numer")
    t = time.perf_counter()
    osobna.send_signal(signal.SIGKILL)
    sprawdz(i.linia() == "koniec" and time.perf_counter() - t < 0.5, "ubita bez sprzątania: ikona wie od razu", time.perf_counter() - t)
    osobna.wait()
    p = Pasek(lambda: dict(mikrofon), dostane.append, G).start()
    sprawdz(czekaj(lambda: p.nasluch is not None) and Ikona(G).linia()["pid"] == os.getpid(), "a następna wstaje na jej miejscu")

    prawdziwy, pasek.uzytkownik = pasek.uzytkownik, lambda s: os.getuid() + 1
    sprawdz(Ikona(G).linia() == "koniec", "innego użytkownika nie wpuszcza")
    pasek.uzytkownik = prawdziwy
    sprawdz(Ikona(G).linia()["pid"] == os.getpid(), "swojego dalej tak")
    p.zamknij()

    # ---- brakuje wolnych plików ----
    KOD = f'''import resource, socket, sys, time; sys.dont_write_bytecode = True; sys.path.insert(0, {GDZIE!r}); import pasek
pasek.PONOWNIE_S = 0.1
p = pasek.Pasek(lambda: {{"mikrofon": True}}, print, {str(G)!r}).start()
while p.nasluch is None: time.sleep(0.01)
time.sleep(0.1)
s, (miekki, twardy) = socket.socket(socket.AF_UNIX), resource.getrlimit(resource.RLIMIT_NOFILE)
resource.setrlimit(resource.RLIMIT_NOFILE, (s.fileno() + 1, twardy))   # wszystkie niższe numery są zajęte, więc accept nie dostanie żadnego
s.connect({str(G)!r})
start = time.process_time(); time.sleep(1); zuzyte = time.process_time() - start
resource.setrlimit(resource.RLIMIT_NOFILE, (miekki, twardy))
time.sleep(0.3)
nowy = socket.socket(socket.AF_UNIX); nowy.settimeout(2); nowy.connect({str(G)!r})
print(zuzyte, b"stan" in nowy.recv(100)); p.zamknij()'''
    wynik = subprocess.run([sys.executable, "-c", KOD], capture_output=True, text=True, timeout=20)
    wiersze = wynik.stdout.splitlines()
    sprawdz(wynik.returncode == 0 and "Too many open files" in wiersze[0] and float(wiersze[-1].split()[0]) < 0.1 and wiersze[-1].endswith("True"), "brak wolnych plików: nie kręci się w kółko i wraca, gdy znowu są", wynik)

    # ---- nie ma gdzie założyć gniazda ----
    zapis.truncate(0), zapis.seek(0)
    (baza / "plik").write_text("to nie katalog")
    p = Pasek(lambda: dict(mikrofon), dostane.append, baza / "plik" / "pasek.sock").start()
    sprawdz(czekaj(lambda: zapis.getvalue()) and (time.sleep(0.7) or zapis.getvalue().count("\n") == 1) and p.watek.is_alive(), "nie da się założyć gniazda: jeden wiersz w zapisie i Sowa działa dalej", zapis.getvalue())
    p.oglos(), p.zamknij()
    sprawdz(czekaj(lambda: not p.watek.is_alive()), "i spokojnie się zamyka")
    G.write_text("ktoś położył tu zwykły plik")
    p = Pasek(lambda: dict(mikrofon), dostane.append, G).start()
    sprawdz(czekaj(lambda: p.nasluch is not None) and Ikona(G).linia()["pid"] == os.getpid(), "zwykły plik pod tą nazwą też nie przeszkadza", zapis.getvalue())
    p.zamknij()

    # ---- otwieranie ikony ----
    zapis.truncate(0), zapis.seek(0)
    otwarte, dziala = [], {pasek.SOWA: [baza / "Sowa.app"], pasek.IKONA: []}
    pasek.subprocess = type("Zamiast", (), {"run": staticmethod(lambda polecenie, **o: otwarte.append(polecenie))})   # prawdziwego open test nie woła
    pasek._dzialajace = lambda id: dziala[id]
    pasek._otworz_ikone()
    sprawdz(not otwarte, "obok Sowa.app nie ma ikony: nic się nie dzieje", otwarte)
    (baza / "Ikona Owlhands.app").mkdir()
    pasek.uruchom_ikone()
    sprawdz(czekaj(lambda: otwarte) and otwarte == [["open", "-g", str(baza / "Ikona Owlhands.app"), "--args", "--z-sowa"]], "otwiera ikonę leżącą obok działającej Sowa.app, w tle", otwarte)
    otwarte.clear()
    dziala[pasek.IKONA] = [baza / "Ikona Owlhands.app"]
    pasek._otworz_ikone()
    dziala[pasek.IKONA], dziala[pasek.SOWA] = [], []
    pasek._otworz_ikone()
    sprawdz(not otwarte, "działającej nie otwiera drugi raz, a Sowa z terminala nie otwiera jej wcale", otwarte)
    pasek._dzialajace = lambda id: 1 / 0
    pasek._otworz_ikone()
    sprawdz(zapis.getvalue().count("\n") == 1 and "ZeroDivisionError" in zapis.getvalue(), "nieudane otwarcie to jeden wiersz w zapisie", zapis.getvalue())
finally:
    shutil.rmtree(baza, ignore_errors=True)

print("\nBŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))
