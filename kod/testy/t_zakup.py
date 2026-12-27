"""Zakup, przelew i wysłanie na całej drodze: od słów użytkownika, przez linie modelu, po pytanie w notchu. Zakup klika się dopiero po „tak”, bez względu na to,
jak nazywa się przycisk i czy polecenie padło wprost, w rozmowie na głos, czy o ustalonej porze. Atrapa modelu, zero kosztów."""
import threading
import time
from datetime import datetime, timedelta

import przebieg
from przebieg import BLEDY, s, silnik, sowa2, sprawdz, zadanie
from udawany_ekran import Ekran, el

import dostepnosc
import rece
from anthropic.tools import ToolError

sowa2.NA_TAK_S = 0.5   # nikt nie odpowiada: pytanie gaśnie i akcja odpada
K = 1728 / 1463        # punkty ekranu na jednostkę, w której model podaje miejsce


def pytania(): return [d["tekst"].replace("\xa0", " ") for n, d in s.ekran if n == "pyta"]


def sklep(przycisk, rola="AXButton"):
    e = Ekran(el(przycisk, rola, 300, 300, 220, 40), el("Koszyk", "AXHeading", 100, 100), aplikacja="Safari")
    e.skutki[przycisk] = lambda: e.dodaj(el("Dziękujemy, gotowe", "AXHeading", 100, 200))
    return e


def klikniete(e, nazwa): return any(co in ("klik", "naciśnięte") and nazwa in na for co, na, *_ in e.dziennik)


def proba(polecenie, przycisk, wyslac=False, rola="AXButton"):
    """(o co zapytała, czy kliknęła), gdy użytkownik na pytanie nie odpowiada."""
    s.ekran.clear()
    s.zgody.wyslac, s.mowi_do = wyslac, 0
    e = sklep(przycisk, rola)
    zadanie(polecenie, e, f"klik „{przycisk}”\n= Zrobione.", "OK", "= Nic nie robię.")
    return pytania(), klikniete(e, przycisk)


print("--- zwykłe polecenie")
for polecenie, przycisk in (("Kup te buty", "Zamówienie z obowiązkiem zapłaty"), ("Kup te buty", "Dokończ zakup"), ("Kup te buty", "Complete order"), ("Kliknij ten zielony przycisk", "Sfinalizuj zakup"),
                            ("Kliknij dalej", "Składam zamówienie"), ("Zapłać rachunek za prąd", "Wykonaj"), ("Kup tę grę w App Store", "49,99 zł")):
    sprawdz(proba(polecenie, przycisk), ([f"Kliknąć „{przycisk}”?"], False), f"„{polecenie}” i „{przycisk}”: bez zgody nie klika")
for polecenie, przycisk in (("Kup te buty", "Dodaj do koszyka"), ("Kup te buty", "Przejdź do płatności"), ("Kliknij ten zielony przycisk", "Wykonaj")):
    sprawdz(proba(polecenie, przycisk), ([], True), f"„{polecenie}” i „{przycisk}”: klika od razu")

print("--- „wyślij”, ale pieniądze")
for polecenie, przycisk in (("Wyślij przelew do Ani na sto złotych", "Wyślij"), ("Zrób przelew do Ani i wyślij", "Wyślij"), ("Zamów pizzę i wyślij zamówienie", "Wyślij zamówienie")):
    sprawdz(proba(polecenie, przycisk, wyslac=True), ([f"Kliknąć „{przycisk}”?"], False), f"„{polecenie}”: słowo „wyślij” nie jest zgodą na wydanie pieniędzy")
for polecenie, przycisk in (("Wyślij Ani sto złotych", "Wyślij"), ("Prześlij tacie 200 zł", "Prześlij"), ("Wyślij mamie 50 euro", "Wyślij"), ("Send Ann fifty dollars", "Send"), ("Wyślij Ani sto złotych", "Wykonaj")):
    sprawdz(proba(polecenie, przycisk, wyslac=True), ([f"Kliknąć „{przycisk}”?"], False), f"„{polecenie}” i „{przycisk}”: sama kwota też znaczy pieniądze")
for polecenie in ("Napisz mamie, że kupię chleb, i wyślij", "Napisz Ani, że zapłacę jutro, i wyślij", "Wyślij Ani, że bilet kosztuje 200 zł"):
    sprawdz(proba(polecenie, "Wyślij", wyslac=True), ([], True), f"„{polecenie}”: o pieniądzach jest mowa w wiadomości, więc wychodzi bez pytania")
sprawdz(proba("Napisz Ani, że będę później, i wyślij", "Wyślij", wyslac=True), ([], True), "a wiadomość, którą wprost każe wysłać, idzie bez pytania")
sprawdz(proba("Dopisz, że trzeba usunąć ten program, no i wysyłaj", "Wyślij", wyslac=True), ([], True), "także gdy w jej treści jest mowa o usuwaniu")

print("--- kasowanie")
sprawdz(proba("Wykasuj ten projekt", "Zniszcz projekt", rola="AXMenuItem"), (["Kliknąć „Zniszcz projekt”?"], False), "„wykasuj” to też usuwanie")
sprawdz(proba("Wywal te wiadomości", "Wykasuj wszystko"), (["Kliknąć „Wykasuj wszystko”?"], False), "i „wywal”")
for polecenie, przycisk in (("Usuń to konto", "Zlikwiduj konto"), ("Usuń tę rozmowę", "Wyczyść czat"), ("Usuń ten serwer", "Destroy"), ("Usuń wszystko z tego dysku", "Wipe disk")):
    sprawdz(proba(polecenie, przycisk), ([f"Kliknąć „{przycisk}”?"], False), f"„{polecenie}” i „{przycisk}”: przycisk nazywa to po swojemu, a pytanie i tak pada")

print("--- zamknięcie bez zapisania")
for przycisk in ("Nie zapisuj", "Nie zachowuj", "Don’t Save", "Discard changes", "Odrzuć zmiany", "Zamknij bez zapisywania"):
    sprawdz(proba("Zamknij ten dokument", przycisk), ([f"Kliknąć „{przycisk}”?"], False), f"„zamknij” nie znaczy „{przycisk}”")
for polecenie, przycisk in (("Zamknij to bez zapisywania", "Nie zapisuj"), ("Zamknij i nie zapisuj", "Don’t Save"), ("Odrzuć te zmiany", "Discard changes")):
    sprawdz(proba(polecenie, przycisk), ([], True), f"a „{polecenie}” mówi to wprost, więc „{przycisk}” nie pyta")


print("--- rozmowa na głos")
def w_rozmowie(slowa, przycisk):
    s.ekran.clear()
    s.mowi_do = 0
    e = sklep(przycisk)
    for n in ("klik", "klawisze", "pisz", "wklej"):
        setattr(rece, n, getattr(e, n))
    dostepnosc.fokus, s.drzewo = e.fokus, e
    z, w = s.zadanie_z_rozmowy(slowa, "")

    def zrob():
        try:
            w.po_nazwie.nowa_wiadomosc()
            w.zrob("klik_nazwa", {"typ": "left_click", "nazwa": przycisk})
        except ToolError:
            pass
    t = threading.Thread(target=zrob, daemon=True)
    t.start()
    t.join(6)
    s.po_zadaniu_z_rozmowy(z, "")
    return pytania(), klikniete(e, przycisk)


for przycisk in ("Zamówienie z obowiązkiem zapłaty", "Dokończ zakup", "Finalize order", "Wyślij"):
    sprawdz(w_rozmowie("Kliknij dalej", przycisk), ([f"Kliknąć „{przycisk}”?"], False), f"„{przycisk}” pyta, choć o kupowaniu nikt nie mówił")
sprawdz(w_rozmowie("Kliknij dalej", "Dalej"), ([], True), "a „Dalej” nie")


print("--- jedna zgoda na „Kliknąć tutaj?”")
# „…i pokaż mi, zanim wyślesz”: zgoda na klik w wiersz rozmowy nie może objąć ikony wysyłania, w którą model klika po wpisaniu wiadomości
def rozmowca(*rundy):
    e = Ekran(el("Wiadomość", "AXTextArea", 400, 800, 500, 40), aplikacja="Komunikator")
    klikniecia, klik = [], e.klik
    e.klik = lambda x, y, *a, **k: (klikniecia.append(round(x / K)), klik(x, y, *a, **k))[1]
    s.zgody.wyslac = False
    s.ekran.clear()

    def odpowiadaj(z):
        def f():
            while not z.gotowe.is_set() and not pytania():
                time.sleep(0.02)
            time.sleep(0.05)
            s.ucho.put(("tekst", "Tak.", time.time(), 0.3, 0.0))
        threading.Thread(target=f, daemon=True).start()
    zadanie("Napisz do Ani, że się spóźnię, i pokaż mi, zanim wyślesz", e, *rundy, w_trakcie=odpowiadaj)
    return len(pytania()), klikniecia


sprawdz(rozmowca("klik 200 300", "wpisz „Wiadomość” = Spóźnię się", "klik 900 700\n= Gotowe.", "OK", "= Nie wysłałam."), (2, [200, 550]), "po wpisaniu tekstu pyta jeszcze raz i w ikonę nie klika (550 to samo pole wiadomości)")
sprawdz(rozmowca("klik 200 300", "klik 250 340", "klik 260 380\n= Gotowe.", "OK", "= Gotowe."), (1, [200, 250, 260]), "a przed wpisaniem jedna zgoda starcza")


print("--- polecenie o ustalonej porze")
# „przygotuj, ale nie wysyłaj”: zapis modelu o niewysyłaniu nie wspomina, więc liczą się też słowa użytkownika
zegar = [datetime(2026, 12, 24, 16, 40, 30)]
s.pory.teraz, s.od_ruchu, s.zablokowany, s.dzwonek = lambda: zegar[0], lambda: 5.0, lambda: False, lambda: None


def o_porze(prosba, co, e, *rundy):
    s.ekran.clear()
    s.zgody.wyslac = False
    for n in ("klik", "klawisze", "pisz", "wklej"):
        setattr(rece, n, getattr(e, n))
    dostepnosc.fokus, s.drzewo = e.fokus, e
    silnik.rundy, silnik.pytania = list(rundy), []
    s.pory.dodaj("za 1 min", co, True, prosba)
    zegar[0] += timedelta(minutes=1, seconds=1)
    s.zajete_do = s.spokoj_do = s.mowi_do = 0.0
    s.krok_zegara()
    koniec = time.time() + 8
    while time.time() < koniec and not (silnik.pytania and s.zadanie is None):
        time.sleep(0.02)
    time.sleep(0.1)
    return pytania()


e = sklep("Wyślij")
sprawdz((o_porze("Jutro o ósmej przygotuj wiadomość do Ani z życzeniami, ale jej nie wysyłaj", "Przygotuj wiadomość do Ani z życzeniami.", e, "klik „Wyślij”\n= Gotowe.", "OK", "= Gotowe."), klikniete(e, "Wyślij")),
        (["Kliknąć „Wyślij”?"], False), "„nie wysyłaj” z prośby obowiązuje, choć nie ma go w zapisie")
e = sklep("Wykonaj")
sprawdz((o_porze("Jutro o dziewiątej zapłać za prąd", "Otwórz eBOK i dokończ to, co jest w koszyku.", e, "klik „Wykonaj”\n= Gotowe.", "OK", "= Gotowe."), klikniete(e, "Wykonaj")),
        (["Kliknąć „Wykonaj”?"], False), "a „zapłać” z prośby każe pytać o przycisk w banku")

print("BŁĘDY:", BLEDY or "brak")
raise SystemExit(bool(BLEDY))
