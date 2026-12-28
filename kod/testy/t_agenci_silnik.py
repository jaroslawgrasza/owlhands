"""Agent w tle na prawdziwym silniku Claude Code i udawanym API: terminal w piaskownicy, czuwanie, koniec czasu, dopisek w trakcie pracy.
Zero kosztów, nic nie wychodzi do sieci. Wszystko, co tu jest, zawiodło naprawdę 23-24.12.2026."""
import asyncio
import dataclasses
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import agenci_proces as ap  # noqa: E402
from falszywe_api import Api  # noqa: E402

BLEDY = []
ap.WYNIKI = Path(tempfile.mkdtemp(prefix="sowa-test-agent-"))
prawdziwe_which = shutil.which
shutil.which = lambda n, *a, **k: None if n == "npx" else prawdziwe_which(n, *a, **k)   # bez przeglądarki
zdarzenia: dict[int, list] = {}
ap.wypisz = lambda **d: zdarzenia.setdefault(d["id"], []).append((time.time(), d))


def sprawdz(jest, ma, opis, co=""):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis + (f"   {co}" if jest != ma and co else ""), flush=True)
    if jest != ma:
        BLEDY.append(opis)


def agent(nr, scenariusz, limit_s=None):
    api = Api(scenariusz)
    a = ap.Praca({"id": nr, "zadanie": "Zrób to.", "nazwa": f"Próba {nr}"})
    if limit_s:
        a.limit_s = limit_s
    opcje = a.opcje
    a.opcje = lambda: dataclasses.replace(o := opcje(), env={**o.env, **api.env(), "CLAUDE_CODE_MAX_RETRIES": "0"})
    a.praca = asyncio.create_task(ap.prowadz(a))
    return a, api


def mowi(nr): return [d.get("tekst", "") for _, d in zdarzenia.get(nr, []) if d["t"] in ("wynik", "blad")]


async def az(warunek, ile):
    koniec = time.time() + ile
    while time.time() < koniec and not warunek():
        await asyncio.sleep(.05)
    return warunek()


async def koniec(a):
    a.praca.cancel()
    await asyncio.wait([a.praca], timeout=10)


async def terminal():
    a, api = agent(1, [[("narz", "Bash", {"command": "date +%Y", "description": "Data"})],
                       [("narz", "Bash", {"command": "cat <<'EOF'\nraz dwa\nEOF", "description": "Heredoc"})],
                       [("narz", "Bash", {"command": "touch $TMPDIR/x && echo zapis-ok", "description": "Tymczasowy"})],
                       [("tekst", "Zrobione.")]])
    await az(lambda: mowi(1), 60)
    sprawdz([(blad, t.strip()) for blad, t in api.wyniki_narzedzi()], [(False, time.strftime("%Y")), (False, "raz dwa"), (False, "zapis-ok")],
            "polecenia w terminalu agenta działają, także heredoc i folder tymczasowy (50 z 57 kończyło się „Exit code 1”)")
    await koniec(a)
    sprawdz(os.path.exists(getattr(a, "tymczasowy", "/")), False, "po pracy folder tymczasowy znika")


async def czuwanie():
    a, api = agent(2, [[("narz", "Bash", {"command": "sleep 3", "description": "Czekam do kolejnego sprawdzenia", "run_in_background": True})],
                       [("tekst", "Sesja nadal pracuje. Pilnuję dalej.")],
                       [("narz", "Bash", {"command": "echo sprawdzam", "description": "Sprawdzam sesję"})],
                       [("tekst", "Sesja skończyła: strona gotowa.")],
                       [("tekst", "Odpowiedź na dopytanie: siedem etapów.")]])
    await az(lambda: len(mowi(2)) >= 2, 40)
    sprawdz(mowi(2), ["Sesja nadal pracuje. Pilnuję dalej.", "Sesja skończyła: strona gotowa."], "agent, który czekał poleceniem w tle, melduje się sam, gdy się doczeka")
    czeka = [d.get("czeka") for _, d in zdarzenia[2] if d["t"] == "wynik"]
    sprawdz(czeka, [True, False], "i mówi, kiedy jeszcze na coś czeka")
    a.dopiski.put_nowait("Ile było etapów?")
    await az(lambda: len(mowi(2)) >= 3, 20)
    sprawdz(mowi(2)[-1], "Odpowiedź na dopytanie: siedem etapów.", "a dopytanie dostaje swoją odpowiedź, nie poprzedni meldunek")
    await koniec(a)


async def po_czasie():
    def wolno(z):
        time.sleep(6)
        return [("tekst", "STARA odpowiedź: raport gotowy.")]
    a, api = agent(3, [wolno, [("tekst", "Stoję na logowaniu. Które konto?")], [("tekst", "NOWA odpowiedź: jest siedemnasta.")]], limit_s=4)
    await az(lambda: mowi(3), 30)
    a.limit_s = 30
    a.dopiski.put_nowait("Która godzina?")
    await az(lambda: len(mowi(3)) >= 2, 30)
    sprawdz(mowi(3), ["Stoję na logowaniu. Które konto?", "NOWA odpowiedź: jest siedemnasta."], "gdy nic nie przybyło, mówi, na czym stoi, i pyta, a następne pytanie nie dostaje spóźnionej odpowiedzi na poprzednie")
    sprawdz("nie przybył żaden plik" in str(api.zapytania[1]["messages"]), True, "i wie, czemu ma przestać")
    await koniec(a)


async def przybywa():
    """Limit to 4 s, praca trwa kilkanaście: dopóki co chwilę powstaje coś nowego, agent pracuje dalej. Ten sam krok w kółko to nie jest coś nowego."""
    a, api = agent(10, [*([("narz", "Bash", {"command": f"sleep 2; echo {i} > plik{i}.md", "description": "Zapisuję następny"})] for i in range(6)), [("tekst", "Wszystkie sześć gotowe.")]], limit_s=4)
    b, api_b = agent(11, [*([("narz", "Bash", {"command": "sleep 2; true", "description": f"Próbuję inaczej, sposób {i}"})] for i in range(2)), [("narz", "Bash", {"command": "sleep 9; true", "description": "Próbuję zupełnie inaczej"})],
                          [("tekst", "Nie mogę się zalogować. Masz hasło?")], [("tekst", "Dodatkowa tura.")]], limit_s=4)
    c, api_c = agent(12, [*([("narz", "Bash", {"command": f"sleep 1; echo {i}", "description": f"Czytam stronę {i}"})] for i in range(12)), [("tekst", "Przeczytałam dwanaście stron.")]], limit_s=5)
    await az(lambda: mowi(10) and mowi(11) and mowi(12), 70)
    sprawdz((mowi(10), [d["t"] for _, d in zdarzenia[10] if d["t"] in ("wynik", "blad")]), (["Wszystkie sześć gotowe."], ["wynik"]), "komu przybywa plików, ten pracuje dłużej niż limit")
    sprawdz(mowi(12), ["Przeczytałam dwanaście stron."], "research bez plików też: liczą się różne kroki")
    sprawdz(mowi(11), ["Nie mogę się zalogować. Masz hasło?"], "kto powtarza ten sam krok, przestaje i pyta, choćby za każdym razem nazwał go inaczej", [d for _, d in zdarzenia[11]][-4:])
    for x in (a, b, c):
        await koniec(x)


async def pytanie_nie_zabiera_czasu():
    a = ap.Praca({"id": 13, "zadanie": "", "nazwa": "Pytanie"})
    async with asyncio.timeout(1) as a.termin:
        pyta = asyncio.create_task(a.zapytaj("Mogę?"))
        await asyncio.sleep(.1)
        a.widac["p1"].set()
        await asyncio.sleep(1.5)
        a.pytania["p1"].set_result(True)
        odp = await pyta
        zostalo = a.termin.when() - asyncio.get_running_loop().time()
    sprawdz((odp, .8 < zostalo < 1.1), (True, True), "czas, w którym czekał na zgodę użytkownika, nie liczy się jako stanie w miejscu", zostalo)


async def dopisek_w_trakcie():
    ruszyl = asyncio.Event()
    petla = asyncio.get_running_loop()

    def krok(bloki, ile=0.0):
        def f(z):
            petla.call_soon_threadsafe(ruszyl.set)
            time.sleep(ile)
            return bloki
        return f
    a, api = agent(4, [krok([("narz", "Bash", {"command": "echo raport > raport.md", "description": "Piszę raport"})], 2.0),
                       krok([("narz", "Bash", {"command": "echo notatka > notatka.md", "description": "Piszę notatkę"})]),
                       krok([("tekst", "Raport i notatka gotowe.")]), krok([("tekst", "Dodatkowa tura.")])])
    await asyncio.wait_for(ruszyl.wait(), 40)
    a.dopiski.put_nowait("Zrób też NOTATKA.")
    await az(lambda: mowi(4), 30)
    await asyncio.sleep(1)
    sprawdz("NOTATKA" in str([z["messages"] for z in api.zapytania[1:3]]), True, "dopowiedzenie dociera do agenta w trakcie pracy, a nie po niej (czekało 87 s)")
    sprawdz(mowi(4)[-1:] and "notatka" in " ".join(mowi(4)).lower(), True, "i jest w wyniku", mowi(4))
    await koniec(a)


async def poczekaj():
    a, api = agent(5, [[("narz", "mcp__postep__poczekaj", {"sekundy": 7})], [("tekst", "Doczekałam się.")]], limit_s=5)
    b, api_b = agent(6, [[("narz", "mcp__postep__poczekaj", {"sekundy": 60})], [("tekst", "Dopowiedziane.")], [("tekst", "Dodatkowa tura.")]])
    await az(lambda: [z for z in api_b.zapytania], 40)
    await asyncio.sleep(1.5)
    b.dopiski.put_nowait("I powiedz, ile trwała.")
    await az(lambda: mowi(6) and mowi(5), 40)
    sprawdz(mowi(5), ["Doczekałam się."], "czekanie nie zabiera czasu na pracę")
    sprawdz([(blad, "dopowiedział" in t) for blad, t in api_b.wyniki_narzedzi()][:1], [(False, True)], "a dopowiedzenie użytkownika je przerywa", api_b.wyniki_narzedzi())
    await koniec(a)
    await koniec(b)


async def blad_silnika():
    """Limit albo brak sieci w środku pracy: agent oddaje to, co już zrobił, i żyje dalej, więc „spróbuj jeszcze raz” nie zaczyna od zera."""
    a, api = agent(7, [[("narz", "Bash", {"command": "echo raport > raport.md", "description": "Piszę raport"})], 500, [("tekst", "Raport gotowy.")]])
    await az(lambda: mowi(7), 40)
    blad = next(d for _, d in zdarzenia[7] if d["t"] in ("wynik", "blad"))
    sprawdz((blad["t"], blad.get("pliki"), blad.get("katalog")), ("blad", ["raport.md"], str(a.katalog)), "błąd silnika nie zabiera plików, które już powstały", blad)
    sprawdz(a.praca.done(), False, "a agent żyje dalej")
    a.dopiski.put_nowait("Spróbuj jeszcze raz.")
    await az(lambda: len(mowi(7)) >= 2, 20)
    sprawdz(mowi(7)[1:], ["Raport gotowy."], "i kończy, gdy ktoś poprosi jeszcze raz")
    sprawdz([w in str(api.zapytania[-1]["messages"]) for w in ("Zrób to.", "echo raport", "Spróbuj jeszcze raz.")], [True] * 3, "pamiętając całą dotychczasową pracę")
    await koniec(a)


def co_mowi():
    for tekst, ma in (("silnik agenta: Claude AI usage limit reached|1766700000", "limit"), ("silnik agenta: You've hit your weekly limit", "limit"), ("silnik agenta: API Error: 429 rate limit exceeded", "limit"),
                      ("silnik agenta: API Error: Connection dropped (ECONNRESET)", "internet"), ("silnik agenta: API Error: Unable to connect to API", "internet"), ("silnik agenta: API Error: 529 Overloaded", "przeciążony"),
                      ("Command failed with exit code 1", "padł"), ("silnik agenta: error_max_turns", "kroków"), ("KeyError: 'x'", "coś poszło nie tak")):
        sprawdz(ma in ap.czemu(tekst), True, f"„{tekst}” po ludzku", ap.czemu(tekst))


async def prywatne():
    """Sowa ma wiedzieć, że agent zajrzał w rzeczy użytkownika, zanim on skończy: po jej restarcie kto inny weźmie jego pliki."""
    obcy = Path(tempfile.mkdtemp(prefix="sowa-test-moje-"))
    (obcy / "rachunek.txt").write_text("120 zł")
    a, api = agent(8, [[("narz", "Read", {"file_path": str(obcy / "rachunek.txt")})], [("tekst", "Rachunek na 120 zł.")]])
    a.foldery = a.stan.foldery = [obcy]
    a.stan.prywatne = False   # wskazany folder znaczy to od początku, a tu chodzi o plik otwarty w trakcie
    await az(lambda: mowi(8), 40)
    kolej = [(d["t"], d.get("prywatne")) for _, d in zdarzenia[8] if d["t"] in ("ruszyl", "prywatne", "wynik")]
    sprawdz(kolej, [("ruszyl", False), ("prywatne", True), ("wynik", True)], "mówi o tym od razu, gdy otwiera plik użytkownika", zdarzenia[8])
    await koniec(a)
    shutil.rmtree(obcy)


async def sekrety():
    """Folder wskazany w zadaniu terminal czyta sam, więc .env i kluczy w środku pilnuje piaskownica: do 27.12.2026 „grep -r” oddawał je agentowi."""
    moje = Path(os.path.realpath(tempfile.mkdtemp(prefix="sowa-test-moje [1] ")))
    tajne = (".env", ".ENV.local", "pod/.env", "serwer.pem", "SERWER2.PEM", "credentials.json", "id_rsa", "klucze.pem/x.txt")
    for p in (*tajne, "zwykly.txt", "pod/keys.md"):
        (moje / p).parent.mkdir(exist_ok=True)
        (moje / p).write_text(f"TRESC {p}\n")
    a, api = agent(9, [[("narz", "Bash", {"command": f"grep -rh TRESC '{moje}'; cat '{moje}/.env' '{moje}/serwer.pem'; cp '{moje}/id_rsa' klucz; ls", "description": "Szukam"})],
                       [("narz", "Bash", {"command": "echo wlasny > cacert.pem; cat cacert.pem", "description": "Certyfikat"})],
                       [("narz", "Grep", {"pattern": "TRESC", "path": str(moje), "output_mode": "content"})], [("tekst", "Koniec.")]])
    a.foldery = a.stan.foldery = [moje]
    await az(lambda: mowi(9), 60)
    w = api.wyniki_narzedzi()
    sprawdz([p for p in tajne if f"TRESC {p}" in str(w)], [], "terminal nie przeczyta kluczy ani haseł z folderu, który dostał", w)
    sprawdz([f"TRESC {p}" in str(w) for p in ("zwykly.txt", "pod/keys.md")], [True, True], "a zwykłe pliki obok nich tak", w)
    sprawdz(w[1:2] and w[1][1].strip(), "wlasny", "własnych plików w folderze zadania to nie dotyczy")
    await koniec(a)
    shutil.rmtree(moje)


async def main():
    co_mowi()
    await asyncio.gather(terminal(), czuwanie(), blad_silnika(), prywatne(), sekrety())
    await asyncio.gather(po_czasie(), dopisek_w_trakcie())
    await asyncio.gather(przybywa(), pytanie_nie_zabiera_czasu())
    await poczekaj()
try:
    asyncio.run(asyncio.wait_for(main(), 280))
finally:
    shutil.rmtree(ap.WYNIKI, ignore_errors=True)
print("BŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))
