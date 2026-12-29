"""Praca w aplikacjach użytkownika w tle, strona agenta: jakie okna są, co w nich widać, kroki w oknie i to, o co trzeba zapytać.

Samo klikanie i czytanie robi tlo.py. Tu są zasady:
  - użytkownik ma pierwszeństwo: do okna, w którym właśnie jest, Sowa nie wchodzi, tylko czeka, aż wyjdzie;
  - gdy pracuje w tej samej aplikacji, ale w innym oknie, Sowa pożycza klawiaturę aplikacji w przerwie w jego pisaniu i zaraz ją oddaje;
  - wysyłanie, usuwanie, zakupy i zamykanie cudzych okien pytają o zgodę, terminale i hasła są zamknięte.
"""

import base64
import contextlib
import dataclasses
import functools
import io
import os
import plistlib
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

import AppKit
import numpy as np
import Quartz
from PIL import Image, ImageChops, ImageDraw

import dostepnosc
import drzewo
import ekran
import mapa
import monitory
import przod
import ryzyko
import skroty
import tajemnice
import tlo
import uprawnienia
from jezyk import t, wszystkie
from oko import BrakObrazu
from skroty import przegladarki

ZDJECIE = (1280, 900)    # tyle najwyżej ma zrzut okna dla modelu
NA_LISCIE = 120          # elementów pod zrzutem; resztę agent znajdzie przez szukaj
ZMIAN = 50               # tyle najwyżej wymieniamy po krokach; przy większej zmianie idzie nowa lista
TEKSTU = 14_000
NA_KLAWIATURE_S = 25.0   # tyle Sowa czeka na przerwę w pisaniu użytkownika
NA_OKNO_S = 90.0         # tyle czeka, aż użytkownik wyjdzie z okna, w którym ona pracuje
PRZERWA_S = 1.2
ODSZEDL_S = 12.0         # okno Sowy na wierzchu, ale od tylu sekund nikt niczego nie dotyka
SPOKOJ_S, ZMIANA_S, NAJDLUZEJ_S = 0.25, 0.9, 3.0

ZAMKNIETE = re.compile(r"^(terminal|iterm2?|warp|ghostty|kitty|alacritty|wezterm|hyper|passwords|hasła|keychain access|dostęp do pęku kluczy|1password.*|bitwarden|"
                       r"dashlane|lastpass|keepass\w*|securityagent|coreautha|loginwindow|usernotificationcenter|universalaccessauthwarn|wyspa|"
                       # te programy uruchamiają polecenia albo skrypty, więc przez nie dałoby się wyjść z piaskownicy agenta
                       r"script editor|edytor skryptów|automator|shortcuts|skróty|xcode|code|code - insiders|visual studio code.*|vscodium|cursor|windsurf|zed|"
                       r"pycharm.*|intellij.*|webstorm.*|phpstorm.*|goland.*|clion.*|rubymine.*|android studio.*|tabby|rio|wave|"
                       r"contrase[nñ]as|acceso a llaveros|editor de scripts|atajos)$", re.I)
USTAWIENIA = re.compile(r"^(system settings|ustawienia systemowe|system preferences|(?:ajustes|configuraci[oó]n|preferencias) del sistema)$", re.I)
# Napisy z ekranu są w języku programu albo strony, a nie użytkownika, więc każda lista ma od razu trzy języki. „Enviados” to skrzynka, „borrador” to szkic.
WYSYLA = re.compile(wszystkie(r"wy[sś]lij|prze[sś]lij|wys[lł]a[cć]|\bsend\b|\breply\b|odpowiedz", r"\bsubmit\b|\bforward (?:selected |this |the )?(?:message|e-?mail|to|as|all)\b",
                              r"\b(?:re)?env[ií](?:ar\w*|[aeáé](?:me|nos|te|se|les?|l[oa]s?){0,2}[ns]?)\b|\bmand(?:ar\w*|[aeáé](?:me|nos|se|les?)?(?:l[oa]s?)?)\b|"
                              r"\bresp[oó]nd(?:er\w*|[aeáé](?:me|nos|les?)?)\b|\bcontest(?:ar\w*|[aeáé](?:me|nos|les?)?)\b"), re.I)
DO_KOSZA = re.compile(wszystkie(r"kosz|\btrash\b|\bbin\b|delete|usu[nń]|\bjunk\b|\bspam\b", r"\bremov(?:e|ing)\b|\beras(?:e|ing)\b|\bthrow\w* (?:\w+ ){0,3}?(?:away|out)\b",
                                r"papelera|\bbasura\b|\belimin\w*|\bborra(?!dor)\w*|\bborr[eé]\w*|\bsuprim\w*|no desead\w*"), re.I)
KONCZY_PROGRAM = re.compile(wszystkie(r"\bquit\b|zako[nń]cz\b", es=r"\bsalir\b"), re.I)
# „Zakończ” na przycisku bywa i końcem programu, i końcem rozmowy, sprzedaży albo testu. Po angielsku i hiszpańsku to osobne słowa, a w menu nie znaczą końca programu.
KONCZY_COS = re.compile(wszystkie(KONCZY_PROGRAM.pattern, r"finish\b|end(?=\W*$| (?:the |this |my )?(?:call|meeting|session|chat|conversation|task|process|turn|game|test|quiz|exam|trial|stream|live|broadcast|recording|listing|auction|now)\b)",
                                  r"(?:finaliza|termina|acaba)(?:r\b|\W*$)"), re.I)
ZAMYKA_OKNO = re.compile(r"\b(close|zamknij|zamykani\w+|zamkni[eę]ci\w+|cerrar|cierr[ae]|cerr[aá]|cierre)\b.{0,20}\b(window|okn\w+|tabs?|kart\w*|all|wszystk\w+|ventanas?|pesta[nñ]as?|solapas?|tod[oa]s?)", re.I)
WYLOGOWUJE = re.compile(r"\b(?:cerrar|cierr[ae]|cerr[aá]) (?:\w+ ){0,3}sesi(?:[oó]n|ones)\b", re.I)   # „Cerrar sesión” zaczyna się jak zamykanie okna, a wylogowuje
ZAMYKA_W_MENU = re.compile(r"(^|› *)(close|zamknij|cerrar(?! (?:\w+ ){0,3}sesi(?:[oó]n|ones)\b))\b[^›]*$", re.I)
Z_MENU = re.compile(r"› *(?:post|transfer)\W*$", re.I)   # na przycisku poznaje je ryzyko.py jako całą nazwę, a w menu przed nazwą stoi droga
PELNY_EKRAN = re.compile(r"full.?screen|pe[lł]n\w+ ekran|pantalla completa", re.I)   # macOS przełączyłby użytkownikowi pulpit
ODTWARZACZ = re.compile(r"player|odtwarzacz|\bvideo\b|\bwideo\b|reproductor|\bv[ií]deo\b", re.I)
URUCHAMIA = re.compile(r"\.(command|tool|sh|zsh|bash|py|rb|pl|js|app|pkg|mpkg|dmg|workflow|wflow|action|scptd?|applescript|shortcut|terminal|jar|prefpane|saver|mobileconfig)\b", re.I)
RUSZA = ("public.executable", "public.shell-script", "com.apple.application")   # rodzaje plików, które system uruchamia, a nie pokazuje
ODNOSNIKI = {".fileloc", ".inetloc", ".ftploc", ".webloc", ".url"}   # małe pliki z adresem w środku: otwierają stronę, której nikt nie ocenił, inny plik albo program
# po tym program mówi systemowi, że sam uruchamia skrypty albo je pisze
SKRYPTY = {"sh", "bash", "zsh", "csh", "ksh", "command", "tool"}
SKRYPTY_RODZAJE = {"public.shell-script", "public.script", "public.unix-executable", "public.executable", "com.apple.terminal.shell-script"}
PROGRAMY = tuple(os.path.realpath(os.path.expanduser(p)) for p in ("/Applications", "/System/Applications", "~/Applications"))
WKLEJA = re.compile(r"\b(paste|wklej|peg(?:ar|a|á|ue)\b)", re.I)
# Dokumenty, które programy trzymają w Library: dyski w chmurze oraz załączniki z Maila i komunikatorów. Reszta, także w tych samych folderach, to ustawienia i sesje.
DOKUMENTY_W_LIBRARY = re.compile(r".*?/Library/(?:(CloudStorage)|Mail|Messages/Attachments|Containers|Group Containers)/", re.I)
ZALACZNIKI = {f".{k}" for k in "pdf txt rtf md csv doc docx xls xlsx ppt pptx pages numbers odt ods eml ics vcf png jpg jpeg heic gif webp tif tiff bmp svg mp3 m4a wav mp4 mov m4v epub".split()}
NIE_PISZE = {tlo.rece.KLAWISZE[k] for k in ("tab", "escape", "home", "end", "pageup", "pagedown", "left", "right", "up", "down", *(f"f{n}" for n in range(1, 13)))}
OTWIERA = re.compile(r"(^|› *)(open|otw[oó]rz|abrir|abre)\b", re.I)
# pole, w którym Enter wysyła, a nie przechodzi do nowej linii ani nie szuka
POLE_WIADOMOSCI = re.compile(wszystkie(r"wiadomo|\bmessages?\b|\bimessage\b|\bsms\b|\breply\b|odpowied|\bprompt\b|komentarz|\bcomment|napisz|\bchat|\bczat|\bask\b|zapytaj",
                                       r"\banswers?\b|\bwrite\b|\bsay something\b", r"\bmensajes?\b|\brespuestas?\b|\brespond(?:er|e|a|é)\b|\bcomentar|\bescrib|\bpregunt|\bconversaci[oó]n"), re.I)
SZUKANIE_NA_POCZATKU = re.compile(r"\W*(szukaj|wyszuk|przeszuk|search|smart search|inteligentne pole wyszuk|znajd|find\b|filtr|filter|busca(?:r|dor)?\b|b[uú]squeda\b|campo (?:de )?(?:texto )?(?:de )?b[uú]squeda|encontrar\b|encuentra\b)", re.I)
SZUKANIE = re.compile(r"\b(szuka\w*|wyszuk\w*|search|find|filtr\w*|filter|buscar?|buscador|b[uú]squeda|encontrar|encuentra)\b", re.I)
TRESC_LISTU = re.compile(r"\bbody\b|tre[sś][cć]|\bcuerpo\b|\bcontenido\b", re.I)
NISKIE_POLE = 160        # wyższe pole wielowierszowe to dokument albo list: Enter robi w nim nową linię
SAME_SIE_NACISKAJA = {"AXButton", "AXLink", "AXCheckBox", "AXRadioButton", "AXSwitch", "AXDisclosureTriangle"}
NACISKANE = SAME_SIE_NACISKAJA | {"AXMenuItem", "AXMenuButton", "AXPopUpButton"}   # z fokusem na nich Enter i spacja robią to samo co klik
WIERSZE = {"AXRow", "AXCell"}
JEDNA_LINIA = {"AXTextField", "AXComboBox", "AXSearchField"}
NIE_DO_PISANIA = NACISKANE | WIERSZE | {"AXTable", "AXOutline", "AXList", "AXBrowser", "AXImage"}   # litera jest tu skrótem, np. „e” archiwizuje list
ZAMKNAC = tuple(p.split("{")[0] for p in (t("Pozwolić agentowi zamknąć okno {gdzie}?"), t("Pozwolić agentowi zamknąć program {program}?")))   # początki pytań o zamknięcie
W_CIEMNO = t("na podstawie samego obrazu")   # po tych słowach poznaje się pytanie o klikanie tam, gdzie program nie mówi, co jest pod kursorem
NA_NAZWE_S = 0.6       # tyle czeka, aż program poda nazwę tego, w co ma trafić klik
MIEJSCE = 640, 400     # kawałek zrzutu dla sędziego trybu auto
POD_KLIKIEM = 80, 30   # tyle na boki od kliku ma wyglądać tak samo, gdy sędzia już odpowiedział
INNE = 0.005           # taka część punktów może się różnić: kursor mrugający w polu to jeszcze nie inny przycisk
Z_NATURY_BEZ_NAZWY = tlo.POLA | WIERSZE | {"AXStaticText", "AXScrollArea", "AXTable", "AXOutline", "AXList"}
RETURN, SPACJA, TAB, ESC = (tlo.rece.KLAWISZE[k] for k in ("return", "space", "tab", "escape"))
MENU_S = 1.0         # tyle czekamy na menu programu, który akurat nie odpowiada; zwykle to 0,02-0,12 s
CO = ("klik", "dwuklik", "prawy", "nacisnij", "pisz", "klawisze", "menu", "przewin", "przeciagnij", "najedz", "czekaj")


class Zajete(RuntimeError):
    """Użytkownik jest teraz w tym miejscu i nie chce zniknąć: agent ma zrobić coś innego albo skończyć i o tym powiedzieć."""


def to_samo(a: Image.Image | None, b: Image.Image | None) -> bool:
    if a is None or b is None or a.size != b.size:
        return False
    return sum(ImageChops.difference(a, b).histogram()[40:]) <= INNE * a.width * a.height


class ZlyKrok(ValueError):
    """Krok bez sensu albo bez celu: agent dostaje powód i poprawia."""


class TrzebaZgody(RuntimeError):
    """Tego kroku nie wolno zrobić bez odpowiedzi użytkownika. Niesie pytanie do niego, a w o_co to, czego w pytaniu nie widać: dla trybu auto (Agent.zapytaj)."""

    def __init__(self, pytanie: str, o_co: dict | None = None):
        super().__init__(pytanie)
        self.o_co = o_co or {}


@dataclasses.dataclass
class Okno:
    wid: int
    pid: int
    aplikacja: str
    tytul: str
    elementy: dict[int, dict] = dataclasses.field(default_factory=dict)  # numer zostaje przy elemencie, dopóki on istnieje
    nastepny: int = 1
    zmiany: set[int] = dataclasses.field(default_factory=set)            # co się pokazało albo zmieniło od poprzedniego widoku
    zniknely: int = 0
    teksty: list[str] = dataclasses.field(default_factory=list)
    skala: float = 1.0       # piksele zrzutu na punkt okna
    rozmiar: tuple[int, int] = (0, 0)
    obraz: Image.Image | None = None
    widziane: bool = False
    slepe: bool = False      # system nie wyświetla okna i zrzut jest pusty: zostaje to, co program mówi o jego treści

    def slad(self) -> tuple:
        return tuple(self.teksty), tuple((e["nazwa"], str(e["wartosc"]), e["wybrany"], e["fokus"]) for e in self.elementy.values())

    def ponumeruj(self, nowe: list[dict]):
        """Stare elementy zachowują numery, więc po kroku agent dostaje same zmiany, a nie całą listę od nowa."""
        def slad(e):
            return e["nazwa"], str(e["wartosc"]), e["wlaczony"], e["wybrany"], e["widac"], e["fokus"]
        numery = {e["el"]: n for n, e in self.elementy.items()}
        stare, self.elementy, self.zmiany = self.elementy, {}, set()
        for e in nowe:
            numer = numery.pop(e["el"], None)
            if numer is None:
                numer, self.nastepny = self.nastepny, self.nastepny + 1
            if numer not in stare or slad(stare[numer]) != slad(e):
                self.zmiany.add(numer)
            self.elementy[numer] = e
        self.zniknely = len(numery)


def czego_brakuje() -> str:
    """Dlaczego praca w oknach nie zadziała; pusty napis, gdy wszystko jest."""
    if not tlo.dostepne():
        return "Ten system nie pozwala klikać w tle (po aktualizacji zmieniły się jego wewnętrzne funkcje)"
    zgody = uprawnienia.stan()   # proces agentów żyje długo, a sam nie zauważyłby zgody na ekran danej albo cofniętej po jego starcie
    if zgody.dostepnosc is False:
        return "Owlhands nie ma zgody na Dostępność w Ustawieniach systemowych"
    if zgody.ekran is False:
        return "Owlhands nie ma zgody na nagrywanie ekranu w Ustawieniach systemowych"
    return ""


# ---------- co wolno ----------

def menu(pid: int, nazwa: str) -> str:
    """Co jest w menu programu i pod jakim skrótem; pusty napis dla przeglądarki, bo na stronie to nie pomaga."""
    p = AppKit.NSRunningApplication.runningApplicationWithProcessIdentifier_(pid)
    if p is None or p.bundleURL() is None or os.path.realpath(p.bundleURL().path()) in przegladarki():
        return ""
    return mapa.zloz(mapa.pozycje_menu(drzewo, pid, limit_s=MENU_S)[0], nazwa)


@functools.lru_cache(512)
def wykonuje(paczka: str) -> bool:
    """Czy program sam zgłasza systemowi, że uruchamia skrypty albo je pisze: terminal albo edytor kodu, zwykle z terminalem w środku. Lista nazw zna tylko te, o których
    ktoś pomyślał, a nowy edytor jest co miesiąc."""
    try:
        opis = plistlib.loads((Path(paczka) / "Contents/Info.plist").read_bytes())
        for t in opis.get("CFBundleDocumentTypes") or []:
            jakie = {str(k).lower() for k in t.get("CFBundleTypeExtensions") or []} & SKRYPTY or set(t.get("LSItemContentTypes") or []) & SKRYPTY_RODZAJE
            if jakie and t.get("CFBundleTypeRole") in ("Shell", "Editor"):
                return True
    except (OSError, ValueError, AttributeError, TypeError, plistlib.InvalidFileException):
        pass
    return False


def paczka(pid: int) -> str:
    p = AppKit.NSRunningApplication.runningApplicationWithProcessIdentifier_(pid)
    return os.path.realpath(p.bundleURL().path()) if p is not None and p.bundleURL() is not None else ""


def zamknieta(aplikacja: str, paczka: str = "") -> str:
    """Powód, dla którego agent w tej aplikacji nie pracuje; pusty, gdy wolno."""
    if ZAMKNIETE.match(aplikacja.strip()) or paczka and wykonuje(paczka):
        return f"W programie {aplikacja} nie pracujesz: to terminal, edytor kodu, hasła albo okno zabezpieczeń systemu. Polecenia terminala masz własne (Bash)."
    return ""


def uruchamia(plik: Path) -> bool:
    """Czy otwarcie tego pliku coś uruchomi. Sama nazwa nie wystarcza: skrypt nie musi mieć końcówki, a dowiązanie „umowa.pdf” może prowadzić do programu."""
    p = Path(os.path.realpath(plik))
    if URUCHAMIA.search(plik.name) or URUCHAMIA.search(p.name):
        return True
    if p.suffix.lower() in ODNOSNIKI:
        return True
    ws = AppKit.NSWorkspace.sharedWorkspace()
    rodzaj, _ = ws.typeOfFile_error_(str(p), None)
    return rodzaj is not None and any(ws.type_conformsToType_(rodzaj, r) for r in RUSZA)


def rozbierz(skrot: str) -> tuple[int, int]:
    try:
        return tlo.rece.rozbierz_skrot([skrot])
    except ValueError as blad:
        raise ZlyKrok(f"Nie da się nacisnąć „{skrot}”: {blad}.") from None


def w_szukaniu(pole: dict) -> bool:
    nazwa = str(pole.get("nazwa") or "")
    return "AXSearchField" in (pole.get("podrola"), pole.get("rola")) or bool(SZUKANIE_NA_POCZATKU.match(nazwa) or SZUKANIE.search(nazwa) and not POLE_WIADOMOSCI.search(nazwa))


def zmienia_tekst(kod: int, flagi: int) -> bool:
    """Czy ten klawisz może zmienić to, co stoi w polu: litera, kasowanie, wklejenie, cofnięcie. Pisać da się też pojedynczymi klawiszami."""
    if flagi & tlo.rece.MODYFIKATORY["cmd"]:
        return kod in {tlo.rece.KLAWISZE[k] for k in ("v", "x", "z", "delete", "forwarddelete")}
    return kod not in NIE_PISZE


def w_calosci(stoi: str, kawalki: list[str | None]) -> bool:
    """Czy to, co stoi w pasku adresu, agent wpisał jednym krokiem. Przeglądarka sama dopisuje resztę znanego adresu, ale tylko do jedynego kawałka.
    None: coś się w polu zmieniło, ale nie wiadomo co."""
    def goly(t: str) -> str:
        return re.sub(r"^(?:https?://)?(?:www\.)?", "", "".join(t.split()), flags=re.I).rstrip("/")
    ostatni = goly(next((k for k in reversed(kawalki) if k), ""))
    return bool(ostatni) and (goly(stoi) == ostatni or len(kawalki) == 1 and goly(stoi).startswith(ostatni))


def dokument(pole: dict) -> bool:
    """Wysokie pole wielowierszowe to dokument albo list i Enter robi w nim nową linię, chyba że samo nazywa się polem wiadomości."""
    nazwa = str(pole.get("nazwa") or "")
    return pole.get("rola") == "AXTextArea" and pole.get("wysokosc", 0) > NISKIE_POLE and bool(TRESC_LISTU.search(nazwa) or not POLE_WIADOMOSCI.search(nazwa))


def enter_wysyla(pole: dict | None) -> bool:
    """Czy Enter w tym polu wysyła wiadomość albo formularz. Liczy się tylko to, co mówi program: opis od modelu nie może tego wyłączyć."""
    if pole is None or pole.get("rola") not in tlo.POLA or w_szukaniu(pole) or dokument(pole):
        return False
    return pole["rola"] == "AXTextArea" or bool(pole.get("www")) or bool(POLE_WIADOMOSCI.search(str(pole.get("nazwa") or "")))


def pytanie_o_krok(krok: dict, okno: Okno, nazwa: str, pole: dict | None, moje: bool, rola: str = "", tresc: str = "", *, moj_program: bool = False,
                   podrola: str = "", inaczej: str = "", domyslny: str = "", upuszcza_na: str = "", w_ciemno: bool = False, uruchomi: bool = False) -> str:
    """Pytanie do użytkownika przed tym krokiem; puste, gdy nie trzeba pytać. nazwa, rola, podrola: co program mówi o tym, w co trafi krok, inaczej: jego
    podpowiedź i napisy w środku. tresc: co jest w polu wiadomości, żeby było widać, co wyjdzie. domyslny: przycisk, który naciska Enter.
    uruchomi: dwuklik trafi w plik, który coś uruchamia, jakkolwiek się nazywa.
    Opis i znacznik od modelu mogą tylko dołożyć pytanie, nigdy go zdjąć."""
    co, opis, gdzie = krok["co"], str(krok.get("opis") or ""), t("w programie {program}", program=okno.aplikacja)
    tytul = re.sub(r"^\(\d+\)\s*", "", okno.tytul)  # licznik nieprzeczytanych zmienia się sam i nie jest nową treścią pytania
    w_oknie = t("{gdzie} („{tytul}”)", gdzie=gdzie, tytul=tytul[:40]) if tytul and tytul != okno.aplikacja else gdzie
    wyslac = (t("Pozwolić agentowi wysłać {gdzie}: „{tresc}”?", gdzie=w_oknie, tresc=" ".join(tresc.split())[:90]) if tresc.strip() else
              t("Pozwolić agentowi wysłać {gdzie}?", gdzie=w_oknie))
    pliki = okno.aplikacja == "Finder"

    def zamknac(caly_program: bool) -> str:
        if moj_program if caly_program else moje:
            return ""
        return t("Pozwolić agentowi zamknąć program {program}?", program=okno.aplikacja) if caly_program else t("Pozwolić agentowi zamknąć okno {gdzie}?", gdzie=w_oknie)

    def na_krok(krok: str) -> str:
        return t("Pozwolić agentowi na krok „{krok}” {gdzie}?", krok=krok[:60], gdzie=gdzie)

    def nacisniecie(cel: str, rola: str = "", podrola: str = "", inaczej: str = "", menu: bool = False) -> str:
        """Jedna miara dla kliku, menu, skrótu z menu i Entera na przycisku."""
        wiersz_listy = rola in WIERSZE
        slowa = f"{cel} {'' if wiersz_listy else inaczej[:80]} {opis}"
        if podrola in ("AXFullScreenButton", "AXZoomButton", "AXMinimizeButton") or PELNY_EKRAN.search(slowa) or co == "dwuklik" and ODTWARZACZ.search(slowa):
            raise ZlyKrok("Tego nie rób: pełny ekran i zmiana okna przełączyłyby użytkownikowi pulpit.")
        if WYSYLA.search(slowa) and not (wiersz_listy and not WYSYLA.search(opis)):
            return wyslac
        # długi wiersz to treść (list „Potwierdź zamówienie…”), a krótki bywa pozycją menu. Przed zamykaniem: „Zakończ zakup i zapłać” to nie koniec programu.
        nazwy = (opis,) if wiersz_listy and len(cel) > 40 else (opis, cel, "" if wiersz_listy else inaczej[:80])
        if ryzyko.wazny_klik(*nazwy) or krok.get("wazny") or WYLOGOWUJE.search(cel) or menu and Z_MENU.search(cel) or not menu and not wiersz_listy and KONCZY_COS.match(cel):
            return t("Pozwolić agentowi kliknąć „{co}” {gdzie}?", co=(cel or opis or t("ten przycisk"))[:60], gdzie=gdzie)
        if KONCZY_PROGRAM.search(cel) and menu:
            return zamknac(True)
        if podrola == "AXCloseButton" or ZAMYKA_OKNO.search(cel) or menu and ZAMYKA_W_MENU.search(cel):
            return zamknac(False)
        if USTAWIENIA.match(okno.aplikacja) and rola in tlo.PRZELACZNIKI:
            return t("Pozwolić agentowi zmienić ustawienie „{co}”?", co=(cel or opis)[:60])
        if pliki and (co == "dwuklik" and (uruchomi or URUCHAMIA.search(cel)) or (menu or rola == "AXMenuItem") and OTWIERA.search(cel)):   # „Otwórz” spod prawego przycisku robi to samo
            return t("Pozwolić agentowi otworzyć „{co}” {gdzie}?", co=cel[:60], gdzie=gdzie)
        return ""

    if co == "menu":
        return nacisniecie(str(krok.get("tekst") or "").replace(">", "›"), menu=True)
    if co in ("klik", "dwuklik", "nacisnij"):
        if pytanie := nacisniecie(nazwa, rola, podrola, inaczej):
            return pytanie
        return t("{program} nie mówi agentowi, co jest pod kursorem. Pozwolić mu klikać tam {jak}?", program=okno.aplikacja, jak=W_CIEMNO) if w_ciemno else ""
    if co == "klawisze":
        kod, flagi = rozbierz(str(krok.get("tekst") or ""))
        cmd, shift, ctrl = (bool(flagi & tlo.rece.MODYFIKATORY[k]) for k in ("cmd", "shift", "ctrl"))
        klawisz, fokus = tlo.rece.KLAWISZE, (pole or {}).get("rola")
        if cmd and ctrl and kod == klawisz["f"] or not flagi and kod == klawisz["f"] and fokus not in tlo.POLA:
            raise ZlyKrok("Tego nie naciskaj: w odtwarzaczach i oknach włącza pełny ekran, a to przełączyłoby użytkownikowi pulpit.")
        if cmd and kod in (klawisz["q"], klawisz["w"]):
            return zamknac(kod == klawisz["q"])
        if nazwa and (pytanie := nacisniecie(nazwa, menu=True)):
            return pytanie
        if kod == RETURN and (cmd or ctrl):
            return wyslac
        if kod == RETURN and not (shift and fokus == "AXTextArea") or kod == SPACJA and fokus not in tlo.POLA:
            if kod == RETURN and enter_wysyla(pole):
                return wyslac
            if fokus in NACISKANE:
                cel = str(pole.get("nazwa") or "")
                return nacisniecie(cel, fokus, str(pole.get("podrola") or "")) or ("" if cel else t("Pozwolić agentowi nacisnąć przycisk bez nazwy {gdzie}?", gdzie=w_oknie))
            if kod == RETURN and domyslny and (pytanie := nacisniecie(domyslny)):
                return pytanie
            if kod == RETURN and pole is None and not domyslny:  # program nie mówi, gdzie jest kursor; gdy w oknie czeka wiadomość, to pewnie o nią chodzi
                return wyslac if tresc.strip() else t("Pozwolić agentowi nacisnąć Enter {gdzie}?", gdzie=w_oknie)
        if fokus not in tlo.POLA and (kod in (klawisz["delete"], klawisz["forwarddelete"]) or shift and kod == klawisz["3"] and not cmd):  # „#” kasuje w Gmailu
            return t("Pozwolić agentowi usunąć zaznaczoną rzecz {gdzie}?", gdzie=w_oknie)
        if pliki and cmd and kod in (klawisz["o"], klawisz["down"]):
            return t("Pozwolić agentowi otworzyć zaznaczoną rzecz {gdzie}?", gdzie=w_oknie)
        if ryzyko.wazny_klik(opis) or krok.get("wazny"):
            return na_krok(opis or str(krok.get("tekst") or ""))
        return ""
    if co == "przeciagnij":
        rzecz = (nazwa or opis or t("tę rzecz"))[:50]
        if DO_KOSZA.search(f"{upuszcza_na} {opis}"):
            return t("Pozwolić agentowi usunąć „{co}” {gdzie}?", co=rzecz, gdzie=gdzie)
        if pliki and upuszcza_na:
            return t("Pozwolić agentowi przenieść „{co}” do „{dokad}” {gdzie}?", co=rzecz, dokad=upuszcza_na[:40], gdzie=gdzie)
        if pliki:
            return t("Pozwolić agentowi przenieść „{co}” {gdzie}?", co=rzecz, gdzie=gdzie)
    return na_krok(opis or co) if krok.get("wazny") else ""


# ---------- opisy dla modelu ----------

def nazwa_elementu(e: dict) -> str:
    return e["nazwa"] or e["podpowiedz"] or e["srodek"]


def wiersz(numer: int, e: dict, skala: float) -> str:
    x, y, w, h = e["ramka"]
    linia = f"{numer} {tlo.DO_RUSZENIA.get(e['rola'], e['rola'])} „{nazwa_elementu(e)[:90]}”"
    if e["rola"] in tlo.PRZELACZNIKI and e["wartosc"] is not None:
        linia += " [włączone]" if e["wartosc"] in (1, True, "1") else " [wyłączone]"
    elif e["rola"] in tlo.POLA or e["rola"] in ("AXPopUpButton", "AXSlider", "AXIncrementor"):
        linia += " = (hasło)" if e["haslo"] else f" = „{str(e['wartosc'])[:120]}”" if e["wartosc"] not in (None, "") else " = puste" if e["rola"] in tlo.POLA else ""
    linia += "".join(z for z, jest in ((" [fokus]", e["fokus"]), (" [wybrany]", e["wybrany"]), (" [nieaktywne]", not e["wlaczony"])) if jest)
    return linia + (f" ({round((x + w / 2) * skala)}, {round((y + h / 2) * skala)})" if e["widac"] else " (poza widokiem)")


def lista(okno: Okno, szukaj: str = "", zmiany: bool = False) -> str:
    """Elementy okna dla modelu: wszystkie widoczne, pasujące do szukaj albo same zmiany od poprzedniego widoku."""
    if not okno.elementy:
        return "Aplikacja nie mówi, co jest w oknie: klikaj w punkty na zrzucie."
    pary = [(n, e) for n, e in okno.elementy.items() if nazwa_elementu(e) or e["rola"] in tlo.POLA]
    if szukaj:
        slowa = szukaj.casefold().split()
        pary = [(n, e) for n, e in pary if all(s in f"{nazwa_elementu(e)} {e['srodek']} {e['wartosc'] or ''}".casefold() for s in slowa)]
        return "\n".join(wiersz(n, e, okno.skala) for n, e in pary[:NA_LISCIE]) or f"Nic tu nie pasuje do „{szukaj}”."
    widac = [(n, e) for n, e in pary if e["widac"]]
    if zmiany:
        nowe = [(n, e) for n, e in widac if n in okno.zmiany]
        if len(nowe) <= ZMIAN and len(nowe) < 0.6 * max(1, len(widac)):
            linie = [wiersz(n, e, okno.skala) for n, e in nowe]
            reszta = "Pozostałe numery z poprzedniej listy są dalej ważne." + (f" Zniknęło elementów: {okno.zniknely}." if okno.zniknely else "")
            return "\n".join(["Nowe albo zmienione:", *linie, reszta]) if linie else "Na liście bez zmian. " + reszta
    linie = [wiersz(n, e, okno.skala) for n, e in widac[:NA_LISCIE]]
    if (ile := len(pary) - len(linie)) > 0:
        linie.append(f"… i jeszcze {ile} (dalej w oknie albo poza widokiem); znajdziesz je przez zobacz z szukaj.")
    return "\n".join(linie)


OKO = 132 / 92           # proporcje oka w notchu (wyspa.swift)


def ze_wskaznikiem(obraz: Image.Image, punkt: tuple[float, float] | None, pole: tuple[float, float] | None = None) -> Image.Image:
    """Zrzut do podglądu w notchu. Wzrok Sowy idzie za jej kursorem: gdy klika, widać z bliska to, w co klika, gdy tylko patrzy, całe okno.
    Oko ma wielkość znaczka, więc całe okno z kursorem pokazywałoby kropkę na szarym tle. Model dostaje obraz bez kursora.
    pole: lewa krawędź i szerokość pola, w którym Sowa pisze; kadr zaczyna się od jego początku, żeby było widać tekst od pierwszego słowa."""
    if punkt is None:
        return obraz
    szer = min(obraz.width, max(obraz.width * 0.5, 480, pole[1] * 0.75 if pole else 0))
    wys = min(obraz.height, szer / OKO)
    szer = min(szer, wys * OKO)
    x0 = min(max(0, pole[0] - szer * 0.05 if pole and pole[1] > szer * 0.6 else punkt[0] - szer / 2), obraz.width - szer)
    y0 = min(max(0, punkt[1] - wys / 2), obraz.height - wys)
    s = wys / 5.2
    x0 = max(x0, punkt[0] + 0.9 * s - szer)  # przy samym brzegu kadr wystaje poza okno, żeby kursor był cały
    y0 = max(y0, punkt[1] + 1.25 * s - wys)
    tlo_okna = obraz.getpixel((min(obraz.width - 1, max(0, round(punkt[0]))), max(0, obraz.height - 3)))
    kadr = Image.new("RGB", (round(szer), round(wys)), tlo_okna)
    kadr.paste(obraz.convert("RGB"), (-round(x0), -round(y0)))
    obraz, x, y = kadr, punkt[0] - x0, punkt[1] - y0
    ksztalt = [(x + a * s, y + b * s) for a, b in ((0, 0), (0, 1.0), (.27, .76), (.46, 1.16), (.63, 1.08), (.45, .69), (.78, .69))]
    rys = ImageDraw.Draw(obraz)
    rys.polygon(ksztalt, fill=(255, 255, 255))
    rys.line([*ksztalt, ksztalt[0]], fill=(20, 20, 24), width=max(2, round(s / 11)), joint="curve")
    return obraz


# ---------- praca ----------

_zamki: dict[int, threading.RLock] = {}
_zajete: dict[int, "Warsztat"] = {}  # okno -> agent, który w nim pracuje
_ekran, _na_ekranie = ekran.Ekran(), set()  # jeden na wszystkich agentów; gaśnie, gdy ostatni skończy
_wspolny_zamek = threading.Lock()
_zamki_programow: dict[str, threading.RLock] = {}
_bez_ekranu_do = 0.0


def zamek(pid: int) -> threading.RLock:
    """Klawiaturę jednej aplikacji ma naraz jeden agent."""
    with _wspolny_zamek:
        return _zamki.setdefault(pid, threading.RLock())


def zamek_programu(sciezka: str) -> threading.RLock:
    """Nowe okno jednego programu otwiera naraz jeden agent."""
    with _wspolny_zamek:
        return _zamki_programow.setdefault(sciezka, threading.RLock())


def od_ruchu() -> float:
    """Ile sekund temu użytkownik (albo Sowa na wierzchu) ostatnio dotknął klawiatury albo myszy. Zdarzenia z tlo.py się tu nie liczą."""
    return min(Quartz.CGEventSourceSecondsSinceLastEventType(Quartz.kCGEventSourceStateHIDSystemState, t)
               for t in (Quartz.kCGEventKeyDown, Quartz.kCGEventLeftMouseDown, Quartz.kCGEventScrollWheel))


@dataclasses.dataclass
class Pozyczony:
    """Program, który działał, ale użytkownik nie miał na widoku żadnego jego okna. Sowa bierze je na swój ekran i po pracy oddaje."""
    ukryty: bool                                                         # przez użytkownika (cmd+H), a nie dopiero przez Sowę
    ramki: dict[int, tuple] = dataclasses.field(default_factory=dict)    # gdzie stały jego okna
    wziete: set[int] = dataclasses.field(default_factory=set)            # te, które stoją teraz u Sowy
    u_niego: bool = False                                                # użytkownik sam przyszedł po okno: jest już u niego i tam zostaje


class Warsztat:
    """Okna, w których pracuje jeden agent."""

    def __init__(self, na_krok=lambda opis: None, na_widok=lambda obraz: None):
        self.na_krok, self.na_widok = na_krok, na_widok
        self.okna: dict[int, Okno] = {}
        self.moje: set[int] = set()       # okna, które sam otworzył: wolno je zamknąć bez pytania
        self.uruchomione: set[int] = set()
        self.zamkniete: set[int] = set()   # okna, które sam zamknął: system jeszcze jakiś czas ma je na liście
        self.koniec = threading.Event()   # zadanie zatrzymane: następny krok już się nie zacznie
        self.ostatni_punkt: tuple[float, float] | None = None  # gdzie ostatni krok postawił kursor Sowy
        self._pole: tuple[float, float] | None = None          # pole, w którym właśnie pisze: lewa krawędź w oknie i szerokość
        self._ostatnie: Image.Image | None = None              # ostatni zrzut okna, w którym pracowała
        self.oddane: set[int] = set()     # okna Sowy zostawione w Docku: od wyjęcia należą do użytkownika
        self.zwrocone: set[int] = set()   # pożyczone okna użytkownika, które po pracy wróciły na swoje miejsce
        self.pozyczone: dict[int, Pozyczony] = {}
        self._pod_klikiem: Image.Image | None = None   # jak wyglądało miejsce ostatniego kliku w ciemno
        self.o_co: dict = {}   # o czym było ostatnie pytanie: nazwy z programu i cała treść
        self.w_ciemno: set[int] = set()   # okna, w których użytkownik pozwolił klikać bez nazwy celu
        self.tajny = lambda tekst: ""     # powód, dla którego tego adresu albo pliku nie wolno otworzyć (agenci_proces.zakazany)
        self.wpisane: dict[int, list[str | None]] = {}   # okno -> co od ostatniego Entera trafiło w nim do pola poza stroną; None: wklejone albo zmienione klawiszem
        self._bylo: dict[int, int] = {}   # program -> okno, w którym był w nim użytkownik, zanim weszła Sowa
        self._dozor: threading.Event | None = None

    # ---- okna ----
    def lista_okien(self) -> str:
        przedni = tlo.przedni_pid()
        jego = tlo.okno_z_klawiatura(przedni) if przedni else None
        czynny = tlo.czynny_pulpit(tlo.polaczenie()) if tlo.czynny_pulpit else None
        linie = []
        for o in tlo.okna():
            pulpit = tlo.pulpit_okna(o["wid"])
            if pulpit is None or zamknieta(o["aplikacja"], paczka(o["pid"])) or not (o["tytul"] or o["widoczne"]):
                continue
            uwagi = [u for u, jest in (("użytkownik jest teraz w tym oknie", o["wid"] == jego), ("na innym pulpicie", pulpit != czynny), ("Twoje", o["wid"] in self.moje),
                                       ("pracuje w nim inny agent", _zajete.get(o["wid"], self) is not self)) if jest]
            linie.append(f"{o['wid']} | {o['aplikacja']} | {o['tytul'][:90] or '(bez tytułu)'}" + (f" | {', '.join(uwagi)}" if uwagi else ""))
        return "\n".join(linie) or "Nie ma otwartych okien."

    def okno(self, wid: int) -> Okno:
        if self.koniec.is_set():  # po „stop” żadne okno nie może już wrócić na ekran Sowy, który właśnie gaśnie
            raise Zajete("Zadanie zatrzymane.")
        o = next((x for x in tlo.okna() if x["wid"] == wid), None)
        if o is None:
            self.okna.pop(wid, None)
            raise tlo.BrakOkna(f"Okna {wid} już nie ma. Otwarte okna:\n{self.lista_okien()}")
        if powod := zamknieta(o["aplikacja"], paczka(o["pid"])):
            raise ZlyKrok(powod)
        pierwszy_raz = wid not in self.okna
        znane = self.okna.setdefault(wid, Okno(wid, o["pid"], o["aplikacja"], o["tytul"]))
        znane.tytul = o["tytul"]
        if wid in self.oddane or wid in self.zwrocone or pierwszy_raz and wid not in self.moje:
            moje = wid in self.oddane
            self.oddane.discard(wid)
            self.zwrocone.discard(wid)
            if tlo.w_docku(o["pid"], wid) or tlo.ukryty(o["pid"]):  # nie widać go: do pracy staje na ekranie Sowy, także wtedy, gdy wraca do niego po dopytaniu
                self._wez_schowane(o["pid"], wid)
                if moje:
                    self.moje.add(wid)
        return znane

    def okna_programu(self, pid: int) -> dict[int, str]:
        return {o["wid"]: o["tytul"] for o in tlo.okna(pid) if tlo.pulpit_okna(o["wid"]) is not None}

    def otworz(self, nazwa: str, adres: str = "", nowe_okno: bool = False) -> Okno:
        """Otwiera aplikację, plik albo stronę tak, że użytkownik zostaje tam, gdzie był. Zwraca okno do pracy."""
        znaleziona = skroty.znajdz_aplikacje(nazwa)
        if not znaleziona:
            raise ZlyKrok(f"Nie ma takiej aplikacji: „{nazwa}”.")
        nazwa, sciezka = znaleziona
        if powod := zamknieta(nazwa, os.path.realpath(sciezka)):
            raise ZlyKrok(powod)
        if adres and not re.match(r"https?://", adres):
            plik = Path(adres).expanduser()
            if re.match(r"\w[\w+.-]*:", adres) or not plik.is_absolute() or not plik.exists():   # bez całej ścieżki byłby to plik z folderu Sowy
                raise ZlyKrok("Adres to strona (https://…) albo istniejący plik.")
            if uruchamia(plik):
                raise ZlyKrok("To program, skrypt albo plik z odnośnikiem. Przez okna go nie uruchamiasz; adres z odnośnika podaj wprost.")
            adres = os.path.realpath(plik) if plik.is_symlink() else str(plik)   # to, co zostało sprawdzone, a nie dowiązanie, które ktoś przestawi
        self.na_krok(t("Otwieram {co}", co=nazwa))
        with zamek_programu(sciezka):  # dwóch agentów naraz wzięłoby to samo nowe okno za swoje
            return self._otworz(nazwa, sciezka, adres, nowe_okno)

    def _otworz(self, nazwa: str, sciezka: str, adres: str, nowe_okno: bool) -> Okno:
        dziala = self._proces(sciezka)
        koniec = time.time() + NA_KLAWIATURE_S
        while dziala and tlo.przedni_pid() == dziala.processIdentifier() and od_ruchu() < PRZERWA_S and time.time() < koniec and not self.koniec.is_set():
            time.sleep(0.05)  # użytkownik jest w tym programie: okno, które sam teraz otworzy, nie może trafić do Sowy
        if self.koniec.is_set():
            raise Zajete("Zadanie zatrzymane.")
        if dziala:
            self._zapamietaj_okno(dziala.processIdentifier())
        przed = {o["wid"] for o in tlo.okna()}
        self._jego = None  # okno użytkownika w tym samym programie: nowe stanęłoby na nim
        if dziala and tlo.przedni_pid() == dziala.processIdentifier():
            self._jego = tlo.okno_z_klawiatura(dziala.processIdentifier())
        self._miejsce = self._gdzie_stawiac()
        if dziala and not tlo.na_widoku(dziala.processIdentifier()):
            self._pozycz(dziala.processIdentifier())
        with self._lapacz(sciezka, dziala.processIdentifier() if dziala else 0), self._straz(lambda pid: (a := AppKit.NSRunningApplication.runningApplicationWithProcessIdentifier_(pid)) is not None and skroty.ta_sama(a, sciezka), 2.5):  # pilnuje jeszcze chwilę w tle
            if dziala and not adres and not nowe_okno and dziala.processIdentifier() in self.pozyczone and (schowane := self._schowane(dziala.processIdentifier())) and \
                    os.path.realpath(sciezka) not in przegladarki():
                self._wez_schowane(dziala.processIdentifier(), schowane)   # w Docku albo ukryte: nie trzeba o nie prosić programu
                nowe = next((o for o in tlo.okna(dziala.processIdentifier()) if o["wid"] == schowane), None)
            elif os.path.realpath(sciezka) in przegladarki() and dziala and self.okna_programu(dziala.processIdentifier()):
                nowe = self._okno_przegladarki(sciezka, dziala, adres, przed)
            elif nowe_okno and dziala and (p := tlo.pozycja_skrotu(dziala.processIdentifier(), "cmd+n")) is not None:
                tlo.nacisnij(p)
                nowe = self._czekaj_na_okno(sciezka, przed, 3)
            else:
                # -j: nowy program startuje ukryty i pokazuje się dopiero na ekranie Sowy. Przeglądarki na silniku Chromium wychodzą na wierzch
                # mimo to, więc od razu mówimy im, gdzie mają stanąć.
                gdzie = ["--args", f"--window-position={self._miejsce[0]:.0f},{self._miejsce[1]:.0f}"] if not dziala and tlo.chromium_w(sciezka) else []
                obok = ["-n"] if not dziala and self._kopie(sciezka) else []   # sama kopia bez okien: bez tego „open” wyciągnęłoby ją zamiast nowej
                subprocess.run(["open", "-g", *([] if dziala else ["-j"]), *obok, "-a", sciezka, *([adres] if adres else []), *gdzie], capture_output=True, timeout=20)
                nowe = self._czekaj_na_okno(sciezka, przed, 3 if dziala and not adres else 12, czy_nowe=bool(adres) or not dziala)
        if nowe is None:
            raise tlo.BrakOkna(f"{nazwa} działa, ale nie pokazała okna. Otwarte okna:\n{self.lista_okien()}")
        if nowe["wid"] not in przed:
            self.moje.add(nowe["wid"])
        if nowe["wid"] in self.moje or nowe["pid"] in self.pozyczone:
            self._pilnuj_powrotu()
        if not dziala:
            self.uruchomione.add(nowe["pid"])
        return self.okno(nowe["wid"])

    @staticmethod
    def _kopie(sciezka: str) -> list:
        # po identyfikatorze, bo lista z NSWorkspace odświeża się tylko w pętli zdarzeń, której ten program nie ma
        paczka = AppKit.NSBundle.bundleWithPath_(sciezka)
        znak = paczka.bundleIdentifier() if paczka is not None else None
        return [a for a in AppKit.NSRunningApplication.runningApplicationsWithBundleIdentifier_(znak) if not a.isTerminated() and skroty.ta_sama(a, sciezka)] if znak else []

    def _proces(self, sciezka: str):
        """Działająca aplikacja. Kopia uruchomiona bez okien (Chrome innej sesji, przod.py) się nie liczy: nie ma czego pokazać."""
        return next((a for a in self._kopie(sciezka) if not przod.bez_okna(int(a.processIdentifier()))), None)

    def _czekaj_na_okno(self, sciezka: str, przed: set[int], limit_s: float, czy_nowe: bool = True) -> dict | None:
        """Nowe okno tej aplikacji, a gdy żadne się nie pojawi, to, które już miała."""
        koniec, proces, jej = time.time() + limit_s, None, []
        while time.time() < koniec and not self.koniec.is_set():
            proces = proces or self._proces(sciezka)
            if proces is not None:
                # okno ukrytego programu nie stoi jeszcze na żadnym pulpicie, ale program sam już o nim mówi
                pewne = {tlo.numer_okna(w) for w in tlo._atrybut(tlo.program(proces.processIdentifier()), "AXWindows") or []}
                pid = proces.processIdentifier()
                pozyczony = self.pozyczone.get(pid)
                wszystkie = tlo.okna(pid)
                if (ukryte := pewne - {o["wid"] for o in wszystkie} - przed - {None}) and tlo._atrybut(tlo.program(pid), "AXHidden"):
                    # Chrome uruchomiony w ukryciu nie ma okien na liście systemu, dopóki się go nie odkryje. Najpierw stają na ekranie Sowy, także te przywrócone
                    # z poprzedniej sesji, bo ich dawne miejsce jest na ekranie użytkownika.
                    for wid in ukryte:
                        with contextlib.suppress(tlo.BrakOkna):
                            tlo.postaw(pid, wid, *self._miejsce, 0.25)
                    tlo.odkryj(pid)
                    wszystkie = tlo.okna(pid)
                jej = [o for o in wszystkie if o["ramka"][3] > 120 and (o["wid"] in pewne or tlo.pulpit_okna(o["wid"]) is not None)]
                nowe = [o for o in jej if o["wid"] not in przed and _zajete.get(o["wid"], self) is self]
                if nowe:
                    with _wspolny_zamek:
                        _zajete[nowe[0]["wid"]] = self
                    self._schowaj(nowe[0]["pid"], nowe[0]["wid"])
                    if self._jego:
                        tlo.na_wierzch(nowe[0]["pid"], self._jego)
                if pozyczony is not None and not nowe and not czy_nowe:
                    jej = [o for o in jej if o["wid"] in pozyczony.wziete]   # samo to, że okno jest na liście, jeszcze nic nie znaczy: zamknięte też na niej jest
                    if jej:
                        self._wez_schowane(pid, jej[0]["wid"])
                if nowe or jej and not czy_nowe:
                    return (nowe or jej)[0]
            time.sleep(0.015)
        return jej[0] if jej else None

    # ---- własny ekran ----
    def _gdzie_stawiac(self) -> tuple[float, float, tuple[float, float] | None]:
        """Lewy górny róg dla okien Sowy i największy rozmiar, jaki się tam mieści."""
        global _bez_ekranu_do
        with _wspolny_zamek:
            if self.koniec.is_set():
                raise Zajete("Zadanie zatrzymane.")
            try:
                if time.time() < _bez_ekranu_do:
                    raise ekran.BrakEkranu("przed chwilą się nie włączył")
                x, y, szer, wys = self._przelacz_ekran(_ekran.wlacz)
                _na_ekranie.add(self)
                n = sum(len(w.moje) for w in _na_ekranie) % 4  # kilka okien naraz: każde trochę dalej
                return x + 20 + 30 * n, y + 34 + 24 * n, (szer - 130, wys - 140)
            except ekran.BrakEkranu as blad:
                if time.time() >= _bez_ekranu_do:
                    _bez_ekranu_do = time.time() + 120  # każda próba to kilka sekund, więc nie przy każdym oknie od nowa
                print(f"okna Owlhands staną za krawędzią ekranu: {blad}", file=sys.stderr, flush=True)
        x, y, szer, wys = max((m.ramka for m in monitory.wszystkie()), key=lambda r: (r[0] + r[2], r[1] + r[3]))   # skrajny prawy: dalej nie ma już żadnego
        return x + szer - 1, y + wys - 1, None

    @staticmethod
    def _przelacz_ekran(co, gasnie: bool = False):
        """Nowy układ ekranów rusza też okna użytkownika, więc przy każdej zmianie pilnuje ich straż."""
        if bool(_ekran.numer) != gasnie:  # już świeci albo już zgaszony: nic się nie zmieni
            return co()
        if gasnie and tlo.straz_kursora is not None:
            tlo.straz_kursora.zakoncz()
            tlo.straz_kursora = None
        with tlo.PilnujOkien(poza=_zajete) as straz:
            wynik = co()
        if not gasnie:
            tlo.straz_kursora = tlo.StrazKursora()
        if gasnie:  # po ostatnim oknie ten program może się zaraz skończyć, a straż razem z nim
            straz.poczekaj()
        return wynik

    def _schowaj(self, pid: int, wid: int):
        x, y, najwiecej = self._miejsce
        od = time.time()
        for _ in range(40):  # okno bywa na liście systemu, zanim program zacznie o nim mówić
            if tlo.postaw(pid, wid, x, y, najwiecej, 0.25):
                break
            time.sleep(0.02)
        tlo.odkryj(pid)
        tlo.postaw(pid, wid, x, y, najwiecej)
        if (trwalo := time.time() - od) > 2:   # 27.12.2026 o 22:34 trzy filmy w QuickTime otwierały się po 8-11 s, choć obraz był po 0,3 s: ten wiersz w agenci.log powie, na co czekało
            with contextlib.suppress(tlo.BrakOkna):
                print(f"okno {wid} (program {pid}) stawało {trwalo:.1f} s: miało na {x:.0f},{y:.0f}, stoi {tuple(round(v) for v in tlo.ramka_okna(wid))}, "
                      f"program {'je zna' if tlo.okno_ax(pid, wid) is not None else 'go nie zna'}", file=sys.stderr, flush=True)

    # ---- okna, których użytkownik nie widzi ----
    def _pozycz(self, pid: int):
        """Zapamiętuje, gdzie stały okna programu. Gdy użytkownik go ukrył, przestawia od razu wszystkie, bo odkryty program pokazuje je naraz."""
        if pid in self.pozyczone and not self.pozyczone[pid].u_niego:
            return
        p = self.pozyczone[pid] = Pozyczony(tlo.ukryty(pid))
        for o in tlo.okna(pid):
            with contextlib.suppress(tlo.BrakOkna):
                p.ramki[o["wid"]] = tlo.ramka_okna(o["wid"])
        self._przestaw_odkryte(pid, p)

    def _przestaw_odkryte(self, pid: int, p: Pozyczony):
        for wid, el in tlo.okna_ax(pid).items():
            if wid not in p.wziete and wid not in self.moje and not tlo._atrybut(el, "AXMinimized"):
                tlo.przestaw(el, *self._miejsce[:2])
                self._moje_na_teraz(p, wid)

    @contextlib.contextmanager
    def _lapacz(self, sciezka: str, pid: int):
        """Zamknięte okno i nowe okno programu bez okien pokazują się tam, gdzie program chce, czyli u użytkownika, i nie da się ich przestawić wcześniej.
        Tak samo pierwsze okno programu, który nie słucha prośby o start w ukryciu (Blender). Osobny wątek pyta tylko o nie, bez przerwy, więc przestawia je,
        gdy tylko program zacznie odpowiadać (zmierzone 2026-12-25)."""
        p, dosc = self.pozyczone.get(pid) if pid else Pozyczony(False), threading.Event()

        def lap():
            proces = pid
            while not dosc.is_set():
                if proces:
                    self._przestaw_odkryte(proces, p)
                elif (a := self._proces(sciezka)) is not None:
                    proces = a.processIdentifier()
                time.sleep(0.001)

        watek = threading.Thread(target=lap, daemon=True)
        if p is not None:
            watek.start()
        try:
            yield
        finally:
            dosc.set()
            if p is not None:
                watek.join(1)

    def _moje_na_teraz(self, p: Pozyczony, wid: int):
        p.wziete.add(wid)
        with _wspolny_zamek:
            _zajete.setdefault(wid, self)   # od tej chwili nie rusza go ani inny agent, ani straż okien użytkownika

    def _schowane(self, pid: int) -> int | None:
        """Okno, które użytkownik miał tam ostatnio: najpierw to główne, potem te niezwinięte, na końcu z Docka."""
        zwykle, jego = {o["wid"] for o in tlo.okna(pid) if o["ramka"][3] > 120}, tlo.okna_ax(pid)
        glowne = tlo._atrybut(tlo.program(pid), "AXMainWindow")
        glowne = tlo.numer_okna(glowne) if glowne is not None else None
        return min((w for w in jego if w in zwykle), key=lambda w: (w != glowne, bool(tlo._atrybut(jego[w], "AXMinimized"))), default=None)

    def _wez_schowane(self, pid: int, wid: int):
        """Stawia na ekranie Sowy okno, którego użytkownik nie widzi."""
        self._miejsce = self._gdzie_stawiac()
        if not tlo.na_widoku(pid):
            self._pozycz(pid)
        if (p := self.pozyczone.get(pid)) is not None:
            self._moje_na_teraz(p, wid)
        if tlo.w_docku(pid, wid):
            if p is not None and not p.ukryty and tlo.przedni_pid() != pid:   # w ukrytym programie okno wychodzi z Docka bez animacji
                tlo.ukryj(pid)
            if (el := tlo.okno_ax(pid, wid)) is not None:   # wychodzi z Docka tam, gdzie je postawimy, więc miejsce przed wyjęciem
                tlo.przestaw(el, *self._miejsce[:2])
            tlo.z_docka(pid, wid)
        self._schowaj(pid, wid)
        self._pilnuj_powrotu()

    def _do_docka(self, pid: int, okna: set[int]):
        """Okno z ekranu Sowy leciałoby do Docka przez ekran użytkownika (Blender, ćwierć sekundy). W ukrytym programie chowa się bez tego lotu."""
        chowam = not tlo.na_widoku(pid) - okna - self.moje and tlo.przedni_pid() != pid and not tlo.ukryty(pid)
        if chowam:
            tlo.ukryj(pid)
        for wid in okna:
            tlo.do_docka(pid, wid)
        if chowam:   # także wtedy, gdy program ukrył się dopiero po czasie: ukrytego nie można tak zostawić
            tlo.odkryj(pid)

    def _oddaj_pozyczone(self):
        """Okna użytkownika wracają tam, gdzie stały, i dalej ich nie widać: ukryte razem z programem albo w Docku."""
        for pid, p in self.pozyczone.items():
            zostaly = p.wziete & set(tlo.okna_ax(pid)) - self.moje
            if p.u_niego or not zostaly:
                continue
            obce = tlo.na_widoku(pid) - p.wziete - self.moje   # użytkownik otworzył tu coś swojego albo pracuje w nim inny agent
            jest_tu = tlo.przedni_pid() == pid
            schowany = not obce and not jest_tu and tlo.ukryj(pid)
            for wid in zostaly:
                if not (p.ukryty and schowany):
                    tlo.do_docka(pid, wid)
                if wid in p.ramki and (el := tlo.okno_ax(pid, wid)) is not None:
                    tlo.ustaw_ramke(el, p.ramki[wid])
            self.zwrocone |= zostaly
            if schowany and not p.ukryty:
                tlo.odkryj(pid)   # wszystko jest już w Docku
        self.pozyczone.clear()

    def _oddaj_jemu(self, pid: int):
        """Użytkownik sam przeszedł do programu, którego okno ma Sowa: dostaje je od razu, a ona czeka, aż skończy."""
        p = self.pozyczone[pid]
        p.u_niego = True
        for wid, el in tlo.okna_ax(pid).items():
            if wid in p.wziete and wid in p.ramki:
                tlo.ustaw_ramke(el, p.ramki[wid])
        self.na_krok(t("Oddaję Ci okno"))

    def odloz(self):
        """Koniec pracy: okna zostawione dla użytkownika idą do Docka, a nie na jego ekran, i własny ekran się wyłącza."""
        if self._ostatnie is not None:  # praca skończona: w oku zostaje całe okno z wynikiem, a nie zbliżenie na ostatni przycisk
            self.na_widok(self._ostatnie)
            self._ostatnie = None
        zostaly = {(o.pid, w) for w in self.moje if (o := self.okna.get(w)) is not None and w in self.okna_programu(o.pid)}
        # program uruchomiony przez Sowę mógł przywrócić też okna z poprzedniej sesji: bez jej ekranu wyskoczyłyby użytkownikowi na wierzch
        zostaly |= {(pid, w) for pid in self.uruchomione for w in self.okna_programu(pid) if not tlo.w_docku(pid, w)} if self in _na_ekranie else set()
        for pid in {pid for pid, _ in zostaly}:
            self._do_docka(pid, {w for p, w in zostaly if p == pid})
        self.oddane |= {w for _, w in zostaly} & self.moje
        if self._dozor is not None:
            self._dozor.set()
            self._dozor = None
        self._oddaj_pozyczone()
        self.moje.clear()
        for pid, jego in self._bylo.items():  # klawiatura programu wraca do okna użytkownika, a program przestaje się uważać za czynny
            if tlo.przedni_pid() != pid and jego in self.okna_programu(pid):
                with zamek(pid), contextlib.suppress(tlo.BrakOkna):
                    tlo.oddaj_klawiature(pid, jego)
                    tlo.uspij(pid, jego)
        self._bylo.clear()
        with _wspolny_zamek:
            for wid in [w for w, kto in _zajete.items() if kto is self]:  # skończył, więc w tych oknach może pracować następny agent
                del _zajete[wid]
            _na_ekranie.discard(self)
            if not _na_ekranie:
                self._przelacz_ekran(_ekran.wylacz, gasnie=True)

    def _okno_przegladarki(self, sciezka: str, proces, adres: str, przed: set[int]) -> dict | None:
        """Przeglądarka już działa: Sowa pracuje we własnym oknie, żeby nie przełączać użytkownikowi kart."""
        pid = proces.processIdentifier()
        if tlo.chromium(pid):  # druga kopia programu przekazuje adres pierwszej i sama się zamyka
            subprocess.run(["open", "-g", "-n", "-a", sciezka, "--args", "--new-window", adres or "about:blank"], capture_output=True, timeout=20)
            return self._czekaj_na_okno(sciezka, przed, 6)
        p = tlo.pozycja_skrotu(pid, "cmd+n")
        if p is None or not tlo.nacisnij(p):
            return None
        nowe = self._czekaj_na_okno(sciezka, przed, 5)
        if nowe is None or nowe["wid"] in przed or not adres:
            return nowe
        o = self.okno(nowe["wid"])
        koniec = time.time() + 3
        while (pasek := next((e for e in tlo.przeczytaj(pid, o.wid)[0] if e["rola"] in tlo.POLA and e["widac"] and e["ramka"][1] < 90), None)) is None and time.time() < koniec:
            time.sleep(0.1)
        if pasek is None:
            return nowe
        with self._klawiatura(o):
            x, y, w, h = pasek["ramka"]
            tlo.klik(pid, o.wid, x + w / 2, y + h / 2)
            time.sleep(0.15)
            if not tlo.oddaj_klawiature(pid, o.wid):
                raise Zajete(f"{o.aplikacja} nie oddała klawiatury nowemu oknu.")
            tlo.zaznacz_wszystko(pid)
            tlo.pisz(pid, adres)
            time.sleep(0.1)
            tlo.klawisze(pid, "return")
        self.uspokoj(o.wid, None, 5)
        return nowe

    def zamknij(self, wid: int) -> str:
        o = self.okno(wid)
        self.na_krok(t("Zamykam okno {program}", program=o.aplikacja))
        el = tlo.okno_ax(o.pid, wid)
        guzik = tlo._atrybut(el, "AXCloseButton") if el is not None else None
        if guzik is None or not tlo.nacisnij(guzik):
            raise ZlyKrok("Tego okna nie da się zamknąć przyciskiem. Spróbuj skrótu cmd+w.")

        def zniknelo() -> bool:
            """Zamknięte okno bywa jeszcze na liście systemu, choć program już go nie zna. Cisza programu niczego nie dowodzi."""
            return wid not in self.okna_programu(o.pid) or tlo.mowi_o_oknach(o.pid) and tlo.okno_ax(o.pid, wid) is None and tlo.mowi_o_oknach(o.pid)
        koniec = time.time() + 1.5
        while not (nie_ma := zniknelo()) and time.time() < koniec:
            time.sleep(0.05)
        if not nie_ma:
            return "Okno dalej jest: pewnie o coś pyta, obejrzyj je."
        self.zamkniete.add(wid)
        zostaly = set(self.okna_programu(o.pid)) - self.zamkniete   # o cudzym oknie z innego pulpitu program może nie wspomnieć, więc liczy się lista
        self.moje.discard(wid)
        self.okna.pop(wid, None)
        if o.pid in self.uruchomione and not zostaly:  # program, którego użytkownik nie miał otwartego, nie zostaje po pracy w Docku
            if (a := AppKit.NSRunningApplication.runningApplicationWithProcessIdentifier_(o.pid)) is not None:
                a.terminate()
            self.uruchomione.discard(o.pid)
        return "Okno zamknięte."

    # ---- patrzenie ----
    def zobacz(self, wid: int, obraz: Image.Image | None = None, punkt: tuple[float, float] | None = None) -> Okno:
        """Zrzut i elementy okna. punkt: gdzie stoi teraz kursor Sowy, do podglądu w notchu."""
        o = self.okno(wid)
        if powod := self._otwarte(o):
            raise ZlyKrok(powod)
        obraz = obraz or tlo.zrzut(wid, ZDJECIE)
        nowe, o.teksty = tlo.przeczytaj(o.pid, wid)
        o.ponumeruj(nowe)
        o.obraz, o.rozmiar, o.skala, o.widziane = obraz, obraz.size, obraz.width / tlo.ramka_okna(wid)[2], True
        o.slepe = pusty_obraz(obraz, nowe, o.skala)
        self._ostatnie = None if o.slepe else obraz
        self._pokaz(o, punkt)
        return o

    def _otwarte(self, o: Okno) -> str:
        """Powód, dla którego nie patrzy na to okno: stoi w nim plik z kluczami, którego Read też nie otworzy. Do pliku prowadzi więcej dróg niż pasek adresu."""
        if not (plik := tlo.dokument_okna(o.pid, o.wid)):
            return ""
        plik = os.path.realpath(plik)
        if (m := DOKUMENTY_W_LIBRARY.match(plik)) and not self._przegladarka(o):
            if m[1] and "/." not in plik[m.end() - 1:]:
                plik = plik[m.end() - 1:]      # dysk w chmurze: dokumenty jak każde inne
            elif not m[1] and Path(plik).suffix.lower() in ZALACZNIKI:
                plik = f"/{Path(plik).name}"   # załącznik otwarty w Podglądzie: liczy się już tylko to, czy sam nie jest kluczem
        return self.tajny(plik)

    @staticmethod
    def _przegladarka(o: Okno) -> bool:
        return paczka(o.pid) in przegladarki()

    def _pokaz(self, o: Okno, punkt: tuple[float, float] | None):
        s, pole = o.skala, self._pole if punkt else None
        self.na_widok("\n".join(o.teksty) if o.slepe else ze_wskaznikiem(o.obraz, punkt and (punkt[0] * s, punkt[1] * s), pole and (pole[0] * s, pole[1] * s)))

    def pierwszy_widok(self, wid: int) -> Okno:
        """Świeżo otwarte okno: program jeszcze się rysuje i nie od razu mówi, co w nim jest."""
        self.uspokoj(wid, None, 5)
        for _ in range(6):
            o = self.zobacz(wid)
            if o.elementy or self.koniec.is_set():
                break
            time.sleep(0.3)
        return o

    def z_bliska(self, wid: int, x0: float, y0: float, x1: float, y1: float) -> Image.Image:
        o = self.okno(wid)
        if powod := self._otwarte(o):
            raise ZlyKrok(powod)
        if not o.widziane or x1 - x0 < 4 or y1 - y0 < 4:
            raise ZlyKrok("Najpierw obejrzyj okno, potem podaj wycinek [x0, y0, x1, y1] w pikselach jego zrzutu.")
        pelny = tlo.zrzut(wid, (6000, 6000))
        s = pelny.width / o.rozmiar[0]
        wycinek = pelny.crop((round(max(0, x0) * s), round(max(0, y0) * s), round(min(o.rozmiar[0], x1) * s), round(min(o.rozmiar[1], y1) * s)))
        wycinek.thumbnail(ZDJECIE)
        self.na_widok(wycinek)
        return wycinek

    def uspokoj(self, wid: int, przed: Image.Image | None, limit_s: float = NAJDLUZEJ_S, na_zmiane_s: float = ZMIANA_S) -> tuple[bool, Image.Image]:
        """Czeka, aż okno się zmieni i znieruchomieje. Zwraca (czy się zmieniło, ostatni zrzut)."""
        poczatek, poprzedni, od, zmiana = time.time(), None, time.time(), przed is None
        o = self.okna.get(wid)
        slepe = o is not None and o.slepe  # pusty obraz nigdy się nie zmienia, więc patrzymy na treść
        slad = o.slad() if slepe else None
        while True:
            obraz = tlo.zrzut(wid, ZDJECIE)
            chwila = time.time()
            if slepe:
                elementy, teksty = tlo.przeczytaj(o.pid, wid)
                widok = Okno(wid, o.pid, "", "", elementy=dict(enumerate(elementy)), teksty=teksty).slad()
                zmiana, rusza_sie = zmiana or widok != slad, widok != poprzedni
            else:
                widok = obraz
                zmiana, rusza_sie = zmiana or inne(obraz, przed), poprzedni is None or inne(obraz, poprzedni)
            if rusza_sie:
                od = chwila
            poprzedni = widok
            if zmiana and chwila - od >= SPOKOJ_S or chwila - poczatek >= (limit_s if zmiana else min(limit_s, na_zmiane_s)) or self.koniec.is_set():
                return zmiana, obraz
            time.sleep(0.03)

    # ---- pierwszeństwo użytkownika ----
    def _straz(self, moje, po_s: float = 0.5):
        return tlo.Straz(moje, po_s)

    def _wspolna(self, o: Okno) -> int | None:
        """Okno użytkownika, gdy pracuje on w tym samym programie, ale gdzie indziej."""
        jego = tlo.okno_z_klawiatura(o.pid) if tlo.przedni_pid() == o.pid else None
        return jego if jego != o.wid else None

    def _jest_w_oknie(self, o: Okno) -> bool:
        return tlo.przedni_pid() == o.pid and tlo.okno_z_klawiatura(o.pid) == o.wid

    def _zapamietaj_okno(self, pid: int):
        if pid not in self._bylo and (jego := tlo.okno_z_klawiatura(pid)) and jego not in self.moje:
            self._bylo[pid] = jego

    def _pilnuj_powrotu(self):
        """Program, w którym Sowa ma własne okno, pamięta je jako ostatnio używane. Gdy użytkownik do niego przejdzie, dostaje swoje okno, a nie jej:
        tamtego nie widać, więc pisałby w nie w ciemno."""
        if self._dozor is not None:
            return
        dosc = self._dozor = threading.Event()

        def pilnuj():
            ostatni, proby = None, 0
            while not dosc.wait(0.08):
                pid = tlo.przedni_pid()
                proby = proby + 1 if pid == ostatni else 0
                ostatni = pid
                if proby == 4 and (p := self.pozyczone.get(pid)) is not None and not p.u_niego:   # programy, które same wychodzą na wierzch, straż cofa wcześniej
                    self._oddaj_jemu(pid)
                    continue
                jego = self._bylo.get(pid)
                if jego and proby < 5 and tlo.okno_z_klawiatura(pid) in self.moje:
                    with zamek(pid), contextlib.suppress(tlo.BrakOkna):
                        if not dosc.is_set() and tlo.przedni_pid() == pid and tlo.okno_z_klawiatura(pid) in self.moje:
                            tlo.na_wierzch(pid, jego)

        threading.Thread(target=pilnuj, daemon=True).start()

    def poczekaj_na_okno(self, o: Okno):
        """Użytkownik w oknie Sowy: może sam chce coś poprawić albo tylko patrzy. Nie wyrywamy mu niczego z ręki."""
        koniec, powiedziane = time.time() + NA_OKNO_S, False
        while self._jest_w_oknie(o):
            if self.koniec.is_set():
                raise Zajete("Zadanie zatrzymane.")
            if od_ruchu() > ODSZEDL_S:  # tylko zostawił okno na wierzchu i nic w nim nie robi
                return
            if not powiedziane:
                self.na_krok(t("Czekam, aż wyjdziesz z okna"))
                powiedziane = True
            if time.time() > koniec:
                raise Zajete("Użytkownik cały czas pracuje w tym oknie. Zrób, co się da, gdzie indziej, albo zakończ i powiedz, co zostało.")
            time.sleep(0.2)

    @contextlib.contextmanager
    def _klawiatura(self, o: Okno):
        """Na chwilę kieruje klawisze aplikacji do okna Sowy. Gdy użytkownik jest w tej samej aplikacji, robi to w przerwie w jego pisaniu i od razu oddaje."""
        with zamek(o.pid):
            wraca = self._wspolna(o)
            koniec = time.time() + NA_KLAWIATURE_S
            while wraca and od_ruchu() < PRZERWA_S:
                if self.koniec.is_set() or time.time() > koniec:
                    raise Zajete(f"Użytkownik cały czas pisze w programie {o.aplikacja}, więc nie mogę teraz użyć w nim klawiatury ani myszy. "
                                 "Spróbuj nacisnij albo zrób najpierw coś innego.")
                time.sleep(0.05)
                wraca = self._wspolna(o)
            if self.koniec.is_set():
                raise Zajete("Zadanie zatrzymane.")
            self._zapamietaj_okno(o.pid)
            try:
                with self._straz(lambda pid: pid == o.pid):
                    yield
            finally:
                if wraca and tlo.przedni_pid() == o.pid:
                    tlo.na_wierzch(o.pid, wraca)

    # ---- kroki ----
    def cel(self, o: Okno, krok: dict) -> tuple[dict | None, tuple[float, float] | None]:
        """(element, punkt w oknie) dla kroku. Miejsce elementu czytamy na świeżo: poprzedni krok mógł je przesunąć."""
        if krok.get("e") is not None:
            e = o.elementy.get(int(krok["e"]))
            miejsce = tlo.miejsce_elementu(e["el"]) if e else None
            if miejsce is None:
                raise ZlyKrok(f"Elementu {krok['e']} nie ma w oknie {o.wid}. Obejrzyj je jeszcze raz.")
            ox, oy, szer, wys = tlo.ramka_okna(o.wid)
            x, y = miejsce[0] - ox + miejsce[2] / 2, miejsce[1] - oy + miejsce[3] / 2
            return e, (x, y) if 0 <= x < szer and 0 <= y < wys else None
        if krok.get("x") is None or krok.get("y") is None:
            return None, None
        if not o.widziane:
            raise ZlyKrok("Najpierw obejrzyj okno: punkty podajesz w pikselach jego zrzutu.")
        x, y = float(krok["x"]), float(krok["y"])
        if not (0 <= x < o.rozmiar[0] and 0 <= y < o.rozmiar[1]):
            raise ZlyKrok(f"({x:.0f}, {y:.0f}) jest poza zrzutem {o.rozmiar[0]}x{o.rozmiar[1]}.")
        return None, (x / o.skala, y / o.skala)

    def pytanie(self, wid: int, krok: dict) -> str:
        """Pytanie do użytkownika przed tym krokiem; puste, gdy można go zrobić od razu."""
        o, co = self.okno(wid), krok.get("co")
        if co not in CO:
            raise ZlyKrok(f"Nie ma kroku „{co}”. Są: {', '.join(CO)}.")
        e, punkt = self.cel(o, krok)
        nazwa = rola = podrola = inaczej = domyslny = upuszcza_na = ""
        pole = None
        if e is not None:  # nazwę bierzemy na świeżo: po wpisaniu tekstu mikrofon potrafi stać się przyciskiem wysyłania
            nazwa, rola, podrola = tlo.opisz(e["el"])
            nazwa, rola, inaczej = nazwa or nazwa_elementu(e), rola or e["rola"], f"{e['podpowiedz']} {e['srodek']}"
        elif punkt and co in ("klik", "dwuklik", "przeciagnij"):
            rola, nazwa = self._nazwa_w_punkcie(o, punkt)
            if not nazwa and not str(krok.get("opis") or "").strip():
                raise ZlyKrok("Aplikacja nie mówi, co jest w tym punkcie. Dodaj opis: co to jest i co zrobi klik.")
        if co == "przeciagnij" and krok.get("do_x") is not None and krok.get("do_y") is not None:
            upuszcza_na = tlo.nazwa_w_punkcie(o.pid, wid, float(krok["do_x"]) / o.skala, float(krok["do_y"]) / o.skala)[1]
        if co == "klawisze":
            rozbierz(str(krok.get("tekst") or ""))
            if not tlo._czynne(o.pid, wid):
                return ""  # dokąd trafi klawisz, wiadomo dopiero, gdy okno ma klawiaturę; wtedy pytamy drugi raz, tuż przed naciśnięciem
            pole, domyslny = tlo.fokus(o.pid), tlo.domyslny_przycisk(o.pid, wid)
            if rozbierz(str(krok.get("tekst") or ""))[0] == RETURN:
                self._sprawdz_adres(o, pole)
            if (p := tlo.pozycja_skrotu(o.pid, str(krok.get("tekst") or ""))) is not None:
                nazwa = str(tlo._atrybut(p, "AXTitle") or "")
        uruchomi = co == "dwuklik" and o.aplikacja == "Finder" and self._uruchomi(o, e, punkt, rola)

        def wiadomosc(x):
            return x["rola"] in tlo.POLA and not x["haslo"] and (x["rola"] == "AXTextArea" or not x["www"]) and enter_wysyla(
                {"rola": x["rola"], "podrola": x["podrola"], "nazwa": nazwa_elementu(x), "wysokosc": x["ramka"][3]})
        tresc = max((str(tlo._atrybut(x["el"], "AXValue") or "") for x in o.elementy.values() if wiadomosc(x)), key=len, default="")
        if co == "klawisze" and enter_wysyla(pole):
            tresc = pole["wartosc"] or tresc
        pytanie = pytanie_o_krok(krok, o, nazwa, pole, wid in self.moje, rola, tresc, podrola=podrola, inaczej=inaczej, domyslny=domyslny, upuszcza_na=upuszcza_na,
                              moj_program=o.pid in self.uruchomione and set(self.okna_programu(o.pid)) <= self.moje,
                              w_ciemno=not nazwa and rola not in Z_NATURY_BEZ_NAZWY and wid not in self.w_ciemno, uruchomi=uruchomi)
        klawisz = rozbierz(str(krok.get("tekst") or ""))[0] if co == "klawisze" else None
        if pytanie.startswith(ZAMKNAC):
            cele = ["zamknięcie okna"]
        elif co == "klawisze":
            cele = [nazwa] if klawisz not in (RETURN, SPACJA) else [domyslny or (str((pole or {}).get("nazwa") or "") or "Enter" if tresc.strip() else "")]
        else:
            cele = [str(krok.get("tekst") or "")] if co == "menu" else [nazwa, upuszcza_na] if co == "przeciagnij" and upuszcza_na else [nazwa] if co != "przeciagnij" else []
        if any(cele):   # bez nazwy z programu nie wiadomo, w co to trafi, a opis od agenta to tylko jego domysł
            cele = [c for c in (*cele, inaczej.strip()[:200] if rola not in WIERSZE else "", str(krok.get("opis") or "")) if c]
        self.o_co = {"cele": cele if any(cele) else [], "calosc": tresc, "enter": klawisz in (RETURN, SPACJA), "wazny": bool(krok.get("wazny"))}
        if W_CIEMNO in pytanie and punkt:
            self.o_co |= {"obraz": self._obraz_miejsca(o, punkt), "opis": str(krok.get("opis") or "")}
        return pytanie

    def _uruchomi(self, o: Okno, e: dict | None, punkt, rola: str) -> bool:
        """Czy dwuklik w Finderze trafi w coś, co się uruchomi. Finder mówi, który to plik, więc nazwa z ekranu nie ma tu znaczenia. Nazwa pliku bez adresu: nie wiadomo,
        więc pyta. Reszta rzeczy bez adresu to pasek boczny i przyciski."""
        plik = tlo.plik_elementu(e["el"]) if e is not None else tlo.plik_w_punkcie(o.pid, o.wid, *punkt) if punkt else ""
        if not plik:
            return rola == "AXTextField"
        if powod := self.tajny(plik):
            raise ZlyKrok(powod)
        prawdziwy = Path(os.path.realpath(plik))
        if prawdziwy.suffix.lower() == ".app" and str(prawdziwy).startswith(tuple(p + "/" for p in PROGRAMY)):   # zainstalowany program wolno otworzyć i bez Findera
            if powod := zamknieta(prawdziwy.stem, str(prawdziwy)):
                raise ZlyKrok(powod)
            return False
        return uruchamia(Path(plik))

    def _sprawdz_adres(self, o: Okno, pole: dict | None):
        """Enter otwiera to, co stoi w polu, a nie ostatni wpisany kawałek. Adres złożony z części nie przeszedł w całości przez ocenę kroku (agenci_proces.ocen),
        więc agent ma go wpisać jeszcze raz, tak żeby było widać, dokąd idzie."""
        if pole is not None and (pole["www"] or pole["rola"] not in JEDNA_LINIA):
            return
        kawalki = self.wpisane.get(o.wid) or []
        stoi = str((pole or {}).get("wartosc") or "") or "".join(k or "" for k in kawalki)
        if powod := self.tajny(stoi):
            raise ZlyKrok(powod)
        if kawalki and self._przegladarka(o) and skroty.wpisany_adres(stoi) and not (w_calosci(stoi, kawalki) and ((pole or {}).get("wartosc") or len(kawalki) == 1)):
            raise ZlyKrok("Adres w pasku jest złożony z kilku kawałków. Wpisz go w całości jednym krokiem „pisz” z zastap i dopiero wtedy naciśnij Enter.")

    def _nazwa_w_punkcie(self, o: Okno, punkt: tuple[float, float]) -> tuple[str, str]:
        """Świeżo narysowany kawałek strony (wyniki szukania w Spotify) przez chwilę nie ma nazw, więc zanim Sowa zapyta o klik w ciemno, zagląda jeszcze parę razy.
        Po zgodzie na to okno też: „Usuń” ma się pokazać, zanim w nie kliknie. Program, który nie mówi zupełnie nic (Blender), już jej nie spowalnia."""
        for i in range(4):
            rola, nazwa = tlo.nazwa_w_punkcie(o.pid, o.wid, *punkt)
            if nazwa or rola in Z_NATURY_BEZ_NAZWY or not rola and o.wid in self.w_ciemno or i == 3 or self.koniec.wait(NA_NAZWE_S / 3):
                break
        return rola, nazwa

    def _obraz_miejsca(self, o: Okno, punkt: tuple[float, float]) -> str:
        """Kawałek zrzutu z czerwonym kółkiem tam, gdzie trafi klik: tylko z niego sędzia trybu auto dowie się, co to jest. Zrzut jest świeży, bo od tego,
        na który patrzył agent, w oknie mogło stanąć co innego. Bez obrazu: pusty napis, więc pyta człowieka."""
        self._pod_klikiem = None
        try:
            klatka = tlo.zrzut(o.wid, ZDJECIE)
            s = klatka.width / tlo.ramka_okna(o.wid)[2]
        except (RuntimeError, ValueError, OSError, ZeroDivisionError):
            return ""
        x, y = punkt[0] * s, punkt[1] * s
        self._pod_klikiem = klatka.crop(tuple(int(v) for v in (x - POD_KLIKIEM[0], y - POD_KLIKIEM[1], x + POD_KLIKIEM[0], y + POD_KLIKIEM[1]))).convert("L")
        lewo, gora = (int(max(0, min(a - ile / 2, bok - ile))) for a, ile, bok in ((x, MIEJSCE[0], klatka.width), (y, MIEJSCE[1], klatka.height)))
        kawalek = klatka.crop((lewo, gora, min(klatka.width, lewo + MIEJSCE[0]), min(klatka.height, gora + MIEJSCE[1]))).convert("RGB")
        ImageDraw.Draw(kawalek).ellipse([x - lewo - 16, y - gora - 16, x - lewo + 16, y - gora + 16], outline=(255, 0, 0), width=3)
        bufor = io.BytesIO()
        kawalek.save(bufor, format="JPEG", quality=85)
        return base64.b64encode(bufor.getvalue()).decode()

    def _zgoda(self, o: Okno, krok: dict, zgoda: str, raz: bool = False):
        """Sprawdzane tuż przed ruchem, a nie tylko na początku: odpowiedź użytkownika może przyjść po dwóch minutach i w oknie bywa już co innego.
        zgoda: pytanie, na które odpowiedział „tak”. Inne pytanie to inna rzecz, więc trzeba zapytać jeszcze raz."""
        if self.koniec.is_set():
            raise Zajete("Zadanie zatrzymane.")
        ocenione = self._pod_klikiem   # na to patrzył sędzia trybu auto
        pytanie = self.pytanie(o.wid, krok)
        if pytanie and (pytanie != zgoda or raz and W_CIEMNO in pytanie and not to_samo(ocenione, self._pod_klikiem)):
            raise TrzebaZgody(pytanie, self.o_co)

    def opis(self, krok: dict, e: dict | None) -> str:
        co, nazwa, tekst = krok["co"], ((nazwa_elementu(e) if e else "") or str(krok.get("opis") or ""))[:36], str(krok.get("tekst") or "")
        if co in ("klik", "nacisnij"):
            return t("Klikam „{co}”", co=nazwa) if nazwa else t("Klikam")
        if co == "dwuklik":
            return t("Otwieram „{co}”", co=nazwa) if nazwa else t("Otwieram")
        if co == "prawy":
            return t("Prawy klik „{co}”", co=nazwa) if nazwa else t("Prawy klik")
        if co == "przeciagnij":
            return t("Przeciągam „{co}”", co=nazwa) if nazwa else t("Przeciągam")
        if co == "pisz":
            return t("Piszę „{tekst}”", tekst=tajemnice.ukryj(" ".join(tekst.split()))[:36])
        if co == "klawisze":
            return t("Naciskam {klawisze}", klawisze=tekst)
        if co == "menu":
            return t("Menu {droga}", droga=tekst.replace(">", "›"))
        return t("Przewijam") if co == "przewin" else ""

    def wykonaj(self, wid: int, krok: dict, zgoda: str = "", raz: bool = False) -> str:
        """Jeden krok. Zwraca, co się stało; wyjątek, gdy się nie dało. TrzebaZgody: zapytaj użytkownika i zawołaj jeszcze raz z tym pytaniem jako zgodą.
        raz: zgodził się sędzia trybu auto, a nie człowiek, więc o następny klik w ciemno trzeba zapytać znowu."""
        o, co = self.okno(wid), krok["co"]
        if W_CIEMNO in zgoda and not raz:   # zanim padło „tak”, program zdążył podać nazwę i pytania już nie ma, a zgoda na to okno padła i ma zostać (27.12.2026, Spotify)
            self.w_ciemno.add(wid)
        if co not in CO:
            raise ZlyKrok(f"Nie ma kroku „{co}”. Są: {', '.join(CO)}.")
        with _wspolny_zamek:
            if _zajete.setdefault(wid, self) is not self:
                raise ZlyKrok("W tym oknie pracuje teraz inny agent. Otwórz własne (nowe_okno).")
        if co != "czekaj":
            self.poczekaj_na_okno(o)
            self._zgoda(o, krok, zgoda, raz)
        e, punkt = self.cel(o, krok)
        self.ostatni_punkt = punkt
        pole = tlo.miejsce_elementu(e["el"]) if co == "pisz" and e and punkt else None
        self._pole = (pole[0] - tlo.ramka_okna(wid)[0], pole[2]) if pole else None
        if co == "czekaj":
            ile = max(0.5, min(15.0, float(krok.get("ile") or 3)))
            return "zmieniło się" if self.uspokoj(wid, o.obraz or tlo.zrzut(wid, ZDJECIE), ile, ile)[0] else "bez zmian"
        self.na_krok(self.opis(krok, e))
        if punkt is not None and o.obraz is not None:
            self._pokaz(o, punkt)
        return self._zrob(o, co, krok, e, punkt, zgoda, raz)

    def _zrob(self, o: Okno, co: str, krok: dict, e: dict | None, punkt, zgoda: str, raz: bool = False) -> str:
        tekst = str(krok.get("tekst") or "")
        if co == "menu":
            pozycja, sa = tlo.pozycja_menu(o.pid, [k.strip() for k in tekst.split(">") if k.strip()])
            if pozycja is None:
                raise ZlyKrok(f"Nie ma w menu „{tekst}”. Na tym poziomie jest: {', '.join(sa) or 'nic'}.")
            with self._klawiatura(o):
                self._zgoda(o, krok, zgoda, raz)   # „Wyślij” z menu: na klawiaturę czeka się do pół minuty, a w wiadomości może stać już co innego
                tlo.oddaj_klawiature(o.pid, o.wid)
                if not tlo.nacisnij(pozycja):
                    raise ZlyKrok(f"Aplikacja nie pozwoliła wybrać „{tekst}” z menu.")
                if WKLEJA.search(tekst):
                    self._wpisal(o, None)
                time.sleep(0.1)
            return "wybrane z menu"
        if co == "klawisze":
            with self._klawiatura(o):
                if not tlo.oddaj_klawiature(o.pid, o.wid):
                    raise ZlyKrok("Aplikacja nie oddała klawiatury temu oknu, może ma otwarte okienko z pytaniem. Obejrzyj inne okna tej aplikacji.")
                if (f := tlo.fokus(o.pid)) is not None and f["haslo"] and rozbierz(tekst)[0] not in (RETURN, TAB, ESC):
                    raise ZlyKrok("Fokus jest w polu na hasło. Haseł nie wpisujesz ani nie wklejasz: niech zrobi to użytkownik.")
                pozycja, chce = tlo.pozycja_skrotu(o.pid, tekst), max(1, min(30, int(krok.get("ile") or 1)))
                razy, czemu_nie = 0, ""
                while razy < (1 if zgoda else chce):   # „tak” na zamknięcie okna to nie „tak” na pięć następnych
                    try:   # przed każdym razem od nowa: w oknie może stać już co innego
                        self._zgoda(o, krok, zgoda, raz)
                        if not tlo._czynne(o.pid, o.wid):
                            raise ZlyKrok("Klawisze trafiłyby już do innego okna tej aplikacji, może wyskoczyło okienko z pytaniem. Obejrzyj jej okna.")
                    except (TrzebaZgody, ZlyKrok) as b:
                        if not razy:
                            raise
                        czemu_nie = "na następny raz trzeba zgody" if isinstance(b, TrzebaZgody) else "okno się zmieniło"   # zrobione zostaje zrobione
                        break
                    if pozycja is not None and not tlo.nacisnij(pozycja):
                        if razy:
                            czemu_nie = "program go nie przyjął"
                            break
                        pozycja = None
                    if pozycja is None:
                        tlo.klawisze(o.pid, tekst)
                    razy += 1
                    kod, flagi = rozbierz(tekst)
                    if kod == RETURN:
                        self.wpisane.pop(o.wid, None)
                    elif zmienia_tekst(kod, flagi):
                        self._wpisal(o, None)
                    time.sleep(0.02 if pozycja is None else 0.1)
            if zgoda and chce > 1:
                czemu_nie = "na każdy następny raz trzeba osobnej zgody"
            ile_razy = "" if chce == 1 else f" {razy} razy" + (f" z {chce}, dalej nie: {czemu_nie}" if razy < chce else "")
            return ("naciśnięte" if pozycja is None else "skrót wybrany z menu") + ile_razy
        if co == "przewin":
            x, y = punkt or (tlo.ramka_okna(o.wid)[2] / 2, tlo.ramka_okna(o.wid)[3] / 2)
            tlo.przewin(o.pid, o.wid, x, y, {"góra": "up", "dół": "down", "lewo": "left", "prawo": "right"}.get(str(krok.get("kierunek") or "dół"), "down"), int(krok.get("ile") or 5))
            return "przewinięte"
        if co == "pisz":
            return self._pisz(o, tekst, e, punkt, bool(krok.get("zastap")))
        if e is None and punkt is None:
            raise ZlyKrok(f"Do kroku „{co}” podaj e (numer elementu) albo x i y.")
        if e is not None and not e["wlaczony"]:
            raise ZlyKrok(f"„{nazwa_elementu(e)}” jest teraz nieaktywne.")
        # Poza widokiem i w programie, w którym jest użytkownik, naciskamy bez myszy: klik wyciągnąłby okno Sowy na jego okno.
        if e is not None and (co == "nacisnij" or co == "klik" and not krok.get("z_klawiszem") and (punkt is None or e["rola"] in SAME_SIE_NACISKAJA and self._wspolna(o))):
            with self._straz(lambda pid: pid == o.pid):
                if tlo.nacisnij(e["el"]):
                    return "naciśnięte"
            if co == "nacisnij":
                raise ZlyKrok("Tego elementu nie da się nacisnąć bez myszy. Kliknij go.")
        if co == "nacisnij":
            raise ZlyKrok("nacisnij działa tylko na element z listy (e).")
        if co == "prawy" and e is not None and tlo.chromium(o.pid) and tlo.nacisnij(e["el"], "AXShowMenu"):
            return "menu otwarte"
        if punkt is None:
            tlo.nacisnij(e["el"], "AXScrollToVisible")
            time.sleep(0.2)
            _, punkt = self.cel(o, krok)
            if punkt is None:
                raise ZlyKrok("Element jest poza widokiem i nie dał się przewinąć. Przewiń do niego i obejrzyj okno.")
        if co == "najedz":
            tlo.najedz(o.pid, o.wid, *punkt)
            return "najechane"
        with self._klawiatura(o):
            self._zgoda(o, krok, zgoda, raz)  # na klawiaturę czeka się do pół minuty, a zgoda sędziego jest na to, co widział
            if e is not None and (punkt := self.cel(o, krok)[1]) is None:
                raise ZlyKrok("Element uciekł z widoku. Obejrzyj okno jeszcze raz.")
            if co == "przeciagnij":
                if krok.get("do_x") is None or krok.get("do_y") is None:
                    raise ZlyKrok("Do przeciągania podaj też do_x i do_y.")
                if tlo.przeciagnij(o.pid, o.wid, *punkt, float(krok["do_x"]) / o.skala, float(krok["do_y"]) / o.skala):
                    return "przeciągnięte"
                return ("przeciągnięte, ale program czyta tu prawdziwą mysz użytkownika, której nie ruszasz, więc pewnie nie zadziałało. Sprawdź na zrzucie "
                        "i w razie czego zrób to skrótem, liczbą wpisaną w pole albo poleceniem z menu")
            tlo.klik(o.pid, o.wid, *punkt, przycisk="prawy" if co == "prawy" else "lewy", ile=2 if co == "dwuklik" else 1,
                     flagi=rozbierz(f"{krok['z_klawiszem']}+a")[1] if krok.get("z_klawiszem") else 0)
        return "kliknięte"

    def _wpisal(self, o: Okno, tekst: str | None, zastap: bool = False):
        """Zapamiętuje, z czego składa się to, co stoi w polu (_sprawdz_adres)."""
        if zastap:
            self.wpisane.pop(o.wid, None)
        self.wpisane.setdefault(o.wid, []).append(tekst)

    def _pisz(self, o: Okno, tekst: str, e: dict | None, punkt, zastap: bool) -> str:
        if not tekst:
            raise ZlyKrok("Do kroku „pisz” podaj tekst.")
        if e is not None and e["haslo"]:
            raise ZlyKrok("To pole na hasło. Haseł nie wpisujesz: niech zrobi to użytkownik.")

        def jest(wartosc) -> bool:
            return isinstance(wartosc, str) and " ".join(tekst.split())[-24:] in " ".join(wartosc.split())

        # użytkownik jest w tym samym programie: zwykłe pole wypełniamy bez zabierania mu klawiatury
        if e is not None and not e["www"] and self._wspolna(o) and tlo.wstaw(e["el"], tekst, zastap) and jest(tlo._atrybut(e["el"], "AXValue")):
            self._wpisal(o, tekst, zastap)
            return "wpisane"
        with self._klawiatura(o):
            if punkt is not None:
                tlo.klik(o.pid, o.wid, *punkt)
                time.sleep(0.12)
            if not tlo.oddaj_klawiature(o.pid, o.wid):
                raise Zajete("Aplikacja nie oddała klawiatury temu oknu. Obejrzyj inne okna tej aplikacji, może któreś o coś pyta.")
            przed = tlo.fokus(o.pid)
            if przed is not None and przed["haslo"]:
                raise ZlyKrok("Fokus jest w polu na hasło. Haseł nie wpisujesz.")
            if przed is not None and przed["rola"] in NIE_DO_PISANIA:
                raise ZlyKrok("Fokus nie jest w polu tekstowym, a litery byłyby tu skrótami. Kliknij pole i spróbuj jeszcze raz.")
            if zastap:
                if not tlo.zaznacz_wszystko(o.pid) and ((p := tlo.pozycja_skrotu(o.pid, "cmd+a")) is None or not tlo.nacisnij(p)):
                    tlo.klawisze(o.pid, "cmd+a")
                time.sleep(0.08)
            # Samo pisanie nigdy niczego nie wysyła: nowa linia to zwykły Enter tylko w dokumencie, gdzie indziej shift+Enter, a w polu na jedną linię spacja.
            czysty = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", tekst.replace("\r\n", "\n").replace("\r", "\n"))
            w_dokumencie = przed is not None and dokument(przed)
            if not w_dokumencie:
                czysty = czysty.replace("\t", " ")
            if przed is not None and (przed["rola"] in JEDNA_LINIA or w_szukaniu(przed)):
                czysty = " ".join(czysty.splitlines())
            slepe = przed is None or przed["wartosc"] is None
            tlo.pisz(o.pid, czysty, miekko=not w_dokumencie, po_znaku=slepe or bool(przed["www"]), pauza_s=tlo.rece.PAUZA_ZNAKU_S if slepe else tlo.rece.PAUZA_WWW_S)
            if przed is None or not przed["www"]:
                self._wpisal(o, czysty, zastap)
            time.sleep(0.15)
            po = tlo.fokus(o.pid)
        if dostepnosc.milczy(po):
            return "wpisane; aplikacja nie mówi, co jest w polu, sprawdź na zrzucie"
        if not jest(po["wartosc"]) and (przed or {}).get("wartosc") == po["wartosc"]:
            if po["rola"] in tlo.POLA and tlo.wstaw(po["el"], tekst, zastap):
                return "wpisane"
            raise ZlyKrok(f"Tekst nie pojawił się w polu. Fokus jest w: {po['nazwa'] or po['rola'] or 'nie wiadomo'}. Kliknij właściwe pole i spróbuj jeszcze raz.")
        return f"wpisane; w polu jest teraz „{' '.join(po['wartosc'].split())[-140:]}”"

    def posprzataj(self):
        self.koniec.set()
        self.odloz()
        with _wspolny_zamek:
            ostatni = not _zajete
        if ostatni:
            tlo.schowaj_drzewa()


def inne(a: Image.Image, b: Image.Image) -> bool:
    """Czy na zrzutach widać różnicę większą niż mruganie kursora w polu."""
    ma, mb = (np.asarray(o.convert("L").resize((160, 120)), dtype=np.int16) for o in (a, b))
    return int((np.abs(ma - mb) > 14).sum()) > 3


def pusty_obraz(obraz: Image.Image, elementy: list[dict], skala: float) -> bool:
    """Program wymienia przyciski i napisy, a na zrzucie w ich miejscach nic nie ma. Safari i programy na jego silniku tak zwalniają pamięć okna,
    którego system nie wyświetla, bo jest zasłonięte albo na innym pulpicie."""
    szare, puste, ile = np.asarray(obraz.convert("L"), dtype=np.float32), 0, 0
    for e in elementy:
        if ile == 12:
            break
        if not (e["www"] and e["widac"] and (e["nazwa"] or e["srodek"])):
            continue
        x, y, w, h = (v * skala for v in e["ramka"])
        kawalek = szare[max(0, round(y)):round(y + h), max(0, round(x)):round(x + w)]
        if kawalek.size:
            ile += 1
            puste += float(kawalek.std()) < 1.5
    return ile > 0 and puste >= 0.8 * ile
