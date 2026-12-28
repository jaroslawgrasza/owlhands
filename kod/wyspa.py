"""Wyspa w notchu po stronie Pythona: uruchamia program wyspa (Swift) i wysyła mu stany jako linie JSON. Co znaczą, mówi nagłówek wyspa.swift.
Kompiluje wyspę sama, gdy nie ma programu albo któreś źródło jest nowsze."""

import json
import os
import queue
import re
import subprocess
import tempfile
import threading
import time
from pathlib import Path

from jezyk import t, wg
from linie import DLUZEJ

KATALOG = Path(__file__).parent
ZRODLO, CZESCI, PROGRAM = KATALOG / "wyspa.swift", KATALOG / "notch", KATALOG / "wyspa"
KLAWISZE = {"cmd": "⌘", "command": "⌘", "super": "⌘", "shift": "⇧", "alt": "⌥", "option": "⌥", "ctrl": "⌃",
            "control": "⌃", "return": "↩", "enter": "↩", "escape": "⎋", "esc": "⎋", "tab": "⇥", "space": t("Spacja"),
            "delete": "⌫", "backspace": "⌫", "up": "↑", "down": "↓", "left": "←", "right": "→"}
ZAZNACZONE = re.compile(r"\*\*(.+?)\*\*", re.S)
SIEROTY = wg(pl="aiouwzAIOUWZ", en="aAI", es="aeouyAEOUY")   # to samo w notch/slowa.swift
PUNKT = re.compile(r"^\s*[-*•]\s+", re.M)


def klawisze_na_znaki(tekst: str) -> str:
    """'cmd+shift+t' -> '⌘⇧T', jak w menu Maca."""
    czesci = [c.strip().lower() for c in str(tekst).split("+") if c.strip()]
    return "".join(KLAWISZE.get(c, c.upper() if len(c) == 1 else c.capitalize()) for c in czesci)


def sierotki(tekst: str) -> str:
    """Jednoliterowe słowa (po polsku a, i, o, u, w, z) nie zostają na końcu wiersza: twarda spacja za nimi. Końców wierszy nie rusza."""
    return re.sub(rf"(?<!\S)([{SIEROTY}])[ \t]", lambda m: m[1] + chr(160), tekst)


# ---------- odpowiedź ----------
# Cała mieści się w notchu naraz. Zwykła to zdanie albo dwa i znika sama. Prawdziwe wyjaśnienie model zaczyna od „Dłużej: tytuł”: dostaje wtedy
# tytuł, więcej miejsca i czeka, aż ktoś je zamknie. **Zaznaczone** i „- ” składa już sam notch.

def rozloz(tekst: str) -> dict:
    """Odpowiedź modelu w postaci, którą zna notch: {tekst} albo {tekst, tytul, dlugie}."""
    wiersze = [" ".join(w.split()) for w in tekst.replace("\\n", "\n").split("\n")]
    wiersze = [w for w in wiersze if w]
    if wiersze and (m := DLUZEJ.match(wiersze[0])):
        tytul, reszta = wiersze[0][m.end():].strip(" *.:"), "\n".join(wiersze[1:])
        if reszta:
            return {"tekst": reszta, "tytul": tytul, "dlugie": True}
        return {"tekst": tytul}   # sam tytuł to po prostu krótka odpowiedź
    return {"tekst": "\n".join(wiersze)}


def bez_znakow(tekst: str) -> str:
    """To samo jako zwykłe zdania: do rozmowy, dziennika i głosu, gdzie gwiazdki nic nie znaczą."""
    d = rozloz(tekst)
    zdania = [d["tytul"].rstrip(".") + "."] if d.get("tytul") else []
    zdania += [w if w[-1] in ".!?:,;" else w + "." for w in (PUNKT.sub("", x).strip() for x in d["tekst"].split("\n")) if w] if "\n" in d["tekst"] else [PUNKT.sub("", d["tekst"])]
    return ZAZNACZONE.sub(r"\1", " ".join(zdania))


KORZEN = r"(?:~|/(?:Users|private|tmp|var|Applications|Library|Volumes))"
SCIEZKA = re.compile(rf"(?<![\w/:]){KORZEN}(?:(?!{KORZEN}/)(?:/[^/\s”\",]+|/\.?[^/\n”\",.:;!?]+))*/([^/\s”\",]*[^/\s”\",.:;!?)])/?")


def uprosc(tekst: str) -> str:
    """Bez ścieżek, długich adresów i obcych znaczników: w notchu nikt ich nie kliknie ani nie przepisze, a zjadają pół odpowiedzi. Model pamięta całość.
    Zostaje to, co notch umie złożyć: wiersze i **zaznaczenie**, chyba że urwało się w połowie."""
    t = "\n".join(filter(None, (" ".join(w.split()) for w in tekst.replace("\\n", "\n").split("\n"))))
    t = re.sub(r"\[([^\]]+)\]\((?:https?:|file:|/)[^)]*\)", r"\1", t)
    t = re.sub(r"`+|(?<!\S)#{1,4} ", "", t)
    if t.count("**") % 2:
        t = t.replace("**", "")
    t = re.sub(r"https?://(?:www\.)?([^/\s)”\",]+)(?:/(?:[^\s)”\",]*[^\s)”\",.!?:;])?)?", r"\1", t)
    return SCIEZKA.sub(r"\1", t)


def czas_czytania(tekst: str) -> float:
    """Ile sekund notch pokazuje odpowiedź, żeby wieści od agentów jej nie zasłoniły. Ten sam rachunek co Czytanie w notch/slowa.swift, z małym zapasem.
    Długa czeka na zamknięcie, a tu dostaje tyle, ile trwa jej przeczytanie."""
    d = rozloz(tekst)
    znaki = len(ZAZNACZONE.sub(r"\1", d["tekst"])) + len(d.get("tytul", ""))
    return max(3.0, 1.2 + znaki / 18 + 0.9) + 0.2


# ---------- program ----------
def zrodla() -> list[Path]:
    return [ZRODLO, *sorted(CZESCI.glob("*.swift"))]


def zbuduj(program: Path = PROGRAM, *opcje: str):
    """Kilka plików naraz: Swift wykonuje kod z wierzchu tylko w main.swift, a u nas jest nim wyspa.swift.
    Nieudana kompilacja (aktualizacja Xcode, licencja) nie zabiera notcha, który działa."""
    if program.exists() and program.stat().st_mtime >= max(p.stat().st_mtime for p in zrodla()):
        return
    obok = program.with_name(program.name + ".nowa")   # przez plik obok, bo działającego programu nie wolno nadpisywać w miejscu
    try:
        with tempfile.TemporaryDirectory(prefix="wyspa-") as gdzie:
            (glowny := Path(gdzie) / "main.swift").symlink_to(ZRODLO)
            nowy = Path(gdzie) / "wyspa"
            subprocess.run(["swiftc", "-O", "-suppress-warnings", *opcje, str(glowny), *map(str, zrodla()[1:]), "-o", str(nowy)], check=True)
            obok.write_bytes(nowy.read_bytes())
            obok.chmod(0o755)
            os.replace(obok, program)
    except (OSError, subprocess.CalledProcessError) as blad:
        obok.unlink(missing_ok=True)
        if not program.exists():
            raise
        print(f"  (notch się nie skompilował, zostaje poprzedni: {blad!r})")


ZWIS_S = 5   # wyspa, która tyle nie czyta, wisi: lepsza nowa niż Sowa, która na niej stoi


class Wyspa:
    TRWALE = ("mikrofon", "kamera", "rozmowa", "agenci", "podglad", "ustawienia")   # to nowa wyspa musi wiedzieć od razu

    def __init__(self, *opcje: str):
        """opcje dla programu, np. --bez-okna: sam notch bez okna, do prób."""
        self.na_zdarzenie = None  # dostaje to, co użytkownik kliknął na wyspie: {"t": "mikrofon", "wyciszony": true, "nr": 1}
        self.na_nowo = None       # po wznowieniu: nowy pid trzeba pominąć na zrzutach
        self.opcje, self.zamek, self.koniec, self.trwale = opcje, threading.RLock(), False, {}
        self.kolejka, self.pisze_od = queue.Queue(), 0.0   # Sowa woła wyspę pod głównym zamkiem, więc na zapchany potok czeka osobny wątek
        zbuduj()
        self._uruchom()
        threading.Thread(target=self._czytaj, daemon=True).start()
        threading.Thread(target=self._pisarz, daemon=True).start()

    def _uruchom(self):
        self.proces = subprocess.Popen([str(PROGRAM), *self.opcje], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", bufsize=1)

    def _czytaj(self):
        przerwa = 0.25
        while True:
            start = time.time()
            for linia in self.proces.stdout:
                try:
                    zd = json.loads(linia)
                    if isinstance(zd, dict) and self.na_zdarzenie:
                        self.na_zdarzenie(zd)
                except Exception as blad:  # noqa: BLE001  (jeden błąd nie może odebrać przycisku na resztę dnia)
                    print(f"  (wyspa: {blad!r})")
            kod = self.proces.wait()
            if self.koniec:
                return
            przerwa = 0.25 if time.time() - start > 60 else min(2 * przerwa, 30)
            print(f"  (wyspa padła, kod {kod}; nowa za {przerwa:.1f} s)")
            time.sleep(przerwa)
            with self.zamek:
                if self.koniec:
                    return
                self._uruchom()
                for t, dane in self.trwale.items():
                    self.kolejka.put((t, dane))
            if self.na_nowo:
                time.sleep(0.6)   # macOS musi ją najpierw poznać, inaczej nie da się jej pominąć na zrzutach
                self.na_nowo(self.pid)

    @property
    def pid(self) -> int:
        return self.proces.pid

    def __call__(self, t: str, **dane):
        with self.zamek:
            if t in self.TRWALE:
                self.trwale[t] = {k: v for k, v in dane.items() if k != "nr"}
            self.kolejka.put((t, dane))
        if self.pisze_od and time.time() - self.pisze_od > ZWIS_S:
            self.proces.kill()

    def _pisarz(self):
        while (co := self.kolejka.get()) is not None:
            self.pisze_od, stdin = time.time(), self.proces.stdin
            try:
                stdin.write(json.dumps({"t": co[0], **co[1]}, ensure_ascii=False) + "\n")
                stdin.flush()
            except (ValueError, OSError):   # wyspa padła; nowa dostanie następne
                pass
            self.pisze_od = 0.0
        try:
            self.proces.stdin.close()   # bez okna notch kończy się z końcem wejścia
        except OSError:
            pass

    def zamknij(self):
        self.koniec = True
        self("koniec")
        self.kolejka.put(None)
        try:
            self.proces.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self.proces.kill()
            self.proces.wait()
