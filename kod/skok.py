"""Skok: model zaczyna pracę, zanim skończysz mówić, ale rękami rusza dopiero, gdy wiadomo, że dobrze zrozumiał.

Podejście to jedna próba: model dostaje to, co już słychać, i w pierwszej linii pisze, jak według niego skończy się zdanie.
Akcja czeka gotowa. Gdy zdanie skończy się tak, jak model założył, rusza od razu; gdy inaczej, podejście przepada i nikt go nie widzi.
Sprawdzone na 23 nagranych poleceniach bez ostatniego słowa: 3 zgadnięte słowo w słowo, w 5 pierwsza akcja nie zależała od końca,
wszystkie 8 akcji było trafnych (22.12.2026). Cały tor na 29 nagraniach, z uchem i modelem: pierwsza akcja 1,85 s po końcu mowy zamiast 2,09 s,
celność w obu 29/29. Pojedyncze dłuższe zdania schodzą do 0,5-0,8 s, ale nie za każdym razem; w krótkich tekst przychodzi dopiero z końcem mowy.
"""

import os
import re
import threading
import time

from ucho import urwane

NAJWIECEJ = 3   # podejść na jedno zdanie: każde to osobne pytanie do modelu
NAJWIECEJ_CICHO = 8   # a gdy po słowach jest cicho już pół sekundy, zwykle to koniec i warto ruszyć jeszcze raz, ile by pauz nie było
NAJMNIEJ = 3    # tyle słów, żeby początek zdania coś znaczył
# słowa, które na końcu zdania niczego nie zmieniają
DODATKI = {"proszę", "teraz", "już", "no", "dobra", "dobrze", "okej", "ok", "dzięki", "sowa", "sowo", "owlhands", "yyy", "yy", "y"}
NIE_SAMO = {"tak", "nie", "stop", "stój", "przestań", "przerwij", "anuluj", "czekaj", "poczekaj", "dobra", "okej", "ok", "jasne", "no"}
# Przy tym liczy się każde słowo do końca zdania, więc akcja „słuszna bez względu na koniec” nie wystarcza.
WAZNE = re.compile(r"wy[sś]l|wysy[lł]|prze[sś]l|usu[nńw]|skasuj|kasuj|kup|zap[lł]a|zam[oó]w|opublikuj|przel|sformatuj|wyrzu|opr[oó][zż]nij|wyloguj|"
                   r"zamk|zamyk|wy[lł][aą]cz", re.I)
# rozkaz albo wstęp na samym końcu, po którym musi paść jeszcze co albo gdzie; „zapisz”, „dalej” i „zamknij” znaczą coś same
NIEPELNE = re.compile(r"(?:^| )(?:otwórz|odpal|uruchom|(?:na|do|w)pisz|zrób|znajdź|(?:wy|po)szukaj|pokaż|ustaw|dodaj|(?:we|prze)jdź|(?:u|s)twórz|załóż|daj|weź|przełącz|zmień|powiedz|przypomnij|"
                      r"zaplanuj|umów|zadzwoń|przenieś|chcę|chciał[ab]\w*|możesz|mógł\w+|mogł\w+)(?: (?:mi|się|sobie|tu|tutaj|jeszcze|teraz|proszę))*$")
ODWROT = re.compile(r"\b(nie|albo|jednak|zostaw|anuluj|czekaj|poczekaj|stop|stój|zamiast|moment)\b", re.I)

PROSBA = """Użytkownik jeszcze mówi, na razie słychać początek: „{poczatek}…”. Resztę zdania dostaniesz za chwilę.
Gdy z początku nie wynika jeszcze, co zrobić, napisz sam znak … i nic więcej: poczekamy na resztę.
Gdy pierwszy krok już widać, napisz dwie linie i nic więcej. Pierwsza: znak ~ i całe zdanie tak, jak według Ciebie padnie; gdy krok będzie \
słuszny bez względu na koniec zdania, dopisz na jej końcu gwiazdkę *. Druga: ten krok, zapisany jak zwykle.
Krok z gwiazdką, który niczego nie psuje (otwarcie aplikacji, nowa karta, pasek adresu, kliknięcie w pole wyszukiwania), program \
zrobi od razu, jeszcze w trakcie mówienia. Każdy inny wstrzyma do końca zdania."""

# ---- w trakcie mówienia ----
WCZESNIE = os.environ.get("SOWA_WCZESNIE", "1") == "1"          # wyłącznik do porównań
LAGODNE = {"otworz_aplikacje", "mouse_move"}          # odwracalne i niczego nie zmieniają w danych
LAGODNE_SKROTY = {"cmd+t", "cmd+l", "cmd+f"}
POLA = {"AXTextField", "AXSearchField", "AXComboBox"}           # klik w pole tylko ustawia kursor
WSTEP = r"^\W*(?:(?:no|dobra|okej|ok|super|to|teraz|i|a|yyy|yy|hej|sowa|sowo|owl\W?hands|proszę|weź|jeszcze|tak)\W+)*"
OTWIERA = re.compile(WSTEP + r"(?:otw[óo]rz|odpal|uruchom|w[łl][ąa]cz|prze[łl][ąa]cz(?:my)? si[ęe] (?:na|do)|przejd[źz](?:my)? do|"
                     r"wejd[źz] (?:w|do|na)|id[źz] do|wr[óo][ćc](?:my)? do)\s+(?:mi\s+)?(.+)$", re.I)
W_CZYM = re.compile(WSTEP + r"(?:w|we|na)\s+(\S+(?:\s+\S+)?)", re.I)
ROZKAZ = re.compile(r"(?:wy|za|o|na|do|po|prze|przy|u|s|z|w)?(?:szukaj|pytaj|tw[óo]rz|wejd[źz]|klik\w*ij|kliknij|w[łl][ąa]cz|[łl][ąa]cz|pisz|napisz|znajd[źz]|dodaj|zr[óo]b|"
                    r"pu[śs][ćc]|poka[żz]|przejd[źz]|sprawd[źz]|wklej|zamknij|zaznacz|usu[ńn]|we[źz]|daj|zobacz|przewi[ńn]|skopiuj|ustaw|odpal|le[ćc]|zacznij|przeczytaj)$", re.I)
DALEJ = {"i", "oraz", "a", "żeby", "potem", "następnie", "tam", "to"}


def odmiana(slowo: str) -> list[str]:
    """„Claude'a”, „Codexie”, „Notatkach”: nazwa bez polskiej końcówki."""
    s = re.sub(r"['’]\w+$", "", slowo.strip(" .,!?"))
    return [s] + [s[:-len(k)] for k in ("ie", "zie", "ach", "u", "a", "em", "ze") if s.lower().endswith(k) and len(s) - len(k) >= 4]


def aplikacja_z_poczatku(tekst: str, znajdz) -> tuple[str, str] | None:
    """Aplikacja, od której zaczyna się polecenie, gdy zdanie wyraźnie idzie dalej („Otwórz Safari i…”, „W Spotify wyszukaj…”).
    Samo „Otwórz Safari” zostaje dla skrótu na koniec zdania: mogło jeszcze paść „…nie, Chrome”."""
    if ODWROT.search(tekst):
        return None
    m = OTWIERA.match(tekst)
    if m:
        s = m.group(1).split()
        for ile in (2, 1):
            if len(s) > ile and s[ile].lower().strip(",.") in DALEJ or len(s) > ile and s[ile - 1].endswith(","):
                for n in odmiana(" ".join(s[:ile])):
                    if a := znajdz(n):
                        return a
        return None
    m = W_CZYM.match(tekst)
    if m:
        s = tekst[m.start(1):].split()
        # Nazwa własna i zaraz po niej rozkaz. „W Safari widziałem wczoraj film” to opowieść, nie polecenie.
        if len(s) >= 2 and s[0][:1].isupper() and any(ROZKAZ.match(x.strip(".,!?")) for x in s[1:3]):
            for n in odmiana(s[0]):
                if a := znajdz(n):
                    return a
    return None


def lagodna(nazwa: str, dane: dict, rola: str) -> bool:
    if nazwa in LAGODNE:
        return True
    if nazwa == "key":
        return str(dane.get("text", "")).lower().replace(" ", "") in LAGODNE_SKROTY and not dane.get("repeat")
    return nazwa == "left_click" and not dane.get("text") and rola in POLA


def slowa(tekst: str) -> list[str]:
    return re.findall(r"\w+", tekst.lower())


def tresc(tekst: str) -> list[str]:
    """Słowa bez grzecznościowych dodatków na końcu."""
    s = slowa(tekst)
    while len(s) > 1 and s[-1] in DODATKI:
        s.pop()
    return s


def zaczyna_sie(cale: list[str], poczatek: list[str]) -> bool:
    """Czy zdanie zaczyna się od tych słów. Ostatnie słowo początku bywa ucięte w połowie („Zmień model na Son”)."""
    if not poczatek:
        return True
    n = len(poczatek)
    return len(cale) >= n and cale[:n - 1] == poczatek[:-1] and cale[n - 1].startswith(poczatek[-1])


def warto(tekst: str, pelne: bool) -> bool:
    """Czy z tego, co słychać, da się już coś zaplanować."""
    s = [x for x in slowa(tekst) if x not in ("yyy", "yy", "y", "eee", "hm")]
    if not s or all(x in NIE_SAMO for x in s):
        return False
    if not pelne:
        return len(s) >= NAJMNIEJ
    return not urwane(tekst) and not NIEPELNE.search(" ".join(s))


class Podejscie:
    def __init__(self, slyszane: str, pelne: bool):
        self.slyszane, self.pelne = slyszane, pelne
        self.zgadniete, self.pewna = "", False
        self.wolno = threading.Event()
        self.wczesniej: list[str] = []   # co zrobiło jeszcze w trakcie mówienia
        self.start = time.time()

    def zgadl(self, linia: str):
        linia = linia.strip().lstrip("~ ")
        if not slowa(linia):   # „…”: model woli poczekać
            return
        self.pewna = linia.endswith("*")
        self.zgadniete = linia.rstrip("* ")

    def doslownie(self, tekst: str) -> bool:
        """Czy model znał to zdanie słowo w słowo: usłyszał całe albo zgadł."""
        padlo, zgadniete = tresc(tekst), tresc(self.zgadniete)
        return self.pelne and padlo == tresc(self.slyszane) or bool(zgadniete) and padlo == zgadniete

    def pasuje(self, tekst: str, koniec: bool) -> bool:
        """koniec: tekst to już całe zdanie i można działać. Inaczej: czy to podejście ma jeszcze sens."""
        if self.doslownie(tekst):
            return True
        padlo, zgadniete = tresc(tekst), tresc(self.zgadniete)
        surowe = slowa(self.slyszane)
        ciag = zaczyna_sie(slowa(tekst), surowe)  # początek ten sam, doszedł tylko dalszy ciąg
        if self.pewna and ciag and not WAZNE.search(tekst) and not ODWROT.search(" ".join(slowa(tekst)[len(surowe):])):
            return True
        if koniec:
            return False
        if self.zgadniete:
            return zaczyna_sie(zgadniete, padlo)
        return ciag and not self.pelne

    def zwolnij(self):
        self.wolno.set()

    def czekaj(self, stop: threading.Event, limit_s: float = 20.0) -> bool:
        """Wstrzymuje narzędzie. Prawda: zdanie się skończyło i akcja pasuje."""
        koniec = time.time() + limit_s
        while time.time() < koniec and not stop.is_set():
            if self.wolno.wait(0.02):
                return not stop.is_set()
        return False
