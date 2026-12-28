"""Notch po angielsku i po hiszpańsku: prawdziwy program bez okna mówi, co na nim stoi. Do tego głos, kamera i dyżur, których powody też słyszy człowiek."""
from w_jezyku import J
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

KOD = Path(__file__).parent.parent
sys.path.insert(0, str(KOD))
import jezyk  # noqa: E402
import wyspa  # noqa: E402
from jezyk import t, wg  # noqa: E402

BLEDY = []
SLOWNIK = json.loads((KOD / "jezyki/notch.json").read_text("utf-8"))
POLSKIE = re.compile("[ąćęłńśźżĄĆĘŁŃŚŹŻ]")
TR = re.compile(r'\btr\("((?:[^"\\]|\\.)*)"')


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:900]}"), flush=True)
    if not warunek:
        BLEDY.append(opis)


def czekaj(f, s=6.0):
    koniec = time.time() + s
    while time.time() < koniec:
        if w := f():
            return w
        time.sleep(0.03)
    return f()


# ---- słownik i kod ----
# t_jezyk.py zagląda tylko do notcha, a tr() mają też pozostałe programy w Swifcie.
pliki = [KOD / "wyspa.swift", *(p for f in ("notch", "glos", "patrzenie", "pilnowanie", "zerkanie") for p in sorted((KOD / f).glob("*.swift")) if not p.is_symlink())]
uzyte = {json.loads(f'"{m}"'): p.name for p in pliki for m in TR.findall(p.read_text("utf-8"))}
sprawdz(not (brak := {k: p for k, p in uzyte.items() if t(k) == k and k not in SLOWNIK}), "każdy napis ze Swifta jest w słowniku", brak)
sprawdz(not (zbedne := [k for k in SLOWNIK if k not in uzyte]), "w słowniku nie ma napisów, których nikt nie używa", zbedne)
for f in ("glos", "patrzenie"):
    sprawdz((KOD / f / "jezyk.swift").resolve() == KOD / "notch/jezyk.swift", f"{f} buduje się z tym samym tłumaczeniem co notch")
goly = [(p.name, m) for p in pliki if p.parent.name in ("glos", "patrzenie") for m in re.findall(r'(?:koniec|zgas|naBlad|Blad|Klopot)\("([^"]+)"\)', p.read_text("utf-8"))]
sprawdz({m for _, m in goly} == {"nie mam zgody na kamerę"}, "powody idą przez tr(), poza tym jednym, po którym poznaje go kamera.py", goly)
sprawdz('"nie mam zgody na kamerę"' in (KOD / "kamera.py").read_text("utf-8"), "a kamera.py dalej na niego czeka")

# ---- prawdziwy notch ----
wyspa.zbuduj()
notch, przyszlo = wyspa.Wyspa("--bez-okna"), []
notch.na_zdarzenie = przyszlo.append


def patrz() -> dict:
    ile = len(przyszlo)
    notch("co_widac")
    w = czekaj(lambda: next((z for z in przyszlo[ile:] if z["t"] == "widac"), None)) or {"id": [], "napisy": [], "faza": "?"}
    return w | {"co": {i: n.replace(chr(160), " ") for i, n in zip(w["id"], w["napisy"])}}


def ustawione() -> list:
    return [z for z in przyszlo if z["t"] == "ustaw"]


czekaj(lambda: patrz()["id"])
sprawdz(patrz()["co"].get("ustawienia") == wg(pl="Ustawienia Owlhands", en="Owlhands settings", es="Ajustes de Owlhands"), "notch mówi w wybranym języku", patrz())
notch("panel")
czekaj(lambda: "jezyk pl" in patrz()["id"])
w = patrz()
sprawdz(not (obce := [n for i, n in w["co"].items() if POLSKIE.search(n) or n in SLOWNIK and i[:5] != "jezyk" and t(n) != n]), "w ustawieniach nic nie zostało po polsku", obce)
sprawdz(w["ciasno"] == [], "nazwy przełączników i suwaków mieszczą się razem ze wszystkimi swoimi położeniami", w["ciasno"])
sprawdz([w["co"][f"jezyk {j}"] for j in jezyk.JEZYKI] == list(jezyk.NAZWY.values()), "każdy język nazywa się po swojemu", w["co"])
sprawdz(w["jezyk"] == [J], "otwarte jest oko przy tym, który jest teraz", w["jezyk"])

inny = {"en": "es", "es": "pl"}[J]
notch("nacisnij", id=f"jezyk {J}")
notch("nacisnij", id=f"jezyk {inny}")
czekaj(ustawione)
sprawdz(ustawione() == [{"t": "ustaw", "co": "jezyk", "v": inny}], "kliknięcie w inny język mówi o nim Owlhands, a w ten sam nie robi nic", ustawione())
sprawdz(patrz()["jezyk"] == [inny], "i od razu widać nowy wybór", patrz()["jezyk"])
notch("ustawienia", jezyk=J, plany=[{"nr": 7, "kiedy": "8:00", "co": "abc", "blisko": 0.5}])
sprawdz(czekaj(lambda: patrz()["jezyk"] == [J]), "zmiana, która się nie udała, wraca na stare miejsce", patrz()["jezyk"])
sprawdz(patrz()["co"].get("plan7") == wg(pl="Usuń z planu: 8:00, abc", en="Remove from the plan: 8:00, abc", es="Quitar del plan: 8:00, abc"), "pola wchodzą na swoje miejsca", patrz()["co"])
notch("panel")   # przyjmuje tylko otwarcie: panel zostaje
notch("nacisnij", id="ustawienia")

# ---- praca i pytania ----
notch("dziala", tekst=t("Zastanawiam się"))
sprawdz(czekaj(lambda: patrz()["faza"] == "mysli"), "„Zastanawiam się” jest rozpoznane także po przetłumaczeniu", patrz())
dlugi = "Dear Anna, thank you for the lovely evening and the book you lent me"
notch("dziala", tekst=wg(pl=f"Piszę „{dlugi}”", en=f"Typing “{dlugi}”", es=f"Escribo «{dlugi}»"))
sprawdz(czekaj(lambda: patrz()["co"].get("tekst") == t("Wpisuję tekst")), "długi wpisywany tekst nie powtarza się na wyspie", patrz())
notch("pyta", tekst="OK?")
sprawdz(czekaj(lambda: patrz()["co"].get("nie") == "No") and patrz()["co"]["tak"] == wg(pl="Tak", en="Yes", es="Sí"), "zgoda: przyciski w wybranym języku", patrz())
notch("zgoda", tak=False)
notch("przerwane")
sprawdz(czekaj(lambda: patrz()["co"].get("tekst") == wg(pl="Przerwane", en="Stopped", es="Detenido")), "przerwana praca", patrz())
notch("spoczynek")
notch("cofnij", nr=1, tekst="abc", ile=0.2)
sprawdz(czekaj(lambda: patrz()["co"].get("cofnij", "").startswith(wg(pl="Cofnij. ", en="Undo. ", es="Deshacer. "))), "cofanie: przycisk ma swoje słowo", patrz())

# ---- widgety i liczby ----
notch("widget", nr=1, rodzaj="tablica", tytul="x", wiersze=[[{"zmienna": "a", "wartosc": 12345.5}], [{"liczba": "{a}", "opis": "a"}], [{"liczba": "{a > 1}", "opis": "b"}],
      [{"nazwa": "c", "wartosc": "{a / 10000:2} €"}], [{"licznik": "n", "od": 0, "do": 9, "krok": 1, "wartosc": 2, "nazwa": "Nr"}], [{"przelacznik": "p", "wartosc": True, "nazwa": "P"}], [{"pozycja": "q", "z": True}]])
czekaj(lambda: patrz()["faza"] == "widget" and "Nr" in str(patrz()["napisy"]))
opis = patrz()["co"]["tekst"]
sprawdz(wg(pl="12 345,5", en="12,345.5: a", es="12.345,5: a") in opis, "liczba z tysiącami i ułamkiem", opis)
sprawdz(wg(pl="1,23", en="1.23 €", es="1,23 €") in opis, "kwota", opis)
sprawdz(wg(pl="tak: b", en="yes: b", es="sí: b") in opis, "prawda i fałsz ze wzoru", opis)
sprawdz(wg(pl="", en="q, done", es="q, hecho") in opis and wg(pl="", en="P, on", es="P, activado") in opis, "co odhaczone i co włączone", opis)
sprawdz(wg(pl="", en="Nr: more", es="Nr: más") in patrz()["napisy"], "przyciski licznika dla czytnika ekranu", patrz()["napisy"])
notch("widget", nr=2, rodzaj="aplikacja", nazwa="L", kod="const widok = () => [{tekst: [liczba(1234.5), liczba(12345), liczba(-1234567.891)].join(' / ')}]")
ma = wg(pl="", en="1,234.50 / 12,345 / -1,234,567.89", es="1234,50 / 12.345 / -1.234.567,89")
sprawdz(czekaj(lambda: ma in patrz()["co"].get("tekst", "")), "liczba() w mini aplikacji pisze tak samo", patrz())
notch("widget", nr=3, rodzaj="minutnik", tytul="Pasta", sekundy=480)
sprawdz(czekaj(lambda: re.search(wg(pl="", en=r"^Pasta, [78]:\d\d left$", es=r"^Pasta, quedan [78]:\d\d$"), patrz()["co"].get("tekst", ""))), "minutnik mówi, ile zostało", patrz())
notch("widget", nr=4, rodzaj="minutnik", tytul="Pasta", sekundy=1)
sprawdz(czekaj(lambda: patrz()["co"].get("tekst") == wg(pl="", en="Pasta: done.", es="Pasta: listo.")), "a na koniec, że gotowe", patrz())
notch.zamknij()

# ---- bez środowiska: po polsku ----
czyste = {k: v for k, v in os.environ.items() if not k.startswith("OWLHANDS_")}
for opis, srodowisko in (("bez zmiennych", czyste), ("nieznany język", {**os.environ, "OWLHANDS_JEZYK": "de"}), ("bez słowników", {**os.environ, "OWLHANDS_SLOWNIKI": "/nie/ma"})):
    p = subprocess.Popen([str(wyspa.PROGRAM), "--bez-okna"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=srodowisko)
    p.stdin.write('{"t":"co_widac"}\n')
    p.stdin.flush()
    odpowiedz = p.stdout.readline()
    p.stdin.close()   # koniec wejścia kończy program
    p.wait(timeout=10)
    sprawdz("Ustawienia Owlhands" in odpowiedz, f"notch {opis} zostaje przy polskim", odpowiedz)

# ---- gdzie łamie się wiersz ----
ZDANIA = wg(pl=[], en=[
    "I found the file you were looking for in the folder with the photos from your trip to the mountains, and I put a copy on the desktop.",
    "Your meeting with Anna is tomorrow at 10:00 AM, but the room is a bit too small for the number of people who said they would come.",
    "I can’t open this page because the site is asking for a password, so I left it as it was and you can do it whenever you have a moment.",
    "The train leaves at 5:42 p.m. from platform 3, and it’s the last one today that goes all the way to the airport without a change."], es=[
    "He encontrado el archivo que buscabas en la carpeta con las fotos de tu viaje a la montaña y he dejado una copia en el escritorio.",
    "Tu reunión con Ana es mañana a las 10:00, pero la sala es un poco pequeña para el número de personas que dijeron que iban a venir.",
    "No puedo abrir esta página porque el sitio pide una contraseña, así que la he dejado como estaba y puedes hacerlo cuando tengas un momento.",
    "El tren sale a las 17:42 h. del andén 3 y es el último de hoy que llega hasta el aeropuerto sin que tengas que cambiar de línea."])
NIE_NA_KONCU = set(wg(pl="", en="a an the of in on at to for from with and but or i my your it’s", es="a de del en el la los las un una y o que con por para se tu su al sin").split())
p = subprocess.run([str(wyspa.PROGRAM), "--uklad"], input="\n".join(ZDANIA) + "\n", capture_output=True, text=True, check=True)
wiersze = [w for linia in p.stdout.splitlines() for w in json.loads(linia)["wiersze"][:-1]]
zle = [w for w in wiersze if re.split(r"\s+", w.strip())[-1].lower() in NIE_NA_KONCU]
sprawdz(len(wiersze) >= 4 and not zle, "wiersz nie kończy się słowem, które czeka na następne", zle or wiersze)

print("\nBŁĘDY:" if BLEDY else "\nWszystko przeszło.", *BLEDY)
sys.exit(bool(BLEDY))
