"""O co agent w tle pyta, zanim to kliknie, i o co nie zawraca głowy: ta sama lista dla programów użytkownika i dla ukrytej przeglądarki.
Do 24.12.2026 „Zamawiam i płacę” przechodziło bez pytania, a „Kupony” i „Reset zoom” pytały."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import agenci_proces as ap  # noqa: E402
import aplikacje as apl  # noqa: E402

BLEDY = []


def sprawdz(jest, ma, opis):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis)
    if jest != ma:
        BLEDY.append(opis)


PYTAC = ["Kup teraz", "Zapłać 129,00 zł", "Złóż zamówienie", "Zamów", "Zamawiam i płacę", "Place order", "Buy now", "Zakończ zamówienie", "Zakończ zakup i zapłać", "Wyślij",
         "Send", "Opublikuj", "Publish", "Post", "Usuń konto", "Delete", "Przenieś do Kosza", "Opróżnij Kosz", "Potwierdź", "Zatwierdź", "Submit", "Subscribe", "Akceptuję i płacę",
         "Approve", "Merge pull request", "Deploy to production", "Zamknij wszystkie pozycje", "Close all positions", "Udostępnij", "Rezerwuj", "Anuluj subskrypcję", "Accept invitation",
         "Zablokuj użytkownika", "Dołącz do spotkania", "Wyloguj", "Kupuję i płacę", "Zakończ test", "Anuluj rezerwację", "Order", "Resend", "Zrestartuj teraz", "Video call",
         "Install update", "Restart to update", "Share with everyone", "Przelej 200 zł", "Wyślij opinię", "Dodaj komentarz", "Zarejestruj się", "Nie zapisuj", "Odrzuć zmiany"]
NIE_PYTAC = ["Zakupy", "Kupony", "Moje zamówienia", "Historia zamówień", "Status zamówienia", "Order by date", "Sort order", "Border color", "Skup się", "Resetuj filtry", "Reset zoom",
             "Koszyk (2)", "Koszulki męskie", "Koszty dostawy", "Payments history", "Sender", "Weekend", "Postępy", "Wysłane", "Posts", "Zastąpione artykuły", "Replacement parts",
             "Transfery piłkarskie", "Submitted", "Kupujący polecają", "Anuluj", "Dalej", "Zamknij", "Szczegóły", "Akceptuj wszystkie", "Accept all", "Zgadzam się", "Transfer window news",
             "Kosztorys", "Popostuj", "Release notes", "Press release", "Block diagram", "Call for papers", "Read the full post", "View comment", "Share price", "Order book", "Merge cells",
             "Latest posts", "Następna strona", "Zobacz więcej", "Ustawienia", "Wyniki wyszukiwania"]
stan = ap.Stan(katalog=Path(tempfile.mkdtemp(prefix="sowa-proba-")))
okno = apl.Okno.__new__(apl.Okno)
okno.aplikacja, okno.tytul = "Google Chrome", "Sklep"


def w_programie(nazwa):   # własne okno agenta w przeglądarce, tak jak zawsze dostaje; program uruchomiła Sowa
    return bool(apl.pytanie_o_krok({"co": "klik"}, okno, nazwa, None, True, "AXButton", moj_program=True))


def na_stronie(nazwa):
    return ap.ocen(ap.PRZEGLADARKA + "click", {"element": nazwa, "target": "e1"}, stan)[0] == "pytaj"


for gdzie, pyta in (("w programie", w_programie), ("na stronie w tle", na_stronie)):
    sprawdz([n for n in PYTAC if not pyta(n)], [], f"{gdzie}: pyta o każdą z {len(PYTAC)} ważnych rzeczy")
    sprawdz([n for n in NIE_PYTAC if pyta(n)], [], f"{gdzie}: nie pyta o żadną z {len(NIE_PYTAC)} zwykłych")


def na(co, **dane): return ap.ocen(ap.PRZEGLADARKA + co, dane, stan)[0]


sprawdz(na("type", element="Adres e-mail", text="jan@example.com", submit=True), "pytaj", "wysłanie formularza z adresem e-mail pyta („adres” to nie wyszukiwarka)")
(stan.katalog / ".przegladarka").mkdir()
(stan.katalog / ".przegladarka/page-1.yml").write_text('- searchbox "Szukaj w sklepie" [ref=e7]\n')
sprawdz(na("type", target="e7", text="sowa", submit=True), "wolno", "wyszukiwarka nie")
sprawdz(na("type", element="Twój e-mail", text="jan@example.com"), "wolno", "samo pisanie w polu nie")
sprawdz(na("press_key", key="Enter"), "auto", "Enter w formularzu robi to samo co przycisk „Wyślij”, więc ocenia go klasyfikator")
na("type", target="e7", text="sowa")
stan.pole = stan.wpisuje   # wpisanie się udało
sprawdz(na("press_key", key="Enter"), "wolno", "Enter w wyszukiwarce przechodzi")
sprawdz(na("press_key", key="PageDown"), "wolno", "inne klawisze też")

print("BŁĘDY:", BLEDY or "brak")
sys.exit(bool(BLEDY))
