"""Nauka dróg: co model dostaje, co z jego propozycji wolno zapisać, a co odpada."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import nauka  # noqa: E402
from pamiec import Droga, Fakt  # noqa: E402

BLEDY = []


def sprawdz(jest, ma, opis):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis)
    if jest != ma:
        BLEDY.append(opis)


NOTATKA = {"polecenie": "Zapisz w notatkach kup mleko", "dopowiedziane": [], "aplikacja": "Notes", "strona": "", "odpowiedz": "Zapisałam.",
           "kroki": [{"linia": "otwórz Notatki", "aplikacja": "Safari", "strona": "youtube.com"}, {"linia": "klik „Szukaj”", "aplikacja": "Notes", "strona": ""},
                     {"linia": "skrót cmd+n", "aplikacja": "Notes", "strona": ""}, {"linia": "pisz kup mleko", "aplikacja": "Notes", "strona": ""}],
           "nowe": ["kup mleko", "1 notatka"]}
DOBRA = {"nazwa": "Nowa notatka w Notatkach", "parametry": ["treść notatki"], "kroki": ["otwórz Notatki", "skrót cmd+n", "pisz {1}", "sprawdź „{1}”"], "odpowiedz": "Zapisałam: {1}.",
         "wartosci": ["kup mleko"]}


def bez(**zmiany): return {**DOBRA, **zmiany}


# ---- wstawianie wartości ----
sprawdz(nauka.krok("wpisz „Do” = {1}", ["Anna „Ania” Kowalska"]), ("wpisz", {"nazwa": "Do", "tekst": "Anna „Ania” Kowalska"}), "cudzysłów w wartości niczego nie przestawia")
sprawdz(nauka.krok("menu Plik > {2}", ["a", "Zapisz"]), ("menu", {"sciezka": ["Plik", "Zapisz"]}), "miejsce w ścieżce menu")
sprawdz(nauka.krok("pisz {1}\\n", ["dwie\\nlinie"]), ("type", {"text": "dwie\nlinie\n"}), "nowa linia w wartości i w kroku")

# ---- co wolno zapisać ----
sprawdz(nauka.zastrzezenie(DOBRA, NOTATKA), "", "kroki z przebiegu, dane zamienione na miejsca, dowód na końcu")
for zmiana, ma, opis in [
    (dict(kroki=["otwórz Notatki", "skrót cmd+n", "pisz kup mleko"]), "dane", "treść użytkownika została w krokach"),
    (dict(nazwa="Notatka kup mleko"), "dane", "treść użytkownika w nazwie"),
    (dict(kroki=["otwórz Notatki", "klik „Nowa notatka”", "pisz {1}"]), "nie było", "krok, którego nie było w przebiegu"),
    (dict(kroki=["pisz {1}", "skrót cmd+n"]), "nie było", "kroki w innej kolejności"),
    (dict(kroki=["otwórz Notatki", "skrót cmd+n", "pisz {2}"]), "miejsca", "miejsce bez parametru"),
    (dict(parametry=["treść", "folder"], wartosci=["kup mleko", "Zakupy"]), "miejsca", "parametr, którego nikt nie używa"),
    (dict(wartosci=[]), "miejsca", "brak wartości z przebiegu"),
    (dict(kroki=["otwórz Notatki", "skrót cmd+n", "pisz {1}", "sprawdź „Zapisano notatkę”"]), "dowód", "zmyślony napis do sprawdzenia"),
    (dict(kroki=["klik 400 48", "pisz {1}"]), "współrzędne", "współrzędne"),
    (dict(kroki=["otwórz Notatki", "skrót cmd+n", "pisz {1}", "sprawdź „{1}” albo „Zapisano notatkę”"]), "kilka nazw", "kilka możliwych nazw: droga ma wiedzieć, a nie zgadywać"),
    (dict(kroki=[]), "kroki", "pusta droga"),
    (dict(kroki=["otwórz Notatki", "dzwoń do {1}"]), "kroki", "linia, której program nie zna"),
    (dict(kroki=["otwórz Notatki", "skrót {1}"]), "kroki", "skrót klawiszowy nie może zależeć od słów użytkownika"),
    (dict(kroki=["otwórz Safari", "skrót cmd+n", "pisz {1}"]), "nie było", "otwiera inną aplikację niż ta, w której to się działo"),
]:
    sprawdz(ma in nauka.zastrzezenie(bez(**zmiana), NOTATKA) and nauka.zastrzezenie(bez(**zmiana), NOTATKA) != "", True, f"odpada: {opis} ({nauka.zastrzezenie(bez(**zmiana), NOTATKA)})")
PLIK = {**NOTATKA, "kroki": [{"linia": "skrót cmd+s", "aplikacja": "Numbers", "strona": ""}, {"linia": "pisz Raport końcowy\\n", "aplikacja": "Numbers", "strona": ""}], "nowe": ["Raport końcowy.pdf"]}
sprawdz(nauka.zastrzezenie(bez(nazwa="Zapisanie pod nazwą", kroki=["skrót cmd+s", "pisz {1}\\n", "sprawdź „{1}”"], wartosci=["Raport końcowy"]), PLIK), "", "nazwa pliku bez rozszerzenia jest dowodem, gdy pojawił się ten plik")
sprawdz("akurat" in nauka.zastrzezenie(bez(nazwa="Zmiana nazwy pliku", kroki=["pisz {1}\\n", "sprawdź „{1}”"], wartosci=["Raport końcowy"]), PLIK), True, "sam tekst z Enterem: nie wiadomo, dokąd by poszedł")
w_srodku = {**NOTATKA, "kroki": NOTATKA["kroki"][2:]}
sprawdz(nauka.zastrzezenie(DOBRA, w_srodku), "nie było: „otwórz Notatki”", "gdy aplikacja była już otwarta, program sam ją kiedyś otworzy: krok zbędny")
sprawdz(nauka.zastrzezenie(bez(kroki=["skrót cmd+n", "pisz {1}"]), w_srodku), "", "droga zaczyna się tam, gdzie zaczęło się zadanie")
sprawdz("tajne" in nauka.zastrzezenie(bez(odpowiedz="Kod to 482913."), NOTATKA), True, "odpada: kod w odpowiedzi")
for zmiana, ma, opis in [
    (dict(kroki=["sprawdź „kup mleko”", "skrót cmd+n", "pisz {1}"]), "sprawdzenia", "zaczyna się od sprawdzenia"),
    (dict(nazwa="Notatka {2}"), "miejsca", "w nazwie miejsce, którego nie ma"),
    (dict(odpowiedz="Zapisałam {1} w {3}."), "miejsca", "w odpowiedzi miejsce, którego nie ma"),
    (dict(odpowiedz="Zapisałam {0}."), "miejsca", "miejsca liczą się od jednego"),
    (dict(nazwa=7), "niepełne", "nazwa, która nie jest tekstem"),
    (dict(kroki="skrót cmd+n"), "niepełne", "kroki, które nie są listą"),
    (dict(kroki=["skrót cmd+n", {"pisz": 1}]), "niepełne", "krok, który nie jest tekstem"),
    (dict(parametry="treść"), "niepełne", "parametry, które nie są listą"),
    (dict(wartosci=[["kup mleko"]]), "niepełne", "wartość, która nie jest tekstem"),
    (dict(odpowiedz=["Zapisałam."]), "niepełne", "odpowiedź, która nie jest tekstem"),
    (dict(kroki=[f"klik „A{i}”" for i in range(40)]), "niepełne", "czterdzieści kroków"),
]:
    sprawdz(ma in nauka.zastrzezenie(bez(**zmiana), NOTATKA) and nauka.zastrzezenie(bez(**zmiana), NOTATKA) != "", True, f"odpada: {opis} ({nauka.zastrzezenie(bez(**zmiana), NOTATKA)})")


# ---- to, co zostaje w drodze na stałe ----
def zad(polecenie, *kroki, **k):
    """Kroki: linia albo (linia, co o niej wiadomo ze śladu)."""
    kroki = [k_ if isinstance(k_, tuple) else (k_, {}) for k_ in kroki]
    return {"polecenie": polecenie, "dopowiedziane": [], "odpowiedz": "Zrobione.", "nowe": [], "kroki": [{"linia": l, "aplikacja": "P", "strona": "", **wie} for l, wie in kroki], **k}


def ocen(z, kroki=None, wartosci=(), **k):
    return nauka.zastrzezenie({"nazwa": "Próbna droga", "parametry": [f"miejsce {i}" for i in range(len(wartosci))], "wartosci": list(wartosci), "kroki": kroki or [x["linia"] for x in z["kroki"]], "odpowiedz": "Zrobione.", **k}, z)


WIERSZ = {"tresc": True}
for z, kroki, wartosci, ma, opis in [
    (zad("zapisz plik", "skrót cmd+s", "pisz ok"), None, (), "", "krótka stała"),
    (zad("dopisz podpis", "klik „Nowa”", "pisz Pozdrawiam serdecznie"), None, (), "wpisana na stałe", "dłuższa treść zostaje w drodze"),
    (zad("otwórz youtube", "skrót cmd+l", "pisz youtube.com\\n"), None, (), "", "adres może być stały"),
    (zad("wyszukaj lofi na youtube", "skrót cmd+l", "pisz youtube.com/results?search_query=lofi\\n"), ["skrót cmd+l", "pisz youtube.com/results?search_query={1}\\n"], ["lofi"], "", "adres z miejscem na słowa"),
    (zad("wypchnij projekt", "skrót cmd+t", "pisz git push origin main --force-with-lease --verbose\\n"), None, (), "wpisana na stałe", "to już nie adres"),
    (zad("napisz Ani że oddzwonię", "wpisz „Wiadomość” = Oddzwonię\\n"), ["wpisz „Wiadomość” = {1}\\n"], ["Oddzwonię"], "akurat było otwarte", "wysłane do rozmowy, która już stała na ekranie"),
    (zad("napisz Ani że oddzwonię", ("klik „Wiadomość”", {"pole": "Wiadomość"}), "pisz Oddzwonię", "klik „Wyślij”"), ["klik „Wiadomość”", "pisz {1}", "klik „Wyślij”"], ["Oddzwonię"], "akurat było otwarte", "to samo z kliknięciem w pole i przyciskiem"),
    (zad("napisz do Ani że oddzwonię", ("klik „Ania”", WIERSZ), "wpisz „Wiadomość” = Oddzwonię\\n"), ["klik „{1}”", "wpisz „Wiadomość” = {2}\\n"], ["Ania", "Oddzwonię"], "", "najpierw wybrana osoba, potem treść"),
    (zad("wyszukaj lofi", "wpisz „Szukaj” = lofi\\n"), ["wpisz „Szukaj” = {1}\\n"], ["lofi"], "", "Enter w szukaniu niczego nie wysyła"),
    (zad("napisz do Tomka cześć", ("klik „Tomek”", WIERSZ), "wpisz „Wiadomość” = Cześć\\n"), ["klik „Tomek”", "wpisz „Wiadomość” = {1}\\n"], ["Cześć"], "ze zdania", "osoba ze zdania została na stałe"),
    (zad("wejdź w nowego maila", ("klik „Faktura 11/2026”", WIERSZ)), None, (), "akurat", "wiersz wzięty z ekranu, a nie ze zdania"),
    (zad("otwórz tę wiadomość", ("klik „Spotkanie”", WIERSZ)), None, (), "akurat", "„tę”: zależy od tego, co było widać"),
    (zad("odpisz mu, że jestem", ("klik „Tomek”", WIERSZ), "wpisz „Wiadomość” = Jestem\\n"), ["klik „Tomek”", "wpisz „Wiadomość” = {1}\\n"], ["Jestem"], "akurat", "„mu” też"),
    (zad("wejdź w link z newslettera", ("klik „Zobacz całą ofertę na jesień”", WIERSZ)), None, (), "akurat", "długi link, o którym zdanie nic nie mówi"),
    (zad("pokaż pocztę", ("klik „Odebrane”", WIERSZ)), None, (), "", "krótka stała pozycja z boku"),
    (zad("pokaż notatki zakupowe", ("klik „Zakupy”", WIERSZ)), None, (), "", "pozycja, o której mowa w zdaniu, ale to nie nazwa własna"),
]:
    jest = ocen(z, kroki, wartosci)
    sprawdz(jest == "" if ma == "" else ma in jest, True, f"{'zostaje' if ma == '' else 'odpada'}: {opis} ({jest})")

# ---- gdzie padł każdy krok ----
Z = {**NOTATKA, "kroki": [{"linia": "otwórz Safari", "aplikacja": "Notes", "strona": ""}, {"linia": "skrót cmd+l", "aplikacja": "Safari", "strona": "stara.pl"}, {"linia": "pisz youtube.com\\n", "aplikacja": "Safari", "strona": "stara.pl"},
                          {"linia": "wpisz „Szukaj” = lofi\\n", "aplikacja": "Safari", "strona": "youtube.com"}, {"linia": "klik „Pierwszy film”", "aplikacja": "Safari", "strona": "youtube.com"}]}
sprawdz(nauka.miejsca(["otwórz Safari", "skrót cmd+l", "pisz youtube.com\\n", "wpisz „Szukaj” = {1}\\n", "sprawdź „{1}”"], ["lofi"], Z), [["", ""], ["Safari", ""], ["Safari", ""], ["Safari", "youtube.com"], ["", ""]],
        "każdy krok ma swoją aplikację i stronę; pasek adresu działa na każdej stronie")
sprawdz(nauka.miejsca(["klik „Inny”"], [], Z), None, "kroku, którego nie było, nie ma gdzie umieścić")
for kroki, wartosci, aplikacja, strona, ma in ((["wpisz „Szukaj” = {1}\\n"], ["lofi"], "Safari", "youtube.com", True), (["wpisz „Szukaj” = {1}\\n"], ["jazz"], "Safari", "youtube.com", False), (["wpisz „Szukaj” = {1}\\n"], ["lofi"], "Safari", "allegro.pl", False),
                                              (["wpisz „Szukaj” = {1}\\n"], ["lofi"], "Music", "", False), (["otwórz Safari", "wpisz „Szukaj” = {1}\\n", "sprawdź „coś”"], ["lofi"], "", "", True)):
    d = Droga(1, "Szukanie", ["czego"], kroki, "", aplikacja, strona, "pewna", 1, 0)
    sprawdz(nauka.przeszla(d, wartosci, Z), ma, f"{'to ta droga' if ma else 'to nie ta droga'}: {kroki[0]} {wartosci} {aplikacja} {strona}")

# ---- co model dostaje ----
sprawdz("lagodna" in nauka.INSTRUKCJA, True, "uczący mówi też, czy droga jest łagodna")
o = nauka.opis([{**NOTATKA, "dalej": ["nie, w zakupach"]}], [Droga(7, "Nowa karta", [], ["skrót cmd+t"], "Otworzyłam.", "Safari", "", "pewna", 3, 0)], [Fakt(2, "Ania to Anna Kowalska", "osoba")])
sprawdz(all(x in o for x in ("Zadanie 1", "„Zapisz w notatkach kup mleko”", "skrót cmd+n", "„kup mleko”, „1 notatka”", "„nie, w zakupach”", "7. Nowa karta: skrót cmd+t", "Ania to Anna Kowalska")), True, "zadanie, nowości na ekranie, następne słowa, znane drogi i fakty")
sprawdz([l for l in o.splitlines() if l.startswith("[")], ["[Safari, youtube.com]", "[Notes]"], "aplikacja podana osobno i tylko tam, gdzie się zmienia")

# ---- odpowiedź modelu ----
sprawdz(nauka.wczytaj('Oto wynik:\n[{"zadanie": 1, "droga": null, "fakty": []}]\nKoniec.'), [{"zadanie": 1, "droga": None, "fakty": []}], "JSON otoczony tekstem")
sprawdz(nauka.wczytaj("nie wiem"), None, "bez JSON-u: nic")
sprawdz(nauka.wczytaj('[{"zadanie": 1, "droga": {'), None, "urwany JSON: nic")
sprawdz(nauka.wczytaj('[1, "x", {"zadanie": 1}]'), [{"zadanie": 1}], "co nie jest zadaniem, przepada")

print("BŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))
