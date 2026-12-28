"""Główna rozmowa po angielsku i po hiszpańsku: „stop” zatrzymuje, „para” jako „dla” nie, „no” to odmowa, a pytania, błędy i kroki w notchu są w języku użytkownika."""
from w_jezyku import J  # musi być pierwszy: puszcza ten plik raz po angielsku i raz po hiszpańsku

import ast
import re
import time
from pathlib import Path
from types import SimpleNamespace

import przebieg
from przebieg import atrapa, el, linie, s, silnik, sowa2, zadanie
from udawany_ekran import Ekran

import ciaglosc  # noqa: E402
import mozg  # noqa: E402
import narzedzia  # noqa: E402
import okna  # noqa: E402
import tablica  # noqa: E402

BLEDY = []
EN = J == "en"
CIAPKI = "“”" if EN else "«»"


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:900]}"))
    if not warunek:
        BLEDY.append(opis)


def jj(en, es): return en if EN else es
def c(tekst): return CIAPKI[0] + tekst + CIAPKI[1]


POLSKIE = re.compile(r"[ąćęłńśźżĄĆĘŁŃŚŹŻ„]|\b(?:nie|tak|czy|jest|to jest|tutaj|przy|klik|klikam|otwieram|zamykam|pisz|agentowi|ekran|limit krok|sesja|gotowe|programie|aplikacj\w*)\b", re.I)
def polski(tekst): return POLSKIE.search(str(tekst).replace("\xa0", " "))


print("--- instrukcje")
SYSTEM = sowa2.SYSTEM
sprawdz(jj("Na koniec napisz po angielsku", "Na koniec napisz po hiszpańsku") in SYSTEM and jj("mówi do Ciebie po angielsku", "mówi do Ciebie po hiszpańsku") in SYSTEM, "model wie, w jakim języku mówi użytkownik i w jakim ma pisać")
sprawdz(not re.search(r"(?:napisz|pisz|piszesz|odpowiadaj|słów) po polsku|formie żeńskiej", SYSTEM), "i nigdzie nie każe mu pisać po polsku", re.findall(r".{30}po polsku.{30}", SYSTEM))
sprawdz("„Pokazuję.”" not in SYSTEM and "„Otworzyłam Safari.”" not in SYSTEM and "**17:42**.”" not in SYSTEM, "przykłady odpowiedzi nie są polskie")
sprawdz(jj("5:42 PM", "a las **17:42**") in SYSTEM, "godziny tak, jak się je tam pisze")


class Szpieg(str):
    """Zapamiętuje, czego przerob_instrukcje nie znalazło: po podmianie języka każde miejsce musi dalej istnieć."""
    brak = []

    def replace(self, a, b, *ile):
        if a not in self:
            Szpieg.brak.append(a)
        return Szpieg(str.replace(self, a, b, *ile))


linie.przerob_instrukcje(Szpieg(SYSTEM), okna.UKLADY)
sprawdz(not Szpieg.brak, "przeróbka instrukcji na linie trafia w każde miejsce", Szpieg.brak)
opisy = {f.name: f for f in s.funkcje(SimpleNamespace(z_przycisku=lambda: False), SimpleNamespace(sowa=s)) if hasattr(f, "to_dict")}
opis = {n: str(f.to_dict()) for n, f in opisy.items()}
moje = [n for n, f in opisy.items() if f.func.__module__ == "sowa2"]   # reszta należy do innych plików
sprawdz(len(moje) > 10 and not (zle := [n for n in moje if "po polsku" in opis[n]]), "opis żadnego narzędzia z sowa2 nie każe pisać po polsku", (moje, zle))
sprawdz(jj("I opened a new tab.", "He abierto una pestaña nueva.") in opis["zakoncz"] and jj("pełna treść po angielsku", "pełna treść po hiszpańsku") in opis["zlec_agentowi"], "a odpowiedź i zadanie agenta mają język użytkownika")
klocki = [l[2:] for l in linie.OPIS_WIDGETU.splitlines() if l.startswith("| ")][1:]
zle = [k for k in klocki if any("tekst" in q for w in tablica.wiersze(k) for q in w)]
sprawdz(len(klocki) > 5 and not zle, "przetłumaczone przykłady widgetów dalej są poprawnymi klockami", zle)
sprawdz(not re.search("„(?:to|ten drugi|tamta strona)”", ciaglosc.PROSBA), "notatka do nowej rozmowy: przykłady w języku użytkownika")
sprawdz(linie.rozbierz(f"klik {c('Save')}") == linie.rozbierz("klik „Save”") and linie.rozbierz(f"klik {c('Save')}") is not None, "nazwa w cudzysłowie tego języka też jest nazwą", linie.rozbierz(f"klik {c('Save')}"))

print("--- słowa")
STOP = jj(["Stop.", "stop", "No, stop", "Please stop it", "Cancel that", "Stop! Not that tab", "wait, stop", "quit it"],
          ["Para.", "para", "¡Para!", "No, para", "Para ya", "para, para", "Oye, para, que no es ese", "Detente", "¡Alto!", "Basta ya", "Cancélalo", "cancela eso", "Deja de buscar", "para de hacer eso", "Puedes parar",
           "Stop", "Para, por favor", "Sowa, para", "Owlhands, para", "Pare", "Pará", "deténgase"])
NIE_STOP = jj(["Don't stop", "Don’t stop the music", "Where is the bus stop?", "a non-stop flight", "Open Safari", "No, the other one"],
              ["Ábrelo para mí", "ábrelo para", "Recuérdamelo para mañana", "Para mañana a las ocho, recuérdame llamar", "¿Para qué sirve esto?", "No, para nada", "Pon el volumen más alto", "Busca un hotel para dos personas", "No pares",
               "basta con eso", "sin parar", "Bueno, para mí está bien", "Escribe un correo para Ana", "no, el otro"])
sprawdz(not (zle := [x for x in STOP if not sowa2.STOP.search(x)]), "każde z tych zdań zatrzymuje", zle)
sprawdz(not (zle := [x for x in NIE_STOP if sowa2.STOP.search(x)]), "a te nie", zle)
sprawdz(all(s.czy_stop(x) for x in jj(["Stop.", "Owlhands, stop!"], ["Para.", "¡Para!", "Owlhands, para.", "Detente."])) and not any(map(s.czy_stop, jj(["Stop the timer."], ["Para el temporizador.", "Para mañana."]))),
        "gdy nic nie trwa, „stop” musi być całym zdaniem")
sprawdz(all(sowa2.SCHOWAJ.fullmatch(x) for x in jj(["hide it", "ok, hide the timer", "close the preview"], ["ocúltalo", "oculta el temporizador", "vale, escóndelo", "cierra la vista previa"]))
        and not any(sowa2.SCHOWAJ.fullmatch(x) for x in jj(["close the app", "hide it and open Mail"], ["cierra la aplicación", "quita la música y abre Mail"])), "schowanie widgetu, ale nie zamknięcie programu")
sprawdz(all(sowa2.POKAZUJE.fullmatch(x) for x in jj(["Here it is.", "Here you go.", "Done."], ["Aquí está.", "Aquí tienes.", "Listo."])) and sowa2.POKAZUJE.fullmatch(sowa2.widgety_mod.POKAZUJE)
        and not sowa2.POKAZUJE.fullmatch(jj("It takes 40 minutes by car.", "Son 40 minutos en coche.")), "samo „pokazuję” poznaje w tym języku")
sprawdz("no" not in sowa2.POTAKUJE and sowa2.NIE.search("No.") and not sowa2.TAK.search("No."), "„no” to odmowa, a nie potakiwanie")
sprawdz(sowa2.TAK.search(jj("Yes.", "Sí.")) and not sowa2.NIE.search(jj("Yes.", "Sí.")), "„tak” wygląda na zgodę")
sprawdz(all(sowa2.kaze_zamknac(x, "Safari") if hasattr(sowa2, "kaze_zamknac") else sowa2.O_PROGRAMACH.search(x) for x in jj(["close everything", "close the app"], ["cierra todo", "cierra la aplicación"]))
        and not any(sowa2.O_PROGRAMACH.search(x) for x in jj(["close all tabs", "the tabs, close all of them"], ["cierra todas las pestañas", "cierra la pestaña del todo"])), "„zamknij kartę” nie jest zgodą na zamknięcie programu")
sprawdz(all(sowa2.KONSOLA.search(x) and sowa2.ZMIENIA.search(y) for x, y in (("Terminal 1", "Zapisz"), ("Debug console", "Save"), ("Consola", "Guardar cambios"), ("konsola", "Aceptar"))), "napisy z ekranu poznaje w każdym języku naraz")
m = sowa2.SLOWO.match(jj("Hey Owlhands, open Safari", "Oye, Owlhands, abre Safari"))
sprawdz(m and m[1] == jj("open Safari", "abre Safari"), "woła się ją tak, jak się mówi", m)
sprawdz(not (zle := [x for x in jj(("Hi", "Hey", "OK", "Okay"), ("Hola", "Oye", "Hey", "Hi", "OK", "Okay")) if not (m := sowa2.SLOWO.match(f"{x}, Owlhands, stop")) or m[1] != "stop"]), "także po „cześć” i „okej”", zle)

print("--- na co trzeba wyraźnej prośby")
WIDZENIE = jj(["Watch my screen.", "Keep watching.", "keep an eye on my screen", "Watch my screen all the time", "look at my screen all the time", "Always watch the screen", "Can you see my screen from now on?", "No, watch my screen non-stop",
               "Turn on screen watching", "I want you to watch my screen", "Don’t. OK, watch my screen all the time"],
              ["Mira siempre mi pantalla.", "Mira mi pantalla todo el tiempo", "vigila mi pantalla", "Sigue mirando", "Quiero que mires siempre la pantalla", "No, mira mi pantalla todo el rato", "Activa la visión de la pantalla", "¿Puedes ver mi pantalla todo el tiempo?",
               "A partir de ahora mira mi pantalla", "No. Vale, vigila mi pantalla"])
NIE_WIDZENIE = jj(["see if it works", "look at this photo", "Look at my screen and tell me what this is", "Can you see it?", "keep looking", "move it to the other screen", "take a screenshot", "eyes on the road", "watch this video", "keep watching the movie", "always watch your step", "watch the game all the time", "I see", "watch my screen recording",
                   "it always looks like this", "I always watch movies on my screen", "Are you always watching my screen?", "what happens if you watch my screen",
                   "don’t watch my screen", "Do not watch my screen all the time", "Never watch my screen", "stop watching my screen", "Don't keep watching", "Turn off screen watching", "I don’t want you to watch my screen",
                   "Watch my screen all the time. No, don’t.", "Watch my screen\nnever mind", "do it without watching my screen"],
                  ["a ver qué pasa", "a ver si siempre funciona", "Mira esta foto", "Mira mi pantalla y dime qué es esto", "mira, siempre pasa lo mismo", "¿Puedes verlo?", "sigue buscando", "pásalo a la otra pantalla", "haz una captura de pantalla", "ponlo en pantalla completa",
                   "mira la pantalla de inicio siempre", "sigue mirando la película", "mira el partido todo el tiempo", "no mires mi pantalla", "No quiero que mires siempre mi pantalla", "nunca vigiles mi pantalla", "deja de mirar mi pantalla todo el tiempo", "No sigas mirando", "Desactiva la visión de la pantalla",
                   "Mira mi pantalla todo el tiempo. No, mejor no.", "Vigila mi pantalla\nolvídalo", "hazlo sin mirar mi pantalla todo el tiempo", "¿Por qué siempre miras mi pantalla?"])
sprawdz(not (zle := [x for x in WIDZENIE if not sowa2.prosi_o_widzenie(x)]), "stałe widzenie ekranu: te zdania o nie proszą", zle)
sprawdz(not (zle := [x for x in NIE_WIDZENIE if sowa2.prosi_o_widzenie(x)]), "a zwykłe zdania, pytania i przeczenia nie", zle)
POMIJANE = jj(["Stop ignoring Notes", "don’t skip Notes anymore", "You can look at Notes again", "look at Notes again", "You may watch YouTube", "No, stop skipping Notes"],
              ["Deja de ignorar Notas", "no omitas más Notas", "Ya puedes mirar Notas", "Vuelve a mirar Notas", "mira Notas otra vez"])
NIE_POMIJANE = jj(["see if it works again", "look at this photo again", "look at it again", "Ignore Notes", "don’t look at Notes again", "never watch Notes again", "Don’t stop ignoring Notes", "you can’t look at Notes", "open Notes again", "You can look at Notes again. No, don’t.", "see you again"],
                  ["a ver qué pasa otra vez", "mira esta foto otra vez", "vuelve a ver si funciona", "Ignora Notas", "no mires Notas otra vez", "No vuelvas a mirar Notas", "no dejes de ignorar Notas", "nunca vuelvas a ver Notas", "abre Notas otra vez", "Ya puedes mirar Notas. No, espera, no."])
sprawdz(not (zle := [x for x in POMIJANE if not sowa2.prosi_o_widzenie(x, pomijane=True)]), "koniec pomijania programu: te zdania o niego proszą", zle)
sprawdz(not (zle := [x for x in NIE_POMIJANE if sowa2.prosi_o_widzenie(x, pomijane=True)]), "a zwykłe zdania i przeczenia nie", zle)
AUTO = jj([["Turn on auto mode."], ["No, turn on auto mode"], ["don’t ask me and go auto"], ["Do everything without asking"], ["Don’t turn on auto mode", "OK, turn on auto mode"]],
          [["Activa el modo automático."], ["No, activa el modo automático"], ["No me preguntes y pon el modo automático"], ["Haz todo sin preguntar"], ["No actives el modo automático", "Vale, activa el modo automático"]])
NIE_AUTO = jj([["Don’t turn on auto mode."], ["Do not use auto mode"], ["Never turn on automatic mode"], ["I don't want auto mode"], ["Turn off auto mode"], ["turn auto mode off"], ["Turn on auto mode", "no, don’t"], ["Turn on auto mode. Never mind."], ["do it without auto mode"]],
              [["No actives el modo automático."], ["No quiero el modo automático"], ["Nunca pongas el modo automático"], ["Desactiva el modo automático"], ["Activa el modo automático", "no, mejor no"], ["Activa el modo automático. Olvídalo."], ["hazlo sin el modo automático"]])
prosi, sowa2.auto.prosi_o_auto = sowa2.auto.prosi_o_auto, lambda *a: True   # choćby tamta ocena się pomyliła, przeczenie i tak nie włącza


def narzedzie(nazwa, slowa, **dane):
    """Czy narzędzie zrobiło to po takich słowach. Nic naprawdę nie przełącza."""
    z = sowa2.Zadanie(slowa[0], time.time())
    z.dopowiedziane = list(slowa[1:])
    try:
        next(x for x in s.funkcje(z, SimpleNamespace(sowa=s)) if getattr(x, "name", "") == nazwa).call(dane)
    except sowa2.ToolError:
        return False
    return bool(z.akcje)


s.arg.na_sucho = True
sprawdz(not (zle := [x for x in AUTO if not narzedzie("tryb_auto", x, co="włącz")]), "tryb auto: prośba go włącza", zle)
sprawdz(not (zle := [x for x in NIE_AUTO if narzedzie("tryb_auto", x, co="włącz")]), "przeczenie nigdy", zle)
sowa2.auto.prosi_o_auto = prosi
sprawdz(not (zle := [x for x in NIE_AUTO if narzedzie("tryb_auto", x, co="włącz")]), "także z prawdziwą oceną próśb", zle)
sprawdz(narzedzie("patrz_na_ekran", WIDZENIE[:1], co="włącz") and not any(narzedzie("patrz_na_ekran", [x], co="włącz") for x in NIE_WIDZENIE), "narzędzie do widzenia ekranu pilnuje tego samego")
sprawdz(narzedzie("patrz_na_ekran", POMIJANE[:1], co="nie pomijaj", program="Notes") and not any(narzedzie("patrz_na_ekran", [x], co="nie pomijaj", program="Notes") for x in NIE_POMIJANE), "i przy pomijanych programach")
sprawdz(not narzedzie("patrz_na_ekran", [WIDZENIE[0], "No"], co="włącz"), "„no” dopowiedziane potem też odwołuje")
s.arg.na_sucho = False

print("--- praca i „stop”")


def pokazane(rodzaj): return [d for n, d in s.ekran if n == rodzaj]
def teksty(rodzaj): return [str(d.get("tekst", "")).replace("\xa0", " ") for d in pokazane(rodzaj)]
def mowi(tekst, za=0.0): s.ucho.put(("tekst", tekst, time.time() + za, 0.3, 0.0))


EKR = lambda: Ekran(el("Save", x=100, y=100), el("Name", "AXTextField", x=100, y=300), aplikacja="Notes")  # noqa: E731


def w_trakcie(tekst):
    """Praca trwa, model myśli, a ktoś mówi. Zwraca (czy przerwane, co dopowiedziane)."""
    s.ekran[:] = []

    def powiedz(z):
        atrapa.czekaj(lambda: silnik.pytania, 3)
        time.sleep(.1)
        mowi(tekst)
        atrapa.czekaj(lambda: z.stop.is_set() or z.dopowiedziane, 2)
        powiedz.wynik = z.stop.is_set(), list(z.dopowiedziane)
        if not z.stop.is_set():
            s.przerwij(z, "koniec próby")
    zadanie(jj("Find a hotel.", "Busca un hotel."), EKR(), "PAUZA 4\n= OK", "= OK", w_trakcie=powiedz)
    atrapa.czekaj(lambda: s.zadanie is None and s.teksty.empty(), 3)
    return powiedz.wynik


for slowo in jj(["Stop.", "No, stop."], ["Stop.", "Para.", "¡No, para!", "Detente."]):
    sprawdz(w_trakcie(slowo)[0], f"„{slowo}” przerywa pracę")
zdanie = jj("The one near the bus stop.", "Ábrelo para mí.")
sprawdz(w_trakcie(zdanie) == (False, [zdanie.strip(".")]), f"„{zdanie}” nie przerywa, tylko dochodzi do pracy", w_trakcie(zdanie))
sprawdz(w_trakcie("No.") == (False, ["No"]), "samo „no” w trakcie pracy dochodzi do modelu, a nie ginie jak potakiwanie")

print("--- pytania")


def zapytana(slowa, linia="klik „Take this offer” pytaj"):
    """(pytania, dymek pod nimi, co zrobiły ręce, ostatnia odpowiedź)"""
    ekran = Ekran(el("Take this offer", x=100, y=100), el("Amount", "AXTextField", x=100, y=300), aplikacja="Bank")
    s.ekran[:], s.zgody.wyslac = [], False
    s.zgody.odp = {jj("Yes.", "Sí."): ("tak", ""), "No.": ("nie", "")}

    def odpowiedz(z):
        atrapa.czekaj(lambda: pokazane("pyta") or z.gotowe.is_set(), 5)
        if pokazane("pyta"):
            odpowiedz.przed = [d for d in ekran.dziennik if d[0] != "przesun"]
            mowi(slowa, 1.5)
    odpowiedz.przed = None
    odp, *_ = zadanie(jj("Pick the better offer.", "Elige la mejor oferta."), ekran, linia, "= OK, listo.", "= OK, listo.", w_trakcie=odpowiedz)
    return teksty("pyta"), odpowiedz.przed, [d for d in ekran.dziennik if d[0] != "przesun"], odp


p, przed, rece, _ = zapytana(jj("Yes.", "Sí."))
sprawdz(p == [jj("Click “Take this offer”?", "¿Hago clic en «Take this offer»?")] and przed == [] and len(rece) == 1, "pytanie w języku użytkownika, a po „tak” klik", (p, przed, rece))
p, przed, rece, _ = zapytana("No.")
sprawdz(len(p) == 1 and rece == [], "po „no” niczego nie klika", (p, rece))
p, przed, rece, _ = zapytana("Stop.")
sprawdz(len(p) == 1 and rece == [], "po „stop” też nie", (p, rece))
z = SimpleNamespace(pytanie=object(), tresc_pytania=jj("Click “Cancel booking”?", "¿Hago clic en «Cancelar reserva»?"))
sprawdz(not s.kaze_stop(z, jj("Yes, cancel it.", "Sí, cancela.")) and s.kaze_stop(z, jj("No, stop.", "No, para.")), "„tak, anuluj” na pytanie o „Anuluj” to zgoda, a nie hamulec")

s.program_z_przodu = lambda: "Notes"
n = SimpleNamespace(przy="", pytanie="")
for nazwa, dane, klawisze, cel, tekst, strona, przy, ma in (
        ("key", {"text": "cmd+q"}, {"cmd", "q"}, "", "", "", "", jj("Press ⌘Q in Notes?", "¿Pulso ⌘Q en Notes?")),
        ("type", {}, set(), "", "hello", "", "", jj("Type “hello”?", "¿Escribo «hello»?")),
        ("type", {}, {"return"}, "", "hello", "", "", jj("Type “hello” and press ", "¿Escribo «hello» y pulso ")),
        ("menu", {}, set(), "Delete", "", "", "", jj("Choose “Delete”?", "¿Elijo «Delete»?")),
        ("left_click", {}, set(), "Delete", "", "", "Photos", jj("Click “Delete” next to “Photos”?", "¿Hago clic en «Delete», junto a «Photos»?")),
        ("left_click", {}, set(), "", "", "", "", jj("Should I do it?", "¿Lo hago?")),
        ("otworz_strone", {}, set(), "", "", "https://example.com/pay", "", jj("Open “example.com/pay”?", "¿Abro «example.com/pay»?"))):
    n.przy = przy
    jest = s.o_co_pyta(n, nazwa, dane, klawisze, cel, tekst, strona)
    sprawdz(jest.startswith(ma) and jest.endswith("?") and not polski(jest), f"pytanie: {ma}", jest)
del s.program_z_przodu
s.kamera, kam = SimpleNamespace(patrzy=True), s.kamera
s.ekran[:] = []
s.zapytaj("?", True)
s.zapytaj("?", False)
s.kamera = kam
uwagi = [d.get("uwaga") for d in pokazane("pyta")]
sprawdz(uwagi[0] and not polski(uwagi[0]) and uwagi[1] is None, "podpowiedź o kciuku", uwagi)

print("--- błędy")
bledy = [mozg.opis_bledu(*x) for x in (("authentication_failed",), ("rate_limit",), ("rate_limit", SimpleNamespace(resets_at=time.mktime((2026, 12, 28, 17, 5, 0, 0, 0, 0)))), ("invalid_request",), ("server_error",), (None,))]
sprawdz(len(set(bledy)) == 5 and not any(map(polski, bledy)) and jj("at 5:05 PM.", "a las 17:05.") in bledy[2], "błędy silnika", bledy)
s.ekran[:] = []
zadanie(jj("Open it.", "Ábrelo."), EKR(), "BEZ SIECI", "BEZ SIECI")
sprawdz(teksty("odpowiedz") and not any(map(polski, teksty("odpowiedz") + teksty("dziala"))), "brak sieci: próba i komunikat", teksty("dziala") + teksty("odpowiedz"))
s.ekran[:], tura = [], s.mozg.tura
s.mozg.tura = lambda *a, **k: 1 / 0
zadanie(jj("Open it.", "Ábrelo."), EKR())
s.mozg.tura = tura
sprawdz([x for x in teksty("odpowiedz") if "ZeroDivisionError" in x] and not any(map(polski, teksty("odpowiedz"))), "niespodziewany błąd", teksty("odpowiedz"))
sprawdz(not any(map(polski, (sowa2.PO_AWARII, sowa2.NIESPRAWDZONA, mozg.ZAPETLONE))) and jj("continue", "continúa") in sowa2.PO_AWARII, "po awarii podpowiada słowo w tym języku", sowa2.PO_AWARII)

print("--- kroki w notchu")
s.ekran[:], s.nazwa_w_punkcie = [], lambda x, y: "Save"   # klik po nazwie opisuje po_nazwie.py
zadanie(jj("Fill it in.", "Rellénalo."), EKR(), "klik 140 112\nwpisz „Name” = Ann\nprawy 140 112\ndwuklik 140 112\nzaznacz 140 112\nprzeciągnij 10 10 200 200\nskrót cmd+a\nprzewiń 300 300 dół 3\nzbliż 10 10 200 200",
        "= OK, listo.", "= OK, listo.")
del s.nazwa_w_punkcie
kroki = teksty("dziala") + zadanie.z.akcje
sprawdz(len(kroki) >= 8 and not any(map(polski, kroki)), "klik, pisanie, przewijanie i zbliżenie", kroki)
sprawdz(any(k.startswith(jj("Clicking “Save”", "Hago clic en «Save»")) for k in kroki), "krok mówi, co i jak", kroki)
s.arg.na_sucho = True
z = sowa2.Zadanie(jj("Do it.", "Hazlo."), time.time())
z.polecenie = jj("Open example.com and watch my screen all the time.", "Abre example.com y mira mi pantalla todo el tiempo.")
s.ekran[:] = []
s.zadanie = z
f = {x.name: x for x in s.funkcje(z, SimpleNamespace(sowa=s, uspokoj=lambda: True, po_nazwie=None)) if hasattr(x, "call")}
for nazwa, dane in (("wycisz_mikrofon", {}), ("patrz_przez_kamere", {"wlacz": True}), ("patrz_przez_kamere", {"wlacz": False}), ("rozmawiaj_na_glos", {"wlacz": True}), ("rozmawiaj_na_glos", {"wlacz": False}),
                    ("wiesci_z_sesji", {"wlacz": True}), ("wiesci_z_sesji", {"wlacz": False}), ("tryb_auto", {"co": "wyłącz"}), ("patrz_na_ekran", {"co": "wyłącz"}), ("patrz_na_ekran", {"co": "włącz"}),
                    ("patrz_na_ekran", {"co": "zapomnij"}), ("patrz_na_ekran", {"co": "pomijaj", "program": "Notes"}), ("otworz_aplikacje", {"nazwa": "Safari"}), ("otworz_strone", {"adres": "https://example.com/a"}),
                    ("uloz_okna", {"aplikacja": "Safari", "uklad": "lewa_polowa"}), ("uloz_okna", {"aplikacja": "Safari", "uklad": "lewa_polowa", "druga_aplikacja": "Finder", "drugi_uklad": "prawa_polowa"})):
    ile = len(z.akcje)
    f[nazwa].call(dane)
    sprawdz(len(z.akcje) == ile + 1 and not polski(z.akcje[-1]), f"{nazwa} {dane}: {z.akcje[-1] if z.akcje else ''}", z.akcje)
sprawdz(not any(map(polski, teksty("dziala"))), "i to, co widać w tym czasie w notchu", teksty("dziala"))
s.zadanie = None
s.arg.na_sucho = False

print("--- żaden napis dla człowieka nie omija t()")
KOD = Path(sowa2.__file__).parent
DLA_CZLOWIEKA = {"pokaz_akcje": 1, "odpowiedz": 0, "na_wyspie": 0, "zapytaj": 0, "rezygnuje": 1, "cofnij": 0, "pokaz_w_trakcie": 0}
def goly(wezel):
    """Stały napis z literami poza t(), wg() i cytatem błędu."""
    if isinstance(wezel, ast.Call) and getattr(wezel.func, "id", getattr(wezel.func, "attr", "")) in {"t", "wg", "get", "join", "append"}:
        return None
    if isinstance(wezel, ast.Subscript):   # plan["opis"]: klucz, a nie napis
        return goly(wezel.value)
    if isinstance(wezel, ast.Constant):
        return wezel.value if isinstance(wezel.value, str) and re.search(r"[^\W\d_]{3}", wezel.value) and not wezel.value.startswith("Dłużej: ") else None
    return next((g for d in ast.iter_child_nodes(wezel) if not isinstance(d, ast.Compare) and (g := goly(d))), None)


gole = []
for plik in ("sowa2.py", "mozg.py", "narzedzia.py", "telefon.py"):
    for w in ast.walk(ast.parse((KOD / plik).read_text("utf-8"))):
        if not isinstance(w, ast.Call) or not isinstance(w.func, ast.Attribute):
            continue
        nazwa, argumenty = w.func.attr, []
        if nazwa in DLA_CZLOWIEKA and len(w.args) > DLA_CZLOWIEKA[nazwa]:
            argumenty = [w.args[DLA_CZLOWIEKA[nazwa]]]
        elif nazwa == "append" and ast.unparse(w.func.value).endswith("z.akcje"):
            argumenty = w.args
        elif nazwa == "pokaz":
            argumenty = [k.value for k in w.keywords if k.arg in ("tekst", "uwaga", "krotko")]
        gole += [(plik, w.lineno, g) for a in argumenty if (g := goly(a))]
sprawdz(not gole, "kroki, odpowiedzi i pytania", gole)
media = [" ".join(narzedzia.MEDIA_PO_LUDZKU.get(x, x) for x in linie.rozbierz(k)[1].values()) for k in ("głośność 50", "głośność wycisz", "jasność 80", "odtwarzanie pauza", "odtwarzanie następny")]
sprawdz(not any(map(polski, media)), "odtwarzanie, głośność i jasność", media)

print("\nBŁĘDY:", "; ".join(BLEDY + przebieg.BLEDY) if BLEDY + przebieg.BLEDY else "brak")
import os  # noqa: E402
os._exit(bool(BLEDY + przebieg.BLEDY))
