// Słowa w notchu. Odpowiedź widać od razu w całości: krótka stoi dużym pismem, dłuższa dostaje szerszą wyspę, a wyjaśnienie,
// o które naprawdę warto się zatrzymać, ma tytuł ze światłem i czeka, aż ktoś je zamknie. **Słowo** w gwiazdkach świeci jak pod świetlikiem.
// Zaznaczenia czyta sama wyspa, więc model nie robi dla nich ani jednego kroku więcej.

import AppKit

struct Uklad {
    // odstep: przed nim stoi spacja, choć w napisie jej nie ma. partia: 0 to tekst, który przyszedł od razu, a dalej kolejne wiersze dopisane w trakcie czytania.
    struct Kawalek { let t: String, mocny: Bool, x: F; var odstep = false, partia = 0 }
    static let zapas: F = 2

    let surowy: String
    let wiersze: [[Kawalek]], y: [F], punkty: [Bool]
    let st: F, W: F, tytul: String, zostaje: Bool, gora: F, odstep: F
    let wysokosc: F      // całego tekstu
    let okno: F          // ile z niego widać naraz
    var nadmiar: F { max(0, wysokosc - okno) }
    var H: F { gora + okno + 23 }
    var L: F { -W / 2 + 22 }
    var tekst: String { (tytul.isEmpty ? "" : tytul + ". ") + wiersze.map { $0.map { ($0.odstep ? " " : "") + $0.t }.joined() }.joined(separator: " ") }

    init?(_ surowy: String, dlugi: Bool = false, tytul: String = "", pytanie: Bool = false, szerokosc: F? = nil, stopien: F = 16, odstep: F = 21) {
        let akapity = Self.akapity(surowy)
        guard !akapity.isEmpty else { return nil }
        self.surowy = surowy; self.tytul = tytul
        // Od największego pisma: pierwszy układ, w którym tekst się mieści, wygrywa.
        let proby: [(st: F, W: F, odstep: F, ile: Int)] = szerokosc.map { [(stopien, $0, odstep, 99)] } ?? (pytanie ? [(16.5, 446, 21, 9)] : dlugi || !tytul.isEmpty ? [(15, 526, 21, 99)] : [(16, 446, 21, 4), (15, 526, 20.5, 99)])
        var gotowe: (w: [[Kawalek]], y: [F], p: [Bool], h: F, st: F, W: F, odstep: F) = ([], [], [], 0, 15, 446, 21)
        for p in proby {
            var w: [[Kawalek]] = [], y: [F] = [], punkty: [Bool] = [], h: F = 0
            for (i, a) in akapity.enumerated() {
                if i > 0 { h += p.odstep + Self.przerwa(akapity[i - 1].punkt, a.punkt) }
                let lamane = Self.zlam(a.slowa, p.st, p.W - 44 - Self.zapas - (a.punkt ? 16 : 0))
                for (n, k) in lamane.enumerated() {
                    if n > 0 { h += p.odstep }
                    w.append(k); y.append(h); punkty.append(a.punkt)
                }
            }
            // Pytanie ma zmieścić się nad przyciskami, więc zbyt długie kończy się wielokropkiem: widać, że to nie wszystko.
            if pytanie, w.count > Self.pytania {
                let kolumna = p.W - 44 - Self.zapas - (punkty[Self.pytania - 1] ? 16 : 0), dalej = w[(Self.pytania - 1)...Self.pytania].map { $0.map { ($0.odstep ? " " : "") + $0.t }.joined() }.joined(separator: " ")
                w = Array(w.prefix(Self.pytania - 1)) + [[Kawalek(t: Napisy.skroc(dalej + " …", do: kolumna, Zlozony.pismo(p.st, Self.waga(false))), mocny: false, x: 0)]]
                y = Array(y.prefix(Self.pytania)); punkty = Array(punkty.prefix(Self.pytania)); h = y.last!
            }
            gotowe = (w, y, punkty, h, p.st, p.W, p.odstep)
            if w.count <= p.ile { break }
        }
        wiersze = gotowe.w; y = gotowe.y; punkty = gotowe.p; wysokosc = gotowe.h; st = gotowe.st; W = gotowe.W; self.odstep = gotowe.odstep
        okno = min(gotowe.h, Self.naraz)
        zostaje = dlugi || !tytul.isEmpty
        gora = tytul.isEmpty ? (pytanie ? 50 : 47) : 80
    }
    private static let naraz: F = 300, pytania = 7
    private static func przerwa(_ po: Bool, _ przed: Bool) -> F { po && przed ? 3 : 8 } // między punktami listy ciaśniej niż między akapitami

    // Ciąg dalszy odpowiedzi, którą ktoś już czyta: to, co stoi, zostaje co do punktu na swoim miejscu, a reszta dochodzi za ostatnim słowem.
    // nil: to inna odpowiedź albo całość nie zmieściłaby się tak naraz i trzeba ją ułożyć od nowa.
    func dopisz(_ calosc: String) -> Uklad? {
        let stare = Self.akapity(surowy), nowe = Self.akapity(calosc), n = stare.count
        guard !zostaje, let ostatni = stare.last, nowe.count >= n, calosc.hasPrefix(surowy), var rzad = wiersze.last, let o = rzad.last,
              stare.indices.allSatisfy({ i in stare[i].punkt == nowe[i].punkt && (i < n - 1 ? nowe[i].slowa == stare[i].slowa : nowe[i].slowa.starts(with: stare[i].slowa)) }) else { return nil }
        var w = wiersze, y = y, punkty = punkty, h = wysokosc, partia = w.joined().map(\.partia).max() ?? 0
        func wiersz(_ k: [Kawalek], _ punkt: Bool) { partia += 1; w.append(k.map { q in var q = q; q.partia = partia; return q }); y.append(h); punkty.append(punkt) }
        let reszta = Array(nowe[n - 1].slowa.dropFirst(ostatni.slowa.count)), kolumna = W - 44 - Self.zapas
        if !reszta.isEmpty {
            let lamane = Self.zlam(reszta, st, kolumna - (ostatni.punkt ? 16 : 0), za: (ostatni.slowa.last!.t, o.x + szer(o.t, st, Self.waga(o.mocny))))
            if lamane[0].isEmpty, reszta[0].klej { return nil } // przecinek, dla którego nie ma miejsca, nie zacznie nowego wiersza
            if !lamane[0].isEmpty { partia += 1; rzad += lamane[0].map { q in var q = q; q.partia = partia; return q }; w[w.count - 1] = rzad }
            for k in lamane.dropFirst() { h += odstep; wiersz(k, ostatni.punkt) }
        }
        for i in n..<max(n, nowe.count) {
            h += odstep + Self.przerwa(nowe[i - 1].punkt, nowe[i].punkt)
            for (j, k) in Self.zlam(nowe[i].slowa, st, kolumna - (nowe[i].punkt ? 16 : 0)).enumerated() { if j > 0 { h += odstep }; wiersz(k, nowe[i].punkt) }
        }
        return h > Self.naraz ? nil : Uklad(calosc, w, y, punkty, h, jak: self)
    }
    private init(_ surowy: String, _ w: [[Kawalek]], _ y: [F], _ punkty: [Bool], _ h: F, jak u: Uklad) {
        self.surowy = surowy; wiersze = w; self.y = y; self.punkty = punkty; wysokosc = h; okno = h
        st = u.st; W = u.W; odstep = u.odstep; tytul = u.tytul; zostaje = u.zostaje; gora = u.gora
    }

    struct Slowo: Equatable { let t: String, mocny: Bool, klej: Bool } // klej: bez spacji przed, np. przecinek zaraz po zaznaczeniu
    static func akapity(_ surowy: String) -> [(punkt: Bool, slowa: [Slowo])] {
        surowy.components(separatedBy: "\n").compactMap { linia in
            var t = linia.trimmingCharacters(in: .whitespaces)
            if ["-", "•", "*"].contains(t) { return nil } // punkt, w którym nic nie stoi
            let punkt = t.hasPrefix("- ") || t.hasPrefix("• ") || t.hasPrefix("* ")
            if punkt { t = String(t.dropFirst(2)) }
            while t.hasPrefix("#") { t = String(t.dropFirst()).trimmingCharacters(in: .whitespaces) }
            t = sierotki(t)
            var slowa: [Slowo] = [], mocny = false, klej = false
            let czesci = t.components(separatedBy: "**")
            for (i, cz) in czesci.enumerated() {
                if i > 0 { mocny.toggle() }
                // Samotne gwiazdki na końcu to nie zaznaczenie do końca tekstu.
                let swieci = mocny && i < czesci.count - 1
                for (n, s) in cz.components(separatedBy: CharacterSet(charactersIn: " \t")).enumerated() {
                    if n > 0 { klej = false }
                    if s.isEmpty { continue }
                    slowa.append(Slowo(t: s, mocny: swieci, klej: klej && !slowa.isEmpty)); klej = true
                }
            }
            return slowa.isEmpty ? nil : (punkt, slowa)
        }
    }
    static func waga(_ mocny: Bool) -> NSFont.Weight { mocny ? .semibold : .medium }

    // Każde słowo na swoim miejscu, żeby w zdaniu mogło zmienić się tylko to, co jest inne.
    struct Slowko: Equatable { let t: String, mocny: Bool, x: F, y: F, wiersz: Int, partia: Int }
    var slowka: [Slowko] {
        wiersze.indices.flatMap { i in
            wiersze[i].flatMap { k -> [Slowko] in
                // Hebrajski i arabski układa system, bo słowa idą tam od prawej: cały kawałek liczy się za jedno słowo.
                if k.t.unicodeScalars.contains(where: { (0x590..<0x900).contains($0.value) || (0xFB1D..<0xFE00).contains($0.value) || (0xFE70..<0xFEFF).contains($0.value) }) {
                    return [Slowko(t: k.t, mocny: k.mocny, x: k.x + (punkty[i] ? 16 : 0), y: y[i], wiersz: i, partia: k.partia)]
                }
                // Miejsce słowa bierze się z całego złożonego kawałka, więc po zmianie nic nie drgnie nawet o ułamek punktu.
                let z = Zlozony.z(k.t, st, Self.waga(k.mocny)), poZnaku = z.znaki.count == k.t.utf16.count
                var w: [Slowko] = [], n = 0
                for s in k.t.components(separatedBy: " ") {
                    if !s.isEmpty { w.append(Slowko(t: s, mocny: k.mocny, x: k.x + (punkty[i] ? 16 : 0) + (n == 0 ? 0 : poZnaku ? z.znaki[n].x : szer(String(k.t.utf16.prefix(n)) ?? "", st, Self.waga(k.mocny))), y: y[i], wiersz: i, partia: k.partia)) }
                    n += s.utf16.count + 1
                }
                return w
            }
        }
    }

    // Z wszystkich podziałów wygrywa ten, który najmniej rozrywa myśl i zostawia najrówniejszy brzeg.
    // za: w pierwszym wierszu stoi już tekst tej szerokości, zakończony tym słowem. Wtedy pierwszy wiersz wyniku to tylko to, co się za nim mieści, choćby nic.
    static func zlam(_ s: [Slowo], _ st: F, _ kolumna: F, za: (slowo: String, szer: F)? = nil) -> [[Kawalek]] {
        var s = s
        for i in s.indices.reversed() where szer(s[i].t, st, waga(s[i].mocny)) > kolumna { // adres albo ścieżka dłuższa niż wiersz
            let slowo = s[i]
            s.replaceSubrange(i...i, with: potnij(slowo.t, Zlozony.pismo(st, waga(slowo.mocny)), kolumna).enumerated().map { n, t in Slowo(t: t, mocny: slowo.mocny, klej: n > 0 || slowo.klej) })
        }
        let n = s.count, spacja = szer(" ", st)
        let w = s.map { szer($0.t, st, waga($0.mocny)) }
        // Przecinek po zaznaczonym słowie trzyma się go zawsze. Rozdzielić wolno tylko to, co sklejone nie zmieściłoby się w żadnym wierszu.
        var sklejone = w, pocz = 0
        for i in 0..<n where i == n - 1 || !s[i + 1].klej { let razem = w[pocz...i].reduce(0, +); for j in pocz...i { sklejone[j] = razem }; pocz = i + 1 }
        func rozdziela(_ b: Int, _ dl: F) -> Bool { b < n - 1 && s[b + 1].klej && (sklejone[b] <= kolumna || dl + w[b + 1] <= kolumna) }
        var koszt = [Double](repeating: .infinity, count: n + 1), dokad = [Int](repeating: n, count: n + 1)
        koszt[n] = 0
        for a in stride(from: n - 1, through: 0, by: -1) {
            var dl: F = 0
            for b in a..<n {
                dl += (b > a && !s[b].klej ? spacja : 0) + w[b]
                if dl > kolumna, b > a { break }
                if rozdziela(b, dl) { continue }
                let razem = 6 + (b == n - 1 ? (a > 0 && b - a < 1 ? 14 : 0) : brzeg(dl, po: s[b].t, przed: s[b + 1].t)) + koszt[b + 1]
                if razem < koszt[a] { koszt[a] = razem; dokad[a] = b + 1 }
            }
        }
        func brzeg(_ dl: F, po: String, przed: String) -> Double { let pusto = Double(1 - dl / kolumna); return 60 * pusto * pusto + 0.22 * Napisy.przerwa(po: po, przed: przed) }
        var wynik: [[Kawalek]] = [], a = 0
        if let za, n > 0 {
            var naj = 6 + brzeg(za.szer, po: za.slowo, przed: s[0].t) + koszt[0], dl = za.szer, ile = 0
            for b in 0..<n {
                dl += (s[b].klej ? 0 : spacja) + w[b]
                if dl > kolumna { break }
                if rozdziela(b, dl) { continue }
                let razem = 6 + (b == n - 1 ? 0 : brzeg(dl, po: s[b].t, przed: s[b + 1].t)) + koszt[b + 1]
                if razem < naj { naj = razem; ile = b + 1 }
            }
            let odst = !s[0].klej
            wynik.append(ile == 0 ? [] : zloz(0, ile, od: za.szer + (odst ? spacja : 0), odst)); a = ile
        }
        func zloz(_ a: Int, _ b: Int, od start: F = 0, _ poSpacji: Bool = false) -> [Kawalek] {
            var kaw: [Kawalek] = [], x: F = start, t = "", od: F = start, moc = s[a].mocny, poSpacji = poSpacji
            for i in a..<b {
                let odst = i > a && !s[i].klej
                if i > a, s[i].mocny != moc { kaw.append(Kawalek(t: t, mocny: moc, x: od, odstep: poSpacji)); x = od + szer(t, st, waga(moc)); t = ""; od = x + (odst ? spacja : 0); moc = s[i].mocny; poSpacji = odst }
                else if odst { t += " " }
                t += s[i].t
            }
            kaw.append(Kawalek(t: t, mocny: moc, x: od, odstep: poSpacji))
            return kaw
        }
        while a < n { let b = max(a + 1, dokad[a]); wynik.append(zloz(a, b)); a = b }
        return wynik
    }
}

// Słowo dłuższe niż wiersz (adres, ścieżka) dzielone na znakach. Ile się mieści, liczy naraz system, więc nawet tysiące znaków bez spacji nie zatrzymają notcha.
func potnij(_ t: String, _ font: NSFont, _ ile: CGFloat) -> [String] {
    let u = Array(t.utf16), skladacz = CTTypesetterCreateWithAttributedString(NSAttributedString(string: t, attributes: [.font: font]))
    var wynik: [String] = [], od = 0
    while od < u.count {
        let n = max(1, CTTypesetterSuggestClusterBreak(skladacz, od, Double(ile)))
        wynik.append(String(decoding: u[od..<min(u.count, od + n)], as: UTF16.self)); od += n
    }
    return wynik
}

// Zdanie, które zmieniło się tylko trochę: słowa, które zostały, stoją albo odsuwają się na bok, a nowe wchodzą w miejsce starych.
// Dzięki temu „punkty: 0” staje się „punkty: 1” bez mrugnięcia całym wierszem.
struct Zmiana {
    static let trwa: F = 0.36
    private var stoja: [(q: Uklad.Slowko, z: F)] = [], gasna: [Uklad.Slowko] = []
    private(set) var nowe: [Uklad.Slowko] = []
    private let u: Uklad, wBiegu: Bool

    // przed: podmiana, która jeszcze trwa. Słowa, które dopiero w niej wchodziły, wchodzą dalej, zamiast od razu stanąć w pełnym świetle.
    init?(_ stary: Uklad, _ nowy: Uklad, przed: Zmiana? = nil) {
        u = nowy; wBiegu = przed != nil
        let a = stary.slowka, b = nowy.slowka
        guard stary.st == nowy.st, !a.isEmpty, !b.isEmpty else { return nil }
        func te(_ i: Int, _ j: Int) -> Bool { a[i].t == b[j].t && a[i].mocny == b[j].mocny && a[i].wiersz == b[j].wiersz && a[i].y == b[j].y }
        var d = Array(repeating: [Int](repeating: 0, count: b.count + 1), count: a.count + 1)
        for i in a.indices.reversed() { for j in b.indices.reversed() { d[i][j] = te(i, j) ? d[i + 1][j + 1] + 1 : max(d[i + 1][j], d[i][j + 1]) } }
        guard 2 * d[0][0] >= max(a.count, b.count) else { return nil } // to już inne zdanie: zmienia się całe
        var i = 0, j = 0
        while i < a.count || j < b.count {
            if i < a.count, j < b.count, te(i, j) {
                if let przed, przed.nowe.contains(where: { $0.t == a[i].t && $0.x == a[i].x && $0.y == a[i].y }) { nowe.append(b[j]) } else { stoja.append((b[j], a[i].x)) }
                i += 1; j += 1
            }
            else if j == b.count || i < a.count && d[i + 1][j] >= d[i][j + 1] { gasna.append(a[i]); i += 1 }
            else { nowe.append(b[j]); j += 1 }
        }
    }

    func rysuj(_ p: Pedzel, _ x: F, _ y: F, _ t: F, _ b: Barwa) {
        func slowo(_ q: Uklad.Slowko, _ X: F, _ Y: F) { p.napis(q.t, x + X, y + q.y + Y, st: u.st, waga: Uklad.waga(q.mocny), q.mocny ? Barwa(r: 1, g: 0.86, b: 0.60, a: b.a / 0.96) : b) }
        u.kropki(p, x, y)
        // W prawo słowo odsuwa się od razu, bo robi miejsce dłuższemu, a w lewo dosuwa się dopiero, gdy stare zgaśnie.
        for (q, z) in stoja { slowo(q, miedzy(z, q.x, q.x > z ? gladko(t / 0.11) : gladko((t - 0.08) / 0.14)), 0) }
        if t < 0.11 { p.z { p.a *= 1 - t / 0.11; for q in gasna { slowo(q, q.x, -4 * t / 0.11) } } }
        let w = wejscie(t - 0.08)
        if w > 0.01 { p.z { p.a *= w; for q in nowe { slowo(q, q.x, Tempo.skok * (1 - w)); if wBiegu { Pedzel.zapis?.swieza() } } } }
    }
}

// Sowa czyta razem z Tobą: źrenice idą wierszami w tempie czytania. Gdy podnosi wzrok, to koniec i wyspa może się zwinąć.
struct Czytanie {
    struct Chwila { var powieka: CGFloat = 1, x: CGFloat = 0, y: CGFloat = 0, sila: CGFloat = 0 }
    static let tempo = 18.0       // znaków na sekundę
    static let zauwazenie = 1.2   // zanim wzrok z pracy trafi na notch
    static let pozegnanie = 0.9
    let dlugosci: [Int], od: Double

    init(_ wiersze: [String], od: Double) { dlugosci = wiersze.map { max(1, $0.count) }; self.od = od }
    private var czyta: Double { Double(dlugosci.reduce(0, +)) / Self.tempo }
    var trwa: Double { max(3, Self.zauwazenie + czyta + Self.pozegnanie) }
    var koniecRuchu: Double { od + Self.zauwazenie + czyta + 0.5 }
    func przeczytana(_ teraz: Double) -> Bool { teraz >= od + Self.zauwazenie + czyta }

    // Doszedł ciąg dalszy. Wzrok, który skończył początek, rusza od nowych słów, a nie od miejsca, w którym byłby już po takim czasie.
    func dalej(_ wiersze: [String], teraz: Double) -> Czytanie { Czytanie(wiersze, od: max(od, teraz - Self.zauwazenie / 2 - czyta)) }

    // czeka: to nie koniec odpowiedzi, więc wzrok zostaje na ostatnim słowie.
    func chwila(_ teraz: Double, czeka: Bool = false) -> Chwila {
        var c = Chwila()
        let t = teraz - od, start = Self.zauwazenie / 2
        var u = min(1, max(0, (t - start) / max(0.1, czyta))) * Double(dlugosci.reduce(0, +)), n = 0
        while n < dlugosci.count - 1, u >= Double(dlugosci[n]) { u -= Double(dlugosci[n]); n += 1 }
        c.x = -1 + 2 * CGFloat(min(1, u / Double(dlugosci[max(0, n)])))
        if n > 0 { c.x = miedzy(1, c.x, gladko(CGFloat(u / Self.tempo / 0.14))) } // w prawo wolno, na początek następnego szybko
        c.y = 0.6 + 0.4 * CGFloat(n) / CGFloat(max(2, dlugosci.count - 1))
        c.sila = gladko(CGFloat(t / 0.28)) * (czeka ? 1 : 1 - gladko(CGFloat((t - start - czyta) / 0.3)))
        return c
    }
}

// Jednoliterowe słowo nie zostaje na końcu wiersza: po angielsku „a” i „I”, po hiszpańsku „a”, „e”, „o”, „u”, „y”.
private let sierota = #"(?<=\s|^)(["# + wg(pl: "aiouwzAIOUWZ", en: "aAI", es: "aeouyAEOUY") + "]) "
func sierotki(_ tekst: String) -> String {
    tekst.replacingOccurrences(of: sierota, with: "$1\u{00A0}", options: .regularExpression)
}

enum Napisy {
    struct Slowo { let tekst: String, szer: CGFloat, odstep: CGFloat } // odstep 0: dalszy kawałek słowa dłuższego niż wiersz
    struct WierszMowy: Equatable, Identifiable { let id: Int, tekst: String }

    static let szerokosc = 446.0
    static let odstep = 22.0
    static let zapas = 9.0
    static let kolumna = szerokosc - 2 * odstep - zapas

    static func pismo(_ stopien: CGFloat, _ waga: NSFont.Weight = .regular) -> NSFont { .systemFont(ofSize: stopien, weight: waga) }
    static func szer(_ s: String, _ font: NSFont) -> CGFloat { (s as NSString).size(withAttributes: [.font: font]).width }

    // ---- co przychodzi z zewnątrz ----

    // Teksty przychodzą ze stron, z plików i od modelu. Znaki, których nie widać, a które przestawiają albo rozpychają inne, nie mają tu czego szukać:
    // „pisz wspak” potrafi odwrócić pytanie o zgodę tak, że czyta się co innego, niż się stanie.
    static func oczysc(_ s: String) -> String {
        func zwykly(_ z: UInt32) -> Bool { z == 10 || z >= 32 && z < 0x7F || z >= 0xA0 && z < 0x300 && z != 0xAD || z >= 0x2010 && z < 0x2028 || z >= 0x2030 && z < 0x205F || z >= 0x20A0 && z < 0x20D0 || z >= 0x2100 && z < 0x2C00 }
        if s.utf8.count <= najdluzszy, s.unicodeScalars.allSatisfy({ zwykly($0.value) }) { return s }
        var w = String.UnicodeScalarView(), znamion = 0, ile = 0, poCR = false
        for z in s.unicodeScalars {
            if ile == najdluzszy { w.append("…"); break }
            defer { poCR = z == "\r" }
            switch z.value {
            case 10: if !poCR { w.append(z); ile += 1 }; znamion = 0
            case 13, 0x85, 0x2028, 0x2029: w.append("\n"); ile += 1; znamion = 0
            case 9: w.append(" "); ile += 1; znamion = 0
            case 0..<32, 0x7F..<0xA0, 0xAD, 0x61C, 0x180E, 0x200B, 0x200E, 0x200F, 0x202A...0x202E, 0x2060...0x206F, 0xFEFF, 0xFFF9...0xFFFB: continue
            default:
                if z.value >= 0x300, z.value != 0xFE0F, z.properties.generalCategory == .nonspacingMark || z.properties.generalCategory == .enclosingMark {
                    znamion += 1; if znamion > 3 { continue } // stos znamion nad jedną literą wchodzi na sąsiednie wiersze
                } else { znamion = 0 }
                w.append(z); ile += 1
            }
        }
        return String(w)
    }
    private static let najdluzszy = 6000
    // To nie jest tekst do czytania, więc idzie nietknięte: program mini aplikacji i jej dane, ścieżki (plik z niewidocznym znakiem w nazwie bez niego
    // się nie otworzy) i polecenia przycisków („kopiuj” ma skopiować dokładnie to, co napisano). Zapisany stan aplikacji też: przycięty przepadłby cały.
    private static let nieDoCzytania: Set = ["kod", "dane", "plik", "sciezka", "obraz", "polecenie"]
    static func oczyszczona(_ w: [String: Any]) -> [String: Any] {
        let nietkniete = w["rodzaj"] as? String == "aplikacja" ? nieDoCzytania.union(["stan"]) : nieDoCzytania
        func czysc(_ x: Any) -> Any {
            switch x {
            case let t as String: oczysc(t)
            case let l as [Any]: l.map(czysc)
            case let d as [String: Any]: oczyszczona(d)
            default: x
            }
        }
        return Dictionary(uniqueKeysWithValues: w.map { k, x in (k, nietkniete.contains(k) ? x : czysc(x)) })
    }

    // ---- gdzie wolno przerwać ----

    // Po angielsku i hiszpańsku do przyimków należy wszystko, co czeka na swoje słowo: rodzajniki, zaimki przed rzeczownikiem, a po hiszpańsku też „se”, „lo” przed czasownikiem.
    static let spojniki: Set<String> = wg(
        pl: ["i", "oraz", "a", "ale", "lub", "albo", "czy", "że", "żeby", "bo", "więc", "gdy", "kiedy", "jeśli", "aż", "zanim",
            "dopóki", "gdzie", "niż", "jak", "aby", "ponieważ", "dlatego", "czyli", "który", "która", "które", "którzy", "której", "którego", "którym", "których", "którą"],
        en: ["and", "but", "or", "nor", "so", "if", "when", "whenever", "because", "that", "than", "as", "while", "until", "before", "after", "where", "which", "who", "whose",
            "though", "although", "since", "unless", "whether", "how", "what", "why"],
        es: ["y", "e", "o", "u", "ni", "pero", "sino", "que", "si", "cuando", "porque", "pues", "como", "mientras", "aunque", "donde", "cual", "cuyo", "cuya", "quien", "quienes",
            "cuál", "cuándo", "dónde", "cómo", "quién", "qué"])
    static let przyimki: Set<String> = wg(
        pl: ["o", "u", "w", "z", "na", "do", "od", "po", "za", "ze", "we", "nad", "pod", "przed", "przez", "przy", "dla", "bez", "ku",
            "między", "wśród", "podczas", "według", "wg", "mimo", "obok", "około"],
        en: ["of", "in", "on", "at", "to", "for", "from", "with", "by", "about", "into", "onto", "over", "under", "between", "through", "during", "without", "within", "against",
            "near", "around", "per", "via", "a", "an", "the", "my", "your", "his", "her", "its", "our", "their", "this", "these", "those", "i", "i’m", "i'm", "i’ll", "i'll"],
        es: ["a", "ante", "bajo", "con", "contra", "de", "desde", "durante", "en", "entre", "hacia", "hasta", "para", "por", "según", "sin", "sobre", "tras", "al", "del",
            "el", "la", "los", "las", "un", "una", "unos", "unas", "mi", "mis", "tu", "tus", "su", "sus", "este", "esta", "estos", "estas", "ese", "esa",
            "se", "me", "te", "le", "les", "lo", "nos", "muy", "más"])
    static let przeczenia: Set<String> = wg(
        pl: ["nie"],
        en: ["not", "no", "never", "don’t", "don't", "doesn’t", "doesn't", "didn’t", "didn't", "can’t", "can't", "won’t", "won't", "isn’t", "isn't", "aren’t", "aren't", "couldn’t", "couldn't"],
        es: ["no", "nunca", "ya"])
    static let przyklejone: Set<String> = wg(
        pl: ["się", "mi", "ci", "go", "mu", "jej", "ich", "im", "ją", "je", "by"],
        en: ["it", "me", "him", "them", "us", "up", "out", "off"],
        es: [])
    static let skroty: Set<String> = wg(
        pl: ["ok.", "np.", "nr", "ul.", "al.", "pl.", "os.", "godz.", "tj.", "tzn.", "tzw.", "m.in.", "dr", "prof.", "św.", "im.", "art.",
            "ust.", "pkt", "str.", "min.", "sek.", "gen.", "inż.", "mgr", "tel.", "zob.", "por.", "tys.", "mln", "mld", "r.", "w.", "itd.", "itp."],
        en: ["mr.", "mrs.", "ms.", "mr", "mrs", "ms", "dr.", "dr", "prof.", "st.", "ave.", "rd.", "blvd.", "apt.", "e.g.", "i.e.", "vs.", "vs", "approx.", "fig.", "vol.", "ch.", "ext.",
            "gen.", "sen.", "rep.", "no.", "nos.", "etc.", "a.m.", "p.m.", "min.", "sec.", "hr.", "inc.", "ltd.", "co.", "corp.", "jr.", "sr."],
        es: ["sr.", "sra.", "srta.", "dr.", "dra.", "d.", "dña.", "prof.", "gral.", "sto.", "sta.", "av.", "avda.", "ctra.", "pza.", "núm.", "nº", "n.º", "pág.", "págs.", "p.", "ej.", "aprox.",
            "tel.", "art.", "cap.", "vol.", "máx.", "mín.", "izq.", "dcha.", "etc.", "ud.", "uds.", "vd.", "vds.", "s.a.", "s.l.", "a.m.", "p.m.", "min.", "seg.", "h."])
    static let skrotyNaKoncu: Set<String> = wg( // „no.” bywa numerem, ale przed wielką literą jest odpowiedzią
        pl: ["tys.", "r.", "w.", "itd.", "itp.", "min.", "sek."],
        en: ["no.", "etc.", "a.m.", "p.m.", "min.", "sec.", "hr.", "inc.", "ltd.", "co.", "corp.", "jr.", "sr."],
        es: ["etc.", "ud.", "uds.", "vd.", "vds.", "s.a.", "s.l.", "a.m.", "p.m.", "min.", "seg.", "h."])

    // Ile kosztuje przerwanie między słowami: 0 to koniec zdania, a im wyżej, tym bardziej rozrywa myśl.
    static func przerwa(po slowo: String, przed nastepne: String, wCytacie: Bool = false) -> Double {
        let cudzyslowy = CharacterSet(charactersIn: "„“”\"()«»¿¡")
        let ostatnie = slowo.split(separator: "\u{00A0}").last.map(String.init) ?? slowo
        let a = ostatnie.trimmingCharacters(in: cudzyslowy), b = (nastepne.split(separator: "\u{00A0}").first.map(String.init) ?? nastepne).trimmingCharacters(in: cudzyslowy)
        let am = a.lowercased(), bm = b.lowercased().trimmingCharacters(in: .punctuationCharacters)
        let duza = b.first?.isUppercase == true, mala = b.first?.isLowercase == true && !b.dropFirst().contains(where: \.isUppercase) // „wPolu”, „iPhone” mogą zaczynać zdanie
        let w = wCytacie ? 15.0 : 0
        if let z = a.last, ".!?…".contains(z) {
            let skrot = skroty.contains(am) && !(duza && skrotyNaKoncu.contains(am))
            let porzadkowa = a.range(of: #"^(\d{1,2}|\p{Lu})\.$"#, options: .regularExpression) != nil // „1. Armia”, „J. Kowalski”
            if !skrot && !porzadkowa {
                if !mala { return w / 3 }
                return (z == "." ? 6 : 3) + w
            } else { return 60 }
        }
        if let z = a.last, ";:".contains(z) { return 5 + w }
        if a.last == "," { return (spojniki.contains(bm) || przyimki.contains(bm) ? 8 : 12) + w }
        if bm.isEmpty || a == "-" { return a == "-" ? 60 : 12 + w }
        if spojniki.contains(am) || przyimki.contains(am) || przeczenia.contains(am) || skroty.contains(am) { return 70 }
        if a.contains(where: \.isNumber) { return 50 }                              // liczba i to, co liczy
        if duza, a.first?.isUppercase == true { return 60 }                         // „Złota Chmielna Apartments”
        if przyklejone.contains(bm) || skroty.contains(b.lowercased()) { return 45 }
        if spojniki.contains(bm) { return 14 + w }
        if przyimki.contains(bm) { return 22 + w }
        return 32 + w
    }

    // Twarda spacja trzyma się słowa. Coś dłuższego niż wiersz (adres, ścieżka) dzielimy na znakach.
    static func slowa(_ tekst: String, _ font: NSFont, _ kolumna: CGFloat) -> [Slowo] {
        let spacja = szer(" ", font)
        var wynik: [Slowo] = []
        for s in tekst.components(separatedBy: CharacterSet(charactersIn: " \n\t\r")) where !s.isEmpty {
            let cale = szer(s, font)
            if cale <= kolumna { wynik.append(Slowo(tekst: s, szer: cale, odstep: spacja)); continue }
            for (n, kawalek) in potnij(s, font, kolumna).enumerated() { wynik.append(Slowo(tekst: kawalek, szer: szer(kawalek, font), odstep: n == 0 ? spacja : 0)) }
        }
        return wynik
    }

    static func zlacz(_ s: ArraySlice<Slowo>) -> String {
        s.enumerated().reduce("") { $0 + ($1.offset > 0 && $1.element.odstep > 0 ? " " : "") + $1.element.tekst }
    }

    // ---- jeden wiersz ----

    private static var skrocone: [String: String] = [:]

    // Skraca na całym słowie i domyka cudzysłów: „Zaznaczanie na ekranie…”, nigdy „Zaznaczanie na e…ermission”.
    static func skroc(_ tekst: String, do ile: CGFloat, _ font: NSFont) -> String {
        let t = tekst.replacingOccurrences(of: "\n", with: " ").trimmingCharacters(in: .whitespaces)
        let klucz = "\(ile)|\(font.pointSize)|\(font.fontName)|\(t)"
        if let gotowe = skrocone[klucz] { return gotowe }
        if skrocone.count > 200 { skrocone.removeAll() }
        let q = Jezyk.cudzyslow
        func domknij(_ s: String) -> String { s + "…" + (s.filter { $0 == q.otwiera }.count > s.filter { $0 == q.zamyka }.count ? String(q.zamyka) : "") }
        var wynik = t
        if szer(t, font) > ile {
            var s: [String] = []
            for slowo in t.split(whereSeparator: { $0 == " " || $0 == "\u{00A0}" }).map(String.init) {
                if szer(domknij((s + [slowo]).joined(separator: " ")), font) > ile { break }
                s.append(slowo)
            }
            while s.count > 1, let o = s.last?.trimmingCharacters(in: .punctuationCharacters).lowercased(),
                  o.isEmpty || spojniki.contains(o) || przyimki.contains(o) || przeczenia.contains(o) { s.removeLast() }
            var krotkie = s.joined(separator: " ")
            while let z = krotkie.last, ",;:-….".contains(z) { krotkie.removeLast() }
            if krotkie.isEmpty { // jedno słowo dłuższe niż wiersz
                krotkie = potnij(t, font, max(0, ile - szer("…" + String(q.zamyka), font)))[0]
                while !krotkie.isEmpty, szer(domknij(krotkie), font) > ile { krotkie.removeLast() }
            }
            wynik = domknij(krotkie)
        }
        skrocone[klucz] = wynik
        return wynik
    }

    // Nagłówek agenta: najwyżej dwa wiersze, złamane tam, gdzie kończy się myśl.
    static func naglowek(_ tekst: String, _ font: NSFont, _ kolumna: CGFloat) -> String {
        let s = slowa(sierotki(tekst), font, kolumna)
        guard szer(zlacz(s[...]), font) > kolumna else { return zlacz(s[...]) }
        let miejsca = (1..<s.count).filter { szer(zlacz(s[..<$0]), font) <= kolumna }
        let mieszcza = miejsca.filter { szer(zlacz(s[$0...]), font) <= kolumna }
        func koszt(_ k: Int) -> Double { przerwa(po: s[k - 1].tekst, przed: s[k].tekst) }
        guard let k = mieszcza.min(by: { koszt($0) < koszt($1) }) ?? miejsca.last else { return skroc(tekst, do: kolumna, font) }
        return zlacz(s[..<k]) + "\n" + skroc(zlacz(s[k...]), do: kolumna, font)
    }

    // ---- polecenie ----

    // Słowa na żywo stoją tam, gdzie padły. Gdy wiersz się zapełni, wchodzi wyżej, a następne słowa zaczynają nowy.
    // Cudzysłów domyka się dopiero, gdy zdanie się skończy: widać, że Sowa usłyszała całość.
    static func wierszeMowy(_ tekst: String, naZywo: Bool) -> [String] { wierszeMowy(slyszane(tekst), naZywo: naZywo) }
    // Słowa tak, jak padły. Podyktowany adres bywa dłuższy niż wiersz: wtedy widać jego początek.
    static func slyszane(_ tekst: String) -> [String] {
        let font = pismo(15), q = Jezyk.cudzyslow, luz = szer("\(q.otwiera)\(q.zamyka)", font)
        return tekst.split(whereSeparator: \.isWhitespace).map(String.init).map { $0.count > 24 && szer("\(q.otwiera)\($0)\(q.zamyka)", font) > kolumna ? skroc($0, do: kolumna - luz, font) : $0 }
    }
    // Samotna litera („o”, „z”) nie zostaje na końcu wiersza. Cofnięta, gdy padnie następne słowo, przeskoczyłaby przez całą wyspę, więc od razu
    // zaczyna nowy wiersz, jeśli za nią i tak mało co się zmieści. W 1680 zdaniach z dziennika zostają tak 2 litery zamiast 53, a 4 zdania mają wiersz więcej.
    private static let samotne: Set<String> = wg(pl: ["a", "i", "o", "u", "w", "z"], en: ["a", "i"], es: ["a", "e", "o", "u", "y"]), zaSamotna = 70.0
    // zostaje: to słowo już zaczęło wiersz i ma na nim zostać.
    static func wierszeMowy(_ s: [String], naZywo: Bool, zostaje: (Int) -> Bool = { _ in false }) -> [String] {
        let font = pismo(15), otwiera = String(Jezyk.cudzyslow.otwiera), zamyka = String(Jezyk.cudzyslow.zamyka)
        guard !s.isEmpty else { return [] }
        var wiersze: [String] = [], w = otwiera
        for (i, slowo) in s.enumerated() {
            let dalej = w + (w.isEmpty || w == otwiera ? "" : " ") + slowo, zapas = kolumna - szer(dalej + zamyka, font)
            if zapas < 0 || zapas < zaSamotna && samotne.contains(slowo.lowercased()) || zostaje(i), w != otwiera, !w.isEmpty { wiersze.append(w); w = slowo } else { w = dalej }
            if i == s.count - 1 { wiersze.append(w + (naZywo ? "" : zamyka)) }
        }
        return wiersze
    }

    // Treść wiadomości, na którą Sowa prosi o zgodę: najwyżej trzy wiersze w dymku.
    static func dymek(_ tekst: String) -> [String] {
        let t = tekst.split(whereSeparator: \.isWhitespace).joined(separator: " ")
        guard !t.isEmpty else { return [] }
        let w = Uklad.zlam(Uklad.akapity(t.replacingOccurrences(of: "*", with: "")).first?.slowa ?? [], 15, 366).map { $0.map(\.t).joined() }
        guard w.count > 3 else { return w }
        return Array(w.prefix(2)) + [skroc(w[2] + " " + w[3], do: 366, pismo(15, .medium))]
    }

    // Gdy Sowa już działa, w cytacie zostaje właściwe polecenie, najchętniej jego cała pierwsza część.
    static func cytat(_ tekst: String) -> String {
        let t = tekst.replacingOccurrences(of: "\n", with: " ").trimmingCharacters(in: .whitespaces)
        let font = pismo(13), q = Jezyk.cudzyslow
        func pasuje(_ fragment: String) -> Bool { szer("\(q.otwiera)\(fragment)\(q.zamyka)", font) <= kolumna }
        if pasuje(t) { return t }
        let zwrot = wg(pl: #"(?i)^(?:sow[ao]|owl\s?hands)[,\s]+(?:czy\s+możesz\s+)?(?:proszę[,\s]+)?"#,
                       en: #"(?i)^(?:(?:hey|hi|ok|okay)[,\s]+)?owl\s?hands[,\s]+(?:(?:can|could|would|will)\s+you\s+)?(?:please[,\s]+)?"#,
                       es: #"(?i)^(?:(?:oye|hola|ey|hey)[,\s]+)?owl\s?hands[,\s]+¿?(?:(?:puedes|podrías)\s+)?(?:por\s+favor[,\s]+)?"#)
        let krotki = t.replacingOccurrences(of: zwrot, with: "", options: .regularExpression)
        if pasuje(krotki) { return krotki }
        var wynik = skroc(krotki, do: kolumna - szer("\(q.otwiera)\(q.zamyka)", font), font)
        while let z = wynik.last, z == "…" || z == q.zamyka { wynik.removeLast() }
        // Jeśli mieści się cała pierwsza część polecenia, kończymy na niej, a nie na „kiedy go…”.
        if let granica = wynik.lastIndex(where: { ",:;".contains($0) }),
           wynik.distance(from: wynik.startIndex, to: granica) >= wynik.count / 2 {
            return wynik[..<granica] + "…"
        }
        return wynik + "…"
    }

    static func akcja(_ tekst: String) -> String {
        let t = tekst.replacingOccurrences(of: "\n", with: " ")
        // Wpisywany tekst stoi już tam, gdzie trafia, więc długi nie powtarza się na wyspie. Początek jest taki, jaki Python daje po przetłumaczeniu.
        if wg(pl: ["Piszę "], en: ["Typing ", "Writing "], es: ["Escribo ", "Escribiendo "]).contains(where: t.hasPrefix), t.count > 30 { return tr("Wpisuję tekst") }
        return skroc(t, do: kolumna, pismo(16, .medium))
    }
}
