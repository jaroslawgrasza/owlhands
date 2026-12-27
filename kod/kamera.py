"""Kamera Sowy: osobny program patrzy (Swift, folder patrzenie/) rozpoznaje gesty i oddaje same ich nazwy jako wiersze JSON.
Obraz nie wychodzi poza tamten proces. Zgaszona kamera to brak procesu, więc nie ma czego pilnować: nie działa, to nie patrzy.
Kompiluje się sam, gdy nie ma programu albo źródła są nowsze, tak jak wyspa."""

import json
import os
import re
import subprocess
import threading
from pathlib import Path

KATALOG = Path(__file__).parent
ZRODLA, PROGRAM = KATALOG / "patrzenie", KATALOG / "patrzy"
BUDOWA = threading.Lock()
NAZWY = {"dlon": "podniesiona dłoń", "kciukGora": "kciuk w górę", "kciukDol": "kciuk w dół", "machniecie": "machnięcie"}
GESTY = ("Podniesiona otwarta dłoń zatrzymuje pracę i chowa odpowiedź. Machnięcie ręką Cię woła, także gdy mikrofon jest wyciszony. "
         "Kciuk w górę albo w dół odpowiada na pytanie, ale na usuwanie, wysyłanie i kupowanie zgoda musi paść głosem.")

# Kciuk zatwierdza tylko to, co da się odkręcić. Lista mówi, co wolno, a nie czego nie wolno: nowe pytanie domyślnie czeka na głos.
WYSTARCZY = re.compile(r"Pozwolić agentowi (zmieniać pliki|zapisać plik|zamknąć|otworzyć)\b")
NIGDY = re.compile(r"wy[sś][lł](?!uch)|wysy[lł]|prze[sś][lł](?!uch)|przesy[lł]|usu[nń]|usuw|skasuj|kasuj|\bkup|zakup|zap[lł]a|zam[oó]w|publikuj|publikow|sformatuj|wyrzu|"
                   r"opr[oó][zż]ni|wyloguj|send|submit|delete|remove|erase|kosz|trash|\bbuy|\bpay|\border|publish|\bpost(?![eęaą])|transfer", re.I)
# Po kciuku nie ma już słów, które kazałyby wysłać, więc Enter pyta, gdy rozmowa była o pisaniu do kogoś.
DO_KOGOS = re.compile(r"wiadomo[sś][cć]|\bmail|\be-mail|odpisz|odpisa|napisz do|napisa[cć] do|komentarz|prompt|czat|\bchat|sms", re.I)


def kciuk_wystarczy(tresc: str) -> bool:
    return WYSTARCZY.match(tresc) is not None and NIGDY.search(tresc) is None


def czemu_nie(powod: str) -> str:
    """Dla użytkownika. Bez Sowa.app macOS nie ma kogo zapytać o zgodę, bo Sowa działa wtedy jako część innego programu."""
    if powod in ("nie mam zgody na kamerę", "padła"):
        if not os.environ.get("SOWA_APLIKACJA"):
            return "Kamery mogę używać tylko wtedy, gdy uruchomisz mnie jako Owlhands.app."
        return "Kamera nie chce się włączyć." if powod == "padła" else "Nie mam zgody na kamerę. Dasz mi ją w Ustawieniach: Prywatność i ochrona, Kamera."
    return f"Nie mogę patrzeć: {powod}."


def zbuduj():
    with BUDOWA:
        zrodla = sorted(ZRODLA.glob("*.swift"))
        if PROGRAM.exists() and PROGRAM.stat().st_mtime >= max(p.stat().st_mtime for p in [*zrodla, ZRODLA / "Info.plist"]):
            return
        opis = [x for a in ("-sectcreate", "__TEXT", "__info_plist", str(ZRODLA / "Info.plist")) for x in ("-Xlinker", a)]
        subprocess.run(["swiftc", "-O", *map(str, zrodla), "-o", str(PROGRAM), *opis], check=True)


class Kamera:
    def __init__(self, na_zdarzenie):
        self.na_zdarzenie = na_zdarzenie
        self.proces: subprocess.Popen | None = None
        self.zamek = threading.Lock()
        self.wiadomo, self.wynik = threading.Event(), ""  # czy się zapaliła: „patrzy” albo powód, dla którego nie

    @property
    def patrzy(self) -> bool:
        p = self.proces
        return p is not None and p.poll() is None

    def wlacz(self):
        with self.zamek:
            if self.patrzy:
                return
            self.wiadomo, self.wynik = threading.Event(), ""
            try:
                zbuduj()
                p = self.proces = subprocess.Popen([str(PROGRAM)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8", bufsize=1)
            except (OSError, subprocess.CalledProcessError) as blad:
                print(f"  (kamera: {blad!r})")
                self.proces = p = None
        if p is None:
            self._koniec({"t": "koniec", "powod": "padła"}, False)
        else:
            threading.Thread(target=self._czytaj, args=(p,), daemon=True).start()

    def wylacz(self):
        with self.zamek:
            p, self.proces = self.proces, None
        if p is None:
            return
        try:
            p.stdin.close()   # koniec wejścia to dla niej znak, żeby zgasnąć
            p.wait(timeout=0.8)
        except Exception:  # noqa: BLE001
            p.kill()
            p.wait(timeout=2)

    def czekaj(self, sekundy: float) -> str:
        """„patrzy”, powód, dla którego nie patrzy, albo pusty napis, gdy jeszcze nie wiadomo (macOS właśnie pyta o zgodę)."""
        self.wiadomo.wait(sekundy)
        return self.wynik

    def _powiedz(self, zd: dict):
        try:
            self.na_zdarzenie(zd)
        except Exception as blad:  # noqa: BLE001  (jeden błąd nie może oślepić Sowy na resztę dnia)
            print(f"  (kamera: {blad!r})")

    def _koniec(self, zd: dict, zaczela: bool):
        self.wynik = zd["powod"]
        self.wiadomo.set()
        self._powiedz({**zd, "zaczela": zaczela})

    def _czytaj(self, p):
        koniec, zaczela = {"t": "koniec", "powod": "padła"}, False
        for linia in p.stdout:
            try:
                zd = json.loads(linia)
            except ValueError:
                continue
            if not isinstance(zd, dict) or p is not self.proces and zd.get("t") != "czas":   # po wyłączeniu liczy się już tylko, ile patrzyła
                continue
            if zd.get("t") == "koniec":
                koniec = zd
                continue
            if zd.get("t") == "patrzy":
                zaczela, self.wynik = True, "patrzy"
                self.wiadomo.set()
            self._powiedz(zd)
        p.wait()
        with self.zamek:
            if self.proces is not p:
                return
            self.proces = None
        self._koniec(koniec, zaczela)
