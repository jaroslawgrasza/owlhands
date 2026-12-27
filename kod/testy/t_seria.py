"""Seria: kroki napisane raz, przejście przez wiele rzeczy, błędy w środku, zgody przy każdej rzeczy, słowa w trakcie i ślad do nauki."""
from przebieg import BLEDY, atrapa, obrazy, s, silnik, sprawdz, tekst, zadanie  # noqa: I001
import time

import nauka
import seria
from udawany_ekran import Ekran, el

P = "AXTextField"


def lista(bez=()):
    """Lista osób: „Dodaj osobę” otwiera pole i „Zapisz”; zapisana osoba pojawia się na liście. bez: kogo program nie chce przyjąć."""
    e = Ekran(el("Dodaj osobę", x=100, y=100), aplikacja="Kontakty")
    e.osoby = []

    def dodaj():
        e.usun("Imię", "Zapisz")
        e.dodaj(el("Imię", P, x=100, y=200, wartosc=""), el("Zapisz", x=300, y=200))

    def zapisz():
        kto = e.jest("Imię").wartosc
        if kto in bez:
            e.usun("Zapisz", "Imię")
            return
        e.osoby.append(kto)
        e.fokus_na = None
        e.usun("Imię", "Zapisz")
        e.dodaj(el(kto, "AXStaticText", x=100, y=300 + 30 * len(e.osoby), w=200))
    e.skutki.update({"Dodaj osobę": dodaj, "Zapisz": zapisz})
    return e


KROKI = "klik „Dodaj osobę”\nwpisz „Imię” = {1}\nklik „Zapisz”\nsprawdź „{1}”\nkoniec\n"

# ---- zapis ----
sprawdz(seria.zloz("Anna ; a@x.pl | Jan ; j@x.pl", ["wpisz „Imię” = {1}", "wpisz „E-mail” = {2}"])[0], [["Anna", "a@x.pl"], ["Jan", "j@x.pl"]], "dwie kolumny po średniku")
sprawdz(seria.zloz("mleko; tłuste | chleb", ["pisz {1}"])[0], [["mleko; tłuste"], ["chleb"]], "średnik w jednej kolumnie to zwykły średnik")
sprawdz(seria.zloz("2..4", ["klik „Strona {1}”"])[0], [["2"], ["3"], ["4"]], "zakres liczb")


def zla(*a):
    try:
        seria.zloz(*a)
        return ""
    except seria.Zla as b:
        return str(b)[:40]


sprawdz([bool(zla(*a)) for a in (("A | B", []), ("A | B", ["klik „OK”"]), ("A | B", ["klik „{1}”", "wpisz „E” = {2}"]), ("A | B", ["Dodaję osobę {1}"]), ("A | B", ["= Gotowe {1}"]), ("1..99", ["klik „{1}”"]), ("A", ["zlec {1}"]))],
        [True] * 7, "seria bez kroków, bez miejsca na dane, bez drugiej kolumny, ze zdaniem w środku i za długa odpada przed pierwszą akcją")

# ---- przejście ----
e = lista()
odp, reka, pytan = zadanie("dodaj Annę, Jana i Ewę", e, "dla każdego: Anna | Jan | Ewa\n" + KROKI + "= Dodałam trzy osoby.")
sprawdz((odp, e.osoby, pytan), (["Dodałam trzy osoby."], ["Anna", "Jan", "Ewa"], 1), "trzy osoby z jednej wiadomości modelu, bez drugiego pytania", reka)
kroki = [k["linia"] for k in zadanie.z.slad.kroki]
sprawdz((len(kroki), zadanie.z.slad.seria, zadanie.z.slad.cisza), (4, 3, False), "w śladzie zostaje jedno przejście", kroki)

e = lista()
odp, _, pytan = zadanie("dodaj Annę i Jana", e, "dla każdego: Anna | Jan\n" + KROKI.replace("koniec\n", "") + "= Dodałam dwie osoby.")
sprawdz((odp, e.osoby), (["Dodałam dwie osoby."], ["Anna", "Jan"]), "zapomniane „koniec”: odpowiedź i tak idzie po serii")

e = lista()
odp, _, pytan = zadanie("dodaj Annę i Jana", e, "dla każdego: Anna | Jan\n" + KROKI, "= Dodałam dwie osoby.")
sprawdz(("Seria: zrobione 2 z 2" in tekst(1), obrazy(1), e.osoby), (True, 1, ["Anna", "Jan"]), "sama seria: wynik i jeden zrzut na końcu", tekst(1))

# ---- nazwy podane z grubsza: po pierwszym przejściu program zna prawdziwe ----
import narzedzia

krok, uzyte = narzedzia.Wykonawca._krok_serii, []
narzedzia.Wykonawca._krok_serii = lambda self, nazwa, dane, *a: (uzyte.append(dane.get("nazwa")), krok(self, nazwa, dane, *a))[1]
e = lista()
odp, _, _ = zadanie("dodaj Annę i Jana", e, "dla każdego: Anna | Jan\n" + KROKI.replace("klik „Dodaj osobę”", "klik „Dodaj” albo „Nowa”") + "= Dodałam.")
narzedzia.Wykonawca._krok_serii = krok
sprawdz((e.osoby, [n for n in uzyte if n and n.startswith("Dodaj")]), (["Anna", "Jan"], ["Dodaj", "Dodaj osobę"]), "druga rzecz idzie już dokładną nazwą", uzyte)

# ---- coś nie wychodzi ----
e = lista(bez=("Jan",))
odp, _, pytan = zadanie("dodaj Annę, Jana i Ewę", e, "dla każdego: Anna | Jan | Ewa\n" + KROKI + "= Dodałam trzy osoby.", "= Jana program nie przyjął.")
sprawdz((odp, e.osoby), (["Jana program nie przyjął."], ["Anna", "Ewa"]), "jedna rzecz nie wyszła: pozostałe i tak są zrobione, a „Dodałam trzy” się nie pokazuje", tekst(1))
sprawdz(("zrobione 2 z 3" in tekst(1), "Nie wyszło: „Jan”" in tekst(1), "Zrobionych nie powtarzaj: „Anna”, „Ewa”" in tekst(1)), (True, True, True), "model wie, co wyszło, a co nie", tekst(1))

e = lista(bez=("A", "B", "C", "D"))
zadanie("dodaj wszystkich", e, "dla każdego: A | B | C | D\n" + KROKI, "= Nie da się.")
sprawdz(("zrobione 0 z 4" in tekst(1), "Jeszcze nieruszone: „C”, „D”" in tekst(1)), (True, True), "dwa błędy z rzędu kończą serię", tekst(1))

e = Ekran(el("Otwórz", x=100, y=100))
odp, reka, _ = zadanie("wyślij", e, "dla każdego: A | B\nklik „Dodaję {1}\nkoniec\n", "= Nie.")
sprawdz((reka, "nie da się powtarzać" in tekst(1)), ([], True), "nieczytelny krok: nic nie ruszyło", tekst(1))

# ---- wysyłanie: zgoda przy każdej rzeczy, a po niepewnym kroku stop ----
wyslane = []
e = Ekran(el("Anna", x=100, y=100), el("Jan", x=100, y=140), el("Usuń", x=400, y=100))
e.skutki["Usuń"] = lambda: wyslane.append(1)
pytania = []
prawdziwa, s.zgoda_dla_sdk = s.zgoda_dla_sdk, lambda z, p, k: pytania.append(getattr(k, "cel", "")) or (getattr(k, "ryzyko", "") == "" or len(wyslane) < 1)
zadanie("usuń Annę i Jana", e, "dla każdego: Anna | Jan\nklik „{1}”\nklik „Usuń”\nkoniec\n", "= Usunęłam tylko Annę.")
s.zgoda_dla_sdk = prawdziwa
sprawdz((pytania.count("Usuń"), len(wyslane), "zrobione 1 z 2" in tekst(1)), (2, 1, True), "o usunięcie program pyta przy każdej rzeczy osobno, a odmowa zatrzymuje serię", (pytania, tekst(1)))

# ---- użytkownik mówi w trakcie ----
e = lista()


def dopowiedz(z):
    koniec = time.time() + 5
    while not e.osoby and time.time() < koniec:
        time.sleep(.005)
    with s.zamek:
        z.dopiski.append("Ewy nie")


odp, _, _ = zadanie("dodaj Annę, Jana i Ewę", e, "dla każdego: Anna | Jan | Ewa | Ola | Piotr\n" + KROKI, "= Dobrze, bez Ewy.", w_trakcie=dopowiedz)
sprawdz((len(e.osoby) < 5, "Przerwałam, bo użytkownik się odezwał" in tekst(1)), (True, True), "słowa w trakcie zatrzymują serię po bieżącej rzeczy", (e.osoby, tekst(1)))

# ---- poprawka w pół rzeczy: ani jednego ruchu więcej (hamulec.py) ----
e = lista()
liczba = []


def popraw(z):
    koniec = time.time() + 5
    while not e.osoby and time.time() < koniec:
        time.sleep(.005)
    s.wykonaj_zadanie("Nie, jednak tylko Anna", time.time())
    liczba.append(len(e.osoby))


odp, _, _ = zadanie("dodaj Annę, Jana, Ewę, Olę i Piotra", e, "dla każdego: Anna | Jan | Ewa | Ola | Piotr\n" + KROKI, "= Dobrze, tylko Anna.", w_trakcie=popraw)
sprawdz((liczba and len(e.osoby) - liczba[0] <= 1, len(e.osoby) < 4, "Nie, jednak tylko Anna" in tekst(1)), (True, True, True), "„Nie, jednak...” zatrzymuje serię w pół rzeczy, a model dostaje te słowa", (liczba, e.osoby, tekst(1)))

# ---- treść osobno dla każdej rzeczy ----
e = Ekran(el("Zakładka A", x=100, y=60, w=90), el("Zakładka B", x=300, y=60, w=90), aplikacja="Safari")
e.skutki.update({"Zakładka A": lambda: (e.usun("Cena drugiego roweru to 900 zł razem z dostawą"), e.dodaj(el("Cena pierwszego roweru to 700 zł razem z dostawą", "AXStaticText", y=300))),
                 "Zakładka B": lambda: (e.usun("Cena pierwszego roweru to 700 zł razem z dostawą"), e.dodaj(el("Cena drugiego roweru to 900 zł razem z dostawą", "AXStaticText", y=300)))})
zadanie("który rower jest tańszy", e, "dla każdego: Zakładka A | Zakładka B\nklik „{1}”\nprzeczytaj\nkoniec\n", "= Pierwszy, **700 zł**.")
t = tekst(1)
sprawdz((t.find("=== Zakładka A") < t.find("700 zł") < t.find("=== Zakładka B") < t.find("900 zł"), obrazy(1)), (True, 0), "czytanie w serii: treść przy swojej rzeczy, bez zrzutów", t)

# ---- nauka z serii ----
z = {"polecenie": "dodaj Annę i Jana", "dopowiedziane": [], "kroki": [{"linia": l, "aplikacja": "Kontakty", "strona": ""} for l in ("klik „Dodaj osobę”", "wpisz „Imię” = Anna", "klik „Zapisz”")], "nowe": ["Anna"], "odpowiedz": "Dodałam dwie osoby.", "seria": 2}
sprawdz("przeszły potem jeszcze 1 razy" in nauka.opis([z], [], []), True, "nauka wie, że to było jedno przejście z kilku")
raise SystemExit(bool(BLEDY))
