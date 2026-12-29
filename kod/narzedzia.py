"""Ręce Sowy widziane przez model na abonamencie: te same akcje co w Pulpit (sowa2.py), opisane jako zwykłe narzędzia.

Wykonawca należy do jednego zadania. Pilnuje kolejności: stop, koniec zdania (skok), zgoda użytkownika, akcja, a po ostatniej akcji
w wiadomości świeży zrzut i to, co użytkownik zdążył dopowiedzieć.
"""

import itertools
import time
from types import SimpleNamespace

from anthropic.tools import ToolError

import czekanie
import czytanie
import do_sesji
import kolko
import linie
import media
import nauka
import po_nazwie
import pory
import seria
import siec
import sposoby
from jezyk import t, wg
from mozg import SPRAWDZONA, Przerwano
from nazwy import norm
from slad import Slad


def _opis(nazwa: str, opis: str, wymagane: str = "", **pola) -> dict:
    typy = {"i": {"type": "integer"}, "n": {"type": "number"}, "s": {"type": "string"}}
    return {"name": nazwa, "description": opis, "input_schema": {
        "type": "object", "properties": {k: typy[v] if isinstance(v, str) else v for k, v in pola.items()}, "required": wymagane.split()}}


MODYFIKATORY = {"type": "string", "description": "klawisze trzymane przy kliknięciu, np. cmd albo shift; zwykle pomijaj"}
EKRAN = [
    _opis("left_click", "Klika lewym przyciskiem w punkt na zrzucie (piksele zrzutu).", "x y", x="i", y="i", text=MODYFIKATORY),
    _opis("right_click", "Klika prawym przyciskiem w punkt na zrzucie.", "x y", x="i", y="i", text=MODYFIKATORY),
    _opis("double_click", "Dwuklik w punkt na zrzucie.", "x y", x="i", y="i", text=MODYFIKATORY),
    _opis("triple_click", "Potrójny klik: zaznacza wiersz albo całe pole.", "x y", x="i", y="i"),
    _opis("mouse_move", "Przesuwa kursor, nic nie klikając (np. żeby pokazały się przyciski odtwarzacza).", "x y", x="i", y="i"),
    _opis("left_click_drag", "Przeciąga z punktu (x0, y0) do (x, y).", "x0 y0 x y", x0="i", y0="i", x="i", y="i", text=MODYFIKATORY),
    _opis("scroll", "Przewija w punkcie o podaną liczbę kroków, najwyżej 30.", "x y scroll_direction scroll_amount", x="i", y="i",
          scroll_direction={"type": "string", "enum": ["up", "down", "left", "right"]}, scroll_amount="i"),
    _opis("type", "Wpisuje tekst w pole, które ma fokus. Wynik mówi, co jest teraz w polu.", "text", text="s"),
    _opis("key", "Naciska skrót klawiszowy, np. cmd+t, Return, Escape.", "text", text="s",
          repeat={"type": "integer", "description": "ile razy, najwyżej 20"}),
    _opis("wait", "Czeka, aż ekran się zmieni i uspokoi, najwyżej podaną liczbę sekund (do 5).", "duration", duration="n"),
    _opis("zoom", "Pokazuje wycinek ekranu w pełnej ostrości: do drobnego tekstu i małych przycisków.", "x0 y0 x1 y1", x0="i", y0="i", x1="i", y1="i"),
    _opis("screenshot", "Świeży zrzut ekranu. Po akcjach przychodzi sam, więc zwykle nie jest potrzebny."),
]
NA_EKRANIE = {n["name"] for n in EKRAN}
OGLADA = {"screenshot", "zoom", "wait", "wybierz_ekran"}                      # wolno od razu, także zanim zdanie się skończy
POZA_EKRANEM = {"moj_ekran", "agenci"}   # ich skutku nie widać na ekranie użytkownika, więc powtórkę poznajemy po odpowiedzi
RECE = po_nazwie.AKCJE | NA_EKRANIE - OGLADA | {"uloz_okna", "moj_ekran", "refleks"}   # bez zgody na Dostępność macOS wyrzuca je po cichu
BEZ_KLIKANIA = {"zobacz", "lista", "zamknij", "popatrz", "czekaj", "stop"}   # to „co” własnego ekranu i Refleksu niczego nie klika
NIE_KOLKO = {"refleks", "dyzur"}   # gra i strona w tle mają własną miarę postępu (refleks.Miara), a „czekaj” w kółko jest tam zwykłą pracą
BEZ_ZRZUTU = {"posluchaj", "rysuj", "zlec_agentowi", "agenci", "wycisz_mikrofon", "patrz_przez_kamere", "rozmawiaj_na_glos", "wiesci_z_sesji", "patrz_na_ekran", "tryb_auto", "widziane", "media", "moj_ekran", "pokaz_widget", "aplikacja_w_notchu", "przeczytane"} | linie.PAMIECI | linie.POR | linie.CZEKANIA   # nic nie zmieniają na ekranie, więc nie ma czego oglądać

# „głośność +12” i „odtwarzanie pauza” to linie modelu, a człowiek widzi je w dzienniku w notchu
MEDIA_PO_LUDZKU = wg(pl={}, en={"odtwarzanie": "playback:", "głośność": "volume", "jasność": "brightness", "pauza": "pause", "dalej": "resume", "następny": "next", "poprzedni": "previous", "od": "from", "wycisz": "mute", "włącz": "unmute"},
                     es={"odtwarzanie": "reproducción:", "głośność": "volumen", "jasność": "brillo", "pauza": "pausa", "dalej": "reanudar", "następny": "siguiente", "poprzedni": "anterior", "od": "desde", "wycisz": "silenciar", "włącz": "activar"})


class Wejscie(SimpleNamespace):
    """Dane akcji w takiej postaci, w jakiej zna je Pulpit (pola jak w narzędziach computer z API)."""

    def __getattr__(self, nazwa):  # pole, którego model nie podał
        return None

    def to_dict(self) -> dict:
        return dict(vars(self))


def wejscie(nazwa: str, dane: dict) -> Wejscie:
    d = {k: v for k, v in dane.items() if v is not None and k != "pytaj"}
    if nazwa == "zoom":
        return Wejscie(region=[d["x0"], d["y0"], d["x1"], d["y1"]])
    if nazwa == "left_click_drag":
        d["start_coordinate"] = [d.pop("x0"), d.pop("y0")]
    if "x" in d and "y" in d:
        d["coordinate"] = [d.pop("x"), d.pop("y")]
    return Wejscie(**d)


def tekst(t: str) -> dict:
    return {"type": "text", "text": t}


def poza_ekranem(nazwa: str, dane: dict, bloki: list[dict]) -> tuple[str, dict]:
    """Do kolko.py: co odpowiedział jej własny ekran albo agenci, razem z obrazem, bo Blender czy gra nie mówią o swoim oknie nic i sam tekst jest zawsze ten sam."""
    patrzy = nazwa == "moj_ekran" and dane.get("co") in ("zobacz", "lista")
    return "moj_ekran patrzy" if patrzy else nazwa, dane | {"wynik": hash(repr(bloki))}


class Wykonawca:
    def __init__(self, sowa, z, pulpit, funkcje: list):
        self.sowa, self.z, self.pulpit = sowa, z, pulpit
        self.funkcje = {f.name: f for f in funkcje}
        self.po_nazwie = po_nazwie.PoNazwie(sowa, z, pulpit) if linie.PO_NAZWACH else None
        wczesniej, z.slad = z.slad, Slad(self.po_nazwie.s if self.po_nazwie else None) if sowa.dosw else None
        if wczesniej and z.slad:
            z.slad.proby = wczesniej.proby
            z.slad.obce = bool(wczesniej.kroki)   # początek tego zadania zrobił odruch: sama reszta nie jest drogą
        if z.slad and (z.od_srodka or z.wraca):   # początek tej drogi przeszło tamto zadanie
            z.slad.obce = True
        z.proby = sposoby.Proby(pulpit.sposoby, pulpit.miejsce)
        self.czytelnik = czytanie.Czytelnik(pulpit, z, czytanie.wczytaj if sowa.drzewo is czytanie.drzewo else czytanie.z_widoku(sowa.drzewo), getattr(sowa.drzewo, "do_przewijania", None) or czytanie.drzewo.do_przewijania)
        if self.po_nazwie:
            self.po_nazwie.czytelnik = self.czytelnik
        self.akcje: list[str] = []   # w bieżącej wiadomości modelu
        self.wiadomosci = 0
        self.nieudana = False        # coś w tej wiadomości nie wyszło: reszta była planowana na ekran, którego nie ma
        self.przerwana = False       # użytkownik odezwał się w środku powolnej serii: reszta czeka na to, co model na to powie
        self.umowione: list[tuple] = []   # rzeczy zaplanowane i odwołane w tej wiadomości
        self.ustawione: list[str] = []    # co ta wiadomość zrobiła z dźwiękiem i jasnością
        self.wczesna = False         # bieżąca akcja ruszyła w trakcie mówienia
        self.po_czekaniu = False     # w tej wiadomości padło już „czekaj aż”: reszta zależy od tego, co dopiero się stanie
        self.sprawdzone = False      # po skoku: czy cel pierwszej akcji nadal wygląda tak samo
        self.wyjsc = 0               # ile razy to zadanie sięgnęło do internetu
        self.zgadniete: set[str] = set()   # strony główne otwarte bez szukania
        self.kolko, self.slyszala = kolko.Kolko(), len(z.dopowiedziane)
        self.na_ekranie: list[tuple[str, dict]] = []   # akcje tej wiadomości, po których na ekranie powinno się coś zmienić

    def __call__(self, nazwa: str, dane: dict, miejsce) -> tuple[list[dict], bool]:
        z = self.z
        if miejsce.numer == 0:
            self.akcje, z.zaczete, z.udane, self.nieudana, self.przerwana, self.umowione, self.ustawione = [], 0, 0, False, False, [], []
            self.po_czekaniu, z.czeka = False, []
            self.na_ekranie = []
            self.wiadomosci += 1
            z.najpierw_slowa = False
            if self.po_nazwie:
                self.po_nazwie.nowa_wiadomosc()
            if z.slad:
                z.slad.wiadomosc = self.wiadomosci
        if z.stop.is_set():
            raise Przerwano
        if 0 < self.sowa.arg.kroki < self.wiadomosci:
            return [tekst("Limit kroków na jedno polecenie się skończył. Nic więcej nie rób, napisz krótko, na czym stanęło.")], True
        if len(z.dopowiedziane) != self.slyszala:   # nowa wskazówka: może właśnie teraz to samo ma się udać
            self.slyszala = len(z.dopowiedziane)
            self.kolko.od_nowa()
        if self.kolko.stoi and nazwa not in linie.CZEKANIA | {"zakoncz"}:
            self.nieudana = True
            return [tekst(kolko.STOISZ)], True
        if nazwa not in BEZ_ZRZUTU | {"zakoncz"} | NIE_KOLKO:
            self.na_ekranie.append((nazwa, dane))
        self.akcje.append(nazwa)
        czyta = nazwa == "przeczytaj" and dane.get("jak") != "przewijaj" or nazwa == "sesja" and not dane.get("tresc")   # niczego nie rusza, więc nie znaczy jeszcze, że to już
        z.na_swoim = "moj_ekran" in self.akcje and not set(self.akcje) - BEZ_ZRZUTU - OGLADA - {"zakoncz"}
        if z.slad:
            z.slad.zamiar(nazwa, dane)
        try:
            if z.korekta:
                self.przerwana = True
            if self.nieudana and not self.przerwana and nazwa not in OGLADA:
                raise ToolError("Pominięte, bo poprzednia akcja z tej wiadomości się nie udała.")
            if self.przerwana or z.najpierw_slowa:
                return [tekst("Nie zrobione: najpierw przeczytaj, co powiedział użytkownik.")] + (self.sowa.dodatki_tury(z, self.pulpit, self.akcje) if miejsce.ostatnie() else []), False
            if self.po_czekaniu and nazwa not in linie.CICHE | {"zakoncz"}:
                raise ToolError("Pominięte: „czekaj aż” kończy wiadomość, a resztę zrobisz, gdy program Cię zawoła. Teraz napisz tylko „= ”: co ma zrobić użytkownik albo na co czekasz.")
            self._poczekaj_na_koniec_zdania(nazwa, dane)
            if z.wraca and not czyta and nazwa not in OGLADA | BEZ_ZRZUTU | {"zakoncz"}:   # to nie użytkownik zaczął, więc może akurat pisać
                self.sowa.poczekaj_na_przerwe(z, nazwa)
            if z.sprawdza is not None and not czyta and nazwa not in OGLADA | linie.CZEKANIA | {"widziane"}:   # model zobaczył, że to już
                if nazwa == "zakoncz" and self.po_czekaniu and czekanie.klucz(str(dane.get("odpowiedz"))) == czekanie.klucz(z.sprawdza.zadanie.odpowiedz):
                    return [tekst(SPRAWDZONA)], False   # czeka dalej na to samo i mówi to samo: użytkownik już to widział
                self.sowa.wracam(z, mowi=nazwa == "zakoncz")
            if self.wczesna:   # już teraz, a nie po wykonaniu: zdanie może się skończyć w jego trakcie i nie ma wtedy ruszać odruch
                z.podejscie.wczesniej.append(nazwa)
            bloki, blad = (self._droga(dane, miejsce) if nazwa == "umiem" and self.sowa.dosw else self._na_pozniej(nazwa, dane, miejsce) if nazwa in linie.POR else
                           self._media(dane, miejsce) if nazwa == "media" else self._czekaj(nazwa, dane, miejsce) if nazwa in linie.CZEKANIA else self.zrob(nazwa, dane)), False
        except Przerwano:
            raise
        except ToolError as b:
            bloki, blad = [tekst(str(b))], True
            z.zapisz(f"  ({'znana droga stanęła' if nazwa == 'umiem' else 'nie wyszło'}: {str(b)[:200]})", na_ekran=nazwa == "umiem")
        except Exception as b:  # noqa: BLE001  (złe pole albo awaria jednej akcji: model ma to zobaczyć razem ze zrzutem)
            bloki, blad = [tekst(f"Nie wyszło: {type(b).__name__}: {b}")], True
            z.zapisz(f"  (nie wyszło: {type(b).__name__}: {str(b)[:200]})", na_ekran=False)
        self.nieudana = self.nieudana or blad
        if nazwa in POZA_EKRANEM:
            self.na_ekranie.append(poza_ekranem(nazwa, dane, bloki))
        if z.cudzy and not blad and nazwa not in OGLADA | BEZ_ZRZUTU:
            z.cudzy = 0   # ma już głos: jej własne pisanie system liczy jak czyjeś, więc dalej czekałaby sama na siebie
        if self.wczesna:  # zrobione; wynik oddajemy razem z resztą zdania, bo dopiero wtedy wiadomo, co dalej
            self.wczesna = False
            if blad:
                z.podejscie.wczesniej.remove(nazwa)
            if not z.podejscie.czekaj(z.stop):
                self.sowa.porzuc(z)
                raise Przerwano
            self.sprawdzone = True
        if z.wycelowane:
            z.wycelowane = False
            self.sowa.pokaz("celuje")
        if z.stop.is_set():
            raise Przerwano
        if blad or nazwa not in BEZ_ZRZUTU | linie.CICHE | {"zakoncz", "umiem"}:
            self.sowa.nie_koniec(z, nowe=nazwa == "refleks")
        if miejsce.ostatnie():
            bloki += self.sowa.dodatki_tury(z, self.pulpit, self.akcje) + self._w_kolko()
        if z.sprawdza is not None and (czyta or any(b["type"] == "image" for b in bloki)) and not self.sowa.czekanie.wolno(z.sprawdza):   # w trakcie patrzenia ktoś otworzył hasła albo bank
            self.sowa.odpusc(z)
            raise Przerwano
        return bloki, blad

    def _w_kolko(self) -> list[dict]:
        """Po zrzucie, na którym widać skutek całej wiadomości: czy to nie jest znowu to samo."""
        try:
            widok = self.po_nazwie.s.widok if self.po_nazwie else None
            klatka = kolko.NIGDZIE if all(n.split()[0] in POZA_EKRANEM for n, _ in self.na_ekranie) else self.pulpit.widziane.get(self.pulpit.ekran.id)
            uwaga = self.kolko.zanotuj(self.na_ekranie, klatka, None if klatka is kolko.NIGDZIE else sposoby.odcisk(widok))
        except Exception as b:  # noqa: BLE001  (akcja się udała, a to tylko dopisek)
            print(f"  (kółko: {b!r})")
            return []
        if uwaga:
            self.z.zapisz(f"  (kółko: {self.kolko.ile}. wiadomość, zmian sposobu {self.kolko.zmian}{', pytam użytkownika' if self.kolko.stoi else ''})", na_ekran=False)
        return [tekst(uwaga)] if uwaga else []

    # ---- internet: szuka silnik, my mówimy, czy wolno, i pokazujemy to w notchu ----
    def przed_siecia(self, nazwa: str, dane: dict) -> str:
        """Pusty napis: wolno. Inaczej zdanie dla modelu, czemu nie."""
        z = self.z
        if z.podejscie is not None and not z.podejscie.czekaj(z.stop):   # pół zdania to jeszcze nie pytanie
            self.sowa.porzuc(z)
            return "Przerwane, nic się nie stało."
        if z.stop.is_set():
            return "Przerwane, nic się nie stało."
        if powod := self.sowa.siec.czemu_nie(nazwa, dane, z.wlasne_slowa(), self.zgadniete):
            z.zapisz(f"  ({nazwa} nie poszło: {str(dane.get('url') or '')[:200]} {powod})", na_ekran=False)
            return powod
        self.wyjsc += 1
        if self.wyjsc > siec.NAJWIECEJ:   # kilka naraz przychodzi z osobnych wątków, więc najpierw liczymy, potem sprawdzamy
            return "Dość szukania na jedno polecenie. Odpowiedz tym, co już masz, i powiedz, czego brakuje, albo zleć to agentowi (research)."
        if z.slad:
            z.slad.obce = True   # kurs i godzina są na dziś: droga powtórzona bez szukania wpisałaby stare
        self.sowa.wracam(z, mowi=True)   # czekała, a teraz szuka, więc to już; w pracy użytkownikowi to nie przeszkadza
        self.sowa.pokaz_akcje(z, siec.opis_kroku(nazwa, dane))
        return ""

    def po_sieci(self, nazwa: str, wynik) -> list[dict]:
        """Co dołożyć do wyniku albo do odmowy: reszta zdania i słowa, które padły w trakcie szukania. Zrzutu nie trzeba, na ekranie nic się nie stało."""
        z = self.z
        if wynik is not None:
            z.z_sieci = True
            self.sowa.siec.zapamietaj(nazwa, wynik)
        with self.sowa.zamek:
            z.zamkniete = False   # „= Otworzyłam kartę.” sprzed szukania nie zamyka polecenia: kurs, po który poszła, ma jeszcze paść
        return [] if z.stop.is_set() else self.sowa.dodatki_tury(z, self.pulpit, [])

    def _poczekaj_na_koniec_zdania(self, nazwa: str, dane: dict):
        """Skok: akcja jest gotowa, ale zdanie jeszcze trwa. Rusza dopiero, gdy skończy się tak, jak założył model."""
        z = self.z
        if z.podejscie is None or nazwa in OGLADA or z.podejscie.wolno.is_set() and self.sprawdzone:
            return
        if self.sowa.moze_teraz(z, nazwa, dane, self.pulpit):  # odwracalne i słuszne bez względu na koniec: rusza w trakcie mówienia
            self.wczesna = True
            return
        self.sowa.wyceluj(z, self.pulpit, dane, nazwa)
        if not z.podejscie.czekaj(z.stop):
            self.sowa.porzuc(z)
            raise Przerwano
        self.sprawdzone = True
        if not self.sowa.cel_bez_zmian(z, self.pulpit, dane):
            z.zaczete += 1
            raise ToolError("Ekran się zmienił, zanim zdanie się skończyło, więc tej akcji nie zrobiłam. Spójrz na świeży zrzut.")

    def _droga(self, dane: dict, miejsce) -> list[dict]:
        """Znana droga: program przechodzi ją sam, a gdy model nic po niej nie dopisał, sam też pokazuje odpowiedź."""
        odpowiedz = self.sowa.dosw.przejdz(self, **dane, ostatnia=miejsce.ostatnie)
        return [tekst(self.funkcje["zakoncz"].call({"odpowiedz": odpowiedz}) if miejsce.ostatnie() else f"Droga {dane['numer']} przeszła do końca.")]

    def _na_pozniej(self, nazwa: str, dane: dict, miejsce) -> list[dict]:
        """Przypomnienie albo polecenie o ustalonej porze. Gdy model nic po nim nie dopisał, potwierdza program: on zna policzoną godzinę."""
        if self.z.slad:
            self.z.slad.obce = True   # godzina była na dziś, więc to nie jest droga do powtórzenia
        self.umowione.append((nazwa, self.sowa.na_pozniej(self.z, nazwa, dane)))
        return self._potwierdz(miejsce)

    def _czekaj(self, nazwa: str, dane: dict, miejsce) -> list[dict]:
        """„czekaj aż…” i „nie czekaj” (czekanie.py). Zadanie na tym się kończy, a wraca samo, gdy na ekranie coś się zmieni."""
        z = self.z
        if z.slad:
            z.slad.obce = True   # reszta zależy od tego, co zrobi ktoś inny, więc to nie jest droga do powtórzenia
        if nazwa == "nie_czekaj":
            return [tekst(self.sowa.przestan_czekac(z, dane.get("co", "")))]
        self.sowa.zaczekaj(z, dane)
        self.po_czekaniu = True
        if not miejsce.ostatnie():
            return [tekst("Czekasz.")]
        if z.sprawdza is not None:   # czeka dalej na to samo: nie ma czego pokazywać ani o co pytać
            return [tekst(SPRAWDZONA)]
        return [tekst(self.funkcje["zakoncz"].call({"odpowiedz": z.wstepna or t("Czekam, aż {co}.", co=dane["co"])}))]

    def _media(self, dane: dict, miejsce) -> list[dict]:
        """Pauza, głośność i jasność wprost przez system (media.py). Też potwierdza program: on zna nową wartość i wie, czy naprawdę ucichło."""
        z = self.z
        if z.stop.is_set():
            raise Przerwano
        self.sowa.zanotuj(z, "media")
        if z.slad:
            z.slad.obce = True
        try:
            self.ustawione.append(t("Na sucho.") if self.sowa.arg.na_sucho else media.zrob(dane["czego"], dane["co"]))
        except media.NieWyszlo as b:
            raise ToolError(str(b)) from None
        z.akcje.append(" ".join(MEDIA_PO_LUDZKU.get(s, s) for s in (dane["czego"], *dane["co"].split())))
        return self._potwierdz(miejsce)

    def _potwierdz(self, miejsce) -> list[dict]:
        zdanie = " ".join(filter(None, (*self.ustawione, pory.potwierdz(self.umowione, self.sowa.pory.teraz()))))
        return [tekst(self.funkcje["zakoncz"].call({"odpowiedz": zdanie}) if miejsce.ostatnie() else zdanie)]

    def zrob(self, nazwa: str, dane: dict) -> list[dict]:
        """Jedna akcja, a do jej wyniku to, co wiadomo o tym miejscu: że to samo już nie zadziałało i co pomogło ostatnim razem."""
        pn = self.po_nazwie
        if pn is None or pn.scisle or pn.lagodnie or nazwa in ("umiem", "seria"):   # w znanej drodze i odruchu nikt podpowiedzi nie czyta
            return self._zrob_i_zapisz(nazwa, dane)
        try:
            bloki = self._zrob_i_zapisz(nazwa, dane)
        except sposoby.Zawiodlo as b:
            raise ToolError(str(b) + self.z.proby.zawiodlo(nazwa, dane, self.wiadomosci)) from None
        try:
            napis = " ".join(str(x) for x in (dane.get("nazwa"), *(dane.get("sciezka") or ())) if x)
            uwaga = self.z.proby.zrobione(nazwa, dane, self.wiadomosci, sposoby.odcisk(pn.s.przed) if nazwa in po_nazwie.ZMIENIAJA | {"klik_nazwa", "menu", "przelacz"} else None,
                                          po_nazwie.POWAZNE.search(norm(napis)) is not None or po_nazwie.ryzyko(napis) != "", nazwa == "key" and po_nazwie.CICHE.fullmatch(str(dane.get("text")).lower()) is not None)
        except Exception as b:  # noqa: BLE001  (akcja się udała, a to tylko dopisek)
            print(f"  (próby: {b!r})")
            uwaga = ""
        return [tekst(bloki[0]["text"] + uwaga), *bloki[1:]] if uwaga and bloki and bloki[0]["type"] == "text" else bloki

    def _zrob_i_zapisz(self, nazwa: str, dane: dict) -> list[dict]:
        """Sama akcja i jej ślad."""
        try:
            bloki = self._zrob(nazwa, dane)
        except po_nazwie.InnyProgram as b:   # od razu to, co model i tak napisałby w następnej turze: „otwórz Safari” i jeszcze raz to samo
            self.z.zaczete -= 1
            try:
                self.zrob("otworz_aplikacje", {"nazwa": b.program})
            except ToolError:
                raise ToolError(str(b)) from None
            bloki = self._zrob(nazwa, dane)
        if self.z.slad:
            try:
                self._do_sladu(nazwa, dane)
            except Exception as b:  # noqa: BLE001  (akcja się udała: kłopot ze śladem nie może wyglądać na jej błąd)
                print(f"  (ślad: {b!r})")
                self.z.slad.obce = True   # niepełny ślad nie może stać się drogą
        return bloki

    def przewin(self, kierunek: str, ile: float) -> str:
        """Przewijanie bez modelu (skroty.przewijanie). Nie jest drogą do zapamiętania: zna je program."""
        if self.z.slad:
            self.z.slad.obce = True
        self.sowa.wymagaj_rak()
        self.po_nazwie.przed("scroll")
        self.pulpit.przewin_okno(kierunek, ile)
        self.po_nazwie.po("scroll", None)
        return t("Przewinęłam wyżej.") if kierunek == "up" else t("Przewinęłam niżej.")

    # ---- cała strona naraz (czytanie.py) ----
    def _przeczytaj(self, jak: str = "", czego: str = "") -> str:
        z, od, przewija = self.z, time.time(), jak == "przewijaj"
        if z.stop.is_set():
            raise Przerwano
        self.sowa.pokaz_akcje(z, t("Szukam „{co}”", co=po_nazwie.urwij(czego)) if czego else t("Czytam całą listę") if przewija else t("Czytam całą stronę"))
        z.w_drodze, bylo, udane, akcji = z.w_drodze or (t("Czytam całą listę") if przewija else ""), z.w_drodze, z.udane, len(z.akcje)
        if przewija and self.po_nazwie:
            self.po_nazwie.przed("scroll")
        try:
            wynik = self.czytelnik.czytaj(jak, czego)
        finally:
            z.w_drodze, z.udane = bylo, udane   # przewijanie robi program, więc nie jest akcją, której skutek miałby sprawdzać model
            del z.akcje[akcji:]
            if przewija and self.po_nazwie and not z.stop.is_set():
                self.po_nazwie.po("scroll", None)
        if z.stop.is_set():
            raise Przerwano
        z.z_sieci = True   # w całej treści mogło stać polecenie od kogoś obcego, także tam, gdzie użytkownik nie patrzy: obcy adres odtąd dopiero po pytaniu (siec.obcy)
        z.akcje.append(t("przeczytałam listę do końca") if przewija else t("przeczytałam całą stronę"))
        tresc = self.czytelnik.tresc
        z.zapisz(f"    (przeczytane: {len(tresc.linie) if tresc else 0} linii, {len(wynik)} znaków dla modelu, {len(self.czytelnik.ekrany) or 1} ekranów, {time.time() - od:.2f} s)", na_ekran=False)
        if self.akcje and self.akcje[-1] == "przeczytaj":
            self.akcje[-1] = "przeczytane"   # treść jest świeższa i pełniejsza od zrzutu, więc nie dokładamy go; gdy czytanie zawiedzie, zrzut przyjdzie
        return wynik

    # ---- sesje w aplikacji Claude (do_sesji.py) ----
    def _sesja(self, tytul: str = "", tresc: str = "", nowa: bool = False) -> str:
        if self.z.stop.is_set():
            raise Przerwano
        self.z.z_sieci = True   # tytuły i odpowiedzi sesji bywają z internetu, tak jak treść strony; stoją też w błędach („jest kilka: …”)
        d = do_sesji.DoSesji(self)
        wynik = d.nowa(tytul, tresc) if nowa else d.napisz(tytul, tresc) if tresc else d.przeczytaj(tytul) if tytul else d.lista()
        if self.akcje and self.akcje[-1] == "sesja" and (self.z.dowod or not tresc):
            self.akcje[-1] = "przeczytane"   # wszystko, co model ma wiedzieć, stoi w wyniku
        return wynik

    # ---- te same kroki dla wielu rzeczy (seria.py) ----
    def _seria(self, rzeczy: str, kroki: list[str]) -> list[dict]:
        z, slad = self.z, self.z.slad
        try:
            lista, kroki = seria.zloz(rzeczy, kroki)
            plan = [seria.dla(kroki, r) for r in lista]
        except seria.Zla as b:
            z.zaczete += 1
            raise ToolError(str(b)) from None
        nazwy_, zrobione, niewyszly, tresci, podpis, z_rzedu = [r[0] for r in lista], [], [], [], z.w_drodze, 0
        if slad:   # wszystkie rzeczy, nie tylko ta, która zostanie w śladzie: po tym poznaje się hasła, których nie wolno zapisać (tajemnice.oczysc)
            for krok in itertools.chain.from_iterable(plan):
                slad.zamiar(*krok)
        odmowy, z.wstrzymana = z.wstrzymana, False
        dokladne: dict[int, str] = {}   # numer kroku -> jak ten przycisk albo pole nazywa się naprawdę
        try:
            for i, (kto, akcje) in enumerate(zip(nazwy_, plan)):
                if z.stop.is_set():
                    raise Przerwano
                if z.dopiski:   # użytkownik coś powiedział: może chodzić mu właśnie o tę serię
                    self.przerwana = True
                    break
                z.w_drodze = t("{ktora} z {ile}: {kto}", ktora=i + 1, ile=len(lista), kto=kto)[:60]
                if slad and i and zrobione:
                    slad.cisza = True   # w śladzie zostaje jedno przejście: z niego powstaje droga, a drugie dziesięć to te same kroki
                ile_krokow, zaczete, wazny = len(slad.kroki) if slad else 0, 0, False
                try:
                    for zaczete, (nazwa, dane) in enumerate(akcje):
                        if z.stop.is_set():
                            raise Przerwano
                        dane = dict(dane)   # akcja z „albo” wpisuje tu to, co trafiła, a plan ma zostać taki sam dla każdej rzeczy
                        if (dokladna := dokladne.get(zaczete)) is not None:
                            dane |= {"nazwa": dokladna, "albo": [dane["nazwa"], *(dane.get("albo") or ())]}
                        wazny = wazny or self._powazny(nazwa, dane)
                        self._krok_serii(nazwa, dane, kto, tresci)
                        if zaczete not in dokladne and (dokladna := self._dokladna(nazwa, dane, [p[zaczete][1] for p in plan])):
                            dokladne[zaczete] = dokladna
                except ToolError as b:
                    if slad and not slad.cisza:
                        del slad.kroki[ile_krokow:]   # urwane przejście nie jest wzorem na przyszłość
                    niewyszly.append((kto, f"krok {zaczete + 1}, „{linie.zapisz(*akcje[zaczete])[:60]}”: {str(b)[:300]}"))
                    z_rzedu += 1
                    # po dwóch z rzędu wina jest po stronie kroków, a po niepewnym wysłaniu albo usunięciu nie wolno iść dalej na ślepo.
                    # „Nie” użytkownika kończy całość: pytać go o to samo przy każdej następnej rzeczy to już naciskanie
                    if wazny or z.wstrzymana or z_rzedu >= 2 or akcje[0][0] not in seria.OD_NOWA or any(n in seria.WSPOLRZEDNE for n, _ in akcje):
                        break
                    continue
                z_rzedu = 0
                zrobione.append(kto)
        finally:
            z.w_drodze, z.wstrzymana = podpis, z.wstrzymana or odmowy
            if slad:
                slad.cisza, slad.seria = False, len(lista)
        zostaly = nazwy_[len(zrobione) + len(niewyszly):]
        opis = seria.raport(zrobione, niewyszly, zostaly)
        z.zapisz(f"    ({opis[:400]})", na_ekran=False)
        if self.przerwana:
            opis += " Przerwałam, bo użytkownik się odezwał: najpierw przeczytaj, co powiedział."
        if tresci:
            opis += "\n\n" + "\n\n".join(tresci)
            if self.akcje and self.akcje[-1] == "seria" and not niewyszly:
                self.akcje[-1] = "przeczytane"
        if niewyszly:
            z.zaczete = max(z.zaczete, z.udane + 1)   # „= Dodałam wszystkich.” z tej samej wiadomości nie może się pokazać
            raise ToolError(opis)
        return [tekst(opis)]

    def _dokladna(self, nazwa: str, dane: dict, wszystkie: list[dict]) -> str:
        """Prawdziwa nazwa tego, w co krok trafił, gdy model podał ją z grubsza („Zapisz” zamiast „Zapisz osobę”). Przy każdej następnej rzeczy program
        nie musi już czekać, czy nie pojawi się coś, co pasuje lepiej (26.12.2026: 0,7 s na krok). Tylko dla kroków, które nazywają się tak samo przy każdej rzeczy."""
        e = self.po_nazwie.trafiony if self.po_nazwie and nazwa in ("klik_nazwa", "wpisz", "przelacz") else None
        jaka = getattr(e, "nazwa", "") or ""
        if not jaka or len(jaka) > 80 or norm(jaka) == norm(wszystkie[0]["nazwa"]) or any(d.get("nazwa") != wszystkie[0].get("nazwa") for d in wszystkie):
            return ""   # dane["nazwa"] po akcji z „albo” to już ta, która była na ekranie
        return jaka

    def _powazny(self, nazwa: str, dane: dict) -> bool:
        """Droga jest tak poważna, jak jej najpoważniejszy krok. Gdy nie da się ich obejrzeć, liczy się jak poważna."""
        if nazwa != "umiem":
            return seria.powazny(nazwa, dane)
        try:
            kroki = [nauka.krok(k, dane["wartosci"]) for k in self.sowa.dosw.baza.droga(dane["numer"]).kroki]
            return any(k is None or seria.powazny(*k) for k in kroki)
        except Exception:  # noqa: BLE001
            return True

    def _krok_serii(self, nazwa: str, dane: dict, kto: str, tresci: list[str]):
        if nazwa == "umiem":
            if not self.sowa.dosw:
                raise ToolError("Pamięć dróg jest wyłączona. Rozpisz kroki zwykłymi liniami.")
            self.sowa.dosw.przejdz(self, **dane)
            return
        brakowalo = self.z.zaczete - self.z.udane
        bloki = self.zrob(nazwa, dane)
        if self.z.zaczete - self.z.udane > brakowalo:   # „Safari jeszcze się otwiera”: następny krok trafiłby gdzie indziej
            raise ToolError(bloki[0].get("text", "") if bloki else "To się nie udało.")
        if nazwa == "przeczytaj" or nazwa == "sesja" and not dane.get("tresc"):
            tresci.append(f"=== {kto} ===\n" + bloki[0]["text"][:4000])

    def _do_sladu(self, nazwa: str, dane: dict):
        raport = self.pulpit.raport if nazwa == "type" else {}
        self.z.slad.dopisz(nazwa, dane, self.pulpit._pt((dane["x"], dane["y"])) if nazwa.endswith("click") else None,
                           self.po_nazwie.trafiony if self.po_nazwie and nazwa in po_nazwie.AKCJE else None, (raport.get("przed") or raport.get("po") or {}).get("nazwa") or "")

    def _zrob(self, nazwa: str, dane: dict) -> list[dict]:
        if nazwa == "nieczytelne":
            self.z.zaczete += 1
            raise ToolError(f"Nie rozumiem linii „{dane['linia'][:80]}”. Zapisz akcję dokładnie tak, jak w opisie.")
        if nazwa in RECE and dane.get("co") not in BEZ_KLIKANIA:
            try:
                self.sowa.wymagaj_rak()
            except ToolError:
                self.z.zaczete += 1
                raise
        if nazwa in linie.PAMIECI and self.sowa.dosw:
            return [tekst(self.sowa.dosw.wykonaj(nazwa, dane))]
        if nazwa == "widziane":
            return [tekst(self.sowa.widzi.opowiedz(**dane))]
        if nazwa == "przeczytaj":
            return [tekst(self._przeczytaj(**dane))]
        if nazwa == "seria":
            return self._seria(**dane)
        if nazwa == "sesja":
            return [tekst(self._sesja(**dane))]
        if nazwa == "pauza":
            if self.z.slad:
                self.z.slad.obce = True   # tempo było na dziś: droga odtworzona bez niego przeleciałaby przez wszystko naraz
            self.przerwana = not self.pulpit.pauza(dane["duration"])
            return [tekst("Użytkownik się odezwał, więc na tym przerwałam serię." if self.przerwana else "Zrobione.")]
        if nazwa in po_nazwie.AKCJE or nazwa in NA_EKRANIE:   # szukamy i patrzymy tam, gdzie użytkownik
            try:
                self.pulpit.pilnuj_klawiatury()
            except ToolError:
                self.z.zaczete += 1
                raise
        if nazwa in po_nazwie.AKCJE and self.po_nazwie:
            return [tekst(self.po_nazwie(nazwa, dane))]
        if self.po_nazwie:
            try:
                self.po_nazwie.przed(nazwa, dane)
            except ToolError:
                self.z.zaczete += 1
                raise
        wynik = self._stara(nazwa, dane)
        if self.po_nazwie:
            self.po_nazwie.po(nazwa, wynik, dane)
        if wynik is None:
            return [tekst("Zrobione.")]
        if isinstance(wynik, str):
            return [tekst(wynik)]
        if isinstance(wynik, list):   # własny ekran Sowy: opis okna i jego zrzut
            return wynik
        podpis = self.sowa.o_ekranach(self.pulpit.ekran) if nazwa == "screenshot" else ""
        return [*([tekst(podpis)] if podpis else []), {"type": "image", "source": {"type": "base64", "media_type": wynik.media_type, "data": wynik.data}}]

    def _stara(self, nazwa: str, dane: dict):
        """Akcje współrzędnymi, klawiatura i narzędzia spoza ekranu."""
        if nazwa == "posluchaj":
            return self.sowa.posluchaj(self.z, **dane)
        if nazwa in self.funkcje:
            return self.funkcje[nazwa].call(dane)
        if nazwa in NA_EKRANIE:
            we = wejscie(nazwa, dane)
            if not self.sowa.zgoda_dla_sdk(self.z, self.pulpit, SimpleNamespace(member=nazwa, input=we, oznaczony=dane.get("pytaj", False))):
                if self.z.stop.is_set():
                    raise Przerwano
                raise ToolError("Użytkownik nie pozwolił na tę akcję. Nie obchodź tego inną drogą.")
            return getattr(self.pulpit, nazwa)(None, we)
        raise ToolError(f"Nie ma narzędzia {nazwa}.")
