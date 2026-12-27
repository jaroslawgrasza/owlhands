"""Polecenia, które nie potrzebują modelu: otwieranie i przełączanie aplikacji, minimalizowanie okien, a także pauza, głośność i jasność (media.py).
Kilka milisekund i zawsze trafnie. Wszystko inne idzie do modelu."""

import difflib
import os
import re
import subprocess
import time
import unicodedata
from pathlib import Path
from urllib.parse import quote, unquote, unquote_plus

import AppKit

import media
import pamiec
import przod
import tajemnice

KATALOGI = ["/Applications", "/System/Applications", "/System/Applications/Utilities",
            str(Path.home() / "Applications"), "/Applications/Utilities"]
# Nazwy pospolite. „Zegar” i „podgląd” bywają też na stronie, a „notatka” w programie, więc bez modelu liczy się tylko dokładna forma.
POSPOLITE = {
    "kalkulator": "Calculator", "przypomnienia": "Reminders", "notatki": "Notes", "kalendarz": "Calendar",
    "wiadomosci": "Messages", "poczta": "Mail", "maile": "Mail", "zdjecia": "Photos", "mapy": "Maps",
    "ustawienia": "System Settings", "ustawienia systemowe": "System Settings", "preferencje": "System Settings",
    "muzyka": "Music", "kontakty": "Contacts", "podglad": "Preview", "monitor aktywnosci": "Activity Monitor",
    "telefon": "Phone", "pogoda": "Weather", "zegar": "Clock", "ksiazki": "Books", "dyktafon": "Voice Memos",
    "skroty": "Shortcuts", "terminal": "Terminal", "konsola": "Console", "sklep": "App Store",
    "telewizja": "TV", "wyszukiwarka": "Safari", "przegladarka": "Safari", "wyszukiwarke": "Safari", "przegladarke": "Safari", "kluczyk": "Keychain Access", "edytor tekstu": "TextEdit",
}
# Po „do”: „do notatek” to program, a „do notatki” jedna z notatek. Poczty tu nie ma, bo wielu ludzi czyta ją w przeglądarce i wie to dopiero model.
DOPELNIACZ = {
    "kalkulatora": "Calculator", "przypomnien": "Reminders", "notatek": "Notes", "kalendarza": "Calendar", "wiadomosci": "Messages",
    "zdjec": "Photos", "map": "Maps", "ustawien": "System Settings", "ustawien systemowych": "System Settings", "preferencji": "System Settings",
    "kontaktow": "Contacts", "monitora aktywnosci": "Activity Monitor", "ksiazek": "Books", "dyktafonu": "Voice Memos",
    "skrotow": "Shortcuts", "terminala": "Terminal", "konsoli": "Console", "przegladarki": "Safari", "edytora tekstu": "TextEdit",
}
# Nazwy własne tak, jak je mówi człowiek albo słyszy rozpoznawanie mowy.
PRZEKRECONE = {
    "app store": "App Store", "safari": "Safari", "safarii": "Safari", "finder": "Finder", "fajnder": "Finder",
    "claude": "Claude", "claude code": "Claude", "cloud code": "Claude", "cloud": "Claude", "klod": "Claude", "cloda": "Claude", "kloda": "Claude", "clauda": "Claude",
    "klaud": "Claude", "klot": "Claude", "czat gpt": "ChatGPT", "chat gpt": "ChatGPT", "czatgpt": "ChatGPT",
    "spotify": "Spotify", "spotifaj": "Spotify", "chrome": "Google Chrome", "google chrome": "Google Chrome", "textedit": "TextEdit",
}
ALIASY = {**POSPOLITE, **PRZEKRECONE}
# To ma w środku co drugi program: „wejdź w ustawienia” zwykle znaczy ustawienia tego, który stoi z przodu, więc rozstrzyga model, bo widzi ekran.
W_SRODKU = {"ustawienia", "ustawien", "preferencje", "preferencji", "wiadomosci", "zdjecia", "zdjec", "kontakty", "kontaktow", "mapy", "map"}

_OTWORZ = r"otworz\w*|uruchom\w*|wlacz\w*|odpal\w*|pokaz\w*|daj"
_IDZ = r"wejdz\w*|wroc\w*|wracaj\w*|przejdz\w*|idz\w*|przelacz\w*|przeskocz\w*"
_JESZCZE_RAZ = rf"(?:(?:{_OTWORZ}|{_IDZ})(?: (?:do|w|na))? )*"   # „odpal mi, odpal mi Safari”
_PROGRAM = r"(?:(?:program\w*|aplikacj\w+|ap+k\w) )?"
OTWORZ = re.compile(rf"{_JESZCZE_RAZ}(?:(?:{_OTWORZ}) {_PROGRAM}(?P<co>.+)|(?P<idzie>{_IDZ}) (?P<gdzie>do|w|na) {_PROGRAM}(?P<dokad>.+))")
SAM_CEL = re.compile(r"(?P<gdzie>do|na) (?P<dokad>.+)")
ZWIN = re.compile(rf"(?:z?minimalizuj\w*|schowaj|zwin)(?: (?:to|te|ten))?(?: (?:(?:biezac|aktualn|obecn)\w+ )?(?:okn\w+|okienk\w+))?(?: {_PROGRAM}(?P<co>.+))?")
# Słowa, które na brzegu zdania o nic nie proszą. „Nie” celowo poza listą.
NA_BRZEGU = set("no i a to tak ale dobra dobrze okej ok okay super spoko jasne wez teraz sluchaj sowa sowo owlhands hej moze po prostu juz".split())
WSZEDZIE = set("mi sobie prosze yyy yy eee ee hmm mhm uh sie teraz szybko juz".split())
APOSTROF = re.compile(r"['’]\w{1,4}\b")   # Claude'a, Spotify'a

# Strona zamiast programu. Bez „https://” tylko z końcówką, której nie ma ani program, ani plik: „Notes.app” i „raport.pdf” to nie adresy.
_ADRES = re.compile(r"https?://[\w.-]+(?::\d+)?(?:[/?#].*)?|(?:[a-z0-9-]+\.)+(?:com|org|net|pl|eu|io|ai|dev|gov|edu|info|tv|co|me|uk|de|fr|it|es|cz|us|gg|fm)(?:[/?#].*)?", re.I | re.S)

# Pierwsza część tego, co przeglądarka uzna za adres, także bez https://: nazwa albo numer w sieci w dowolnym zapisie. Czy to groźne, mówi dopiero ścieżka.
_SERWER = re.compile(r"(?:[^\s#/:<>?@\[\]\\^|%,;„”\"]+|\[[^\]\s]+\])(?::\d*)?")
_KROPKI = str.maketrans("。．｡", "...")   # przeglądarka czyta je jak zwykłe

# Na taki adres wystarczy wejść i już się stało: „…/unsubscribe?token=…”, „…?action=delete&id=5”
_ADRES_ROBI = re.compile(r"\b(?:(?:un ?subscrib|delet|remov|eras|destroy|purg|usun|s?kasuj|wypisz|anuluj|cancel|confirm|potwierdz|zatwierdz|revok|wyloguj|log ?out|sign ?out|deactivat|dezaktyw)\w*|"
                         r"(?:opt ?out|zrezygnuj|rezygnacja|approve|accept|akceptuj|(?:re)?activate|aktywuj|wipe|buy|purchase|pay|kup|zaplac|oplac|zamow|place order|publish|opublikuj|send|wyslij|submit|reboot|shut ?down)\b)")
_SZUKANE = set("search szukaj szukane wyszukaj find fraza phrase keyword keywords query text term q k s w string origin destination saddr daddr".split())   # co stoi pod taką nazwą, jest tylko szukane

# Kto mówi „w tle”, chce dalej patrzeć na swoje: skrót i odruch działają na jego ekranie, więc wtedy decyduje model (wlasny_ekran.py).
W_TLE = re.compile(r"\b(?:w tle|na boku|po cichu|w tym czasie|w mi[ęe]dzyczasie|nie przeszkadzaj\w*|na swoim ekranie)\b", re.I)


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t.lower())
    t = "".join(z for z in t if not unicodedata.combining(z)).replace("ł", "l")
    return re.sub(r"[^a-z0-9 ]+", " ", t).strip()


def ta_sama(apl, sciezka: str) -> bool:
    """Czy działająca aplikacja to ta spod tej ścieżki. macOS trzyma Safari gdzie indziej, a w /Applications jest tylko skrót do niego."""
    return bool(apl and apl.bundleURL()) and os.path.realpath(apl.bundleURL().path()) == os.path.realpath(sciezka)


def _aplikacje() -> dict[str, str]:
    """znormalizowana nazwa -> ścieżka .app"""
    wynik = {}
    for wzor in ("*.app", "*/*.app", "*/*/*.app"):  # gry z CrossOvera i pakiety programów siedzą w podfolderach
        for k in KATALOGI:
            for p in Path(k).glob(wzor):
                if not {r.suffix for r in p.parents} & {".app", ".bundle"}:  # programy pomocnicze ze środka innych aplikacji
                    wynik.setdefault(_norm(p.stem), str(p))
    for a in AppKit.NSWorkspace.sharedWorkspace().runningApplications():
        if a.bundleURL() and a.localizedName() and a.activationPolicy() == 0:
            wynik.setdefault(_norm(a.localizedName()), a.bundleURL().path())
    return wynik


_APLIKACJE: dict[str, str] | None = None
_SPIS_OD = 0.0


def _spis(na_nowo: bool = False) -> dict[str, str]:
    """Spis programów. Od nowa najwyżej raz na minutę: program mógł zostać zainstalowany, gdy Sowa już działała."""
    global _APLIKACJE, _SPIS_OD
    if _APLIKACJE is None or na_nowo and time.monotonic() - _SPIS_OD > 60:
        _APLIKACJE, _SPIS_OD = _aplikacje(), time.monotonic()
    return _APLIKACJE


def _pod_nazwa(n: str) -> tuple[str, str] | None:
    sciezka = _spis().get(_norm(ALIASY.get(n, n)))
    return (Path(sciezka).stem, sciezka) if sciezka else None


def dokladna(tekst: str, dopelniacz: bool = False) -> tuple[str, str] | None:
    """(nazwa, ścieżka) programu o dokładnie takiej nazwie, także odmienionej: „Claude'a”, „Blendera”, a po „do” także „notatek”.
    Bez podobnych: to, co dzieje się bez modelu, nie może zgadywać."""
    n = _norm(APOSTROF.sub("", tekst))
    if not n:
        return None
    if dopelniacz and n in DOPELNIACZ:
        return _pod_nazwa(_norm(DOPELNIACZ[n]))
    if dopelniacz and n in POSPOLITE:
        return None
    bez = re.sub(r"(?:owi|em|ie|a|u)$", "", n)
    return _pod_nazwa(n) or (_pod_nazwa(bez) if len(bez) > 3 and bez not in POSPOLITE else None)


def znajdz_aplikacje(tekst: str) -> tuple[str, str] | None:
    """(nazwa, ścieżka) dla nazwy, którą podał model: jemu wolno się trochę pomylić. None, gdy to nie jest sama nazwa aplikacji."""
    n = _norm(tekst)
    if not n or len(n.split()) > 4:
        return None
    for na_nowo in (False, True):
        kandydaci = list(_spis(na_nowo)) + list(ALIASY)
        if a := _pod_nazwa(n):
            return a
        cale = [k for k in _spis() if k.startswith(n + " ") or k.endswith(" " + n)]   # „Teams”, „Numbers”: część nazwy, gdy pasuje do jednego programu
        if len(cale) == 1:
            return _pod_nazwa(cale[0])
        for k in difflib.get_close_matches(n, kandydaci, n=1, cutoff=0.84) if len(n) > 5 else ():   # w krótkiej jedna litera to już inne słowo
            if a := _pod_nazwa(k):
                return a
    return None


def _slowa(zdanie: str) -> str:
    """Zdanie bez wypełniaczy i powtórzeń. „Tę” i „ten” zostają: „tę notatkę” to nie program."""
    w = [s for s in _norm(APOSTROF.sub("", zdanie)).split() if s not in WSZEDZIE]
    while w and w[0] in NA_BRZEGU:
        w = w[1:]
    while w and w[-1] in NA_BRZEGU:
        w = w[:-1]
    return " ".join(s for i, s in enumerate(w) if i == 0 or s != w[i - 1])


def adres(tekst: str) -> str:
    """Adres strony gotowy do otwarcia albo pusty napis. Spacje i polskie litery zapisane tak, jak robi to przeglądarka."""
    t = tekst.strip(" „”\"<>")
    return quote(t if "://" in t else "https://" + t, safe=":/?#[]@!$&'()*+,;=%~") if _ADRES.fullmatch(t) else ""


def serwis(adres_strony: str) -> str:
    """„https://www.youtube.com/feed” -> „youtube.com”"""
    return re.split(r"[/?#\\]", adres_strony.split("://", 1)[-1])[0].split("@")[-1].split(":")[0].lower().removeprefix("www.")


def ten_serwis(jest: str, mial: str) -> bool:
    """„consent.youtube.com” to dalej YouTube, a „accounts.google.com” zamiast „gmail.com” już nie to, o co proszono."""
    def rdzen(s: str) -> list[str]:
        czesci = s.split(".")
        return czesci[-3 if len(czesci) > 2 and len(czesci[-1]) == 2 and len(czesci[-2]) <= 3 else -2:]   # „bbc.co.uk”, „allegro.com.pl”
    return bool(jest) and rdzen(jest) == rdzen(mial)


def czytelny(adres_strony: str) -> str:
    """Tak, jak czyta go człowiek: bez https://, www. i kodowania. Serwis zawsze widać od końca, bo „youtube.com.costam.example” to nie YouTube."""
    gdzie, reszta = serwis(adres_strony), unquote_plus(re.sub(r"^\w+://[^/?#]*", "", adres_strony)).rstrip("/")
    return "".join(c for c in ("…" + gdzie[-39:] if len(gdzie) > 40 else gdzie) + reszta if c.isprintable())


def _inny_schemat(t: str) -> bool:
    """„shortcuts:…” uruchamia skrót, „tel:…” dzwoni: tak działa każdy początek, który jakiś program zgłosił systemowi. „Uwaga:jutro” nie zgłosił żaden."""
    m = re.match(r"([a-z][a-z0-9+.-]*):(//)?", t, re.I)
    return bool(m) and (bool(m[2]) or m[1].lower() in ("javascript", "data") or
                        AppKit.NSWorkspace.sharedWorkspace().URLForApplicationToOpenURL_(AppKit.NSURL.URLWithString_(f"{m[1]}:x")) is not None)


def wpisany_adres(tekst: str) -> str:
    """Adres z pola, w którym Enter go otworzy. Takie, których adres() nie uznaje („https://youtube.com@zly.example”, „router.local/reboot”), przeglądarka
    i tak otworzy, więc zostają. Sama nazwa bez ścieżki niczego nie zrobi, a wygląda jak plik („main.py”)."""
    # tak samo czyta to przeglądarka: znaki, których nie widać, i końce linii wypadają
    t = "".join(c for c in tekst.strip().translate(_KROPKI) if unicodedata.category(c) not in ("Cf", "Cc"))
    if jest := adres(t):
        return jest
    t = re.sub(r"^(?:view-source:)+", "", t, flags=re.I)   # i tak pobiera stronę spod adresu za nim
    if re.match(r"(?:file|about):", t, re.I):   # tylko coś pokażą
        return ""
    http = re.match(r"https?:[/\\]*", t, re.I)
    if not http and _inny_schemat(t):
        return t
    t = t[http.end():] if http else t
    gdzie = re.split(r"[/?#\\]", t, maxsplit=1)[0]
    kto, malpa, serwer = gdzie.rpartition("@")
    czytany = unicodedata.normalize("NFKC", unquote(serwer))
    if not _SERWER.fullmatch(czytany):   # przeglądarka tego szuka, ale zapis, który coś ukrywa, zostaje taki, jaki jest
        return http[0] + t if http and re.search("[@%]", gdzie) else ""
    return f"https://{kto}{malpa}{czytany}{t[len(gdzie):]}".replace("\\", "/") if http or gdzie != t else ""   # dla przeglądarki to ten sam znak


def grozny_adres(adres_strony: str) -> bool:
    """Czy samo wejście może coś skasować, wysłać, kupić albo wypisać, albo wynosi coś tajnego. Długie kawałki, które nie zaczynają się
    od czynności, to tytuły artykułów. Adres, który udaje inny serwis, też pyta."""
    serwer = re.match(r"https?://([^/?#\\]*)", adres_strony, re.I)
    if adres_strony and (not serwer or re.search("[@%]", serwer[1])):
        return True
    def slowa(t: str) -> list[str]:
        return _norm(re.sub(r"(?<=[a-ząćęłńóśźż])(?=[A-ZĄĆĘŁŃÓŚŹŻ])|[\W\d_]+", " ", unquote_plus(t))).split()
    for kawalek in re.split(r"[/?&#;\\]", re.sub(r"^\w+://", "", adres_strony))[1:]:
        nazwa, jest, wartosc = kawalek.partition("=")
        for t in () if jest and slowa(nazwa) and set(slowa(nazwa)) <= _SZUKANE else (slowa(nazwa), slowa(wartosc)):
            if (m := _ADRES_ROBI.search(" ".join(t))) and (len(t) <= 3 or not m.start()):
                return True
    return tajemnice.w_adresie(adres_strony)


_przegladarki: set[str] | None = None


def przegladarki() -> set[str]:
    """Ścieżki programów, które otwierają strony: rozpoznawane po tym, co zgłaszają systemowi, nie po nazwach."""
    global _przegladarki
    if _przegladarki is None:
        ws = AppKit.NSWorkspace.sharedWorkspace()

        def dla(url):
            return {os.path.realpath(u.path()) for u in ws.URLsForApplicationsToOpenURL_(AppKit.NSURL.URLWithString_(url)) or []}
        _przegladarki = dla("https://example.com") & dla("http://example.com")
    return _przegladarki


def otwieranie_strony(adres_strony: str) -> list[str]:
    """Polecenie, które pokazuje stronę w nowej karcie: w przeglądarce stojącej na wierzchu, a gdy na wierzchu jest co innego, w domyślnej."""
    apl = przod.aplikacja()
    sciezka = os.path.realpath(apl.bundleURL().path()) if apl and apl.bundleURL() else ""
    return ["open", *(["-a", sciezka] if sciezka in przegladarki() else []), adres_strony]


_PRZEWIN = re.compile(r"\b(?:przewi(?:n|jaj|nac|jac|niesz|nmy)|(?:prze|ze|po)?s[ck]rol+(?:uj|nij|owac|nac)?)\b")
_W_DOL, _W_GORE = re.compile(r"\b(?:w dol|nizej)\b"), re.compile(r"\b(?:w gore|do gory|wyzej)\b")
_ILE_OKNA = dict.fromkeys(("troche", "troszke", "troszeczke", "odrobine", "kawalek", "lekko", "ciut"), .3) | dict.fromkeys(("mocno", "duzo", "sporo", "bardzo"), 2)
_PRZY_PRZEWIJANIU = set("to te ta ten tu tutaj strone liste tekst ekran okno jeszcze dalej raz i a no".split())


def przewijanie(polecenie: str, przed_chwila: bool) -> tuple[str, float] | None:
    """(„down” albo „up”, ile wysokości okna), gdy całe zdanie prosi tylko o to. Samo „niżej” znaczy przewijanie zaraz po przewijaniu.
    „Na sam dół”, „do końca” i „do następnego testu” rozumie model: trzeba patrzeć, czy to już."""
    zdanie = _slowa(polecenie)
    reszta, prosi = _PRZEWIN.subn(" ", zdanie)
    reszta, dol = _W_DOL.subn(" ", reszta)
    reszta, gora = _W_GORE.subn(" ", reszta)
    if dol and gora or not (prosi or (dol or gora) and przed_chwila) or any(s not in _PRZY_PRZEWIJANIU and s not in _ILE_OKNA for s in reszta.split()):
        return None
    return "up" if gora else "down", next((_ILE_OKNA[s] for s in reszta.split() if s in _ILE_OKNA), 1)


def rozpoznaj(polecenie: str, sam_cel: bool = True) -> dict | None:
    """Co zrobić bez modelu, albo None. sam_cel: czy wystarczy „Do Claude'a”; po pytaniu Sowy to odpowiedź, a nie polecenie."""
    if re.search(r"\b(nie|jednak|zamiast|albo|anuluj|stop|jeśli|poczekaj)\b", polecenie, re.I):
        return None
    zdanie = _slowa(polecenie)
    if plan := media.rozpoznaj(zdanie, dokladna):   # „zapauzuj to, co leci w tle”: klawisz multimedialny niczyjego okna nie rusza
        return plan
    if W_TLE.search(polecenie):
        return None
    zdanie = re.sub(r"^(odpal|otworz|uruchom) jeszcze raz ", r"\1 ", zdanie)
    if m := ZWIN.fullmatch(zdanie):
        apl = dokladna(m["co"]) if m["co"] else None
        if m["co"] and not apl:
            return None
        return {"akcja": "minimalizuj", "aplikacja": apl, "opis": f"Minimalizuję {apl[0]}." if apl else "Minimalizuję okno."}
    if m := OTWORZ.fullmatch(zdanie):
        if m["idzie"] and re.match(r"wejdz|przejdz|idz", m["idzie"]) and m["dokad"] in W_SRODKU:
            return None
        apl = dokladna(m["co"]) if m["co"] else dokladna(m["dokad"], m["gdzie"] == "do")
    elif sam_cel and (m := SAM_CEL.fullmatch(zdanie)):
        apl = dokladna(m["dokad"], m["gdzie"] == "do")
    else:
        return None
    return {"akcja": "otworz", "aplikacja": apl, "opis": f"Otwieram {apl[0]}."} if apl else None


def dzialajace(sciezka: str) -> list:
    """Uruchomione kopie programu, które użytkownik ma u siebie, bez tych, które ktoś trzyma bez okna (przod.py)."""
    return [a for a in AppKit.NSWorkspace.sharedWorkspace().runningApplications() if ta_sama(a, sciezka) and not przod.bez_okna(int(a.processIdentifier()))]


def do_zamkniecia(sciezka: str) -> list:
    """Te same kopie, ale tylko dla prawdziwej Sowy: test ani próba nie zobaczą żadnej, więc niczego użytkownikowi nie zamkną."""
    return dzialajace(sciezka) if pamiec.to_sowa() else []


def zyje(pid: int) -> bool:
    try:
        os.kill(pid, 0)   # sygnał zero niczego nie wysyła, tylko pyta
    except ProcessLookupError:
        return False
    except PermissionError:
        pass
    return True


def otwieranie(sciezka: str) -> list[str]:
    """Polecenie, które otwiera program. Gdy działa już jego kopia bez okna (Chrome innej sesji), samo „open -a” wyciągnęłoby ją i nic by się nie pokazało."""
    bez_okna = any(ta_sama(a, sciezka) and przod.bez_okna(int(a.processIdentifier())) for a in AppKit.NSWorkspace.sharedWorkspace().runningApplications())
    return ["open", *(["-n"] if bez_okna else []), "-a", sciezka]


def wykonaj(plan: dict) -> bool:
    if plan["akcja"] == "media":
        try:
            plan["opis"] = media.zrob(plan["czego"], plan["co"], plan["program"])
        except media.NieWyszlo as b:
            plan["uwaga"] = str(b)
            return False
        return True
    if plan["akcja"] == "otworz":
        return subprocess.run(otwieranie(plan["aplikacja"][1]), capture_output=True).returncode == 0
    if plan["akcja"] == "minimalizuj":
        if plan["aplikacja"] is None:
            pid = przod.aplikacja().processIdentifier()
        else:
            pasujace = dzialajace(plan["aplikacja"][1])
            if not pasujace:
                return False
            pid = pasujace[0].processIdentifier()
        import okna  # tutaj, bo okna same korzystają ze skroty
        return okna.zminimalizuj(pid)
    return False

