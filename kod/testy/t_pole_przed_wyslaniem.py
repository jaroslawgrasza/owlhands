"""Co stoi w polu, zanim coś pójdzie w świat: stary tekst nie wychodzi razem z nowym, dymek pokazuje całość, a kilka linii to jeszcze nie Enter."""
import sys
import time

from przebieg import BLEDY, atrapa, el, s, silnik, sowa2, sprawdz, tekst, zadanie
from udawany_ekran import Ekran
import rece

PRZOD = [""]
sowa2.przod_mod.nazwa = lambda pid: PRZOD[0]
DYMKI = []
zapytaj = s.zapytaj
s.zapytaj = lambda pytanie, *a, **k: (DYMKI.append((pytanie.replace("\xa0", " "), (k.get("dymek") or "").replace("\xa0", " "))), zapytaj(pytanie, *a, **k))[1]


def odpowiada(*slowa, po=0.0):
    def powiedz(z):
        for co in slowa:
            if not atrapa.czekaj(lambda: z.pytanie is not None or z.gotowe.is_set(), 3) or z.pytanie is None:
                return
            time.sleep(po)
            z.pytanie.put((co, co == "tak"))
            atrapa.czekaj(lambda: z.pytanie is None, 3)
    return powiedz


def czat(stare="", aplikacja="Slack"):
    """Pole na dłuższy tekst: „wpisz” dopisuje w nim na końcu."""
    pole = el("Wiadomość", "AXTextArea", 400, 700, 600, 60, wartosc=stare)
    ek = Ekran(pole, el("Wyślij", "AXButton", 1010, 700, 60, 40), aplikacja=aplikacja)
    ek.wyslane = []

    def wyslij():
        ek.wyslane.append(pole.wartosc)
        pole.wartosc = ""
        ek.dodaj(el("Wysłano", "AXStaticText", 400, 300, 200))
    ek.skutki["Wyślij"] = ek.skutki["return"] = ek.skutki["Return"] = wyslij
    pisz = ek.pisz

    def z_enterem(t, *a, **k):
        if t.rstrip("\n"):
            pisz(t.rstrip("\n"), *a, **k)
        if t.endswith("\n"):
            wyslij()
    ek.pisz = z_enterem
    DYMKI.clear()
    return ek, pole


s.zgody.wyslac = True    # użytkownik wprost każe wysłać

# ---- stary tekst w polu ----
ek, pole = czat("Przejrzyj program i logi.")
zadanie("wyślij Ani, żeby przejrzała cały program", ek, "wpisz „Wiadomość” = Przejrzyj cały program, logi i zajmij się poprawkami.\nklik „Wyślij”\n= Wysłałam.", "= Zapytam.", "OK")
sprawdz(ek.wyslane, [], "nowa wiadomość nie wychodzi sklejona ze starą, która stała w polu")
sprawdz("Przejrzyj program i logi." in tekst(1) and "zajmij się poprawkami" in tekst(1), True, "a model dostaje całą treść pola, żeby ją poprawić", tekst(1))
ek, pole = czat("Cześć Aniu,")
zadanie("dopisz, że będę o ósmej, i wyślij", ek, "wpisz „Wiadomość” = będę o ósmej.\nklik „Wyślij”\n= Wysłałam.", "klik „Wyślij”\n= Wysłałam.", "OK", "OK")
sprawdz(len(ek.wyslane), 1, "gdy stary tekst ma zostać, drugie „Wyślij” go wysyła", (ek.wyslane, ek.dziennik))
ek, pole = czat("Przejrzyj program i logi.")
zadanie("wyślij Ani, żeby przejrzała cały program", ek, "wpisz „Wiadomość” = Przejrzyj cały program.\\n\n= Wysłałam.", "skrót Return\n= Wysłałam.", "OK", "OK")
sprawdz(("Przejrzyj program i logi." in tekst(1) and "Nie wysłałam" in tekst(1), len(ek.wyslane)), (True, 1), "Enter w tej samej linii też najpierw pokazuje modelowi całe pole, a dopiero drugi wysyła", (ek.wyslane, ek.dziennik, tekst(1)))
ek, pole = czat("Przejrzyj program i logi.")
zadanie("wyślij Ani, żeby przejrzała cały program", ek, "klik „Wiadomość”\nskrót cmd+a\npisz Przejrzyj cały program.\\n\n= Wysłałam.", "OK", "OK")
sprawdz(ek.wyslane, ["Przejrzyj cały program."], "a gdy stary tekst został zastąpiony, wychodzi od razu", (ek.dziennik, tekst(1)))
for jak, linie_modelu in (("Enter", "klik „Wiadomość”\npisz o dziewiątej\\n\n= Wysłałam."), ("przycisk", "klik „Wiadomość”\npisz o dziewiątej\nklik „Wyślij”\n= Wysłałam.")):
    ek, pole = czat("Będę o ósmej, a kod do bramy to 1234")
    ek.skutki["Wiadomość"] = lambda ek=ek: setattr(ek, "fragment", (2 * 5, 2 * 12))   # zaznaczone samo „o ósmej”
    zadanie("popraw godzinę i wyślij", ek, linie_modelu, "= Sprawdzam.", "OK")
    sprawdz((ek.wyslane, "Będę o dziewiątej, a kod do bramy to 1234" in tekst(1)), ([], True), f"gdy nowy tekst zastąpił tylko kawałek starego, model też najpierw widzi całe pole ({jak})", (ek.dziennik, tekst(1)))
ek, pole = czat("Stara notatka.")
zadanie("dopisz w notatkach mleko i chleb", ek, "wpisz „Wiadomość” = mleko\\n\n= Dopisałam.", "OK", "OK")
sprawdz((len(ek.wyslane), "Nie wysłałam" in tekst(1)), (1, False), "gdy nikt niczego nie wysyła, Enter na końcu to zwykła nowa linia", (ek.dziennik, tekst(1)))
ek, pole = czat()
zadanie("wyślij Ani, że będę o ósmej", ek, "wpisz „Wiadomość” = Będę\npisz  o ósmej.\nklik „Wyślij”\n= Wysłałam.", "OK", "OK")
sprawdz(ek.wyslane, ["Będę o ósmej."], "własny tekst pisany na raty wychodzi od razu", ek.dziennik)
ek, pole = czat("Stara notatka.")
zadanie("dopisz do wiadomości, że będę o ósmej", ek, "wpisz „Wiadomość” = Będę o ósmej.\n= Dopisałam.", "OK")
sprawdz((pole.wartosc.startswith("Stara notatka."), "Nie wysłałam" in tekst(1)), (True, False), "samo dopisywanie nikomu nie przeszkadza", pole.wartosc)

# ---- co widać w pytaniu ----
s.zgody.wyslac = False
ek, pole = czat()
zadanie("napisz do Ani, że jutro o siedemnastej, i zapytaj mnie, zanim wyślesz", ek, "wpisz „Wiadomość” = Jutro o 17 przy fontannie\nzmień „17” = 18\nklik „Wyślij”\n= Wysłałam.", "OK", "OK", w_trakcie=odpowiada("nie"))
sprawdz([d for _, d in DYMKI], ["Jutro o 18 przy fontannie"], "dymek przy „Wyślij” pokazuje treść po poprawce", DYMKI)
ek, pole = czat()
zadanie("napisz do Ani, że jutro o siedemnastej, i zapytaj mnie, zanim wyślesz", ek, "wpisz „Wiadomość” = Jutro o 17\npisz  przy fontannie\nklik „Wyślij”\n= Wysłałam.", "OK", "OK", w_trakcie=odpowiada("nie"))
sprawdz([d for _, d in DYMKI], ["Jutro o 17 przy fontannie"], "i całość, a nie ostatni dopisany kawałek", DYMKI)

# ---- kilka linii ----
ek, pole = czat()
zadanie("napisz odpowiedź w dwóch liniach, ale nie wysyłaj", ek, "wpisz „Wiadomość” = Cześć\\nWyślę raport jutro\n= Napisane.", "OK", "OK", w_trakcie=odpowiada("nie"))
sprawdz((DYMKI, pole.wartosc), ([], "Cześć\nWyślę raport jutro"), "Enter w środku tekstu jest wklejany i niczego nie wysyła, więc o nic nie pyta")
s.zgody.wyslac = True
ek, pole = czat()
zadanie("napisz odpowiedź w dwóch liniach i wyślij", ek, "wpisz „Wiadomość” = Cześć\\nWyślę raport jutro\nklik „Wyślij”\n= Wysłałam.", "OK", "OK", w_trakcie=odpowiada("nie"))
sprawdz((DYMKI, ek.wyslane), ([], ["Cześć\nWyślę raport jutro"]), "a „i wyślij” starcza na przycisk")
s.zgody.wyslac = False
ek, pole = czat()
zadanie("napisz cześć i wyślij jutro", ek, "wpisz „Wiadomość” = Cześć\\n\n= Napisane.", "OK", "OK", w_trakcie=odpowiada("nie"))
sprawdz(([p for p, _ in DYMKI], pole.wartosc), (["Wpisać „Cześć” i nacisnąć ↩?"], ""), "Enter na końcu dalej pyta", DYMKI)
PRZOD[0] = "Terminal"
ek, pole = czat(aplikacja="Terminal")
zadanie("usuń build tymi dwoma poleceniami", ek, "wpisz „Wiadomość” = cd projekt\\nrm -rf build\n= Wpisane.", "OK", "OK", w_trakcie=odpowiada("nie"))
sprawdz((len(DYMKI), pole.wartosc), (1, ""), "w terminalu wklejona linia wykonałaby się sama, więc tam pyta", DYMKI)
for program, nazwa in (("Code", "Terminal 1, zsh"), ("Google Chrome", "Console prompt")):
    PRZOD[0] = program
    pole = el(nazwa, "AXTextArea", 400, 700, 600, 60, wartosc="")
    DYMKI.clear()
    zadanie("usuń build tymi dwoma poleceniami", Ekran(pole, aplikacja=program), f"wpisz „{nazwa}” = cd projekt\\nrm -rf build\n= Wpisane.", "OK", "OK", w_trakcie=odpowiada("nie"))
    sprawdz((len(DYMKI), pole.wartosc), (1, ""), f"„{nazwa}” w {program} to też terminal", DYMKI)
DYMKI.clear()
ek = Ekran(el("Widok", "AXGroup", 400, 700, 600, 60), aplikacja="Blender")
zadanie("usuń build tymi dwoma poleceniami", ek, "pisz cd projekt\\nrm -rf build\n= Wpisane.", "OK", "OK", w_trakcie=odpowiada("nie"))
sprawdz((len(DYMKI), [d for d in ek.dziennik if d[0] in ("pisz", "wklej")]), (1, []), "a gdy program nie mówi, gdzie stoi kursor, nie zakłada, że to zwykłe pole", (DYMKI, ek.dziennik))
PRZOD[0] = ""

# ---- przycisk w wierszu, w którym po najechaniu kursorem przybywa przycisków ----
def lista_plikow():
    a, b = (0, 1), (0, 2)
    ek = Ekran(el("Faktura 12", "AXStaticText", 100, 100, 200, 24, w_wierszu=a, sciezka=(0, 1, 0)), el("Usuń", "AXButton", 500, 100, 60, 24, w_wierszu=a, sciezka=(0, 1, 1)),
               el("Umowa", "AXStaticText", 100, 140, 200, 24, w_wierszu=b, sciezka=(0, 2, 0)), el("Usuń", "AXButton", 500, 140, 60, 24, w_wierszu=b, sciezka=(0, 2, 1)))
    DYMKI.clear()
    return ek, a


def ma(nazwa): return next((e for e in ek.elementy if e.nazwa == nazwa), None)


przesun = rece.przesun
ek, wiersz = lista_plikow()
rece.przesun = lambda x, y: ma("Archiwizuj") or ek.dodaj(el("Archiwizuj", "AXButton", 400, 100, 60, 24, w_wierszu=wiersz))
ek.skutki["Usuń"] = lambda: ek.usun("Faktura 12")
zadanie("usuń fakturę 12", ek, "klik „Usuń” przy „Faktura 12”\n= Usunęłam.", "OK", "OK", w_trakcie=odpowiada("tak", po=.7))
sprawdz((len(DYMKI), ma("Faktura 12")), (1, None), "„tak” działa, choć po najechaniu w wierszu przybyło przycisków", (DYMKI, tekst(1)))
ek, wiersz = lista_plikow()
rece.przesun = lambda x, y: setattr(ma("Faktura 12"), "nazwa", "Faktura 13") if ma("Faktura 12") else None
zadanie("usuń fakturę 12", ek, "klik „Usuń” przy „Faktura 12”\n= Usunęłam.", "= Nie wyszło.", "OK", w_trakcie=odpowiada("tak", po=.7))
sprawdz([d for d in ek.dziennik if d[0] == "klik"], [], "ale gdy w wierszu stanęło coś innego, zgoda przepada", ek.dziennik)
rece.przesun = przesun

# ---- o czym jest „Usuń” ----
wiersz = (0, 1)
ek = Ekran(el("Setapp", "AXStaticText", 100, 100, 200, 24, w_wierszu=wiersz, sciezka=(0, 1, 0)), el("Remove", "AXButton", 500, 100, 60, 24, w_wierszu=wiersz, sciezka=(0, 1, 1)), aplikacja="System Settings")
DYMKI.clear()
zadanie("wyrzuć to z autostartu", ek, "klik „Remove”\n= Usunęłam.", "OK", "OK", w_trakcie=odpowiada("nie"))
sprawdz([p for p, _ in DYMKI], ["Kliknąć „Remove” przy „Setapp”?"], "pytanie mówi, co zniknie, choć model tego nie dopisał")
ek = Ekran(el("Wersja 3.2", "AXStaticText", 100, 100, 200, 24), el("Usuń konto", "AXButton", 500, 100, 60, 24))
DYMKI.clear()
zadanie("posprzątaj w ustawieniach", ek, "klik „Usuń konto”\n= Usunęłam.", "OK", "OK", w_trakcie=odpowiada("nie"))
sprawdz([p for p, _ in DYMKI], ["Kliknąć „Usuń konto”?"], "a przy jedynym takim przycisku nie zgaduje, co stoi obok")

# ---- ostrzeżenie o cudzym tekście a zerwane połączenie ----
s.zgody.wyslac, sowa2.WZNOWIENIE_S = True, .1
ek, pole = czat("Kod do bramy to 1234")
zadanie("napisz Ani, że będę o ósmej i wyślij", ek, "klik „Wiadomość”\npisz Będę o ósmej\nklik „Wyślij”\n", "AWARIA", "klik „Wyślij”\n= Wysłałam.", "= Sprawdzam.", "OK")
sprawdz((ek.wyslane, tekst(1).count("1234") > 0, "Kod do bramy to 1234" in tekst(3)), ([], True, True), "po awarii nowa rozmowa nie zna ostrzeżenia, więc cudzy tekst wstrzymuje wysłanie jeszcze raz", (ek.dziennik, tekst(3)))
ek, pole = czat("Kod do bramy to 1234")
zadanie("napisz Ani, że będę o ósmej i wyślij", ek, "klik „Wiadomość”\npisz Będę o ósmej\nklik „Wyślij”\n", "zmień „Kod do bramy to 1234 Będę o ósmej” na „Będę o ósmej”\n", "AWARIA", "klik „Wyślij”\n= Wysłałam.", "OK")
sprawdz(ek.wyslane, ["Będę o ósmej"], "a pole, z którego cudzy tekst już zniknął, wysyła od razu", (ek.dziennik, tekst(3), tekst(4)))

print("BŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
import os  # noqa: E402
os._exit(1 if BLEDY else 0)
