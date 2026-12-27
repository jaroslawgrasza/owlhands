"""Kiedy program sam widzi skutek ostatniej akcji i nie pyta o niego modelu, a kiedy dalej ma go obejrzeć model.

2026-12-23: w 95 z 250 poleceń z co najmniej dwiema turami ostatnia tura była samym „OK” i kosztowała 2,2 s.
"""
import copy
import sys
import time

from przebieg import BLEDY, atrapa, s, sprawdz, tekst, zadanie
from udawany_ekran import Ekran, Pozycja, el


def karty(*nazwy, aplikacja="Safari", **k):
    ek = Ekran(*(el(n, "AXRadioButton", x=100 + 90 * i, y=50, wartosc=0, **k) for i, n in enumerate(nazwy)), el("Treść strony", "AXStaticText", y=300), aplikacja=aplikacja)
    return ek


def polecenie(ek, *rundy, wtedy=True, co="zrób to"):
    """wtedy: ekran z chwili, gdy model dostał zrzut. True: taki, jaki naprawdę wtedy był. Od niego wiadomo, czy ekran nie zmienia się sam."""
    s.przypisy.clear()
    if wtedy is not True:
        s.zapamietaj_widok = lambda z: setattr(s, "widok_modelu", wtedy)
    odp, _, ile = zadanie(co, ek, *rundy, "OK", "OK")
    s.__dict__.pop("zapamietaj_widok", None)
    return odp, ile


# ---- skutek widać: jedna tura ----
ek = karty("Poczta", "Mapa")
ek.skutki["cmd+t"] = lambda: ek.dodaj(el("Karta początkowa", "AXRadioButton", x=280, y=50))
sprawdz(polecenie(ek, "skrót cmd+t\n= Otworzyłam nową kartę."), (["Otworzyłam nową kartę."], 1), "skrót z widocznym skutkiem: odpowiedź od razu, bez drugiego pytania")
sprawdz(any("się udały" in p for p in s.przypisy), True, "przy następnym poleceniu model dowie się, że wyszło")

ek = karty("Poczta", "Mapa")
ek.skutki["cmd+w"] = lambda: ek.usun("Mapa")
sprawdz(polecenie(ek, "skrót cmd+w\n= Zamknęłam kartę.", co="zamknij kartę"), (["Zamknęłam kartę."], 1), "zamknięta karta zniknęła")

ek = Ekran(el("Close"), el("Zrzut 1", "AXImage", y=300))
ek.skutki["Close"] = lambda: ek.usun("Close", "Zrzut 1")
sprawdz(polecenie(ek, "klik „Close”\n= Zamknęłam zrzut.", co="zamknij zrzut")[1], 1, "klik po nazwie: okienko zniknęło")

ek = Ekran(el("Wstrzymaj (k)"), el("Film", "AXStaticText", y=300))
ek.skutki["Wstrzymaj (k)"] = lambda: (ek.usun("Wstrzymaj (k)"), ek.dodaj(el("Odtwarzaj (k)")))
sprawdz(polecenie(ek, "klik „Wstrzymaj (k)”\n= Zatrzymałam film.")[1], 1, "przycisk zmienił nazwę na przeciwną")

ek = karty("Poczta")
ek.skutki["cmd+t"] = lambda: ek.za(.2, lambda: ek.dodaj(el("Karta początkowa", "AXRadioButton", x=280, y=50)))
sprawdz(polecenie(ek, "skrót cmd+t\n= Otworzyłam.")[1], 1, "skutek, który przychodzi po chwili, też się liczy")

ek = Ekran(el("Nowy czat"), el("Wiadomość", "AXTextArea", y=300, wartosc=""))
sprawdz(polecenie(ek, "klik „Wiadomość”\n= Kursor jest w polu.")[1], 1, "klik w pole: kursor naprawdę w nim jest")


def strony(teraz="Strona 3 z 40", po="Strona 4 z 40"):
    ek = Ekran(el("Dalej >"), el(teraz, "AXStaticText", y=300))
    ek.skutki["Dalej >"] = lambda: (ek.usun(teraz), ek.dodaj(el(po, "AXStaticText", y=300)))
    return ek


sprawdz(polecenie(strony(), "klik „Dalej >”\n= Strona czwarta.")[1], 1, "zmienił się sam numer strony: to też skutek")
sprawdz(polecenie(strony("Trwa 0:31", "Trwa 0:32"), "klik „Dalej >”\n= Jest dalej.")[1] > 1, True, "zegar tyknąłby i bez kliku, więc skutek ogląda model")
sprawdz(polecenie(strony("214 osób ogląda", "219 osób ogląda"), "klik „Dalej >”\n= Jest dalej.", wtedy=Ekran(el("Dalej >"), el("209 osób ogląda", "AXStaticText", y=300)).przod())[1] > 1, True,
        "licznik, który ruszał się już wcześniej, też niczego nie dowodzi")
t = Ekran(*(el(z, x=100 + 60 * i) for i, z in enumerate("57+=")), el("Wynik 0", "AXStaticText", y=300))
stan = [0]
for z in "57+=":
    t.skutki[z] = lambda: (t.usun(f"Wynik {stan[0]}"), stan.append(stan.pop() + 7), t.dodaj(el(f"Wynik {stan[0]}", "AXStaticText", y=300)))
poczatek = time.time()
polecenie(t, "klik „5”\nklik „+”\nklik „7”\nklik „=”\n= Dwanaście.")
sprawdz((stan, time.time() - poczatek < 1.6), ([28], True), f"cztery klawisze kalkulatora pod rząd, każdy po skutku poprzedniego ({time.time() - poczatek:.2f} s)")

ek = Ekran(el("Zgoda", "AXCheckBox", wartosc=0))
ek.skutki["Zgoda"] = lambda: (ek.usun("Zgoda"), ek.dodaj(el("Zgoda", "AXCheckBox", wartosc=1)))
sprawdz(polecenie(ek, "klik „Zgoda”\n= Zaznaczyłam.")[1], 1, "pole wyboru zmieniło stan")

ek = Ekran(el("Notatka", "AXStaticText"), aplikacja="Notatki")
ek.pozycje = [Pozycja(("Widok", "Ukryj pasek boczny"), "", True)]
ek.dodaj(el("Foldery", "AXStaticText", y=200))
ek.skutki["Ukryj pasek boczny"] = lambda: ek.usun("Foldery")
sprawdz(polecenie(ek, "menu Widok > Ukryj pasek boczny\n= Ukryłam pasek.")[1], 1, "pozycja menu z widocznym skutkiem")

# ---- przewijanie ----
przewin = atrapa.rece.przewin_kierunek


class Zdjecia(Ekran):
    """Odczyt jest tu zdjęciem z tamtej chwili, a nie oknem na te same elementy."""

    def przod(self, *a, **k):
        w = super().przod()
        w.elementy = [copy.copy(e) for e in w.elementy]
        return w


def lista(ile_px):
    ek = Zdjecia(*(el(f"Wiersz {n}", "AXStaticText", y=100 + 40 * i) for i, n in enumerate(("jabłko", "gruszka", "śliwka", "wiśnia"))))

    def ruch(*a, **k):
        for e in ek.elementy:
            e.ramka = (e.ramka[0], e.ramka[1] - ile_px, *e.ramka[2:])
    atrapa.rece.przewin_kierunek = ruch
    return ek


sprawdz(polecenie(lista(60), "przewiń 200 200 dół 5\n= Przewinęłam.")[1], 1, "przewinięcie: to samo stoi wyżej")
sprawdz(polecenie(lista(0), "przewiń 200 200 dół 5\n= Przewinęłam.")[1], 2, "koniec strony: nic się nie ruszyło, więc patrzy model")
atrapa.rece.przewin_kierunek = przewin


# ---- to jeszcze nie skutek: patrzy model ----
def patrzy_model(opis, ek, runda, **k):
    odp, ile = polecenie(ek, runda, **k)
    sprawdz(ile, 2, opis)
    sprawdz("jeszcze nie widać" in tekst(1), True, "   i wie, że odpowiedź na niego czeka")


patrzy_model("skrót, po którym nic się nie stało", karty("Poczta"), "skrót cmd+t\n= Otworzyłam nową kartę.")

ek = Zdjecia(el("Start"), el("12:01", "AXStaticText", y=300), el("0:41 z 3:20", "AXStaticText", y=330))
ek.skutki["cmd+t"] = lambda: (setattr(ek.elementy[1], "nazwa", "12:02"), setattr(ek.elementy[2], "nazwa", "1:00:42 z 3:20:11"))
patrzy_model("zmienił się tylko zegar i licznik filmu", ek, "skrót cmd+t\n= Otworzyłam nową kartę.")

ek = Zdjecia(el("Start"), el("Postęp", "AXProgressIndicator", y=300, wartosc=3))
ek.skutki["cmd+t"] = lambda: (setattr(ek.elementy[1], "wartosc", 4), setattr(ek.elementy[1], "ramka", (100, 305, 90, 24)))
patrzy_model("drgnął pasek postępu", ek, "skrót cmd+t\n= Otworzyłam nową kartę.")

ek = karty("Poczta", "Mapa")
ek.skutki["cmd+w"] = lambda: ek.dodaj(el("Zapisać zmiany?", "AXStaticText", y=400, warstwa=2), el("Nie zapisuj", y=430, warstwa=2))
patrzy_model("zamiast zamknąć, program o coś pyta", ek, "skrót cmd+w\n= Zamknęłam.", co="zamknij kartę")

ek = karty("Poczta", "Mapa")
ek.skutki["cmd+s"] = lambda: ek.dodaj(el("Błąd zapisu", "AXStaticText", y=400))
patrzy_model("pojawił się napis o błędzie", ek, "skrót cmd+s\n= Zapisałam.")

ek = Ekran(el("Zapisz"), el("Wyślij", y=200))
ek.skutki["Wyślij"] = lambda: ek.usun("Zapisz")
patrzy_model("wysłanie zawsze ogląda model", ek, "klik „Wyślij”\n= Wysłałam.")

ek = karty("Poczta")
ek.skutki["Return"] = ek.skutki["return"] = lambda: ek.dodaj(el("Wysłano", "AXStaticText", y=400))
patrzy_model("Enter mógł coś wysłać", ek, "skrót return\n= Gotowe, poszło.")

ek = karty("Poczta")
ek.skutki["cmd+z"] = lambda: ek.dodaj(el("Akapit", "AXStaticText", y=400))
patrzy_model("cofnięcie: nie wiadomo, co się cofnęło", ek, "skrót cmd+z\n= Cofnęłam ostatnią zmianę.")

ek = karty("Poczta", "Mapa", "Sklep")
ek.skutki["cmd+w"] = lambda: ek.usun("Sklep")
patrzy_model("skrót powtórzony: widać, że zadziałał, ale nie ile razy", ek, "skrót cmd+w x3\n= Zamknęłam trzy karty.", co="zamknij trzy karty")

ek = Ekran(el("Start"), el("Stoi", "AXStaticText", y=300), aplikacja="Safari")
ek.skutki["Start"] = lambda: ek.usun("Stoi")
patrzy_model("klik współrzędnymi: nie wiadomo, w co trafił", ek, "klik 140 112\n= Włączyłam.")

ek = Ekran(*(el(n, "AXRow", y=100 + 30 * i, w_wierszu=(0, i)) for i, n in enumerate(("Ania", "Bartek", "Celina"))), el("Rozmowa z Celiną", "AXHeading", x=500, y=100))
ek.skutki["Ania"] = lambda: ek.dodaj(el("zaznaczone", "AXStaticText", y=100, w_wierszu=(0, 0)))
patrzy_model("zmieniło się tylko podświetlenie na liście", ek, "klik „Ania”\n= Otworzyłam rozmowę z Anią.")

ek = Ekran(el("Oferta", "AXLink"), el("Strona główna", "AXHeading", y=300), aplikacja="Safari")
ek.strona = "sklep.example"
ek.skutki["Oferta"] = lambda: (ek.usun("Strona główna"), ek.dodaj(el("Zaloguj się", "AXHeading", y=300)), setattr(ek, "strona", "konto.example"))
patrzy_model("link na inną stronę: może tam stać logowanie", ek, "klik „Oferta”\n= Otworzyłam ofertę.")

ek = Ekran(el("Dalej"), el("Wstecz", y=200), el("Krok pierwszy", "AXStaticText", y=300))
ek.skutki["Wstecz"] = lambda: ek.usun("Krok pierwszy")
patrzy_model("wcześniejszy krok nie dał skutku", ek, "klik „Dalej”\nklik „Wstecz”\n= Zrobione.")

ek = karty("Poczta")
ek.skutki["cmd+t"] = lambda: ek.dodaj(el("Karta początkowa", "AXRadioButton", x=280, y=50))
wtedy = Ekran(el("Poczta", "AXRadioButton"), el("Pisze odpowiedź", "AXStaticText", y=300), aplikacja="Safari").przod()
patrzy_model("ekran zmieniał się sam, zanim Sowa coś zrobiła", ek, "skrót cmd+t\n= Otworzyłam.", wtedy=wtedy)

ek = karty("Poczta")
ek.skutki["cmd+t"] = lambda: ek.dodaj(el("Karta początkowa", "AXRadioButton", x=280, y=50))
patrzy_model("nie wiadomo, czy ekran stał spokojnie", ek, "skrót cmd+t\n= Otworzyłam.", wtedy=None)

# ---- zamykanie programu ----
ek = karty("Poczta", aplikacja="Notatki")
ek.skutki["cmd+q"] = lambda: (ek.elementy.clear(), ek.dodaj(el("Biurko", "AXStaticText")), setattr(ek, "aplikacja", "Finder"))
sprawdz(polecenie(ek, "skrót cmd+q\n= Zamknęłam Notatki.", co="zamknij Notatki")[1], 1, "program zniknął z przodu")
ek = karty("Poczta", aplikacja="Notatki")
ek.skutki["cmd+q"] = lambda: ek.dodaj(el("Zapisywanie", "AXStaticText", y=300))
patrzy_model("po cmd+q ten sam program dalej stoi z przodu", ek, "skrót cmd+q\n= Zamknęłam Notatki.", co="zamknij Notatki")

# ---- „sprawdź”, które niczego nie dowiodło, ma pierwszeństwo ----
ek = Ekran(el("Close"), el("Czat", "AXStaticText", y=300))
ek.skutki["Close"] = lambda: ek.usun("Close")
patrzy_model("„sprawdź” nic nie dowiodło, więc sam skutek nie wystarcza", ek, "klik „Close”\nsprawdź „Czat”\n= Zamknęłam.", co="zamknij to")

print("\nBŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
import os  # noqa: E402
os._exit(bool(BLEDY))
