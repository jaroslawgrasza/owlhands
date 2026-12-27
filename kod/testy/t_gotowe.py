"""„Gotowe” dopiero wtedy, gdy ktoś widział, że wyszło: program na miejscu albo model na zrzucie.

2026-12-23, 16:54: Sowa pokazała „Cofnęłam animację na klatkę 48”, a animacja dalej stała na 88. Poprawiła się dopiero po dwunastu sekundach.
"""
import asyncio
import sys
import threading
import time

from przebieg import BLEDY, atrapa, s, silnik, sprawdz, tekst, zadanie
from udawany_ekran import Ekran, el

przed_pytaniem, gdy_pyta = [], {}   # odpowiedzi, które użytkownik widział, gdy szło n-te pytanie do modelu; co się wtedy dzieje
zwykle = silnik.query


async def query(wiad):
    przed_pytaniem.append(widac())
    if co := gdy_pyta.pop(len(przed_pytaniem), None):
        threading.Thread(target=co, daemon=True).start()
        await asyncio.sleep(0.3)
    await zwykle(wiad)


silnik.query = query


def widac(rodzaj="odpowiedz"): return [d.get("tekst", "").replace("\xa0", " ") for t, d in s.ekran if t == rodzaj]


def polecenie(tresc, ek, *rundy, **pyta):
    przed_pytaniem.clear(), gdy_pyta.clear(), s.ekran.clear()
    gdy_pyta.update({int(k[1:]): v for k, v in pyta.items()})
    return zadanie(tresc, ek, *rundy)


# ---- klik, który nie zadziałał ----
odp, _, ile = polecenie("cofnij na klatkę 48", Ekran(aplikacja="Blender"), "klik 400 500\n= Cofnęłam animację na klatkę 48.",
                        "przeciągnij 300 500 400 500", "= Za drugim razem się udało, animacja stoi na klatce 48.")
sprawdz(odp, ["Za drugim razem się udało, animacja stoi na klatce 48."], "nieprawdziwe „cofnęłam” w ogóle się nie pokazuje")
sprawdz(przed_pytaniem, [[], [], []], "do końca sprawdzania nie widać żadnej odpowiedzi")

# ---- klik, który zadziałał ----
odp, _, ile = polecenie("zatrzymaj animację", Ekran(aplikacja="Blender"), "klik 400 500\n= Zatrzymałam animację.", "OK")
sprawdz((odp, ile, przed_pytaniem), (["Zatrzymałam animację."], 2, [[], []]), "odpowiedź pokazuje się raz, po obejrzeniu zrzutu")
sprawdz("Sprawdzam, czy wyszło" in widac("dziala"), True, "w trakcie widać, że Sowa sprawdza")
sprawdz("jeszcze nie widać" in tekst(1) and "samo OK" in tekst(1), True, "model wie, że odpowiedź czeka na jego OK")
odp, _, _ = polecenie("zatrzymaj animację", Ekran(aplikacja="Blender"), "klik 400 500\n= Zatrzymałam animację.", "= Animacja stoi.")
sprawdz(odp, ["Animacja stoi."], "gdy model odpowie inaczej niż OK, widać tylko tę odpowiedź")

# ---- gdy program sprawdził sam, nic nie trwa dłużej ----
ek = Ekran(el("Start"))
ek.skutki["Start"] = lambda: (ek.usun("Start"), ek.dodaj(el("Pauza")))
odp, _, ile = polecenie("włącz odliczanie", ek, "klik „Start”\nsprawdź „Pauza”\n= Odlicza.")
sprawdz((odp, ile), (["Odlicza."], 1), "sprawdzone na miejscu: odpowiedź od razu, bez drugiego pytania")

# ---- „stop”, zanim Sowa sprawdziła ----
odp, _, _ = polecenie("zatrzymaj animację", Ekran(aplikacja="Blender"), "klik 400 500\n= Zatrzymałam animację.", "OK",
                      p2=lambda: s.przerwij(s.zadanie, "„stop”"))
time.sleep(0.4)
sprawdz((odp, widac("przerwane")), (["Zrobiłam to, ale nie zdążyłam sprawdzić, czy wyszło."], []), "przerwane sprawdzanie: ani „zatrzymałam”, ani „przerwane”")
sprawdz(any("nie zobaczył odpowiedzi" in p for p in s.przypisy), True, "model dowie się, że użytkownik tej odpowiedzi nie widział")
s.przypisy.clear()

# ---- zdanie, które padło w trakcie sprawdzania ----
odp, _, ile = polecenie("zatrzymaj animację", Ekran(aplikacja="Blender"), "klik 400 500\n= Zatrzymałam animację.", "OK", "-",
                        p2=lambda: s.wykonaj_zadanie("no i dobrze", time.time()))
sprawdz((odp, ile), (["Zatrzymałam animację."], 3), "zdanie nie do Sowy nie zjada odpowiedzi, której jeszcze nie było widać")

# ---- wpisywanie tam, gdzie nie widać, co jest w polu ----
ek = Ekran(aplikacja="Blender")
polecenie("wpisz import bpy", ek, "pisz import bpy", "= Wpisałam.")
sprawdz((ek.dziennik, ek.po_znaku), ([("pisz", "import bpy")], True), "program, który nie mówi, co ma w polu, dostaje znak po znaku")
sprawdz("nie mówi, co jest w polu" in tekst(1) and "Zrobione" not in tekst(1), True, "wynik nie udaje, że tekst na pewno się wpisał")
ek = Ekran(aplikacja="Blender")
polecenie("wpisz skrypt", ek, "pisz import bpy\\nprint(1)", "= Wpisałam.")
sprawdz((ek.dziennik, ek.odczekaj_s), ([("wklej", "import bpy\nprint(1)")], 1.0), "kilka linii przez schowek, który czeka na zajęty program")
ek = Ekran(el("Treść", "AXTextArea", wartosc=""))
ek.fokus_na = ek.elementy[0]
polecenie("wpisz cześć", ek, "pisz cześć", "= Wpisałam.")
sprawdz((ek.po_znaku, "zawiera teraz" in tekst(1)), (False, True), "zwykłe pole jak dotąd")

sprawdz(set(atrapa.RUCHY) - {"open", "przesun", "przeciagnij"}, set(), "test niczego nie dotknął")
print("\nBŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
import os  # noqa: E402
os._exit(bool(BLEDY))
