"""Pamięć Sowy między rozmowami: jeden plik na tym Macu, który da się obejrzeć i skasować.

Drogi to sposoby na zrobienie czegoś, z miejscami na dane ({1}, {2}), nigdy z samymi danymi. Zdania mówią, jakimi słowami użytkownik
o daną drogę prosi. Do tego fakty (ludzie, zwyczaje, poprawki), dziennik poleceń i mapa aplikacji: menu i stałe przyciski.
Haseł, kodów, kluczy, numerów kart i kont nie zapisujemy nigdy, nawet na prośbę (tajemnice.py).

Pamięć to dodatek, więc każde jej pytanie trwa krótko i może się nie udać: kto woła Bazę w trakcie polecenia, musi umieć pracować bez niej.
"""

import hashlib
import json
import os
import re
import secrets
import sqlite3
import sys
import tempfile
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path

from nazwy import norm
from tajemnice import tajne, ukryj

PLIK = Path.home() / "Library/Application Support/Sowa/pamiec.db"
PROBNA, PEWNA, ODSTAWIONA = "probna", "pewna", "odstawiona"
TRWALY, CHWILOWY = "trwaly", "chwilowy"   # fakt na zawsze i fakt o tym, nad czym użytkownik akurat pracuje; pusty rodzaj: zapisany, zanim był ten podział
DNI_DZIENNIKA, DNI_MAPY, DNI_USZKODZONEJ, DNI_SPOSOBOW = 120, 60, 30, 60   # program po aktualizacji może przyjmować to, czego wcześniej nie chciał
KOLEJKA, ZDAN = 400, 2000         # najwięcej zadań czekających na naukę i zapamiętanych zdań; przy 60 godzina pracy bez minuty ciszy gubiła zadania (2026-12-23)
OTWIERANIE_S, CZEKA_MS = 5.0, 300  # przy starcie na zajęty plik czekamy chwilę, a w trakcie pracy prawie wcale

SCHEMAT = """
create table if not exists drogi(numer integer primary key autoincrement, nazwa text, parametry text, kroki text, miejsca text default '[]', odpowiedz text, aplikacja text, strona text,
                                 lagodna int default 0, stan text default 'probna', udane int default 0, pudla int default 0, powstala real, uzyta real, unique(kroki, aplikacja, strona));
create table if not exists zdania(droga int, wzor text, odciski text default '[]', ile int default 1, klucz text default '', primary key(droga, wzor));
create table if not exists fakty(numer integer primary key autoincrement, tekst text, klucz text unique, rodzaj text, powstal real);
create table if not exists dziennik(numer integer primary key autoincrement, kiedy real, polecenie text, odpowiedz text, stan text, akcje text, aplikacja text, strona text);
create virtual table if not exists szukane using fts5(tekst);
create table if not exists mapa(aplikacja text, rodzaj text, tekst text, skrot text, dni int, dzien text, kolejnosc int, primary key(aplikacja, rodzaj, tekst));
create table if not exists nauka(numer integer primary key autoincrement, zadanie text);
create table if not exists stan(klucz text primary key, wartosc text);
create table if not exists sposoby(miejsce text, co text, sposob text, udane int default 0, pudla int default 0, kiedy real, primary key(miejsce, co, sposob));
"""
TABELE = {"stan": (), "drogi": ("parametry", "kroki", "miejsca"), "zdania": ("odciski",), "fakty": (), "dziennik": ("akcje",), "mapa": (), "nauka": ("zadanie",), "sposoby": ()}   # i kolumny z JSON


def to_sowa() -> bool:
    """Czy działa sama Sowa, a nie test, pomiar albo próba, które tylko ładują jej kod."""
    return Path(getattr(sys.modules.get("__main__"), "__file__", None) or "").name == "sowa2.py"


def domyslny() -> Path:
    """Prawdziwą pamięć otwiera tylko sama Sowa. Kto ładuje jej kod skądinąd (test, pomiar, próba), dostaje pustą na boku: 24.12.2026 próby
    dwa razy dopisały do prawdziwej swoje zdania, a działająca Sowa uczyła się z nich fałszywych dróg."""
    if podany := os.environ.get("SOWA_PAMIEC_PLIK"):
        return Path(podany)
    if to_sowa():
        return PLIK
    return Path(tempfile.mkdtemp(prefix="sowa-pamiec-")) / "pamiec.db"


class Uszkodzona(sqlite3.DatabaseError):
    pass


def _zepsuta(b: Exception) -> bool:
    """Czy to plik jest zły, a nie zajęty, za duży albo bez miejsca na dysku: tamto minie samo."""
    return isinstance(b, Uszkodzona) or getattr(b, "sqlite_errorcode", 0) & 0xFF in (sqlite3.SQLITE_CORRUPT, sqlite3.SQLITE_NOTADB)


def _json(tekst) -> bool:
    try:
        return json.loads(tekst) is not None
    except (TypeError, ValueError):
        return False


# ---- zdania i miejsca na dane ----
MIEJSCE = re.compile(r"\{(\d+)\}")


def wzor_zdania(zdanie: str, wartosci: list[str]) -> tuple[str, bool]:
    """Zdanie z miejscami na wartości („wyszukaj {1} na youtube”). Fałsz: któraś wartość nie padła w nim słowo w słowo, więc wzoru nie ma."""
    n = f" {norm(zdanie)} "
    for i, w in enumerate(wartosci, 1):
        szukana = f" {norm(w)} "
        if not szukana.strip() or n.count(szukana) != 1:
            return norm(zdanie), False
        n = n.replace(szukana, f" {{{i}}} ")
    return n.strip(), True


# Słowa, które same o nic nie proszą: zgoda, ponaglenie, grzeczność. „Tak, poproszę” znaczy coś tylko jako odpowiedź na pytanie.
WYPELNIACZE = set("tak nie no ok okej okay dobra dobrze dawaj dalej prosze poprosze jeszcze raz zrob to teraz jasne pewnie mozesz moglabys sowa sowo owlhands hej mi mnie sobie ten ta te tym tego a i w we na z ze do o "
                  "po dla od go ja je dzieki dziekuje super swietnie juz chce chcialbym chcialabym bym by sie potem wlasnie moze tu tam ej ale oraz albo lub".split())


def wlasne_slowa(wzor: str) -> list[str]:
    """Słowa wzoru, które mówią, o co chodzi: bez miejsc na dane i bez wypełniaczy."""
    return [s for s in wzor.split() if not MIEJSCE.fullmatch(s) and s not in WYPELNIACZE and any(z.isalpha() for z in s)]


# Słowa, które na brzegu zdania o nic nie proszą, i takie, które nic nie znaczą nigdzie. „Nie” celowo poza listą: zmienia sens.
NA_BRZEGU = set("no i a to tak ale dobra dobrze okej ok okay super spoko jasne wez teraz sluchaj sowa sowo owlhands hej moze po prostu mnie sobie juz".split())
NIGDZIE = set("mi prosze poprosze yyy yy eee ee hmm mhm uh sie".split())
WSKAZUJE = set("ten ta te to tego tej tym tych tu tutaj tam".split())   # „zamknij tę kartę”; czy wolno je pominąć, zależy od kroków drogi (odruch.py)
OTWORZ = {"otworz", "odpal", "uruchom", "daj"}


def klucz(zdanie: str) -> str:
    """To samo polecenie mimo wypełniaczy, powtórzeń, „zamknijmy” zamiast „zamknij” i końcówki biernika. „No, otwórzmy nową kartę” i „nowa karta”
    mają jeden klucz, „pokaż zdjęcie” i „pokaż zdjęcia” dwa różne. Potrzebuje zdania tak, jak padło: po norm „ę” i „e” wyglądają tak samo."""
    s = [(n, m[0].strip(".,!?;:„”\"'").casefold()) for m in re.finditer(r"\S+", zdanie) for n in norm(m[0]).split() if any(z.isalnum() for z in n)]
    s = [x for x in s if x[0] not in NIGDZIE]
    while s and s[0][0] in NA_BRZEGU:
        s = s[1:]
    while s and s[-1][0] in NA_BRZEGU:
        s = s[:-1]
    w = []
    for i, (n, jak) in enumerate(x for x in s if x[0] not in WSKAZUJE):
        if i == 0 and len(n) >= 6 and n.endswith("my") and n[-3] in "cjznl":
            n = n[:-2]   # wróćmy, zamknijmy
        if i == 0 and n in OTWORZ:
            n = "otworz"
        if len(n) >= 4 and jak[-1:] in ("a", "ą", "ę"):
            n = n[:-1]
        if n not in w[-1:]:
            w.append(n)
    if w and w[0] == "now" and len(w) > 1:   # „nowa karta” to „otwórz nową kartę” bez czasownika
        w.insert(0, "otworz")
    return " ".join(w)


@dataclass
class Droga:
    numer: int
    nazwa: str
    parametry: list[str]
    kroki: list[str]
    odpowiedz: str
    aplikacja: str
    strona: str
    stan: str
    udane: int
    pudla: int                 # z rzędu
    lagodna: bool = False      # wolno ją przejść bez pytania modelu (odruch.py)
    miejsca: list = field(default_factory=list)   # aplikacja i strona, w której padł każdy krok


@dataclass
class Zdanie:
    droga: int
    wzor: str
    odciski: frozenset         # pełne zdania, które już tu doprowadziły; same odciski, bez treści
    klucz: str = ""            # po nim poznajemy to samo polecenie powiedziane trochę inaczej; pusty, gdy wzór ma miejsca na dane


@dataclass
class Fakt:
    numer: int
    tekst: str
    rodzaj: str
    powstal: float = 0


@dataclass
class Wpis:
    numer: int
    kiedy: float
    polecenie: str
    odpowiedz: str
    stan: str
    akcje: list[str]
    aplikacja: str
    strona: str


# ---- kiedy ----
_EK = "(?:ek|ku|kowi|kiem|ki|kow|kom|kami|kach)"   # „piąta” to godzina, a „środek” miejsce
DNI = tuple(map(re.compile, ("poniedzial" + _EK, "wtor" + _EK, "srod(?:a|e|y|zie|ami|ach)", "czwart" + _EK, "piat" + _EK, "sobo(?:ta|te|ty|cie|tami|tach)", "niedziel(?:a|e|i|ami|ach)")))
PUSTE = set("co kiedy jak gdzie czy w we na o z ze do i a to ten ta te tamten byl byla bylo robilam robilas robilismy mowilem mowilam prosilem prosilam kazalem kazalam "
            "zadanie zadania polecenie polecenia mi mnie sie bylo dla po od przy".split())


def _rdzenie(slowa) -> list[str]:
    """Słowa do szukania mimo odmiany, bez tych, które nic nie znaczą."""
    return [x[:-2] if len(x) >= 6 else x[:-1] if len(x) >= 4 else x for x in slowa if x not in PUSTE and len(x) >= 2]


def _slowa(tekst: str) -> list[str]:
    return [x.strip(".:+-@%") for x in norm(tekst).split()]


def _kiedy(slowa: list[str], teraz: float) -> tuple[float, float, list[str]] | None:
    """Zakres czasu, o którym mowa, i pozostałe słowa."""
    t = time.localtime(teraz)
    polnoc = time.mktime((t.tm_year, t.tm_mon, t.tm_mday, 0, 0, 0, 0, 0, -1))
    for i, s in enumerate(slowa):
        reszta = slowa[:i] + slowa[i + 1:]
        if s in ("dzis", "dzisiaj"):
            return polnoc, teraz + 1, reszta
        if s in ("wczoraj", "przedwczoraj"):
            ile = 1 if s == "wczoraj" else 2
            return polnoc - ile * 86400, polnoc - (ile - 1) * 86400, reszta
        if s.startswith("tydzien") or s.startswith("tygodn"):
            return teraz - 14 * 86400, teraz + 1, [x for x in reszta if x not in ("temu", "zeszlym", "ostatnim", "tym")]
        dzien = next((k for k, d in enumerate(DNI) if d.fullmatch(s)), None)
        if dzien is not None:
            od = polnoc - ((t.tm_wday - dzien - 1) % 7 + 1) * 86400
            return od, od + 86400, reszta
    return None


class Baza:
    def __init__(self, plik: Path | str = ""):
        self.plik, self.zamek = Path(plik or domyslny()), threading.RLock()
        self.plik.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        koniec = time.time() + OTWIERANIE_S
        while True:
            try:
                self.db = self._otworz()
                break
            except sqlite3.DatabaseError as b:
                if _zepsuta(b):
                    self._zacznij_od_nowa(b)
                    break
                if time.time() > koniec:
                    raise
                time.sleep(.05)
        self.sol = self.stan("sol").encode()
        self._dopisz_klucze()

    def _otworz(self):
        self.plik.touch(mode=0o600)
        os.chmod(self.plik, 0o600)
        db = sqlite3.connect(self.plik, check_same_thread=False, isolation_level=None, timeout=min(1.0, OTWIERANIE_S))
        try:
            db.executescript("pragma journal_mode=wal; pragma synchronous=normal; pragma secure_delete=on;" + SCHEMAT)
            if "klucz" not in {k[1] for k in db.execute("pragma table_info(zdania)")}:   # plik sprzed 24.12.2026
                db.execute("alter table zdania add column klucz text default ''")
            if (wynik := db.execute("pragma quick_check(1)").fetchone()[0]) != "ok":
                raise Uszkodzona(wynik)
            db.execute("insert into szukane(szukane, rank) values('secure-delete', 1)")   # skasowane słowa mają zniknąć także z indeksu
            db.execute("insert or ignore into stan values('sol', ?)", (secrets.token_hex(16),))
            db.execute(f"pragma busy_timeout={CZEKA_MS}")
        except BaseException:
            db.close()
            raise
        return db

    def _dopisz_klucze(self):
        """Zdania sprzed 24.12.2026 nie mają klucza, a sam wzór zgubił ogonki. Pełne zdanie bierzemy z dziennika; czego tam nie ma, zostaje przy wzorze co do słowa."""
        bez = self._pytaj("select droga, wzor from zdania where klucz = '' and instr(wzor, '{') = 0")
        if not bez:
            return
        pelne = {norm(p): p for p, in self._pytaj("select polecenie from dziennik order by kiedy")}
        try:
            with self.razem():
                for droga, wzor in bez:
                    if wzor in pelne:
                        self._pytaj("update zdania set klucz = ? where droga = ? and wzor = ?", klucz(pelne[wzor]), droga, wzor)
        except sqlite3.OperationalError:   # plik zajęty: następnym razem
            pass

    def _zacznij_od_nowa(self, powod: Exception):
        """Uszkodzony plik idzie na bok, a do nowego przechodzi z niego wszystko, co da się odczytać."""
        obok = self.plik.with_name(f"{self.plik.name}.uszkodzona-{time.time_ns()}")
        for koncowka in ("", "-wal", "-shm"):
            stary = self.plik.with_name(self.plik.name + koncowka)
            if stary.exists():
                stary.rename(obok.with_name(obok.name + koncowka))
        self.db = self._otworz()
        print(f"  (pamięć: plik był uszkodzony, {powod}; uratowane wiersze: {self._uratuj(obok)}, stary leży obok jako {obok.name})")

    def _uratuj(self, stara: Path) -> int:
        ile, zla = 0, sqlite3.connect(stara, isolation_level=None)
        with self.razem():
            for tabela, jsony in TABELE.items():
                kolumny = [k[1] for k in self._pytaj(f"pragma table_info({tabela})")]
                for kierunek in ("asc", "desc"):   # za złą stronę da się zajrzeć od drugiego końca
                    try:
                        sa = {k[1] for k in zla.execute(f"pragma table_info({tabela})")}   # starszy plik mógł mieć ich mniej
                        kolumny = [k for k in kolumny if k in sa]
                        for w in zla.execute(f"select {', '.join(kolumny)} from {tabela} order by rowid {kierunek}"):
                            if all(_json(w[kolumny.index(k)]) for k in jsony):
                                self._pytaj(f"insert or replace into {tabela}({', '.join(kolumny)}) values({', '.join('?' * len(kolumny))})", *w)
                    except (sqlite3.Error, UnicodeDecodeError):
                        continue
                ile += self._pytaj(f"select count(*) from {tabela}")[0][0]
            for w in self.dziennik(10**6):
                self._do_szukania(w.numer, w.polecenie, w.odpowiedz, w.akcje, w.aplikacja, w.strona)
        zla.close()
        return ile

    def _pytaj(self, sql: str, *dane) -> list[tuple]:
        with self.zamek:
            return self.db.execute(sql, dane).fetchall()

    def _dodaj(self, sql: str, *dane) -> int:
        with self.zamek:
            return self.db.execute(sql, dane).lastrowid

    @contextmanager
    def razem(self):
        """Wszystko albo nic. Gdy plik jest zajęty, wyjątek przychodzi, zanim cokolwiek się zapisze, więc całość można powtórzyć."""
        with self.zamek:
            if self.db.in_transaction:
                yield
                return
            self.db.execute("begin immediate")
            try:
                yield
                self.db.execute("commit")
            except BaseException:
                self.db.execute("rollback")
                raise

    def zamknij(self):
        with self.zamek:
            self.db.close()

    def odcisk(self, tekst: str) -> str:
        """Znak, po którym poznamy ten sam tekst, choć samego tekstu nie da się z niego odczytać."""
        return "#" + hashlib.blake2b(norm(tekst).encode(), digest_size=10, key=self.sol).hexdigest()

    # ---- drogi ----
    KOLUMNY = "numer, nazwa, parametry, kroki, odpowiedz, aplikacja, strona, stan, udane, pudla, lagodna, miejsca"

    def dodaj_droge(self, nazwa: str, parametry: list[str], kroki: list[str], odpowiedz: str, aplikacja: str, strona: str, miejsca: list | None = None, lagodna: bool = False) -> int:
        """Te same kroki w innej aplikacji albo na innej stronie to inna droga."""
        k = json.dumps(kroki, ensure_ascii=False)
        with self.razem():
            stara = self._pytaj("select numer, stan from drogi where kroki = ? and aplikacja = ? and strona = ?", k, aplikacja, strona)
            if not stara:
                return self._dodaj("insert into drogi(nazwa, parametry, kroki, miejsca, odpowiedz, aplikacja, strona, lagodna, powstala, uzyta) values(?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", nazwa,
                                   json.dumps(parametry, ensure_ascii=False), k, json.dumps(miejsca or [], ensure_ascii=False), odpowiedz, aplikacja, strona, bool(lagodna), time.time(), time.time())
            numer, stan = stara[0]
            if not lagodna:
                self._pytaj("update drogi set lagodna = 0 where numer = ?", numer)
            if stan == ODSTAWIONA:   # znowu tak wyszło: dostaje drugą szansę
                self._pytaj("update drogi set stan = ?, pudla = 0 where numer = ?", PROBNA, numer)
            return numer

    @staticmethod
    def _droga(w: tuple) -> Droga:
        return Droga(w[0], w[1], json.loads(w[2]), json.loads(w[3]), *w[4:10], bool(w[10]), json.loads(w[11]))

    def droga(self, numer: int) -> Droga | None:
        w = self._pytaj(f"select {self.KOLUMNY} from drogi where numer = ?", numer)
        return self._droga(w[0]) if w else None

    def drogi(self, ile: int = 1000) -> list[Droga]:
        """Drogi do zaproponowania, w stałej kolejności. Gdy jest ich za dużo, zostają sprawdzone i ostatnio używane."""
        w = self._pytaj(f"select {self.KOLUMNY} from (select * from drogi where stan != ? order by stan = ? desc, uzyta desc limit ?) order by numer", ODSTAWIONA, PEWNA, ile)
        return [self._droga(x) for x in w]

    def wynik_drogi(self, numer: int, udane: bool):
        if udane:
            self._pytaj("update drogi set stan = ?, udane = udane + 1, pudla = 0, uzyta = ? where numer = ?", PEWNA, time.time(), numer)
        else:
            self._pytaj("update drogi set pudla = pudla + 1, stan = case when pudla >= 1 then ? else stan end where numer = ?", ODSTAWIONA, numer)

    def usun_droge(self, numer: int) -> bool:
        with self.razem():
            self._pytaj("delete from zdania where droga = ?", numer)
            return bool(self.db.execute("delete from drogi where numer = ?", (numer,)).rowcount)

    def zdanie(self, droga: int, zdanie: str, wartosci: list[str]) -> bool:
        """Tymi słowami użytkownik poprosił o tę drogę. Zostaje wzór, i to tylko wtedy, gdy każda wartość padła w zdaniu dosłownie, a poza nimi
        są w nim słowa, które o coś proszą. „Otwórz go” i „tak, poproszę” za drugim razem mogą znaczyć co innego."""
        wzor, doslowne = wzor_zdania(zdanie, wartosci)
        if not doslowne or not wlasne_slowa(wzor) or tajne(zdanie) or any(map(tajne, wartosci)):
            return False
        with self.razem():
            stare = self._pytaj("select odciski from zdania where droga = ? and wzor = ?", droga, wzor)
            odcisk = self.odcisk(zdanie)
            odciski = [*(o for o in (json.loads(stare[0][0]) if stare else []) if o != odcisk), odcisk][-30:]
            self._pytaj("insert into zdania(droga, wzor, odciski, klucz) values(?, ?, ?, ?) on conflict do update set ile = ile + 1, odciski = excluded.odciski, klucz = excluded.klucz",
                        droga, wzor, json.dumps(odciski), "" if wartosci else klucz(zdanie))
        return True

    def zapomnij_zdanie(self, droga: int, wzor: str, klucz: str = ""):
        """Te słowa okazały się znaczyć coś innego. klucz: także to samo zdanie powiedziane trochę inaczej, bo po nim odruch rozpoznałby je znowu."""
        self._pytaj("delete from zdania where droga = ? and (wzor = ? or ? != '' and klucz = ?)", droga, wzor, klucz, klucz)

    def zdania(self) -> list[Zdanie]:
        w = self._pytaj("select droga, wzor, odciski, klucz from zdania z join drogi d on d.numer = z.droga where d.stan != ? order by z.rowid", ODSTAWIONA)
        return [Zdanie(d, wz, frozenset(json.loads(o)), k) for d, wz, o, k in w]

    # ---- fakty ----
    def dodaj_fakt(self, tekst: str, rodzaj: str = "") -> int | None:
        """Fakt powtórzony zostaje jeden: chwilowy jest od tego znowu świeży, a trwałego nic nie osłabia."""
        tekst = " ".join(tekst.split())
        if not tekst or tajne(tekst):
            return None
        with self.zamek:
            stary = self._pytaj("select numer, rodzaj from fakty where klucz = ?", norm(tekst))
            if not stary:
                return self._dodaj("insert into fakty(tekst, klucz, rodzaj, powstal) values(?, ?, ?, ?)", tekst, norm(tekst), rodzaj, time.time())
            numer, byl = stary[0]
            if rodzaj and byl != TRWALY:
                self._pytaj("update fakty set rodzaj = ?, powstal = ? where numer = ?", rodzaj, time.time(), numer)
            return numer

    def fakty(self) -> list[Fakt]:
        return [Fakt(*w) for w in self._pytaj("select numer, tekst, coalesce(rodzaj, ''), powstal from fakty order by numer")]

    def podziel_fakty(self, chwilowe: dict[int, bool]):
        with self.razem():
            for numer, na_teraz in chwilowe.items():
                self._pytaj("update fakty set rodzaj = ? where numer = ? and coalesce(rodzaj, '') = ''", CHWILOWY if na_teraz else TRWALY, numer)

    def fakty_o(self, slowa: str, pomin: set[int], ile: int = 5) -> list[Fakt]:
        """Fakty, o których mowa w tych słowach. Słowo, które stoi w wielu faktach („Claude”), niczego nie wskazuje."""
        fakty, punkty = self.fakty(), {}
        w_faktach = [_slowa(f.tekst) for f in fakty]
        for r in {r for r in _rdzenie(s for s in _slowa(slowa) if s not in WYPELNIACZE) if len(r) >= 3}:
            maja = [i for i, w in enumerate(w_faktach) if any(x.startswith(r) for x in w)]
            if len(maja) <= ile:
                for i in maja:
                    punkty[i] = punkty.get(i, 0) + 1 / len(maja)
        trafione = sorted((i for i in punkty if fakty[i].numer not in pomin), key=lambda i: (-punkty[i], -i))[:ile]
        return [fakty[i] for i in sorted(trafione)]

    def usun_fakt(self, numer: int) -> bool:
        """Razem z wpisami dziennika, które mówią to samo: po „zapomnij” nie ma tego nigdzie w pliku."""
        with self.razem():
            w = self._pytaj("select tekst from fakty where numer = ?", numer)
            if not w:
                return False
            self._pytaj("delete from fakty where numer = ?", numer)
            rdzenie = _rdzenie(_slowa(w[0][0]))
            pytania = [f'"{norm(w[0][0])}"', *([" AND ".join(f'"{r}"*' for r in rdzenie)] if len(rdzenie) >= 2 else [])]
            for nr in {n for p in pytania for n, in self._pytaj("select rowid from szukane where szukane match ?", p)}:
                self._pytaj("delete from szukane where rowid = ?", nr)
                self._pytaj("delete from dziennik where numer = ?", nr)
            for nr, tekst in self._pytaj("select rowid, co || ' ' || sposob from sposoby"):
                if rdzenie and all(any(s.startswith(r) for s in norm(tekst).split()) for r in rdzenie):
                    self._pytaj("delete from sposoby where rowid = ?", nr)
        self._pytaj("pragma wal_checkpoint(truncate)")
        return True

    # ---- dziennik ----
    def _do_szukania(self, nr: int, polecenie: str, odpowiedz: str, akcje: list[str], aplikacja: str, strona: str):
        self._pytaj("insert into szukane(rowid, tekst) values(?, ?)", nr, norm(" ".join([polecenie, odpowiedz, *akcje, aplikacja, strona])))

    def dopisz_dziennik(self, polecenie: str, odpowiedz: str, stan: str, akcje: list[str], aplikacja: str, strona: str, kiedy: float | None = None) -> int:
        polecenie, odpowiedz, akcje = ukryj(polecenie), ukryj(odpowiedz), [ukryj(a)[:200] for a in akcje[:40]]
        with self.razem():
            nr = self._dodaj("insert into dziennik(kiedy, polecenie, odpowiedz, stan, akcje, aplikacja, strona) values(?, ?, ?, ?, ?, ?, ?)",
                             kiedy or time.time(), polecenie, odpowiedz, stan, json.dumps(akcje, ensure_ascii=False), aplikacja, strona)
            self._do_szukania(nr, polecenie, odpowiedz, akcje, aplikacja, strona)
            return nr

    def zna_serwis(self, serwis: str) -> bool:
        """Czy Owlhands bywała już w tym serwisie: otwierała w nim podstronę albo stał na wierzchu przy co najmniej dwóch poleceniach. Raz to za mało, bo na samą stronę
        główną wchodzi bez pytania, a wtedy wystarczyłoby namówić ją najpierw na nią."""
        if self._pytaj("select count(*) from dziennik where strona in (?, ?)", serwis, f"www.{serwis}")[0][0] >= 2:
            return True
        podstrona = re.compile(rf"Otwieram https?://(?:www\.)?{re.escape(serwis)}/.")
        return any(podstrona.match(a) for (akcje,) in self._pytaj("select akcje from dziennik where instr(akcje, ?) > 0", f"{serwis}/") for a in json.loads(akcje))

    WPIS = "select d.numer, kiedy, polecenie, odpowiedz, stan, akcje, aplikacja, strona from dziennik d"

    @staticmethod
    def _wpis(w: tuple) -> Wpis:
        return Wpis(*w[:5], json.loads(w[5]), *w[6:])

    def dziennik(self, ile: int = 20, od: float = 0) -> list[Wpis]:
        """Ostatnie wpisy, od najstarszego."""
        return [self._wpis(w) for w in self._pytaj(f"{self.WPIS} where kiedy >= ? order by kiedy desc limit ?", od, ile)][::-1]

    def szukaj(self, slowa: str, teraz: float | None = None, ile: int = 8) -> list[Wpis]:
        """Wpisy o tym, co mówią te słowa: odmiana nie przeszkadza, a „wczoraj” czy „we wtorek” to dzień, nie słowo do znalezienia."""
        s = _slowa(slowa)
        czas = _kiedy(s, teraz or time.time())
        od, do, s = czas if czas else (0, 1e12, s)
        rdzenie = _rdzenie(s)
        if not rdzenie:
            w = self._pytaj(f"{self.WPIS} where kiedy between ? and ? order by kiedy desc limit ?", od, do, ile) if czas else []
        else:
            for lacznik in (" AND ", " OR "):
                pytanie = lacznik.join('"' + r.replace('"', "") + '"*' for r in rdzenie)
                w = self._pytaj(f"{self.WPIS} join szukane s on s.rowid = d.numer where szukane match ? and kiedy between ? and ? order by "
                                f"{'kiedy desc' if lacznik == ' AND ' else 'rank'} limit ?", pytanie, od, do, ile)
                if w or len(rdzenie) < 3:   # przy dwóch słowach jedno trafione to za mało
                    break
        return [self._wpis(x) for x in w][::-1]

    def sprzataj(self, dni: float = DNI_DZIENNIKA, teraz: float | None = None):
        teraz = teraz or time.time()
        granica, dzien = teraz - dni * 86400, time.strftime("%Y-%m-%d", time.localtime(teraz - DNI_MAPY * 86400))
        with self.razem():
            self._pytaj("delete from szukane where rowid in (select numer from dziennik where kiedy < ?)", granica)
            self._pytaj("delete from dziennik where kiedy < ?", granica)
            self._pytaj("delete from fakty where rodzaj = ? and powstal < ?", CHWILOWY, granica)
            self._pytaj("delete from mapa where dzien < ?", dzien)
            self._pytaj("delete from stan where klucz like 'menu %' and wartosc < ?", dzien)
            self._pytaj("delete from sposoby where kiedy < ?", teraz - DNI_SPOSOBOW * 86400)
            self._pytaj("delete from zdania where rowid not in (select rowid from zdania order by rowid desc limit ?)", ZDAN)
        for p in self.plik.parent.glob(f"{self.plik.name}.uszkodzona-*"):
            if teraz - p.stat().st_mtime > DNI_USZKODZONEJ * 86400:
                p.unlink()

    # ---- co gdzie działa (sposoby.py) ----
    def _miejsce(self, miejsce: str) -> str:
        """Program zapisujemy nazwą, a stronę samym odciskiem: lista stron, na których coś nie szło, to też historia przeglądania."""
        program, kreska, strona = miejsce.partition("|")
        return program + (kreska and "|" + self.odcisk(strona))

    def sposob(self, miejsce: str, co: str, sposob: str, wyszlo: bool):
        self._pytaj("insert into sposoby values(?, ?, ?, ?, ?, ?) on conflict(miejsce, co, sposob) do update set udane = udane + excluded.udane, "
                    "pudla = case when excluded.udane then 0 else pudla + 1 end, kiedy = excluded.kiedy", self._miejsce(miejsce), co, sposob, int(wyszlo), int(not wyszlo), time.time())

    def sposoby(self, miejsce: str) -> list[tuple[str, str, int, int]]:
        return self._pytaj("select co, sposob, udane, pudla from sposoby where miejsce = ?", self._miejsce(miejsce))

    def wszystkie_sposoby(self) -> list[tuple[str, str, str]]:
        return self._pytaj("select miejsce, co, sposob from sposoby where udane order by miejsce, co")

    # ---- mapa aplikacji ----
    def zapisz_menu(self, aplikacja: str, pozycje: list[tuple[str, str]], dzien: str = ""):
        with self.razem():
            self._pytaj("delete from mapa where aplikacja = ? and rodzaj = 'menu'", aplikacja)
            self.db.executemany("insert or ignore into mapa(aplikacja, rodzaj, tekst, skrot, dzien, kolejnosc) values(?, 'menu', ?, ?, ?, ?)",
                                [(aplikacja, t, s, dzien or time.strftime("%Y-%m-%d"), i) for i, (t, s) in enumerate(pozycje)])

    def menu(self, aplikacja: str) -> list[tuple[str, str]]:
        return self._pytaj("select tekst, skrot from mapa where aplikacja = ? and rodzaj = 'menu' order by kolejnosc", aplikacja)

    def wszystkie_menu(self) -> list[tuple[str, str]]:
        """(program, pozycja) ze wszystkich znanych menu."""
        return self._pytaj("select aplikacja, tekst from mapa where rodzaj = 'menu'")

    def _klucz(self, aplikacja: str, dzien: str) -> str:
        """Adres strony zapisujemy dopiero, gdy jest używana drugi dzień. Lista wszystkich odwiedzonych to już nie mapa, tylko historia."""
        if self._pytaj("select 1 from mapa where aplikacja = ? limit 1", aplikacja):
            return aplikacja
        odcisk = self.odcisk(aplikacja)
        if not self._pytaj("select 1 from mapa where aplikacja = ? and dzien != ? limit 1", odcisk, dzien):
            return odcisk
        self._pytaj("update mapa set aplikacja = ? where aplikacja = ?", aplikacja, odcisk)
        return aplikacja

    def zapisz_nazwy(self, aplikacja: str, nazwy: list[str], dzien: str = "", jawna: bool = True):
        """Nazwy widziane dziś w tej aplikacji. Stały przycisk poznajemy po tym, że był tu w różne dni. Z tego, co widać pierwszy raz,
        zostaje sam odcisk: wśród przycisków bywają cudze nazwiska i tytuły wiadomości. jawna: czy sama nazwa aplikacji nic nie zdradza."""
        dzien = dzien or time.strftime("%Y-%m-%d")
        with self.razem():
            klucz = aplikacja if jawna else self._klucz(aplikacja, dzien)
            znane = dict(self._pytaj("select tekst, dzien from mapa where aplikacja = ? and rodzaj = 'nazwa'", klucz))
            for n in dict.fromkeys(nazwy):
                odcisk = self.odcisk(n)
                stara = n if n in znane else odcisk if odcisk in znane else None
                if tajne(n) or stara and znane[stara] == dzien:
                    continue
                if stara:
                    self._pytaj("update mapa set tekst = ?, dni = dni + 1, dzien = ? where aplikacja = ? and rodzaj = 'nazwa' and tekst = ?", n, dzien, klucz, stara)
                else:
                    self._pytaj("insert or ignore into mapa(aplikacja, rodzaj, tekst, dni, dzien) values(?, 'nazwa', ?, 1, ?)", klucz, odcisk, dzien)

    def mapy(self) -> list[str]:
        """Aplikacje i strony, które mają mapę."""
        return [a for a, in self._pytaj("select distinct aplikacja from mapa where aplikacja not like '#%' order by aplikacja")]

    def nazwy(self, aplikacja: str) -> list[str]:
        return [n for n, in self._pytaj("select tekst from mapa where aplikacja = ? and rodzaj = 'nazwa' and dni >= 2 order by dni desc, rowid", aplikacja)]

    def zapomnij_mape(self):
        with self.razem():
            self._pytaj("delete from mapa")
            self._pytaj("delete from sposoby")
            self._pytaj("delete from stan where klucz like 'menu %'")
        self._pytaj("pragma wal_checkpoint(truncate)")

    # ---- nauka i stan ----
    def do_nauki(self, zadanie: dict):
        if any(map(tajne, _napisy(zadanie))):   # w cudzysłowach JSON kod przestałby wyglądać na kod
            return
        with self.razem():
            nr = self._dodaj("insert into nauka(zadanie) values(?)", json.dumps(zadanie, ensure_ascii=False))
            self._pytaj("delete from nauka where numer <= ?", nr - KOLEJKA)

    def kolejka_nauki(self, ile: int = 50) -> list[tuple[int, dict]]:
        return [(n, json.loads(t)) for n, t in self._pytaj("select numer, zadanie from nauka order by numer limit ?", ile)]

    def nauczone(self, numery: list[int]):
        with self.razem():
            self.db.executemany("delete from nauka where numer = ?", [(n,) for n in numery])

    def ustaw(self, klucz: str, wartosc: str):
        self._pytaj("insert into stan values(?, ?) on conflict do update set wartosc = excluded.wartosc", klucz, wartosc)

    def stan(self, klucz: str) -> str:
        w = self._pytaj("select wartosc from stan where klucz = ?", klucz)
        return w[0][0] if w else ""


def _napisy(x) -> list[str]:
    if isinstance(x, str):
        return [x]
    if isinstance(x, dict):
        x = list(x.values())
    return [n for y in x for n in _napisy(y)] if isinstance(x, (list, tuple)) else []
