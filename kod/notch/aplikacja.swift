// Mini aplikacja: program, który Sowa pisze sama do sytuacji, a który potem mieszka w jej dziupli. Kalkulator napiwku, licznik, gra, kurs
// waluty na żywo. Program mówi tylko, CO ma być widać i co się dzieje po kliknięciu, a wygląd daje notch: te same suwaki, ptaszki i światła.
//
// Program działa w zamknięciu. Nie ma plików, okien ani internetu, poza adresami podanymi z góry przy jego powstaniu. O coś więcej
// prosi Sowę, i to tylko wtedy, gdy kliknął człowiek. Liczy na własnym wątku (program.swift), więc nigdy nie zatrzyma notcha.

import AppKit

final class MiniAplikacja: ZywyWidget {
    private let klocki = Klocki()
    private struct Budzik { let f: Int, co: F, raz: Bool; var zostalo: F, odmowa = false }
    private struct Wejscie { var co: String?, dane: [Any] = [], klik: Klik?, zapis = true, mija = false, koniec = false }
    private enum Klik { case czlowiek, program }

    let nazwa: String, tytul: String, adresy: [String]
    private let program = Program(), szeroka: Bool
    private var liczy = false, czekaja: [Wejscie] = [], spoznia = false, czekano = 0.0 // program robi jedną rzecz naraz, a reszta czeka na swoją kolej
    private var budziki: [Int: Budzik] = [:], nastepny = 0, prosby: [Program.Prosba] = []
    private var brudny = false, strona = 0, nowa: (wersja: Int, klocki: [[String: Any]])?, rysunek: [[Any]] = [], doRysunku: F = 0, rysujRaz = true
    private var zapisany = "{}", odZapisu: F = 0, maUcho = false, znak = "", miara: F?
    private var bledy: Set<String> = [], bledow = 0, zamknieta = false
    private var czasTytulu: F = 0, nieznane: Set<String> = [] // elementy, których notch nie zna: Sowa dowiaduje się o nich od razu
    private var obrazy: [String: Zdjecie] = [:], ostatniePobranie: [Double] = [], czasRysunku: F = 0
    static var naMinute = 30 // tyle razy na minutę wolno zajrzeć do internetu

    override var klucz: String { "aplikacja" + (nazwa.isEmpty ? "\(nr)" : nazwa) }
    override var W: F { szeroka ? 526 : Dziupla.pracaW }
    override var H: F { klocki.dol + klocki.zapas }
    // Sama krótka zwłoka („za pół sekundy mój ruch”) to jeszcze nie powód, żeby zostać w uchu notcha po zamknięciu.
    override var zyje: Bool { !zamknieta && (liczy || !czekaja.isEmpty || maUcho || budziki.values.contains { odlozony || !$0.raz || $0.zostalo > 3 }) }
    override var opis: String { [tytul, klocki.opis].filter { !$0.isEmpty }.joined(separator: ". ") }
    override var guziki: [(nr: Int, napis: String, pole: CGRect)] { klocki.pola.map { ($0.nr, $0.napis, $0.pole) } }

    // Program wstaje na swoim wątku. Zwykle zdąża od razu, a gdy najpierw musi coś policzyć, aplikacja wchodzi, kiedy skończy.
    static func uruchom(_ w: [String: Any], _ s: Dziupla, _ gotowa: @escaping (MiniAplikacja) -> Void) {
        guard let kod = w["kod"] as? String, !kod.isEmpty, kod.count < 60_000 else { return }
        let a = MiniAplikacja(w)
        a.zlec(.start(kod, w["stan"] as? String), s) { q, s in
            if let v = q.widok, q.bledy.isEmpty { a.strona = v.wersja; a.ulozKlocki(v.klocki) }
            if let blad = q.bledy.first ?? (a.klocki.kafle.isEmpty ? "Nic nie widać: widok() ma zwrócić tablicę elementów." : nil) {
                s.wyslij(["t": "aplikacja_blad", "nr": a.nr, "blad": blad, "start": true]); return
            }
            a.zapisany = q.stan ?? "{}"; a.wezUcho(q.ucho)
            var uwagi: [String] = []
            if a.klocki.nieZmiescilo > 0 { uwagi.append("Nie zmieściły się elementy z końca: \(a.klocki.nieZmiescilo).") }
            if !a.nieznane.isEmpty { uwagi.append("Nie znam elementu z polami: \(a.nieznane.sorted().joined(separator: ", ")).") }
            s.wyslij(["t": "aplikacja_gotowa", "nr": a.nr, "wysokosc": Int(a.H), "uwagi": uwagi])
            a.prosby = q.prosby; a.spelnij(s)
            if !a.zamknieta { gotowa(a) }
        }
    }
    private init(_ w: [String: Any]) {
        nazwa = w["nazwa"] as? String ?? ""; tytul = sierotki(w["tytul"] as? String ?? ""); szeroka = w["szeroka"] as? Bool ?? false
        adresy = (w["adresy"] as? [String] ?? []).compactMap(Self.host)
        super.init(w["nr"] as? Int ?? 0)
        klocki.po = { [weak self] q, d, s in self?.dotyk(q, d, s) }
        klocki.plotno = { [weak self] p, r in if let self { narysuj(p, r, rysunek) } }
        klocki.zdejmijPlotno = { [weak self] in let ostatni = self?.rysunek ?? []; return { p, r in self?.narysuj(p, r, ostatni) } }
    }

    private func blad(_ t: String, _ s: Dziupla) {
        bledow += t == Program.zaDlugo ? 4 : 1 // zapętlony grzeje Maca, więc ma mniej prób
        if bledy.insert(t).inserted, bledy.count < 6 { s.wyslij(["t": "aplikacja_blad", "nr": nr, "blad": t]) }
        if bledow > 12 { prosby.append(.zamknij) } // zepsutego programu nie ma po co trzymać
    }

    // ---- rozmowa z programem ----

    // Notch czeka na program najwyżej tyle, licząc razem w całej klatce, a na taki, który ostatnio nie zdążył, wcale. Próby i filmy czekają zawsze.
    private static let chwila = 0.004
    private func zlec(_ p: Program.Praca, _ s: Dziupla, _ odbierz: @escaping (Program.Wynik, Dziupla) -> Void) {
        liczy = true
        func gotowe(_ q: Program.Wynik, _ s: Dziupla?) { liczy = false; spoznia = q.trwalo > Self.chwila; if let s { odbierz(q, s); dalej(s) } }
        let od = CACurrentMediaTime()
        let q = program.zrob(p, czekaj: Zdjecie.odRazu ? .infinity : spoznia ? 0 : max(0, Self.chwila - czekano)) { [weak s] q in gotowe(q, s); s?.obudz() }
        czekano += CACurrentMediaTime() - od
        if let q { gotowe(q, s) }
    }

    // Każde wejście do programu przechodzi tędy: potem wiadomo, co się zmieniło, co zapisać i o co poprosił. Bez nazwy to sam zapis stanu.
    private func wejdz(_ s: Dziupla, klik: Klik? = nil, zapis: Bool = true, mija: Bool = false, _ co: String? = nil, _ dane: [Any] = []) {
        guard !zamknieta else { return }
        if mija, czekaja.last?.mija == true { czekaja.removeLast() } // z przeciągania liczy się ostatnie miejsce
        if czekaja.count < 40 { czekaja.append(Wejscie(co: co, dane: dane, klik: klik, zapis: zapis, mija: mija)) }
        dalej(s)
    }
    private func dalej(_ s: Dziupla) {
        guard !liczy, !czekaja.isEmpty else { return }
        let w = czekaja.removeFirst()
        zlec(.wejscie(w.co, w.dane, czlowiek: w.klik == .czlowiek, zapis: w.co == nil || w.zapis && (odZapisu > 2 || w.klik != nil)), s) { [self] q, s in
            if w.co != nil { brudny = true; rysujRaz = true }
            odbierz(q, s)
            if w.koniec { s.wyslij(["t": "aplikacja_koniec", "nr": nr, "nazwa": nazwa]) }
            s.obudz()
        }
    }
    private func odbierz(_ q: Program.Wynik, _ s: Dziupla) {
        for t in q.bledy { blad(t, s) }
        wezUcho(q.ucho)
        if let t = q.stan, t != zapisany { zapisany = t; odZapisu = 0; s.wyslij(["t": "aplikacja_stan", "nr": nr, "nazwa": nazwa, "stan": t]) }
        prosby += q.prosby; spelnij(s)
    }
    private func wezUcho(_ u: Program.Ucho?) {
        switch u {
        case .miara(let v)?: maUcho = true; miara = v; znak = ""
        case .znak(let t)?: maUcho = true; miara = nil; znak = t
        case .brak?: maUcho = false
        case nil: break
        }
    }

    // ---- to, o co prosi program ----

    private func spelnij(_ s: Dziupla) {
        let teraz = prosby; prosby = []
        for q in teraz {
            switch q {
            case .budzik(let f, let co, let raz):
                guard !zamknieta, budziki.count < 12 else { continue }
                nastepny += 1; budziki[nastepny] = Budzik(f: f, co: max(0.2, co), raz: raz, zostalo: max(raz ? 0.02 : 0.2, co))
            case .popros(let t): if !t.isEmpty { s.wyslij(["t": "popros", "nr": nr, "tekst": t]) }
            case .pobierz(let u, let f): if !zamknieta { pobierz(u, f, s) }
            // Ten sam ruch co po kliknięciu w uchu: to, co było na wierzchu, gaśnie, czeka pod spodem i wraca, gdy program się schowa.
            case .pokaz: if !zamknieta, s.widget !== self { s.zmien { s.pokazWidget(self, nad: true) } }
            case .zamknij: zamknij(s); s.zmien { s.zywe.removeAll { $0 === self }; if s.widget === self { s.schowajWidget() } }
            case .dzwiek(let n): s.gra(["ptaszek": .ptaszek, "stuk": .stuk, "swiatlo": .swiatlo, "pytanie": .pytanie, "huhu": .huhu][n] ?? .klik, 0, 0)
            }
        }
    }

    func dostan(_ dane: Any, _ s: Dziupla) {
        guard let d = try? JSONSerialization.data(withJSONObject: dane, options: .fragmentsAllowed), let t = String(data: d, encoding: .utf8) else { return }
        wejdz(s, "dostaje", [t]); wejdz(s)
    }

    // ---- internet: tylko podane adresy, tylko czytanie, bez ciasteczek ----

    private static func host(_ t: String) -> String? {
        let h = (URL(string: t.contains("://") ? t : "https://" + t)?.host ?? "").lowercased()
        // Sieć domowa i sam Mac to nie internet: program nie ma tam czego szukać.
        return h.contains(".") && !h.hasSuffix(".local") && !h.contains(":") && h.contains(where: \.isLetter) ? h : nil
    }
    private func wolno(_ u: URL?) -> Bool {
        guard let u, u.scheme == "https", u.port == nil || u.port == 443, let h = Self.host(u.absoluteString) else { return false }
        return adresy.contains { h == $0 || h.hasSuffix("." + $0) }
    }
    private func pobierz(_ adres: String, _ f: Int, _ s: Dziupla) {
        let teraz = ProcessInfo.processInfo.systemUptime
        ostatniePobranie.removeAll { teraz - $0 > 60 }
        guard let u = URL(string: adres), wolno(u) else { blad("Ten adres nie jest na liście adresy: \(adres.prefix(80))", s); wejdz(s, "pobrane", [f, false, ""]); return }
        guard ostatniePobranie.count < Self.naMinute else { // odmowa przychodzi po chwili: program, który od razu próbuje znowu, kręciłby się w kółko
            if budziki.values.count(where: \.odmowa) < 12 { nastepny += 1; budziki[nastepny] = Budzik(f: f, co: 2, raz: true, zostalo: 2, odmowa: true) }
            return // nad miarę już bez odpowiedzi: gdyby każda odmowa pytała o kilka rzeczy naraz, mnożyłyby się bez końca
        }
        ostatniePobranie.append(teraz)
        let straz = Straznik { [weak self] u in self?.wolno(u) ?? false }
        var z = URLRequest(url: u, timeoutInterval: 12); z.setValue("Mozilla/5.0", forHTTPHeaderField: "User-Agent")
        let sesja = URLSession(configuration: .ephemeral, delegate: straz, delegateQueue: .main)
        sesja.dataTask(with: z) { [weak self, weak s] d, o, _ in
            let ok = (o as? HTTPURLResponse).map { (200..<300).contains($0.statusCode) } ?? false, t = d.flatMap { $0.count < 1_500_000 ? String(data: $0, encoding: .utf8) : nil }
            if let self, let s { self.wejdz(s, "pobrane", [f, ok && t != nil, t ?? ""]) }
        }.resume()
        sesja.finishTasksAndInvalidate()
    }
    private final class Straznik: NSObject, URLSessionTaskDelegate {
        let wolno: (URL?) -> Bool
        init(_ wolno: @escaping (URL?) -> Bool) { self.wolno = wolno }
        func urlSession(_ s: URLSession, task: URLSessionTask, willPerformHTTPRedirection r: HTTPURLResponse, newRequest q: URLRequest, completionHandler k: @escaping (URLRequest?) -> Void) {
            k(wolno(q.url) ? q : nil) // przekierowanie nie wyprowadzi poza listę
        }
    }

    // ---- układ ----

    private func odswiez(_ s: Dziupla) {
        wejdzStrona() // najpierw ta, która się spóźniła
        guard brudny, !liczy else { return }
        brudny = false
        zlec(.widok(strona), s) { [self] q, s in nowa = q.widok ?? nowa; odbierz(q, s) }
        wejdzStrona()
    }
    private func wejdzStrona() { if let v = nowa { nowa = nil; strona = v.wersja; ulozKlocki(v.klocki) } }
    private func napis(_ q: Any?) -> String {
        switch q {
        case let n as NSNumber where CFGetTypeID(n) != CFBooleanGetTypeID(): return poLudzku(n.doubleValue)
        case let t as String: return sierotki(Napisy.oczysc(t))
        default: return ""
        }
    }
    private func ulozKlocki(_ w: [[String: Any]]) {
        var rzedy: [[Klocki.Zadanie]] = []
        for q in w {
            if let razem = q["wiersz"] as? [[String: Any]] { rzedy.append(razem.prefix(4).compactMap { r in klocek(r).map { Klocki.Zadanie(k: $0, e: r["e"] as? Int ?? 0) } }); continue }
            let e = q["e"] as? Int ?? 0
            if let v = q["lista"] as? [Any] {
                for (i, x) in v.prefix(12).enumerated() { let d = x as? [String: Any]; rzedy.append([Klocki.Zadanie(k: .pozycja(napis(d?["t"] ?? x), d?["z"] as? Bool, q["po"] != nil), e: e, i: i)]) }
            } else if let k = klocek(q) { rzedy.append([Klocki.Zadanie(k: k, e: e)]) }
        }
        klocki.uloz(rzedy, L, R, gora: tytul.isEmpty ? 37 : 70)
    }
    private func klocek(_ q: [String: Any]) -> Klocek? {
        func skala(_ v: Double) -> Klocek.Skala { let od = q["od"] as? Double ?? 0; return Klocek.Skala(nazwa: napis(q["nazwa"]), v: v, od: od, do_: max(od + 0.000001, q["do"] as? Double ?? 1), krok: q["krok"] as? Double ?? 0, jednostka: q["jednostka"] as? String ?? "") }
        func slupy(_ v: [Any]) -> [Klocek.Slup] { v.suffix(120).compactMap { x in (x as? Double ?? (x as? [String: Any])?["y"] as? Double).map { Klocek.Slup(x: napis((x as? [String: Any])?["x"]), y: F($0)) } } }
        if let n = q["przyciski"] as? [Any] ?? (q["przycisk"] as? String).map({ [$0] }) { return n.isEmpty ? nil : .przyciski(n.prefix(24).map { napis($0) }, q["kolumny"] as? Int, q["jasny"] as? Bool == true ? 0 : (q["jasny"] as? Int)) }
        if let v = q["suwak"] as? Double { return .suwak(skala(v)) }
        if let v = q["licznik"] as? Double { var s = skala(v); if q["do"] == nil { s.do_ = 999 }; return .licznik(s) }
        if let v = q["przelacznik"] as? Bool { return .przelacznik(napis(q["nazwa"]), v) }
        if let o = q["wybor"] as? [Any], !o.isEmpty { let t = o.prefix(6).map { napis($0) }; return .wybor(napis(q["nazwa"]), t, t.firstIndex(of: napis(q["wartosc"])) ?? (q["wartosc"] as? Int).map { min(t.count - 1, max(0, $0)) } ?? 0) }
        if let v = q["plotno"] as? Double { return .plotno(min(380, max(20, F(v))), q["ruch"] as? Bool ?? false, q["dotyk"] == nil ? nil : napis(q["opis"])) }
        if let v = q["wykres"] as? [Any] { let d = slupy(v); return d.count > 1 ? .wykres(d, q["jednostka"] as? String ?? "", q["wybrany"] as? Int) : nil }
        if let v = q["slupki"] as? [Any] { let d = slupy(v); return d.isEmpty ? nil : .slupki(d, q["jednostka"] as? String ?? "") }
        if let v = q["pierscien"] as? Double { return .pierscien(F(v), napis(q["opis"])) }
        if let v = q["obraz"] as? String { if obrazy[v] == nil { obrazy[v] = Zdjecie(v, "") }; return obrazy[v].map { .obraz($0, napis(q["opis"])) } }
        if q["pozycja"] != nil { return .pozycja(napis(q["pozycja"]), q["z"] as? Bool, q["po"] != nil) }
        if q["liczba"] != nil { return .liczba(napis(q["liczba"]), napis(q["opis"])) }
        if q["wielki"] != nil { return .wielki(napis(q["wielki"])) }
        if q["drobny"] != nil { return .drobny(napis(q["drobny"])) }
        if q["uwaga"] != nil { return .uwaga(napis(q["uwaga"])) }
        if q["punkt"] != nil { return .punkt(napis(q["punkt"])) }
        if q["kreska"] != nil { return .kreska }
        if q["nazwa"] != nil { return .para(napis(q["nazwa"]), napis(q["wartosc"]), (q["udzial"] as? Double).map { ogr(F($0)) }) }
        if q["tekst"] != nil { let t = napis(q["tekst"]); return t.isEmpty ? nil : .tekst(t) }
        nieznane.insert("{" + q.keys.filter { $0 != "e" }.sorted().joined(separator: ", ") + "}")
        return nil
    }

    // ---- palec ----

    private func dotyk(_ q: Kafel, _ d: Klocki.Dotyk, _ s: Dziupla) {
        let kto: Klik = s.klikaCzlowiek ? .czlowiek : .program
        switch d {
        case .plotno(let x, let y, let co): wejdz(s, klik: co == "gora" ? kto : nil, zapis: co == "gora", mija: co == "ruch", "dotyk", [strona, q.e, Double(x), Double(y), co])
        case .ciagnie(let v): wejdz(s, zapis: false, mija: true, "po", [strona, q.e, v])
        case .puscil(let v): if case .suwak = q.k { wejdz(s) } else { wejdz(s, klik: kto, "po", [strona, q.e, v]) }
        case .klik(let i):
            switch q.k {
            case .przelacznik(_, let v): wejdz(s, klik: kto, "po", [strona, q.e, !v])
            case .wybor(_, let o, _): wejdz(s, klik: kto, "po", [strona, q.e, o[i], i])
            case .pozycja: wejdz(s, klik: kto, "po", [strona, q.e, q.i])
            default: wejdz(s, klik: kto, "po", [strona, q.e, i])
            }
        }
    }
    override func nacisk(_ i: Int, _ x: F, _ y: F, _ s: Dziupla) { klocki.nacisk(i, x, y, s) }
    override func ciag(_ i: Int, _ x: F, _ y: F, _ s: Dziupla) { klocki.ciag(i, x, y, s) }
    override func pusc(_ i: Int, _ s: Dziupla) { klocki.pusc(i, s.mysz.x, s.mysz.y - s.dy, s) }
    override func klik(_ i: Int, _ s: Dziupla) { klocki.klik(i, s) }

    // ---- czas ----

    override func uplynelo(_ ile: F, _ s: Dziupla) {
        odZapisu += ile; czekano = 0
        for n in budziki.keys { budziki[n]!.zostalo -= ile }
        // Najdłużej spóźniony pierwszy. Gdy program jeszcze liczy, reszta poczeka; po uśpieniu Maca nadrabia raz, nie sto razy.
        for (n, b) in budziki.sorted(by: { ($0.value.zostalo, $0.key) < ($1.value.zostalo, $1.key) }) where b.zostalo <= 0 && !zamknieta && !liczy {
            if b.raz { budziki[n] = nil } else { budziki[n]!.zostalo = b.co }
            if b.odmowa { wejdz(s, "pobrane", [b.f, false, ""]) } else { wejdz(s, "obudz", [b.f, b.raz]) }
        }
    }
    override func pobudka(_ widac: Bool) -> F? { budziki.values.map(\.zostalo).min().map { max(0.02, $0 + 0.005) } }
    override func schowany(_ s: Dziupla) { wejdz(s) }
    // Zamknięta w trakcie rachunku kończy go, zapisuje, co policzyła, i dopiero wtedy mówi, że jej nie ma.
    override func zamknij(_ s: Dziupla) {
        guard !zamknieta else { return }
        zamknieta = true; budziki = [:]
        czekaja.append(Wejscie(koniec: true)); dalej(s)
    }

    private var rysowane: Kafel? { klocki.kafle.first { if case .plotno = $0.k { return true }; return false } }
    override var zywy: Bool {
        if case .plotno(_, true, _)? = rysowane?.k { return true }
        return brudny && !liczy || nowa != nil || !klocki.stoi || czasTytulu < Tempo.wiersz
    }
    override func tik(_ d: F, _ od: F, _ s: Dziupla) {
        doRysunku += d
        if od > 0 { klocki.krok(d, s); czasTytulu += d }
        wzrok = od < 1.2 ? CGPoint(x: miedzy(-0.6, 0.6, ogr(od / 1.2)), y: 0.85) : CGPoint(x: 0, y: 0.4)
    }
    override func przedRuchem(_ s: Dziupla) { if klocki.trzymany == nil { odswiez(s) } }
    // Raz na klatkę: program nie musi liczyć tak gęsto jak sprężyny.
    override func klatka(_ s: Dziupla) {
        if klocki.trzymany == nil || doRysunku > 0 { odswiez(s) }
        guard let q = rysowane, case .plotno(_, let ruch, _) = q.k, ruch || rysujRaz else { doRysunku = 0; return }
        guard !liczy else { return }
        let dt = Double(min(0.05, doRysunku)); doRysunku = 0; rysujRaz = false; czasRysunku += F(dt)
        let p = CGRect(x: q.x, y: q.y.x, width: q.w, height: q.h), m = CGPoint(x: s.mysz.x, y: s.mysz.y - s.dy), na = s.jest && p.contains(m)
        zlec(.rysuj([strona, q.e, Double(p.width), Double(p.height), dt, Double(czasRysunku), na ? Double(m.x - p.minX) as Any : NSNull(), na ? Double(m.y - p.minY) as Any : NSNull()]), s) { [self] q, s in
            rysunek = q.rysunek ?? rysunek; odbierz(q, s)
        }
    }

    // ---- ucho notcha i wiersz pod skrzydłami ----

    override var szerUcha: F { !znak.isEmpty ? ceil(szer(znak, 12.5, .semibold)) + 2 : 16 }
    override var wiersz: (glowne: String, obok: String) {
        let n = tytul.isEmpty ? nazwa.prefix(1).uppercased() + nazwa.dropFirst() : tytul
        return znak.isEmpty ? (n, "") : (znak, n)
    }
    override func rysujUcho(_ p: Pedzel, wRzedzie: Bool) {
        let x = ux.x, y = uy.x
        if let miara { // kółko, które się domyka
            p.kreska(.biel(0.20), 2.4); p.c.addArc(center: CGPoint(x: x, y: y), radius: 6, startAngle: 0, endAngle: 2 * .pi, clockwise: false); p.c.strokePath()
            if miara > 0.01 { p.kreska(.krem, 2.4); p.c.addArc(center: CGPoint(x: x, y: y), radius: 6, startAngle: -.pi / 2, endAngle: -.pi / 2 + 2 * .pi * miara, clockwise: false); p.c.strokePath() }
        } else if !znak.isEmpty, !wRzedzie { p.napis(znak, x, y, st: 12.5, waga: .semibold, .krem, .srodek, cyfry: true) }
        else { p.plyta(x - 6.5, y - 5, 13, 10, 3.6, .krem); p.kolo(x, y, 2.6, .czern(1)) } // małe okno, które patrzy
    }

    // ---- wygląd ----

    static func kolor(_ q: Any?, _ dom: Barwa = .biel(0.96)) -> Barwa {
        if let n = q as? Double { return .biel(ogr(F(n))) }
        guard let t = q as? String else { return dom }
        let cz = t.split(separator: " "), al = cz.count > 1 ? ogr(F(Double(cz[1]) ?? 1)) : 1
        var b: Barwa
        switch cz.first ?? "" {
        case "krem": b = .krem
        case "szary": b = .biel(0.62)
        case "ciemny": b = .biel(0.14)
        case "czarny": b = .czern(1)
        case "miod", "miód": b = .zar
        case let n: guard let a = Atrament(rawValue: n == "biały" ? "bialy" : n == "żółty" ? "zolty" : String(n)) else { return dom }; b = Barwa(r: a.rgb.r, g: a.rgb.g, b: a.rgb.b)
        }
        b.a *= al
        return b
    }

    override func rysuj(_ p: Pedzel, _ s: Dziupla) {
        if !tytul.isEmpty { let u = wejscie(czasTytulu); p.z { p.a *= u; p.napis(Napisy.skroc(tytul, do: R - L, Zlozony.pismo(15, .medium)), L, 50 + Tempo.skok * (1 - u), .biel(0.66)) } }
        klocki.rysuj(p, s)
    }

    private func narysuj(_ p: Pedzel, _ r: CGRect, _ rysunek: [[Any]]) {
        p.c.addPath(Pedzel.zaokr(r.minX, r.minY, r.width, r.height, 10)); p.c.clip(); p.przesun(r.minX, r.minY)
        func f(_ k: [Any], _ i: Int, _ dom: F = 0) -> F { let v = k.count > i ? (k[i] as? Double) ?? Double(dom) : Double(dom); return F(v.isFinite ? min(5000, max(-5000, v)) : 0) }
        func q(_ k: [Any], _ i: Int) -> Any? { k.count > i ? k[i] : nil }
        func punkty(_ k: [Any]) -> [CGPoint] {
            let t = k.count > 1 ? k[1] as? [Any] ?? [] : [], l = t.flatMap { ($0 as? [Any]) ?? [$0] }.compactMap { ($0 as? Double).map { F($0) } }
            return stride(from: 0, to: l.count - 1, by: 2).map { CGPoint(x: l[$0], y: l[$0 + 1]) }
        }
        for k in rysunek {
            switch k.first as? String {
            case "kolo": p.kolo(f(k, 1), f(k, 2), f(k, 3), Self.kolor(q(k, 4)))
            case "prostokat": p.plyta(f(k, 1), f(k, 2), f(k, 3), f(k, 4), f(k, 5), Self.kolor(q(k, 6)))
            case "linia", "wielokat":
                let t = punkty(k); guard t.count > 1 else { continue }
                let s = CGMutablePath(); s.addLines(between: t)
                if k.first as? String == "linia" { p.kreska(Self.kolor(q(k, 2)), max(0.5, f(k, 3, 2))); p.c.addPath(s); p.c.strokePath() } else { s.closeSubpath(); p.wypelnij(s, Self.kolor(q(k, 2))) }
            case "luk": p.kreska(Self.kolor(q(k, 6)), max(0.5, f(k, 7, 2))); p.c.addArc(center: CGPoint(x: f(k, 1), y: f(k, 2)), radius: max(0, f(k, 3)), startAngle: f(k, 4), endAngle: f(k, 5), clockwise: false); p.c.strokePath()
            case "tekst":
                let gdzie = q(k, 6) as? String
                p.napis(q(k, 1) as? String ?? "", f(k, 2), f(k, 3), st: ogr(f(k, 4, 15), 8, 80), Self.kolor(q(k, 5)), gdzie == "srodek" ? .srodek : gdzie == "prawo" ? .prawo : .lewo, cyfry: true)
            case "swiatlo": p.swiatlo(f(k, 1), f(k, 2), ogr(f(k, 3, 1), 0, 1.3))
            case "ptaszek": p.ptaszek(f(k, 1), f(k, 2), 1)
            default: break
            }
        }
    }
}
