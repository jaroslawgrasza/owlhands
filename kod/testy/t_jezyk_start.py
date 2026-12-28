"""Owlhands.app i ikona na pasku działają bez Pythona, a mają mówić tym samym językiem co Owlhands: ten sam wybór co w jezyk.py, tłumaczenie każdego napisu
w slowa.swift i opisy zgód w trzech językach. Buduje w katalogu tymczasowym i żadnej aplikacji nie otwiera: jezyk.swift i slowa.swift sprawdza małym programem.
Jak zachowują się same aplikacje, sprawdzają aplikacja/testy.py i pasek/t_ikona.py."""
from w_jezyku import J

import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

KOD = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOD))
BLEDY = []
APLIKACJA, PASEK = KOD / "aplikacja", KOD.parent / "pasek"
PROGRAMY = [p for p in (APLIKACJA, PASEK) if p.is_dir()]
if PASEK not in PROGRAMY:
    print(f"POMINIĘTE: ikona na pasku, bo nie ma {PASEK}")


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:1200]}"), flush=True)
    if not warunek:
        BLEDY.append(opis)


# Na każdą linię wejścia jedna linia wyjścia: „?” to wybrany język, „*” cały słownik, „opis KLUCZ” wpis z Info.plist w języku Maca, a reszta to [napis, pola] dla tr().
PROBNY = """
import Foundation
func json(_ x: Any) -> String { String(decoding: try! JSONSerialization.data(withJSONObject: x, options: .fragmentsAllowed), as: UTF8.self) }
while let l = readLine() {
    if l == "?" { print(json(Jezyk.teraz().rawValue)) }
    else if l == "*" { print(json(slowa.mapValues { ["en": $0.en, "es": $0.es] })) }
    else if l.hasPrefix("opis ") { print(json(Bundle.main.localizedInfoDictionary?[String(l.dropFirst(5))] as? String ?? "")) }
    else { let w = try! JSONSerialization.jsonObject(with: Data(l.utf8)) as! [Any]; print(json(tr(w[0] as! String, w[1] as! [String: String]))) }
    fflush(stdout)
}
"""
baza = Path(tempfile.mkdtemp(prefix="jezyk-start-")).resolve()


def srodowisko(katalog, maca="en-GB pl-PL", **inne):
    """Prawdziwego wyboru właściciela próba nie czyta. OWLHANDS_JEZYK jest tu zawsze zły: ikona dziedziczy go po Owlhands, która ją otworzyła, i ma go pominąć."""
    czyste = {k: v for k, v in os.environ.items() if k not in ("OWLHANDS_JEZYK", "OWLHANDS_JEZYKI_MACA")}
    return czyste | {"SOWA_PAMIEC_PLIK": f"{katalog}/pamiec.db", "OWLHANDS_JEZYK": "klingoński"} | ({"OWLHANDS_JEZYKI_MACA": maca} if maca else {}) | inne


def zapytaj(program, *linie, env, arg=()):
    w = subprocess.run([str(program), *arg], input="".join((x if isinstance(x, str) else json.dumps(x)) + "\n" for x in linie), capture_output=True, text=True, env=env, timeout=20)
    return [json.loads(x) for x in w.stdout.splitlines()] if w.returncode == 0 else [w.stderr[-600:]]


def katalog(*pliki):
    k = Path(tempfile.mkdtemp(dir=baza))
    for nazwa, tresc in pliki:
        (k / nazwa).mkdir() if tresc is None else (k / nazwa).write_bytes(tresc if isinstance(tresc, bytes) else tresc.encode())
    return k


def pola(tekst): return sorted(re.findall(r"\{(\w+)\}", tekst))
def bez_komentarzy(p): return re.sub(r"(?m)(^|\s)//.*$", "", p.read_text("utf-8"))


try:
    (baza / "main.swift").write_text(PROBNY)
    PROBNE, SLOWNIKI = {}, {}
    for p in PROGRAMY:
        PROBNE[p] = baza / f"probny-{p.name}"
        subprocess.run(["swiftc", str(baza / "main.swift"), str(APLIKACJA / "jezyk.swift"), str(p / "slowa.swift"), "-o", str(PROBNE[p])], check=True)
        SLOWNIKI[p] = zapytaj(PROBNE[p], "*", env=srodowisko(baza))[0]
        sprawdz(isinstance(SLOWNIKI[p], dict) and len(SLOWNIKI[p]) > 10, f"{p.name}: słownik się wczytuje i nic nie jest w nim dwa razy", SLOWNIKI[p])
    probny = PROBNE[APLIKACJA]

    # ---- ten sam wybór co w jezyk.py ----
    PYTHON = f"import sys; sys.argv = ['sowa2.py']; sys.path.insert(0, {str(KOD)!r}); import jezyk; print(jezyk.J)"
    for opis, pliki, maca, ma_byc in (
            ("nowa instalacja: pierwszy język Maca", (), "en-GB pl-PL", "en"),
            ("hiszpański z Meksyku", (), "es-MX en-US", "es"),
            ("pierwszego nie znamy, następny z listy", (), "de-DE zh-Hans-CN es-ES", "es"),
            ("nie znamy żadnego", (), "de-DE fr-FR", "en"),
            ("sam kod, wielkie litery", (), "PL", "pl"),
            ("prawdziwa lista z tego Maca", (), "", None),
            ("pamięć jest, wyboru nie ma", [("pamiec.db", "")], "en-GB", "pl"),
            ("wybór z notcha", [("pamiec.db", ""), ("jezyk", "es\n")], "en-GB", "es"),
            ("wybór bez pamięci", [("jezyk", "pl\n")], "en-GB", "pl"),
            ("spacje dookoła", [("jezyk", " en \r\n")], "pl-PL", "en"),
            ("nieznany język, pamięć jest", [("pamiec.db", ""), ("jezyk", "klingoński")], "es-ES", "pl"),
            ("nieznany język bez pamięci", [("jezyk", "klingoński")], "es-ES", "es"),
            ("pusty plik", [("jezyk", "")], "es-ES", "es"),
            ("wielkie litery w pliku", [("jezyk", "EN")], "es-ES", "es"),
            ("dwa języki w pliku", [("jezyk", "en\nes\n")], "pl-PL", "pl"),
            ("to nie tekst", [("jezyk", b"\xff\xfe\x00en")], "es-ES", "es"),
            ("katalog zamiast pliku", [("jezyk", None)], "es-ES", "es")):
        k = katalog(*pliki)
        swift = [zapytaj(x, "?", env=srodowisko(k, maca))[0] for x in PROBNE.values()]
        nic_nie_pisze = sorted(x.name for x in k.iterdir()) == sorted(n for n, _ in pliki)
        python = subprocess.run([sys.executable, "-c", PYTHON], capture_output=True, text=True, env=srodowisko(k, maca)).stdout.split()[-1:]
        powloka = subprocess.run(["/bin/zsh", "-f", "-c", 'source "$1"; print $jezyk; mow pl en es', "zsh", str(KOD / "jezyk.sh")], capture_output=True, text=True, env=srodowisko(k, maca)).stdout.split()
        sprawdz([swift[0]] == python and len(set(swift)) == 1 and ma_byc in (None, swift[0]) and nic_nie_pisze and powloka == python * 2, f"{opis}: jak w jezyk.py, także w instalatorze, i niczego nie zapisuje", (swift, python, powloka, ma_byc, nic_nie_pisze))

    # ---- zmiana w trakcie działania, zapisana tak, jak zapisuje ją Owlhands ----
    k = katalog()
    os.environ["SOWA_PAMIEC_PLIK"] = f"{k}/pamiec.db"
    import jezyk
    for p, x in PROBNE.items():
        (k / "jezyk").unlink(missing_ok=True)
        dziala = subprocess.Popen([str(x)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=srodowisko(k, "de-DE"))

        def powiedz(co, do=dziala):
            do.stdin.write(co + "\n")
            do.stdin.flush()
            return json.loads(do.stdout.readline())

        widziane, napis = [powiedz("?")], next(iter(SLOWNIKI[p]))
        for j in ("es", "pl", J):
            jezyk.zapisz(j)
            widziane += [powiedz("?"), powiedz(json.dumps([napis, {}])) == ({"pl": napis} | SLOWNIKI[p][napis])[j]]
        (k / "jezyk").write_text("zepsuty")
        widziane.append(powiedz("?"))
        dziala.stdin.close(), dziala.wait(5)
        sprawdz(widziane == ["en", "es", True, "pl", True, J, True, "en"], f"{p.name}: działający program zauważa każdą zmianę", widziane)

    # ---- słowniki ----
    INNE = {pl: w for x in sorted((KOD / "jezyki").glob("*.json")) for pl, w in json.loads(x.read_text("utf-8")).items()}
    for p, slownik in SLOWNIKI.items():
        kod = "\n".join(bez_komentarzy(x) for x in sorted(p.glob("*.swift")) if x.name not in ("slowa.swift", "jezyk.swift", "proby.swift", "ikona.swift"))
        tabela = re.search(r"var nazwa: String \{.*?\n    \}", kod, re.S)   # nazwy zgód: do dziennika po polsku, a człowiekowi przez tr(czekaNa.nazwa)
        z_tabeli = set(re.findall(r'"([^"]+)"', tabela[0])) if tabela else set()
        uzyte = {json.loads(f'"{x}"') for x in re.findall(r'\btr\("((?:[^"\\]|\\.)*)"', kod)} | z_tabeli
        sprawdz(uzyte == set(slownik), f"{p.name}: w słowniku jest dokładnie to, czego używa kod", (uzyte - set(slownik), set(slownik) - uzyte))
        inne = [x for x in re.findall(r"\btr\(([^\"][^)]*)\)", kod) if x != "czekaNa.nazwa"]
        sprawdz(not inne, f"{p.name}: tr() dostaje stały napis", inne)
        reszta = re.sub(r'\b(?:tr|zapisz|print)\("(?:[^"\\]|\\.)*"', "", kod)
        obce = [x for x in re.findall(r'"((?:[^"\\]|\\.)*)"', reszta) if re.search("[ąćęłńóśźżĄĆĘŁŃÓŚŹŻ„]|\\w \\w", x) and x not in z_tabeli and not x.startswith("/")]
        sprawdz(set(obce) <= {"-lic", "exec .venv/bin/python -u sowa2.py", "python[0-9.]* -u sowa2\\\\.py$", "Ikona Owlhands",
                                   'add-generic-password -U -a owlhands -s owlhands-soniox -l \\"Owlhands: Soniox\\" -w \\(klucz)\\n'}, f"{p.name}: poza tr() i dziennikiem nie ma polskich napisów", obce)
        gole = [x for x in re.findall(r"\bzapytaj\((?!_)(.*)\)", kod) if re.search(r'(?:^|, )"(?!OK")', x)]
        sprawdz(not gole, f"{p.name}: każde słowo okienka idzie przez tr()", gole)

        zle = [(pl, w) for pl, w in slownik.items() for x in w.values() if not x.strip() or x == pl or pola(x) != pola(pl) or re.search("[ąćęłńśźżĄĆĘŁŃŚŹŻ„”\N{EN DASH}\N{EM DASH}']", x.replace("”", "") if x == w["en"] else x)]
        sprawdz(not zle, f"{p.name}: oba tłumaczenia, te same pola, bez polskich liter, długich myślników i prostych apostrofów", zle)
        zle = [w["es"] for w in slownik.values() if w["es"].count("?") != w["es"].count("¿") or w["es"].count("!") != w["es"].count("¡")]
        sprawdz(not zle, f"{p.name}: hiszpańskie pytanie zaczyna się od ¿", zle)
        zle = [(pl, w, d[pl]) for d in (INNE, *SLOWNIKI.values()) for pl, w in slownik.items() if pl in d and d[pl] != w]
        sprawdz(not zle, f"{p.name}: te same słowa co w jezyki/*.json i w drugim programie", zle)
        for j in ("pl", J):
            k = katalog(("jezyk", j))
            w = zapytaj(PROBNE[p], *([pl, {}] for pl in slownik), ["Nie ma tego w słowniku {x}", {}], env=srodowisko(k))
            sprawdz(w == [({"pl": pl} | t)[j] for pl, t in slownik.items()] + ["Nie ma tego w słowniku {x}"], f"{p.name}: po {j} mówi swoim słownikiem, a czego w nim nie ma, zostaje po polsku", w)
    w = zapytaj(probny, ["Nie ma jej kodu w folderze {folder}.", {"folder": "/Moje {zgoda} rzeczy"}], env=srodowisko(katalog(("jezyk", J))))
    sprawdz(w == [SLOWNIKI[APLIKACJA]["Nie ma jej kodu w folderze {folder}."][J].replace("{folder}", "/Moje {zgoda} rzeczy")], "pole wchodzi dosłownie, także z klamrami", w)

    # ---- zbudowane aplikacje: opisy zgód czyta system, w języku Maca ----
    for p, nazwa in ((APLIKACJA, "Owlhands"), (PASEK, "Ikona Owlhands")):
        if p not in PROGRAMY:
            continue
        subprocess.run([str(p / "zbuduj.sh"), str(baza / "zbudowane")], check=True, env={**os.environ, "SOWA_FOLDER": str(baza), "SOWA_ID": "local.sowa.proba.slowa", "PASEK_ID": "local.sowa.pasek.proba.slowa"}, capture_output=True)
        app = baza / "zbudowane" / f"{nazwa}.app"
        sprawdz(subprocess.run(["codesign", "--verify", "--strict", str(app)], capture_output=True).returncode == 0, f"{nazwa}.app: podpis obejmuje tłumaczenia")
        info = plistlib.loads((app / "Contents/Info.plist").read_bytes())
        opisy = {j: json.loads(subprocess.run(["plutil", "-convert", "json", "-o", "-", str(app / f"Contents/Resources/{j}.lproj/InfoPlist.strings")], capture_output=True, text=True).stdout) for j in ("pl", "en", "es")}
        po_polsku = {k: v for k, v in info.items() if k.endswith("UsageDescription")} or {"CFBundleName": nazwa, "CFBundleDisplayName": nazwa}
        sprawdz(opisy["pl"] == po_polsku and set(info["CFBundleLocalizations"]) == set(opisy), f"{nazwa}.app: po polsku to samo co w Info.plist", (opisy["pl"], po_polsku))
        zle = [(k, opisy[j].get(k)) for j in ("en", "es") for k in po_polsku if not opisy[j].get(k) or opisy[j][k] == po_polsku[k] or re.search("[ąćęłńśźż']", opisy[j][k])]
        sprawdz(not zle and set(opisy["en"]) == set(opisy["es"]) == set(po_polsku), f"{nazwa}.app: każdy opis po angielsku i hiszpańsku", zle)
        shutil.copy(probny, app / "Contents/MacOS" / nazwa)   # w miejsce programu, którego próba nie uruchamia
        klucz = next(iter(po_polsku))
        for lista, j in (("(pl-PL)", "pl"), ("(en-GB, pl-PL)", "en"), ("(es-MX)", "es"), ("(de-DE, es-ES)", "es"), ("(de-DE)", "en")):
            w = zapytaj(app / "Contents/MacOS" / nazwa, f"opis {klucz}", env=srodowisko(baza), arg=("-AppleLanguages", lista))
            sprawdz(w == [opisy[j][klucz]], f"{nazwa}.app na Macu {lista}: {j}", w)
finally:
    shutil.rmtree(baza, ignore_errors=True)

print("\nBŁĘDY:", "; ".join(BLEDY) if BLEDY else "brak")
sys.exit(bool(BLEDY))
