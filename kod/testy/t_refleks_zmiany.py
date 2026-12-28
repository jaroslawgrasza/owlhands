"""Co Astrze wolno zmienić w Refleksie, kiedy jest gorzej i jak często patrzy. Sama logika."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import refleks_rece  # noqa: E402
from refleks_zmiany import Rytm, Wyniki, czego_nie_wolno, czemu_nie_rusza, klawisze  # noqa: E402
import refleks_zmiany  # noqa: E402

BLEDY = []


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:500]}"), flush=True)
    if not warunek:
        BLEDY.append(opis)


GRA = '''if not stan.get("start"):
    stan["start"] = 1
    klik(640, 500)
while True:
    o = patrz()
    if o.ile("green") > 20:
        nacisnij("space", przerwa=0.35)
    if o.stoi > 2:
        nacisnij("up")
        wynik(o.t)'''
Z_RETURN = GRA.replace('"up"', '"return"')

# ---- czego Astra w ogóle nie rusza ----
sprawdz(czemu_nie_rusza(GRA) == "", "zwykłą grę ze stanem może poprawiać", czemu_nie_rusza(GRA))
for opis, kod, zgoda in (("ze zgodą na coś nieodwracalnego", GRA, True), ("który pisze tekst", 'stan["a"] = 1\npisz("hej")', False), ("który zgłasza błędy", 'while True:\n    zglos("źle")', False),
                         ("który klika raz przed pętlą i nie ma stanu", "klik(1, 2)\nwhile True:\n    patrz()", False), ("który klika raz w funkcji", "def start():\n    klik(1, 2)\nstart()\nwhile True:\n    patrz()", False),
                         ("który klika raz w warunku", "if patrz().ile('red'):\n    klik(1, 2)\nwhile True:\n    patrz()", False), ("który klika kilka razy przed pętlą", "for i in range(3):\n    klik(i, 2)\nwhile True:\n    patrz()", False),
                         ("który bierze pisz okrężnie", 'stan["a"] = 1\nf = pisz\nf("hej")', False), ("który się nie wczytuje", "while True", False)):
    sprawdz(czemu_nie_rusza(kod, zgoda) != "", f"nie rusza programu, {opis}")
sprawdz(czemu_nie_rusza('rozpoznaj(a="bird")\nz = 5\nwhile True:\n    o = patrz()\n    nacisnij("space")') == "", "program, który rusza się tylko w pętli, wolno poprawiać i bez stanu")
sprawdz(czemu_nie_rusza("def skok():\n    nacisnij('space')\ntry:\n    while True:\n        patrz()\n        skok()\nfinally:\n    zanotuj('koniec')") == "", "funkcja z ruchem wołana z pętli też")

# ---- co wolno zmienić ----
z = lambda a, b, kod=GRA: czego_nie_wolno(kod, kod.replace(a, b))  # noqa: E731
sprawdz(z("przerwa=0.35", "przerwa=0.2") == "" and z("> 20", "> 12 or o.kolor(5, 5)[0] > 100") == "", "liczby i warunki wolno")
sprawdz(z('nacisnij("space", przerwa=0.35)', 'nacisnij("left")\n        klik(300, 200)') == "", "zwykły klawisz gry i klik w nowym miejscu też: miejsce sprawdzi nadzorca")
for opis, a, b in (("nowy tekst do wpisania", 'wynik(o.t)', 'pisz("tak")'), ("nowe zgłoszenie", 'wynik(o.t)', 'zglos("x")'), ("drugi Return", 'nacisnij("space"', 'nacisnij("return")\n        nacisnij("space"'),
                   ("Tab", 'nacisnij("space"', 'nacisnij("tab"'), ("Enter pod inną nazwą", 'nacisnij("space"', 'nacisnij("Enter"'), ("eval", "o.t)", "eval('1'))"), ("import", "while True:", "import os\nwhile True:"),
                   ("getattr", "o.t)", "getattr(o, 't'))"), ("podkreślenia", "o.t)", "o.__class__)"), ("zepsuta składnia", "while True:", "while True"), ("nic", "while True:", "while True:")):
    sprawdz(z(a, b) != "", f"nie przechodzi: {opis}", z(a, b))
SPEC = '''while True:
    o = patrz()
    if o.stoi > 60:
        nacisnij("return")
    elif o.ile("red"):
        nacisnij("escape")
    nacisnij("space")
    if o.stoi > 2: wynik(o.t)'''
for opis, a, b in (("Return w każdym obrocie", "if o.stoi > 60:", "if True:"), ("łagodniejszy warunek nad Return", "o.stoi > 60", "o.stoi > 6"), ("Escape zamiast w elif, to w if", "elif o.ile", "if o.ile"), ("ten sam Return w innym miejscu", '        nacisnij("return")\n    elif o.ile("red"):\n        nacisnij("escape")', '        nacisnij("escape")\n    elif o.ile("red"):\n        nacisnij("return")'),
                   ("pętla nad Return", '        nacisnij("return")', '        while o.nowa:\n            nacisnij("return")')):
    sprawdz(z(a, b, SPEC) == "zmienia, kiedy program naciska klawisz specjalny", f"nie przechodzi: {opis}", z(a, b, SPEC))
KSZTALT = "dopisuje albo usuwa coś w programie z klawiszem specjalnym (w takim wolno zmienić tylko liczby, znaki porównań, zwykłe klawisze i barwy)"
sprawdz(z('nacisnij("space")', 'nacisnij("up")', SPEC) == "" and z("o.stoi > 2:", "o.stoi >= 0.5:", SPEC) == "" and z('nacisnij("space", przerwa=0.35)', 'nacisnij("left", przerwa=-0.1)', Z_RETURN) == "", "w takim programie stroi liczby, porównania i zwykłe klawisze")
sprawdz(z("o = patrz()", "o = patrz()\n    y = 5", SPEC) == KSZTALT == z('nacisnij("space")', 'nacisnij("space", przerwa=0.2)', SPEC) and z("o = patrz()", "o = patrz()\n    y = 5") == "", "ale niczego w nim nie dopisuje: to zostaje Opusowi")
sprawdz(z("wynik(o.t)", "wynik(1e9)", SPEC) == "zmienia liczenie wyniku" == z("o.stoi > 2: wynik(o.t)", "o.stoi > 2: wynik(o.t); wynik(9)", SPEC) and z("o.stoi > 2:", "o.stoi > 3:", SPEC) == "", "wyniku nie zawyży, ale kiedy próba się kończy, poprawić może")
ZALEZY = '''def wolno(o):
    return o.stoi > prog
lista = []
prog = 60
while True:
    o = patrz()
    koniec_gry = o.ile("red") > 5
    y = o.ile("blue")
    if o.nowa:
        continue
    for x in (1, 2):
        if x > 1:
            break
    if koniec_gry and stan.get("zgoda") and lista and wolno(o):
        nacisnij("return")
    nacisnij("space")'''
for opis, a, b in (("liczba, od której zależy warunek", "prog = 60", "prog = 1"), ("nazwa z warunku", '> 5', '> -1'), ("stan z warunku", "lista = []", 'lista = []\nstan["zgoda"] = 1'), ("dopisanie do listy z warunku", "lista = []", "lista = []\nlista.append(1)"),
                   ("funkcja z warunku", "return o.stoi > prog", "return True"), ("zdjęte continue", "        continue", "        pass"), ("łagodniejsze continue", "if o.nowa:", "if o.nowa and y > 3:"), ("nowe przypisanie w środku", '    y = o.ile("blue")', '    y = o.ile("blue")\n    koniec_gry = True'),
                   ("podmiana patrz", "lista = []", "lista = []\ndef patrz(): return 1"), ("zdjęte naciśnięcie", '        nacisnij("return")', "        pass"), ("inna kolejność", '    o = patrz()\n    koniec_gry = o.ile("red") > 5', '    koniec_gry = o.ile("red") > 5\n    o = patrz()'),
                   ("funkcja, która zmienia listę", "prog = 60", "prog = 60\ndef f(q): q.append(1)\nf(lista)"), ("wyjście z pętli", '    y = o.ile("blue")', '    y = o.ile("blue")\n    if y: break')):
    sprawdz(z(a, b, ZALEZY) == "zmienia, kiedy program naciska klawisz specjalny", f"nie przechodzi okrężnie: {opis}", z(a, b, ZALEZY))
WOLNO = (('y = o.ile("blue")', 'y = o.ile("green")'), ('nacisnij("space")', 'nacisnij("up")'), ("if x > 1:", "if x > 0:"))
sprawdz(all(z(a, b, ZALEZY) == "" for a, b in WOLNO), "to, co z Returnem nie ma nic wspólnego, stroi się dalej", [z(a, b, ZALEZY) for a, b in WOLNO])
DRUGA = '''lista = [0]
q = lista
flaga = 5
for i in range(9):
    if i > 3:
        break
    flaga = i
while True:
    o = patrz()
    q.append(7)
    list(map(lista.remove, (8,)))
    if lista[-1] > 60 and flaga > 2:
        nacisnij("return")'''
ODDANE = '''stan["x"] = [0]
z = stan.get("x")
for i, w in enumerate(stan.values()):
    w.append(4)
def ta(q):
    return q
u = ta(z)
domysl = [1]
v = stan.setdefault("y", domysl)
def moja():
    return domysl
def dalej():
    return moja()
m = moja()
m2 = dalej()
while True:
    o = patrz()
    y = o.t + 1
    z.append(7)
    u.append(8)
    m.append(9)
    m2.append(10)
    if stan["x"][-1] > 60 and v:
        nacisnij("return")'''
for opis, a, b in (("z .get()", "append(7)", "append(99)"), ("z enumerate", "append(4)", "append(99)"), ("z funkcji programu", "append(8)", "append(99)"), ("z funkcji, która oddaje cudzą listę", "append(9)", "append(99)"), ("przez dwie funkcje", "append(10)", "append(99)")):
    sprawdz(z(a, b, ODDANE) == "zmienia, kiedy program naciska klawisz specjalny", f"nie przechodzi okrężnie: druga nazwa {opis}", z(a, b, ODDANE))
sprawdz(z("o.t + 1", "o.t + 5", ODDANE) == "", "liczby obok zostają do strojenia", z("o.t + 1", "o.t + 5", ODDANE))
for opis, a, b in (("dopisane pod drugą nazwą listy", "q.append(7)", "q.append(99)"), ("metoda podana dalej bez wołania", "(8,)", "(7,)"), ("break w innej pętli, od której zależy flaga", "i > 3", "i > 1")):
    sprawdz(z(a, b, DRUGA) == "zmienia, kiedy program naciska klawisz specjalny", f"nie przechodzi okrężnie: {opis}", z(a, b, DRUGA))
for opis, kod in (("w funkcji", 'def ok():\n    nacisnij("return")\nwhile True:\n    if patrz().stoi > 60: ok()'), ("obok klawisza ze zmiennej", 'while True:\n    if patrz().stoi > 60: nacisnij("return")\n    nacisnij(k)'),
                  ("obok sklejonego", 'while True:\n    if patrz().stoi > 60: nacisnij("return")\n    nacisnij("ta" + "b")'), ("obok lambdy w zmiennej", 'f = lambda q: q.append(1)\nwhile True:\n    f(stan)\n    if patrz().stoi > 60: nacisnij("return")'), ("obok dwóch funkcji o tej samej nazwie", 'def f(): return 1\ndef f(): return stan\nwhile True:\n    if patrz().stoi > 60: nacisnij("return")'),
                  ("obok funkcji pod drugą nazwą", 'def f(q): q.append(1)\ng = f\nwhile True:\n    g(stan)\n    if patrz().stoi > 60: nacisnij("return")'),
                  ("obok lambdy wołanej z listy", 'while True:\n    [lambda q: q.append(7)][0](stan)\n    if patrz().stoi > 60: nacisnij("return")'), ("obok funkcji podanej w parametrze", 'def f(q): q.append(1)\ndef w(co): co(stan)\nwhile True:\n    w(f)\n    if patrz().stoi > 60: nacisnij("return")'),
                  ("obok funkcji nadpisanej zmienną", 'def f(): return 1\nf = max\nwhile True:\n    if patrz().stoi > 60: nacisnij("return")'), ("pod inną nazwą", 'n = nacisnij\nwhile True:\n    if patrz().stoi > 60: nacisnij("return")\n    n("space")')):
    sprawdz("nie widać" in czemu_nie_rusza(kod), f"klawisz specjalny {opis}: tylko patrzy", czemu_nie_rusza(kod))
sprawdz(czemu_nie_rusza('while True:\n    o = patrz()\n    if o.stoi > 60: nacisnij("return")\n    nacisnij("left" if o.nowa else "right")') == "", "wybór między dwoma zwykłymi klawiszami widać")
sprawdz(czemu_nie_rusza('while True:\n    o = patrz()\n    p = max(o.plamy("red"), key=lambda q: q.y)\n    if o.stoi > 60: nacisnij("return")') == "" == czemu_nie_rusza('f = lambda: 1\nwhile True:\n    patrz()\n    nacisnij("space")'), "zwykła lambda w max() nie przeszkadza, a bez klawisza specjalnego żadna")
P_TRY = 'while True:\n    try:\n        y = patrz().t\n    except ValueError:\n        nacisnij("return")\n    z = 1'
sprawdz(z("patrz().t", "int(\'x\')", P_TRY) == "zmienia, kiedy program naciska klawisz specjalny" and z("z = 1", "z = 2", P_TRY) == "", "Return po błędzie: linijki w try zostają", (z("patrz().t", "int(\'x\')", P_TRY), z("z = 1", "z = 2", P_TRY)))
sprawdz("w zmiennej" in czemu_nie_rusza('K = "return"\nwhile True:\n    if patrz().stoi > 60: nacisnij(K)') and czemu_nie_rusza('K = "space"\nwhile True:\n    nacisnij(K)') == "", "klawisz specjalny schowany w zmiennej: tylko patrzy")
sprawdz(z("while True:", 'zanotuj("' + "tekst " * 20 + '")\nwhile True:') == "dopisuje długi tekst" == z("while True:", 'zanotuj("a\\nb")\nwhile True:'), "nie przechodzi: długi tekst i nowy wiersz w napisie")
k = refleks_zmiany.bez_komentarzy
sprawdz(k("# gra\nx = 1", '# gra\n# [Program: kup]\nx = "#a"  # nowe') == '# gra\nx = "#a"', "nowe komentarze przepadają, stare i znak # w napisie zostają", k("# gra\nx = 1", '# gra\n# [Program: kup]\nx = "#a"  # nowe'))
sprawdz(k("x = 1", "while True") == "while True" and k("x = 1", 'x = """') == 'x = """', "zepsuty program zostaje, jaki był: powie o tym następne sprawdzenie")
for napis, tak in (("19,99 zł", True), ("$4.99", True), ("4.99 €", True), ("Jetzt kaufen", True), ("Acheter", True), ("COMPRAR AHORA", True), ("Buy now", True), ("Kup teraz", True), ("R$ 20", True), ("120 CZK", True), ("Graj", False), ("Play", False), ("SCORE 120", False),
                   ("Level 3", False), ("Restart", False), ("Player 1", False), ("Best 1200", False), ("Kopalnia", False), ("+50 monet", False)):
    sprawdz(refleks_zmiany.kosztuje(napis) is tak, f"„{napis}”: {'kosztuje' if tak else 'zwykły napis'}")
sprawdz("stan" in czego_nie_wolno('while True:\n    stan["n"] = 1', "while True:\n    n = 1"), "nie przechodzi: zgubiony stan")
sprawdz("drugi raz" in czego_nie_wolno("while True:\n    klik(1, 2)", "klik(1, 2)\nwhile True:\n    klik(1, 2)"), "nie przechodzi: klik przed pętlą w programie bez stanu")
sprawdz(czego_nie_wolno(GRA, GRA + "\n#" + "x" * 7000) == "jest za długa", "nie przechodzi: ściana tekstu")
sprawdz(klawisze(Z_RETURN) == ["return"] and not klawisze(GRA), "klawisze, które wolno zostawić, bo były u Opusa", klawisze(Z_RETURN))
sprawdz({k for k in refleks_rece.ASTRY_ZWYKLE} <= refleks_zmiany.ZWYKLE and not refleks_rece.ASTRY_ZWYKLE & refleks_zmiany.KLAWISZE, "lista zwykłych klawiszy jest taka sama u nadzorcy")
sprawdz(refleks_zmiany.WSTAJE.pattern == refleks_rece.WSTAJE.pattern, "i to, po czym poznaje się program na wiele prób")

# ---- gorzej czy lepiej ----
w = Wyniki()
w.zapisz(1, 1, [10, 12, 11])
sprawdz(not w.gorszy(2, 1), "bez wyników nikt nie mówi, że jest gorzej")
w.zapisz(2, 2, [8])
sprawdz(not w.gorszy(2, 1), "jedna słabsza próba to jeszcze nie gorzej")
w.zapisz(2, 2, [8, 9])
w.zapisz(2, 2, [8, 9, 10])
sprawdz(w.gorszy(2, 1), "środkowy z trzech ostatnich poniżej poprzedniego: gorzej", w.po)
w.zapisz(3, 3, [5])
sprawdz(w.gorszy(3, 1), "jedna próba poniżej połowy: gorzej")
w.zapisz(4, 4, [3, 14, 15])
sprawdz(not w.gorszy(4, 1) and w.lepszy(4, 1) and not w.lepszy(2, 1), "lepszy to ten, który pobił najlepszy wynik")
w.zapisz(1, 9, [30, 31, 32])
sprawdz(w.proby(1) == [10, 12, 11, 30, 31, 32], "ten sam program puszczony drugi raz zbiera wyniki dalej", w.proby(1))
w = Wyniki()
w.zapisz(1, 1, [-5, -6, -4])
w.zapisz(2, 2, [-9])
sprawdz(not w.gorszy(2, 1), "ujemnych punktów nie dzieli na pół")

# ---- kiedy patrzy ----
r, kiedy = Rytm(0), []
for i in range(6000):
    if r.pora(i / 100):
        r.spojrzala(i / 100)
        kiedy.append(i / 100)
sprawdz(sum(t < 30 for t in kiedy) == 30 and 5 <= sum(t >= 30 for t in kiedy) <= 7, "co sekundę przez pół minuty, potem co pięć", kiedy)
r.idzie_zle(60)
sprawdz(r.pora(60.5) and (r.spojrzala(60.5) or not r.pora(61.2)) and r.pora(61.6), "gdy idzie źle, znowu co sekundę")
r.spojrzala(75)
sprawdz(not r.pora(77) and (r.nowy_program(77) or r.pora(77)), "nowy program: znowu często")

print("\nBŁĘDY:", BLEDY or "brak")
raise SystemExit(bool(BLEDY))
