"""Praca w oknach użytkownika w tle: o co pytamy, co zamknięte, numeracja elementów. Czysta logika, bez klikania i bez modelu."""
import base64
import io
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import agenci_proces as proces
import aplikacje as ap

BLEDY = 0


def sprawdz(nazwa, warunek, co=""):
    global BLEDY
    BLEDY += not warunek
    print("PASS" if warunek else "FAIL", nazwa, "" if warunek else co)


def okno(aplikacja="Messages", tytul="Ania"):
    return ap.Okno(1, 2, aplikacja, tytul)


DODATKI = {"moj_program", "podrola", "inaczej", "domyslny", "upuszcza_na", "w_ciemno"}


def pytanie(nazwa="", pole=None, moje=False, rola="AXButton", tresc="", o=None, **krok):
    return ap.pytanie_o_krok({"co": "klik", **{k: v for k, v in krok.items() if k not in DODATKI}}, o or okno(), nazwa, pole, moje, rola, tresc,
                             **{k: v for k, v in krok.items() if k in DODATKI})


def nie_wolno(**k):
    try:
        pytanie(**k)
    except ap.ZlyKrok:
        return True
    return False


# --- kliknięcia ---
sprawdz("zwykły przycisk bez pytania", pytanie("Dalej") == "")
sprawdz("wysłanie pyta i mówi, co i do kogo", all(t in pytanie("Wyślij", tresc="Będę później") for t in ("wysłać", "Messages", "Ania", "Będę później")), pytanie("Wyślij", tresc="Będę później"))
for n in ("Usuń", "Delete", "Kup teraz", "Zapłać", "Pay now", "Opublikuj", "Move to Bin", "Opróżnij kosz", "Log out", "Potwierdź"):
    sprawdz(f"„{n}” pyta", pytanie(n) != "")
sprawdz("ryzykowny opis od agenta wystarczy, gdy program milczy", pytanie("", opis="ikona samolotu, wyślij") != "")
sprawdz("sam znacznik ważności też", pytanie("OK", wazny=True) != "")
sprawdz("wiersz listy z listem „Odpowiedz do piątku” to nie wysyłanie", pytanie("Odpowiedz do piątku", rola="AXRow") == "")
sprawdz("ryzykowne menu pyta", pytanie(co="menu", tekst="File > Move to Bin") != "")
sprawdz("zwykłe menu nie", pytanie(co="menu", tekst="Plik > Nowy") == "")
sprawdz("przełącznik w Ustawieniach pyta", "ustawienie" in pytanie("Bluetooth", rola="AXCheckBox", o=okno("System Settings", "")))
sprawdz("wejście w dział Ustawień nie", pytanie("Bluetooth", rola="AXRow", o=okno("System Settings", "")) == "")

# --- klawisze ---
czat = {"rola": "AXTextArea", "nazwa": "Wiadomość", "wysokosc": 40}
sprawdz("Enter w okienku wiadomości pyta", "wysłać" in pytanie(co="klawisze", tekst="Return", pole=czat))
sprawdz("shift+Enter to nowa linia", pytanie(co="klawisze", tekst="shift+Return", pole=czat) == "")
sprawdz("Enter w szukaniu nie pyta", pytanie(co="klawisze", tekst="Return", pole={"rola": "AXTextField", "nazwa": "Search messages", "wysokosc": 24}) == "")
sprawdz("Enter w dokumencie nie pyta", pytanie(co="klawisze", tekst="Return", pole={"rola": "AXTextArea", "nazwa": "", "wysokosc": 700}) == "")
sprawdz("Enter w małym polu bez nazwy pyta", pytanie(co="klawisze", tekst="Return", pole={"rola": "AXTextArea", "nazwa": "", "wysokosc": 40}) != "")
sprawdz("cmd+Enter pyta zawsze", pytanie(co="klawisze", tekst="cmd+Return", pole={"rola": "AXTextArea", "nazwa": "", "wysokosc": 700}) != "")
sprawdz("skrót, którego pozycja menu wysyła, pyta", "wysłać" in pytanie("Send", co="klawisze", tekst="cmd+shift+d"))
sprawdz("cudze okno: cmd+w pyta", pytanie(co="klawisze", tekst="cmd+w") != "")
sprawdz("własne: nie", pytanie(co="klawisze", tekst="cmd+w", moje=True) == "")
sprawdz("delete na liście usuwa rzecz, więc pyta", pytanie(co="klawisze", tekst="delete", pole={"rola": "AXTable", "nazwa": ""}) != "")
sprawdz("delete w polu tekstowym nie", pytanie(co="klawisze", tekst="delete", pole=czat) == "")
sprawdz("pisanie nie pyta, bo samo niczego nie wysyła", pytanie(co="pisz", tekst="Cześć\nco słychać") == "" and ap.enter_wysyla(czat))

# --- dziury znalezione w przeglądzie: każda z nich kiedyś wysyłała, usuwała albo zamykała bez pytania ---
FORMULARZ = {"rola": "AXTextField", "nazwa": "Adres e-mail", "wysokosc": 30, "www": True}
sprawdz("menu: niewinny element nie zasłania pozycji", pytanie("Dalej", co="menu", tekst="File > Move to Bin", e=3) != "")
sprawdz("Enter: opis agenta nie wyłącza pytania", pytanie(co="klawisze", tekst="Return", pole=czat, opis="treść z adresem, szukaj") != "")
for n in ("Message to #research", "Wiadomość do Urlop", "Message Search team"):
    sprawdz(f"Enter w „{n}” pyta", "wysłać" in pytanie(co="klawisze", tekst="Return", pole={"rola": "AXTextArea", "nazwa": n, "wysokosc": 40}))
sprawdz("Enter w rozrośniętym polu wiadomości pyta", pytanie(co="klawisze", tekst="Return", pole={**czat, "wysokosc": 400}) != "")
sprawdz("Enter w treści listu nie", pytanie(co="klawisze", tekst="Return", pole={"rola": "AXTextArea", "nazwa": "Treść wiadomości", "wysokosc": 500}) == "")
for s_ in ("kp_enter", "cmd return", "command+return", "ctrl+return", "Enter"):
    sprawdz(f"„{s_}” to też Enter", "wysłać" in pytanie(co="klawisze", tekst=s_, pole=czat))
sprawdz("Enter w formularzu na stronie wysyła go, więc pyta", "wysłać" in pytanie(co="klawisze", tekst="Return", pole=FORMULARZ))
sprawdz("Enter w wyszukiwarce na stronie nie", pytanie(co="klawisze", tekst="Return", pole={**FORMULARZ, "rola": "AXComboBox", "nazwa": "Szukaj"}) == "")
sprawdz("Enter w pasku adresu nie", pytanie(co="klawisze", tekst="Return", pole={"rola": "AXTextField", "nazwa": "Address and search bar", "wysokosc": 24, "www": False}) == "")
for k_ in ("Return", "space"):
    sprawdz(f"{k_} na przycisku „Wyślij” pyta", "wysłać" in pytanie(co="klawisze", tekst=k_, pole={"rola": "AXButton", "nazwa": "Wyślij"}))
sprawdz("spacja w polu to zwykła spacja", pytanie(co="klawisze", tekst="space", pole=czat) == "")
sprawdz("Enter naciska domyślny przycisk okna", pytanie(co="klawisze", tekst="Return", pole={"rola": "AXGroup"}, domyslny="Usuń") != "")
sprawdz("Enter bez wiedzy, gdzie jest fokus, pyta", pytanie(co="klawisze", tekst="Return", pole=None) != "")
sprawdz("a gdy w oknie czeka wiadomość, pokazuje jej treść", "Będę później" in pytanie(co="klawisze", tekst="Return", pole=None, tresc="Będę później"))
for s_ in ("cmd+q", "command+q", "cmd q"):
    sprawdz(f"{s_} w swoim oknie, ale w programie użytkownika, pyta", "program" in pytanie(co="klawisze", tekst=s_, moje=True))
sprawdz("cmd+q w programie uruchomionym przez Sowę nie", pytanie(co="klawisze", tekst="cmd+q", moje=True, moj_program=True) == "")
sprawdz("czerwony guzik cudzego okna pyta", "zamknąć" in pytanie("czerwony przycisk zamykania okna", podrola="AXCloseButton"))
sprawdz("a swojego nie", pytanie("czerwony przycisk zamykania okna", podrola="AXCloseButton", moje=True) == "")
for m_ in ("File > Close Window", "Plik > Zamknij", "Safari > Quit Safari", "Safari > Zakończ Safari"):
    sprawdz(f"menu „{m_}” pyta", "zamknąć" in pytanie(co="menu", tekst=m_))
for n in ("Prześlij", "Naciśnij Enter, aby wysłać", "Skasuj", "Publikuj", "Comment", "Move to Trash", "Discard", "Zastąp", "Zadzwoń"):
    sprawdz(f"„{n}” pyta", pytanie(n) != "")
sprawdz("„Wysłane” to folder, nie wysyłanie", pytanie("Wysłane") == "")
sprawdz("ryzykowna podpowiedź przycisku wystarczy", pytanie("Przycisk", inaczej="Wyślij wiadomość") != "")
sprawdz("długi wiersz listy to treść", pytanie("Potwierdź zamówienie numer 5512 z księgarni, dostawa we wtorek", rola="AXRow") == "")
sprawdz("krótki wiersz bywa pozycją menu", pytanie("Usuń czat", rola="AXRow") != "")
sprawdz("przeciągnięcie do kosza pyta", "usunąć" in pytanie("List od Ani", co="przeciagnij", upuszcza_na="Trash"))
sprawdz("przenoszenie plików pyta", "przenieść" in pytanie("umowa.pdf", co="przeciagnij", upuszcza_na="Archiwum", o=okno("Finder", "Dokumenty")))
sprawdz("otwarcie skryptu w Finderze pyta", pytanie("zrob.command", co="dwuklik", rola="AXTextField", o=okno("Finder", "x")) != "")
sprawdz("klik w miejsce bez nazwy pyta raz", "na podstawie samego obrazu" in pytanie("", opis="ikona", w_ciemno=True))
sprawdz("„#” poza polem kasuje w poczcie, więc pyta", pytanie(co="klawisze", tekst="shift+3", pole={"rola": "AXTable"}) != "")
sprawdz("licznik w tytule nie zmienia pytania", pytanie("Wyślij", o=okno(tytul="(3) Ania")) == pytanie("Wyślij", o=okno(tytul="(4) Ania")))
sprawdz("pełny ekran jest zakazany", nie_wolno(nazwa="Pełny ekran (f)") and nie_wolno(co="klawisze", tekst="cmd+ctrl+f") and nie_wolno(co="klawisze", tekst="f")
        and nie_wolno(nazwa="", podrola="AXFullScreenButton") and nie_wolno(nazwa="YouTube Video Player", co="dwuklik") and nie_wolno(co="menu", tekst="View > Enter Full Screen"))
sprawdz("nieznany klawisz to błąd kroku, a nie całej serii", nie_wolno(co="klawisze", tekst="F13"))

# --- zamknięte programy ---
for n in ("Terminal", "iTerm2", "Passwords", "1Password 7", "Keychain Access", "SecurityAgent", "Hasła", "Script Editor", "Automator", "Code", "Cursor", "Xcode"):
    sprawdz(f"{n} zamknięty", ap.zamknieta(n) != "")
for n in ("Safari", "Notes", "Mail", "Claude"):
    sprawdz(f"{n} otwarty", ap.zamknieta(n) == "")

# --- numery ---
def el(znak, nazwa, wartosc=None, widac=True, rola="AXButton"):
    return {"el": znak, "rola": rola, "nazwa": nazwa, "podpowiedz": "", "srodek": "", "ramka": (10, 10, 50, 20), "widac": widac, "haslo": False, "wartosc": wartosc,
            "wlaczony": True, "fokus": False, "wybrany": False, "www": False}


o = okno()
o.ponumeruj([el("a", "Jeden"), el("b", "Dwa"), el("c", "Trzy"), el("d", "Pole", "", rola="AXTextField"), el("x", "Pięć"), el("y", "Sześć")])
o.ponumeruj([el("a", "Jeden"), el("n", "Nowy"), el("c", "Trzy"), el("d", "Pole", "tekst", rola="AXTextField"), el("x", "Pięć"), el("y", "Sześć")])
sprawdz("stare numery zostają, nowy dostaje nowy", [(n, e["nazwa"]) for n, e in o.elementy.items()] == [(1, "Jeden"), (7, "Nowy"), (3, "Trzy"), (4, "Pole"), (5, "Pięć"), (6, "Sześć")], list(o.elementy))
sprawdz("zmiany to nowy element i zmienione pole", o.zmiany == {7, 4} and o.zniknely == 1, (o.zmiany, o.zniknely))
sprawdz("lista zmian nie powtarza reszty", "Nowy" in ap.lista(o, zmiany=True) and "Trzy" not in ap.lista(o, zmiany=True), ap.lista(o, zmiany=True))
sprawdz("szukaj znajduje też poza widokiem", "Ukryty" in (o.ponumeruj([el("u", "Ukryty przycisk", widac=False)]) or ap.lista(o, "ukryty")))
sprawdz("hasła nie widać", "tajne" not in ap.wiersz(1, {**el("h", "Hasło", None, rola="AXTextField"), "haslo": True}, 1.0))

# --- okno, którego system nie wyświetla ---
from PIL import Image, ImageDraw
czyste, zapisane = Image.new("RGB", (400, 300), (30, 30, 30)), Image.new("RGB", (400, 300), "white")
ImageDraw.Draw(zapisane).text((14, 14), "Jeden", fill="black")
www = {**el("w", "Jeden"), "www": True}
sprawdz("strona wymienia przycisk, a na zrzucie go nie ma", ap.pusty_obraz(czyste, [www], 1.0))
sprawdz("narysowana strona nie jest pusta", not ap.pusty_obraz(zapisane, [www], 1.0))
sprawdz("okno bez strony ocenia sam zrzut", not ap.pusty_obraz(czyste, [el("a", "Jeden")], 1.0))

# --- podgląd w notchu ---
duzy = Image.new("RGB", (1280, 800), "white")
for gdzie_kursor in ((5, 5), (640, 400), (1279, 799)):
    kadr = ap.ze_wskaznikiem(duzy, gdzie_kursor)
    sprawdz(f"kadr ma kształt oka i cały kursor {gdzie_kursor}", abs(kadr.width / kadr.height - ap.OKO) < 0.02 and sum(p < 60 for p in kadr.convert("L").get_flattened_data()) > 500)
sprawdz("samo patrzenie to całe okno", ap.ze_wskaznikiem(duzy, None).size == (1280, 800))

# --- zgody na wyjście do sieci ---
s = proces.Stan(katalog=proces.DOM / "Sowa" / "proba")
sprawdz("pierwsza strona bez pytania", proces.ocen("mcp__okna__otworz", {"program": "Safari", "adres": "https://a.pl"}, s)[0] == "wolno")
sprawdz("po obejrzeniu okien adres ocenia klasyfikator", proces.ocen("mcp__okna__otworz", {"program": "Safari", "adres": "https://b.pl/?q=x"}, s)[0] == "auto")
sprawdz("także adres wpisany krokiem", proces.ocen("mcp__okna__zrob", {"okno": 1, "kroki": [{"co": "pisz", "tekst": "https://b.pl"}]}, s)[0] == "auto")
sprawdz("zwykły krok idzie od razu", proces.ocen("mcp__okna__zrob", {"okno": 1, "kroki": [{"co": "klik", "e": 1}]}, s)[0] == "wolno")
sprawdz("pytanie mówi, dokąd", "b.pl" in proces.pytanie_o("mcp__okna__otworz", {"adres": "https://b.pl/?q=x"}))
for a_ in ("~/.ssh/id_ed25519", "~/Library/Cookies/x", "file:///Users/ktos/.ssh/id_rsa"):
    sprawdz(f"otworz nie sięga po {a_}", proces.ocen("mcp__okna__otworz", {"program": "TextEdit", "adres": a_}, s)[0] == "nie")
    sprawdz(f"ani wpisany adres {a_}", proces.ocen("mcp__okna__zrob", {"okno": 1, "kroki": [{"co": "pisz", "tekst": a_}]}, s)[0] == "nie")
sprawdz("„Data: 12 maja” to zwykły tekst", proces.ocen("mcp__okna__zrob", {"okno": 1, "kroki": [{"co": "pisz", "tekst": "Data: 12 maja"}]}, s)[0] == "wolno")

# --- zgoda sprawdzana tuż przed krokiem, zatrzymanie, oddawanie okien (atrapa zamiast systemu) ---
tl = ap.tlo
stan = {"nazwa": "Mikrofon", "kliki": 0, "dok": set(), "okna": {7: 50}}
tl.okna = lambda pid=None: [{"wid": w, "pid": p, "aplikacja": "Messages", "tytul": "Ania", "ramka": (0, 0, 800, 600), "widoczne": True} for w, p in stan["okna"].items() if pid in (None, p)]
tl.pulpit_okna, tl.ramka_okna = lambda w: 1, lambda w: (0, 0, 800, 600)
tl.miejsce_elementu = lambda e: (10, 10, 40, 20)
tl.opisz = lambda e: (stan["nazwa"], "AXButton", "")
tl.przedni_pid, tl.okno_z_klawiatura, tl._czynne = lambda: 1, lambda pid: 99, lambda pid, w: True
tl._atrybut = lambda *_: None
tl.klik = lambda *a, **k: stan.__setitem__("kliki", stan["kliki"] + 1)
tl.w_docku, tl.do_docka = lambda p, w: w in stan["dok"], lambda p, w, *_: stan["dok"].add(w) or True
tl.oddaj_klawiature, tl.uspij, tl.postaw, tl.odkryj, tl.z_docka = lambda *_: True, lambda *_: None, lambda *_: True, lambda *_: None, lambda p, w: stan["dok"].discard(w)
ap._ekran = type("E", (), {"numer": 0, "wlacz": lambda self: (0, 0, 1440, 900), "wylacz": lambda self: None})()


def warsztat():
    w = ap.Warsztat()
    w._straz = lambda *_: __import__("contextlib").nullcontext()
    w.okna[7] = o_ = ap.Okno(7, 50, "Messages", "Ania", widziane=True)
    o_.elementy = {1: el("m", "Mikrofon")}
    return w


w = warsztat()
sprawdz("zwykły przycisk klika od razu", w.wykonaj(7, {"co": "klik", "e": 1}) == "kliknięte" and stan["kliki"] == 1)
stan["nazwa"] = "Wyślij"
try:
    w.wykonaj(7, {"co": "klik", "e": 1})
    sprawdz("przycisk, który zmienił się w „Wyślij”, pyta", False)
except ap.TrzebaZgody as p_:
    sprawdz("przycisk, który zmienił się w „Wyślij”, pyta", "wysłać" in str(p_) and stan["kliki"] == 1)
    zgoda = str(p_)
    sprawdz("tryb auto dowiaduje się, w co trafi klik, a nie tylko, jak brzmi pytanie", p_.o_co == {"cele": ["Wyślij"], "calosc": "", "enter": False, "wazny": False})
stan["nazwa"], w.okna[7].elementy = "", {1: el("m", "")}
w.pytanie(7, {"co": "klik", "e": 1, "opis": "zielony przycisk", "wazny": True})
sprawdz("a gdy program milczy, opis od agenta nie udaje nazwy", w.o_co["cele"] == [] and w.o_co["wazny"])
stan["nazwa"], w.okna[7].elementy = "Wyślij", {1: el("m", "Mikrofon")}
sprawdz("po zgodzie idzie", w.wykonaj(7, {"co": "klik", "e": 1}, zgoda) == "kliknięte" and stan["kliki"] == 2)
stan["nazwa"] = "Usuń rozmowę"
try:
    w.wykonaj(7, {"co": "klik", "e": 1}, zgoda)
    sprawdz("zgoda na wysłanie nie jest zgodą na usunięcie", False)
except ap.TrzebaZgody:
    sprawdz("zgoda na wysłanie nie jest zgodą na usunięcie", stan["kliki"] == 2)
stan["nazwa"] = "Dalej"
drugi = warsztat()
try:
    drugi.wykonaj(7, {"co": "klik", "e": 1})
    sprawdz("w jednym oknie naraz jeden agent", False)
except ap.ZlyKrok:
    sprawdz("w jednym oknie naraz jeden agent", True)
w.odloz()
sprawdz("gdy skończy, okno jest wolne dla następnego", drugi.wykonaj(7, {"co": "klik", "e": 1}) == "kliknięte")
drugi.moje.add(7)
drugi.odloz()
sprawdz("okno zostawione użytkownikowi czeka w Docku i nie jest już Sowy", 7 in stan["dok"] and 7 not in drugi.moje)
stan["dok"].clear()  # użytkownik je wyjął
drugi.odloz()
drugi.okno(7)
sprawdz("wyjętego przez użytkownika Sowa nie zabiera", not stan["dok"] and 7 not in drugi.moje and 7 not in drugi.oddane)
drugi.koniec.set()
ile = stan["kliki"]
for co_ in ({"co": "klik", "e": 1}, {"co": "klawisze", "tekst": "Return"}, {"co": "czekaj"}):
    try:
        drugi.wykonaj(7, co_)
        sprawdz(f"po „stop” nie rusza {co_['co']}", False)
    except ap.Zajete:
        sprawdz(f"po „stop” nie rusza {co_['co']}", stan["kliki"] == ile)
# --- „na podstawie samego obrazu”: Spotify podaje nazwę przycisku z opóźnieniem (27.12.2026, 23 takie pytania przy jednej playliście) ---
nazwy_w_punkcie, tl.nazwa_w_punkcie = [], lambda *_: nazwy_w_punkcie.pop(0) if len(nazwy_w_punkcie) > 1 else nazwy_w_punkcie[0]
def klik_w_punkt(w_, nazwy_, zgoda_="", **kw):
    nazwy_w_punkcie[:] = nazwy_
    try:
        return w_.wykonaj(7, {"co": "klik", "x": 100, "y": 100, "opis": "Add przy Nights"}, zgoda_, **kw)
    except ap.TrzebaZgody as p_:
        return p_
ap._zajete.clear()
sp = warsztat()
sp.okna[7].obraz, sp.okna[7].rozmiar, sp.okna[7].skala = Image.new("RGB", (800, 600), "white"), (800, 600), 1.0
CISZA, ADD = ("AXGroup", ""), ("AXButton", "Add to playlist")
p_ = klik_w_punkt(sp, [CISZA])
sprawdz("program milczy: pyta raz", isinstance(p_, ap.TrzebaZgody) and "na podstawie samego obrazu" in str(p_), str(p_))
sprawdz("po „tak” klika, choć nazwa zdążyła się pojawić", klik_w_punkt(sp, [ADD], str(p_)) == "kliknięte")
sprawdz("i o następną piosenkę już nie pyta", klik_w_punkt(sp, [CISZA]) == "kliknięte")
sp.w_ciemno.clear()
sprawdz("nazwa, która przyszła po chwili, wystarcza i w ogóle nie ma o co pytać", klik_w_punkt(sp, [CISZA, ADD]) == "kliknięte" and not sp.w_ciemno)
tl.zrzut = lambda *_: klatka
klatka = Image.new("RGB", (800, 600), "white")
sp.okna[7].obraz = Image.new("RGB", (800, 600), "black")   # na to patrzył agent, zanim okno się zmieniło
p_ = klik_w_punkt(sp, [CISZA])
sprawdz("i jest to obraz z tej chwili, a nie sprzed zmiany okna", Image.open(io.BytesIO(base64.b64decode(p_.o_co["obraz"]))).getpixel((5, 5))[0] > 240)
sprawdz("sędzia trybu auto dostaje obraz tego miejsca", len(p_.o_co["obraz"]) > 1000 and p_.o_co["opis"] == "Add przy Nights" and p_.o_co["cele"] == [], p_.o_co.keys())
sprawdz("jego zgoda jest na ten jeden klik, a nie na całe okno", klik_w_punkt(sp, [CISZA], str(p_), raz=True) == "kliknięte" and isinstance(klik_w_punkt(sp, [CISZA]), ap.TrzebaZgody))
p_, klatka = klik_w_punkt(sp, [CISZA]), Image.new("RGB", (800, 600), "white")
klatka.putpixel((101, 101), (0, 0, 0))
sprawdz("mrugnięcie kursora niczego nie zmienia", klik_w_punkt(sp, [CISZA], str(p_), raz=True) == "kliknięte")
p_, ile_ = klik_w_punkt(sp, [CISZA]), stan["kliki"]
klatka.paste((200, 0, 0), (80, 90, 130, 110))
n_ = klik_w_punkt(sp, [CISZA], str(p_), raz=True)
sprawdz("ale gdy po ocenie stanęło tam co innego, nie klika i pyta od nowa", isinstance(n_, ap.TrzebaZgody) and n_.o_co["obraz"] != p_.o_co["obraz"] and stan["kliki"] == ile_, n_)
def padl(*_): raise tl.BrakObrazu("screencapture")
tl.zrzut = padl
p_ = klik_w_punkt(sp, [CISZA])
sprawdz("bez obrazu zostaje człowiek, a zgoda sędziego już nie wystarcza", p_.o_co["obraz"] == "" and isinstance(klik_w_punkt(sp, [CISZA], str(p_), raz=True), ap.TrzebaZgody) and klik_w_punkt(sp, [CISZA], str(p_)) == "kliknięte")
p_ = klik_w_punkt(sp, [("AXButton", "Usuń playlistę")], str(p_))
sprawdz("a zgoda na okno nie obejmuje przycisku, który okazał się groźny", isinstance(p_, ap.TrzebaZgody) and "Usuń playlistę" in str(p_), p_)
print("WSZYSTKO DOBRZE" if not BLEDY else f"BŁĘDÓW: {BLEDY}")
sys.exit(BLEDY > 0)
