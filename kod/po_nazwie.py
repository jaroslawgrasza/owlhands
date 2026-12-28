"""Akcje po nazwie: klik, wpisz, włącz i wyłącz, menu, sprawdź.

Który to element, mówi nazwy.py. Tutaj dzieje się reszta: zgoda, klik (albo naciśnięcie bez myszy, gdy rzecz leży poza widokiem)
i sprawdzenie na miejscu, czy wyszło. Dowód (z.dowod) zwalnia model z oglądania zrzutu po odpowiedzi, więc dotyczy całej wiadomości:
każdy wcześniejszy krok musi mieć widoczny skutek, a wysłanie, usunięcie i zakup własne „sprawdź”.
"""

import dataclasses
import re
import time
from dataclasses import dataclass
from types import SimpleNamespace

from anthropic.tools import ToolError

import dostepnosc
import fragment
import nazwy
import rece
from drzewo import JEDNOWIERSZOWE, LISTY, PRZYCISKI, TEKST, WIERSZE
from jezyk import t
from mozg import Przerwano
from nazwy import DOKLADNA, PEWNA, norm, stopien
from ryzyko import CALA_NAZWA, KASUJE, KONIEC_ZAKUPU, PORADNIK, POST, czysta
from sposoby import Zawiodlo

AKCJE = {"klik_nazwa", "wpisz", "przelacz", "menu", "sprawdz", "zmien"}
ZMIENIAJA = {"left_click", "right_click", "middle_click", "double_click", "triple_click", "left_click_drag", "scroll", "key", "type",
             "otworz_aplikacje", "otworz_strone", "zamknij_aplikacje", "uloz_okna"}   # pozostałe akcje, po których ekran wygląda inaczej
PROGRAMY = {"otworz_aplikacje", "otworz_strone", "zamknij_aplikacje"}   # po nich z przodu stoi co innego niż przedtem
KLIK = {"left_click": ("Klikam „{co}”", {}), "right_click": ("Prawy klik „{co}”", {"prawy": True}), "double_click": ("Klikam dwa razy „{co}”", {"ile": 2}),
        "triple_click": ("Zaznaczam „{co}”", {"ile": 3})}
# Wszystkie wzory niżej są na napisy z ekranu, a te bywają po polsku, angielsku i hiszpańsku bez względu na język użytkownika. Pasują do nazw po norm(), czyli bez ogonków i ñ.
# Te nazwy pytają zawsze, także gdy w poleceniu nie padło nic o usuwaniu ani o kupowaniu. „Usuń z listy” i „Tak, usuń” pytają, zakładka „Usunięte” i „Nie usuwaj” nie.
# Na początku nazwy po norm(), w środku krótkiej tak, jak stoi na ekranie: bez ogonków „płacę” to angielskie „place”. Długa nazwa to zwykle treść (wiersz
# z wiadomością), chyba że zaczyna się od zgody: „Akceptuję regulamin sklepu i zamawiam z obowiązkiem zapłaty”.
_CZYSCI = r"format (?:the |this )?(?:disk|drive|card|volume|partition)|clear (?:the )?(?:memory|cache)"
_CZYSCI_ES = r"formate(?:ar|a|e|á|é)|(?:borr|limpi|vac[ií])(?:ar?|e|á|é) (?:la )?(?:memoria|cach[eé])"
NIEODWRACALNE = re.compile(rf"(?:{KASUJE}|{KONIEC_ZAKUPU}|{POST}|place$|sformatuj|o?publikuj|wyloguj|wyczysc pamiec|empty|publish|log ?out|sign ?out|discard$|transfer$|{_CZYSCI}|"
                           rf"{_CZYSCI_ES}|publi(?:car|ca|que)|(?:cerrar|cierra|cierre) (?:\w+ ){{0,3}}sesion(?:es)?|vaci(?:ar?|e)|salir de la cuenta|descartar$)\b|{CALA_NAZWA}$")
W_KROTKIEJ = re.compile(rf"\b(?:{KASUJE}|{KONIEC_ZAKUPU}|sformatuj|{_CZYSCI}|{_CZYSCI_ES})\b", re.I)
OD_ZGODY = re.compile(r"(?:tak|yes|ok|rozumiem|(?:za)?akceptuj\w*|zapozna\w+|zgadzam|wyrazam|potwierdz\w*|oswiadcz\w*|kontynuuj|przechodze|klikajac|i (?:understand|agree|accept|confirm|have|want|acknowledge|consent)|agree|accept|confirm|continue|proceed|by|"
                      r"trwale|permanently|przywroc|restore|"
                      r"si|acepto|aceptar|entiendo|entendido|comprendo|he leido|confirm(?:o|ar)|(?:estoy )?de acuerdo|continuar|continuo|proceder|declaro|doy mi|autorizo|al (?:hacer|pulsar)|quiero|permanentemente|definitivamente|restaurar)\b")
# Coś wychodzi na zewnątrz, kosztuje, ginie albo kogoś zaczepia. Takiego kroku nie potwierdza sama zmiana na ekranie i nie robi go odruch.
POWAZNE = re.compile(
    r"\b(?:wysl\w*|wysyl\w*|przesl\w*|przekaz\w*|send\w*|submit\w*|forward\w*|odpowiedz wszystkim|reply all|udostepni\w*|share|opublik\w*|publik\w*|publish\w*|tweet\w*|"
    r"(?:za|o|w)?plac\w*|platnosc\w*|pay\w*|checkout|transakcj\w*|przelew\w*|przelej|transfer\w*|kup|kupuj\w*|kupic|buy|zamow|zamaw\w*|zloz\w*|order|purchase|"
    r"podpisz\w*|podpis|sign|licyt\w*|bid|doladuj\w*|zarezerw\w*|rezerw\w*|book|reserve|subskrybuj\w*|subscribe|unsubscribe|"
    r"polacz\w*|zadzwon\w*|dzwon\w*|call|facetime|dolacz\w*|join|opusc\w*|leave|rozlacz\w*|hang up|disconnect|komentarz\w*|skomentuj\w*|comment\w*|zapros\w*|invite\w*|"
    r"usun\w*|usuw\w*|s?kasuj\w*|wymaz\w*|delete\w*|remove\w*|erase\w*|trash|kosz\w*|oproznij|empty|odinstaluj|uninstall|zniszcz\w*|destroy|"
    r"nie zapisuj|don t save|discard\w*|porzuc\w*|odrzuc\w*|reject|decline|archiw\w*|archive\w*|merge|deploy\w*|wdroz\w*|run|uruchom\w*|execute|wykonaj|"
    r"zrezygnuj\w*|wypisz\w*|zablokuj\w*|block|zglos\w*|report|przywroc\w*|revert|restore|cofnij\w*|undo|reset\w*|zresetuj\w*|glos|glosuj|zaglosuj\w*|vote|"
    r"potwierdz\w*|confirm|zatwierdz\w*|approve|akceptuj\w*|zaakceptuj\w*|accept|zezwol\w*|allow|zapisz sie|sign up|zarejestruj\w*|register|obserwuj|follow|lubie|like|"
    r"wyloguj\w*|log ?out|sign ?out|zaloguj\w*|log ?in|sign ?in|zakoncz\w*|quit|wylacz komputer|shut ?down|restart|"
    r"finish|end(?: (?:the |this )?(?:call|meeting|session|chat|task|process|now))?$|"
    # po hiszpańsku; „archivo” to menu Plik, „pagina” strona, a „borrador” szkic
    r"(?:re)?envi\w*|mand(?:ar\w*|al[eo]\w*|asel\w*)|(?:responde\w*|contesta\w*) a todos|compart\w*|publi(?:c|qu)\w*|tuite\w*|twitte\w*|"
    r"pag(?:ar\w*|a|o|os|ue)|transacci\w*|compr(?:a\w*|e|o)|pedido\w*|pedir\w*|encarg\w*|realizar|tramitar|finaliz\w*|terminar|"
    r"firm(?:ar\w*|a|e|o)|puj(?:ar\w*|a|e|o)|recargar (?:el |mi )?(?:saldo|movil|telefono|celular|tarjeta)|reserv\w*|suscri\w*|darse de baja|dar de baja|anular\w*|cancelar (?:\w+ ){0,3}?(?:suscripcion|pedido|reserva|cita|compra)|"
    r"llam(?:ar\w*|a|e|ada\w*)|videollamad\w*|unir\w*|unete|abandon\w*|salir|colgar|cuelga|desconect\w*|coment\w*|invit\w*|"
    r"elimin\w*|borr(?!ador)\w*|suprim\w*|quit(?:ar\w*|a|e)|papelera|basura|vaci(?:ar\w*|a|e)|desinstal\w*|destru\w*|"
    r"no guard\w*|sin guardar|descart\w*|rechaz\w*|archiv(?:ar\w*|a|e)|fusion\w*|combinar|desplegar|despliega|implement\w*|ejecut\w*|"
    r"renunci\w*|bloque\w*|denunci\w*|report(?:ar\w*|a|e)|restaur\w*|revert\w*|revierte|deshac\w*|deshaz|restablec\w*|reinici\w*|vot(?:ar\w*|a|e|o)|"
    r"confirm\w*|aprob\w*|aprueb\w*|acept\w*|permit\w*|autoriz\w*|registr(?:ar\w*|ate|ese)|inscri\w*|apunt(?:ar\w*|ate)|segu(?:ir|irle)|sigue|me gusta|"
    r"(?:cerrar|cierra|cierre|iniciar|inicia|inicie) (?:la |tu )?sesion|acceder|apag(?:ar\w*|a|ue))\b")
ZAMYKA = re.compile(r"(?:zamknij (?:okn|kart|wszyst|program|aplikac)|zakoncz|quit\b|exit(?! full)|close (?:(?:this|the|other|all) )?(?:window|tab|all|button)|czerwony przycisk zamykania|"
                    r"uruchom ponownie|restart|shut ?down|wylacz (?:komputer|mac)|wymus|force|red close button|finish$|end(?: (?:the |this )?(?:call|meeting|session|chat|task|process|now))?$|"
                    r"(?:cerrar|cierra|cierre) (?:(?:el|la|las|los|esta|este|otras|otros|todas|todos) ){0,2}(?:ventana|pestana|solapa|tod|programa|aplicaci|app)|salir(?! de (?:la )?pantalla)|finaliza(?:r\b|$)|termina(?:r\b|$)|"
                    r"reiniciar|apagar(?:$| (?:el |la )?(?:equipo|ordenador|computador|mac))|forzar|boton (?:rojo|de (?:cierre|cerrar)))")
ZAMYKA_APPLE = re.compile(r"(?:wylacz|uspij|sleep|uruchom ponownie|restart|shut ?down|wymus|force|zablokuj|lock|apagar|reposo|suspender|reiniciar|forzar|bloquear)")


# Do POWAZNE: zamykanie, instalowanie i nadpisywanie. Szeroko, bo dla odruchu niepotrzebne trafienie kosztuje tylko pytanie do modelu.
NIE_ODRUCHEM = re.compile(r"\b(?:zamk\w*|zamyk\w*|close\w*|quit|exit|zakoncz\w*|(?:za|od)?instal\w*|install\w*|z?aktualiz\w*|update\w*|upgrade\w*|wyczysc\w*|clear\w*|s?formatuj\w*|zastap\w*|replace\w*|"
                          r"nadpisz\w*|overwrite|odlacz\w*|eject|wysun\w*|uspij|sleep|wylacz (?:mac\w*|komputer\w*)|wymus\w*|force|przen(?:ies|os)\w*|zmien nazwe|rename|agree|zgadzam|zgoda|odbierz|"
                          r"move|claim|collect|pick up|answer|format (?:the |this )?(?:disk|drive|card|volume)|"
                          r"cerr\w*|cierr\w*|instal\w*|actualiz\w*|mejorar|limpi\w*|formate\w*|reemplaz\w*|remplaz\w*|sustitu\w*|sobrescrib\w*|expuls\w*|reposo|suspend\w*|apag\w*|forz\w*|fuerza|"
                          r"mover\w*|mueve|muevelo|traslad\w*|renombr\w*|cambiar (?:el |de )?nombre|de acuerdo|acepto|recog\w*|contestar|descolgar)\b")


def urwij(tekst: str, ile: int = 38) -> str:
    tekst = " ".join(str(tekst).split())
    return f"{tekst[:ile]}…" if len(tekst) > ile else tekst


def cytat(tekst: str, ile: int = 38) -> str:
    """Dla modelu, w każdym języku tak samo: „Kliknięte: „…”.” czyta potem doswiadczenie.py. Dla człowieka: t("… „{co}”", co=urwij(…))."""
    return f"„{urwij(tekst, ile)}”"


def ryzyko(nazwa: str, menu: str = "") -> str:
    """Czy taki przycisk albo pozycja menu wymaga zgody: „nieodwracalne”, „zamyka” albo pusty napis."""
    n = norm(nazwa)
    if not PORADNIK.match(n) and (NIEODWRACALNE.match(n) or len(n.split()) <= (16 if OD_ZGODY.match(n) else 6) and W_KROTKIEJ.search(czysta(nazwa))):
        return "nieodwracalne"
    return "zamyka" if ZAMYKA.match(n) or menu == "Apple" and ZAMYKA_APPLE.match(n) else ""


def do_namyslu(nazwa: str, menu: str = "") -> bool:
    """Czy tego nie wolno ruszyć bez modelu: wysyła, kasuje, kosztuje, zamyka albo kogoś zaczepia."""
    n = norm(nazwa)
    return bool(nazwa) and (POWAZNE.search(n) or NIE_ODRUCHEM.search(n) or ryzyko(nazwa, menu)) not in (None, "")


SZUKANIE = re.compile(r"\b(?:szukaj|wyszukaj|przeszukaj|szukanie|wyszukiwanie|wyszukiwania|wyszukiwarka|search|find|url|address (?:and|bar)|pas(?:ek|ku) adresu|"
                      r"buscar?|busque|busqueda|buscador|encontrar|barra de direcciones|direccion y busqueda)\b")
PISANIE = re.compile(r"\b(?:wiadomosc\w*|message\w*|napisz|odpowiedz\w*|reply|koment\w*|comment\w*|post|write|mensaje\w*|escrib\w*|respond\w*|respuesta\w*|comentar\w*|publica\w*|pregunt\w*)\b")   # „Message #search” to rozmowa


def pole_szukania(e) -> bool:
    """Pole, w którym Enter tylko szuka albo otwiera stronę: niczego nie wysyła."""
    return "AXSearchField" in (e.rola, e.podrola) or any(szukanie(n) for n in (e.nazwa, *e.inne) if n)


def szukanie(nazwa: str) -> bool:
    n = norm(nazwa)
    return SZUKANIE.search(n) is not None and not PISANIE.search(n)


def rodzaj_pola(rola: str, podrola: str, *nazwy_: str) -> str:
    """Co przestawia się obok, gdy się w nim pisze: „szukanie” zmienia wyniki, podpowiedzi i kartę wybranej osoby, „pole” najwyżej listę, „tekst” nic."""
    if rola not in nazwy.POLA - {"AXComboBox"} or "AXSearchField" in (rola, podrola) or any(szukanie(n) for n in nazwy_ if n):
        return "szukanie"
    return "tekst" if rola == "AXTextArea" else "pole"


def _to_samo(jest, ma: str) -> bool:
    return isinstance(jest, str) and fragment.wzorcowo(jest) == fragment.wzorcowo(ma)


ROLE = {"wpisz": nazwy.POLA, "przelacz": nazwy.PRZELACZNIKI}


def wszystkie(dane: dict) -> tuple:
    """Każda nazwa, którą ten element może nosić, od najpewniejszej."""
    return dane["nazwa"], *(dane.get("albo") or ())


def namierz(drzewo, nazwa: str, dane: dict):
    """Element, o który chodzi w tej akcji, jeśli jest pewny i już go widać. Jeden szybki rzut oka, bez czekania. Tylko pod pierwszą nazwą:
    zapasowej szukanie nie weźmie, dopóki nie sprawdzi, że pierwszej nie ma nigdzie indziej."""
    if nazwa not in AKCJE - {"menu", "sprawdz", "zmien"}:
        return None
    try:
        widok = drzewo.przod(.25)
        w = nazwy.wybierz(widok.elementy, dane["nazwa"], dane.get("przy", ""), ROLE.get(nazwa), scisle=True)
    except Exception:  # noqa: BLE001  (podgląd celu to dodatek: gdy nie wyjdzie, akcja i tak poszuka go sama)
        return None
    e = w.element
    return e if e is not None and w.pewne and e.widoczny and e.ramka is not None and not widok.niepelny else None


# Klawisze, po których na ekranie nieraz nic się nie zmienia, choć zadziałały: zaznaczanie, kopiowanie, strzałki, formatowanie.
CICHE = re.compile(r"(?:shift\+)?(?:left|right|up|down|home|end|page_?up|page_?down|tab|escape|esc|space|return|enter|delete|backspace|f\d+)|(?:cmd|ctrl|alt)\+(?:shift\+)?(?:[acvxzbiu]|left|right|up|down)")
# Spacja na takim elemencie go naciska, a w polu jest po prostu tekstem.
NA_SPACJE = nazwy.PRZYCISKI | nazwy.PRZELACZNIKI | nazwy.POLA | {"AXMenuItem"}
SKUTEK_S, OTWARCIE_S, W_DRODZE_S = 0.5, 2.5, 2.5   # tyle przed pisaniem czekamy na skutek skrótu; na otwarcie klikniętej rozmowy; na skutek w znanej drodze
ZEGAR = re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?\b|\b\d+ ?(?:s|sek\w*|min\w*|godz\w*|sec\w*|hours?|seg\w*|horas?|h)\b")   # godzina i „2 min temu”
ZAZNACZONE_S, WPISANE_S = 0.35, 1.0   # tyle czekamy, aż program zaznaczy fragment; aż pokaże, co po zmianie jest w polu
CALOSC = 6000               # dłuższy tekst to dokument, a nie pole: nie podmieniamy go w całości
W_MENU_S = 0.4             # tyle szukamy nietrafionej nazwy w zamkniętych menu: pierwszy odczyt dużego programu potrafi trwać 3 s


class BrakPozycji(Zawiodlo):
    """Tej ścieżki nie ma w menu: może jest następna z podanych."""

    def __init__(self, czego: str, jest: str):
        super().__init__(f"{czego} {jest}")
        self.czego, self.jest = czego, jest


@dataclass
class Dlug:
    """Akcja, której skutku jeszcze nie widać."""
    numer: int
    powazna: bool = False       # wysłanie, usunięcie, zakup: sama zmiana na ekranie nie wystarcza, potrzebne jest „sprawdź”
    przed: object = None        # ekran tuż przed nią
    bez: object = None          # czego na nim nie porównywać: sam kliknięty element i jego lista
    fokus: bool = True          # czy przejście kursora to też skutek
    pole: object = None         # kliknięte pole: skutkiem jest kursor w nim, także gdy był tam już wcześniej


# Skróty, po których widać, że coś się zmieniło, ale nie widać, czy to, co trzeba: coś wysłały, skasowały, cofnęły albo wkleiły.
NA_KONIEC = re.compile(r"cmd\+(?:down|end|right)|ctrl\+(?:end|e)|end")   # kursor na koniec: tekst wpisany po nim ma kończyć pole
OBEJRZEC = re.compile(r"(?:.*\+)?(?:return|enter|delete|backspace|forward_?delete)|cmd\+(?:shift\+)?[zvx]")
WSTAJE_S = 1.3             # tyle czekamy na menu programu, który dopiero się otwiera
WIDAC_S, WCZYTANIE_S = 0.35, 1.2   # tyle po akcji czekamy na jej skutek na liście elementów, gdy obraz już stoi; tyle na stronę, która się wczytuje


@dataclass
class Ostatnia:
    """Ostatnia akcja, o której wiadomo, w co trafiła. Gdy widać jej skutek, model nie musi go oglądać."""
    przed: object               # ekran tuż przed nią
    czemu_nie: str = ""         # dlaczego ma ją obejrzeć model, choćby skutek było widać
    dlug: object = None
    pole: object = None         # kliknięte pole: skutkiem jest kursor w nim
    link: bool = False
    konczy: bool = False        # zamyka program: ma zniknąć z przodu
    przewija: bool = False
    wpisane: str = ""           # tekst, który po niej naprawdę stoi w polu


class InnyProgram(ToolError):
    """To, o co chodzi, na pewno stoi w oknie innego programu. program: który ma wyjść na wierzch, zanim zrobimy to jeszcze raz."""

    def __init__(self, tekst: str, program: str):
        super().__init__(tekst)
        self.program = program


class PoNazwie:
    """Akcje po nazwie w jednym zadaniu."""

    def __init__(self, sowa, z, pulpit):
        self.sowa, self.z, self.pulpit, self.d = sowa, z, pulpit, sowa.drzewo
        self.s = pulpit.szukacz = nazwy.Szukacz(self.d, z.stop)
        pulpit.po_nazwie = self
        self.ostatnia: Ostatnia | None = None
        self.wtedy = None       # ekran, który program odczytał, gdy pytał model
        self.spokojny: tuple | None = None   # (program, czy od tamtej chwili nic się na nim samo nie zmieniło); puste: jeszcze nie wiadomo
        self.liczby_stoja = False            # czy od tamtej chwili stały też same liczby: wtedy ich zmiana po akcji jest jej skutkiem
        self.w_ciemno = False   # klik współrzędnymi: nie wiadomo, w jakie pole trafił tekst wpisany po nim
        self.numer = 0          # która to akcja, która coś zmienia
        self.dlugi: list[Dlug] = []
        self.wybor: tuple | None = None    # kliknięta pozycja listy, o której jeszcze nie wiadomo, czy się otworzyła
        self.skrot = ""                    # ostatni skrót albo pozycja menu: pisanie po nich czeka na skutek
        self.kursor = ""                   # ostatnia akcja, gdy był nią skrót: „cmd+a” i „cmd+down” widać dopiero po tym, gdzie stanął wpisany tekst
        self.trafiony = None               # element albo pozycja menu, w którą trafiła ostatnia akcja po nazwie
        self.niepewne = False              # ostatnie „sprawdź” niczego nie dowiodło
        self.lagodnie = False              # odruch: nikt tego nie ogląda, więc staje przed wszystkim, co wysyła, kasuje albo kosztuje
        self.oznaczony = False             # model dopisał „pytaj”: widzi, że tego się nie cofnie
        self.na_koncu = lambda: False      # czy po tym kroku nic już nie pójdzie w ciemno: ostatni krok znanej drogi, a po niej koniec wiadomości
        self.slepo = False                 # ostatnie „sprawdź” trafiło na program, który nic nie pokazuje
        self.czytelnik = None              # czytanie.Czytelnik: wie, na którym ekranie długiej listy co stało

    @property
    def scisle(self) -> bool:
        """Znana droga i odruch: nikt nie patrzy na ekran, więc tylko dokładne nazwy i tylko po widocznym skutku poprzedniego kroku."""
        return self.s.scisle

    @scisle.setter
    def scisle(self, tak: bool):
        self.s.scisle = tak

    def nowa_wiadomosc(self):
        """Model widział zrzut, więc wie, na czym stoi."""
        self.dlugi, self.wybor, self.skrot, self.kursor, self.niepewne, self.w_ciemno = [], None, "", "", False, False
        self.ostatnia, self.spokojny, self.wtedy = None, None, getattr(self.sowa, "widok_modelu", None)
        self.s.nowa_wiadomosc()

    def __call__(self, nazwa: str, dane: dict) -> str:
        z, licznik = self.z, (self.z.zaczete, self.z.udane)
        self.trafiony, self.oznaczony = None, dane.get("pytaj", False)
        if nazwa != "sprawdz":
            z.dowod, self.ostatnia, self.kursor = False, None, ""
        co = {k: v for k, v in dane.items() if k != "pytaj"}
        try:
            try:
                wynik = getattr(self, nazwa)(**co)
            except nazwy.BrakNazwy:   # lista, którą program właśnie przeczytał, trzyma tylko widoczne wiersze: wracamy tam, gdzie to stało
                if nazwa not in ("klik_nazwa", "wpisz", "przelacz") or self.scisle or self.lagodnie or self.czytelnik is None or not self.czytelnik.wroc_do(*wszystkie(dane)):
                    raise
                z.zaczete, z.udane = licznik
                wynik = getattr(self, nazwa)(**co)
        except (nazwy.Zatrzymane, Przerwano):
            raise Przerwano from None
        except Exception as b:
            z.zaczete, z.udane, z.dowod = licznik[0] + 1, licznik[1], False
            if nazwa == "klik_nazwa" and isinstance(b, nazwy.WInnymProgramie) and b.pewny and not (self.scisle or self.lagodnie or self._powazny(b.element)):
                raise InnyProgram(str(b), b.element.aplikacja) from None   # „Wyślij” ze szkicu w tle zostaje dla modelu
            if isinstance(b, nazwy.BrakNazwy):
                raise Zawiodlo(str(b) + (self._w_menu(wszystkie(dane)) if nazwa == "klik_nazwa" else "")) from None
            raise (Zawiodlo if isinstance(b, Zawiodlo) else ToolError)(str(b)) from b
        if dane.pop("albo", None):   # do śladu, dziennika i dróg idzie już tylko to, co naprawdę tu było
            dane.update({"sciezka": list(self.trafiony.sciezka)} if nazwa == "menu" else {"nazwa": self.s.trafiona})
        if nazwa != "sprawdz":
            z.zaczete, z.udane = licznik[0] + 1, licznik[1] + 1
            pole = self.trafiony
            self.s.zrobione("" if nazwa != "wpisz" else "szukanie" if "\n" in dane["tekst"] else rodzaj_pola(pole.rola, pole.podrola, pole.nazwa, *pole.inne),   # po Enter może się zmienić wszystko
                            (pole.rola, pole.nazwa or next(iter(pole.inne), ""), norm(dane["tekst"])) if nazwa == "wpisz" and pole_szukania(pole) else None)
        return wynik

    # ---- co już widać ----
    def _dlug(self, powazna: bool = False, bez=None, fokus: bool = True, pole=None):
        """Tuż przed akcją, która sama nie mówi, czy wyszła."""
        self.numer += 1
        self.dlugi.append(Dlug(self.numer, powazna, self.s.przed, bez, fokus, pole))

    def _zapamietaj(self):
        """Tuż przed akcją. Przy pierwszej w wiadomości widać też, czy ekran zmieniał się sam, gdy model pisał: rozmowa, która się dopisuje, albo
        strona, która się wczytuje, wyglądałaby potem na skutek."""
        self.s.zapamietaj()
        if self.spokojny is None:
            a, b = self.wtedy, self.s.widok
            znane = a is not None and b is not None and not (a.niepelny or b.niepelny) and (a.pid, a.aplikacja) == (b.pid, b.aplikacja)
            self.spokojny = (b.pid, b.aplikacja) if znane else None, znane and nazwy.trwale(a) == nazwy.trwale(b)
            self.liczby_stoja = znane and nazwy.liczby(a) == nazwy.liczby(b)

    def watpliwosc(self) -> str:
        """Dlaczego ostatnią akcję ma obejrzeć model. Pusty napis: nie musi, bo widać jej skutek. Samo „coś się zmieniło” nie wystarcza:
        cel był nazwany, krok nie był poważny, ekran wcześniej stał, nic nie wyskoczyło, a zmieniło się coś poza zegarem i licznikiem."""
        o = self.ostatnia
        if o is None:
            return "nie wiadomo, w co trafiła akcja"
        if self.niepewne:
            return "„sprawdź” niczego nie dowiodło"
        if o.czemu_nie:
            return o.czemu_nie
        if any(d is not o.dlug for d in self.dlugi):
            return "nie widać skutku wcześniejszego kroku"
        if o.przed is None or o.przed.niepelny:
            return "nie wiadomo, co było na ekranie przed akcją"
        program, spokojny = self.spokojny or (None, False)
        if program != (o.przed.pid, o.przed.aplikacja):
            return "nie wiadomo, czy ekran stał spokojnie"
        if not spokojny:
            return "ekran zmieniał się sam"
        poczatek = time.time()
        while True:
            try:
                self._odczytaj(.5)
            except Przerwano:
                return "przerwane"
            w = self.s.widok
            if w is None or w.milczy or w.niepelny:
                return "program nie mówi, co pokazuje"
            czemu = self._bez_skutku(o, w)
            if not czemu:
                self.dlugi.clear()
                self.z.dowod = True
                return ""
            if time.time() - poczatek > (WCZYTANIE_S if w.laduje else WIDAC_S) or self.z.stop.wait(.05):
                return czemu

    def _bez_skutku(self, o: Ostatnia, w) -> str:
        """Czego brakuje, żeby uznać, że na tym odczycie widać skutek. Pusty napis: niczego."""
        bez = o.dlug.bez if o.dlug else None
        przed, teraz = nazwy.trwale(o.przed, bez), nazwy.trwale(w, bez)
        przyszlo, inny = teraz - przed, (w.pid, w.aplikacja) != (o.przed.pid, o.przed.aplikacja)
        if any(e.warstwa >= 2 for e in w.elementy if e.widoczny) and nazwy.trwale(w, lambda e: e.warstwa < 2) - nazwy.trwale(o.przed, lambda e: e.warstwa < 2):
            return "wyskoczyło okienko"
        if o.konczy:
            return "" if inny else "program dalej jest z przodu"
        if w.laduje:
            return "strona się wczytuje"
        if o.link and w.strona != o.przed.strona:
            return "otworzyła się inna strona"
        if 0 < len(przyszlo) <= 6 and any(nazwy.NIE_WYSZLO.search(n) for _, n, _ in przyszlo):   # krótki komunikat, a nie cała nowa strona tekstu
            return "pojawił się napis, że coś nie wyszło"
        if inny or przyszlo or przed - teraz or o.pole is not None and self.d.ma_fokus(o.pole) or o.przewija and nazwy.przesunelo(o.przed, w):
            return ""
        if self.liczby_stoja and nazwy.liczby(o.przed, bez) != nazwy.liczby(w, bez):   # zmieniła się sama liczba, a zanim coś zrobiliśmy, stała
            return ""
        return "nie widać skutku"

    def _rozlicz(self):
        """Skutek ostatniej akcji już widać: nie trzeba jej osobno sprawdzać. Wołane po świeżym odczycie, przed następną."""
        d = self.dlugi[-1] if self.dlugi else None
        if d and d.numer == self.numer and not d.powazna and (
                d.pole is not None and self.d.ma_fokus(d.pole)
                or d.przed is not None and self.s.widok is not None and nazwy.widac_skutek(d.przed, self.s.widok, d.bez, d.fokus)):
            self.dlugi.pop()

    def _dowod(self, wlasny: bool):
        """wlasny: ta akcja sama sprawdziła, że wyszła."""
        self.z.dowod = wlasny and not self.dlugi

    def _odczytaj(self, limit_s: float = .25):
        """Świeży ekran przed akcją. Kłopot z odczytem nie może zatrzymać samej akcji."""
        try:
            self.s.odczytaj(limit_s)
        except nazwy.Zatrzymane:
            raise Przerwano from None
        except Exception as b:  # noqa: BLE001
            print(f"  (odczyt ekranu: {b!r})")
            self.s.widok = None

    def skutek(self, limit_s: float = 1.2) -> bool:
        """Czy widać, że to, co zrobione, zadziałało. Odruch bez widocznego skutku oddaje zadanie modelowi. Sam skutek to jeszcze nie dowód,
        że zrobiło się to, co trzeba, więc z.dowod zostaje, jaki był."""
        if self.niepewne:
            return False
        koniec = time.time() + limit_s
        while self.dlugi and not self.z.dowod:
            if len(self.dlugi) > 1 or self.dlugi[0].powazna or self.dlugi[0].numer != self.numer:
                return False
            self._odczytaj()
            self._rozlicz()
            w = self.s.widok
            if self.dlugi and (w is None or w.milczy or time.time() > koniec):
                if w is not None and not (w.milczy or w.niepelny) or not self.pulpit.widziane or not self.pulpit.uspokoj():
                    return False
                self.dlugi.clear()   # program nie mówi, co pokazuje, ale obraz się zmienił
            elif self.dlugi and self.z.stop.wait(.05):
                raise Przerwano
        return True

    # ---- znana droga i odruch ----
    def _w_miejscu(self):
        """Klawisze, tekst i menu idą do programu z przodu, więc najpierw ma to być ten właściwy."""
        try:
            self.s.w_miejscu()
        except nazwy.Zatrzymane:
            raise Przerwano from None
        except nazwy.BrakNazwy as b:
            raise ToolError(str(b)) from None

    def _bez_namyslu(self, *nazwy_: str, menu: str = "", grozi: str = ""):
        """Odruch zna tylko początek nazwy. Dopiero tutaj widać całą: „Dalej (kup teraz)”. grozi: co wiadomo o samym elemencie, choćby nie miał nazwy."""
        zle = next((n for n in nazwy_ if n and (self.oznaczony or grozi or do_namyslu(n, menu))), "")
        if self.lagodnie and (zle or grozi):
            raise ToolError(f"{cytat(zle, 80)} to nie jest rzecz do zrobienia odruchem, więc tego nie ruszyłam.")

    def _lagodny_klawisz(self, skrot: str, tekst: str):
        if ("return" in rece.nazwy_klawiszy(skrot) or "\n" in tekst) and not self._czekaj(self._kursor_w_szukaniu, .6):
            raise ToolError("Enter poszedłby tu do czegoś innego niż szukanie, więc nic nie nacisnęłam.")
        if skrot == "space" and (dostepnosc.fokus() or {}).get("rola") in NA_SPACJE:
            raise ToolError("Spacja nacisnęłaby tu przycisk albo trafiła do tekstu, więc jej nie nacisnęłam.")

    # ---- pozostałe akcje: pamiętamy, co było przed nimi i co dowodzą ----
    def przed(self, nazwa: str, dane: dict | None = None):
        if nazwa not in ZMIENIAJA:
            return
        self.z.dowod, self.ostatnia = False, None
        tekst = str((dane or {}).get("text") or "")
        skrot = tekst.lower().replace(" ", "") if nazwa == "key" else ""
        if nazwa == "type" or skrot == "cmd+v":
            self._przed_pisaniem(w_polu=False)
            self.pulpit.na_koncu = NA_KONIEC.fullmatch(self.kursor) is not None
        if self.s.miejsce is not None and nazwa in ("key", "type"):
            self._w_miejscu()
        elif nazwa in PROGRAMY | {"key", "type", "scroll"} or nazwa.endswith("click"):
            self._odczytaj()
        if self.lagodnie and nazwa in ("key", "type"):
            self._lagodny_klawisz(skrot, tekst if nazwa == "type" else "")
        self._rozlicz()
        self._zapamietaj()

    def po(self, nazwa: str, wynik, dane: dict | None = None):
        if nazwa not in ZMIENIAJA:
            return
        tekst = str((dane or {}).get("text") or "")
        skrot = tekst.lower().replace(" ", "") if nazwa == "key" else ""
        self.w_ciemno = self.w_ciemno or nazwa.endswith("click")
        pole = self.pulpit.raport.get("przed") or self.pulpit.raport.get("po") or {}
        self.s.zrobione("" if nazwa != "type" else "szukanie" if "\n" in tekst else rodzaj_pola(pole.get("rola") or "", "", pole.get("nazwa") or ""),
                        (pole.get("rola"), pole.get("nazwa") or "", norm(tekst)) if nazwa == "type" and self._w_szukaniu() else self.s.szukalo if nazwa == "key" else None)   # Return tylko dokańcza szukanie
        self.skrot = skrot if skrot and not CICHE.fullmatch(skrot) else ""
        if nazwa in PROGRAMY or nazwa.endswith("click"):
            self.wybor = None
        kursor, self.kursor = self.kursor, "+".join(rece.nazwy_klawiszy(skrot)) if (dane or {}).get("repeat", 1) == 1 else ""
        zaznaczone, na_koniec = kursor == "cmd+a", NA_KONIEC.fullmatch(kursor) is not None
        wpisane = nazwa == "type" and not tekst.endswith("\n") and not self.w_ciemno and self._w_polu(caly=zaznaczone, na_koncu=na_koniec)
        if wpisane and (zaznaczone or na_koniec) and self.dlugi and self.dlugi[-1].numer == self.numer:
            self.dlugi.pop()   # w polu jest sam ten tekst albo pole się nim kończy, więc skrót też zadziałał
        wlasny = nazwa in PROGRAMY and str(wynik).startswith(("Otworzyłam", "Zamknęłam")) or nazwa == "uloz_okna" or nazwa == "scroll" and not self.lagodnie or wpisane   # bez modelu trzeba zobaczyć, że się przesunęło
        if not wlasny:
            self._dlug(powazna=nazwa == "type" and "\n" in tekst and not self._w_szukaniu() or "return" in rece.nazwy_klawiszy(skrot))
        self._dowod(wlasny and nazwa != "scroll")
        if nazwa == "key":
            self.ostatnia = Ostatnia(self.s.przed, "ten skrót trzeba obejrzeć" if OBEJRZEC.fullmatch(skrot) else "nie widać, ile razy skrót zadziałał" if (dane or {}).get("repeat", 1) > 1 else "",
                                     self.dlugi[-1], konczy=skrot == "cmd+q")
        elif nazwa == "scroll":
            self.ostatnia = Ostatnia(self.s.przed, przewija=True)
        elif nazwa == "type":   # gdy tekst widać, a mimo to nie ma dowodu, powodem jest wcześniejszy krok i tak ma to nazwać watpliwosc()
            self.ostatnia = Ostatnia(self.s.przed, "" if wpisane else "nie widać w polu całego tekstu", wpisane=tekst if wpisane and not self._w_szukaniu() else "")

    def _w_szukaniu(self) -> bool:
        """Czy tekst poszedł do pola szukania albo adresu."""
        p = self.pulpit.raport.get("przed") or self.pulpit.raport.get("po") or {}
        return p.get("rola") == "AXSearchField" or szukanie(p.get("nazwa") or "")

    def _przed_pisaniem(self, w_polu: bool = True):
        """Tekst idzie tam, gdzie jest kursor, więc najpierw ma być widać, że poprzedni krok już zadziałał."""
        try:
            if self.wybor is not None:
                self._otwarte()
            elif self.skrot and self.s.przed is not None:
                self._po_skrocie()
        except nazwy.Zatrzymane:
            raise Przerwano from None

    def _otwarte(self):
        """Po kliknięciu w pozycję listy (rozmowę, notatkę, plik) piszemy dopiero, gdy ta pozycja się otworzyła. Podświetlenie wiersza
        niczego nie mówi: program zmienia je od razu, a rozmowę dopiero po chwili, i tekst trafiłby do poprzedniej."""
        (nazwa, pelna, przed, nalezy), self.wybor = self.wybor, None
        koniec, poprzedni, od = time.time() + OTWARCIE_S, None, 0.0
        while True:
            w = self.s.odczytaj()
            if poprzedni is None or nazwy.zmienione(poprzedni, w):
                poprzedni, od = w, time.time()
            tytuly = [x for e in w.elementy if e.widoczny and not nalezy(e) and e.rola not in nazwy.POLA for x in (e.nazwa, *e.inne) if x]
            if any(norm(x) == norm(nazwa) for x in tytuly):
                return
            if norm(pelna) == norm(nazwa) and nazwy.zmienione(przed, w, nalezy, fokus=False) and time.time() - od > .15:
                return
            if time.time() > koniec:
                raise ToolError(f"Kliknęłam {cytat(pelna, 80)}, ale nie widać, żeby otworzyło się „{nazwa}”, więc nic nie wpisałam. Sprawdź na zrzucie, co jest otwarte.")
            self.s._pauza(.05)

    def _po_skrocie(self):
        """Po cmd+n, cmd+l albo pozycji menu tekst ma trafić w to, co się dopiero otwiera."""
        koniec = time.time() + (W_DRODZE_S if self.scisle else SKUTEK_S)
        while True:
            w = self.s.odczytaj()
            if self.s.zmienilo(w) or self.scisle and self._kursor_w_szukaniu():
                return
            if time.time() > koniec:
                if self.scisle:
                    raise ToolError(f"Po „{self.skrot}” nic się na ekranie nie zmieniło, więc nic nie wpisałam.")
                return
            self.s._pauza(.03)

    def _kursor_w_szukaniu(self) -> bool:
        f = dostepnosc.fokus() or {}
        return f.get("rola") == "AXSearchField" or f.get("rola") in nazwy.POLA and szukanie(f.get("nazwa") or "")

    def _menu(self, pasuje=lambda nazwa: True, **limit) -> list:
        """Zamknięte menu programu z przodu. Czyta się do 3 s, więc „stop” przerywa przed każdym następnym z paska."""
        def tylko(nazwa: str) -> bool:
            if self.z.stop.is_set():
                raise Przerwano
            return pasuje(nazwa)
        return self.d.menu(tylko=tylko, **limit)

    def _w_menu(self, szukane: tuple) -> str:
        """Czego nie ma na ekranie, bywa w zamkniętym menu. To tylko podpowiedź, a model czeka, więc patrzymy krótko."""
        oceny = [(max(stopien(p.sciezka[-1], n, "przycisk") for n in szukane), p) for p in self._menu(limit_s=W_MENU_S)]
        naj, p = max(oceny, key=lambda k: k[0], default=(0, None))
        return f" Jest za to w menu: menu {' > '.join(p.sciezka)}" if naj >= PEWNA else ""

    def _szukaj(self, nazwa: str, przy: str, role=None, albo=()) -> tuple:
        """Element i ta z podanych nazw, którą naprawdę nosi: od tej chwili liczy się już tylko ona."""
        return self._z_wierszem(self.s.szukaj(nazwa, przy, role, albo)), self.s.trafiona

    # ---- wspólne ----
    def _zgoda(self, typ: str, cel: str, punkt=None, skrot: str = "", grozi: str = "", tekst: str = "", przy: str = "", rola: str = "", szukane: str = "", z_klawiszem: str = ""):
        kontekst = SimpleNamespace(member=typ, input=SimpleNamespace(), cel=cel, punkt=punkt, skrot=skrot, ryzyko=grozi, tekst=tekst, przy=przy, rola=rola, oznaczony=self.oznaczony, szukane=szukane, z_klawiszem=z_klawiszem)
        if not self.sowa.zgoda_dla_sdk(self.z, self.pulpit, kontekst):
            if self.z.stop.is_set():
                raise Przerwano
            raise ToolError("Użytkownik nie pozwolił na tę akcję. Nie obchodź tego inną drogą.")

    def _okolica(self, e, grozi: str) -> set[str]:
        """Napisy z okienka albo wiersza, w którym stoi, a gdy czegoś nie da się cofnąć, także z karty w zwykłym oknie: z nich widać, czego dotyczy
        „Usuń”. Bez zegarów, bo te zmieniają się same."""
        if not e.w_wierszu and e.warstwa < 2:
            return {ZEGAR.sub("", n) for n in nazwy.wokol(e, self.s.widok.elementy)} if grozi == "nieodwracalne" else set()
        obok = [x for x in self.s.widok.elementy if x is not e and x.widoczny and (x.w_wierszu == e.w_wierszu if e.w_wierszu else x.warstwa == e.warstwa)]
        return {ZEGAR.sub("", norm(str(x))) for x in obok}

    def _za_zgoda(self, typ: str, e, nazwa: str, przy: str = "", role=None, **o_co):
        """Zgoda na ten element. Pytanie mogło wisieć pół minuty, więc potem szukamy go jeszcze raz: zgoda na „Kup bilet” nie jest zgodą
        na to, co w tym czasie stanęło na jego miejscu, a zgoda na „Usuń” z jednego okienka zgodą na „Usuń” z innego."""
        grozi = self._grozi(e)
        self._bez_namyslu(nazwy.tytul(e), nazwy.tytul(e.rodzic), grozi=grozi)
        od, okolica = time.time(), self._okolica(e, "nieodwracalne" if self.oznaczony else grozi)
        czego = przy or (nazwy.przy_czym(e, self.s.widok.elementy) if grozi == "nieodwracalne" and self.s.widok is not None else "")
        self._zgoda(typ, o_co.pop("cel", str(e)), e.srodek if e.ramka and e.widoczny else None, grozi=grozi, przy=czego, rola=e.rola, **o_co)
        if time.time() - od < .5:
            return e
        bylo = dataclasses.replace(e)   # program bywa, że oddaje drugi raz ten sam obiekt
        nowy = self._z_wierszem(self.s.szukaj(nazwa, przy, role))
        if norm(str(nowy)) != norm(str(e)):
            raise ToolError(f"Zanim przyszła zgoda, ekran się zmienił: zamiast {cytat(str(e), 80)} jest {cytat(str(nowy), 80)}. Nic nie zrobiłam.")
        if any(getattr(nowy, k) != getattr(e, k) for k in ("rola", "widoczny", "aplikacja")) or (nowy.warstwa >= 2) != (e.warstwa >= 2) or (
                not okolica <= self._okolica(nowy, "nieodwracalne" if self.oznaczony else grozi) or not self._po_pytaniu(bylo, nowy)):   # najechanie kursorem mogło tylko dołożyć przyciski
            raise ToolError(f"Zanim przyszła zgoda, ekran się zmienił: {cytat(str(e), 80)} dotyczy już czegoś innego. Nic nie zrobiłam.")
        return nowy

    def _czekaj(self, warunek, limit_s: float) -> bool:
        koniec = time.time() + limit_s
        while not warunek():
            if time.time() > koniec:
                return False
            if self.z.stop.wait(.03):
                raise Przerwano
        return True

    @staticmethod
    def _grozi(e) -> str:
        """Czerwony przycisk zamykania poznajemy po tym, czym jest, a nie po napisie: ten bywa w innym języku albo go nie ma."""
        return ryzyko(str(e)) or ryzyko(str(e.rodzic or "")) or ("zamyka" if "AXCloseButton" in (e.podrola, getattr(e.rodzic, "podrola", "")) else "")

    def _obok(self, e) -> tuple[set[str], set[str]]:
        """Po czym poznać wiersz listy, w którym stoi ten element: jego napisy, także spoza widoku, i osobno przyciski, bo „Edytuj” ma każdy wiersz.
        Bez zegarów, bo te zmieniają się same. Pusto, gdy program nie mówi, co tu stoi."""
        wiersz = self.d.wiersz(e)
        wynik = set(), set()
        for x in (self.d.wiersz(e) if wiersz is None else wiersz) or ():   # nie odpowiedział do końca: jeszcze jedna próba
            wynik[bool({x.rola, getattr(x.rodzic, "rola", "")} & nazwy.CZYNNOSCI)].add(ZEGAR.sub("", norm(str(x))).strip())
        return tuple(w - {"", norm(str(e))} for w in wynik)

    def _z_wierszem(self, e):
        """Element razem z tym, po czym poznać go drugi raz. „Usuń” i „Ilość” stoją w każdym wierszu listy, więc sama nazwa nie wystarcza; „Anna Kowalska” mówi wszystko."""
        e.obok = self._obok(e) if e.w_wierszu and (e.rola in PRZYCISKI or self._powazny(e)) else None
        return e

    def _powazny(self, e) -> bool:
        return bool(self.oznaczony or self._grozi(e)) or POWAZNE.search(norm(str(e))) is not None

    def _ten_wiersz(self, e, jest: tuple[set[str], set[str]]) -> bool:
        """Czy to dalej ten sam wiersz co przy wyborze. Przy tym, co kasuje, wysyła albo kosztuje, napisy mają się zgadzać co do słowa, a gdy żadnych
        nie ma, nie robimy tego na słowo. Gdzie indziej mogło coś dojść."""
        (napisy, przyciski), (teraz, inne) = e.obok, jest
        return przyciski <= inne and (bool(napisy) and napisy == teraz if self._powazny(e) else napisy <= teraz)   # po najechaniu przycisków może tylko przybyć

    def _po_pytaniu(self, e, nowy) -> bool:
        """Czy zgoda dotyczy tego, co stoi tu teraz. Wiersza bez żadnego napisu nie da się poznać, ale gdy widać go w tym samym miejscu, „tak” padło na to, co widać."""
        jest = nowy.obok or (set(), set())
        return e.obok is None or self._ten_wiersz(e, jest) or e.widoczny and not e.obok[0] and jest == e.obok and (nowy.el, nowy.ramka) == (e.el, e.ramka)

    def _dalej_on(self, e):
        """Lista się przesunęła, a długa podstawia wtedy w stare wiersze nowe rzeczy: ruszamy tylko to, co stoi w tym samym wierszu co przedtem."""
        if not self.d.ten_sam(e) or e.obok is not None and not self._ten_wiersz(e, self._obok(e)):
            raise ToolError(f"Ekran się przesunął i {cytat(str(e), 80)} dotyczy już czegoś innego, więc tego nie ruszam.")

    def _w_widoku(self, e) -> bool:
        """Po przewinięciu: element stoi i nic go nie zasłania."""
        poprzednio = [None]

        def stoi():
            r, stara = self.d.ramka(e), poprzednio.pop()
            poprzednio.append(r)
            if r is None or r != stara:
                return False
            e.ramka = r
            return self.d.trafiony(e, *e.srodek)
        if not self._czekaj(stoi, .6):
            return False
        self._dalej_on(e)
        return True

    def _mysza(self, typ: str, e, opis: str | None, text: str | None):
        x, y = e.srodek
        self.pulpit._wykonaj(typ, lambda: rece.klik(x, y, flagi=rece.flagi_z(text), **KLIK[typ][1]), opis, (x, y))

    def _odslon(self, e):
        """To, co widać, klikamy tylko wtedy, gdy nic na tym nie leży. Okienko mogło właśnie nadjechać albo odjeżdżać, więc chwilę czekamy."""
        self.pulpit.ustap(e.srodek)   # przed sprawdzeniem, a nie między nim a klikiem

        def odsloniety():
            r = self.d.ramka(e)
            if r and r != e.ramka:   # przesunął się, zanim użytkownik odłożył mysz: nic go nie zasłania, tylko jest gdzie indziej
                self._dalej_on(e)
                e.ramka = r
            return self.d.trafiony(e, *e.srodek)
        if not self._czekaj(odsloniety, .6):
            co = self.d.zaslania(e)
            raise ToolError(f"{cytat(str(e))} jest pod czymś innym{f' (na wierzchu: {cytat(co, 60)})' if co else ''}, więc nie klikam. Najpierw zamknij to, co zasłania.")

    def _nacisnij(self, typ: str, e, opis: str | None, text: str | None = None):
        """Klik w to, co widać. Do tego, co poza widokiem, strona przewija sama, a zwykły przycisk da się nacisnąć bez pokazywania go."""
        if e.warstwa < 1:
            self.d.na_wierzch(e)   # pierwszy klik w okno z tyłu tylko by je wyciągnął
            e.widoczny = self._w_widoku(e)
        if e.widoczny and e.ramka is not None:
            self._odslon(e)
            return self._mysza(typ, e, opis, text)
        if self.d.pokaz(e) and self._w_widoku(e):
            return self._mysza(typ, e, opis, text)
        if typ == "left_click" and not text and not e.pod_okienkiem:
            przyjete = []

            def naciska():
                self._dalej_on(e)   # przewijanie mogło już ruszyć listę, choć przycisku dalej nie widać
                przyjete.append(self.d.nacisnij(e))
            self.pulpit._wykonaj(typ, naciska, opis)
            if przyjete != [False]:
                return None
            opis = None   # już pokazane
        if self.d.przewin(e) and self._w_widoku(e):
            return self._mysza(typ, e, opis, text)
        raise Zawiodlo(f"{cytat(str(e))} jest poza widokiem i nie daje się nacisnąć. " + ("Na wierzchu jest okienko: najpierw je zamknij." if e.pod_okienkiem else "Przewiń do niego i spróbuj jeszcze raz."))

    def _w_polu(self, caly: bool, na_koncu: bool = False) -> bool:
        """Czy w polu z fokusem naprawdę jest to, co miało być. caly: i nic poza tym; na_koncu: i tym się pole kończy.
        Ten sam napis mógł tam stać już wcześniej („20” w „Cena 20”), więc ma go być więcej niż przed pisaniem."""
        raport = self.pulpit.raport
        bylo, jest = (fragment.litery((raport.get(k) or {}).get("wartosc") or "") for k in ("przed", "po"))
        ma = fragment.litery(raport.get("tekst", ""))
        return bool(ma) and (jest == ma if caly else jest.count(ma) > bylo.count(ma) and (not na_koncu or jest.endswith(ma)))

    # ---- akcje ----
    def klik_nazwa(self, typ: str, nazwa: str, przy: str = "", text: str | None = None, albo=()) -> str:
        e, nazwa = self._szukaj(nazwa, przy, albo=albo)
        self._rozlicz()
        e = self._za_zgoda(typ, e, nazwa, przy, z_klawiszem=text or "")
        self._zapamietaj()
        przed = self.s.przed
        lista = nazwy.lista_z(e, przed) if przed is not None and typ != "right_click" else None
        self._nacisnij(typ, e, t(KLIK[typ][0], co=urwij(str(e))), text)  # t: KLIK
        swoje = {id(x) for x in (przed.elementy if przed is not None else ()) if x is e or x.rodzic is e} | {id(e)}
        miejsce = e.ramka
        pole = e if e.rola in nazwy.POLA and typ == "left_click" else None   # klik w pole niczego nie wysyła, choćby nazywało się „Dodaj komentarz”
        self._dlug(pole is None and POWAZNE.search(norm(str(e))) is not None, None if e.rola in nazwy.STANOWE else lista or (lambda x: id(x) in swoje or x.nazwa == e.nazwa and x.rola == e.rola and x.ramka == miejsce),
                   fokus=e.rola in nazwy.POLA, pole=pole)
        self.w_ciemno = self.w_ciemno and pole is None
        self.ostatnia = Ostatnia(przed, "to poważny krok" if self.dlugi[-1].powazna else "", self.dlugi[-1], e if e.rola in nazwy.POLA else None,
                                 "AXLink" in (e.rola, getattr(e.rodzic, "rola", "")))
        self.wybor, self.skrot, self.trafiony = (nazwa, str(e), przed, lista) if lista and not text else None, "", e
        return f"Kliknięte: {cytat(str(e), 80)}."

    def wpisz(self, nazwa: str, tekst: str, przy: str = "", albo=()) -> str:
        self._przed_pisaniem()
        e, nazwa = self._szukaj(nazwa, przy, nazwy.POLA, albo)
        self._rozlicz()
        if e.podrola == "AXSecureTextField":
            raise ToolError("To pole na hasło, a haseł nie wpisujesz. Poproś o to użytkownika.")
        szuka = pole_szukania(e)
        if self.lagodnie and "\n" in tekst and not szuka:
            raise ToolError(f"Enter w polu „{nazwa}” mógłby coś wysłać, więc nic nie wpisałam.")
        e = self._za_zgoda("type", e, nazwa, przy, nazwy.POLA, cel=nazwa, tekst="" if szuka else tekst, szukane=tekst if szuka else "")
        self._zapamietaj()
        jeden, klikniete = e.rola in JEDNOWIERSZOWE, e.widoczny and e.ramka is not None
        if klikniete:
            self._odslon(e)
            self._mysza("left_click", e, None, None)
        elif not self.d.ustaw_fokus(e):
            self._nacisnij("left_click", e, None)
        self._kursor_w(e, nazwa, klikniete)
        if e.obok is not None:
            self._dalej_on(e)   # kursor bez myszy przewija listę sam
        self.pulpit._wykonaj("key", lambda: rece.klawisze(["cmd+a" if jeden else "cmd+down"]))
        wynik = self.pulpit.type(None, SimpleNamespace(text=tekst, w_polu=True, na_koncu=not jeden))
        self.trafiony, self.skrot = e, ""
        wlasny = not tekst.endswith("\n") and self._w_polu(caly=jeden, na_koncu=not jeden)
        if not wlasny:
            self._dlug("\n" in tekst and not szuka)
        self._dowod(wlasny)
        self.ostatnia = Ostatnia(self.s.przed, "" if wlasny else "nie widać w polu całego tekstu", wpisane=tekst if wlasny and not szuka else "")
        return wynik or "Wpisane."

    def zmien(self, stare: str, nowe: str) -> str:
        """Podmienia fragment w polu z kursorem. Model pisze tylko to, co się zmienia: całość od nowa kosztowała przy każdym dopowiedzeniu kilka sekund."""
        self._przed_pisaniem()
        self._odczytaj()
        self._rozlicz()
        self._czekaj(lambda: self.d.z_kursorem() is not None, .4)
        e = self.d.z_kursorem()
        if e is None:
            raise ToolError("Kursor nie stoi teraz w polu tekstowym. Najpierw kliknij pole, w którym jest ten tekst.")
        if e.podrola == "AXSecureTextField":
            raise ToolError("To pole na hasło, a haseł nie wpisujesz. Poproś o to użytkownika.")
        if self.sowa.w_konsoli(SimpleNamespace(rola=e.rola, cel=str(e))):   # podmiana z końcem linii wykonałaby polecenie bez pytania
            raise ToolError("W terminalu nie podmieniam fragmentów. Skasuj linię skrótem ctrl+u i wpisz polecenie od nowa.")
        tresc = e.wartosc
        if not isinstance(tresc, str):
            raise ToolError("Ten program nie mówi, co jest w polu, więc nie znajdę w nim fragmentu. Napisz całość od nowa: skrót cmd+a, a potem pisz.")
        miejsca = fragment.znajdz(tresc, stare)
        if len(miejsca) != 1:
            raise ToolError(f"{cytat(stare, 120)} stoi w tym polu {len(miejsca)} razy. Podaj dłuższy fragment, taki, który jest tam raz." if miejsca else
                            f"W polu z kursorem nie ma {cytat(stare, 120)}. Jest w nim: {cytat(tresc, 600)}" if tresc.strip() else "Pole z kursorem jest puste, więc nie ma w nim czego zmieniać.")
        od, do = miejsca[0] if nowe else fragment.z_odstepem(tresc, *miejsca[0])
        ma = tresc[:od] + nowe + tresc[do:]
        if ma == tresc:
            self._dowod(True)
            return "W polu już tak jest, więc nic nie zmieniałam."
        self._zgoda("type", str(e), rola=e.rola)
        self._zapamietaj()

        def wyszlo() -> bool:   # sam nowy akapit to dla _to_samo ten sam tekst, a schowek nie może wrócić, zanim program go przeczyta
            jest = self.d.wartosc(e)
            return jest != tresc and _to_samo(jest, ma)

        def podmien():
            if self._zaznacz(e, tresc, od, do):
                if not nowe:
                    rece.klawisze(["delete"])
                elif "\n" in nowe:
                    rece.wklej(nowe, WPISANE_S, wyszlo)
                else:   # edytor na stronie bierze z klawisza tylko pierwszy znak
                    rece.pisz(nowe, po_znaku=self.d.w_stronie(e), pauza_s=rece.PAUZA_WWW_S, pilnuj=self.pulpit.pilnuj_klawiatury)
            elif len(tresc) > CALOSC or "\N{OBJECT REPLACEMENT CHARACTER}" in tresc:   # obrazek w notatce przepadłby razem z resztą
                raise ToolError("Ten program nie pozwala zaznaczyć samego fragmentu, a całości nie podmieniam, bo to dokument. Zaznacz ten kawałek myszą i dopiero pisz.")
            else:
                rece.klawisze(["cmd+a"])
                if self.d.zaznaczone(e) is not None and not self._czekaj(lambda: _to_samo(self.d.zaznaczone(e), tresc), ZAZNACZONE_S):
                    raise ToolError("Nie dało się zaznaczyć tekstu w tym polu, więc nic nie zmieniłam. Kliknij pole i spróbuj: skrót cmd+a, a potem pisz.")
                rece.wklej(ma, WPISANE_S, wyszlo)
        wynik = self.pulpit._wykonaj("type", podmien, t("Zmieniam na „{co}”", co=urwij(nowe)) if nowe else t("Usuwam „{co}”", co=urwij(stare)))
        if wynik is not None:   # na sucho
            return wynik
        self.trafiony, self.skrot, self.kursor = e, "", ""
        if not self._czekaj(wyszlo, WPISANE_S):
            raise Zawiodlo(f"Po zmianie pole wygląda inaczej, niż miało. Jest w nim: {cytat(self.d.wartosc(e) or '', 600)}")
        self._dowod(True)
        self.z.w_polu(nowe, tresc, ma)
        self.ostatnia = Ostatnia(self.s.przed, wpisane=nowe)
        return f"Zmienione. W polu jest teraz: {cytat(ma, 300)}"

    def _zaznacz(self, e, tresc: str, od: int, do: int) -> bool:
        """Zaznacza ten kawałek i sprawdza, że to naprawdę on: strony liczą znaki po swojemu, bywa, że bez końców wierszy."""
        ile, przed = fragment.utf16(tresc[od:do]), tresc[:od]
        for poczatek in dict.fromkeys((fragment.utf16(przed), fragment.utf16(przed.replace("\n", "")))):
            if self.d.zaznacz(e, poczatek, ile) and self._czekaj(lambda: _to_samo(self.d.zaznaczone(e), tresc[od:do]), ZAZNACZONE_S):
                return True
        return False

    def _kursor_w(self, e, nazwa: str, klikniete: bool):
        """Kursor naprawdę jest w tym polu. Bez tego cmd+a i tekst poszłyby do dokumentu, który miał go przed chwilą."""
        if self._czekaj(lambda: self.d.ma_fokus(e), .4):
            return
        if klikniete and self.d.ma_fokus(e) is None:
            return   # program nie mówi, gdzie jest kursor; został zwykły klik, jak dotąd
        self.d.ustaw_fokus(e)
        if not self._czekaj(lambda: self.d.ma_fokus(e), .4):
            raise Zawiodlo(f"Pole „{nazwa}” nie przyjęło kursora, więc nic nie wpisałam.")

    def _stan(self, e) -> bool | None:
        v = self.d.wartosc(e)
        return None if v is None or v == "" else str(v).strip().lower() in ("1", "1.0", "true", "on")

    def przelacz(self, nazwa: str, ma: bool, przy: str = "", albo=()) -> str:
        e, nazwa = self._szukaj(nazwa, przy, nazwy.PRZELACZNIKI, albo)
        self._rozlicz()
        self.trafiony, self.skrot = e, ""
        slowo, zly = ("włączone", "wyłączone") if ma else ("wyłączone", "włączone")
        if self._stan(e) is None:
            raise ToolError(f"„{nazwa}” nie mówi, czy jest włączone. Kliknij to zwykłym klik i sprawdź na zrzucie.")
        if self._stan(e) == ma:
            self._zapamietaj()
            self._dowod(True)
            return f"„{nazwa}” już jest {slowo}, nic nie zmieniam."
        e = self._za_zgoda("left_click", e, nazwa, przy, nazwy.PRZELACZNIKI)
        self._zapamietaj()
        self._nacisnij("left_click", e, t("Włączam „{co}”", co=urwij(nazwa)) if ma else t("Wyłączam „{co}”", co=urwij(nazwa)))
        if self.sowa.arg.na_sucho:
            return "[na sucho: nic się nie stało]"
        # przełącznik zmienia się sam albo program podstawia w jego miejsce nowy
        if not self._czekaj(lambda: self._stan(e) == ma, 1.2) and self._stan(self.s.szukaj(nazwa, przy, nazwy.PRZELACZNIKI)) != ma:
            raise Zawiodlo(f"„{nazwa}” dalej jest {zly}.")
        self._dowod(True)
        return f"„{nazwa}” jest teraz {slowo}."

    def menu(self, sciezka: list[str], albo=()) -> str:
        if self.s.miejsce is not None:
            self._w_miejscu()
        p, koniec = self._pozycja(sciezka, *albo), time.time() + 1.3
        while not p.aktywny and time.time() < koniec:   # macOS odświeża stan zamkniętego menu dopiero po ok. sekundzie od zmiany
            self._czekaj(lambda: False, .2)
            p = self._pozycja(sciezka, *albo)
        if not p.aktywny:
            raise ToolError(f"„{' > '.join(p.sciezka)}” jest teraz nieaktywne.")
        self._bez_namyslu(*p.sciezka[1:], menu=p.sciezka[0])
        self._zgoda("menu", p.sciezka[-1], skrot=p.skrot, grozi=ryzyko(p.sciezka[-1], menu=p.sciezka[0]))
        self._odczytaj()
        self._rozlicz()
        self._zapamietaj()
        przyjete = []
        self.pulpit._wykonaj("menu", lambda: przyjete.append(self.d.nacisnij(p)), t("Wybieram „{co}”", co=urwij(p.sciezka[-1])))
        if przyjete == [False]:
            raise Zawiodlo(f"„{' > '.join(p.sciezka)}” nie dało się wybrać.")
        self._dlug(POWAZNE.search(norm(p.sciezka[-1])) is not None)
        konczy = p.skrot == "cmd+q"
        self.ostatnia = Ostatnia(self.s.przed, "to poważny krok" if self.dlugi[-1].powazna and not konczy else "", self.dlugi[-1], konczy=konczy)
        self.wybor, self.skrot, self.trafiony = None, p.sciezka[-1], p
        return f"Wybrane: {' > '.join(p.sciezka)}."

    def _pozycja(self, *sciezki: list[str]):
        """Pozycja zamkniętego menu pod pierwszą z tych ścieżek, która tu jest. Menu czytamy raz dla wszystkich: duże potrafi to robić 3 s."""
        def z_tego(menu: str, sciezka: list[str]) -> bool:
            return stopien(menu, sciezka[0], "przycisk") >= (DOKLADNA if self.scisle else PEWNA)
        koniec = time.time() + WSTAJE_S
        while True:
            pasek, brak = [], []
            pozycje = self._menu(lambda n: pasek.append(n) or any(z_tego(n, s) for s in sciezki))
            if self.z.stop.is_set():
                raise Przerwano
            for s in sciezki:
                try:
                    return self._pod_sciezka(s, [p for p in pozycje if z_tego(p.sciezka[0], s)], pasek)
                except BrakPozycji as b:
                    brak.append(b)
            # Program, który dopiero się otwiera, najpierw nie ma paska, a potem nie odpowiada na pytania o pozycje: plan stawał na „Nie ma menu
            # „TextEdit”. Są: „Apple”, „TextEdit”” (25.12.2026). Znany program bez takiego menu to co innego: na niego nie czekamy.
            puste = not pozycje and any(z_tego(n, s) for n in pasek for s in sciezki)
            if time.time() > koniec or not (puste or getattr(pozycje, "urwane", False) or self.wtedy is not None and self.wtedy.aplikacja != self.d.program()):
                break
            self._czekaj(lambda: False, .15)
        brak = brak[1:] or brak   # pierwsza z kilku to cała linia razem z „albo”
        raise ToolError(" ".join(dict.fromkeys(filter(None, [*(b.czego for b in brak), *(b.jest for b in brak)]))))

    def _pod_sciezka(self, sciezka: list[str], pozycje: list, pasek: list[str]):
        """Jedyna pozycja, która pasuje do tej ścieżki."""
        if not pozycje and any(stopien(n, sciezka[0], "przycisk") >= PEWNA for n in pasek):
            raise BrakPozycji(f"Menu „{sciezka[0]}” jest na razie puste: program dopiero się otwiera albo jest zajęty.", "")
        if not pozycje:
            raise BrakPozycji(f"Nie ma menu „{sciezka[0]}”.", f"Są: {', '.join(f'„{n}”' for n in dict.fromkeys(pasek)) or 'żadne'}.")

        def pasuje(p) -> float:
            """Ostatni człon musi się zgadzać, środkowe mają być po drodze: model bywa krótszy o jedno podmenu."""
            srodek = iter(p.sciezka[1:-1])
            return stopien(p.sciezka[-1], sciezka[-1], "przycisk") if all(any(stopien(c, s, "przycisk") >= PEWNA for c in srodek) for s in sciezka[1:-1]) else 0
        oceny = [(o, p) for p in pozycje if (o := pasuje(p)) >= (DOKLADNA if self.scisle else PEWNA)]
        if oceny and max(o for o, _ in oceny) < DOKLADNA:
            oceny = [(1, p) for _, p in oceny]   # same dłuższe nazwy: tylko jeśli jest jedna
        naj = [p for o, p in oceny if o == max(o for o, _ in oceny)]
        if len(naj) != 1:
            lista = ", ".join(f"„{' > '.join(p.sciezka[1:])}”" for p in (naj or pozycje)[:60])[:900]
            if not naj:
                raise BrakPozycji(f"Nie ma „{sciezka[-1]}” w menu „{pozycje[0].sciezka[0]}”.", f"Jest tam: {lista}.")
            raise ToolError(f"„{sciezka[-1]}” jest w tym menu {len(naj)} razy: {lista}. Podaj całą ścieżkę.")
        return naj[0]

    def sprawdz(self, nazwa: str, przy: str = "", albo=()) -> str:
        # Tekst wpisany przed chwilą stoi w polu i to już sprawdzone, a treści pól szukanie niżej nie liczy. W polu szukania i po Enterze pytanie jest o coś innego.
        wpisane = f" {norm(self.ostatnia.wpisane)} " if self.ostatnia and not przy else ""
        if n := next((n for n in (nazwa, *albo) if norm(n) and f" {norm(n)} " in wpisane), ""):
            self.s.trafiona = n
            return f"Jest „{n}”."
        try:
            jest, nazwa = self.s.sprawdz(nazwa, przy, albo), self.s.trafiona
        except nazwy.NicNieWidac:
            if not self.na_koncu():
                raise
            self.niepewne = self.slepo = True   # wszystko już zrobione, a program milczy: to nie pudło, tylko pytanie, na które odpowie zrzut
            self._dowod(False)
            return f"Program nie pokazuje teraz żadnych nazw, więc nie wiadomo, czy „{nazwa}” jest na ekranie."
        self._rozlicz()
        self.niepewne = not jest
        if jest:
            self.dlugi, self.wybor = [d for d in self.dlugi if d.powazna and d.numer != self.numer], None   # wcześniejsze wysłanie czy usunięcie sprawdza się osobno
            self._dowod(True)
            return f"Jest „{nazwa}”."
        self._dowod(False)
        return f"„{nazwa}” jest na ekranie, ale nie wiadomo, czy nie było tam już przed ostatnią akcją, więc niczego nie dowodzi."
