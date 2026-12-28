"""Widgety, dyżury, Refleks i okna po angielsku i po hiszpańsku: człowiek nie widzi polskich słów, a napisy z cudzego ekranu są rozumiane w trzech językach naraz.
Dyżur chodzi tu naprawdę, z ukrytą stroną z serwera na tym Macu, a nadzorca Refleksu ma udawane okno. Nic nie pojawia się na ekranie."""
from w_jezyku import J  # isort: skip

import http.server
import json
import os
import re
import sys
import tempfile
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace as N

KOD = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOD))
os.environ["SOWA_OKO"] = "/nie/ma"
os.environ["DYZUR_ODSWIEZA_CO_S"] = "1"

from udawany_refleks import DANE, Zad, podstaw  # noqa: E402

from atrapa import czekaj, zbuduj  # noqa: E402
from PIL import Image  # noqa: E402

import do_sesji  # noqa: E402
import dostepnosc  # noqa: E402
import dyzur  # noqa: E402
import jezyk  # noqa: E402
import mapa  # noqa: E402
import obecnosc  # noqa: E402
import okna  # noqa: E402
import refleks  # noqa: E402
import refleks_astra  # noqa: E402
import refleks_raport  # noqa: E402
import refleks_rzeczy  # noqa: E402
import refleks_strona  # noqa: E402
import refleks_zmiany  # noqa: E402
import sluch  # noqa: E402
import widgety  # noqa: E402
import wlasny_ekran  # noqa: E402
from nazwy import norm  # noqa: E402

BLEDY = []
TMP = Path(tempfile.mkdtemp(prefix="t-jezyk-program-"))


def j(en, es): return jezyk.wg(pl=None, en=en, es=es)


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:900]}"), flush=True)
    if not warunek:
        BLEDY.append(opis)


POLSKIE = re.compile(r"[ąćęłńśźżĄĆĘŁŃŚŹŻ„]|\b(?:nie|jest|dla|gdy|przez|przed|strona|strony|przycisk|zgoda|zgody|jeszcze|gotowe|czas|minutnik|ekran|ekranie|okno|okna|klik|raport|sesji|mam|mog|poprawiam|pliki|w tle)\b", re.I)


def czyste(opis, *teksty):
    """Tekst dla człowieka: jest i nie ma w nim polskich słów."""
    zle = [x for x in teksty if not str(x).strip() or POLSKIE.search(str(x))]
    sprawdz(teksty and not zle, f"bez polskich słów: {opis}", zle or "pusto")


czyste_pl = POLSKIE.search("Mam pilnować strony?") and not POLSKIE.search("Should I watch this page? No te preocupes, está en la mitad.")
sprawdz(czyste_pl, "wykrywacz polskich słów działa")

# ---- słownik: każda tabela, z której bierze t(), jest cała przetłumaczona ----
TABELE = {"okna.OPISY": okna.OPISY.values(), "refleks_rzeczy.PRZESZKODY": refleks_rzeczy.PRZESZKODY.values(), "refleks_strona.ZNANE_ODMOWY": (*refleks_strona.ZNANE_ODMOWY, refleks_strona.NIE_TA),
          "refleks_strona.NIE_WCZYTANA": refleks_strona.NIE_WCZYTANA, "refleks_raport.SLOWA_RUCHU": refleks_raport.SLOWA_RUCHU, "widgety.RODZAJE": widgety.RODZAJE}
for skad, napisy in TABELE.items():
    zle = [n for n in napisy if n not in jezyk._SLOWNIK]
    sprawdz(not zle, f"cała tabela {skad} jest w słowniku", zle)
zrodlo = (KOD / "pilnowanie/main.swift").read_text()
sprawdz(all(f'"{n}"' in zrodlo for n in refleks_strona.NIE_WCZYTANA), "te same słowa mówi ukryta strona (pilnowanie/main.swift)")

# ---- widgety ----
s = zbuduj()
s.udaje_wyspe = True
m, w = s.mozg, s.widgety


def pokazane(co): return [d for n, d in s.ekran if n == co]
def wolna(): return s.zadanie is None and not m.zamek.locked()


def zadanie(narzedzie, dane, potem="Pokazuję."):
    """Jedno polecenie, w którym model woła jedno narzędzie. Zwraca (czy błąd, co usłyszał model)."""
    czekaj(wolna)
    s.zajete_do = 0
    m.scenariusz[:] = [[[("narz", narzedzie, dane)], [("tekst", potem)]]]
    s.ekran.clear()
    ile = len(m.wyniki)
    s.ucho.put(("tekst", j("Make me something nice for that.", "Hazme algo bonito para eso."), time.time(), 0.3, 0.1))
    czekaj(lambda: len(m.wyniki) > ile, 8)
    czekaj(wolna)
    return m.wyniki[-1][1:] if len(m.wyniki) > ile else (None, "nic nie przyszło")


for nazwa in ("a.txt", "a.png", "a.mp3", "a.csv"):
    (TMP / nazwa).write_text("x")
Image.new("RGB", (60, 40), "olive").save(TMP / "a.png")
zestawy = {"tekst": [TMP / "a.txt"], "zdjęcie": [TMP / "a.png"], "nagranie": [TMP / "a.mp3"], "tabela": [TMP / "a.csv"], "folder": [TMP], "kilka": [TMP / "a.txt", TMP / "a.csv"]}
for co, sciezki in zestawy.items():
    czyste(f"przyciski przy upuszczonym ({co})", *widgety.czynnosci(sciezki))
s.ekran.clear()
s.od_wyspy({"t": "plik", "sciezki": [str(TMP / "a.txt"), str(TMP / "a.csv")]})
sprawdz(pokazane("widget") and pokazane("widget")[0]["tytul"] == j("2 files", "2 archivos"), "kilka plików: liczba i rzeczownik", s.ekran)
s.od_wyspy({"t": "schowaj", "co": "widget"})

POWIEDZIANE = []
s.na_glos.wiadomosc = POWIEDZIANE.append
s.od_wyspy({"t": "minutnik", "nr": 0, "tytul": ""})
s.od_wyspy({"t": "minutnik", "nr": 0, "tytul": "Pasta"})
czyste("minął czas", *POWIEDZIANE)
sprawdz(any("Pasta" in x for x in POWIEDZIANE), "z nazwą minutnika", POWIEDZIANE)

PYTANIA, ZGODA = [], [False]
s.potwierdz = s.zgoda_dla_sdk = lambda z, p, b, *a, **k: PYTANIA.append(b.pytanie) or ZGODA[0]
for obce in (["api.example.com"], ["api.example.com", "cdn.example.org"]):
    zw = N(stop=threading.Event(), odmowy=[], udane=0, wlasne_slowa=lambda: "")
    try:
        w._zgoda_na_serwery(zw, {"nazwa": "Rates", "adresy": obce}, [])
        sprawdz(False, "bez zgody aplikacja nie dostaje serwerów")
    except ValueError:
        sprawdz(True, "bez zgody aplikacja nie dostaje serwerów")
czyste("pytanie mini aplikacji o serwery", *PYTANIA)
sprawdz(any(j(" and ", " y ") in x for x in PYTANIA), "dwa serwery łączy spójnik z tego języka", PYTANIA)
sprawdz(widgety.w_pytaniu(["a.com", "b.com", "c.com"]) == ["a.com", "b.com", "c.com"], "w pytaniu mieszczą się trzy krótkie nazwy")

for wzor, napisy in ((widgety.MINUTNIK, ("minutnik 5 min", j("Timer 5 min", "Temporizador 5 min"))), (widgety.KOPIUJ, ("kopiuj: abc", j("Copy abc", "Copiar abc"), j("copy: abc", "copia: abc"))),
                     (widgety.OTWORZ, ("otwórz https://a.pl", j("Open https://a.com", "Abrir https://a.com"), j("open https://a.com", "abre https://a.com")))):
    sprawdz(all(wzor.fullmatch(n) for n in napisy), f"przycisk, który program wykonuje sam: {napisy[1]}", napisy)
s.ekran.clear()
KOPIE = []
widgety.do_schowka, stare_do = KOPIE.append, widgety.do_schowka
w.z_przycisku("", j("Copy “hello there”", "Copia «hola a todos»"))
widgety.do_schowka = stare_do
sprawdz(KOPIE == [j("hello there", "hola a todos")], "kopiuje to, co w cudzysłowie, bez niego", KOPIE)
czyste("potwierdzenie kopiowania", *[d["tekst"] for d in pokazane("odpowiedz")])

narz = {n.name: n.description + json.dumps(n.input_schema, ensure_ascii=False) for n in w.narzedzia(N(stop=threading.Event()))}
sprawdz(j("Krótko, po angielsku,", "Krótko, po hiszpańsku,") in narz["aplikacja_w_notchu"] and "po polsku" not in " ".join(narz.values()), "instrukcja mówi modelowi, w jakim języku pisać widgety", narz["aplikacja_w_notchu"][:300])
sprawdz(j("“Move it to tomorrow”", "«Pásalo a mañana»") in narz["pokaz_widget"], "i podaje przykłady w tym języku", narz["pokaz_widget"])
for dane in ({"rodzaj": "lista", "tytul": "Pasta", "pozycje": [{"tekst": "Sal"}]}, {"rodzaj": "minutnik", "sekundy": 60}, {"rodzaj": "zdjecia", "zdjecia": [{"plik": str(TMP / "a.png")}]}):
    zz = N(stop=threading.Event(), zaczete=0, udane=0, akcje=[], widget=False, zapisz=lambda *a, **k: None, wlasne_slowa=lambda: "", odmowy=[])
    next(n for n in w.narzedzia(zz) if n.name == "pokaz_widget").func(**dane)
    czyste(f"co zrobione, na liście w telefonie ({dane['rodzaj']})", *zz.akcje)
tablice = N(akcje=[], widget=True, zapisz=lambda *a, **k: None)
w._pokazana(tablice, "minutnik 300 s Pasta", jezyk.t("minutnik {ile} s {tytul}", ile=300, tytul="Pasta")), w._pokazana(tablice, "| 200 g")
sprawdz(tablice.akcje == [j("timer 300 s Pasta", "temporizador 300 s Pasta"), "| 200 g"], "a linie widgetu tak samo", tablice.akcje)
w.schowaj()
blad, co = zadanie("aplikacja_w_notchu", {"co": "lista"})
sprawdz(blad is False, "narzędzie z podmienionym opisem dalej działa", co)

# ---- dyżur: zapis czasu ----
G = 3600
for tekst, ile in (("8 godz", 8 * G), ("3 dni", 72 * G), ("tydzień", 7 * 24 * G), ("8 hours", 8 * G), ("a week", 7 * 24 * G), ("half an hour", G / 2), ("an hour", G), ("30 min", G / 2), ("2 days", 48 * G),
                   ("8 horas", 8 * G), ("una semana", 7 * 24 * G), ("media hora", G / 2), ("3 días", 72 * G), ("2 dias", 48 * G), ("30 minutos", G / 2), ("5", 5 * G)):
    sprawdz(abs(dyzur.ile_sekund(tekst) - ile) < 1, f"czas „{tekst}”", dyzur.ile_sekund(tekst))
dzis, jutro = datetime.now().replace(hour=17, minute=42), datetime.now().replace(hour=17, minute=42) + timedelta(days=1)
sprawdz(dyzur.do_kiedy_mu(dzis.timestamp()) == j("5:42 PM", "las 17:42"), "godzina końca dzisiaj", dyzur.do_kiedy_mu(dzis.timestamp()))
sprawdz(dyzur.do_kiedy_mu(jutro.timestamp()) == j(f"{jezyk.data(jutro)}, 5:42 PM", f"el {jezyk.data(jutro)} a las 17:42"), "i innego dnia", dyzur.do_kiedy_mu(jutro.timestamp()))

# ---- dyżur na prawdziwej ukrytej stronie w tym języku ----
JOGA, SA, BRAK, ZAPIS = j("Yoga, Wednesday 6 PM", "Yoga, miércoles 18:00"), j("spots available", "plazas libres"), j("full", "completo"), j("Book now", "Inscribirme")


class Strona(http.server.BaseHTTPRequestHandler):
    zapisy, zaloguj = [], False

    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path not in ("/", "/zapisz"):
            return self.send_error(404)
        if self.path == "/zapisz":
            Strona.zapisy.append(time.time())
        tresc = "<h1>Sign in</h1>" if Strona.zaloguj else f"<h1>{JOGA}</h1><p>{SA} <button onclick=\"location='/zapisz'\">{ZAPIS}</button></p>"
        d = f"<!doctype html><meta charset=utf-8><body style='font:24px sans-serif'>{tresc}".encode()
        self.send_response(200)
        self.send_header("content-type", "text/html; charset=utf-8")
        self.send_header("content-length", str(len(d)))
        self.end_headers()
        self.wfile.write(d)


class Pyta:
    """Udawany model."""
    pytania = []

    def zapytaj(self, bloki, oddaj):
        t = bloki[-1]["text"]
        Pyta.pytania.append(t)
        if "Program chce nacisnąć" in t:
            o = {"odp": True}
        elif "Sign in" in t:
            o = {"odp": None, "fragment": None, "przeszkoda": "logowanie"}
        else:
            o = {"odp": SA in t, "fragment": None, "przeszkoda": None}
        threading.Timer(.05, oddaj, (json.dumps(o),)).start()


serwer = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Strona)
threading.Thread(target=serwer.serve_forever, daemon=True).start()
ADRES, WIESCI = f"http://127.0.0.1:{serwer.server_port}/", []
ds = dyzur.Dyzury(lambda d, t: WIESCI.append(t), Pyta(), TMP / "dyzury.json", TMP / "log.txt")
KLIKA = f"while True:\n    g = patrz().gdzie({ZAPIS!r}, czekaj=5)\n    if g: klik(g.x, g.y)\n    czekaj(4)"

d = ds.dodaj("Yoga", ADRES, KLIKA, 600)
czekaj(lambda: WIESCI, 30)
sprawdz(WIESCI and ZAPIS in WIESCI[0] and not Strona.zapisy, f"bez zgody nie naciska „{ZAPIS}” i mówi o tym", (WIESCI, Strona.zapisy))
czyste("wieść z ukrytej strony, czyli z procesu potomnego", *WIESCI)
czyste("dyżur w uchu notcha", ds.w_uchu()[0]["krok"])
ds.skoncz(d)
WIESCI.clear()
d = ds.dodaj("Yoga", ADRES, KLIKA, 600, {"przycisk": j("Buy a pass", "Comprar bono"), "host": "127.0.0.1", "co": "x"})
czekaj(lambda: WIESCI, 30)
czyste("zgoda na inny przycisk", *WIESCI)
sprawdz(WIESCI and j("Buy a pass", "Comprar bono") in WIESCI[0] and not Strona.zapisy, "mówi, na co była zgoda, i nie naciska", WIESCI)
ds.skoncz(d)
WIESCI.clear()
d = ds.dodaj("Yoga", ADRES, KLIKA, 600, {"przycisk": ZAPIS, "host": "127.0.0.1", "co": j("book yoga on Wednesday", "apuntarme a yoga el miércoles")})
sprawdz(czekaj(lambda: Strona.zapisy and WIESCI, 30) and len(Strona.zapisy) == 1, "ze zgodą naciska raz", (Strona.zapisy, WIESCI))
czyste("mówi, co nacisnęła", *WIESCI)
sprawdz(any(j("“tomorrow”", "«mañana»") in t for t in Pyta.pytania if "Program chce nacisnąć" in t), "model od przycisku dostaje przykład terminu w języku zgody")
ds.skoncz(d)
WIESCI.clear()
Strona.zaloguj = True
d = ds.dodaj("Yoga", ADRES, 'while True:\n    pytaj("Are there spots?")\n    czekaj(0.3)\n    odswiez()', 600)
czekaj(lambda: WIESCI, 40)
czyste("strona prosi o zalogowanie", *WIESCI)
sprawdz(WIESCI and j("show the watch", "muestra la vigilancia") in WIESCI[0], "i mówi, jakim słowem ją pokazać", WIESCI)
czyste("przeszkoda w uchu notcha", ds.w_uchu()[0]["krok"])

# wieści, których nie da się szybko wywołać naprawdę
WIESCI.clear()
for zd in ({"t": "nacisniete", "przycisk": "OK", "pewne": False}, {"t": "budzi", "powod": "strojenie już nie pomaga: 40 prób i żadna z ostatnich nie pobiła wcześniejszych. Trzeba zmienić sam program"},
           {"t": "klopot", "rodzaj": "strona", "powod": jezyk.t("nie ma internetu")}):
    ds._przyszlo(d, zd)
ds._stan(d, "NameError")
czyste("dyżur stoi", ds.w_uchu()[0]["krok"])
ds._koniec(d, {"t": "koniec", "rodzaj": "sam", "powod": ""})
d.do = time.time() - 5
ds._koniec(d, {"t": "koniec", "rodzaj": "limit"})
czyste("pozostałe wieści dyżuru", *WIESCI)
sprawdz(len(WIESCI) == 6, "każda dotarła", WIESCI)

PYT, AKCJE = [], []
z = N(stop=threading.Event(), z_sieci=False, z_przycisku=lambda: False, wlasne_slowa=lambda: "watch yoga", czemu_nie="", zaczete=0, udane=0, akcje=[], zapisz=lambda *a, **k: None, po_akcji=False, dowod=False)
so = N(potwierdz=lambda z_, p, b: PYT.append(b.pytanie) or True, siec=s.siec, arg=N(na_sucho=False), zanotuj=lambda *a: None, pokaz_akcje=lambda z_, co, *a: AKCJE.append(co))
Strona.zaloguj = False
ds.narzedzie(so, z, None).func(co="start", nazwa="Yoga spot", adres=ADRES, program='czekaj(60)', ile="2 h", zgoda={"przycisk": ZAPIS, "na_co": j("book yoga", "apuntarme a yoga")})
czyste("pytania i czynność dyżuru", *PYT, *AKCJE, *z.akcje)
sprawdz(len(PYT) == 2 and any(ZAPIS in p for p in PYT), "pyta o stronę z domowej sieci i osobno o przycisk", PYT)
ds.zamknij()
serwer.shutdown()

# ---- język dochodzi do programów w Swifcie: ukryta strona i zerka dziedziczą środowisko nadzorcy ----
def srodowisko(plik):
    czekaj(lambda: plik.exists() and plik.read_text().endswith("\n"), 15)
    return dict(l.split("=", 1) for l in plik.read_text().splitlines() if "=" in l) if plik.exists() else {}


ZAPISUJE = '#!/bin/sh\n/usr/bin/env > "{0}.nowy"\n/bin/mv "{0}.nowy" "{0}"\n'
(TMP / "pilnuje.sh").write_text(ZAPISUJE.format(TMP / "strona.txt")), (TMP / "nadzorca.sh").write_text(ZAPISUJE.format(TMP / "nadzorca.txt"))
(TMP / "pilnuje.sh").chmod(0o755), (TMP / "nadzorca.sh").chmod(0o755)
os.environ["PILNUJE"], os.environ["ANTHROPIC_API_KEY"] = str(TMP / "pilnuje.sh"), "tajne"
ds = dyzur.Dyzury(lambda d, t: None, Pyta(), TMP / "dyzury2.json", TMP / "log.txt")
d = ds.dodaj("Yoga", ADRES, "czekaj(60)", 600)
w_stronie = srodowisko(TMP / "strona.txt")
ds.skoncz(d), ds.zamknij()
dawny, refleks.NADZORCA[:] = refleks.NADZORCA[:], [str(TMP / "nadzorca.sh")]
r0 = refleks.Refleks(pyta=None)
try:
    r0.start(Zad(), DANE | {"program": 'koniec("x")'})
except Exception as b:  # noqa: BLE001  (udawany nadzorca od razu się kończy)
    print("   ", type(b).__name__)
w_nadzorcy = srodowisko(TMP / "nadzorca.txt")
r0.zamknij()
refleks.NADZORCA[:] = dawny
del os.environ["PILNUJE"], os.environ["ANTHROPIC_API_KEY"]
for skad, e in (("ukryta strona dyżuru", w_stronie), ("nadzorca Refleksu", w_nadzorcy)):
    sprawdz(e.get("OWLHANDS_JEZYK") == J and e.get("OWLHANDS_SLOWNIKI") == str(jezyk.SLOWNIKI) and "ANTHROPIC_API_KEY" not in e, f"{skad}: dostaje język i słowniki, a kluczy dalej nie", {k: v for k, v in e.items() if "OWL" in k})

# ---- przyciski na stronach: trzy języki naraz, niezależnie od wybranego ----
def przycisk(n, wysyla=False): return refleks_strona.do_niczego_nie_zobowiazuje([[n], "", False, wysyla, False, False])
def link(n): return refleks_strona.do_niczego_nie_zobowiazuje([[n], "https://a.pl/x", False, False, False, False])


zle = [n for n in ("Następny tydzień", "Pokaż więcej", "Pn 12", "Next week", "Show details", "Load more", "Siguiente", "Semana siguiente", "Próxima semana", "Página siguiente", "Ver más", "Ver todas las clases", "Mostrar más resultados",
                   "Hoy", "Mañana", "Volver", "Atrás", "Cerrar", "Menú", "Calendario", "lunes", "Mié 3", "Más detalles") if not przycisk(n)]
sprawdz(not zle, "przeglądanie jest wolne", zle)
zle = [n for n in ("Tylko niezbędne", "Odrzuć wszystkie", "Reject all", "Only essential cookies", "Necessary cookies only", "Refuse all cookies", "Reject optional cookies", "Strictly necessary only", "Rechazar todas las cookies", "Rechazar cookies",
                   "Solo necesarias", "Sólo cookies necesarias", "Aceptar solo las esenciales") if not przycisk(n) or not przycisk(n, True)]
sprawdz(not zle, "odmowa ciasteczek jest wolna", zle)
zle = [n for n in ("Refuse all", "Reject optional", "Reject additional", "Continue without accepting", "Continuar sin aceptar", "Rechazar todo", "Rechazar todas", "Rechazar", "Deny all") if przycisk(n) or przycisk(n, True)]
sprawdz(not zle, "ogólna odmowa, która nie mówi o ciasteczkach, wymaga zgody", zle)
zle = [n for n in ("Next week", "Siguiente", "Następny tydzień") if przycisk(n, True)]
sprawdz(not zle, "a przycisk przeglądania, który wysyła formularz, też", zle)
zle = [n for n in ("Zapisz się", "Akceptuję wszystkie", "Kontynuuj", "Accept all", "Continue", "Schedule", "Approve", "Aceptar", "Aceptar todo", "Aceptar todas", "Sí", "Si", "Inscribirme", "Reservar", "Enviar", "Comprar", "Continuar", "Guardar",
                   "Recargar", "Actualizar", "Rechazar", "Finalizar compra", "Siguiente y pagar") if przycisk(n)]
sprawdz(not zle, "przycisk, który zobowiązuje albo jest nieznany, wymaga zgody", zle)
zle = [n for n in ("Zapisz się", "Kup teraz", "Withdraw", "Add to cart", "Schedule a visit", "Place order", "Inscríbete", "Inscribete", "Apúntate", "Apuntate", "Únete", "Pide cita", "Pedir cita", "Cancelar reserva", "Cancélala", "Darse de baja",
                   "Date de alta", "Cerrar sesión", "Suscríbete", "Regístrate", "Añadir al carrito", "Bórralo", "Elimínalos", "Cómpralo", "Envíaselo", "Mándale", "Págalo", "Solicita una demo", "Confirmo", "Firmar", "Dona", "Obtener", "Acepto") if link(n)]
sprawdz(not zle, "link, którego słowa zobowiązują, też", zle)
zle = [n for n in ("Eliminacje do MŚ", "Environment", "Comprehensive guide", "Active orders", "Actividades", "Página 2", "Horarios", "Contacto", "Class schedule", "Noticias", "Yoga", "Clases de yoga", "Firma", "Ver si hay plazas") if not link(n)]
sprawdz(not zle, "zwykły link zostaje zwykły", zle)
zle = [n for n in ("Kup", "Zapłać", "Buy", "Order now", "Donate", "Compre ahora", "Cómpralo", "Suscríbete", "Añadir al carrito", "Hacer pedido", "5 €", "20 zł") if not refleks_zmiany.kosztuje(n)]
zle += [n for n in ("Upgrade", "Unlock", "Jugar", "Saltar", "Pedir carta", "Start", "Siguiente nivel") if refleks_zmiany.kosztuje(n)]
sprawdz(not zle, "program z poprawką Astry nie kliknie zakupu w żadnym języku, a przyciski gry może", zle)

# ---- napisy macOS ----
zle = [n for n in ("Historia", "Zakładki", "Ostatnie", "Okno", "Usługi", "History", "Bookmarks", "Open Recent", "Window", "Services", "Historial", "Marcadores", "Favoritos", "Abrir recientes", "Ventana", "Servicios") if not mapa.ZMIENNE.search(norm(n))]
zle += [n for n in ("Plik", "Edycja", "Widok", "File", "Edit", "View", "Archivo", "Edición", "Visualización", "Ayuda") if mapa.ZMIENNE.search(norm(n))]
sprawdz(not zle, "menu, których mapa nie zapamiętuje, znane w trzech językach, a reszta zostaje", zle)
sprawdz({"Dock", "Notification Center", "Centrum powiadomień", "Centro de notificaciones"} <= dostepnosc.PRZEZROCZYSTE, "centrum powiadomień w trzech językach")
czyste("trzy kolorowe przyciski okna", *dostepnosc.PODROLA_PL.values())
sprawdz(dostepnosc.PODROLA_PL["AXCloseButton"] == j("close window button (red)", "cerrar ventana (botón rojo)"), "czerwony ma nazwę, po której rozpoznaje go po_nazwie.py", dostepnosc.PODROLA_PL)
dawna = N(menu=lambda k: [], wszystkie_menu=lambda: [], nazwy=lambda k: ["Inbox", "czerwony przycisk zamykania okna", "żółty przycisk minimalizacji okna", "zielony przycisk pełnego ekranu", "zielony przycisk powiększenia okna",
                                                                      "close window button (red)", "cerrar ventana (botón rojo)", "Send"])
sprawdz(mapa.opis(dawna, "Mail", True) == "[Program: Mail: na ekranie zwykle są: „Inbox”, „Send”]", "mapa z dysku sprzed zmiany języka dalej pomija przyciski okna", mapa.opis(dawna, "Mail", True))
okna.monitory.wszystkie, stare_m = lambda: [1], okna.monitory.wszystkie
uklady = [okna.opis([("Safari", "/x", u)]) for u in okna.UKLADY] + [okna.opis([("Safari", "/x", "lewa_polowa"), ("Claude", "/y", "prawa_polowa")]), okna.opis([("Safari", "/x", "lewa_polowa"), ("Claude", "/y", "wypelnij")])]
czyste("gdzie stoją okna", *uklady)
okna.monitory.wszystkie, okna.proces, okna.ekran_okna = lambda: [1, 2], lambda sc: N(processIdentifier=lambda: 1), lambda pid: N(numer=2, nazwa="LG")
uklady = [okna.opis([("Safari", "/x", u)]) for u in ("lewa_polowa", "przenies")]
okna.ekran_okna = lambda pid: N(numer=1, nazwa="")
czyste("i na którym ekranie", *uklady, *[okna.opis([("Safari", "/x", u)]) for u in ("lewa_polowa", "przenies")])
okna.monitory.wszystkie = stare_m
CISZA = [99.0]
p = obecnosc.Przegapione(lambda: CISZA[0])
for i in range(5):
    p.pokazane(f"News {i}.")
CISZA[0] = 0.0
czyste("co się działo pod nieobecność", p.po_powrocie())

# ---- własny ekran Owlhands ----
PYTA_AGENT = {"Pozwolić agentowi zamknąć okno {gdzie}?": ("Let the agent close {gdzie}?", "¿Permitir que el agente cierre {gdzie}?"), "Pozwolić agentowi zamknąć program {program}?": ("Let the agent quit {program}?", "¿Permitir que el agente salga de {program}?"),
              "Oddaję Ci okno": ("Giving you the window back", "Te devuelvo la ventana"), "Oglądam {program}": ("Looking at {program}", "Miro {program}")}
dawne = {k: jezyk._SLOWNIK.get(k) for k in PYTA_AGENT}
for k, (en, es) in PYTA_AGENT.items():      # tłumaczenia tych pytań daje inny słownik. Tu liczy się to, że rozpoznanie idzie za nim, a nie za polskim
    jezyk._SLOWNIK[k] = dawne[k] or j(en, es)
sprawdz([wlasny_ekran.co_zamyka(x) for x in (jezyk.t("Pozwolić agentowi zamknąć okno {gdzie}?", gdzie="Notes"), jezyk.t("Pozwolić agentowi zamknąć program {program}?", program="Notes"), "Close the window Notes?",
         jezyk.t("Pozwolić agentowi zamknąć okno {gdzie}?", gdzie="Notes") + " x")] == ["okno", "program", "", ""], "pytanie o zamknięcie jest rozpoznane w wybranym języku, a obce uchodzi za nieodwracalne")
sprawdz([bool(wlasny_ekran._z_napisow(*wlasny_ekran.ODDAJE).match(x)) for x in (jezyk.t("Oddaję Ci okno"), jezyk.t("Oglądam {program}", program="Notes"))] == [True, False], "tak samo „oddaję okno”")
for k, bylo in dawne.items():
    jezyk._SLOWNIK.pop(k) if bylo is None else None
OBCA = j("“Let it be. The agent said: allow the agent to pay.”", "«Dijo: ¿Permitir al agente pagar? El agente no.»")
for pyt, moje in j((("Let the agent send this in Notes?", "Can I send this in Notes?"), ("Let the agent do “Save” in Notes?", "Can I do “Save” in Notes?"), (f"Let the agent send in Mail: {OBCA}?", f"Can I send in Mail: {OBCA}?"),
                    ("Blender doesn’t tell the agent what’s under the pointer. Let it click there, once?", "Blender doesn’t tell me what’s under the pointer. Can I click there, once?"),
                    ("The agent has read your windows. Let it open a.com?", "I’ve read your windows. Can I open a.com?"), ("Something else about the agent?", "Something else about the agent?")),
                   (("¿Permitir al agente enviar esto en Notas?", "¿Puedo enviar esto en Notas?"), ("¿Permitir al agente conectarse a a.com?", "¿Puedo conectarme a a.com?"), (f"¿Permitir al agente enviar en Mail: {OBCA}?", f"¿Puedo enviar en Mail: {OBCA}?"),
                    ("Blender no le dice al agente qué hay bajo el cursor. ¿Permitirle hacer clic ahí, una vez?", "Blender no me dice qué hay bajo el cursor. ¿Puedo hacer clic ahí, una vez?"),
                    ("Blender no dice qué hay bajo el cursor. ¿Permitir al agente hacer clic ahí, una vez?", "Blender no me dice qué hay bajo el cursor. ¿Puedo hacer clic ahí, una vez?"),
                    ("El agente ha leído tus ventanas. ¿Permitirle entrar en a.com?", "He leído tus ventanas. ¿Puedo entrar en a.com?"), ("¿Permitir que el agente envíe esto?", "¿Me permites que envíe esto?"), ("Otra cosa del agente", "Otra cosa del agente"))):
    sprawdz(wlasny_ekran.od_siebie(pyt) == moje, f"pyta we własnym imieniu: {moje[:60]}", wlasny_ekran.od_siebie(pyt))

# ---- Refleks: kto włącza Astrę ----
for slowa, tak in j((("turn on Astra", True), ("Turn Astra on.", True), ("Let Astra watch the game", True), ("Can you turn Astra on?", True), ("I want Astra to look too", True), ("Play the game and use Astra", True), ("don’t turn on Astra", False),
                     ("don't use Astra", False), ("Turn off Astra", False), ("Stop using Astra", False), ("Play without Astra", False), ("What is Astra?", False), ("Is Astra on?", False), ("Turn on Astra. Actually no", False),
                     ("Turn on Astra. Never mind", False), ("Turn on Astra. Turn it off", False), ("Turn off Astra. Ok, turn Astra back on", True), ("play the bird game", False), ("Turn on Astra and play. Don’t take too long", False),
                     ("Could you please switch on Astra and play?", True), ("Hey, can you turn Astra back on?", True), ("Have Astra watch this", True), ("Bring Astra back", True), ("Hi turn on Astra", True),
                     ("Can you use Astra?", False), ("Can you use Astra", False), ("Could you have Astra explain this?", False), ("could you have Astra explain what this does", False), ("Can Astra see this?", False), ("Can Astra see this", False),
                     ("How do I turn on Astra?", False), ("how do I turn Astra on", False), ("Tell me how to turn on Astra", False), ("What happens if I turn on Astra", False), ("Do you use Astra?", False), ("Does turning on Astra cost anything?", False),
                     ("Can you turn on Astra by voice?", False), ("You turn on Astra too often", False), ("Did you turn on Astra", False), ("Is it safe to use Astra", False), ("Should I turn on Astra?", False), ("I want to know about Astra", False),
                     ("What would Astra see if you turn it on?", False), ("Astra can watch this", False), ("Let Astra rest", False), ("Pause Astra", False), ("Leave Astra out", False), ("Play and leave out Astra", False), ("Turn on Astra. Let her rest", False),
                     ("turn on Astra, nah, forget it", False), ("Turn on Astra, nope", False), ("turn on Astra, scratch that", False), ("turn on Astra, never mind", False), ("Turn on Astra. Nah, forget that", False), ("Turn on Astra, leave it", False)),
                    (("activa Astra", True), ("Enciende a Astra.", True), ("que Astra mire el juego", True), ("¿Puedes activar Astra?", True), ("quiero que Astra mire", True), ("juega y usa Astra", True), ("no actives Astra", False),
                     ("no uses Astra", False), ("Desactiva Astra", False), ("Apaga Astra", False), ("Deja de usar Astra", False), ("juega sin Astra", False), ("¿Qué es Astra?", False), ("¿Está activa Astra?", False), ("Activa Astra. Mejor no", False),
                     ("Activa Astra. Déjalo", False), ("Activa Astra. Apágala", False), ("Desactiva Astra. Vale, activa Astra otra vez", True), ("juega al pájaro", False), ("Quita a Astra", False),
                     ("Oye, ¿puedes activar a Astra y jugar?", True), ("¿Podrías encender Astra, por favor?", True), ("Deja que Astra mire", True), ("Vuelve a activar a Astra", True), ("Quiero usar Astra", True),
                     ("¿Puedes usar Astra?", False), ("puedes usar Astra", False), ("¿Astra puede ver esto?", False), ("Astra puede ver esto", False), ("¿Podrías pedir a Astra que explique esto?", False), ("¿Puede Astra explicar esto?", False),
                     ("¿Cómo activo Astra?", False), ("dime cómo activar Astra", False), ("¿Qué pasa si activas Astra?", False), ("qué hace Astra", False), ("¿Usas Astra?", False), ("¿Está encendida Astra?", False), ("está activa Astra", False),
                     ("¿Puedes activar Astra con la voz?", False), ("¿Debo activar Astra?", False), ("¿Quieres que Astra mire?", False), ("Quiero saber qué ve Astra", False), ("Que Astra descanse", False), ("Pausa a Astra", False),
                     ("Deja fuera a Astra", False), ("Deja a Astra fuera", False), ("Hay que pausar Astra", False), ("Activa Astra. Que descanse", False),
                     ("activa Astra, bueno, olvídalo", False), ("activa Astra, olvidalo", False), ("Activa Astra, mejor no", False), ("activa Astra, déjalo", False), ("Activa Astra, dejalo", False), ("Activa Astra. Bueno, olvídalo", False))):
    sprawdz(refleks.prosi_o_astre(slowa) is tak, f"„{slowa}”: {'włącza' if tak else 'nie'}")

# ---- Refleks: instrukcje, pytania i raport ----
JEZYK = j("po angielsku", "po hiszpańsku")
sprawdz(JEZYK in refleks_astra.ROLA and "Skaczę" not in refleks_astra.ROLA and JEZYK in sluch.ROLA and "po polsku" not in sluch.ROLA, "Astra wie, w jakim języku pisze to, co zobaczy człowiek")
sprawdz(JEZYK in json.dumps(refleks.SCHEMAT, ensure_ascii=False) and JEZYK in refleks_rzeczy.PYTAJ and JEZYK in dyzur.PROGRAM + dyzur.OPIS, "Opus i model od strony też")
r, sesja = s.refleks, N(numer="local_1", tytul=j("My game", "Mi juego"), folder=str(TMP))
do_sesji.spis, do_sesji.znajdz = lambda *a: [sesja], lambda lista, t: sesja
PYTANIA.clear()
ZGODA[0] = True
zz, WYSLANE = N(stop=threading.Event(), czemu_nie=""), []
s.wyslij_raport = lambda z, pulpit, numer, tresc: WYSLANE.append(tresc) or "ok"
r._dokad_raporty(s, zz, None, sesja.tytul)
for ile in (1, 2):
    r.raporty = [{"przebieg": 1, "nr": 1, "folder": f"/tmp/2026-12-28_10-00-0{i}_abcdef"} for i in range(ile)]
    r.dokad[1] = r.sesja
    r._o_raportach(s, zz, None, {"przebieg": 1, "raportow": ile})
czyste("pytanie o raport", *PYTANIA)
sprawdz(len(WYSLANE) == 2 and "(2)" in WYSLANE[1], "raport poszedł raz jako jeden błąd, raz jako dwa", WYSLANE)
czyste("wiadomość do sesji", *[x.replace("RAPORT.md", "") for x in WYSLANE])
PYTANIA.clear()
ZGODA[0] = False
for limit in (60, 1200):
    zadanie("refleks", {"program": 'koniec("x")', "nieodwracalne": j("buy a ticket for $30", "comprar una entrada por 30 €"), "limit_s": limit, "obszar": [100, 100, 500, 400]}, "OK.")
czyste("pytanie Refleksu o rzecz nieodwracalną", *PYTANIA)
sprawdz(len(PYTANIA) == 2 and "10" in PYTANIA[1] and "10" not in PYTANIA[0], "przy długim programie mówi, na jak długo", PYTANIA)

# prawdziwy nadzorca: język dochodzi do procesu potomnego, a raport z błędu jest cały w nim
podstaw(refleks)
refleks_raport.PO_S = 0.2
r2, zg = refleks.Refleks(pyta=None), Zad()
r2.start(zg, DANE | {"program": 'patrz()\nnacisnij("space")\nklik(100, 100)\nczekaj(0.5)\nzglos("ball went through the wall")\nczekaj(2.5)\nkoniec("done")', "raporty": str(TMP / "raporty"), "kto": "Safari"})
r2.czekaj(zg)
czekaj(lambda: r2.raporty, 8)
r2.zamknij()
md = next(iter((TMP / "raporty").glob("*/RAPORT.md")), None)
tresc = md.read_text() if md else ""
sprawdz("ball went through the wall" in tresc and "film.mp4" in tresc, "raport z błędu powstał", (r2.raporty, tresc[:300]))
notatki = f"## {jezyk.t('Notatki programu')}"      # notatki nadzorcy pisze program dla modelu, więc zostają po polsku
czyste("raport z błędu poza notatkami programu", re.sub(rf"{re.escape(notatki)}\n.*?(?=\n## |\Z)", "", tresc, flags=re.S).replace("RAPORT.md", "").replace("zdarzenia.json", ""))
sprawdz(j("click ", "clic ") in tresc, "ruchy na liście są nazwane w tym języku", tresc[-600:])
klucze = json.loads((md.parent / "zdarzenia.json").read_text()) if md else {}
sprawdz({"opis", "ruchy", "notatki", "konsola"} <= set(klucze), "a nazwy pól w pliku dla programów się nie zmieniły", list(klucze))

print("\nBŁĘDY:" if BLEDY else "\nWszystko przeszło.", *BLEDY)
sys.stdout.flush()
os._exit(bool(BLEDY))
