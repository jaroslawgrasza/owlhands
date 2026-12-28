"""Nadzorca dyżuru: ten sam Refleks, tylko zamiast okna na ekranie ma ukrytą stronę (pilnowanie/main.swift).

Program, piaskownica, notatki, film i pytania do modelu są te same co w refleks_rece.py. Różni się to, co stoi po drugiej stronie: o ramkę okna, klawiaturę, nazwę przycisku
pod klikiem i tekst odpowiada tu strona, a nie macOS, więc dyżur nie dotyka ani ekranu, ani myszy użytkownika, i działa przy zablokowanym Macu.

Nikt przy nim nie siedzi, dlatego zasady są ostrzejsze niż w grze:
- bez pytania tylko przegląda (zakładki, zwykłe linki, „następny tydzień”), a każdy inny przycisk naciska tylko wtedy, gdy użytkownik zgodził się na ten jeden, z nazwy, na tej jednej stronie, i tylko raz,
- zanim naciśnie, osobny model patrzy na stronę i potwierdza, że to dokładnie ta rzecz, na którą była zgoda,
- zgoda zużywa się przed klikiem, a nie po nim: przerwany w połowie dyżur nie zapisze nikogo dwa razy,
- strona nie jest odświeżana częściej niż co 15 sekund.
"""
import concurrent.futures
import contextlib
import ctypes
import itertools
import json
import os
import re
import sys
import threading
import time
import urllib.parse
from pathlib import Path

import jezyk
import refleks_rece as rr
import refleks_rzeczy
from jezyk import wszystkie
from refleks_rece import Zle, gospodarz

ODPOWIADA_S, WCZYTUJE_S, ODSWIEZA_CO_S = 2.0, 30.0, float(os.environ.get("DYZUR_ODSWIEZA_CO_S") or 15.0)
PRZESZKOD = 3                 # tyle razy z rzędu strona chciała logowania albo sprawdzała, czy to człowiek: wtedy woła użytkownika
# Trzy wzory niżej czytają napisy ze strony, więc znają wszystkie języki naraz. Hiszpańskie formy są wypisane do końca: samo „elimin…” łapałoby „eliminacje”, a „compr…” „comprehensive”.
WIAZE = re.compile(r"\b" + wszystkie(
    r"zapis\w*|zarezerw\w*|rezerw\w*|dołącz\w*|dopisz\w*|zgłoś\w*|potwierd\w*|zatwierd\w*|\w*akcept\w*|zgadzam|zgoda|wy[śs]lij\w*|um[óo]w\w*|zam[óo]w\w*|kup\w*|zap[łl]a[ćc]\w*|usu[ńn]\w*|wypisz\w*|anuluj\w*|odwołaj\w*|"
                   r"zajmij\w*|bior[ęe]|weź|wezm\w*|odbierz\w*|przyjmij\w*|aktywuj\w*|subskryb\w*|wyloguj\w*|tak|book\w*|reserv\w*|enrol\w*|join|register|sign ?(?:up|out)|log ?out|apply|confirm|submit|accept|agree|yes|send|buy|pay|checkout|"
                   r"order|delete|remove|cancel|claim|get|subscribe|unsubscribe|ok",
    r"approve|activate|withdraw|unenrol\w*|redeem|purchase|donate|rsvp|schedule (?:an?|my|your|now|it|this|appointment|visit|call)|request (?:an?|my|your|now|access)|add to (?:my |your )?(?:cart|bag|basket)|place (?:an? |my |your )?(?:order|bid)",
    r"inscr[ií]b\w*|inscripci[oó]n\w*|matric[uú]l\w*|matr[ií]cul\w*|ap[uú]nt(?:ar\w*|a|o|e|ate|ame|arme|ese)|[uú]nete|unir(?:me|se|te)?|[uú]nase|conf[ií]rm(?:ar\w*|al[oa]s?|o|a|e|en)|ac[eé]pt\w*|de acuerdo|sí|^si$|"
    r"env[ií](?:ar\w*|os?|é|en|emos|[ae](?:me|nos|se|les?)?(?:l[oa]s?)?)|m[aá]nd(?:ar\w*|o|[ae](?:me|nos|se|les?)?(?:l[oa]s?)?)|c[oó]mpr(?:ar\w*|al[oa]s?|as?|o|e|en)|p[aá]g(?:ar\w*|al[oa]s?|os?|a|ue|uel[oa]s?|uen)|"
    r"ped(?:ir\w*|idos?)|p[ií]d(?:e|a|o|el[oa]s?|al[oa]s?)|solic[ií]t(?:ar\w*|al[oa]s?|a|e|o|ud|udes)|elim[ií]n(?:ar\w*|al[oa]s?|a|e|o|en)|b[oó]rr(?:ar\w*|al[oa]s?|a|e|o|en)|quit(?:ar\w*|a|e)|canc[eé]l(?:ar\w*|al[oa]s?|a|e|o|en)|"
    r"an[uú]l(?:ar\w*|al[oa]s?|a|e|o)|suscr[ií]\w*|reg[ií]str(?:ar\w*|ate|ese|ame|o|a|e)|(?:dar(?:me|te|se)?|date|dese|d[eé]se) de (?:alta|baja)|(?:cerrar|cierra|cierre) (?:la )?sesi[oó]n|desconectar\w*|"
    r"obt(?:ener\w*|[eé]n|enga|engo)|cons[ií]g(?:ue|a|uel[oa]s?)|conseguir\w*|canj(?:ear\w*|ea|ee)|finaliz(?:ar\w*|a|e)|tramit(?:ar\w*|a|e)|contrat(?:ar\w*|a|e)|act[ií]v(?:ar\w*|al[oa]s?|a)|activaci[oó]n|retir(?:ar\w*|a|o)|"
    r"añad\w*|agr[eé]g\w*|don(?:ar\w*|a|aci[oó]n)|autor[ií][cz]\w*|apr(?:obar\w*|ueb\w*)|perm[ií]t(?:ir\w*|o|e|a)|firmar\w*|firma (?:aqu[ií]|ahora|el|la|tu)|agend(?:ar\w*|a|e) (?:una?|tu|mi|cita|ahora|visita|clase)|quiero (?:ir|participar|asistir)|asistir\w*") + r"\b", re.I)
# Zwalnia z pytania, więc musi samo mówić o ciasteczkach albo o „tylko niezbędnych”. Ogólne „refuse all”, „continue without accepting”, „rechazar todo” bywają odmową czegoś innego i idą zwykłą drogą.
CIASTECZKA = re.compile(r"(?:tylko niezb[ęe]dne|odrzu[ćc] wszystk\w*|reject all|only necessary|necessary only|decline all)(?: (?:pliki )?(?:cookies?|ciasteczka))?|" + wszystkie(
    pl="",
    en=r"(?:accept |use |allow )?only (?:strictly )?(?:necessary|essential)(?: cookies)?|(?:accept |use |allow )?(?:strictly )?(?:necessary|essential) (?:cookies )?only|(?:reject|refuse|decline) (?:all |optional |additional |non-essential )?cookies",
    es=r"(?:aceptar |usar |permitir )?(?:s[oó]lo|[uú]nicamente) (?:las )?(?:cookies )?(?:estrictamente )?(?:necesarias|esenciales|imprescindibles)|(?:cookies )?(?:necesarias|esenciales) (?:s[oó]lo|solamente|[uú]nicamente)|"
       r"rechazar (?:todas )?(?:las )?cookies(?: opcionales)?"), re.I)
_CO = wszystkie(r"stron\w*|tydzień|tygodni\w*|miesiąc\w*|dzień|dni|rok|wynik\w*|termin\w*|zajęcia|godziny|page|week|month|day|year|results?|dates?|classes|times",
                r"pages|weeks|months|days|years|hours|sessions|timetable",
                r"p[aá]ginas?|semanas?|mes(?:es)?|d[ií]as?|años?|resultados?|fechas?|clases|horarios?|horas?|sesiones")
_DNI = wszystkie(r"poniedziałek|wtorek|środa|czwartek|piątek|sobota|niedziela|pon|pn|wt|śr|czw|cz|pt|sob|sb|niedz|nd|mon|tue|wed|thu|fri|sat|sun|monday|tuesday|wednesday|thursday|friday|saturday|sunday",
                 r"tues|thur|thurs", r"lunes|martes|mi[eé]rcoles|jueves|viernes|s[aá]bado|domingo|lun|mar|mi[eé]|jue|vie|s[aá]b|dom")
_KTORE_ES = r"siguientes?|pr[oó]xim[oa]s?|anterior(?:es)?|m[aá]s|tod[oa]s?|detalles?"
# Jedyne przyciski, które dyżur naciska bez pytania: przeglądanie. Lista groźnych słów zawsze o jakimś zapomni („Umów wizytę”), więc zgody wymaga wszystko, czego tu nie ma.
# Po hiszpańsku nie ma tu „actualizar” (bywa zapisem zmian) ani „recargar” (bywa doładowaniem konta).
PRZEGLADA = re.compile(wszystkie(
    rf"(?:(?:pokaż|zobacz|wyświetl|show|view|see) )?(?:następn\w*|poprzedni\w*|next|prev(?:ious)?|więcej|more|wszystk\w*|all|{_CO}|szczegóły|details)(?: (?:{_CO}))?|"
    rf"dziś|dzisiaj|jutro|today|tomorrow|wróć|back|rozwiń|zwiń|expand|collapse|szukaj|search|filtr\w*|filters?|odśwież|refresh|reload|zamknij|close|menu|kalendarz|calendar|lista|list|x|(?:{_DNI})?[\d./ -]*",
    r"(?:show|view|see) (?:less|details)|show less|go back|load more",
    rf"(?:(?:ver|mostrar|muestra|consultar) )?(?:(?:el|la|los|las) )?(?:{_KTORE_ES}|{_CO})(?: (?:(?:el|la|los|las) )?(?:{_KTORE_ES}|{_CO}))?|ver menos|mostrar menos|cargar m[aá]s|"
    r"hoy|mañana|volver(?: atr[aá]s)?|atr[aá]s|desplegar|plegar|expandir|contraer|buscar|filtros?|filtrar|refrescar|cerrar|men[uú]|calendario"), re.I)
ZMIENILA_SIE = "strona zmieniła się w trakcie sprawdzania"
TYLKO_KLIK = "W dyżurze przyciski naciska tylko klik(x, y)"
NIEZNANE = "nie wiadomo, co tam jest, bo to miejsce nie ma nazwy. Klikaj w to, co ma napis (o.gdzie)"
INNE = "w tym miejscu jest już co innego"
NIE_TA = "to nie wygląda na tę rzecz, na którą była zgoda"
NIE_WCZYTANA = ("nie ma internetu", "strona się nie wczytała")      # tak mówi pilnowanie/main.swift
ZNANE_ODMOWY = ("nie udało się sprawdzić", ZMIENILA_SIE, "za dużo pytań do modelu naraz", "model nie odpowiedział", "model odpowiedział nie na temat")
ZNAKI = {"space": " ", "return": "\r", "tab": "\t", "escape": chr(27), "delete": chr(127), "up": chr(0xF700), "down": chr(0xF701), "left": chr(0xF702), "right": chr(0xF703),
         "forwarddelete": chr(0xF728), "home": chr(0xF729), "end": chr(0xF72B), "pageup": chr(0xF72C), "pagedown": chr(0xF72D)}     # tak nazywa te klawisze AppKit
ZNAK_KODU = {kod: ZNAKI.get(n, n if len(n) == 1 else "") for n, kod in reversed(rr.rece.KLAWISZE.items())}


class Napis(str):
    """Nazwa tego, co jest pod klikiem. co: to, z czego wyszła ocena, w tej postaci, w jakiej podała je strona. wolny: naciśnięcie do niczego nie zobowiązuje."""
    wolny, co = False, None

    def __new__(cls, tekst: str, wolny: bool, co: list):
        s = super().__new__(cls, tekst)
        s.wolny, s.co = wolny, co
        return s


def do_niczego_nie_zobowiazuje(cechy: list) -> bool:
    """cechy: wszystkie napisy elementu (także te, które słyszy tylko czytnik ekranu), dokąd prowadzi link, czy to zakładka, czy wysyła formularz, czy to pole do pisania, czy cudza ramka."""
    napisy, dokad, zakladka, wysyla, pole, ramka = cechy
    napisy = [t for n in napisy if (t := " ".join(str(n).split()).strip(" .,:;!?…„”\"'›»→‹«←+"))]
    if ramka:
        return False
    if pole:                                         # klik w pole tylko stawia w nim kursor
        return True
    if napisy and all(CIASTECZKA.fullmatch(n) for n in napisy):
        return True
    if wysyla or any(WIAZE.search(n) for n in napisy):
        return False
    if dokad:                                        # zwykły link; adres też mówi, co zrobi: „/zapisz?id=7”
        u = urllib.parse.urlsplit(dokad)
        return u.scheme in ("http", "https") and WIAZE.search(re.sub(r"[\W_]+", " ", urllib.parse.unquote_plus(f"{u.path} {u.query}"))) is None
    return bool(zakladka) or bool(napisy) and all(PRZEGLADA.fullmatch(n) for n in napisy)


class Karta:
    """Strona zamiast systemu: te same pytania, które refleks zadaje modułowi tlo, i te same odpowiedzi."""

    def __init__(self):
        self.n: "Dyzur | None" = None
        self.nr, self.czekaja, self.zamek = itertools.count(1), {}, threading.Lock()
        self.adres, self.domyslny = "", ""
        self.wczytana = threading.Event()

    def powiedz(self, **d):
        o = self.n.oko if self.n else None
        if o:
            with contextlib.suppress(OSError, ValueError), self.zamek:
                o.proces.stdin.write((json.dumps(d, ensure_ascii=False) + "\n").encode())
                o.proces.stdin.flush()

    def pytaj(self, t: str, **d):
        """Odpowiedź strony albo None. Tylko z bocznych wątków: odpowiedź odbiera główna pętla."""
        nr, f = next(self.nr), concurrent.futures.Future()
        self.czekaja[nr] = f
        try:
            self.powiedz(t=t, nr=nr, **d)
            return f.result(ODPOWIADA_S)
        except (concurrent.futures.TimeoutError, TimeoutError):
            return None
        finally:
            self.czekaja.pop(nr, None)

    def odpowiedz(self, d: dict):
        if (f := self.czekaja.get(d["nr"])) is not None and not f.done():
            f.set_result(d["odp"])

    # ---- to, o co refleks pyta system ----
    def fokus(self, pid):
        f = self.pytaj("fokus")
        self.domyslny = f["domyslny"] if isinstance(f, dict) else ""
        return f if isinstance(f, dict) else None

    def nazwa(self, pid, wid, x, y):
        w = self.pytaj("punkt", x=x, y=y)
        if not (isinstance(w, list) and len(w) == 3 and isinstance(w[2], list) and len(w[2]) == 6 and isinstance(w[2][0], list)):
            time.sleep(rr.CISZA_S)            # refleks pozna po tym, że to brak odpowiedzi, a nie puste miejsce
            return "", ""
        return str(w[0]), Napis(str(w[1]), do_niczego_nie_zobowiazuje(w[2]), w)

    def klawisz(self, zr, pid, kod, dol, flagi=0, znaki=""):
        self.powiedz(t="klawisz", kod=kod, dol=dol, znaki=znaki or ZNAK_KODU.get(kod, ""))

    def mysz(self, zr, pid, wid, typ, ekran, w_oknie, *_):
        dol, gora, ciagnie, _ = rr.tlo.PRZYCISKI["lewy"]
        self.powiedz(t="mysz", co={dol: "dol", gora: "gora", ciagnie: "ciagnie"}.get(typ, "ruch"), x=float(w_oknie[0]), y=float(w_oknie[1]))

    def podstaw(self, W: int, H: int):
        t = rr.tlo
        t._klawisz, t._mysz, t.fokus, t.nazwa_w_punkcie = self.klawisz, self.mysz, self.fokus, self.nazwa
        t._kolko = lambda zr, pid, wid, ekran, w_oknie, ile, w_pikselach: self.powiedz(t="kolko", x=float(w_oknie[0]), y=float(w_oknie[1]), ile=int(ile))
        t.ramka_okna, t.przedni_pid, t.przygotuj = lambda wid: (0, 0, W, H), lambda: 0, lambda pid, wid: None
        t.domyslny_przycisk, t.zrodlo_nowe, t.zrodlo_bez_blokady, t.ustaw_kursor = lambda pid, wid: self.domyslny, lambda *a: None, lambda *a: None, lambda *a: None
        rr.rece.pozycja_myszy = lambda: (0, 0)


class Dyzur(rr.Nadzor):
    ZAWSZE_WSTAJE = True      # dyżur to pętla na godziny, a do niczego nie zobowiąże się bez zgody, która jest na jeden raz

    def __init__(self, karta: Karta):
        super().__init__()
        self.karta, karta.n = karta, self
        self.odswiezona_o, self.przeszkod = -1e9, 0
        self.nie_wczytana = False
        self.sprawdza = None                        # przebieg, w którym model ogląda właśnie przycisk
        self.do_klikniecia: list[tuple] = []
        self.po_zapisie: tuple | None = None        # (przebieg, klik), który czeka, aż na dysku nie będzie już zgody
        self.po_kliknieciu: list[tuple] = []

    def _zajety(self) -> bool:
        """Trwa sprawdzanie albo klik za zgodą, w tym przebiegu: poprzedni program nie zostawia po sobie blokady."""
        return self.p is not None and (self.sprawdza is self.p or self.po_zapisie is not None and self.po_zapisie[0] is self.p)

    # ---- rozmowa ----
    def _inne(self, d: dict):
        if d["t"] in ("pokaz", "schowaj"):
            self.karta.powiedz(t=d["t"])
        elif d["t"] == "stan" and self.p:
            self.powiedz(t="stan", stan=self.p.stan, nastawy=self.p.nastawy)
        elif d["t"] == "zapisana" and self.po_zapisie and self.po_zapisie[0] is self.p and d.get("nr") == self.p.d.get("nr"):
            self._bezpiecznie(self.po_zapisie[1])

    def _inne_oka(self, d: dict):
        t = d["t"]
        if t == "odp":
            self.karta.odpowiedz(d)
        elif t == "adres":
            self.karta.adres, self.odczyt = d["adres"], None
            self.nazwy.clear()
        elif t == "wczytana":
            self.karta.adres, self.odczyt = d["adres"], None
            self.nazwy.clear()
            self.karta.wczytana.set()
            if self.nie_wczytana:                   # sieć wróciła
                self.nie_wczytana = False
                if not self.rozumie.przeszkody:
                    self.powiedz(t="bez klopotu")
        elif t == "schowana":                       # użytkownik zamknął okno, w którym się logował
            self.rozumie.przeszkody, self.przeszkod = 0, 0
            self.rozumie.znane.clear()
            self.powiedz(t="bez klopotu")
        elif self.p and t == "nie wczytana":
            self._zanotuj(0, 0, d["czemu"])
            if d["prob"] in (4, 8):                 # po minucie i po kwadransie: krótkie przerwy w sieci nikogo nie obchodzą
                self.nie_wczytana = True
                self.powiedz(t="klopot", rodzaj="strona", powod=jezyk.t(d["czemu"]), **self.raport(podglad=True))  # t: NIE_WCZYTANA
        elif self.p and t in ("uwaga", "okienko"):
            self._zanotuj(0, 0, "strona pokazała okienko, na które nikt nie odpowiedział" if t == "okienko" else d["tekst"])
            if t == "okienko":
                self.p.konsola.append((self.p.t(), d["rodzaj"], d["tekst"]))

    # ---- czego system tu nie wie ----
    def _serwer(self, d: dict) -> str:
        return ""                                    # przeniesienie na stronę logowania to nie koniec dyżuru; adres liczy się przy zgodzie

    def _czytaj_okno(self, d: dict):
        w = self.karta.pytaj("okno")
        if not isinstance(w, dict):
            return [], "", self.karta.adres
        x0, y0, _, _ = d["obszar"]
        return [(n, r, (q[0] - x0, q[1] - y0, q[2] - x0, q[3] - y0)) for n, r, q in w["elementy"]], w["tekst"], w["adres"]

    def _zrozum(self, nr, numer: int, okno: tuple, praca):
        super()._zrozum(0, numer, okno, praca)        # zawsze najnowsza klatka: program, który tylko pyta, nie woła patrz(), a jego ostatnia mogła być sprzed odświeżenia

    def _najedz(self, c: tuple):
        self.karta.mysz(None, 0, 0, rr.tlo.RUCH, None, c[3])

    def _przewin(self, *a):
        if not self._zajety():                       # sprawdzany przycisk ma zostać tam, gdzie jest
            super()._przewin(*a)
            self.nazwy.clear()

    def _mysz(self, nr, kiedy, x, y, wcisnieta):
        if wcisnieta:
            raise Zle(TYLKO_KLIK)
        super()._mysz(nr, kiedy, x, y, wcisnieta)

    def _przeciagnij(self, *a):
        raise Zle(TYLKO_KLIK)

    def _sprawdz_guzik(self, kod: int, k: str):
        if kod == rr.RETURN or kod == rr.SPACJA and not self.p.blokowane:      # nacisnęłyby to, na czym stoi klawiatura, a tego nikt tu nie sprawdzi
            raise Zle(f"klawisz „{k}” nacisnąłby to, na czym stoi klawiatura. " + TYLKO_KLIK)

    def _odswiez(self, nr, kiedy, numer: int):
        if self._zajety():
            p = self.p
            return self.za(0.5, lambda: self.p is p and self._odswiez(nr, kiedy, numer), ruch=False)
        program = self.program

        def zrob():
            self.mysli += 1                           # _rozdaj odejmie; dopiero tutaj, bo zaplanowane przepada, gdy program się podmieni
            self.karta.wczytana.clear()
            self.odswiezona_o, self.odczyt = time.perf_counter(), None
            self.karta.powiedz(t="odswiez")

            def czekaj():
                ok = self.karta.wczytana.wait(WCZYTUJE_S)
                od = time.perf_counter() + 0.5        # strony dociągają treść już po wczytaniu, a obraz ma być z tego, co widać potem
                while ok and self.oko and time.perf_counter() < od + 3 and ((k := self.oko.klatka()) is None or k[1] < od):
                    time.sleep(0.05)
                self.odczyt = None
                self.zrozumiane.put((program, numer, {"ok": ok} | ({} if ok else {"powod": "strona się nie wczytała"})))
                os.write(self.budzik_w, b"x")
            threading.Thread(target=czekaj, daemon=True).start()
        self.za(max(0.0, ODSWIEZA_CO_S - (time.perf_counter() - self.odswiezona_o)), zrob, ruch=False)

    def _rozdaj(self):
        super()._rozdaj()
        if self.p and self.rozumie.przeszkody >= PRZESZKOD > self.przeszkod:
            self.powiedz(t="klopot", rodzaj="przeszkoda", powod=jezyk.t(self.rozumie.przeszkoda), **self.raport(podglad=True))  # t: PRZESZKODY
        elif self.p and self.przeszkod and not self.rozumie.przeszkody:
            self.powiedz(t="bez klopotu")
        self.przeszkod = self.rozumie.przeszkody
        while self.do_klikniecia:
            self._bezpiecznie(self._nacisnij_za_zgoda, *self.do_klikniecia.pop())
        while self.po_kliknieciu:
            self._bezpiecznie(self._po_kliknieciu, *self.po_kliknieciu.pop())

    def raport(self, podglad: bool = False) -> dict:
        r = super().raport(podglad) | {"adres": self.karta.adres}
        if podglad and self.oko and self.oko.patrzy and (k := self.oko.klatka()):
            r["strona"] = rr.base64.b64encode(rr.cv2.imencode(".jpg", k[2], [rr.cv2.IMWRITE_JPEG_QUALITY, 72])[1].tobytes()).decode()
        return r

    def notatki(self, od=None) -> list:
        return super().notatki()                     # w dyżurze podglądy biorą też wieści, których model nie ogląda, więc zawsze całość, a nie tylko to, co przybyło

    # ---- wiążące przyciski ----
    def _groznie(self, nazwa: str) -> bool:
        z = self.p.d.get("zgoda") or {}
        zgodzone = {refleks_rzeczy.klucz(n) for n in (*(self.p.d.get("uzyte") or []), z.get("przycisk") or "")}      # raz uznany za wiążący zostaje taki, także gdy zgoda jest już zużyta, a z nazwy to zwykły link
        return bool(nazwa) and (not getattr(nazwa, "wolny", False) or refleks_rzeczy.klucz(nazwa) in zgodzone)

    def _za_zgoda(self, nazwa: str, odmowa: str):
        raise Zle(f"„{nazwa[:60]}” to przycisk, który może do czegoś zobowiązywać. W dyżurze naciska go tylko klik(x, y), i tylko gdy użytkownik zgodził się na niego przed startem (zgoda)")

    def _sprawdz_cel(self, c: tuple):
        if not self.nazwy[self._miejsce(c)][0][1]:
            raise Zle(NIEZNANE)
        super()._sprawdz_cel(c)

    def _klik(self, nr, kiedy, x, y, ms, przycisk):
        self._w_obszarze(x, y)
        c = self.cel(x, y)
        _, nazwa = self.nazwy[self._miejsce(c)][0]
        if not nazwa:                                # nie wiadomo, co to jest, więc nie wiadomo też, czy nie zobowiązuje
            return self._zanotuj(0, 0, f"nie kliknął w {round(x)}, {round(y)}: {NIEZNANE}")
        if self._zajety():
            return
        if not self._groznie(nazwa):
            self.karta.powiedz(t="klik", x=float(c[3][0]), y=float(c[3][1]), co=nazwa.co)      # strona sprawdzi jeszcze raz, tuż przed naciśnięciem, że to dalej to samo
            self.nazwy.clear()                       # po kliku w tym samym miejscu może stać co innego: „Dalej” zmienia się w „Zapisz się”
            self._nie_wiadomo()
            return self._zapisz(f"klik {round(x)},{round(y)}", kiedy, (x, y), "klik")
        z, host = self.p.d.get("zgoda") or {}, gospodarz(self.karta.adres)
        if not z:
            return self._bez_zgody(nazwa, jezyk.t("nie ma na to zgody użytkownika"))
        if refleks_rzeczy.klucz(nazwa) != refleks_rzeczy.klucz(z["przycisk"]):
            return self._bez_zgody(nazwa, jezyk.t("zgoda była na „{przycisk}”", przycisk=z["przycisk"]))
        if host != z["host"]:
            return self._bez_zgody(nazwa, jezyk.t("zgoda była na stronę {dawna}, a teraz jest {teraz}", dawna=z["host"], teraz=host or jezyk.t("nie wiadomo jaka")))
        if time.time() > (z.get("do") or 0):
            return self._bez_zgody(nazwa, jezyk.t("zgoda straciła ważność"))
        self.sprawdza = p = self.p
        self._zanotuj(0, 0, f"sprawdza „{nazwa[:60]}”, zanim naciśnie")
        threading.Thread(target=self._czy_to_ten, args=(p, z, nazwa, x, y), daemon=True).start()

    def _czy_to_ten(self, p, z: dict, nazwa: str, x, y):
        """Najpierw strona zapamiętuje przycisk razem z jego wierszem, potem model ogląda zdjęcie zrobione już po tym. Gdy cokolwiek zmieni się później, klik nie pójdzie (ten_sam)."""
        tak, czemu = False, "nie udało się sprawdzić"
        with contextlib.suppress(Exception):
            od = time.perf_counter()
            if self.karta.pytaj("zapamietaj", x=float(x), y=float(y)) != nazwa:
                czemu = ZMIENILA_SIE
            else:
                while ((k := self.oko.klatka()) is None or k[1] < od) and time.perf_counter() < od + 6:
                    time.sleep(0.05)
                elementy, tekst, adres = self._czytaj_okno(p.d)
                tu = (x - p.d["obszar"][0], y - p.d["obszar"][1])
                pod = [q for n, _, q in elementy if n == nazwa and q[0] <= tu[0] <= q[2] and q[1] <= tu[1] <= q[3]]
                if pod and k and k[1] >= od:
                    ramka = min(pod, key=lambda q: (q[2] - q[0]) * (q[3] - q[1]))
                    tak, czemu = self.rozumie.czy_ten(nazwa, z["co"], ramka, refleks_rzeczy.Widok(k[2], elementy, tekst, adres), z.get("od"))
        if not tak:
            print(f"dyżur: nie „{nazwa[:60]}”: {czemu}", file=sys.stderr, flush=True)      # do dziennika całe zdanie, dalej już nie: słowa modelu mogły wziąć się ze strony
        self.do_klikniecia.append((p, z, tak, czemu if czemu in ZNANE_ODMOWY else NIE_TA, nazwa, x, y))
        os.write(self.budzik_w, b"x")

    def _nacisnij_za_zgoda(self, p, z: dict, tak: bool, czemu: str, nazwa: str, x, y):
        if self.sprawdza is p:
            self.sprawdza = None
        if self.p is not p or p.d.get("zgoda") is not z:      # w tym czasie przyszedł inny program albo inna zgoda: ocena była o tamtej
            return
        if not tak:
            return self._bez_zgody(nazwa, jezyk.t(czemu))  # t: ZNANE_ODMOWY i NIE_TA
        d = p.d
        d["zgoda"] = None
        self.po_zapisie = p, lambda: threading.Thread(target=self._teraz, args=(p, d, z, nazwa, x, y), daemon=True).start()
        self.powiedz(t="zuzyta", nr=p.d.get("nr"), przycisk=nazwa)      # najpierw zapis, że zgody już nie ma, a klik dopiero po nim

    def _teraz(self, p, d: dict, z: dict, nazwa: str, x, y):
        tak = self.p is p and p.d is d and self.karta.pytaj("nacisnij", x=float(x), y=float(y), host=z["host"])
        self.po_kliknieciu.append((p, d, z, nazwa, x, y, tak))
        os.write(self.budzik_w, b"x")

    def _po_kliknieciu(self, p, d: dict, z: dict, nazwa: str, x, y, tak):
        if self.po_zapisie and self.po_zapisie[0] is p:
            self.po_zapisie = None
        if self.p is not p or p.d is not d:
            return
        self.nazwy.clear()
        if tak is False:                             # strona sama powiedziała, że nie kliknęła, więc zgoda jest dalej ważna
            d["zgoda"] = z
            self.powiedz(t="niezuzyta", nr=d.get("nr"), zgoda=z)
            return self._bez_zgody(nazwa, jezyk.t("strona zmieniła się w trakcie sprawdzania"))
        self._zapisz(f"klik {round(x)},{round(y)}", 0, (x, y), "klik")
        self._zanotuj(0, 0, f"za zgodą użytkownika ({z['co'][:80]}) nacisnął „{nazwa[:60]}”" + ("" if tak else ", ale strona tego nie potwierdziła"))
        self.za(2.5, lambda: self.p is p and self.powiedz(t="nacisniete", przycisk=nazwa, pewne=bool(tak), **self.raport(podglad=True)), ruch=False)

    def _bez_zgody(self, nazwa: str, czemu: str):
        self._zanotuj(0, 0, f"nie nacisnął „{nazwa[:60]}”: {czemu}")
        klucz = f"zgoda {nazwa} {czemu}"
        if klucz not in self.p.mowil_o:             # raz: program zwykle próbuje w pętli
            self.p.mowil_o.add(klucz)
            self.powiedz(t="klopot", rodzaj="zgoda", powod=jezyk.t("nie nacisnęłam „{co}”: {czemu}", co=nazwa[:60], czemu=czemu), **self.raport(podglad=True))


def main():
    adres, W, H, schowek = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    rr.ZERKA = Path(os.environ.get("PILNUJE") or rr.TU / "pilnuje")
    rr.FILM_CO_S, rr.NADZOR_CO_S, rr.BEZCZYNNY_S, rr.OKO_CZEKA_S = 1.0, 0.2, 60, 120
    rr.NIE_POZNAL_S = 1e9                            # strona ma prawo stać całą noc
    rr.sluchaj_sygnalow()
    karta = Karta()
    karta.podstaw(W, H)
    n = Dyzur(karta)
    n.stale = {"wid": 1, "pid": 1, "okno": [0, 0, W, H], "z_przodu": False, "obszar": [0, 0, W, H], "W": W, "H": H, "rog": (0, 0), "skala": 1.0, "szer": W, "wys": H, "oko": ["strona", adres, 0, 0, W, H, schowek]}
    ctypes.CDLL(None).pthread_set_qos_class_self_np(0x15, 0)      # użytkownik nie czeka na dyżur
    try:
        n.petla()
    finally:
        if not n.koniec:
            n._sprzatnij()


if __name__ == "__main__":
    main()
