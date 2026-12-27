"""Model pisze klik „X”, a X stoi w oknie programu z tyłu: program sam wyciąga tamto okno na wierzch i klika, zamiast pytać model drugi raz.
23.12.2026 zdarzyło się to 6 razy, po 1,5-2,4 s. Tylko dokładna nazwa, tylko pierwsza akcja i nigdy nic, co wysyła, usuwa albo kosztuje."""
import os
import sys
import types

from przebieg import BLEDY, s, sowa2, sprawdz, tekst, zadanie
from udawany_ekran import Ekran, el


def proba(opis, rundy, tyl, ma_tur, ma_klik, znane=True, program="Safari"):
    front = [el("Nowa sesja")]
    ek = Ekran(*front, aplikacja="Claude")
    for e in tyl:
        e.aplikacja, e.cudzy, e.warstwa = program, True, -1
    ek.obce = list(tyl)

    def otworz(a, **k):
        for e in tyl:
            e.cudzy, e.warstwa = False, 1
        ek.elementy, ek.obce, ek.aplikacja = list(tyl), [], os.path.basename(a[-1])[:-4]
        ek.dziennik.append(("otwarte", ek.aplikacja))
    for e in tyl:
        ek.skutki[e.nazwa] = lambda n=e.nazwa: ek.usun(n)
    ek.skutki["Nowa sesja"] = lambda: ek.dodaj(el("Nowe okno", "AXStaticText", 500, 500))
    sowa2.subprocess = types.SimpleNamespace(run=otworz)
    sowa2.skroty.znajdz_aplikacje = lambda n: (n, f"/Applications/{n}.app") if znane else None
    sowa2.Sowa2.na_wierzchu = staticmethod(lambda sciezka: ek.aplikacja == os.path.basename(sciezka)[:-4])
    _, reka, tur = zadanie(opis, ek, *rundy)
    sprawdz((tur, [n for co, n in reka if co == "klik"]), (ma_tur, ma_klik), opis)
    return reka


X = lambda n="Zamknij film", x=1400, **k: el(n, x=x, y=60, **k)  # noqa: E731
reka = proba("nazwa stoi tylko w Safari z tyłu", ["klik „Zamknij film”\n= Zamknęłam film.", "OK", "OK"], [X()], 2, ["Zamknij film"])
sprawdz(reka[:1], [("otwarte", "Safari")], "najpierw otwiera tamten program")
sprawdz([k["linia"] for k in s.zadanie.slad.kroki] if s.zadanie else [k for k in s.dosw.baza.dziennik(1)[0].akcje], ["otwórz Safari", "klik „Zamknij film”"], "w dzienniku są oba kroki, więc droga z tego powstanie cała")
proba("wyślij to", ["klik „Wyślij”\n= Wysłałam.", "= Nie widzę tu „Wyślij”.", "OK"], [X("Wyślij")], 2, [])
proba("usuń to", ["klik „Usuń”\n= Usunęłam.", "= Nie widzę tu „Usuń”.", "OK"], [X("Usuń")], 2, [])
proba("druga akcja w wiadomości nie skacze: po pierwszej ta nazwa mogła mieć dopiero przyjść", ["klik „Nowa sesja”\nklik „Zamknij film”\n= Gotowe.", "= Jest w Safari.", "OK"], [X()], 2, ["Nowa sesja"])
proba("nazwa tylko podobna nie skacze", ["klik „Zamknij film i kartę”\n= Gotowe.", "= Nie ma tego.", "OK"], [X()], 2, [])
proba("dwa takie same nie skaczą", ["klik „Zamknij film”\n= Gotowe.", "= Są dwa.", "OK"], [X(), X(x=900)], 2, [])
proba("nieznany program: odmowa jak dotąd", ["klik „Zamknij film”\n= Gotowe.", "= Nie umiem.", "OK"], [X()], 2, [], znane=False)
sprawdz("innym programie (Safari)" in tekst(1), True, "i model wie, gdzie to jest")

# ---- odmowa zostaje w dzienniku: bez niej nie widać, czemu model próbował drugi raz ----
zapis, prawdziwy = [], sowa2.Zadanie.zapisz
sowa2.Zadanie.zapisz = lambda self, t, *a, **k: (zapis.append(t), prawdziwy(self, t, *a, **k))[1]
zadanie("kliknij eksport", Ekran(el("Nowa sesja")), "klik „Eksportuj”\n= Zrobione.", "= Nie ma tu takiego przycisku.", "OK")
sowa2.Zadanie.zapisz = prawdziwy
sprawdz([bool(x) for x in zapis if "nie wyszło" in x and "Eksportuj" in x], [True], "dziennik mówi, której nazwy nie było")

# ---- pisać wolno tylko tam, gdzie widział to model: Enter w cudzym oknie mógłby wysłać wiadomość do innej osoby ----
pole = el("Wiadomość", "AXTextArea", x=1200, y=800, w=300, h=40, wartosc="")
reka = proba("napisz mu, że spóźnię się dziesięć minut", ["wpisz „Wiadomość” = Spóźnię się dziesięć minut\\n\n= Napisałam.", "= Nie widzę tu pola „Wiadomość”.", "OK"], [pole], 2, [], program="WhatsApp")
sprawdz((reka, pole.wartosc), ([], ""), "wpisywanie nie skacze do pola w innym programie, tylko pyta model")

print("BŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))
