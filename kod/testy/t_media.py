"""To, co gra na Macu, głośność i jasność: na udawanym systemie, więc test niczego użytkownikowi nie włącza i nie ścisza."""
import os
import threading
import time

import przebieg
from przebieg import BLEDY, linie, s, silnik, sowa2, sprawdz, tekst, zadanie
from udawany_ekran import Ekran, el
import media
import skroty


class System:
    """Mac z odtwarzaczami. po: ile sekund po poleceniu program naprawdę przestaje albo zaczyna wydawać dźwięk."""

    def __init__(self, gra=(), pauzuje=(), wznawia=(), glosnosc=.5, po=.05, jasnosc=.5):
        self.graja, self.pauzuje, self.wznawia, self.po = dict(gra), set(pauzuje), dict(wznawia), po
        self.g, self.cicho, self.j, self.wyslane = glosnosc, False, jasnosc, []

    def gra(self): return dict(self.graja)

    def polecenie(self, co):
        self.wyslane.append(co)

        def skutek():
            if co == "pauza":
                self.graja = {p: b for p, b in self.graja.items() if p not in self.pauzuje}
            if co == "dalej":
                self.graja |= self.wznawia
        threading.Timer(self.po, skutek).start()

    def przewin(self, sekunda): self.wyslane.append(sekunda)
    def glosnosc(self): return self.g
    def ustaw_glosnosc(self, x): self.g = x
    def wyciszone(self): return self.cicho
    def wycisz(self, tak): self.cicho = tak
    def wyjscie(self): return "Telewizor LG"
    def jasnosc(self): return self.j
    def ustaw_jasnosc(self, x): self.j = x


SPOTIFY, KARTA, CLAUDE = (10, "com.spotify.client"), (20, "com.apple.WebKit.GPU"), (30, "com.anthropic.claudefordesktop.helper")


def zrob(system, nazwa, co):
    media.system = system
    t = time.time()
    try:
        return media.zrob(nazwa, co), round(time.time() - t, 1)
    except media.NieWyszlo as b:
        return f"BŁĄD {b}", round(time.time() - t, 1)


print("--- odtwarzanie")
u = System([SPOTIFY, CLAUDE], {10})
sprawdz((zrob(u, "odtwarzanie", "pauza"), u.wyslane), (("Zatrzymane.", 0.1), ["pauza"]), "pauza: dokładne polecenie, a nie przełącznik, i widać, że program ucichł")
sprawdz(zrob(System([SPOTIFY], {10}, po=.7), "odtwarzanie", "pauza")[0], "Zatrzymane.", "program cichnie dopiero po chwili")
sprawdz(zrob(System([CLAUDE]), "odtwarzanie", "pauza")[0].startswith("BŁĄD Pauza wysłana, ale"), True, "coś dalej trzyma dźwięk: nie twierdzi, że zatrzymała")
sprawdz(zrob(System(), "odtwarzanie", "pauza")[0].startswith("BŁĄD Żaden program nie wydaje teraz dźwięku"), True, "cisza: nie ma czego zatrzymać, oceni to model")
sprawdz(zrob(System(wznawia=[SPOTIFY]), "odtwarzanie", "dalej")[0], "Gra dalej.", "wznowienie")
sprawdz(zrob(System(), "odtwarzanie", "dalej")[0].startswith("BŁĄD Nic nie zaczęło grać"), True, "nie ma czego wznowić")
u = System([KARTA])
sprawdz((zrob(u, "odtwarzanie", "następny")[0], zrob(u, "odtwarzanie", "poprzedni")[0], u.wyslane), ("Następny utwór.", "Poprzedni utwór.", ["następny", "poprzedni"]), "następny i poprzedni")
u = System([KARTA])
sprawdz((zrob(u, "odtwarzanie", "od 1:30")[0], zrob(u, "odtwarzanie", "od 1:02:03")[0], u.wyslane), ("Od 1:30.", "Od 1:02:03.", [90, 3723]), "przewinięcie do minuty")

print("--- głośność i jasność")
u = System(glosnosc=.68)
sprawdz([zrob(u, "głośność", x)[0] for x in ("+10", "-20", "30", "30%", "150", "0")], ["Głośność 78%.", "Głośność 58%.", "Głośność 30%.", "Głośność 30%.", "Głośność 100%.", "Głośność 0%."], "do wartości i o tyle")
u = System(glosnosc=.06)
sprawdz(zrob(u, "głośność", "-12")[0], "Głośność 3%.", "ciszej przy cichym: ma być słychać, że ciszej, a nie wcale")
u = System(glosnosc=.4)
sprawdz((zrob(u, "głośność", "wycisz")[0], u.cicho, zrob(u, "głośność", "włącz")[0], u.cicho), ("Dźwięk wyciszony.", True, "Dźwięk włączony, głośność 40%.", False), "wyciszenie i z powrotem")
u.cicho = True
sprawdz((zrob(u, "głośność", "+10")[0], u.cicho), ("Głośność 50%.", False), "głośniej przy wyciszonym też ma być słychać")
u = System(glosnosc=.4)
u.wycisz = lambda tak: None   # głośność da się ustawić, wyciszenia to wyjście nie zna
sprawdz((zrob(u, "głośność", "wycisz")[0], u.g, zrob(u, "głośność", "włącz")[0], u.g > .1), ("Dźwięk wyciszony.", 0, "Dźwięk włączony, głośność 25%.", True), "wyjście bez wyciszania: naprawdę milknie, a nie tylko tak mówi")
u.cicho, u.g = True, 0
sprawdz(zrob(u, "głośność", "włącz")[0], "Dźwięk włączony, głośność 25%.", "włączony na zerze dalej by milczał")
sprawdz(zrob(System(glosnosc=None), "głośność", "30")[0], "BŁĄD Głośności wyjścia „Telewizor LG” nie da się ustawić z Maca. Powiedz to użytkownikowi albo użyj suwaka w programie, który gra.", "telewizor ma własną głośność")
sprawdz([zrob(System(), "jasność", x)[0] for x in ("+10", "-10", "70")], ["Jasność 60%.", "Jasność 40%.", "Jasność 70%."], "jasność")
sprawdz(zrob(System(jasnosc=None), "jasność", "70")[0].startswith("BŁĄD"), True, "ekran bez sterowania jasnością")

print("--- linie modelu")
sprawdz([linie.rozbierz(l) for l in ("odtwarzanie pauza", "odtwarzanie od 0:48", "głośność 30%", "głośność +10", "glosnosc -10", "głośność wycisz", "jasność 70")],
        [("media", {"czego": "odtwarzanie", "co": "pauza"}), ("media", {"czego": "odtwarzanie", "co": "od 0:48"}), ("media", {"czego": "głośność", "co": "30"}), ("media", {"czego": "głośność", "co": "+10"}),
         ("media", {"czego": "głośność", "co": "-10"}), ("media", {"czego": "głośność", "co": "wycisz"}), ("media", {"czego": "jasność", "co": "70"})], "zapis")
sprawdz([linie.rozbierz(l) for l in ("Głośność jest w sam raz.", "odtwarzanie filmu trwa")], [None, None], "zwykłe zdanie to nie polecenie")
media.system = System([SPOTIFY], {10})
odp, _, pytan = zadanie("Zapauzuj Spotify, bo dzwoni telefon", Ekran(), "odtwarzanie pauza\n= Zatrzymałam muzykę.")
sprawdz((odp, pytan, przebieg.obrazy(1)), (["Zatrzymałam muzykę."], 1, -1), "model pisze jedną linię i nie ogląda skutku, bo sprawdził go program")
media.system = System([SPOTIFY], {10})
odp, _, pytan = zadanie("Zapauzuj Spotify, bo dzwoni telefon", Ekran(), "odtwarzanie pauza")
sprawdz((odp, pytan), (["Zatrzymane."], 1), "gdy sam nic nie powie, zostaje zdanie programu")
media.system = System([CLAUDE])
odp, _, pytan = zadanie("Zapauzuj to w tle", Ekran(el("Wstrzymaj")), "odtwarzanie pauza\n= Zatrzymałam.", "klik „Wstrzymaj”\n= Zatrzymałam film.", "OK")
sprawdz((odp, "Pauza wysłana, ale" in tekst(1)), (["Zatrzymałam film."], True), "gdy nie ucichło, model dowiaduje się i robi to na ekranie")

print("--- bez modelu")
s.dosw.odruch = lambda polecenie: None


def powiedz(zdanie, system, *rundy):
    """Czy zrobił to skrót: (odpowiedź, ile razy pytano model)."""
    media.system = system
    silnik.rundy, silnik.pytania = list(rundy) or ["= Model."], []
    s.dialog.clear()
    z = s.wykonaj_zadanie(zdanie, time.time())
    if z is not None:
        z.gotowe.wait(10)
        time.sleep(.05)
    return [x[2] for x in s.dialog if x[1] == "sowa"], len(silnik.pytania)


GRA = lambda **k: System([SPOTIFY], {10}, **k)   # noqa: E731
for zdanie, ma in (("Zatrzymaj muzykę.", "Zatrzymane."), ("Dobra, zapauzuj to, co leci w tle.", "Zatrzymane."), ("Zapauzuj wideo.", "Zatrzymane."), ("Zatrzymaj film.", "Zatrzymane."), ("Wyłącz tę muzykę.", "Zatrzymane."), ("Pauza.", "Zatrzymane."),
                   ("Następny utwór.", "Następny utwór."), ("Puść następną piosenkę.", "Następny utwór."), ("Przełącz na kolejny kawałek.", "Następny utwór."), ("Poprzednia piosenka.", "Poprzedni utwór."),
                   ("Ścisz.", "Głośność 38%."), ("Trochę ciszej.", "Głośność 44%."), ("Głośniej.", "Głośność 62%."), ("Zrób dużo głośniej.", "Głośność 75%."), ("Ścisz do 10%.", "Głośność 10%."), ("Ścisz muzykę do dziesięciu procent.", None),
                   ("Ustaw głośność na 30 procent.", "Głośność 30%."), ("Ustaw głośność na pół.", "Głośność 50%."), ("Głośność na maksa.", "Głośność 100%."), ("Daj głośność na połowę.", "Głośność 50%."), ("Ustaw głośność na zero.", "Głośność 0%."),
                   ("Ustaw głośność na maksimum.", "Głośność 100%."), ("Ustaw jasność ekranu na połowę.", "Jasność 50%."), ("Jasność ekranu na maksa.", "Jasność 100%."), ("Ścisz do połowy.", None), ("Zrób głośniej o połowę.", None), ("Jasność na maksa.", None), ("Wycisz dźwięk.", "Dźwięk wyciszony."), ("Rozjaśnij ekran.", "Jasność 62%."), ("Przyciemnij trochę ekran.", "Jasność 44%."), ("Ustaw jasność ekranu na 80%.", "Jasność 80%."),
                   ("Wznów muzykę.", None), ("Wycisz mikrofon.", None), ("Wycisz się.", None), ("Zatrzymaj agenta.", None), ("Zatrzymaj nagrywanie.", None), ("Wyłącz film.", None), ("Trochę jaśniej.", None), ("Następna stacja.", None), ("Następna strona.", None),
                   ("Zatrzymaj muzykę i otwórz Safari.", None), ("Nie zatrzymuj muzyki.", None), ("Czy muzyka gra głośniej?", None),
                   ("Zmniejsz jasność.", None), ("Zwiększ jasność.", None), ("Ustaw jasność na 80%.", None), ("Zmniejsz jasność ekranu.", "Jasność 38%.")):   # sama „jasność” to też suwak w zdjęciu
    odp, pytan = powiedz(zdanie, GRA())
    sprawdz((odp, pytan), (["Model."], 1) if ma is None else ([ma], 0), f"„{zdanie}” {'dla modelu' if ma is None else 'od razu'}")
sprawdz(powiedz("Ścisz.", System())[1], 1, "gdy nic nie gra, „ścisz” mogło być do kogoś w pokoju: ocenia model")
sprawdz(powiedz("Ustaw głośność na 30%.", System())[1], 0, "liczba mówi, że chodzi o Maca, także w ciszy")
u = GRA(glosnosc=.4)
u.cicho = True
sprawdz((powiedz("Włącz dźwięk.", u), u.cicho), ((["Dźwięk włączony, głośność 40%."], 0), False), "„włącz dźwięk” na wyciszonym Macu")
odp, pytan = powiedz("Włącz dźwięk.", GRA(glosnosc=.4), "klik „Włącz dźwięk”\n= Włączyłam dźwięk w filmie.", "OK")
sprawdz((pytan >= 1, "Dźwięk Maca jest włączony" in tekst(0)), (True, True), "Mac nie jest wyciszony, więc chodzi o film albo stronę: przejmuje model i wie dlaczego")
skroty.dokladna = lambda t, *a: ("Spotify", "/Applications/Spotify.app") if "spotify" in t.lower() else None
media.pakiet = lambda sciezka: "com.spotify.client"
sprawdz(powiedz("Zatrzymaj muzykę na Spotify.", GRA()), (["Zatrzymane."], 0), "z nazwą programu, który właśnie gra")
u = System([KARTA], {20})
sprawdz((powiedz("Zatrzymaj muzykę na Spotify.", u)[1], u.wyslane), (1, []), "gra co innego niż to, o co chodzi: decyduje model, a system nie dostaje polecenia")
odp, pytan = powiedz("Zatrzymaj muzykę.", System([CLAUDE]), "klik „Pauza”\n= Zatrzymałam.", "= Zatrzymałam.")
sprawdz((pytan >= 1, "od razu poszło „odtwarzanie pauza”" in tekst(0)), (True, True), "nie ucichło: przejmuje model i wie, co już było")
u = System([SPOTIFY], {10}, wznawia=[SPOTIFY])
sprawdz((powiedz("Zatrzymaj muzykę.", u), powiedz("Wznów muzykę.", u)), ((["Zatrzymane."], 0), (["Gra dalej."], 0)), "co Sowa sama zatrzymała, to sama wznowi")

oddane, stare_oddaj = [], s.moj_ekran.oddaj
s.moj_ekran.oddaj = lambda *a: oddane.append(1)
powiedz("Zatrzymaj muzykę.", GRA())
sprawdz(oddane, [], "pauza nie zabiera okna, na którym Sowa właśnie pracuje u siebie")
s.moj_ekran.oddaj = stare_oddaj

print("--- w trakcie pracy")
media.system, w_trakcie = System([SPOTIFY], {10}), []
odp, _, pytan = zadanie("Zrób porządek w notatkach", Ekran(el("Nowa")), "czekaj 1\n= Zrobione.", "OK", w_trakcie=lambda z: w_trakcie.append((s.wykonaj_zadanie("Ścisz muzykę.", time.time()) is z, list(z.dopiski), media.system.g)))
sprawdz((w_trakcie, odp), ([(True, [], .38)], ["Zrobione."]), "„ścisz muzykę” działa od razu i nie zmienia tego, co Sowa właśnie robi")

print("\nBŁĘDY:", BLEDY or "brak", flush=True)
os._exit(bool(BLEDY))
