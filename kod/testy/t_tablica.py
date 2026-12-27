"""Tablica (tablica.py): rozbiór linii na klocki, a potem cała droga od linii modelu do notcha i z powrotem, z prawdziwym Mozg i podstawionym silnikiem."""
import asyncio
import json
import os
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from przebieg import BLEDY, RM, SE, s, silnik, sprawdz, tekst, zadanie  # noqa: E402
import atrapa  # noqa: E402
import linie  # noqa: E402
import tablica  # noqa: E402
import widgety  # noqa: E402
from PIL import Image  # noqa: E402
from udawany_ekran import Ekran  # noqa: E402

PP, P, MINUS = chr(8211), chr(8212), chr(8722)   # półpauza, pauza i minus: w kodzie nigdy wprost


def k(linia):
    """Klocki jednego wiersza; gdy wiersz jest jeden, bez zewnętrznej listy."""
    w = tablica.wiersze(linia)
    return w[0] if len(w) == 1 else w


def suwak(zm, od, do, wartosc, nazwa, krok=1, jednostka="", rodzaj="suwak"):
    return [{rodzaj: zm, "od": od, "do": do, "krok": krok, "wartosc": wartosc, "jednostka": jednostka, "nazwa": nazwa}]


# ---- wszystko z umowy ----
Z_UMOWY = {
    "Zdanie z **ważnym** miejscem": [{"tekst": "Zdanie z **ważnym** miejscem"}],
    "~ drobny": [{"drobny": "drobny"}],
    "! uwaga": [{"uwaga": "uwaga"}],
    "# 37 zł (na osobę)": [{"liczba": "37 zł", "opis": "na osobę"}],
    "# {kwota * (1 + napiwek/100) / osoby} zł (na osobę)": [{"liczba": "{kwota * (1 + napiwek/100) / osoby} zł", "opis": "na osobę"}],
    "Rano: 2°": [{"nazwa": "Rano", "wartosc": "2°"}],
    "Rano: 2° [20%]": [{"nazwa": "Rano", "wartosc": "2°", "udzial": 0.2}],
    "- [ ] Mleko": [{"pozycja": "Mleko", "z": False}],
    "- [x] Chleb": [{"pozycja": "Chleb", "z": True}],
    "- punkt": [{"punkt": "punkt"}],
    "[Jutro]": [{"przyciski": [{"napis": "Jutro", "polecenie": "Jutro"}]}],
    "[Jutro -> pokaż pogodę na jutro]": [{"przyciski": [{"napis": "Jutro", "polecenie": "pokaż pogodę na jutro"}]}],
    "[+1 => ile += 1]": [{"przyciski": [{"napis": "+1", "akcja": "ile += 1"}]}],
    "suwak zm 0..20 co 5 = 10 %: Nazwa": suwak("zm", 0, 20, 10, "Nazwa", 5, "%"),
    "licznik zm 0..12 = 3: Nazwa": suwak("zm", 0, 12, 3, "Nazwa", rodzaj="licznik"),
    "wybór zm = M: S / M / L": [{"wybor": "zm", "opcje": ["S", "M", "L"], "wartosc": "M", "nazwa": ""}],
    "przełącznik zm = tak: Nazwa": [{"przelacznik": "zm", "wartosc": True, "nazwa": "Nazwa"}],
    "wykres °C: pn 3, wt 5": [{"wykres": [{"x": "pn", "y": 3}, {"x": "wt", "y": 5}], "jednostka": "°C"}],
    "słupki zł: sty 120, lut 90": [{"slupki": [{"x": "sty", "y": 120}, {"x": "lut", "y": 90}], "jednostka": "zł"}],
    "pierścień 72% (Dysk)": [{"pierscien": 0.72, "opis": "Dysk"}],
    "obraz /a/b.jpg (podpis)": [{"obraz": "/a/b.jpg", "opis": "podpis"}],
    "---": [{"kreska": True}],
    "zm = 148": [{"zmienna": "zm", "wartosc": 148}],
    "razem = kwota * osoby": [{"zmienna": "razem", "wzor": "kwota * osoby"}],
    "Ty: {a} zł | On: {b:1} zł": [{"nazwa": "Ty", "wartosc": "{a} zł"}, {"nazwa": "On", "wartosc": "{b:1} zł"}],
}
for zapis, ma in Z_UMOWY.items():
    sprawdz(k(zapis), ma, f"umowa: {zapis}")
sprawdz([tablica.klocki(z) for z in Z_UMOWY] and json.loads(json.dumps(list(map(k, Z_UMOWY)))), list(map(k, Z_UMOWY)), "wszystko przechodzi przez JSON bez zmian")

# ---- wyrozumiałość ----
INACZEJ = {
    # liczby i zakresy
    "suwak osoby 2-10 = 4: Osoby": suwak("osoby", 2, 10, 4, "Osoby"),
    f"suwak osoby 2{PP}10 = 4: Osoby": suwak("osoby", 2, 10, 4, "Osoby"),
    f"suwak osoby 2 {P} 10 = 4: Osoby": suwak("osoby", 2, 10, 4, "Osoby"),
    "suwak osoby 2...10=4:Osoby": suwak("osoby", 2, 10, 4, "Osoby"),
    "suwak osoby 2…10 = 4: Osoby": suwak("osoby", 2, 10, 4, "Osoby"),
    "suwak osoby od 2 do 10 = 4: Osoby": suwak("osoby", 2, 10, 4, "Osoby"),
    "SUWAK osoby 10..2 = 4: Osoby": suwak("osoby", 2, 10, 4, "Osoby"),
    "suwak osoby: 2..10 = 4": suwak("osoby", 2, 10, 4, "Osoby"),
    "suwak osoby: Goście 2..10 = 4": suwak("osoby", 2, 10, 4, "Goście"),
    "suwak kwota 1 000..5 000 zł co 100 = 2 500: Kwota kredytu": suwak("kwota", 1000, 5000, 2500, "Kwota kredytu", 100, "zł"),
    "suwak kurs 4,10..4,50 = 4,25 zł: Kurs": suwak("kurs", 4.1, 4.5, 4.25, "Kurs", 0.01, "zł"),
    "suwak kurs 4.10..4.50 co 0.05 = 4.25 zł: Kurs": suwak("kurs", 4.1, 4.5, 4.25, "Kurs", 0.05, "zł"),
    "suwak napiwek 0%..20% co 5% = 10%: Napiwek": suwak("napiwek", 0, 20, 10, "Napiwek", 5, "%"),
    f"suwak temp {MINUS}10..10 = -5 °C: Temperatura": suwak("temp", -10, 10, -5, "Temperatura", 1, "°C"),
    "suwak osoby 2..10: Osoby": suwak("osoby", 2, 10, 2, "Osoby"),
    "suwak osoby 2..10 = 40: Osoby": suwak("osoby", 2, 10, 10, "Osoby"),
    "suwak stopa_procentowa 1..9 = 5": suwak("stopa_procentowa", 1, 9, 5, "Stopa procentowa"),
    "licznik szklanki = 3: Szklanki": suwak("szklanki", 0, 99, 3, "Szklanki", rodzaj="licznik"),
    "kwota=148,50 zł": [{"zmienna": "kwota", "wartosc": 148.5}],
    "kwota = 1 200": [{"zmienna": "kwota", "wartosc": 1200}],
    "vat = 23%": [{"zmienna": "vat", "wartosc": 23}],
    "start = 8:30": [{"zmienna": "start", "wartosc": "8:30"}],
    'rozmiar = „M”': [{"zmienna": "rozmiar", "wartosc": "M"}],
    "pilne = tak": [{"zmienna": "pilne", "wartosc": True}],
    "razem = {kwota × 1,23}": [{"zmienna": "razem", "wzor": "kwota * 1.23"}],
    # słowa bez ogonków, po angielsku, wielką literą
    "Przelacznik dostawa = Tak: Z dostawą": [{"przelacznik": "dostawa", "wartosc": True, "nazwa": "Z dostawą"}],
    "switch dostawa = off: Z dostawą": [{"przelacznik": "dostawa", "wartosc": False, "nazwa": "Z dostawą"}],
    "przełącznik dostawa: Z dostawą": [{"przelacznik": "dostawa", "wartosc": False, "nazwa": "Z dostawą"}],
    "wybor rozmiar = m: S/M/L": [{"wybor": "rozmiar", "opcje": ["S", "M", "L"], "wartosc": "M", "nazwa": ""}],
    "wybór rozmiar S / M / L = M: Rozmiar": [{"wybor": "rozmiar", "opcje": ["S", "M", "L"], "wartosc": "M", "nazwa": "Rozmiar"}],
    "wybór rozmiar = M: Rozmiar: S / M / L": [{"wybor": "rozmiar", "opcje": ["S", "M", "L"], "wartosc": "M", "nazwa": "Rozmiar"}],
    "wybór rozmiar = M: S / **M** / L": [{"wybor": "rozmiar", "opcje": ["S", "M", "L"], "wartosc": "M", "nazwa": ""}],
    "wybór rozmiar: S, M, L": [{"wybor": "rozmiar", "opcje": ["S", "M", "L"], "wartosc": "S", "nazwa": ""}],
    "wybór predkosc = 50 km/h: 50 km/h / 90 km/h": [{"wybor": "predkosc", "opcje": ["50 km/h", "90 km/h"], "wartosc": "50 km/h", "nazwa": ""}],
    "slupki: Pociąg 2,5 h, Auto 3 h": [{"slupki": [{"x": "Pociąg", "y": 2.5}, {"x": "Auto", "y": 3}], "jednostka": "h"}],
    "pierscien 3/12 (Szklanki)": [{"pierscien": 0.25, "opis": "Szklanki"}],
    "Pierścień: 0,72 (Dysk)": [{"pierscien": 0.72, "opis": "Dysk"}],
    "pierścień 72 (Dysk)": [{"pierscien": 0.72, "opis": "Dysk"}],
    "pierścień Dysk: 72%": [{"pierscien": 0.72, "opis": "Dysk"}],
    "pierścień {zrobione/wszystkie} (Zrobione)": [{"pierscien": "{zrobione/wszystkie}", "opis": "Zrobione"}],
    "pierścień {ile}% (Cel)": [{"pierscien": "{(ile)/100}", "opis": "Cel"}],
    "pierścień {zrobione}/{wszystkie} (Zrobione)": [{"pierscien": "{(zrobione)/(wszystkie)}", "opis": "Zrobione"}],
    "Woda: {ile} z 8 [{ile/8}]": [{"nazwa": "Woda", "wartosc": "{ile} z 8", "udzial": "{ile/8}"}],
    "Woda: 3 z 8 [3/8]": [{"nazwa": "Woda", "wartosc": "3 z 8", "udzial": 0.375}],
    "Woda: 3 z 8 [0,4]": [{"nazwa": "Woda", "wartosc": "3 z 8", "udzial": 0.4}],
    # dane wykresu
    "wykres °C: 12:00 3,5; 13:00 4,5": [{"wykres": [{"x": "12:00", "y": 3.5}, {"x": "13:00", "y": 4.5}], "jednostka": "°C"}],
    "wykres 12:00 3,5, 13:00 4": [{"wykres": [{"x": "12:00", "y": 3.5}, {"x": "13:00", "y": 4}], "jednostka": ""}],
    "wykres: 1 sty 5, 2 sty 7": [{"wykres": [{"x": "1 sty", "y": 5}, {"x": "2 sty", "y": 7}], "jednostka": ""}],
    "wykres °C: pn 3, **wt 5**, śr 4": [{"wykres": [{"x": "pn", "y": 3}, {"x": "wt", "y": 5}, {"x": "śr", "y": 4}], "jednostka": "°C", "wybrany": 1}],
    "słupki zł: sty 1 200, lut 900": [{"slupki": [{"x": "sty", "y": 1200}, {"x": "lut", "y": 900}], "jednostka": "zł"}],
    "słupki zł: tydzień 1 200, tydzień 2 250": [{"slupki": [{"x": "tydzień 1", "y": 200}, {"x": "tydzień 2", "y": 250}], "jednostka": "zł"}],
    "słupki zł: sty: 120, lut: 90": [{"slupki": [{"x": "sty", "y": 120}, {"x": "lut", "y": 90}], "jednostka": "zł"}],
    f"wykres °C: pn {MINUS}3,wt -5": [{"wykres": [{"x": "pn", "y": -3}, {"x": "wt", "y": -5}], "jednostka": "°C"}],
    # listy, punkty, przyciski
    "[ ] Mleko": [{"pozycja": "Mleko", "z": False}], "-[X] Chleb": [{"pozycja": "Chleb", "z": True}], "- [] Masło": [{"pozycja": "Masło", "z": False}],
    f"{PP} punkt": [{"punkt": "punkt"}], "* punkt": [{"punkt": "punkt"}], "• punkt": [{"punkt": "punkt"}],
    "- [Jutro]": [{"przyciski": [{"napis": "Jutro", "polecenie": "Jutro"}]}],
    "[Tak] [Nie]": [{"przyciski": [{"napis": "Tak", "polecenie": "Tak"}, {"napis": "Nie", "polecenie": "Nie"}]}],
    "[Tak] | [Nie]": [{"przyciski": [{"napis": "Tak", "polecenie": "Tak"}, {"napis": "Nie", "polecenie": "Nie"}]}],
    f"[Jutro {PP}> pokaż jutro]": [{"przyciski": [{"napis": "Jutro", "polecenie": "pokaż jutro"}]}],
    "[Jutro → pokaż jutro]": [{"przyciski": [{"napis": "Jutro", "polecenie": "pokaż jutro"}]}],
    "[Jutro => pokaż jutro]": [{"przyciski": [{"napis": "Jutro", "polecenie": "pokaż jutro"}]}],
    "[Zeruj -> ile = 0]": [{"przyciski": [{"napis": "Zeruj", "akcja": "ile = 0"}]}],
    "[Pięć -> ustaw osoby = 5]": [{"przyciski": [{"napis": "Pięć", "akcja": "osoby = 5"}]}],
    "[+ => ile++]": [{"przyciski": [{"napis": "+", "akcja": "ile++"}]}],
    "[Kopiuj -> kopiuj „Do zobaczenia o 17”]": [{"przyciski": [{"napis": "Kopiuj", "polecenie": "kopiuj „Do zobaczenia o 17”"}]}],
    f"[Kopiuj -> kopiuj 17:00{PP}19:00]": [{"przyciski": [{"napis": "Kopiuj", "polecenie": "kopiuj 17:00-19:00"}]}],
    "[Rozkład](https://pkp.pl/a?b=1)": [{"przyciski": [{"napis": "Rozkład", "polecenie": "otwórz https://pkp.pl/a?b=1"}]}],
    "Mleko: 2 zł [Usuń]": [{"nazwa": "Mleko", "wartosc": "2 zł"}, {"przyciski": [{"napis": "Usuń", "polecenie": "Usuń"}]}],
    "[- => n -= 1] | # {n} | [+ => n += 1]": [{"przyciski": [{"napis": "-", "akcja": "n -= 1"}]}, {"liczba": "{n}", "opis": ""}, {"przyciski": [{"napis": "+", "akcja": "n += 1"}]}],
    # napisy
    "#37 zł(na osobę)": [{"liczba": "37 zł", "opis": "na osobę"}],
    "## Razem": [{"tekst": "**Razem**"}],
    "Rano:2°": [{"nazwa": "Rano", "wartosc": "2°"}],
    "**Rano**: **2°**": [{"nazwa": "Rano", "wartosc": "2°"}],
    "![Las](https://a.pl/las.jpg)": [{"obraz": "https://a.pl/las.jpg", "opis": "Las"}],
    "zdjęcie ~/Moje pliki/las (1).jpg (Las)": [{"obraz": "~/Moje pliki/las (1).jpg", "opis": "Las"}],
    "___": [{"kreska": True}], P * 3: [{"kreska": True}],
    "~drobny": [{"drobny": "drobny"}], "!uwaga": [{"uwaga": "uwaga"}],
    # kreska, która nie dzieli
    "{a || b ? 1 : 2} | dwa": [{"tekst": "{a || b ? 1 : 2}"}, {"tekst": "dwa"}],
    "„Kino | Teatr” | dwa": [{"tekst": "„Kino | Teatr”"}, {"tekst": "dwa"}],
    '"Kino | Teatr" | dwa': [{"tekst": '"Kino | Teatr"'}, {"tekst": "dwa"}],
    'Mały: 13" | Duży: 16"': [{"nazwa": "Mały", "wartosc": '13"'}, {"nazwa": "Duży", "wartosc": '16"'}],
    "{x > 1 ? 'a}b' : „c”} zł": [{"tekst": "{x > 1 ? 'a}b' : \"c\"} zł"}],
    "Mleko | Chleb |": [{"tekst": "Mleko"}, {"tekst": "Chleb"}],
    "| Pociąg | Auto |": [{"tekst": ""}, {"tekst": "Pociąg"}, {"tekst": "Auto"}],
    f"Przerwa: 17:00{PP}19:00": [{"nazwa": "Przerwa", "wartosc": "17:00-19:00"}], f"Kino {P} o ósmej": [{"tekst": "Kino - o ósmej"}],
    "|---|---|": [], "": [],
}
for zapis, ma in INACZEJ.items():
    sprawdz(k(zapis), ma, f"inaczej: {zapis}")

# ---- zwykłe zdania zostają zdaniami ----
for zdanie in ["Wykres pokazuje wzrost o 5 procent.", "Obraz sytuacji jest dobry", "Przełącznik jest zepsuty", "Przełącznik nie działa", "Suwak się zaciął", "~5 km stąd", "Wynik 3:2 dla Lecha",
               "Zobacz https://pkp.pl", "Pamiętaj: weź parasol i kalosze, bo jutro przez cały dzień będzie mocno padać i wiać.", "Tak mówi raport [1]", "2 + 2 = 4", "Bilet kosztuje 5 zł (ulgowy)",
               "wykres: coś dziwnego i nic więcej tu nie ma, naprawdę nic", "Słupki jeszcze liczę", "Licznik w liczniku"]:
    sprawdz(k(zdanie), [{"tekst": zdanie}], f"zdanie: {zdanie}")
sprawdz(k("Licznik energii: 250 kWh"), [{"nazwa": "Licznik energii", "wartosc": "250 kWh"}], "nazwa, która zaczyna się od słowa klocka, zostaje nazwą")

# ---- limity ----
sprawdz([len(w) for w in tablica.wiersze("a | b | c | d | e | f")], [4, 2], "piąty klocek schodzi do następnego wiersza, a nie przepada")
sprawdz([len(q["przyciski"]) for w in tablica.wiersze(" ".join(f"[{c}]" for c in "ABCDEFGH")) for q in w], [6, 2], "przycisków w jednym klocku jest najwyżej sześć")
dlugie = "Bardzo długie zdanie, które się nie kończy " * 20
uciete = k(dlugie)[0]["tekst"]
sprawdz((len(uciete) <= 301, uciete[-1], uciete[:-1] in dlugie, dlugie[len(uciete) - 1] in " ,"), (True, "…", True, True), "za długie zdanie ucięte po całym słowie")
zwzorem = k("Razem {" + "a + " * 200 + "a} zł")[0]["tekst"]
sprawdz(zwzorem.endswith("a} zł"), True, "długi wzór nie jest długim napisem")
sprawdz(k("słowo " * 48 + "**ważne słowa na końcu, które się nie mieszczą**")[0]["tekst"].count("**") % 2, 0, "ucięte wyróżnienie jest domknięte")
gesty = k("wykres: " + ", ".join(f"d{i} {i}" for i in range(1, 101)))[0]["wykres"]
sprawdz((len(gesty) <= 24, gesty[-1]), (True, {"x": "d100", "y": 100}), "gęste dane rzedną, ostatni punkt zostaje")
for zly in ("(" * 400, "{" * 400, "[" * 400, "„" * 400, "| " * 400, "a:" * 400, "1 " * 400 + "x", "suwak a " + "1.." * 200, "wykres " + "a 1," * 300):
    t0 = time.time()
    tablica.wiersze(zly), linie.rozbierz("| " + zly), linie.rozbierz("minutnik " + zly + "5"), linie.rozbierz("widget " + zly)
    sprawdz(time.time() - t0 < 0.5, True, f"nie zawiesza się na {zly[:6]}…")


# ================ od linii modelu do notcha ================
W = s.widgety
WYSLANE = []   # (kiedy, wiadomość tak, jak poszłaby do notcha)
NIC = {"schowek": [], "strony": []}
widgety.do_schowka, widgety.otworz_strone = NIC["schowek"].append, NIC["strony"].append   # testy nie ruszają prawdziwego schowka ani przeglądarki


def pokaz(t, **d):
    WYSLANE.append((time.time(), json.loads(json.dumps({"t": t, **d}, ensure_ascii=False).replace(chr(160), " "))))


s.pokaz = pokaz


def wiad(*rodzaje):
    """Co poszło do notcha, bez rzeczy, które nie dotyczą widgetu."""
    return [d for _, d in WYSLANE if d["t"] in (rodzaje or ("widget", "tablica", "odpowiedz", "spoczynek", "schowaj"))]


def powiedz(zdanie, *rundy, **reszta):
    """Jedno polecenie; zwraca, ile razy zapytano model."""
    WYSLANE.clear()
    return zadanie(zdanie, Ekran(), *rundy, **reszta)[2]


def wiersze_z(d):
    return d.get("dodaj") or d.get("wiersze") or []


czekaj = atrapa.czekaj
RACHUNEK = """widget Rachunek
| kwota = 148
| suwak osoby 2..10 = 4: Osoby
| # {kwota / osoby} zł (na osobę)
"""

# ---- strumień: każdy wiersz w chwili, gdy się skończył ----
LINIE = []   # kiedy silnik oddał którą linię


async def wolno():
    yield SE({"type": "message_start", "message": {"usage": {}}})
    for linia in silnik.rundy.pop(0).splitlines(keepends=True):
        for kawalek in (linia[:3], linia[3:]):   # linia przychodzi w kawałkach, jak od prawdziwego modelu
            yield SE({"type": "content_block_delta", "delta": {"type": "text_delta", "text": kawalek}})
        LINIE.append(time.time())
        await asyncio.sleep(0.04)
    yield SE({"type": "content_block_stop"})
    yield SE({"type": "message_stop"})
    yield RM()


silnik.receive_response = wolno
ile = powiedz("Podziel rachunek 148 zł na cztery osoby.", RACHUNEK)
del silnik.receive_response
nr = W.numer
sprawdz(wiad(), [{"t": "widget", "nr": nr, "rodzaj": "tablica", "tytul": "Rachunek", "wiersze": [], "pisze": True},
                 {"t": "tablica", "nr": nr, "dodaj": [[{"zmienna": "kwota", "wartosc": 148}]]},
                 {"t": "tablica", "nr": nr, "dodaj": [suwak("osoby", 2, 10, 4, "Osoby")]},
                 {"t": "tablica", "nr": nr, "dodaj": [[{"liczba": "{kwota / osoby} zł", "opis": "na osobę"}]]},
                 {"t": "tablica", "nr": nr, "gotowe": True}, {"t": "spoczynek"}], "widget idzie do notcha w postaci z umowy, a „Pokazuję.” nikt nie widzi")
sprawdz(ile, 1, "sam widget to cała odpowiedź: drugiego pytania do modelu nie ma")
OPOZNIENIA = [round((t - l) * 1000, 1) for t, l in zip([t for t, d in WYSLANE if d["t"] in ("widget", "tablica") and not d.get("gotowe")], LINIE)]
sprawdz(all(0 <= o < 30 for o in OPOZNIENIA), True, f"każda linia jest w notchu, zanim model napisze następną ({OPOZNIENIA} ms)")
sprawdz(list(zadanie.z.akcje), ["widget Rachunek", "| kwota = 148", "| suwak osoby 2..10 = 4: Osoby", "| # {kwota / osoby} zł (na osobę)"], "przebieg sesji pamięta linie, więc nowa rozmowa wie, co jest w widgecie")
sprawdz(zadanie.z.slad is None or not zadanie.z.slad.kroki, True, "linie widgetu nie trafiają do zapamiętanych dróg")

# ---- widget i zdanie ----
ile = powiedz("Pociąg czy auto do Gdańska?", "widget Do Gdańska\n| Pociąg: 119 zł | Auto: 210 zł\n= Taniej wyjdzie **pociąg**.\n")
sprawdz(([d["t"] for d in wiad()], ile, wiad("odpowiedz")[0]["tekst"]), (["widget", "tablica", "tablica", "odpowiedz"], 1, "Taniej wyjdzie **pociąg**."), "widget i zdanie: notch dostaje jedno i drugie")

# ---- zmiana w miejscu ----
powiedz("Podziel rachunek 148 zł.", RACHUNEK)
nr = W.numer
s.od_wyspy({"t": "tablica_stan", "nr": nr, "stan": {"osoby": 6}, "odhaczone": [], "zostaje": []})
powiedz("Dolicz napiwek.", "widget rachunek\n| kwota = 160\n| suwak osoby 2..10 = 4: Osoby\n| suwak napiwek 0..20 = 10 %: Napiwek\n")
sprawdz("w notchu wisi Twój widget „Rachunek”" in tekst(0) and "użytkownik ustawił: osoby 6" in tekst(0), True, "przy nowym zdaniu model wie, że widget wisi i co użytkownik w nim ustawił")
sprawdz(wiad()[:3], [{"t": "tablica", "nr": nr, "tytul": "rachunek", "wiersze": [[{"zmienna": "kwota", "wartosc": 160}]], "pisze": True}, {"t": "tablica", "nr": nr, "ustaw": {"kwota": 160}},
                     {"t": "tablica", "nr": nr, "dodaj": [suwak("osoby", 2, 10, 4, "Osoby")]}], "ten sam tytuł zmienia widget w miejscu, a zmienną ustawia tylko tę, którą model napisał inaczej")
sprawdz([d for d in wiad() if d["t"] == "widget"], [], "i nie otwiera drugiego")
powiedz("A teraz plan dnia.", "widget Plan dnia\n| 9:00: Dentysta\n")
sprawdz((wiad()[0]["t"], W.numer), ("widget", nr + 1), "inny tytuł to nowy widget")
powiedz("Ile to 5 mil?", "widget\n| # 8 km\n"), powiedz("A 10 funtów?", "widget\n| # 4,5 kg\n")
sprawdz(wiad()[0]["t"], "widget", "dwa widgety bez tytułu to dwa różne widgety")

# ---- dopisanie wiersza ----
powiedz("Lista zakupów: mleko i chleb.", "widget Zakupy\n| - [ ] Mleko\n| - [ ] Chleb\n")
nr = W.numer
ile = powiedz("Dodaj jajka do listy.", "| - [ ] Jajka\n")
sprawdz((wiad(), ile), ([{"t": "tablica", "nr": nr, "dodaj": [[{"pozycja": "Jajka", "z": False}]]}, {"t": "tablica", "nr": nr, "gotowe": True}, {"t": "spoczynek"}], 1), "sama kreska dopisuje wiersz do tego, co wisi")
s.od_wyspy({"t": "schowaj", "co": "widget", "nr": nr})
powiedz("Zapisz: masło.", "| - [ ] Masło\n")
sprawdz([(d["t"], d.get("tytul"), len(wiersze_z(d))) for d in wiad()][:2], [("widget", "", 0), ("tablica", None, 1)], "a gdy nic nie wisi, otwiera nowy, bez tytułu")
sprawdz("w notchu wisi" in tekst(0), False, "o zamkniętym widgecie model już nie słyszy")

# ---- ustaw ----
powiedz("Podziel rachunek.", RACHUNEK + "| przełącznik dowoz = nie: Dowóz\n| wybór rozmiar = M: S / M / L\n")
nr = W.numer
ile = powiedz("Jednak pięć osób, z dowozem, duża.", "ustaw osoby = 5\nustaw Dowóz = tak\nustaw rozmiar = l\n")
sprawdz((wiad()[:-2], wiad()[-1], ile), ([{"t": "tablica", "nr": nr, "ustaw": u} for u in ({"osoby": 5}, {"dowoz": True}, {"rozmiar": "L"})][:len(wiad()) - 2], {"t": "spoczynek"}, 1), "„ustaw” działa na wiszący widget, w typie, który zna klocek")
ile = powiedz("Ustaw gości na pięć.", "ustaw goscie = 5\n", "ustaw osoby = 5\n")
sprawdz((ile, "widget: BŁĄD: Nie ma w widgecie „Rachunek” zmiennej goscie. Są: kwota, osoby, dowoz, rozmiar." in tekst(1), [d for d in wiad("tablica") if "ustaw" in d]), (2, True, [{"t": "tablica", "nr": nr, "ustaw": {"osoby": 5}}]), "nieznaną zmienną model poprawia od razu")

# ---- przyciski ----
s.siec.zapamietaj("WebSearch", {"results": [{"content": [{"title": "Makaron", "url": a} for a in ("https://kuchnia.pl/makaron?a=1", "https://kuchnia.pl/sos")]}]})   # obcy adres najpierw widzi użytkownik (t_uszczelnienie.py)
powiedz("Ile gotować makaron?", "widget Makaron\n| # 8 min\n| [Start -> minutnik 8 min Makaron] [Kopiuj -> kopiuj „Makaron: 8 min\\nSól: łyżka”] [Przepis -> otwórz https://kuchnia.pl/makaron?a=1] [Sos -> zaproponuj sos]\n")
nr, guziki = W.numer, wiad("tablica")[1]["dodaj"][0][0]["przyciski"]
WYSLANE.clear()
klik = lambda g: s.od_wyspy({"t": "widget", "nr": nr, **g})   # noqa: E731
klik(guziki[0])
sprawdz(wiad(), [{"t": "widget", "nr": nr + 1, "rodzaj": "minutnik", "tytul": "Makaron", "sekundy": 480, "gotowe": "", "schowana": True}], "przycisk z minutnikiem działa od razu, a widget zostaje na wierzchu")
sprawdz((W.na_wierzchu, any("włączył przyciskiem w widgecie: minutnik 8 min Makaron" in p for p in s.przypisy)), (nr, True), "i model się o tym dowie")
klik(guziki[1] | {"polecenie": guziki[1]["polecenie"].replace(": 8", ":" + chr(160) + "8")}), klik(guziki[2])   # sierotki notcha nie mogą trafić do schowka
sprawdz((NIC, s.teksty.empty()), ({"schowek": ["Makaron: 8 min\nSól: łyżka"], "strony": ["https://kuchnia.pl/makaron?a=1"]}, True), "kopiowanie i strona też bez modelu")
sprawdz(wiad("odpowiedz"), [{"t": "odpowiedz", "tekst": "Skopiowane."}], "a że tekst jest w schowku, mówi notch")
WYSLANE.clear()
silnik.rundy, silnik.pytania = ["= Może pesto?\n"], []
klik(guziki[3])
sprawdz(czekaj(lambda: wiad("odpowiedz")) and "W Twoim widgecie „Makaron” użytkownik kliknął: „zaproponuj sos”" in tekst(0), True, "każde inne polecenie idzie do modelu")
czekaj(lambda: s.zadanie is None)
do_modelu, prawdziwe_polecenie = [], W.polecenie
W.polecenie = lambda skad, co: do_modelu.append(co)
klik({"napis": "x", "nr": 999}), klik({}), klik({"napis": "", "polecenie": "  "})
for co in ("otwórz file:///etc/passwd", "otwórz Safari", "minutnik później"):
    klik({"napis": "x", "polecenie": co})
sprawdz((do_modelu, len(NIC["strony"])), (["otwórz file:///etc/passwd", "otwórz Safari", "minutnik później"], 1), "bez modelu otwierają się tylko strony, a puste i obce kliknięcia nic nie robią")
W.polecenie = prawdziwe_polecenie
# Wzór w poleceniu liczy notch, więc co stamtąd wraca, nie musi być tym, co napisał model. Terminal czyta Esc, powrót karetki i „pisz wspak” ze schowka jak polecenia.
ukryte = "".join(map(chr, (0, 13, 27, 127, 0x9B, 0x202E, 0x2066)))
rodzina, w_prawo = chr(0x1F468) + chr(0x200D) + chr(0x1F469), chr(0x200F)
klik({"napis": "Kopiuj", "polecenie": f"kopiuj: ls{ukryte}\t-la{w_prawo} {rodzina}\\nkoniec"}), klik({"napis": "Strona", "polecenie": f"otwórz https://kuchnia.pl/{ukryte}sos"})
sprawdz((NIC["schowek"][-1], NIC["strony"][-1]), (f"ls\t-la{w_prawo} {rodzina}\nkoniec", "https://kuchnia.pl/sos"), "do schowka i do przeglądarki nie idą znaki, których nie widać, a które coś robią; tabulator i emoji zostają")

# ---- stan ----
s.przypisy.clear()
powiedz("Podziel rachunek.", RACHUNEK + "| suwak napiwek 0..20 = 0 %: Napiwek\n")
for stan in ({"kwota": 148, "osoby": 3, "napiwek": 0}, {"kwota": 148, "osoby": 5, "napiwek": 10}):
    s.od_wyspy({"t": "tablica_stan", "nr": W.numer, "stan": stan, "odhaczone": [], "zostaje": []})
sprawdz([p for p in s.przypisy if "widgecie" in p], ["[Program: w widgecie „Rachunek” użytkownik ustawił: osoby 5, napiwek 10.]"], "o stanie widgetu jest jeden przypis, zawsze najnowszy")
powiedz("Lista: mleko, chleb.", "widget Zakupy\n| - [ ] Mleko\n| - [ ] Chleb\n")
s.od_wyspy({"t": "tablica_stan", "nr": W.numer, "stan": {}, "odhaczone": ["Mleko"], "zostaje": ["Chleb"]})
sprawdz([p for p in s.przypisy if "Zakupy" in p], ["[Program: w widgecie „Zakupy” użytkownik odhaczył: Mleko. Zostaje: Chleb.]"], "przy liście: co odhaczył i co zostaje")
ile = len(s.przypisy)
s.od_wyspy({"t": "tablica_stan", "nr": 999, "stan": {"x": 1}}), s.od_wyspy({"t": "tablica_blad", "nr": 999, "blad": "x", "wzor": "y"})
sprawdz(len(s.przypisy), ile, "wieści o widgecie, którego już nie ma, nic nie znaczą")

# ---- błędy wzorów ----
s.przypisy.clear()
ZLY = "widget Rachunek 2\n| kwota = 148\n| suwak osoby 2..10 = 4: Osoby\n| # {kwota / osobyy} zł\n= Dzielę **po równo**.\n"
ile = powiedz("Podziel rachunek.", ZLY, ZLY.replace("osobyy", "osoby").replace("= Dzielę **po równo**.\n", ""))
sprawdz((ile, "widget: BŁĄD: Wzór „kwota / osobyy” używa nazwy, której nie ma: osobyy. Są: kwota, osoby." in tekst(1)), (2, True), "wzór z nieznaną nazwą wraca do modelu jeszcze w tej samej turze")
sprawdz(([d["t"] for d in wiad("widget", "odpowiedz")], wiad("odpowiedz")[0]["tekst"]), (["widget", "odpowiedz"], "Dzielę **po równo**."), "poprawka idzie w miejscu, a zdanie, które już padło, zostaje")


def blad_z_notcha(wzor, blad):
    """Notch odpowiada błędem w chwili, gdy dostał wiersz z tym wzorem."""
    def pokaz_i_odpowiedz(t, **d):
        pokaz(t, **d)
        if t == "tablica" and wzor in json.dumps(d, ensure_ascii=False):
            s.od_wyspy({"t": "tablica_blad", "nr": d["nr"], "blad": blad, "wzor": wzor})
    s.pokaz = pokaz_i_odpowiedz


blad_z_notcha("kwota +* 2", "SyntaxError: Unexpected token '*'")
ile = powiedz("Policz.", "widget Suma\n| kwota = 5\n| # {kwota +* 2} zł\n", "widget Suma\n| kwota = 5\n| # {kwota * 2} zł\n")
sprawdz((ile, "Wzór „kwota +* 2” się nie liczy: SyntaxError: Unexpected token '*'." in tekst(1)), (2, True), "błąd z notcha w trakcie tury trafia do modelu jako wynik z błędem")
sprawdz(any("nie liczy" in p for p in s.przypisy), False, "a nie drugi raz przy następnym zdaniu")
blad_z_notcha("kwota / osoby", "osoby is not defined")
ile = powiedz("Policz.", "widget Podział\n| kwota = 5\n| # {kwota / osoby} zł\n| suwak osoby 2..10 = 4: Osoby\n")
sprawdz((ile, [p for p in s.przypisy if "liczy" in p]), (1, []), "suwak napisany pod wzorem to nie błąd")
blad_z_notcha("zrobione", "ReferenceError: Can't find variable: zrobione")
ile = powiedz("Rozpisz.", "widget Porządki\n| pierścień {zrobione / wszystkie} (Zrobione)\n| - [ ] Kurze\n| - [ ] Podłogi\n")
sprawdz((ile, [p for p in s.przypisy if "liczy" in p]), (1, []), "licznik zrobionych napisany nad listą też nie")


def skarga_po_gotowe(ile_s, *skargi):
    """Prawdziwy notch milczy, póki model pisze, i skarży się chwilę po „gotowe”."""
    def pokaz_i_poskarz(t, **d):
        pokaz(t, **d)
        if t == "tablica" and d.get("gotowe") and not any("popraw" in json.dumps(x, ensure_ascii=False) for _, x in WYSLANE):
            threading.Timer(ile_s, lambda: [s.od_wyspy({"t": "tablica_blad", "nr": d["nr"], "blad": b, "wzor": w}) for b, w in skargi]).start()
    s.pokaz = pokaz_i_poskarz


DWA = (("SyntaxError: Unexpected token '*'", "a +* 1"), ("Wynik nie jest liczbą", "a / 0"))
skarga_po_gotowe(0.004, *DWA)
ile = powiedz("Policz.", "widget Dwa\n| a = 5\n| # {a +* 1} zł\n| {a / 0} razy\n", "widget Dwa\n| a = 5\n| poprawione {a + 1}\n")
sprawdz((ile, all(f"Wzór „{w}” się nie liczy: {b}." in tekst(1) for b, w in DWA)), (2, True), "skargi, które przyszły zaraz po „gotowe”, zdążą do tej samej tury, wszystkie naraz")
skarga_po_gotowe(0.004, ("Nie zmieściły się wiersze z końca: 2.", ""))
ile = powiedz("Policz.", "widget Wysoki\n| a = 5\n| wykres: a 1, b 2\n| {a}\n", "widget Wysoki\n| a = 5\n| poprawione {a}\n")
sprawdz((ile, "BŁĄD: Nie zmieściły się wiersze z końca: 2. Popraw" in tekst(1)), (2, True), "za wysoki widget to skarga bez wzoru")
s.pokaz = pokaz
t0 = time.time()
powiedz("Policz.", "widget Dobry\n| a = 5\n| {a + 1}\n")
sprawdz(time.time() - t0 < 0.25, True, "a gdy wszystko się liczy, tura prawie nie czeka")
s.od_wyspy({"t": "tablica_blad", "nr": W.numer, "blad": "ReferenceError: Can't find variable: zl", "wzor": "kwota * zl"})
sprawdz([p for p in s.przypisy if "liczy" in p], ["[Program: w widgecie „Dobry” coś się nie liczy. Wzór „kwota * zl” się nie liczy: ReferenceError: Can't find variable: zl.]"], "poza turą błąd czeka na następne zdanie")
s.przypisy.clear()
ile = powiedz("Policz.", *["widget Uparty\n| # {brak} zł\n"] * 6)
sprawdz((ile, sum("brak" in p for p in s.przypisy)), (3, 1), "model poprawia najwyżej dwa razy, a potem wie o tym przy następnym zdaniu")
ile = powiedz("Policz.", "widget Klamra\n| # {kwota zł\n| kwota = 5\n", "widget Klamra\n| kwota = 5\n| # {kwota} zł\n")
sprawdz((ile, "Klamra bez pary w „{kwota zł”." in tekst(1)), (2, True), "niedomknięta klamra też")
ile = powiedz("Wypisz.", "widget Długa\n" + "".join(f"| - [ ] Rzecz {i}\n" for i in range(15)), "widget Długa\n" + "".join(f"| - [ ] Rzecz {i} | - [ ] Rzecz {i + 8}\n" for i in range(8)))
sprawdz((ile, "Widget mieści 12 wierszy" in tekst(1), sum(len(wiersze_z(d)) for d in wiad("tablica"))), (2, True, 12 + 8), "trzynasty wiersz się nie mieści i model wie, że go nie widać")
ile = powiedz("Wybierz.", "widget Miesiąc\n| wybór m: 1 / 2 / 3 / 4 / 5 / 6 / 7 / 8\n", "widget Miesiąc\n| licznik m 1..12 = 1: Miesiąc\n")
sprawdz((ile, "Wybór „m” mieści 6 opcji, dalszych nie widać." in tekst(1)), (2, True), "siódmej opcji nie widać, więc model o tym wie")
ile = powiedz("Naleśniki.", "widget Naleśniki, ok. {szt * srednia(1, 3)} sztuk\n| licznik szt 1..9 = 5: Sztuki\n")
sprawdz((ile, wiad()[0]["tytul"], wiad()[1]["dodaj"]), (1, "", [[{"tekst": "**Naleśniki, ok. {szt * srednia(1, 3)} sztuk**"}]]), "tytuł ze wzorem staje w pierwszym wierszu, bo tam notch go policzy")
ile = powiedz("Policz.", "widget Pusty\n", "= Nie mam danych.\n")
sprawdz((ile, "Widget jest pusty" in tekst(1), W.na_wierzchu, wiad()[-2:]), (2, True, 0, [{"t": "schowaj"}, {"t": "odpowiedz", "tekst": "Nie mam danych."}]), "pusty widget nie zostaje na ekranie")

# ---- podejście, zanim użytkownik skończył mówić ----
s.skacze = True


def sprobuj(slyszane, pelne, *rundy):
    """Model rusza, gdy zdanie jeszcze trwa; wraca, gdy skończył pisać."""
    czekaj(lambda: s.zadanie is None)
    WYSLANE.clear()
    s.proba, s.podejsc, silnik.rundy, silnik.pytania = None, 0, list(rundy), []
    s.uslysz_poczatek(slyszane, pelne)
    czekaj(lambda: s.proba is not None and s.proba.pisanie.linie and s.proba.pisanie.linie[-1][0] == "gotowe")
    return s.proba


def dokoncz(p, zdanie):
    z = s.wykonaj_zadanie(zdanie, time.time(), proba=p)
    z.gotowe.wait(5)
    czekaj(lambda: s.zadanie is None)
    with s.zamek:   # odpowiedź pokazuje się pod tym samym zamkiem, zaraz po końcu zadania
        return z


p = sprobuj("Podziel rachunek sto czterdzieści osiem złotych na cztery osoby.", True, RACHUNEK)
sprawdz((len(p.pisanie.linie), wiad("widget", "tablica")), (5, []), "podejście przed końcem zdania tylko zapamiętuje linie")
z = dokoncz(p, "Podziel rachunek sto czterdzieści osiem złotych na cztery osoby.")
sprawdz((z is p, [d["t"] for d in wiad()], len(silnik.pytania)), (True, ["widget", "tablica", "tablica", "tablica", "tablica", "spoczynek"], 1), "a po przyjęciu pokazuje je od razu i po kolei")
p = sprobuj("Podziel rachunek na cztery osoby.", True, RACHUNEK, "= Dobrze.\n")
z = dokoncz(p, "Podziel rachunek na cztery osoby, nie, zamknij to.")
sprawdz((z is p, wiad("widget", "tablica")), (False, []), "porzucone podejście nie pokazuje nic")
p = sprobuj("Sowa, podziel rachunek na", False, "~ Sowa, podziel rachunek na cztery osoby\nwidget Rachunek na cztery\n", RACHUNEK.replace("Rachunek", "Rachunek na cztery"))
z = dokoncz(p, "Sowa, podziel rachunek na cztery osoby.")
sprawdz((z is p, len(silnik.pytania), "Całe zdanie brzmiało" in tekst(1), [d["t"] for d in wiad("widget", "odpowiedz")], len(W.wisi().wiersze)), (True, 2, True, ["widget"], 3), "sam tytuł zgadnięty z początku zdania czeka na wiersze w tym samym widgecie")
p = sprobuj("Sowa, podziel rachunek po", False, "~ Sowa, podziel rachunek po równo\n" + RACHUNEK.replace("Rachunek", "Po równo"))
z = dokoncz(p, "Sowa, podziel rachunek po równo.")
sprawdz((z is p, len(silnik.pytania), wiad("odpowiedz")), (True, 1, []), "cały widget zgadnięty z początku nie wymaga drugiego pytania")
s.skacze = False

# ---- przerwanie ----
silnik.receive_response = wolno
powiedz("Podziel rachunek.", RACHUNEK.replace("Rachunek", "Przerwany"), w_trakcie=lambda z: (czekaj(lambda: len(wiad("tablica")) == 1), s.przerwij(z, "„stop”")))
del silnik.receive_response
time.sleep(0.2)
sprawdz([k for d in wiad("tablica") for w in wiersze_z(d) for k in w], [{"zmienna": "kwota", "wartosc": 148}], "po „stop” nie pojawia się już żaden wiersz")
sprawdz(wiad("tablica")[-1], {"t": "tablica", "nr": W.numer, "gotowe": True}, "ale notch wie, że dalszego ciągu nie będzie")

# ---- obrazy ----
KAT = atrapa.sowa2.DZIENNIK / "obrazy"
KAT.mkdir()
Image.new("RGB", (90, 60), "olive").save(KAT / "las.jpg")
POBRANE = []


def pobierz(adres, katalog):
    POBRANE.append(adres)
    time.sleep(0.25)
    if "martwy" in adres:
        raise ValueError("nie ma takiej strony")
    return KAT / "las.jpg"


prawdziwe, widgety.pobierz_obrazek = widgety.pobierz_obrazek, pobierz
t0 = time.time()
s.siec.zapamietaj("WebSearch", {"results": [{"content": [{"title": "Las", "url": f"https://a.pl/{p}.jpg"} for p in ("las", "martwy", "1")]}]})
ile = powiedz("Pokaż las.", "widget Las\n| Wstęp\n| obraz https://a.pl/las.jpg (Las) | Opis\n| obraz https://a.pl/martwy.jpg | Obok\n")
sprawdz((ile, time.time() - t0 < 0.2, wiad("tablica")[1]["dodaj"], wiad()[-1]["t"]), (1, True, [[{"obraz": "", "opis": "Las"}, {"tekst": "Opis"}]], "spoczynek"), "obraz z sieci nie wstrzymuje ani wiersza, ani końca tury")
czekaj(lambda: sum("wiersz" in d for d in wiad("tablica")) == 2)
sprawdz(sorted((d["wiersz"] for d in wiad("tablica") if "wiersz" in d), key=lambda w: w["i"]),
        [{"i": 1, "klocki": [{"obraz": str(KAT / "las.jpg"), "opis": "Las"}, {"tekst": "Opis"}]}, {"i": 2, "klocki": [{"tekst": "Obok"}]}], "pobrany wchodzi w swój wiersz, a ten, który się nie pobrał, z niego znika")
sprawdz([p for p in s.przypisy if "nie pobrał" in p], ["[Program: obraz https://a.pl/martwy.jpg w widgecie „Las” się nie pobrał (nie ma takiej strony), więc go tam nie ma.]"], "i model o tym wie")
ile = powiedz("Pokaż las.", f"widget Las z dysku\n| obraz {KAT}/las.jpg (Las)\n| obraz /nie/ma.jpg | Opis\n", "= Tego drugiego nie mam.\n")
sprawdz((ile, [d["dodaj"] for d in wiad("tablica") if "dodaj" in d], "Nie ma takiego obrazu: /nie/ma.jpg." in tekst(1)), (2, [[[{"obraz": str(KAT / "las.jpg"), "opis": "Las"}]], [[{"tekst": "Opis"}]]], True), "obraz z dysku: jest albo model wie, że go nie ma")
powiedz("Pokaż las.", "widget Las trzeci\n| obraz https://a.pl/las.jpg | Opis\n")
s.od_wyspy({"t": "schowaj", "co": "widget", "nr": W.numer})
time.sleep(0.35)
sprawdz([d for d in wiad("tablica") if "wiersz" in d], [], "do zamkniętego widgetu nic już nie dochodzi")

# ---- zdjęcia i minutnik ----
ile = powiedz("Pokaż zdjęcia z wakacji.", f"zdjęcia {KAT}/las.jpg (Las) | https://a.pl/las.jpg | /nie/ma.jpg\n")
sprawdz((wiad(), ile), ([{"t": "widget", "nr": W.numer, "rodzaj": "zdjecia", "zdjecia": [{"plik": str(KAT / "las.jpg"), "opis": "Las"}, {"plik": str(KAT / "las.jpg"), "opis": ""}]}, {"t": "spoczynek"}], 1), "zdjęcia jedną linią")
ile = powiedz("Pokaż mi te zdjęcia z gór.", "zdjęcia /nie/ma.jpg\n", "= Nie mam tych zdjęć.\n")
sprawdz((ile, wiad("widget"), "Tych zdjęć nie da się pokazać. /nie/ma.jpg: nie ma takiego obrazu." in tekst(1)), (2, [], True), "gdy nie ma czego pokazać, model to wie")
t0 = time.time()
powiedz("Pokaż mi te zdjęcia z gór.", "zdjęcia https://a.pl/1.jpg\n", w_trakcie=lambda z: (czekaj(lambda: POBRANE[-1].endswith("1.jpg")), s.przerwij(z, "„stop”")))
sprawdz((time.time() - t0 < 0.24, wiad("widget")), (True, []), "„stop” nie czeka na serwer")
widgety.pobierz_obrazek = prawdziwe
s.od_wyspy({"t": "schowaj", "co": "widget", "nr": W.na_wierzchu})
ile = powiedz("Minutnik na dziesięć minut na makaron.", "minutnik 10 min Makaron\n")
sprawdz((wiad(), ile), ([{"t": "widget", "nr": W.numer, "rodzaj": "minutnik", "tytul": "Makaron", "sekundy": 600, "gotowe": ""}, {"t": "spoczynek"}], 1), "minutnik jedną linią")
for zapis, ma in {"1:30": (90, ""), "45 s Jajka": (45, "Jajka"), "1 h 20 min Ciasto": (4800, "Ciasto"), "1,5 h": (5400, ""), "8": (480, ""), "10 minut: Makaron": (600, "Makaron"),
                  "Makaron 10 min": (600, "Makaron"), "5 min na przerwę": (300, "na przerwę"), "1:02:03 Bieg": (3723, "Bieg"), "później": None}.items():
    sprawdz(tablica.minutnik(zapis), ma, f"minutnik {zapis}")
ile = powiedz("Minutnik na trzy dni.", "minutnik 72 h\n", "= Najwyżej na dobę.\n")
sprawdz((ile, wiad("widget")), (2, []), "dłużej niż dobę minutnik nie odlicza")

# ---- minutnik po ponownym uruchomieniu Sowy ----
NA_DYSKU = W.katalog / "minutniki.json"


def zapisane():
    return [(m["tytul"], round(m["koniec"] - time.time(), -1)) for m in json.loads(NA_DYSKU.read_text("utf-8"))] if NA_DYSKU.exists() else None


def od_nowa(po=0.0):
    """Sowa zamknęła się i wstała po tylu sekundach: co wraca do notcha i co mówi, gdy skończy."""
    if po:
        NA_DYSKU.write_text(json.dumps([{**m, "koniec": m["koniec"] - po} for m in json.loads(NA_DYSKU.read_text("utf-8"))]), "utf-8")
    WYSLANE.clear()
    nowe = widgety.Widgety(s, W.katalog)
    nowe.wstan()
    return [(d["tytul"], round(d["sekundy"], -1) if d["sekundy"] > 5 else d["sekundy"], d.get("schowana"), d["gotowe"]) for d in wiad("widget") if d["rodzaj"] == "minutnik"], nowe


for n in list(W.pokazane):
    W.po_minutniku(n)
W.pokaz("minutnik", tytul="Makaron", sekundy=600, gotowe="")
W.pokaz("minutnik", tytul="Pranie", sekundy=3000, gotowe="Pranie do wyjęcia.")
sprawdz(zapisane(), [("Makaron", 600), ("Pranie", 3000)], "pora, o której minutnik ma zadzwonić, leży na dysku")
sprawdz(od_nowa()[0], [("Makaron", 600, True, ""), ("Pranie", 3000, True, "Pranie do wyjęcia.")], "po ponownym uruchomieniu odliczają dalej, w uchu notcha")
wrocily, nowe = od_nowa(610)
sprawdz(wrocily, [("Makaron", 1, True, ""), ("Pranie", 2390, True, "Pranie do wyjęcia.")], "ten, który skończył się przed chwilą, dzwoni od razu")
sprawdz(zapisane(), [("Makaron", 0), ("Pranie", 2390)], "i dalej leżą na dysku, bo Sowa może się zamknąć jeszcze raz")
nowe.po_minutniku(1)
sprawdz(zapisane(), [("Pranie", 2390)], "ten, który zadzwonił albo ktoś go zamknął, z dysku znika")
nowe.zdarzenie({"t": "minutnik_zostalo", "nr": 2, "sekundy": 2990})
sprawdz(zapisane(), [("Pranie", 2990)], "„+10 min” też tam trafia")
wrocily, nowe = od_nowa(2990 + 1500)
sprawdz((wrocily[0][:3], "Pranie" in wrocily[0][3], "miał zadzwonić o" in wrocily[0][3]), (("Pranie", 1, True), True, True), f"spóźniony mówi, na kiedy był: {wrocily}")
sprawdz((od_nowa(4000)[0], zapisane()), ([], []), "a sprzed ponad godziny nie dzwoni już wcale")
NA_DYSKU.write_text('[{"tytul": 5}, 7', "utf-8")
sprawdz(od_nowa()[0], [], "zepsuty plik nie zatrzymuje startu")
NA_DYSKU.write_text('[{"tytul": 5}, 7, {"tytul": "Jajka", "gotowe": "", "koniec": %f}]' % (time.time() + 100), "utf-8")
sprawdz(od_nowa()[0], [("Jajka", 100, True, "")], "a zła pozycja nie zabiera dobrej")
for n in list(W.pokazane):
    W.po_minutniku(n)
W.pokaz("minutnik", tytul="Ciasto", sekundy=5000, gotowe="")
for n in range(25):
    W.pokaz("karta", tytul=f"Karta {n}")
sprawdz([t for t, _ in zapisane()], ["Ciasto"], "długi minutnik nie wypada spod nowszych widgetów")
s.od_wyspy({"t": "schowaj", "co": "minutnik", "nr": next(n for n, w in W.pokazane.items() if w["rodzaj"] == "minutnik" and not w.get("koniec"))})
s.od_wyspy({"t": "schowaj", "co": "widget", "nr": W.na_wierzchu})
s.przypisy.clear()

# ---- schodzenie z notcha ----
powiedz("Podziel rachunek.", RACHUNEK)
nr = W.numer
s.od_wyspy({"t": "schowaj", "co": "widget", "nr": nr - 1})
sprawdz(W.na_wierzchu, nr, "spóźniona wieść o innym widgecie niczego nie zdejmuje")
powiedz("Która godzina?", "= Jest **ósma**.\n")
sprawdz(W.na_wierzchu, nr, "nowe polecenie nie zdejmuje widgetu: o tym, że zszedł, mówi notch")
s.od_wyspy({"t": "schowaj", "co": "widget", "nr": nr})
sprawdz(W.na_wierzchu, 0, "a gdy powie, to go nie ma")
powiedz("Podziel rachunek i włącz minutnik.", RACHUNEK + "minutnik 1 min Ciasto\n")
sprawdz((wiad("widget")[1].get("schowana"), W.wisi().tytul), (True, "Rachunek"), "minutnik obok widgetu odlicza w uchu notcha")
s.od_wyspy({"t": "minutnik", "nr": W.numer, "tytul": "Ciasto", "pod": W.na_wierzchu})
sprawdz((W.wisi().tytul, any("skończył odliczać" in p for p in s.przypisy)), ("Rachunek", True), "o skończonym notch mówi w stopce, więc widget zostaje, a model i tak się dowie")
s.od_wyspy({"t": "minutnik", "nr": W.numer, "tytul": "Ciasto"})
sprawdz((W.na_wierzchu, W.wisi()), (W.numer, None), "gdy w notchu nic nie wisi, skończony sam wraca na wierzch")
powiedz("Dodaj jajka.", "= Do czego?\n")
sprawdz("[Program: Twojego widgetu „Rachunek” już nie widać.]" in tekst(0), True, "model dowiaduje się, że widget zszedł, i nie dopisze wiersza do czegoś, czego nie widać")
powiedz("Która godzina?", "= Jest **ósma**.\n")
sprawdz("widget" in tekst(0), False, "ale tylko raz")
powiedz("Podziel rachunek.", RACHUNEK)
powiedz("Kliknij.", "klik 10 20\n", "= Kliknęłam.\n", w_trakcie=lambda z: (czekaj(lambda: len(silnik.pytania) == 2), s.od_wyspy({"t": "schowaj", "co": "widget", "nr": W.numer})))
sprawdz("wisi Twój widget „Rachunek”" in tekst(0), True, "gdy widget schodzi dopiero przy pierwszej akcji,")
powiedz("Dodaj jajka.", "= Do czego?\n")
sprawdz("widgetu „Rachunek” już nie widać" in tekst(0), True, "model wie o tym przy następnym zdaniu")
powiedz("Podziel rachunek.", RACHUNEK)
WYSLANE.clear()
s.ucho.put(("tekst", "Sowa, schowaj to.", time.time(), 0.3, 0.1))
sprawdz((czekaj(lambda: wiad("schowaj")), W.na_wierzchu), (True, 0), "„schowaj” działa jak dotąd")

# ---- zwykły tekst z kreską ----
powiedz("Wyjaśnij mi różnicę.", "= Dłużej: Pociąg i auto\n| Pociąg | 119 zł |\nI tyle.\n")
sprawdz((wiad("widget"), "119 zł" in json.dumps(wiad("odpowiedz"), ensure_ascii=False)), ([], True), "w długiej odpowiedzi kreska to zwykły tekst")
powiedz("Wyjaśnij i pokaż.", "widget Ceny\n= Dłużej: Pociąg i auto\nPociąg jest tańszy.\n| Pociąg: 119 zł\n")
sprawdz(len(W.wisi().wiersze), 1, "chyba że wcześniej był widget")

# ---- akcja i widget w jednej wiadomości ----
powiedz("Poczekaj chwilę i pokaż plan.", "czekaj 0.4\nwidget Plan\n| 9:00: Dentysta\n", "= OK\n")
sprawdz([d["t"] for d in wiad("widget", "tablica")], ["widget", "tablica", "tablica"], "widget przy akcji też się pokazuje")

# ---- co model wie o widgetach ----
SYSTEM = linie.przerob_instrukcje(atrapa.sowa2.SYSTEM, ["lewa"])
sprawdz(("pokaz_widget" in SYSTEM, "# Widget w notchu" in SYSTEM, "linie „widget”" in SYSTEM), (False, True, True), "instrukcja mówi o liniach, a nie o narzędziu")
nazwy = [n["name"] for n in s.mozg.opisy]
sprawdz(("pokaz_widget" in nazwy, "aplikacja_w_notchu" in nazwy), (False, True), "narzędzia pokaz_widget model w trybie linii nie dostaje, a mini aplikacje tak")
sprawdz("pokaz_widget" in [f.name for f in W.narzedzia(zadanie.z)], True, "w trybie przez API narzędzie zostaje")
PRZYKLADY = [l for l in linie.OPIS_WIDGETU.splitlines() if l.startswith("| ")][1:]
sprawdz((len(PRZYKLADY) > 5, [l for l in PRZYKLADY if any("tekst" in q for w in tablica.wiersze(l[2:]) for q in w)]), (True, []), "każdy wiersz z przykładów w instrukcji rozbiera się na klocki")

print("\nBŁĘDY:" if BLEDY else "\nWszystko przeszło.", *BLEDY)
sys.stdout.flush()
os._exit(bool(BLEDY))
