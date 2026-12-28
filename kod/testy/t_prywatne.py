"""Na co Owlhands nie patrzy (prywatne.py): jedna lista dla obserwatora ekranu, czekania i Astry. Szczegóły tytułów i stron sprawdza t_widzi.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import widzi  # noqa: E402
from prywatne import FAKT, NIE, TAK, platnosc, strefa  # noqa: E402

BLEDY = []


def sprawdz(jest, ma, opis):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis)
    if jest != ma:
        BLEDY.append(opis)


def s(program="Safari", adres="", strona="", tytul="", haslo=False, nazwy=(), pomijane=()): return strefa(program, adres, strona, tytul, haslo, nazwy, pomijane)


sprawdz(s(adres="https://poki.com/pl/g/subway-surfers", tytul="Subway Surfers"), TAK, "gra w przeglądarce")
sprawdz(s(program="Steam"), TAK, "gra poza przeglądarką")
sprawdz(s(adres="https://online.mbank.pl/pl/Login"), NIE, "bank po adresie")
sprawdz(s(strona="online.mbank.pl"), NIE, "bank, gdy znana jest tylko strona")
sprawdz(s(adres="https://login.microsoftonline.com/x"), NIE, "logowanie po adresie")
sprawdz(s(program="1Password 8"), NIE, "menedżer haseł")
sprawdz(s(adres="https://gry.pl", haslo=True), NIE, "pole na hasło gdziekolwiek w oknie")
sprawdz(s(adres="https://gry.pl", nazwy=["Wstecz", "InPrivate"]), NIE, "okno prywatne po znaczku")
sprawdz([s(adres="https://gry.pl", nazwy=[n]) for n in ("Tryb incognito", "Tryb incognito (2)", "Tryb Incognito", "Incognito mode", "Modo incógnito")], [NIE] * 5, "polski znaczek okna prywatnego i inne z rzeczownikiem")
sprawdz(s(adres="https://gry.pl", nazwy=["Otwórz link w oknie incognito", "Open Link in Incognito Window"]) == NIE, False, "pozycja menu to jeszcze nie okno prywatne")
sprawdz([s(adres="https://gry.pl", nazwy=[n]) for n in ("Incognito (2)", "Inkognito", "Incógnito", "Inkognito (3)", "シークレット")], [NIE] * 5, "ten sam znaczek z liczbą okien i w innych językach")
sprawdz([s(adres="https://gry.pl", tytul=t) for t in ("Navigation privée", "Anmelden - Spiel", "Se connecter", "Iniciar sesión", "ログイン", "Вход")], [NIE] * 6, "logowanie i okno prywatne w innych językach")
sprawdz([platnosc(a, t) for a, t in (("https://checkout.stripe.com/c/pay", "Checkout"), ("https://gry.pl/sklep", "Płatność kartą"), ("https://gry.pl/checkout?x=1", ""), ("https://www.paypal.com/x", ""), ("https://spiel.de", "Zahlungsart wählen"))], [True] * 5, "płatność po adresie i po tytule")
sprawdz([platnosc(a, t) for a, t in (("https://poki.com/pl/g/subway-surfers", "Subway Surfers"), ("https://pl.wikipedia.org/wiki/Checkers", "Warcaby"), ("https://example.com/play", "Play now"), ("https://apple.com/x", "Pay it forward"))], [False] * 4, "zwykła strona to nie płatność")
sprawdz(s(program="Notatnik", pomijane=["notatnik"]), NIE, "program z listy użytkownika")
sprawdz(s(adres="https://mojafirma.pl/x", strona="mojafirma.pl", pomijane=["mojafirma.pl"]), NIE, "strona z listy użytkownika")
sprawdz(s(program="Slack"), FAKT, "komunikator")
sprawdz(s(adres="https://mail.google.com/mail/u/0"), FAKT, "poczta")
sprawdz(s(program=" Terminal "), FAKT, "terminal")
sprawdz((widzi.NIE, widzi.FAKT, widzi.TAK), (NIE, FAKT, TAK), "obserwator i czekanie mają te same oznaczenia")

print("\nBŁĘDY:", BLEDY or "brak")
raise SystemExit(bool(BLEDY))
