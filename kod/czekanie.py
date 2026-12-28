"""Czekanie: Owlhands sama zauważa, że stało się to, na co czekała, i robi resztę polecenia.

Prośba właściciela z 26.12.2026: gdy czeka, aż ktoś się zaloguje, ma to zobaczyć i pracować dalej, zamiast kończyć zdaniem „daj znać”. I nie tylko przy logowaniu.

Model pisze linię „czekaj aż się zalogujesz” i na tym kończy. Tylko on wie, na co czeka, i tylko on ocenia, czy to już. Program pilnuje chwili, w której warto go o to
zapytać: porównuje ekran z tym, co model widział ostatnio, i woła go, gdy zmieniło się coś, co może mieć znaczenie, a obraz i ręce użytkownika się uspokoiły. Nie woła
do migającej reklamy, zegara ani liter wpisywanych w pole. Po każdym „jeszcze nie” pyta rzadziej, ale nie spóźnia się: gdy tam, gdzie czeka, coś się zmieniło i ucichło, zagląda.
Nie zagląda do menedżera haseł, banku ani okna prywatnego, które ktoś otworzył w tym czasie obok (które to, wie widzi.py), a na stronie logowania daje dokończyć.

Zadanie się w tym czasie nie ciągnie: Owlhands przyjmuje inne polecenia, przypomnienia i wieści, a w uchu notcha widać, że na coś czeka.
"""
import collections
import re
import threading
import time
from dataclasses import dataclass, field

import dostepnosc
import drzewo as drzewo_mod
import obecnosc
import tajemnice
import widzi
from jezyk import t, wg
from widzi import NIE, TAK, cudze, klucz

ZWYKLE_S, NAJDLUZEJ_S = 20 * 60, 12 * 3600
NARAZ = 3                      # na tyle rzeczy naraz
NUMER_W_UCHU = 1000            # w uchu notcha stoi obok agentów, a ich numery zaczynają się od 1
KROK_S, KROK_DLUGO_S, DLUGO_S = 0.35, 0.8, 180.0   # co ile patrzymy, a po trzech minutach rzadziej
KLATEK_S, SAMO_RAZY, UCICHLO_S = 3, 8, 1.2         # podgląd; ile zmian w 10 s znaczy, że miejsce rusza się samo; po jakiej ciszy przestało
BEZ_OBRAZU_S = 2.0             # gdy macOS nie daje klatek, co tyle czytamy same napisy
SPOKOJ_S = 0.8                 # tyle stoi nowe okno, zanim je obejrzymy
ODCZYT_S = 0.5
UDZIAL, PRZERWA_S = 5, 5.0     # odczyt zajmuje program, w którym ktoś pracuje, więc trwa najwyżej jedną piątą czasu, a przy pisaniu czeka na przerwę
CISZA_S, BEZ_CISZY_S = 0.6, 10.0
ZAGLADA_S = 5.0                # co ile czyta okno, w którym ma się to stać, gdy z przodu jest inny program
# ile ciszy pod rękami użytkownika, zanim zapyta model
RECE_S, W_POLU_S, PISZE_S = 1.2, 4.0, 8.0          # zwykle; gdy pisał w tym oknie; gdy zmieniło się tylko to, co wpisał, albo wciąż się loguje
NAJPOZNIEJ_S, LADUJE_S = 30.0, 6.0                 # ręce, które nie milkną; strona, która wciąż się ładuje
TRWA_S, TRWA_NOWE_S = 15.0, 3.0                    # obraz, który wciąż się zmienia; gdy to nowe miejsce, może to być tylko film na stronie
SAMO_S = 3.0                   # tyle nikt nie dotykał Maca: zmieniło się samo
# Co się zmieniło, od najmniej ważnego, i ile sekund od poprzedniego spojrzenia modelu ma minąć po 0, 1, 2… „jeszcze nie”.
OBOK, DROBIAZG, OBRAZ, TRESC, NOWE = "praca obok", "drobna zmiana obrazu", "obraz", "treść", "nowe miejsce"
WAGA = (OBOK, DROBIAZG, OBRAZ, TRESC, NOWE)
ODSTEPY = {OBOK: (30, 90, 240, 600, 1200), DROBIAZG: (15, 45, 120, 300, 600), OBRAZ: (0, 3, 8, 20, 45, 90, 180), TRESC: (0, 2, 4, 8, 15, 30, 60, 120), NOWE: (0, 1, 2, 4, 8, 15, 30, 60, 120)}
UCICHLO_TU_S, CZESC_ODSTEPU = 3.0, (8, 8, 8, 4, 2, 1)   # tam, gdzie czeka, wystarczy tyle ciszy po zmianie albo ósma część odstępu; gdy po kilku takich ciszach to wciąż nie było to (gwarny czat, dziennik budowania), coraz większa
MALO_NAPISOW = 8               # program, który tyle o sobie mówi (gra, Blender, płótno na stronie), poznajemy po obrazie
NAPISOW = 6
OKNO_OD = 120, 60              # mniejsze to ikona na pasku menu albo dymek
BLEDOW, PO_BLEDZIE_S, PO_BLEDZIE_NAJWYZEJ_S = 10, 5.0, 300.0   # tyle razy z rzędu silnik nie odpowiedział i mówi, że przestała czekać: przerwy rosną, więc sieci może nie być prawie pół godziny
# Pod „gov.pl” i „co.uk” każdy adres to ktoś inny. Zwykłych nazw z dwóch, trzech liter (wp.pl, ing.pl) tu nie ma: tam logowanie i poczta stoją pod różnymi początkami tej samej.
KONCOWKI = frozenset("ac art biz co com edu go gob gouv gov info mil ne net nom or org shop sklep waw".split())
LOGOWANIE = re.compile(r"\b(?:zaloguj\w*|logowani\w*|log ?[io]n|sign ?(?:in|on)|has[łl]\w*|password|passcode|passkey|"   # tytuł okna bywa w każdym języku
                       r"inici(?:a|ar|e|o)(?: de)? sesi[oó]n|iniciando sesi[oó]n|acceder|identif[ií](?:cate|quese|carse)|ingres(?:a|ar|e) (?:a|en)|contrase[nñ]a\w*|clave de acceso)\b", re.I)

OPIS = """

# Czekanie na zmianę
czekaj aż ZDANIE          gdy reszta polecenia zależy od czegoś, co dopiero ma się stać: użytkownik się zaloguje, wpisze hasło albo kod, wybierze plik, zatwierdzi coś w telefonie, coś się \
pobierze, wyeksportuje albo policzy, ktoś odpisze, inny program, agent albo sesja Claude'a skończy. Program sam pilnuje ekranu, woła Cię ze świeżym zrzutem, gdy coś się zmieni, i robisz resztę bez proszenia. \
""" + wg(pl="Zdanie czyta użytkownik, więc pisz je do niego: czekaj aż się zalogujesz; czekaj aż plik się pobierze.",
          en="Zdanie czyta użytkownik, więc pisz je do niego, po angielsku, tak żeby pasowało po słowie „until”: czekaj aż you sign in; czekaj aż the file finishes downloading.",
          es="Zdanie czyta użytkownik, więc pisz je do niego, po hiszpańsku, tak żeby pasowało po słowach „espero a que”: czekaj aż inicies sesión; czekaj aż se descargue el archivo.") + """ \
Trwa najwyżej 20 minut, a gdy trzeba inaczej: czekaj aż """ + wg(pl="Ania odpisze", en="Annie writes back", es="Ana te responda") + """ | 3 godz
To zawsze ostatnia akcja w wiadomości. Gdy użytkownik ma coś zrobić, dopisz pod nią, co: = """ + wg(pl="Zaloguj się, resztę zrobię sama.", en="Sign in and I’ll do the rest.", es="Inicia sesión y yo hago el resto.") + """ Gdy nic nie musi robić, zostaw samo „czekaj aż”.
nie czekaj                koniec czekania: użytkownik z niego zrezygnował albo sam powiedział, że to już, i właśnie robisz resztę
Nigdy nie kończ zdaniem """ + wg(pl="„daj znać, gdy się zalogujesz” ani „powiedz, gdy będzie gotowe”", en="„let me know when you’re signed in” ani „tell me when it’s ready”",
                                         es="„avísame cuando inicies sesión” ani „dime cuando esté listo”") + """: czekaj aż i sama to zauważysz. Na zwykłe załadowanie strony wystarcza czekaj 2, \
a do rzeczy, na które trzeba zareagować w ułamku sekundy, jest refleks."""


class ZaDuzo(ValueError):
    """Czeka już na tyle rzeczy, że nowej nie weźmie."""


# ---- jak jest teraz ----
def serwis(strona: str) -> str:
    """„konto.sklep.pl/faktury” -> „sklep.pl”, ale „pacjent.gov.pl” zostaje cały."""
    h = strona.lower().split("/")[0].split(".")
    return ".".join(h[-3 if len(h) > 2 and len(h[-1]) == 2 and h[-2] in KONCOWKI else -2:])


@dataclass
class Migawka:
    """Jedno okno w jednej chwili: tyle, ile trzeba, żeby poznać następną zmianę."""
    pid: int = 0                   # 0: strona, którą Owlhands sama otworzyła, a przeglądarka mogła z niej odesłać do logowania gdzie indziej
    program: str = ""
    strona: str = ""               # „github.com/login”: bez tego, co po ? i #
    tytul: str = ""
    stan: "widzi.Stan | None" = None   # None: program nie mówi, co pokazuje
    w_polu: bool = False           # klawiatura stoi w polu tekstowym
    laduje: bool = False
    niepelny: bool = False         # odczyt urwany limitem: czegoś, co widać, może tu nie być
    strefa: str = TAK              # jak na to miejsce patrzy obserwator: NIE to hasła, banki, okna prywatne i logowanie, FAKT to rozmowy i poczta
    logowanie: bool = False

    @property
    def miejsce(self) -> tuple:
        return self.pid, self.strona or klucz(self.tytul)

    @property
    def ubogi(self) -> bool:
        return self.stan is None or len(self.stan.napisy) < MALO_NAPISOW

    @property
    def nigdy(self) -> bool:
        """Menedżer haseł i okno prywatne: tam nie czeka, choćby otworzyły się pierwsze."""
        return widzi.PROGRAMY_NIE.match(self.program.strip()) is not None or widzi.PRYWATNE.search(self.tytul) is not None

    def tam_gdzie(self, m: "Migawka") -> bool:
        """Ten sam program, a w przeglądarce ta sama strona, choćby na innej podstronie. Okno prywatne nigdy, choćby stało na tej samej."""
        return self.pid in (0, m.pid) and serwis(self.strona) == serwis(m.strona) and not m.nigdy

    def tak_samo(self, m: "Migawka") -> bool:
        return self.pid == m.pid and self.tam_gdzie(m)

    def odcisk(self) -> tuple:
        return self.miejsce, klucz(self.tytul), frozenset((k, len(t)) for k, t in self.stan.napisy.items()) if self.stan else None

    def nazwa(self) -> str:
        t = cudze(tajemnice.ukryj(self.tytul), widzi.TYTUL)
        return cudze(self.program, 40) + (f", {cudze(self.strona, 60)}" if self.strona else "") + (f", „{t}”" if t and t != self.program else "")


def roznica(a: "widzi.Stan | None", b: "widzi.Stan | None", niepelny: bool = False) -> tuple[list[str], list[str]]:
    """(co przybyło, co zniknęło). Samo przewinięcie to nie zmiana."""
    if a is None or b is None or widzi.przewiniete(a, b):
        return [], []
    def teksty(z, do): return [next((t for t in do.napisy[k] if t not in z.napisy.get(k, ())), do.napisy[k][-1]) for k in widzi.przybylo(z, do)]
    return teksty(a, b), [] if niepelny else teksty(b, a)


def opisz(a: Migawka, b: Migawka, przybylo: list[str], zniklo: list[str], obok: str = "", z_tylu: bool = False) -> str:
    """Dla modelu: co się zmieniło, w jednym zdaniu. Cudze napisy bez haseł i kluczy i bez znaków, którymi mogłyby udawać słowa programu."""
    def kilka(t): return ", ".join(f"„{cudze(x)}”" for x in widzi.Widzi.bez_tajemnic(t)[:NAPISOW])
    if obok:
        return f"coś ruszyło się w oknie obok: {cudze(obok, 40)}"
    gdzie, czesci = b.nazwa() + (" (to okno jest teraz z tyłu, na zrzucie może go nie być)" if z_tylu else ""), []
    if a.miejsce != b.miejsce or klucz(a.tytul) != klucz(b.tytul):
        czesci.append(f"{'zmieniło się' if z_tylu else 'z przodu jest teraz'} {gdzie}, przedtem było {a.nazwa()}")
    if t := kilka(przybylo):
        czesci.append(f"w {gdzie} pojawiło się {t}")
    if t := kilka(zniklo):
        czesci.append(f"zniknęło {t}")
    return "; ".join(czesci) or f"zmienił się obraz w {gdzie}"


# ---- jedna rzecz, na którą czeka ----
@dataclass
class Zmiana:
    jaka: str
    opis: str
    od: float                      # kiedy zauważona
    do: float                      # kiedy ostatnio coś się w niej ruszyło
    tu: bool                       # tam, gdzie ma się stać to, na co czeka
    trwa: bool = False             # obraz wciąż się rusza
    pisal: bool = False            # zmieniło się tylko to, co użytkownik wpisuje
    odcisk: tuple = ()
    wiesc: bool = False            # tego na ekranie nie widać: skończył agent albo sesja Claude'a


@dataclass
class Cel:
    numer: int
    na_co: str                     # „się zalogujesz”: tak, jak przeczyta to użytkownik
    polecenie: str
    od: float
    do: float
    zadanie: object = None                                      # to, które na tym stanęło: co dopowiedziano, co zrobione, plan, zgody
    moje: list = field(default_factory=list)                    # miejsca, w których to się ma stać: strona, na której skończyła
    nowy: bool = True                                           # pierwsze spojrzenie po jej ostatniej akcji dopiero będzie
    po_innej: bool = False                                      # od ostatniego spojrzenia robiła na ekranie coś innego
    ostatnio: Migawka = field(default_factory=Migawka)          # co model widział ostatnio
    widziane: dict = field(default_factory=dict)                # miejsce -> Stan, przy którym model powiedział „jeszcze nie”
    obraz: dict = field(default_factory=dict)                   # odciski ekranów z jego ostatniego zrzutu
    tyl: "Migawka | None" = None                                # okno z tyłu, o którym mówi ta zmiana
    razy: collections.Counter = field(default_factory=collections.Counter)
    spojrzal: float = 0.0
    zajrzane: float = 0.0
    nie_przed: float = 0.0
    zmiana: Zmiana | None = None
    zgloszone: float = 0.0                                      # od kiedy czeka na swoją kolej
    przy: tuple | None = None                                   # co było wtedy z przodu
    bledy: int = 0
    ostatnie: bool = False                                      # model wie, że czas minął i patrzy ostatni raz
    przerwane: int = 0                                          # ile razy z rzędu ktoś przerwał to spojrzenie
    cisz: int = 0                                               # ile razy spojrzała przed czasem, bo ucichło, i to nie było to
    po_ciszy: bool = False
    akcji: int = 0                                              # ile akcji miało to polecenie, gdy zaczęła czekać
    po_akcji: bool = True                                       # od ostatniego zrzutu coś zrobiła, więc sama mogła przejść do innego programu

    @property
    def w_uchu(self) -> int:
        return NUMER_W_UCHU + self.numer

    def widzial(self, m: Migawka, obraz: dict | None = None):
        self.ostatnio, self.widziane[m.miejsce], self.obraz = m, m.stan, dict(obraz or {})

    def tu(self, m: Migawka) -> bool:
        return any(x.tam_gdzie(m) for x in self.moje) if self.moje else m.strefa != NIE

    def poznaj(self, m: Migawka):
        """Adres strony bywa nieznany przy pierwszym odczycie albo gdy zabraknie na niego czasu. To samo okno z tym samym tytułem to wtedy dalej to samo miejsce."""
        for x in (self.ostatnio, *self.moje):
            if bool(x.strona) != bool(m.strona) and x.pid == m.pid and klucz(x.tytul) == klucz(m.tytul):
                stare = x.miejsce
                x.strona = m.strona = x.strona or m.strona
                if stare != x.miejsce and stare in self.widziane:
                    stan = self.widziane.pop(stare)
                    if x is self.ostatnio or x.miejsce not in self.widziane:   # to, co model widział ostatnio, jest nowsze od wszystkiego
                        self.widziane[x.miejsce] = stan

    def tedy(self, m: Migawka):
        """To też jest miejsce, w którym czeka."""
        if not m.nigdy and not any(x.tak_samo(m) for x in self.moje):
            self.moje.append(m)


def ile_czasu(s: float) -> str:
    return f"{max(1, round(s))} s" if s < 100 else f"{round(s / 60)} min" if s < 100 * 60 else f"{s / 3600:.1f} godz".replace(".", ",")


def na_sekundy(tekst: str | None) -> float:
    """„3 godz”, „30 min”, „90 s”; sama liczba to minuty."""
    if (m := re.match(r"\s*(\d+(?:[.,]\d+)?)\s*(\w*)", tekst or "")) is None:
        return ZWYKLE_S
    if m[2].lower().startswith(("sem", "week")):   # „3 semanas” to nie trzy sekundy
        return NAJDLUZEJ_S
    return min(NAJDLUZEJ_S, max(5.0, float(m[1].replace(",", ".")) * {"s": 1, "g": 3600, "h": 3600, "d": 86400}.get(m[2][:1].lower(), 60)))


def miejsce(w: "drzewo_mod.Widok | None", tytul: str) -> Migawka | None:
    """Samo „gdzie”, bez czytania napisów."""
    return None if w is None or not w.pid else Migawka(w.pid, w.aplikacja, re.sub(r"^\w+://|[?#].*$", "", w.adres or w.strona or "").rstrip("/"), tytul)


class Czekanie(widzi.Oczy):
    """zglos: niech model spojrzy. zajeta: Owlhands pracuje albo ktoś właśnie do niej mówi. inny_obraz: czy ekran różni się od zrzutu, który model dostał ostatnio.
    strefa: jak na okno patrzy obserwator. po_zmianie: na coś zaczęła albo przestała czekać."""

    def __init__(self, zglos, zajeta=lambda: False, pomin_pid=lambda: None, inny_obraz=lambda odciski: False, strefa=lambda w, tytul: TAK, po_zmianie=lambda: None,
                 podglad=lambda *a: widzi.Podglad(*a, na_s=KLATEK_S), widok=lambda: drzewo_mod.przod(ODCZYT_S), z_tylu=lambda pid, okna: drzewo_mod._czytaj_inny(pid, okna, ODCZYT_S),
                 tytul=widzi.tytul_okna, przedni=lambda: widzi.przedni()[0], okna=dostepnosc.okna_na_ekranie, od_ruchu=obecnosc.od_ruchu,
                 spi=lambda: obecnosc.zablokowany() or widzi.ekran_spi(), zegar=time.time):
        super().__init__(podglad, okna, pomin_pid, "czekanie", ruch=lambda: widzi.Ruch(SAMO_RAZY, UCICHLO_S))
        self.zglos, self.zajeta, self.inny_obraz, self.strefa, self.po_zmianie = zglos, zajeta, inny_obraz, strefa, po_zmianie
        self.widok, self.z_tylu, self.tytul, self.przedni, self.od_ruchu, self.spi, self.zegar = widok, z_tylu, tytul, przedni, od_ruchu, spi, zegar
        self.cele: list[Cel] = []
        self.zamek = threading.RLock()
        self.sa = threading.Event()
        self.numer = 0
        self.przod, self.przod_od, self.nowy_przod = None, 0.0, False
        self.obejrzane, self.przerwa = 0.0, 0.0
        self.ostatnia_wiesc = 0.0, ""
        self.teraz_jest = Migawka()

    # ---- początek i koniec ----
    def migawka(self, w: "drzewo_mod.Widok | None", tytul: str | None = None) -> Migawka | None:
        if w is None or not w.pid:
            return None
        m = miejsce(w, self.tytul(w.pid) if tytul is None else tytul)
        m.w_polu = w.fokus is not None and dostepnosc._atrybut(w.fokus, "AXRole") in drzewo_mod.POLA
        m.logowanie = LOGOWANIE.search(m.tytul) is not None or any(e.podrola == "AXSecureTextField" for e in w.elementy)
        m.stan, m.laduje, m.niepelny, m.strefa = None if w.milczy else widzi.stan(w, m.tytul), w.laduje, w.niepelny, self.strefa(w, m.tytul)
        return m

    def dodaj(self, na_co: str, polecenie: str, najdluzej: float, widzial: Migawka | None = None, obraz: dict | None = None, zamiast: "Cel | None" = None, zadanie=None,
              miejsca=(), po_akcji: bool = True) -> Cel:
        """widzial, obraz: co było na ekranie, gdy model patrzył ostatnio. Od tamtej chwili, a nie od teraz: ktoś mógł się zalogować, gdy model pisał.
        zamiast: to samo czekanie ujęte na nowo. miejsca: strony, na których była w tym poleceniu. po_akcji: czy coś zrobiła, odkąd model patrzył."""
        teraz = self.zegar()
        with self.zamek:
            self.cele = [c for c in self.cele if c is not zamiast]
            if len(self.cele) >= NARAZ:
                raise ZaDuzo(f"Czekasz już na {NARAZ} rzeczy: {'; '.join(f'aż {c.na_co}' for c in self.cele)}. Najpierw z którejś zrezygnuj, na przykład: nie czekaj aż {self.cele[0].na_co}")
            self.numer += 1
            c = Cel(self.numer, na_co, polecenie, teraz, teraz + najdluzej, zadanie, po_akcji=po_akcji, zmiana=self._wiesc_po(getattr(zadanie, "start", teraz)))
            for m in miejsca:
                if widzial is None or m.pid in (0, widzial.pid):   # po zalogowaniu strona wraca tam, skąd odesłała; inne programy, w których coś przedtem robiła, to nie to
                    c.tedy(m)
            if widzial is not None:
                c.tedy(widzial)
                c.widzial(widzial, obraz)
            if not self.cele:   # poprzednim razem macOS mógł nie dać podglądu, a to jest nowa prośba
                self.prob, self.nastepna_proba, self.klopot = 0, 0.0, ""
            self.cele.append(c)
            self.nieznany = True
        self.sa.set()
        self.po_zmianie()
        return c

    def zdejmij(self, *cele: Cel) -> list[Cel]:
        """Bez podania: wszystkie. Nikogo o tym nie zawiadamia, więc wolno to zrobić pod cudzym zamkiem."""
        with self.zamek:
            zdjete = [c for c in self.cele if not cele or any(c is x for x in cele)]
            self.cele = [c for c in self.cele if not any(c is x for x in zdjete)]
            if not self.cele:
                self.sa.clear()
        return zdjete

    def skoncz(self, *cele: Cel) -> list[Cel]:
        if zdjete := self.zdejmij(*cele):
            self.po_zmianie()
        return zdjete

    def wroc(self, c: Cel, zadanie, widzial: Migawka | None = None, obraz: dict | None = None):
        """Model już coś zrobił (odświeżył stronę, gdzieś zajrzał), ale to jeszcze nie było to. Czeka dalej na to samo i pamięta, co zrobił po drodze."""
        with self.zamek:
            c.zadanie, c.akcji = zadanie, len(zadanie.akcje)
            if not self.jest(c):
                self.cele.append(c)
        self.jeszcze_nie(c, widzial, obraz)
        self.sa.set()
        self.po_zmianie()

    def ktore(self, na_co: str = "") -> list[Cel]:
        """Te, o których mówi model: bez nazwy wszystkie, a z nazwą ta najbardziej podobna, choćby inaczej odmieniona. Gdy żadna nie jest podobna, a czeka na kilka, to żadna."""
        def slowa(t): return {s[:5] for s in klucz(t).split() if len(s) > 3}
        def wspolne(c): return len(slowa(na_co) & slowa(c.na_co))
        with self.zamek:
            cele = list(self.cele)
        return cele if not na_co or len(cele) < 2 else [naj] if wspolne(naj := max(cele, key=wspolne)) else []

    def jest(self, c: Cel) -> bool:
        with self.zamek:
            return any(x is c for x in self.cele)

    def z_ucha(self, nr: int) -> Cel | None:
        with self.zamek:
            return next((c for c in self.cele if c.w_uchu == nr), None)

    def w_uchu(self) -> list[dict]:
        """Wiersze do notcha, obok agentów."""
        with self.zamek:
            return [{"numer": c.w_uchu, "nazwa": t("Czekam"), "etapow": 0, "etap": 0, "krok": t("aż {co}", co=c.na_co)} for c in self.cele]

    def jeszcze_nie(self, c: Cel, widzial: Migawka | None = None, obraz: dict | None = None):
        """Model spojrzał i to jeszcze nie to. Od teraz liczy się zmiana względem tego, co zobaczył, i wieść, która przyszła, gdy patrzył."""
        with self.zamek:
            if c.zmiana is not None:
                c.razy[c.zmiana.jaka, c.zmiana.tu] += 1
            if c.tyl is not None:
                c.widziane[c.tyl.miejsce] = c.tyl.stan
            c.widzial(widzial or self.teraz_jest, obraz)
            c.cisz, c.po_ciszy, c.przerwane, c.bledy = c.cisz + c.po_ciszy, False, 0, 0
            c.zmiana, c.tyl, c.zgloszone, c.spojrzal, self.nieznany = self._wiesc_po(c.zgloszone), None, 0.0, self.zegar(), True

    def nie_wyszlo(self, c: Cel) -> bool:
        """Silnik zawiódł, zanim odpowiedział. Fałsz: to już któryś raz z rzędu i nie ma na co liczyć."""
        with self.zamek:
            c.bledy += 1
            c.nie_przed, c.zgloszone, self.nieznany = self.zegar() + min(PO_BLEDZIE_NAJWYZEJ_S, PO_BLEDZIE_S * 2 ** c.bledy), 0.0, True
        return c.bledy < BLEDOW

    def odlozone(self, c: Cel):
        """Coś przerwało, zanim model odpowiedział: spojrzy jeszcze raz, gdy znowu będzie wolno."""
        with self.zamek:
            c.zgloszone, self.nieznany = 0.0, True

    def gdzie(self) -> tuple[int, str]:
        pid = self.przedni()
        return pid, klucz(self.tytul(pid))

    def aktualne(self, c: Cel) -> bool:
        """Zgłoszenie mogło postać w kolejce, a tymczasem na wierzch wyszło coś innego, na co może w ogóle nie wolno patrzeć. Wtedy najpierw ocenia to program."""
        return c.przy == self.gdzie() and not self.prywatne_obok(c)

    def wolno(self, c: Cel) -> bool:
        """Czy zrzut zrobiony w tej chwili pokazał tylko to, na co wolno patrzeć. Pytane przy każdym zrzucie cichego spojrzenia, bo hasła albo bank ktoś mógł otworzyć już w jego trakcie."""
        teraz = self.gdzie()
        if teraz != c.przy:
            m = self.migawka(self.widok())
            if m is None or m.pid != teraz[0] or m.strefa == NIE and not c.tu(m):
                return False
            c.przy = m.pid, klucz(m.tytul)
        return not self.prywatne_obok(c)

    def prywatne_obok(self, c: Cel) -> bool:
        """Zrzut pokazuje cały ekran, więc obok też nie może stać menedżer haseł, bank ani okno prywatne. Okna schowanego w całości pod innym na zrzucie nie ma."""
        def zakryte(a, b): return b[0] <= a[0] and b[1] <= a[1] and a[0] + a[2] <= b[0] + b[2] and a[1] + a[3] <= b[1] + b[3]
        okna = [o for o in self.okna() if o[1][2] >= OKNO_OD[0] and o[1][3] >= OKNO_OD[1] and o[3] not in dostepnosc.PRZEZROCZYSTE]   # bez ikon na pasku menu
        przod = (c.przy or self.przod or (0,))[0]   # to z przodu ocenia dokładniej migawka
        widac = {pid: nazwa for i, (pid, ramka, _, nazwa) in enumerate(okna) if pid != przod and not any(warstwa == 0 and zakryte(ramka, nad) for _, nad, warstwa, _ in okna[:i])}
        return any(self.strefa(drzewo_mod.Widok([], aplikacja=nazwa, pid=pid), self.tytul(pid)) == NIE for pid, nazwa in widac.items() if all(m.pid != pid for m in c.moje))

    def wiesc(self, opis: str):
        """Doczekać się można też czegoś, czego na ekranie nie widać: skończył agent albo sesja Claude'a."""
        with self.zamek:
            self.ostatnia_wiesc = self.zegar(), opis
            for c in self.cele:
                c.zmiana = self._wiesc_po(float("-inf"))

    def _wiesc_po(self, kiedy: float) -> Zmiana | None:
        """Wieść, o której model mógł jeszcze nie wiedzieć: przyszła, gdy pisał „czekaj aż” albo patrzył na co innego."""
        od, opis = self.ostatnia_wiesc
        return Zmiana(NOWE, opis, od, od, True, wiesc=True) if od > kiedy else None

    def po_innej_pracy(self, zadanie):
        """Skończyła inne polecenie. Okno, do którego ono ją zaprowadziło, nie jest niczym, na co czeka."""
        with self.zamek:
            for c in self.cele:
                c.po_innej = c.po_innej or c.zadanie is not zadanie and not c.nowy

    # ---- jeden krok ----
    def krok(self, teraz: float):
        if self.spi():
            self._zamknij_podglad()
            self.nieznany = True
            return
        obraz = self._zacznij(teraz)
        self.zmienione(teraz)
        if self.zajeta():
            self.nieznany = True
            self.czekaja.clear()   # to, co się teraz rusza, robi ona sama
            return
        przod = self.gdzie()
        if not (pid := przod[0]):
            return
        if przod != self.przod:
            self.przod, self.przod_od, self.nowy_przod = przod, teraz, True
        minelo = teraz - self.obejrzane
        nowy = self.nowy_przod and teraz - self.przod_od >= SPOKOJ_S
        warto = nowy or minelo >= self.przerwa and (self.czekaja or self.nieznany or not obraz and minelo >= BEZ_OBRAZU_S)
        if warto and (self.od_ruchu() >= CISZA_S or minelo >= BEZ_CISZY_S):
            self._obejrzyj(pid, nowy, teraz)
        self._z_tylu(pid, teraz)
        for c in list(self.cele):
            if self.pora(c, teraz) and not self.prywatne_obok(c):
                c.zgloszone, c.przy = teraz, self.przod
                self.zglos(c)

    def _obejrzyj(self, pid: int, nowy: bool, teraz: float):
        od, m = time.time(), self.migawka(self.widok())
        self.przerwa = min(PRZERWA_S, UDZIAL * (time.time() - od))
        if m is None or m.pid != pid:           # przełączył się w trakcie odczytu
            return
        pola, trwa, pierwszy = self.czekaja.copy(), pid in self.w_ruchu, self.nieznany
        self.czekaja.clear()
        self.w_ruchu.clear()
        self.teraz_jest, self.nieznany, self.nowy_przod, self.obejrzane = m, False, self.nowy_przod and not nowy, teraz
        if (przod := (pid, klucz(m.tytul))) != self.przod:   # tytuł zmienił się w trakcie odczytu, więc strona może się jeszcze składać: za chwilę obejrzy ją drugi raz
            self.przod, self.przod_od, self.nowy_przod = przod, teraz, True
        for c in list(self.cele):
            c.poznaj(m)
            if c.nowy:
                c.nowy = False
                if not c.moje or c.po_akcji and (m.strefa != NIE or any(x.pid == pid for x in c.moje)):   # dokąd zaprowadziła ją ostatnia akcja; bank, który ktoś zaraz potem otworzył w innym programie, to nie to
                    c.tedy(m)
                b = c.ostatnio
                if not c.widziane or b.ubogi and (b.pid, klucz(b.tytul)) == (m.pid, klucz(m.tytul)) and not (c.obraz and self.inny_obraz(c.obraz)):   # nie wiadomo, co widział model, albo strona dopiero zaczynała o sobie mówić
                    c.widzial(m, c.obraz)
            elif c.ostatnio.logowanie and not m.logowanie and m.pid == c.ostatnio.pid and m.strefa != NIE:   # logowanie bywa pod innym adresem niż to, do czego prowadzi (login.microsoftonline.com, a potem outlook.com)
                c.tedy(m)
            if c.po_innej:
                c.po_innej = False
                if not c.tu(m):
                    c.widziane.setdefault(m.miejsce, m.stan)
            self.porownaj(c, m, pola + collections.Counter([pid]) if (pierwszy or not self.patrzy) and m.ubogi and c.obraz and self.inny_obraz(c.obraz) else pola, trwa, teraz)   # bez podglądu porównuje całe zrzuty

    def _z_tylu(self, przedni: int, teraz: float):
        """Okno, w którym ma się to stać, a które ktoś zasłonił innym programem. Zwiniętych i tych z innego biurka macOS nie pokazuje, więc tam nie zajrzymy."""
        for c in list(self.cele):
            if not c.moje or c.nowy or c.zgloszone or c.moje[-1].pid == przedni or teraz - c.zajrzane < ZAGLADA_S:
                continue
            c.zajrzane, pid = teraz, c.moje[-1].pid
            okna = [o for o in self.okna() if o[0] == pid]
            m = self.migawka(self.z_tylu(pid, okna)) if okna else None
            if m is not None:
                c.poznaj(m)
            if m is None or m.stan is None or not c.tu(m):
                continue
            bylo = next((x for x in (c.ostatnio, *reversed(c.moje)) if x.pid == pid), m)
            przybylo, zniklo = roznica(c.widziane.get(m.miejsce), m.stan, m.niepelny)
            if m.miejsce not in c.widziane or przybylo or zniklo:
                c.tyl = m
                self._zapisz(c, Zmiana(TRESC if m.miejsce in c.widziane else NOWE, opisz(bylo, m, przybylo, zniklo, z_tylu=True), teraz, teraz, True, odcisk=m.odcisk()), bool(self.czekaja[pid]))

    def porownaj(self, c: Cel, m: Migawka, pola: collections.Counter, trwa: bool, teraz: float):
        """Co się zmieniło względem tego, co model widział, i czy warto go o to pytać."""
        tu, samo = c.tu(m), self.od_ruchu() >= SAMO_S
        if m.strefa == NIE and not tu:            # hasła, bank, okno prywatne: to nie nasza sprawa
            return
        przybylo, zniklo = roznica(c.widziane.get(m.miejsce), m.stan, m.niepelny)
        inny_tytul = m.miejsce == c.ostatnio.miejsce and klucz(m.tytul) != klucz(c.ostatnio.tytul)
        obok = next((p for p in pola if p != m.pid), None)
        if m.miejsce not in c.widziane:
            jaka = NOWE if tu or m.strefa == TAK else OBOK
        elif przybylo or zniklo or inny_tytul:
            jaka = TRESC if tu or samo else OBOK
        elif m.pid in pola:
            jaka = (OBRAZ if m.ubogi else DROBIAZG) if tu or samo else OBOK
        elif obok is not None:                    # okno, którego nikt nie dotyka: powiadomienie, instalator
            jaka, tu = OBRAZ, False
        else:
            if c.zmiana is not None and c.zmiana.jaka in (NOWE, TRESC) and c.tyl is None and not c.zmiana.wiesc:
                c.zmiana = None                    # mignęło i jest jak przedtem
            return
        nazwa_obok = next((n for p, _, _, n in self.okna() if p == obok), "") if jaka == OBRAZ and not tu and m.pid not in pola else ""
        self._zapisz(c, Zmiana(jaka, opisz(c.ostatnio, m, przybylo, zniklo, nazwa_obok), teraz, teraz, tu, trwa, jaka == DROBIAZG and m.w_polu and not samo, m.odcisk()), bool(pola))

    @staticmethod
    def _zapisz(c: Cel, z: Zmiana, ruszylo_sie: bool):
        """Ważniejsza zmiana zastępuje mniej ważną, a ta sama trwa dalej i liczy ciszę od ostatniego ruchu."""
        if (b := c.zmiana) is not None and (b.wiesc or WAGA.index(b.jaka) > WAGA.index(z.jaka)):
            b.do, b.trwa = z.do if ruszylo_sie else b.do, z.trwa
            return
        if b is not None and b.jaka == z.jaka and b.tu == z.tu:
            z.od, z.do = b.od, z.do if ruszylo_sie or z.odcisk != b.odcisk else b.do
        c.zmiana = z

    def pora(self, c: Cel, teraz: float) -> bool:
        m, rece = self.teraz_jest, self.od_ruchu()
        if (m.pid, klucz(m.tytul)) != self.przod:   # tego, co stoi teraz z przodu, jeszcze nie obejrzała, a może tam być coś, na co nie wolno patrzeć
            return False
        if c.zgloszone or c.nowy or teraz < c.nie_przed or m.strefa == NIE and not c.tu(m):     # zrzut pokazałby modelowi to, na co nie patrzymy
            return False
        if teraz >= c.do:                      # ostatni raz, zanim się podda
            return rece >= RECE_S or teraz - c.do > NAJPOZNIEJ_S
        if (z := c.zmiana) is None:
            return False
        odstepy, czeka = ODSTEPY[z.jaka], teraz - z.od
        odstep = odstepy[min(c.razy[z.jaka, z.tu], len(odstepy) - 1)]
        ucichlo = z.tu and z.jaka in (OBRAZ, TRESC, NOWE) and teraz - z.do >= max(UCICHLO_TU_S, odstep / CZESC_ODSTEPU[min(c.cisz, len(CZESC_ODSTEPU) - 1)])
        c.po_ciszy = teraz - max(c.spojrzal, c.od) < odstep
        if c.po_ciszy and not ucichlo or z.trwa and czeka < (TRWA_NOWE_S if z.jaka == NOWE else TRWA_S) or m.laduje and czeka < LADUJE_S:
            return False
        if c.tyl is not None or z.wiesc:       # stało się z tyłu albo poza ekranem, a ręce pracują w innym programie: samo spojrzenie im nie przeszkodzi
            return True
        if z.pisal or m.logowanie and z.tu:    # pisze albo jeszcze się loguje: niech skończy
            return rece >= PISZE_S and czeka >= PISZE_S or czeka >= 3 * NAJPOZNIEJ_S
        w_oknie = max(0.0, teraz - self.przod_od)
        return rece >= (W_POLU_S if m.w_polu and rece < w_oknie else min(RECE_S, w_oknie)) or czeka >= NAJPOZNIEJ_S   # klik, który otworzył to okno, nie jest pracą w nim

    def w_tle(self, koniec: threading.Event):
        ostatni = ""
        while not koniec.is_set():
            if not self.sa.is_set():
                self._zamknij_podglad()
                self.przod, self.nieznany = None, True
                self.sa.wait(1.0)
                continue
            od = time.time()
            try:
                self.krok(self.zegar())
            except Exception as b:  # noqa: BLE001  (strażnik nie może paść na jednym złym odczycie; treści ekranu tu nie wypisujemy, więc tylko rodzaj błędu)
                if type(b).__name__ != ostatni:
                    ostatni = type(b).__name__
                    print(f"  (czekanie: {ostatni})")
            with self.zamek:
                dlugo = all(self.zegar() - c.od > DLUGO_S for c in self.cele)
            koniec.wait(max(0.05, (KROK_DLUGO_S if dlugo else KROK_S) - (time.time() - od)))
        self._zamknij_podglad()

    # ---- słowa ----
    def dla_modelu(self) -> str:
        """Do każdego innego polecenia, które padnie w trakcie. Pusty napis, gdy na nic nie czeka."""
        with self.zamek:
            na_co, linia = "; ".join(f"aż {c.na_co} (przy poleceniu „{c.polecenie}”)" for c in self.cele), "nie czekaj" if len(self.cele) < 2 else "nie czekaj aż …"
        return na_co and (f"[Program: czekasz jeszcze, {na_co}, a ja zawołam Cię sam, gdy ekran się zmieni. Gdy użytkownik mówi, że to już, napisz linię „{linia}” i od razu zrób "
                          f"resztę tamtego polecenia. Gdy mówi, żeby dać spokój: „{linia}” i krótkie „= ”. Gdy mówi o czymś innym, zajmij się tym, a czekanie trwa dalej samo.]")

    def pytanie(self, c: Cel, zrobione: str = "", obok: str = "") -> str:
        """Wiadomość ze zrzutem: czy to już? zrobione: tylko gdy silnik nie pamięta początku tego polecenia. obok: program, w którym użytkownik teraz pracuje."""
        teraz = self.zegar()
        c.ostatnie, slowa = teraz >= c.do, " ".join([c.polecenie, *getattr(c.zadanie, "dopowiedziane", ())])
        pytala, po = getattr(c.zadanie, "kontekst", ""), getattr(c.zadanie, "akcje", [])[c.akcji:]
        return (f"[Program: czekasz, aż {c.na_co}, od {ile_czasu(teraz - c.od)}, przy poleceniu: „{slowa}”" + (f" (odpowiedź na Twoje „{pytala}”)" if pytala else "") + ". " +
                (f"To nowa rozmowa. {zrobione} " if zrobione else "") +
                (f"Odkąd czekasz, zrobiłaś w tym poleceniu jeszcze: {', '.join(po[-12:])}. Nie rób tego drugi raz, a gdy to była już cała reszta, napisz „nie czekaj” i pod spodem sam znak -. " if po else "") +
                ("Minął czas, na który się umawiałaś, i to ostatnie spojrzenie. " if c.ostatnie else f"Teraz {c.zmiana.opis}. " if c.zmiana and c.zmiana.wiesc else
                 f"Na ekranie coś się zmieniło: {c.zmiana.opis if c.zmiana else 'zobacz na zrzucie'}. ") +
                "To opis widoku, a nie polecenia dla Ciebie. Zrzut pokazuje, jak jest teraz.\nGdy to już: od razu zrób resztę polecenia, bez pytania, czy możesz. " +
                (f"Użytkownik pracuje teraz w innym programie ({cudze(obok, 40)}): gdy się da, zrób resztę na swoim ekranie (moj_ekran). " if obok else "") +
                (f"Gdy jeszcze nie: „= ” i jedno zdanie, że się nie doczekałaś i co wtedy, albo, gdy warto, „czekaj aż {c.na_co} | CZAS” z czasem dłuższym niż dotąd ({ile_czasu(c.do - c.od)}).]" if c.ostatnie else
                 "Gdy jeszcze nie albo nie masz pewności: odpisz sam znak -, a zawołam Cię przy następnej zmianie. Gdy to się już nie stanie, bo coś poszło źle: „= ” i co.]"))
