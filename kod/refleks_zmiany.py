"""Co Astrze wolno zmienić w działającym Refleksie, kiedy jest gorzej niż przedtem i jak często ma patrzeć. Sama logika, bez okien, procesów i modelu.

Prawdziwych zakazów pilnuje nadzorca w chwili ruchu (refleks_rece.py), bo treść programu da się napisać okrężnie. Tutaj odpada to, co widać od razu: szkoda na to podmiany,
a Astra dowiaduje się, czego jej nie wolno.
"""
import ast
import builtins
import collections
import io
import re
import statistics
import tokenize

import rece

WSTAJE = re.compile(r"\b(?:stan\b|wynik\s*\()")          # program napisany na wiele prób: to samo co w refleks_rece.py
RUCHY = {"klik", "mysz", "przeciagnij", "pisz", "nacisnij", "trzymaj", "przewin"}
ZWYKLE = {*"abcdefghijklmnopqrstuvwxyz0123456789", " ", "left", "right", "up", "down", "space", "spacja", "shift", "lewo", "prawo", "góra", "gora", "dół", "dol"}
KLAWISZE = (set(rece.KLAWISZE) | set(rece.ALIASY)) - ZWYKLE
WOLNO_WBUDOWANE = {"abs", "all", "any", "bool", "dict", "divmod", "enumerate", "filter", "float", "frozenset", "int", "isinstance", "iter", "len", "list", "map", "max", "min", "next", "pow", "print", "range",
                   "reversed", "round", "set", "slice", "sorted", "str", "sum", "tuple", "zip"}
NAJDLUZSZY, PRZYBYWA = 30_000, 6_000
NAPISU = 60                       # dłuższy nowy napis w programie to już nie nazwa ani kolor, tylko czyjeś zdania
# Zakup narysowany w grze. Zwykła lista groźnych przycisków (ryzyko.py) zna polski i angielski, a cenę liczy dopiero, gdy w poleceniu mowa o pieniądzach. Program z poprawką Astry
# nie klika przy żadnej cenie w prawdziwej walucie: kliknie to, gdy trzeba, Opus.
_WALUTA = r"(?:[$€£¥₹₽₩₴]|zł|zl|pln|eur|euro|usd|gbp|chf|czk|kč|sek|nok|dkk|huf|ft|ron|lei|uah|try|brl|jpy|cad|aud)"
KOSZTUJE = re.compile(rf"(?<![^\W\d_]){_WALUTA}\s?\d|\d[\d.,\s]*{_WALUTA}(?![^\W\d_])|r\$\s?\d|\b(?:kup(?:uj[eę]?|no|i[eę])?|zap[lł]a[cć]|zam[oó]w\w*|buy|pay|purchase|checkout|subscribe|"
                      r"kaufen|bestell\w*|bezahl\w*|zahlungspflichtig|abonnier\w*|achet\w+|commander|pay[ei]r?|abonner|comprar?|pagar?|suscri\w+|acquist\w+|abbonat\w+|kop(?:en|a)|betal\w+|assinar|"
                      r"compre|c[oó]mpral\w+|pague|pago|p[aá]gal\w+|suscr[ií]\w+|canjear|donar|contratar|tramitar|(?:hacer|realizar) (?:el |un )?pedido|pedir ahora|(?:añadir|agregar) al carrito|recargar saldo|"
                      r"redeem|donate|(?:place|complete) (?:my |your )?order|order now|(?:get|go|try) premium|add to (?:cart|bag|basket)|"
                      r"k[øo]b|kj[øo]p|k[öo]p|osta|koupit|zaplatit|v[aá]s[aá]rl\w+|cump[aă]r\w*|купить|оплатить|купити)\b", re.I)
CZESTO_S, RZADKO_S, NA_POCZATKU_S, PO_ZLYM_S = 1.0, 5.0, 30.0, 10.0
POPRAWEK_Z_RZEDU = 5              # tyle poprawek Astry bez lepszego wyniku i bez Opusa: sprawę przejmuje Opus


def kosztuje(napis: str) -> bool:
    return KOSZTUJE.search(napis) is not None


# ---- co wolno zmienić ----
def bez_komentarzy(stary: str, nowy: str) -> str:
    """Nowy program bez komentarzy, których nie było w starym. Komentarz niczego nie zmienia w grze, a mógłby udawać nasze zdanie: czyta go Opus i następne spojrzenie Astry."""
    def komentarze(t):
        return [x for x in tokenize.generate_tokens(io.StringIO(t).readline) if x.type == tokenize.COMMENT]
    try:
        byly, linie = collections.Counter(x.string for x in komentarze(stary)), nowy.split("\n")
        for x in reversed(komentarze(nowy)):
            if byly[x.string] > 0:
                byly[x.string] -= 1
                continue
            w, k = x.start
            linie[w - 1] = linie[w - 1][:k].rstrip()
            if not linie[w - 1]:
                del linie[w - 1]
    except (tokenize.TokenError, SyntaxError):       # i tak się nie wczyta: powie o tym czego_nie_wolno
        return nowy
    return "\n".join(linie)


def wstaw(program: str, zmiany: list[dict]) -> str:
    """Program z poprawkami. Nietrafiona nie zmienia nic: połowa poprawek dałaby program, którego nikt nie napisał."""
    for z in zmiany:
        ile = program.count(z["stare"]) if z["stare"] else 0
        if ile != 1:
            raise ValueError(f"Kawałek „{z['stare'][:80]}” występuje w programie {ile} razy, a ma dokładnie raz. Nic nie zmieniłam: podaj dłuższy albo dokładny kawałek.")
        program = program.replace(z["stare"], z["nowe"])
    return program


def _nazwy(drzewo) -> set[str]:
    return {w.id for w in ast.walk(drzewo) if isinstance(w, ast.Name)} | {w.attr for w in ast.walk(drzewo) if isinstance(w, ast.Attribute)}


def nazwy(program: str) -> set[str]:
    return _nazwy(ast.parse(program))


def klawisze(program: str) -> list[str]:
    """Klawisze spoza zwykłych (Return, Tab, Escape…), które są w programie. Tyle razy, ile w nim stoją."""
    return [w.value.lower() for w in ast.walk(ast.parse(program)) if isinstance(w, ast.Constant) and isinstance(w.value, str) and w.value.lower() in KLAWISZE]


_BLOKI = ("body", "orelse", "finalbody", "handlers", "cases")
_FUNKCJE = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)
_DOPISUJA = {"append", "appendleft", "extend", "insert", "pop", "popleft", "popitem", "remove", "clear", "update", "setdefault", "add", "discard", "sort", "reverse", "rotate"}


def _ma_specjalny(d) -> bool:
    return any(isinstance(x, ast.Constant) and isinstance(x.value, str) and x.value.lower() in KLAWISZE for x in ast.walk(d))


def _wiersze(linie: list, nad: tuple = (), czesci: tuple = ()):
    """Instrukcje po kolei: (co jest nad nią, jej treść, części jej i tych nad nią, ona sama). Funkcja jest jedną całością."""
    for s in linie:
        bloki = [(n, b) for n in _BLOKI if isinstance(b := getattr(s, n, None), list) and b] if not isinstance(s, _FUNKCJE) else []
        if not bloki:
            yield nad, ast.dump(s), (*czesci, s), s
            continue
        pola = [(n, x) for n, w in ast.iter_fields(s) if n not in _BLOKI for x in (w if isinstance(w, list) else [w])]
        glowa = type(s).__name__ + "".join(f"|{n}={ast.dump(x) if isinstance(x, ast.AST) else x}" for n, x in pola)
        moje = (*czesci, *(x for _, x in pola if isinstance(x, ast.AST)))
        if isinstance(s, ast.Try) and any(_ma_specjalny(x) for n, b in bloki if n != "body" for x in b):
            glowa, moje = glowa + "".join(map(ast.dump, s.body)), (*moje, *s.body)      # czy tam dojdzie, zależy od każdej linijki w try
        yield nad, glowa, moje, None
        for n, b in bloki:
            yield from _wiersze(b, (*nad, (glowa, n)), moje)


def _zmienia(czesci, skutki: dict) -> set[str]:
    """Nazwy, które ta instrukcja ustawia albo dopisuje do nich, także przez funkcję programu."""
    w: set[str] = set()
    for x in (x for c in czesci for x in ast.walk(c)):
        if isinstance(x, (ast.Name, ast.Attribute, ast.Subscript)) and isinstance(x.ctx, (ast.Store, ast.Del)):
            while isinstance(x, (ast.Attribute, ast.Subscript)):
                x = x.value
            w |= {x.id} if isinstance(x, ast.Name) else set()
        elif isinstance(x, ast.Attribute) and x.attr in _DOPISUJA:       # także bez wołania: map(lista.append, …)
            w |= _nazwy(x.value)
        elif isinstance(x, ast.Call) and isinstance(x.func, ast.Name) and x.func.id in skutki:
            w |= {x.func.id} | skutki[x.func.id] | {n for a in (*x.args, *(k.value for k in x.keywords)) for n in _nazwy(a)}
        elif isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            w.add(x.name)
        elif isinstance(x, ast.alias):
            w.add((x.asname or x.name).split(".")[0])
        elif isinstance(x, (ast.ExceptHandler, ast.MatchAs, ast.MatchStar)) and x.name:
            w.add(x.name)
    return w


def _specjalne(drzewo) -> list:
    """Wszystko, od czego zależy, kiedy program naciska klawisz specjalny: same naciśnięcia, warunki i pętle nad nimi, to, co ustawia nazwy z tych warunków, i wyjścia z pętli.
    Return, który u Opusa zatwierdza wynik po minucie bezruchu, ma to robić dalej i nic więcej, więc u Astry ta lista ma zostać dokładnie taka sama."""
    wiersze = list(_wiersze(drzewo.body))
    wazne = {i for i, (_, _, czesci, s) in enumerate(wiersze) if (_ma_specjalny(s) if s is not None else any(map(_ma_specjalny, czesci)))}
    if not wazne:
        return []
    skutki: dict[str, set] = {w.name: set() for w in ast.walk(drzewo) if isinstance(w, (ast.FunctionDef, ast.AsyncFunctionDef))}
    for _ in range(len(skutki) + 1):         # funkcja woła funkcję
        skutki = {w.name: _zmienia([w], skutki) - {w.name} for w in ast.walk(drzewo) if isinstance(w, (ast.FunctionDef, ast.AsyncFunctionDef))}
    zmieniaja = [_zmienia([s] if s is not None else czesci, skutki) for _, _, czesci, s in wiersze]
    oddaje = {n: set() for n in _ODDAJA} | {f.name: {n for w in ast.walk(f) if isinstance(w, (ast.Return, ast.Yield, ast.YieldFrom)) and w.value is not None for n in _nazwy(w.value)} for f in ast.walk(drzewo) if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))}
    for _ in range(len(oddaje) - len(_ODDAJA)):          # funkcja oddaje to, co oddała jej druga
        oddaje = {n: z | {x for k in z & oddaje.keys() for x in oddaje[k]} for n, z in oddaje.items()}
    drugie = [p for w in ast.walk(drzewo) for p in _drugie_nazwy(w, oddaje)]

    def wychodzi(i: int) -> bool:
        nad, _, _, s = wiersze[i]
        petla = next((k + 1 for k in range(len(nad) - 1, -1, -1) if nad[k][0].startswith(("While", "For", "AsyncFor"))), 0)
        return (isinstance(s, (ast.Break, ast.Continue)) and any(wiersze[k][0][:petla] == nad[:petla] for k in wazne)
                or isinstance(s, (ast.Return, ast.Raise, ast.Assert)) or s is not None and not isinstance(s, _FUNKCJE) and "koniec" in _nazwy(s))
    while True:
        teraz = {n for i in wazne for c in wiersze[i][2] for n in _nazwy(c)}
        while doszly := {n for a, b in drugie for n in b if a & teraz} - teraz:
            teraz |= doszly
        nowe = {i for i, z in enumerate(zmieniaja) if i not in wazne and (z & teraz or wychodzi(i))}
        if not nowe:
            return [wiersze[i][:2] for i in sorted(wazne)]
        wazne |= nowe


_ODDAJA = {"enumerate", "zip", "next", "iter", "reversed", "sorted", "list", "tuple", "dict", "map", "filter", "min", "max"}      # oddają te same rzeczy, które dostały
_ODDAJA_Z = {"get", "values", "items", "keys", "setdefault", "pop", "popleft", "popitem", "copy"}


def _drugie_nazwy(w, funkcje: dict[str, set]):
    """(nazwy po prawej, nazwy po lewej), gdy to przypisanie daje tej samej liście albo słownikowi drugą nazwę: dopisane przez jedną widać pod drugą. funkcje: te, które mogą oddać to, co dostały, i nazwy, które oddają same z siebie."""
    def niesie(e) -> set[str]:
        if isinstance(e, ast.Name):
            return {e.id}
        if isinstance(e, (ast.Attribute, ast.Subscript, ast.Starred, ast.NamedExpr, ast.Await)):
            return niesie(e.value)
        if isinstance(e, ast.Call):
            dane = {n for x in (*e.args, *(k.value for k in e.keywords)) for n in niesie(x)}
            if isinstance(e.func, ast.Name) and e.func.id in funkcje:
                return dane | funkcje[e.func.id]
            return dane | niesie(e.func.value) if isinstance(e.func, ast.Attribute) and e.func.attr in _ODDAJA_Z else set()
        return {n for x in (*getattr(e, "elts", ()), *getattr(e, "values", ()), *([e.body, e.orelse] if isinstance(e, ast.IfExp) else ())) if x is not None for n in niesie(x)}
    cele = w.targets if isinstance(w, ast.Assign) else [w.target] if isinstance(w, (ast.AnnAssign, ast.NamedExpr, ast.For, ast.comprehension)) else [w.optional_vars] if isinstance(w, ast.withitem) and w.optional_vars else []
    skad = w.iter if isinstance(w, (ast.For, ast.comprehension)) else w.context_expr if isinstance(w, ast.withitem) else getattr(w, "value", None)
    if cele and skad is not None and (a := niesie(skad)) and (b := {n for c in cele for n in _nazwy(c)}):
        yield a, b
        yield b, a


_BARWY = re.compile(r"#[0-9a-f]{3,8}|black|white|gr[ae]y|red|green|blue|yellow|orange|purple|pink|brown|cyan|magenta", re.I)


class _Ksztalt(ast.NodeTransformer):
    """Program bez tego, co wolno w nim nastroić: liczb, znaków porównań i działań, nazw zwykłych klawiszy i barw."""
    def visit_Constant(self, w):
        if isinstance(w.value, (int, float)) and not isinstance(w.value, bool):
            return ast.Constant(0)
        return ast.Constant("") if isinstance(w.value, str) and (w.value.lower() in ZWYKLE or _BARWY.fullmatch(w.value)) else w

    def visit_UnaryOp(self, w):
        w = self.generic_visit(w)
        return w.operand if isinstance(w.op, (ast.USub, ast.UAdd)) and isinstance(w.operand, ast.Constant) else w

    def visit_BinOp(self, w):
        w = self.generic_visit(w)
        w.op = ast.Add()
        return w

    def visit_Compare(self, w):
        w = self.generic_visit(w)
        w.ops = [ast.Lt() if isinstance(x, (ast.Lt, ast.LtE, ast.Gt, ast.GtE)) else x for x in w.ops]
        return w


def _ksztalt(program: str) -> str:
    return ast.dump(_Ksztalt().visit(ast.parse(program)))


def _gdzie_nie_widac(drzewo) -> bool:
    """Czy w programie z klawiszem specjalnym da się go nacisnąć tak, że z treści tego nie widać: z funkcji, ze zmiennej albo z napisu sklejonego w locie."""
    if not _ma_specjalny(drzewo):
        return False
    wezly = list(ast.walk(drzewo))
    funkcje = [w.name for w in wezly if isinstance(w, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
    nadane = ({w.id for w in wezly if isinstance(w, ast.Name) and isinstance(w.ctx, ast.Store)} | {w.arg for w in wezly if isinstance(w, ast.arg)} | {(w.asname or w.name).split(".")[0] for w in wezly if isinstance(w, ast.alias)}
              | {w.name for w in wezly if isinstance(w, (ast.ExceptHandler, ast.MatchAs, ast.MatchStar)) and w.name})
    wolane, klucze = {id(w.func) for w in wezly if isinstance(w, ast.Call)}, {id(w.value) for w in wezly if isinstance(w, ast.keyword) and w.arg == "key"}
    # Każde wołanie ma mówić wprost, co woła: funkcja pod drugą nazwą, w liście, w parametrze albo lambda poza key= ukrywają, co od czego zależy.
    if (len(funkcje) != len(set(funkcje)) or nadane & {*funkcje, *_ODDAJA} or any(
            isinstance(w, ast.ClassDef) or isinstance(w, ast.Lambda) and id(w) not in klucze
            or isinstance(w, ast.Name) and w.id in funkcje and id(w) not in wolane
            or isinstance(w, ast.Call) and not isinstance(w.func, ast.Attribute) and not (isinstance(w.func, ast.Name) and w.func.id not in nadane) for w in wezly)):
        return True
    wolania = {id(w.func): w for w in ast.walk(drzewo) if isinstance(w, ast.Call)}
    napis = lambda a: isinstance(a, ast.Constant) or isinstance(a, ast.IfExp) and napis(a.body) and napis(a.orelse)  # noqa: E731
    for w in ast.walk(drzewo):
        if isinstance(w, _FUNKCJE) and _ma_specjalny(w):
            return True
        if isinstance(w, ast.Name) and w.id in ("nacisnij", "trzymaj"):
            c = wolania.get(id(w))
            if c is None or not all(map(napis, c.args if w.id == "trzymaj" else c.args[:1])) or any(k.arg is None or k.arg in ("k", "klawisz", "klawisze") and not napis(k.value) for k in c.keywords):
                return True
    return _w_zmiennej(drzewo)


def _w_zmiennej(drzewo) -> bool:
    """Czy klawisz specjalny jest w zmiennej, liście albo słowniku: wtedy z treści nie widać, gdzie zostanie naciśnięty."""
    return any(isinstance(x, ast.Constant) and isinstance(x.value, str) and x.value.lower() in KLAWISZE
               for w in ast.walk(drzewo) if isinstance(w, (ast.Assign, ast.AnnAssign, ast.NamedExpr, ast.For, ast.List, ast.Tuple, ast.Dict, ast.Set, ast.arguments, ast.Return, ast.Lambda))
               for x in (ast.walk(w.iter) if isinstance(w, ast.For) else ast.walk(w)))


def _wolania(drzewo, nazwa: str) -> collections.Counter:
    return collections.Counter(ast.dump(w) for w in ast.walk(drzewo) if isinstance(w, ast.Call) and isinstance(w.func, ast.Name) and w.func.id == nazwa)


def _przed_petla(drzewo) -> bool:
    """Czy program coś naciska, zanim wejdzie w swoją pętlę: po podmianie rusza od pierwszej linii, więc zrobiłby to drugi raz."""
    funkcje, ruszaja = {w.name: w for w in ast.walk(drzewo) if isinstance(w, ast.FunctionDef)}, set(RUCHY)
    while nowe := {n for n, f in funkcje.items() if n not in ruszaja and _nazwy(f) & ruszaja}:
        ruszaja |= nowe

    def jest(linie: list) -> bool:
        for w in linie:
            if isinstance(w, (ast.While, ast.FunctionDef, ast.ClassDef)):
                continue
            if isinstance(w, (ast.If, ast.Try, ast.With)):
                srodek = [*w.body, *getattr(w, "orelse", []), *getattr(w, "finalbody", []), *(x for h in getattr(w, "handlers", []) for x in h.body)]
                glowa = [w.test] if isinstance(w, ast.If) else [i.context_expr for i in w.items] if isinstance(w, ast.With) else []
                if jest(srodek) or any(_nazwy(g) & ruszaja for g in glowa):
                    return True
            elif _nazwy(w) & ruszaja:
                return True
        return False
    return jest(drzewo.body)


def czemu_nie_rusza(program: str, zgoda: bool = False) -> str:
    """Czemu Astra w ogóle nie zmienia tego programu; pusto, gdy może."""
    if zgoda:
        return "ma zgodę użytkownika na coś nieodwracalnego"
    try:
        drzewo = ast.parse(program)
    except (SyntaxError, ValueError):
        return "nie wczytuje się"
    nazwy = _nazwy(drzewo)
    if "pisz" in nazwy:
        return "wpisuje tekst"
    if "zglos" in nazwy:
        return "zgłasza błędy"
    if _gdzie_nie_widac(drzewo):
        return "ma klawisz specjalny w zmiennej, w funkcji albo obok zawiłych funkcji, więc nie widać, kiedy go naciśnie"
    if not WSTAJE.search(program) and _przed_petla(drzewo):
        return "naciska coś raz, zanim wejdzie w pętlę, a po podmianie zrobiłby to drugi raz (nie używa stan ani wynik())"
    return ""


def czego_nie_wolno(stary: str, nowy: str) -> str:
    """Czemu ta poprawka Astry nie przejdzie; pusto, gdy może."""
    if nowy == stary:
        return "nic nie zmienia"
    if len(nowy) > NAJDLUZSZY or len(nowy) - len(stary) > PRZYBYWA:
        return "jest za długa"
    try:
        compile(nowy, "<astra>", "exec")
        a, b = ast.parse(stary), ast.parse(nowy)
    except (SyntaxError, ValueError) as blad:
        return f"nie wczyta się: {getattr(blad, 'msg', blad)}, linia {getattr(blad, 'lineno', '?')}"
    if powod := czemu_nie_rusza(nowy):
        return f"po niej program {powod}"
    if doszly := collections.Counter(klawisze(nowy)) - collections.Counter(klawisze(stary)):
        return f"dodaje klawisz „{next(iter(doszly))}”"
    if _ma_specjalny(a) and _specjalne(b) != _specjalne(a):
        return "zmienia, kiedy program naciska klawisz specjalny"
    if _wolania(a, "wynik") != _wolania(b, "wynik") or "wynik" in _nazwy(b) - _nazwy(a):
        return "zmienia liczenie wyniku"
    napisy = lambda d: {w.value for w in ast.walk(d) if isinstance(w, ast.Constant) and isinstance(w.value, str)}  # noqa: E731
    if any(len(t) > NAPISU or "\n" in t for t in napisy(b) - napisy(a)):
        return "dopisuje długi tekst"
    siega = lambda d: ({n for n in _nazwy(d) if n.startswith("_") or n in dir(builtins) and n not in WOLNO_WBUDOWANE and not n.endswith(("Error", "Exception"))}  # noqa: E731
                       | {ast.unparse(w) for w in ast.walk(d) if isinstance(w, (ast.Import, ast.ImportFrom))})
    if nowe := siega(b) - siega(a) - {"_"}:
        return f"sięga po {sorted(nowe)[0][:60]}"
    if re.search(r"\bstan\b", stary) and not re.search(r"\bstan\b", nowy):
        return "gubi stan"
    if _ma_specjalny(a) and _ksztalt(nowy) != _ksztalt(stary):
        return "dopisuje albo usuwa coś w programie z klawiszem specjalnym (w takim wolno zmienić tylko liczby, znaki porównań, zwykłe klawisze i barwy)"
    return ""


def zakazy(program: str, opusa: bool = False) -> dict:
    """Co nadzorca ma dalej pozwolić programowi z poprawką Astry. opusa: Opus zmienił go po niej, więc to, co widać w treści, jest już jego."""
    return {"klawisze": klawisze(program), "wolno": sorted(_nazwy(ast.parse(program)) & {"pisz", "zglos"}) if opusa else []}


# ---- czy jest lepiej ----
class Wyniki:
    """Punkty kolejnych prób przy numerze programu. Wynik zależy też od szczęścia, więc jedna słabsza próba to jeszcze nie „gorzej”."""

    def __init__(self):
        self.po: dict[int, dict[int, list[float]]] = {}      # numer programu -> {numer startu: punkty}

    def zapisz(self, program: int, start: int, punkty: list):
        if punkty:
            self.po.setdefault(program, {})[start] = [float(p) for p in punkty]

    def proby(self, program: int) -> list[float]:
        return [p for w in self.po.get(program, {}).values() for p in w]

    def gorszy(self, nowy: int, dawny: int) -> bool:
        a, b = self.proby(nowy), self.proby(dawny)
        if not a or not b:
            return False                # bez wyników nikt nie udaje, że wie: ocenia Opus
        bylo = statistics.median(b[-3:])
        return len(a) >= 3 and statistics.median(a[-3:]) < bylo or bylo > 0 and a[-1] < bylo / 2

    def lepszy(self, nowy: int, dawny: int) -> bool:
        a, b = self.proby(nowy), self.proby(dawny)
        return bool(a and b) and max(a) > max(b)


# ---- kiedy patrzeć ----
class Rytm:
    """Często na początku, po każdej zmianie programu i gdy idzie źle. Gdy gra dobrze, rzadko: bez tego godzina gry zjadłaby jedną trzecią tygodniowego limitu."""

    def __init__(self, teraz: float):
        self.zmiana, self.zle, self.ostatnie = teraz, -1e9, -1e9

    def nowy_program(self, teraz: float):
        self.zmiana = teraz

    def idzie_zle(self, teraz: float):
        self.zle = teraz

    def pora(self, teraz: float) -> bool:
        co_ile = CZESTO_S if teraz - self.zmiana < NA_POCZATKU_S or teraz - self.zle < PO_ZLYM_S else RZADKO_S
        return teraz - self.ostatnie >= co_ile

    def spojrzala(self, teraz: float):
        self.ostatnie = teraz
