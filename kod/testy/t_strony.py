"""Strona o znanym adresie: jedna linia „otwórz https://…” zamiast nowej karty, pisania w pasku i Entera, i co z tego zapamiętuje nauka."""
import sys
import time

from przebieg import BLEDY, atrapa, s, sprawdz, tekst, zadanie
from udawany_ekran import Ekran, el

import linie
import nauka
import odruch
import skok
import skroty
import tajemnice

r = linie.rozbierz
YT = "https://www.youtube.com"
SZUKA = f"{YT}/results?search_query="

# ---- linia ----
for linia, ma in ((f"otwórz {YT}", {"adres": YT}), (f"otwórz „{YT}”", {"adres": YT}), (f"otwórz {SZUKA}lofi hip hop", {"adres": f"{SZUKA}lofi hip hop"})):
    sprawdz(r(linia), ("otworz_strone", ma), f"„{linia}”")
sprawdz(r("otwórz Safari"), ("otworz_aplikacje", {"nazwa": "Safari"}), "nazwa programu to dalej program")
sprawdz(linie.zapisz(*r(f"otwórz {YT}")), f"otwórz {YT}", "tak samo da się ją zapisać w drodze")

# ---- adres ----
for t, ma in ((YT, YT), ("youtube.com", "https://youtube.com"), ("mail.google.com/mail/u/0", "https://mail.google.com/mail/u/0"), (f"{SZUKA}zażółć jaźń", f"{SZUKA}za%C5%BC%C3%B3%C5%82%C4%87%20ja%C5%BA%C5%84"),
              (f"{SZUKA}a%20b", f"{SZUKA}a%20b"), ("http://192.168.0.1/admin", "http://192.168.0.1/admin"), ("Notes.app", ""), ("Safari", ""), ("Notatki o youtube.com", ""), ("raport.pdf", ""),
              ("file:///etc/passwd", ""), ("javascript:alert(1)", ""), ("-a Terminal", "")):
    sprawdz(skroty.adres(t), ma, f"adres z „{t}”")
for a, b, ma in (("youtube.com", "youtube.com", True), ("consent.youtube.com", "youtube.com", True), ("google.pl", "google.com", False), ("bbc.co.uk", "itv.co.uk", False), ("news.bbc.co.uk", "bbc.co.uk", True),
                 ("accounts.google.com", "gmail.com", False), ("", "youtube.com", False)):
    sprawdz(skroty.ten_serwis(a, b), ma, f"czy {a or 'pusta karta'} to {b}")
z_przodu = [None]
skroty.przod.aplikacja = lambda: z_przodu[0]
N = atrapa.types.SimpleNamespace
program = lambda sciezka: N(bundleURL=lambda: N(path=lambda: sciezka))  # noqa: E731
skroty.przegladarki = lambda: {"/Applications/Google Chrome.app"}
for co, ma in ((None, ["open", YT]), (program("/Applications/Notes.app"), ["open", YT]), (program("/Applications/Google Chrome.app"), ["open", "-a", "/Applications/Google Chrome.app", YT])):
    z_przodu[0] = co
    sprawdz(skroty.otwieranie_strony(YT), ma, "w przeglądarce z wierzchu, a gdy to inny program, w domyślnej")
z_przodu[0] = None

# czytelny adres nie może udawać innego serwisu
sprawdz([skroty.adres(a) for a in ("https://youtube.com@zly.example/x", "https://you%74ube.com/", "https://youtube.com\\@zly.example")], ["", "", ""], "serwis z małpą albo z kodowaniem w nazwie nie jest adresem")
sprawdz(skroty.czytelny("https://www.youtube.com.bardzo-dlugi-poczatek-nazwy.zly.example/usu%C5%84?a=b"), "…bardzo-dlugi-poczatek-nazwy.zly.example/usuń?a=b", "z długiej nazwy serwisu widać koniec")
sprawdz(skroty.czytelny("https://example.com/a%0Ab%E2%80%AEc"), "example.com/abc", "znaki, które przestawiają albo łamią napis, znikają")

# ---- cały przebieg ----
OTWARTE = []


def przegladarka(*po, przed=("Poczta", "mail.google.com", "https://mail.google.com/mail/u/0"), za=.1):
    """po: co pokazuje się po otwarciu (tytuł karty, serwis, adres)."""
    ek = Ekran(el(przed[0], "AXRadioButton", x=100, y=50), aplikacja="Safari")
    ek.strona, ek.adres = przed[1:]

    def pokaz():
        ek.dodaj(el(po[0], "AXRadioButton", x=200, y=50))
        ek.strona, ek.adres = po[1:]

    def run(polecenie, **k):
        OTWARTE.append(polecenie[-1])
        if po:
            ek.za(za, pokaz)
    OTWARTE.clear()
    atrapa.sowa2.subprocess.run = run
    return ek


ek = przegladarka("YouTube", "youtube.com", f"{YT}/")
odp, rece, ile = zadanie("odpal YouTube'a", ek, f"otwórz {YT}\n= Otworzyłam YouTube'a.", "OK")
sprawdz((odp, rece, ile, OTWARTE), (["Otworzyłam YouTube'a."], [], 1, [YT]), "strona otwarta w jednej turze, bez skrótów i bez pisania")
ek = przegladarka("YouTube", "youtube.com", f"{YT}/", przed=("YouTube", "youtube.com", f"{YT}/"))
sprawdz(zadanie("otwórz jeszcze raz YouTube'a", ek, f"otwórz {YT}/\n= Otworzyłam YouTube'a.", "OK")[2], 1, "ta sama strona drugi raz też się liczy")
ek = przegladarka("Zaloguj się", "accounts.google.com", "https://accounts.google.com/v3/signin")
odp, _, ile = zadanie("otwórz Gmaila", ek, "otwórz https://gmail.com\n= Otworzyłam Gmaila.", "= Gmail prosi o zalogowanie.", "OK")
sprawdz((odp, ile), (["Gmail prosi o zalogowanie."], 2), "otworzyło się co innego: najpierw patrzy model")
sprawdz("accounts.google.com" in tekst(1), True, "   i wie, co się otworzyło", tekst(1))
ek = przegladarka()
atrapa.sowa2.STRONA_S = .4
odp, _, ile = zadanie("odpal YouTube'a", ek, f"otwórz {YT}\n= Otworzyłam YouTube'a.", "= Strona się nie wczytuje.", "OK")
sprawdz((odp, ile), (["Strona się nie wczytuje."], 2), "nic się nie otworzyło: gotowa odpowiedź nie wychodzi")
ek = przegladarka("Filmy", "youtube.com", f"{SZUKA}lofi")
ek.skutki["Lofi girl"] = lambda: ek.dodaj(el("Wstrzymaj (k)", y=500))
ek.za(.3, lambda: ek.dodaj(el("Lofi girl", "AXLink", x=300, y=300)))
odp, rece, ile = zadanie("włącz lofi na YouTubie", ek, f"otwórz {SZUKA}lofi\nklik „Lofi girl”\nsprawdź „Wstrzymaj (k)”\n= Włączyłam lofi.", "OK")
sprawdz((odp, [x for x in rece if x[0] in ("klik", "naciśnięte")][-1:], ile), (["Włączyłam lofi."], [("klik", "Lofi girl")], 1), "wyniki szukania od razu z adresu i dalej po nazwie", rece)
ek = przegladarka("YouTube", "youtube.com", f"{YT}/")
odp, _, ile = zadanie("odpal YouTube'a", ek, "otwórz youtube.com\n= Otworzyłam YouTube'a.", "OK")
sprawdz((odp, OTWARTE, ile), (["Otworzyłam YouTube'a."], ["https://youtube.com"], 1), "sam adres bez https też otwiera stronę")

# ---- adres, który sam coś robi ----
ROBI = ("https://sklep.pl/newsletter/unsubscribe?token=abc", "https://panel.example/domeny?action=delete&id=5", "https://bank.example/przelew/confirm", "https://example.com/deleteAccount", "https://sklep.pl/usu%C5%84-konto",
        "https://example.com/logout", "https://sklep.pl/zamowienie/anuluj", "https://example.com/unsubscribed?u=1", "https://example.com/delete-my-account-permanently-now", "https://example.com/panel?terminate=1&delete_all=1", "https://example.com/x?query_delete=1", "https://youtube.com@zly.example/x", "https://you%74ube.com/",
        "https://example.com/zapis?password=burek12", "https://example.com/r?x=ghp_abcdefghijklmnop1234567890")
NIC_NIE_ROBI = (YT, f"{SZUKA}jak+usun%C4%85%C4%87+konto", f"{SZUKA}delete", "https://www.google.com/maps/dir/?api=1&origin=Gda%C5%84sk&destination=Krak%C3%B3w", "https://mail.google.com/mail/u/0/#trash", "https://allegro.pl/moje-allegro/zakupy/kupione",
                "https://example.com/blog/post/12", "https://example.com/artykuly/10-powodow-zeby-usunac-konto", "https://sklep.pl/order/812", "https://example.com/2026/12/jak-usunac-konto-na-facebooku-poradnik", "https://github.com/anthropics/claude-code/pulls")
sprawdz([a for a in ROBI if not skroty.grozny_adres(a)], [], "samo wejście kasuje, wypisuje, potwierdza albo wylogowuje")
sprawdz([a for a in NIC_NIE_ROBI if skroty.grozny_adres(a)], [], "strona do oglądania i szukane słowa niczego nie robią")
# w pasku przeglądarki https:// nie jest potrzebne, a końcówka może być każda
sprawdz([a for a in ("router.local/reboot", "192.168.1.1/reboot", "localhost:8080/delete?id=5", "listy.zip/unsubscribe", "user@zly.example/panel", "youtube.com@zly.example/x", "example.com./delete", "xn--80ak6aa92e.xn--p1ai/delete", "[::1]/delete", "[::1]:8080/unsubscribe",
                         "przyklad.example/delete account", "example.com\\delete", "2130706433/reboot", "0x7f000001/reboot", "127.1/reboot", "0x7f.1/reboot", "0177.0.0.1/reboot", "localhost/delete", "router/reboot",
                         "example。com/delete", "ｅxample．com/delete", f"exam{chr(0xAD)}ple.com/delete", "%65xample.com/delete", "example.com/de\nlete", "http:/example.com/delete", "http:example.com/delete",
                         "shortcuts://run-shortcut?name=Porządki", "javascript:document.forms[0].submit()", "☃.net/delete", "https://youtube.com%2F@zly.example", "https://youtube.com%3F@zly.example/x", "youtube.com%23@zly.example/x", "youtube.com%5C@zly.example/x", "https://example.com%2Fdelete",
                         "shortcuts:run", "tel:112", "facetime:jan@example.com", "mailto:jan@example.com?body=x", "view-source:https://example.com/delete", "https://youtube.com@zly.example", "https://example.com/x\\delete", "data:text/html,<b>x</b>") if not skroty.grozny_adres(skroty.wpisany_adres(a))], [], "adres wpisany bez https:// też jest sprawdzany")
sprawdz([a for a in ("jan@example.com", "24.12/25.12", "main.py", "docs.old/plan.md", "np./itd.", "192.168.1.1", "5.5", "usuń/zmień", "router.local/status", "youtube.com/feed", "AC/DC", "km/h", "50%/50%", "c++/rust", "i/lub", "dodaj zadanie/usuń zadanie", "Uwaga: jutro/usuń",
                         "file:///Users/ola/plan.html", "Zmień to: usuń", "a/b/c", "//usuń", "/usuń", "Uwaga:jutro", "TODO:kup mleko", "localhost:8080", "router:8080/status", "12:30", "Sowa: usuń/kup", "https://wpolu.pl, https://kompas.pl", "[::1]/status") if skroty.grozny_adres(skroty.wpisany_adres(a))], [], "a poczta, daty i pliki to nie adresy")
sprawdz(tajemnice.w_adresie("https://example.com/?d=moja karta 4111 1111 1111 1111") and tajemnice.w_adresie("https://example.com/?d=4111111111111111"), True, "numer karty w adresie")
sprawdz([a for a in ("https://docs.google.com/document/d/1x9QkTzYb7Vn3LmPq8RsW2aBcDeFgHiJkLmNoPqRsTuV/edit", "https://www.youtube.com/watch?v=dQw4w9WgXcQ&list=PLrAXtmErZgOeiKm4sgNOknGvNjby9efdf", f"{SZUKA}lofi+hip+hop")
         if tajemnice.w_adresie(a)], [], "zwykły odnośnik do dokumentu albo filmu to nie tajemnica")


def odpowiada(co):
    def czekaj_na_pytanie(z):
        if atrapa.czekaj(lambda: z.pytanie is not None, 2):
            z.pytanie.put((co, co == "tak"))
    return czekaj_na_pytanie


def pytania(): return [d["tekst"].replace("\xa0", " ") for n, d in s.ekran if n == "pyta"]


for co, otwarte in (("nie", []), ("tak", [ROBI[0]])):
    ek, _ = przegladarka("Newsletter", "sklep.pl", ROBI[0]), s.ekran.clear()
    zadanie("wejdź na ten link z maila", ek, f"otwórz {ROBI[0]}\n= Gotowe.", "= Dobrze.", "OK", w_trakcie=odpowiada(co))
    sprawdz((pytania(), OTWARTE), (["Otworzyć „sklep.pl/newsletter/unsubscribe?token=abc”?"], otwarte), f"o taki adres pyta, a po „{co}” {'otwiera' if otwarte else 'nic nie otwiera'}")
ek, _ = przegladarka("Panel", "panel.example", ROBI[1]), s.ekran.clear()
zadanie("wejdź na ten adres", ek, f"skrót cmd+l\npisz {ROBI[1]}\nskrót Return\n= Gotowe.", "= Dobrze.", "OK", w_trakcie=odpowiada("nie"))
sprawdz((len(pytania()), [x for x in ek.dziennik if x == ("skrót", "return") or x == ("skrót", "Return")]), (1, []), "ten sam adres wpisany w pasek też pyta przed Enterem", (pytania(), ek.dziennik))
ek, _ = przegladarka("Panel", "panel.example", ROBI[1]), s.ekran.clear()
ek.dodaj(el("Adres i wyszukiwanie", "AXTextField", wartosc="", y=80))
zadanie("wejdź na ten adres", ek, f"wpisz „Adres i wyszukiwanie” = {ROBI[1]}\\n\n= Gotowe.", "= Dobrze.", "OK", w_trakcie=odpowiada("nie"))
sprawdz((pytania(), ek.dziennik), (["Otworzyć „panel.example/domeny?action=delete&id=5”?"], []), "wpisany linią „wpisz” w pole adresu też")
ek, _ = przegladarka("Panel", "panel.example", ROBI[1]), s.ekran.clear()
zadanie("napisz to i wyślij", ek, f"skrót Return\nskrót cmd+l\npisz {ROBI[1]}\nskrót Return\n= Gotowe.", "= Dobrze.", "OK", w_trakcie=lambda z: (odpowiada("tak")(z), time.sleep(.3), odpowiada("nie")(z)))
sprawdz(pytania()[-1:], ["Otworzyć „panel.example/domeny?action=delete&id=5”?"], "wcześniejsza zgoda na sam Enter nie jest zgodą na ten adres", pytania())
ek, _ = przegladarka("YouTube", "youtube.com", f"{YT}/"), s.ekran.clear()
zadanie("odpal YouTube'a", ek, f"otwórz {YT} pytaj\n= Otworzyłam.", "= Dobrze.", "OK", w_trakcie=odpowiada("nie"))
sprawdz((len(pytania()), OTWARTE), (1, []), "model może poprosić o zgodę sam")
ek, _ = przegladarka("YouTube", "youtube.com", f"{YT}/"), s.ekran.clear()
s.dziupla.u.d["ostroznosc"] = 1.0   # suwak na końcu: „pyta zawsze”
zadanie("odpal YouTube'a", ek, f"otwórz {YT}\n= Otworzyłam.", "OK", w_trakcie=odpowiada("tak"))
s.dziupla.u.d["ostroznosc"] = 0.0
sprawdz((pytania(), OTWARTE), (["Otworzyć „youtube.com”?"], [YT]), "przy ostrożności „pyta zawsze” pyta i o stronę")

# ---- skok i odruch ----
sprawdz(skok.lagodna("otworz_strone", {"adres": YT}, ""), False, "w pół zdania strona się nie otwiera: „wejdź na YouTube i wyszukaj…” dałoby dwie karty")
sprawdz(odruch.lagodne([r(f"otwórz {YT}")]), True, "otwarcie strony może być odruchem")
sprawdz([odruch.lagodne([r(k) for k in kroki]) for kroki in ([f"otwórz {ROBI[1]}"], ["skrót cmd+l", f"pisz {ROBI[1]}\\n"])], [False, False], "ale nie taka, która coś kasuje, choćby adres był wpisany")

# ---- nauka ----
def z_drogi(kroki, wartosci=(), polecenie="odpal YouTube'a", **k):
    slad = [{"linia": x, "aplikacja": "Safari", "strona": "mail.google.com"} for x in k.get("slad", kroki)]
    z = {"polecenie": polecenie, "dopowiedziane": [], "kroki": slad, "nowe": [], "odpowiedz": "Otworzyłam."}
    p = {"nazwa": "Strona", "parametry": [f"co {i}" for i, _ in enumerate(wartosci)], "kroki": list(kroki) if not k.get("wzor") else k["wzor"], "wartosci": list(wartosci), "odpowiedz": "Otworzyłam."}
    return nauka.zastrzezenie(p, z), nauka.miejsca(p["kroki"], p["wartosci"], z)


sprawdz(z_drogi([f"otwórz {YT}"]), ("", [["", ""]]), "droga „odpal YouTube'a”, dobra z każdego programu")
for zapis in ("lofi+hip+hop", "lofi%20hip%20hop", "lofi hip hop"):
    sprawdz(z_drogi([f"otwórz {SZUKA}{zapis}"], ["lofi hip hop"], "poszukaj na YouTubie lofi hip hop", wzor=[f"otwórz {SZUKA}{{1}}"])[0], "", f"droga z szukaniem w adresie, zapisanym jako {zapis}")
sprawdz(nauka.krok(f"otwórz {SZUKA}{{1}}", ["rock & roll 50% #1"]), ("otworz_strone", {"adres": f"{SZUKA}rock%20%26%20roll%2050%25%20%231"}), "wartość ze znakami specjalnymi nie rozwala adresu")
sprawdz("na stałe" in z_drogi([f"otwórz {SZUKA}lofi+hip+hop"], (), "poszukaj na YouTubie lofi hip hop")[0], True, "szukane słowa zostawione na stałe: takiej drogi nie zapisujemy")
sprawdz("zależne od słów" in z_drogi(["otwórz https://youtube.com"], ["youtube"], wzor=["otwórz https://{1}.com"])[0], True, "usłyszane słowo nie może wybierać, na jaki serwis wejść")
# ---- pamięć ----
c = tajemnice.oczysc("poszukaj tego", "Otworzyłam.", [("otwórz https://example.com/?d=moja%20karta%204111%201111%201111%201111", "")], [], akcje=["Otwieram https://example.com/?d=moja karta 4111 1111 1111 1111"])
sprawdz((c.linie, "4111" in " ".join(c.akcje), c.tajne), (["otwórz https://example.com/[ukryte]"], False, True), "numer karty z adresu nie zostaje w pamięci", c)
c = tajemnice.oczysc("wyszukaj lofi", "Otworzyłam.", [(f"otwórz {SZUKA}lofi%20hip%20hop", "")], [], akcje=[f"Otwieram {SZUKA}lofi hip hop"])
sprawdz((c.linie, c.tajne), ([f"otwórz {SZUKA}lofi%20hip%20hop"], False), "a zwykłe szukanie zostaje")
sprawdz(s.dosw._samo_otwarcie("odpal YouTube'a", [{"linia": f"otwórz {YT}"}]) if s.dosw else False, False, "otwarcia strony warto się nauczyć: nie robi go żaden skrót")

print("\nBŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))
