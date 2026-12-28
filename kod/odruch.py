"""Odruchy: polecenie, które Sowa już zna, robi się od razu, bez pytania modelu.

Rusza tylko wtedy, gdy niczego nie trzeba rozumieć: te same słowa co wcześniej albo znane zdanie z nową wartością w znanym miejscu,
droga sprawdzona, przy nauce uznana za łagodną, a w niej same kroki, które niczego nie wysyłają, nie kasują i nikogo nie zaczepiają.
Wszystko inne idzie do modelu jak zwykle. Gdy po drodze coś się nie zgodzi albo nie widać skutku, to samo zadanie przejmuje model.
"""

import os
import re
from dataclasses import dataclass

import linie
import nauka
import pamiec
import po_nazwie
import rece
import skroty
import tajemnice
from jezyk import wg
from nazwy import norm

WLACZONE = os.environ.get("SOWA_ODRUCHY", "1") != "0"
SLOW_W_WARTOSCI = 6
SLOW_ZAMKNIECIA = 2      # „zamknij kartę”; „zamknij kartę z pocztą” mówi, którą, a czy to ona stoi z przodu, musi zobaczyć model
WLASNYCH_SLOW = 3        # tyle słów o czymś musi mieć zdanie, w którym nowa treść idzie prosto do pola

# ---- słowa, których bez rozumienia nie da się wykonać ----
# Zaimki i nieokreślone: za każdym razem znaczą co innego, także w tym samym zdaniu.
ZAIMKI = re.compile(wg(pl=r"\b(?:go|ja|je|jego|jej|ich|im|mu|nim|nia|nich|nimi|niego|niej|nie|oba|obie|obu|tamt\w*|cos|cokolwiek|ktos|ktokolwiek|gdzies|gdziekolwiek|jakis|jakas|jakies|jakikolwiek|jakakolwiek|jakiekolwiek|nic|nikt)\b",
                       en=r"\b(?:it|its|itself|he|him|his|she|her|hers|they|them|their|theirs|both|either|neither|none|no|not|don|dont|never|some|any|\w*(?:some|any|every|no)(?:thing|one|body|where)|whatever|whoever|wherever|whichever|one|ones)\b",
                       es=r"\b(?:lo|le|les|ella|ellas|ellos|ello|se|ambos|ambas|ningun\w*|algun\w*|algo|alguien|nada|nadie|no|nunca|cualquier\w*|quienquiera|aquel\w*|"
                          r"\w+[aei]r(?:me|te|se|nos)?(?:lo|la|los|las|le|les)|\w{2,}(?:me|te|se)(?:lo|la|los|las)|"   # „abrirlo”, „mandaselo”; „cierrala” rozpoznaje dopiero lista, bo tak samo kończy się „pantalla”
                          r"(?:abre|cierra|pon|haz|borra|elimina|manda|envia|copia|pega|guarda|busca|muestra|quita|pausa|apaga|enciende|activa|desactiva|mueve|cambia|lee|escribe|sube|baja|usa|deja|pasa|trae|toma|di|da)(?:lo|la|los|las|le|les))\b"))
# Wskazanie palcem na ekran: przeszkadza tylko krokom, które zależą od tego, co na nim jest.
WSKAZUJE = re.compile(wg(pl=r"\b(?:to|ten|ta|te|tego|tej|tym|tych|tymi|tu|tutaj|tam|stad|stamtad)\b", en=r"\b(?:this|that|these|those|here|there)\b", es=r"\b(?:est[aeo]s?|es[aeo]s?|aqui|aca|ahi|alli|alla)\b"))
WSZEDZIE_TAK_SAMO = {"key", "menu", "uloz_okna", "otworz_aplikacje", "otworz_strone", "sprawdz"}
# „Następny” z przyciskiem „Następny” znaczy zawsze to samo, a z klikiem w „Faktura za prąd” tylko raz.
WZGLEDNE = re.compile(wg(pl=r"\b(now|kolejn|nastepn|poprzedn|aktualn|obecn|biezac|nieprzeczytan|zaznaczon|wybran|otwart)\w*",
                         en=r"\b(new|next|previous|prior|current|active|unread|selected|chosen|highlighted|opened)(?:er|est|ly)?\b", es=r"\b(nuev|siguient|proxim|anterior|actual|sin leer|no leid|seleccionad|elegid|marcad|abiert)(?:[oae]s?|es)?\b"))
# Kolejność na liście i czas.
ZALEZY = re.compile(wg(pl=r"\b(?:ostatni\w*|pierwsz\w*|drug\w*|trzec\w*|czwart\w*|piat\w*|"
                    r"inn[aeyi]\w*|losow\w*|dzis\w*|wczoraj\w*|przedwczoraj\w*|jutr\w*|pojutrz\w*|teraz|przed chwila|przedtem|wczesniej\w*|znow\w*|jeszcze raz|"
                    r"tak samo|tak jak|poniedzial\w*|wtor\w*|srod\w*|sobot\w*|niedziel\w*|godzin\w*|minut\w*|tydzien|tygodni\w*|miesiac\w*)\b",
                       en=r"\b(?:last|latest|first|second|third|fourth|fifth|other|another|different|random\w*|today\w*|tonight|yesterday\w*|tomorrow\w*|now|earlier|previously|recent\w*|again|once more|same|like before|"
                          r"(?:mon|tues|wednes|thurs|fri|satur|sun)days?|hours?|minutes?|weeks?|weekend|months?|years?|o clock)\b",
                       es=r"\b(?:ultim\w*|primer\w*|segund\w*|tercer\w*|cuart[oa]\w*|quint[oa]\w*|otr[oa]s?|distint\w*|diferent\w*|aleatori\w*|al azar|hoy|ayer|anteayer|antier|anoche|manana|ahora|antes|recien\w*|otra vez|de nuevo|nuevamente|vuelve a \w+[aei]r|"
                          r"mism[oa]s?|igual que|como antes|lunes|martes|miercoles|jueves|viernes|sabados?|domingos?|horas?|minutos?|semanas?|mes|meses|anos?)\b"))
NAJ = re.compile(wg(pl=r"\bnaj(?!lep)\w{3,}", en=r"\b(?:most|least|(?!(?:request|interest|pinterest|forest|contest|protest|suggest|digest|harvest|everest|budapest|bucharest|honest|modest)\b)\w{3,}est)\b",
                    es=r"\b(?:el|la|los|las|lo) (?:\w+ )?(?:mas|menos) \w{3,}|\b(?:mayor|menor|peor|maxim[oa]|minim[oa])(?:es|s)?\b"))
# W nowej wartości takie słowo znaczy, że to nie sama nazwa: zdanie ma dalszy ciąg, pyta albo mówi, gdzie i jak coś zrobić.
DALSZY_CIAG = wg(pl=set("i a oraz ale nie potem nastepnie pozniej tylko zeby ze bo gdy jesli jezeli albo lub czy tez jeszcze prosze od".split()),
                 en=set("and but or nor not then after afterwards later only so that because since when while until before if unless either also too still please from to".split()),
                 es=set("y e pero sino o u ni no luego despues entonces solo solamente para que porque pues cuando mientras hasta antes si tambien aun todavia favor desde".split()))
PYTA = wg(pl=set("co kto kogo komu czym kim jak jaki jaka jakie jakich jakim gdzie kiedy ile dlaczego czemu po czyj ktory ktora ktore ktorego skad dokad".split()),
          en=set("what who whom whose which where when why how is are was were does do did can could would should will".split()), es=set("que quien quienes cual cuales como donde adonde cuando cuanto cuanta cuantos cuantas porque cuyo cuya".split()))
NA_POCZATKU = wg(pl=set("na w we z ze do od dla o u po pod nad przy przez bez za przed miedzy jako".split()), en=set("on in into onto inside at with to from for about of off under over by near through without behind before after between as like".split()),
                 es=set("en a al con de del desde hacia hasta para por sobre bajo sin tras entre ante como segun contra dentro".split()))
MOJE = wg(pl=set("moj moja moje mojego mojej moim moich swoj swoja swoje swojego swojej swoim nasz nasza nasze mnie mi sobie siebie".split()), en=set("my mine your yours our ours me myself us i".split()),
          es=set("mi mis mio mia mios mias tu tus tuyo tuya su sus suyo suya nuestro nuestra nuestros nuestras me te nos yo conmigo".split()))
JAK = wg(pl=set("dalej wolniej szybciej glosniej ciszej ponownie szybko wolno powoli zaraz wiecej mniej lepiej razem osobno troche bardziej wszystko wszystkie wszystkich wszystkim kazdy kazda kazde".split()),
         en=set("further slower faster louder quieter again quickly fast slowly soon more less better together separately bit much lot all every each everyone everything way".split()),
         es=set("mas menos despacio lento rapido rapidamente fuerte nuevamente pronto enseguida mejor junto juntos juntas separado aparte poco mucho bastante todo toda todos todas cada".split()))
_ZAMYKA = wg(pl=r"zam(?:kn|yk)\w+", en=r"clos(?:e|ing)", es=r"cierr(?:a|e|es|en|ame|eme)|cerr(?:a|ar|ame|arme)")

# ---- skróty, które niczego nie zmieniają w treści ----
# Pojedyncze litery odpadają: w poczcie „e” archiwizuje, a „#” kasuje. Wycinanie, zaznaczanie całości i wklejanie też.
_STRZALKI = ("left", "right", "up", "down", "home", "end", "pageup", "pagedown")
LAGODNE_SKROTY = {frozenset(s.split("+")) for s in (
    "cmd+t cmd+l cmd+f cmd+n cmd+r cmd+g cmd+c cmd+h cmd+m cmd+, cmd+tab cmd+space cmd+[ cmd+] cmd+= cmd+shift+= cmd+- cmd+ctrl+f space tab shift+tab escape").split()}
LAGODNE_SKROTY |= {frozenset(("cmd", str(i))) for i in range(10)} | {frozenset((*m, s)) for s in _STRZALKI for m in ((), ("cmd",), ("alt",), ("ctrl",))}
W_ADRESIE = {frozenset(("cmd", z)) for z in "ltf"}   # po nich pisze się w pasku adresu albo w szukaniu
NOWE = frozenset(("cmd", "n"))


@dataclass(frozen=True)
class Odruch:
    numer: int
    wartosci: tuple[str, ...]
    wzor: str
    doslowny: bool      # to samo zdanie już kiedyś doprowadziło do tej drogi
    zamyka: bool = False   # „zamknij kartę”: bez „Sowa” i poza rozmową rozstrzyga model
    przewin: tuple | None = None   # samo przewijanie (skroty.py): kierunek i ile wysokości okna; drogi w pamięci do tego nie trzeba


def _skrot(tekst: str) -> frozenset:
    """Skrót bez względu na kolejność i pisownię klawiszy."""
    return frozenset(rece.nazwy_klawiszy(tekst))


def _slowa(zdanie: str) -> list[tuple[str, int, int]]:
    """Słowa po norm, każde ze swoim miejscem w oryginale: wartość ma zachować wielkie litery i ogonki."""
    return [(n, m.start(), m.end()) for m in re.finditer(r"\S+", zdanie) if any(z.isalnum() for z in m[0]) for n in norm(m[0]).split()]


def _podzialy(wzor: list[str], slowa: list[str], od: int = 0):
    """Wszystkie sposoby, na jakie zdanie pasuje do wzoru: dla każdego miejsca zakres słów."""
    if not wzor:
        if od == len(slowa):
            yield {}
        return
    m = pamiec.MIEJSCE.fullmatch(wzor[0])
    if m is None:
        if od < len(slowa) and slowa[od] == wzor[0]:
            yield from _podzialy(wzor[1:], slowa, od + 1)
        return
    for do in range(od + 1, min(len(slowa), od + SLOW_W_WARTOSCI) + 1):
        for reszta in _podzialy(wzor[1:], slowa, do):
            yield {int(m[1]): (od, do), **reszta}


def _wartosci(wzor: str, zdanie: str, slowa: list[tuple[str, int, int]]) -> tuple[str, ...] | None:
    """Wartości ze zdania, gdy pasuje do wzoru dokładnie na jeden sposób."""
    sposoby = _podzialy(wzor.split(), [n for n, _, _ in slowa])
    miejsca = next(sposoby, None)
    if miejsca is None or next(sposoby, None) is not None:
        return None
    return tuple(zdanie[slowa[od][1]:slowa[do - 1][2]].strip("„”\"'.,!?;: ") for _, (od, do) in sorted(miejsca.items()))


def lagodne(kroki: list[tuple[str, dict] | None]) -> bool:
    """Czy wszystkie te kroki wolno zrobić bez pytania kogokolwiek. W trakcie po_nazwie.py sprawdza to jeszcze raz na tym, co naprawdę jest na ekranie."""
    szukanie = na_tekst = False   # kursor jest w polu, w którym Enter tylko szuka; poprzedni krok otworzył miejsce na tekst
    for krok in kroki:
        if krok is None:
            return False
        nazwa, dane = krok
        if dane.get("pytaj"):
            return False
        if nazwa in ("klik_nazwa", "przelacz", "wpisz"):
            if po_nazwie.do_namyslu(dane["nazwa"]):
                return False
            szukanie, na_tekst = po_nazwie.szukanie(dane["nazwa"]), nazwa != "przelacz"
        elif nazwa == "menu":
            if any(po_nazwie.do_namyslu(n, dane["sciezka"][0]) for n in dane["sciezka"]):
                return False
            szukanie, na_tekst = False, True
        elif nazwa == "key":
            k = _skrot(dane["text"])
            if k == {"return"}:
                if not szukanie:
                    return False
                szukanie = na_tekst = False   # drugi Enter trafiłby już gdzie indziej
            elif k not in LAGODNE_SKROTY:
                return False
            else:
                szukanie = k in W_ADRESIE
                na_tekst = szukanie or k == NOWE
        elif nazwa in ("otworz_aplikacje", "otworz_strone", "uloz_okna"):
            if nazwa == "otworz_strone" and skroty.grozny_adres(dane["adres"]):
                return False
            szukanie = na_tekst = False
        elif nazwa == "type":
            if not na_tekst:
                return False   # poszłoby do dokumentu albo rozmowy, która akurat była otwarta
        elif nazwa != "sprawdz":
            return False
        tekst = dane.get("text", dane.get("tekst", "")) if nazwa in ("type", "wpisz") else ""
        if skroty.grozny_adres(skroty.wpisany_adres(tekst)):
            return False
        if "\n" in tekst:
            if not szukanie or "\n" in tekst[:-1]:
                return False
            szukanie = na_tekst = False
    return bool(kroki)


def _nowe_wartosci(o: Odruch, droga: pamiec.Droga) -> bool:
    """Czy wartości, których w tym zdaniu jeszcze nie było, są samymi nazwami, a nie dalszym ciągiem polecenia."""
    slowa = [norm(w).split() for w in o.wartosci]
    if any(not s or s[0] in NA_POCZATKU or WZGLEDNE.match(s[0]) or any(x in DALSZY_CIAG | PYTA | MOJE | JAK or WSKAZUJE.fullmatch(x) for x in s) for s in slowa):
        return False
    szukanie, wlasnych = False, len(pamiec.wlasne_slowa(o.wzor))
    for k in droga.kroki:
        nazwa, dane = linie.rozbierz(k) or ("", {})
        if nazwa in ("klik_nazwa", "wpisz"):
            szukanie = po_nazwie.szukanie(dane["nazwa"])
        elif nazwa == "key":
            szukanie = _skrot(dane["text"]) in W_ADRESIE
        if nazwa in ("type", "wpisz") and pamiec.MIEJSCE.search(dane.get("text", dane.get("tekst", ""))) and not szukanie and wlasnych < WLASNYCH_SLOW:
            return False   # „zapisz {1}”: „zapisz zmiany” to nie nowa notatka
    return True


def _zalezy_od_ekranu(zdanie: str, o: Odruch, droga: pamiec.Droga) -> bool:
    """Czy sens zdania zależy od tego, co akurat widać: „ten”, „następny”, „nowy”."""
    kroki = [r for k in droga.kroki if (r := linie.rozbierz(k))]
    if WSKAZUJE.search(zdanie) and any(n not in WSZEDZIE_TAK_SAMO for n, _ in kroki):
        return True
    wybierane = {int(i) for n, d in kroki if n not in ("type", "wpisz") for i in pamiec.MIEJSCE.findall(linie.zapisz(n, d))}
    wybierane |= {int(i) for n, d in kroki if n == "wpisz" for i in pamiec.MIEJSCE.findall(d["nazwa"])}
    slowa = " ".join([pamiec.MIEJSCE.sub(" ", o.wzor), *(norm(o.wartosci[i - 1]) for i in wybierane)])
    stale = norm(" ".join(pamiec.MIEJSCE.sub(" ", k) for k in droga.kroki))
    return any(n not in WSZEDZIE_TAK_SAMO | {"type"} for n, _ in kroki) and any(not re.search(rf"\b{m[1]}", stale) for m in WZGLEDNE.finditer(slowa))


def _o_zamkniecie(klucz: str) -> bool:
    """„Zamknij kartę”: prośba o jedno zamknięcie i o nic więcej."""
    s = klucz.split()
    return 2 <= len(s) <= SLOW_ZAMKNIECIA and re.fullmatch(_ZAMYKA, s[0]) is not None and not set(s) & (DALSZY_CIAG | PYTA) and not po_nazwie.do_namyslu(" ".join(s[1:]))


def _tylko_zamyka(kroki: list[str]) -> bool:
    """Jeden skrót, po którym da się wrócić (cmd+shift+t). Zamknięcie programu, menu i przycisk zostają modelowi: ich skutek zależy od tego, co widać."""
    r = [x for k in kroki if (x := linie.rozbierz(k)) is None or x[0] != "sprawdz"]
    return len(r) == 1 and r[0] is not None and r[0][0] == "key" and _skrot(r[0][1]["text"]) == {"cmd", "w"} and not r[0][1].get("repeat")


def znajdz(polecenie: str, baza: pamiec.Baza) -> Odruch | None:
    """Odruch na to zdanie albo None, gdy choć jedna rzecz wymaga zastanowienia."""
    slowa, klucz = _slowa(polecenie), pamiec.klucz(polecenie)
    n = " ".join(s for s, _, _ in slowa)
    zamyka = _o_zamkniecie(klucz)
    if not n or po_nazwie.do_namyslu(n) and not zamyka or any(w.search(n) for w in (ZAIMKI, ZALEZY, NAJ)) or tajemnice.zdanie_tajne(polecenie) or tajemnice.tajne(polecenie):
        return None
    odcisk, pasuja = baza.odcisk(polecenie), {}
    for z in baza.zdania():
        wartosci = _wartosci(z.wzor, polecenie, slowa) if "{" in z.wzor else () if z.wzor == n or klucz and z.klucz == klucz else None
        if wartosci is not None:
            pasuja[z.droga, tuple(map(norm, wartosci))] = Odruch(z.droga, wartosci, z.wzor, "{" not in z.wzor or odcisk in z.odciski, zamyka)
    znane = [o for o in pasuja.values() if o.doslowny] or list(pasuja.values())
    if len(znane) != 1:
        return None
    o, d = znane[0], baza.droga(znane[0].numer)
    if d is None or d.stan != pamiec.PEWNA or d.pudla or d.udane < (1 if o.doslowny else 2) or len(o.wartosci) != len(d.parametry):
        return None
    if zamyka:
        return o if _tylko_zamyka(d.kroki) else None
    if not d.lagodna or not o.doslowny and not _nowe_wartosci(o, d) or _zalezy_od_ekranu(n, o, d) or _zalezy_od_ekranu(o.wzor, o, d) or not lagodne([nauka.krok(k, list(o.wartosci)) for k in d.kroki]):
        return None
    return o
