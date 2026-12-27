"""Odruchy: znane polecenie bez pytania modelu, i wszystkie powody, dla których jednak trzeba go zapytać."""
import sys
import tempfile
import time
from pathlib import Path

from przebieg import BLEDY, atrapa, s, silnik, sprawdz, sowa2, tekst, zadanie
from udawany_ekran import Ekran, el

import linie  # noqa: E402
import odruch  # noqa: E402
import pamiec  # noqa: E402


def droga(kroki, zdanie, wartosci=(), udane=2, **k):
    b = pamiec.Baza(Path(tempfile.mkdtemp(prefix="sowa-odruch-")) / "p.db")
    dodaj(b, kroki, zdanie, wartosci, udane, **k)
    return b


def dodaj(b, kroki, zdanie, wartosci=(), udane=2, aplikacja="Music", strona="", odpowiedz="Zrobione.", lagodna=True):
    nr = b.dodaj_droge("Próbna", [f"miejsce {i}" for i in range(len(wartosci))], kroki, odpowiedz, aplikacja, strona, lagodna=lagodna)
    for _ in range(udane):
        b.wynik_drogi(nr, True)
    b.zdanie(nr, zdanie, list(wartosci))
    return nr


def co(b, polecenie):
    o = odruch.znajdz(polecenie, b)
    return list(o.wartosci) if o else None


# ---- te same słowa ----
b = droga(["klik „Następny”"], "Następny utwór", udane=1)
sprawdz([co(b, t) for t in ("Następny utwór.", "następny utwór!", "następny utwór proszę", "następny", "")], [[], [], [], None, None], "te same słowa: interpunkcja, wielkość liter i „proszę” nie grają roli, inne słowo już tak")
sprawdz(co(droga(["klik „Następny”"], "Następny utwór", udane=0), "następny utwór"), None, "droga próbna: jeszcze nie odruch")
b.wynik_drogi(1, False)
sprawdz(co(b, "następny utwór"), None, "po potknięciu model sprawdza ją od nowa")
b.wynik_drogi(1, True)
sprawdz(co(b, "następny utwór"), [], "gdy znowu się udała, odruch wraca")
sprawdz(co(droga(["klik „Następny”"], "Następny utwór", lagodna=False), "następny utwór"), None, "droga, której przy nauce nie uznano za łagodną, nie rusza sama")
sprawdz(co(droga(["klik „{1}”"], "pokaż rozmowę z bratem", ["Tomasz Wrona"]), "Pokaż rozmowę z bratem"), None, "nazwy, która nie padła w zdaniu, odruch nie zna: wybiera model")
sprawdz(co(droga(["klik „Nowa”", "pisz {1}"], "zapisz w notatkach, że mam kupić mleko", ["Kup mleko"]), "zapisz w notatkach, że mam kupić mleko"), None, "tekst do wpisania, który nie padł w zdaniu, układa model")
b = droga(["klik „A”"], "pokaż album")
dodaj(b, ["klik „B”"], "pokaż album")
sprawdz(co(b, "pokaż album"), None, "dwie drogi na te same słowa: rozstrzyga model")
b = droga(["klik „{1}”"], "pokaż album zielony", ["zielony"])
dodaj(b, ["klik „Album czerwony”"], "pokaż album czerwony")
sprawdz([getattr(odruch.znajdz(t, b), "numer", None) for t in ("pokaż album czerwony", "pokaż album niebieski")], [2, 1], "zdanie, które już kiedyś padło, wygrywa ze wzorem")

# ---- to samo polecenie innymi słowami. Z 351 prawdziwych poleceń (23-24.12.2026) ani jedno nie powtórzyło się co do słowa, a „No, nowa karta” znaczy to, co „nowa karta” ----
b = droga(["skrót cmd+t"], "nowa karta", udane=1, aplikacja="Safari")
for t, ma in (("No, nowa karta", []), ("Otwórz nową kartę.", []), ("Dobra, otwórz mi, otwórz nową kartę", []), ("Nową kartę, proszę", []), ("Otwórzmy nową kartę", []), ("Sowa, odpal tę nową kartę", []),
              ("nowe karty", None), ("nie, nowa karta", None), ("nowa karta w Safari", None), ("nowa", None), ("zamknij nową kartę", None), ("nowa karta i wejdź na onet", None)):
    sprawdz(co(b, t), ma, f"„nowa karta” i „{t}”: {'to samo' if ma == [] else 'co innego'}")
b = droga(["klik „Zdjęcie”"], "pokaż zdjęcie", udane=1)
sprawdz((co(b, "no pokaż zdjęcie"), co(b, "pokaż zdjęcia")), ([], None), "liczba mnoga to co innego")
sprawdz(co(droga(["klik „Raport”"], "otwórz ten raport", udane=1), "otwórz raport"), None, "„ten raport” z tamtej chwili to nie każdy raport")

# ---- zamykanie: tylko wprost, tylko jedna karta albo okno, i tylko skrótem, po którym da się wrócić ----
b = droga(["skrót cmd+w"], "zamknij kartę", udane=1, aplikacja="Safari", lagodna=False)
for t, ma in (("Zamknij kartę.", []), ("No, zamknij tę kartę", []), ("Zamknijmy kartę", []), ("zamknij", None), ("zamknij karty", None), ("zamknij wszystkie karty", None), ("zamknij kartę i okno", None),
              ("nie zamykaj karty", None), ("zamknij ostatnią kartę", None)):
    sprawdz(co(b, t), ma, f"„zamknij kartę” i „{t}”: {'odruch' if ma == [] else 'model'}")
b = droga(["skrót cmd+w"], "zamknij kartę z pocztą", udane=2, aplikacja="Safari", lagodna=False)
sprawdz(co(b, "zamknij kartę z pocztą"), None, "„zamknij kartę z pocztą” mówi, którą: raz stała z przodu, ale drugi raz musi to zobaczyć model")
for kroki, t in ((["skrót cmd+w", "skrót cmd+w"], "zamknij dwie karty"), (["skrót cmd+q"], "zamknij Safari"), (["menu File > Close All Windows"], "zamknij okna"), (["skrót cmd+w"], "posprzątaj tutaj"),
                 (["klik „Zamknij”"], "zamknij okienko"), (["skrót cmd+w x3"], "zamknij kartę")):
    sprawdz(co(droga(kroki, t, udane=1, lagodna=False), t), None, f"model: {t} ({kroki[0]})")

# ---- znane zdanie z nową wartością ----
b = droga(["wpisz „Szukaj” = {1}\\n"], "Wyszukaj na YouTube lo-fi", ["lo-fi"])
for t, ma in (("Wyszukaj na YouTube Zażółć gęślą.", ["Zażółć gęślą"]), ("wyszukaj na youtube „Mozart: Requiem”", ["Mozart: Requiem"]), ("wyszukaj na YouTube C++ kurs 2026", ["C++ kurs 2026"]),
              ("wyszukaj na youtube mozarta i bacha", None), ("wyszukaj na youtube to samo", None), ("wyszukaj na youtube", None), ("no wyszukaj na youtube koty", None),
              ("wyszukaj na youtube raz dwa trzy cztery pięć sześć siedem", None), ("wyszukaj na youtube koty, ale nie rude", None)):
    sprawdz(co(b, t), ma, f"nowa wartość: {t}")
sprawdz(co(droga(["wpisz „Szukaj” = {1}\\n"], "Wyszukaj na YouTube lo-fi", ["lo-fi"], udane=1), "wyszukaj na youtube koty"), None, "nowa wartość dopiero, gdy droga udała się dwa razy")
b = droga(["klik „{1}”", "klik „{2}”"], "otwórz raport w dokumentach", ["raport", "dokumentach"])
sprawdz((co(b, "otwórz umowę w pobranych"), co(b, "otwórz raport w lipcu w dokumentach")), (["umowę", "pobranych"], None), "gdy zdanie da się podzielić na dwa sposoby, rozstrzyga model")

b = droga(["wpisz „Szukaj” = {1}\\n"], "wyszukaj na youtube mozarta i bacha", ["mozarta i bacha"], udane=1)
sprawdz(co(b, "Wyszukaj na YouTube Mozarta i Bacha"), ["Mozarta i Bacha"], "to samo zdanie co kiedyś, nawet z „i”: wiadomo, co znaczy")

# ---- słowa, które znaczą co innego za każdym razem ----
for t, krok, ma in (("otwórz ostatni plik", "klik „X”", None), ("kliknij to", "klik „X”", None), ("pokaż jutro", "klik „X”", None), ("otwórz najnowszy film", "klik „X”", None), ("włącz pierwszy wynik", "klik „X”", None),
                    ("otwórz tę stronę", "klik „X”", None), ("otwórz nową kartę", "klik „X”", None), ("otwórz nową kartę", "skrót cmd+t", []), ("poprzedni utwór", "klik „X”", None), ("poprzedni utwór", "klik „Poprzedni utwór”", []),
                    ("puść ją", "klik „Thriller”", None), ("włącz coś spokojnego", "klik „Do biegania”", None), ("wejdź w ustawienia i włącz tryb ciemny", "klik „X”", [])):
    sprawdz(co(droga([krok], t), t), ma, f"{'odruch' if ma == [] else 'model'}: {t} ({krok})")
for kroki, ma in ((["skrót cmd+plus"], []), (["menu Okno > Powiększ"], []), (["okno Safari: lewa_polowa"], []), (["klik „Powiększ”"], None), (["skrót cmd+a", "pisz x"], None)):
    sprawdz(co(droga(kroki, "powiększ to okno"), "powiększ to okno"), ma, f"„to” przy krokach, które nie zależą od treści ekranu, nie przeszkadza: {kroki[-1]} -> {'odruch' if ma == [] else 'model'}")
for t in ("wyślij raport", "usuń notatkę", "zamknij kartę", "kup mleko w sklepie", "zadzwoń do Ani", "opublikuj wpis", "wyloguj mnie"):
    sprawdz(co(droga(["klik „X”"], t), t), None, f"nigdy odruchem: {t}")

# ---- łagodne kroki ----
for kroki, ma in ((["klik „Nowa karta”"], True), (["klik „Wyślij”"], False), (["klik „Usuń”"], False), (["klik „Send message”"], False), (["klik „Kup teraz”"], False),
                  (["menu Plik > Zamknij okno"], False), (["menu Plik > Eksportuj jako PDF…"], True), (["menu Apple > Uśpij"], False), (["włącz „Wi-Fi”"], True),
                  (["skrót cmd+w"], False), (["skrót Return"], False), (["skrót delete"], False), (["skrót cmd+t"], True), (["skrót space"], True), (["skrót cmd+shift+d"], False), (["skrót cmd+option+escape"], False),
                  (["skrót cmd+l", "pisz youtube.com\\n"], True), (["skrót cmd+l", "pisz youtube.com", "skrót Return"], True), (["wpisz „Szukaj” = kot\\n"], True), (["klik „Szukaj”", "pisz kot\\n"], True),
                  (["klik „Wiadomość”", "pisz cześć\\n"], False), (["wpisz „Wiadomość” = cześć\\n"], False), (["skrót cmd+l", "klik „Treść”", "pisz a\\n"], False), (["skrót cmd+l", "pisz a\\n", "skrót Return"], False),
                  (["otwórz Notatki", "klik „Nowa”", "pisz mleko", "sprawdź „mleko”"], True), ([], False),
                  (["otwórz Notatki", "pisz mleko"], False), (["pisz mleko"], False), (["skrót cmd+n", "pisz mleko"], True), (["skrót cmd+l", "pisz a\\nb\\n"], False), (["skrót e"], False), (["skrót shift+n"], False),
                  (["skrót Command+T"], True), (["skrót ctrl+cmd+f"], True), (["skrót page_down x3"], True), (["skrót cmd+plus"], True), (["skrót cmd+v"], False), (["skrót cmd+s"], False), (["klik „Zainstaluj”"], False),
                  (["menu Plik > Przenieś do"], False), (["włącz „Tryb ciemny”", "pisz x"], False)):
    sprawdz(odruch.lagodne([linie.rozbierz(k) for k in kroki]), ma, f"{'łagodne' if ma else 'nie dla odruchu'}: {'; '.join(kroki) or 'nic'}")
sprawdz(co(droga(["klik „{1}”"], "przełącz na jasny", ["jasny"]), "przełącz na wyślij"), None, "ryzykowna nazwa podana w zdaniu też odpada")

# ---- szybkość ----
b = pamiec.Baza(Path(tempfile.mkdtemp(prefix="sowa-odruch-")) / "p.db")
for i in range(150):
    for j in range(6):
        dodaj(b, [f"klik „Pozycja {i}”", "wpisz „Szukaj” = {1}"], f"znajdź w miejscu {i} odmianą {j} rzecz", ["rzecz"], udane=2 if not j else 0)
odruch.znajdz("rozgrzewka", b)
t = time.time()
sprawdz(co(b, "znajdź w miejscu 149 odmianą 5 zielony kot"), ["zielony kot"], "900 zdań, 150 dróg")
ile_s = time.time() - t
sprawdz(ile_s < .05, True, f"szukanie nie spowalnia poleceń ({ile_s * 1000:.0f} ms)")

# ================ cała Sowa ================
baza = s.dosw.baza


def gra(aplikacja="Music", **k):
    ek = Ekran(el("Następny"), el("Utwór pierwszy", "AXStaticText", y=300), aplikacja=aplikacja)
    ek.skutki["Następny"] = lambda: (ek.usun("Utwór pierwszy"), ek.dodaj(el("Utwór drugi", "AXStaticText", y=300)))
    return ek


nr = dodaj(baza, ["klik „Następny”"], "następny utwór", udane=1, odpowiedz="Włączyłam następny.")
odp, ak, ile = zadanie("Następny utwór", gra())
sprawdz((odp, ak, ile), (["Włączyłam następny."], [("klik", "Następny")], 0), "znane polecenie: ani jednego pytania do modelu")
sprawdz(zadanie.z.pierwsza_akcja < .4, True, f"pierwszy ruch po {zadanie.z.pierwsza_akcja:.2f} s")
w = baza.dziennik(1)[0]
sprawdz((w.polecenie, w.odpowiedz, w.akcje, w.stan), ("Następny utwór", "Włączyłam następny.", ["klik „Następny”"], "udane"), "w dzienniku jak każde inne")
sprawdz((baza.kolejka_nauki(), baza.droga(nr).udane), ([], 1), "niczego się z tego nie uczy, a bez dowodu nie zapisuje sukcesu")
zadanie("co teraz gra", Ekran(), "= Utwór drugi.")
sprawdz(all(x in tekst(0) for x in ("„Następny utwór”", "znaną drogą", "klik „Następny”", "„Włączyłam następny.”")), True, "model dowiaduje się o tym przy następnym zdaniu")
zadanie("a teraz", Ekran(), "= Nic.")
sprawdz("znaną drogą" in tekst(0), False, "i tylko raz")

def safari():
    ek = Ekran(el("Strona", "AXStaticText", y=300), aplikacja="Safari")
    ek.skutki["cmd+w"] = lambda: (ek.usun("Strona"), ek.dodaj(el("Inna karta", "AXStaticText", y=300)))
    return ek


# ---- zamknięcie karty: po imieniu albo w środku rozmowy od razu, a z ciszy najpierw model, bo „zamknij okno” mogło być do kogoś w pokoju ----
nr_z = dodaj(baza, ["skrót cmd+w"], "zamknij kartę", udane=1, aplikacja="Safari", odpowiedz="Zamknęłam kartę.", lagodna=False)
s.dialog.clear()
sprawdz(zadanie("Zamknij kartę.", safari(), "= -", pewne=False)[1:], ([], 1), "zamykanie powiedziane z ciszy, bez „Sowa”: najpierw model")
odp, ak, ile = zadanie("No, zamknij tę kartę", safari())
sprawdz((odp, ak, ile), (["Zamknęłam kartę."], [("skrót", "cmd+w")], 0), "po imieniu: bez modelu i bez pytania")
s.dialog.append((time.time(), "sowa", "Otworzyłam stronę."))
s.drzewo = safari()
sprawdz(bool(s.odruch_na("Zamknij kartę", "Zamknij kartę.", False)), True, "w środku rozmowy też")
baza.usun_droge(nr_z)
s.dialog.clear()

nr2 = dodaj(baza, ["klik „Następny”", "sprawdź „Utwór drugi”"], "puść następny kawałek", udane=1, odpowiedz="Gra następny.")
odp, ak, ile = zadanie("puść następny kawałek", gra())
sprawdz((odp, ile, baza.droga(nr2).udane), (["Gra następny."], 0, 2), "z dowodem na ekranie liczy się jako kolejny sukces")

# ---- nie to miejsce ----
odp, ak, ile = zadanie("następny utwór", gra("Safari"), "= Nic tu nie gra.")
sprawdz((odp, ak, ile, "„następny utwór”, zrobione" in tekst(0), baza.droga(nr).pudla), (["Nic tu nie gra."], [], 1, False, 0), "inna aplikacja na wierzchu: decyduje model, a droga nie jest temu winna")

# ---- program, o którym nie było mowy: „powiększ” znaczyło wtedy Safari, bo stała z przodu ----
inne = [dodaj(baza, kroki, zdanie, udane=1, aplikacja="") for kroki, zdanie in ((["okno Safari: wypelnij"], "powiększ okno"), (["okno Claude: lewa_polowa, Safari: prawa_polowa"], "podziel ekran"),
                                                                               (["okno Claude: lewa_polowa, Safari: prawa_polowa"], "ustaw obok siebie Claude i Safari"), (["otwórz Safari"], "wróć do tabelki"),
                                                                               (["otwórz Safari", "skrót cmd+t"], "nowa karta w przeglądarce"))]
for zdanie, z_przodu, ma in (("powiększ okno", "Spotify", False), ("powiększ okno", "Safari", True), ("podziel ekran", "Safari", False), ("ustaw obok siebie Claude i Safari", "Notatki", True),
                             ("wróć do tabelki", "Claude", False), ("nowa karta w przeglądarce", "Claude", True)):
    s.drzewo = Ekran(el("Coś"), aplikacja=z_przodu)
    sprawdz(bool(s.dosw.odruch(zdanie)), ma, f"„{zdanie}”, z przodu {z_przodu}: {'odruch' if ma else 'model'}")
for n in inne:
    baza.usun_droge(n)

# ---- krok się nie zgadza ----
ek = Ekran(el("Dalej"), aplikacja="Music")
odp, ak, ile = zadanie("następny utwór", ek, "klik „Dalej”\n", "= Włączyłam, przycisk nazywa się teraz Dalej.")
sprawdz((odp, ak, ile), (["Włączyłam, przycisk nazywa się teraz Dalej."], [("klik", "Dalej")], 2), "to samo zadanie kończy model")
sprawdz(all(x in tekst(0) for x in ("zatrzymała się na kroku 1", "Nie ma „Następny”", "Następny utwór".lower())), True, f"i wie, gdzie stanęło: {tekst(0)[:200]!r}")
sprawdz((baza.droga(nr).pudla, [[k["linia"] for k in z["kroki"]] for _, z in baza.kolejka_nauki()]), (1, [["klik „Dalej”"]]), "potknięcie zapisane, a nowy sposób w całości po modelu czeka na naukę")
baza.nauczone([n for n, _ in baza.kolejka_nauki()])
sprawdz(zadanie("następny utwór", gra(), f"umiem {nr}", "OK")[2], 2, "następnym razem drogę wybiera i ogląda model")
sprawdz(zadanie("następny utwór", gra())[2], 0, "a gdy przeszła, odruch wraca")

nr6 = dodaj(baza, ["klik „Następny”", "klik „Zapętl”"], "zapętl następny utwór", udane=1)
odp, ak, ile = zadanie("zapętl następny utwór", gra(), "klik „Utwór drugi”\n", "= Zapętliłam.")
sprawdz((ak, ile, "Zrobione wcześniej: klik „Następny”" in tekst(0), baza.kolejka_nauki()), ([("klik", "Następny"), ("klik", "Utwór drugi")], 2, True, []), "połowę zrobił odruch, resztę model: z samej reszty nie powstaje droga")

# ---- wartość, której nie ma ----
nr3 = dodaj(baza, ["klik „{1}”"], "pokaż album zielony", ["zielony"], odpowiedz="Pokazałam {1}.")
odp, ak, ile = zadanie("pokaż album niebieski", Ekran(el("zielony"), aplikacja="Music"), "= Nie ma takiego albumu.")
sprawdz((odp, ak, baza.droga(nr3).pudla), (["Nie ma takiego albumu."], [], 0), "złe słowo to nie wina drogi")
sprawdz(any(z.droga == nr3 for z in baza.zdania()), False, "ale to zdanie przestaje być odruchem")

# ---- słowa w trakcie ----
nr4 = dodaj(baza, ["klik „Raz”", "klik „Dwa”"], "zagraj całą sonatę", udane=1)
ek = Ekran(el("Raz"), aplikacja="Music")
ek.skutki["Raz"] = lambda: ek.za(.5, lambda: ek.dodaj(el("Dwa", y=300)))
odp, ak, ile = zadanie("zagraj całą sonatę", ek, "= Dobrze, głośniej.", "= Dobrze, głośniej.", w_trakcie=lambda z: (time.sleep(.2), s.wykonaj_zadanie("i zrób głośniej", time.time())))
razem = " ".join(tekst(i) for i in range(ile))
sprawdz((odp[-1:], "i zrób głośniej" in razem, "zagraj całą sonatę" in razem), (["Dobrze, głośniej."], True, True), f"zdanie dołożone w trakcie dostaje model ({ak}, {ile})")
sprawdz(baza.droga(nr4).pudla, 0, "to nie potknięcie")
ek = Ekran(el("Raz"), aplikacja="Music")
ek.skutki["Raz"] = lambda: ek.za(.6, lambda: ek.dodaj(el("Dwa", y=300)))
odp, ak, ile = zadanie("zagraj całą sonatę", ek, w_trakcie=lambda z: (atrapa.czekaj(lambda: ek.dziennik), time.sleep(.1), s.przerwij(z, "„stop”")))
sprawdz((ak, ile, odp), ([("klik", "Raz")], 0, []), "stop zatrzymuje w pół drogi")

# ---- poprawka ----
zadanie("puść następny kawałek", gra())
zadanie("nie, nie o to chodziło", gra(), "= Rozumiem.")
sprawdz(zadanie("puść następny kawałek", gra(), "= Co mam puścić?")[2], 1, "po „nie o to chodziło” te słowa znowu idą do modelu")
sprawdz(baza.droga(nr2) is not None, True, "sama droga zostaje")

nr5 = dodaj(baza, ["skrót cmd+n"], "nowa wiadomość", udane=1, aplikacja="Mail", odpowiedz="Otworzyłam nową wiadomość.")


def poczta():
    ek = Ekran(el("Odebrane", "AXStaticText", y=300), aplikacja="Mail")
    ek.skutki["cmd+n"] = lambda: ek.dodaj(el("Nowa wiadomość: Do", "AXStaticText", y=320))
    return ek


sprawdz(zadanie("otwórz nową wiadomość", poczta())[2], 0, "„otwórz nową wiadomość” to znane „nowa wiadomość”")
zadanie("nie, nie o to chodziło", poczta(), "= Rozumiem.")
sprawdz([zadanie(t, poczta(), "= Którą?")[2] for t in ("otwórz nową wiadomość", "nowa wiadomość")], [1, 1], "poprawka działa też wtedy, gdy zdanie padło innymi słowami niż przy nauce")

# ---- skutkiem bywa sama liczba: ilość w koszyku, numer strony, wynik ----
def koszyk(dziala=True):
    ek, ile = Ekran(el("Zwiększ ilość", x=300, y=300), el("Ilość 1", "AXStaticText", x=200, y=300), aplikacja="Safari"), [1]

    def plus():
        ek.usun(f"Ilość {ile[0]}")
        ile[0] += 1
        ek.dodaj(el(f"Ilość {ile[0]}", "AXStaticText", x=200, y=300))
    if dziala:
        ek.skutki["Zwiększ ilość"] = plus
    return ek


dodaj(baza, ["klik „Zwiększ ilość”"], "dodaj sztukę", udane=1, aplikacja="Safari", odpowiedz="Dodałam.")
sprawdz(zadanie("dodaj sztukę", koszyk(), "= (model)", "OK"), (["Dodałam."], [("klik", "Zwiększ ilość")], 0), "zmieniła się tylko liczba, ale to skutek: model, który by to przejął, dodałby drugą sztukę")


class Zegar(Ekran):
    """Na ekranie idzie zegar odtwarzania."""
    def przod(self, *a, **k):
        w, t = super().przod(), time.time()
        w.elementy = [*w.elementy, el(f"0:{int(t * 5) % 60:02d}", "AXStaticText", 900, 900), el(f"{int(t * 5) % 60} s temu", "AXStaticText", 900, 930)]
        return w


ek = koszyk(dziala=False)
ek.__class__ = Zegar
sprawdz(zadanie("dodaj sztukę", ek, "= Nie dodało się.", "OK")[2] > 0, True, "sam zegar to nie skutek: klik, który nic nie zrobił, dalej trafia do modelu")

# ---- czy to w ogóle do Sowy ----
dodaj(baza, ["klik „{1}”"], "włącz album zielony", ["zielony"])   # ta sama droga, inne słowa
ek = Ekran(el("Rudy"), aplikacja="Music")
ek.skutki["Rudy"] = lambda: ek.dodaj(el("Utwory z albumu", "AXStaticText", y=300))
sprawdz(zadanie("włącz album rudy", ek, "= -", pewne=False)[2], 1, "nowa wartość bez „Sowa” i poza rozmową: najpierw model ocenia, czy to do niej")
odp, ak, ile = zadanie("włącz album rudy", ek)
sprawdz((odp, ak, ile), (["Pokazałam „Rudy”."], [("klik", "Rudy")], 0), "po imieniu od razu, a w odpowiedzi nazwa z ekranu, nie z mikrofonu")
sprawdz(zadanie("następny utwór", gra(), pewne=False)[2], 0, "dokładnie te same słowa wystarczą i bez imienia")
s.dialog.clear()


ek = gra()
for n in ("klik", "klawisze", "pisz", "wklej"):
    setattr(atrapa.rece, n, getattr(ek, n))
s.drzewo, silnik.rundy, silnik.pytania = ek, ["= Dobrze."], []
s.dialog.append((time.time(), "sowa", "Który utwór włączyć?"))
z = s.wykonaj_zadanie("następny utwór", time.time())
z.gotowe.wait(5)
time.sleep(.05)
sprawdz((len(silnik.pytania), ek.dziennik), (1, []), "gdy Sowa właśnie o coś pytała, odpowiedź rozumie model")

# ---- skok nie zgaduje tego, co i tak zrobi odruch ----
s.dialog.clear()
s.drzewo, s.skacze, s.podejsc = gra(), True, 0
s.dosc.value = 0
s.uslysz_poczatek("Następny utwór", True)
sprawdz(s.proba, None, "słychać znane polecenie: model nie rusza na zapas")
sprawdz(s.dosc.value > 0, True, "a ucho nie czeka na ciszę, tylko od razu kończy zdanie")
dodaj(baza, ["skrót cmd+w"], "zamknij kartę", udane=1, aplikacja="Safari", odpowiedz="Zamknęłam kartę.", lagodna=False)
s.drzewo, s.dosc.value = safari(), 0
s.dialog.append((time.time(), "sowa", "Otworzyłam stronę."))
s.uslysz_poczatek("Zamknij kartę", True)
sprawdz((s.dosc.value, s.proba), (0, None), "„zamknij kartę” i oddech: może paść jeszcze „z pocztą”, więc karta nie znika od razu, a model na zapas też nie rusza")
s.uslysz_poczatek("Zamknij kartę", True, cicho=True)
sprawdz(s.dosc.value > 0, True, "po pół sekundy ciszy zamyka się bez dalszego czekania")
s.skacze = False

# ---- wyłącznik ----
odruch.WLACZONE = False
sprawdz(zadanie("następny utwór", gra(), "klik „Następny”\n= Włączyłam.", "OK")[2], 1, "SOWA_ODRUCHY=0: wszystko przez model")
odruch.WLACZONE = True
print("BŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))
