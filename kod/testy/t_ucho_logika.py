"""Logika ucha na atrapie Soniox, bez sieci i bez czekania: czas liczymy w blokach po 30 ms."""
import queue, sys, time, types, tempfile
from pathlib import Path
import numpy as np
sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).parent.parent))
import ucho
ucho.PUSTE = Path(tempfile.mkdtemp())
rng = np.random.default_rng(1)
G = lambda s: [(rng.standard_normal(480) * 0.1).astype(np.float32) for _ in range(round(s / .03))]
C = lambda s: [(rng.standard_normal(480) * 0.001).astype(np.float32) for _ in range(round(s / .03))]
class Strumien:
    """Odpowiada według scenariusza: {numer bloku od startu: [("hip", x) | ("<end>", x) | "blad"]}; po dokoncz() oddaje fin po 5 blokach."""
    def __init__(s, sc, fin): s.wczesny = sc.get("wczesny", []); s.wcz = []; s.po = sc.get("po", 5); s.sc, s.fin, s.n, s.hipoteza, s.segmenty, s.surowe, s._b, s.dok, s.porz, s.pyt, s.mowca = sc, fin, 0, "", queue.Queue(), [{"x": 1}], None, None, False, [], ""; s.kon = []; s.otwarte = not sc.get("laczy")
    @property
    def przerobione(s): return min(s.n, s.sc.get("staje", s.n)) * .03   # staje: od tego bloku nic już z sieci nie przychodzi
    def dodaj(s, b):
        s.n += 1; s.otwarte = s.n >= s.sc.get("laczy", 0)   # laczy: tyle bloków trwa otwieranie połączenia
        for z in s.sc.get(s.n, []):
            if z == "blad": s._b = ConnectionError("test")
            elif z == "siec": s._b = ucho.BrakSieci("test")
            elif z[0] == "hip": s.hipoteza, s.mowca = z[1], (*z, "")[2]
            else: s.segmenty.put(z); s.hipoteza = ""
        if s.wcz and s.n >= s.wcz[0]: s.wcz.pop(0); t, kto = (*s.wczesny.pop(0), "")[:2] if s.wczesny and isinstance(s.wczesny[0], tuple) else (s.wczesny.pop(0) if s.wczesny else "", ""); s.segmenty.put(("<fin>", t, None, kto)); s.hipoteza = "" if t else s.hipoteza
        if s.dok and s.n >= max(s.dok, s.sc.get("laczy", 0)) and s.fin is not None: s.segmenty.put(("<fin>", s.fin or s.hipoteza)); s.dok = None; s.hipoteza = ""
    def dokoncz(s, wczesnie=False):
        if wczesnie: s.wcz.append(s.n + s.po); s.pyt.append(s.n)
        else: s.dok = s.n + s.po; s.kon.append(s.n)
    def porzuc(s): s.porz = True
    def blad(s): return s._b
class Dosc:
    """Co Sowa mówi uchu: przy tym tekście nie ma na co czekać. Bez tekstu: chwila, w której powiedziała to ostatnio."""
    def __init__(s, wyj, tekst): s.wyj, s.tekst = wyj, tekst
    @property
    def value(s): return s.tekst if isinstance(s.tekst, float) else time.time() if ("slychac", s.tekst, True) in list(s.wyj.queue) else 0.0
def bieg(dzwiek, *scen, dosc=0.0, strojenie=None):
    scen = list(scen); wyj = queue.Queue(); it = iter(C(1.0) + dzwiek); st = []
    def zacznij(gwar=False):
        sc, fin = scen.pop(0) if scen else ({}, ""); st.append(Strumien(sc, fin)); st[-1].gwar = gwar; return st[-1]
    ucho.przetwarzaj(lambda: next(it, None), wyj, types.SimpleNamespace(value=0.0), types.SimpleNamespace(zacznij=zacznij), dosc=Dosc(wyj, dosc), strojenie=strojenie)
    return [(z[0], z[1] if z[0] == "tekst" else None) for z in list(wyj.queue) if z[0] in ("tekst", "puste", "blad", "cisza")], st, list(wyj.queue)
zle = 0
def spr(nazwa, jest, ma):
    global zle; ok = jest == ma; zle += not ok; print(("PASS " if ok else "FAIL ") + nazwa + ("" if ok else f"\n     jest {jest}\n     ma   {ma}"))
T = lambda x: ("tekst", x)
MOWI = lambda od, do, slowo="długo": {n: [("hip", "Najpierw" + f" {slowo}" * k)] for k, n in enumerate(range(od, do, 20))}   # hipoteza rośnie, dopóki ktoś mówi
w, st, _ = bieg(G(1) + C(3), ({20: [("hip", "Zamknij")], 48: [("<end>", "Zamknij kartę.")]}, "")); spr("zwykłe zdanie: tekst po <end>, strumień zamknięty", (w, st[0].porz), ([T("Zamknij kartę.")], True))
w, *_ = bieg(G(1) + C(3), ({20: [("hip", "Zamknij kartę.")]}, "Zamknij kartę.")); spr("<end> nie przyszedł: kończy cisza", w, [T("Zamknij kartę.")])
w, *_ = bieg(G(1) + C(1) + G(1) + C(3), ({55: [("<end>", "Chciałbym, żebyś wpisał prompta do, yyy.")], 90: [("hip", "Do")], 120: [("<end>", "Do Claude'a w tym czacie.")]}, "")); spr("urwane zdanie sklejone z dalszym ciągiem", w, [T("Chciałbym, żebyś wpisał prompta do Claude'a w tym czacie.")])
w, *_ = bieg(G(1) + C(4), ({55: [("<end>", "Jeszcze to, żeby naprawić błędy\u2014")]}, "")); spr("urwane bez dalszego ciągu i tak wychodzi", w, [T("Jeszcze to, żeby naprawić błędy\u2014")])
w, *_ = bieg(G(8) + C(3), ({55: [("<end>", "Napisz do")]}, "")); spr("urwane przy muzyce w tle wychodzi, zanim muzyka ucichnie", w[0], T("Napisz do"))
w, st, _ = bieg(G(6) + C(3), ({55: [("<end>", "Odpal Safari.")], 120: [("hip", "I nową")], 150: [("<end>", "I nową kartę.")]}, "")); spr("dwa polecenia jednym ciągiem: dwa teksty, jeden strumień", (w[:2], len(st)), ([T("Odpal Safari."), T("I nową kartę.")], 1))
[p.unlink() for p in ucho.PUSTE.iterdir()]; w, *_ = bieg(G(1) + C(3), ({}, "")); spr("dźwięk bez słów: zgłoszony jako pusty, nie jako tekst", w, [("puste", None)])
spr("puste zapisane: nagranie i odpowiedzi", sorted(p.suffix for p in ucho.PUSTE.iterdir()), [".json", ".wav"])
w, *_ = bieg(G(1) + C(3), ({20: ["blad"]}, ""), ({40: [("<end>", "Zamknij.")]}, "")); spr("zerwane połączenie: druga próba z całym nagraniem", w, [T("Zamknij.")])
w, *_ = bieg(G(1) + C(3), *[({20 + 5 * i: ["blad"]}, "") for i in range(4)], ({40: [("<end>", "Zamknij.")]}, "")); spr("cztery zerwania z rzędu, zanim padło choć słowo: nic nie ginie", w, [T("Zamknij.")])
w, *_ = bieg(G(1) + C(3), *[({20 + 5 * i: ["blad"]}, "") for i in range(5)]); spr("za piątym razem: zgłoszenie błędu", w, [("blad", None)])
w, st, _ = bieg(G(1) + C(9), ({20: ["blad"]}, ""), ({"laczy": 190}, "Tak.")); spr("sieci nie ma ponad pięć sekund: łączenie ma własny limit, więc odpowiedź nie jest spóźniona", (w, len(st)), ([T("Tak.")], 2))
w, *_ = bieg(G(1) + C(9), ({}, None), ({}, "Tak.")); spr("brak odpowiedzi na dokończenie: druga próba", w, [T("Tak.")])
w, *_ = bieg(G(0.1) + C(2), ({}, "")); spr("stuknięcie: cisza", w, [("cisza", None)])
w, _, wsz = bieg(G(0.12) + C(3), ({"wczesny": ["Tak."]}, "")); spr("szybkie „tak”: głośna tylko samogłoska, Soniox odpowiada dopiero zapytany", w, [T("Tak.")])
w, *_ = bieg(G(0.12) + C(2), ({"wczesny": ["\u304a\u3002"]}, "")); spr("krótki pomruk zapisany obcym alfabetem to cisza", w, [("cisza", None)])
w, *_ = bieg(G(1) + C(3), ({20: [("hip", "\u304a")]}, "\u304a\u3002")); spr("dłuższy tak samo nie jest poleceniem", w, [("puste", None)])
w, *_ = bieg(G(0.12) + C(0.33) + G(1) + C(3), ({45: [("hip", "Zamknij kartę")], "wczesny": ["", "", "Zamknij kartę."]}, "")); spr("stuknięcie tuż przed zdaniem nie zabiera zdania", w, [T("Zamknij kartę.")])
w, *_ = bieg(G(0.12) + C(0.5) + G(1) + C(3), ({55: [("hip", "to zamknij")], "wczesny": ["No,", "to zamknij kartę."]}, "")); spr("krótkie słowo i pauza to początek zdania, a nie osobne polecenie", w, [T("No to zamknij kartę.")])
w, *_ = bieg(G(0.12) + C(2), ({12: [("hip", "Tak.")], 25: [("<end>", "Tak.")]}, "")); spr("bardzo krótkie „tak”, które Soniox usłyszał, nie ginie", w, [T("Tak.")])
_, _, wsz = bieg(G(1) + C(3), ({20: [("hip", "Zamknij")], 48: [("<end>", "Zamknij kartę.")]}, "")); t = [z for z in wsz if z[0] == "tekst"][0]; spr("czas od końca mowy w zdarzeniu", 0.4 < t[3] < 1.0 and len(t) == 5, True)
for a, b, c in [("wpisz do", "Claude'a.", "wpisz do Claude'a."), ("Otwórz kartę\u2014", "I wejdź na onet.", "Otwórz kartę i wejdź na onet."), ("a na drugiej...", "Claude.", "a na drugiej Claude."), ("Napisz do, yyy", "Do", "Napisz do")]:
    spr(f"sklej: {a} + {b}", ucho.sklej(a, b), c)
for x in ["Zamknij to.", "Tak.", "Nie.", "Otwórz Safari.", "Co to jest?", "nie ten", "Włącz Claude'a.", "Włącz Claude’a", "Odpal Spotify'a.", "Napisz do Ani.", "Zadzwoń do Ani"]: spr(f"pełne: {x}", ucho.urwane(x), False)
for x in ["Oh, what\u2014", "wpisał prompta do, yyy.", "a na drugiej...", "Otwórz kartę i", "Wejdź na.", "Nie chcę tego ani", "Ani."]: spr(f"urwane: {x}", ucho.urwane(x), True)
# wczesna prośba: po 0,18 s ciszy Soniox oddaje wszystko, co padło, ale to jeszcze nie koniec zdania
def slych(w): return [z[1:] for z in w if z[0] == "slychac"]
def kiedy(w, r): return next(z for z in w if z[0] == r)
def przed_tekstem(w): return [a[0] for a, b in zip(w, w[1:]) if b[0] == "tekst"]
def blisko(a, b): return len(a) == len(b) and all(abs(x - y) < 0.04 for x, y in zip(a, b))
w, _, wsz = bieg(G(1) + C(3), ({20: [("hip", "Zamknij")], "wczesny": ["Zamknij kartę."]}, "")); spr("wczesny tekst bez <end>: jedno zdanie, kończy cisza", w, [T("Zamknij kartę.")]); t = kiedy(wsz, "tekst"); spr("  i to po ok. 0,9 s ciszy", 0.85 < t[3] < 1.05, True)
spr("  a słychać je dużo wcześniej, jako pełne", slych(wsz), [("Zamknij", False), ("Zamknij kartę.", True)])
# 24.12.2026: ta sama prośba skłania Soniox do zamykania zdania na każdej pauzie: z 20 zdań robiło się 38 tekstów, bez niej 26. Po niej o końcu decyduje cisza albo Sowa
w, _, wsz = bieg(G(1) + C(3), ({20: [("hip", "Zamknij")], 47: [("<end>", "")], "wczesny": ["Zamknij kartę."]}, "")); spr("<end> wywołany wczesną prośbą nie kończy zdania", w, [T("Zamknij kartę.")]); spr("  robi to dopiero cisza", 0.85 < kiedy(wsz, "tekst")[3] < 1.05, True)
w, _, wsz = bieg(G(1) + C(3), ({20: [("hip", "Zamknij")], 47: [("<end>", "")], "wczesny": ["Zamknij kartę."]}, ""), dosc="Zamknij kartę."); spr("Sowa wie, że to całe polecenie: koniec od razu", (w, kiedy(wsz, "tekst")[3] < 0.4), ([T("Zamknij kartę.")], True))
w, _, wsz = bieg(G(1) + C(3), ({20: [("hip", "Zamknij")], "wczesny": ["Zamknij kartę."]}, ""), dosc=time.time() - 5); spr("jej zgoda na poprzednie zdanie tego nie kończy", (w, kiedy(wsz, "tekst")[3] > 0.85), ([T("Zamknij kartę.")], True))
DWIE = {20: [("hip", "Znajdź w")], 45: [("<end>", "")], 60: [("hip", "Raport")], 98: [("<end>", "")], "wczesny": ["Znajdź w dokumentach.", "Raport z listopada."]}
w, st, wsz = bieg(G(1) + C(0.6) + G(1) + C(3), (DWIE, "")); spr("pauza 0,6 s nie rozcina zdania, choć Soniox już je zamknął", (w, len(st)), ([T("Znajdź w dokumentach Raport z listopada.")], 1))
spr("  Sowa słyszy je od początku do końca", slych(wsz), [("Znajdź w", False), ("Znajdź w dokumentach.", True), ("Znajdź w dokumentach Raport", False), ("Znajdź w dokumentach Raport z listopada.", True)])
spr("  a gdy cisza trwa już pół sekundy, dowiaduje się i o tym", [z[1] for z in wsz if z[0] == "cicho"], ["Znajdź w dokumentach.", "Znajdź w dokumentach Raport z listopada."])
w, *_ = bieg(G(1) + C(3), ({20: [("hip", "Zamknij")], "wczesny": [""], 44: [("<end>", "Zamknij kartę.")]}, "")); spr("tekst, który przyszedł dopiero z <end>, też czeka na ciszę", w, [T("Zamknij kartę.")])
w, _, wsz = bieg(G(13) + C(0.4) + G(1) + C(3), ({20: [("hip", "Najpierw")], 442: [("<end>", "Najpierw długo opowiadam.")]}, ""), ({20: [("hip", "Potem")], 45: [("<end>", "Potem dalej.")]}, "")); spr("w długiej opowieści znak Soniox dalej dzieli", w, [T("Najpierw długo opowiadam."), T("Potem dalej.")])
w, *_ = bieg(G(1) + C(0.6) + G(1) + C(3), ({20: [("hip", "Zamknij")], "wczesny": ["Zamknij kartę."], 70: ["blad"]}, ""), ({60: [("<end>", "Zamknij kartę i wróć do filmu.")]}, "")); spr("zerwane po wczesnym tekście: początek zdania nie pada dwa razy", w, [T("Zamknij kartę i wróć do filmu.")])
w, *_ = bieg(G(1) + C(0.6) + G(1) + C(3), ({20: [("hip", "Zamknij")], "wczesny": ["Zamknij kartę."], 70: ["blad"]}, ""), *[({45 + i: ["blad"]}, "") for i in range(4)]); spr("same zerwania: zostaje to, co już było słychać, i wiadomo, że coś jeszcze padło", w, [T("Zamknij kartę. (dalszy ciąg nie dotarł)"), ("blad", None)])
# 24.12.2026 (przegląd): sam początek wychodził jako całe zdanie, więc „Tak. (oddech) Ale najpierw popraw tytuł.” po zerwaniu było zgodą i mail wychodził
w, *_ = bieg(G(1) + C(3), ({20: [("hip", "Zamknij")], "wczesny": ["Zamknij kartę."], 50: ["blad"]}, ""), *[({55 + i: ["blad"]}, "") for i in range(4)]); spr("a gdy po zdaniu nic już nie padło, jest całe i nie ma o czym mówić", w, [T("Zamknij kartę.")])
w, *_ = bieg(G(4) + C(0.6) + G(1) + C(3), ({**MOWI(20, 100), 100: [("<end>", "Odpal Safari.")], 140: [("hip", "Zamknij")], "wczesny": ["Zamknij kartę."], 185: ["blad"]}, ""), *[({75 + i: ["blad"]}, "") for i in range(4)]); spr("także w drugim zdaniu tego samego strumienia, który liczy czas od pierwszego", w, [T("Odpal Safari."), T("Zamknij kartę. (dalszy ciąg nie dotarł)"), ("blad", None)])
w, st, _ = bieg(G(4) + C(3), ({30: ["blad"]}, ""), ({60: [("<end>", "Zamknij kartę.")], 90: ["blad"]}, ""), ({60: [("<end>", "Zamknij kartę.")], 125: [("<end>", "I otwórz Safari.")]}, "")); spr("naprawa pierwszego zdania nie zabiera drugiej próby następnemu", (" ".join(x or "?" for _, x in w), len(st)), ("Zamknij kartę i otwórz Safari.", 3))
w, *_ = bieg(G(3) + C(3), ({20: [("hip", "Zamknij")], 40: ["blad"]}, ""), ({45: [("hip", "Zamknij kartę i")], 80: ["blad"]}, ""), ({120: [("<end>", "Zamknij kartę i wróć do filmu.")]}, "")); spr("drugie zerwanie w tym samym zdaniu też, jeśli pierwsza naprawa posunęła je dalej", w, [T("Zamknij kartę i wróć do filmu.")])
w, st, _ = bieg(G(1.5) + C(3), *[({35 + 5 * i: [("hip", "Zamknij")], 40 + 5 * i: ["blad"]}, "") for i in range(9)]); spr("ale nie w kółko, gdy pada za każdym razem w tym samym miejscu", (w, len(st)), ([("blad", None)], 5))
dz = G(3) + C(12); w, *_ = bieg(dz, ({20: [("hip", "Najpierw")]}, None), ({**{n: [("hip", "Najpierw " + "długo " * i)] for i, n in enumerate(range(270, 450, 60), 1)}, 480: [("<fin>", "Najpierw długo opowiadam.")]}, None)); spr("po zerwaniu limit nie mija, dopóki tekst przychodzi", w, [T("Najpierw długo opowiadam.")])
for ile_s, opis in ((8, "po sześciu sekundach"), (14, "po dwunastu")):   # nowe połączenie dostaje całe nagranie i zamyka każdą pauzę po kolei, a ostatnią dopiero na prośbę
    dz = G(1) + C(0.6) + G(ile_s) + C(3); n = len(dz) - 100 + 10
    w, *_ = bieg(dz, ({20: [("hip", "Otwórz")], 60: [("hip", "i")], "wczesny": ["Otwórz czat."], n: ["blad"]}, ""), ({40: [("<end>", "Otwórz czat.")], n: [("hip", "i napisz długi prompt")], "wczesny": ["i napisz długi prompt."]}, "")); spr(f"zerwane {opis} dopowiadania: nic z niego nie ginie", " ".join(x or "?" for _, x in w), "Otwórz czat i napisz długi prompt.")
w, *_ = bieg(G(1) + C(0.4) + G(1) + C(3), ({20: [("hip", "Chciałbym")], 60: [("hip", "Żebyś")], 100: [("<end>", "Żebyś powiększył okno.")], "wczesny": ["Chciałbym."]}, "")); spr("pauza w środku zdania go nie tnie", w, [T("Chciałbym żebyś powiększył okno.")])
w, _, wsz = bieg(G(1) + C(4), ({20: [("hip", "Napisz do")], "wczesny": ["Napisz do"]}, "")); spr("urwane po wczesnym tekście czeka dłużej", (w, kiedy(wsz, "tekst")[3] > 1.9), ([T("Napisz do")], True))
w, st, _ = bieg(G(1) + C(3), ({20: [("hip", "Zamknij")], "wczesny": [""]}, "Zamknij kartę.")); spr("wczesna prośba bez tekstu niczego nie psuje", w, [T("Zamknij kartę.")])
w, *_ = bieg(G(4.2) + C(3), ({30: [("hip", "Odpal")], 45: [("hip", "Odpal Safari")], 55: [("<end>", "Odpal Safari.")], 120: [("hip", "I nową")], "wczesny": ["I nową kartę."]}, "")); spr("drugie polecenie jednym ciągiem też dostaje wczesny tekst", w, [T("Odpal Safari."), T("I nową kartę.")])
# 24.12.2026: „Dalej”, „Niżej” i „Cofnij” czekały 0,66-0,76 s, bo po 0,18 s ciszy hipotezy jeszcze nie było i nikt o tekst nie prosił
w, st, wsz = bieg(G(0.6) + C(3), ({60: [("<end>", "")], "wczesny": ["Dalej."]}, "")); spr("krótkie słowo bez hipotezy też dostaje wczesny tekst", (slych(wsz), w), ([("Dalej.", True)], [T("Dalej.")])); spr("  Soniox jest zapytany raz, po 0,18 s ciszy", st[0].pyt, [20 + 6])
w, st, wsz = bieg(G(0.6) + C(3), ({30: [("hip", "Dal")], 60: [("<end>", "")], "wczesny": ["", "Dalej."]}, "")); spr("hipoteza przyszła po pytaniu: po odpowiedzi pyta jeszcze raz", (slych(wsz), st[0].pyt), ([("Dal", False), ("Dalej.", True)], [26, 31]))
w, st, _ = bieg(G(0.6) + C(3), ({}, "")); spr("dźwięk bez słów: jedno pytanie, a nie co chwila", len(st[0].pyt), 1)
# 24.12.2026: „Tak, (0,3 s) ale najpierw popraw tytuł”: Soniox zapisuje samo „Tak.” z kropką, a Sowa mówi „wystarczy”, gdy głos już wrócił
w, _, wsz = bieg(G(0.6) + C(0.3) + G(1) + C(3), ({"wczesny": ["Tak.", "ale najpierw popraw tytuł."]}, ""), dosc="Tak."); spr("„wystarczy” nie kończy zdania, gdy głos już wrócił", w, [T("Tak ale najpierw popraw tytuł.")])
w, _, wsz = bieg(G(0.6) + C(0.3) + G(0.09) + C(3), ({"wczesny": ["Dalej."]}, ""), dosc="Dalej."); spr("a gdy to było tylko stuknięcie, kończy je zaraz po nim", (w, kiedy(wsz, "tekst")[3] < 0.3 + 0.09 + 0.45), ([T("Dalej.")], True))
# „Wyślij to Ani. (0,84 s) Jutro.”: czas od tekstu mijał tuż po krótkim słowie, zanim Soniox je oddał, i „jutro” przepadało, a wiadomość wychodziła dzisiaj
for przerwa in (0.72, 0.78, 0.84, 0.87):
    w, *_ = bieg(G(1.2) + C(przerwa) + G(0.36) + C(3), ({"wczesny": ["Wyślij to Ani.", "jutro."]}, "")); spr(f"krótkie słowo po {przerwa} s przerwy nie ginie i należy do zdania", w, [T("Wyślij to Ani jutro.")])
w, _, wsz = bieg(G(1.2) + C(0.84) + G(0.36) + C(4), ({"wczesny": ["Wyślij to Ani.", "Jutro."], "po": 24}, "")); spr("przy wolnej sieci też, choć trzeba na nie poczekać pół sekundy dłużej", w, [T("Wyślij to Ani Jutro.")])
w, _, wsz = bieg(G(1.2) + C(0.84) + G(0.36) + C(5), ({"wczesny": ["Wyślij to Ani.", "Jutro."], "po": 54}, "")); spr("a przy bardzo wolnej wychodzi osobno i Sowa wie, że reszta już pada", (w, przed_tekstem(wsz)[0]), ([T("Wyślij to Ani."), T("Jutro.")], "dalej"))
# 24.12.2026 (przegląd): „Tak.”, 0,62 s ciszy, „Czekaj!”: ostatnia prośba wychodziła tuż przed tym słowem, po niej nikt już o nic nie pytał i „Czekaj!” ginęło
w, st, _ = bieg(G(0.3) + C(0.62) + G(0.21) + C(5), ({"wczesny": ["Tak.", "Czekaj!"], "po": 24}, "")); spr("słowo po ostatniej prośbie nie ginie", (w, st[0].porz), ([T("Tak Czekaj!")], True))
zle_sceny = []
for pauza in [x / 100 for x in range(20, 130, 6)]:
    for dl in (0.15, 0.24, 0.45):
        for po in (5, 10, 17, 24, 30, 40):
            w, st, wsz = bieg(G(0.3) + C(pauza) + G(dl) + C(6), ({"wczesny": ["Tak.", "Czekaj!"], "po": po}, ""), ({"wczesny": ["Czekaj!"], "po": po}, "")); teksty = [x for r, x in w if r == "tekst"]
            if "Czekaj" not in " ".join(teksty) or "Czekaj" not in teksty[0] and przed_tekstem(wsz)[0] != "dalej" and pauza < 0.9 or not st[-1].porz: zle_sceny.append((pauza, dl, po, w, przed_tekstem(wsz)))
spr("„Tak. (pauza) Czekaj!”: przy żadnej sieci nic nie ginie, a „Tak.” samo wychodzi tylko ze znakiem, że ktoś mówi dalej", (len(zle_sceny), zle_sceny[:3]), (0, []))
[p.unlink() for p in ucho.PUSTE.iterdir()]
w, st, _ = bieg(G(12.2) + C(0.45) + G(0.06) + C(3), ({20: [("hip", "Najpierw")], 426: [("<end>", "Najpierw długo opowiadam.")]}, "")); spr("dźwięk po oddanym zdaniu: bez słów, więc koniec, a nagrania z niego nie ma po co trzymać", (w, st[0].porz, list(ucho.PUSTE.iterdir())), ([T("Najpierw długo opowiadam."), ("cisza", None)], True, []))
# ciągła mowa dłuższa niż 15 s pękała tam, gdzie wypadło, często w pół słowa
w, st, _ = bieg(G(13) + C(0.15) + G(5) + C(3), ({20: [("hip", "Najpierw")]}, "")); spr("długie dyktowanie dzieli się na oddechu, a nie w pół słowa", [round(n * .03, 1) for n in st[0].kon[:1]], [13.1])
w, st, _ = bieg(G(20) + C(3), ({20: [("hip", "Najpierw")]}, "")); spr("a bez żadnego oddechu po 15 s", 14.9 < st[0].kon[0] * .03 < 15.1, True)
# 24.12.2026 (przegląd): przy tekście szedł czas ostatniego dźwięku, a nie jego ostatniego słowa. „Tak.” sprzed pytania mogło przez to wyglądać na odpowiedź
w, _, wsz = bieg(G(1.2) + C(0.84) + G(0.36) + C(5), ({"wczesny": ["Wyślij to Ani.", "Jutro."], "po": 54}, "")); t = kiedy(wsz, "tekst"); spr("koniec mowy to koniec ostatniego słowa z tekstu, a nie tego, co padło później", t[3] > 1.8, True)
for staje, opis, ma in ((30, "sieć stanęła, a głos wrócił dawno: nikt nie wie, co w nim było, więc „Tak.” wychodzi ze znakiem, że ktoś mówi dalej", True), (999, "  a gdy Soniox przesłuchał ten dźwięk i słów w nim nie ma, to tylko muzyka", False)):
    w, _, wsz = bieg(G(0.5) + C(0.3) + G(2.6) + C(5), ({"wczesny": ["Tak.", "Ale najpierw popraw tytuł."], "staje": staje}, "")); spr(opis, (w[0], przed_tekstem(wsz)[0] == "dalej"), (T("Tak."), ma))
w, _, wsz = bieg(G(20) + C(3), ({20: [("hip", "Najpierw")], "po": 30}, "")); spr("po podziale w środku mowy Sowa wie, że ktoś mówi dalej", przed_tekstem(wsz)[0], "dalej")
w, _, wsz = bieg(G(1) + C(0.45) + G(2.2) + C(5), ({"wczesny": ["Wyślij to Ani.", "ale najpierw popraw tytuł."], "po": 50}, "")); spr("przy bardzo wolnej sieci głos, który wrócił dawno, to wciąż dalszy ciąg", (w[0], przed_tekstem(wsz)[0]), (T("Wyślij to Ani."), "dalej"))
for po in (5, 30):   # po zerwaniu drugi raz idzie dokładnie to, czego Soniox jeszcze nie oddał
    _, st, _ = bieg(G(20), ({**MOWI(20, 700), "po": po}, "Najpierw.")); calosc, prosba = st[0].n, st[0].kon[0]
    _, st, _ = bieg(G(20), ({**MOWI(20, 700), "po": po, prosba + po + 20: ["blad"]}, "Najpierw."), ({}, "")); spr(f"po podziale i zerwaniu nic się nie powtarza ani nie ginie, gdy Soniox odpowiada po {po * .03:.2f} s", st[1].n, calosc - prosba)
STUKANIE = sum((G(0.06) + C(0.36) for _ in range(12)), [])
w, _, wsz = bieg(G(1.2) + STUKANIE + C(3), ({"wczesny": ["Zamknij kartę."]}, "")); od = next(i for i, z in enumerate(wsz) if z[0] == "slychac"); spr("stukanie w klawisze po zdaniu nie odkłada go w nieskończoność", (w[:1], sum(z[0] == "poziom" for z in wsz[od:[z[0] for z in wsz].index("tekst")]) * 0.09 < 1.7), ([T("Zamknij kartę.")], True))
# 24.12.2026: po poleceniu ktoś w pokoju mówi dalej. Ucho czekało na 0,9 s ciszy nawet 12 s i doklejało do polecenia 30 cudzych słów
def po_ilu(w, co="tekst"): od = next(i for i, z in enumerate(w) if z[0] == "slychac" and z[2]); return sum(z[0] == "poziom" for z in w[od:next(i for i, z in enumerate(w) if z[0] == co)]) * 0.09
def scena(*kawalki, **sc):
    """kawalki: (przerwa przed, długość, tekst[, kto mówi]). Hipoteza pojawia się 0,3 s po początku każdego i rośnie po słowie, dopóki ktoś mówi, tak jak w Soniox."""
    dzwiek, sc["wczesny"] = [], [(x[2], (*x, "")[3]) for x in kawalki]
    for przerwa, mowa, tekst, *kto in kawalki:
        dzwiek += C(przerwa) + G(mowa); pocz = len(dzwiek) - round(mowa / .03)
        slow = tekst.split(); krok = max(5, min(20, (round(mowa / .03) - 10) // max(1, len(slow) - 1)))
        for i in range(len(slow)):
            if 10 + krok * i <= round(mowa / .03): sc[pocz + 10 + krok * i] = [("hip", " ".join(slow[:i + 1]), *kto)]
    return dzwiek + C(3), (sc, "")
CUDZE = [f"a w górach numer {i}." for i in range(20)]
for przerwa, najwyzej in ((0.75, 3), (0.6, 5), (0.48, 7), (0.42, 9)):
    w, _, wsz = bieg(*scena((0, 1.2, "Znajdź maila od Ani."), *((przerwa, 1.2, t) for t in CUDZE))); spr(f"rozmowa w pokoju z przerwami {przerwa} s nie zatrzymuje polecenia dłużej niż {najwyzej} s", (w[0][1].startswith("Znajdź maila od Ani"), po_ilu(wsz) < najwyzej), (True, True))
w, *_ = bieg(*scena((0, 1.2, "Wejdź w Spotify."), (0.75, 1, "I puść jakąś."), (0.6, 0.8, "Dobrą nutę."))); spr("a polecenie dopowiadane z oddechami zostaje w całości", w, [T("Wejdź w Spotify i puść jakąś Dobrą nutę.")])
w, *_ = bieg(*scena((0, 1.2, "Otwórz nowy czat."), (0.6, 3, "I napisz, żeby zrobił do"), (0.6, 3, "Tej gry nową mapę z"), (0.6, 1, "Osobnym portem."))); spr("i nie urywa się w pół myśli, choć trwa długo", w, [T("Otwórz nowy czat i napisz, żeby zrobił do Tej gry nową mapę z Osobnym portem.")])
w, _, wsz = bieg(*scena((0, 1.2, "Znajdź maila od Ani."), *((0.24, 1.2, t) for t in CUDZE))); spr("gdy przerwy są na to za krótkie, po ośmiu sekundach wystarcza jeden oddech", (8 < po_ilu(wsz) < 10, przed_tekstem(wsz)[0]), (True, "dalej"))
# 24.12.2026: Soniox mówi też, czyj to głos, i nic to nie kosztuje: cudze zdanie poznaje po 0,8 s, a dalszy ciąg tego samego człowieka zostawia
CUDZE_2 = [(0.6, 1.2, t, "2") for t in ("no i wtedy mówię mu.", "że nie przyjdę w piątek.", "bo mam inne plany.")]
w, st, wsz = bieg(*scena((0, 1.2, "Zamknij tę kartę.", "1"), *CUDZE_2)); t = kiedy(wsz, "tekst")
spr("cudzy głos zamyka polecenie, zamiast się do niego doklejać", (w[0], "Zamknij" in " ".join(x or "" for _, x in w[1:]), st[0].porz or len(st) > 1), (T("Zamknij tę kartę."), False, True))
spr("  po drugim jego słowie", po_ilu(wsz) < 1.2, True)
spr("  a Sowa przedtem nie słyszy sklejonego zdania", [x for x, _ in slych(wsz) if x.lower().startswith("zamknij tę kartę. n")], [])
spr("  i wie, kiedy skończyło się polecenie i ile trwało", (1.0 < t[3] < 1.5, blisko([t[4]], [1.2])), (True, True))
spr("  oraz że ktoś mówi dalej: gdyby Soniox się pomylił, groźny krok poczeka", przed_tekstem(wsz)[0], "dalej")
w, *_ = bieg(*scena((0, 1.2, "Wejdź w Spotify.", "1"), (0.75, 1, "I puść jakąś.", "1"), (0.6, 0.8, "Dobrą nutę.", "1"))); spr("ten sam głos po oddechu dopowiada dalej", w, [T("Wejdź w Spotify i puść jakąś Dobrą nutę.")])
w, *_ = bieg(*scena((0, 1.2, "Jutro spadnie deszcz.", "1"), (0.45, 1.2, "Zamknij tę kartę.", "2"))); spr("polecenie zaraz po telewizorze wychodzi czyste", w, [T("Jutro spadnie deszcz."), T("Zamknij tę kartę.")])
w, *_ = bieg(*scena((0, 1.2, "Zamknij tę kartę.", "1"), (0.6, 0.3, "Aha.", "2"))); spr("jedno cudze słowo też się nie dokleja", w, [T("Zamknij tę kartę."), T("Aha.")])
w, *_ = bieg(*scena((0, 1.2, "Zamknij tę kartę.", "1"), (0.6, 1, "I wróć do filmu."))); spr("nie wiadomo, czyj to głos: zdanie zostaje razem", w, [T("Zamknij tę kartę i wróć do filmu.")])
w, *_ = bieg(*scena((0, 1.2, "Napisz do Ani, że", "1"), (0.6, 0.6, "Halo.", "2"), (0.5, 1, "spóźnię się.", "1"))); spr("zdania urwanego w połowie cudzy głos nie zamyka", w[0][1].startswith("Napisz do Ani, że") and "spóźnię się" in w[0][1], True)
w, *_ = bieg(*[(dz, sc) for dz, sc in [scena((0, 1.2, "Zamknij kartę.", "1"), (0.6, 1.2, "I wróć do filmu.", "1"))]][0][:1], ({**scena((0, 1.2, "Zamknij kartę.", "1"), (0.6, 1.2, "I wróć do filmu.", "1"))[1][0], 70: ["blad"]}, ""), ({30: [("hip", "Zamknij kartę", "2")], "wczesny": [("Zamknij kartę i wróć do filmu.", "2")]}, "")); spr("nowe połączenie numeruje głosy od nowa i niczego to nie tnie", w, [T("Zamknij kartę i wróć do filmu.")])
# głos wrócił, zanim Soniox zamknął zdanie: Sowa ma wiedzieć, że reszta już pada („Wejdź w wykaz.” i zaraz „Pracy rządu.”)
w, _, wsz = bieg(G(1) + C(0.36) + G(1) + C(3), ({20: [("hip", "Wejdź")], 52: [("<end>", "Wejdź w wykaz.")], 60: [("hip", "Pracy")], 98: [("<end>", "Pracy rządu.")]}, "")); spr("Soniox zamknął zdanie, gdy głos już wrócił: to dalej jedno zdanie", (w, [x == "dalej" for x in przed_tekstem(wsz)]), ([T("Wejdź w wykaz Pracy rządu.")], [False]))
w, _, wsz = bieg(G(12.2) + C(0.36) + G(1) + C(3), ({20: [("hip", "Wejdź")], 426: [("<end>", "Wejdź w wykaz.")], 434: [("hip", "Pracy")], 472: [("<end>", "Pracy rządu.")]}, "")); spr("po długiej wypowiedzi są dwa teksty, ale ze znakiem przed pierwszym, że reszta już pada", (w, [x == "dalej" for x in przed_tekstem(wsz)]), ([T("Wejdź w wykaz."), T("Pracy rządu.")], [True, False]))
_, _, wsz = bieg(G(1) + C(3), ({20: [("hip", "Zamknij")], 48: [("<end>", "Zamknij kartę.")]}, "")); spr("zwykły koniec zdania: bez znaku", [z for z in wsz if z[0] == "dalej"], [])
_, _, wsz = bieg(G(6) + C(3), ({55: [("<end>", "Odpal Safari.")], 150: [("<end>", "I nową kartę.")]}, "")); spr("muzyka bez przerwy to nie dalszy ciąg", [z for z in wsz if z[0] == "dalej"], [])
# 25.12.2026: Soniox sam zamykał zdanie na krótkiej pauzie i gubił to, co padło tuż po niej: „Zapisz to (0,3 s) na pulpicie” kończyło się na „Zapisz to.” w 6 na 6 prób
# (w działającej Sowie w 1 na 6). O końcu decyduje więc ucho, a Soniox pilnuje go tylko w hałasie bez przerw, w którym ucho ciszy nie usłyszy
RYTM = lambda s: sum((G(0.06) + C(0.09) for _ in range(round(s / .15))), [])
_, st, _ = bieg(C(2) + G(1) + C(3), ({"wczesny": ["Zapisz to na pulpicie."]}, "")); spr("w cichym pokoju Soniox nie zamyka zdań", [x.gwar for x in st], [False])
w, st, _ = bieg(RYTM(4) + G(1) + RYTM(4), ({20: [("hip", "Zamknij")], 48: [("<end>", "Zamknij kartę.")]}, "")); spr("przy muzyce, która gra od dawna, zamyka", (w[:1], st[0].gwar), ([T("Zamknij kartę.")], True))
w, st, _ = bieg(G(6) + C(4), ({}, ""), ({160: [("hip", "Otwórz")], 175: [("<end>", "Otwórz Safari.")]}, "")); spr("hałas bez słów, który trwa już trzy sekundy: odtąd też", (w[:1], [x.gwar for x in st[:2]], st[0].porz), ([T("Otwórz Safari.")], [False, True], True))
spr("  a nowe połączenie dostaje wszystko od początku, gdyby to jednak była mowa", st[0].n < st[1].n and st[1].n >= 200, True)
w, st, _ = bieg(G(20) + C(3)); spr("  i zmienia się to raz", [x.gwar for x in st], [False, True])
w, st, wsz = bieg(G(8) + C(3), ({20: [("hip", "Otwórz")], 30: [("hip", "Otwórz Safari")], "wczesny": ["Otwórz Safari."]}, "")); spr("muzyka włączona razem z poleceniem: nowych słów nie ma, więc ucho prosi o tekst, nie czekając na ciszę", (w[:1], [round((n - 30) * .03, 1) for n in st[0].pyt[:1]], st[0].gwar), ([T("Otwórz Safari.")], [0.6], False))
spr("  a zdanie wychodzi, choć ciszy nie ma", sum(z[0] == "poziom" for z in wsz[:[z[0] for z in wsz].index("tekst")]) * .09 < 2.3, True)
w, _, wsz = bieg(G(1.7) + C(4), ({20: [("hip", "Otwórz")], "wczesny": ["Otwórz kalendarz i pokaż jutro."], "po": 40}, "")); spr("  a gdy to sieć stanęła, a nie mowa, koniec mowy liczy się od słów, które przyszły", (w, 1.5 < kiedy(wsz, "tekst")[3] < 2.2), ([T("Otwórz kalendarz i pokaż jutro.")], True))
w, st, _ = bieg(G(6) + C(3), ({20 + 12 * i: [("hip", " ".join(["słowo"] * (i + 1)))] for i in range(14)}, "słowo.")); spr("  ale nie przerywa, dopóki słowa przybywają", [n for n in st[0].pyt if n < 190], [])
# długość liczy się od pierwszego słowa, a nie od 0,8 s ciszy sprzed niego: po niej poznaje się, czy „tak” padło przed pytaniem, czy po nim
def dlugosci(w): return [round(z[4], 2) for z in w if z[0] == "tekst"]
_, _, wsz = bieg(C(1) + G(1) + C(3), ({40: [("hip", "Zamknij")], 65: [("<end>", "Zamknij kartę.", 870)]}, "")); spr("długość od pierwszego słowa do końca mowy", blisko(dlugosci(wsz), [57 * .03 - .87]), True)
_, _, wsz = bieg(C(1) + G(1) + C(1) + G(1) + C(3), ({65: [("<end>", "Wpisz prompta do, yyy.", 800)], 100: [("hip", "Do")], 133: [("<end>", "Do Claude'a.", 2900)]}, "")); spr("zdanie sklejone z dwóch zaczyna się tam, gdzie pierwsze", blisko(dlugosci(wsz), [(24 + 33 + 33 + 33) * .03 - .8]), True)
_, _, wsz = bieg(G(6) + C(3), ({55: [("<end>", "Odpal Safari.", 800)], 150: [("<end>", "I nową kartę.", 3100)]}, "")); spr("drugie zdanie tym samym strumieniem ma własny początek", blisko(dlugosci(wsz), [55 * .03 - .8, 150 * .03 - 3.1]), True)
import asyncio, json
class Ws:
    """Odpowiedzi w kształcie, jaki oddaje Soniox."""
    def __init__(s, *w): s.wyslane = []; s.w = [json.dumps({"tokens": [dict(zip(("text", "start_ms", "end_ms", "is_final", "speaker"), t)) for t in x]}) for x in w]
    async def send(s, x): s.wyslane.append(x)
    async def close(s): pass
    def __aiter__(s): return s
    async def __anext__(s):
        if not s.w: raise StopAsyncIteration
        return s.w.pop(0)
def segmenty(*w):
    petla = asyncio.new_event_loop()
    async def polaczenie(): return Ws(*w)
    x = ucho.Wypowiedz.__new__(ucho.Wypowiedz); x.gwar = False; x.kolejka, x.segmenty, x.hipoteza, x.surowe, x.przerobione = asyncio.Queue(), queue.Queue(), "", [], 0.0
    try: petla.run_until_complete(x._sesja(types.SimpleNamespace(polaczenie=polaczenie, slowa=lambda: None)))
    except ConnectionError: pass
    return list(x.segmenty.queue)
spr("chwila pierwszego słowa przychodzi z Soniox", segmenty([("Ta", 1000, 1100, False)], [("Tak", 960, 1200, True), (".", 1200, 1200, True)], [("<end>", 1300, 1300, True)], [("I", 2000, 2050, True), ("<fin>", 0, 0, True)]), [("<end>", "Tak.", 960, ""), ("<fin>", "I", 2000, "")])
spr("także gdy słowo było tylko w hipotezie", segmenty([("Tak", 700, 900, False)], [("<fin>", 0, 0, True)]), [("<fin>", "Tak", 700, "")])
spr("a pusty wynik jej nie ma", segmenty([("<fin>", 0, 0, True)]), [("<fin>", "", None, "")])
spr("razem z tekstem przychodzi, czyj to głos: ten, który powiedział więcej", segmenty([("No", 10, 20, True, "2"), (" zamknij", 30, 40, True, "1"), (" kartę", 40, 50, True, "1"), ("<fin>", 0, 0, True)]), [("<fin>", "No zamknij kartę", 10, "1")])
spr("i gdy słowo było tylko w hipotezie", segmenty([("Tak", 700, 900, False, "3")], [("<fin>", 0, 0, True)]), [("<fin>", "Tak", 700, "3")])
def o_co_prosi(*a):
    """Pierwsza wiadomość do Soniox: ustawienia całego strumienia."""
    petla, ws = asyncio.new_event_loop(), Ws()
    async def polaczenie(): return ws
    ucho.Rozpoznawanie.zacznij(types.SimpleNamespace(petla=petla, polaczenie=polaczenie, slowa=lambda: None), *a); petla.run_until_complete(asyncio.sleep(0.05))
    return json.loads(ws.wyslane[0])
spr("Soniox dostaje polecenie, żeby sam zdań nie zamykał", o_co_prosi()["enable_endpoint_detection"], False)
u = o_co_prosi(True); spr("  a w hałasie, żeby zamykał, ale niepochopnie", (u["enable_endpoint_detection"], u["endpoint_sensitivity"]), (True, -1.0))
spr("  reszta ustawień jest ta sama", {k: v for k, v in u.items() if "endpoint" not in k}, {k: v for k, v in o_co_prosi().items() if "endpoint" not in k})
# sieć wraca po chwili: Mac się budzi albo Wi-Fi zmienia nadajnik. Do 24.12.2026 pierwsze zdanie po otwarciu klapy przepadało („nodename nor servname provided”)
def laczenie(bledy, zapas=None, wiek=0.0):
    """Ile razy trzeba było się łączyć i czym się skończyło. bledy: co wychodzi z kolejnych prób, zanim połączenie się uda."""
    r = ucho.Rozpoznawanie.__new__(ucho.Rozpoznawanie); prob = []
    async def _polacz():
        prob.append(time.time())
        if bledy: raise bledy.pop(0)
        return types.SimpleNamespace(close_code=None, nazwa="nowe")
    async def raz():
        r.zapas, r.zapas_od = None, time.time() - wiek
        if zapas is not None: r.zapas = asyncio.ensure_future(asyncio.sleep(0, zapas))
        r._polacz, r._przygotuj = _polacz, lambda: None
        return (await r.polaczenie()).nazwa
    od = time.time()
    try: wynik = asyncio.new_event_loop().run_until_complete(raz())
    except Exception as blad: wynik = type(blad).__name__
    return wynik, len(prob), time.time() - od
import socket
brak = lambda ile: [socket.gaierror(8, "nodename nor servname provided") for _ in range(ile)]
w = laczenie(brak(2)); spr("bez sieci przez chwilę: łączy się, gdy tylko sieć wróci", (w[:2], w[2] < 2), (("nowe", 3), True))
stare, ucho.BEZ_SIECI_S = getattr(ucho, "BEZ_SIECI_S", None), 0.5; w = laczenie(brak(99)); ucho.BEZ_SIECI_S = stare; spr("sieć nie wraca: mówi o tym, zamiast czekać bez końca", (w[0], w[2] < 1.5), ("BrakSieci", True))
w, st, _ = bieg(G(1) + C(3), ({40: ["siec"]}, ""), ({45: [("<end>", "Zamknij.")]}, "")); spr("  i nie zaczyna tego czekania drugi raz", (w, len(st)), ([("blad", None)], 1))
w = laczenie([RuntimeError("402 brak środków")]); spr("a inny błąd zgłasza od razu", (w[:2], w[2] < 0.2), (("RuntimeError", 1), True))
ZAPAS = types.SimpleNamespace(close_code=None, nazwa="zapasowe")
spr("połączenie z zapasu jest od ręki", laczenie([], ZAPAS)[:2], ("zapasowe", 0))
spr("ale nie takie, które przespało sen Maca", laczenie([], ZAPAS, 600)[:2], ("nowe", 1))
spr("Soniox jest o to proszony", ucho.KONFIGURACJA.get("enable_speaker_diarization"), True)
# serwer w Europie, gdy jest do niego klucz
import os
for klucze, ma in [({"SONIOX_API_KEY": "a"}, (ucho.SONIOX, "a")), ({"SONIOX_API_KEY": "a", "SONIOX_API_KEY_EU": "b"}, ("wss://stt-rt.eu.soniox.com/transcribe-websocket", "b")), ({}, (ucho.SONIOX, ""))]:
    os.environ.pop("SONIOX_API_KEY", None); os.environ.pop("SONIOX_API_KEY_EU", None); os.environ.update(klucze)
    spr(f"adres i klucz przy {sorted(klucze)}", ucho.serwer(), ma)
# suwaki z notcha: (próg, ile razy ponad szum, cierpliwość)
DZIS = [ucho.PROG_MOWY, ucho.NAD_SZUMEM, ucho.CISZA_KONCA_S]
ZDANIE = {20: [("hip", "Zamknij")], 48: [("<end>", "Zamknij kartę.")]}
P = lambda ile, s: [(rng.standard_normal(480) * ile).astype(np.float32) for _ in range(round(s / .03))]
w, _, wsz = bieg(G(1) + C(4), (dict(ZDANIE), ""), strojenie=DZIS); spr("suwaki na swoich miejscach niczego nie zmieniają", (w, kiedy(wsz, "tekst")[3] < 1.0), ([T("Zamknij kartę.")], True))
w, _, wsz = bieg(G(1) + C(5), (dict(ZDANIE), ""), strojenie=[*DZIS[:2], 2.5]); spr("cierpliwa czeka dalej, choć Soniox uznał, że to koniec", (w, 1.9 < kiedy(wsz, "tekst")[3] < 2.4), ([T("Zamknij kartę.")], True))
w, *_ = bieg(G(1) + C(1.2) + G(1) + C(5), ({20: [("hip", "Zamknij")], 48: [("<end>", "Zamknij kartę.")], 120: [("<end>", "I odpal Safari.")]}, ""), strojenie=[*DZIS[:2], 2.5]); spr("i skleja to, co padło po namyśle", len(w), 1)
w, _, wsz = bieg(G(1) + C(3), ({20: [("hip", "Zamknij")], "wczesny": ["Zamknij kartę."]}, ""), strojenie=[*DZIS[:2], 0.7]); spr("szybka kończy wcześniej", kiedy(wsz, "tekst")[3] < 0.6, True)
w, st, _ = bieg(P(0.006, 1) + C(3), (dict(ZDANIE), ""), strojenie=[0.02, 4.0, 1.2]); spr("słuch w dół: cicha rozmowa obok jej nie budzi", (w, st), ([], []))
w, *_ = bieg(P(0.004, 1) + C(3), (dict(ZDANIE), ""), strojenie=[0.0025, 1.6, 1.2]); spr("słuch w górę: słyszy szept", w, [T("Zamknij kartę.")])
# pierwsza sekunda po włączeniu mikrofonu mierzy szum, ale kto klika notch i od razu mówi, nie może stracić początku zdania
def od_razu(dzwiek, *scen):
    scen = list(scen); wyj = queue.Queue(); it = iter(dzwiek); st = []
    def zacznij(gwar=False): st.append(Strumien(*(scen.pop(0) if scen else ({}, "")))); return st[-1]
    ucho.przetwarzaj(lambda: next(it, None), wyj, types.SimpleNamespace(value=0.0), types.SimpleNamespace(zacznij=zacznij))
    return [(z[0], z[1] if z[0] == "tekst" else None) for z in list(wyj.queue) if z[0] in ("tekst", "puste", "blad")], st
MOWA = lambda s: [b for _ in range(round(s / .36)) for b in G(.24) + C(.12)]   # sylaby i krótkie przerwy między nimi
w, st = od_razu(C(.1) + MOWA(1.8) + C(3), ({20: [("hip", "Sowa, otwórz")], 70: [("<end>", "Sowa, otwórz Safari.")]}, "")); spr("mówi od razu po włączeniu: zdanie całe", (w, len(st) == 1 and st[0].n >= 55), ([T("Sowa, otwórz Safari.")], True))
w, st = od_razu(C(.1) + MOWA(1.8) + C(3) + P(.03, 1) + C(3), ({20: [("hip", "Sowa, otwórz")], 70: [("<end>", "Sowa, otwórz Safari.")]}, ""), (dict(ZDANIE), "")); spr("a jego głos nie podnosi progu, więc następne, cichsze, też słychać", w, [T("Sowa, otwórz Safari."), T("Zamknij kartę.")])
w, st = od_razu(C(.1) + MOWA(.6) + [ucho.WYCISZONA] + C(1.2) + G(1) + C(3), (dict(ZDANIE), "")); spr("wyciszenie w tej sekundzie: co padło przed nim, nie idzie nigdzie", (w, len(st), st[0].n < 90), ([T("Zamknij kartę.")], 1, True))
w, st = od_razu(C(.1) + MOWA(.6) + [ucho.WYCISZONA] + MOWA(1.2) + C(3), ({40: [("<end>", "Nowe zdanie.")]}, "")); spr("i nie wraca po odciszeniu", (w, len(st), st[0].n <= 75), ([T("Nowe zdanie.")], 1, True))
w, st = od_razu(C(1.2) + G(1) + C(3), (dict(ZDANIE), "")); spr("cisza na początku: jak dotąd", w, [T("Zamknij kartę.")])
# przerwa w sieci to nie dowód, że w pokoju szumi
w, *_ = bieg(MOWA(7) + C(3) + P(.03, 1) + C(3), ({"laczy": 230, 235: [("hip", "Najpierw otwórz")], 300: [("<end>", "Najpierw otwórz pocztę.")]}, "Najpierw otwórz pocztę."), (dict(ZDANIE), "")); spr("połączenie otwierało się siedem sekund: ucho nie przyzwyczaja się do głosu jak do szumu", w[:2], [T("Najpierw otwórz pocztę."), T("Zamknij kartę.")])
# komunikat mówi, co jest nie tak: 23.12.2026 przez 20 minut było „brak połączenia”, a skończyły się środki
for kod, ma in (("402 Balance exhausted", "środki"), ("401 Unauthorized", "klucz"), ("503 busy", "połączenia")):
    spr(f"błąd {kod}", ma in ucho.czemu(RuntimeError(kod)), True)
class Odmowa(Exception):
    """Soniox odmawia już przy łączeniu: websockets niesie wtedy kod w odpowiedzi, a nie w tekście."""
    def __init__(s, kod): s.response = types.SimpleNamespace(status_code=kod); super().__init__(f"server rejected WebSocket connection: HTTP {kod}")
spr("odmowa przy łączeniu", ["środki" in ucho.czemu(Odmowa(402)), "klucz" in ucho.czemu(Odmowa(401)), "połączenia" in ucho.czemu(Odmowa(500))], [True] * 3)
print("BŁĘDÓW:", zle); sys.exit(bool(zle))
