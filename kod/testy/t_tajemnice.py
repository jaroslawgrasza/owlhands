"""Tajemnice: co Sowa rozpoznaje jako hasło, kod albo numer, którego nie wolno zapisać, a czego za tajne nie bierze."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import tajemnice  # noqa: E402

BLEDY = []


def sprawdz(jest, ma, opis):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis)
    if jest != ma:
        BLEDY.append(opis)


TAJNE = ["Hasło: Kotek123!", "pin 4821", "Twój kod to 482913", "kod weryfikacyjny 55 21 90", "sk-proj-abcdefghijklmnop1234567890", "4111 1111 1111 1111", "PL61 1090 1014 0000 0712 1981 2874",
         "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0In0.abcdefghijk", "ghp_1234567890abcdefghijklmnopqrstuvwxyzAB", "CVV 123", "token=9f8a7b6c5d4e3f2a1b0c9d8e7f6a5b4c", "password is hunter2", "OTP: 991 204",
         "wpisz hasło Kotek123", "hasło do wifi to kotekburek, wpisz je", "Hasło do domowego wifi to burekpies", "zapamiętaj że hasło do wifi to burekpies", "zmień hasło na burekpies", "hasło brzmi Zielony-Słoń",
         "Kod do drzwi wejściowych w biurze na Woli to 2580", "zapamiętaj kod do drzwi wejściowych w biurze 2580", "wpisz „PIN” = 4821", "wpisz „CVV” = 937", "pin do karty to 4821", "Twój kod logowania: 553 201",
         "blik 123 456", "kod blik to 123456", "Twój kod do Allegro to 482913", "PIN do karty to cztery osiem dwa jeden", "wpisz 5589", "wpisz mi tam 553 201", "wprowadź 482913", "kod z esemesa to siedem siedem jeden dwa zero cztery", "the passcode is 2580", "numer karty 4242 4242"]
JAWNE = ["kup mleko i 2 chleby", "spotkanie o 15:30 w sali 204", "Faktura 12/2026 na 1499 zł", "telefon 600 100 200", "zmień rekord A na 57.128.214.57", "kod pocztowy 00-950", "otwórz Ustawienia > Hasła",
         "raport końcowy 2026.pdf", "ulica Kodowa 15 m. 3", "zamówienie nr 1187", "https://www.youtube.com/watch?v=dQw4w9WgXcQ", "zmień hasło do wifi na routerze i sprawdź, czy laptop się połączy", "Hasła trzyma w Bitwardenie",
         "wklej kod do pliku raport_2026.py", "kod źródłowy z 2026 roku", "przepisz ten kod na trzy funkcje", "ustaw minutnik na dziesięć minut", "wyszukaj hasło do wifi w notatkach", "dwa razy jeden to dwa", "wpisz „Minuty” = 10",
         "wpisz 1500 zł jako kwotę", "wpisz 2026 jako rok", "wpisz spotkanie 15:30", "wpisz datę 2026-12-24", "wpisz numer 600 100 200", "wpisz do arkusza 1500,50"]
sprawdz([t for t in TAJNE if not tajemnice.tajne(t)], [], "hasła, kody, klucze, karty i konta są rozpoznane, także bez dwukropka, cyfr i słowa „to”")
sprawdz([(t, tajemnice.ukryj(t)) for t in JAWNE if tajemnice.tajne(t)], [], "zwykłe treści nie są brane za tajne")
sprawdz([t for t in TAJNE if tajemnice.ukryj(tajemnice.ukryj(t)) != tajemnice.ukryj(t)], [], "raz ukryte zostaje jak jest")
sprawdz(tajemnice.ukryj("hasło do wifi to kotekburek, wpisz je"), "hasło do wifi to [ukryte], wpisz je", "znika sama tajemnica, reszta zdania zostaje")

# ---- pola i zdania, przy których wszystko, co wpisane, jest tajne ----
for n, ma in (("Hasło", True), ("Kod", True), ("Kod weryfikacyjny", True), ("PIN", True), ("Password", True), ("Security code", True), ("Verification code", True), ("Kod z SMS-a", True), ("Numer karty", True), ("Wpisz kod BLIK", True),
              ("Kod pocztowy", False), ("Kod rabatowy", False), ("Promo code", False), ("ZIP code", False), ("Wiadomość", False), ("Szukaj", False), ("Pinezka", False), ("Tytuł", False), ("Kodowanie", False)):
    sprawdz(tajemnice.pole_tajne(n), ma, f"pole „{n}”: {'tajne' if ma else 'zwykłe'}")


# ---- całe zadanie naraz ----
def zadanie(polecenie, *kroki, odpowiedz="Zrobione.", nowe=()):
    return tajemnice.oczysc(polecenie, odpowiedz, [k if isinstance(k, tuple) else (k, "") for k in kroki], list(nowe))


def wycieka(z, *sekrety):
    calosc = " ".join([z.polecenie, z.odpowiedz, *z.linie, *z.nowe]).lower()
    return [x for x in sekrety if x.lower() in calosc]


for opis, sekrety, z in (
    ("kod wpisany linią pisz w polu z fokusem", ["482913"], zadanie("wpisz kod 482913", ("pisz 482913", "Kod"))),
    ("kod wpisany po kliknięciu pola", ["771204"], zadanie("kod z esemesa to 771204", "klik „Kod weryfikacyjny”", "pisz 771204")),
    ("PIN", ["4821"], zadanie("wpisz pin 4821", "wpisz „PIN” = 4821")),
    ("CVV", ["937"], zadanie("wpisz cvv 937", "wpisz „CVV” = 937")),
    ("hasło bez „to”", ["Kotek123"], zadanie("wpisz hasło Kotek123", "wpisz „Hasło” = Kotek123", odpowiedz="Wpisałam hasło Kotek123.")),
    ("hasło bez cyfry", ["kotekburek"], zadanie("hasło do wifi to kotekburek, wpisz je", "klik „Hasło”", "pisz kotekburek", odpowiedz="Wpisałam kotekburek.")),
    ("karta w czterech polach", ["4242"], zadanie("wpisz numer karty 4242 4242 4242 4242", "klik „Numer karty”", "pisz 4242", "pisz 4242", "pisz 4242", "pisz 4242")),
    ("kod podany słowami, wpisany cyframi", ["482913", "czterysta", "dziewięćset"], zadanie("wpisz czterysta osiemdziesiąt dwa dziewięćset trzynaście", "pisz 482913")),
    ("same cyfry bez żadnego opisu", ["2580"], zadanie("wpisz to dwa pięć osiem zero", "pisz 2580")),
    ("kod przeczytany z ekranu", ["553 201"], zadanie("otwórz mail od Allegro", "klik „Allegro”", nowe=["553 201", "Twój kod logowania", "Allegro"])),
    ("hasło w polu, którego nazwę zna tylko program", ["kotekburek"], zadanie("wpisz kotekburek", ("pisz kotekburek", "Hasło do sieci"))),
    ("krótkie hasło", [], zadanie("wpisz hasło ab", "wpisz „Hasło” = ab")),
    ("stare hasło usunięte z notatki", ["kotekburek"], zadanie("usuń to hasło z notatki", "zmień „kotekburek” =", odpowiedz="Usunęłam kotekburek.")),
    ("stare hasło podmienione na nowe", ["kotekburek", "piesekazor"], zadanie("popraw hasło w tej notatce na piesekazor", "zmień „kotekburek” = piesekazor")),
    ("PESEL bez słowa „pesel”", ["44051401359"], zadanie("wpisz tam 44051401359", "pisz 44051401359", odpowiedz="Wpisałam 44051401359.")),
    ("PESEL podyktowany z przerwami", ["44051401359", "44 05 14 01359"], zadanie("zapisz w notatkach 44 05 14 01359", "pisz 44051401359")),
    ("numer z przerwami i bez opisu to nie tabela", ["1234 5678 9012", "123456789012"], zadanie("wpisz 1234 5678 9012", "pisz 1234 5678 9012")),
    ("lista haseł to nie tabela", ["5678"], zadanie("zapisz hasła do szafek 1234, 5678 i 9012", "pisz 5678")),
    ("cyfry jak rok, ale o roku nikt nie mówił", ["1987"], zadanie("wpisz to jeden dziewięć osiem siedem", "pisz 1987")),
    ("słowo zaczynające się jak jednostka", ["4821"], zadanie("wstukaj 4821 europejskim znajomym", "pisz 4821")),
    ("kwota obok kodu", ["4821"], zadanie("wpisz pin 4821 i przelej 1200 złotych", "wpisz „PIN” = 4821", "wpisz „Kwota” = 1200")),
):
    sprawdz((wycieka(z, *sekrety), z.tajne), ([], True), f"nie zostaje nigdzie: {opis} ({z.polecenie!r}, {z.linie})")
z = zadanie("wpisz hasło ab", "wpisz „Hasło” = ab", odpowiedz="Wpisałam, zabrałam się dalej.")
sprawdz((z.linie, z.odpowiedz), (["wpisz „Hasło” = [ukryte]"], "Wpisałam, zabrałam się dalej."), "krótkie hasło znika z linii, a nie ze środka innych słów")
z = zadanie("wpisz kod 482913", ("pisz 482 913\\n", "Kod"), odpowiedz="Kod 482 913 wpisany.")
sprawdz(wycieka(z, "482913", "482 913"), [], "kod zapisany raz ze spacją, raz bez")
for opis, z in (("zwykła notatka", zadanie("zapisz w notatkach kup 2 mleka", "klik „Nowa”", "pisz kup 2 mleka", nowe=["kup 2 mleka", "1 notatka"])),
                ("ustawienia haseł bez wpisywania", zadanie("otwórz ustawienia haseł", "otwórz Ustawienia", "klik „Hasła”", nowe=["Hasła"])),
                ("minutnik", zadanie("minutnik na 10 minut", "wpisz „Minuty” = 10", nowe=["10:00"])),
                ("telefon", zadanie("wpisz telefon 600 100 200", "wpisz „Telefon” = 600 100 200")),
                ("telefon z numerem kraju", zadanie("wpisz telefon 48600100200", "wpisz „Telefon” = 48600100200")),
                ("kwota", zadanie("dopisz za wodę 1200 złotych", "pisz 1200", odpowiedz="Za wodę jest teraz 1200 zł.")),
                ("kwota nazwana dopiero w odpowiedzi", zadanie("podnieś ratę o połowę", "wpisz „Rata” = 1500", odpowiedz="Rata to teraz 1 500 zł.")),
                ("rok", zadanie("ustaw ten rok", "wpisz „Year” = 2026", odpowiedz="Jest 2026.")),
                ("tabela", zadanie("wpisz do arkusza dochód 5000, czynsz 1800, prąd 3200", "pisz 5000\\n", "pisz 1800\\n", "pisz 3200\\n", odpowiedz="Zostaje 0, bo 1800 i 3200 to razem 5000."))):
    sprawdz((z.tajne, tajemnice.UKRYTE in " ".join([z.polecenie, *z.linie])), (False, False), f"bez zmian: {opis}")
ciag = "przeciągnij 1200 560 1300 606"   # z cyframi pod rząd to poprawny numer karty
z = tajemnice.oczysc("przesuń to okno", "Przesunięte.", [(ciag, "")], [], akcje=[ciag])
sprawdz((tajemnice.tajne(ciag), z.linie, z.akcje, z.tajne), (True, [ciag], [ciag], False), "cztery współrzędne to nie numer karty, także na liście wykonanych akcji")
z = tajemnice.oczysc("wpisz tam kotekburek", "Nie udało się.", [], [], proby=[("wpisz", {"nazwa": "Klucz sieci", "albo": ["Hasło"], "tekst": "kotekburek"})])
sprawdz((wycieka(z, "kotekburek"), z.tajne), ([], True), "pole miało kilka możliwych nazw, a jedna z nich mówi, że to hasło")
for linia in ("wpisz „Wpisz tutaj” przy „Hasło” = kotekburek", "klik „Wpisz tutaj” przy „Hasło”"):
    z = tajemnice.oczysc("wpisz tam kotekburek", "Wpisałam kotekburek.", [(linia, ""), ("pisz kotekburek", "Wpisz tutaj")][:1 if linia.startswith("wpisz") else 2], [])
    sprawdz((wycieka(z, "kotekburek"), z.tajne), ([], True), f"hasło poznane po tym, przy czym stoi pole: {linia}")
z = zadanie("zapisz w notatkach kup 2 mleka", "pisz kup 2 mleka", nowe=["kup 2 mleka", "14:32", "2026", "10 432"])
sprawdz(z.nowe, ["kup 2 mleka"], "same liczby z ekranu do niczego się nie przydadzą, więc nie zostają")

print("BŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))
