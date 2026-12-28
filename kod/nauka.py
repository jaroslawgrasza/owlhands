"""Nauka: z zadań, które się udały, powstają drogi wielokrotnego użytku.

Model dostaje przebieg i proponuje przepis z miejscami na dane. Program niczego nie bierze na słowo: każdy krok musi naprawdę paść w przebiegu,
w tej samej kolejności, dane użytkownika mają zniknąć, a napis do sprawdzenia musi być wśród tych, które pojawiły się po ostatniej akcji.
Droga nie może też zależeć od tego, co akurat było na ekranie: ani pisać do rozmowy, która stała otwarta, ani klikać w wiersz, o którym nie było mowy.
"""

import json
import re
from urllib.parse import quote, unquote_plus

import linie
from jezyk import wg
from nazwy import PEWNA, norm, ocena
from pamiec import MIEJSCE, Droga, Fakt
from po_nazwie import POWAZNE, szukanie
from tajemnice import tajne

KROKI = {"klik_nazwa", "wpisz", "przelacz", "menu", "sprawdz", "type", "key", "otworz_aplikacje", "zamknij_aplikacje", "otworz_strone", "uloz_okna"}
STALE = {"key", "otworz_aplikacje", "zamknij_aplikacje", "uloz_okna"}   # skrót i aplikacja nie mogą zależeć od tego, co usłyszał mikrofon
ADRES = {"cmd+t", "cmd+l", "cmd+n"}                # od tego można zacząć na każdej stronie: dalej pisze się w pasku adresu
W_NAZWIE_SERWISU = re.compile(r"https?://[^/?#]*\{\d+\}", re.I)   # na jaki serwis wejść, też nie
NAJWIECEJ_KROKOW, STALY_ADRES, STALY_TEKST = 25, 40, 3
# Zdanie, które wskazuje na coś z ekranu albo z rozmowy.
WSKAZUJE = re.compile(wg(pl=r"\b(?:to|ten|ta|te|tego|tej|tym|tych|tu|tutaj|tam\w*|go|ja|je|jego|jej|ich|im|mu|nim|nia|nich|niego|niej|now\w+|ostatni\w*|pierwsz\w*|drug\w*|trzec\w*|kolejn\w*|nastepn\w*|poprzedn\w*|"
                      r"nieprzeczytan\w*|zaznaczon\w*|aktualn\w*|obecn\w*|biezac\w*|najnowsz\w*|najstarsz\w*)\b",
                         en=r"\b(?:this|that|these|those|here|there|it|its|he|him|his|she|her|hers|they|them|their|new|last|latest|first|second|third|next|previous|unread|selected|highlighted|current|newest|oldest)\b",
                         es=r"\b(?:est[aeo]s?|es[aeo]s?|aquel\w*|aqui|aca|ahi|alli|alla|lo|le|les|ella|ellos|ellas|su|sus|nuev[oa]s?|ultim[oa]s?|primer\w*|segund[oa]s?|tercer\w*|siguientes?|proxim[oa]s?|anterior(?:es)?|sin leer|no leid[oa]s?|seleccionad[oa]s?|actual(?:es)?|"
                            r"\w+[aei]r(?:lo|la|los|las|le|les)|\w{2,}(?:me|te|se)(?:lo|la|los|las)|(?:abre|cierra|pon|haz|borra|manda|envia|copia|pega|guarda|busca|muestra|quita|mueve|cambia|lee|responde|contesta)(?:lo|la|los|las|le|les))\b"))

INSTRUKCJA = ("""Dostajesz zadania, które asystentka głosowa Owlhands wykonała na Macu: słowa użytkownika i linie, które do tego doprowadziły. Zrób z nich pamięć na przyszłość.

droga: przepis wielokrotnego użytku, żeby następnym razem to samo, także z innymi danymi, zrobiło się bez zastanawiania.
- To, co pochodzi z polecenia i następnym razem będzie inne (osoba, treść, plik, wartość, wybór z listy), zamień na {1}, {2} i tak dalej: w krokach, w nazwie i w odpowiedzi. Reszta linii zostaje znak w znak. \
Nazwa własna, która padła w zdaniu użytkownika, jest zawsze miejscem na dane; wyjątek: nazwa aplikacji w liniach „otwórz” i „okno” zostaje znak w znak. Tak samo wszystko, co zostało wpisane; na stałe może zostać tylko adres strony. \
W linii „otwórz https://…” miejscem na dane są szukane słowa w adresie (otwórz https://www.youtube.com/results?search_query={1}), a w wartosci stoją wtedy tak, jak w zdaniu: zwykłe słowa, bez %20 i plusów.
- Kroki bierz tylko z podanych linii, w tej samej kolejności. Pomiń te, które niczego nie wniosły: pomyłki, powroty, przewijanie. W nawiasie [ ] stoi aplikacja i strona, w której działy się następne linie; to nie krok.
- Ostatni krok to sprawdź „NAPIS” z napisem, który widać dopiero po udanym zadaniu: wziętym z linii „pojawiło się” albo {1}. Gdy żaden się nie nadaje, bo przy innych danych będzie inny, pomiń ten krok.
- nazwa: 2-6 słów, z aplikacją, np. """ + wg(pl="„Nowa notatka w Notatkach”", en="„New note in Notes”", es="„Nueva nota en Notas”") + """. parametry: krótki opis każdego miejsca, tak żeby było wiadomo, jak go zapisać, np. """ +
                 wg(pl="„osoba, dokładnie jak na liście rozmów”", en="„person, exactly as in the conversation list”", es="„persona, tal como aparece en la lista de conversaciones”") + """. \
wartosci: wartości z tego przebiegu, znak w znak jak w liniach. odpowiedz: jedno krótkie zdanie """ + wg(pl="w formie żeńskiej, z miejscami na dane.", en="po angielsku, z miejscami na dane, np. „Saved the note: {1}.”",
                                                                                                            es="po hiszpańsku, w formie żeńskiej, gdy mówi o Owlhands, z miejscami na dane, np. „Nota guardada: {1}.”") + """
- Gdy to samo robi już znana droga, nie twórz nowej: w jak_droga podaj jej numer, a w wartosci to, co wstawić w jej miejsca.
- lagodna: true, gdy każdy krok tylko coś otwiera, pokazuje, wyszukuje, odtwarza, przełącza ustawienie albo widok, które równie łatwo przełączyć z powrotem, albo zapisuje nową notatkę użytkownika. \
false, gdy choć jeden coś wysyła, usuwa, nadpisuje, zamyka, kupuje, rezerwuje, uruchamia, instaluje, udostępnia, łączy z kimś albo zmienia dane, z których korzystają inni, i wtedy, gdy nie wiadomo, co robi. \
Drogę z true program przejdzie następnym razem od razu, nie pytając nikogo.
- droga i jak_droga to null, gdy użytkownik o coś pytał, gdy zadanie dotyczyło tego, co akurat było na ekranie („kliknij to”, „odpowiedz na ten mail”, „wejdź w nowego maila”), gdy coś zostało wybrane z listy według miejsca albo czasu, \
gdy tekst poszedł do rozmowy albo dokumentu, który już był otwarty, gdy w potrzebnych liniach są współrzędne, gdy wynik się nie udał albo gdy następne słowa użytkownika pokazują, że nie o to chodziło.

fakty: zdania, które przydadzą się później: kto jest kim i jak się nazywa na liście (""" + wg(pl="„Ania to Anna Kowalska w Wiadomościach”", en="„Annie is Anna Smith in Messages”", es="„Ani es Ana García en Mensajes”") + """), jak użytkownik coś woli, co poprawił, co znaczą jego słowa. \
Tylko to, co wprost wynika z jego słów i z linii, a nie ma tego wśród znanych faktów. Bez haseł, kodów, treści wiadomości, zdrowia i pieniędzy. Zwykle nie ma żadnego.
trwaly: true, gdy będzie to prawdą także za rok: ludzie, konta, zwyczaje, upodobania, znaczenie słów. false, gdy dotyczy tego, nad czym teraz pracuje: która sesja albo czat co robi, szczegóły bieżącego projektu, plany i terminy. \
Takie fakty po dwóch tygodniach wygasają.
""" + wg(pl="", en="""
Użytkownik mówi po angielsku i czyta tę pamięć. nazwa, parametry, odpowiedz i fakty pisz po angielsku, choć ta instrukcja i linie są po polsku; to, co jest już zapisane w innym języku, zostaw. Kroki zostają znak w znak.
""", es="""
Użytkownik mówi po hiszpańsku i czyta tę pamięć. nazwa, parametry, odpowiedz i fakty pisz po hiszpańsku, choć ta instrukcja i linie są po polsku; to, co jest już zapisane w innym języku, zostaw. Kroki zostają znak w znak.
""") + """
Zwróć sam JSON, listę po jednym obiekcie na zadanie: {"zadanie": 1, "droga": {"nazwa", "parametry": [], "kroki": [], "odpowiedz", "wartosci": [], "lagodna": false} albo null, "jak_droga": numer albo null, "wartosci": [], "fakty": [{"tekst", "trwaly": true}]}""")

PODZIAL = """Dostajesz ponumerowane fakty, które asystentka głosowa zapamiętała o użytkowniku. Wskaż te, które są tylko na teraz: która sesja, czat albo plik do czego służy, szczegóły bieżącego projektu, plany i terminy. \
Pozostałe są na stałe: kto jest kim, konta, zwyczaje, upodobania, co znaczą jego słowa. Gdy nie masz pewności, zostaw fakt na stałe.

Zwróć sam JSON: {"chwilowe": [numery]}"""


def krok(linia: str, wartosci: list[str]) -> tuple[str, dict] | None:
    """Akcja z wartościami na swoich miejscach albo None, gdy linii nie da się odczytać lub brakuje do niej wartości. Wstawiamy je po rozbiorze linii, żeby cudzysłów albo „przy” w wartości niczego nie przestawiły."""
    r = linie.rozbierz(linia)
    if r is None or any(not 0 < int(n) <= len(wartosci) for n in MIEJSCE.findall(linia)):
        return None

    def wstaw(x):
        if isinstance(x, list):
            return [wstaw(y) for y in x]
        w_adres = r[0] == "otworz_strone"   # „rock & roll” w adresie to jedno szukanie, a nie dwa pola
        return MIEJSCE.sub(lambda m: quote(wartosci[int(m[1]) - 1], safe="") if w_adres else wartosci[int(m[1]) - 1].replace("\\n", "\n"), x) if isinstance(x, str) else x
    return r[0], {k: wstaw(v) for k, v in r[1].items()}


def _zawiera(tekst: str, wartosc: str) -> bool:
    """Czy dane użytkownika zostały w tekście, który ma ich nie mieć."""
    w = norm(wartosc)
    return len(w) >= 3 and f" {w} " in f" {norm(MIEJSCE.sub(' ', tekst))} "


def _skrot(dane: dict) -> str:
    return str(dane.get("text", "")).lower().replace(" ", "")


def _tekst(nazwa: str, dane: dict) -> str:
    """Co ten krok wpisuje."""
    return dane["text"] if nazwa == "type" else dane["tekst"] if nazwa == "wpisz" else ""


def _to_samo(a: tuple | None, b: tuple | None) -> bool:
    """Czy to ten sam krok. „lofi+hip+hop” i „lofi%20hip%20hop” w adresie znaczą to samo."""
    if a and b and a[0] == b[0] == "otworz_strone":
        return unquote_plus(a[1]["adres"]) == unquote_plus(b[1]["adres"])
    return a == b


def _w_przebiegu(kroki: list[str], wartosci: list[str], zadanie: dict) -> tuple[list[dict | None], str]:
    """Dla każdego kroku drogi to miejsce w przebiegu, w którym naprawdę padł, i pierwszy krok, którego w nim nie było."""
    slad, wynik = iter([(linie.rozbierz(k["linia"]), k) for k in zadanie["kroki"]]), []
    for k in kroki:
        r = krok(k, wartosci)
        if r is not None and r[0] == "sprawdz":   # sprawdzenie dokłada dopiero nauka
            wynik.append(None)
            continue
        jest = next((s for co, s in slad if _to_samo(co, r)), None)
        if jest is None:
            return wynik, k
        wynik.append(jest)
    return wynik, ""


def miejsca(kroki: list[str], wartosci: list[str], zadanie: dict) -> list[list[str]] | None:
    """Aplikacja i strona, w której padł każdy krok. Puste tam, gdzie nie mają znaczenia. None: któregoś kroku w przebiegu nie było."""
    slad, brak = _w_przebiegu(kroki, wartosci, zadanie)
    if brak:
        return None
    wynik, w_adresie = [], False
    for k, s in zip(kroki, slad):
        nazwa, dane = krok(k, wartosci)
        w_adresie = nazwa == "key" and (_skrot(dane) in ADRES or w_adresie and _skrot(dane) in ("return", "enter")) or w_adresie and nazwa == "type"
        wynik.append(["", ""] if s is None or nazwa in ("otworz_aplikacje", "zamknij_aplikacje", "otworz_strone", "uloz_okna") else [s["aplikacja"], "" if w_adresie else s["strona"]])
    return wynik


def przeszla(droga: Droga, wartosci: list[str], zadanie: dict) -> bool:
    """Czy w tym zadaniu naprawdę padły kroki tej drogi, z tymi wartościami i w tym miejscu."""
    if len(wartosci) != len(droga.parametry) or not (gdzie := miejsca(droga.kroki, wartosci, zadanie)):
        return False
    return not droga.aplikacja or norm(gdzie[0][0]) == norm(droga.aplikacja) and droga.strona in ("", gdzie[0][1])


def cala(droga: Droga, wartosci: list[str], zadanie: dict) -> bool:
    """Czy to zadanie to dokładnie ta droga, bez żadnego kroku poza nią. Samo sprawdzenie niczego nie zmienia, więc się nie liczy."""
    zrobione = [r for k in zadanie["kroki"] if (r := linie.rozbierz(k["linia"])) is None or r[0] != "sprawdz"]
    return przeszla(droga, wartosci, zadanie) and len(zrobione) == sum(linie.rozbierz(k)[0] != "sprawdz" for k in droga.kroki)


def _pien(a: str, b: str) -> bool:
    """Czy to to samo słowo mimo odmiany: „Tomka” i „Tomek”."""
    wspolne = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    return wspolne >= 3 and wspolne >= .6 * min(len(a), len(b))


def _mowa_o(nazwa: str, slowa: list[str]) -> bool:
    return any(_pien(a, b) for a in norm(nazwa).split() for b in slowa)


def ze_zdania(zadanie: dict, kroki: list[str], wartosci: list[str]) -> bool:
    """Czy o każdym stałym wierszu, w który klika droga, była mowa w zdaniu."""
    slowa = norm(zadanie["polecenie"]).split()
    slad, _ = _w_przebiegu(kroki, wartosci, zadanie)
    return all(_mowa_o(r[1]["nazwa"], slowa) for k, s in zip(kroki, slad) if s and s.get("tresc") and (r := linie.rozbierz(k)) and "nazwa" in r[1] and not MIEJSCE.search(r[1]["nazwa"]))


def _na_stale(kroki: list[str], wartosci: list[str], zadanie: dict) -> str:
    """Co w tej drodze zależałoby od tamtego jednego razu."""
    slad, _ = _w_przebiegu(kroki, wartosci, zadanie)
    rozebrane = [linie.rozbierz(k) for k in kroki]
    slowa = norm(zadanie["polecenie"]).split()
    wlasne = [norm(s) for s in re.findall(r"\w+", zadanie["polecenie"])[1:] if s[:1].isupper()]
    szuka, wybrane = False, False   # kursor jest w szukaniu albo w adresie; droga sama wybrała, do czego pisze
    for i, ((nazwa, dane), s, k) in enumerate(zip(rozebrane, slad, kroki)):
        if nazwa in ("klik_nazwa", "wpisz"):
            szuka = szukanie(dane["nazwa"])
        elif nazwa == "key" and _skrot(dane) not in ("return", "enter"):
            szuka = _skrot(dane) in ADRES | {"cmd+f"}
        stale = MIEJSCE.sub("", _tekst(nazwa, dane)).strip()
        if len(stale) > (STALY_ADRES if szuka else STALY_TEKST) or nazwa == "otworz_strone" and not MIEJSCE.search(dane["adres"]) and ("?" in dane["adres"] or len(dane["adres"]) > 2 * STALY_ADRES):
            return f"treść wpisana na stałe: „{k}”"
        if nazwa in ("type", "wpisz") and not szuka and not wybrane and any(
                "\n" in _tekst(n, d) or n == "key" and _skrot(d) in ("return", "enter") or POWAZNE.search(norm(" ".join([d.get("nazwa", ""), *d.get("sciezka", [])]))) for n, d in rozebrane[i:]):
            return "pisze do tego, co akurat było otwarte, i wysyła"
        if (nazwa in ("klik_nazwa", "menu") or nazwa == "key" and "+" in _skrot(dane)) and not (s or {}).get("pole"):
            wybrane = True   # samo ustawienie kursora w polu niczego nie wybiera
        if s and s.get("tresc") and dane.get("nazwa") and not MIEJSCE.search(dane["nazwa"]):
            if _mowa_o(dane["nazwa"], wlasne):
                return f"nazwa ze zdania została na stałe: „{k}”"
            if not _mowa_o(dane["nazwa"], slowa) and (WSKAZUJE.search(" ".join(slowa)) or re.search(r"\d", dane["nazwa"]) or len(dane["nazwa"].split()) > 3):
                return f"wzięte z tego, co akurat było na ekranie: „{k}”"
    return ""


def zastrzezenie(p: dict, zadanie: dict) -> str:
    """Czemu tej propozycji nie wolno zapisać; pusty napis, gdy wszystko się zgadza."""
    def napisy(x) -> bool:
        return isinstance(x, list) and all(isinstance(y, (str, int, float)) for y in x)
    kroki, parametry, wartosci, odpowiedz = p.get("kroki"), p.get("parametry") or [], p.get("wartosci") or [], p.get("odpowiedz") or ""
    if not (kroki and isinstance(kroki, list) and all(isinstance(k, str) for k in kroki) and len(kroki) <= NAJWIECEJ_KROKOW and p.get("nazwa") and isinstance(p["nazwa"], str) and
            isinstance(odpowiedz, str) and napisy(parametry) and napisy(wartosci)):
        return "brak kroków albo nazwy: niepełne kroki"
    parametry, wartosci = [str(x) for x in parametry], [str(x) for x in wartosci]
    for k in kroki:
        r = linie.rozbierz(k)
        if r is None or r[0] not in KROKI:
            return f"{'współrzędne' if r and 'x' in r[1] else 'nieznane kroki'}: „{k}”"
        if "albo" in r[1]:
            return f"kilka nazw w jednym kroku: „{k}”"
        if r[0] in STALE and MIEJSCE.search(k) or W_NAZWIE_SERWISU.search(r[1].get("adres", "")):
            return f"kroki zależne od słów: „{k}”"
    if linie.rozbierz(kroki[0])[0] == "sprawdz":
        return "zaczyna się od sprawdzenia"
    uzyte, znane = {int(n) for k in kroki for n in MIEJSCE.findall(k)}, set(range(1, len(parametry) + 1))
    if len(wartosci) != len(parametry) or (uzyte | {int(n) for n in MIEJSCE.findall(p["nazwa"] + odpowiedz)}) - znane:
        return "miejsca nie zgadzają się z parametrami"
    if any(_zawiera(t, w) for w in wartosci for t in (*kroki, p["nazwa"], odpowiedz)):
        return "zostały w niej dane użytkownika"
    if uzyte != znane:
        return "miejsca nie zgadzają się z parametrami"
    _, brak = _w_przebiegu(kroki, wartosci, zadanie)
    if brak:
        return f"nie było: „{brak}”"
    zrobione = [linie.rozbierz(k["linia"]) for k in zadanie["kroki"]]
    for k in kroki:
        nazwa, dane = krok(k, wartosci)
        if nazwa == "sprawdz" and (nazwa, dane) not in zrobione and not any(ocena(norm(n), norm(dane["nazwa"])) >= PEWNA for n in zadanie["nowe"]):
            return f"zmyślony dowód: „{k}”"
    return _na_stale(kroki, wartosci, zadanie) or ("tajne dane" if any(map(tajne, (*kroki, *parametry, p["nazwa"], odpowiedz))) else "")


def opis(zadania: list[dict], drogi: list[Droga], fakty: list[Fakt]) -> str:
    czesci = []
    for i, z in enumerate(zadania, 1):
        linie_z, gdzie = [f"Zadanie {i}", f"Użytkownik: „{z['polecenie']}”" + "".join(f", potem dodał: „{d}”" for d in z["dopowiedziane"])], None
        for k in z["kroki"]:
            tu = ", ".join(filter(None, (k["aplikacja"], k["strona"])))
            linie_z += ([f"[{tu}]"] if tu and tu != gdzie else []) + [k["linia"]]
            gdzie = tu
        if z.get("seria"):
            linie_z.append(f"(Te same kroki przeszły potem jeszcze {z['seria'] - 1} razy, za każdym razem z innymi danymi. Droga ma być dla jednej rzeczy, a to, co się zmieniało, jest miejscem na dane.)")
        linie_z.append("Po ostatniej akcji na ekranie pojawiło się: " + (", ".join(f"„{n[:80]}”" for n in z["nowe"]) or "nic nowego"))
        linie_z.append(f"Odpowiedź Owlhands: „{z['odpowiedz']}”")
        if z.get("dalej"):
            linie_z.append("Następne słowa użytkownika: " + ", ".join(f"„{d}”" for d in z["dalej"]))
        czesci.append("\n".join(linie_z))
    if drogi:
        czesci.append("Znane drogi:\n" + "\n".join(f"{d.numer}. {d.nazwa}{''.join(f' | {p}' for p in d.parametry)}: {' ; '.join(d.kroki)}" for d in drogi))
    if fakty:
        czesci.append("Znane fakty:\n" + "\n".join(f.tekst for f in fakty))
    return "\n\n".join(czesci)


def wczytaj_podzial(odp: str) -> set[int] | None:
    """Numery faktów tylko na teraz; None, gdy odpowiedzi nie da się odczytać."""
    m = re.search(r"\{.*\}", odp, re.S)
    try:
        lista = json.loads(m[0]).get("chwilowe") if m else None
    except ValueError:
        return None
    return {n for n in lista if isinstance(n, int)} if isinstance(lista, list) else None


def wczytaj(odp: str) -> list[dict] | None:
    """Lista z odpowiedzi modelu; None, gdy nie da się jej odczytać."""
    m = re.search(r"\[.*\]", odp, re.S)
    try:
        lista = json.loads(m[0]) if m else None
    except ValueError:
        return None
    return [x for x in lista if isinstance(x, dict)] if isinstance(lista, list) else None
