"""Tablica: widget, który model pisze zwykłymi liniami, a użytkownik widzi go wiersz po wierszu, jeszcze w trakcie pisania.

    widget Rachunek
    | kwota = 148
    | suwak osoby 2..10 = 4: Osoby
    | # {kwota / osoby} zł (na osobę)

Narzędzie kosztowało otoczkę wywołania i często drugą turę, a rodzajów było pięć. Tu każda linia to od razu gotowy wiersz, a co w nim stanie, decyduje model.
Ten plik tylko rozbiera zapis na klocki i pilnuje wzorów. Liczy je notch, a numery, obrazy, kliknięcia i rozmowę z notchem prowadzi widgety.py.

Model pisze szybko, więc rozbiór jest wyrozumiały: czego nie rozpozna, zostaje zwykłym zdaniem. Uwagę dostaje tylko wtedy, gdy użytkownik zobaczyłby coś zepsutego.
"""

import re
import unicodedata
from dataclasses import dataclass, field

from jezyk import J, wg

KLOCKOW, WIERSZY, PUNKTOW, GUZIKOW, OPCJI = 4, 12, 24, 6, 6
# Tyle znaków najwyżej: dłuższy napis i tak nie ma się gdzie zmieścić, a ucięty po całym słowie dalej da się przeczytać.
NAJDLUZSZE = {"tekst": 300, "drobny": 160, "uwaga": 160, "punkt": 160, "pozycja": 80, "liczba": 40, "opis": 80, "nazwa": 60, "wartosc": 60, "napis": 40, "jednostka": 16, "x": 16}
KRESKI, MINUS = "-" + chr(8211) + chr(8212), chr(8722)   # w zakresie i na początku punktu model stawia raz dywiz, raz półpauzę
ZM = r"[^\W\d]\w*"
# „1,200” po angielsku i „1.200.000” po hiszpańsku to tysiące. Samo „1.200” po hiszpańsku zostaje ułamkiem, bo model częściej pisze tak kurs niż tysiąc dwieście.
_TYSIACE = wg(pl="", en=r"\d{1,3}(?:,\d{3})+(?![\d,])(?:\.\d+)?|", es=r"\d{1,3}(?:\.\d{3})+,\d+|\d{1,3}(?:\.\d{3}){2,}(?!\d)|")
LICZBA = rf"[-+{MINUS}]?\d+(?: \d{{3}}(?!\d))*(?:[.,]\d+)?" if J == "pl" else rf"[-+{MINUS}]?(?:{_TYSIACE}\d+(?: \d{{3}}(?!\d))*(?:[.,]\d+)?)"
# Umówiony zapis jest jeden („2..10”, „krok 5”), ale model pisze czasem słowami, a wtedy w języku rozmowy
ZAKRES = re.compile(rf"(?:\b{wg(pl='od', en='(?:od|from)', es='(?:od|de|desde)')}\s+)?({LICZBA})\s*%?\s*(?:\.{{2,}}|…|[{KRESKI}]|{wg(pl='do', en='(?:do|to)', es='(?:do|a|hasta)')}\b)\s*({LICZBA})", re.I)
KROK, ROWNE = re.compile(rf"\b(?:{wg(pl='co|krok', en='co|krok|every|step', es='co|krok|cada|paso')})\s*({LICZBA})", re.I), re.compile(rf"=\s*({LICZBA})")
_CUDZ = ' „”"' if J == "pl" else ' „“”"«»'
_KWOTA = re.compile(rf"([-+{MINUS}]?)([$€£])\s?((?:{_TYSIACE}\d+(?:[.,]\d+)?))")
WZOR = re.compile(r"\{\0*\}")   # w masce: wnętrze wzoru to same zera
NAPIS = re.compile("\"[^\"]*\"|'[^']*'|\x60[^\x60]*\x60")
STRZALKA = re.compile(rf"\s*(=>|[{KRESKI}]+>|→|⇒)\s*")
ZMIANA = re.compile(rf"{ZM}\s*(?:[-+*/]?=(?!=).+|\+\+|--)", re.S)
SLOWA = {"suwak": "suwak", "slider": "suwak", "licznik": "licznik", "stepper": "licznik", "przelacznik": "przelacznik", "switch": "przelacznik", "wybor": "wybor", "wykres": "wykres",
         "slupki": "slupki", "pierscien": "pierscien", "obraz": "obraz", "obrazek": "obraz", "zdjecie": "obraz"}
STEROWANE = ("suwak", "licznik", "przelacznik", "wybor")   # klocki, którymi użytkownik sam ustawia zmienną
TAK, NIE = {"tak", "true", "1", "on", "yes", "wl", "wlaczony", "wlaczone", "wlaczona"}, {"nie", "false", "0", "off", "no", "wyl", "wylaczony", "wylaczone", "wylaczona"}
TAK |= wg(pl=set(), en={"enabled"}, es={"si", "activado", "activada", "encendido", "encendida"})
NIE |= wg(pl=set(), en={"disabled"}, es={"desactivado", "desactivada", "apagado", "apagada"})
LOGICZNE = {"tak", "nie", "true", "false"} | wg(pl=set(), en={"yes", "no"}, es={"si", "no"})
# Nazwy, które notch zna sam: funkcje i stałe z Math, liczniki listy i to, co w JavaScripcie jest zawsze.
ZNANE = set("""abs acos acosh asin asinh atan atan2 atanh cbrt ceil clz32 cos cosh exp expm1 floor fround hypot imul log log10 log1p log2 max min pow random round sign sin sinh
sqrt tan tanh trunc E LN10 LN2 LOG10E LOG2E PI SQRT1_2 SQRT2 suma srednia zrobione wszystkie true false null undefined NaN Infinity Math Number String Boolean Array Object
Date JSON Intl parseInt parseFloat isNaN isFinite if else let const var return new typeof in of""".split())
NIE_MA = re.compile(rf"variable: ({ZM})|({ZM})['\"]? is not defined")   # tak o nieznanej nazwie mówi JavaScript, zależnie od silnika

# Linie, które linie.py rozpoznaje obok akcji. To zapowiedzi, jak plan: idą prosto do notcha i nie mają wyniku.
WZORY = [("widget", r"((?i:widget)(?!\w).*)"), ("wiersz", r"\|\s*(.*)"), ("ustaw", rf"(?i:ustaw)\s+({ZM})\s*=(?!=)\s*(.+)"), ("minutnik", r"((?i:minutnik)\s+.*\d.*)"),
         ("zdjecia", r"(?i:zdj[ęe]ci[ae])\s+((?:https?:/|~|file://)?/.+)")]


# ---------- napisy ----------
def bez(t: str) -> str:
    """Bez ogonków i wielkich liter: „Przełącznik” i „przelacznik” to to samo słowo."""
    return unicodedata.normalize("NFKD", t.lower().replace("ł", "l")).encode("ascii", "ignore").decode()


def _na_liczbe(t: str) -> int | float:
    t = t.replace(" ", "").replace(MINUS, "-")
    if _TYSIACE and re.fullmatch(rf"[-+]?(?:{_TYSIACE[:-1]})", t):
        t = t.replace(wg(pl="", en=",", es="."), "")
    v = float(t.replace(",", "."))
    return int(v) if v.is_integer() else v


def _waluta_za(t: str) -> str:
    """„$3.40” -> „3.40 $”, bo tak czytamy wszystkie liczby. Po polsku waluta i tak stoi za liczbą."""
    return t if J == "pl" else _KWOTA.sub(r"\1\3 \2", t)


def _koniec(t: str, i: int) -> int:
    """Gdzie zamyka się nawias albo cudzysłów, który otwiera się w miejscu i; -1, gdy nigdzie. Klamra w napisie wewnątrz wzoru niczego nie zamyka."""
    zamyka = {"{": "}", "[": "]"}.get(t[i])
    if zamyka is None:
        return next((k for k in range(i + 1, len(t)) if t[k] in {"„": "”“\"", "“": "”"}.get(t[i], t[i])), -1)
    glebokosc, k = 0, i
    while k < len(t):
        if t[k] in (t[i], zamyka):
            glebokosc += 1 if t[k] == t[i] else -1
            if not glebokosc:
                return k
        elif t[i] == "{" and t[k] in "\"'\x60„“":
            k = max(k, _koniec(t, k))
        k += 1
    return -1


def maska(t: str, otwiera: str = "{") -> str:
    """Napis tej samej długości, w którym wnętrza wzorów to same zera. Dwukropek, kreska ani nawias ze środka wzoru niczego wtedy nie dzielą."""
    w, i = "", 0
    while i < len(t):
        k = _koniec(t, i) if t[i] in otwiera and not (t[i] == '"' and t[max(0, i - 1):i].isalnum()) else -1   # 13" to cale, a nie cudzysłów
        w += t[i] if k < 0 else t[i] + "\0" * (k - i - 1) + t[k]
        i = max(i, k) + 1
    return w


def dziel(t: str) -> list[str]:
    """Komórki wiersza. Kreska we wzorze, w cudzysłowie i w przycisku zostaje w środku. Pusta komórka trzyma miejsce, na przykład nad nazwami w tabeli."""
    od, czesci = 0, []
    for k, z in enumerate(maska(t, '{["„“') + "|"):
        if z == "|":
            czesci.append(t[od:k].strip())
            od = k + 1
    while czesci and not czesci[-1]:   # Markdown zamyka wiersz kreską
        czesci.pop()
    return czesci


def wzory(t: str) -> tuple[list[str], bool]:
    """Wzory z napisu i czy jakaś klamra została bez pary."""
    m = maska(t)
    return [t[w.start() + 1:w.end() - 1] for w in WZOR.finditer(m)], re.search(r"[{}]", WZOR.sub("", m)) is not None


def widac(t: str) -> int:
    """Ile znaków napis zajmie na ekranie: wzór to kilka cyfr, choć w zapisie jest długi."""
    return len(WZOR.sub("0" * 5, maska(t)))


def _wzor(w: str) -> str:
    """Wzór liczy notch. Tu poprawiamy tylko to, co ręka pisze z przyzwyczajenia, a JavaScript rozumie inaczej albo wcale: „×”, potęgę, „tak”, „3,5”, drukarskie cudzysłowy."""
    w = re.sub("[„“”]", '"', w)
    napisy = iter(NAPIS.findall(w))
    for a, b in (("[×·]", "*"), ("÷", "/"), (MINUS, "-"), ("≤", "<="), ("≥", ">="), ("≠", "!="), (r"\^", "**"), (r"\btak\b", "true"), (r"\bnie\b", "false")):
        w = re.sub(a, b, w)
    if not re.search(r"\w\s*\(|\[", NAPIS.sub("", w)):   # w wywołaniu funkcji przecinek dzieli argumenty
        w = re.sub(r"(?<=\d),(?=\d)", ".", w)
    return NAPIS.sub(lambda m: next(napisy, m[0]), w)


def utnij(t: str, ile: int) -> str:
    """Za długi napis kończy się na całym słowie, a wzór nigdy nie zostaje przecięty."""
    if widac(t) <= ile:
        return t
    dlugosc = koniec = 0
    for s in re.finditer(r"\S+\s*", maska(t)):
        dlugosc += len(WZOR.sub("0" * 5, s[0]))
        if dlugosc > ile:
            break
        koniec = s.end()
    w = (t[:koniec] or t[:ile]).rstrip(" ,;:-")
    return w + ("**" if w.count("**") % 2 else "") + "…"


def _dywiz(t: str) -> str:
    """Zamiast długich myślników jest wszędzie dywiz, także w tym, co idzie do schowka."""
    return re.sub(f"[{KRESKI}]", "-", t)


def _n(t: str, pole: str) -> str:
    """Napis do klocka. Gwiazdki zna tylko zwykłe zdanie, gdzie indziej byłoby je widać."""
    t = " ".join(_dywiz(t.replace("\\n", " ")).split())
    od, w = 0, ""
    for a in WZOR.finditer(maska(t)):
        w += t[od:a.start()].replace("\x60", "") + "{" + _wzor(t[a.start() + 1:a.end() - 1]) + "}"
        od = a.end()
    w = (w + t[od:].replace("\x60", "")).strip()
    return utnij(w if pole == "tekst" and w.count("**") % 2 == 0 else w.replace("**", ""), NAJDLUZSZE[pole])


def _podpis(t: str) -> tuple[str, str]:
    """„37 zł (na osobę)” -> „37 zł” i „na osobę”. Nawiasy ze wzoru do podpisu nie należą."""
    m, glebokosc = maska(t), 0
    for k in range(len(m) - 1, 0, -1) if m.endswith(")") else ():
        glebokosc += (m[k] == ")") - (m[k] == "(")
        if not glebokosc:
            return t[:k].strip(), t[k + 1:-1].strip()
    return t, ""


# ---------- klocki ----------
def _udzial(t: str, przy_wartosci: bool = False) -> float | str | None:
    """„72%”, „0,72”, „3/12” i wzór jako miara od 0 do 1. Przy wartości sama liczba, na przykład „[1]”, miarą nie jest."""
    t = t.strip()
    m, w = maska(t), [_wzor(x if "?" in x else re.sub(r":\d+$", "", x)) for x in wzory(t)[0]]
    if re.fullmatch(r"\{\0+\}\s*%?", m):
        return "{(" + w[0] + ")/100}" if m.endswith("%") else "{" + w[0] + "}"
    if p := re.fullmatch(r"(\{\0+\}|\d+(?:[.,]\d+)?)\s*(?:/|z)\s*(\{\0+\}|\d+(?:[.,]\d+)?)", m):
        if w:
            a, b = (w.pop(0) if x[0] == "{" else str(_na_liczbe(x)) for x in p.groups())
            return "{(" + a + ")/(" + b + ")}"
        return round(min(1.0, _na_liczbe(p[1]) / (_na_liczbe(p[2]) or 1)), 4)
    if (p := re.fullmatch(rf"({LICZBA})\s*(%?)", t)) is None:
        return None
    v = _na_liczbe(p[1])
    if przy_wartosci and not p[2] and (isinstance(v, int) or v > 1):
        return None
    return round(min(1.0, max(0.0, v / 100 if p[2] or v > 1 else v)), 4)


def _pierscien(t: str) -> dict | None:
    t, opis = _podpis(t.strip(" :"))
    if (u := _udzial(t)) is None:   # podpis bez nawiasu, z jednej albo z drugiej strony
        miara = r"(?:\{\0+\}|\d+(?:[.,]\d+)?)\s*%?(?:\s*/\s*(?:\{\0+\}|\d+))?"
        if p := re.match(rf"({miara})[\s,:]+(?=\S)", maska(t)):
            u, opis = _udzial(t[:p.end(1)]), t[p.end():]
        elif p := re.search(rf"[\s:]+({miara})$", maska(t)):
            u, opis = _udzial(t[p.start(1):]), t[:p.start()]
    return None if u is None else {"pierscien": u, "opis": _n(opis, "opis")}


def _suwak(rodzaj: str, t: str) -> dict | None:
    """„osoby 2..10 co 2 = 4 zł: Osoby”. Kolejność bywa różna, więc szukamy części, a nie jednego wzorca."""
    if (m := re.match(rf"({ZM})\s*(.*)", t)) is None:
        return None
    zm, (przed, _, nazwa) = m[1], m[2].partition(":")
    if "=" not in przed and not ZAKRES.search(przed):   # „suwak osoby: 2..10 = 4”
        przed, nazwa = nazwa, ""
    if J != "pl" and (w := _KWOTA.search(przed)):   # „$2.50..$5.50 = $3.40”
        przed = _KWOTA.sub(r"\1\3", przed) + " " + w[2]
    zakres, teraz = ZAKRES.search(przed), ROWNE.search(przed)
    if zakres is None and teraz is None:
        return None
    od, do = sorted(map(_na_liczbe, zakres.groups())) if zakres else (0, max(99 if rodzaj == "licznik" else 10, 2 * _na_liczbe(teraz[1])))
    if od == do:
        return None
    wartosc, reszta = min(do, max(od, _na_liczbe(teraz[1]))) if teraz else od, przed[zakres.end():] if zakres else przed
    krok, miejsca = _na_liczbe(k[1]) if (k := KROK.search(reszta)) else 0, max(len(str(v).partition(".")[2]) for v in (od, do, wartosc))
    jednostka = " ".join(dict.fromkeys(ROWNE.sub(" ", KROK.sub(" ", reszta)).replace("=", " ").strip(" ,;()").split()))
    nazwa = nazwa.strip(_CUDZ) or ROWNE.sub(" ", przed[:zakres.start()] if zakres else "").strip(_CUDZ + ',') or zm.replace("_", " ").capitalize()
    return {rodzaj: zm, "od": od, "do": do, "krok": krok if krok > 0 else round(0.1 ** miejsca, miejsca) if miejsca else 1, "wartosc": wartosc,
            "jednostka": _n(jednostka, "jednostka"), "nazwa": _n(nazwa, "nazwa")}


def _przelacznik(t: str) -> dict | None:
    m = re.fullmatch(rf"({ZM})\s*(?:=\s*([^\s:]+))?\s*(?::\s*(.+))?", t)
    if m is None or not (m[2] or m[3]) or m[2] and bez(m[2]) not in TAK | NIE:
        return None
    return {"przelacznik": m[1], "wartosc": bez(m[2] or "") in TAK, "nazwa": _n(m[3] or m[1].replace("_", " ").capitalize(), "nazwa")}


def _wybor(t: str) -> dict | None:
    """„rozmiar = M: S / M / L”, także z nazwą przed opcjami i z opcjami przed wartością, jak w suwaku."""
    if m := re.fullmatch(rf"({ZM})(?:\s*:)?\s+([^\s:=][^:=]*[/;,][^:=]+?)\s*(?:=\s*([^:]+?))?\s*(?::\s*(.+))?", t):
        zm, reszta, teraz, nazwa = m.groups()
    elif m := re.fullmatch(rf"({ZM})\s*(?:=\s*([^:]*?))?\s*:\s*(.+)", t):
        zm, teraz, (nazwa, _, reszta) = m[1], m[2], m[3].rpartition(": ")
    else:
        return None
    opcje = next((o for r in (r"\s+/\s+", r"\s*[/;]\s*", r"\s*,\s*") if len(o := [x.strip(_CUDZ) for x in re.split(r, reszta) if x.strip()]) > 1), [])
    if len(opcje) < 2:
        return None
    teraz = bez((teraz or next((x for x in opcje if "*" in x), "")).strip(_CUDZ + '*'))   # „S / **M** / L”
    opcje = [_n(x.replace("*", ""), "napis") for x in opcje]
    return {"wybor": zm, "opcje": opcje, "wartosc": next((o for o in opcje if bez(o) == teraz), opcje[0]), "nazwa": _n(nazwa or "", "nazwa")}


def _dane(rodzaj: str, t: str) -> dict | None:
    """„°C: pn 3, wt 5”: jednostka, dwukropek i pary, w których ostatnie słowo to liczba. „12:00 3,5” też jest parą, a jego dwukropek jednostki nie kończy."""
    jednostka, t = "", t.strip()
    if (m := re.match(r"([^:;,]*):\s*(?=\S)", t)) and not re.search(r"(?<!\S)\d{1,2}:\d\d(?!\d)", t[:m.end() + 2]):
        jednostka, t = m[1].strip(), t[m.end():]
    pary = []
    for c in [c for c in t.split(";") if c.strip()] if ";" in t else re.split(r",\s+|,(?=[^\W\d])", t):
        p = re.fullmatch(rf"(?:(.*?)[\s:=(]+)?([-+{MINUS}]?(?:{_TYSIACE}\d+(?:[.,]\d+)?))\)?\s*([^\s\d].{{0,7}})?", _waluta_za(c.replace("*", "").strip()))
        if p is None:
            return None
        pary.append([(p[1] or "").strip(_CUDZ), p[2], "**" in c])
        jednostka = (p[3] or "").strip() if J != "pl" and p[3] else jednostka or (p[3] or "").strip()   # „Price: Jan $100” to tytuł, a nie jednostka
    # „sty 1 200, lut 900” to tysiące, a „tydzień 1 200, tydzień 2 250” to numery: po złączeniu podpisy muszą zostać różne
    razem = [[x[:g.start()], g[0].strip() + y, w] if (g := re.search(r"(?<=\D)\s\d{1,3}$", x)) and re.match(r"\d{3}(?!\d)", y) else [x, y, w] for x, y, w in pary]
    pary = razem if len({x for x, _, _ in razem}) == len(razem) else pary
    if len(pary) < (2 if rodzaj == "wykres" else 1):
        return None
    pary = pary[::-1][::-(-len(pary) // PUNKTOW)][::-1]   # za gęste dane rzedną równo, a ostatni punkt zostaje
    wybrany = next((i for i, p in enumerate(pary) if p[2]), None)
    return {rodzaj: [{"x": _n(x, "x"), "y": _na_liczbe(y)} for x, y, _ in pary], "jednostka": _n(jednostka, "jednostka"), **({"wybrany": wybrany} if wybrany is not None else {})}


def _obraz(t: str) -> dict | None:
    t, opis = _podpis(t.strip(" :")) if re.search(r"\s\([^()]*\)$", t) else (t.strip(" :"), "")
    t = t.strip(_CUDZ + '<>')
    return {"obraz": t.removeprefix("file://"), "opis": _n(opis, "opis")} if re.match(r"https?://\S+$|file:///|~?/", t, re.I) else None


def _zmienna(nazwa: str, t: str) -> dict:
    """Niewidoczna: „kwota = 148”, „rozmiar = "M"” albo wzór „razem = kwota * osoby”."""
    if m := re.fullmatch(rf"({LICZBA})\s*(?:[^\w\s(){{}}+*/<>=?:.,&|!-]?[^\W\d_]*)", _waluta_za(t)):   # jednostka nic tu nie znaczy
        return {"zmienna": nazwa, "wartosc": _na_liczbe(m[1])}
    if bez(t) in LOGICZNE:
        return {"zmienna": nazwa, "wartosc": bez(t) in TAK}
    if m := re.fullmatch("[„“«\"']([^„“”«»\"']*)[”“»\"']", t):
        return {"zmienna": nazwa, "wartosc": m[1]}
    if re.fullmatch(r"\d{1,2}:\d\d|\d{4}-\d\d-\d\d", t):
        return {"zmienna": nazwa, "wartosc": t}
    return {"zmienna": nazwa, "wzor": _wzor(t[1:-1] if WZOR.fullmatch(maska(t)) else t)}


def _przycisk(t: str, strona: str = "") -> dict | None:
    """„Jutro”, „Jutro -> pokaż pogodę na jutro”, „+1 => ile += 1”. Strzałki bywają pomylone, więc o tym, czy to zmiana zmiennej, decyduje to, co za nimi stoi."""
    napis, strzalka, co = (STRZALKA.split(t.strip(), maxsplit=1) + ["", ""])[:3]
    if not (napis := _n(napis.strip(_CUDZ), "napis")):
        return None
    if m := re.fullmatch("[„“«\"]([^„“”«»\"]*)[”“»\"]", co):
        co = m[1]
    co = _dywiz(re.sub(rf"^(?i:ustaw)\s+(?={ZM}\s*=)", "", co))
    if ZMIANA.fullmatch(co) or strzalka == "=>" and re.search(r"=|\+\+|--", co):
        return {"napis": napis, "akcja": _wzor(co)}
    return {"napis": napis, "polecenie": f"otwórz {strona}" if strona else co[:2000] or napis}


def _przyciski(t: str) -> list[dict]:
    """Przyciski i to, co stoi między nimi. Pusta lista: w tej komórce nie ma przycisku."""
    od, wynik = 0, []
    for p in re.finditer(r"\[(\0*)\](?:\((https?://[^\s()]+)\))?", maska(t, "{[")):   # „[Strona](https://…)” to nawyk z Markdownu
        k = _przycisk(t[p.start(1):p.end(1)], p[2] or "")
        przed = t[od:p.start()].strip(" ,;")
        if k is None or przed and re.fullmatch(r"\d+", k["napis"]):   # „zdanie [1]” to przypis
            return []
        wynik += (klocki(przed) if przed else []) + [{"przyciski": [k]}]
        od = p.end()
    return wynik + (klocki(po) if wynik and (po := t[od:].strip(" ,;")) else [])


def _para(t: str) -> dict | None:
    """„Rano: 2°” i „Rano: 2° [20%]”. Długie zdanie z dwukropkiem zostaje zdaniem, bo obok nazwy by się nie zmieściło."""
    m, udzial = maska(t, "{["), None
    if (k := re.search(r"\s*\[\0+\]$", m)) and (udzial := _udzial(t[k.start():].strip()[1:-1], przy_wartosci=True)) is not None:
        t, m = t[:k.start()], m[:k.start()]
    dwukropek = re.search(r":\s", m) or re.search(r"(?<=[^\W\d_)*]):(?=[^\s/:])", m)
    if "[" in m or dwukropek is None:
        return None
    nazwa, wartosc = _n(t[:dwukropek.start()], "nazwa"), _n(t[dwukropek.end():], "wartosc")
    if not nazwa or not wartosc or udzial is None and (widac(nazwa + wartosc) > 60 or len(maska(wartosc).split()) > 7 or wartosc.endswith("…")):
        return None
    return {"nazwa": nazwa, "wartosc": wartosc, **({"udzial": udzial} if udzial is not None else {})}


def klocki(t: str) -> list[dict]:
    """Co stoi w jednej komórce: zwykle jeden klocek, a „Mleko: 2 zł [Usuń]” to wartość i przycisk obok niej."""
    t = " ".join(t.split())
    if re.fullmatch(rf"[{KRESKI}_=*]{{2,}}", t):
        return [{"kreska": True}]
    if m := re.fullmatch(rf"(?:[{KRESKI}*•]\s*)?\[\s*([xX✓✔]?)\s*\]\s*([^\s(].*)", t):
        return [{"pozycja": _n(m[2], "pozycja"), "z": bool(m[1])}]
    if (m := re.fullmatch(r"!\[([^\]]*)\]\((\S+)\)", t)) and (k := _obraz(m[2])):
        return [k | {"opis": _n(m[1], "opis")}]
    if m := re.fullmatch(r"~(?!\d)\s*(.+)", t):   # „~5 km” to „około”
        return [{"drobny": _n(m[1], "drobny")}]
    if m := re.fullmatch(r"!+\s*([^\s!].*)", t):
        return [{"uwaga": _n(m[1], "uwaga")}]
    if m := re.fullmatch(rf"(#+)(?:\s+|(?=[\d{{+{MINUS}-]))(.+)", t):
        liczba, opis = _podpis(m[2])
        if len(m[1]) > 1 or widac(liczba) > NAJDLUZSZE["liczba"]:   # nagłówek z Markdownu, a nie duża liczba
            return [{"tekst": f"**{_n(m[2], 'drobny')}**"}]
        return [{"liczba": _n(liczba, "liczba"), "opis": _n(opis, "opis")}]
    if m := re.fullmatch(rf"[{KRESKI}*•]\s+(.+)", t):
        return m[1].startswith("[") and _przyciski(m[1]) or [{"punkt": _n(m[1], "punkt")}]
    if (m := re.match(r"[^\W\d_]+", t)) and (rodzaj := SLOWA.get(bez(m[0]))):
        reszta = t[m.end():].strip()
        inne = {"przelacznik": _przelacznik, "wybor": _wybor, "pierscien": _pierscien, "obraz": _obraz}
        if k := inne[rodzaj](reszta) if rodzaj in inne else (_dane if rodzaj in ("wykres", "slupki") else _suwak)(rodzaj, reszta):
            return [k]
    if m := re.fullmatch(rf"({ZM})\s*=(?![=>])\s*(.+)", t):
        return [_zmienna(m[1], m[2])]
    if k := _para(t):
        return [k]
    return _przyciski(t) or [{"tekst": _n(t, "tekst")}]


def wiersze(t: str) -> list[list[dict]]:
    """Jedna linia modelu to zwykle jeden wiersz. Czego jest w niej za dużo, schodzi do następnego, żeby nic nie przepadło."""
    komorki, k = dziel(t), []
    if len(komorki) > 1 and all(re.fullmatch(r"(?::?-+:?)?", c) for c in komorki):   # kreska pod nagłówkiem tabeli z Markdownu
        return []
    for q in (q for c in komorki for q in klocki(c)):
        if "przyciski" in q and k and "przyciski" in k[-1] and len(k[-1]["przyciski"]) < GUZIKOW:
            k[-1]["przyciski"] += q["przyciski"]
        else:
            k.append(q)
    return [k[i:i + KLOCKOW] for i in range(0, len(k), KLOCKOW)]


# ---------- linie ----------
def minutnik(t: str) -> tuple[int, str] | None:
    """„10 min Makaron”, „1:30”, „1 h 20 min”, „45 s Jajka”, sama liczba to minuty: ile sekund i jak się nazywa."""
    t = reszta = " ".join(t.split())
    sekundy = 0.0
    if m := re.match(r"(\d+):(\d\d)(?::(\d\d))?(?![\d:])", t):
        a, b, c = int(m[1]), int(m[2]), m[3]
        sekundy, reszta = a * 3600 + b * 60 + int(c) if c else a * 60 + b, t[m.end():]
    else:
        while m := re.match(r"\s*(?:(?:i|and|y)\s+)?(\d+(?:[.,]\d+)?)\s*(godz\w*|h|hours?|hrs?|horas?|min\w*|m|sek\w*|sec\w*|seg\w*|s)(?!\w)\.?", reszta, re.I):
            sekundy += _na_liczbe(m[1]) * {"g": 3600, "h": 3600, "m": 60, "s": 1}[m[2][0].lower()]
            reszta = reszta[m.end():]
        if not sekundy and (m := re.match(r"(\d+)(?![\w.,:])", t)):
            sekundy, reszta = int(m[1]) * 60, t[m.end():]
    if not sekundy:   # „minutnik Makaron 10 min”
        m = re.match(r"(\D+?)[\s:,]+(\d.*)$", t)
        w = minutnik(m[2]) if m else None
        return (w[0], m[1].strip(_CUDZ)) if w and not w[1] else None
    return round(sekundy), utnij(reszta.strip(f' .:,{_CUDZ}{KRESKI}'), NAJDLUZSZE["nazwa"])


def linia(nazwa: str, g: tuple) -> tuple[str, dict] | None:
    """Dane z linii rozpoznanej wzorem z WZORY; None, gdy to jednak zwykłe zdanie."""
    if nazwa in ("widget", "minutnik"):
        if g[0][0].isupper() and g[0].rstrip().endswith((".", "!")):   # „Minutnik odlicza 10 minut.”, „Widget już wisi.”
            return None
        tresc = g[0][len(nazwa):].strip(" :")
        if nazwa == "minutnik":
            return (nazwa, dict(zip(("sekundy", "tytul"), w))) if (w := minutnik(tresc)) else None
        kreska = (maska(tresc, '{["„“') + "|").index("|")   # pierwszy wiersz bywa w tej samej linii co tytuł
        tytul, wiersz = _n(tresc[:kreska].strip(_CUDZ + ':.#*'), "nazwa"), tresc[kreska + 1:].strip()
        if wzory(tytul)[0]:   # w tytule notch nie liczy, więc taki napis staje w pierwszym wierszu
            tytul, wiersz = "", f"**{tytul}** | {wiersz}".rstrip(" |")
        return nazwa, {"tytul": tytul, "tekst": wiersz}
    if nazwa == "zdjecia":
        obrazy = [_obraz(c) for c in dziel(g[0])]
        return (nazwa, {"zdjecia": [{"plik": o["obraz"], "opis": o["opis"]} for o in obrazy]}) if all(obrazy) else None
    return nazwa, {"tekst": g[0].strip()[:4000]} if nazwa == "wiersz" else {"nazwa": g[0], "wartosc": g[1].strip()}


# ---------- jedna tablica ----------
def _napisy(q) -> list[tuple[str, bool]]:
    """Wszystko, co w klocku może mieć wzór: (napis, czy cały jest wzorem)."""
    if isinstance(q, list):
        return [n for x in q for n in _napisy(x)]
    if not isinstance(q, dict):
        return [(q, False)] if isinstance(q, str) else []
    return [n for k, v in q.items() if k not in (*STEROWANE, "zmienna", "obraz") for n in ([(v, True)] if k in ("wzor", "akcja") else _napisy(v))]


def nazwy(wzor: str) -> set[str]:
    """Nazwy, z których korzysta wzór. Funkcja ze strzałką ma własne, więc jej nie oceniamy: zrobi to notch."""
    return set() if "=>" in wzor else set(re.findall(rf"(?<![\w.$]){ZM}", NAPIS.sub("0", wzor))) - ZNANE


def slownie(v) -> str:
    return ("tak" if v else "nie") if isinstance(v, bool) else f"{v:.10g}".replace(".", ",") if isinstance(v, (int, float)) else str(v)


@dataclass
class Tablica:
    """To, co wisi w notchu, i to, co model o tym wie. Numer wiersza to jego miejsce na liście, więc żadnego z niej nie wyjmujemy."""
    nr: int
    tytul: str = ""
    wiersze: list[list[dict]] = field(default_factory=list)
    zapis: dict = field(default_factory=dict)   # zmienna -> z czym napisał ją model; None: liczy ją wzór
    nowe: list = field(default_factory=list)    # wiersze, których wzorów nikt jeszcze nie sprawdził
    bledy: list[tuple[str, str]] = field(default_factory=list)   # z notcha, zanim model skończył pisać
    zgloszone: set[str] = field(default_factory=set)             # wzory, o których model już wie
    od_nowa: bool = False                       # linia „widget” z tym samym tytułem: następny wiersz zastąpi wszystkie poprzednie
    za_duzo: bool = False
    pisze: bool = True
    autor: object = None                        # zadanie, które teraz tu pisze: poprzednie, przerwane, nie może go zamknąć

    @property
    def gdzie(self) -> str:
        return f"w widgecie „{self.tytul}”" if self.tytul else "w widgecie"

    @property
    def ma_wzory(self) -> bool:
        return any(caly or wzory(n)[0] for n, caly in _napisy(self.wiersze))

    def dodaj(self, nowe: list[list[dict]]) -> tuple[list[list[dict]], dict]:
        """Wiersze, które się zmieściły, i zmienne, którym model dał inną wartość niż poprzednio: to, co ustawił użytkownik, zostaje, póki model sam tego nie zmieni."""
        zmienione = {}
        if nowe and self.od_nowa:
            self.wiersze, self.nowe, self.bledy, self.od_nowa = [], [], [], False
            self.zgloszone.clear()
        mieszcza_sie, wolne = [], WIERSZY - sum(any("zmienna" not in q for q in w) for w in self.wiersze)
        for w in nowe:
            wolne -= any("zmienna" not in q for q in w)   # samych zmiennych nie widać, więc miejsca nie zajmują
            if wolne < 0:
                self.za_duzo = True
                break
            mieszcza_sie.append(w)
        for q in (q for w in mieszcza_sie for q in w):
            if (nazwa := next((q[r] for r in (*STEROWANE, "zmienna") if r in q), None)) is None:
                continue
            if re.fullmatch(r"[^\W\d][\w ]*", q.get("wzor", "")) and not nazwy(q["wzor"]) & self.zapis.keys():   # „miasto = Kraków”
                q["wartosc"] = q.pop("wzor")
            wartosc = q.get("wartosc")
            if wartosc is not None and self.zapis.get(nazwa, wartosc) != wartosc:
                zmienione[nazwa] = wartosc
            self.zapis[nazwa] = wartosc
        self.wiersze += mieszcza_sie
        self.nowe += mieszcza_sie
        return mieszcza_sie, zmienione

    def sprawdz(self) -> list[str]:
        """Uwagi do nowych wierszy. Dopiero na koniec wiadomości, bo suwak bywa napisany niżej niż wzór, który z niego korzysta."""
        uwagi = [f"Widget mieści {WIERSZY} wierszy, dalszych nie widać: zmieść to w mniejszej liczbie, po kilka klocków obok siebie."] if self.za_duzo else []
        nowe, bledy, self.nowe, self.bledy, self.za_duzo = self.nowe, self.bledy, [], [], False
        uwagi += [f"Wybór „{q['wybor']}” mieści {OPCJI} opcji, dalszych nie widać." for w in nowe for q in w if len(q.get("opcje", ())) > OPCJI]
        for napis, caly in [(self.tytul, False), *_napisy(nowe)]:
            lista, bez_pary = ([napis], False) if caly else wzory(napis)
            if bez_pary:
                uwagi.append(f"Klamra bez pary w „{napis}”.")
            for w in lista:
                if (obce := sorted(nazwy(w) - self.zapis.keys())) and w not in self.zgloszone:
                    self.zgloszone.add(w)
                    uwagi.append(f"Wzór „{w}” używa nazwy, której nie ma: {', '.join(obce)}. Są: {', '.join(self.zapis) or 'żadne'}.")
        return uwagi + [u for b in bledy if (u := self.zly_wzor(*b))]

    def zly_wzor(self, blad: str, wzor: str) -> str:
        """Uwaga o błędzie z notcha; bez wzoru, gdy wiersze nie zmieściły się na wysokość. Pusta, gdy model już o tym wie albo gdy brakująca nazwa zdążyła się pojawić."""
        m, z_listy = NIE_MA.search(blad), {"zrobione", "wszystkie"} if any("pozycja" in q for w in self.wiersze for q in w) else set()
        if wzor in self.zgloszone or m and (m[1] or m[2]) in self.zapis.keys() | z_listy:
            return ""
        self.zgloszone.add(wzor)
        return (f"Wzór „{wzor}” się nie liczy: " if wzor else "") + blad.rstrip(".") + "."

    def ustaw(self, nazwa: str, wartosc: str) -> tuple:
        """Linia „ustaw” jako (zmienna, wartość) w postaci, którą zna klocek. ValueError niesie uwagę dla modelu."""
        nazwa = nazwa if nazwa in self.zapis else next((n for n in self.zapis if bez(n) == bez(nazwa)), nazwa)
        if self.zapis.get(nazwa) is None:
            raise ValueError(f"{nazwa} liczy się ze wzoru: zmień to, z czego się liczy." if nazwa in self.zapis else
                             f"Nie ma {self.gdzie} zmiennej {nazwa}. Są: {', '.join(self.zapis) or 'żadne'}.")
        q, tekst = next((q for w in reversed(self.wiersze) for q in w if any(q.get(r) == nazwa for r in STEROWANE)), {}), wartosc.strip(_CUDZ)
        if "wybor" in q:
            wartosc = next((o for o in q["opcje"] if bez(o) == bez(tekst)), None)
        elif "przelacznik" in q or isinstance(self.zapis[nazwa], bool):
            wartosc = bez(tekst) in TAK if bez(tekst) in TAK | NIE else None
        elif m := re.match(LICZBA, tekst):
            wartosc = min(q["do"], max(q["od"], _na_liczbe(m[0]))) if q else _na_liczbe(m[0])
        else:
            wartosc = tekst if isinstance(self.zapis[nazwa], str) else None
        if wartosc is None:
            raise ValueError(f"{nazwa} nie może mieć wartości „{tekst}”.")
        self.zapis[nazwa] = wartosc
        return nazwa, wartosc

    def opis_stanu(self, stan: dict, odhaczone: list, zostaje: list) -> str:
        """Co użytkownik zrobił w widgecie, dla modelu. Zmiennych, których nie ruszył i których nie ma czym ruszyć, nie powtarzamy: model sam je napisał."""
        reczne = {q[r] for w in self.wiersze for q in w for r in STEROWANE if r in q}
        ustawil = [f"{n} {slownie(v)}" for n, v in stan.items() if n in reczne or n not in self.zapis or self.zapis[n] is not None and v != self.zapis[n]]
        zdania = [f"użytkownik ustawił: {', '.join(ustawil)}."] if ustawil else []
        if odhaczone or zostaje:
            zdania.append(f"{'Odhaczone' if zdania else 'użytkownik odhaczył'}: {', '.join(map(str, odhaczone)) or 'nic'}. Zostaje: {', '.join(map(str, zostaje)) or 'nic'}.")
        return f"[Program: {self.gdzie} {' '.join(zdania)}]" if zdania else ""
