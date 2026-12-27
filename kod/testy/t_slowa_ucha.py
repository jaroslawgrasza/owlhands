"""Nazwy dla ucha: co się do nich bierze, czego nie wolno i jak przechodzą do osobnego procesu."""
from przebieg import BLEDY, s, sprawdz  # noqa: I001
import multiprocessing as mp
import time
import types

import slowa_ucha as su
import ucho
import widzi
from udawany_ekran import el

# ---- pojedyncze nazwy ----
for n, ma in (("  Sabrina   Carpenter ", "Sabrina Carpenter"), ("„Espresso”", "Espresso"), ("jan@firma.pl", ""), ("https://x.pl/a", ""), ("123 456 789", ""), ("Hasło: Kotek7", ""), ("x", ""),
              ("To jest całe długie zdanie o niczym", ""), ("PIN 4821", ""), ("raport.pdf", "raport.pdf")):
    sprawdz(su.dobra(n), ma, f"nazwa: {n}")

# ---- z pamięci ----
sprawdz(su.ze_zdania("Użytkownik pracuje nad aplikacją Kompas i stroną wPolu."), ["wPolu", "Kompas"], "nazwy ze środka zdania, bez pierwszego słowa")
sprawdz(su.ze_zdania("Anna Kowalska to jego siostra. Lubi „Nocny Kochanek”."), ["Nocny Kochanek", "Anna Kowalska"], "imię z nazwiskiem na początku i to, co w cudzysłowie", su.ze_zdania("Anna Kowalska to jego siostra. Lubi „Nocny Kochanek”."))
sprawdz(su.ze_zdania("Hasło do panelu Orange to Kotek7."), [], "zdanie z hasłem odpada w całości")
sprawdz((su.z_tytulu("Odruch Sowy na ekranie"), su.z_tytulu("Poprawki w aplikacji Kompas przed wydaniem do sklepu")), (["Odruch Sowy na ekranie"], ["Kompas"]), "tytuł sesji: krótki w całości, z długiego nazwy")

# ---- z ekranu ----
okno = [el("Zapisz"), el("Sabrina Carpenter", "AXLink", y=40), el("Man's Best Friend", "AXLink", y=60), el("Ulubione", "AXCell", y=80), el("wszystkie utwory", "AXStaticText", y=90), el("ania@x.pl", "AXLink", y=99)]
sprawdz(su.z_okna(okno), ["Sabrina Carpenter", "Man's Best Friend", "Ulubione"], "z okna: ludzie i tytuły przed pojedynczymi słowami, bez przycisków i adresów")
sl = su.Slowa(["Owlhands"], fakty=lambda: ["Projekt nazywa się Kompas."], sesje=lambda: 1 / 0, programy=lambda: ["Spotify", "Blender"])
sl.widzi(okno, True)
sl.odswiez()
sprawdz(sl.lista, ["Owlhands", "Spotify", "Blender", "Sabrina Carpenter", "Man's Best Friend", "Ulubione", "Kompas"], "kolejność; źródło, które się wywróciło, niczego nie psuje")
sl.widzi(okno, False)
sl.odswiez()
sprawdz(sl.lista, ["Owlhands", "Spotify", "Blender", "Kompas"], "okno, z którego nie wolno: znika też to, co było przedtem")
sl.widzi(okno, True)
sl.ekran = (time.time() - su.Z_EKRANU_S - 1, sl.ekran[1])
sl.odswiez()
sprawdz("Sabrina Carpenter" in sl.lista, False, "nazwy sprzed dziesięciu minut odpadają")
duzo = su.zloz([f"Nazwa Numer {chr(65 + i % 26)}{chr(97 + i // 26)}{'x' * 20}" for i in range(400)])
sprawdz((len(duzo) <= su.NAJWIECEJ, sum(map(len, duzo)) <= su.ZNAKOW), (True, True), "długa lista ma granice")

# ---- strażnik widzi.py decyduje, z czego wolno ----
w = widzi.Widzi(lambda: True, plik=None, od_ruchu=lambda: 0)
dostal = []
w.na_okno = lambda elementy, wolno: dostal.append(wolno)
for program, adres, tytul in (("Spotify", "", "Spotify"), ("Safari", "https://www.mbank.pl/", "mBank"), ("Mail", "", "Odebrane"), ("Safari", "https://x.pl/", "Zaloguj się"), ("1Password", "", "Sejf")):
    widok = types.SimpleNamespace(aplikacja=program, adres=adres, strona=adres.split("/")[2] if adres else "", elementy=okno, pid=5, milczy=False, niepelny=False, okna=[])
    try:
        w.porownaj(5, widok, tytul, z_przodu=True, nowy_przod=True, po_cichu=True, teraz=time.time())
    except AttributeError:   # reszta porównania potrzebuje prawdziwego widoku
        pass
sprawdz(dostal, [True, False, False, False, False], "zwykły program tak; bank, poczta, logowanie i hasła nie")

# ---- do procesu ucha ----
pamiec = mp.Array("c", su.MIEJSCE, lock=False)
sprawdz(su.odczytaj(pamiec), None, "jeszcze nic nie zapisano")
su.zapisz(pamiec, ["Żółć", "Sabrina Carpenter"])
daj = ucho.ze_wspolnej(pamiec)
sprawdz(daj(), ["Żółć", "Sabrina Carpenter"], "lista przechodzi z polskimi literami")
pamiec[12] = b"#"
sprawdz(daj(), ["Żółć", "Sabrina Carpenter"], "zapis w połowie: zostaje poprzednia")
su.zapisz(pamiec, ["Ż" * 40] * 400)
sprawdz(daj(), ["Żółć", "Sabrina Carpenter"], "lista, która się nie mieści, nie wychodzi poza pamięć")
k = ucho.konfiguracja(["Kompas"])
sprawdz((k["context"]["terms"], k["context"]["general"], k["model"], ucho.konfiguracja(None)["context"]["terms"], ucho.KONFIGURACJA["context"]["terms"]),
        (["Kompas"], ucho.KONFIGURACJA["context"]["general"], "stt-rt-v6", ucho.SLOWNIK, ucho.SLOWNIK), "do Soniox idzie ta lista, a stała się nie zmienia")
s.slowa.odswiez()
sprawdz(set(ucho.SLOWNIK) <= set(s.slowa.lista) and su.odczytaj(s.slowa.pamiec) == s.slowa.lista, True, "w programie głównym: stałe słowa zostają, a ucho widzi to samo")
raise SystemExit(bool(BLEDY))
