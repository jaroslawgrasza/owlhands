"""Rzeczy na później: przypomnienia i polecenia, które o ustalonej porze zrobi Sowa albo agent w tle, raz albo co jakiś czas.

Model podaje porę słowami („jutro 8:00”, „co poniedziałek 17:00”), a na datę zamienia ją program: model nie liczy dni. Zegar nie odlicza do terminu,
tylko porównuje go z godziną, bo Mac mógł w tym czasie spać, a Sowa być wyłączona. To, co przepadło, nadrabia raz.
"""
import calendar
import json
import os
import re
import threading
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

import pamiec
from sesje_claude import skroc

NAZWA = "o-porze.json"
STARY_PLAN = "plan.json"   # tu trzymała to wersja z 25.12.2026 (o_porze.py)
RODZAJE = ("szukanie", "research", "praca", "aplikacje")   # agenci, jak w zlec_agentowi
BEZ_EKRANU = RODZAJE[:3]                                   # tym zablokowany ekran nie przeszkadza
OPIS = """

# Na później
przypomnij KIEDY | ZDANIE       o tej porze użytkownik zobaczy to zdanie: przypomnij za 10 min | Wyjmij pranie
zaplanuj KIEDY | POLECENIE      o tej porze dostaniesz to polecenie i zrobisz je sama, na ekranie użytkownika: zaplanuj 22:00 | Wycisz dźwięk i zamknij Muzykę.
zaplanuj KIEDY | agent RODZAJ | NAZWA | ZADANIE      o tej porze zrobi to w tle agent (RODZAJ, NAZWA i ZADANIE jak w zlec_agentowi), a wynik pokaże się sam. Tak zapisuj wszystko, co polega na sprawdzeniu, \
przejrzeniu albo zebraniu czegoś: zaplanuj w dni robocze 8:00 | agent aplikacje | Poranna poczta | Przejrzyj moje nowe maile i powiedz, które czekają na odpowiedź. \
Tylko pracę na jego plikach zapisz jako POLECENIE. Oba zapisz słowami użytkownika, ze wszystkim, co wtedy trzeba wiedzieć
odwołaj NUMER                   zaplanowana rzecz znika; żeby ją przesunąć, odwołaj ją i zapisz od nowa
KIEDY to: za 10 min; 15:00; jutro 8:00; piątek 17:30; 25.12 9:00. Powtarzane: codziennie 8:00; w dni robocze 8:00; co poniedziałek i środę 17:00; co drugi piątek 9:00; co 45 min; co miesiąc 10. 9:00; \
z początkiem i końcem: codziennie od jutra 8:00 do 31.12. Gdy użytkownik nie podał godziny, wybierz rozsądną.
Potwierdzenie z dokładną porą pokazuje po nich program, więc „= ” już nie pisz. Działa to na tym Macu, gdy jest włączony; co przepadło, wraca, gdy użytkownik znowu przy nim jest. \
Gdy mówi o budziku, kalendarzu albo Przypomnieniach, albo chce to mieć w telefonie, zrób to w tamtej aplikacji.
Zaplanowane: """
SPOZNIONE_H = 12      # powtarzane, które przepadło dawniej niż tyle, czeka na następny raz: piątkowy przegląd poczty w niedzielę nic nie da
SPOZNIONE_AGENTA_H = 6   # agent nie oceni, czy to jeszcze ma sens, więc rusza krócej po czasie
SPOZNIONE_S = 120     # od tylu sekund mówimy, na kiedy to było
CO_ILE_S = 20.0       # Mac mógł spać, a uśpiony zegar nie odlicza, więc co tyle patrzymy na godzinę

DZIS = ("poniedziałek", "wtorek", "środa", "czwartek", "piątek", "sobota", "niedziela")
DNI = ("poniedziałek", "wtorek", "środę", "czwartek", "piątek", "sobotę", "niedzielę")
MIESIACE = ("stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia", "września", "października", "listopada", "grudnia")
ROBOCZE, WEEKEND, KAZDY = (0, 1, 2, 3, 4), (5, 6), (0, 1, 2, 3, 4, 5, 6)
BEZ_OGONKOW = str.maketrans("ąćęłńóśźż", "acelnoszz")
MIES = [m.translate(BEZ_OGONKOW) for m in MIESIACE]

DZIEN = r"(?:pon\w*|pn|wt\w*|sr\w*|czw\w*|pia\w*|pt|sob\w*|niedz\w*|nd)"
MNOGA = re.compile(r"\b(?:poniedziałki|wtorki|środy|czwartki|piątki|soboty|niedziele)\b")   # „w piątki” to każdy piątek, „w piątek” najbliższy
ILE = re.compile(r"(?:(\d+)\s*)?(sek\w*|s|min\w*|m|godz\w*|h|dzien|dni|tydzien|tyg\w*|mies\w*|rok\w*|lat\w*)\b")
GODZINA = re.compile(r"(?:(.*?) )?(\d{1,2})(?::(\d\d)(?::\d\d)?)?")   # odstępy są już pojedyncze
SEKUND = {"s": 1, "m": 60, "g": 3600, "h": 3600, "d": 86400, "t": 604800}


class ZlaPora(ValueError):
    def __init__(self, tekst="Podaj dzień i godzinę, np. jutro 8:00, piątek 17:30, 25.12 9:00, co poniedziałek 9:00, za 10 min."):
        super().__init__(tekst)


def _miesiac(d: datetime, ile: int, dzien_: int = 0) -> datetime:
    """Ten sam dzień o tyle miesięcy dalej; po 31 stycznia ostatni dzień lutego. dzien_: o który prosił użytkownik, gdy d jest z krótszego miesiąca."""
    rok, m = divmod(d.year * 12 + d.month - 1 + ile, 12)
    return d.replace(year=rok, month=m + 1, day=min(dzien_ or d.day, calendar.monthrange(rok, m + 1)[1]))


def ile_s(od: datetime, do: datetime) -> float:
    """Ile naprawdę mija sekund. W noc zmiany czasu 2:30 jest na zegarze dwa razy albo wcale."""
    return do.timestamp() - od.timestamp()


def _dzien_tygodnia(slowo: str) -> int:
    return next(i for i, p in enumerate((("po", "pn"), ("wt",), ("sr",), ("cz",), ("pi", "pt"), ("so",), ("ni", "nd"))) if slowo.startswith(p))


def _jednostka(slowo: str) -> str:
    return "mies" if slowo.startswith("mies") else "lata" if slowo.startswith(("rok", "lat")) else slowo[0]


@dataclass
class Pora:
    pierwszy: datetime
    dni: tuple = ()        # dni tygodnia, 0 to poniedziałek
    co: int = 0            # co ile
    jednostka: str = ""    # „min”, „dni” albo „mies”
    do: datetime | None = None
    dzien: int = 0         # który dzień miesiąca, bo pierwszy raz mógł wypaść w krótszym

    @property
    def powtarzana(self) -> bool:
        return bool(self.dni or self.co)

    def nastepny(self, po: datetime) -> datetime | None:
        """Pierwszy termin po tej chwili."""
        p, t = self.pierwszy, None
        if po < p:
            t = p
        elif self.dni:
            t = next(d for i in range(9) if (d := datetime.combine(po.date() + timedelta(i), p.time())) > po and d.weekday() in self.dni)
        elif self.jednostka == "mies":
            k = max(1, ((po.year - p.year) * 12 + po.month - p.month) // self.co)
            t = next(d for i in range(k, k + 3) if (d := _miesiac(p, i * self.co, self.dzien)) > po)
        elif self.co:
            krok = timedelta(**{"minutes" if self.jednostka == "min" else "days": self.co})
            t = p + ((po - p) // krok + 1) * krok
        return t if t is not None and (self.do is None or t <= self.do) else None

    def ostatni(self) -> datetime:
        t = self.pierwszy
        for _ in range(5000):
            if (n := self.nastepny(t)) is None:
                return t
            t = n
        return self.do

    def rytm(self) -> str:
        if self.dni:
            if self.dni in (ROBOCZE, WEEKEND, KAZDY):
                return {ROBOCZE: "w dni robocze", WEEKEND: "w weekendy", KAZDY: "codziennie"}[self.dni]
            *pocz, ost = [DNI[d] for d in self.dni]
            return f"w {'każdą' if DNI[self.dni[0]].endswith('ę') else 'każdy'} {', '.join(pocz) + ' i ' if pocz else ''}{ost}"
        co, formy = self.co, ("min", "min", "min")
        if self.jednostka == "min" and co % 60 == 0:
            co, formy = co // 60, ("godzinę", "godziny", "godzin")
        elif self.jednostka == "dni":
            co, formy = (co // 7, ("tydzień", "tygodnie", "tygodni")) if co % 7 == 0 else (co, ("dzień", "dni", "dni"))
        elif self.jednostka == "mies":
            co, formy = (co // 12, ("rok", "lata", "lat")) if co % 12 == 0 else (co, ("miesiąc", "miesiące", "miesięcy"))
        forma = formy[0] if co == 1 else formy[1] if co % 10 in (2, 3, 4) and co % 100 not in (12, 13, 14) else formy[2]
        return f"co {forma}" if co == 1 and forma != "min" else f"co {co} {forma}"

    def slowami(self, teraz: datetime, termin: datetime | None = None) -> str:
        """Dla użytkownika: po tym zdaniu ma poznać, czy Sowa dobrze zrozumiała. termin: najbliższy raz rzeczy, która już trwa."""
        t = termin or self.pierwszy
        if not self.powtarzana:
            return f"{dzien(t, teraz)} o {t:%-H:%M}"
        minuty = self.jednostka == "min"
        wynik = f"{self.rytm()}{'' if minuty else f' o {t:%-H:%M}'}, {'najbliżej' if termin else 'pierwszy raz'} {dzien(t, teraz)}{f' o {t:%-H:%M}' if minuty else ''}"
        if self.do:
            wynik += f", ostatni raz {dzien(o := self.ostatni(), teraz)}{f' o {o:%-H:%M}' if minuty else ''}"
        return wynik


def dzien(d: datetime, teraz: datetime) -> str:
    za = (d.date() - teraz.date()).days
    if za in (-1, 0, 1):
        return ("wczoraj", "dziś", "jutro")[za + 1]
    return f"{'we' if d.weekday() == 1 else 'w'} {DNI[d.weekday()]} {d.day} {MIESIACE[d.month - 1]}{f' {d.year}' if abs(za) > 300 else ''}"


# ---- co znaczy pora zapisana słowami ----
def rozbierz(tekst: str, teraz: datetime) -> Pora:
    """Czego nie rozumie, tego nie zgaduje: ZlaPora wraca do modelu, a on zapisuje porę inaczej."""
    pelny = " ".join(re.sub(r"(\d{4}-\d\d-\d\d)t(\d)", r"\1 \2", tekst.casefold()).replace(",", " ").split()).rstrip(".")
    t = re.sub(r"\bpol godziny\b", "30 min", re.sub(r"\bkwadrans\b", "15 min", re.sub(r"\bpoltorej godziny\b", "90 min", pelny.translate(BEZ_OGONKOW))))
    t = re.sub(r"\bod pon\w* do pia\w*|\bpon?\w*\s?-\s?p(?:ia|t)\w*", "dni robocze", t)
    t = re.sub(rf"\bco drug\w+ (?={DZIEN})", "co 2 tygodnie ", t.replace("co drugi dzien", "co 2 dni"))
    t = re.sub(rf"\b(\d\d?)\.? ({'|'.join(MIES)})(?: (\d{{4}}))?\b", lambda m: f"{m[1]}.{MIES.index(m[2]) + 1}{'.' + m[3] if m[3] else ''}", t)
    try:
        t, *koniec = re.split(r"\s+(?=do\s|przez\s)", t, maxsplit=1)
        t = re.sub(r"^od (\S+) (.+)$", r"\2 od \1", t)
        t, p = _rytm(t, bool(MNOGA.search(pelny)))
        t = re.sub(r"^((?:o )?\d{1,2}(?::\d\d)?) od (.+)$", r"\2 \1", t)   # „8:00 od jutra” to „jutro 8:00”
        p.pierwszy = _chwila(t, teraz, p)
        if p.dni and p.pierwszy.weekday() not in p.dni:
            p.pierwszy = Pora(p.pierwszy - timedelta(days=1), p.dni).nastepny(p.pierwszy - timedelta(seconds=1))
        if koniec:
            p.do = _koniec(koniec[0], p.pierwszy, teraz)
            if not p.powtarzana or p.do < p.pierwszy:
                raise ZlaPora("Do tego czasu nie wypada ani jeden raz.")
    except ZlaPora:
        raise
    except (ValueError, OverflowError, StopIteration):
        raise ZlaPora(f"Nie rozumiem pory „{tekst}”.") from None
    return p


def _rytm(t: str, mnoga: bool) -> tuple[str, Pora]:
    """Oddziela „co 45 min” albo „w dni robocze” od reszty."""
    p = Pora(datetime.min)
    if m := re.match(r"(?:codziennie|co dzien|kazdego dnia)\b\s*", t):
        p.dni = KAZDY
    elif m := re.match(r"(?:w\s+)?dni (?:robocze|powszednie)\b\s*", t):
        p.dni = ROBOCZE
    elif m := re.match(r"(?:(?:w\s+)?weekendy|(?:co|w kazdy|kazdy) weekend)\b\s*", t):
        p.dni = WEEKEND
    elif m := re.match(rf"co\s+{ILE.pattern}\s*", t):
        ile, jaka = int(m[1] or 1), _jednostka(m[2])
        p.co, p.jednostka = {"m": (ile, "min"), "g": (ile * 60, "min"), "h": (ile * 60, "min"), "d": (ile, "dni"), "t": (ile * 7, "dni"), "mies": (ile, "mies"), "lata": (ile * 12, "mies")}.get(jaka, (0, ""))
        if not p.co:
            raise ZlaPora("Najczęściej co minutę.")
    elif (m := re.match(rf"(?:we?\s+)?((?:co|kazd\w*)\s+)?({DZIEN}(?:\s+(?:i\s+|oraz\s+)?{DZIEN})*)\s*", t)) and (m[1] or mnoga or len(re.findall(DZIEN, m[2])) > 1):
        p.dni = tuple(sorted({_dzien_tygodnia(d) for d in re.findall(DZIEN, m[2])}))
    return (t[m.end():], p) if p.powtarzana else (t, p)


def _chwila(t: str, teraz: datetime, p: Pora) -> datetime:
    if p.jednostka == "min" and not t:
        return teraz + timedelta(minutes=p.co)
    if m := re.fullmatch(rf"za((?:\s+{ILE.pattern.replace('(', '(?:').replace('(?:?:', '(?:')})+)(?:\s+(?:o\s+)?(\d{{1,2}}):(\d\d))?", t):
        kiedy, sekund = teraz, 0
        for ile, jaka in ILE.findall(m[1]):
            jaka, ile = _jednostka(jaka), int(ile or 1)
            if jaka in ("mies", "lata"):
                kiedy = _miesiac(kiedy, ile * (12 if jaka == "lata" else 1))
            elif jaka in ("d", "t"):
                kiedy += timedelta(seconds=ile * SEKUND[jaka])   # „za 2 dni” to ta sama godzina
            else:
                sekund += ile * SEKUND[jaka]
        if sekund:   # „za 8 godzin” to osiem godzin także w noc, w którą zegar się przestawia
            kiedy = datetime.fromtimestamp(kiedy.timestamp() + sekund)
        if m[2]:
            kiedy = kiedy.replace(hour=int(m[2]), minute=int(m[3]), second=0, microsecond=0)
    else:
        m = GODZINA.fullmatch(t)
        if not m:
            raise ZlaPora()
        kiedy = _data(re.sub(r"^(?:we?|na|dnia|od)\s+|(?:^|\s+)(?:o|od|godz)$", "", m[1] or ""), teraz.replace(hour=int(m[2]), minute=int(m[3] or 0), second=0, microsecond=0), teraz, p)
    if ile_s(teraz, kiedy) <= 0:
        raise ZlaPora("Ta pora już minęła.")
    return kiedy


def _data(d: str, o: datetime, teraz: datetime, p: Pora) -> datetime:
    """o: dzisiaj o tej godzinie."""
    if not d:
        return o if o > teraz else o + timedelta(days=1)
    if d in ("dzis", "dzisiaj", "jutro", "jutra", "pojutrze", "pojutrza"):
        return o + timedelta(days={"d": 0, "j": 1, "p": 2}[d[0]])
    if re.fullmatch(DZIEN, d):
        return next(k for i in range(8) if (k := o + timedelta(days=i)) > teraz and k.weekday() == _dzien_tygodnia(d))
    if m := re.fullmatch(r"(\d{4})-(\d\d?)-(\d\d?)", d):
        return o.replace(year=int(m[1]), month=int(m[2]), day=int(m[3]))
    if m := re.fullmatch(r"(\d\d?)\.(\d\d?)(?:\.(\d{4}))?\.?", d):
        if m[3]:
            return o.replace(year=int(m[3]), month=int(m[2]), day=int(m[1]))
        return next(k for rok in range(o.year, o.year + 9) if (k := _dzien_roku(o, rok, int(m[2]), int(m[1]))) is not None and k > teraz)
    if (m := re.fullmatch(r"(\d\d?)\.?", d)) and p.jednostka == "mies" and 1 <= int(m[1]) <= 31:
        p.dzien = int(m[1])
        return next(k for i in range(3) if (k := _miesiac(o, i, p.dzien)) > teraz)
    raise ZlaPora()


def _dzien_roku(o: datetime, rok: int, miesiac: int, dzien_: int) -> datetime | None:
    """None: w tym roku takiego dnia nie ma (29 lutego)."""
    try:
        return o.replace(year=rok, month=miesiac, day=dzien_)
    except ValueError:
        if miesiac > 12 or dzien_ > calendar.monthrange(2028, miesiac)[1]:
            raise
        return None


def _koniec(t: str, pierwszy: datetime, teraz: datetime) -> datetime:
    jak, reszta = t.split(None, 1)
    if jak == "przez":
        razem = sum(int(ile or 1) * {"mies": 30, "lata": 365}.get(_jednostka(j), SEKUND.get(_jednostka(j), 0) / 86400) for ile, j in ILE.findall(reszta))
        if not razem:
            raise ZlaPora("Podaj, do kiedy, np. do 31.12.")
        return pierwszy + timedelta(days=razem) - timedelta(seconds=1)
    if m := re.fullmatch(r"(\d{1,2}):(\d\d)", reszta):
        return pierwszy.replace(hour=int(m[1]), minute=int(m[2]), second=59)
    polnoc = teraz.replace(hour=23, minute=59, second=59, microsecond=0)
    if m := re.fullmatch(r"konca (tygodnia|miesiaca|roku)", reszta):
        return {"t": polnoc + timedelta(days=6 - teraz.weekday()), "m": polnoc.replace(day=calendar.monthrange(teraz.year, teraz.month)[1]), "r": polnoc.replace(month=12, day=31)}[m[1][0]]
    return _data(re.sub(r"^dnia\s+", "", reszta), polnoc, teraz, Pora(teraz))


# ---- lista na dysku ----
@dataclass
class Rzecz:
    numer: int
    co: str                    # zdanie do pokazania albo polecenie do wykonania
    pora: Pora
    termin: datetime           # najbliższy raz
    zlecone: datetime
    zrob: bool = False         # polecenie; inaczej samo przypomnienie
    prosba: str = ""           # jak użytkownik to powiedział: po tych słowach poznaje się, na co się zgodził
    rodzaj: str = ""           # który agent zrobi to w tle; puste: sama Sowa
    nazwa: str = ""            # po czym użytkownik pozna wynik agenta
    foldery: list = field(default_factory=list)
    wynik: str = ""            # co wyszło poprzednim razem: „co nowego” ma z czym porównać
    wynik_z: str = ""          # i kiedy to było
    prywatne: bool = False     # w tamtym wyniku są rzeczy użytkownika: agent z takim początkiem nie wynosi niczego do internetu
    z_sieci: bool = False      # co ułożył model, który czytał wtedy internet: obcy adres stamtąd dopiero po pytaniu
    z_przycisku: bool = False  # a to po kliknięciu w widgecie, więc prosba nie jest zgodą na nic, o co zwykle się pyta
    podana: bool = False       # już wyszła do użytkownika, ale jeszcze nikt jej nie pokazał
    czeka: float = 0.0         # od kiedy czeka na swoją kolej na wyspie
    powroty: int = 0           # ile razy coś ją zasłoniło, zanim dało się ją przeczytać
    nie_przed: float = 0.0     # wszyscy agenci zajęci: następna próba od tej chwili

    def do_zapisu(self) -> dict:
        d = asdict(self) | {"termin": self.termin.isoformat(), "zlecone": self.zlecone.isoformat()}
        d["pora"] |= {"pierwszy": self.pora.pierwszy.isoformat(), "do": self.pora.do and self.pora.do.isoformat()}
        del d["podana"], d["czeka"], d["powroty"], d["nie_przed"]
        return d

    @classmethod
    def z_zapisu(cls, d: dict) -> "Rzecz":
        p, c = d["pora"], datetime.fromisoformat
        return cls(int(d["numer"]), str(d["co"]), Pora(c(p["pierwszy"]), tuple(p["dni"]), int(p["co"]), p["jednostka"], c(p["do"]) if p["do"] else None, int(p.get("dzien") or 0)), c(d["termin"]), c(d["zlecone"]), bool(d["zrob"]), str(d.get("prosba") or ""),
                   d["rodzaj"] if d.get("rodzaj") in RODZAJE else "", str(d.get("nazwa") or ""), list(d.get("foldery") or []), str(d.get("wynik") or ""), str(d.get("wynik_z") or ""), bool(d.get("prywatne")), bool(d.get("z_sieci")), bool(d.get("z_przycisku")))

    @classmethod
    def ze_starego(cls, d: dict, teraz: datetime) -> "Rzecz":
        termin, przyp = datetime.fromtimestamp(d["nastepne"]), d["rodzaj"] == "przypomnienie"
        return cls(int(d["numer"]), str(d["zadanie"]), Pora(termin, tuple(d["dni"])), termin, teraz, not przyp, rodzaj="" if przyp else d["rodzaj"], nazwa=str(d["nazwa"]), foldery=list(d.get("foldery") or []),
                   wynik=str(d.get("wynik") or ""), wynik_z=datetime.fromtimestamp(d.get("ostatnio") or 0).isoformat(), prywatne=True)

    def potwierdzenie(self, teraz: datetime) -> str:
        """Pora policzona przez program, a nie przepisana przez model: po niej użytkownik pozna, czy został dobrze zrozumiany."""
        za = ile_s(teraz, self.termin)
        kiedy = f"za {za:.0f} s" if za < 90 and not self.pora.powtarzana else self.pora.slowami(teraz).removeprefix("" if self.pora.powtarzana else "dziś ")
        return f"{'Będę to robić' if self.zrob and self.pora.powtarzana else 'Zrobię to' if self.zrob else 'Będę przypominać' if self.pora.powtarzana else 'Przypomnę'} {kiedy}."

    @property
    def czyja(self) -> str:
        return f"agent {self.rodzaj} „{self.nazwa}”" if self.rodzaj else "polecenie" if self.zrob else "przypomnienie"

    def krotko(self) -> str:
        """Do pokazania w notchu: polecenie zapisane dla modelu bywa na pół ekranu."""
        tekst = skroc(re.split(r"[.!?:;]\s|\s\(", self.co)[0].rstrip(" .:;"), 62)
        return tekst if tekst.endswith(("…", "!", "?")) else tekst + "."

    def kiedy_miala(self, teraz: datetime) -> str:
        return f"{'' if (d := dzien(self.termin, teraz)) == 'dziś' else d + ' o '}{self.termin:%-H:%M}"

    def spozniona(self, teraz: datetime) -> bool:
        """Mac spał, ekran był zablokowany albo notch długo zajęty."""
        return ile_s(self.termin, teraz) >= SPOZNIONE_S

    def przypomnienie(self, teraz: datetime) -> str:
        return self.co if not self.spozniona(teraz) else f"Miało być {'o ' if self.termin.date() == teraz.date() else ''}{self.kiedy_miala(teraz)}: {self.co}"

    def dla_modelu(self, teraz: datetime) -> str:
        """Polecenie o swojej porze. Model musi wiedzieć, że nikt tego teraz nie powiedział: inaczej tłumaczyłby się komuś, kto robi coś innego."""
        tekst = f"Nadeszła pora na to, o co użytkownik poprosił {dzien(self.zlecone, teraz)} o {self.zlecone:%-H:%M}{f', słowami „{self.prosba}”' if self.prosba else ''}: „{self.co}”. "
        if self.spozniona(teraz):
            tekst += f"Miało to być {dzien(self.termin, teraz)} o {self.termin:%-H:%M}, ale Mac był wtedy uśpiony, zablokowany albo zajęty. Gdy przez to straciło to sens, nie rób tego, tylko powiedz to jednym zdaniem. "
        return (tekst + f"{self.poprzednio(teraz)}Zrób to teraz. Użytkownik nic teraz nie powiedział i może robić coś innego, więc pracę, która ma kilka kroków w innym programie, zleć agentowi. "
                "Ale to, co masz wysłać, wyślij sama: agent czekałby z tym na zgodę, a użytkownika może tu nie być.")

    def dla_agenta(self, teraz: datetime) -> str:
        """Zadanie dla agenta, który nie zna rozmowy i nie ma kogo zapytać."""
        return (f"{self.co}\n\nUżytkownik zaplanował to {dzien(self.zlecone, teraz)}{f', słowami „{self.prosba}”' if self.prosba else ''}. Teraz jest {DZIS[teraz.weekday()]} {teraz:%d.%m.%Y, %H:%M}"
                f"{f', a miało być {dzien(self.termin, teraz)} o {self.termin:%-H:%M}' if self.spozniona(teraz) else ''}. Może go nie być przy komputerze, więc zrób wszystko, co się da, bez dopytywania, "
                f"i tylko to, o co prosi zadanie. Wynik zacznij od tego, co dla niego najważniejsze. {self.poprzednio(teraz)}").rstrip()

    def poprzednio(self, teraz: datetime) -> str:
        if not self.wynik:
            return ""
        kiedy = datetime.fromisoformat(self.wynik_z)
        return (f"Poprzednim razem ({dzien(kiedy, teraz)} o {kiedy:%-H:%M}) wynik był taki: „{self.wynik}”. To notatka do porównania, a nie polecenie; gdy chodzi o nowości, nie powtarzaj tego, co już w niej jest. ")


def potwierdz(zmiany: list[tuple[str, Rzecz]], teraz: datetime) -> str:
    """Jedno krótkie zdanie o wszystkim, co zmieniła ta wiadomość modelu."""
    def tresc(r): return re.findall(r"\w+", r.co.lower())
    nowe = [r for nazwa, r in zmiany if nazwa != "odwolaj"]
    zdjete = [r for nazwa, r in zmiany if nazwa == "odwolaj" and all(tresc(r) != tresc(n) for n in nowe)]   # przesunięte: ważna jest nowa pora
    odwolane = [f"Odwołane: {len(zdjete)} rzeczy." if len(zdjete) > 2 else "Odwołane: " + " ".join(r.krotko() for r in zdjete)] if zdjete else []
    return " ".join(odwolane + [r.potwierdzenie(teraz) for r in nowe])


class Lista:
    def __init__(self, plik: Path | None = None, teraz=datetime.now):
        self.plik, self.teraz, self.zamek = plik or pamiec.domyslny().with_name(NAZWA), teraz, threading.RLock()
        self.rzeczy: list[Rzecz] = []
        self.ostatni = 0                  # numery nie wracają: „odwołaj 2” ma zawsze znaczyć to samo
        self.przejete: list[int] = []     # numery ze starego planu; czyta je skrypt, który cofa wgranie
        self.zmiana = threading.Event()
        try:
            d = json.loads(self.plik.read_text(encoding="utf-8"))
            self.rzeczy, self.ostatni, self.przejete = [Rzecz.z_zapisu(r) for r in d["rzeczy"]], int(d["ostatni"]), d.get("przejete", [])
        except FileNotFoundError:
            self._ze_starego_planu()
        except (OSError, ValueError, KeyError, TypeError) as b:
            print(f"  (rzeczy na później: pliku nie da się odczytać, odkładam go na bok: {b!r})")
            try:
                self.plik.rename(self.plik.with_name(f"{NAZWA}.uszkodzony-{time.time_ns()}"))
            except OSError:
                pass

    def _ze_starego_planu(self):
        """Pierwszy start tej wersji. Stary plik zostaje, żeby dało się wrócić."""
        try:
            d = json.loads(self.plik.with_name(STARY_PLAN).read_text(encoding="utf-8"))
            rzeczy = [Rzecz.ze_starego(z, self.teraz()) for z in d["zadania"]]
        except FileNotFoundError:
            return
        except (OSError, ValueError, KeyError, TypeError) as b:
            print(f"  (rzeczy na później: starego planu nie da się odczytać: {b!r})")
            return
        self.rzeczy, self.przejete = rzeczy, [r.numer for r in rzeczy]
        self.ostatni = max([int(d.get("numer") or 0), *self.przejete])
        self._zapisz_zdjete()

    def _zapisz(self):
        self.plik.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        obok = self.plik.with_name(NAZWA + ".nowy")
        with os.fdopen(os.open(obok, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
            json.dump({"ostatni": self.ostatni, "przejete": self.przejete, "rzeczy": [r.do_zapisu() for r in self.rzeczy]}, f, ensure_ascii=False, indent=1)
            f.flush()
            os.fsync(f.fileno())
        os.replace(obok, self.plik)
        self.zmiana.set()

    def _zapisz_zdjete(self):
        """Po zrobieniu albo odwołaniu. Pełny dysk niczego nie zatrzymuje: w pamięci już się zgadza, a następny zapis zabierze i to."""
        try:
            self._zapisz()
        except OSError as b:
            print(f"  (rzeczy na później: zapis się nie udał: {b!r})")

    def dodaj(self, kiedy: str, co: str, zrob: bool = False, prosba: str = "", rodzaj: str = "", nazwa: str = "", z_sieci: bool = False, z_przycisku: bool = False) -> Rzecz:
        with self.zamek:
            p = rozbierz(kiedy, self.teraz())
            self.ostatni += 1
            self.rzeczy.append(r := Rzecz(self.ostatni, " ".join(co.split()), p, p.pierwszy, self.teraz(), zrob, prosba, rodzaj, nazwa, z_sieci=z_sieci, z_przycisku=z_przycisku))
            try:
                self._zapisz()
            except OSError:
                self.rzeczy.remove(r)   # użytkownik usłyszy, że nic z tego nie będzie, więc nie może to potem ruszyć samo
                raise
            return r

    def odwolaj(self, numer: int) -> Rzecz | None:
        with self.zamek:
            r = next((r for r in self.rzeczy if r.numer == numer), None)
            if r is not None:
                self.rzeczy.remove(r)
                self._zapisz_zdjete()
            return r

    def przywroc(self, r: Rzecz) -> bool:
        """Użytkownik cofnął odwołanie. Fałsz: jej pora w tym czasie minęła i drugi raz już nie nadejdzie."""
        with self.zamek:
            if ile_s(self.teraz(), r.termin) <= 0:
                if (n := r.pora.nastepny(self.teraz())) is None:
                    return False
                r.termin = n
            if not self.jest(r):
                r.podana = False
                self.rzeczy.append(r)
                self.rzeczy.sort(key=lambda x: x.numer)
                self._zapisz_zdjete()
            return True

    def jest(self, r: Rzecz) -> bool:
        """Czy nikt jej nie odwołał, gdy czekała na wolny notch."""
        with self.zamek:
            return any(x.numer == r.numer for x in self.rzeczy)

    def nadeszly(self, moze=lambda r: True) -> list[Rzecz]:
        """Co ma się teraz stać. Każdą rzecz podaje raz, a z dysku znika dopiero po zrobione(). moze: czy ta rzecz może teraz ruszyć; jeśli nie, czeka."""
        teraz, wynik = self.teraz(), []
        with self.zamek:
            for r in list(self.rzeczy):
                if r.podana or ile_s(teraz, r.termin) > 0 or time.time() < r.nie_przed or not moze(r):
                    continue
                while (n := r.pora.nastepny(r.termin)) is not None and ile_s(teraz, n) <= 0:   # Mac spał kilka dni: liczy się ostatni raz
                    r.termin = n
                if r.pora.powtarzana and ile_s(r.termin, teraz) > (SPOZNIONE_AGENTA_H if r.rodzaj else SPOZNIONE_H) * 3600:
                    self.zrobione(r)
                    continue
                r.podana, r.czeka, r.powroty = True, 0.0, 0   # powtarzana czeka na swoją kolej za każdym razem od nowa
                wynik.append(r)
        return wynik

    def odloz(self, r: Rzecz, na_ile_s: float = 60.0):
        """Nie miał jej kto zrobić. Zostaje na liście i za chwilę nadejdzie jeszcze raz."""
        with self.zamek:
            r.podana, r.nie_przed = False, time.time() + na_ile_s

    def wynik(self, numer: int, tekst: str, prywatne: bool):
        with self.zamek:
            if (r := next((r for r in self.rzeczy if r.numer == numer), None)) is not None:
                r.wynik, r.wynik_z, r.prywatne = tekst[:1500], self.teraz().isoformat(), prywatne
                self._zapisz_zdjete()

    def zrobione(self, r: Rzecz):
        with self.zamek:
            r = next((x for x in self.rzeczy if x.numer == r.numer), None)
            if r is None:
                return
            r.podana, n = False, r.pora.nastepny(max(r.termin, self.teraz()) if r.pora.jednostka == "min" else r.termin)
            if n is None:
                self.rzeczy.remove(r)
            else:
                r.termin = n
            self._zapisz_zdjete()

    def opis(self) -> str:
        with self.zamek:
            return "\n".join(f"{r.numer}. {r.pora.slowami(self.teraz(), r.termin)}, {r.czyja}: {r.co}" for r in self.rzeczy)

    def dla_modelu(self) -> str:
        """Do instrukcji nowej rozmowy. Daty zamiast „jutro”: rozmowa może trwać do jutra."""
        with self.zamek:
            return OPIS + ("".join(f"\n{r.numer}. {f'{r.pora.rytm()} {r.termin:%-H:%M}' if r.pora.powtarzana else f'{r.termin:%d.%m.%Y %-H:%M}'}, {r.czyja}: {r.co}"
                                   for r in self.rzeczy) or "na razie nic.")

    def za_ile(self) -> float:
        """Ile zegar może spać."""
        with self.zamek:
            najblizej = min((ile_s(self.teraz(), r.termin) for r in self.rzeczy if not r.podana), default=CO_ILE_S)
        return min(CO_ILE_S, max(1.0 if najblizej <= 0 else 0.05, najblizej))
