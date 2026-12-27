"""Program, do którego naprawdę idzie klawiatura.

macOS oddaje ją programowi z przodu, choćby nie miał na ekranie ani jednego okna. Chrome uruchomiony przez inną sesję bez okna (--headless) wychodził
na przód przy każdej nowej karcie: na ekranie dalej było Safari, a litery i skróty Sowy szły do niego. Otwierał od nich okienko emoji, a gdy przepadło
czyszczenie paska adresu i klik w slajd (pierwszy klik tylko wyciąga okno na wierzch), tekst trafił do paska drugi raz i poszedł do Google (2026-12-25).
"""

import functools
import re
import subprocess
import time

import AppKit
import ApplicationServices as AX
import Quartz

BEZ_OKNA = re.compile(r"\s--?headless(?=[=\s]|$)")   # Chrome, Edge, Firefox i to, co je uruchamia
NAJMNIEJSZE = 40      # niższe są tylko paski menu i ikony na nich
SWIEZY_S = 15         # tak młody program może jeszcze nie zdążyć pokazać okna
ODDAJE_S = 0.6

TERMINALE = re.compile(r"(?:terminal|iterm2?|warp|ghostty|kitty|alacritty|wezterm|hyper|tabby)\b", re.I)   # wklejone linie wykonują się tu od razu


def przedni_pid() -> int:
    import tlo   # tutaj, bo tlo samo korzysta z modułów, które pytają o przód
    return tlo.przedni_pid() or 0


def widoczne() -> tuple[list[int], set[int]]:
    """(programy ze zwykłym oknem na ekranie, od przedniego; wszystkie, które cokolwiek na nim pokazują, także panel albo biurko)."""
    zwykle, wszystkie = [], set()
    for w in Quartz.CGWindowListCopyWindowInfo(Quartz.kCGWindowListOptionOnScreenOnly, Quartz.kCGNullWindowID) or ():
        g, pid = w["kCGWindowBounds"], int(w["kCGWindowOwnerPID"])
        if not w.get("kCGWindowAlpha", 1) or min(g["Width"], g["Height"]) < NAJMNIEJSZE:
            continue
        wszystkie.add(pid)
        if w["kCGWindowLayer"] == 0 and pid not in zwykle:
            zwykle.append(pid)
    return zwykle, wszystkie


def _apl(pid: int):
    return AppKit.NSRunningApplication.runningApplicationWithProcessIdentifier_(pid)


def nazwa(pid: int) -> str:
    a = _apl(pid)
    return str(a.localizedName() or "") if a is not None else ""


def wiek_s(pid: int) -> float:
    a = _apl(pid)
    kiedy = a.launchDate() if a is not None else None
    return time.time() - kiedy.timeIntervalSince1970() if kiedy is not None else float("inf")


@functools.lru_cache(maxsize=256)
def _polecenie(pid: int, start: int) -> str:
    try:
        return subprocess.run(["/bin/ps", "-ww", "-o", "args=", "-p", str(pid)], capture_output=True, text=True, timeout=2).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def bez_okna(pid: int) -> bool:
    """Czy uruchomiono go tak, żeby nigdy nie pokazał okna."""
    if not pid:
        return False
    a = _apl(pid)
    kiedy = a.launchDate() if a is not None else None
    return BEZ_OKNA.search(_polecenie(pid, int(kiedy.timeIntervalSince1970()) if kiedy is not None else 0)) is not None   # ten sam numer może dostać inny program


def aplikacja():
    """Program z przodu tak, jak widzi go użytkownik. Zamiast programu bez okna: ten, którego okno jest na wierzchu."""
    a = AppKit.NSWorkspace.sharedWorkspace().frontmostApplication()
    if a is None or not bez_okna(int(a.processIdentifier())):
        return a
    return next((w for pid in widoczne()[0] if (w := _apl(pid)) is not None and w.activationPolicy() == 0), a)


def wyciagnij(pid: int) -> bool:
    """Oddaje klawiaturę temu programowi. Kursor wraca w nim tam, gdzie był."""
    AX.AXUIElementSetAttributeValue(AX.AXUIElementCreateApplication(pid), "AXFrontmost", True)
    koniec = time.time() + ODDAJE_S
    while przedni_pid() != pid:
        if time.time() > koniec:
            return False
        time.sleep(0.01)
    # AppKit dowiaduje się o tym chwilę później, a po nim szukamy przycisków i pól
    while time.time() < koniec and (a := AppKit.NSWorkspace.sharedWorkspace().frontmostApplication()) is not None and a.processIdentifier() != pid:
        time.sleep(0.01)
    time.sleep(0.05)   # okno staje się znowu tym, które przyjmuje klawisze
    return True


class ZabranaKlawiatura(Exception):
    def __init__(self, kto: str, komu: str):
        super().__init__(f"Klawiaturę zabrał program bez okna („{kto}”) i nie udało się jej odzyskać dla „{komu}”. Otwórz „{komu}” jeszcze raz i sprawdź na zrzucie, co się zrobiło.")


class Klawiatura:
    """Pilnuje w jednym zadaniu, żeby akcje trafiały do programu, który widać. Zwykła zmiana programu jest w porządku, tylko ją zapamiętuje."""

    def __init__(self):
        self.program = 0    # w nim Sowa ostatnio pracowała; 0: następny z przodu jest tym właściwym

    def zapomnij(self):
        """Sowa sama mogła właśnie zmienić program: otworzyła go, kliknęła albo nacisnęła Enter."""
        self.program = 0

    def _intruz(self, pid: int, zwykle: list[int]) -> bool:
        if bez_okna(pid):
            return True
        # Program bez okna bywa też tym właściwym: po zamknięciu ostatniego dokumentu, zaraz po starcie, po wybraniu go przez Sowę.
        return self.program in zwykle and wiek_s(pid) > SWIEZY_S

    def pilnuj(self) -> str:
        """Tuż przed klawiszem albo klikiem. Zwraca nazwę programu, któremu trzeba było odebrać klawiaturę, albo pusty napis.
        ZabranaKlawiatura: nie oddał."""
        pid = przedni_pid()
        if not pid or pid == self.program:
            return ""
        zwykle, wszystkie = widoczne()
        if pid in wszystkie or not self._intruz(pid, zwykle):
            self.program = pid
            return ""
        cel = self.program if self.program in zwykle else next((p for p in zwykle if (a := _apl(p)) is not None and a.activationPolicy() == 0), 0)
        if not cel:   # nie widać niczego, czemu można by ją oddać
            return ""
        kto = nazwa(pid) or "inny program"
        if not wyciagnij(cel):
            raise ZabranaKlawiatura(kto, nazwa(cel))
        self.program = cel
        return kto
