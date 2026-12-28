"""Język użytkownika: polski, angielski albo hiszpański. Wybrany raz, przy starcie, bo listy słów i instrukcje dla modelu powstają przy wczytywaniu plików.
Zmiana w notchu zapisuje wybór, a Owlhands wstaje od nowa (sowa2.od_nowa).

    t("Wysłać to?")                              napis dla człowieka: po polsku w kodzie, tłumaczenia w jezyki/*.json
    t("Otworzyć {co}?", co=nazwa)                pola po nazwie, bo w innym języku stoją w innej kolejności
    wg(pl=..., en=..., es=...)                   to, co w każdym języku jest inne: lista słów, wzór, kawałek instrukcji
    wszystkie(r"usuń", r"delete", r"elimina")    wzór na napisy z ekranu: te bywają w każdym języku, bez względu na wybrany

Dziennik, nazwy w kodzie i instrukcje dla modelu zostają po polsku.
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path

JEZYKI = ("pl", "en", "es")
NAZWY = {"pl": "Polski", "en": "English", "es": "Español"}
SLOWNIKI = Path(__file__).parent / "jezyki"
ZMIENNA = "OWLHANDS_JEZYK"        # wybiera język próby i niesie go do procesów potomnych: ucha, agentów i notcha
PROGRAM = "sowa2.py"              # tylko sama Owlhands pyta o język Maca; próba uruchomiona na cudzym Macu ma działać tak samo jak tutaj


def plik() -> Path:
    """Obok pamięci, a nie w folderze programu: czytają go też ikona na pasku i aplikacja startowa."""
    if podany := os.environ.get("SOWA_PAMIEC_PLIK"):
        return Path(podany).parent / "jezyk"
    return Path.home() / "Library/Application Support/Sowa/jezyk"


def zapisany() -> str | None:
    try:
        j = plik().read_text("utf-8").strip()
    except (OSError, ValueError):
        return None
    return j if j in JEZYKI else None


def zapisz(j: str) -> bool:
    try:
        plik().parent.mkdir(parents=True, exist_ok=True)
        obok = plik().with_suffix(".tmp")
        obok.write_text(j + "\n", "utf-8")
        os.replace(obok, plik())
        return True
    except OSError as blad:
        print(f"  (języka nie da się zapisać: {blad!r})")
        return False


def z_maca() -> str:
    """Pierwszy język z listy w Ustawieniach systemowych, który znamy."""
    if podane := os.environ.get("OWLHANDS_JEZYKI_MACA"):
        lista = podane.split()
    else:
        from Foundation import NSLocale
        lista = NSLocale.preferredLanguages()
    return next((j for x in lista if (j := str(x).split("-")[0].lower()) in JEZYKI), "en")


def _wybierz() -> str:
    if (j := os.environ.get(ZMIENNA)) in JEZYKI:
        return j
    if Path(sys.argv[0]).name != PROGRAM:
        return "pl"
    if (j := zapisany()) is None:
        # Do 28.12.2026 innego języka nie było: kto ma już pamięć Owlhands, mówi do niej po polsku, choćby Maca miał po angielsku
        j = "pl" if plik().with_name("pamiec.db").exists() else z_maca()
        zapisz(j)   # od razu, bo po pierwszym starcie pamięć już jest i drugi wyglądałby na stare, polskie używanie
    return j


J = os.environ[ZMIENNA] = _wybierz()
os.environ["OWLHANDS_SLOWNIKI"] = str(SLOWNIKI)   # notch (Swift) czyta te same pliki


def _wczytaj(j: str) -> dict[str, str]:
    if j == "pl":
        return {}
    return {pl: w[j] for p in sorted(SLOWNIKI.glob("*.json")) for pl, w in json.loads(p.read_text("utf-8")).items() if j in w}


_SLOWNIK = _wczytaj(J)


def t(napis: str, **pola) -> str:
    """Napis w języku użytkownika. Czego nie ma w słowniku, zostaje po polsku: lepszy obcy napis niż żaden (brak wyłapie t_jezyk.py)."""
    napis = _SLOWNIK.get(napis, napis)
    return napis.format(**pola) if pola else napis


def wg(*, pl, en, es):
    return {"pl": pl, "en": en, "es": es}[J]


def wszystkie(pl: str, en: str = "", es: str = "") -> str:
    """Trzy wzory jako jeden, w nawiasie. Granice słów dopisuje ten, kto go używa."""
    return "(?:" + "|".join(filter(None, (pl, en, es))) + ")"


def odmien(n: int, *, pl: tuple[str, str, str], en: tuple[str, str], es: tuple[str, str]) -> str:
    """Rzeczownik przy liczbie: odmien(3, pl=("plik", "pliki", "plików"), en=("file", "files"), es=("archivo", "archivos"))."""
    if J != "pl":
        return wg(pl=pl, en=en, es=es)[abs(n) != 1]
    if abs(n) == 1:
        return pl[0]
    return pl[1] if abs(n) % 10 in (2, 3, 4) and abs(n) % 100 not in (12, 13, 14) else pl[2]


DNI = wg(pl=("pn", "wt", "śr", "czw", "pt", "sob", "nd"), en=("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"), es=("lun", "mar", "mié", "jue", "vie", "sáb", "dom"))
_MIESIACE = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def godzina(d: datetime) -> str:
    """„17:42”, a po angielsku „5:42 PM”."""
    return f"{d.hour % 12 or 12}:{d.minute:02} {'AM' if d.hour < 12 else 'PM'}" if J == "en" else f"{d.hour}:{d.minute:02}"


def data(d) -> str:
    """„28.12”, „Dec 28”, „28/12”."""
    return wg(pl=f"{d.day}.{d.month:02}", en=f"{_MIESIACE[d.month - 1]} {d.day}", es=f"{d.day}/{d.month:02}")
