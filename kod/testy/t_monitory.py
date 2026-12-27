"""Kilka ekranów: gdzie który leży, na którym stoi okno, co widzi model i gdzie trafia ręka. Układ jest podstawiony, nic nie dotyka Maca."""
import json
import os
import sys
import time
import types

import atrapa
from atrapa import czekaj, monitory, rece, sowa2, zbuduj

import dostepnosc
import drzewo
import linie
import narzedzia
import oko
import okna

BLEDY = []
MAC, TV, LEWY = (1, (0, 0, 1728, 1117)), (2, (1728, 0, 1920, 1080)), (3, (-1080, -400, 1080, 1920))


def sprawdz(jest, ma, opis):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis)
    if jest != ma:
        BLEDY.append(opis)


def uklad(*ekrany, przod=1):
    atrapa.EKRANY[:], atrapa.Z_PRZODU[:] = ekrany, [przod]
    return monitory.wszystkie()


# ---- gdzie co leży ----
mac, tv = uklad(MAC, TV)
sprawdz((mac.numer, tv.numer, mac.nazwa, tv.nazwa), (1, 2, "", "Telewizor"), "główny ma numer 1, drugi swoją nazwę")
sprawdz([monitory.w_punkcie(*p) for p in ((10, 10), (1727.9, 500), (1728, 500), (3000, 1079))], [mac, mac, tv, tv], "punkt należy do ekranu, na którym leży")
sprawdz([monitory.w_punkcie(*p) for p in ((2000, 1110), (-50, 20))], [tv, mac], "punkt poza ekranami: najbliższy z nich")
sprawdz([monitory.okna(r) for r in ((100, 100, 800, 600), (1700, 50, 900, 700), (1000, 50, 800, 700), None)], [mac, tv, mac, mac], "okno stoi tam, gdzie jest go najwięcej")
sprawdz([monitory.zawiera(*p) for p in ((5, 5), (3600, 1000), (3600, 1100), (-5, 5))], [True, True, False, False], "czy ten punkt w ogóle widać")
sprawdz(tv.polozenie(), "na prawo od ekranu 1", "położenie telewizora")
mac, lewy, tv2 = uklad(MAC, LEWY, TV)
sprawdz((lewy.numer, tv2.numer, tv2 is tv), (2, 3, True), "po dołożeniu trzeciego ten sam telewizor ma nowy numer")
sprawdz((monitory.w_punkcie(-10, -300) is lewy, lewy.polozenie()), (True, "na lewo od ekranu 1"), "ekran z ujemnymi współrzędnymi")
sprawdz((monitory.numer(3) is tv, monitory.numer(4)), (True, None), "ekran po numerze")
uklad(MAC)
sprawdz((tv.podlaczony, mac.podlaczony, monitory.w_punkcie(2000, 5) is mac), (False, True, True), "odłączony telewizor wie, że go nie ma")
sprawdz([e for e, _ in monitory.kolejnosc([(5, (10, 0, 5, 5)), (7, (0, 0, 9, 9)), (4, (-20, 0, 5, 5))], 7)], [7, 4, 5], "najpierw główny, dalej od lewej")

# ---- rozmiar zrzutu ----
sprawdz(oko.rozmiar_zrzutu(1728, 1117, 1280, 1), (1280, 827), "ekran Maca jak dotąd")
sprawdz(oko.rozmiar_zrzutu(1728, 1117, 1280, 32), (1280, 832), "zaokrąglenie do 32 jak dotąd")
for nazwa, s, w in (("telewizor", 1920, 1080), ("pionowy", 1080, 1920), ("panorama", 3440, 1440), ("iPad", 1194, 834)):
    a, b = oko.rozmiar_zrzutu(s, w, 1280, 1)
    sprawdz((a * b <= 1280 * 835, max(a, b) <= 1568, abs(a / b - s / w) < 0.01), (True, True, True), f"{nazwa}: {a}x{b} mieści się w koszcie zwykłego zrzutu i trzyma proporcje")

# ---- wycinek liczony od rogu swojego ekranu, na obu drogach ----
mac, tv = uklad(MAC, TV)
o = oko.Oko.__new__(oko.Oko)
o.szerokosc, o.krok, o.podpis, o.filtry, o.zaciete_do, o.pomin_do = 1280, 1, None, {1: "F1", 2: "F2"}, 0.0, {}
o._skala = lambda m: 2.0 if m.id == 1 else 1.0
o._numer_w_systemie = lambda m: {1: 1, 2: 3}[m.id]     # drugi w kolejce jest tu własny ekran Sowy
sprawdz([(m.rozmiar, m.skala) for m in o.odswiez()], [((1280, 827), 2.0), ((1372, 772), 1.0)], "każdy ekran ma swój zrzut i swoją ostrość")
o.filtry = {1: "F1", 2: "F2"}
wolane = []
o._zrob = lambda m, k, wycinek=None: wolane.append((m.numer, k.width(), k.height(), wycinek))
o.klatka(), o.klatka(tv), o.wycinek(1828, 100, 2228, 400, (1280, 800)), o.wycinek(100, 100, 500, 400, (1280, 800))
sprawdz(wolane, [(1, 1280, 827, None), (2, 1372, 772, None), (2, 400, 300, (100, 100, 400, 300)), (1, 800, 600, (100, 100, 400, 300))], "klatka i wycinek z właściwego ekranu")
del o._zrob
polecenia = []


def screencapture(polecenie, **k):
    polecenia.append(polecenie[4:-1])
    ek = atrapa.Image.new("RGB", (3456, 2234) if polecenie[5] == "1" else (1920, 1080))
    ek.paste((255, 255, 255), (100, 100, 500, 400))
    ek.save(polecenie[-1])


oko.subprocess = types.SimpleNamespace(run=screencapture, SubprocessError=OSError)
o.zaciete_do = time.time() + 60
rozmiary = [o.klatka().size, o.klatka(tv).size, (bialy := o.wycinek(1828, 100, 2228, 400, (1280, 800))).size]
sprawdz((polecenia, rozmiary), ([["-D", "1"], ["-D", "3"], ["-D", "3"]], [(1280, 827), (1372, 772), (400, 300)]), "zapasowa droga też umie drugi ekran")
sprawdz(min(bialy.convert("L").getdata()) > 240, True, "i wycina z niego właściwy fragment")
o._numer_w_systemie = lambda m: 1
try:
    o.klatka(tv)
    sprawdz("obraz", "BrakObrazu", "obraz innego ekranu nie udaje telewizora")
except oko.BrakObrazu:
    sprawdz(True, True, "obraz innego ekranu nie udaje telewizora")
o._numer_w_systemie = lambda m: {1: 1, 2: 3}[m.id]
o.zaciete_do = 0.0


def nie_zna(m): raise oko.NieZnaEkranu("nowy ekran")


o._filtr, polecenia[:] = nie_zna, []
o.klatka(tv)
sprawdz((polecenia, o.zaciete_do), ([["-D", "3"]], 0.0), "świeżo podłączony ekran idzie zapasową drogą i nie wyłącza szybkiej dla reszty")
uklad(MAC)
try:
    o.klatka(tv)
    sprawdz("obraz", "BrakObrazu", "odłączony ekran nie daje obrazu")
except oko.BrakObrazu:
    sprawdz(True, True, "odłączony ekran nie daje obrazu")

# ---- lista elementów ----
el = [{"aplikacja": "Safari", "rola": "AXButton", "podrola": "", "nazwa": n, "ramka": r} for n, r in (("Na Macu", (100, 100, 40, 20)), ("Na telewizorze", (2668, 530, 40, 20)))]
mac, tv = uklad(MAC, TV)
mac.rozmiar, tv.rozmiar = (1280, 827), (1374, 773)
sprawdz(dostepnosc.lista_dla_modelu(el, 1280 / 1728, ekrany=[mac, tv]),
        "Ekran 1:\nSafari | przycisk „Na Macu” -> (89, 81)\nEkran 2:\nSafari | przycisk „Na telewizorze” -> (687, 386)", "każda rzecz w pikselach zrzutu swojego ekranu")
sprawdz(dostepnosc.lista_dla_modelu(el[:1], 1280 / 1728, ekrany=[mac]), "Safari | przycisk „Na Macu” -> (89, 81)", "przy jednym ekranie lista jak dotąd")
w = drzewo.Widok([drzewo.Element(n, "AXButton", r) for n, r in (("Mac", (10, 10, 20, 20)), ("TV", (2000, 10, 20, 20)), ("Nigdzie", (5000, 10, 20, 20)))])
sprawdz([e["nazwa"] for e in drzewo.dla_modelu([w])], ["Mac", "TV"], "na liście jest to, co widać na którymkolwiek ekranie")
uklad(MAC)
sprawdz([e["nazwa"] for e in drzewo.dla_modelu([w])], ["Mac"], "bez telewizora zostaje sam Mac")
drzewo.zrodlo_obrazu, stare, drzewo.napisy, stare_n = lambda: (None, 2.0, (1728, 0)), drzewo.zrodlo_obrazu, lambda obraz: [("Start gry", lambda a, b: (200, 100, 80, 20))], drzewo.napisy
sprawdz([e.ramka for e in drzewo.z_obrazu(drzewo.Widok([]), "Start gry")], [(1828, 50, 40, 10)], "napis odczytany z obrazu telewizora leży na telewizorze")
drzewo.zrodlo_obrazu, drzewo.napisy = stare, stare_n

# ---- linie ----
for linia, ma in (("ekran 2", ("wybierz_ekran", {"numer": 2})),
                  ("okno Safari: wypelnij ekran 2", ("uloz_okna", {"aplikacja": "Safari", "uklad": "wypelnij", "ekran": 2})),
                  ("okno Safari: lewa_polowa ekran 2, Claude: prawa_polowa ekran 2",
                   ("uloz_okna", {"aplikacja": "Safari", "uklad": "lewa_polowa", "ekran": 2, "druga_aplikacja": "Claude", "drugi_uklad": "prawa_polowa", "drugi_ekran": 2})),
                  ("okno Safari: przenies", ("uloz_okna", {"aplikacja": "Safari", "uklad": "przenies"}))):
    sprawdz((linie.rozbierz(linia), linie.zapisz(*ma)), (ma, linia), f"linia: {linia}")
sprawdz(linie.rozbierz("okno Safari: wypelnij na ekranie 2"), ("uloz_okna", {"aplikacja": "Safari", "uklad": "wypelnij", "ekran": 2}), "to samo zwykłym zdaniem")
sprawdz(linie.rozbierz("Ekran 2 jest czarny."), None, "zdanie o ekranie to nie akcja")

# ---- całe zadanie na dwóch ekranach ----
s = zbuduj()
s.skacze, s.arg.na_sucho, s.straznik = False, False, lambda z: None
sowa2.Pulpit.uspokoj, USPOKOJ = lambda self, *a, **k: True, sowa2.Pulpit.uspokoj
kliki = []
rece.klik = lambda x, y, **k: kliki.append((round(x), round(y)))
rece.przeciagnij = lambda *a, **k: kliki.append(tuple(map(round, a[:4])))


def zadanie(*tury, przod=1, po_kliku=None):
    czekaj(lambda: s.zadanie is None and not s.mozg.zamek.locked())
    s.mozg.scenariusz[:], s.mozg.wyslane[:], s.mozg.wyniki[:], kliki[:], s.ekran[:] = [[*t] for t in tury], [], [], [], []
    s.dialog.clear()
    atrapa.Z_PRZODU[:] = [przod]
    z = s.wykonaj_zadanie("Zrób to", time.time(), pewne=True)
    z.gotowe.wait(8)
    time.sleep(0.03)
    if "-v" in sys.argv:
        print(s.mozg.wyniki)
    return z


def opis(tresc): return [b["type"] if b["type"] == "image" else b["text"] for b in tresc]


KONIEC = [("tekst", "OK")]
uklad(MAC)
zadanie([[("narz", "left_click", {"x": 100, "y": 100})], KONIEC])
sprawdz([x if x == "image" else "" for x in opis(s.mozg.wyslane[0])].count("image"), 1, "jeden ekran: jeden zrzut")
sprawdz(any(w in t for t in opis(s.mozg.wyslane[0]) for w in ("Współrzędne", "Ekran 1")), False, "i ani słowa o numerach ekranów")
sprawdz((kliki, s.mozg.wyniki[0][2]), ([(118, 118)], "Zrobione. <obraz>"), "klik na Macu bez zmian")

mac, tv = uklad(MAC, TV)
s.oko.odswiez()
s.mozg.swieza = True
zadanie([[("narz", "left_click", {"x": 100, "y": 100}), ("narz", "wybierz_ekran", {"numer": 2}), ("narz", "left_click", {"x": 687, "y": 386}),
          ("narz", "left_click_drag", {"x0": 0, "y0": 0, "x": 687, "y": 386})], KONIEC])
tresc = opis(s.mozg.wyslane[0])
sprawdz(tresc.count("image"), 2, "dwa ekrany: dwa zrzuty")
i = tresc.index("image")
sprawdz((tresc[i - 1], tresc[i + 1]), ("Ekran 2 z 2, „Telewizor”, na prawo od ekranu 1, zrzut 1374x773:", "Ekran 1 z 2, główny, zrzut 1463x946:"), "każdy zrzut podpisany, a bieżący na końcu")
sprawdz("Współrzędne dotyczą teraz ekranu 1" in tresc[-1], True, "wiadomo, którego ekranu dotyczą współrzędne")
sprawdz(kliki, [(118, 118), (2688, 539), (1728, 0, 2688, 539)], "klik i przeciąganie trafiają w wybrany ekran")
sprawdz(s.mozg.wyniki[-1][2], "Zrobione. Zrzut ekranu 2 „Telewizor”, 1374x773. Współrzędne dotyczą teraz jego. <obraz>", "po akcji na telewizorze przychodzi zrzut telewizora")

zadanie([[("narz", "left_click", {"x": 687, "y": 386})], KONIEC], przod=2)
sprawdz((kliki, "Współrzędne dotyczą teraz ekranu 2" in opis(s.mozg.wyslane[0])[-1]), ([(2688, 539)], True), "okno z przodu stoi na telewizorze: od razu jego współrzędne")
sprawdz(any("Ekran 1 wygląda tak samo" in t for t in opis(s.mozg.wyslane[0])), True, "ekranu, na którym nic się nie zmieniło, nie wysyłamy drugi raz")
s.oko.jasnosc = 90
zadanie([KONIEC], przod=2)
sprawdz(opis(s.mozg.wyslane[0]).count("image"), 2, "gdy się zmienił, znowu idzie zrzut")

zadanie([[("narz", "wybierz_ekran", {"numer": 5})], KONIEC])
sprawdz((s.mozg.wyniki[0][1], "Nie ma ekranu 5" in s.mozg.wyniki[0][2]), (True, True), "nieznany numer ekranu to jasny błąd")
zadanie([[("narz", "wybierz_ekran", {"numer": 2}), ("narz", "left_click", {"x": 1400, "y": 10})], KONIEC])
sprawdz((kliki, "poza zrzutem 1374x773" in s.mozg.wyniki[1][2]), ([], True), "punkt spoza zrzutu telewizora nie klika")

# okno, które po akcji wyszło na innym ekranie: tam idzie wzrok, ale akcje z tej samej wiadomości zostają na starym
rece.klik = lambda x, y, **k: (kliki.append((round(x), round(y))), atrapa.Z_PRZODU.__setitem__(0, 2))
zadanie([[("narz", "left_click", {"x": 100, "y": 100}), ("narz", "left_click", {"x": 200, "y": 200})], KONIEC])
sprawdz((kliki, "Zrzut ekranu 2" in s.mozg.wyniki[-1][2]), ([(118, 118), (236, 236)], True), "zrzut idzie za oknem, a współrzędne z tej samej wiadomości zostają")
rece.klik = lambda x, y, **k: kliki.append((round(x), round(y)))

# telewizor znika w środku zadania
odlacz = rece.klik


def klik_i_koniec(x, y, **k):
    odlacz(x, y)
    atrapa.EKRANY[:] = [MAC]


rece.klik = klik_i_koniec
zadanie([[("narz", "wybierz_ekran", {"numer": 2}), ("narz", "left_click", {"x": 10, "y": 10}), ("narz", "left_click", {"x": 20, "y": 20})], KONIEC])
sprawdz((kliki, "odłączony" in s.mozg.wyniki[2][2], "Został jeden ekran" in s.mozg.wyniki[2][2]), ([(1742, 14)], True, True), "klik w odłączony ekran nie trafia na Maca")
rece.klik = odlacz
uklad(MAC, TV)

# ---- rysowanie i zbliżenie na telewizorze ----
s.oko.odswiez()
z = sowa2.Zadanie("Pokaż", time.time())
p = sowa2.Pulpit(s, z, confirm=lambda k: True)
p.wybierz(monitory.numer(2))
dane, miejsca = s.dla_pisaka([{"rodzaj": "obrys", "x0": 687, "y0": 386, "x1": 787, "y1": 436, "podpis": "Tu"}], p)
sprawdz([dane["znaki"][0][k] for k in "xywh"], [2688, 539, 140, 70], "obrys w punktach telewizora")
wyc = []
s.oko.wycinek, prawdziwy = lambda x0, y0, x1, y1, najwiecej: (wyc.append((x0, y0, x1, y1)), atrapa.Image.new("RGB", (round(x1 - x0), round(y1 - y0)), "white"))[1], s.oko.wycinek
s.do_liter([{"x": 3600, "y": 1060, "w": 40, "h": 15}])
sprawdz(wyc[-1], (3588, 1048, 3648, 1080), "dociąganie do liter nie wychodzi poza telewizor")
p.zoom(None, narzedzia.wejscie("zoom", {"x0": 0, "y0": 0, "x1": 687, "y1": 386}))
sprawdz(tuple(round(v) for v in wyc[-1]), (1728, 0, 2688, 539), "zbliżenie bierze wycinek telewizora")
dane, _ = s.dla_pisaka([{"rodzaj": "trasa", "punkty": [[0, 0], [100, 100]]}], p, True)
sprawdz(dane["znaki"][0]["punkty"][0], [1728, 0], "rysowanie na zbliżeniu trafia w telewizor")
s.oko.wycinek = prawdziwy
p.widziane = {1: sowa2.odcisk(s.oko.klatka()), 2: sowa2.odcisk(s.oko.klatka(tv))}
sprawdz(s.cel_bez_zmian(z, p, {"x": 100, "y": 100}), True, "cel na telewizorze bez zmian")
s.oko.jasnosc_drugiego = 200
sprawdz(s.cel_bez_zmian(z, p, {"x": 100, "y": 100}), False, "zmiana na telewizorze zauważona")
sowa2.Pulpit.uspokoj = USPOKOJ
sprawdz(p.uspokoj(.6, .05), True, "czekanie na skutek patrzy na telewizor")
p.wybierz(monitory.numer(1))
sprawdz(p.uspokoj(.3, .05), False, "film na telewizorze nie udaje skutku na Macu")
s.oko.jasnosc_drugiego = 0

# ---- kursor zostawiony na ekranie, którego już nie ma ----
prawdziwa_pozycja, rece.pozycja_myszy = rece.pozycja_myszy, lambda: (50, 60)
z.mysz = (3000, 500)
w_tv = p.kursor()
uklad(MAC)
sprawdz((w_tv, p.kursor()), ((3000, 500), (50, 60)), "po odłączeniu telewizora liczy się prawdziwe miejsce kursora")
rece.pozycja_myszy = prawdziwa_pozycja
uklad(MAC, TV)

# ---- wolne miejsce: przy kilku ekranach mówi o nim świeży proces ----
def z_appkit(gora, osobne, *ekrany):
    return {"osobne": osobne, "ekrany": {e: {"nazwa": "", "ramka": list(r), "wolne": [r[0], r[1] + gora, r[2], r[3] - gora]} for e, r in ekrany}}


pytane, swiezy = [], [z_appkit(30, True, MAC, TV)]
monitory._z_appkit = lambda: z_appkit(0, False, MAC)
prawdziwy = monitory.subprocess
monitory.subprocess = types.SimpleNamespace(SubprocessError=prawdziwy.SubprocessError, run=lambda a, **k: pytane.append(a) or types.SimpleNamespace(stdout=json.dumps(swiezy[0])))
mac, tv = uklad(MAC, TV)
sprawdz((monitory.wolne_miejsce(tv), monitory.wolne_miejsce(mac), len(pytane)), ((1728, 30, 1920, 1050), (0, 30, 1728, 1087), 1), "pasek menu na telewizorze, jedno pytanie na dwa ekrany")
sprawdz((monitory.osobne_biurka(), len(pytane)), (True, 1), "osobne biurka z tej samej odpowiedzi")
monitory._z_boku = (monitory._z_boku[0], time.time() - 10, monitory._z_boku[2])
swiezy[0] = z_appkit(50, True, MAC, TV)
sprawdz((monitory.osobne_biurka(), len(pytane), monitory.wolne_miejsce(tv), len(pytane)), (True, 1, (1728, 50, 1920, 1030), 2), "Dock i pasek menu odczytane na nowo po chwili")
mac, tv, lewy = uklad(MAC, TV, LEWY)
sprawdz((monitory.wolne_miejsce(lewy), monitory._z_boku[0]), (LEWY[1], [MAC, TV]), "ekran, którego system jeszcze nie opisał: całość, a odpowiedź nie zostaje w pamięci")
uklad(MAC)
pytane.clear()
sprawdz((monitory.wolne_miejsce(mac), len(pytane)), ((0, 0, 1728, 1117), 0), "przy jednym ekranie bez osobnego procesu, jak dotąd")
monitory.subprocess = prawdziwy
mac, tv = uklad(MAC, TV)

# ---- układ okien ----
gdzie = {"okno": (2000, 100, 800, 600)}
wolne = {1: (0, 33, 1728, 1023), 2: (1728, 0, 1920, 1080)}
okna.monitory = types.SimpleNamespace(**{k: getattr(monitory, k) for k in ("wszystkie", "okna", "numer")}, wolne_miejsce=lambda m: wolne[m.id])
okna.okno, okna._ramka, okna.na_wierzch = lambda pid: "okno", lambda w: gdzie["okno"], lambda pid, w: None
atrybuty = {}
okna._atrybut = lambda w, n: atrybuty.get(n)
okna._ustaw_ramke = lambda w, r: gdzie.update(okno=tuple(map(round, r))) or True
okna.powiedz_systemowi = lambda pid, u: True
okna.AX = types.SimpleNamespace(AXUIElementSetAttributeValue=lambda w, n, v: atrybuty.update({n: v}) or 0)


def uloz(uklad_, ramka, ekran=None):
    gdzie["okno"] = ramka
    return okna.uloz_okno(1, uklad_, monitory.numer(ekran) if ekran else None), gdzie["okno"]


NA_TV, NA_MACU = (2000, 100, 800, 600), (100, 100, 800, 600)
sprawdz(uloz("wypelnij", NA_TV), (True, (1728, 0, 1920, 1080)), "wypelnij zostawia okno na telewizorze")
sprawdz(uloz("wypelnij", NA_MACU), (True, (0, 33, 1728, 1023)), "wypelnij na Macu jak dotąd")
sprawdz(uloz("prawa_polowa", NA_TV), (True, (2688, 0, 960, 1080)), "połowa telewizora")
sprawdz(uloz("wypelnij", NA_MACU, 2), (True, (1728, 0, 1920, 1080)), "na wskazany ekran")
sprawdz(uloz("przenies", NA_MACU, 2), (True, (1884, 87, 800, 600)), "przeniesienie nie zmienia rozmiaru")
sprawdz(uloz("przenies", NA_TV)[1][2:], (800, 600), "przy dwóch ekranach wiadomo, na który")
sprawdz(monitory.okna(gdzie["okno"]).numer, 1, "z telewizora na Maca")
sprawdz(uloz("przenies", (1800, 20, 1900, 1070), 1), (True, (0, 33, 1728, 1023)), "za duże okno mieści się na nowym ekranie")
atrybuty["AXFullScreen"] = True
sprawdz((uloz("wypelnij", NA_TV), atrybuty["AXFullScreen"]), ((True, (1728, 0, 1920, 1080)), False), "z pełnego ekranu na telewizorze też tam zostaje")
sprawdz((uloz("pelny_ekran", NA_MACU, 2), atrybuty["AXFullScreen"]), ((True, (1884, 87, 800, 600)), True), "pełny ekran na telewizorze: najpierw tam przechodzi")
atrybuty.clear()
stoja = {"A": NA_TV, "B": NA_MACU}
okna.proces = lambda sciezka: types.SimpleNamespace(processIdentifier=lambda: sciezka)
okna.okno, okna._ramka = lambda pid: pid, lambda w: stoja[w]
okna._ustaw_ramke = lambda w, r: stoja.update({w: tuple(map(round, r))}) or True
plan = [("Safari", "A", "lewa_polowa"), ("Claude", "B", "prawa_polowa")]
sprawdz((okna.uloz(plan), stoja), ([True, True], {"A": (1728, 0, 960, 1080), "B": (2688, 0, 960, 1080)}), "dwa okna obok siebie stają na jednym ekranie")
sprawdz(okna.opis(plan), "Safari jest na lewej połowie ekranu, a Claude na prawej (ekran 2, „Telewizor”).", "odpowiedź mówi, na którym")
stoja.update(A=NA_TV, B=NA_MACU)
sprawdz((okna.uloz([("Safari", "A", "wypelnij"), ("Claude", "B", "wypelnij")]), stoja), ([True, True], {"A": (1728, 0, 1920, 1080), "B": (0, 33, 1728, 1023)}), "inne układy: każde u siebie")
uklad(MAC)
sprawdz(okna.opis(plan[:1]), "Safari jest na lewej połowie ekranu.", "przy jednym ekranie odpowiedź jak dotąd")
sprawdz(okna.uloz([("Safari", "B", "przenies")]), [False], "przy jednym ekranie nie ma dokąd przenieść")

print("\nBŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))
