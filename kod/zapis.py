"""Zapis wszystkiego, co Sowa wypisuje, do pliku w dziennik/zapis/, razem z powodem zamknięcia.

Terminal ginie razem z kartą, a wtedy nie da się sprawdzić, co poszło nie tak ani dlaczego Sowa zniknęła. Dlatego
każdy wiersz idzie też do pliku, od razu i z godziną. Pliki zostają tylko na tym Macu: są w nich słowa z pokoju."""
import faulthandler
import signal
import sys
import threading
import time
from pathlib import Path

ILE_ZAPISOW = 30
KONIEC = "KONIEC: "
SYGNALY = {signal.SIGHUP: "zamknięto kartę albo okno terminala (SIGHUP)", signal.SIGTERM: "inny program zakończył Owlhands (SIGTERM)"}


class Rozdzielacz:
    """Pisze i do terminala, i do pliku. Zamknięty terminal albo pełny dysk (błąd zapisu) nie może zabrać ze sobą programu."""

    def __init__(self, terminal, plik, blokada):
        self.terminal, self.plik, self.blokada = terminal, plik, blokada
        self.reszta: dict[int, str] = {}  # niedokończony wiersz każdego wątku: print() pisze tekst i koniec wiersza osobno, a wątków jest kilka

    def write(self, tekst: str) -> int:
        try:
            self.terminal.write(tekst)
        except (OSError, ValueError):
            pass
        with self.blokada:
            calosc = self.reszta.pop(threading.get_ident(), "") + tekst
            gotowe, koniec, reszta = calosc.rpartition("\n")
            if reszta:
                self.reszta[threading.get_ident()] = reszta
            try:
                if gotowe and (tajemnice := sys.modules.get("tajemnice")) is not None:   # „hasło do wifi to…” pada też na głos; bez importu, bo ten moduł wczytuje się pierwszy
                    gotowe = "\n".join(map(tajemnice.ukryj, gotowe.split("\n")))
                for wiersz in (gotowe + koniec).splitlines(keepends=True):
                    self.plik.write((time.strftime("%H:%M:%S ") if wiersz.strip() else "") + wiersz)
                self.plik.flush()
            except (OSError, ValueError):  # pełny dysk: przepada zapis, a nie polecenie, w którego środku coś się wypisuje
                pass
        return len(tekst)

    def flush(self):
        try:
            self.terminal.flush()
        except (OSError, ValueError):
            pass

    def __getattr__(self, nazwa):
        return getattr(self.terminal, nazwa)


def wlacz(sciezka: Path):
    """Od tej chwili stdout i stderr tego procesu idą też do pliku. Ucho działa w osobnym procesie i dopisuje do tego samego."""
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    plik = open(sciezka, "a", encoding="utf-8")  # noqa: SIM115 (żyje tak długo jak program)
    blokada = threading.RLock()  # sygnał może przyjść w środku wypisywania, a powód zamknięcia pisze ten sam wątek
    sys.stdout, sys.stderr = Rozdzielacz(sys.stdout, plik, blokada), Rozdzielacz(sys.stderr, plik, blokada)
    faulthandler.enable(plik)  # awaria w bibliotece systemowej nie zostawia zwykłego błędu Pythona


def nowy(katalog: Path) -> Path:
    """Plik na tę sesję. Najstarsze znikają, a gdy poprzedni urwał się bez powodu, mówimy o tym od razu."""
    stare = sorted(katalog.glob("*.log"))
    for zbedny in stare[:-(ILE_ZAPISOW - 1)]:
        zbedny.unlink(missing_ok=True)
    sciezka = katalog / time.strftime("%Y%m%d-%H%M%S.log")
    wlacz(sciezka)
    if stare and KONIEC not in stare[-1].read_text(encoding="utf-8", errors="replace")[-2000:]:
        print(f"(poprzedni zapis {stare[-1].name} urywa się bez powodu zamknięcia: awaria, wymuszone zamknięcie albo tamta Owlhands wciąż działa)")
    return sciezka


def powod(tekst: str):
    print(f"\n{KONIEC}{tekst}")


def pilnuj_sygnalow():
    """Zamknięta karta i kill kończyły Sowę bez słowa. Teraz zostawiają powód i sprzątają po sobie jak Ctrl+C."""
    def obsluz(numer, _):
        powod(SYGNALY[numer])
        raise SystemExit(128 + numer)
    for numer in SYGNALY:
        signal.signal(numer, obsluz)
