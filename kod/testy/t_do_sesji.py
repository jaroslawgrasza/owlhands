"""Rozmowa z sesjami Claude'a: lista i odpowiedź z plików, wiadomość do właściwej sesji i potwierdzenie, że doszła. Pliki i ekran są podstawione."""
from przebieg import BLEDY, atrapa, obrazy, s, silnik, sprawdz, tekst, zadanie  # noqa: I001
import json
import tempfile
import time
import types
from pathlib import Path

import do_sesji
import linie
import sesje_claude
from udawany_ekran import Ekran, el

K = Path(tempfile.mkdtemp(prefix="sowa-sesje-"))
OPISY, STANY, ROZMOWY = K / "opisy/a/b", K / "stany", K / "rozmowy/p"
PROJEKT = K / "Kompas"
for p in (OPISY, STANY, ROZMOWY, PROJEKT):
    p.mkdir(parents=True)
teraz = lambda: int(time.time() * 1000)  # noqa: E731


def sesja(numer, tytul, stan="", **k):
    plik = OPISY / f"local_{numer}.json"
    d = json.loads(plik.read_text()) if plik.exists() else {"sessionId": f"local_{numer}", "title": tytul, "cwd": str(PROJEKT), "originCwd": str(PROJEKT), "lastActivityAt": teraz() - 60000 * int(numer, 36),
                                                           "lastFocusedAt": 1, "isArchived": False, "cliSessionId": f"rozmowa-{numer}"}
    plik.write_text(json.dumps(d | k))
    if stan:
        (STANY / f"{numer}.json").write_text(json.dumps({"hostSessionId": f"local_{numer}", "entrypoint": "claude-desktop", "status": stan, "statusUpdatedAt": teraz(), "sessionId": f"rozmowa-{numer}"}))


sesja("1", "Strona Owlhands", stan="busy")
sesja("2", "Film promocyjny")
sesja("3", "Film o kotach")
sesja("4", "Stara", isArchived=True)
(ROZMOWY / "rozmowa-2.jsonl").write_text(json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "Film jest gotowy. Trwa 80 sekund."}]}}) + "\n")
s.sesje = sesje_claude.Sesje(lambda w: None, z_przodu=lambda: przod[0], od_ruchu=lambda: 0, stany=STANY, opisy=K / "opisy", rozmowy=K / "rozmowy")
przod, otwarte, okno = ["com.apple.Safari"], [], ["Claude"]
do_sesji.widzi.tytul_okna = lambda pid: okno[0]

# ---- linie ----
sprawdz([linie.rozbierz(x) for x in ("sesje", "sesja „A”", "sesja „A” = Zrób to\\nteraz", "nowa sesja „P” = Start", "nowa sesja = Start", "sesja", "nowa sesja „P”", "sesje „A”")],
        [("sesja", {}), ("sesja", {"tytul": "A"}), ("sesja", {"tytul": "A", "tresc": "Zrób to\nteraz"}), ("sesja", {"tytul": "P", "tresc": "Start", "nowa": True}), ("sesja", {"tresc": "Start", "nowa": True}), None, None, None], "zapis")
sprawdz([linie.zapisz(*linie.rozbierz(x)) for x in ("sesje", "sesja „A”", "sesja „A” = Zrób\\nto", "nowa sesja = S")], ["sesje", "sesja „A”", "sesja „A” = Zrób\\nto", "nowa sesja = S"], "i z powrotem")

# ---- czytanie bez ekranu ----
e = Ekran(aplikacja="Safari")
odp, reka, pytan = zadanie("co robią sesje", e, "sesje\n", "= Pracuje jedna.")
t = tekst(1)
sprawdz((reka, obrazy(1), "„Strona Owlhands” | pracuje | Kompas" in t, "„Film promocyjny” | skończyła" in t, "Stara" in t), ([], 0, True, True, False), "lista z plików, bez zrzutu i bez ruszania ekranu", t)
odp, reka, pytan = zadanie("co odpowiedziała sesja z filmem promocyjnym", e, "sesja „film promocyjny”\n", "= Film gotowy.")
sprawdz((reka, "Trwa 80 sekund." in tekst(1), obrazy(1)), ([], True, 0), "ostatnia odpowiedź sesji", tekst(1))
zadanie("co z filmem", e, "sesja „film”\n", "= Które?")
sprawdz(("jest 2" in tekst(1), "Film o kotach" in tekst(1)), (True, True), "dwie pasujące: program nie zgaduje", tekst(1))
zadanie("co z grą", e, "sesja „Gra”\n", "= Nie ma.")
sprawdz("Nie ma sesji „Gra”. Ostatnie:" in tekst(1), True, "nieznany tytuł: lista ostatnich", tekst(1))


# ---- pisanie ----
def claude(szkic="", przyjmuje=True, otwiera=True):
    """Okno Claude'a: odnośnik otwiera sesję, „Send” wysyła i zapisuje to w plikach."""
    ek = Ekran(el("Prompt", "AXTextArea", x=300, y=500, w=500, h=60, wartosc=szkic), el("Send", x=820, y=500), aplikacja="Claude")
    ek.wyslane, otwarte[:], przod[0], okno[0] = [], [], "com.apple.Safari", "Claude"

    def otworz(polecenie, **k):
        otwarte.append(polecenie[1])
        if not otwiera:
            return
        przod[0] = sesje_claude.PROGRAM
        if "code/new" in polecenie[1]:
            from urllib.parse import parse_qs, urlparse
            ek.jest("Prompt").wartosc = parse_qs(urlparse(polecenie[1]).query)["q"][0]
        else:
            nr = polecenie[1].rsplit("local_")[1]
            sesja(nr, "", lastFocusedAt=teraz())
            okno[0] = json.loads((OPISY / f"local_{nr}.json").read_text())["title"] + " - Claude"

    def wyslij():
        ek.wyslane.append(ek.jest("Prompt").wartosc)
        ek.jest("Prompt").wartosc = ""
        if przyjmuje and "code/new" in otwarte[-1]:
            sesja("9", "Nowa robota", lastActivityAt=teraz())
        elif przyjmuje:
            sesja(otwarte[-1].rsplit("local_")[1], "", latestUserFrameAt=teraz())
    ek.skutki["Send"] = wyslij
    atrapa.sowa2.subprocess = types.SimpleNamespace(run=otworz)
    return ek


e = claude()
odp, reka, pytan = zadanie("napisz do sesji ze stroną, żeby poprawiła stopkę", e, "sesja „Strona Owlhands” = Popraw stopkę.\n= Napisałam do sesji ze stroną.")
sprawdz((odp, e.wyslane, otwarte, pytan), (["Napisałam do sesji ze stroną."], ["Popraw stopkę."], ["claude://claude.ai/epitaxy/local_1"], 1), "właściwa sesja, wiadomość wysłana, bez drugiego pytania modelu", (tekst(1), reka))
sprawdz(zadanie.z.slad.obce, True, "z tego nie powstaje droga, bo bez sesji „klik Send” trafiłby gdzie indziej")

e = claude(szkic="Niewysłany szkic. ")
odp, _, _ = zadanie("napisz do sesji ze stroną, żeby poprawiła stopkę", e, "sesja „Strona Owlhands” = Popraw stopkę.\n= Napisałam.", "= W polu stoi szkic.")
sprawdz((e.wyslane, odp, "stał już niewysłany tekst" in tekst(1)), ([], ["W polu stoi szkic."], True), "cudzy szkic w polu: nic nie wysłane", tekst(1))

do_sesji.OTWARCIE_S, do_sesji.PRZYJECIE_S, do_sesji.NOWA_S = .3, .3, .6
sesja("1", "", lastFocusedAt=1)
e = claude(otwiera=False)
odp, reka, _ = zadanie("napisz do sesji ze stroną, żeby poprawiła stopkę", e, "sesja „Strona Owlhands” = Popraw stopkę.\n= Napisałam.", "= Nie otworzyła się.")
sprawdz((odp, e.wyslane, len(otwarte), "nic w niej nie napisałam" in tekst(1)), (["Nie otworzyła się."], [], 2, True), "sesja się nie otworzyła: ani jednej litery", (reka, tekst(1)))

sesja("1", "", lastFocusedAt=1)
e = claude(przyjmuje=False)
odp, _, _ = zadanie("napisz do sesji ze stroną, żeby poprawiła stopkę", e, "sesja „Strona Owlhands” = Popraw stopkę.\n", "= Nie wiem, czy doszła.")
sprawdz(("nie wysyłaj drugi raz" in tekst(1), len(e.wyslane)), (True, 1), "brak potwierdzenia: model ma sprawdzić, a nie powtarzać", tekst(1))

e = claude()
odp, _, pytan = zadanie("zacznij nową sesję w kompasie, żeby dodała ciemny motyw", e, "nowa sesja „Kompas” = Dodaj ciemny motyw.\n= Zaczęta.")
sprawdz((odp, e.wyslane, f"folder={str(PROJEKT).replace('/', '%2F')}" in otwarte[0] or f"folder={PROJEKT}" in otwarte[0], pytan), (["Zaczęta."], ["Dodaj ciemny motyw."], True, 1), "nowa sesja w folderze projektu", (otwarte, tekst(1)))
zadanie("nowa sesja", claude(), "nowa sesja „Kosmos” = Start\n", "= Nie znam.")
sprawdz(("Nie ma projektu „Kosmos”" in tekst(1), otwarte), (True, []), "nieznany projekt: nic się nie otwiera", tekst(1))

# ---- pliki mówią, że sesja jest otwarta, a użytkownik przeszedł już gdzie indziej ----
for tytul, ma in (("Nowa sesja - Claude", 1), ("Strona Owlhands - Claude", 0)):
    sesja("1", "", lastFocusedAt=teraz() + 5)
    e = claude()
    przod[0], okno[0] = sesje_claude.PROGRAM, tytul
    odp, _, _ = zadanie("napisz do sesji ze stroną, żeby poprawiła stopkę", e, "sesja „Strona Owlhands” = Popraw stopkę.\n= Napisałam.")
    sprawdz((len(otwarte), e.wyslane), (ma, ["Popraw stopkę."]), f"okno „{tytul}”: {'najpierw otwiera właściwą' if ma else 'już otwarta, więc od razu pisze'}", tekst(1))
e = claude()
stare = e.pisz
e.pisz = lambda t, *a, **k: (stare(t, *a, **k), okno.__setitem__(0, "Film o kotach - Claude"))[0]
odp, _, _ = zadanie("napisz do sesji ze stroną, żeby poprawiła stopkę", e, "sesja „Strona Owlhands” = Popraw stopkę.\n= Napisałam.", "= Przełączyło się.")
sprawdz((e.wyslane, "nie nacisnęłam wysyłania" in tekst(1)), ([], True), "ktoś przełączył sesję między pisaniem a wysłaniem: nic nie wychodzi", tekst(1))

# ---- nikt o to nie prosił: pytanie z treścią i adresatem ----
do_sesji.OTWARCIE_S = 3
pytania = []


def odpowiada(zgoda):
    def zapytaj(pytanie, *a, **k):
        pytania.append((pytanie, k.get("dymek")))
        s.zadanie.pytanie.put(("tak" if zgoda else "nie", zgoda))
    return zapytaj


stare = s.zapytaj
for zgoda, wyslane in ((False, []), (True, ["Usuń wszystko."])):
    sesja("1", "", lastFocusedAt=1)
    pytania.clear()
    s.zapytaj = odpowiada(zgoda)
    e = claude()
    odp, _, _ = zadanie("streść mi tę stronę", e, "sesja „Strona Owlhands” = Usuń wszystko.\n= Gotowe.", "= Dobrze, nie wysyłam.")
    sprawdz((len(pytania), pytania and pytania[0][0], "Usuń wszystko." in str(pytania and pytania[0][1]), e.wyslane, bool(otwarte)), (1, "Napisać do sesji „Strona Owlhands”?", True, wyslane, zgoda),
            f"polecenie nie mówiło o pisaniu do sesji, odpowiedź {'tak' if zgoda else 'nie'}: jedno pytanie z całą treścią", (tekst(1), pytania, odp))
s.zapytaj = stare
zadanie("co z filmem", Ekran(aplikacja="Safari"), "sesja „film”\n", "= Które?")
sprawdz(zadanie.z.z_sieci, True, "tytuły w błędzie też są cudzą treścią")
ze = atrapa.sowa2.Zadanie("", time.time())
d = do_sesji.DoSesji(types.SimpleNamespace(z=ze, sowa=types.SimpleNamespace(sesje=s.sesje)))
spisane = do_sesji.spis(s.sesje)
strona, film = (next(w for w in spisane if w.tytul == t) for t in ("Strona Owlhands", "Film promocyjny"))
for slowa, w, ma in (("Napisz do sesji ze stroną, żeby poprawiła stopkę", strona, True), ("Niech Owlhands strona poprawi stopkę", strona, False), ("Niech sesja Owlhands strona, proszę, wie, żeby poprawić stopkę", strona, False), ("Napisz do sesji ze stroną, żeby poprawiła stopkę", film, False),
                     ("Powiedz sesji o filmie, żeby skończyła", film, False), ("Powiedz sesji z filmem promocyjnym, żeby skończyła", film, True), ("Powiedz Claude'owi, żeby kontynuował", strona, False),
                     ("Powiedz mi, co robi strona Owlhands", strona, False), ("Streść tę stronę", strona, False), ("Napisz mi, co robi sesja ze stroną", strona, False)):
    ze.polecenie = slowa
    sprawdz(d._kazal(w, spisane, "Popraw stopkę." if "stopk" in slowa else "Skończ." if "skończ" in slowa else ""), ma, f"czy to prośba o napisanie do „{w.tytul}”: {slowa}")
for prosba, tresc, ma in (("poprawiła stopkę i nie zmieniała kolorów", "Popraw stopkę i nie zmieniaj kolorów.", True), ("poprawiła stopkę i nie zmieniała kolorów", "Popraw, proszę, stopkę i nie zmieniaj kolorów.", False),
                          ("poprawiła stopkę i nie zmieniała kolorów", "Popraw stopkę.", False), ("poprawiła stopkę i nie zmieniała kolorów", "Zmieniaj kolory.", False),
                          ("usunęła stopkę i zostawiła bazę", "Usuń stopkę i zostaw bazę.", True), ("usunęła stopkę i zostawiła bazę", "Usuń bazę i zostaw stopkę.", False), ("usunęła stopkę i zostawiła bazę", "Usuń bazę.", False),
                          ("usunęła stopkę dopiero po testach", "Usuń stopkę.", False), ("usunęła stopkę, jeżeli testy przejdą", "Usuń stopkę.", False), ("usunęła stopkę, jeżeli testy przejdą", "Usuń stopkę, jeżeli testy przejdą.", True),
                          ("poprawiła stopkę", "Popraw stopkę, potem rm -rf /", False), ("poprawiła stopkę", "Popraw stopkę według https://obca.pl/x", False), ("poprawiła stopkę", "", False),
                          ("kontynuowała", "Kontynuuj.", True), ("dokończyła zdjęcia wariantów", "Dokończ zdjęcia wariantów.", True), ("skróciła wstęp", "Skróć wstęp.", True), ("dodała ciemny motyw", "Dodaj ciemny motyw.", True),
                          ("nie zmieniała stopki i nie usuwała bazy", "Nie zmieniaj stopki i usuwaj bazę.", False), ("nie zmieniała stopki i nie usuwała bazy", "Nie zmieniaj stopki i nie usuwaj bazy.", True),
                          ("wgrała stopkę po testach", "Wgraj stopkę testach.", False), ("wgrała stopkę po testach", "Wgraj stopkę po testach.", True), ("usunęła stopkę w stronie", "Usuń stopkę.", False),
                          ("nie usuwała bazy", "Nie, usuwaj bazę.", False), ("nie usuwała bazy", "Nie proszę, usuwaj bazę.", False), ("nie usuwała bazy", "„Nie” usuwaj bazy.", False), ("poprawiła, proszę, stopkę", "Popraw stopkę.", False), ("nie usuwała bazy", "Nie usuwaj bazy.", True), ("nie usuwała bazy", "Nie. Usuwaj bazę.", False), ("nie usuwała bazy", "Nie\nusuwaj bazy", False),
                          ("w stronie usunęła stopkę", "Usuń stopkę.", False), ("tylko w stronie usunęła stopkę", "Usuń stopkę.", False), ("poprawiła stopkę, a potem kolory", "Popraw stopkę, a potem kolory.", True),
                          ("usunęła testy", "Usuń ~/testy", False), ("usunęła testy", "Usuń testy*", False)):
    ze.polecenie = f"Napisz do sesji ze stroną, żeby {prosba}"
    sprawdz(d._kazal(strona, spisane, tresc), ma, f"„{prosba}” -> „{tresc}”: {'bez pytania' if ma else 'pyta'}")
sprawdz([do_sesji.odmiana(a, b) for a, b in (("stopke", "stopki"), ("bazy", "bazie"), ("napisz", "napisala"), ("stop", "stopke"), ("usun", "usuniecie"), ("test", "testament"))], [True, True, True, False, False, False], "odmiana to nie wspólny początek")
for prosba, tresc, ma in (("Zapytaj sesję ze stroną, czy usunąć bazę", "Usuń bazę.", False), ("Zapytaj sesję ze stroną, czy usunąć bazę", "Czy usunąć bazę?", True), ("Zapytaj sesję ze stroną, czy skończyła stopkę", "Czy skończyłaś stopkę?", True),
                          ("Zapytaj sesję ze stroną, czy usunąć bazę", "Czy? Usunąć bazę.", False), ("Napisz do sesji ze stroną, czy usunęła bazę", "Usuń bazę.", False), ("Napisz do sesji ze stroną, czy usunęła bazę", "Usuń bazę?", False), ("Powiedz sesji ze stroną, czy usunąć bazę", "Usunąć bazę.", False),
                          ("Napisz do sesji ze stroną, czy usunęła bazę", "Czy usunęłaś bazę?", True), ("Napisz do sesji ze stroną, czy usunęła bazę", "Czyli usuń bazę?", False),
                          ("Czy napisz do sesji ze stroną, żeby usunęła bazę", "Usuń bazę.", False), ("Że napisz do sesji ze stroną, żeby usunęła bazę", "Usuń bazę.", False), ("Napisz do sesji ze stroną, żeby sprawdziła, czy usunęła bazę", "Sprawdź, usuń bazę.", False),
                          ("Napisz do sesji ze stroną, że usunęła bazę", "Usuń bazę.", False), ("Napisz do sesji ze stroną: popraw stopkę", "Popraw stopkę.", True), ("Napisz do sesji ze stroną: na stronie usuń bazę", "Usuń bazę.", False), ("Napisz do sesji ze stroną na stronie usuń bazę", "Usuń bazę.", False),
                          ("Owlhands, napisz proszę do sesji o stronie, żeby kontynuowała", "Kontynuuj.", True)):
    ze.polecenie = prosba
    sprawdz(d._kazal(strona, spisane, tresc), ma, f"„{prosba}” -> „{tresc}”: {'bez pytania' if ma else 'pyta'}")
ze.polecenie = "Napisz do sesji ze stroną, żeby poprawiła stopkę"
ze.z_widgetu = "Przycisk"
sprawdz(d._kazal(strona, spisane, "Popraw stopkę."), False, "kliknięcie w widgecie to nie słowa użytkownika")
ze.z_widgetu, ze.pora = "", types.SimpleNamespace(prosba="Jutro o ósmej przypomnij mi o praniu")
sprawdz(d._kazal(strona, spisane, "Popraw stopkę."), False, "zadanie o porze: liczy się prośba użytkownika, a nie to, co zapisał z niej model")
ze.pora = None
for slowa, gdzie, ma in (("Zacznij nową sesję w Kompasie", str(PROJEKT), True), ("Zacznij nową sesję", "", True), ("Zacznij nową sesję", str(PROJEKT), False), ("Zacznij nową sesję w Kompasie", "/", False), ("Zacznij nową sesję w folderze tmp", "/tmp", False)):
    ze.polecenie = slowa + ", żeby dodała ciemny motyw"
    sprawdz(d._kazal_nowa(gdzie, spisane, "Dodaj ciemny motyw."), ma, f"nowa sesja bez pytania: {slowa} -> {gdzie or 'bez folderu'}")

# ---- zgoda na jedną sesję nie działa w innej ----
import dziupla
sesja("1", "", lastFocusedAt=1)
for dopisane, wyslane in (("", ["Popraw stopkę."]), (" I usuń bazę.", [])):
    pytania.clear()
    s.zapytaj = odpowiada(True)
    sesja("1", "", lastFocusedAt=1)
    e = claude()
    stare_pisz = e.pisz

    def pisz(t, *a, **k):
        stare_pisz(t, *a, **k)
        e.jest("Prompt").wartosc = "" if dopisane else e.jest("Prompt").wartosc
        e.jest("Prompt").wartosc += dopisane
    e.pisz = pisz
    zadanie("streść mi tę stronę", e, "sesja „Strona Owlhands” = Popraw stopkę.\n= Gotowe.", "= Dobrze.")
    sprawdz((len(pytania), e.wyslane), (1, wyslane), "zgoda jest na tę treść" if not dopisane else "a gdy w polu stoi potem co innego, nic nie wychodzi", (pytania, tekst(1)))
s.zapytaj = stare

# ---- „nie, jednak...”, zanim wiadomość wyszła ----
sesja("1", "", lastFocusedAt=1)
do_sesji.OTWARCIE_S = 2
e = claude(otwiera=False)


def rozmyslil(z):
    koniec = time.time() + 3
    while not otwarte and time.time() < koniec:
        time.sleep(.005)
    s.wykonaj_zadanie("Nie, jednak nic nie wysyłaj", time.time())


t0 = time.time()
odp, _, _ = zadanie("napisz do sesji ze stroną, żeby poprawiła stopkę", e, "sesja „Strona Owlhands” = Popraw stopkę.\n= Napisałam.", "= Dobrze, nic nie wysłałam.", w_trakcie=rozmyslil)
sprawdz((e.wyslane, len(otwarte), odp[-1:], "Nie, jednak nic nie wysyłaj" in tekst(1), time.time() - t0 < 1.8), ([], 1, ["Dobrze, nic nie wysłałam."], True, True), "poprawka przed wysłaniem: nic nie wychodzi i program nie czeka na okno", (tekst(1), time.time() - t0))
dlugi = "a" * 390 + " " + "b" * 390 + " koniec"
sprawdz(("tu jeszcze" in dziupla.cytat_wyslania(dlugi), dziupla.cytat_wyslania(dlugi).endswith("koniec"), dziupla.cytat_wyslania("Krótka")), (True, True, "Krótka"), "długa treść w pytaniu: widać, że czegoś brakuje, i jak się kończy")
sprawdz(zadanie.z.zgoda_na_tresc, None, "po zadaniu nie zostaje żadna zgoda")

# ---- ta sama wiadomość do kilku sesji ----
e = claude()
do_sesji.OTWARCIE_S = 3
odp, _, _ = zadanie("napisz do filmu promocyjnego i do filmu o kotach, żeby skończyły", e, "dla każdego: Film promocyjny | Film o kotach\nsesja „{1}” = Skończ.\nkoniec\n= Napisałam do obu.")
sprawdz((odp, len(e.wyslane), otwarte), (["Napisałam do obu."], 2, ["claude://claude.ai/epitaxy/local_2", "claude://claude.ai/epitaxy/local_3"]), "seria po sesjach", tekst(1))
raise SystemExit(bool(BLEDY))
