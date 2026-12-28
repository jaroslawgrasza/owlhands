// Tablica: widget, który Sowa pisze zwykłymi linijkami, tak szybko, jak mówi. Wiersz widać, gdy tylko jest gotowy, a światło siedzi pod ostatnim,
// dopóki pisze dalej. Zmienne i wzory liczą się tutaj, więc suwak zmienia wynik w tej samej klatce, bez pytania modelu o cokolwiek.
//
// Zmiana w miejscu: Sowa pisze tablicę od nowa, a stare wiersze ustępują nowym jeden po drugim. To, co nastawił człowiek, zostaje.

import AppKit
import JavaScriptCore

// Wzory liczy ten sam silnik co mini aplikacje, tylko bez niczego poza liczeniem.
final class Zmienne {
    private let js: JSContext, most: JSValue
    private var wyjatek: String?, pociete: [String: [Kawalek]] = [:]
    private(set) var bledy: [(blad: String, wzor: String)] = []
    private enum Kawalek { case zwykly(String), wzor(String, Int?) }

    private static let silnik = """
    (function (g) {
      const v = Object.create(null), f = new Map();
      for (const n of Object.getOwnPropertyNames(Math)) g[n] = Math[n];
      g.round = (x, m) => { const k = 10 ** (m || 0); return Math.round(x * k) / k; };
      g.suma = (...a) => a.flat(9).reduce((s, x) => s + (Number(x) || 0), 0);
      g.srednia = (...a) => { const t = a.flat(9); return t.length ? g.suma(t) / t.length : 0; };
      g.tak = true; g.nie = false;
      const daj = (t, zwraca) => {
        const k = (zwraca ? '=' : ';') + t;
        if (!f.has(k)) f.set(k, new Function('v', 'with (v) { ' + (zwraca ? 'return (' + t + ')' : t) + ' }'));
        return f.get(k)(v);
      };
      return { ustaw: (n, x) => { v[n] = x; }, licz: t => daj(t, true), zrob: t => { daj(t, false); }, stan: () => JSON.stringify(v) };
    })(this)
    """

    init?() {
        guard let js = JSContext(virtualMachine: JSVirtualMachine()), let m = js.evaluateScript(Self.silnik), m.isObject else { return nil }
        self.js = js; most = m
        Program.limit(js, 0.12)
        js.exceptionHandler = { [weak self] _, e in self?.wyjatek = e?.toString() ?? "Błąd" }
    }

    func ustaw(_ n: String, _ x: Any) { most.invokeMethod("ustaw", withArguments: [n, x]) }
    func wez(_ n: String) -> JSValue? { licz(n, cicho: true) }
    var stan: [String: Any] {
        guard let t = most.invokeMethod("stan", withArguments: [])?.toString(), let d = t.data(using: .utf8) else { return [:] }
        return (try? JSONSerialization.jsonObject(with: d)) as? [String: Any] ?? [:]
    }
    func zacznij() { bledy = [] }
    func licz(_ w: String, cicho: Bool = false) -> JSValue? {
        wyjatek = nil
        let q = most.invokeMethod("licz", withArguments: [w])
        if let b = wyjatek { if !cicho { zglos(b, w) }; return nil }
        return q
    }
    func zrob(_ a: String) { wyjatek = nil; most.invokeMethod("zrob", withArguments: [a]); if let b = wyjatek { zglos(b, a) } }
    private func zglos(_ b: String, _ w: String) { if !bledy.contains(where: { $0.wzor == w }) { bledy.append((b, w)) } }

    static func maWzor(_ t: String) -> Bool { t.contains("{") && t.contains("}") }

    // „Razem {kwota * 1.1} zł” staje się „Razem 162,80 zł”. {wzór:1} mówi, ile miejsc po przecinku.
    // Zwraca nil, gdy któregoś wzoru nie da się policzyć: często dlatego, że Sowa dopiero dopisze wiersz z jego zmienną.
    // Z podanym `brak` wstawia go w to jedno miejsce: „Razem … zł”.
    func napis(_ t: String, brak: String? = nil) -> String? {
        guard Self.maWzor(t) else { return t }
        var wynik = "", caly = true
        let k = potnij(t)
        for (i, q) in k.enumerated() {
            switch q {
            case .zwykly(let z): wynik += z
            case .wzor(let w, let miejsc):
                guard let q = licz(w) else { caly = false; wynik += brak ?? ""; continue }
                if q.isBoolean { wynik += q.toBool() ? tr("tak") : tr("nie") }
                else if q.isNumber {
                    let x = q.toDouble()
                    guard x.isFinite else { zglos("Wynik nie jest liczbą", w); caly = false; wynik += brak ?? ""; continue }
                    // Pieniądze mają grosze: 40,70 zł, a nie 40,7 zł. Pełna kwota zostaje pełna.
                    var kwota = false
                    if i + 1 < k.count, case .zwykly(let dalej) = k[i + 1] { kwota = dalej.range(of: #"^\s?(zł|PLN|€|EUR|\$|USD|£|GBP|CHF"# + wg(pl: "", en: "|dollars|euros", es: "|d[oó]lares|euros|pesos") + ")", options: .regularExpression) != nil }
                    if i > 0, case .zwykly(let przed) = k[i - 1], przed.range(of: wg(pl: "(?!)", en: #"[$€£]\s?-?$"#, es: #"[$€£]\s?-?$"#), options: .regularExpression) != nil { kwota = true } // „$40.70”
                    wynik += poLudzku(x, miejsc ?? (kwota && abs(x * 100 - (x * 100).rounded()) < 1e7 && abs(x - x.rounded()) > 0.004 ? 2 : nil))
                } else if q.isUndefined || q.isNull { zglos("Wzór nic nie zwraca", w); caly = false; wynik += brak ?? "" } else { wynik += q.toString() ?? "" }
            }
        }
        return caly || brak != nil ? wynik : nil
    }
    func liczba(_ t: String) -> Double? {
        guard Self.maWzor(t) else { return zNapisu(t) }
        for k in potnij(t) { if case .wzor(let w, _) = k { guard let x = licz(w)?.toDouble() else { return nil }; return x.isFinite ? x : nil } }
        return nil
    }

    private func potnij(_ t: String) -> [Kawalek] {
        if let q = pociete[t] { return q }
        var wynik: [Kawalek] = [], zwykle = "", i = t.startIndex
        while i < t.endIndex {
            guard t[i] == "{" else { zwykle.append(t[i]); i = t.index(after: i); continue }
            var glab = 0, j = i, koniec: String.Index?, cudzyslow: Character?
            while j < t.endIndex {
                let z = t[j]
                if let c = cudzyslow { if z == c { cudzyslow = nil } } else if z == "'" || z == "\"" { cudzyslow = z } else if z == "{" { glab += 1 } else if z == "}" { glab -= 1; if glab == 0 { koniec = j; break } }
                j = t.index(after: j)
            }
            guard let k = koniec else { zwykle.append(contentsOf: t[i...]); break }
            var w = String(t[t.index(after: i)..<k]).trimmingCharacters(in: .whitespaces), miejsc: Int?
            // Dwukropek z cyfrą na końcu to liczba miejsc, chyba że domyka „a ? b : c”.
            if let r = w.range(of: #":\s*[0-6]$"#, options: .regularExpression), w.filter({ $0 == ":" }).count > w.filter({ $0 == "?" }).count { miejsc = Int(String(w.last!)); w = String(w[..<r.lowerBound]).trimmingCharacters(in: .whitespaces) }
            if w.isEmpty { zwykle.append(contentsOf: t[i...k]) } else { if !zwykle.isEmpty { wynik.append(.zwykly(zwykle)); zwykle = "" }; wynik.append(.wzor(w, miejsc)) }
            i = t.index(after: k)
        }
        if !zwykle.isEmpty { wynik.append(.zwykly(zwykle)) }
        if pociete.count > 300 { pociete.removeAll() }
        pociete[t] = wynik
        return wynik
    }
}

final class Tablica: Widget {
    typealias K = [String: Any]
    let klocki = Klocki()
    private let dawna: String
    private var tytul: Podmiana, wiersze: [[K]], stare: [[K]] = [], widoczne: [[K]] = []
    private(set) var pisany: Bool
    private var zm: Zmienne?, dane: [String: String] = [:], zaznaczone: [String: Bool] = [:], obrazy: [String: Zdjecie] = [:], zgloszone: Set<String> = []

    var pusta: Bool { klocki.kafle.isEmpty } // same zmienne to jeszcze nic do pokazania
    override var H: F { klocki.dol + (pisany ? 29 : klocki.zapas) } // pod ostatnim wierszem jest miejsce na światło, które pisze następny
    override var pisze: CGPoint? { pisany ? CGPoint(x: L + 5, y: klocki.dol + 15) : nil }
    override var widacDo: F { klocki.widacDo }
    override var opis: String { [tytul.t, klocki.opis].filter { !$0.isEmpty }.joined(separator: ". ") }
    override var zywy: Bool { !klocki.stoi || !tytul.stoi }
    override var guziki: [(nr: Int, napis: String, pole: CGRect)] { klocki.pola.map { ($0.nr, $0.napis, $0.pole) } }

    init(_ w: K, _ s: Dziupla) {
        tytul = Podmiana(sierotki(w["tytul"] as? String ?? "")); pisany = w["pisze"] as? Bool ?? false
        let rodzaj = w["rodzaj"] as? String ?? "tablica"; dawna = rodzaj
        wiersze = Self.zDawnych(rodzaj, w) ?? w["wiersze"] as? [[K]] ?? []
        super.init(w["nr"] as? Int ?? 0)
        klocki.po = { [weak self] q, d, s in self?.dotyk(q, d, s) }
        gotowa = !pisany; uloz(); if !pisany { zglosBledy(s) }
    }
    // Lista, wykres i karta z narzędzia to gotowe tablice, tylko inaczej zapisane.
    private static func zDawnych(_ r: String, _ w: K) -> [[K]]? {
        switch r {
        case "lista": return (w["pozycje"] as? [K] ?? []).prefix(14).compactMap { q in (q["t"] as? String).map { [["pozycja": $0, "z": q["z"] as? Bool ?? false]] } }
        case "wykres":
            var k: K = ["wykres": Array((w["punkty"] as? [K] ?? []).prefix(60)), "jednostka": w["jednostka"] as? String ?? ""]; k["wybrany"] = w["wybrany"]
            return [[k]]
        case "karta":
            let p = w["przyciski"] as? [K] ?? []
            return (w["wiersze"] as? [K] ?? []).map { [$0] } + (p.isEmpty ? [] : [[["przyciski": p]]])
        default: return nil
        }
    }

    func dostan(_ w: K, _ s: Dziupla) {
        if let t = w["tytul"] as? String { tytul.na(sierotki(t)) }
        if let n = w["wiersze"] as? [[K]] { stare = widoczne; wiersze = []; for r in n { rozpoznaj(r); wiersze.append(r) }; partie = []; pisany = w["pisze"] as? Bool ?? false; gotowa = !pisany; zgloszone = [] }
        if let n = w["dodaj"] as? [[K]] { if gotowa { partie.append(wiersze.count); gotowa = false }; for r in n { rozpoznaj(r); wiersze.append(r) } }
        if let j = w["wiersz"] as? K, let i = j["i"] as? Int, wiersze.indices.contains(i), let n = j["klocki"] as? [K] {
            for (a, b) in zip(wiersze[i], n) { if let x = Self.wlasny(a), let y = Self.wlasny(b), x != y, x.prefix(4) == y.prefix(4), !wiersze.joined().contains(where: { klucz($0) == klucz(b) }) { tozsamosc[y] = klucz(a) } }
            wiersze[i] = n
        }
        if let u = w["ustaw"] as? K { for (n, x) in u { silnik()?.ustaw(n, x) } }
        if w["gotowe"] as? Bool == true { pisany = false; gotowa = true }
        if !pisany { stare = [] }
        uloz(); if !pisany { zglosBledy(s) }
        s.obudz()
    }

    // ---- zmienne ----

    private func silnik() -> Zmienne? { if zm == nil { zm = Zmienne() }; return zm }
    // Sowa podaje wartość początkową. Napisana drugi raz tak samo nie cofa tego, co nastawił człowiek, a inna go przestawia.
    private func poznaj(_ q: K) {
        func dana(_ n: String, _ x: Any) { let t = "\(x)"; if dane[n] != t { dane[n] = t; silnik()?.ustaw(n, x) } }
        if let n = q["zmienna"] as? String { if let x = q["wartosc"] { dana(n, x) } else if let wz = q["wzor"] as? String, let z = silnik(), let x = z.licz(wz) { z.ustaw(n, x) } }
        else if let n = q["suwak"] as? String ?? q["licznik"] as? String { dana(n, liczba(q["wartosc"]) ?? liczba(q["od"]) ?? 0) }
        else if let n = q["przelacznik"] as? String { dana(n, q["wartosc"] as? Bool ?? false) }
        else if let n = q["wybor"] as? String, let o = q["opcje"] as? [Any], let x = q["wartosc"] ?? o.first { dana(n, x) }
        else if let t = q["pozycja"] as? String { let z = q["z"] as? Bool ?? false; if dane["- " + t] != "\(z)" { dane["- " + t] = "\(z)"; zaznaczone[t] = z } }
    }
    private func liczba(_ x: Any?) -> Double? {
        switch x {
        case let t as String: return Zmienne.maWzor(t) ? silnik()?.liczba(t) : zNapisu(t)
        case let d as Double: return d
        case let i as Int: return Double(i)
        case let n as NSNumber: return n.doubleValue
        default: return nil
        }
    }
    private func napis(_ x: Any?) -> String {
        switch x {
        case let t as String: return sierotki(Zmienne.maWzor(t) ? silnik()?.napis(t, brak: pisany ? nil : "…") ?? "" : t)
        case nil: return ""
        default: return liczba(x).map { poLudzku($0) } ?? ""
        }
    }

    // ---- układ ----

    private func uloz() {
        widoczne = pisany && !stare.isEmpty ? zeStarymi(poKolei()) : poKolei()
        zm?.zacznij()
        let pozycje = widoczne.joined().compactMap { $0["pozycja"] as? String }
        for q in widoczne.joined() where q["pozycja"] != nil { poznaj(q) }
        if !pozycje.isEmpty, zm != nil || widoczne.joined().contains(where: { $0.values.contains { ($0 as? String).map(Zmienne.maWzor) ?? false } }) {
            silnik()?.ustaw("zrobione", pozycje.filter { zaznaczone[$0] == true }.count); silnik()?.ustaw("wszystkie", pozycje.count)
        }
        for q in widoczne.joined() where q["pozycja"] == nil { poznaj(q) }
        klocki.uloz(widoczne.enumerated().map { n, w in w.prefix(4).enumerated().compactMap { m, q in klocek(q).map { Klocki.Zadanie(k: $0, e: n * 8 + m, klucz: klucz(q), czeka: pisany) } } }, L, R, gora: tytul.t.isEmpty ? 37 : 70)
    }
    // To, co dopisano później, staje przy swoich, a nie pod uwagą na samym dole: „dopisz jajka” to dalszy ciąg listy. Nowy nagłówek zaczyna nową grupę i zbiera to, co po nim.
    private func poKolei() -> [[K]] {
        guard let poczatek = partie.first else { return wiersze }
        func grupa(_ w: [K]) -> String? {
            guard let q = w.first else { return nil }
            return ["suwak", "licznik", "przelacznik", "wybor"].contains { q[$0] != nil } ? "nastawy" : ["pozycja", "punkt", "nazwa"].first { q[$0] != nil }
        }
        var w = Array(wiersze[..<poczatek])
        for (od, do_) in zip(partie, partie.dropFirst() + [wiersze.count]) {
            var osobno = false
            for r in wiersze[od..<do_] {
                if !osobno, let g = grupa(r), let i = w.lastIndex(where: { grupa($0) == g }) { w.insert(r, at: i + 1); continue }
                w.append(r); osobno = osobno || !r.allSatisfy { $0["zmienna"] != nil }
            }
        }
        return w
    }
    private var partie: [Int] = [], gotowa = false // od którego wiersza zaczęło się każde późniejsze dopisywanie
    // Po czym poznać tę samą rzecz w nowym układzie: suwak po zmiennej, wiersz po nazwie, a zdanie po tym, które z kolei. Wtedy się przesuwa, zamiast zniknąć i wrócić.
    private func klucz(_ q: K) -> String? {
        for r in ["suwak", "licznik", "przelacznik", "wybor"] { if let n = q[r] as? String { return r + " " + n } }
        return Self.wlasny(q).map { tozsamosc[$0] ?? $0 }
    }
    private static func wlasny(_ q: K) -> String? { for (r, n) in [("pozycja", "pozycja"), ("punkt", "punkt"), ("nazwa", "para")] { if q["suwak"] == nil, let t = q[r] as? String { return n + " " + t } }; return nil }
    private var tozsamosc: [String: String] = [:]

    // Poprawiony wiersz to dalej ten sam wiersz: „19:00 Basen” zmienia się w „20:00 Basen” w miejscu, zamiast zgasnąć i wejść od nowa.
    private func rozpoznaj(_ r: [K]) {
        guard !stare.isEmpty else { return }
        let dawne = stare.joined().compactMap { q in Self.wlasny(q).map { (klucz(q)!, Self.slowa($0)) } }, zajete = Set((wiersze.joined() + r).compactMap(klucz))
        for q in r {
            guard let w = Self.wlasny(q), tozsamosc[w] == nil, !dawne.contains(where: { $0.0 == w }) else { continue }
            let rodzaj = w.prefix { $0 != " " } + " ", s = Self.slowa(w)
            let naj = dawne.filter { $0.0.hasPrefix(rodzaj) && !zajete.contains($0.0) }.map { ($0.0, Self.podobne($0.1, s)) }.max { $0.1 < $1.1 }
            if let naj, naj.1 >= 0.5 { tozsamosc[w] = naj.0 }
        }
    }
    // Liczby i drobiazgi nie świadczą o podobieństwie: „Ser, 200 g” i „Szynka, 200 g” to dwie różne rzeczy.
    private static func slowa(_ t: String) -> Set<String> {
        let s = t.drop { $0 != " " }.lowercased().split { !$0.isLetter && !$0.isNumber }.map(String.init), dlugie = s.filter { $0.filter(\.isLetter).count > 2 }
        return Set(dlugie.isEmpty ? s : dlugie)
    }
    private static func podobne(_ a: Set<String>, _ b: Set<String>) -> Double { a.isEmpty || b.isEmpty ? 0 : Double(a.intersection(b).count) / Double(max(a.count, b.count)) }

    private static let rodzaje = ["tekst", "drobny", "uwaga", "kreska", "liczba", "przyciski", "wykres", "slupki", "pierscien", "obraz"]
    // Stary wiersz stoi na swoim miejscu, dopóki Sowa nie napisze jego następcy albo nie skończy: nic nie znika tylko po to, żeby za chwilę wrócić, i nic się nie mija.
    private func zeStarymi(_ nowe: [[K]]) -> [[K]] {
        func slady(_ w: [[K]]) -> [[String]] {
            var bylo: [String: Int] = [:]
            return w.map { $0.compactMap { q in
                guard let r = klucz(q) ?? Self.rodzaje.first(where: { q[$0] != nil }) else { return nil }
                defer { bylo[r, default: 0] += 1 }
                return r + "#\(bylo[r, default: 0])"
            } }
        }
        func slowa(_ w: [K]) -> Set<String> { w.reduce(into: []) { s, q in if let t = Self.wlasny(q) { s.formUnion(Self.slowa(t)) } } }
        let sn = slady(nowe), ss = slady(stare), wn = nowe.map(slowa)
        var czyj: [String: Int] = [:]
        for (i, s) in ss.enumerated() { for t in s { czyj[t] = i } }
        let para = sn.indices.map { n in sn[n].compactMap { czyj[$0] }.first ?? stare.indices.first { i in Self.podobne(slowa(stare[i]), wn[n]) >= 0.6 } }
        // Wiersz, który Sowa przestawia, czeka w starym miejscu, aż ona skończy: lista zmienia kolejność raz, a nie rozsypuje się po jednym.
        var maja = Set(ss.indices.filter { ss[$0].isEmpty }), j = 0, w: [[K]] = []
        let poKolei = para.map { o -> Bool in guard let o else { return true }; if o + 1 < j { return false }; j = max(j, o + 1); maja.insert(o); return true }
        j = 0
        for (n, r) in nowe.enumerated() where poKolei[n] {
            if let o = para[n], o >= j { w += (j..<o).filter { !maja.contains($0) }.map { stare[$0] }; j = o + 1 }
            w.append(r)
        }
        return w + (j..<max(j, stare.count)).filter { !maja.contains($0) }.map { stare[$0] }
    }

    private func klocek(_ q: K) -> Klocek? {
        func slupy(_ x: Any?) -> [Klocek.Slup] { (x as? [K] ?? []).prefix(60).compactMap { p in liczba(p["y"]).map { Klocek.Slup(x: napis(p["x"]), y: F($0)) } } }
        func skala(_ n: String) -> Klocek.Skala {
            let od = liczba(q["od"]) ?? 0, do_ = max(od + 0.000001, liczba(q["do"]) ?? 100)
            return Klocek.Skala(nazwa: napis(q["nazwa"]), v: min(do_, max(od, zm?.wez(n)?.toDouble() ?? od)), od: od, do_: do_, krok: liczba(q["krok"]) ?? 0, jednostka: q["jednostka"] as? String ?? "")
        }
        if let t = q["tekst"] { return .tekst(napis(t)) }
        if let t = q["drobny"] { return .drobny(napis(t)) }
        if let t = q["uwaga"] { return .uwaga(napis(t)) }
        if let t = q["punkt"] { return .punkt(napis(t)) }
        if q["kreska"] != nil { return .kreska }
        if let l = q["liczba"] { return .liczba(napis(l), napis(q["opis"])) }
        if let t = q["pozycja"] as? String { return .pozycja(napis(t), zaznaczone[t] ?? false, true) }
        if let p = q["przyciski"] as? [K] { return p.isEmpty ? nil : .przyciski(p.prefix(8).map { napis($0["napis"]) }, nil, nil) }
        if let n = q["suwak"] as? String { return .suwak(skala(n)) }
        if let n = q["licznik"] as? String { return .licznik(skala(n)) }
        if let n = q["przelacznik"] as? String { return .przelacznik(napis(q["nazwa"]), zm?.wez(n)?.toBool() ?? false) }
        if let n = q["wybor"] as? String, let o = q["opcje"] as? [Any], !o.isEmpty { let teraz = zm?.wez(n)?.toString() ?? ""; return .wybor(napis(q["nazwa"]), o.prefix(6).map { napis($0) }, o.firstIndex { "\($0)" == teraz } ?? 0) }
        if q["wykres"] != nil { let d = slupy(q["wykres"]); return d.count > 1 ? .wykres(d, q["jednostka"] as? String ?? "", q["wybrany"] as? Int) : nil }
        if q["slupki"] != nil { let d = slupy(q["slupki"]); return d.isEmpty ? nil : .slupki(d, q["jednostka"] as? String ?? "") }
        if let v = q["pierscien"] { return .pierscien(F(liczba(v) ?? 0), napis(q["opis"])) }
        if let t = q["obraz"] as? String {
            if t.isEmpty { return .obraz(nil, napis(q["opis"])) } // jeszcze się pobiera: miejsce już na niego czeka
            if obrazy[t] == nil { obrazy[t] = Zdjecie(t, "") }
            return obrazy[t].map { .obraz($0, napis(q["opis"])) }
        }
        if let n = q["nazwa"] { return .para(napis(n), napis(q["wartosc"]), liczba(q["udzial"]).map { ogr(F($0)) }) }
        return nil
    }

    private func zglosBledy(_ s: Dziupla) {
        for q in zm?.bledy ?? [] where zgloszone.insert(q.wzor).inserted && zgloszone.count < 9 { s.wyslij(["t": "tablica_blad", "nr": nr, "blad": q.blad, "wzor": q.wzor]) }
        if klocki.nieZmiescilo > 0, zgloszone.insert("wysokosc").inserted { s.wyslij(["t": "tablica_blad", "nr": nr, "blad": "Nie zmieściły się wiersze z końca: \(klocki.nieZmiescilo).", "wzor": ""]) }
    }

    // ---- palec ----

    private func dotyk(_ q: Kafel, _ d: Klocki.Dotyk, _ s: Dziupla) {
        guard widoczne.indices.contains(q.e / 8), widoczne[q.e / 8].indices.contains(q.e % 8) else { return }
        let k = widoczne[q.e / 8][q.e % 8]
        if let n = k["suwak"] as? String ?? k["licznik"] as? String {
            switch d {
            case .ciagnie(let v): silnik()?.ustaw(n, v); uloz()
            case .puscil(let v): silnik()?.ustaw(n, v); uloz(); powiedz(s)
            default: break
            }
            return
        }
        guard case .klik(let i) = d else { return }
        if let n = k["przelacznik"] as? String { silnik()?.ustaw(n, !(zm?.wez(n)?.toBool() ?? false)); uloz(); powiedz(s) }
        else if let n = k["wybor"] as? String, let o = k["opcje"] as? [Any], o.indices.contains(i) { silnik()?.ustaw(n, o[i]); uloz(); powiedz(s) }
        else if let t = k["pozycja"] as? String {
            zaznaczone[t] = !(zaznaczone[t] ?? false); uloz()
            if dawna == "lista" { s.wyslij(["t": "widget", "nr": nr, "i": q.e / 8, "z": zaznaczone[t]!, "napis": t]) } else { powiedz(s) }
        } else if let p = k["przyciski"] as? [K], p.indices.contains(i) {
            if let a = p[i]["akcja"] as? String { silnik()?.zrob(a); uloz(); powiedz(s); zglosBledy(s); return }
            guard s.klikaCzlowiek else { return } // sama z siebie nie wydaje sobie poleceń
            let n = napis(p[i]["napis"]); var w: K = ["t": "widget", "nr": nr, "i": i, "napis": n]
            if dawna == "tablica" { w["polecenie"] = p[i]["polecenie"].map { napis($0) } ?? n }
            s.wyslij(w)
        }
    }
    private func powiedz(_ s: Dziupla) {
        let poz = widoczne.joined().compactMap { $0["pozycja"] as? String }
        var stan = zm?.stan ?? [:]; stan["zrobione"] = nil; stan["wszystkie"] = nil
        s.wyslij(["t": "tablica_stan", "nr": nr, "stan": stan, "odhaczone": poz.filter { zaznaczone[$0] == true }, "zostaje": poz.filter { zaznaczone[$0] != true }])
    }

    override func klik(_ i: Int, _ d: Dziupla) { klocki.klik(i, d) }
    override func nacisk(_ i: Int, _ x: F, _ y: F, _ s: Dziupla) { klocki.nacisk(i, x, y, s) }
    override func ciag(_ i: Int, _ x: F, _ y: F, _ s: Dziupla) { klocki.ciag(i, x, y, s) }
    override func pusc(_ i: Int, _ s: Dziupla) { klocki.pusc(i, s.mysz.x, s.mysz.y - s.dy, s) }
    override func tik(_ d: F, _ od: F, _ s: Dziupla) {
        guard od > 0 else { return }
        klocki.krok(d, s); tytul.krok(d)
        wzrok = pisany ? CGPoint(x: -0.55, y: 1) : od < 1.2 ? CGPoint(x: miedzy(-0.6, 0.5, ogr(od / 1.2)), y: 0.9) : CGPoint(x: 0, y: 0.45)
    }
    override func rysuj(_ p: Pedzel, _ s: Dziupla) {
        p.podmiana(tytul, L, 50, st: 15, do: R - L, .biel(0.66))
        klocki.rysuj(p, s)
    }
}
