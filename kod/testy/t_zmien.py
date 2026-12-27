"""Poprawianie samego fragmentu tekstu w polu. Bez tego każde dopowiedzenie do dyktowanego promptu to pisanie całości od nowa:
w dzienniku z 23-24.12.2026 po 140-440 tokenów na jedno zdanie użytkownika i drugie pytanie na sprawdzenie."""
import copy
import os
import sys

from przebieg import BLEDY, s, silnik, sprawdz, tekst, zadanie
from udawany_ekran import Ekran, el
import linie
import po_nazwie

PROMPT = "Dodaj realizm do mapy Warszawy, tak jak robi to sesja „Mapy gry”."
TWARDA = chr(160)


class Zdjecia(Ekran):
    """Odczyt to zdjęcie z tamtej chwili, jak w prawdziwym drzewie."""
    psuje = None

    def przod(self, *a, **k):
        w = super().przod()
        w.elementy = [copy.copy(e) for e in w.elementy]
        return w

    def ma_fokus(self, e): return (self.fokus_na.rola, self.fokus_na.nazwa) == (e.rola, e.nazwa)
    def ten_sam(self, e): return True
    def trafiony(self, e, x, y): return True

    def pisz(self, tekst, jak="pisz", po_znaku=False, **k):
        super().pisz(tekst[:1] if self.na_stronie and jak == "pisz" and not po_znaku else tekst, jak, po_znaku)   # edytor na stronie bierze z klawisza jeden znak
        if self.psuje:
            self.fokus_na.wartosc = self.psuje(self.fokus_na.wartosc)


def okno(wartosc=PROMPT, rola="AXTextArea", zaznacza=True, psuje=None, **k):
    ek = Zdjecia(el("Prompt", rola, x=400, y=700, w=600, h=60, wartosc=wartosc, **k), el("Send", x=1010, y=700), aplikacja="Claude")
    ek.fokus_na, ek.umie_zaznaczyc, ek.psuje = ek.elementy[0], zaznacza, psuje
    return ek


print("--- linia")
for linia, ma in (("zmień „kot” = kot i pies", ("kot", "kot i pies")), ("Zmień „kot” na „kot i pies”", ("kot", "kot i pies")), ("zmień „tak jak”  =", ("tak jak", "")),
                  ("zmień „sesja „Mapy gry”” = sesja „Mapy”", ("sesja „Mapy gry”", "sesja „Mapy”")), ("zmień „a” = b\\nc", ("a", "b\nc"))):
    sprawdz(linie.rozbierz(linia), ("zmien", {"stare": ma[0], "nowe": ma[1]}), linia)
    sprawdz(linie.rozbierz(linie.zapisz("zmien", {"stare": ma[0], "nowe": ma[1]})), ("zmien", {"stare": ma[0], "nowe": ma[1]}), "  i z powrotem")
sprawdz(linie.rozbierz("zmień tytuł na inny"), None, "zwykłe zdanie to nie akcja")

print("--- podmiana jednym pytaniem do modelu")
for opis, ek, linia, ma, rece_ in (
        ("fragment w środku", okno(), "zmień „mapy Warszawy” = mapy Warszawy oraz animacje żołnierzy", PROMPT.replace("Warszawy", "Warszawy oraz animacje żołnierzy"), [("pisz", "mapy Warszawy oraz animacje żołnierzy")]),
        ("emoji przed fragmentem", okno("🙂🙂 Dodaj realizm"), "zmień „realizm” = śnieg", "🙂🙂 Dodaj śnieg", [("pisz", "śnieg")]),
        ("inna wielkość liter i twarda spacja", okno(f"Dodaj realizm w{TWARDA}Warszawie"), "zmień „dodaj realizm w warszawie” = Dodaj śnieg", "Dodaj śnieg", [("pisz", "Dodaj śnieg")]),
        ("długi fragment skrócony wielokropkiem", okno(), "zmień „tak jak … sesja” = jak", "Dodaj realizm do mapy Warszawy, jak „Mapy gry”.", [("pisz", "jak")]),
        ("samo usunięcie, bez podwójnej spacji", okno(), "zmień „do mapy Warszawy,” =", "Dodaj realizm tak jak robi to sesja „Mapy gry”.", [("skrót", "delete")]),
        ("nowy wiersz nie jest Enterem", okno(), "zmień „Warszawy,” = Warszawy.\\nZrób to", PROMPT.replace("Warszawy,", "Warszawy.\nZrób to"), [("wklej", "Warszawy.\nZrób to")]),
        ("program nie pozwala zaznaczyć fragmentu", okno(zaznacza=False), "zmień „realizm” = śnieg", PROMPT.replace("realizm", "śnieg"), [("skrót", "cmd+a"), ("wklej", PROMPT.replace("realizm", "śnieg"))])):
    odp, ak, ile = zadanie("zmień to", ek, linia + "\n= Zmieniłam.", "OK")
    sprawdz((ek.elementy[0].wartosc, ak, odp, ile), (ma, rece_, ["Zmieniłam."], 1), opis)
sprawdz(zadanie.z.slad is None or zadanie.z.slad.obce, True, "poprawka jednego zdania nie staje się drogą na przyszłość")

ek = okno()
ek.na_stronie = True
odp, _, ile = zadanie("zmień to", ek, "zmień „realizm” = śnieg i mróz\n= Zmieniłam.", "OK")
sprawdz((ek.elementy[0].wartosc, odp, ile), (PROMPT.replace("realizm", "śnieg i mróz"), ["Zmieniłam."], 1), "na stronie tekst idzie znak po znaku, więc nie zostaje z niego jedna litera")

print("--- model dostaje wprost, czemu nie")
for opis, ek, linia, co in (
        ("fragmentu nie ma", okno(), "zmień „Krakowa” = Gdyni", "Dodaj realizm do mapy Warszawy"),
        ("fragment stoi dwa razy", okno("kot i kot"), "zmień „kot” = pies", "2 razy"),
        ("kursor nie stoi w polu", okno(rola="AXButton"), "zmień „mapy” = planu", "Kursor nie stoi"),
        ("program nie mówi, co jest w polu", okno(None), "zmień „mapy” = planu", "cmd+a"),
        ("pole na hasło", okno("tajne", rola="AXTextField", podrola="AXSecureTextField"), "zmień „tajne” = jawne", "hasło")):
    _, ak, ile = zadanie("zmień to", ek, linia + "\n= Zmieniłam.", "= Nie wyszło.")
    sprawdz((ak, ile, co in tekst(1)), ([], 2, True), opis)
ek = okno(psuje=lambda t: t.replace("śnieg", "śnieżka"))
odp, _, ile = zadanie("zmień to", ek, "zmień „realizm” = śnieg\n= Zmieniłam.", "= Program poprawił to po swojemu.")
sprawdz((ile, "śnieżka" in tekst(1), odp), (2, True, ["Program poprawił to po swojemu."]), "program zmienił tekst po swojemu: model to widzi")

print("--- przed końcem zdania")
sprawdz(po_nazwie.namierz(okno(), "zmien", {"stare": "a", "nowe": "b"}), None, "nie ma czego wskazać i nic się nie psuje")
# ---- gdy zmieniają się same odstępy albo wielkość liter, pole od początku „wygląda tak samo”: schowek wróciłby, zanim program go przeczyta, i wkleiłoby się to, co leżało w nim wcześniej ----
for opis, zaznacza in (("sam odstęp: skutek widać dopiero po wklejeniu", True), ("to samo, gdy program nie pozwala zaznaczyć fragmentu", False)):
    ek, widac = okno("Będę o ósmej. Weź laptopa.", zaznacza=zaznacza), []

    def wklej(tekst, odczekaj_s=.3, doszlo=None, ek=ek, widac=widac):
        widac.append(doszlo())
        Zdjecia.wklej(ek, tekst, odczekaj_s, doszlo)
        widac.append(doszlo())
    ek.wklej = wklej
    odp, _, ile = zadanie("daj to od nowego akapitu", ek, "zmień „ósmej. Weź” = ósmej.\\n\\nWeź\n= Zrobione.", "OK")
    sprawdz((widac, ek.elementy[0].wartosc, ile), ([False, True], "Będę o ósmej.\n\nWeź laptopa.", 1), opis)
ek = okno("Będę o ósmej.")
odp, ak, ile = zadanie("popraw to", ek, "zmień „ósmej” = ósmej\n= Już tak jest.", "OK")
sprawdz((ek.elementy[0].wartosc, ak, odp, ile), ("Będę o ósmej.", [], ["Już tak jest."], 1), "zmiana na to samo niczego nie rusza i nie jest błędem")

print("BŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))
