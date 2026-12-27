"""Zmiana metody: cztery sposoby pisania w jednej akcji, pamięć tego, co gdzie działa, i podpowiedź zamiast trzeciej takiej samej próby."""
from przebieg import BLEDY, atrapa, s, silnik, sprawdz, tekst, zadanie  # noqa: I001
import dostepnosc
import sposoby
import sowa2
from udawany_ekran import Ekran, el

P = "AXTextField"
IM, SCH, WPR, PRO = sposoby.KOLEJNOSC


def formularz(*gluche, wartosc="", www=True, program="Safari", rola=P, strona="panel.home.pl"):
    e = Ekran(el("Nazwa hosta", rola, x=100, y=100, w=200, h=30, wartosc=wartosc), el("Zapisz", x=100, y=200), aplikacja=program)
    e.na_stronie, e.gluche, e.strona = www, set(gluche), strona if www else ""
    return e


def pisane(reka): return [x for x in reka if x[0] in ("pisz", "wklej", "wprost", "prosto")]


# ---- puste pole formularza na stronie to nie to samo co ukryte pole edytora ----
zwykle = {"wartosc": "", "www": True, "rola": P, "podrola": "", "ramka": (0, 0, 200, 30)}
sprawdz([dostepnosc.milczy(p) for p in (zwykle, zwykle | {"rola": "AXTextArea"}, zwykle | {"ramka": (0, 0, 1, 20)}, zwykle | {"podrola": "AXSecureTextField"}, zwykle | {"www": False, "ramka": None}, {"wartosc": "", "www": True})],
        [False, True, True, True, False, True], "pustej wartości wierzymy tylko w zwykłym polu formularza")
sprawdz(sowa2.nie_dotarlo("5", zwykle, zwykle | {"ramka": (60, 0, 200, 30)}), False, "kursor przeskoczył do następnego pola: niczego nie wpisujemy drugi raz")
sprawdz([sowa2.po_wstawieniu("X", {"wartosc": w, "kursor": k}) for w, k in (("", None), ("abcd", (1, 2)), ("ab", None), ("😀b", (2, 0)))], ["X", "aXd", None, "😀Xb"], "wstawienie w miejsce kursora")

# ---- drabina ----
e = formularz("pisz")
odp, reka, pytan = zadanie("wpisz www w nazwę hosta", e, "wpisz „Nazwa hosta” = www\n= Wpisałam.")
sprawdz((odp, pisane(reka), e.jest("Nazwa hosta").wartosc, pytan), (["Wpisałam."], [("pisz", "www"), ("wklej", "www")], "www", 1), "klawisze przepadły na stronie: schowek w tej samej akcji, bez pytania modelu")

odp, reka, _ = zadanie("wpisz ftp w nazwę hosta", e := formularz("pisz"), "wpisz „Nazwa hosta” = ftp\n= Wpisałam.")
sprawdz((pisane(reka), e.jest("Nazwa hosta").wartosc), ([("wklej", "ftp")], "ftp"), "następnym razem w tym miejscu od razu schowek")

odp, reka, _ = zadanie("wpisz ftp", e := formularz("pisz", strona="inna.pl"), "wpisz „Nazwa hosta” = ftp\n= Wpisałam.")
sprawdz(pisane(reka), [("pisz", "ftp"), ("wklej", "ftp")], "na innej stronie zaczyna od klawiatury")

odp, reka, _ = zadanie("wpisz ftp", e := formularz("pisz", "wklej", strona="trzecia.pl"), "wpisz „Nazwa hosta” = ftp\n= Wpisałam.")
sprawdz((pisane(reka), e.jest("Nazwa hosta").wartosc, odp), ([("pisz", "ftp"), ("wklej", "ftp"), ("wprost", "ftp")], "ftp", ["Wpisałam."]), "ani klawisze, ani schowek: wprost do pola")

odp, reka, _ = zadanie("wpisz ftp", e := formularz("pisz", "wklej", "wprost", strona="czwarta.pl"), "wpisz „Nazwa hosta” = ftp\n= Wpisałam.")
sprawdz((pisane(reka)[-1], e.jest("Nazwa hosta").wartosc), (("prosto", "ftp"), "ftp"), "na końcu klawisze prosto do programu")

e = formularz("pisz", "wklej", "wprost", "prosto", strona="piata.pl")
odp, reka, _ = zadanie("wpisz ftp", e, "wpisz „Nazwa hosta” = ftp\n= Wpisałam.", "= Nie da się.")
sprawdz((odp, len(pisane(reka)), "Próbowałam tak: klawiatura, schowek, wprost do pola, klawisze prosto do programu" in tekst(1)), (["Nie da się."], 4, True), "gdy nic nie działa, model wie, czego już nie próbować", tekst(1))
sprawdz(any("home.pl" in str(w) for w in s.dosw.baza._pytaj("select * from sposoby")), False, "adresu strony nie ma w pliku")
sprawdz(s.dosw.baza.sposoby("Safari|piata.pl"), [], "nieudane wszystko: to pole, a nie sposób, więc nic nie zapamiętujemy")

odp, reka, _ = zadanie("napisz notatkę", e := formularz("pisz", "wklej", wartosc="Stare", www=False, rola="AXTextArea", program="Notatki"), "wpisz „Nazwa hosta” = Nowe\n", "= Nie da się.")
sprawdz(("wprost" in [x[0] for x in pisane(reka)], e.jest("Nazwa hosta").wartosc), (False, "Stare"), "dokumentu nie podmieniamy w całości")

odp, reka, _ = zadanie("wpisz w edytorze", e := formularz("pisz", rola="AXTextArea", strona="docs.google.com"), "wpisz „Nazwa hosta” = Nowe\n", "= Sprawdziłam.")
sprawdz(pisane(reka), [("pisz", "Nowe")], "ukryte pole edytora na stronie: drugi raz nie wpisujemy")

# ---- wysłanie Enterem tylko raz ----
odp, reka, _ = zadanie("szukaj kota", e := formularz(strona="panel.home.pl"), "wpisz „Nazwa hosta” = kot ⏎\n= Szukam.".replace(" ⏎", "\\n"), "= Szukam.")
sprawdz(sum(x[0] == "pisz" and x[1].endswith("\n") for x in reka) <= 1, True, "Enter idzie najwyżej raz", reka)

# ---- pamięć kolejności ----
sp = sposoby.Sposoby()
sprawdz(sp.pisanie("A"), [IM, SCH, WPR, PRO], "domyślna kolejność")
sp.pisalo("A", [IM, SCH], WPR)
sprawdz(sp.pisanie("A")[0], WPR, "pierwszy ten, który tu zadziałał")
sp.zapisz("A", sposoby.PISANIE, IM, True)
sprawdz(sp.pisanie("A")[0], IM, "gdy klawiatura znowu działa, wraca na początek")
sp.pisalo("B", [], IM)
sprawdz(sp.znane.get("B", (0, {}))[1], {}, "zwykłe pisanie niczego nie zapisuje")

# ---- próby: podpowiedź ----
e = Ekran(el("Plik", x=100, y=100), el("Inne", x=300, y=100), aplikacja="Edytor")
e.skutki["Plik"] = lambda: e.dodaj(el("Zapisz jako", x=100, y=300)) if len(e.elementy) < 3 else None
odp, reka, _ = zadanie("zapisz jako", e, "klik „Zapisz jako”\n", "klik „Plik”\n", "klik „Zapisz jako”\n= Zapisane.", "-")
sprawdz(("Poprzednio" in tekst(1), [w[:2] for w in s.dosw.baza.sposoby("Edytor")]), (False, [("klik zapisz jako", "klik „Plik”; klik „Zapisz jako”")]), "po udanym zadaniu zostaje to, co pomogło", s.dosw.baza.sposoby("Edytor"))

e = Ekran(el("Plik", x=100, y=100), el("Inne", x=300, y=100), aplikacja="Edytor")
zadanie("zapisz jako", e, "klik „Zapisz jako”\n", "= Nie ma.")
sprawdz("Poprzednio, gdy to tutaj zawiodło, pomogło: klik „Plik”; klik „Zapisz jako”." in tekst(1), True, "następnym razem model dowiaduje się tego przy pierwszej porażce", tekst(1))

e = Ekran(el("Plik", x=100, y=100), el("Inne", x=300, y=100), aplikacja="Trzeci")
zadanie("kliknij drzwi", e, "klik „Drzwi”\n", "klik „Drzwi”\n", "= Nie ma.")
sprawdz(("nie powtarzaj tego" in tekst(1), "To już 2. raz to samo" in tekst(2)), (False, True), "druga taka sama porażka: zmień drogę", tekst(2))

e = Ekran(el("Rozwiń", x=100, y=100), el("Inne", x=300, y=100), aplikacja="Czwarty")
zadanie("rozwiń", e, "klik „Rozwiń”\n", "klik „Rozwiń”\n", "= Nic.")
sprawdz(("dalej nic" in tekst(1), "To już 2. raz to samo i dalej nic" in tekst(2)), (False, True), "klik trafia, a ekran stoi: przy drugim razie model to wie", tekst(2))

# ---- zapominanie i wyłączona nauka ----
sprawdz("klik „Plik”; klik „Zapisz jako”" in open(s.dosw.spisz(), encoding="utf-8").read(), True, "widać to w spisie pamięci")
sprawdz(sposoby.Sposoby(s.dosw.baza, wolno=lambda: False).zamiast("Edytor", "klik zapisz jako"), "", "przy wyłączonej nauce nie sięga do zapisanych")
cicha = sposoby.Sposoby(s.dosw.baza, wolno=lambda: False)
cicha.pisalo("Cichy", [IM], SCH)
sprawdz((s.dosw.baza.sposoby("Cichy"), cicha.pisanie("Cichy")[0]), ([], SCH), "przy wyłączonej nauce nic nie zostaje na dysku, a w tej sesji i tak wie")
s.dosw.baza.zapomnij_mape()
sprawdz(s.dosw.baza._pytaj("select count(*) from sposoby")[0][0], 0, "„zapomnij mapę” kasuje też to")

# ---- hasło, a kursor w innym polu ----
haslo = {"wartosc": "", "www": False, "rola": P, "podrola": "AXSecureTextField", "pid": 1, "aplikacja": "X", "nazwa": "Hasło", "ramka": (0, 0, 200, 30)}
puls = type("P", (), {"sposoby": sposoby.Sposoby()})()
sprawdz(sowa2.Pulpit.drogi_pisania(puls, "X", "tajne", haslo, False), [IM], "hasło tylko z klawiatury, nigdy przez schowek")
e = formularz("pisz", strona="szosta.pl")
drugie = el("Komentarz", P, x=100, y=300, w=200, h=30, wartosc="")
e.dodaj(drugie)
stare = e.pisz
e.pisz = lambda tekst, jak="pisz", **k: (stare(tekst, jak, **k), setattr(e, "fokus_na", drugie))[0]
odp, reka, _ = zadanie("wpisz ftp", e, "wpisz „Nazwa hosta” = ftp\n", "= Nie wiem.")
sprawdz((pisane(reka), drugie.wartosc), ([("pisz", "ftp")], ""), "kursor uciekł do innego pola: następnych sposobów nie próbuje")

# ---- odmowa to nie porażka sposobu ----
e = Ekran(el("Usuń konto", x=100, y=100), el("Inne", x=300, y=100), aplikacja="Piąty")
prawdziwa, s.zgoda_dla_sdk = s.zgoda_dla_sdk, lambda z, p, k: False
zadanie("usuń konto", e, "klik „Usuń konto”\n", "klik „Usuń konto”\n", "= Nie.")
s.zgoda_dla_sdk = prawdziwa
sprawdz(("nie powtarzaj tego" in tekst(2) or "Zobacz linią" in tekst(2), "Nie obchodź tego inną drogą" in tekst(2)), (False, True), "po odmowie nie ma podpowiedzi, jak ją obejść", tekst(2))
raise SystemExit(bool(BLEDY))
