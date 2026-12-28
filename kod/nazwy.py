"""Praca po nazwach: który element na ekranie nosi podaną nazwę, czekanie, aż się pojawi, i dowód, że zadanie się udało.

Model podaje nazwę, program szuka jej dopiero w chwili wykonania. Dlatego model może z góry wypisać całą drogę, także przez menu
i okienka, których jeszcze nie widać, i nie musi po każdym kroku oglądać zrzutu (22.12.2026, sztuczny Mac: 1,6 tury zamiast 3,4).
Zasada: element albo jest jeden i pasuje, albo Sowa staje. Nazwisk, numerów i plików nie zgaduje.

Trzy stopnie dopasowania: dokładna nazwa (także z dopiskiem po przecinku albo w nawiasie), dłuższa („Zapisz” i „Zapisz zmiany”)
i podobna (inna końcówka). Dłuższa liczy się tylko wtedy, gdy w całym oknie nie ma dokładnej ani drugiej takiej, a w znanej drodze wcale.
"""

import difflib
import re
import time
import unicodedata
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache

import jezyk
from drzewo import NAZWANE, POLA, PRZELACZNIKI, PRZYCISKI, STANOWE, TEKST, Element, Widok

DOKLADNA, PEWNA, PODOBNA = .95, .85, .75   # od pierwszej oceny nazwa jest ta sama, od drugiej ta sama z czymś jeszcze; podobna dostaje najwyżej trzecią
# Element, którego nazwa mówi, co się stanie. Tu każde słowo więcej zmienia sens; w wierszu listy to zwykle tylko treść obok.
CZYNNOSCI = {"AXButton", "AXMenuItem", "AXMenuButton", "AXPopUpButton", "AXCheckBox", "AXSwitch", "AXToggle", "AXRadioButton", "AXMenuBarItem", "AXDisclosureTriangle"}
# Listy poniżej czytają ekran, a ten bywa w każdym z trzech języków, bez względu na to, w jakim mówi użytkownik.
WYPELNIA = {"przycisk", "button", "ikona", "icon", "link", "menu", "karta", "tab", "zakladka", "pole", "field", "boton", "icono", "enlace", "vinculo", "pestana", "campo"}
_LACZY_ES = jezyk.wg(pl=set(), en=set(), es={"o", "u", "e"})   # po polsku „o” to początek dopisku („Informacje o programie”), a nie „albo”
LACZY = {"i", "oraz", "and", "lub", "albo", "or", "und", "+", "y"} | _LACZY_ES
# Słowa, które dołożone do krótkiej nazwy robią z niej co innego: „Zmiany” i „Odrzuć zmiany”, „Zapisz” i „Zapisz jako”, „Odpowiedz” i „Odpowiedz wszystkim”.
ZMIENIA = re.compile(
    r"nie|nigdy|bez|nic|no|not|non|don|dont|never|without|nicht|kein\w*|"
    r"anuluj|cancel|cofnij|undo|revert|przywroc|restore|odrzuc|reject|decline|discard|porzuc|wlacz|enable|wylacz|disable|off|ukryj|hide|"
    r"odinstaluj|uninstall|usun|usunac|usuwaj|usuwam|skasuj|kasuj|delete|remove|erase|wymaz|wyczysc|clear|oproznij|empty|"
    r"zablokuj|odblokuj|blokuj|block|unblock|wycisz|mute|unmute|odwolaj|wypisz|unsubscribe|opusc|leave|rozlacz|disconnect|zakoncz|end|stop|"
    r"zatrzymaj|zamknij|close|quit|wyloguj|logout|reset|resetuj|zresetuj|"
    r"wyslij|wysylaj|przeslij|przekaz|send|submit|forward|udostepnij|share|opublikuj|publikuj|publish|post|"
    r"zaplac|oplac|wplac|place|pay|checkout|kup|kupuje|buy|zamow|zamawiam|order|zloz|subskrybuj|subscribe|doladuj|"
    r"zatwierdz|approve|potwierdz|confirm|podpisz|sign|akceptuj|zaakceptuj|accept|zarezerwuj|rezerwuj|book|reserve|zapros|invite|zglos|report|"
    r"wszyst\w*|all|every\w*|kazd\w*|cal(?:y|a|e|ego|ej|ym|ych|osc|osci|kiem|kowicie)|zawsze|always|forever|trwale|permanently|"
    r"i|oraz|and|lub|albo|or|und|jako|as|kopi\w*|copy|pozniej|later|ponownie|again|inn\w*|other|zamiast|instead|"
    r"deny|skip|anyway|both|none|out|unfollow|unfriend|transfer|withdraw|donate|renew|trash|"
    r"nunca|jamas|sin|ningun\w*|nada|"
    r"(?:cancel|anul|restaur|rechaz|descart|desactiv|activ|ocult|desinstal|elimin|borr|quit|vaci|bloque|desbloque|silenci|abandon|desconect|finaliz|termin|reinici|"
    r"envi|reenvi|mand|public|compr|orden|recarg|aprob|acept|reserv|invit|denunci|report|don|renov|omit|salt|dej)ar|"
    r"cancela|cancele|anula|anule|restaura|restaure|rechaza|rechace|descarta|descarte|desactiva|desactive|activa|active|oculta|oculte|desinstala|desinstale|elimina|elimine|borra|borre|quita|vacia|vacie|"
    r"bloquea|bloquee|desbloquea|silencia|silencie|abandona|desconecta|finaliza|termina|reinicia|envia|envie|reenvia|manda|publica|publique|compra|compre|aprueba|apruebe|acepta|acepte|reserva|reserve|invita|"
    r"denuncia|omitir|omite|deshacer|deshaz|revertir|suprimir|suprime|salir|cerrar|cierra|cierre|detener|deten|parar|restablecer|compartir|comparte|comparta|pagar|paga|pague|pedir|pedido|realizar|"
    r"suscribir(?:se|me|te)?|suscribete|confirmar|confirma|confirme|firmar|"
    r"tod[oa]s?|siempre|permanentemente|definitivamente|y|como|copia\w*|despues|luego|tarde|otr[oa]s?|lugar" + "".join(f"|{s}" for s in sorted(_LACZY_ES)))
ODDZIELA = re.compile(r"(?:(?<!\s)\s+)?[,;|•·(\[\n]\s*|:\s+|(?<!\s)\s+[-\N{EN DASH}\N{EM DASH}]\s+")   # po takim znaku zaczyna się dopisek, a nie dalszy ciąg nazwy
NIE_WYSZLO = re.compile(r"\b(?:nie|bez|brak\w*|blad\w*|bled\w*|error\w*|fail\w*|not|no|problem\w*|niepowodz\w*|nieuda\w*|odrzuc\w*|przerwan\w*|anulowan\w*|cancel\w*|czeka\w*|oczekuj\w*|pending|"
                        r"unable|cannot|can t|couldn\w*|didn\w*|wasn\w*|isn\w*|without|wait\w*|reject\w*|declin\w*|denied|interrupt\w*|unsuccess\w*|incorrect\w*|invalid\w*|"
                        r"sin|ningun\w*|fall[oa]\w*|fallid\w*|rechazad\w*|interrumpid\w*|anulad\w*|pendient\w*|espera|espere|esperar|esperando|imposible)\b")
ZAPRZECZENIA = {"nie", "don", "dont", "not", "no", "never", "nigdy", "anuluj", "cancel", "cofnij", "undo", "nicht", "non", "ne",
                "cannot", "didn", "couldn", "doesn", "isn", "wasn", "aren", "without", "sin", "nunca", "jamas", "ni", "cancelar", "cancela", "deshacer", "deshaz", "anular", "anula"}
STOI_S, NAJDLUZEJ_S, PUSTO_S, LADUJE_S = 1.0, 3.0, 4.0, 8.0   # ekran bez zmian; ekran, który się rusza; brak okna; strona się wczytuje
ZGADUJE_S = 0.7                # to samo co STOI_S, gdy model mógł nazwę tylko zgadnąć: zrzut powie mu więcej niż dalsze czekanie
BEZ_ZMIAN_S = 1.5              # tyle czekamy, gdy ostatnia akcja jeszcze niczego nie zmieniła: okienko może dopiero nadchodzić
ROZSZERZENIE = re.compile(r"\.[a-z][a-z0-9]{1,4}$")   # o pliku mówi się zwykle bez niego
SPOKOJ_S = 0.35                # tyle ekran ma stać, zanim zaczniemy szukać poza widokiem i w innych programach
PO_PISANIU_S = 0.65             # a tyle po wpisaniu, gdy klikamy coś, co stało tu już przed nim: program szuka dopiero po chwili bez klawisza
BEZ_SKUTKU_S = 0.8             # tyle czekamy, aż widać skutek poprzedniego kroku, zanim ruszymy coś, co było tu już przed nim
MIEJSCE_S = 4.0                # tyle w znanej drodze czekamy na właściwy program i stronę: wolna aplikacja potrafi wejść na wierzch po kilku sekundach


class BrakNazwy(Exception):
    """Nie ma jednego pasującego elementu; treść mówi, co widać."""


class NicNieWidac(BrakNazwy):
    """Program nie pokazuje teraz żadnej nazwy (przerysowuje okno, odpowiada w połowie), więc jej brak niczego nie dowodzi."""


class WInnymProgramie(BrakNazwy):
    """Jest, ale w oknie programu, który nie stoi z przodu. pewny: dokładnie ta nazwa, na ekranie, na który patrzył model."""

    def __init__(self, tekst: str, element, pewny: bool):
        super().__init__(tekst)
        self.element, self.pewny = element, pewny


class Zatrzymane(Exception):
    pass


# ---- porównywanie ----
@lru_cache(20000)
def norm(tekst: str) -> str:
    """Bez wielkości liter, ogonków, wielokropka i interpunkcji."""
    t = unicodedata.normalize("NFKD", tekst.casefold().replace("ł", "l"))
    t = re.sub(r"[^\w.%@:+-]+", " ", "".join(c for c in t if not unicodedata.combining(c)))
    return " ".join(re.sub(r"(?<![.:])[.:]+(?=\s|$)", "", t).split()) or tekst.strip().casefold()


@lru_cache(50000)
def ocena(n: str, c: str) -> float:
    """Jak dobrze nazwa n pasuje do szukanej c (obie po norm): 1 ta sama, 0 inna."""
    if not n or not c:
        return 0
    if n == c:
        return 1
    if ROZSZERZENIE.sub("", n) == c:
        return .95
    if n.startswith(c + " "):
        return .92
    if f" {c} " in f" {n} ":
        return 0 if ZAPRZECZENIA & set(n[:f" {n} ".index(f" {c} ")].split()) else .86
    if min(len(n), len(c)) < .66 * max(len(n), len(c)) or [w for w in n.split() if re.search(r"\d", w)] != [w for w in c.split() if re.search(r"\d", w)]:
        return 0
    r = difflib.SequenceMatcher(None, n, c).ratio()
    return min(r * .9, PODOBNA) if r >= .8 else 0


def _zmienia(slowa) -> bool:
    return any(ZMIENIA.fullmatch(s) for s in slowa)


@lru_cache(50000)
def stopien(nazwa: str, szukana: str, rodzaj: str = "") -> float:
    """Jak dobrze nazwa z ekranu pasuje do szukanej: od DOKLADNA to ona, od PEWNA ona z czymś jeszcze, 0 inna.
    rodzaj: „przycisk” (nazwa to czynność), „link” albo pusty, gdy to treść: wiersz listy, plik, napis."""
    n, c = norm(nazwa), norm(szukana)
    o = ocena(n, c)
    if o < PEWNA or o >= DOKLADNA:
        return o
    gdzie = f" {n} ".index(f" {c} ")
    przed, po = n[:gdzie].split(), n[gdzie + len(c):].split()
    tytul = not przed and any(norm(nazwa[:m.start()]) == c for m in ODDZIELA.finditer(nazwa))
    if _zmienia(przed) or rodzaj == "przycisk" and any(any(z.isalpha() for z in s) and s not in WYPELNIA for s in przed) or rodzaj and _zmienia(po):
        return 0
    if not tytul and po and po[0] in LACZY:
        return 0   # „Ania i Tomek” to nie „Ania”
    return DOKLADNA if tytul else o


def tytul(e: Element | None) -> str:
    """Co ten element sam o sobie mówi. W wierszu listy tylko początek: dalej jest już treść wiadomości albo pliku."""
    n = str(e or "")
    m = ODDZIELA.search(n) if n and not _rodzaj(e) else None
    return n[:m.start()] if m and m.start() else n


def pelna(e: Element, szukana: str) -> str:
    """Nazwa, pod którą ten sam element znajdzie potem znana droga: ona nie zgaduje, więc „Zapisz” na „Zapisz zmiany” już by nie trafiło."""
    naj, nazwa = max(((stopien(x, szukana, _rodzaj(e)), x) for x in _nazwy(e) if x), key=lambda k: k[0], default=(0, ""))
    return nazwa if 0 < naj < DOKLADNA else szukana


def dowodzi(napis: str, szukana: str) -> bool:
    """Czy napis z ekranu mówi dokładnie to: „Zapisano 0 z 12” i „Logowanie nie powiodło się” niczego nie potwierdzają."""
    n, c = norm(napis), norm(szukana)
    if n == c or ROZSZERZENIE.sub("", n) == c:
        return True
    return stopien(napis, szukana) >= DOKLADNA and not re.search(r"\d", n[len(c):]) and not NIE_WYSZLO.search(n[len(c):])


def _formy(s: str) -> set[str]:
    """Po angielsku i hiszpańsku końcówek jest mało: liczba mnoga, „-ing” i rodzaj. Reguła dla polskiego uznałaby „general” i „generate” za jedno."""
    if len(s) < 4:
        return {s}
    formy = {s, *([s[:-3] + "y"] if s.endswith("ies") else []), *([s[:-2]] if s.endswith("es") else []), *([s[:-1]] if s.endswith("s") and not s.endswith("ss") else [])}
    formy |= {k for f in formy if f.endswith("ing") and len(f) > 6 for k in (f[:-3], f[:-3] + "e", *([f[:-4]] if f[-4] == f[-5] else []))}
    return {f for f in formy | {f[:-1] + "(o/a)" for f in formy if f[-1:] in "oa"} if len(f) > 3}


def _koncowka(nazwa: str, szukana: str) -> bool:
    """Czy nazwy różnią się tylko końcówką pospolitego słowa („ogólna”, „ogólne”). Nazw własnych nie zgadujemy."""
    a, b = nazwa.split(), szukana.split()
    if jezyk.J != "pl":
        return len(a) == len(b) and all(norm(x) == norm(y) or y[:1].islower() and bool(_formy(norm(x)) & _formy(norm(y))) for x, y in zip(a, b))

    def to_samo(x, y):
        x, y, male = norm(x), norm(y), y[:1].islower()
        wspolne = next((i for i, (k, m) in enumerate(zip(x, y)) if k != m), min(len(x), len(y)))
        return x == y or male and wspolne >= 4 and wspolne >= max(len(x), len(y)) - 3
    return len(a) == len(b) and all(map(to_samo, a, b))


def _nazwy(e: Element) -> tuple:
    return (e.nazwa, *e.inne, *([e.wartosc] if e.rola == "AXPopUpButton" and isinstance(e.wartosc, str) else ()))


def _rodzaj(e: Element) -> str:
    """Czy nazwa mówi, co się stanie („przycisk”, „link”), czy jest treścią: rozmową, plikiem, zdaniem."""
    if e.rola in TEKST and e.rodzic is not None:
        e = e.rodzic
    if e.w_wierszu or len(e.nazwa.split()) > 8:
        return ""
    return "przycisk" if e.rola in CZYNNOSCI and e.podrola != "AXTabButton" or e.podrola == "obraz" else "link" if e.rola == "AXLink" else ""


def _punkty(e: Element, szukana: str) -> float:
    """Ocena elementu: do czego da się kliknąć, wygrywa z samym napisem, a napis z całą grupą."""
    rodzaj = _rodzaj(e)
    if e.rola in TEKST and rodzaj == "przycisk" and e.rodzic is not None and e.rodzic.nazwa and not stopien(e.rodzic.nazwa, szukana, rodzaj):
        return 0   # kawałek napisu na przycisku: liczy się cała jego nazwa
    o, n = max(((stopien(x, szukana, rodzaj), x) for x in _nazwy(e) if x), key=lambda k: k[0], default=(0, ""))
    if o < PEWNA:   # podobna: tylko końcówka pospolitego słowa na czymś, w co się klika
        return PODOBNA if o and e.rola in PRZYCISKI and not e.w_wierszu and any(_koncowka(x, szukana) for x in _nazwy(e) if x) else 0
    if e.rola in TEKST and o < DOKLADNA and len(n) > 80 and not (len(szukana) >= 20 and norm(n).startswith(norm(szukana))):
        return .5   # zdanie, w którym ta nazwa tylko pada
    return o + (.003 if e.rola in PRZYCISKI else -.005 if e.rola in NAZWANE else 0)


# ---- położenie ----
def _wspolna(a: tuple, b: tuple) -> int:
    return next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))


def _linia(a: Element, b: Element) -> bool:
    """Czy stoją w jednej linii."""
    return a.ramka is not None and b.ramka is not None and abs(a.srodek[1] - b.srodek[1]) <= max(10, min(a.ramka[3], b.ramka[3]) / 2)


def _odstep(a: Element, b: Element) -> float:
    if a.ramka is None or b.ramka is None:
        return 1e6
    (ax, ay, aw, ah), (bx, by, bw, bh) = a.ramka, b.ramka
    return max(0, bx - ax - aw, ax - bx - bw) + 2 * max(0, by - ay - ah, ay - by - bh)


def _bliskosc(a: Element, b: Element) -> tuple:
    return _wspolna(a.sciezka, b.sciezka), _linia(a, b), -_odstep(a, b)


def _takie_same(k: Element, lista: list[Element]) -> list[Element]:
    """To, co w sąsiednich wierszach albo kartach stoi na tym samym miejscu co k: ta sama rola, wysokość i krawędź."""
    if k.ramka is None:
        return []
    x, y, _, h = k.ramka
    return [e for e in lista if e.rola == k.rola and e.ramka is not None and e.nazwa and e.nazwa != k.nazwa and abs(e.ramka[3] - h) <= 1.5
            and (abs(e.ramka[0] - x) <= 3 or abs(e.ramka[1] - y) <= 3)]


def _obok(e: Element, k: Element, lista: list[Element], inne=()) -> bool:
    """Czy e naprawdę należy do k. W liście rozstrzyga wiersz. Poza nią nic, co wygląda jak k, nie może być bliżej e, a gdy nie stoją
    w jednej linii, musi je łączyć wspólna karta albo styk. inne: pozostałe elementy o tej samej nazwie co e."""
    if isinstance(e.w_wierszu, tuple) or isinstance(k.w_wierszu, tuple):
        return e.w_wierszu == k.w_wierszu
    wspolna, odstep = _wspolna(e.sciezka, k.sciezka), _odstep(e, k)
    sasiedzi = [x for x in _takie_same(k, lista) if x is not e]
    if any(_bliskosc(e, x) > _bliskosc(e, k) for x in sasiedzi):
        return False
    remis = any(_wspolna(e.sciezka, x.sciezka) >= wspolna for x in sasiedzi)     # drzewo nie mówi, do którego z nich należy e
    rodzenstwo = wspolna >= min(len(e.sciezka), len(k.sciezka)) - 1
    if _linia(e, k):
        return rodzenstwo or not remis
    if odstep <= 30:
        return True   # podpis tuż nad albo pod
    return not remis and (bool(sasiedzi) or rodzenstwo and odstep <= 150 or any(_wspolna(x.sciezka, k.sciezka) < wspolna for x in inne if x is not e))


def _kontrolka(napis: Element, lista: list[Element], role) -> Element | None:
    """To, czego dotyczy napis: najbliższa kontrolka w tej samej linii (kratka tuż przed napisem albo coś po prawej) albo pole pod etykietą."""
    if napis.ramka is None:
        return None
    x, y, w, h = napis.ramka
    napisy = [t for t in lista if t.rola in TEKST and t is not napis and t.ramka is not None and _linia(napis, t) and sum(z.isalpha() for z in t.nazwa) >= 3]
    w_linii, pod = [], []
    for e in lista:
        if e.rola not in role or e.ramka is None or e.warstwa != napis.warstwa:
            continue
        lewa, prawa = e.ramka[0], e.ramka[0] + e.ramka[2]
        if _linia(napis, e):
            if e.rola in PRZELACZNIKI and 0 <= x - prawa <= 40:
                w_linii.append((x - prawa, e))
            elif 0 <= lewa - x and lewa - (x + w) <= 600 and not any(x + w <= t.ramka[0] < lewa for t in napisy):
                swoja = e.rola in PRZELACZNIKI and (e.nazwa or any(0 <= t.ramka[0] - prawa <= 40 for t in napisy))   # kratka podpisana czym innym
                if not swoja:
                    w_linii.append((max(0, lewa - x - w), e))
        elif e.rola in POLA | {"AXPopUpButton"} and -4 <= e.ramka[1] - (y + h) <= 30 and abs(lewa - x) <= 40:
            pod.append((e.ramka[1], e))
    return min(w_linii or pod, key=lambda k: k[0], default=(0, None))[1]


# ---- wybór ----
@dataclass
class Wybor:
    element: Element | None = None
    powod: str = ""
    pewne: bool = False     # dokładna nazwa; przy kilku pasujących: kilka dokładnych
    wiele: bool = False
    nieaktywny: bool = False

    @property
    def cos(self) -> bool:
        """Czy cokolwiek tu pasuje, choćby spało albo było tego kilka."""
        return self.element is not None or self.wiele or self.nieaktywny


def wybierz(lista: list[Element], nazwa: str, przy: str = "", role=None, scisle: bool = False) -> Wybor:
    """Jedyny element o tej nazwie albo powód, dla którego go nie ma. scisle: dłuższa nazwa nie wystarcza."""
    co = "pola " if role is POLA else "przełącznika " if role is PRZELACZNIKI else ""
    brak = Wybor(powod=f"Nie ma {co}„{nazwa}” na ekranie.")
    od_dokladnej = DOKLADNA - .01
    trafione = [(p, e) for e in lista if (p := _punkty(e, nazwa)) and not (scisle and p < od_dokladnej and p != PODOBNA)]
    if role is not None:
        wprost = [(p, e) for p, e in trafione if e.rola in role]
        trafione = wprost or [(p, k) for p, e in trafione if e.rola in TEKST | NAZWANE and p >= PEWNA - .01 and (k := _kontrolka(e, lista, role))]
    if not trafione:
        return brak
    matki = {id(e) for _, e in trafione}
    trafione = [(p, e) for p, e in trafione if e.rodzic is None or id(e.rodzic) not in matki]   # napis w przycisku to ten sam przycisk

    if przy:
        oceny = [(stopien(x, przy), e) for e in lista for x in _nazwy(e) if x]
        naj = max((o for o, _ in oceny), default=0)
        if naj < (DOKLADNA if scisle else PEWNA):
            return Wybor(powod=f"Nie widać „{przy}”, przy którym ma być „{nazwa}”.")
        kotwice = [e for o, e in oceny if o == naj]
        if naj < DOKLADNA and len(pelne := list(dict.fromkeys(str(e) for e in kotwice))) > 1:
            return Wybor(powod=f"„{przy}” pasuje tu do {len(pelne)} rzeczy: " + ", ".join(f"„{n[:60]}”" for n in pelne[:8]) + ". Podaj pełną nazwę.", wiele=True)
        wszystkie = [e for _, e in trafione]
        for grupa in ([x for x in trafione if x[0] >= od_dokladnej], trafione):   # dłuższa nazwa dopiero, gdy dokładna przy tym nie stoi
            dobre = [(_bliskosc(e, k), p, e) for p, e in grupa for k in kotwice if k is not e and _obok(e, k, lista, wszystkie)]
            if dobre:
                break
        else:
            return Wybor(powod=f"„{nazwa}” nie stoi przy „{przy}”.")
        naj_b = max(b for b, _, _ in dobre)
        trafione = [max(((p, e) for b, p, e in dobre if b == naj_b), key=lambda k: k[0])]

    naj = max(p for p, _ in trafione)
    dokladna = naj >= od_dokladnej
    zostaja = [(p, e) for p, e in trafione if p >= naj - (1e-6 if dokladna else .08)]
    for cecha in (lambda e: e.warstwa, lambda e: e.aktywny or e.rola not in PRZYCISKI, *([lambda e: e.widoczny] if dokladna else [])):
        gora = max(cecha(e) for _, e in zostaja)
        zostaja = [(p, e) for p, e in zostaja if cecha(e) == gora]
    rozne = []
    for _, e in sorted(zostaja, key=lambda k: -k[0]):
        if not any(e.ramka and r.ramka and abs(e.srodek[0] - r.srodek[0]) <= 3 and abs(e.srodek[1] - r.srodek[1]) <= 3 for r in rozne):
            rozne.append(e)
    if len(rozne) > 1:
        return Wybor(powod=_wiele(nazwa, rozne, lista), wiele=True, pewne=dokladna)
    e = rozne[0]
    if role is None and e.rola in TEKST and not e.w_wierszu and e.rodzic is None:
        e = _kontrolka(e, lista, POLA | {"AXPopUpButton"}) or e   # sama etykieta: chodzi o pole albo listę, które przy niej stoją
    if e.rola in PRZYCISKI and not e.aktywny:
        return Wybor(powod=f"„{nazwa}” jest teraz nieaktywne.", nieaktywny=True)
    return Wybor(e, pewne=dokladna)


def wymien(nazwy) -> str:
    """„Zapisz”, „OK” ani „Gotowe”."""
    *reszta, ostatnia = (f"„{n}”" for n in nazwy)
    return f"{', '.join(reszta)} ani {ostatnia}" if reszta else ostatnia


def ktoras(lista: list[Element], nazwy, *reszta, **opcje) -> tuple[Wybor, str]:
    """Element, który nosi którąś z tych nazw, i ta nazwa. Dokładna wygrywa z dłuższą, a między równymi decyduje kolejność."""
    wybory = []
    for n in nazwy:
        wybory.append((wybierz(lista, n, *reszta, **opcje), n))
        if wybory[-1][0].pewne or wybory[-1][0].nieaktywny:
            return wybory[-1]
    w, n = next((k for k in wybory if k[0].cos), wybory[0])
    if not w.cos:
        w.powod = w.powod.replace(f"„{n}” na ekranie", f"{wymien(nazwy)} na ekranie")
    return w, n


def _wiele(nazwa: str, rozne: list[Element], lista: list[Element]) -> str:
    """Kilka pasujących: czym się różnią, żeby następnym razem trafić w ten właściwy."""
    pelne = list(dict.fromkeys(str(e) for e in rozne))
    if len(pelne) > 1:
        return f"„{nazwa}” pasuje tu do {len(rozne)} rzeczy: " + ", ".join(f"„{n[:60]}”" for n in pelne[:8]) + ". Podaj pełną nazwę."
    opisy = []
    for e in rozne[:8]:
        napisy = sorted((x for x in lista if x.nazwa and x.rola in TEKST | NAZWANE | {"AXLink"} and norm(x.nazwa) != norm(str(e))), key=lambda x: _bliskosc(e, x), reverse=True)
        naj = next((x for x in napisy[:12] if all(_bliskosc(x, e) > _bliskosc(x, r) for r in rozne if r is not e) and _obok(e, x, lista, rozne)), None)
        opisy.append(f"przy „{naj.nazwa[:60]}”" if naj else f"w punkcie {round(e.srodek[0])}, {round(e.srodek[1])}" if e.ramka else "bez miejsca")
    return f"„{nazwa}” jest tu {len(rozne)} razy: " + ", ".join(opisy) + ". Dopisz, przy czym stoi właściwy: przy „…”."


def przy_czym(e: Element, lista: list[Element]) -> str:
    """Nazwa wiersza albo karty, do której należy ten przycisk: samo „Usuń” w pytaniu nie mówi, co zniknie. Pusto, gdy jest tu jeden taki przycisk
    i nie stoi w liście: wtedy najbliższy napis byłby przypadkowy."""
    takie = [x for x in lista if x is not e and x.rola == e.rola and norm(str(x)) == norm(str(e))]
    if not takie and not isinstance(e.w_wierszu, tuple):
        return ""
    napisy = sorted((x for x in lista if x is not e and x.widoczny and x.nazwa and x.rola in TEKST | NAZWANE | {"AXLink"} and norm(x.nazwa) != norm(str(e))),
                    key=lambda x: _bliskosc(e, x), reverse=True)
    naj = next((x for x in napisy[:12] if _obok(e, x, lista, takie) and all(_bliskosc(x, e) > _bliskosc(x, r) for r in takie)), None)
    return tytul(naj) if naj is not None else ""


def podobne(lista: list[Element], nazwa: str, ile: int = 4) -> str:
    """Nazwy, które tylko przypominają szukaną: model widzi, co minął, i sam decyduje, czy to o to chodziło."""
    c = norm(nazwa)
    oceny = sorted({(ocena(norm(x), c), x) for e in lista for x in _nazwy(e) if x and ocena(norm(x), c)}, reverse=True)
    return " Podobne: " + ", ".join(f"„{x[:60]}”" for _, x in oceny[:ile]) + "." if oceny else ""


def nic_nie_widac(w: Widok) -> bool:
    """Czy poza paskiem menu nie ma na ekranie ani jednej nazwy."""
    return not any(e.widoczny and e.rola != "AXMenuBarItem" and any(_nazwy(e)) for e in w.elementy)


def widac(w: Widok, role=None) -> str:
    """Co jest na ekranie, w skrócie dla modelu, który nie trafił w nazwę."""
    widoczne = sorted((e for e in w.elementy if e.widoczny), key=lambda e: -e.warstwa)
    if role is POLA:
        pola = [e for e in widoczne if e.rola in POLA]
        return " Pola na ekranie: " + ", ".join(f"„{str(e)[:40]}”" if str(e) else "bez nazwy" for e in pola[:20]) + "." if pola else " Nie ma tu żadnego pola."
    nazwy = list(dict.fromkeys(str(e)[:40] for grupa in (PRZYCISKI, TEKST) for e in widoczne if e.rola in grupa and str(e)))
    opis, ile = "", 0
    for n in nazwy:
        if len(opis) > 850:
            break
        opis, ile = f"{opis}, „{n}”" if opis else f"„{n}”", ile + 1
    return f" Widać teraz: {opis}{' i inne' if ile < len(nazwy) else ''}." if opis else " Program nie pokazuje żadnych nazw."


def rozne(a: Widok, b: Widok, bez=None, fokus: bool = True) -> bool:
    """Czy między tymi odczytami coś się zmieniło. bez: czego nie liczyć. Z odczytu urwanego w połowie porównujemy tylko to, co jest w obu."""
    def odcisk(w):
        return [(e.rola, e.nazwa, e.wartosc, e.ramka) for e in w.elementy if bez is None or not bez(e)]
    x, y = odcisk(a), odcisk(b)
    if a.niepelny or b.niepelny:
        x, y = x[:min(len(x), len(y))], y[:min(len(x), len(y))]
    return x != y or fokus and a.fokus != b.fokus


LICZBY = re.compile(r"\d+(?:\W+\d+)*")


def trwale(w: Widok, bez=None) -> Counter:
    """Nazwy z tego ekranu bez tego, co zmienia się samo: zegarów, liczników, pasków postępu i położenia. Na ekranie, którego nikt nie ruszał,
    dosłowne porównanie (rozne) znajdowało różnicę za każdym razem, a to ani razu (23.12.2026, 19 par odczytów co 2 s)."""
    return Counter((e.rola, LICZBY.sub("#", norm(n)), str(e.wartosc) if e.rola in PRZELACZNIKI else "") for e in w.elementy
                   if e.widoczny and e.rola != "AXMenuBarItem" and (bez is None or not bez(e)) for n in _nazwy(e) if n)


def przesunelo(a: Widok, b: Widok, o_px: float = 8, bez=None, ile_ich: int = 2) -> bool:
    """Czy to, co widać na obu, stoi teraz gdzie indziej: po tym widać przewinięcie."""
    def gdzie(w):
        ile = Counter((e.rola, e.nazwa) for e in w.elementy)
        return {(e.rola, e.nazwa): e.ramka for e in w.elementy if e.widoczny and e.nazwa and e.ramka and ile[e.rola, e.nazwa] == 1 and (bez is None or not bez(e))}
    x, y = gdzie(a), gdzie(b)
    return sum(max(abs(x[k][0] - y[k][0]), abs(x[k][1] - y[k][1])) >= o_px for k in x.keys() & y.keys()) >= ile_ich


def zmienione(a: Widok, b: Widok, bez=None, fokus: bool = True) -> bool:
    """To samo co rozne(), ale bez tego, co rusza się samo (zegar odtwarzania, licznik, pasek postępu). Po nim nie widać ani skutku akcji, ani tego,
    czy ekran już stoi."""
    if a.niepelny or b.niepelny:
        return rozne(a, b, bez, fokus)

    def tresc(w):   # w polu liczy się też treść, bo po niej widać pisanie, a to, co nie ma nazwy, liczymy na sztuki
        reszta = [e for e in w.elementy if bez is None or not bez(e)]
        return trwale(w, bez) + Counter((e.rola, "", str(e.wartosc)) for e in reszta if e.rola in POLA) + Counter((e.rola, "", "") for e in reszta if e.widoczny and not any(_nazwy(e)))
    return (a.pid, a.strona) != (b.pid, b.strona) or fokus and a.fokus != b.fokus or tresc(a) != tresc(b) or przesunelo(a, b, bez=bez, ile_ich=1)


# Liczba, która rośnie sama: zegar, czas trwania, „2 min temu”. Inne (ilość w koszyku, numer strony, wynik) zmieniają się od czegoś.
CZAS = re.compile(r"\d:\d\d|\d ?(?:s|sek\w*|sec\w*|seg\w*|m|min\w*|h|godz\w*|hours?|d|dni|days?|tyg\w*|weeks?|horas?|d[ií]as?|sem(?:anas?)?)\b|\b(?:temu|ago|hace)\b", re.I)


def liczby(w: Widok, bez=None) -> Counter:
    """Napisy z liczbą, poza tymi o czasie: trwale() widzi w nich tylko „#”."""
    return Counter((e.rola, n) for e in w.elementy if e.widoczny and e.rola != "AXMenuBarItem" and (bez is None or not bez(e))
                   for n in _nazwy(e) if n and any(z.isdigit() for z in n) and not CZAS.search(n))


def widac_skutek(przed: Widok, w: Widok, bez=None, fokus: bool = True) -> bool:
    """Czy akcja coś zmieniła. Bywa, że samą liczbę: „Ilość 1” na „Ilość 2”. Odruch, który tego nie widział, oddawał zadanie modelowi, a ten dodawał drugą sztukę."""
    return zmienione(przed, w, bez, fokus) or not (przed.niepelny or w.niepelny) and liczby(przed, bez) != liczby(w, bez)


def lista_z(e: Element, w: Widok):
    """Gdy e to jedna z pozycji listy (rozmowa, plik, zakładka w kolumnie): czy inny element też do niej należy. None: to nie lista.
    Po kliknięciu w taką pozycję sama lista zmienia się od razu, a to, co po niej ma przyjść, dopiero po chwili."""
    p = e.rodzic if e.rola in TEKST and e.rodzic is not None else e
    if isinstance(p.w_wierszu, tuple):
        lista = p.w_wierszu[:-1]
        return lambda x: isinstance(x.w_wierszu, tuple) and x.w_wierszu[:len(lista)] == lista
    if p.rola in STANOWE or p.ramka is None:
        return None

    def ksztalt(x):   # to samo miejsce w sąsiedniej karcie
        return len(x.sciezka) == len(p.sciezka) and sum(a != b for a, b in zip(x.sciezka, p.sciezka)) == 1
    takie = [x for x in w.elementy if x is not p and x.rola == p.rola and x.nazwa and x.ramka is not None and x.widoczny and abs(x.ramka[0] - p.ramka[0]) <= 1.5
             and (abs(x.ramka[2] - p.ramka[2]) <= 1.5 or ksztalt(x))]
    if len(takie) < 2:
        return None
    n = max(_wspolna(p.sciezka, x.sciezka) for x in takie)
    if n and n < len(p.sciezka) - 1:
        lista = p.sciezka[:n]
        return lambda x: x.sciezka[:n] == lista
    ramki = [x.ramka for x in (p, *takie)]
    lewa, gora = min(r[0] for r in ramki), min(r[1] for r in ramki)
    prawa, dol = max(r[0] + r[2] for r in ramki), max(r[1] + r[3] for r in ramki)
    return lambda x: x.ramka is not None and lewa <= x.srodek[0] <= prawa and gora <= x.srodek[1] <= dol


def nazwij(w: Widok, x: float, y: float) -> tuple[str, str] | None:
    """Nazwa tego, w co trafia punkt, i to, przy czym stoi, gdy takich jest kilka. Tak kliknięcie współrzędnymi da się powtórzyć także wtedy,
    gdy okno stoi gdzie indziej. None: nic tam nie ma nazwy albo nie da się go odróżnić."""
    pod = [e for e in w.elementy if e.widoczny and e.ramka and e.rola in PRZYCISKI | TEKST | NAZWANE and e.ramka[0] <= x <= e.ramka[0] + e.ramka[2]
           and e.ramka[1] <= y <= e.ramka[1] + e.ramka[3] and (e.rola in PRZYCISKI or e.ramka[2] * e.ramka[3] <= 60000)]

    def nazwy_i_kotwice(e):
        yield from ((n, "") for n in _nazwy(e) if n)
        obok = sorted((k for k in w.elementy if k is not e and k.nazwa and k.rola in TEKST | NAZWANE | {"AXLink"}), key=lambda k: _bliskosc(e, k), reverse=True)
        yield from ((n, k.nazwa) for n in _nazwy(e)[:1] if n for k in obok[:6])
    for e in sorted(pod, key=lambda e: (e.rola not in PRZYCISKI, e.ramka[2] * e.ramka[3])):
        for nazwa, przy in nazwy_i_kotwice(e):
            trafiony = wybierz(w.elementy, nazwa, przy, scisle=True)
            if trafiony.element is not None and trafiony.pewne and trafiony.element in (e, e.rodzic):
                return nazwa, przy
    return None


def wokol(e: Element, lista: list[Element], pole: tuple | None = None) -> set[str] | None:
    """Napisy z najbliższego miejsca, w którym poza przyciskami coś jest: karta osoby, okienko, formularz. Z nich widać, czego dotyczy „zadzwoń”.
    None: wcześniej trafia się tam pole o tej roli i nazwie, czyli e stoi przy nim."""
    for k in range(max(len(e.sciezka) - 1, 0), -1, -1):
        obok = [x for x in lista if x is not e and x.widoczny and x.sciezka[:k] == e.sciezka[:k] and (len(x.sciezka) > k or not k)]
        if pole is not None and any(x.rola == pole[0] and pole[1] in (x.nazwa, *x.inne) for x in obok):
            return None
        if napisy := {n for x in obok if x.rola not in CZYNNOSCI | POLA and (x.rodzic is None or x.rodzic.rola not in CZYNNOSCI) and (n := norm(str(x)))}:
            return napisy
    return set()


# ---- czekanie ----
class Szukacz:
    def __init__(self, drzewo, stop=None):
        self.d, self.stop = drzewo, stop
        self.scisle = False                # znana droga: tylko dokładna nazwa i tylko program z przodu
        self.miejsce: tuple[str, str] | None = None   # znana droga: aplikacja i strona, w której ten krok ma sens; puste: wszystko jedno
        self.ostatnia_akcja = 0.0          # kiedy ostatnio coś zrobiliśmy; 0: jeszcze nic
        self.przed: Widok | None = None    # ekran tuż przed ostatnią akcją
        self.wtedy: Widok | None = None    # ekran, na który patrzył model, gdy pisał te akcje
        self.ruszone = False               # czy od tamtej chwili coś już zrobiliśmy
        self.po_pisaniu = ""               # rodzaj pola, do którego właśnie coś wpisaliśmy: „szukanie” przestawia wszystko obok, „pole” najwyżej listę, „tekst” nic
        self.szukalo: tuple | None = None  # (rola, nazwa, treść), gdy było to pole szukania, a model nie widział jeszcze, co z tego wyszło
        self.widok: Widok | None = None    # ostatni odczyt
        self.odczytany = self.zmiana = 0.0  # kiedy był i kiedy ostatnio różnił się od poprzedniego
        self.stoi_teraz = False            # czy był taki sam jak poprzedni
        self.dosc = STOI_S                 # tyle ekran ma stać, żeby uznać, że czegoś na nim nie ma
        self.trafiona = ""                 # pod którą z podanych nazw było to, czego ostatnio szukaliśmy

    def nowa_wiadomosc(self):
        """Model widział świeży zrzut, zanim napisał następne akcje."""
        self.wtedy, self.ruszone, self.szukalo = None, False, None

    def zapamietaj(self):
        """Tuż przed akcją."""
        self.przed = self.widok
        if not self.ruszone:
            self.wtedy, self.ruszone = self.widok, True

    def zrobione(self, pisanie: str = "", szukalo: tuple | None = None):
        """Tuż po akcji. pisanie: rodzaj pola, gdy była nią treść."""
        self.ostatnia_akcja, self.po_pisaniu, self.szukalo = time.time(), pisanie, szukalo

    def _dalej(self):
        """„Stop” działa też między etapami szukania: każdy potrafi trwać sekundę, a następne zdanie na to czeka."""
        if self.stop is not None and self.stop.is_set():
            raise Zatrzymane

    def odczytaj(self, *limit) -> Widok:
        self._dalej()
        w, teraz = self.d.przod(*limit), time.time()
        self.stoi_teraz = self.widok is not None and not zmienione(self.widok, w)
        if not self.stoi_teraz:
            self.zmiana = teraz
        self.widok, self.odczytany = w, teraz
        return w

    def w_miejscu(self) -> tuple[Widok, bool]:
        """Odczyt programu z przodu i to, czy trzeba było na niego czekać. Zanim wejdzie właściwy, ten sam przycisk albo tekst trafiłby do innego."""
        koniec, czekal = time.time() + MIEJSCE_S, False
        while True:
            w = self.odczytaj()
            aplikacja, strona = self.miejsce or ("", "")
            if (not aplikacja or norm(w.aplikacja) == norm(aplikacja)) and strona in ("", w.strona):
                return w, czekal
            if time.time() > koniec:
                jest, ma = (", ".join(filter(None, k)) or "nic" for k in ((w.aplikacja, w.strona), (aplikacja, strona)))
                raise BrakNazwy(f"Z przodu jest teraz: {jest}, a ten krok należy do: {ma}.")
            czekal = True
            self._pauza(.05)

    def zmienilo(self, w: Widok | None = None) -> bool:
        """Czy ostatnia akcja coś już zmieniła na ekranie."""
        return self.przed is not None and widac_skutek(self.przed, w or self.widok)

    def odczekane(self) -> bool:
        """Czy przed chwilą było widać skutek ostatniej akcji i spokój po nim. Wtedy zrzut nie musi na to czekać drugi raz."""
        return bool(self.ostatnia_akcja) and time.time() - self.odczytany < SPOKOJ_S and self.odczytany - max(self.zmiana, self.ostatnia_akcja) >= SPOKOJ_S and self.zmienilo()

    def _pauza(self, s: float):
        if self.stop is None:
            time.sleep(s)
        elif self.stop.wait(s):
            raise Zatrzymane

    def _klatki(self):
        """Kolejne odczyty ekranu: (widok, od ilu sekund nic się nie zmienia, czy czekać dalej). Liczy się też spokój sprzed tego szukania:
        gdy między akcjami odpowiadał model, ekran zdążył już swoje odstać."""
        t0 = time.time()
        while True:
            w, czekal = self.w_miejscu()
            teraz = time.time()
            if czekal:   # czas liczy się dopiero od wejścia właściwego programu
                t0 = self.zmiana = teraz
                self.stoi_teraz = False
            stoi = teraz - max(self.zmiana, self.ostatnia_akcja)
            # Po naszej akcji nazwy potrafią zniknąć na chwilę wszystkie naraz: program przerysowuje okno. To też jeszcze nie jest wynik.
            pusto = all(e.rola == "AXMenuBarItem" for e in w.elementy) or bool(self.ostatnia_akcja) and self.przed is not None and nic_nie_widac(w) and not nic_nie_widac(self.przed)
            limit = LADUJE_S if w.laduje else PUSTO_S if pusto else NAJDLUZEJ_S
            dosc = BEZ_ZMIAN_S if self.ostatnia_akcja and self.przed is not None and not self.zmienilo(w) else self.dosc
            yield w, stoi, teraz - t0 < limit and (w.laduje or pusto or stoi < dosc)
            self._pauza(.03)

    def szukaj(self, nazwa: str, przy: str = "", role=None, albo=()) -> Element:
        """Element o tej nazwie, gdy tylko się pojawi i przestanie ruszać. albo: jak jeszcze może się nazywać. Taką zapasową nazwę bierze dopiero,
        gdy ekran stoi, a pierwszej nie ma także poza widokiem. Gdy pasują obie i nie wiadomo, o którą chodzi, nie zgaduje. Pod którą nazwą to było,
        mówi self.trafiona."""
        nazwy = (nazwa, *albo)
        poczatek, przejrzany, szerzej = time.time(), None, (Wybor(), nazwa)   # przejrzany: widok, dla którego szukaliśmy już także poza nim
        self.dosc = STOI_S if self.scisle else ZGADUJE_S
        for w, stoi, czekac in self._klatki():
            (wyb, n), gotowe = ktoras(w.elementy, nazwy, przy, role, self.scisle), False
            if wyb.nieaktywny:
                self.dosc = STOI_S   # nazwa jest dobra, tylko przycisk jeszcze śpi
            minelo = time.time() - max(poczatek, self.ostatnia_akcja)
            szeroko = self._spokojnie(w, stoi) or not czekac or n != nazwa and wyb.pewne and stoi > SPOKOJ_S and self.zmienilo(w)
            inna = not szeroko and stoi > SPOKOJ_S and not wyb.cos and any(self._inna(w, x, role) for x in nazwy)
            na_widoku = n == nazwa and wyb.pewne and (wyb.wiele or wyb.element is not None and wyb.element.widoczny)
            if (w.niepelny or not na_widoku) and (szeroko or inna):
                if przejrzany is None or zmienione(przejrzany, w):   # szerzej szukamy raz na każdy nowy widok, bo to trwa
                    przejrzany, szerzej = w, self._szerzej(w, nazwy, przy, role)
                if szeroko:
                    wyb, n = szerzej
                    gotowe = wyb.pewne or minelo > .6 or not czekac or not self.ostatnia_akcja and self._mocna(wyb.element, n)
                elif not szerzej[0].element and not szerzej[0].wiele:
                    czekac = False
            else:   # nazwa, która stała tu, zanim model dopisał do niej „albo”, może znaczyć coś, co dopiero nadchodzi
                gotowe = wyb.pewne and n == nazwa and (not albo or stoi > SPOKOJ_S or not czekac or self._swieza(n))
            wolno = wyb.element is not None and gotowe and (self._wolno(wyb.element, n, stoi, przy) if n == nazwa else self._nie_stara(wyb.element, n))
            if wolno and self._stoi(wyb.element):
                if n == nazwa and (druga := self._sporna(w, nazwy, przy, role, wyb.element)):
                    raise BrakNazwy(f"„{n}” {'było tu już wcześniej' if wyb.element.widoczny else 'jest poza widokiem'}, a na wierzchu jest „{druga}”. Nie wiadomo, o które chodzi, "
                                    f"więc nic nie zrobiłam. Podaj jedną nazwę." + widac(w, role))
                self.trafiona = n
                return wyb.element
            if wyb.wiele and minelo > .4 and (wyb.pewne and n == nazwa or wyb is szerzej[0]) or not czekac:
                powod = wyb.powod or (f"„{n}” cały czas się przesuwa." if wolno or n == nazwa and not (wyb.element and self._nie_doszlo(wyb.element, przy)) else
                                      f"„{n}” jest na ekranie, ale było tam już przed ostatnią akcją, więc to może być coś innego.")
                raise BrakNazwy(powod + ("" if wyb.wiele else next((p for x in nazwy if (p := podobne(w.elementy, x))), "") + widac(w, role)))

    def _spokojnie(self, w: Widok, stoi: float) -> bool:
        """Czy na to, co miało się pojawić po ostatniej akcji, poczekaliśmy już dość, żeby szukać gdzie indziej."""
        od = time.time() - self.ostatnia_akcja
        return not self.ostatnia_akcja or od > BEZ_ZMIAN_S or od > BEZ_SKUTKU_S and stoi > SPOKOJ_S and self.zmienilo(w)

    def _inna(self, w: Widok, nazwa: str, role) -> bool:
        """Czy ostatnia akcja pokazała nazwę tylko podobną: „Anna Kowalska”, gdy model zgadywał „Ania Kowalska”. Na jego wersję nie ma co czekać."""
        if self.przed is None and self.ostatnia_akcja:
            return False
        c, byly = norm(nazwa), {x for e in self.przed.elementy for x in _nazwy(e)} if self.przed is not None else set()
        return any(x not in byly and 0 < ocena(norm(x), c) < PEWNA for e in w.elementy if e.widoczny and (role is None or e.rola in role) for x in _nazwy(e) if x)

    def _mocna(self, e: Element | None, nazwa: str) -> bool:
        """Czy to ta nazwa z czymś jeszcze, a nie tylko podobna."""
        return e is not None and _punkty(e, nazwa) >= PEWNA - .01

    def _szerzej(self, w: Widok, nazwy: tuple, przy: str, role) -> tuple[Wybor, str]:
        """Także poza widokiem, w okienkach systemu, a na końcu na samym obrazie. Znana droga zostaje w programie z przodu.
        Zapasowe nazwy też: „OK” z przypadkowego okienka systemu to nie to, które model miał na myśli."""
        nazwa = nazwy[0]
        okienko = max((e.warstwa for e in w.elementy if e.widoczny), default=1)
        poza = self.d.poza_widokiem(w)
        for e in w.elementy + poza:
            e.pod_okienkiem = not e.widoczny and e.warstwa < okienko and okienko >= 2
        naj, n = ktoras(w.elementy + poza, nazwy, przy, role, self.scisle)
        if naj.wiele or self.scisle or naj.pewne and (n == nazwa or naj.element is not None and self._nie_stara(naj.element, n)):
            return naj, n
        self._dalej()
        obce = self.d.inne_programy(w)
        system = wybierz([e for e in obce if not e.cudzy], nazwa, przy, role)
        if system.pewne or not naj.element and (system.element or system.wiele):
            return system, nazwa
        if naj.element:
            return naj, n
        wybor = wybierz([e for e in obce if e.cudzy], nazwa, przy, role)
        if (inny := wybor.element) is not None:   # pewny tylko na ekranie, na który patrzył model: po pierwszej akcji ta nazwa mogła mieć dopiero przyjść z przodu
            raise WInnymProgramie(f"„{nazwa}” jest w innym programie ({inny.aplikacja}), a z przodu stoi {w.aplikacja}. Jeśli chodzi o tamten, najpierw: otwórz {inny.aplikacja}.",
                                  inny, wybor.pewne and not self.ruszone)
        self._dalej()
        z_obrazu = wybierz(self.d.z_obrazu(w, nazwa), nazwa) if role is None and not przy else Wybor()
        return (z_obrazu, nazwa) if z_obrazu.element or z_obrazu.wiele else (naj, n)

    def _bylo(self, w: Widok | None, nazwa: str) -> bool:
        """Czy ta nazwa stała już na tamtym ekranie. Gdy odczyt był urwany, nie wiadomo, więc lepiej uznać, że tak."""
        if w is None:
            return True
        t = self.widok or w
        if w.aplikacja != t.aplikacja or w.strona and t.strona and w.strona != t.strona:
            return False   # z innego programu i z innej strony nic tu nie zostało
        return w.niepelny or any(stopien(x, nazwa) >= PEWNA for e in w.elementy if e.widoczny for x in _nazwy(e) if x)

    def _swieza(self, nazwa: str) -> bool:
        """Czy pojawiło się to dopiero, odkąd model pisał te akcje. Zanim cokolwiek zrobimy, ekran jest taki, jakim go widział."""
        return not self.ruszone or not self._bylo(self.wtedy, nazwa)

    def _wolno(self, e: Element, nazwa: str, stoi: float, przy: str = "") -> bool:
        """Czy poprzedni krok już zadziałał. Bez tego tekst trafiłby do rozmowy, która właśnie się przełącza."""
        if not self.ostatnia_akcja:
            return True
        if self._nie_doszlo(e, przy):
            return False
        if self.po_pisaniu:
            # „Zadzwoń” sprzed pisania może jeszcze należeć do poprzedniej osoby. To, co przyszło dopiero po nim, już jest skutkiem.
            return e.rola in POLA or stoi > (PO_PISANIU_S if self._bylo(self.przed, nazwa) else SPOKOJ_S) or self._stal_tu(e)
        return self.przed is None or not self._bylo(self.przed, nazwa) or self.stoi_teraz and self.zmienilo() or time.time() - self.ostatnia_akcja > BEZ_SKUTKU_S

    def _nie_doszlo(self, e: Element, przy: str) -> bool:
        """Po szukaniu: przycisk albo pole, przy którym nic się jeszcze nie zmieniło. „Zadzwoń” i pole wiadomości na karcie poprzedniej osoby stoją,
        gdzie stały, aż program pokaże nową, a bywa, że czeka na kliknięcie. Co innego karta, na której już jest to, czego szukamy."""
        if self.szukalo is None or self.przed is None or przy or e.w_wierszu or e.rola not in CZYNNOSCI | POLA | {"AXLink"}:
            return False
        rola, nazwa, tresc = self.szukalo
        teraz = None if e.rola == rola and nazwa in (e.nazwa, *e.inne) else wokol(e, self.widok.elementy, (rola, nazwa))
        if teraz is None or tresc and any(tresc in n for n in (*teraz, norm(str(e)))):
            return False
        return any(x.rola == e.rola and x.widoczny and norm(str(x)) == norm(str(e)) and wokol(x, self.przed.elementy, (rola, nazwa)) == teraz for x in self.przed.elementy)

    def _nie_stara(self, e: Element, nazwa: str) -> bool:
        """Zapasowa nazwa to domysł o czymś, czego model jeszcze nie widział, więc to, co stało tu przed ostatnią akcją, nie wystarcza: „OK” z paska
        ciasteczek, gdy okienko dopiero nadchodzi, albo „Anna Kowalska” z dawnych rozmów, gdy wyniki szukania są jeszcze w drodze.
        Wyjątek to pola i przyciski, które otworzyły się po drodze: pole wiadomości stoi, zanim klikniemy osobę, a przycisk formularza, zanim wypełnimy pola."""
        if not self.ruszone or not self._bylo(self.przed, nazwa):
            return True
        return self.po_pisaniu != "szukanie" and e.rola in (CZYNNOSCI | POLA if self.po_pisaniu else POLA) and not e.w_wierszu and self._swieza(nazwa) and self.zmienilo()

    def _sporna(self, w: Widok, nazwy: tuple, przy: str, role, pierwsza: Element) -> str:
        """Zapasowa nazwa, za którą przemawia więcej niż za pierwszą: ta stała tu już wcześniej albo leży poza widokiem, a tamta jest na wierzchu
        i dopiero się pojawiła. „Zapisz” całej strony i „OK” okienka, które właśnie się otworzyło, to dwie różne rzeczy."""
        if pierwsza.widoczny and self._swieza(nazwy[0]):
            return ""
        for n in nazwy[1:]:
            k = wybierz(w.elementy, n, przy, role, self.scisle)
            if k.pewne and self._swieza(n) and (k.wiele or k.element.widoczny and k.element is not pierwsza):
                return n
        return ""

    def _stal_tu(self, e: Element) -> bool:
        """Zwykły przycisk, który był tu już przed pisaniem i się nie ruszył. Pole szukania i lista obok to co innego: program sam pokazuje kartę
        pierwszego wyniku, a „zadzwoń” stoi na niej w tym samym miejscu, co u poprzedniej osoby."""
        if self.po_pisaniu == "szukanie" or self.przed is None or self.po_pisaniu != "tekst" and any(x.w_wierszu and x.widoczny and x.warstwa == e.warstwa for x in self.przed.elementy):
            return False
        return (e.rola in CZYNNOSCI - {"AXMenuItem"} and e.aktywny and not e.w_wierszu
                and any((x.rola, x.nazwa, x.ramka, x.warstwa) == (e.rola, e.nazwa, e.ramka, e.warstwa) for x in self.przed.elementy))

    def _stoi(self, e: Element) -> bool:
        """Dwa odczyty miejsca pod rząd takie same i dalej ta sama nazwa: okienko dojechało, lista się nie przestawia."""
        a = self.d.ramka(e)
        self._pauza(.03)
        b = self.d.ramka(e)
        e.ramka = b or e.ramka
        return a == b and self.d.ten_sam(e)

    def _mowi(self, w: Widok | None, nazwa: str, przy: str) -> int:
        """Ile widocznych napisów mówi dokładnie to. Treść pól się nie liczy: to, co sami wpisaliśmy, niczego nie dowodzi."""
        if w is None:
            return 0
        jest = [e for e in w.elementy if e.widoczny and e.rola not in POLA and (e.rodzic is None or e.rodzic.rola not in POLA) and any(dowodzi(x, nazwa) for x in _nazwy(e) if x)]
        if przy:
            kotwice = [e for e in w.elementy if any(stopien(x, przy) >= DOKLADNA for x in _nazwy(e) if x)]
            jest = [e for e in jest if any(k is not e and _obok(e, k, w.elementy) for k in kotwice)]
        return len(jest)

    def sprawdz(self, nazwa: str, przy: str = "", albo=()) -> bool:
        """Prawda: ten napis (albo któryś z zapasowych) pojawił się po ostatniej akcji, więc zadanie się udało. Fałsz: jest, ale nie wiadomo,
        czy nie było go już wcześniej."""
        nazwy = (nazwa, *albo)
        bylo = [self._mowi(self.przed, n, przy) for n in nazwy]
        wiadomo = not self.ostatnia_akcja or self.przed is not None and not self.przed.niepelny
        self.dosc = STOI_S
        for w, _, czekac in self._klatki():
            jest = [self._mowi(w, n, przy) for n in nazwy]
            for n, teraz, przedtem in zip(nazwy, jest, bylo):
                if teraz > przedtem:
                    self.trafiona = n
                    return wiadomo
            if not czekac:
                self.trafiona = next((n for n, teraz in zip(nazwy, jest) if teraz), "")
                if self.trafiona:
                    return False
                raise (NicNieWidac if w.milczy or nic_nie_widac(w) else BrakNazwy)(f"Nie ma {wymien(nazwy)}{f' przy „{przy}”' if przy else ''} na ekranie." + next((p for n in nazwy if (p := podobne(w.elementy, n))), "") + widac(w))
