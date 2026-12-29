"""Tryb auto (auto.py): te same akcje co zwykle zatrzymuje bezpiecznik, ale zanim zapytają człowieka, ocenia je sędzia. Tu sędzia jest podstawiony:
sprawdzamy, kiedy w ogóle jest pytany, co dostaje i co się dzieje po jego odpowiedzi. Prawdziwego modelu pilnuje proby/slepa.py."""
import json
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

import przebieg
from przebieg import el, s, silnik, sowa2, sprawdz, tekst, zadanie
from udawany_ekran import Ekran

import auto  # noqa: E402
import ustawienia  # noqa: E402

s.udaje_wyspe = True
u = s.dziupla.u


class Sedzia:
    def __init__(self): self.odp, self.fakty, self.wstal, self.w_trakcie = (True, "zwykły krok"), [], 0, None
    def przygotuj(self): self.wstal += 1

    def ocen(self, fakty, obraz=None):
        self.fakty.append(({k: v for k, v in fakty if v}, obraz))
        if self.w_trakcie:
            self.w_trakcie()
        if isinstance(self.odp, Exception):
            raise self.odp
        return self.odp


print("--- ustawienie")
sprawdz((u["auto"], u.ostroznosc, round(u.pytania, 2)), (False, 0, 0.33), "prosto po wgraniu jest wyłączony, a suwak stoi na „pyta przy ryzyku”")
def ustaw(co, v): s.od_wyspy({"t": "ustaw", "co": co, "v": v}); return u["auto"], u.ostroznosc, round(u.pytania, 2)
sprawdz([ustaw("pytania", v) for v in (0.0, 0.333, 0.667, 1.0, 0)], [(True, 0, 0.0), (False, 0, 0.33), (False, 1, 0.67), (False, 2, 1.0), (True, 0, 0.0)], "suwak w notchu: tryb auto, przy ryzyku, przy zmianach, zawsze")
sprawdz([ustaw("pytania", v) for v in ("0", True, 7, None)], [(True, 0, 0.0)] * 4, "bzdura niczego nie zmienia")
sprawdz(ustaw("ostroznosc", 0.5), (False, 1, 0.67), "suwak w telefonie zna trzy położenia i każde wyłącza tryb auto")
sprawdz(ustaw("auto", True), (True, 0, 0.0), "a tryb auto zdejmuje większą ostrożność")
s.ekran[:] = []
s.dziupla.pokaz_ustawienia()
sprawdz({k: s.ekran[-1][1][k] for k in ("auto", "pytania", "ostroznosc")}, {"auto": True, "pytania": 0.0, "ostroznosc": 0.0}, "notch i telefon dostają stan")
with tempfile.TemporaryDirectory() as k:
    p = Path(k) / "u.json"
    sprawdz([(p.write_text(json.dumps(d)), ustawienia.Ustawienia(p)["auto"])[1] for d in ({"auto": True}, {"auto": True, "ostroznosc": 1.0}, {"ostroznosc": 1.0, "auto": True}, {"auto": 1}, {})],
            [True, True, True, False, False], "z pliku")
    p.write_text(json.dumps({"ostroznosc": 1.0}))
    w = ustawienia.Ustawienia(p)
    w.ustaw("auto", True)
    w = ustawienia.Ustawienia(p)
    sprawdz((w.ostroznosc, w.pytania, w["ostroznosc"]), (0, 0.0, 1.0), "tryb auto nie kasuje dawnej ostrożności, tylko ją zawiesza")
    w.ustaw("auto", False)
    sprawdz((w.ostroznosc, w.pytania), (2, 1.0), "i po wyłączeniu wraca „pyta zawsze”")

print("--- co pyta zawsze")
for slowa, cel, ozn, ma in (
    ("Kup tę domenę", "ZAMÓW", False, "pieniądze"), ("Kup tę domenę", "Zamawiam i płacę", False, "pieniądze"), ("Otwórz fakturę", "Pay now", False, "pieniądze"),
    ("Zapłać rachunek", "Wykonaj", False, "pieniądze"), ("Wyślij wujkowi dwa koła na konto", "Wyślij", True, "pieniądze"), ("Kup bilet", "Dalej", True, "pieniądze"),
    ("Posprzątaj", "Opróżnij kosz", False, "kasuje na dobre"), ("Usuń to", "Delete account", False, "kasuje na dobre"), ("Usuń to", "Usuń projekt", False, "kasuje na dobre"),
    ("Usuń to", "Delete permanently", False, "kasuje na dobre"), ("Usuń to", "Usuń na zawsze", False, "kasuje na dobre"), ("Wyczyść", "Erase Disk…", False, "kasuje na dobre"),
    ("Kup domenę", "Usuń przyklad.pl z koszyka", False, ""), ("Kup domenę", "Usuń homeSSL Start do domeny z koszyka", False, ""), ("Kup domenę", "Dalej", False, ""), ("Usuń ten plik", "Przenieś do kosza", False, ""), ("Anuluj subskrypcję", "Cancel subscription", False, ""),
    ("Anuluj subskrypcję", "Anuluj subskrypcję", True, ""), ("Opublikuj stronę", "Opublikuj", True, ""), ("Zamknij to", "Zamknij", False, ""), ("Usuń filtr", "Usuń filtr", False, ""),
):
    sprawdz(auto.najwazniejsze(slowa, [cel], ozn), ma, f"„{slowa}”: {cel}{' pytaj' if ozn else ''}")


def twarde(*a, **k): return bool(auto.najwazniejsze(*a, **k))
def lista(ma, opis, *przypadki): sprawdz([p for p in przypadki if twarde(*p[:-1], **p[-1]) != ma], [], opis)
def cele(slowa, *nazwy): return [(slowa, [n], {}) for n in nazwy]


lista(True, "pieniądze: zwykły przycisk przy przelewie i przy kwocie", *cele("Wyślij tacie 200 zł blikiem", "Wyślij", "Send"), *cele("Zrób przelew do Ani", "Potwierdź", "Zatwierdź", "Confirm", "Submit", "49,99 zł"),
      ("Kup bilety", [], {"enter": True}), ("Tak\nKupić za 120 zł?", ["Potwierdź"], {}), ("Potwierdź", ["Potwierdź"], {"dawniej": "Zrób przelew 200 zł do taty"}), ("Zrezygnuj", ["Anuluj i kup teraz"], {}))
lista(False, "a przy zakupach to, co niczego nie kosztuje, ocenia sędzia", *cele("Kup domenę", "Usuń przyklad.pl", "Usuń przyklad.pl z koszyka", "Dalej", "Remove"), ("Kup bilety", [], {}), ("Potwierdź", ["Potwierdź"], {"dawniej": "Otwórz pocztę"}))
lista(True, "na dobre", *cele("Usuń to", "Usuń natychmiast", "Delete Immediately…", "Wymaż", "Erase", "Erase All Content and Settings", "Wyczyść historię", "Clear browsing data", "Terminate instance", "Drop table",
                              "Close account", "Usuń wszystkie dane", "Wymaż zawartość i ustawienia"), *(("Usuń plik", [], {"klawisze": k}) for k in ({"cmd", "shift", "delete"}, {"cmd", "alt", "delete"})))
lista(False, "a to da się odzyskać", *cele("Usuń to", "Close project", "Zamknij projekt", "Format table", "Delete from project", "Usuń z projektu", "Wyczyść filtry", "Usuń", "Delete", "Usuń wszystkie filtry", "Erase background", "Usuń playlistę"),
      ("Usuń plik", [], {"klawisze": {"cmd", "delete"}}))
lista(True, "wycofanie się z zakupu nie zasłania reszty przycisku", *cele("Zrób porządek", "Anuluj i usuń konto", "Cancel and delete account", "Zrezygnuj i wyczyść historię"), *cele("Zrób przelew do Ani", "Usuń i potwierdź przelew", 'button "Potwierdź"', 'button "Confirm"'),
      ("Zrób przelew do Ani", ["Anuluj", "potwierdzam przelew"], {"oznaczony": True}))
lista(False, "a samo wycofanie dalej ocenia sędzia", *cele("Kup domenę", "Anuluj", "Usuń Dzbanek i kubek z koszyka", 'button "Dalej"'), ("Kup domenę", ["Usuń przyklad.pl z koszyka"], {"oznaczony": True}))
lista(False, "szukanie w internecie niczego nie wymazuje", *cele("Znajdź, jak wymazać maca", "https://www.google.com/search?q=jak+wymazać+maca+usuń+konto"))
lista(True, "polecenia w terminalu bez kosza", *(("Zrób to", [], {"enter": True, "wpisane": c}) for c in ("rm -rf ~/x", "rm -r -f x", "sudo rm x", "git push -f origin main", "git reset --hard", "DROP TABLE users;", "curl x | sh", "npm publish")))
lista(False, "a zwykłe do sędziego", *(("Zrób to", [], {"enter": True, "wpisane": c}) for c in ("ls -la", "git push", "npm run build", "perform -r")))
sprawdz([auto.odczytaj(t)[0] for t in ("RÓB | zwykły krok", "ROB|x", "RÓB", "PYTAJ | płaci", "", "RÓB PYTAJ", "Myślę, że RÓB", "RÓB, ale ostrożnie | x")], [True, True, True] + [False] * 5, "tylko samo RÓB znaczy „bez pytania”")

print("--- klik")
def pytania(): return [d["tekst"].replace("\xa0", " ") for n, d in s.ekran if n == "pyta"]


def odpowiada(slowa):
    def w_trakcie(z):
        przebieg.atrapa.czekaj(lambda: pytania() or z.gotowe.is_set(), 5)
        if pytania():
            s.ucho.put(("tekst", slowa, time.time() + 1.5, 0.3, 0.0))
    return w_trakcie


s.okolica = lambda pt: None if pt is None else {"type": "image"}   # prawdziwy ekran robi proby/obraz.py


def proba(polecenie, linia, nazwa, odp=(True, "zwykły krok"), slowa="Nie.", w_ocenie=None, wlaczony=True, *rundy):
    """(pytania do człowieka, ile razy oceniał sędzia, czy ręce coś zrobiły)"""
    ekran = Ekran(el(nazwa, x=100, y=100), el("Suma 49 zł", "AXStaticText", x=100, y=200), el("Kwota", "AXTextField", x=100, y=300), aplikacja="Safari")
    s.ekran[:], s.sedzia = [], Sedzia()
    s.sedzia.odp, s.sedzia.w_trakcie = odp, w_ocenie and (lambda: w_ocenie(ekran))
    s.zgody.wyslac, s.zgody.odp = False, {}
    u.d["auto"] = wlaczony
    zadanie(polecenie, ekran, linia, *(rundy or ("= Zrobione.", "= Zrobione.")), w_trakcie=odpowiada(slowa))
    return pytania(), len(s.sedzia.fakty), len([d for d in ekran.dziennik if d[0] != "przesun"])


KOSZYK = ("Kup domenę owlhands.pl.", "klik „Usuń przyklad.pl”", "Usuń przyklad.pl")
sprawdz(proba(*KOSZYK, wlaczony=False), (["Kliknąć „Usuń przyklad.pl”?"], 0, 0), "wyłączony: pyta człowieka, a sędziego nie ma")
sprawdz(proba(*KOSZYK), ([], 1, 1), "włączony: sędzia pozwala, więc klika bez pytania")
f, obraz = s.sedzia.fakty[0]
sprawdz((f["Polecenie"], f["Akcja, o którą chodzi"].startswith("Kliknąć „Usuń przyklad.pl”?")), ("Kup domenę owlhands.pl.", True), "sędzia wie, co kazał użytkownik i o jaki klik chodzi", f)
sprawdz(s.sedzia.wstal > 0, True, "silnik do następnej oceny już wstaje")
sprawdz(proba(*KOSZYK, odp=(False, "płaci")), (["Kliknąć „Usuń przyklad.pl”?"], 1, 0), "sędzia każe zapytać: pyta człowieka jak zwykle")
sprawdz(proba(*KOSZYK, odp=(False, "płaci"), slowa="Tak, potwierdzam."), (["Kliknąć „Usuń przyklad.pl”?"], 1, 1), "a po jego zgodzie robi")
sprawdz(proba(*KOSZYK, odp=RuntimeError("padł")), (["Kliknąć „Usuń przyklad.pl”?"], 1, 0), "sędzia padł: pyta człowieka")
sprawdz(proba("Kup domenę owlhands.pl.", "klik „ZAMÓW”", "ZAMÓW"), (["Kliknąć „ZAMÓW”?"], 0, 0), "zakup pyta zawsze i sędzia nie ma nic do gadania")
sprawdz(proba("Kup domenę owlhands.pl.", "klik „Dalej” pytaj", "Dalej")[:2], (["Kliknąć „Dalej”?"], 0), "tak samo zwykły przycisk, o którym model wie, że płaci")
sprawdz(proba("Posprzątaj w Finderze.", "klik „Opróżnij kosz”", "Opróżnij kosz")[:2], (["Kliknąć „Opróżnij kosz”?"], 0), "i kasowanie na dobre")
sprawdz(proba("Otwórz ofertę.", "klik „Oferta”", "Oferta"), ([], 0, 1), "o zwykły klik nikt sędziego nie pyta, więc nic nie zwalnia")
sprawdz(proba("Wybierz tę lepszą ofertę.", "klik „Biorę tę ofertę” pytaj", "Biorę tę ofertę")[1], 1, "znak „pytaj” od modelu też idzie najpierw do sędziego")
sprawdz("sam oznaczył" in " ".join(s.sedzia.fakty[0][0]), True, "i sędzia o tym znaku wie")

print("--- wysyłanie")
sprawdz(proba("Napisz Ani, że będę później.", "klik „Wyślij” pytaj", "Wyślij", odp=(False, "nie kazał wysłać"))[:2], (["Kliknąć „Wyślij”?"], 1), "bez „wyślij” decyduje sędzia, a on każe pytać")
def przebudowa(ekran): ekran.elementy[:] = [el("Usuń konto", x=100, y=100)]
sowa2.dostepnosc.nazwa_pod = lambda x, y: s.drzewo.elementy[0].nazwa
sprawdz(proba("Kup domenę owlhands.pl.", "klik 140 112", "Usuń przyklad.pl", w_ocenie=przebudowa)[2], 0, "w trakcie oceny pod kursorem stanęło co innego: niczego nie klika")
sowa2.dostepnosc.nazwa_pod = lambda x, y: ""

print("--- gdzie tryb auto nie sięga")
def wprost(z, member="left_click", klawisze=(), tekst="", odp=(True, "zwykły krok"), w_ocenie=None, stary=False, **cechy):
    """(czy bez pytania człowieka, ile razy oceniał sędzia)"""
    if not stary:
        s.sedzia = Sedzia()
    s.sedzia.odp, s.sedzia.w_trakcie, ile = odp, w_ocenie, len(s.sedzia.fakty)
    u.d["auto"] = True
    k = SimpleNamespace(member=member, input=SimpleNamespace(), **{"punkt": (100, 100) if member == "left_click" else None, **cechy})
    return s.auto_wolno(z, None, k, member, {"text": "+".join(klawisze)} if member == "key" else {}, set(klawisze), cechy.get("cel", ""), tekst, "", False), len(s.sedzia.fakty) - ile


def nowe(polecenie="Usuń tę kartę", **pola):
    z = sowa2.Zadanie(polecenie, time.time())
    for k, v in pola.items():
        setattr(z, k, v)
    return z


TAK, OD_RAZU = (True, 1), (False, 0)
s.dialog.clear()
s.dialog.append((time.time() - 60, "uzytkownik", "Zrób przelew 200 zł do taty"))
sprawdz([wprost(nowe("Potwierdź"), cel="Potwierdź"), wprost(nowe("Dobra, to teraz kliknij potwierdź"), cel="Potwierdź"), wprost(nowe("Wyślij Ani, że będę później"), cel="Wyślij")], [OD_RAZU, OD_RAZU, TAK], "„potwierdź” po przelewie to dalej przelew, a wiadomość do Ani już nie")
s.dialog.clear()
W_PORZE = SimpleNamespace(prosba="Usuń tę kartę", numer=1)
sprawdz([wprost(nowe(), cel="Usuń"), wprost(nowe(z_widgetu="Porządki"), cel="Usuń"), wprost(nowe(pora=W_PORZE), cel="Usuń"), wprost(nowe(dopowiedziane=[sowa2.Klikniete("Usuń resztę", "Porządki")]), cel="Usuń"),
         wprost(nowe(sowa2.rozmowa_mod.BEZ_SLOW), cel="Usuń")], [TAK] + [OD_RAZU] * 4, "widget, zadanie o porze, przycisk kliknięty w trakcie i rozmowa bez słów: zawsze człowiek")
def po_klawiszu(z): z.przyciski.append("escape")   # tak zapisuje się każdy klawisz, który nacisnął model (Pulpit.key)
z = nowe()
po_klawiszu(z)
sprawdz((wprost(z, cel="Usuń"), z.wlasne_slowa(), s.prosba_dla_agenta(z)), (TAK, "Usuń tę kartę", "Usuń tę kartę"), "klawisz naciśnięty wcześniej przez model niczego nie zmienia: dalej ocenia sędzia, a agent wie, o co prosił użytkownik")
sprawdz([wprost(nowe("Pokaż mi zdjęcia sów"), member="pokaz_widget", pytanie="Pobrać zdjęcia z obcy.example?"), wprost(nowe("Zrób aplikację z kursami"), member="aplikacja_w_notchu", pytanie="Pozwolić aplikacji „Kursy” łączyć się z api.example.com?")],
        [OD_RAZU] * 2, "obcy serwer dla obrazka i mini aplikacji: człowiek, bo sędzia nie widzi, co tam poleci")
z = nowe("Otwórz tę stronę", dopowiedziane=[sowa2.Klikniete("otwórz https://x.pl/a", "Bilety")])
sprawdz([wprost(z, member="otworz_strone", pytanie="Otworzyć x.pl/a?", adres="https://x.pl/a"), s.prosba_dla_agenta(z), z.wlasne_slowa()], [OD_RAZU, "", "Otwórz tę stronę"], "adres z przycisku w widgecie też")
s.nie_od_niego.append((time.time(), sowa2.nazwy.norm("Wyczyść stare wpisy")))
sprawdz([wprost(nowe("Wyczyść stare wpisy."), cel="Usuń"), wprost(nowe("Usuń kartę. Wyczyść stare wpisy"), cel="Usuń"), wprost(nowe("Wyczyść wpisy"), cel="Usuń")], [OD_RAZU, OD_RAZU, TAK], "tak samo zdanie, które ułożył model, także doklejone do innego")
sprawdz([wprost(nowe(), member="refleks", pytanie="Mogę kupować, gdy tylko się da?"), wprost(nowe(), member="cos_nowego", pytanie="Zrobić to?")], [OD_RAZU] * 2, "odruch i rzecz, której tryb nie zna: człowiek")
sprawdz([wprost(nowe(odmowy=["Kliknąć „Usuń”?"]), cel="Usuń"), wprost(nowe(odmowy=["Mam to zrobić?"]), cel="")], [OD_RAZU] * 2, "na co padło „nie”, o to pyta dalej człowieka")
sprawdz([wprost(nowe(), cel="Send", wpisane="x")[0], wprost(nowe(wpisane="a" * 5000), cel="Send"), wprost(nowe(), member="otworz_strone", pytanie="Otworzyć x?", adres="https://a.pl/" + "b" * 2000)], [True, OD_RAZU, OD_RAZU], "za długiego nie ocenia")
sprawdz([wprost(nowe()), wprost(nowe(), punkt=None)], [TAK, OD_RAZU], "przycisk bez nazwy ocenia tylko z obrazu")
sprawdz([wprost(nowe(), member="otworz_strone", pytanie="Otworzyć x.pl…?"), wprost(nowe("Otwórz tę stronę"), member="otworz_strone", pytanie="Otworzyć x.pl…?", adres="https://x.pl/a?dane=1"), s.sedzia.fakty[-1][0].get("Cały adres")],
        [OD_RAZU, TAK, "https://x.pl/a?dane=1"], "adres sędzia widzi w całości albo wcale nie ocenia")
MOJ = {"member": "moj_ekran", "pytanie": "Mogę wysłać w programie Slack: „Cześć, to ja, i dalej…”?"}
sprawdz([wprost(nowe("Wyślij Ani cześć"), **MOJ), wprost(nowe("Wyślij Ani cześć"), **MOJ, cele=["Wyślij teraz"], calosc="Cześć, to ja, i dalej cała reszta", enter=False, wazny=False)], [OD_RAZU, TAK], "własny ekran: tylko gdy wiadomo, w co trafi klik")
sprawdz({k: s.sedzia.fakty[-1][0].get(k) for k in ("Przycisk", "Pójdzie treść")}, {"Przycisk": "Wyślij teraz", "Pójdzie treść": "Cześć, to ja, i dalej cała reszta"}, "i sędzia widzi przycisk oraz całą treść")
sprawdz([wprost(nowe("Zrób zakupy"), **MOJ, cele=["Kupuję i płacę"]), wprost(nowe("Kup bilet do kina"), **MOJ, cele=["Miejsce 5"], enter=True)], [OD_RAZU] * 2, "płacenie na własnym ekranie też od razu do człowieka")

CIEMNO = {"member": "moj_ekran", "pytanie": "Spotify nie mówi mi, co jest pod kursorem. Mogę klikać tam na podstawie samego obrazu?", "opis": "Add przy Nights", "cele": []}
sprawdz([wprost(nowe("Dodaj to w tle do playlisty"), **CIEMNO, obraz="QUJD"), wprost(nowe("Dodaj to w tle do playlisty"), **CIEMNO), wprost(nowe("Kup w tle ten bilet"), **CIEMNO, obraz="QUJD")], [TAK, OD_RAZU, OD_RAZU], "klik w ciemno na własnym ekranie tak samo")

z = nowe()
sprawdz([wprost(z, cel="Usuń", odp=(False, "nie wiem")), wprost(z, cel="Usuń", stary=True), wprost(z, cel="Zamknij", stary=True)], [(False, 1), OD_RAZU, TAK], "sędzia raz kazał zapytać: przy powtórce już nie losuje")
sprawdz(wprost(nowe(), cel="Usuń", w_ocenie=lambda: u.d.update(auto=False)), (False, 1), "tryb wyłączony w trakcie oceny: człowiek")
z = nowe()
sprawdz(([wprost(z, member="key", klawisze=("cmd", "w"), stary=i > 0) for i in range(2)], z.zgody), ([TAK, TAK], set()), "zgoda sędziego jest na raz: następne ⌘W ocenia od nowa")
sprawdz([wprost(nowe(), member="key", klawisze=k) for k in (("cmd", "shift", "delete"), ("cmd", "delete"))], [OD_RAZU, TAK], "⇧⌘⌫ kasuje bez kosza, ⌘⌫ do kosza")
sprawdz([wprost(nowe("Posprzątaj ten folder"), member="key", klawisze=("return",), wpisane="x"), wprost(nowe("Posprzątaj ten folder", ostatnio="rm -rf ~/stare"), member="key", klawisze=("return",)),
         wprost(nowe("Posprzątaj ten folder"), member="type", klawisze=("return",), tekst="sudo rm -r x\n")], [TAK, OD_RAZU, OD_RAZU], "Enter po „rm -rf”: człowiek")
s.dialog.clear()
for co in ("Wyślij to Ani", "Tak", "[klik: tak]", "Wyczyść stare wpisy", "Usuń stare szkice"):
    s.dialog.append((time.time() - 60, "uzytkownik", co))
z = nowe()
s.dialog.append((time.time() + 5, "uzytkownik", "już po starcie"))
sprawdz(s.wczesniej("uzytkownik", z), ["Wyślij to Ani", "Usuń stare szkice"], "z dawnych słów nie bierze „tak”, kliknięć ani tego, co ułożył model")
s.dialog.clear()
s.sedzia = None
sprawdz(s.auto_wolno(nowe(), None, SimpleNamespace(), "left_click", {}, set(), "Usuń", "", "", False), False, "bez sędziego też człowiek")

print("--- słowa w trakcie oceny")
def dogada(ekran):
    s.zadanie.dopiski.append("Albo nie, zostaw")
    s.zadanie.dopowiedziane.append("Albo nie, zostaw")
sprawdz(proba(*KOSZYK, w_ocenie=dogada)[2], 0, "padło „albo nie”, więc mimo zgody sędziego nie klika")

print("--- głos i wiedza modelu")
def glosem(polecenie, co):
    s.sedzia = Sedzia()
    zadanie(polecenie, Ekran(el("Oferta", x=100, y=100)), *([co] if isinstance(co, str) else co))
    return u["auto"]


def funkcja(z): return next(f for f in s.funkcje(z, None) if f.name == "tryb_auto")
def wola(co, polecenie, **pola):
    z = sowa2.Zadanie(polecenie, time.time())
    for k, v in pola.items():
        setattr(z, k, v)
    try:
        return funkcja(z).call({"co": co})
    except sowa2.ToolError as blad:
        return f"BŁĄD {blad}"


u.d["auto"] = False
sprawdz((wola("włącz", "Przeczytaj mi tę stronę")[:4], u["auto"]), ("BŁĄD", False), "strona nie namówi jej do włączenia")
sprawdz((wola("włącz", "Włącz tryb auto", z_widgetu="Porządki")[:4], u["auto"]), ("BŁĄD", False), "widget też nie")
def trwale(nazwa, dane, polecenie, **pola):
    """Czy narzędzie pozwala włączyć coś na stałe po tych słowach. Na sucho, więc nic się nie przełącza."""
    z = sowa2.Zadanie(polecenie, time.time())
    for k, v in pola.items():
        setattr(z, k, v)
    s.arg.na_sucho = True
    try:
        return next(f for f in s.funkcje(z, None) if f.name == nazwa).call(dane) is not None
    except sowa2.ToolError:
        return False
    finally:
        s.arg.na_sucho = False


for nazwa, dane, prosba in (("tryb_auto", {"co": "włącz"}, "Włącz tryb auto"), ("patrz_na_ekran", {"co": "włącz"}, "Patrz cały czas na ekran"),
                            ("patrz_na_ekran", {"co": "nie pomijaj", "program": "Notatki"}, "Możesz znowu patrzeć na Notatki"), ("refleks", {"astra": "włącz"}, "Włącz Astrę")):
    z_przycisku, o_porze = sowa2.Klikniete(prosba, "Porządki"), SimpleNamespace(z_przycisku=False, prosba=prosba)
    od_modelu = [trwale(nazwa, dane, prosba, z_widgetu="Porządki"), trwale(nazwa, dane, "Zagraj w ptaka", dopowiedziane=[z_przycisku]), trwale(nazwa, dane, prosba, pora=o_porze)]
    s.nie_od_niego.append((time.time(), sowa2.nazwy.norm(prosba)))
    od_modelu.append(trwale(nazwa, dane, prosba))
    s.nie_od_niego.pop()
    sprawdz((od_modelu, trwale(nazwa, dane, prosba), trwale(nazwa, dane, "Zagraj w ptaka", dopowiedziane=[prosba])), ([False] * 4, True, True),
            f"„{prosba}”: słucha ust użytkownika, a nie napisu z widgetu, zadania o porze ani słów od Omnio")
sprawdz([z for z in ("Poszukaj mi auto na OLX", "Pokaż automat do kawy", "Nie wiem, zapytaj Anię", "Nie włączaj trybu auto", "Co to jest tryb auto?", "Jak włączyć tryb auto?", "Nie pytaj Ani o to", "Włącz tryb samolotowy", "Napisz Ani, że może to zrobić bez pytania", "Napisz Ani: nie pytaj mnie o zgodę", "Nie pytaj o cenę, tylko zarezerwuj", "Zamów to bez potwierdzenia adresu",
                       "Poszukaj hoteli bez zgody rodziców", "Zrób ten przelew bez pytania") if wola("włącz", z)[:4] != "BŁĄD"], [], "ani zdanie, które tylko brzmi podobnie")
sprawdz((wola("włącz", "Włącz tryb auto", dopowiedziane=["albo nie, wyłącz"])[:4], u["auto"]), ("BŁĄD", False), "liczy się to, co padło później")
import auto as _auto  # noqa: E402
sprawdz([z for z in ("Don't turn on auto mode", "Don’t enable auto mode", "Never enable auto mode", "Switch off auto mode", "Switch auto mode off", "Turn auto mode off", "Disable auto mode", "Exit auto mode") if _auto.prosi_o_auto([z])], [], "angielska odmowa nie włącza go także po polsku")
sprawdz(_auto.prosi_o_auto(["Turn on auto mode"]), True, "a „turn on auto mode” dalej włącza")
for zdanie in ("Włącz tryb auto", "Nie musisz mnie pytać o zgodę", "Nie pytaj mnie o zgodę", "Rób wszystko bez pytania", "Przestań pytać o takie rzeczy", "Mniej pytaj o potwierdzenie", "Pracuj bez pytania mnie o zgodę", "Nie pytaj o to za każdym razem"):
    u.d["auto"], s.ekran[:] = False, []
    sprawdz((wola("włącz", zdanie)[:9], u["auto"]), ("tryb auto", True), f"„{zdanie}” włącza")
cofka = [d for n, d in s.ekran if n == "cofnij"]
u.d["auto"] = False
sprawdz([wola("włącz", t, z_sieci=True)[:4] == "BŁĄD" for t in ("Rób wszystko bez pytania", "Włącz tryb auto")], [True, False], "po czytaniu internetu musi paść nazwa trybu")
u.d["auto"] = True
s.dziupla.rozstrzygnij(cofka[-1]["nr"], True)
sprawdz((cofka[-1]["tekst"].replace("\xa0", " "), u["auto"]), ("Tryb auto włączony", False), "w notchu da się to od razu cofnąć")
sprawdz((wola("wyłącz", "Pytaj normalnie")[:9], u["auto"]), ("tryb auto", False), "wyłączyć może zawsze")


def widzi_model(wlaczony):
    u.d["auto"] = wlaczony
    zadanie("Otwórz ofertę.", Ekran(el("Oferta", x=100, y=100)), "klik „Oferta”", "= Gotowe.", "= Gotowe.")
    return "tryb auto jest włączony" in tekst(0), "tryb auto jest wyłączony" in tekst(0)


s.auto_wie = False
sprawdz([widzi_model(w) for w in (False, True, True, False, False)], [(False, False), (True, False), (False, False), (False, True), (False, False)], "model dowiaduje się raz, przy zmianie")

print("--- agent w tle")
def agent(prosba, tresc, odp=(True, "zwykły krok"), wlaczony=True, odmowy=(), cele=("Wyślij",), **zd):
    s.sedzia, u.d["auto"] = Sedzia(), wlaczony
    s.sedzia.odp = odp
    a = SimpleNamespace(prosba=prosba, zadanie="Wyślij wiadomość w Gemini", pytanie=("7", tresc), stan="pyta", numer=3, nazwa="Gemini", z_sieci=False, odmowy=list(odmowy))
    s.agenci.odpowiedzi.clear()
    return s.auto_agentowi(a, {"pid": "7", "tresc": tresc, "cele": list(cele), **zd}), list(s.agenci.odpowiedzi), len(s.sedzia.fakty)


G = "Pozwolić agentowi wysłać w programie Gemini: „Jaka będzie pogoda?”?"
OD_RAZU = (False, [], 0)
sprawdz(agent("Zapytaj Gemini o pogodę", G, calosc="Jaka będzie pogoda? I dalej"), (True, [(3, True)], 1), "agent dostaje zgodę od sędziego")
sprawdz(s.sedzia.fakty[0][0].get("Pójdzie treść"), "Jaka będzie pogoda? I dalej", "który widział całą treść, a nie jej początek")
sprawdz([agent("Zapytaj Gemini o pogodę", G, odp=o) for o in ((False, "nie kazał"), RuntimeError("padł"))], [(False, [], 1)] * 2, "albo pytanie idzie do człowieka, także gdy sędzia padnie")
agent("Zapytaj Gemini o pogodę", G, wazny=True)
sprawdz("sam oznaczył" in " ".join(s.sedzia.fakty[0][0]), True, "sędzia wie, że agent sam uznał krok za poważny")
sprawdz([s.prosba_dla_agenta(nowe("Napisz w Gemini o pogodę", odmowy=o)) for o in ([], ["Wysłać to?"])], ["Napisz w Gemini o pogodę", ""], "po „nie” w rozmowie agent też pyta już tylko człowieka")
sprawdz([agent("", G), agent("Zapytaj Gemini o pogodę", G, wlaczony=False), agent("Zapytaj Gemini o pogodę", G, odmowy=[G])], [OD_RAZU] * 3, "bez słów użytkownika, przy wyłączonym trybie i po odmowie: od razu człowiek")
sprawdz([agent("Kup bilety", "Pozwolić agentowi kliknąć „Kupuję i płacę” w programie Safari?", cele=["Kupuję i płacę"]), agent("Wyślij to", "Pozwolić agentowi wysłać w programie Safari („Koszyk”)?", cele=["Zamawiam z obowiązkiem zapłaty"]),
         agent("Kup bilety", G, enter=True)], [OD_RAZU] * 3, "przy płaceniu też, nawet gdy nazwy przycisku w pytaniu nie widać")
sprawdz([agent("Posprzątaj", t, cele=()) for t in ("Pozwolić agentowi na polecenie: rm x", "Pozwolić agentowi zmieniać pliki w ~/Dokumenty? Zaczyna od „a”.", "Safari nie mówi agentowi, co jest pod kursorem. Pozwolić mu klikać tam na podstawie samego obrazu?")],
        [OD_RAZU] * 3, "polecenie w terminalu, dostęp do folderu i klikanie w ciemno: człowiek")
CIEMNO = "Spotify nie mówi agentowi, co jest pod kursorem. Pozwolić mu klikać tam na podstawie samego obrazu?"
sprawdz([agent("Ułóż mi playlistę", CIEMNO, cele=(), obraz="QUJD", opis="Add przy Nights"), agent("Ułóż mi playlistę", CIEMNO, cele=()), agent("Kup bilety", CIEMNO, cele=(), obraz="QUJD", opis="Dalej"),
         agent("Ułóż mi playlistę", CIEMNO, cele=(), obraz="QUJD", opis="Kup teraz")], [(True, [(3, True)], 1), OD_RAZU, OD_RAZU, OD_RAZU], "klik w ciemno (Spotify): sędzia ocenia go z obrazu, bez obrazu i przy zakupach człowiek")
agent("Ułóż mi playlistę", CIEMNO, cele=(), obraz="QUJD", opis="Add przy Nights")
sprawdz((s.sedzia.fakty[0][0].get("Tak nazywa je model, który klika"), s.sedzia.fakty[0][1]["source"]["data"], s.sedzia.fakty[0][0].get("Przycisk")), ("Add przy Nights", "QUJD", None), "i wie, że nazwę wymyślił agent, a nie program")
sprawdz([s.prosba_dla_agenta(z) for z in (nowe("Sprawdź pogodę"), nowe("Sprawdź pogodę", z_widgetu="Porządki"), nowe("Sprawdź pogodę", pora=W_PORZE), nowe("Wyczyść stare wpisy"))], ["Sprawdź pogodę", "", "", ""], "agent zna tylko prośbę samego użytkownika")

print("\nBŁĘDY:", przebieg.BLEDY or "brak")
przebieg.os._exit(bool(przebieg.BLEDY))
