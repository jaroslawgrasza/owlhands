"""Własny, niewidoczny ekran samej Sowy: narzędzie moj_ekran.

Ekranu, okien i zasad pilnuje proces agentów (agenci_proces.py, OknaSowy), bo to jeden wspólny ekran: Sowa i jej agenci nie wejdą sobie
w to samo okno, a gdy coś tam padnie, Sowa działa dalej. Tutaj jest tylko rozmowa z nim: prośba, kroki do pokazania, pytania o zgodę, wynik.
"""

import queue
import re
import threading
import time
from types import SimpleNamespace
from typing import Any

from anthropic import beta_tool
from anthropic.tools import ToolError

from jezyk import J, t, wg
from mozg import Przerwano

NUMER = 0             # pod tym numerem zna ją proces agentów; agenci liczą się od 1
NAJDLUZEJ_S = 150     # tyle bez żadnej wieści z tamtej strony; pytanie do użytkownika się nie liczy
NA_ODLOZENIE_S = 6
CO = ["klik", "dwuklik", "prawy", "najedz", "nacisnij", "pisz", "klawisze", "menu", "przewin", "przeciagnij", "czekaj"]
OPIS = """Twój własny, niewidoczny ekran: otwierasz na nim programy, strony i pliki, patrzysz, klikasz i piszesz, a użytkownik zostaje tam, gdzie jest.
Jego kursor, klawiatura i okna się nie ruszają, a jego konta w programach i w przeglądarce są zalogowane. Okno, na które właśnie patrzy, zostaje u niego.
co: otworz (program, czasem adres) otwiera i od razu pokazuje okno z numerem; zobacz (okno) daje świeży zrzut i listę elementów z numerami;
zrob (okno, kroki) wykonuje kroki i oddaje zrzut po nich; zamknij (okno); lista wymienia otwarte okna. Współrzędne x, y dotyczą zrzutu tego okna,
nie ekranu użytkownika. Po pracy okna same wracają na swoje miejsca albo do Docka."""
SCHEMAT = {"type": "object", "required": ["co"], "properties": {
    "co": {"type": "string", "enum": ["otworz", "zobacz", "zrob", "zamknij", "lista"]},
    "program": {"type": "string", "description": "przy otworz: nazwa, np. „Notatki”, „Safari”"},
    "adres": {"type": "string", "description": "przy otworz: strona (https://…) albo ścieżka pliku"},
    "nowe_okno": {"type": "boolean", "description": "przy otworz: nowe okno zamiast tego, które program już ma"},
    "okno": {"type": "integer", "description": "numer okna, przy zobacz, zrob i zamknij"},
    "szukaj": {"type": "string", "description": "przy zobacz: tylko elementy pasujące do słów, także spoza widoku"},
    "tekst": {"type": "boolean", "description": "przy zobacz: cały tekst okna bez zrzutu"},
    "wycinek": {"type": "array", "items": {"type": "integer"}, "minItems": 4, "maxItems": 4, "description": "przy zobacz: [x0, y0, x1, y1] w pełnej ostrości"},
    "kroki": {"type": "array", "minItems": 1, "maxItems": 12, "description": "przy zrob: po kolei, zatrzymuje się na pierwszym nieudanym",
              "items": {"type": "object", "required": ["co"], "properties": {
                  "co": {"type": "string", "enum": CO, "description": "klik, dwuklik, prawy, najedz: e albo x, y. nacisnij: e, bez myszy. pisz: tekst, w pole e albo tam, "
                         "gdzie jest fokus. klawisze: tekst, np. „Return”, „cmd+f”. menu: tekst, np. „Plik > Eksportuj…”. przewin: kierunek, ile. "
                         "przeciagnij: e albo x, y oraz do_x, do_y. czekaj: aż okno się zmieni, najwyżej ile sekund"},
                  "e": {"type": "integer", "description": "numer elementu"}, "x": {"type": "number"}, "y": {"type": "number"},
                  "tekst": {"type": "string"}, "zastap": {"type": "boolean", "description": "pisz zamiast tego, co jest w polu"},
                  "kierunek": {"type": "string", "enum": ["góra", "dół", "lewo", "prawo"]}, "ile": {"type": "number"},
                  "do_x": {"type": "number"}, "do_y": {"type": "number"}, "z_klawiszem": {"type": "string", "description": "klik z klawiszem, np. „cmd”"},
                  "opis": {"type": "string", "description": wg(pl="po polsku", en="po angielsku", es="po hiszpańsku") + ", 2-5 słów: co to jest; konieczny przy x, y"},
                  "wazny": {"type": "boolean", "description": "krok wysyła, publikuje, usuwa, kupuje albo nie da się go cofnąć"}}}}}}
POTRZEBUJE = {"otworz": "program", "zobacz": "okno", "zrob": "okno", "zamknij": "okno"}


# Początek pytania układa program, a dalej stoi treść wiadomości albo tytuł okna: „zamknąć” w środku zdania niczego nie zamyka
ZAMYKA = re.compile(r"Pozwolić agentowi zamknąć (okno|program) ")
# Te napisy powstają w aplikacje.py i agenci_proces.py. Tu trzeba je rozpoznać w języku użytkownika, więc wzór powstaje z tego samego tłumaczenia. Nierozpoznane pytanie o zamknięcie
# jest pytaniem o coś nieodwracalnego, czyli ostrzejszym.
PYTA_O_ZAMKNIECIE = {"okno": ("Pozwolić agentowi zamknąć okno {gdzie}?", "Pozwolić agentowi zamknąć okno „{okno}” w programie {program}?"), "program": ("Pozwolić agentowi zamknąć program {program}?",)}
ODDAJE, OGLADA = ("Oddaję Ci okno",), ("Oglądam {program}", "Oglądam stronę")
# Tylko początek zdania, który układa program: dalej stoi treść wiadomości, a w pytaniu o zgodę nie wolno jej zmienić ani słowa
W_SWOIM_IMIENIU = [(re.compile(wzor), nowe) for wzor, nowe in wg(pl=[], en=[
    (r"^(?:Let|Allow|Can|May|Should) the agent (?:to )?", "Can I "), (r"^([^“”?]{1,90}? doesn[’']t tell )the agent( what[’']s under the pointer\. )Let it ", r"\1me\2Can I "),
    (r"^The agent has( read your \w+\. )Let it ", r"I’ve\1Can I ")], es=[
    (r"^¿(?:Permitir|Permites|Dejar|Dejas) al agente (\w+[aeií]r)se\b", r"¿Puedo \1me"), (r"^¿(?:Permitir|Permites|Dejar|Dejas) al agente (?=\w+[aeií]r\b)", "¿Puedo "),
    (r"^¿(?:Permitir|Permites|Dejar|Dejas) que el agente ", "¿Me permites que "), (r"^([^«»¿?]{1,90}? no )(?:le )?dice(?: al agente)?( qué hay bajo el cursor\. )¿Permitir(?:le| al agente) ", r"\1me dice\2¿Puedo "),
    (r"^El agente ha( leído tus \w+\. )¿Permitirle ", r"He\1¿Puedo ")])]


def _z_napisow(*napisy: str) -> re.Pattern:
    """Te napisy po przetłumaczeniu, z czymkolwiek w miejscu pól. Pasuje tylko do całości."""
    return re.compile("|".join(re.sub(r"\\\{\w+\\\}", ".+", re.escape(t(n))) for n in napisy) + r"\Z", re.S)  # t: PYTA_O_ZAMKNIECIE, ODDAJE, OGLADA


def co_zamyka(pytanie: str) -> str:
    """„okno”, „program” albo nic, gdy pytanie jest o coś innego."""
    if J == "pl":
        return m[1] if (m := ZAMYKA.match(pytanie)) else ""
    return next((co for co, napisy in PYTA_O_ZAMKNIECIE.items() if any(_z_napisow(n).match(pytanie) for n in napisy)), "")


def od_siebie(pytanie: str) -> str:
    """Proces pyta w imieniu agenta („Pozwolić agentowi wysłać…?”), a tu klika sama Sowa."""
    if J != "pl":
        for stare, nowe in W_SWOIM_IMIENIU:
            pytanie = stare.sub(nowe, pytanie)
        return pytanie
    for stare, nowe in (("Pozwolić agentowi na krok", "Mogę zrobić krok"), ("Pozwolić agentowi ", "Mogę "), ("nie mówi agentowi", "nie mówi mi"), ("Pozwolić mu ", "Mogę ")):
        pytanie = pytanie.replace(stare, nowe)
    return pytanie


def blok(b: dict) -> dict:
    return b if b["type"] != "image" else {"type": "image", "source": {"type": "base64", "media_type": b["mimeType"], "data": b["data"]}}


class WlasnyEkran:
    def __init__(self, agenci):
        self.agenci, self.zdarzenia, self.zamek = agenci, queue.Queue(), threading.Lock()
        self.raz = False       # na ostatnie pytanie odpowiedział sędzia, a nie człowiek
        self.o_co: dict = {}   # czego nie widać w ostatnim pytaniu: nazwa przycisku i cała treść (tryb auto)
        self.nr, self.zajety = 0, False   # zajety: od ostatniego odłożenia Sowa coś tam otworzyła albo zrobiła
        agenci.obok = self.zdarzenia.put

    def popros(self, co: str, dane: dict, stop: threading.Event, na_krok=lambda opis: None, na_pytanie=lambda tresc: (False, ""), limit_s: float = NAJDLUZEJ_S) -> tuple[list[dict], bool, bool]:
        """Jedna prośba do procesu agentów. Zwraca (bloki dla modelu, czy to błąd, czy wszystkie kroki wyszły)."""
        with self.zamek:
            while not self.zdarzenia.empty():   # reszta po zatrzymanym zadaniu
                self.zdarzenia.get_nowait()
            self.nr += 1
            self.agenci._wyslij(t="okno", id=NUMER, nr=self.nr, co=co, dane=dane)
            koniec = time.time() + limit_s
            while True:
                if stop.is_set():
                    self.agenci._wyslij(t="przerwij", id=NUMER)
                    raise Przerwano
                try:
                    zd = self.zdarzenia.get(timeout=0.05)
                except queue.Empty:
                    if time.time() < koniec:
                        continue
                    self.agenci._wyslij(t="przerwij", id=NUMER)
                    raise ToolError("Mój ekran nie odpowiada. Zrób to na ekranie użytkownika albo powiedz, że teraz się nie da.") from None
                if zd is None or zd["t"] in ("blad", "zatrzymany"):
                    raise ToolError(" ".join(t for t in ((zd or {}).get("tekst"), (zd or {}).get("szczegoly")) if t) or "Program, który prowadzi mój ekran, padł w trakcie. Spróbuj jeszcze raz.")
                if zd["t"] == "krok" and zd["nr"] == self.nr:
                    na_krok(zd["opis"])
                elif zd["t"] == "pyta":
                    self.agenci._wyslij(t="widac", id=NUMER, pid=zd["pid"])   # to pytanie nie stoi w kolejce wieści: pokazuje się od razu
                    self.o_co = zd
                    zgoda, czemu = na_pytanie(zd["tresc"])
                    self.agenci._wyslij(t="odpowiedz", id=NUMER, pid=zd["pid"], zgoda=zgoda, czemu=czemu, raz=self.raz)
                elif zd["t"] == "okno" and zd["nr"] == self.nr:
                    return [blok(b) for b in zd["bloki"]], zd["blad"], zd["udane"]
                koniec = time.time() + limit_s

    def oddaj(self):
        """Użytkownik chce zobaczyć program u siebie: okna wracają od razu, a nie dopiero po chwili."""
        if not self.zajety or self.zamek.locked():
            return
        self.zajety = False
        try:
            self.popros("odloz", {}, threading.Event(), limit_s=NA_ODLOZENIE_S)
        except ToolError as blad:
            print(f"  (własny ekran: {blad})")

    def narzedzie(self, sowa, z, pulpit):
        def na_krok(opis: str):
            oddaje, oglada = (opis.startswith("Oddaję"), opis.startswith("Oglądam")) if J == "pl" else (_z_napisow(*ODDAJE).match(opis), _z_napisow(*OGLADA).match(opis))
            sowa.pokaz_akcje(z, opis if oddaje else t("{opis} w tle", opis=opis))
            if not oglada:
                z.akcje.append(t("{opis} (na swoim ekranie)", opis=opis))

        def na_pytanie(tresc: str) -> tuple[bool, str]:
            z.czemu_nie = ""
            z.osadzone = False
            zamyka = co_zamyka(tresc)   # zamknięte okno da się otworzyć, więc obowiązują te same zasady co przy cmd+w i cmd+q
            zgoda = sowa.potwierdz(z, pulpit, SimpleNamespace(member="moj_ekran", input=SimpleNamespace(), pytanie=od_siebie(tresc), ryzyko="zamyka" if zamyka else "nieodwracalne",
                                                              skrot={"okno": "cmd+w", "program": "cmd+q"}.get(zamyka, ""),
                                                              **{k: self.o_co[k] for k in ("cele", "calosc", "enter", "wazny", "obraz", "opis") if k in self.o_co}))
            self.raz = z.osadzone
            z.wstrzymana = z.wstrzymana or not zgoda
            return zgoda, "" if zgoda else z.czemu_nie

        @beta_tool(name="moj_ekran", description=OPIS, input_schema=SCHEMAT)
        def moj_ekran(co: str, **dane: Any):
            if z.stop.is_set():
                raise Przerwano
            dziala = co not in ("lista", "zobacz")
            z.zaczete += dziala
            if co not in POTRZEBUJE and co != "lista":
                raise ToolError("co to: otworz, zobacz, zrob, zamknij albo lista.")
            if not dane.get(POTRZEBUJE.get(co, ""), co == "lista"):
                raise ToolError(f"Przy {co} podaj też {POTRZEBUJE[co]}.")
            if co == "zrob" and not dane.get("kroki"):
                raise ToolError("Przy zrob podaj kroki.")
            if sowa.arg.na_sucho:
                z.udane += dziala
                return "[na sucho: na własnym ekranie nic się nie stało]"
            self.zajety = self.zajety or co != "lista"   # samo obejrzenie okna z Docka też stawia je na jej ekranie
            if dziala:
                po_akcji = z.po_akcji
                sowa.zanotuj(z, f"moj_ekran {co}")
                z.po_akcji, z.dowod = po_akcji, False   # ekran użytkownika się przez to nie zmienił
            bloki, blad, udane = self.popros(co, dane, z.stop, na_krok, na_pytanie)
            if blad:
                raise ToolError("\n".join(b["text"] for b in bloki if b["type"] == "text") or "Nie wyszło.")
            z.udane += dziala and udane   # bez tego gotowa odpowiedź poszłaby mimo kroku, który nie wyszedł
            return bloki

        return moj_ekran
