"""Czy to ta sama aplikacja. macOS trzyma Safari w /System/Volumes/Preboot/…, a /Applications/Safari.app to tylko skrót do niego:
zwykłe porównanie ścieżek mówiło, że Safari nie działa i nigdy nie jest na wierzchu. Nic nie dotyka Maca."""
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace as N

sys.path.insert(0, str(Path(__file__).parent.parent))
import atrapa  # noqa: E402
import okna  # noqa: E402
import przod  # noqa: E402
import skroty  # noqa: E402
import sowa2  # noqa: E402

WYKONAJ = atrapa.WYKONAJ  # prawdziwe, bo atrapa podmienia je na udawane

BLEDY = []


def sprawdz(jest, ma, opis):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis)
    if jest != ma:
        BLEDY.append(opis)


kat = Path(os.path.realpath(tempfile.mkdtemp()))
(kat / "prawdziwe" / "Safari.app").mkdir(parents=True)
(kat / "Inna.app").mkdir()
(kat / "Safari.app").symlink_to(kat / "prawdziwe" / "Safari.app")
SKROT, PRAWDZIWA, INNA = (str(kat / p) for p in ("Safari.app", "prawdziwe/Safari.app", "Inna.app"))


def apl(sciezka, pid=1):
    return N(bundleURL=lambda: sciezka and N(path=lambda: sciezka), isTerminated=lambda: False, processIdentifier=lambda: pid, ukryte=[])


safari, bez_paczki = apl(PRAWDZIWA, 7), apl(None, 9)
pulpit = N(runningApplications=lambda: [bez_paczki, apl(INNA, 8), safari], frontmostApplication=lambda: safari)
for modul in (okna, skroty, sowa2):
    modul.AppKit = N(NSWorkspace=N(sharedWorkspace=lambda: pulpit))
przod.bez_okna, przod.aplikacja = (lambda pid: False), (lambda: pulpit.frontmostApplication())

sprawdz(okna.proces(SKROT) is safari, True, "działająca aplikacja znaleziona przez skrót do niej")
sprawdz(okna.proces(PRAWDZIWA) is safari, True, "i przez prawdziwą ścieżkę")
sprawdz(okna.proces(str(kat / "Nie ma.app")), None, "nieistniejąca: brak")
sprawdz(sowa2.Sowa2.na_wierzchu(SKROT), True, "aplikacja na wierzchu rozpoznana przez skrót")
sprawdz(sowa2.Sowa2.na_wierzchu(INNA), False, "inna aplikacja nie jest na wierzchu")
pulpit.frontmostApplication = lambda: None
sprawdz(sowa2.Sowa2.na_wierzchu(SKROT), False, "nic na wierzchu")
sprawdz(skroty.ta_sama(safari, SKROT), True, "to samo porównanie w skrótach bez modelu")

# ---- minimalizowanie: każdy program, także na pełnym ekranie i taki, który okna schować nie pozwala ----
class Okno(dict):
    pass


ekran = N(aplikacja=Okno())


def ustaw(el, nazwa, wartosc):
    if nazwa == "AXMinimized" and (el.get("uparte") or el.get("AXFullScreen")):  # macOS nie minimalizuje okna na pełnym ekranie
        return -25200
    el[nazwa] = wartosc
    return 0


okna.AX = N(AXUIElementCreateApplication=lambda pid: ekran.aplikacja, AXUIElementSetMessagingTimeout=lambda *a: 0, AXUIElementSetAttributeValue=ustaw)
okna._atrybut = lambda el, nazwa: el.get(nazwa)
okna.time.sleep, spij = (lambda s: spij(min(s, 0.02))), okna.time.sleep


def mini(*wszystkie):
    ekran.aplikacja = Okno(AXFocusedWindow=wszystkie[0] if wszystkie else None, AXWindows=list(wszystkie))
    return okna.uloz([("Program", SKROT, "zminimalizuj")])[0], [bool(o.get("AXMinimized")) for o in wszystkie], bool(ekran.aplikacja.get("AXHidden"))


sprawdz(mini(Okno()), (True, [True], False), "zwykłe okno idzie do Docka")
sprawdz(mini(Okno(AXFullScreen=True)), (True, [True], False), "okno na pełnym ekranie najpierw z niego wychodzi")
sprawdz(mini(Okno(AXMinimized=True), Okno()), (True, [True, True], False), "gdy główne okno już schowane, chowa to, które widać")
sprawdz(mini(Okno(AXMinimized=True)), (True, [True], False), "wszystko już schowane: nic do roboty")
sprawdz(mini(Okno(uparte=True)), (True, [False], True), "program bez minimalizacji zostaje ukryty")
sprawdz(mini(), (True, [], True), "program, który nie pokazuje okien (np. gra), też")
sprawdz(okna.uloz([("Brak", str(kat / "Nie ma.app"), "zminimalizuj")]), [False], "programu, który nie działa, nie ma jak schować")
plan = {"akcja": "minimalizuj", "aplikacja": ("Program", SKROT), "opis": ""}
ekran.aplikacja = Okno(AXFocusedWindow=Okno(uparte=True))
sprawdz((WYKONAJ(plan), ekran.aplikacja.get("AXHidden")), (True, True), "skrót bez modelu robi to tą samą drogą")
bylo, pulpit.runningApplications, schowane = pulpit.runningApplications, lambda: [apl(PRAWDZIWA, 77), safari], []
przod.bez_okna, stare_mini, okna.zminimalizuj = (lambda pid: pid == 77), okna.zminimalizuj, lambda pid: schowane.append(pid) or True
sprawdz((WYKONAJ(plan), schowane), (True, [7]), "obok działa kopia bez okna: chowa tę, którą widać")
pulpit.runningApplications, przod.bez_okna, okna.zminimalizuj = bylo, (lambda pid: False), stare_mini

# ---- układ okna zna też macOS, inaczej przy zmianie ekranów przywróci swój ----
nacisniete = []
okna.AX.AXUIElementPerformAction = lambda el, co: nacisniete.append((el.get("AXIdentifier"), co)) or 0
okna.AX.AXValueCreate = lambda rodzaj, wartosc: wartosc
okna.AX.kAXValueCGSizeType = okna.AX.kAXValueCGPointType = 0
okna.obszar = lambda m: (0, 33, 1728, 1023)
okna._ramka = lambda w: (*w.get("AXPosition", (200, 300)), *w.get("AXSize", (700, 400)))
menu_okno = Okno(AXTitle="Okno", AXChildren=[Okno(AXChildren=[Okno(AXIdentifier="performZoom:"), Okno(AXChildren=[Okno(AXChildren=[
    Okno(AXIdentifier=i) for i in ("_zoomFill:", "_zoomLeft:", "_zoomRight:", "_zoomTop:", "_zoomBottom:")])])])])
for uklad, polecenie in (("lewa_polowa", "_zoomLeft:"), ("prawa_polowa", "_zoomRight:"), ("wypelnij", "_zoomFill:"), ("gorna_polowa", "_zoomTop:"), ("dolna_polowa", "_zoomBottom:")):
    nacisniete.clear()
    ekran.aplikacja = Okno(AXFocusedWindow=Okno(AXTitle="A"), AXMenuBar=Okno(AXChildren=[Okno(AXTitle="Plik"), menu_okno, Okno(AXTitle="Pomoc")]))
    sprawdz((okna.uloz([("Program", SKROT, uklad)]), [n for n in nacisniete if n[1] == "AXPress"]), ([True], [(polecenie, "AXPress")]), f"macOS wie o układzie {uklad}")
ekran.aplikacja = Okno(AXFocusedWindow=Okno(AXTitle="A"), AXMenuBar=Okno(AXChildren=[Okno(AXTitle="Plik")]))
sprawdz(okna.uloz([("Program", SKROT, "lewa_polowa")]), [True], "program bez takiego menu też daje się ustawić")

# aplikacje w podfolderach (np. z CrossOvera) też są znane, a programy schowane w środku innych aplikacji nie
for p in ("Gry/Steam/Miasta II.app", "Pakiet/Edytor.app", "Inna.app/Contents/Pomocnik.app", "Narzedzia/Sterownik.bundle/Instalator.app"):
    (kat / p).mkdir(parents=True)
skroty.KATALOGI, skroty._APLIKACJE = [str(kat)], None
pulpit.runningApplications = lambda: []
sprawdz([bool(skroty.znajdz_aplikacje(n)) for n in ("Miasta II", "Edytor", "Inna", "Pomocnik", "Instalator")], [True, True, True, False, False], "aplikacje w podfolderach")

print("\nBŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))
