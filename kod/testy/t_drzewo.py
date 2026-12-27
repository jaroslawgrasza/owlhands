"""Odczyt drzewa dostępności na podstawionych elementach: nazwy, warstwy, widoczność, odkładanie tego, co poza widokiem, zamknięte menu."""
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import dostepnosc  # noqa: E402
import drzewo  # noqa: E402

BLEDY = []


def sprawdz(jest, ma, opis):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis)
    if jest != ma:
        BLEDY.append(opis)


class W:
    """Węzeł drzewa: rola, ramka, cechy, dzieci."""

    def __init__(self, rola, ramka=None, *dzieci, **cechy):
        self.c = {"AXRole": rola, "ramka": ramka, "AXChildren": list(dzieci), **{"AX" + k: v for k, v in cechy.items()}}
        self.czytany = 0
        for d in dzieci:
            d.c["AXParent"] = self


def paczka(el, atrybuty=drzewo.ATRYBUTY):
    el.czytany += 1
    r = el.c.get("ramka")
    return [(r[:2] if r else None) if a == "AXPosition" else (r[2:] if r else None) if a == "AXSize" else el.c.get(a) for a in atrybuty]


drzewo.paczka = paczka
drzewo.ramka_z = lambda p, r: (*p, *r) if p and r else None
drzewo._atrybut = lambda el, n: el.c.get(n)

pole = W("AXTextField", (20, 60, 200, 24), PlaceholderValue="Szukaj w poczcie", Value="")
imie = W("AXTextField", (120, 100, 200, 24), Value="Jan", TitleUIElement=W("AXStaticText", (20, 100, 60, 20), Value="Imię:"))
haslo = W("AXTextField", (120, 130, 200, 24), Description="Hasło", Subrole="AXSecureTextField", Value="••••")
daleko = W("AXGroup", (0, 3000, 400, 200), W("AXButton", (20, 3010, 80, 24), Title="Na dole"))
lista = W("AXOutline", (0, 200, 400, 900), *[W("AXRow", (0, 200 + i * 20, 400, 20), W("AXCell", (0, 200 + i * 20, 400, 20), W("AXStaticText", (10, 200 + i * 20, 90, 20), Value=f"Wiersz {i}"))) for i in range(40)])
lista.c["AXVisibleRows"] = lista.c["AXChildren"][:5]
arkusz = W("AXSheet", (50, 50, 300, 200), W("AXButton", (60, 200, 80, 24), Title="Zapisz"))
okno = W("AXWindow", (0, 24, 400, 700), W("AXToolbar", (0, 24, 400, 30), W("AXButton", (10, 28, 24, 24), Help="Nowa wiadomość"), W("AXButton", (40, 28, 24, 24), Subrole="AXCloseButton")),
         pole, imie, haslo, W("AXScrollArea", (0, 160, 400, 560), lista, daleko), W("AXButton", (300, 60, 80, 24), W("AXStaticText", (310, 62, 60, 20), Value="Wyślij"), Title="Wyślij", Enabled=False),
         W("AXGroup", (0, 0, 0, 0), W("AXCheckBox", (20, 160, 16, 16), Title="Pamiętaj", Value=1)), arkusz)
schowane = W("AXWindow", (0, 24, 400, 700), W("AXButton", (10, 100, 80, 24), Title="Ze schowanego"), Minimized=True)
plik = W("AXMenuBarItem", (60, 0, 40, 24), W("AXMenu", None, W("AXMenuItem", None, Title="Nowa karta", MenuItemCmdChar="T", MenuItemCmdModifiers=0),
         W("AXMenuItem", None, Title="Zapisz jako…", MenuItemCmdChar="S", MenuItemCmdModifiers=1, Enabled=False), W("AXMenuItem", None, Title=""),
         W("AXMenuItem", None, W("AXMenu", None, W("AXMenuItem", None, Title="PDF…")), Title="Eksportuj jako")), Title="Plik")
pasek = W("AXMenuBar", (0, 0, 1728, 24), W("AXMenuBarItem", (10, 0, 30, 24), W("AXMenu", None, W("AXMenuItem", None, Title="Uśpij")), Title="Apple"), plik)
apl = W("AXApplication", None, okno, schowane, pasek, Title="Poczta", Windows=[okno, schowane], FocusedWindow=okno, MenuBar=pasek)

okna = [(7, (0, 24, 400, 700), 0, "Poczta")]
w = drzewo._czytaj(apl, 7, okna, przedni=True, pasek=True)
po = {e.nazwa or e.inne[:1]: e for e in reversed(w.elementy)}   # przy tej samej nazwie liczy się przycisk, nie napis w nim
sprawdz(w.aplikacja, "Poczta", "nazwa programu")
sprawdz((po["Zapisz"].warstwa, po["Pamiętaj"].warstwa), (2, 1), "okienko jest wyżej niż okno")
sprawdz((po["Nowa wiadomość"].rola, "czerwony przycisk zamykania okna" in po), ("AXButton", True), "przycisk bez nazwy: podpowiedź albo jego rodzaj")
sprawdz([e.inne for e in w.elementy if e.rola == "AXTextField"], [("Szukaj w poczcie",), ("Imię:",), ()], "pole: podpowiedź w środku i etykieta obok")
sprawdz((po["Hasło"].podrola, po["Hasło"].wartosc), ("AXSecureTextField", None), "treści pola na hasło nie czytamy")
sprawdz((po["Pamiętaj"].wartosc, po["Wyślij"].aktywny), (1, False), "stan pola wyboru i wyszarzony przycisk")
napis = next(e for e in w.elementy if e.rola == "AXStaticText" and e.nazwa == "Wyślij")
sprawdz(napis.rodzic.rola, "AXButton", "napis wie, w jakim przycisku leży")
sprawdz([e.nazwa for e in w.elementy if e.nazwa.startswith("Wiersz")], [f"Wiersz {i}" for i in range(5)], "z długiej listy tylko widoczne wiersze")
sprawdz(po["Wiersz 2"].w_wierszu and not po["Pamiętaj"].w_wierszu, True, "wiadomo, co jest wierszem listy")
sprawdz(("Na dole" in po, daleko.c["AXChildren"][0].czytany, "Ze schowanego" in po), (False, 0, False), "to, co poza widokiem i w schowanym oknie, nie zajmuje czasu")
sprawdz([e.nazwa for e in w.elementy if e.rola == "AXMenuBarItem"], ["Apple", "Plik"], "pasek menu widać, zamkniętych menu nie")
poza = {e.nazwa: e for e in drzewo.poza_widokiem(w)}
sprawdz(("Na dole" in poza, "Wiersz 30" in poza, "Wiersz 2" in poza, poza["Na dole"].widoczny), (True, True, False, False), "reszta drzewa na żądanie, bez powtórek")
sprawdz(po["Wiersz 1"].sciezka[:-3] == po["Wiersz 2"].sciezka[:-3] and po["Wiersz 1"].sciezka[:-2] != po["Wiersz 2"].sciezka[:-2], True, "ścieżka mówi, co leży w tym samym miejscu")

t = W("AXTable", (0, 100, 400, 90), *[W("AXRow", (0, 100 + i * 30, 400, 30), W("AXCell", (0, 100 + i * 30, 400, 30), W("AXStaticText", (10, 105 + i * 30, 90, 20), Value=f"Faktura {i}"),
                                      W("AXButton", (300, 105 + i * 30, 60, 20), Title="Usuń"))) for i in (1, 2)])
o = W("AXWindow", (0, 24, 400, 700), t)
el_t = [e for e in drzewo._czytaj(W("AXApplication", None, o, Title="Lista", Windows=[o]), 7, okna, przedni=True, pasek=False).elementy if e.nazwa]
wiersze = {e.nazwa: e.w_wierszu for e in el_t if e.nazwa.startswith("Faktura")}
sprawdz(len(set(wiersze.values())) == 2 and all(isinstance(x, tuple) for x in wiersze.values()), True, "element wie, w którym wierszu leży, a nie tylko, że w jakimś")
sprawdz([e.w_wierszu for e in el_t if e.nazwa == "Usuń"], [wiersze["Faktura 1"], wiersze["Faktura 2"]], "przycisk i napis z jednego wiersza mają ten sam wiersz")


def obok(uchwyt):
    return sorted({str(x) for x in drzewo.wiersz(drzewo.Element("Usuń", "AXButton", el=uchwyt))})


usun_2 = next(e for e in el_t if e.nazwa == "Usuń" and e.w_wierszu == wiersze["Faktura 2"]).el
sprawdz((obok(usun_2), obok(pole)), (["Faktura 2", "Usuń"], []), "co stoi w tym samym wierszu; poza listą nic")
t.c["AXChildren"][1].c["AXChildren"][0].c["AXChildren"][0].c["AXValue"] = "Faktura 77"
sprawdz(obok(usun_2), ["Faktura 77", "Usuń"], "czytane od programu teraz, a nie z poprzedniego odczytu")
ukryj = W("AXButton", (5, 5000, 60, 20), Title="Ukryj")
uklad = W("AXTable", (0, 0, 400, 9000), W("AXRow", (0, 0, 400, 9000), W("AXCell", (0, 0, 400, 9000), W("AXTable", (0, 0, 400, 9000),
          W("AXRow", (0, 0, 400, 20), W("AXCell", (0, 0, 400, 20), W("AXStaticText", (0, 0, 90, 20), Value="Inny wpis"))),
          W("AXRow", (0, 5000, 400, 20), W("AXCell", (0, 5000, 90, 20), ukryj), W("AXCell", (100, 5000, 90, 20), W("AXStaticText", (100, 5000, 90, 20), Value="Ten wpis")))))))
sprawdz(obok(ukryj), ["Ten wpis", "Ukryj"], "strona ułożona w tabelę: liczy się najbliższy wiersz, a nie cała strona, także poza widokiem")
zegar_testu, drzewo.WEZLY = drzewo.WEZLY, 3
sprawdz(drzewo.wiersz(drzewo.Element("Ukryj", "AXButton", el=ukryj)), None, "odczyt urwany w połowie: nie wiadomo, co jest w wierszu")
drzewo.WEZLY = zegar_testu
kafelek = W("AXButton", (5, 5, 60, 20), Title="Graj")
W("AXList", (0, 0, 400, 90), W("AXCell", (0, 0, 400, 30), W("AXStaticText", (0, 0, 90, 20), Value="Utwór"), W("AXCell", (0, 0, 90, 20), kafelek)))
sprawdz(obok(kafelek), ["Graj", "Utwór"], "lista z samych komórek: cała komórka")

# trafienie: macOS bywa niedokładny i podaje dopiero to, w czym element leży
srodek = W("AXButton", (10, 10, 50, 20), Title="Dalej")
grupa = W("AXGroup", (0, 0, 200, 200), srodek)
strona = W("AXWebArea", (0, 0, 400, 400), grupa)
obce = W("AXSheet", (0, 0, 300, 300), W("AXButton", (10, 10, 50, 20), Title="Anuluj"))
srodek.c["AXParent"], grupa.c["AXParent"] = grupa, strona
obce.c["AXChildren"][0].c["AXParent"] = obce
stare_ax2, trafione = drzewo.AX, [None]
okna_byly, drzewo.okna_na_ekranie = drzewo.okna_na_ekranie, lambda: []
drzewo.AX = type("AX", (), {"AXUIElementCopyElementAtPosition": staticmethod(lambda a, x, y, _: (0, trafione[0])), "AXUIElementCreateApplication": staticmethod(lambda pid: None),
                            "AXUIElementSetMessagingTimeout": staticmethod(lambda *a: 0), "AXUIElementSetAttributeValue": staticmethod(lambda *a: 0)})
for co, ma, opis in ((srodek, True, "on sam"), (strona, True, "tylko strona, w której leży"), (obce.c["AXChildren"][0], False, "przycisk z okienka nad nim"), (obce, False, "samo okienko nad nim")):
    trafione[0] = co
    sprawdz(drzewo.trafiony(drzewo.Element("Dalej", "AXButton", el=srodek), 20, 20), ma, f"pod punktem: {opis}")
# kafel na stronie: niewidoczny link na całej jego wielkości to dalej ten kafel, ale przycisk z inną nazwą już nie
tytul = W("AXStaticText", (20, 20, 120, 20), Value="Rower miejski")
nakladka, usun = W("AXLink", (0, 0, 200, 200)), W("AXButton", (20, 20, 120, 20), Title="Usuń")
kafel = W("AXGroup", (0, 0, 200, 200), W("AXGroup", (0, 0, 200, 60), tytul), nakladka, usun)
duzy = W("AXGroup", (0, 0, 900, 800), W("AXGroup", (0, 0, 200, 60), W("AXStaticText", (20, 20, 120, 20), Value="Rower miejski")), W("AXGroup", (0, 0, 900, 800)))
wlasny_atrybut = drzewo._atrybut
drzewo._atrybut = lambda el, n: (lambda r: (r[:2] if n == "AXPosition" else r[2:]) if r else None)(el.c["ramka"]) if n in ("AXPosition", "AXSize") else wlasny_atrybut(el, n)
rower = drzewo.Element("Rower miejski", "AXStaticText", (20, 20, 120, 20), el=tytul)
for co, ma, opis in ((nakladka, True, "niewidoczny link na całym kaflu"), (usun, False, "inny przycisk na tym samym kaflu")):
    trafione[0] = co
    sprawdz((drzewo.trafiony(rower, 80, 30), drzewo.zaslania(rower)), (ma, "Usuń" if co is usun else ""), f"pod punktem: {opis}")
trafione[0] = duzy.c["AXChildren"][1]
sprawdz(drzewo.trafiony(drzewo.Element("Rower miejski", "AXStaticText", (20, 20, 120, 20), el=duzy.c["AXChildren"][0].c["AXChildren"][0]), 80, 30), False, "pod punktem: zasłona na całą stronę")
# na wierzchu leży okno innego programu, np. film w małym okienku: program pytany o ten punkt sam o tym nie wie, więc kliknięty byłby film
film = W("AXButton", (10, 10, 50, 20), Title="Zamknij film")
drzewo.AX.AXUIElementCreateSystemWide, drzewo.AX.AXUIElementCopyElementAtPosition = lambda: "system", lambda a, x, y, _: (0, w_systemie) if a == "system" else (0, srodek)
dalej = drzewo.Element("Dalej", "AXButton", (10, 10, 50, 20), el=srodek, pid=42)
SAFARI, FILM = (42, (0, 0, 1280, 800), 0, "Safari"), (77, (0, 0, 320, 180), 3, "PIPAgent")
for okna_teraz, w_systemie, ma, opis in (([FILM, SAFARI], film, (False, "Zamknij film"), "film nad przyciskiem"), ([(77, (600, 0, 320, 180), 3, "PIPAgent"), SAFARI], film, (True, "Dalej"), "film obok"),
                                         ([FILM, SAFARI], None, (True, "Dalej"), "cudze okno, o którym system nic nie mówi"), ([], film, (True, "Dalej"), "ikona na biurku, która nie ma okna"),
                                         ([(88, (0, 0, 900, 600), 8, "Open and Save Panel Service (Safari)"), SAFARI], srodek, (True, "Dalej"), "panel zapisu, który rysuje inny proces"),
                                         ([(1, (0, 0, 1280, 800), 25, "wyspa"), SAFARI], film, (True, "Dalej"), "przezroczysta nakładka")):
    drzewo.okna_na_ekranie = lambda: okna_teraz
    sprawdz((drzewo.trafiony(dalej, 35, 20), drzewo.zaslania(dalej)), ma, f"na wierzchu: {opis}")
drzewo.okna_na_ekranie = lambda: [FILM, SAFARI]
w_systemie = film
sprawdz(drzewo.trafiony(drzewo.Element("Kopiuj", "AXMenuItem", (10, 10, 50, 20), el=srodek, pid=42, warstwa=3), 35, 20), True, "otwarte menu jest nad każdym oknem")
drzewo.okna_na_ekranie = okna_byly
drzewo._atrybut, drzewo.AX = wlasny_atrybut, stare_ax2

# program, który nie odpowiada: jedno pytanie i koniec, a nie pół sekundy na każdy element
pytania, drzewo.paczka = [], lambda el, atr=None: (pytania.append(el), (_ for _ in ()).throw(drzewo.Milczy))[1]
zawieszony = drzewo.Widok([], pid=7, okna=[])
drzewo._obejdz([(W("AXWindow", (0, 0, 9, 9)), 0, (0, 0, 9, 9), 1, (i,), None, False) for i in range(50)], zawieszony, time.time() + 9, cale=False)
sprawdz((len(pytania), zawieszony.milczy, zawieszony.niepelny), (1, True, True), "zawieszony program: odczyt kończy się po pierwszym pytaniu bez odpowiedzi")
pytania.clear()
menu_z = W("AXApplication", None, MenuBar=W("AXMenuBar", None, *[W("AXMenuBarItem", None, W("AXMenu", None, *[W("AXMenuItem", None, Title=f"P{i}") for i in range(30)]), Title=f"M{j}") for j in range(5)]))
sprawdz((drzewo._menu(menu_z), len(pytania), drzewo._menu(menu_z).urwane), ([], 1, True), "menu zawieszonego programu tak samo, i wiadomo, że to nie całe")
drzewo.paczka = paczka
stare_ax3, pytane = drzewo.AX, []
drzewo.AX = type("AX", (), {"AXUIElementCreateApplication": staticmethod(lambda pid: ("apl", pid)), "AXUIElementSetMessagingTimeout": staticmethod(lambda *a: 0),
                            "AXUIElementSetAttributeValue": staticmethod(lambda *a: drzewo.NIE_ODPOWIADA), "AXUIElementCopyAttributeValue": staticmethod(lambda a, n, _: (pytane.append(a), (drzewo.NIE_ODPOWIADA, None))[1])})
sprawdz([drzewo._czytaj_inny(4321, [], .5).milczy, drzewo._czytaj_inny(4321, [], .5).milczy, len(pytane)], [True, False, 1], "zawieszony program z tyłu: przez chwilę w ogóle go nie pytamy")
sprawdz(4321 in drzewo._obudzone, False, "drzewo Electrona włączymy, gdy program znowu odpowie")
przedni_byl, drzewo.przedni, drzewo.okna_na_ekranie = drzewo.przedni, (lambda: 4321), (lambda: [])
sprawdz((drzewo.przod().milczy, drzewo.menu()), (True, []), "zawieszony program z przodu: pusty widok, bez czekania")
drzewo.przedni, drzewo.okna_na_ekranie, drzewo.AX = przedni_byl, dostepnosc.okna_na_ekranie, stare_ax3

# obraz: odczyt, który się zawiesi, nie może zatrzymać pracy
drzewo.zrodlo_obrazu, prawdziwe_napisy = (lambda: (None, 2)), drzewo.napisy
drzewo.napisy = lambda obraz: [("Zapisz plik", lambda od, ile: (100, 40, 60, 20))]
w0 = drzewo.Widok([], pid=7, aplikacja="Gra")
sprawdz([(e.nazwa, e.ramka) for e in drzewo.z_obrazu(w0, "Zapisz")], [("Zapisz plik", (50, 20, 30, 10))], "nazwa z obrazu: cały wiersz, a miejsce to szukane słowo, w punktach ekranu")
sprawdz([drzewo.z_obrazu(w0, n) for n in ("…", "/", "ę", "a", "")], [[]] * 5, "sam znak pasowałby do czegokolwiek, więc go na obrazie nie szukamy")
drzewo.napisy = lambda obraz: time.sleep(1) or [("Zapisz plik", lambda od, ile: (100, 40, 60, 20))]
t = time.time()
sprawdz((drzewo.z_obrazu(w0, "Zapisz", limit_s=.2), time.time() - t < .5), ([], True), "odczyt, który się zawiesił, nie zatrzymuje pracy")
t = time.time()
sprawdz((drzewo.z_obrazu(w0, "Zapisz"), time.time() - t < .1), ([], True), "a póki wisi, następny na niego nie czeka")
time.sleep(1.1)
sprawdz(len(drzewo.z_obrazu(w0, "Zapisz")), 1, "gdy się skończy, odczyt znowu działa")
drzewo.napisy = lambda obraz: 1 / 0
sprawdz((drzewo.z_obrazu(w0, "Zapisz"), drzewo.z_obrazu(w0, "Zapisz")), ([], []), "błąd odczytu to brak nazwy, nie awaria")
drzewo.napisy, drzewo.zrodlo_obrazu = prawdziwe_napisy, None

sw = W("AXWindow", (0, 24, 400, 700), W("AXStaticText", (20, 60, 80, 20), Value="Bluetooth"), W("AXButton", (120, 60, 40, 20), Subrole="AXSwitch", Value=0), W("AXCheckBox", (120, 90, 40, 20), Subrole="AXToggle", Description="Wycisz", Value=1))
s = drzewo._czytaj(W("AXApplication", None, sw, Title="Ustawienia", Windows=[sw]), 7, okna, przedni=True, pasek=False)
sprawdz([(e.rola, e.wartosc) for e in s.elementy if e.rola != "AXStaticText"], [("AXSwitch", 0), ("AXSwitch", 1)], "przełącznik, który macOS nazywa przyciskiem, to dalej przełącznik")

# przewijanie suwakiem: treść 3000 punktów w oknie 300
pasek_p = W("AXScrollBar", (140, 0, 20, 302), Value=0.0)
guziki = [W("AXButton", (4, i * 30, 130, 26), Title=f"P{i}") for i in range(100)]
obszar = W("AXScrollArea", (0, 0, 160, 300), *guziki, pasek_p, VerticalScrollBar=pasek_p)


def ustaw(el, atrybut, v):
    el.c["AX" + atrybut.removeprefix("AX")] = v
    for i, g in enumerate(guziki):
        g.c["ramka"] = (4, i * 30 - v * (3000 - 4 - 300), 130, 26)
    return 0


stare_ax, drzewo.AX = drzewo.AX, type("AX", (), {"AXUIElementSetAttributeValue": staticmethod(ustaw), "AXUIElementPerformAction": staticmethod(lambda el, a: -25206)})
prawdziwy_atrybut, drzewo._atrybut = drzewo._atrybut, lambda el, n: (lambda r: r[:2] if n == "AXPosition" else r[2:])(el.c["ramka"]) if n in ("AXPosition", "AXSize") and el.c.get("ramka") else el.c.get(n)
for i in (0, 60, 99):
    e = drzewo.Element(f"P{i}", "AXButton", el=guziki[i])
    wynik = drzewo.przewin(e), 0 <= drzewo.ramka(e)[1] and drzewo.ramka(e)[1] + 26 <= 300
    sprawdz(wynik, (True, True), f"suwak ustawiony tak, że widać P{i}")
drzewo.AX, drzewo._atrybut = stare_ax, prawdziwy_atrybut

# zasłonięte innym programem
w2 = drzewo._czytaj(apl, 7, [(9, (0, 0, 200, 900), 0, "Inny"), *okna], przedni=True, pasek=True)
sprawdz([(e.nazwa, e.widoczny) for e in w2.elementy if e.nazwa in ("Pamiętaj", "Hasło")], [("Hasło", True), ("Pamiętaj", False)], "zasłonięte przez okno innego programu nie jest widoczne")

# otwarte menu
plik.c["AXSelected"], plik.c["AXChildren"][0].c["ramka"] = True, (60, 24, 200, 100)
for i, m in enumerate(plik.c["AXChildren"][0].c["AXChildren"]):
    m.c["ramka"] = (60, 26 + 22 * i, 200, 22)
w3 = drzewo._czytaj(apl, 7, okna, przedni=True, pasek=True)
sprawdz([(e.nazwa, e.warstwa) for e in w3.elementy if e.rola == "AXMenuItem"], [("Nowa karta", 3), ("Zapisz jako…", 3), ("Eksportuj jako", 3)], "otwarte menu jest nad wszystkim")
plik.c["AXSelected"], plik.c["AXChildren"][0].c["ramka"] = False, None

# strona www
strona = W("AXWebArea", (0, 160, 400, 5000), W("AXLink", (10, 170, 80, 20), Title="Cennik"), URL="https://www.przyklad.pl/cennik?x=1", Loaded=False)
okno.c["AXChildren"].append(W("AXScrollArea", (0, 160, 400, 560), strona))
w4 = drzewo._czytaj(apl, 7, okna, przedni=True, pasek=True)
sprawdz((w4.strona, w4.laduje), ("przyklad.pl", True), "adres strony i to, że się jeszcze wczytuje")

# zamknięte menu
prawdziwe = drzewo.paczka, drzewo._aplikacja, drzewo._odpowiada
drzewo.paczka, drzewo._aplikacja, drzewo._odpowiada = lambda *a, **k: (time.sleep(.05), prawdziwe[0](*a, **k))[1], lambda pid: apl, lambda a: True
t = time.time()
ile = len(drzewo.menu(1, limit_s=.12))
drzewo.paczka, drzewo._aplikacja, drzewo._odpowiada = prawdziwe
sprawdz((0 < ile < len(drzewo._menu(apl)), time.time() - t < .4), (True, True), f"menu z limitem czasu: oddaje to, co zdążyło ({ile} pozycji)")
m = drzewo._menu(apl)
sprawdz(m.urwane, False, "a całe menu jest całe")
sprawdz([(p.sciezka, p.skrot, p.aktywny) for p in m], [(("Apple", "Uśpij"), "", True), (("Plik", "Nowa karta"), "cmd+t", True), (("Plik", "Zapisz jako…"), "cmd+shift+s", False),
                                                        (("Plik", "Eksportuj jako", "PDF…"), "", True)], "wszystkie pozycje zamkniętych menu, ze skrótami")

# ten sam kształt co dostepnosc.elementy
d = drzewo.dla_modelu([w])
sprawdz(set(d[0]) == {"aplikacja", "rola", "podrola", "nazwa", "ramka"} and all(e["rola"] in dostepnosc.KLIKALNE for e in d), True, "lista dla modelu wygląda jak dotąd")
sprawdz("Szukaj w poczcie" in [e["nazwa"] for e in d], True, "pole trafia na listę pod nazwą, po której da się je znaleźć")
sprawdz([e["nazwa"] for e in d][:2], ["Apple", "Plik"], "pasek menu na początku listy: przy długiej stronie nie wypada poza limit")
uklad, drzewo.monitory.uklad = drzewo.monitory.uklad, lambda: [(1, (0, 0, 400, 120))]
sprawdz([e["nazwa"] for e in drzewo.dla_modelu([w]) if e["nazwa"] in ("Szukaj w poczcie", "Zapisz")], ["Szukaj w poczcie"], "rzeczy spoza ekranu nie ma na liście: na żadnym zrzucie ich nie widać")
drzewo.monitory.uklad = uklad
okno.c["AXChildren"].append(W("AXTextArea", (20, 640, 300, 40), Description="Wiadomość", Value="szkic"))
d2 = drzewo.dla_modelu([drzewo._czytaj(apl, 7, okna, przedni=True, pasek=True)])
sprawdz([dostepnosc.lista_dla_modelu([e], 1).split(" | ")[1] for e in d2 if e["nazwa"] == "Wiadomość"], ["pole na dłuższy tekst „Wiadomość” -> (170, 660)"], "pole na dłuższy tekst też jest na liście")

# ---- pierwsze użycie funkcji macOS z kilku wątków naraz ----
# PyObjC dociąga funkcję przy pierwszym użyciu i drugi wątek dostawał KeyError('AXValueGetType'): pierwszy odczyt ekranu po starcie trwał 1,2 s zamiast 0,2 i był pusty (25.12.2026)
WYSCIG = """
import sys, threading
sys.path.insert(0, sys.argv[1])
import drzewo, HIServices, Quartz
sys.setswitchinterval(1e-6)   # wątki zmieniają się tak często, że wyścig wychodzi za każdym razem
zle, nazwy = [], [(m, n) for m in (HIServices, Quartz.CoreGraphics) for n in sorted(vars(m)["__getattr__"]._pyobjc_funcmap)[:120]]
for modul, nazwa in nazwy:
    start = threading.Barrier(8)
    def pobierz():
        start.wait()
        try:
            getattr(modul, nazwa)
        except AttributeError:
            pass   # tej funkcji nie ma w tej wersji macOS
        except Exception as b:
            zle.append(repr(b))
    watki = [threading.Thread(target=pobierz) for _ in range(8)]
    [w.start() for w in watki], [w.join() for w in watki]
print(len(nazwy) > 200, len(zle), zle[:2])
"""
import subprocess  # noqa: E402
wyscig = subprocess.run([sys.executable, "-c", WYSCIG, str(Path(__file__).parent.parent)], capture_output=True, text=True)
sprawdz(wyscig.stdout.strip(), "True 0 []", "żadna z ponad 200 funkcji nie ginie, gdy pierwszy raz sięga po nią 8 wątków naraz" + wyscig.stderr[-300:])

# ---- skróty z menu, które widzi model ----
sprawdz([drzewo._skrot(None, z, None, m) for z, m in (("N", 1), ("R", 8), ("E", 24))], ["cmd+shift+n", "r", ""], "skrót z klawiszem fn („Emoji i symbole”) nie udaje samej litery „e”")

print("\nBŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))
